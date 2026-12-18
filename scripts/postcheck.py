#!/usr/bin/env python3
"""Is this job real and still open? Checked before anyone spends an evening on it.

    postcheck.py JOB-0001 [JOB-0002 ...]     verdict and reasons for tracked jobs

    closed   the company's own board no longer lists it, the page says so, or the deadline has passed
    scam?    the posting asks for things real employers don't ask for
    late     still up, but probably near the end: interviews under way, or over 45 days old and not on a live company board
    check    old, always open, or not seen on the company's own site: worth a look before applying
    ok       listed by the company itself today, nothing odd in the text

It reads public pages and the saved posting only. A verdict is a reason to look, not proof.
The last verdict is kept for a day: `sitebrowser.py submit` refuses a job that has none, or is closed, scam? or late.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jobsearch as S  # noqa: E402
import tracker as T  # noqa: E402

OLD_DAYS, LATE_DAYS = 30, 45
FRESH_HOURS = 24
STOP = ("closed", "scam?", "late", "not open")  # not sent without the person saying so for that job
# (what to tell the person, pattern, strong?). One strong sign, or two weaker ones, is enough to stop.
SCAM = [
    ("asks you to pay (training, kit, a fee or a deposit)", r"\b(?:pay|send|transfer|deposit)\b[^.\n]{0,40}\b(?:registration|training|processing|application|onboarding|starter kit|visa|background check)\b[^.\n]{0,15}\b(?:fees?|charges?|deposit)\b|\brefundable (?:deposit|fee)\b", True),
    ("sends a cheque to buy equipment with", r"\b(?:mail|send|issue|receive|deposit|get)\b[^.\n]{0,30}(?<!background )\b(?:check|cheque)\b(?! out)[^.\n]{0,60}\b(?:purchase|buy)\b[^.\n]{0,40}\b(?:equipment|laptop|supplies|software)\b", True),
    ("asks for bank or ID details up front", r"\b(?:send|provide|submit|share|email|reply with|give)\b[^.\n]{0,40}\byour (?:\w+ ){0,2}(?:bank (?:account )?(?:details|information|number)|social security number|ssn|passport (?:number|copy|scan)|national id|credit card (?:details|number|information))\b", True),
    ("moves money or parcels through you", r"\b(?:forward|reship|repackage)\b[^.\n]{0,30}\b(?:packages|parcels)\b[^.\n]{0,40}\b(?:home|your (?:address|house|door))\b|\breshipping (?:agent|clerk|coordinator)\b|\b(?:receive|process) (?:payments|funds|transfers)\b[^.\n]{0,40}\byour (?:own |personal )?(?:bank )?account\b", True),
    ("pays per small online task, or in crypto", r"\b(?:complete|finish) (?:simple|easy|daily|online) tasks\b|\b(?:like|rate|review|boost|optimi[sz]e) (?:products|videos|apps|hotels)\b[^.\n]{0,40}\b(?:earn|commission|paid per)\b|\bpaid in (?:usdt|bitcoin|crypto\w*)\b", True),
    ("talks only on a chat app", r"\b(?:contact|message|text|reach|add|write to|interview)\b[^.\n]{0,50}\b(?:telegram|whatsapp|signal app|wechat)\b", False),
    ("uses a free email address instead of the company's", r"\b[\w.+-]+@(?:gmail|yahoo|hotmail|outlook|proton(?:mail)?|aol|icloud)\.[a-z.]+\b", False),
    ("promises money for no experience", r"\bno experience (?:needed|required|necessary)\b[^\n]{0,120}[$\u20ac\u00a3]\s?\d|\bearn (?:up to )?[$\u20ac\u00a3]\s?[\d,]+ (?:a|per) (?:day|week)\b", False),
    ("skips the interview", r"\bno interview\b|\b(?:immediate|instant) (?:hire|start|hiring)\b[^.\n]{0,40}\b(?:guaranteed|no interview)\b", False),
]
# Real companies warn about exactly these things, pay for them themselves, or ask for papers once you are hired.
ABOUT_FRAUD = re.compile(r"\b(?:beware|fraud\w*|impersonat\w*)\b|(?<!not a )\bscam(?:s|mers?)?\b", re.I)
WARNING = re.compile(ABOUT_FRAUD.pattern + r"|\b(?:never|not|won['\u2019]?t|don['\u2019]?t|doesn['\u2019]?t)\b[^.\n]{0,30}\b(?:ask|request|require|charge|contact|message|demand|need to pay|have to pay)|"
                     r"\b(?:we|we['\u2019]ll|we will|company|employer) (?:\w+ )?(?:pays?|covers?|reimburses?)\b|\b(?:after (?:an|the|your) offer|once hired|when you join)\b", re.I)
CLOSED = re.compile(r"\bno longer (?:accepting (?:new )?(?:applications|applicants|candidates)|available|open|active|listed|posted)\b|\b(?:position|job|role|vacancy) (?:has been|was|is now|is already) (?:filled|closed)\b|\b(?:job|posting|role|vacancy|position) (?:has |is )(?:now )?(?:closed|expired)\b|"
                    r"\bapplications?(?: for this \w+)? (?:are|is|have) (?:now )?closed\b|\bthis job (?:is not|isn['\u2019]?t) available\b", re.I)
# Words about where the hiring stands now. "The final interview is with our CEO" only describes the steps, so it must not match.
LATE = re.compile(r"\binterviews? (?:are |have |is )?(?:already |now |currently )?(?:underway|under way|in progress|begun|started)\b|\bcurrently interviewing\b|\bin (?:the |our )?(?:final|last|late) stages? of (?:the |our |this )?(?:hiring|recruit\w*|interview\w*|selection|process)|"
                  r"\b(?:no longer|not) (?:currently |actively )?(?:reviewing|considering|accepting) (?:new |any |further )?(?:applications|applicants|candidates)|\b(?:hiring|recruitment|role|position|posting) (?:is |has been )?(?:currently )?(?:on hold|paused)\b|"
                  r"\bshortlist(?:ing)? (?:is |has been )?(?:complete|completed|finali[sz]ed)\b|\b(?:offer|candidate) has been (?:extended|selected|chosen)\b", re.I)
# "Open until the position is filled", "no CVs from agencies", "if an offer is extended": rules and plans, not news.
NOT_NEWS = re.compile(r"\b(?:until|till|once|if|when|whenever|after|unless|before|agenc(?:y|ies)|recruiters|third[- ]part(?:y|ies)|sponsorship|visa)\b", re.I)
MON = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?"
MONTHS = {m: i for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1)}
DEADLINE = re.compile(r"\b(?:apply (?:by|before|until)|application deadline|deadline(?: for applications| to apply)?|closing date|applications? (?:will )?(?:close|due|accepted until|must be (?:received|submitted) by)|"
                      r"clos(?:es|ing) on|open until)\b[^\n.]{0,30}?\n?[^\n.]{0,12}?(?:(?P<iso>\d{4}-\d{2}-\d{2})|(?P<n1>\d{1,2})[./-](?P<n2>\d{1,2})[./-](?P<y3>\d{4})|"
                      r"\b(?P<d1>\d{1,2})(?:st|nd|rd|th)?(?: of)? (?P<m1>" + MON + r")(?:,? (?P<y1>\d{4}))?|\b(?P<m2>" + MON + r") (?P<d2>\d{1,2})(?:st|nd|rd|th)?\b(?:,? (?P<y2>\d{4}))?)", re.I)
EVERGREEN = re.compile(r"\b(?:talent (?:pool|community|network|pipeline)|future (?:openings|opportunities|roles)|general application|spontaneous application|always (?:looking|hiring)|"
                       r"evergreen|no (?:current|specific|immediate) (?:opening|vacancy)|anticipated need)\b", re.I)


def sentences(text):
    return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z])|\n+", text or "") if x.strip()]


def scam_signs(text):
    """[(sign, strong, the words)] read sentence by sentence, skipping the company's own fraud warnings."""
    found, parts = [], sentences(text)
    for sign, pat, strong in SCAM:
        for i, s in enumerate(parts):
            m = re.search(pat, s, re.I)
            # "Beware of fraud. They may ask you to pay a fee.": the warning can sit one sentence earlier.
            if m and not WARNING.search(s) and not (i and ABOUT_FRAUD.search(parts[i - 1])):
                found.append((sign, strong, " ".join(m.group(0).split())[:110]))
                break
    return found


