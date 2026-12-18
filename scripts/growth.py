#!/usr/bin/env python3
"""What to work on, judged from the jobs the person really applied to.

    growth.py due                     is a review worth doing now? (new applications since the last one)
    growth.py report [--all]          evidence: what the postings ask for against the data, the CV and the portfolio
                [--resume-text @f]    CV text, when this script cannot read the file itself
    growth.py replies                 what gets an answer: by kind of role, source, match, with or without a letter
    growth.py done                    remember that a review was given

It counts; it does not advise. Claude reads the evidence, the CV and the portfolio, and writes the advice
(skills/job-autopilot/references/growth-review.md). Three kinds of gap, because the fix is different:

    say_it    they have it, the CV does not mention it
    show_it   they have it, no work or story proves it
    learn_it  the postings ask, nothing in their data has it
"""
import argparse
import json
import math
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jobsearch as S  # noqa: E402
import tracker as T  # noqa: E402

SENT = ("Applied", "Unconfirmed", "Interview", "Rejected", "Offer")
SUITE = ("photoshop", "illustrator", "indesign", "after effects", "premiere")
# name, or "name|other spelling|..." (matched as whole words, any case)
TERMS = """Figma;Sketch;Adobe Creative Suite|creative cloud|adobe suite;Photoshop;Illustrator;InDesign;After Effects;Premiere Pro|premiere;Lightroom;Canva;Blender;
Cinema 4D|c4d;Webflow;Framer;WordPress;Shopify;Squarespace;HTML|html5;CSS|css3;JavaScript;TypeScript;React;Vue;Angular;Node.js|nodejs;Next.js|nextjs;Python;Java;C#;PHP;Go|golang;
Ruby;Swift;Kotlin;Flutter;SQL;PostgreSQL|postgres;MongoDB;GraphQL;REST APIs|rest api;AWS;Azure;Google Cloud|gcp;Docker;Kubernetes;Terraform;CI/CD;Git|github|gitlab;Linux;
Excel|spreadsheets;Google Sheets;Power BI;Tableau;Looker;Google Analytics|ga4;Salesforce;HubSpot;Mailchimp;Klaviyo;Jira;Confluence;Notion;Asana;Trello;Zendesk;Intercom;SAP;
QuickBooks;Xero;typography;layout;branding|brand identity|visual identity;brand guidelines|style guide|brand standards;packaging;print production|prepress|pre-press|print-ready;
illustration;motion graphics|motion design|animation;video editing;photography|photo editing;3D modelling|3d modeling|3d design|3d rendering;presentation design|pitch decks|powerpoint;
social media|instagram|tiktok;email design|email marketing|email campaigns;landing pages;display ads|ad creative|paid ads|digital ads;art direction;concept development|concepting;
storytelling;copywriting;AI design tools|generative ai|midjourney|ai tools;UX design|user experience;UI design|user interface;user research|ux research|usability testing;wireframing|wireframes;
prototyping|prototypes;design systems|design system;accessibility|wcag;information architecture;interaction design;responsive design;user flows|journey mapping;A/B testing|experimentation;
SEO;content strategy;content calendar;Google Ads|ppc;CRM;lead generation;market research;data analysis|data analytics;data visualization|dashboards;machine learning;statistics;forecasting;
budgeting;financial reporting;reconciliation|reconciliations;payroll;project management;agile|scrum;stakeholder management|stakeholders;mentoring|coaching;people management|line management|direct reports;
client presentations|client-facing|client communication;customer support|customer service;negotiation;onboarding;training;documentation;quality assurance|qa testing;unit testing|automated testing;
event planning|events;e-commerce|ecommerce;B2B;SaaS;agency experience|agency background;bilingual|multilingual;recruiting|sourcing;inventory;logistics;procurement"""
WEAK = re.compile(r"\b(responsible for|helped (?:with|to)?|worked on|assisted|involved in|duties included|participated in|tasked with|in charge of)\b", re.I)
NOISE = set("""The This That These Those We You Your Our They It As At In On For To With And Or If What Who Why How When Where About Apply Job Role Team Company Position Benefits
Requirements Responsibilities Qualifications Preferred Required Skills Experience Work Remote Hybrid Full Part Time Equal Opportunity Employer Please Must Strong Ability Senior Junior
Designer Design Manager Engineer Developer Monday Friday January February March April May June July August September October November December United States Kingdom Europe English
Bachelor Master Degree Salary Location Health Insurance Paid Description Summary Overview Nice Bonus Years Minimum Create Collaborate Develop Manage Support Ensure Maintain Lead Build""".split())


