#!/usr/bin/env python3
"""The helper window: a normal Chrome or Edge window with its own profile, used to apply on company sites.

It opens a posting, finds its way to the form (cookie banner, Apply button, new tabs, "apply manually",
embedded forms), signs in or creates the account, fills, uploads and submits once. Every command prints
where it ended up, so Claude reads a few lines instead of screenshots.

    open <url> [--title "<role>"]    go to a posting and walk to the form
    state                            where am I: kind, fields, buttons, blockers
    go                               keep walking from the current page (after a sign-in or a fix)
    fill --json '[{"ref":"f0-3","value":"..."}]'      upload --file resume.pdf [--ref f0-9]
    click "<button text>" | --ref    next (the form's Next / Save and continue)
    signin | signup                  with the saved account / make one (Preferences "Create accounts")
    wait [--timeout 180]             bring the window forward and wait while the person does one thing
    submit --job JOB-0001            approved jobs only, once
    shot | start | stop

Page kinds: posting, chooser, form, review, login, login-choice, signup, code, check-email, captcha,
payment, done, already-applied, closed, denied, other.

It never solves a captcha, never pays, never types ID, bank or card numbers, and never opens LinkedIn.
"""
import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import accounts as A  # noqa: E402
import jobsearch as S  # noqa: E402
import postcheck  # noqa: E402
import tracker as T  # noqa: E402

HERE = Path(__file__).resolve().parent


def js(name):
    return re.sub(r"(?m)^//.*\n", "", (HERE / name).read_text(encoding="utf-8")).strip()


FIELDS_JS, PAGE_JS = js("extract_fields.js"), js("apply_page.js")
SUBMIT = re.compile(r"^(submit|send|complete|finish)\b|^apply( now)?$|\bsubmit\b|senden|envoyer|enviar", re.I)
MONEY = re.compile(r"\b(pay|checkout|purchase|place order|buy|subscribe)\b", re.I)
PRIVATE = re.compile(r"password|passcode|social security|\bssn\b|national (id|insurance)|passport (no|num)|card number|\bcvv\b|\bcvc\b|"
                     r"\biban\b|account number|routing number|sort code|aadhaar|tax id|driver'?s? licen[cs]e (no|num)", re.I)
SAY = {
    "captcha": "The site wants to see that a real person is there. The person ticks the box in the helper window; run `wait`.",
    "payment": "This site is asking for money. Stop and tell the person what it is for, how much, and the link. "
               "Employers rarely charge to apply, so say it may be a scam. They pay or skip.",
    "denied": "The site refused this window. Open the link in the person's own browser instead.",
    "code": "A code was sent. Preferences `Email codes` = read: read it in the person's open mail tab. Otherwise ask them for it. Then `fill` it, click the confirm button, `go`.",
    "check-email": "The site sent an email with a link. The person (or their open mail tab, if they allowed it) opens it, then `go`.",
    "login": "Run `signin` (saved account) or `signup` (no account yet).",
    "login-choice": "Run `signup` for a new account or `signin` for a saved one.",
    "signup": "Run `signup`, or `signin` if an account is already saved.",
    "done": "The site confirms the application.",
    "already-applied": "Applied earlier. Set Applied, note 'already applied'.",
    "closed": "The job is closed. Set Closed.",
    "form": "Fill the fields by ref, upload the resume, then `next` or `submit`.",
    "review": "Check it, then `submit --job <ID>`.",
    "other": "Not recognised. Look at `buttons`, click the one that leads to the application, or take a `shot`.",
}

# ---------------------------------------------------------------- the window


def profile_dir(home):
    return Path(home) / "browser-profile"


def browser_exe(prefs):
    want = str(prefs.get("Browser") or "").lower()
    env, system, found = os.environ, platform.system(), []
    if system == "Windows":
        for name, rel in (("chrome", r"Google\Chrome\Application\chrome.exe"), ("edge", r"Microsoft\Edge\Application\msedge.exe")):
            found += [(name, str(Path(env[v]) / rel)) for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
                      if env.get(v) and (Path(env[v]) / rel).exists()]
    elif system == "Darwin":
        for name, app in (("chrome", "Google Chrome"), ("edge", "Microsoft Edge")):
            exe = Path(f"/Applications/{app}.app/Contents/MacOS/{app}")
            found += [(name, str(exe))] if exe.exists() else []
    else:
        for name, exe in (("chrome", "google-chrome"), ("chrome", "chromium"), ("chrome", "chromium-browser"), ("edge", "microsoft-edge")):
            found += [(name, shutil.which(exe))] if shutil.which(exe) else []
    found.sort(key=lambda f: f[0] != ("edge" if want == "edge" else "chrome"))
    return found[0][1] if found else None


