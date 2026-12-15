---
description: Open the Job Autopilot Excel tracker (Dashboard first) and print a short status summary with what needs you.
argument-hint: "[sheet name, default Dashboard]"
---

# /job-autopilot:sheet

Load the `job-autopilot` skill.

1. `tracker.py where` → say its line (where the file is, last saved). `tracker.py brief` → one line of counts by status, `applied_today` against the daily cap, open issues.
2. `tracker.py fields --open` and `tracker.py issues --open` → if any, list what needs the person, numbered, with the next step.
3. `tracker.py open --sheet "$ARGUMENTS"` (blank = Dashboard). Mention `INDEX.md` in the same folder for the Markdown view of their profile.
