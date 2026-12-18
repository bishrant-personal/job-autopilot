#!/usr/bin/env python3
"""End-to-end check of the helper window against a fake company site on this computer.

    python tests/test_sitebrowser.py

Uses a temporary data folder and a hidden browser. Never touches the real tracker, a real site or a
real application. Saves one throwaway password for 127.0.0.1 in the keychain and removes it again.
"""
import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
POSTS, USERS = [], {}


def page(title, body):
    return f"<!doctype html><html><head><title>{title}</title></head><body><h1>{title}</h1>{body}</body></html>"


FORM = """<form method=post action="/sent" enctype="multipart/form-data">
<label for=fn>Full name *</label><input id=fn name=fn required>
<label for=em>Email *</label><input id=em name=em type=email required>
<div><label>Resume *</label><input name=cv type=file required style="display:none"><button type=button>Attach</button></div>
<label for=c>Country *</label><select id=c name=c required><option value="">Select</option><option>Nepal</option><option>Netherlands</option></select>
<fieldset><legend>Do you need a visa? *</legend>
<input type=radio name=v id=v1 value=y required><label for=v1>Yes</label><input type=radio name=v id=v2 value=n><label for=v2>No</label></fieldset>
<div class=field><label id=tl>Years with Figma *</label><input role=combobox aria-labelledby=tl aria-required=true id=cb>
<ul id=lb hidden><li role=option>1-2 years</li><li role=option>3-5 years</li><li role=option>6+ years</li></ul></div>
<label for=ssn>Social Security Number</label><input id=ssn name=ssn>
<button type=submit>Submit application</button></form>
<script>const cb=document.getElementById('cb'),lb=document.getElementById('lb');cb.onfocus=()=>lb.hidden=false;
lb.querySelectorAll('li').forEach(l=>l.onclick=()=>{cb.value=l.textContent;lb.hidden=true});</script>"""
WIZARD = """<div id=root></div><script>
class F extends HTMLElement{connectedCallback(){const r=this.attachShadow({mode:'open'});
r.innerHTML='<label for=p>Phone number *</label><input id=p required><label for=l>LinkedIn profile</label><input id=l>';}}
customElements.define('x-form',F);
document.getElementById('root').innerHTML='<x-form></x-form><button id=n>Save and Continue</button>';
document.getElementById('n').onclick=()=>{document.querySelector('h1').textContent='Review';
document.getElementById('root').innerHTML='<p>Acme Graphic Designer, check your answers</p><button onclick="location=\\'/limbo\\'">Submit</button>'};</script>"""
PAGES = {
    "/job": page("Graphic Designer at Acme", """<div id=cookie-banner>We use cookies <button onclick="this.parentNode.remove()">Accept all</button>
<button onclick="this.parentNode.remove()">Reject all</button></div><p>Layout and brand work.</p><button>Apply filters</button>
<a href="/form" target=_blank>Apply now</a>"""),
    "/careers": page("Careers at Acme", "<a href='/x'>Brand Manager</a><a href='/job'>Graphic Designer</a>"),
    "/form": page("Apply: Graphic Designer, Acme", "<button onclick='scrollTo(0,999)'>Apply</button>" + FORM),
    "/framed": page("Graphic Designer", "<p>Acme is hiring.</p><iframe src='/form' width=700 height=800></iframe>"),
    "/choose": page("Start your application", "<button>Autofill with Resume</button><a href='/login' role=button>Apply Manually</a>"),
    "/login": page("Sign In", """<form method=post action=/login><label for=e>Email Address</label><input id=e name=e type=email>
<label for=p>Password</label><input id=p name=p type=password><button>Sign In</button></form><a href=/signup>Create Account</a>"""),
    "/signup": page("Create Account", """<form method=post action=/signup><label for=e>Email Address *</label><input id=e name=e type=email required>
<label for=p>Password *</label><input id=p name=p type=password required><label for=q>Verify New Password *</label><input id=q name=q type=password required>
<input type=checkbox id=t name=t required><label for=t>I agree to the <a href=/terms>terms</a> *</label>
<input type=checkbox id=m name=m><label for=m>Send me job alerts and marketing updates</label><button>Create Account</button></form>"""),
    "/wizard": page("My Information", WIZARD),
    "/captcha-form": page("Apply: Graphic Designer, Acme", """<form action=/sent method=post><label for=fn>Full name *</label><input id=fn required>
<label for=em>Email *</label><input id=em required><iframe src="/anchor?x=recaptcha" width=304 height=78></iframe>
<textarea name=g-recaptcha-response hidden></textarea><button>Submit</button></form>"""),
    "/anchor": "<p>I'm not a robot</p>",
    "/pay": page("Complete your application", "<p>An application fee of $25 is required.</p><label for=cc>Card number</label><input id=cc autocomplete=cc-number><button>Pay now</button>"),
    "/closed": page("Graphic Designer", "<p>This position has been filled.</p>"),
    "/wall": page("Security Check", "<p>Support ID: a6bd</p>"),
    "/restricted": page("", "<p>Access is temporarily restricted</p><p>We detected unusual activity from your device or network.</p>"),
    "/limbo": page("Acme", "<p>Please wait.</p>"),
}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def out(self, html, code=200, where=None):
        self.send_response(code)
        if where:
            self.send_header("Location", where)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html.encode())

    def do_GET(self):
        p = urlsplit(self.path).path
        self.out(PAGES[p]) if p in PAGES else self.out(page("Not found", ""), 404)

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode("utf-8", "replace")
        q = {k: v[0] for k, v in parse_qs(raw).items()}
        if self.path == "/signup":
            USERS[q["e"]] = q
            return self.out("", 303, "/wizard")
        if self.path == "/login":
            ok = USERS.get(q.get("e"), {}).get("p") == q.get("p")
            return self.out("", 303, "/wizard") if ok else self.out(PAGES["/login"].replace("<form", "<p role=alert>Wrong email or password</p><form", 1))
        POSTS.append(raw)
        self.out(page("Thank you for applying", "<p>Your application has been received. Reference 4471.</p>"))


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    home = Path(tmp.name) / "JobAutopilot"
    env = {**os.environ, "JOB_AUTOPILOT_HOME": str(home)}
    # `init` writes pointer files to the home folder, and the real ones must not move. Chrome needs the real home.
    fake = {**env, "USERPROFILE": tmp.name, "HOME": tmp.name, "PYTHONPATH": os.pathsep.join(sys.path)}
    failed = []

    def run(script, *args):
        extra = ["--headless"] if script == "sitebrowser.py" else []
        r = subprocess.run([sys.executable, str(SCRIPTS / script), *extra, *args], capture_output=True, env=fake if "init" in args else env, stdin=subprocess.DEVNULL, timeout=180)
        try:
            return json.loads(r.stdout.decode("utf-8"))
        except ValueError:
            return {"error": "no JSON", "stderr": r.stderr.decode("utf-8", "replace")[-900:]}

    def site(*args):
        return run("sitebrowser.py", *args)

    def check(name, ok, got=None):
        print(("ok    " if ok else "FAIL  ") + name)
        if not ok:
            failed.append(name)
            print("      ", json.dumps(got, ensure_ascii=False)[:900])

    def ref(st, label):
        return next((f["ref"] for f in st.get("fields", []) if label.lower() in f["label"].lower()), "?")

    try:
        run("tracker.py", "--home", str(home), "init")
        run("tracker.py", "kv", "Profile", "--json", '{"Full name":"Test Person","Email":"test@example.com"}')
        run("tracker.py", "job-add", "--json", json.dumps([{"Company": "Acme", "Role": f"Graphic Designer {w}".strip(), "Link": f"{base}/job?n={len(w)}{w}", "Match": 60, "Fit": "Stretch", "Gaps": "print"}
                                                         for w in ("", "II", "III", "IV")]))
        run("tracker.py", "approve", "JOB-0001", "JOB-0003", "JOB-0004")
        cv = home / "docs" / "Resume.pdf"
        cv.parent.mkdir(parents=True, exist_ok=True)
        cv.write_bytes(b"%PDF-1.4 test")

        started = site("start")
        if not started.get("ok"):
            sys.exit(f"The helper window did not start: {started}")
        st = site("open", f"https://www.linkedin.com/safety/go/?url={base.replace(':', '%3A').replace('/', '%2F')}%2Fjob")
        check("LinkedIn link -> cookies refused -> Apply in a new tab -> form", st.get("kind") == "form" and "cookies: Reject all" in st.get("steps", []), st)
        check("LinkedIn itself is refused", "only opened in the person" in site("open", "https://www.linkedin.com/jobs/view/1/").get("error", ""))
        check("careers page -> right posting -> form", site("open", f"{base}/careers", "--title", "Graphic Designer").get("kind") == "form")

        st = site("open", f"{base}/framed")
        check("form inside a frame", st.get("kind") == "form" and len(st["fields"]) >= 7, st)
        res = site("fill", "--json", json.dumps([{"ref": ref(st, "Full name"), "value": "Test Person"}, {"ref": ref(st, "Email"), "value": "test@example.com"},
                                                 {"ref": ref(st, "Country"), "value": "Nepal"}, {"ref": ref(st, "visa"), "value": "No"},
                                                 {"ref": ref(st, "Figma"), "value": "6+ years"}, {"ref": ref(st, "Social"), "value": "123-45-6789"}]))
        check("fills text, select, radio and custom dropdown", len(res.get("filled", [])) == 5, res)
        check("refuses the ID number", [p["field"] for p in res.get("problems", [])] == ["Social Security Number"], res)
        check("knows the resume is still missing", [x.split()[0] for x in res.get("still_required", [])] == ["Resume"], res)
        check("not checked today: not sent, whatever is said", all("Not checked today" in site("submit", "--job", "JOB-0001", *x).get("error", "") for x in ((), ("--person-said-apply",))) and not POSTS)
        run("postcheck.py", "JOB-0001", "JOB-0003", "JOB-0004")
        memo = home / "cache" / "postcheck.json"
        real = json.loads(memo.read_text(encoding="utf-8"))
        for verdict in ("closed", "late", "scam?"):
            memo.write_text(json.dumps({**real, "JOB-0001": {**real["JOB-0001"], "verdict": verdict}}), encoding="utf-8")
            check(f"{verdict}: not sent", verdict in site("submit", "--job", "JOB-0001").get("error", "") and not POSTS)
        check("unless the person names it", "still_required" in site("submit", "--job", "JOB-0001", "--person-said-apply"))
        memo.write_text(json.dumps(real), encoding="utf-8")
        check("will not submit with gaps", "still_required" in site("submit", "--job", "JOB-0001"))
        check("uploads through a hidden box", site("upload", "--file", str(cv)).get("ok") is True)
        check("click cannot send", "submit --job" in site("click", "Submit application").get("error", ""))
        check("unapproved job is refused", "not approved" in site("submit", "--job", "JOB-0002").get("error", ""))
        res = site("submit", "--job", "JOB-0001")
        check("submits and reads the confirmation", res.get("result") == "confirmed" and "received" in res.get("confirmation", "").lower() and len(POSTS) == 1, res)
        site("open", f"{base}/form")
        check("never sends the same job twice", "already sent" in site("submit", "--job", "JOB-0001").get("error", "") and len(POSTS) == 1)

        st = site("open", f"{base}/choose")
        check("chooses Apply Manually -> login", st.get("kind") == "login", st)
        check("no saved account -> says so", "No saved account" in site("signin").get("error", ""))
        check("no account without permission", "not switched on" in site("signup").get("error", ""))
        run("tracker.py", "kv", "Preferences", "--json", '{"Create accounts":"yes"}')
        res = site("signup")
        made = USERS.get("test@example.com", {})
        check("creates the account and carries on", res.get("account_created") == "127.0.0.1" and res.get("kind") == "form", res)
        check("strong matching password, terms yes, marketing no", len(made.get("p", "")) >= 16 and made["p"] == made["q"] and "t" in made and "m" not in made)
        files = [f for f in home.rglob("*") if f.is_file() and "browser-profile" not in f.parts]
        check("password never printed or written to the data folder", made.get("p", "x") not in json.dumps(res) and
              not any(made.get("p", "x").encode() in f.read_bytes() for f in files))
        st = res
        site("fill", "--json", json.dumps([{"ref": ref(st, "Phone"), "value": "+977 9800000000"}]))
        res = site("next")
        check("web-component form, then Next -> review", res.get("kind") == "review", res)
        res = site("submit", "--job", "JOB-0003")
        check("no confirmation -> unconfirmed, not applied", res.get("result") == "unconfirmed", res)
        site("open", f"{base}/login")
        res = site("signin")
        check("signs in with the saved account", res.get("signed_in") is True and res.get("kind") == "form", res)
        USERS["test@example.com"]["p"] = "changed"
        site("open", f"{base}/login")
        check("wrong password: one try", "did not accept" in site("signin").get("error", ""))
        check("then stops, so no lockout", "Not trying again" in site("signin").get("error", ""))

        st = site("open", f"{base}/captcha-form")
        site("fill", "--json", json.dumps([{"ref": ref(st, "Full name"), "value": "Test Person"}, {"ref": ref(st, "Email"), "value": "test@example.com"}]))
        res = site("submit", "--job", "JOB-0004")
        check("captcha: filled, then asks for one click, sends nothing", "One click" in res.get("ask", "") and len(POSTS) == 1, res)
        check("wait gives up cleanly", site("wait", "--timeout", "3").get("done_waiting") is False)
        st = site("open", f"{base}/pay")
        check("payment page stops", st.get("kind") == "payment" and "error" in site("click", "Pay now"), st)
        check("security check page -> one click for the person", site("open", f"{base}/wall").get("kind") == "captcha")
        check("refused window -> own browser", site("open", f"{base}/restricted").get("kind") == "denied")
        check("closed job", site("open", f"{base}/closed").get("kind") == "closed")
        check("missing page", site("open", f"{base}/nothing").get("kind") == "closed")
        site("open", f"{base}/login")
        got = {}
        waiting = threading.Thread(target=lambda: got.update(site("wait", "--timeout", "60")))
        waiting.start()
        waiting.join(5)  # let it start watching the page
        site("stop")
        waiting.join(60)
        check("window closed by the person -> plain message", "window was closed" in got.get("error", ""), got)
        jobs = run("tracker.py", "jobs", "--full")["jobs"]
        check("tracker keeps Fit and Gaps", jobs[0].get("Fit") == "Stretch" and jobs[0].get("Gaps") == "print", jobs[0])
    finally:
        site("stop")
        run("accounts.py", "remove", "127.0.0.1")
        srv.shutdown()
        tmp.cleanup()
    print(f"\n{'All passed' if not failed else str(len(failed)) + ' failed'}")
    sys.exit(bool(failed))


if __name__ == "__main__":
    main()
