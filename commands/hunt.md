---
description: Search for jobs that match your profile, plus similar roles and worth-a-try ones (company job boards, remote-job APIs, LinkedIn/Indeed via JobSpy, browser as fallback), score and shortlist the best into the Excel tracker, capture each application's extra questions, draft letters and answers, then open the tracker for your approval.
argument-hint: "[optional focus, e.g. 'remote design systems roles' or 'only my A companies']"
---

# /job-autopilot:hunt

Load the `job-autopilot` skill. Read `references/sources.md`, `references/adjacent-roles.md`, `references/fields.md` and `references/troubleshooting.md`. Writing follows the `application-writing` skill.

Focus for this run: $ARGUMENTS

1. **Where and brief.** `tracker.py where` (say its line once), then `tracker.py brief`. No target roles or no resume → stop and offer `/job-autopilot:setup`. Companies sheet empty → offer to add target companies first (it is the best source), but continue with feeds.
   `Adjacent roles` blank → build the list (`adjacent-roles.md`), save it, say it in one line, go on.
2. **Search (scripted).** `jobsearch.py run --limit 30` (add `--focus` from the focus text, `--sources companies` for "only my companies"). Report in one line: found, kept, top drop reasons, errors. `almost` has entries: name the setting and the best job it kept out ("3 more if you accept 42 days old, like ..."); they decide, never loosen it yourself. Record repeat source errors as Issues (Stage Search).
3. **LinkedIn** (Preferences `Use LinkedIn` = yes): follow `references/linkedin.md`: search in the person's browser, open kept jobs, resolve external apply links to the company's own posting, add Easy Apply jobs as they are. Other boards the script could not cover: same filters by hand in the browser. Offer `discovered_companies` from the run for the Companies sheet.
4. **Score in parallel.** Split the top candidates into batches of about 8 and launch one `job-scout` agent per batch in a single message. Merge their JSON, apply the hard stops, shortlist the top `Shortlist size` at or above `Minimum match`, and up to `Stretch jobs shown` stretch jobs with their `Gaps`, with one `tracker.py job-add --json @file` (`Fit` on every row).
5. **Is it real?** `postcheck.py <new IDs>`. `closed` → Status `Closed`. `scam?` and `late` → no draft, no pre-scan; list them apart with the reason ("probably too late: interviews are under way"). `check` → the reason in Notes and one line in the table.
6. **Pre-scan and company research in parallel**, all in one message. `company.py need <IDs>`, then one `company-scout` per company whose job gets a letter or asks "why us" (`references/company-research.md`). Scouts that return `open_in_browser` and `thin`: with the person there, read at most 3 of those pages in their browser as that guide says. Launch `form-scout` agents (2-3 jobs each, one message) for jobs on public ATS forms; they use `jobsearch.py fields` headless and record extras. Jobs they return as `needs_browser`: `sitebrowser.py open "<link>"`, do NOT fill, sign in or submit, read its fields once. Record extras with `field-add` (Timing `Before applying`): drafted where the tracker allows (`application-writing/references/answers.md`), `Needs you` where it does not. Closed posting → `Closed`. A sign-in page is fine: note it, apply handles it.
7. **Draft and review in parallel.** When the company notes are in: one `letter-writer` agent per job whose form takes a letter (or every job if Preferences `Cover letters` is `always`; stretch jobs only once approved), all in one message, with that job's `company_questions`. Then one `draft-reviewer` per draft. Drafts with `revise`: apply the fixes (or send them back to a writer once). A draft with `needs_confirming` sentences: show them with the job; until the person says yes, the job is not `Ready`. Collect every `open_questions` item for the person; a missing story detail is worth asking for, it makes every later letter better. Save the answer to **Stories**.
8. **Show it.** Print a compact table:

   `ID | Company | Role | Match | Fit | Open Qs | Why it fits`

   with one line under each job that has a letter: what the company cares about and the link it came from (`company_detail`, `company_link`),

   then the stretch jobs under "Worth a try, though you don't meet everything": `ID | Company | Role | Match | Missing`,

   then every `Needs you` question numbered and grouped by job. Then `tracker.py open --sheet Jobs` so the workbook opens in Excel (Dashboard has the same to-do list).
9. **Approval.** One line: "Mark Approve = Yes in the sheet (save and close Excel), or tell me the IDs. Answer the numbered questions here or in Extra Fields." Stretch jobs need to be named; "all" does not include them. Record chat approvals with `approve`, answers with `field-set ... State: Confirmed`, then `promote`.
10. Approved jobs with no open required questions → `Ready`. Offer `/job-autopilot:apply`.
