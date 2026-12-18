---
description: Search for jobs that match your profile, plus similar roles and worth-a-try ones (company job boards, remote-job APIs, LinkedIn/Indeed via JobSpy, browser as fallback), score and shortlist the best into the Excel tracker, capture each application's extra questions, draft letters and answers, then open the tracker for your approval.
argument-hint: "[optional focus, e.g. 'remote design systems roles' or 'only my A companies']"
---

# /job-autopilot:hunt

Load the `job-autopilot` skill. Read `references/sources.md`, `references/adjacent-roles.md`, `references/fields.md` and `references/troubleshooting.md`. Writing follows the `application-writing` skill.

Focus for this run: $ARGUMENTS

1. **Where and brief.** `tracker.py where` (say its line once), then `tracker.py brief`. No target roles or no resume → stop and offer `/job-autopilot:setup`. `gaps` says `where_they_may_work` is unknown → ask first: the country they live in and any other countries where they may legally work (`kv Profile` Country, `kv Preferences` Can work in). Never search without it: "remote" jobs often hire in one country only. Companies sheet empty → offer to add target companies first (it is the best source), but continue with feeds.
   `Adjacent roles` blank → build the list (`adjacent-roles.md`), save it, say it in one line, go on.
2. **Search (scripted).** `jobsearch.py run --limit 30` (add `--focus` from the focus text, `--sources companies` for "only my companies"). Report in one line: found, kept, top drop reasons (say how many were "not open to where you may work"), errors. `almost` has entries: name the setting and the best job it kept out ("3 more if you accept 42 days old, like ..."); they decide, never loosen it yourself. Record repeat source errors as Issues (Stage Search).
3. **LinkedIn** (Preferences `Use LinkedIn` = yes): follow `references/linkedin.md`: search in the person's browser, open kept jobs, resolve external apply links to the company's own posting, add Easy Apply jobs as they are. Other boards the script could not cover: same filters by hand in the browser. Offer `discovered_companies` from the run for the Companies sheet.
4. **Score in parallel.** Split the top candidates into batches of about 8 and launch one `job-scout` agent per batch in a single message. Merge their JSON, apply the hard stops, shortlist the top `Shortlist size` at or above `Minimum match`, and up to `Stretch jobs shown` stretch jobs with their `Gaps`, with one `tracker.py job-add --json @file` (`Fit` on every row).
5. **Is it real?** `postcheck.py <new IDs>`. `closed` → Status `Closed`. `not open` → Status `Skipped`, with where they hire in Notes; list them apart in one line. `scam?` and `late` → no draft, no pre-scan; list them apart with the reason ("probably too late: interviews are under way"). `check` → the reason in Notes and one line in the table.
6. **Show it, before spending more.** Print a compact table:

   `ID | Company | Role | Match | Fit | Effort | Why it fits`

   then the stretch jobs under "Worth a try, though you don't meet everything": `ID | Company | Role | Match | Missing`. `Effort` is what the job gets if they approve it (`effort.py plan`, the list `on_hold`). Then `tracker.py open --sheet Jobs`.
7. **Approval.** One line: "Mark Approve = Yes in the sheet (save and close Excel), or tell me the IDs. I research the companies and write the letters only for those. Change Effort to Full, Standard or Light if you want more or less for one." Stretch jobs need to be named; "all" does not include them. Record chat approvals with `approve`. No answer yet: stop here.
8. **Prepare the approved jobs** as `references/effort.md`, "Prepare", says: forms, plan, research, letters, second read. Record extra questions with `field-add` (Timing `Before applying`): drafted where the tracker allows (`application-writing/references/answers.md`), `Needs you` where it does not. Closed posting → `Closed`. Save new story details to **Stories**.
9. **Show the drafts.** One line per job with a letter: what the company cares about and its link (`company_detail`, `company_link`). Then every `Needs you` question, `open_questions` item and `needs_confirming` sentence, numbered and grouped by job. Answers: `field-set ... State: Confirmed`, then `promote`. Until they say yes to a `needs_confirming` sentence, that job is not `Ready`.
10. Approved and prepared, no open required questions → `Ready`. Offer `/job-autopilot:apply`.
