#!/usr/bin/env python3
"""job-autopilot schedule: run Job Autopilot automatically at set times, with the computer's own scheduler.

    python schedule.py add --name morning --task hunt --when "weekdays 08:00" [--focus "remote design roles"]
                       [--sources companies,feeds] [--limit 30] [--max-apply 5] [--allow-submit]
    python schedule.py list | remove <name> | run <name> | show <name>
    python schedule.py prompt --task hunt [--focus ..]   # text for a Claude desktop scheduled task (app users)

Three ways to schedule, by how the person uses Claude:
  Claude desktop app, Code tab: Scheduled sidebar > New task > "Only on this computer", folder = the data
      folder, prompt = `schedule.py prompt` output. Runs while the app is open and the computer is awake.
  Claude Code in a terminal: `schedule.py add` registers the computer's own scheduler and runs `claude -p`.
  Claude chat / Cowork: use the Code tab's Scheduled tasks if they have it; otherwise run on demand.

Tasks:
  hunt     search, score, shortlist, pre-scan forms, draft letters. Never submits.
  digest   a short status report: new jobs, what needs the person, open problems.
  followup list applications with no reply after N days and draft polite follow-ups (never sends).
  apply    submit APPROVED jobs only. Needs --allow-submit, the browser open with Claude in Chrome,
           and the person signed in to the job sites. Capped by --max-apply and the daily cap.

When: "daily 08:00", "weekdays 09:30", "weekly mon 08:00", "weekly mon,thu 07:45", "once 2026-12-20 09:00".
Windows uses Task Scheduler (schtasks); macOS and Linux use crontab. Nothing runs while the computer
is off or asleep; the next session says when the last run happened.
"""
import argparse
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tracker as T  # noqa: E402

PLUGIN = Path(__file__).resolve().parent.parent
TASKS = ("hunt", "digest", "followup", "apply")
DAYS = {"mon": "MON", "tue": "TUE", "wed": "WED", "thu": "THU", "fri": "FRI", "sat": "SAT", "sun": "SUN"}
CRON_DAYS = {"mon": 1, "tue": 2, "wed": 3, "thu": 4, "fri": 5, "sat": 6, "sun": 0}
TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Skill", "Agent", "Bash(python *)", "Bash(python3 *)", "Bash(py *)"]


def sched_dir(home):
    d = Path(home) / "schedules"
    (d / "logs").mkdir(parents=True, exist_ok=True)
    return d


def parse_when(when):
    w = when.strip().lower()
    m = re.fullmatch(r"(daily|weekdays)\s+(\d{1,2}):(\d{2})", w)
    if m:
        return {"kind": m.group(1), "time": f"{int(m.group(2)):02d}:{m.group(3)}"}
    m = re.fullmatch(r"weekly\s+([a-z,]+)\s+(\d{1,2}):(\d{2})", w)
    if m:
        days = [d.strip()[:3] for d in m.group(1).split(",")]
        if not days or any(d not in DAYS for d in days):
            raise ValueError("Days are mon, tue, wed, thu, fri, sat, sun (comma separated).")
        return {"kind": "weekly", "days": days, "time": f"{int(m.group(2)):02d}:{m.group(3)}"}
    m = re.fullmatch(r"once\s+(\d{4}-\d{2}-\d{2})\s+(\d{1,2}):(\d{2})", w)
    if m:
        return {"kind": "once", "date": m.group(1), "time": f"{int(m.group(2)):02d}:{m.group(3)}"}
    raise ValueError('Say when like "daily 08:00", "weekdays 09:30", "weekly mon,thu 08:00" or "once 2026-12-20 09:00".')


