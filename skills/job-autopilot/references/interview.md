# Setup interview

Goal: fill the tracker with everything an application can ask for, in as few questions as possible. Documents first, questions only for the gaps.

## 0. Folder, then everything in one go

1. `tracker.py where`. If a tracker exists, say its `say` line, run `gaps`, and fill only what is missing.
2. No tracker: ask where to keep the data folder (AskUserQuestion): `~/JobAutopilot` (default), `~/Documents/JobAutopilot`, a folder in their own workspace, or another path. Explain in one line that it holds their personal data as an Excel tracker plus Markdown files, and stays on this machine. Run `tracker.py init --home "<folder>"`. Inside a git repo is fine: the folder gets a `.gitignore` that keeps it out of commits; say so. In Cowork or chat the folder must be inside the folder they shared with Claude (otherwise it is lost when the session ends): offer `<shared folder>/JobAutopilot`. Say the `say` line from `init`: where the file is, and that later sessions find it on their own. To move it later: `tracker.py move <new folder>`.
3. **One intake message** (the person answers what they can, in any order; the rest comes from documents and follow-ups):
   - resume, 3-5 cover letters, education material, portfolio or work samples (files or links);
   - roles they want, seniority, locations and work mode, minimum salary, industries, companies to avoid, deal-breakers;
   - the country they live in, every other country where they may legally work, whether they need visa sponsorship, notice period, earliest start, relocation (the search leaves out jobs that hire only elsewhere, so this comes before any search);
   - 10-30 companies they would love to work at;
   - which browser to use, and whether to use LinkedIn (their own logged-in browser, low volume);
   - whether I may create accounts on company job sites for them when one is needed, and accept those sites' account terms;
   - how hands-on they want to be: review every application, or apply on approval;
   - anything about their situation that should shape the search (career change, gap, returning, a deadline).
4. Ask which browser to give control to (AskUserQuestion): Chrome (Claude in Chrome extension), Claude desktop browser, Edge, Firefox. Save it with `kv Preferences --json '{"Browser":"chrome"}'` and follow `browser.md` to check it connects. Do the check now, not mid-application.

## 1. Documents first (the fast path)

Ask for, in one message:
- resume / CV (PDF or DOCX), and LinkedIn profile PDF if they have one;
- 3 to 5 cover letters they wrote and liked (files, or pasted text);
- education material: degree certificates, transcripts, course certificates;
- portfolio, case studies, publications, other writing (links or files).

For each file:
- copy it into the data folder (`docs/` for resume and education material, `profile/samples/` for letters and writing), keep the original name;
- add a row to **Documents** (`Name`, `Kind` = resume / cover letter sample / transcript / certificate / portfolio / other, `File` = the copied path, `Use for`);
- read it and extract rows: resume → Profile, Experience, Education, Works; transcript or certificate → Education (grade, coursework); portfolio → Works.

Write extractions in batches (one `kv Profile`, one `add Experience` with all rows, and so on). Highlights are the person's real achievements with numbers where the source has them; do not polish them into claims the source does not make.

## 2. Ask only the gaps

Run `gaps`. Ask the missing items in small groups (3 to 5 per message), plain words, examples in brackets. Use AskUserQuestion for fixed choices (work mode, relocation, sponsorship, voluntary-questions policy, apply mode). Order:

1. Target: roles, seniority, locations, work mode, minimum salary, industries, companies to avoid, deal-breakers.
2. Eligibility: work authorization, sponsorship, notice period, earliest start, relocation, salary expectation (a number or range they are happy to see typed into a form).
3. Contact and links still missing.
4. Anything the documents did not cover: gaps in work history, side projects, volunteering, awards, languages, tools.
5. Writing: if fewer than 3 cover letters, ask for any other writing they did themselves (emails, posts, essays). Two samples is the floor; say style matching will be rougher.

## 3. Stories, understanding and target companies

- **Years per skill:** for the top 8-10 skills and tools, ask "years using it, roughly". Save each as an Answer Bank row (`Question`: `Years with <skill>`, `Answer`: the number, `Tags`: years). LinkedIn and many ATS forms ask exactly this.
- **Understanding and context:** write `profile/understanding.md` (what they want and why, what they are proud of in their words, how they talk about themselves, things to avoid) and `profile/context.md` (search status, timeline, constraints) from the conversation. Short bullets, their words where possible. These two are hand-written; everything else in `profile/` is generated from the tracker.

- **Stories:** build 5-10 STAR+R stories with the person (`application-writing/references/stories-and-bullets.md` has the interview prompts). One `add Stories` call. These feed every letter and "describe a time" answer.
- **Target companies:** ask for 10-30 companies they would love to work at (and "companies like X"). Find each careers URL, `jobsearch.py detect <urls>`, then one `add Companies` call with `Company`, `Careers URL`, `ATS`, `Board token`, `Priority`. These are searched by API, no browser needed.
- **Adjacent roles:** build the list with `adjacent-roles.md` and save it. Mention that jobs where they miss some requirements are shown separately.
- **Sign-ins:** save `Create accounts` (yes / no). For sites where they already have an account: `accounts.py add <site>` opens a small window for the password. Never ask for a password in chat.
- **Search filters:** fill `Title must include any`, `Title exclude`, `Must have keywords`, `Deal-breakers`, `Remote regions accepted`, `Can work in` in Preferences. Check with `explain "<title>" --location "United States" --mode remote` that a job hiring only elsewhere is dropped. Check with `jobsearch.py explain "<a title they want>"` and `explain "<a title they do not want>"` that the filters behave.

## 4. Answer Bank

Show the seeded common questions (`rows "Answer Bank"`). Draft an answer for each from the profile in their voice, show them as a short numbered list, and save what they approve (`update "Answer Bank" --row N`). Leave blank anything they skip; it becomes `Needs you` later.

## 5. Writing style

Follow `writing.md` to write `profile/style.md` and the **Writing** sheet rows. Show the person the 6 to 10 rules in one short block and ask "does this sound like you?" once.

## 6. Run settings

Confirm with one AskUserQuestion block: shortlist size (default 10), minimum match (70), daily apply cap (15), apply mode (`auto` submits approved jobs, `review` stops before each submit). Save to Preferences.

## 7. Finish

Run `tracker.py doctor`, fix what it flags, then `open --sheet Dashboard` so they see their data, and say in two lines what is filled and what is still blank. Offer `/job-autopilot:hunt` next. For applying on company sites: `python -m pip install --user playwright keyring` (it uses their Chrome or Edge). Optional, for LinkedIn/Indeed without the browser: `python -m pip install -U python-jobspy` (ask first).
