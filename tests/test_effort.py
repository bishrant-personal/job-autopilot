#!/usr/bin/env python3
"""Nothing costly before approval, the right level for each job, and limits that hold. Run: python tests/test_effort.py"""
import json
import os
import subprocess
import sys
import tempfile
import threading
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(R))
import company as C  # noqa: E402
import effort as E  # noqa: E402
import openpyxl  # noqa: E402
import tracker as T  # noqa: E402

tmp = tempfile.mkdtemp()
home = Path(tmp) / "JobAutopilot"
env = {**os.environ, "JOB_AUTOPILOT_HOME": str(home)}
fails, asked = [], []
WORDS = " ".join(f"We write decision number {i} down before anyone starts the work." for i in range(400))  # about 25,000 characters


class Site(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/robots.txt":
            asked.append(self.path)
        nav = "".join(f"<a href='/{p}'>{p} page here</a>" for p in ("about", "values", "culture", "team", "careers", "blog", "blog/one-post-here", "blog/two-post-here", "blog/three-post-here"))
        self.send_response(404 if self.path in ("/robots.txt", "/sitemap.xml") else 200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(f"<title>{self.path}</title>{nav}<p>This is the page {self.path} of Fernleaf.</p><p>{WORDS}</p>".encode())

    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), Site)
threading.Thread(target=srv.serve_forever, daemon=True).start()
B = f"http://127.0.0.1:{srv.server_port}"


def run(script, *args, e=env):
    r = subprocess.run([sys.executable, str(R / script), *args], env=e, capture_output=True)
    try:
        return {**json.loads(r.stdout), "_size": len(r.stdout.decode("utf-8"))}
    except ValueError:
        return {"crash": r.stderr.decode(errors="replace")[-800:]}


def ok(name, cond, got=""):
    print("ok  " if cond else "FAIL", name, "" if cond else str(got)[:900])
    if not cond:
        fails.append(name)


def setjob(i, **data):
    run("tracker.py", "job-set", f"JOB-{i:04d}", "--json", json.dumps(data))


def plan(*args):
    r = run("effort.py", "plan", *args)
    return r, {x["job"]: x for x in r.get("prepare_now", [])}


run("tracker.py", "--home", str(home), "init", e={**env, "USERPROFILE": tmp, "HOME": tmp, "PYTHONPATH": os.pathsep.join(sys.path)})
rows = [("Fernleaf", 96, "Primary"), ("Mossbank", 93, "Primary"), ("Oakline", 91, "Adjacent"), ("Reedworks", 88, "Primary"), ("Tallow", 84, "Primary"), ("Wick", 71, "Primary"),
        ("Brine", 60, "Stretch"), ("Copse", 55, "Primary"), ("Dell", None, "Primary"), ("Fernleaf", 72, "Primary")]
run("tracker.py", "job-add", "--json", json.dumps([{"Company": c, "Role": f"Designer {n}", "Link": f"https://x{n}.example/jobs/{n}", "Fit": f, **({"Match": m} if m else {})} for n, (c, m, f) in enumerate(rows, 1)]))

# ---- control point 1: approval
r, now = plan()
ok("before approval nothing is to be done, and the level they would get is shown", not now and len(r["on_hold"]) == 10 and {x["hold"] for x in r["on_hold"]} == {"not approved yet"} and r["on_hold"][0]["level"] == "Full", r)
r = run("company.py", "read", "JOB-0001", "--site", B)
ok("research on a job they haven't approved is refused before any page is opened", r.get("stop") and "not approved" in r["say"] and not asked, r)
ok("and so is asking other places", run("company.py", "places", "JOB-0001", "--site", B).get("stop") and not asked)
n = run("company.py", "need", "JOB-0001", "JOB-0002")
ok("need says why not", n["research"] == [] and len(n["not_needed"]) == 2, n)
r, ahead = plan("--ahead")
ok("a scheduled run prepares the best three, the rest wait", list(ahead) == ["JOB-0001", "JOB-0002", "JOB-0003"] and all(x["before_approval"] for x in ahead.values()), list(ahead))

