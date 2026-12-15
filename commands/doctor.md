---
description: Check Job Autopilot's health and walk through anything stuck. Checks the environment, the tracker and your profile; resolves jobs stuck mid-application or not confirmed; then goes through open issues one by one with the fix for each.
argument-hint: "[optional job ID or issue ID to focus on]"
---

# /job-autopilot:doctor

Talk to the person in plain words with `references/plain-help.md`: one problem at a time, what happened, why, what you are doing, the one step they take. Fix what you can yourself and check it worked.

Load the `job-autopilot` skill and read `references/troubleshooting.md`.

Focus: $ARGUMENTS (blank = everything).

1. `tracker.py doctor`. Print one line per `fail` and `warn` with its fix. Fix what is Claude's to fix now (install openpyxl, restyle an old workbook after Excel is closed, re-link a moved document).
2. **Stuck jobs.** For each job in `Applying` or `Unconfirmed`: ask the person (AskUserQuestion, one question per job: "Did <Company> <Role> go through? Check your email for a confirmation.", options: went through / did not / not sure). Went through → `Applied`. Did not → `Ready`. Not sure → leave `Unconfirmed`.
3. **Open issues.** `tracker.py issues --open`. Group by Owner:
   - Owner You: list each with its `Next step`, numbered. Ask which are done; set those `Fixed` and their jobs back to `Ready`.
   - Owner Claude: try the fix from the troubleshooting table once. Worked → `Fixed`. Not → update `Next step` with what was tried and set Owner You if it needs the person.
4. **Questions that need the person.** `tracker.py fields --open`: list the `Needs you` ones numbered by job; record answers given in chat (`field-set ... State: Confirmed`), then `promote`.
5. **Search health** (only if the person says searches find too little or too much): run `jobsearch.py explain "<a title they want>"` and suggest one or two Preferences changes.
6. End with one line: `fail n | warn n | issues open n | ready to apply n`, then `tracker.py open --sheet Dashboard`.
