#!/usr/bin/env python3
"""The tracker never loses or mixes up what the person entered, and the search keeps the right jobs. Run: python tests/test_tracker.py"""
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(R))
import growth as G  # noqa: E402
import jobsearch as S  # noqa: E402
import openpyxl  # noqa: E402
import tracker as T  # noqa: E402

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


def job(i):
    return next(j for j in run("tracker.py", "jobs", "--full")["jobs"] if j["ID"] == i)


def queue(*ops):
    (home / "pending.jsonl").write_text("".join(json.dumps({"date": "2026-12-01", "time": "2026-12-01 10:00", **o}) + "\n" for o in ops), encoding="utf-8")


run("tracker.py", "--home", str(home), "init", e={**env, "USERPROFILE": tmp, "HOME": tmp, "PYTHONPATH": os.pathsep.join(sys.path)})
r = run("tracker.py", "job-add", "--json", json.dumps([{"Company": f"Firm {i}", "Role": "Designer", "Link": f"https://firm{i}.example/jobs/{i}"} for i in range(1, 5)]))
assert len(r["added"]) == 4, r

# ---- a search that started earlier must not undo newer changes
run("tracker.py", "add", "Companies", "--json", '[{"Company": "Firm 1", "ATS": "greenhouse", "Board token": "firm1"}]')
prefs = {"Target roles": "Graphic Designer", "Search sources": "companies"}
run("tracker.py", "kv", "Preferences", "--json", json.dumps(prefs))


def slow_board(token, company, cache):
    run("tracker.py", "job-set", "JOB-0002", "--json", '{"Status": "Interview", "Notes": "call Tuesday 10:00"}')
    return [S.job(company, "Graphic Designer", "https://firm1.example/jobs/90", "Berlin", desc="Design menus. " * 40)]


S.ATS_FETCH["greenhouse"] = slow_board
queue({"cmd": "add", "sheet": "Improve", "rows": [{"What to do": "Add Figma"}]})
said = {}
T.out = lambda obj, code=0: said.update(obj)
S.run(home, ["companies"], 10, None)
ok("a change made during a search survives it", job("JOB-0002")["Status"] == "Interview" and job("JOB-0002")["Notes"] == "call Tuesday 10:00", job("JOB-0002"))
ok("and the board is marked as checked", run("tracker.py", "rows", "Companies")["rows"][0].get("Open roles") == 1, run("tracker.py", "rows", "Companies"))
ok("a waiting change is written once", [d["What to do"] for d in run("tracker.py", "rows", "Improve")["rows"]] == ["Add Figma"], run("tracker.py", "rows", "Improve"))

# ---- changes waiting for Excel to close
run("tracker.py", "field-add", "--json", json.dumps([{"Job ID": "JOB-0001", "Question": q} for q in ("Notice period?", "Why us?")]))
queue({"cmd": "field-set", "row": "2", "was": ["JOB-0001", "Why us?"], "data": {"Answer": "The tea work", "State": "Confirmed"}},
      {"cmd": "job-set", "id": "JOB-0099", "data": {"Status": "Applied"}}, {"cmd": "job-set", "id": "JOB-0003", "data": {"Status": "Ready"}})
r = run("tracker.py", "brief")
ok("one change that no longer fits doesn't block the tracker, and is said", "JOB-0099" in r.get("warning", ""), str(r)[:300])
run("tracker.py", "log", "--detail", "x")
ans = {f["Question"]: f.get("Answer") for f in run("tracker.py", "fields")["fields"]}
ok("after sorting, an answer still lands on its own question", ans == {"Notice period?": None, "Why us?": "The tea work"}, ans)
ok("the other waiting changes are written, the odd one is kept aside", job("JOB-0003")["Status"] == "Ready" and "JOB-0099" in (home / "not-written.jsonl").read_text(encoding="utf-8") and not (home / "pending.jsonl").exists())
queue({"cmd": "update", "sheet": "Jobs", "row": "5", "was": ["JOB-0004"], "data": {"Notes": "asked Sam"}})
wb = openpyxl.load_workbook(home / "tracker.xlsx")
wb["Jobs"].cell(row=5, column=2, value="Yes")
wb.save(home / "tracker.xlsx")
run("tracker.py", "log", "--detail", "x")
ok("a waiting note is written even if they approved the job meanwhile", job("JOB-0004").get("Notes") == "asked Sam" and job("JOB-0004").get("Approve") == "Yes", job("JOB-0004"))
ok("a row that isn't there is refused", "error" in run("tracker.py", "field-set", "--row", "44", "--json", '{"Answer": "x"}'))