# ---- the level rules
run("tracker.py", "approve", *[f"JOB-{i:04d}" for i in range(1, 11)])
r, now = plan()
lv = {k: x["level"] for k, x in now.items()}
ok("Full for the best three a day, the next strong one gets Standard and is told why", [lv[f"JOB-000{i}"] for i in (1, 2, 3, 4)] == ["Full", "Full", "Full", "Standard"] and "better matches" in now["JOB-0004"]["why"], lv)
ok("good match, stretch, long shot, no score", [lv[f"JOB-000{i}"] for i in (5, 6, 7, 8, 9)] == ["Standard", "Standard", "Standard", "Light", "Standard"], lv)
ok("best jobs first", list(now)[:3] == ["JOB-0001", "JOB-0002", "JOB-0003"], list(now))
setjob(8, Effort="full")
setjob(1, Effort="Light")
_, now = plan()
ok("their choice wins both ways, and frees a Full place", [now[f"JOB-000{i}"]["level"] for i in (8, 1, 4)] == ["Full", "Light", "Full"], {k: x["level"] for k, x in now.items()})
setjob(1, Effort="lots")
r, now = plan()
ok("a word that is no level is ignored, and said", r.get("unknown_effort") == ["JOB-0001: lots"] and now["JOB-0001"]["level"] == "Full", r.get("unknown_effort"))
setjob(1, Effort="")
setjob(8, Effort="")
run("tracker.py", "kv", "Preferences", "--json", '{"Highest effort": "Standard"}')
_, now = plan()
ok("one switch lowers everything", "Full" not in {x["level"] for x in now.values()}, now)
run("tracker.py", "kv", "Preferences", "--json", '{"Highest effort": "full"}')

# ---- control point 2: open and real
(home / "cache").mkdir(exist_ok=True)
late = {"verdict": "late", "reasons": ["Interviews are under way"], "link": "https://x2.example/jobs/2", "time": T.now()}
(home / "cache" / "postcheck.json").write_text(json.dumps({"JOB-0002": late, "JOB-0003": {**late, "verdict": "closed", "link": "https://x3.example/jobs/3"}}), encoding="utf-8")
setjob(3, Effort="Full")
r, now = plan("JOB-0002", "JOB-0003")
ok("late and closed jobs get nothing", not now and [x["hold"].split(":")[0] for x in r["on_hold"]] == ["late", "closed"], r)
setjob(2, Effort="Standard")
ok("late goes on when they choose an effort for it; closed never does", list(plan("JOB-0002", "JOB-0003")[1]) == ["JOB-0002"])
(home / "cache" / "postcheck.json").unlink()
setjob(2, Effort="")
setjob(3, Effort="")

# ---- control point 3: what the form asks for
F = lambda label, t="text", req=False: {"label": label, "type": t, "required": req}  # noqa: E731
ok("forms: letter needed, welcome, or not asked", [E.asks_for(x)["letter"] for x in ([F("Cover Letter *", "file", True)], [F("Anschreiben", "file")], [F("Resume", "file", True), F("Name")])] == ["yes", "optional", "no"])
ok("long questions count, an optional 'anything else' and an address do not", [E.asks_for(x)["long"] for x in ([F("Why do you want to work here?", "textarea", True)], [F("Anything else?", "textarea")], [F("Address", "textarea")], [F("Additional information", "textarea", True)])] == [1, 0, 0, 1])
run("effort.py", "form", "JOB-0002", "--letter", "no")
run("effort.py", "form", "JOB-0005", "--letter", "no", "--long", "1")
run("effort.py", "form", "JOB-0008", "--letter", "optional")
_, now = plan()
ok("no writing asked: Light, no research, and the Full place goes to the next job", now["JOB-0002"]["level"] == "Light" and now["JOB-0002"]["letter"] == "none" and now["JOB-0004"]["level"] == "Full", now["JOB-0002"])
ok("only a long answer: no letter, but research", now["JOB-0005"]["letter"].startswith("no letter") and now["JOB-0005"]["research"]["do"] == "research", now["JOB-0005"])
ok("a long shot skips an optional letter", now["JOB-0008"]["letter"] == "none" and now["JOB-0008"]["review"] == "none", now["JOB-0008"])
run("tracker.py", "kv", "Preferences", "--json", '{"Cover letters": "always"}')
ok("unless they always want a letter", plan()[1]["JOB-0002"]["level"] == "Full")
run("tracker.py", "kv", "Preferences", "--json", '{"Cover letters": "when asked"}')