def terms():
    for raw in re.sub(r"\s*\n\s*", "", TERMS).split(";"):
        names = raw.split("|")
        yield names[0], re.compile(r"(?<![a-z0-9+#])(?:" + "|".join(re.escape(n.lower()) for n in names) + r")(?![a-z0-9+#])")


def read_cv(wb, given):
    """(text, file). Text is None when the file cannot be read here."""
    doc = next((d for d in T.rows(wb["Documents"]) if str(d.get("Kind", "")).lower() == "resume" and d.get("File")), {})
    f = Path(str(doc.get("File", "")))
    if given:
        return (Path(given[1:]).read_text(encoding="utf-8") if given.startswith("@") else given), str(f)
    try:
        if f.suffix.lower() == ".docx":
            xml = zipfile.ZipFile(f).read("word/document.xml").decode("utf-8")
            return S.plain(re.sub(r"</w:p>", "\n", re.sub(r"</w:t>\s*</w:r>\s*<w:r[^>]*>.*?<w:t[^>]*>", "", xml, flags=re.S))), str(f)
        if f.suffix.lower() in (".txt", ".md"):
            return f.read_text(encoding="utf-8"), str(f)
        if f.suffix.lower() == ".pdf":
            from pypdf import PdfReader
            return "\n".join(p.extract_text() or "" for p in PdfReader(str(f)).pages) or None, str(f)
    except Exception:
        pass
    return None, str(f) if doc else ""