def endpoint(home):
    """The running helper window's local address, or None. The port is random and local to this computer."""
    try:
        port = (profile_dir(home) / "DevToolsActivePort").read_text().splitlines()[0]
        urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=2).read()
        return f"http://127.0.0.1:{port}"
    except Exception:
        return None


def start(home, prefs, p, headless=False):
    ep = endpoint(home)
    if ep:
        return ep
    exe = browser_exe(prefs) or p.chromium.executable_path
    if not exe or not Path(exe).exists():
        T.out({"error": "No Chrome or Edge found", "fix": "Install Chrome, or: python -m playwright install chromium"}, 1)
    prof = profile_dir(home)
    prof.mkdir(parents=True, exist_ok=True)
    (prof / "DevToolsActivePort").unlink(missing_ok=True)
    args = [exe, "--remote-debugging-port=0", f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check", "about:blank"]
    if headless:
        args.insert(1, "--headless=new")
    kw = {"creationflags": 0x00000008 | 0x00000200} if platform.system() == "Windows" else {"start_new_session": True}
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **kw)
    for _ in range(60):
        time.sleep(0.25)
        ep = endpoint(home)
        if ep:
            return ep
    T.out({"error": "The helper window did not start", "fix": "Close any leftover helper window and try again"}, 1)


