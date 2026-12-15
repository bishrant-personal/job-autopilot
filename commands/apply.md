---
description: Apply to the jobs you approved, in your own browser. Fills every field from your profile, uploads your resume and the drafted cover letter, records questions that appear mid-application, handles failures with a clear next step, and marks each job Applied, Needs you, Blocked or Unconfirmed.
argument-hint: "[optional job IDs, e.g. JOB-0003 JOB-0007]"
---

# /job-autopilot:apply

Load the `job-autopilot` skill. Read `references/fields.md`, `references/browser.md` and `references/troubleshooting.md`. Writing follows the `application-writing` skill.

Jobs for this run: $ARGUMENTS (blank = every approved job: `tracker.py jobs --approved --status shortlisted,ready,needs you`).

1. **Health first.** `tracker.py where` (say its line once), then `tracker.py doctor`. Resolve `fail` items; for jobs stuck in `Applying` or `Unconfirmed`, ask the person before touching them (never re-submit blindly).
2. **Brief and list.** `tracker.py brief`, then the approved list. Hold back jobs with a required `Needs you` field. Cap at `Daily apply cap` minus `applied_today`.
3. **Show before starting.** Print `ID | Company | Role | Match | open questions` for this run and what is held back and why. `tracker.py open --sheet Jobs`. `review` mode: wait for "go". `auto` mode: say "starting" and go. Remind once to close Excel when done looking.
4. **Per job**, one at a time, one tab:
   1. `job-set <ID> --json '{"Status":"Applying"}'`.
   2. Open `Link`. Posting closed → `Closed`, next job. Follow "Apply" to the form; gates (login, captcha, account) → troubleshooting table, Issue, next job.
   3. Extract fields. Fill standard and known fields from the brief; upload the resume (Documents) and the letter (`letters/<ID>`, as PDF if the field wants a file); fill extras from `tracker.py fields --job <ID>`.
   4. New questions on later steps: answer from the tracker if safe (`application-writing/references/answers.md`) and record with `Timing: After applying`; required and not safe → `Needs you`, Issue `required-unknown`, keep typed answers, next job.
   5. Re-extract; every required field must be `filled`. Run `checks.py facts` and `writecheck.py --kind answer` on any long answer typed during this job, and `checks.py privacy --kind field --label "<question>"` on every free-text value. High privacy findings: remove the value; if the form insists, the person types it. `review` mode: show the summary and wait for "go".
   6. Submit once. Read the page for a confirmation. Seen → `job-set <ID> --json '{"Status":"Applied","Notes":"<confirmation text or number>"}'`, its extras → `Submitted`. Not seen after one re-read → `Unconfirmed`, Issue `submit-unconfirmed`, Owner You. Never click submit twice.
   7. Any other failure: the troubleshooting table: fix once, otherwise Issue + status, next job.
   8. LinkedIn jobs: Easy Apply follows `references/linkedin.md` section 4 and its own daily cap; external ones were resolved to the company site during hunt and apply there like any other job.
5. **End.** `promote`. Print `Applied n | Needs you n | Blocked n | Unconfirmed n`, then the person's to-do list (Issues Owner You + `Needs you` questions) numbered with the next step each. `tracker.py open --sheet Dashboard`.