def cv_facts(text, prof):
    lines = [x.strip() for x in text.splitlines() if len(x.split()) >= 5]
    bullets = [x for x in lines if re.match(r"^[\u2022\u25cf\u25aa\-*\u2013]", x)] or [x for x in lines if len(x.split()) <= 40]
    site = re.sub(r"^https?://(www\.)?|/$", "", str(prof.get("Portfolio") or "").lower())
    return {"words": len(text.split()), "points": len(bullets), "points_with_a_number": sum(bool(re.search(r"\d", re.sub(r"\b(19|20)\d\d\b", "", b))) for b in bullets),
            "weak_starts": [b[:140] for b in bullets if WEAK.search(b[:60])][:8], "portfolio_link": (site in text.lower()) if site else "no portfolio link in the profile",
            "email": bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", text))}


def state_file(home):
    return Path(home) / "cache" / "growth.json"


def last(home):
    f = state_file(home)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def due(home, wb):
    prefs = T.kv_dict(wb["Preferences"])
    every = int(re.sub(r"\D", "", str(prefs.get("Growth review after") or "")) or 5)
    jobs = [j["ID"] for j in T.rows(wb["Jobs"]) if T.status_of(j.get("Status")) in SENT]
    new = [j for j in jobs if j not in last(home).get("jobs", [])]
    return {"due": bool(every) and len(new) >= every, "new_applications": len(new), "every": every, "last_review": last(home).get("date", "never"), "applied": jobs}


def replies(jobs):
    """What gets an answer: counted per kind of role, source and match, and with or without a letter."""
    def day(v):
        try:
            return datetime.strptime(str(v)[:10], "%Y-%m-%d")
        except ValueError:
            return None
    sent = [j for j in jobs if j.get("Status") in SENT and (j["Status"] != "Rejected" or j.get("Applied") or j.get("Interviewed"))]  # a "no thanks" from the person isn't a reply
    groups, waits = {}, []
    for j in sent:
        talked = bool(j.get("Interviewed")) or j["Status"] in ("Interview", "Offer")
        answered = talked or bool(j.get("Replied")) or j["Status"] == "Rejected"
        if day(j.get("Applied")) and day(j.get("Replied")):
            waits.append((day(j["Replied"]) - day(j["Applied"])).days)
        match = j.get("Match") if isinstance(j.get("Match"), (int, float)) else None
        for group, name in (("role", j.get("Fit") or "Primary"), ("source", str(j.get("Source") or j.get("ATS") or "unknown").split(" ->")[0]),
                            ("effort", j.get("Prepared") or "not recorded"),
                            ("letter", "with a letter" if j.get("Cover letter") else "no letter"),
                            ("match", "unknown" if match is None else "80 and up" if match >= 80 else "under 80")):
            b = groups.setdefault(group, {}).setdefault(name, {"sent": 0, "answered": 0, "interviews": 0})
            b["sent"] += 1
            b["answered"] += answered
            b["interviews"] += talked
    groups["days_until_an_answer"] = {"middle": sorted(waits)[len(waits) // 2], "answers_counted": len(waits)} if waits else "no dated answers yet"
    return groups


def report(home, wb, every_job, resume):
    prof = T.kv_dict(wb["Profile"])
    all_jobs = [{**j, "Status": T.status_of(j.get("Status"))} for j in T.rows(wb["Jobs"])]
    jobs = [j for j in all_jobs if j.get("Status") in SENT or (every_job and j.get("Status") not in ("Closed", "Skipped"))]
    texts = {j["ID"]: T.read_posting(home, j).lower() for j in jobs}
    read = {k: v for k, v in texts.items() if v}
    if len(read) < 3:
        return {"error": f"Only {len(read)} of {len(jobs)} postings are saved; a pattern needs at least 3",
                "missing": [k for k, v in texts.items() if not v],
                "next": "Run `jobsearch.py posting <ID>` for the missing ones. Too few applications: use --all to include shortlisted jobs, and say so."}

    def blob(*sheets):
        return "\n".join(str(v) for s in sheets for d in T.rows(wb[s]) for v in d.values()).lower()
    years = "\n".join(str(d.get("Question")) for d in T.rows(wb["Answer Bank"])
                      if str(d.get("Question", "")).lower().startswith("years with") and re.search(r"[1-9]", str(d.get("Answer", "")))).lower()
    prof_text = "\n".join(str(v) for v in prof.values() if v).lower()
    proof = blob("Works", "Stories")
    cv, cv_path = read_cv(wb, resume)
    has = "\n".join([prof_text, years, blob("Experience", "Education", "Works", "Stories"), (cv or "").lower()])
    if sum(app in has for app in SUITE) >= 3:  # three of its programs are the suite
        has += "\nadobe creative suite"
        cv = f"{cv}\nAdobe Creative Suite" if cv and sum(app in cv.lower() for app in SUITE) >= 3 else cv
        proof += "\nadobe creative suite" if any(app in proof for app in SUITE) else ""
    floor = max(2, math.ceil(len(read) * 0.25))
    say, show, learn, strong = [], [], [], []
    for name, pat in terms():
        seen = [k for k, v in read.items() if pat.search(v)]
        if len(seen) < floor:
            continue
        item = {"what": name, "seen_in": f"{len(seen)} of {len(read)}", "jobs": seen[:8]}
        if not pat.search(has):
            learn.append((len(seen), item))
            continue
        in_cv, shown = bool(cv and pat.search(cv.lower())), bool(pat.search(proof))
        if cv and not in_cv:
            say.append((len(seen), item))
        if not shown:
            show.append((len(seen), item))
        if shown and (in_cv or not cv):
            strong.append((len(seen), item))

    def top(x, n=10):
        return [i for _, i in sorted(x, key=lambda t: -t[0])][:n]
    # Names that keep coming up and are not in the list above: Claude decides which are skills.
    caps, known = Counter(), re.compile("|".join(p.pattern for _, p in terms()))
    for j in jobs:
        own = set(re.findall(r"\w+", f"{j.get('Company', '')} {j.get('Role', '')} {j.get('Location', '')}".lower()))
        found = set(re.findall(r"(?<=[a-z,/(] )[A-Z][A-Za-z0-9+#.]{2,}(?: [A-Z][A-Za-z0-9+#.]+)?", T.read_posting(home, j)))
        caps.update(c.rstrip(".") for c in found if not set(c.split()) & NOISE and not set(c.lower().split()) & own and not known.search(c.lower()))
    works = [{"title": w.get("Title"), "year": w.get("Year"), "missing": [k for k in ("Link", "Summary", "Skills") if not w.get(k)],
              "covers": [n for n, p in terms() if p.search(" ".join(str(v) for v in w.values()).lower())][:12]} for w in T.rows(wb["Works"])]
    asked = Counter(str(d.get("Question", "")).strip() for d in T.rows(wb["Extra Fields"]) if d.get("State") == "Needs you" or d.get("Source") == "You")
    n_sent = sum(j.get("Status") in SENT for j in jobs)
    prev = last(home)
    out = {
        "based_on": {"postings_read": len(read), "applications": n_sent, "includes_not_applied": every_job, "postings_missing": [k for k, v in texts.items() if not v]},
        "say_it": top(say), "show_it": top(show), "learn_it": top(learn), "already_strong": top(strong, 6),
        "other_names_seen": [f"{n} ({c} of {len(read)})" for n, c in caps.most_common(40) if c >= max(2, floor)][:12],
        "gaps_noted": [{"job": j["ID"], "role": j.get("Role"), "gaps": j["Gaps"]} for j in jobs if j.get("Gaps")][:15],
        "cv": {"file": cv_path, **(cv_facts(cv, prof) if cv else {"unread": "Read the file yourself, then rerun with --resume-text @file for the CV comparison"})},
        "portfolio": {"link": prof.get("Portfolio") or "", "works": works},
        "questions_only_they_could_answer": [q for q, _ in asked.most_common(6)],
        "replies": replies(jobs),
        "replies_note": "Too few to read anything into reply rates." if n_sent < 20 else "Compare groups only where both have 10 or more.",
        "open_items": [{k: d.get(k) for k in ("Area", "What to do", "State")} for d in T.rows(wb["Improve"])],
    }
    if prev.get("learn_it"):
        out["last_time"] = {"date": prev["date"], "learn_it": prev["learn_it"], "now_in_their_data": [n for n, p in terms() if n in prev["learn_it"] and p.search(has)]}
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--home")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("due")
    s = sub.add_parser("report"); s.add_argument("--all", action="store_true"); s.add_argument("--resume-text")
    sub.add_parser("replies")
    sub.add_parser("done")
    a = p.parse_args()
    home = T.resolve_home(a.home)
    wb = T.load(home)[0]
    if a.cmd == "due":
        T.out({k: v for k, v in due(home, wb).items() if k != "applied"})
    if a.cmd == "replies":
        sent = [{**j, "Status": T.status_of(j.get("Status"))} for j in T.rows(wb["Jobs"])]
        n = sum(j["Status"] in SENT for j in sent)
        T.out({"applications": n, **replies(sent), "note": f"Only {n} sent so far: too few to read anything into this. Say so." if n < 20 else
               "Compare two groups only where both have 10 or more, and say it is a hint, not proof."})
    if a.cmd == "report":
        res = report(home, wb, a.all, a.resume_text)
        T.out(res, 1 if "error" in res else 0)
    rep = report(home, wb, False, None)
    f = state_file(home)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"date": T.now("%Y-%m-%d"), "jobs": due(home, wb)["applied"], "learn_it": [x["what"] for x in rep.get("learn_it", [])]}), encoding="utf-8")
    T.out({"ok": True})


if __name__ == "__main__":
    main()