class Site:
    def __init__(self, p, home, prefs, headless=False):
        self.home, self.prefs = home, prefs
        self.browser = p.chromium.connect_over_cdp(start(home, prefs, p, headless))
        self.ctx = self.browser.contexts[0]
        self.ctx.set_default_timeout(12000)
        self.page = ([pg for pg in self.ctx.pages if pg.url.startswith("http")] or self.ctx.pages or [self.ctx.new_page()])[-1]
        self.trail = []

    # ---- reading

    def settle(self, ms=450):
        """Until the page stops changing, at most ~8s."""
        try:
            self.page.wait_for_load_state("domcontentloaded", timeout=15000)
        except Exception:
            pass
        last, same_ = None, 0
        for _ in range(18):
            self.page.wait_for_timeout(ms)
            try:
                now_ = self.page.evaluate("[location.href, document.body ? document.body.innerText.length : 0, "
                                          "document.querySelectorAll('input,button,iframe').length].join()")
            except Exception:
                continue
            same_ = same_ + 1 if now_ == last else 0
            last = now_
            if same_ >= 2 and not now_.endswith(",0,0"):
                return

    def frames(self):
        main = self.page.main_frame
        skip = re.compile(r"captcha|challenges\.cloudflare|doubleclick|googletagmanager|intercom|drift|youtube|vimeo|about:blank", re.I)
        return [main] + [f for f in self.page.frames if f is not main and f.url and not skip.search(f.url)]

    def read(self):
        """One picture of the page: the main page plus any embedded form."""
        best, fields, errors = None, [], []
        for i, f in enumerate(self.frames()):
            try:
                f.evaluate("p => { window.__jaPrefix = p }", f"f{i}-")
                st, fl = f.evaluate(PAGE_JS), f.evaluate(FIELDS_JS)["fields"]
            except Exception:
                continue
            st["frame"] = i
            errors += st["errors"]
            if i == 0:
                best, fields = st, fl
            elif st["kind"] in ("form", "review", "login", "signup", "code", "payment", "done", "chooser") and \
                    best and best["kind"] in ("other", "posting", "closed", "login-choice"):
                # the application lives inside the frame: that is the page that matters
                st["cookie"] = best["cookie"] or st["cookie"]
                st["captcha"] = best["captcha"] if best["captcha"]["visible"] else st["captcha"]
                best, fields = st, fl
        if not best:
            return {"kind": "other", "url": self.page.url, "page_url": self.page.url, "frame": 0, "heading": "", "fields": [],
                    "errors": ["The page did not load"], "captcha": {}, "buttons": []}
        best["page_url"], best["fields"], best["errors"] = self.page.url, fields, list(dict.fromkeys(errors))[:8]
        return best

    def loc(self, ref):
        for f in self.frames():
            try:
                el = f.locator(f'[data-ja="{ref}"]')
                if el.count():
                    return el.first
            except Exception:
                continue
        raise RuntimeError(f"{ref} is no longer on the page: run `state` for fresh refs")

    # ---- acting

    def press(self, ref):
        """Click, and follow the new tab if the site opens one."""
        el = self.loc(ref)
        before = list(self.ctx.pages)
        try:
            el.click(timeout=8000, no_wait_after=True)
        except Exception:
            el.dispatch_event("click")  # something covers it (a sticky bar, an animation)
        self.page.wait_for_timeout(700)
        new = [pg for pg in self.ctx.pages if pg not in before]
        if new:
            self.page = new[-1]
            self.page.bring_to_front()
        self.settle()

    def walk(self, title="", steps=8):
        """From wherever we are to the form, or to the first thing that needs a decision."""
        pressed = set()
        for _ in range(steps):
            st = self.read()
            if st.get("cookie") and "cookie" not in pressed:
                pressed.add("cookie")
                self.trail.append(f"cookies: {st['cookie']['text']}")
                self.press(st["cookie"]["ref"])
                continue
            move = None
            if st["kind"] == "chooser":
                move = st["manual"]
            elif st["kind"] == "posting":
                move = st["apply"]
            elif st["kind"] == "other" and title:
                move = self.find_role(title)
            if not move or (self.page.url, move["text"]) in pressed:
                return st
            pressed.add((self.page.url, move["text"]))
            self.trail.append(f"pressed: {move['text']}")
            if move.get("goto"):
                self.page.goto(move["goto"], wait_until="domcontentloaded", timeout=45000)
                self.settle()
            else:
                self.press(move["ref"])
        return self.read()

    def find_role(self, title):
        """A careers page instead of the posting: find the link with the same title."""
        links = self.page.evaluate("[...document.querySelectorAll('a[href]')].map(a => "
                                   "({text: (a.innerText||'').trim().split('\\n')[0].slice(0,120), goto: a.href}))")
        return next((x for x in links if x["goto"].startswith("http") and S.same_role(x["text"], title)), None)

    def fill_one(self, f, value):
        kind = f["type"]
        values = value if isinstance(value, list) else [value]
        if f.get("optionRefs"):
            return self.tick(f, values)
        el = self.loc(f["ref"])
        if f.get("options"):  # <select>
            i = match(values[0], f["options"])
            if i is None:
                return False, f"no option like '{values[0]}'. Options: {f['options'][:20]}"
            el.select_option(label=f["options"][i])
            return True, ""
        if kind in ("combobox", "listbox"):
            return self.choose(el, kind, str(values[0]))
        text = str(values[0])
        read = "e => e.value ?? e.innerText"
        el.fill(text)
        el.press("Tab")
        got = el.evaluate(read)
        if digits(got) != digits(text) or (not digits(text) and got.strip() != text.strip()):
            el.click()
            el.press("ControlOrMeta+A")
            el.press_sequentially(text, delay=15)
            el.press("Tab")
            got = el.evaluate(read)
        if not got.strip():
            return False, "the text did not stick"
        if len(got.strip()) < len(text.strip()) * 0.9 and digits(got) != digits(text):
            return False, f"the site cut it to {len(got)} characters"
        return True, ""

    def tick(self, f, values):
        refs, opts = f["optionRefs"], f["options"]
        if f["type"] == "checkbox" and len(refs) == 1:
            want = values[0] is True or str(values[0]).lower() in ("yes", "true", "1", "on", "x") or same(values[0], opts[0])
            el = self.loc(refs[0])
            if el.is_checked() != want:
                el.evaluate("e => (e.labels && e.labels[0] && !e.labels[0].querySelector('a') ? e.labels[0] : e).click()")
            return el.is_checked() == want, "the tick did not stick"
        for v in values:
            i = match(v, opts)
            if i is None:
                return False, f"no option like '{v}'. Options: {opts[:20]}"
            el = self.loc(refs[i])
            try:
                el.check(timeout=2500)
            except Exception:  # styled control: press its label
                el.evaluate("e => (e.labels && e.labels[0] || e).click()")
            if not el.is_checked():
                return False, "the choice did not stick"
        return True, ""

    def choose(self, el, kind, want):
        """Custom dropdowns: open, type to narrow, pick the real option."""
        el.click()
        if kind == "combobox":
            try:
                el.fill(want)
            except Exception:
                pass
        self.page.wait_for_timeout(900)
        opts = el.element_handle().owner_frame().locator('[role="option"]:visible')
        texts = [t.strip() for t in opts.all_inner_texts()]
        i = match(want, texts)
        if i is None:
            el.press("Escape")
            return False, f"no option like '{want}'. Options: {texts[:20]}"
        opts.nth(i).click()
        self.page.wait_for_timeout(300)
        return True, ""


def same(a, b):
    def n(s):
        return re.sub(r"\W+", " ", str(s)).strip().lower()
    return n(a) == n(b)


def digits(s):
    return re.sub(r"\D", "", str(s))