# ---- control point 4: the reading limit and "enough"
r = run("company.py", "need", "JOB-0001", "JOB-0010", "JOB-0006")
ok("one company is read once, at the highest level of its jobs", [(x["company"], x["jobs"], x["level"]) for x in r["research"]] == [("Fernleaf", ["JOB-0001", "JOB-0010"], "Full"), ("Wick", ["JOB-0006"], "Standard")], r)
r = run("company.py", "read", "JOB-0006", "--site", B)
ok("Standard reads 5 pages at most, shortened", len(r["pages"]) <= 5 and r["_size"] < 16000, (len(r["pages"]), r["_size"]))
note = lambda about, path, **k: {"about": about, "point": f"{about} point", "quote": f"This is the page /{path} of Fernleaf.", "url": f"{B}/{path}", **k}  # noqa: E731


def save(i, *notes, extra=(), **more):
    f = Path(tmp) / "n.json"
    f.write_text(json.dumps({"notes": notes, **more}), encoding="utf-8")
    return run("company.py", "save", f"JOB-{i:04d}", "--json", f"@{f}", *extra)


s = save(6, note("value", "values"))
ok("one note: not enough, and it says what is missing", s.get("enough") is False and s["missing"][0] == "what or now" and "team" in s["missing"][1] and not s.get("stop"), s)
s = save(6, note("what", "about"), no_team="one search, their blog")
ok("a second save adds to the first; then it is enough: stop", s.get("kept") == 2 and s["enough"] and s["stop"], s)
ok("enough means it isn't researched again", plan("JOB-0006")[1]["JOB-0006"]["research"]["do"] == "none")
spent, before = 0, len(asked)
for i in range(12):
    r = run("company.py", "read", "JOB-0006", "--also", f"{B}/blog/long-{i}")
    if r.get("stop"):
        break
    spent += 1
ok("the limit holds: reading ends by itself", r.get("stop") and "used up" in r["say"] and 1 <= spent <= 5 and len(asked) - before == spent, (spent, len(asked) - before, r))
setjob(6, Effort="Full")
r = plan("JOB-0006")[1]["JOB-0006"]["research"]
ok("raised to Full: only what is missing is looked for", r["do"] == "research" and "culture" in r["only_missing"] and "value" not in r["only_missing"], r)
r = run("company.py", "read", "JOB-0006", "--also", f"{B}/blog/one-post-here")
ok("and there is room to read again", len(r.get("pages", [])) == 1 and r["characters_left"] > 10000, {k: v for k, v in r.items() if k != "pages"})
run("company.py", "read", "JOB-0006", "--also", f"{B}/careers", f"{B}/culture")
s = save(6, note("culture", "culture"), note("now", "careers", date="2019-01"), note("now", "blog/one-post-here", date=datetime.now().strftime("%Y-%m")))
ok("Full wants a value, a way of working, something recent and 5 notes", s.get("enough") and s["kept"] == 5, s)
full = [{"about": a, "date": T.now("%Y-%m")} for a in ("value", "culture", "now", "what", "what")]
ok("none from the job's own team: not enough, unless they looked and say where", C.missing_for(full, "Full") == [C.TEAM] and not C.missing_for(full, "Full", "their blog") and not C.missing_for(full[1:] + [{**full[0], "team": True}], "Full"))
ok("the field of a job", C.role_words("Senior Product Designer") == ["design"] and C.role_words("Staff Software Engineer") == ["software", "engine"], (C.role_words("Senior Product Designer"), C.role_words("Staff Software Engineer")))
ok("old news alone is not recent", C.missing_for([{"about": a, "date": "2019-01"} for a in ("value", "culture", "now", "what", "what")] + [{"about": "what", "team": True}], "Full") == ["now, with a date under a year old"])
ok("starting over forgets the old notes", save(6, note("value", "values"), extra=["--replace"]).get("kept") == 1)
r = run("company.py", "read", "JOB-0002", "--site", B)
ok("Light: no research", r.get("stop") and "Light" in r["say"], r)
t = Path(tmp) / "t.txt"
t.write_text(WORDS, encoding="utf-8")
r = run("company.py", "read", "JOB-0006", "--url", "https://refuses.example/values", "--text", f"@{t}")
ok("text from the browser is stored and not repeated back", r.get("stored") and r["_size"] < 400, r)
ok("a company asked about by name needs no approval", run("company.py", "read", "Hazel Press", "--site", B).get("level") == "Full")