def says(pattern, text):
    """The words that say it as news about this job, or ''."""
    for s in sentences(text):
        m = pattern.search(s)
        if m and not NOT_NEWS.search(s):
            return " ".join(m.group(0).split())
    return ""


def day(value):
    m = re.search(r"\d{4}-\d{2}-\d{2}", str(value or ""))
    try:
        return datetime.strptime(m.group(0), "%Y-%m-%d") if m else None
    except ValueError:
        return None


def deadline(text, today=None):
    """The last day to apply as a list: empty when none is named, two days when 05/12 could be read either way.
    No year given: the one nearest to today."""
    today = today or datetime.now()
    m = DEADLINE.search(text or "")
    if not m:
        return []
    if m["iso"]:
        return [d for d in [day(m["iso"])] if d]
    if m["n1"]:
        x, y = int(m["n1"]), int(m["n2"])
        tries = {(int(m["y3"]), y, x), (int(m["y3"]), x, y)}
    else:
        month, d, year = MONTHS[(m["m1"] or m["m2"])[:3].lower()], int(m["d1"] or m["d2"]), m["y1"] or m["y2"]
        tries = {(y, month, d) for y in ([int(year)] if year else (today.year - 1, today.year, today.year + 1))}
    found = []
    for t in tries:
        try:
            found.append(datetime(*t))
        except ValueError:
            pass
    return sorted(found) if m["n1"] else sorted(found, key=lambda d: abs((d - today).days))[:1]