def match(want, options):
    """Exact, then starts-with, then whole words inside, and only when one option fits. Never a guess."""
    def n(s):
        return re.sub(r"[^\w+]+", " ", str(s)).strip().lower()
    w, opts = n(want), [n(o) for o in options]
    if not w:
        return None
    for test in (lambda o: o == w, lambda o: f"{o} ".startswith(f"{w} "), lambda o: f" {w} " in f" {o} "):
        hits = [i for i, o in enumerate(opts) if test(o)]
        if hits and len({opts[i] for i in hits}) == 1:
            return hits[0]
    return None

# ---------------------------------------------------------------- output


def waiting_captcha(st):
    c = st.get("captcha") or {}
    return bool(c.get("visible") and not c.get("solved"))


def brief(site, st, **extra):
    """What Claude needs, nothing more."""
    keep = {k: st.get(k) for k in ("kind", "page_url", "heading") if st.get(k)}
    if st["kind"] in ("form", "review", "signup", "login", "code", "other"):
        keep["fields"] = [{k: f[k] for k in ("ref", "label", "type", "required", "options", "value", "filled", "invalid", "error")
                           if f.get(k) not in (None, "", [], False)} for f in st["fields"]]
    for k in ("submit", "next", "sso", "errors"):
        if st.get(k):
            keep[k] = st[k]
    if waiting_captcha(st):
        keep["captcha_waiting"] = "Fill everything else first, then ask the person for this one click."
    if st["kind"] in ("other", "login-choice", "review", "code"):
        keep["buttons"] = [b["text"] for b in st.get("buttons", [])]
    if st["kind"] == "other" and st.get("text_length", 0) < 200:
        keep["hint"] = "Almost empty page: it may still be loading. Run `state` once more."
    if site.trail:
        keep["steps"] = site.trail
    keep["say"] = SAY.get(st["kind"], "")
    return {**keep, **extra}


def job_of(home, jid):
    jobs = T.rows(T.load(home)[0]["Jobs"])
    today = sum(1 for x in jobs if str(x.get("Applied", ""))[:10] == T.now("%Y-%m-%d"))
    return next((x for x in jobs if str(x.get("ID")).upper() == jid), None), today


def sent(home):
    f = Path(home) / "cache" / "submitted.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def mark(home, jid, value):
    d = sent(home)
    d.pop(jid, None)
    if value:
        d[jid] = value
    f = Path(home) / "cache" / "submitted.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(d, indent=1), encoding="utf-8")


def missing(fields):
    return [f["label"] for f in fields if f["required"] and not f["filled"]]

# ---------------------------------------------------------------- commands


def cmd_open(site, a):
    target = S.apply_target(a.url)
    if re.search(r"(^|\.)linkedin\.com$", A.site_of(target["url"])):
        return {"error": "LinkedIn pages are only opened in the person's own signed-in browser (linkedin.md). Pass the company's link."}
    for pg in site.ctx.pages[:-1]:  # one tab
        pg.close()
    site.page = site.ctx.pages[-1]

    def go(url):
        return site.page.goto(url, wait_until="domcontentloaded", timeout=45000)
    try:
        resp = go(target["form_url"] or target["url"])
        if target["form_url"]:
            if resp and resp.status >= 400:
                resp = go(target["url"])
            else:
                site.trail.append("went straight to the form")
    except Exception as e:
        return {"error": f"Could not open the page: {str(e).splitlines()[0][:160]}"}
    site.settle()
    if resp and resp.status in (404, 410):
        return brief(site, {**site.read(), "kind": "closed"}, status=resp.status)
    return brief(site, site.walk(a.title or ""), ats=target["ats"])


def cmd_fill(site, a):
    items = json.loads(Path(a.json[1:]).read_text(encoding="utf-8") if a.json.startswith("@") else a.json)
    st = site.read()
    if st["kind"] == "payment":
        return brief(site, st, error="Payment page: nothing is typed here.")
    by_ref = {f["ref"]: f for f in st["fields"]}
    done, problems = [], []
    for it in items if isinstance(items, list) else [items]:
        f = by_ref.get(it.get("ref")) or next((x for x in st["fields"] if it.get("label") and same(x["label"], it["label"])), None)
        name = (f or it).get("label") or it.get("ref")
        if not f:
            problems.append({"field": name, "why": "not on this page: run `state`"})
        elif f["type"] == "password" or f["autocomplete"].startswith("cc-") or (PRIVATE.search(f["label"]) and st["kind"] != "code"):
            problems.append({"field": name, "why": "private: passwords go through signin/signup; ID, bank and card numbers are the person's to type"})
        elif f["type"] == "file":
            problems.append({"field": name, "why": "use upload"})
        else:
            try:
                ok, why = site.fill_one(f, it.get("value", ""))
            except Exception as e:
                ok, why = False, str(e).splitlines()[0][:160]
            if ok:
                done.append(name)
            else:
                problems.append({"field": name, "why": why})
    after = site.read()
    shown = [f for f in after["fields"] if f["ref"] not in by_ref]  # questions that appear after an answer
    return {"filled": done, "problems": problems, "still_required": missing(after["fields"]),
            "new_questions": [{k: f[k] for k in ("ref", "label", "type", "required", "options") if f.get(k)} for f in shown]}