def prompt_for(spec):
    common = ("This is a scheduled run and nobody is watching. Do not ask questions and do not use AskUserQuestion. "
              "Do not open Excel. Anything that needs the person becomes a 'Needs you' field or an Issue with a plain next step. "
              "Follow every hard rule of the job-autopilot skill. Finish with a summary of at most 8 short lines in plain "
              "words for a non-developer: what was done, what needs them, any problem and what to do about it.")
    focus = f" Focus: {spec['focus']}." if spec.get("focus") else ""
    if spec["task"] == "hunt":
        src = f" Use --sources {spec['sources']}." if spec.get("sources") else ""
        return (f"Use the job-autopilot skill and do what /job-autopilot:hunt does, steps 1-5 (search, score, shortlist, check that the jobs are real), "
                f"then references/effort.md, Prepare, with --ahead: the few best jobs get research and a letter, the rest wait for approval. Use jobsearch.py run --limit {spec.get('limit', 30)}.{src}{focus} "
                "Skip the browser steps (LinkedIn and browser pre-scans): record those jobs for the next attended session. "
                f"Never submit anything. {common}")
    if spec["task"] == "digest":
        return ("Use the job-autopilot skill. Run tracker.py where, tracker.py brief, tracker.py fields --open and "
                f"tracker.py issues --open, and write the status report. {common}")
    if spec["task"] == "followup":
        return ("Use the job-autopilot skill. Run tracker.py quiet. For each job under follow_up_now that has someone to write to, draft one short "
                "follow-up (application-writing skill, references/messages.md, check loop) to "
                "letters/<ID>-followup.md and add a note on the job. Never send anything. " + common)
    return (f"Use the job-autopilot skill and do what /job-autopilot:apply does for APPROVED jobs only, in auto mode, at "
            f"most {spec.get('max_apply', 5)} submits this run and never above the daily cap.{focus} If the browser is "
            "not connected, or a site needs a captcha, a code, a payment or a sign-in that is not saved, record an Issue and stop that job; never retry around a check. "
            "Company sites go through sitebrowser.py (references/company-sites.md); create an account only if Preferences allow it. "
            + common)


def command_for(spec, home):
    exe = shutil.which("claude") or "claude"
    args = [exe, "-p", prompt_for(spec), "--permission-mode", "dontAsk", "--add-dir", str(home), "--add-dir", str(PLUGIN),
            "--output-format", "text", "--allowedTools", *TOOLS]
    if spec["task"] == "apply":
        args[args.index("--allowedTools") + 1:args.index("--allowedTools") + 1] = ["mcp__claude-in-chrome"]
        args.insert(1, "--chrome")
    return args


def runner_path(home, name):
    ext = ".cmd" if platform.system() == "Windows" else ".sh"
    return sched_dir(home) / f"run-{name}{ext}"


def write_runner(home, name):
    py = sys.executable
    me = Path(__file__).resolve()
    f = runner_path(home, name)
    if platform.system() == "Windows":
        f.write_text(f'@echo off\r\n"{py}" "{me}" --home "{home}" run "{name}" < NUL\r\n', encoding="utf-8")
    else:
        f.write_text(f'#!/bin/sh\n"{py}" "{me}" --home "{home}" run "{name}" < /dev/null\n', encoding="utf-8")
        f.chmod(0o755)
    return f


def register(home, name, when, dry=False):
    runner = str(runner_path(home, name))
    if platform.system() == "Windows":
        tn = f"JobAutopilot-{name}"
        cmd = ["schtasks", "/Create", "/F", "/TN", tn, "/TR", f'"{runner}"', "/ST", when["time"]]
        if when["kind"] == "daily":
            cmd += ["/SC", "DAILY"]
        elif when["kind"] == "weekdays":
            cmd += ["/SC", "WEEKLY", "/D", "MON,TUE,WED,THU,FRI"]
        elif when["kind"] == "weekly":
            cmd += ["/SC", "WEEKLY", "/D", ",".join(DAYS[d] for d in when["days"])]
        else:
            y, m, d = when["date"].split("-")
            cmd += ["/SC", "ONCE", "/SD", f"{m}/{d}/{y}"]  # schtasks wants the locale date; MM/DD/YYYY on most
        if dry:
            return {"would_run": cmd}
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0 and when["kind"] == "once":  # other date order (DD/MM/YYYY locales)
            cmd[-1] = f"{d}/{m}/{y}"
            r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError((r.stderr or r.stdout).strip())
        return {"registered": tn}
    hh, mm = when["time"].split(":")
    if when["kind"] == "daily":
        spec = f"{int(mm)} {int(hh)} * * *"
    elif when["kind"] == "weekdays":
        spec = f"{int(mm)} {int(hh)} * * 1-5"
    elif when["kind"] == "weekly":
        spec = f"{int(mm)} {int(hh)} * * {','.join(str(CRON_DAYS[d]) for d in when['days'])}"
    else:
        y, m, d = when["date"].split("-")
        spec = f"{int(mm)} {int(hh)} {int(d)} {int(m)} *"
    line = f"{spec} {shlex.quote(runner)} # JobAutopilot-{name}"
    if dry:
        return {"would_add_cron": line}
    cur = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
    keep = [ln for ln in cur.splitlines() if f"# JobAutopilot-{name}" not in ln]
    subprocess.run(["crontab", "-"], input="\n".join(keep + [line]) + "\n", text=True, check=True)
    return {"registered": f"cron JobAutopilot-{name}"}