def page_dates(raw):
    """(posted, last day) from the job data sites put in the page for search engines."""
    def get(key):
        m = re.search(rf'"{key}"\s*:\s*"([^"]+)"', raw or "")
        return day(m.group(1)) if m else None
    return (get("datePosted"), get("validThrough")) if "JobPosting" in (raw or "") else (None, None)


def memory(home):
    return Path(T.paths(home)["cache"]) / "postcheck.json"


def remembered(home):
    try:
        return json.loads(memory(home).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}  # missing or cut off half-way: check again


def last(home, job):
    """The verdict from the past day for this job and link, or None."""
    got = remembered(home).get(str(job.get("ID")))
    if not got or got["link"] != str(job.get("Link") or "") or (datetime.now() - datetime.strptime(got["time"], "%Y-%m-%d %H:%M")).total_seconds() > FRESH_HOURS * 3600:
        return None
    return got


def on_board(job, board, listed):
    """The job as the company's public board lists it. False: gone. None: the board can't settle it."""
    if not listed:
        return None  # no answer, or an empty one from a wrong token: no proof
    link = str(job.get("Link") or "")
    hit = next((x for x in listed if T.clean_url(x["link"]) == T.clean_url(link)), None) or next((x for x in listed if S.job_ids(x["link"]) & S.job_ids(link)), None)
    if hit:
        return hit
    own = S.detect(link, fetch=False)
    if own.get("ats") == board["ats"] and str(own.get("token", "")).lower() == board["token"].lower():
        # The link is on this very board and the board doesn't list it. A same-named job in another city is another job.
        return False if len(listed) < S.BOARD_LIMIT.get(board["ats"], 10 ** 6) else None
    return next((x for x in listed if S.same_role(x["role"], job["Role"])), None)


def board_jobs(board, company, seen):
    """Everything on the board now, asked once per run and never from the search's cache."""
    key = (board.get("ats"), str(board.get("token") or "").lower())
    if key not in seen:
        try:
            seen[key] = S.ATS_FETCH[key[0]](board["token"], company, None) if key[0] in S.ATS_FETCH and key[1] else []
        except Exception:
            seen[key] = []
    return seen[key]


