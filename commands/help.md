---
description: Plain-language guide to Job Autopilot and where things stand right now. Use when you're not sure what to do next or something isn't working.
argument-hint: "[optional: your question, e.g. 'why didn't it apply?']"
---

# /job-autopilot:help

Load the `job-autopilot` skill and `references/plain-help.md`. The person is probably not a developer: plain words, no file paths unless they need to click one, no error text.

Question: $ARGUMENTS

1. `tracker.py where`. No tracker: say what Job Autopilot does in two sentences and offer to set it up. Stop there.
2. Otherwise, one short status: where their tracker is, jobs by status, applied today, the next scheduled run (`schedule.py list`), how many things need them.
3. If they asked something, answer it. For "why didn't it apply / it's not working": run `tracker.py doctor` and `tracker.py issues --open`, take the most important problem, and explain it with plain-help: what happened, why, what you'll do, what they do (one exact step). Do the fix yourself when you can, then check it worked.
4. End with three things they can say next, picked for where they are (for example "find me jobs", "apply to the ones I approved", "look for jobs every weekday at 8am").
