---
description: Run Job Autopilot automatically at set times. For example search every weekday morning, a Friday summary, or follow-up drafts. Works in the Claude desktop app and in the terminal.
argument-hint: "[what and when, e.g. 'find remote design jobs every weekday at 8am']"
---

# /job-autopilot:schedule

Load the `job-autopilot` skill. Plain words throughout.

Request: $ARGUMENTS

1. Turn the request into: task (`hunt` search and draft; `digest` status summary; `followup` draft follow-ups; `apply` submit approved jobs), when (`daily HH:MM`, `weekdays HH:MM`, `weekly mon,thu HH:MM`, `once YYYY-MM-DD HH:MM`), and focus. Ask only what is missing, in one question.
2. `apply` on a schedule: confirm with the person first. It submits only approved jobs, at most `--max-apply`, and needs their browser open and signed in at that time. Without a clear yes, schedule `hunt` instead.
3. Pick the route:
   - **This session can create scheduled tasks** (Claude desktop app, Code tab, a local session): get the text with `schedule.py prompt --task <task> [--focus ..]` and create the task with it: local only, folder = the data folder, the chosen time. If you can't create it yourself, give the person the `steps` from that output, one per line.
   - **`claude` command available** (terminal): `schedule.py add --name <short-name> --task <task> --when "<when>" [--focus ..] [--allow-submit --max-apply N]`.
   - **Neither** (chat only): say that automatic runs need the Claude desktop app's Code tab or a terminal; offer to run it now instead.
4. Confirm in one sentence: what will run, when, and that it runs only while the computer is on and awake (and the app open, for the app route). Mention where results show up: the tracker's Dashboard, and `LATEST-RUN.md` in their job folder.
5. List or remove: `schedule.py list`, `schedule.py remove <name>` (terminal route), or the Scheduled sidebar (app route).