def cmd_upload(site, a):
    file = Path(a.file).expanduser()
    if not file.exists():
        return {"error": f"File not found: {file}"}
    st = site.read()
    files = [f for f in st["fields"] if f["type"] == "file"]
    if a.ref:
        f = next((x for x in files if x["ref"] == a.ref), None)
    else:
        f = next((x for x in files if re.search(a.kind, x["label"], re.I)), files[0] if len(files) == 1 else None)
    if f:
        site.loc(f["ref"]).set_input_files(str(file))
    elif a.ref:  # a button that opens the file picker
        with site.page.expect_file_chooser(timeout=8000) as fc:
            site.loc(a.ref).click()
        fc.value.set_files(str(file))
    else:
        return {"error": "Which upload box? Pass --ref", "boxes": [{"ref": x["ref"], "label": x["label"]} for x in files],
                "buttons": [b for b in st["buttons"] if re.search(r"upload|attach|resume|\bcv\b|browse|choose file", b["text"], re.I)]}
    site.settle()
    after = site.read()
    seen = any(x["type"] == "file" and file.name in x["value"] for x in after["fields"])
    for fr in site.frames():
        try:
            seen = seen or file.name.lower() in fr.evaluate("document.body ? document.body.innerText.toLowerCase() : ''")
        except Exception:
            pass
    return {"ok": seen, "file": file.name, "errors": after["errors"], "still_required": missing(after["fields"]),
            **({} if seen else {"note": "The page does not show the file name. Check with `shot`."})}


def cmd_click(site, a):
    st = site.read()
    b = next((x for x in st["buttons"] if (a.ref and x["ref"] == a.ref) or (a.text and same(x["text"], a.text))), None)
    if not b and a.text:
        i = match(a.text, [x["text"] for x in st["buttons"]])
        b = st["buttons"][i] if i is not None else None
    if not b:
        return {"error": "No such button", "buttons": [x["text"] for x in st["buttons"]]}
    if st["kind"] == "payment" or MONEY.search(b["text"]):
        return brief(site, {**st, "kind": "payment"}, error="Paying is the person's step.")
    if st["kind"] in ("form", "review") and SUBMIT.search(b["text"]):
        return {"error": "That sends the application. Use: submit --job <ID>"}
    site.press(b["ref"])
    return brief(site, site.read())


def cmd_next(site, a):
    st = site.read()
    if not st.get("next"):
        return brief(site, st, error="No Next button here" + ("; this is the last step, use submit" if st.get("submit") else ""))
    gaps = missing(st["fields"])
    if gaps:
        return {"error": "Required fields are still empty", "still_required": gaps}
    was = (site.page.url, st["heading"], [f["label"] for f in st["fields"]])
    site.press(st["next"]["ref"])
    after = site.walk()
    stuck = (site.page.url, after["heading"], [f["label"] for f in after["fields"]]) == was
    return brief(site, after, **({"stuck": "Same step again: read `errors` and the fields marked invalid."} if stuck else {}))


def login_parts(st):
    f = st["fields"]
    user = next((x for x in f if x["type"] == "email"), None) or \
        next((x for x in f if x["type"] in ("text", "tel") and re.search(r"e-?mail|user ?name", x["label"], re.I)), None)
    return user, [x for x in f if x["type"] == "password"]


def form_site(site, st):
    return site.page.url if st["frame"] == 0 else st["url"]


def type_secret(site, ref, host, pw):
    """The box must belong to the site the password is for, at the moment of typing."""
    el = site.loc(ref)
    if A.site_of(el.element_handle().owner_frame().url) != host:
        raise RuntimeError("The password box belongs to a different site. Stopped.")
    el.fill(pw)