# ---- prepared, raised afterwards, interviews
r = run("effort.py", "done", "JOB-0001", "JOB-0004")
sheet = {j["ID"]: j for j in run("tracker.py", "jobs", "--full")["jobs"]}
ok("done is written to the sheet with its level", sheet["JOB-0001"].get("Prepared") == "Full" and sheet["JOB-0004"].get("Prepared") == "Full", r)
r, now = plan()
ok("prepared jobs are not done twice, and they use up today's Full places", "JOB-0001" in r["prepared"] and "JOB-0001" not in now and sum(x["level"] == "Full" and "chose" not in x["why"] for x in now.values()) == 1, {k: x["level"] for k, x in now.items()})
setjob(5, Effort="Standard")
run("effort.py", "done", "JOB-0005")
setjob(5, Effort="Full")
ok("raised after it was done: back on the list", "JOB-0005" in plan()[1])
setjob(9, Status="Interview")
_, now = plan("JOB-0009")
ok("an interview gets full research and no letter", now["JOB-0009"]["level"] == "Full" and now["JOB-0009"]["letter"] == "none" and now["JOB-0009"]["research"]["do"] == "research", now)
ok("replies are counted by effort", "effort" in run("growth.py", "replies").get("groups", run("growth.py", "replies")) or "effort" in json.dumps(run("growth.py", "replies")))

# ---- a tracker from before
f = home / "tracker.xlsx"
wb = openpyxl.load_workbook(f)
for col in ("Effort", "Prepared"):
    wb["Jobs"].delete_cols(T.headers(wb["Jobs"]).index(col) + 1)
ws = wb["Preferences"]
for row in range(ws.max_row, 1, -1):
    if ws.cell(row=row, column=2).value in T.NEW_PREFS | {"Boards"}:
        ws.delete_rows(row)
wb.properties.keywords = "job-autopilot-schema=7"
wb.save(f)
run("tracker.py", "log", "--detail", "x")
wb = openpyxl.load_workbook(f)
pref = T.kv_dict(wb["Preferences"])
ok("an older tracker gets the columns, the dropdown and the new settings, and nothing they removed comes back",
   {"Effort", "Prepared"} <= set(T.headers(wb["Jobs"])) and pref.get("Full effort from") == "85" and "Boards" not in pref
   and any("Full,Standard,Light" in str(d.formula1) for d in wb["Jobs"].data_validations.dataValidation), (T.headers(wb["Jobs"]), {k: pref.get(k) for k in T.NEW_PREFS}))
ok("and planning still works on it", "prepare_now" in plan()[0])
srv.shutdown()
print("\nall passed" if not fails else f"\n{len(fails)} failed: {fails}")
sys.exit(bool(fails))
