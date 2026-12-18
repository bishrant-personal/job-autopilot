---
description: Apply to the jobs you approved, on company sites and LinkedIn. Finds the way to each form, signs in or makes an account if you allowed it, fills every field from your profile, uploads your resume and the drafted cover letter, records questions that appear mid-application, handles failures with a clear next step, and marks each job Applied, Needs you, Blocked or Unconfirmed.
argument-hint: "[optional job IDs, e.g. JOB-0003 JOB-0007]"
---

# /job-autopilot:apply

Load the `job-autopilot` skill. Read `references/company-sites.md`, `references/fields.md` and `references/troubleshooting.md` (`references/browser.md` and `references/linkedin.md` only for Easy Apply jobs). Writing follows the `application-writing` skill.

Jobs for this run: $ARGUMENTS (blank = every approved job: `tracker.py jobs --approved --status shortlisted,ready,needs you`).

1. **Health first.** `tracker.py where` (say its line once), then `tracker.py doctor`. Resolve `fail` items; for jobs stuck in `Applying` or `Unconfirmed`, ask the person before touching them (never re-submit blindly).
2. **Brief and list.** `tracker.py brief`, then the approved list. **Still open?** `postcheck.py <all their IDs>` at the start of every run, LinkedIn jobs too (submit refuses jobs not checked today): `closed` → `Closed`; `late` (interviews under way, or old and not on a live company board) and `scam?` → hold back with the reason. Those are sent only if the person, having heard why, names the job. `check` with "posted N days ago": say it, and apply to the newer jobs first. Hold back jobs with a required `Needs you` field. Cap at `Daily apply cap` minus `applied_today`.
   **Prepared?** `effort.py plan <IDs>`: for jobs under `prepare_now`, do `references/effort.md`, "Prepare", and show the drafts and questions first. With `Apply mode` `auto` and nothing to confirm, go on.
3. **Show before starting.** Print `ID | Company | Role | Match | open questions` for this run and what is held back and why. `tracker.py open --sheet Jobs`. `review` mode: wait for "go". `auto` mode: say "starting" and go. Remind once to close Excel when done looking.
4. **Per job**, one at a time, one tab:
   1. `job-set <ID> --json '{"Status":"Applying"}'`. Any page on the way that says the role is closed, on hold or already interviewing: stop, `Closed` or hold back.
   2. `sitebrowser.py open "<Link>" --title "<Role>"` and follow the loop in `company-sites.md`: it walks to the form, and you handle sign-in, accounts and codes. Posting closed → `Closed`, next job. Payment → stop, tell the person. A LinkedIn `Link` whose job is external: resolve it first (`linkedin.md` section 3) and save the company link on the job.
   3. Read the fields. Fill standard and known fields from the brief; upload the resume (Documents) and the letter (the job's `Cover letter` path, as PDF if the field wants a file); fill extras from `tracker.py fields --job <ID>`.
   4. New questions on later steps: answer from the tracker if safe (`application-writing/references/answers.md`) and record with `Timing: After applying`; required and not safe → `Needs you`, Issue `required-unknown`, keep typed answers, next job.
   5. Re-extract; every required field must be `filled`. Run `checks.py facts` and `writecheck.py --kind answer` on any long answer typed during this job, and `checks.py privacy --kind field --label "<question>"` on every free-text value. High privacy findings: remove the value; if the form insists, the person types it. `review` mode: show the summary and wait for "go".
   6. Submit once (`sitebrowser.py submit --job <ID>`; it refuses unapproved jobs, gaps and repeats). Read the page for a confirmation. Seen → `job-set <ID> --json '{"Status":"Applied","Notes":"<confirmation text or number>"}'`, its extras → `Submitted`. Not seen after one re-read → `Unconfirmed`, Issue `submit-unconfirmed`, Owner You. Never click submit twice.
   7. Any other failure: the troubleshooting table: fix once, otherwise Issue + status, next job.
   8. LinkedIn jobs: Easy Apply follows `references/linkedin.md` section 4 and its own daily cap; external ones apply on the company site like any other job.
   9. Captchas: carry on with the other jobs and collect them; at the end ask the person to tick them one after another (`wait`).
5. **End.** `sitebrowser.py stop`. `promote`. Print `Applied n | Needs you n | Blocked n | Unconfirmed n`, any accounts made, then the person's to-do list (Issues Owner You + `Needs you` questions) numbered with the next step each. `tracker.py open --sheet Dashboard`.
6. **A person, not only a form.** For the best matches just applied to (85+), offer once to draft a short message to someone there (`application-writing/references/messages.md`). `tracker.py quiet`: anything under `follow_up_now` gets the same offer. The person sends them.
7. **What to work on.** `growth.py due`. Due → give the short review in `references/growth-review.md` (5 points at most). Not due → skip it silently.
