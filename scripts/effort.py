#!/usr/bin/env python3
"""How much work each job gets, decided in one place, so usage goes where it can win an interview.

    effort.py plan [JOB-0001 ...] [--ahead]     what to do now: the level of each approved job, why, and its limits; the rest is on hold
                                                (--ahead: scheduled runs, the best few jobs before they are approved)
    effort.py form JOB-0001 --letter yes|optional|no [--long 2]   what a form read in the browser asks for (jobsearch.py fields --job saves it itself)
    effort.py done JOB-0001 [...]               drafts are finished and checked: written to the Prepared column
    effort.py levels                            what each level means

Levels: Full, Standard, Light. The person's own choice in Jobs > Effort always wins.
company.py asks here before it reads anything, so a job on hold costs nothing and a level cannot be overspent.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tracker as T  # noqa: E402

# `limit` = characters company.py may show for one company (4 characters are about one token).
LEVELS = {
    "Full": {"for": "a strong match, worth the most care", "limit": 60000, "pages": 8, "chars": 3000, "place_chars": 2500, "also_chars": 9000, "links": 25, "searches": 3,
             "letter": "full: the story plan, three openings, 3 samples", "review": "always"},
    "Standard": {"for": "a good match", "limit": 24000, "pages": 5, "chars": 1800, "place_chars": 1000, "also_chars": 4000, "links": 8, "searches": 1,
                 "letter": "standard: one story, one company detail, one opening, 1 sample", "review": "only if flagged"},
    "Light": {"for": "a long shot, or a form that asks for no writing", "limit": 0, "pages": 0, "chars": 0, "place_chars": 0, "also_chars": 0, "links": 0, "searches": 0,
              "letter": "short: 100 to 150 words from the posting", "review": "none"},
}
RANK = {"Light": 0, "Standard": 1, "Full": 2}
OPEN = ("Shortlisted", "Ready", "Needs you")  # not sent yet
TALKING = ("Interview", "Offer")
LETTER = re.compile(r"cover(?:ing)? ?letter|letter of (?:motivation|interest)|motivation(?:al)? letter|anschreiben|motivationsschreiben|lettre de motivation|carta de presentaci", re.I)
SPARE = re.compile(r"anything else|additional (?:information|comments|notes)|other comments|further information|\baddress\b|how did you hear", re.I)


def level_name(v):
    """Full, Standard or Light, however it was typed; None for anything else."""
    return next((n for n in LEVELS if n.lower() == " ".join(str(v or "").split()).lower()), None)


def number(prefs, field, default):
    m = re.search(r"\d+", str(prefs.get(field, "")))
    return int(m.group()) if m else default


def match_of(job):
    return job.get("Match") if isinstance(job.get("Match"), (int, float)) else None


def always(prefs):
    return str(prefs.get("Cover letters", "")).strip().lower() == "always"


# ---------------------------------------------------------------- remembered beside the tracker

def cache(home, name):
    return Path(T.paths(home)["cache"]) / name


def load_json(f):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_json(f, data):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def asks_for(fields):
    """Does this form want writing? From the fields the extractor found."""
    letters = [f for f in fields if LETTER.search(str(f.get("label", "")))]
    long = [f for f in fields if f.get("type") == "textarea" and f not in letters and (f.get("required") or not SPARE.search(str(f.get("label", ""))))]
    return {"letter": "yes" if any(f.get("required") for f in letters) else "optional" if letters else "no", "long": len(long)}


def save_form(home, jid, form):  # one file per job: form-scouts run side by side
    save_json(cache(home, f"form-{jid.upper()}.json"), {**form, "read": T.now("%Y-%m-%d")})


# ---------------------------------------------------------------- the decision

def decide(job, prefs, form):
    """(level, why) for one job by itself, before the daily limit on Full."""
    chosen = level_name(job.get("Effort"))
    if chosen:
        return chosen, "you chose it"
    if job.get("Status") in TALKING:
        return "Full", "you have an interview"
    match, full, least = match_of(job), number(prefs, "Full effort from", 85), number(prefs, "Minimum match", 70)
    if form.get("letter") == "no" and not form.get("long") and not always(prefs):
        return "Light", "the form asks for no letter and no long answer"
    if job.get("Fit") == "Stretch":
        level, why = "Standard", "a stretch: the letter has to deal with what is missing"
    elif match is None:
        level, why = "Standard", "no match score"
    elif match >= full:
        level, why = "Full", f"match {match:g}, {full} or more"
    elif match >= least:
        level, why = "Standard", f"match {match:g}"
    else:
        level, why = "Light", f"match {match:g}, under {least}"
    top = level_name(prefs.get("Highest effort")) or "Full"
    return (top, f"{why}; Preferences stop at {top}") if RANK[level] > RANK[top] else (level, why)


def on_hold(home, job):
    """Why nothing is spent on this job yet, or ''."""
    import postcheck
    if job["Status"] in TALKING:
        return ""
    if job.get("Approve") != "Yes":
        return "not approved yet"
    seen = postcheck.last(home, job) or {}
    if seen.get("verdict") in postcheck.STOP and (seen["verdict"] == "closed" or not level_name(job.get("Effort"))):  # late or scam?: their own choice of effort says go on
        return f"{seen['verdict']}: {'; '.join(map(str, seen.get('reasons', [])[:2]))}"
    return ""


def look(home, wb, ahead=False):
    """Every open job: {id: {level, why, hold, prepared, job, form}}. The same answer wherever it is asked."""
    prefs, record, today = T.kv_dict(wb["Preferences"]), load_json(cache(home, "effort.json")), T.now("%Y-%m-%d")
    out = {}
    for j in T.rows(wb["Jobs"]):
        jid, status = str(j.get("ID", "")).upper(), T.status_of(j.get("Status"))
        if status not in OPEN + TALKING:
            continue
        j, form = {**j, "Status": status}, load_json(cache(home, f"form-{jid}.json"))
        level, why = decide(j, prefs, form)
        prepared = level_name(j.get("Prepared")) or record.get(jid, {}).get("level")
        if prepared and level_name(j.get("Effort")) and RANK[level] > RANK[prepared]:
            prepared = None  # they raised it after it was done
        out[jid] = {"level": level, "why": why, "hold": on_hold(home, j), "prepared": prepared, "job": j, "form": form}

    def strong(x):
        return -(match_of(x["job"]) or 0), x["job"]["ID"]

    if ahead:  # a scheduled run: the best few, so there is something to approve in the morning
        waiting = [x for x in out.values() if x["hold"] == "not approved yet"]
        room = number(prefs, "Prepare ahead", 3) - sum(1 for x in waiting if x["prepared"])
        good = [x for x in waiting if not x["prepared"] and x["job"].get("Fit") != "Stretch" and (match_of(x["job"]) or 0) >= number(prefs, "Minimum match", 70)]
        for x in sorted(good, key=strong)[:max(0, room)]:
            x["hold"], x["ahead"] = "", True
    # Full goes to the best few a day. The person's own choices and interviews don't count towards it.
    cap = number(prefs, "Full effort jobs per day", 3)
    free = cap - sum(1 for d in record.values() if d.get("date") == today and d.get("level") == "Full" and d.get("auto"))
    for x in sorted(out.values(), key=strong):
        if x["level"] == "Full" and not level_name(x["job"].get("Effort")) and x["job"]["Status"] in OPEN and not x["prepared"] and not x["hold"]:
            if free > 0:
                free -= 1
            else:
                x["level"], x["why"] = "Standard", f"{x['why']}, but today's {cap} Full jobs are better matches"
    return out


def allowance(home, wb, company, jid=None, ahead=False):
    """What company.py may spend on a company: the highest level among its jobs. {"hold": why} = nothing."""
    if not jid:
        return {"level": "Full", **LEVELS["Full"]}  # asked about by name: the person wants to know
    jobs = [x for x in look(home, wb, ahead).values() if str(x["job"].get("Company", "")).lower() == company.lower()]
    go = [x for x in jobs if not x["hold"]]
    if not go:
        mine = next((x for x in jobs if str(x["job"]["ID"]).upper() == jid.upper()), None)
        return {"hold": mine["hold"] if mine else "it is not an open job any more"}
    level = max((x["level"] for x in go), key=RANK.get)
    return {"level": level, **LEVELS[level]}


def letter_for(x, prefs):
    """What gets written for this job."""
    want = "yes" if always(prefs) else x["form"].get("letter", "unknown")
    if x["job"]["Status"] in TALKING or (want == "optional" and x["level"] == "Light"):
        return "none"
    if want == "no":
        return "no letter, only the long answers" if x["form"].get("long") else "none"
    return LEVELS[x["level"]]["letter"] + (" (only if the form takes one; it is not read yet)" if want == "unknown" else "")


def plan(home, wb, ids, ahead):
    import company as C
    jobs, prefs, ids = look(home, wb, ahead), T.kv_dict(wb["Preferences"]), [i.upper() for i in ids]
    now, hold, ready = [], [], []
    for jid, x in jobs.items():
        j = x["job"]
        if ids and jid not in ids:
            continue
        row = {"job": jid, "company": j.get("Company"), "role": j.get("Role"), "match": j.get("Match"), "level": x["level"], "why": x["why"]}
        if x["hold"]:
            hold.append({**row, "hold": x["hold"]})
        elif x["prepared"] and j["Status"] in OPEN:
            ready.append(jid)
        else:
            lv, letter = LEVELS[x["level"]], letter_for(x, prefs)
            research = ({"do": "none", "why": "Light effort"} if not lv["limit"] else
                        {"do": "none", "why": "nothing to write"} if letter == "none" and j["Status"] in OPEN and not level_name(j.get("Effort")) else
                        C.research_state(home, str(j["Company"]), x["level"]))
            now.append({**row, "research": research, "letter": letter, "long_answers": x["form"].get("long", "unknown"), "review": lv["review"] if letter != "none" else "none",
                        **({"form": "not read yet: read it first, then plan again"} if not x["form"] and j["Status"] in OPEN else {}),
                        **({"before_approval": True} if x.get("ahead") else {})})
    now.sort(key=lambda r: (-RANK[r["level"]], -(r["match"] if isinstance(r["match"], (int, float)) else 0)))
    odd = [f"{jid}: {x['job']['Effort']}" for jid, x in jobs.items() if x["job"].get("Effort") and not level_name(x["job"]["Effort"])]
    gone = [i for i in ids if i not in jobs]
    T.out({"prepare_now": now, "on_hold": hold, "prepared": ready, "count": {n: sum(r["level"] == n for r in now) for n in LEVELS},
           **({"unknown_effort": odd, "say": "Effort takes Full, Standard or Light. These were ignored."} if odd else {}),
           **({"not_open": gone} if gone else {}),
           "next": "references/effort.md, 'Prepare'." if now else "Nothing to prepare." + (" Show the jobs on hold and ask which ones they want." if hold else "")})


def done(home, wb, ids):
    jobs, f = look(home, wb, ahead=True), cache(home, "effort.json")
    rec, made = load_json(f), []
    for jid in (i.upper() for i in ids):
        if jid not in jobs:
            T.out({"error": f"{jid} is not an open job"}, 1)
        x = jobs[jid]
        if not x["prepared"]:
            rec[jid] = {"level": x["level"], "date": T.now("%Y-%m-%d"), "auto": not level_name(x["job"].get("Effort"))}
            made.append({"job": jid, "prepared": x["level"]})
    save_json(f, rec)
    with T.WriteLock(home):
        for r in made:
            T._mutate(home, {"cmd": "job-set", "id": r["job"], "data": {"Prepared": r["prepared"]}})
    T.out({"ok": True, "jobs": made})


def main():
    p = argparse.ArgumentParser(description="job-autopilot effort levels")
    p.add_argument("--home")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan"); s.add_argument("jobs", nargs="*"); s.add_argument("--ahead", action="store_true")
    s = sub.add_parser("form"); s.add_argument("job"); s.add_argument("--letter", choices=["yes", "optional", "no"], required=True); s.add_argument("--long", type=int, default=0)
    s = sub.add_parser("done"); s.add_argument("jobs", nargs="+")
    sub.add_parser("levels")
    a = p.parse_args()
    if a.cmd == "levels":
        T.out({n: {k: v[k] for k in ("for", "limit", "pages", "searches", "letter", "review")} for n, v in LEVELS.items()})
    home = T.resolve_home(a.home)
    wb, _ = T.load(home)
    if a.cmd == "plan":
        plan(home, wb, a.jobs, a.ahead)
    elif a.cmd == "form":
        save_form(home, a.job, {"letter": a.letter, "long": a.long})
        T.out({"ok": True, "job": a.job.upper(), "letter": a.letter, "long": a.long})
    elif a.cmd == "done":
        done(home, wb, a.jobs)


if __name__ == "__main__":
    main()
