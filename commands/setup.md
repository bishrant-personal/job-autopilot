---
description: Set up Job Autopilot. Asks where to keep your data folder, then collects your resume, background, work, education material, target companies and 3-5 cover letters, learns your writing style, and stores it all locally (Excel tracker + Markdown files).
argument-hint: "[data folder]"
---

# /job-autopilot:setup

Load the `job-autopilot` skill and follow `references/interview.md` from start to finish.

Data folder: $ARGUMENTS (blank = run `tracker.py where`; no tracker yet = ask where to keep it).

- If a tracker already exists, say where it is (the `say` line) and fill only the gaps.
- First the folder, then one intake message that asks for everything at once; documents before questions; follow-ups only for what is still missing (`tracker.py gaps`).
- Fixed choices through AskUserQuestion. Plain words.
- Write `profile/understanding.md` and `profile/context.md` before finishing.
- Save the adjacent roles and whether accounts may be created (`references/adjacent-roles.md`, `references/company-sites.md`).
- Check the chosen browser connects (`references/browser.md`) and the helper window opens (`sitebrowser.py start`, then `stop`).
- Run `checks.py audit` once and mention any warning in one line.
- End with: where the folder and tracker are (they will be found again in later sessions), what is filled, what is still blank, and `tracker.py open --sheet Profile`.