def cmd_signin(site, a):
    st = site.read()
    if st["kind"] in ("signup", "login-choice", "chooser", "posting") and st.get("sign_in"):
        site.press(st["sign_in"]["ref"])
        st = site.read()
    if st["kind"] not in ("login", "signup"):
        return brief(site, st, error="No sign-in form here")
    url = form_site(site, st)
    acc, host = A.find(site.home, url), A.site_of(url)
    if not acc:
        return {"kind": st["kind"], "error": f"No saved account for {host}", "sso": st.get("sso"),
                "choices": ["`signup` makes a new account, if the person allowed it",
                            f"`accounts.py add {host}` lets them type their password in a small window",
                            "they sign in once in the helper window (`wait`); it is remembered"]}
    if acc.get("failed") and not a.again:
        return {"error": f"The saved password was refused on {acc['failed']}. Not trying again, so the account does not get locked.",
                "fix": f"accounts.py add {host} to save the right one"}
    pw = A.password(host, acc["user"])
    if not pw:
        return {"error": "The password is missing from the keychain", "fix": f"accounts.py add {host}"}
    for _ in range(2):  # some sites ask for the email first, the password on the next page
        user, pws = login_parts(st)
        if user:
            site.loc(user["ref"]).fill(acc["user"])
        if pws:
            type_secret(site, pws[0]["ref"], host, pw)
        if waiting_captcha(st):
            return brief(site, st, ask="Email and password are in. One click from the person: the 'I'm human' box, then Sign in. Then run `wait`.")
        go_on = r"^(sign|log) ?(in|on)$" if pws else r"^(next|continue|(sign|log) ?(in|on))$"
        btn = next((b for b in st["buttons"] if re.match(go_on, b["text"], re.I) and not b.get("href")), None) or \
            next((b for b in st["buttons"] if re.match(r"^(submit|continue|next)$", b["text"], re.I)), None)
        if btn:
            site.press(btn["ref"])
        else:
            site.loc((pws or [user])[0]["ref"]).press("Enter")
            site.settle()
        st = site.read()
        if pws or st["kind"] != "login":
            break
    if st["kind"] == "login":
        A.note(site.home, host, failed=T.now())
        return brief(site, st, error="The site did not accept the sign-in. Tried once only.")
    A.note(site.home, host, last_used=T.now(), failed=None)
    return brief(site, site.walk(), signed_in=st["kind"] not in ("code", "captcha", "check-email"))


def cmd_signup(site, a):
    if str(site.prefs.get("Create accounts") or "").strip().lower() not in ("yes", "y", "true"):
        return {"error": "Creating accounts is not switched on",
                "fix": "Ask the person once: 'May I create accounts on company job sites for you, and accept those sites' account terms?' "
                       "Yes: tracker.py kv Preferences --json '{\"Create accounts\":\"yes\"}'"}
    st = site.read()
    if st["kind"] in ("login", "login-choice", "chooser") and st.get("create_account"):
        site.press(st["create_account"]["ref"])
        st = site.read()
    if st["kind"] != "signup":
        return brief(site, st, error="No create-account form here")
    url = form_site(site, st)
    host = A.site_of(url)
    if urlsplit(url).scheme != "https" and urlsplit(url).hostname not in A.LOCAL:
        return {"error": "This page is not secure (no https). No password is typed here."}
    if A.index(site.home).get(host):
        return {"error": f"An account for {host} is already saved. Use signin."}
    prof = T.kv_dict(T.load(site.home, replay=False)[0]["Profile"])
    email = prof.get("Email")
    user, pws = login_parts(st)
    if not (email and pws):
        return brief(site, st, error="Needs an email in the Profile and a password box on the page")
    A.ring()  # fail before typing anything if there is no keychain
    pw = A.new_password()
    first, _, last = str(prof.get("Full name") or "").partition(" ")
    for f in st["fields"]:
        lab = f["label"].lower()
        if f["type"] == "password":
            type_secret(site, f["ref"], host, pw)
        elif f["type"] == "email" or (user and f["ref"] == user["ref"]) or re.search(r"(confirm|verify|re-?enter).*e-?mail", lab):
            site.loc(f["ref"]).fill(email)
        elif f["type"] == "text" and "first name" in lab:
            site.loc(f["ref"]).fill(first)
        elif f["type"] == "text" and re.search(r"last name|surname|family name", lab):
            site.loc(f["ref"]).fill(last)
        elif f["type"] == "checkbox" and re.search(r"terms|privacy|agree|consent|acknowledge", lab) and \
                not re.search(r"market|newsletter|job alert|offers|updates|talent (community|network)", lab):
            site.fill_one(f, "yes")
    A.save(site.home, host, email, pw, made_by="Job Autopilot", status="started")
    st = site.read()
    gaps = missing(st["fields"])
    if gaps:
        return brief(site, st, account_saved=host, still_required=gaps,
                     say="Email and password are in. `fill` the rest, then click the create-account button and run `go`.")
    if waiting_captcha(st):
        return brief(site, st, account_saved=host, ask="One click from the person: the 'I'm human' box, then Create account. Then run `wait`.")
    btn = next((b for b in st["buttons"] if not b.get("href") and
                re.match(r"^(create( an| my| your)? account|sign up|register|submit|continue|next)$", b["text"], re.I)), None)
    if not btn:
        return brief(site, st, account_saved=host, error="Filled, but no create-account button found", buttons=[b["text"] for b in st["buttons"]])
    site.press(btn["ref"])
    st = site.read()
    if st["kind"] == "signup":
        return brief(site, st, account_saved=host,
                     error="The site did not accept it: see `errors`. Email already used: the person has an account, so `accounts.py add`.")
    A.note(site.home, host, status="created")
    return brief(site, site.walk(), account_created=host,
                 tell_person=f"I made an account on {host} with {email}. The password is in your computer's keychain; ask me to show it any time.")