def unregister(name):
    if platform.system() == "Windows":
        subprocess.run(["schtasks", "/Delete", "/F", "/TN", f"JobAutopilot-{name}"], capture_output=True, text=True)
    else:
        cur = subprocess.run(["crontab", "-l"], capture_output=True, text=True).stdout
        keep = [ln for ln in cur.splitlines() if f"# JobAutopilot-{name}" not in ln]
        subprocess.run(["crontab", "-"], input="\n".join(keep) + "\n", text=True)


def load_specs(home):
    f = sched_dir(home) / "schedules.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def save_specs(home, specs):
    (sched_dir(home) / "schedules.json").write_text(json.dumps(specs, indent=2), encoding="utf-8")


def describe(spec):
    w = spec["when"]
    when = {"daily": f"every day at {w['time']}", "weekdays": f"Monday to Friday at {w['time']}",
            "weekly": f"every {', '.join(d.title() for d in w.get('days', []))} at {w['time']}",
            "once": f"once on {w.get('date')} at {w['time']}"}[w["kind"]]
    what = {"hunt": "look for new jobs, shortlist and draft letters (never submits)",
            "digest": "write a short status report", "followup": "draft follow-ups for old applications (never sends)",
            "apply": f"submit up to {spec.get('max_apply', 5)} approved jobs"}[spec["task"]]
    return f"{spec['name']}: {what}, {when}" + (f", focus '{spec['focus']}'" if spec.get("focus") else "")


def cmd_add(home, a):
    if a.task == "apply" and not a.allow_submit:
        T.out({"error": "Automatic submitting needs --allow-submit, and only approved jobs are ever submitted. "
                        "Ask the person first; their browser must be open and signed in at that time."}, 1)
    if not shutil.which("claude"):
        T.out({"error": "The 'claude' command is not on this computer's PATH, so a scheduled run cannot start Claude.",
               "say": "Scheduling needs Claude Code installed as a command. Ask me to check it with: ! claude --version"}, 1)
    when = parse_when(a.when)
    name = re.sub(r"[^A-Za-z0-9_-]", "-", a.name)[:40]
    spec = {"name": name, "task": a.task, "when": when, "focus": a.focus or "", "sources": a.sources or "",
            "limit": a.limit, "max_apply": a.max_apply, "created": datetime.now().strftime("%Y-%m-%d %H:%M")}
    write_runner(home, name)
    try:
        reg = register(home, name, when, dry=a.dry_run)
    except Exception as e:
        T.out({"error": f"The computer's scheduler refused: {e}",
               "say": "I couldn't add it to the computer's scheduler. I'll explain the message and the fix."}, 1)
    if not a.dry_run:
        specs = load_specs(home)
        specs[name] = spec
        save_specs(home, specs)
    T.out({"ok": True, **reg, "schedule": describe(spec),
           "say": f"Scheduled: {describe(spec)}. It runs only while the computer is on and awake; results appear in "
                  "the tracker and in schedules/logs.",
           "command_preview": " ".join(command_for(spec, home)[:3]) + " ..."})