# ---- statuses
ok("other spellings become the real status", run("tracker.py", "job-set", "JOB-0003", "--json", '{"Status": "interviewing"}').get("ok") and job("JOB-0003")["Status"] == "Interview")
ok("an unknown status is refused with the list", "Use one of" in run("tracker.py", "job-set", "JOB-0003", "--json", '{"Status": "maybe"}').get("error", ""))
run("tracker.py", "job-set", "JOB-0004", "--json", '{"Status": "Rejected"}')
run("tracker.py", "job-set", "JOB-0004", "--json", '{"Notes": "wrong"}')
run("tracker.py", "job-set", "JOB-0004", "--json", '{"Notes": ""}')
ok("clearing a cell really empties it", not job("JOB-0004").get("Notes"), job("JOB-0004"))
ok("a job they never applied to has no reply", not job("JOB-0004").get("Replied"), job("JOB-0004"))
run("tracker.py", "job-set", "JOB-0004", "--json", '{"Status": "Interview"}')
run("tracker.py", "job-set", "JOB-0004", "--json", '{"Status": "Shortlisted"}')
ok("a status set by mistake and put back leaves no trace", not job("JOB-0004").get("Interviewed") and not job("JOB-0004").get("Replied"), job("JOB-0004"))
run("tracker.py", "job-set", "JOB-0003", "--json", '{"Status": "Rejected"}')
ok("a no after an interview still counts as an interview", job("JOB-0003").get("Interviewed") and job("JOB-0003").get("Replied"), job("JOB-0003"))
g = run("growth.py", "replies")
ok("what gets replies", g["role"]["Primary"] == {"sent": 2, "answered": 2, "interviews": 2} and "too few" in g["note"], g)
run("tracker.py", "update", "Jobs", "--row", "2", "--json", '{"Status": "applied"}')
ok("applied without a date is asked about, not forgotten", [x["job"] for x in run("tracker.py", "quiet").get("no_applied_date", [])] == ["JOB-0001"], run("tracker.py", "quiet"))

# ---- an older workbook gets the new columns and keeps its rows
f = home / "tracker.xlsx"
wb = openpyxl.load_workbook(f)
ws = wb["Jobs"]
for name in ("Interviewed", "Replied"):
    ws.delete_cols(T.headers(ws).index(name) + 1)