def cmd_wait(site, a):
    """The person has one thing to do in the window. Carry on as soon as it is done."""
    st = site.read()
    kind, had_captcha, url = st["kind"], waiting_captcha(st), site.page.url.split("#")[0]
    site.page.bring_to_front()
    end = time.time() + a.timeout
    while time.time() < end:
        site.page.wait_for_timeout(2000)
        pages = [pg for pg in site.ctx.pages if pg.url.startswith("http")]
        if pages and site.page not in pages:
            site.page = pages[-1]
        try:
            st = site.read()
        except Exception:
            continue
        if st["kind"] != kind or (had_captcha and not waiting_captcha(st)) or (not had_captcha and site.page.url.split("#")[0] != url):
            site.settle()
            return brief(site, site.walk(), done_waiting=True)
    return brief(site, st, done_waiting=False,
                 say="They did not get to it. Record an Issue (captcha or login-wall, Owner You) and go on with the next job.")


def cmd_submit(site, a):
    jid = a.job.upper()
    j, today = job_of(site.home, jid)
    if not j:
        return {"error": f"No job {jid}"}
    if j.get("Approve") != "Yes":
        return {"error": f"{jid} is not approved. Only approved jobs are sent."}
    if j.get("Status") in ("Applied", "Unconfirmed", "Closed", "Skipped", "Rejected", "Interview", "Offer"):
        return {"error": f"{jid} is {j['Status']}. Not sending."}
    real = postcheck.last(site.home, j)
    if not real or (real["verdict"] in postcheck.STOP and not a.person_said_apply):
        if not real:
            return {"error": f"Not checked today: is {jid} still open?", "fix": f"postcheck.py {jid}, then submit again. The form stays as it is."}
        return {"error": f"Not sending {jid}: {real['verdict']}", "reasons": real["reasons"],
                "fix": "closed: set Closed. late or scam?: tell the person why. Only if they name this job and still want it: --person-said-apply"}
    cap = int(digits(site.prefs.get("Daily apply cap") or "") or 15)
    if today >= cap:
        return {"error": f"Daily cap reached ({today} of {cap}). Continue tomorrow."}
    if str(site.prefs.get("Apply mode") or "").lower() == "review" and not a.confirmed:
        return {"error": "Review mode: show the person the answers, wait for 'go', then add --confirmed"}
    before = sent(site.home).get(jid)
    if before and before["result"] != "captcha" and not a.person_said_retry:
        return {"error": f"{jid} was already sent on {before['time']}. Never sent twice, unless the person checked and says so (--person-said-retry)."}
    st = site.read()
    if st["kind"] == "payment":
        return brief(site, st, error="Paying is the person's step.")
    if st["kind"] not in ("form", "review") or not st.get("submit"):
        return brief(site, st, error="No submit button here")
    page_words = S.words(" ".join([st["title"], st["heading"], site.page.url, *(fr.evaluate("document.body ? document.body.innerText : ''") for fr in site.frames())]))
    company = {w for w in S.words(j.get("Company", "")) if len(w) > 2} - {"inc", "ltd", "llc", "gmbh", "the", "and", "group", "company"}
    role = S.words(j.get("Role", "")) - S.STOP
    if not before and not (company & page_words) and not (role and role <= page_words):
        return brief(site, st, error=f"This page mentions neither {j.get('Company')} nor {j.get('Role')}. Is this the page for {jid}?")
    gaps = missing(st["fields"])
    if gaps:
        return {"error": "Required fields are still empty", "still_required": gaps}
    if waiting_captcha(st):
        return brief(site, st, ask="Everything is filled. One click from the person: the 'I'm human' box. Then `wait`, then `submit` again.")
    mark(site.home, jid, {"time": T.now(), "url": site.page.url, "result": "clicked"})
    site.press(st["submit"]["ref"])
    result = "unconfirmed"
    for _ in range(12):
        st = site.read()
        if st["kind"] in ("done", "already-applied"):
            result = "confirmed"
        elif st["kind"] == "captcha" or (st["captcha"] or {}).get("popup"):
            result = "captcha"
        elif st["kind"] in ("form", "review") and (any(f.get("invalid") for f in st["fields"]) or missing(st["fields"])):
            result = "not sent"
        elif st["kind"] in ("code", "payment", "check-email", "login"):
            result = st["kind"]
        if result != "unconfirmed":
            break
        site.page.wait_for_timeout(1500)
    # Only a page that shows its own validation errors proves that nothing was sent.
    mark(site.home, jid, None if result == "not sent" else {"time": T.now(), "url": site.page.url, "result": result})
    text = ""
    if result == "confirmed":
        for fr in site.frames():
            lines = [x.strip() for x in fr.evaluate("document.body ? document.body.innerText : ''").splitlines()]
            hits = [x for x in lines if re.search(r"thank|received|submitted|already applied|successfully|reference|confirmation", x, re.I)]
            text = text or " / ".join(hits[:3])[:250]
    say = {"confirmed": f"Set {jid} Applied with the confirmation text.",
           "captcha": "A human check popped up. The person does it in the window; run `wait`. If the form is still there afterwards, `submit` again.",
           "not sent": "The site found problems and nothing was sent. Fix `errors` and the invalid fields, then submit again.",
           "unconfirmed": f"No confirmation seen. Set {jid} Unconfirmed, Issue submit-unconfirmed. Do not submit again."}.get(result) or SAY[result]
    return brief(site, st, result=result, confirmation=text, say=say)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--home")
    p.add_argument("--headless", action="store_true", help=argparse.SUPPRESS)  # tests only
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("start", "stop", "state", "go", "next", "signup", "shot"):
        sub.add_parser(name)
    s = sub.add_parser("open"); s.add_argument("url"); s.add_argument("--title", help="Role title, to find the posting from a careers page")
    s = sub.add_parser("fill"); s.add_argument("--json", required=True)
    s = sub.add_parser("upload"); s.add_argument("--file", required=True); s.add_argument("--ref")
    s.add_argument("--kind", default=r"resume|\bcv\b|r.sum.|lebenslauf", help="Words in the upload box's label")
    s = sub.add_parser("click"); s.add_argument("text", nargs="?"); s.add_argument("--ref")
    s = sub.add_parser("signin"); s.add_argument("--again", action="store_true")
    s = sub.add_parser("wait"); s.add_argument("--timeout", type=int, default=180)
    s = sub.add_parser("submit"); s.add_argument("--job", required=True)
    s.add_argument("--confirmed", action="store_true"); s.add_argument("--person-said-retry", action="store_true")
    s.add_argument("--person-said-apply", action="store_true", help="The person was told the job looks closed, late or odd and named it anyway")
    a = p.parse_args()
    home = T.resolve_home(a.home)
    try:
        from playwright.sync_api import Error as BrowserError, sync_playwright
    except ImportError:
        T.out({"error": "The helper window needs Playwright", "fix": "python -m pip install --user playwright"}, 1)
    if a.cmd == "stop" and not endpoint(home):
        T.out({"ok": True, "note": "Not running"})
    prefs = T.kv_dict(T.load(home, replay=False)[0]["Preferences"])
    try:
        with sync_playwright() as pw:
            site = Site(pw, home, prefs, a.headless)
            if a.cmd == "stop":
                try:
                    site.browser.new_browser_cdp_session().send("Browser.close")
                except Exception:
                    pass
                res = {"ok": True}
            elif a.cmd == "start":
                res = {"ok": True, "say": "The helper window is open. Sign-ins made in it are remembered."}
            elif a.cmd == "state":
                res = brief(site, site.read())
            elif a.cmd == "go":
                res = brief(site, site.walk())
            elif a.cmd == "shot":
                f = home / "cache" / "page.png"
                f.parent.mkdir(parents=True, exist_ok=True)
                site.page.screenshot(path=str(f))
                res = {"file": str(f)}
            else:
                try:
                    res = globals()[f"cmd_{a.cmd}"](site, a)
                except RuntimeError as e:
                    res = {"error": str(e)}
    except BrowserError as e:
        if "closed" in str(e).lower():  # the person closed it, or Chrome quit. A submit in progress stays marked as sent.
            res = {"error": "The helper window was closed", "fix": "Run `open` again for this job. If it closed during submit: Unconfirmed, do not send again."}
        else:
            res = {"error": str(e).splitlines()[0][:200], "fix": "Run `state`; if it repeats, `stop` and `open` again."}
    T.out(res, 1 if res.get("error") else 0)


if __name__ == "__main__":
    main()
