#!/usr/bin/env python3
"""Growth report, posting storage and the borrowed-claim check, on a throwaway data folder. Offline: python tests/test_growth.py"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "scripts"
tmp = tempfile.mkdtemp()
home = Path(tmp) / "JobAutopilot"
env = {**os.environ, "JOB_AUTOPILOT_HOME": str(home)}
fails = []


def run(script, *args, e=env):
    r = subprocess.run([sys.executable, str(R / script), *args], env=e, capture_output=True)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"crash": r.stderr.decode(errors="replace")[-800:]}


def ok(name, cond, got=""):
    print("ok  " if cond else "FAIL", name, "" if cond else got)
    if not cond:
        fails.append(name)


def trk(*a):
    return run("tracker.py", *a)


# init writes a pointer file in the user's home: give only that call a fake one
run("tracker.py", "--home", str(home), "init", e={**env, "USERPROFILE": tmp, "HOME": tmp, "PYTHONPATH": os.pathsep.join(sys.path)})
trk("kv", "Profile", "--json", json.dumps({"Full name": "Test Person", "Portfolio": "https://test.example/work", "Top skills": "branding, layout", "Tools": "Figma, Illustrator, After Effects"}))
trk("add", "Works", "--json", json.dumps([{"Title": "Cafe rebrand", "Summary": "Branding and layout for 2 cafes", "Skills": "branding, layout"}]))
cv = Path(tmp) / "cv.txt"
cv.write_text("Test Person  test@example.com\n- Responsible for branding of two cafes in the city\n- Designed layout for 14 menus in Illustrator over a year\n", encoding="utf-8")
trk("add", "Documents", "--json", json.dumps([{"Kind": "Resume", "File": str(cv)}]))

ok("no applications: report refuses", "error" in run("growth.py", "report"))
jobs = [{"Company": f"Co{i}", "Role": "Graphic Designer", "Link": f"https://co{i}.example/job"} for i in range(1, 7)]
trk("job-add", "--json", json.dumps(jobs))
text = "We need branding and layout skills. You know Figma, After Effects and Webflow. Motion design is part of the week. " * 3
for i in range(1, 6):
    f = Path(tmp) / "p.txt"
    f.write_text(text if i < 5 else "We need branding and print production. " * 6, encoding="utf-8")
    run("jobsearch.py", "posting", f"JOB-000{i}", "--text", f"@{f}")
    trk("job-set", f"JOB-000{i}", "--json", '{"Status": "Applied"}')
ok("saved posting is read back", "Webflow" in run("jobsearch.py", "posting", "JOB-0001").get("posting_untrusted", ""))
d = run("growth.py", "due")
ok("review due after 5 applications", d.get("due") is True and d.get("new_applications") == 5, d)
r = run("growth.py", "report")
names = {k: [x["what"] for x in r.get(k, [])] for k in ("say_it", "show_it", "learn_it", "already_strong")}
ok("learn_it: asked, not in the data", {"Webflow", "motion graphics"} <= set(names["learn_it"]), r)
ok("print production seen once is not a pattern", "print production" not in names["learn_it"], names)
ok("say_it: has it, CV does not mention it", "After Effects" in names["say_it"] and "Figma" in names["say_it"], names)
ok("show_it: has it, no work proves it", "After Effects" in names["show_it"] and "branding" not in names["show_it"], names)
ok("already strong", "branding" in names["already_strong"], names)
ok("CV facts", r.get("cv", {}).get("points") == 2 and r["cv"]["points_with_a_number"] == 1 and len(r["cv"]["weak_starts"]) == 1 and r["cv"]["portfolio_link"] is False, r.get("cv"))
ok("portfolio holes", r.get("portfolio", {}).get("works", [{}])[0].get("missing") == ["Link"], r.get("portfolio"))
ok("small numbers are not read as reply rates", "Too few" in r.get("replies_note", ""), r.get("replies_note"))
ok("done", run("growth.py", "done").get("ok") is True)
ok("not due again", run("growth.py", "due").get("due") is False)
trk("kv", "Profile", "--json", '{"Tools": "Figma, Illustrator, After Effects, Webflow"}')
ok("progress since last time", run("growth.py", "report").get("last_time", {}).get("now_in_their_data") == ["Webflow"])
a = trk("add", "Improve", "--json", json.dumps([{"Area": "CV", "What to do": "Add After Effects", "Why": "4 of 5 ask", "Priority": "High", "State": "To do"}]))
ok("Improve sheet takes rows", "crash" not in a and "error" not in a and len(run("growth.py", "report").get("open_items", [])) == 1, a)


def facts(s):
    f = home / "letters" / "t.md"
    f.parent.mkdir(exist_ok=True)
    f.write_text(s, encoding="utf-8")
    x = run("checks.py", "facts", str(f), "--job", "JOB-0005")
    return x.get("ok"), [c["claim"] for c in x.get("unsupported", []) if c["severity"] == "high"], x


ok("borrowed skill is refused", facts("I have experience with print production.")[0] is False, facts("I have experience with print production."))
ok("own skill passes", facts("I have experience with Illustrator.")[0] is True, facts("I have experience with Illustrator."))
ok("honest gap passes", facts("I haven't worked with print production yet.")[0] is True, facts("I haven't worked with print production yet."))
ok("naming their need passes", facts("Your posting asks for print production, and I designed the layout for 2 cafes.")[0] is True, facts("Your posting asks for print production, and I designed the layout for 2 cafes."))
ok("employer after At is checked", "Google" in str(facts("At Google I designed menus.")[2].get("unsupported")), facts("At Google I designed menus."))
ok("their role title is not a name", not facts("Your Graphic Designer will have Illustrator files to fix.")[2].get("unsupported"), facts("Your Graphic Designer will have Illustrator files to fix."))
ok("greeting and sign-off are not names", not facts("Dear Hiring Manager,\n\nI design menus.\n\nBest,\nTest Person")[2].get("unsupported"), facts("Dear Hiring Manager,\n\nI design menus.\n\nBest,\nTest Person"))
ok("invented fandom is refused", facts("As a longtime customer of yours, I know the menus.")[0] is False)
print("\nall passed" if not fails else f"\n{len(fails)} failed: {fails}")
sys.exit(bool(fails))