def check(home, job, companies, seen_boards, rules=None):
    reasons, soft, late = [], [], []
    closed = seen = False
    saved, today_text, raw, listed_on = T.read_posting(home, job), "", "", None
    link = S.apply_target(str(job.get("Link") or ""))["url"] if job.get("Link") else ""
    host = (urllib.parse.urlsplit(link).hostname or "").lower()
    middleman = bool(S.AGGREGATORS.search(host + ".") or S.WRAPPERS.search(host)) if host else True
    board = S.detect(link, fetch=False) if link else {"ats": "other"}
    if board["ats"] == "other":
        row = next((c for c in companies if str(c.get("Company", "")).lower() == str(job["Company"]).lower()), {})
        board = {"ats": str(row.get("ATS") or "").lower(), "token": str(row.get("Board token") or "")}
    if middleman and host and (board.get("ats") in ("", "other", None) or not board.get("token")):
        ats, token, listed_now = S.guess_board(job["Company"], None, {})  # a feed link: try the company's own board by name
        if ats:
            board = {"ats": ats, "token": token}
            seen_boards[(ats, token.lower())] = listed_now
    listed = on_board({**job, "Link": link}, board, board_jobs(board, job["Company"], seen_boards))
    if listed:
        seen, today_text, listed_on = True, listed["description_untrusted"], day(listed.get("posted"))
        reasons.append("On the company's own job board today.")
    elif listed is False:
        closed = True
        reasons.append("The company's own job board no longer lists it.")
    elif link and not middleman:
        page = S.fetch_page(link, chars=S.DESC_LIMIT, keep_raw=True)
        text, raw, status = page.get("text_untrusted", ""), page.get("raw", ""), page.get("status") or 200
        role = S.words(job["Role"]) - S.STOP
        named = role <= S.words(text)
        moved = bool(S.job_ids(link)) and not S.job_ids(link) & S.job_ids(page.get("final_url") or link)
        if not page.get("blocked") and (status in (404, 410) or says(CLOSED, text[:6000])):
            closed = True
            reasons.append("The job page is gone or says it is closed.")
        elif page.get("blocked") or page.get("error") or status >= 400 or len(text) < 400:
            reasons.append("The job page could not be read from here; open it in the browser.")
        elif moved and not named:
            closed = True
            reasons.append("The link now leads to another page that doesn't mention this job.")
        else:
            today_text = text
            seen = named and not moved
            reasons.append("The job page is up." if seen else "The link now leads to another page; look whether the job is still there." if moved else "The page doesn't name this role; look whether it is the right one.")
    else:
        reasons.append("Only seen on a job board, not on the company's own site.")
    # Today's text decides about dates and stages. The saved copy may be weeks old.
    posting = today_text or saved
    signs = scam_signs(f"{saved}\n{today_text}")
    worry = [f"It {s}: \"{q}\"" for s, _, q in signs]
    scam = any(strong for _, strong, _ in signs) or len(signs) >= 2
    posted, until = page_dates(raw)
    posted = day(job.get("Posted")) or listed_on or posted
    age = (datetime.now() - posted).days if posted else None
    ends = deadline(posting)
    over = [(datetime.now() - d).days >= 1 for d in ends]
    if ends and all(over):
        closed = True
        reasons.append(f"The last day to apply was {ends[-1]:%d %B %Y}.")
    elif any(over):
        soft.append(f"The last day to apply is {' or '.join(f'{d:%d %B %Y}' for d in ends)}, depending on how the date is read.")
    elif not ends and until and (datetime.now() - until).days >= 1:
        late.append(f"The page's own data says it ran until {until:%d %B %Y}.")
    words = says(LATE, posting)
    if words:
        late.append(f"They say: \"{words}\".")
    if age is not None and age > LATE_DAYS:
        # Large companies keep real openings listed for months: on their live board, age is worth saying but not worth stopping for.
        (soft if listed else late).append(f"Posted {age} days ago, so they may be close to choosing someone.")
    elif age is not None and age > OLD_DAYS:
        soft.append(f"Posted {age} days ago.")
    if EVERGREEN.search(posting):
        soft.append("Reads like a standing advert for a talent pool, not one open position.")
    if not posting.strip():
        soft.append("The posting text could not be read, so its wording was not checked.")
    # Where they hire: the company's own board knows best ("Brazil - Remote"), then the row, then the text.
    barred = None
    if rules and rules.get("allowed"):
        where = (listed or {}).get("location") if listed else ""
        barred = S.eligibility({"location": where or str(job.get("Location") or ""), "mode": "remote" if "remote" in f"{where} {job.get('Mode')}".lower() else str(job.get("Mode") or ""),
                                "description_untrusted": posting}, rules)
        if barred:
            reasons.insert(0, barred[0].upper() + barred[1:] + ".")
    verdict = "scam?" if scam else "closed" if closed else "not open" if barred else "late" if late else "check" if worry or soft or not seen else "ok"
    return {"job": job["ID"], "company": job["Company"], "role": job["Role"], "verdict": verdict, "reasons": worry + reasons + late + soft}


def main():
    p = argparse.ArgumentParser(description="job-autopilot posting check")
    p.add_argument("--home")
    p.add_argument("jobs", nargs="+")
    a = p.parse_args()
    home = T.resolve_home(a.home)
    wb, _ = T.load(home)
    want = {j.upper() for j in a.jobs}
    jobs = [d for d in T.rows(wb["Jobs"]) if str(d.get("ID")).upper() in want]
    companies, boards = T.rows(wb["Companies"]), {}
    rules = S.rules_from(T.kv_dict(wb["Preferences"]), T.kv_dict(wb["Profile"]))

    def safe(j):
        try:
            return check(home, j, companies, boards, rules)
        except Exception as e:  # one odd page must not stop the others
            return {"job": j["ID"], "company": j["Company"], "role": j["Role"], "verdict": "check", "reasons": [f"Could not be checked ({type(e).__name__}); open it in the browser."]}
    with ThreadPoolExecutor(3) as ex:
        res = list(ex.map(lambda j: safe(j), jobs))
    f = memory(home)
    links = {j["ID"]: str(j.get("Link") or "") for j in jobs}
    new = {r["job"]: {"verdict": r["verdict"], "reasons": r["reasons"], "link": links[r["job"]], "time": T.now()} for r in res}
    f.parent.mkdir(parents=True, exist_ok=True)
    with T.WriteLock(home):
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps({**remembered(home), **new}, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, f)
    T.out({"results": res, "unknown_ids": sorted(want - {str(j["ID"]).upper() for j in jobs}),
           "next": "closed: set Status Closed. not open: they don't hire where the person may work; set Status Skipped and say where they hire. "
                   "scam?: don't draft or apply; tell the person which sign and why, they decide. "
                   "late: tell the person why; apply only if they name this job. "
                   "check: say the reason in one line next to the job and put it in Notes."})


if __name__ == "__main__":
    main()