ws.cell(row=1, column=len(T.headers(ws)) + 1, value="Recruiter phone")
ws.cell(row=3, column=len(T.headers(ws)), value="555 0101")
wb.create_sheet("My notes")["A1"] = "keep me"
next(c for c in wb["Preferences"]["B"] if c.value == "Title exclude").offset(column=1).value = None
wb.properties.keywords = "job-autopilot-schema=6"
wb.save(f)
many = [subprocess.Popen([sys.executable, str(R / "tracker.py"), *a], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for a in [("jobs",), ("job-set", "JOB-0001", "--json", '{"Notes": "during"}'), ("brief",), ("jobs",), ("job-set", "JOB-0004", "--json", '{"Notes": "also"}'), ("quiet",)]]
codes = [p.communicate() and p.returncode for p in many]
j, now_ = job("JOB-0002"), openpyxl.load_workbook(f)
ok("upgrade while six commands run: nothing crashes or is lost", codes == [0] * 6 and job("JOB-0001")["Notes"] == "during" and job("JOB-0004")["Notes"] == "also", (codes, [p.stderr for p in many]))
ok("upgrade keeps every row, the person's own column and sheet, and what they cleared",
   j["Notes"] == "call Tuesday 10:00" and j.get("Recruiter phone") == "555 0101" and "Replied" in j.keys() | set(T.headers(now_["Jobs"])) and now_["My notes"]["A1"].value == "keep me"
   and not T.kv_dict(now_["Preferences"]).get("Title exclude"), j)

# ---- same job or another one
c = T.clean_url
ok("job numbers in a link are kept", c("https://a.example/careers?positionId=55") != c("https://a.example/careers?positionId=66") and c("https://a.example/jobs#/job/1") != c("https://a.example/jobs#/job/2"))
ok("tracking is dropped", c("https://a.example/j/1?utm_source=x&trk=y&position=3&ref=z#apply") == c("https://a.example/j/1"))

# ---- which jobs a search keeps
base = {"Target roles": "Graphic Designer", "Remote regions accepted": "Europe", "Locations": "London", "Title exclude": "intern", "Minimum salary": "32,000 GBP/year", "Posted within days": "14"}


def why(prefs=None, **k):
    return S.check({**S.job("Acme", "Graphic Designer", "https://a.example/1"), **k}, S.rules_from({**base, **(prefs or {})}))


for place in ("Remote, France", "Spain", "EMEA", "Remote", "Fully Remote", "Berlin, Germany", "Worldwide"):
    ok(f"Europe accepts {place}", why(location=place, mode="remote") is None, why(location=place, mode="remote"))
for region, place, want in (("US", "Latin America", False), ("US", "South America", False), ("US", "New York, NY", True), ("US", "Portland, OR", True), ("UK", "New South Wales", False), ("UK", "London, Ontario", False),
                            ("Europe", "London", True), ("Europe", "Berlin", True), ("Europe", "CET timezone", True), ("Germany", "Remote, Europe", True), ("Americas", "US", True), ("Nepal", "Remote, Asia", True),
                            ("Nepal", "Kathmandu, Nepal", True), ("India", "Indiana", False)):
    ok(f"{region}: {place} {'fits' if want else 'does not fit'}", S.in_region(place, region) is want)
ok("only 'remote' says nothing about the place; a real place does", S.only_remote("Remote (Full-time)") and not S.only_remote("Remote, OR") and not S.only_remote("\u65e5\u672c"))
ok("Europe is not the US or India", why(location="United States", mode="remote") == "remote region" == why(location="Remote, India", mode="remote"))
ok("UK is not Ukraine, and includes England", why({"Remote regions accepted": "UK"}, location="Ukraine", mode="remote") == "remote region" and why({"Remote regions accepted": "UK"}, location="Leeds, England", mode="remote") is None)
ok("pay by the hour, day or month is compared as a year", [why(salary=x) for x in ("28-38 GBP hourly", "2800-3000 GBP monthly", "250-300 GBP daily")] == [None] * 3)
money = {"45.000 - 55.000 EUR per year": 55000, "50 000 EUR per year": 50000, "40000 GBP year, 35-hour week": 40000, "$32.50/hr": 67600, "90k-110k USD": 110000, "3,200 per month": 38400, "28-38": None}
ok("pay written in different ways", all(S.yearly(k) == x for k, x in money.items()), {k: S.yearly(k) for k in money})
ok("low pay is still caught, other currencies are left to the person", why(salary="18,000-20,000 GBP") == "salary below minimum" and why(salary="20,000 EUR per year") is None)
ok("'intern' is not 'International'", why(role="International Graphic Designer") is None and "excluded" in why(role="Graphic Designer Internship"))
ok("deal-breakers catch longer forms", all(S.excluded_word(t, w) for t, w in (("cryptocurrency wallet", "crypto"), ("Freelancer", "freelance"), ("Contractor", "contract"), ("some travelling", "travel"))))
ok("the role they asked for wins over a word of another trade", all(S.fit_of(t, S.rules_from({"Target roles": "Product Designer"})) == "Primary" for t in ("Product Designer, Driver Experience", "Product Designer - Kitchen")))
two = [S.job("Acme", "Graphic Designer", f"https://acme.example/{n}", place, desc="Design menus. " * 40) for n, place in ((1, "New York, NY"), (2, "London"))]
S.ATS_FETCH["greenhouse"] = lambda token, company, cache: two
run("tracker.py", "kv", "Preferences", "--json", json.dumps({**prefs, "Locations": "London", "Posted within days": "14"}))
said.clear()
S.run(home, ["companies"], 10, None)
ok("the same role in another city doesn't push out the wanted one", [x["location"] for x in said.get("candidates", [])] == ["London"], said)
ok("other trades are not design jobs", S.fit_of("Interior Designer", S.rules_from(base)) is None and S.fit_of("Interior Designer", S.rules_from({"Target roles": "Interior Designer"})) == "Primary")
old = {**S.job("Acme", "Graphic Designer", "https://a.example/2"), "posted": (datetime.now() - timedelta(days=20)).strftime("%Y-%m-%d")}
rules = S.rules_from(base)
a = S.almost([(old, S.check(old, rules))], rules)
ok("shows what one looser setting would add", a and a[0]["more_jobs"] == 1 and "42 instead of 14" in a[0]["if_they_change"], a)

# ---- can they apply from where they live? (a "remote" job that hires in one country is not open to them)
nep = S.rules_from({"Target roles": "Senior Product Designer, Product Designer, UX/UI Designer", "Work mode": "remote, hybrid"},
                   {"Country": "Nepal", "Years of experience": "12", "Willing to relocate": "Yes"})


def can(location, mode="remote", desc="", title="Product Designer", rules=nep):
    j = S.job("X", title, "https://x.example/1", location, mode, desc=desc)
    return S.check(j, rules)


for place in ("Philippines", "Brazil - Remote", "United States", "US Only", "India", "EMEA", "Latin America", "Oceania", "Middle East"):
    ok(f"Nepal can't take a remote job for {place}", str(can(place)).startswith("not open to Nepal"), can(place))
for place in ("Worldwide", "Anywhere", "Asia", "APAC", "Remote", "UTC+5 +/- 3h", "Kathmandu, Nepal", "Remote, Asia"):
    ok(f"Nepal can take a remote job for {place}", can(place) is None, can(place))
ok("the posting's own words count", str(can("Remote", desc="You must be based in the United States to apply.")).startswith("not open"))
ok("working US hours is overlap, not where you live", can("Remote", desc="You need to work in US Eastern hours, with 4 hours of overlap.") is None)
ok("a list that includes Nepal is fine", can("Remote", desc="This role is open to candidates in Nepal, India and Pakistan.") is None)
ok("abroad with visa sponsorship is kept when they would move", can("Berlin, Germany", "hybrid", "We offer visa sponsorship and relocation support.") is None)
ok("abroad without sponsorship is left out", str(can("Berlin, Germany", "hybrid", "A great office.")).startswith("not open"))
ok("'No sponsorship' is not sponsorship", str(can("Berlin, Germany", "hybrid", "Relocation support for EU citizens. We cannot sponsor visas.")).startswith("not open"))
ok("Can work in adds countries", S.check(S.job("X", "Product Designer", "https://x.example/1", "Netherlands", "remote"),
   S.rules_from({"Target roles": "Product Designer", "Can work in": "Nepal, Netherlands"}, {"Country": "Nepal"})) is None)
ok("nothing known about where they live: no guessing", S.check(S.job("X", "Product Designer", "https://x.example/1", "Brazil", "remote"), S.rules_from({"Target roles": "Product Designer"})) is None)
for t in ("Senior Product Manager", "Engineering Manager, Ads Product Catalogs", "Product Marketing Manager", "Head of Product Security"):
    ok(f"'{t}' is not a design job because it shares 'product'", can("Worldwide", title=t) == "title: no target or adjacent role", can("Worldwide", title=t))
for t in ("Graduate UX Designer", "Associate Product Designer", "UX Design Apprentice (Designer)", "Entry Level Product Designer"):
    ok(f"12 years in: '{t}' is left out", "excluded" in str(can("Worldwide", title=t)), can("Worldwide", title=t))
ok("a junior's search keeps entry-level roles", S.check(S.job("X", "Graduate UX Designer", "https://x.example/1", "Worldwide", "remote"),
   S.rules_from({"Target roles": "UX Designer"}, {"Country": "Nepal", "Years of experience": "1"})) is None)
ok("company slugs for board guesses", S.slugs("Koru UX Design LLP")[0] == "koruuxdesign" and "defuselabs" in S.slugs("Defuse Labs") and S.slugs("Oscilar")[0] == "oscilar")

# ---- the write lock works where files can't be deleted (Cowork denies delete in shared folders)
lockdir = Path(tempfile.mkdtemp())
_unlink = Path.unlink
Path.unlink = lambda self, *a, **k: (_ for _ in ()).throw(PermissionError("no delete")) if self.name == ".tracker.lock" else _unlink(self, *a, **k)
try:
    for _ in range(3):
        with T.WriteLock(lockdir):
            pass
    ok("the lock is released by emptying it when it can't be deleted", (lockdir / ".tracker.lock").read_text() == "")
finally:
    Path.unlink = _unlink

# ---- the growth review believes the CV
ok("three Adobe apps count as the suite", sum(x in "illustrator, indesign and photoshop" for x in G.SUITE) >= 3)
print("\nall passed" if not fails else f"\n{len(fails)} failed: {fails}")
sys.exit(bool(fails))