def cmd_run(home, name):
    specs = load_specs(home)
    if name not in specs:
        T.out({"error": f"No schedule called {name}"}, 1)
    spec = specs[name]
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    log = sched_dir(home) / "logs" / f"{stamp}-{name}.md"
    try:
        r = subprocess.run(command_for(spec, home), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=3 * 3600, stdin=subprocess.DEVNULL, cwd=str(home))
        body, ok = (r.stdout or "").strip(), r.returncode == 0
        err = (r.stderr or "").strip()[-1500:]
    except FileNotFoundError:
        body, ok, err = "", False, "The 'claude' command was not found."
    except subprocess.TimeoutExpired:
        body, ok, err = "", False, "The run took more than 3 hours and was stopped."
    log.write_text(f"# {describe(spec)}\n\nRan {datetime.now():%Y-%m-%d %H:%M}, {'finished' if ok else 'FAILED'}.\n\n"
                   f"{body}\n" + (f"\n## Error\n\n```\n{err}\n```\n" if not ok and err else ""), encoding="utf-8")
    spec["last_run"] = {"at": datetime.now().strftime("%Y-%m-%d %H:%M"), "ok": ok, "log": str(log),
                        "summary": body.splitlines()[0][:200] if body else err[:200]}
    specs[name] = spec
    save_specs(home, specs)
    (Path(home) / "LATEST-RUN.md").write_text(log.read_text(encoding="utf-8"), encoding="utf-8")
    T.out({"ok": ok, "log": str(log)})


def cmd_list(home):
    specs = load_specs(home)
    rows = []
    for s in specs.values():
        lr = s.get("last_run") or {}
        rows.append({"name": s["name"], "plain": describe(s),
                     "last_run": f"{lr['at']} ({'ok' if lr['ok'] else 'failed'})" if lr else "not yet"})
    T.out({"schedules": rows, "say": "No automatic runs set up yet." if not rows else
           f"{len(rows)} automatic run(s): " + "; ".join(r["plain"] for r in rows)})


def main():
    p = argparse.ArgumentParser(description="Schedule Job Autopilot runs")
    p.add_argument("--home")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("add")
    s.add_argument("--name", required=True); s.add_argument("--task", choices=TASKS, required=True)
    s.add_argument("--when", required=True); s.add_argument("--focus"); s.add_argument("--sources")
    s.add_argument("--limit", type=int, default=30); s.add_argument("--max-apply", type=int, default=5)
    s.add_argument("--allow-submit", action="store_true"); s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("remove"); s.add_argument("name")
    s = sub.add_parser("run"); s.add_argument("name")
    s = sub.add_parser("show"); s.add_argument("name")
    s = sub.add_parser("prompt", help="Prompt text for a desktop-app scheduled task")
    s.add_argument("--task", choices=TASKS, required=True); s.add_argument("--focus"); s.add_argument("--sources")
    s.add_argument("--limit", type=int, default=30); s.add_argument("--max-apply", type=int, default=5)
    sub.add_parser("list")
    a = p.parse_args()
    home = T.resolve_home(a.home)
    if a.cmd == "prompt":
        spec = {"name": "desktop", "task": a.task, "focus": a.focus or "", "sources": a.sources or "",
                "limit": a.limit, "max_apply": a.max_apply}
        text = prompt_for(spec) + f" The data folder is {home}."
        T.out({"prompt": text, "folder": str(home),
               "steps": ["In the Claude app, open the Code tab and click Scheduled in the left sidebar.",
                         "Click New task and turn on 'Only on this computer'.",
                         f"Choose the folder {home}.",
                         "Paste the prompt, pick the schedule (for example Weekdays at 08:00) and save.",
                         "Keep the app open and the computer awake at that time."]})
    if not (home / "tracker.xlsx").exists():
        T.out({"error": f"No tracker at {home}", "say": "Set up Job Autopilot first (/job-autopilot:setup)."}, 1)
    if a.cmd == "add":
        try:
            cmd_add(home, a)
        except ValueError as e:
            T.out({"error": str(e)}, 1)
    elif a.cmd == "remove":
        unregister(a.name)
        specs = load_specs(home)
        specs.pop(a.name, None)
        save_specs(home, specs)
        for f in sched_dir(home).glob(f"run-{a.name}.*"):
            f.unlink()
        T.out({"ok": True, "say": f"Removed the automatic run '{a.name}'."})
    elif a.cmd == "run":
        cmd_run(home, a.name)
    elif a.cmd == "show":
        specs = load_specs(home)
        if a.name not in specs:
            T.out({"error": f"No schedule called {a.name}"}, 1)
        T.out({**specs[a.name], "plain": describe(specs[a.name]), "command": command_for(specs[a.name], home)})
    else:
        cmd_list(home)


if __name__ == "__main__":
    main()
