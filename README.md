# Job Autopilot

**New here? Read [START-HERE.md](START-HERE.md).** Giving this to an AI to install? It follows [FOR-YOUR-AI.md](FOR-YOUR-AI.md).

A Claude Code plugin that learns who you are once, then finds jobs you actually want and applies to them for you, from a local Excel tracker, in the browser you choose.

## Install

From GitHub, in Claude Code (app or terminal), always the latest version:

```
/plugin marketplace add bishrant-personal/job-autopilot
/plugin install job-autopilot@job-autopilot
```

To update later, type `/plugin`, open **Marketplaces**, pick `job-autopilot` and choose **Update marketplace**. Or from a downloaded zip:

Claude chat or Cowork: Customize > Plugins > Add > Upload plugin, pick `job-autopilot.plugin`. Claude Code in the app or a terminal: run `python scripts/install.py` from the unzipped folder, or by hand (terminal):

```bash
claude plugin marketplace add <path to this folder>
claude plugin install job-autopilot@job-autopilot
```

Update after changes: `claude plugin marketplace update job-autopilot` then `claude plugin update job-autopilot@job-autopilot`, and restart Claude Code.

Needs Python 3.9+ with `openpyxl`, `playwright` and `keyring` (`python -m pip install openpyxl playwright keyring`) and Chrome or Edge. LinkedIn also needs one browser connection: the Claude in Chrome extension, the Claude desktop browser, or Playwright MCP for Edge or Firefox. Optional: `python -m pip install -U python-jobspy` (Python 3.10+) to search LinkedIn, Indeed and Glassdoor without the browser, and `python -m pip install playwright && python -m playwright install chromium` to read JavaScript-only pages without it.

## Use

| Command | What happens |
|---|---|
| `/job-autopilot:setup` | Asks where to keep your data folder, then you hand over your resume, 3-5 cover letters, education material and work. It fills the tracker, asks only what is missing, builds your story bank and target-company list, and writes a style guide from your letters. |
| `/job-autopilot:hunt` | Searches company job boards and remote-job APIs by script (and LinkedIn/Indeed through JobSpy, or the browser), filters by your preferences, and scores the matches. It opens the tracker for your approval, then researches the companies, checks the forms for extra questions, and drafts letters and answers for the jobs you approved. |
| `/job-autopilot:apply` | Shows what it will apply to, then applies to approved jobs one at a time, on company sites and LinkedIn, recording every answer and every problem. |
| `/job-autopilot:improve` | Looks across the jobs you applied to and says what to work on: what your CV leaves out, what your portfolio doesn't show, which skills keep coming up. |
| `/job-autopilot:interview` | Gets you ready for an interview: likely questions with your own true story for each, questions to ask them, and a practice round. |
| `/job-autopilot:doctor` | Health check, then a walk-through of stuck applications and open issues with the fix for each. |
| `/job-autopilot:sheet` | Opens the tracker on the Dashboard with a status line. |
| `/job-autopilot:schedule` | Runs a search, a summary or follow-up drafts automatically at set times (app: Scheduled tasks; terminal: the computer's scheduler). |
| `/job-autopilot:help` | Plain-language guide, where things stand, and why something failed, fixed with you step by step. |

## Where jobs come from

| Source | Covers |
|---|---|
| Company boards (scripted, free) | Greenhouse, Lever, Ashby, Workable, Recruitee, SmartRecruiters, Workday, Breezy, Personio: the companies you list in the Companies sheet |
| Company websites | Careers pages without a public board: add the URL in Companies and it reads the page and each posting |
| LinkedIn (your browser) | Searches in your own logged-in browser, follows "Apply on company website" to the company's real posting and applies there; Easy Apply at a low daily cap. Stops at any security check |
| Remote feeds (scripted, free) | Remotive, RemoteOK, Himalayas, Arbeitnow |
| Job boards | LinkedIn, Indeed, Glassdoor, ZipRecruiter, Naukri, Bayt, Seek through JobSpy; the browser otherwise |

Results from boards and LinkedIn are matched back to the company's own posting where one exists, and companies found that way are suggested for your Companies sheet.

Pages without a public API are read with `jobsearch.py page`. It uses plain HTTP first and Playwright (headless Chromium) only when a page needs JavaScript. It respects robots.txt, and when a site shows a bot check it stops and hands the page to your own browser. It never tries to get past bot protection.

## Only jobs you can apply for

Job feeds call a job "remote" and still hire in one country. The search reads where each job hires: the feed's location field, the company's own job board (it looks up the company's Ashby, Greenhouse or Lever board by name when the feed links only to itself), and sentences in the posting like "must be based in the US" or "open to candidates in the EU". A job is kept only when one of them names a place you may work in, or names no place at all. Working US hours or overlapping with a time zone is not mistaken for living there.

You may work in the country in your Profile, and in any country you add under `Can work in` in Preferences. An office job abroad is kept only when you are willing to relocate and the posting offers visa sponsorship or relocation help. `postcheck.py` checks it again against the company's board before anything is written, and the submit step refuses a job that is `not open` to you.

Filters come from the Preferences sheet: title words to include and exclude, locations, work mode, remote regions, posting age, deal-breakers, must-have keywords and minimum salary. To see why a title was dropped, run `jobsearch.py explain "<title>"`.

## Similar roles and worth-a-try jobs

Every hunt covers three groups, shown in the tracker's `Fit` column:

- **Primary**: the roles you asked for.
- **Adjacent**: other titles with much the same work and requirements. A graphic designer also sees brand, visual and marketing designer jobs. Edit the list in Preferences.
- **Stretch**: jobs where you miss some requirements, listed separately with what is missing. You decide whether to try.

## Is the job real and still open?

`postcheck.py` looks at every shortlisted job before anything is written, and again on the day it applies. It asks the company's own job board whether the job is still listed, looks for a passed deadline or words like "interviews are under way", and reads the posting for things real employers don't ask for: fees, bank details, cheques for equipment, chat-app-only contact. Closed jobs are dropped. Jobs that are probably near the end (interviewing, or over 45 days old and not on a live company board) and suspicious ones are held back with the reason, and you decide. The submit step refuses a job without a fresh check. It can't know about a company that is choosing someone and says so nowhere.

## Effort

Research and letters start only after you approve a job, and the work fits the chance:

| Level | Which jobs | What they get |
|---|---|---|
| Full | Match 85 or more, the best 3 a day | Deep company research, a full letter, always read a second time |
| Standard | Other good matches, and stretch jobs you approve | A few company pages and a full letter, read a second time only if something is off |
| Light | Long shots, and forms that ask for no writing | No research, a short letter only if it is required |

Set `Effort` on any job to choose yourself. In Preferences, `Highest effort` saves usage everywhere. Facts are checked the same way at every level.

## Fitting the company

Before a letter is written, a `company-scout` reads what the company publishes: its site, values, careers page, blog, and what people on the team have written about their work. It saves 2 to 10 short notes in `companies/`, each with a quote and a link. `company.py` checks that every quote is really on that page and drops the ones that aren't.

The letter uses one or two of those notes, where they meet something you have really done, and leans towards the company's tone without losing your voice. It won't say "I share your values". The checks flag that, along with company sentences pasted back, naming someone who was only looked up, and "I read your post" when you haven't.

When a site says little or refuses programs, it looks elsewhere: what the company repeats in all its job ads, its site map and feed, its teams' blogs, Wikipedia, GitHub, podcasts with its people, posts many people shared, and recent news. A page that refuses is never forced. It can be opened in your own browser instead, if you are there.

Only public, work-related pages are read. Pages follow robots.txt, and places with a public API (Wikipedia, GitHub, Apple podcasts) are asked through it. LinkedIn profiles are not read by script, and nothing about you is sent.

`python tests/test_company.py` checks this and the job check against a fake company site.

## When nobody answers

After applying, it offers to draft a short message to someone at the company, and one follow-up after 10 days (`tracker.py quiet` keeps count). You send them. After 45 days it tells you to stop waiting.

## Applying on company sites

`sitebrowser.py` opens a helper window (your Chrome or Edge with its own profile) and finds the way from any link to the form: LinkedIn redirects, cookie banners, Apply buttons, new tabs, "apply manually", embedded and multi-step forms. Then it fills, uploads and submits once.

- **Sign-ins**: it signs in with saved accounts and, if you allow it, creates accounts where a company requires one. Passwords live in your computer's keychain. Claude never sees them, and each is only typed on the site it was saved for.
- **Payments**: it stops and tells you.
- **Captchas**: it does not solve them. Everything else is filled first, so you tick one box and it carries on.
- **Sites that refuse the helper window** are opened in your own browser instead.

`python tests/test_sitebrowser.py` checks all of this against a fake company site on your computer.

## Your data folder

You choose where it lives (default `~/JobAutopilot`; a folder in your own workspace works too, and it keeps itself out of git). Later sessions find it on their own, and every session starts by telling you where it is. `tracker.py move <folder>` moves it.

```
INDEX.md          router: which file to read for which task, with sizes
tracker.xlsx      the Excel tracker
profile/          personal.md, skills.md, experience.md, education.md, works.md, stories.md,
                  answers.md, preferences.md (generated from the tracker on every save)
                  understanding.md, context.md, style.md (written with you)
companies/        what each company says about itself, with links
interviews/       one prep page per interview
docs/ letters/    your files, and one letter per job
postings/         the text of each job, kept because postings close
accounts.json     which job sites have an account (no passwords)
browser-profile/  the helper window's own profile (its sign-ins)
```

Claude reads `INDEX.md` and then only the files a task needs, which keeps token use low.

## The tracker

`tracker.xlsx`, with tabs grouped by colour:

- **Dashboard**: pipeline counts, today against your daily cap, and a "What needs you" list that refreshes on every change.
- **Jobs**: one row per job, with Approve, Status (coloured), a Match colour scale, Fit, what is missing, link, letter and open-question count.
- **Extra Fields**: every extra question a site asks, with the answer, where it came from, when it was captured (before or during the application) and its state.
- **Issues**: every failure, what happened, the next step, and who owns it (you or Claude).
- **Companies** and **Preferences**: what to search and how to filter.
- Profile, Experience, Education, Works, Stories, Writing, Answer Bank, Documents, Log.
- **Improve**: what to work on next, why, and how long it takes.

Every sheet has filters, alternating row colours that stay alternating when you filter, and row heights that fit the text. You can edit the workbook in Excel. Changes made while Excel has it open wait in a queue and are written once it closes. `tracker.py restyle` rebuilds an older workbook in the current layout and keeps a backup.

## Writing and checks

The `application-writing` skill drafts cover letters, answers, STAR stories and resume bullets from your real data, in your voice. It comes with guides to narrative and storytelling, sentence craft and editing, and hiring knowledge (ATS, regional norms, legal questions). It also has 50 worked samples. Each letter is built around one true moment that answers the company's problem; when your data has no such moment, it asks you for one.

Every draft goes through three checks before you see it:

- `writecheck.py`: AI-sounding writing (clichés, AI vocabulary, em dashes, stacked triplets, "-ing" tails, flat rhythm), and letters that only list, never speak to the reader, or reuse another letter's opening. It respects the habits in your own style guide.
- `checks.py facts`: every number, years claim, employer, skill and credential must be in your data. A skill only the posting mentions can't be claimed as yours.
- `checks.py privacy`: identity numbers, bank and card details, passwords, protected characteristics and other people's contact details. `checks.py audit` checks where your data folder sits (git, cloud sync).

## What to work on next

After every 5 applications (change it in Preferences), `growth.py` counts what those postings asked for and compares it with your data, your CV and your portfolio. You get at most 5 points, quickest wins first, each with its reason ("5 of 8 ask for it"). They are saved in the Improve sheet, and the next review starts with what moved.

Ask "what is working?" to see which kinds of jobs, sources and letters get answers (`growth.py replies`). Under 20 applications it says the numbers are too small.

`python tests/test_growth.py` checks the counting and the fact check. `python tests/test_effort.py` checks the effort levels and their limits. `python tests/test_tracker.py` checks that the tracker never loses what you entered and that the search keeps the right jobs.

## Parallel agents

Hunting fans out to five agents that run at the same time:
- `job-scout` scores candidates;
- `form-scout` pre-scans application forms headless;
- `company-scout` reads up on one company;
- `letter-writer` drafts and checks a letter;
- `draft-reviewer` reads each draft cold as a hiring manager would.

Submitting is never parallel: one browser, one job at a time.

## Ground rules

- It never invents facts. Anything it cannot answer from your data comes back to you as **Needs you**.
- It submits only jobs you approved, up to a daily cap, one at a time.
- It handles sign-ins and accounts on company sites. It stops at payments, captchas, phone codes, assessments and ID checks, and hands them to you.
- If a submit was not confirmed, the job is marked **Unconfirmed** and is never resubmitted automatically.
- Some boards, LinkedIn among them, restrict automated use in their terms. LinkedIn is used only in your own logged-in browser, at a low cap, and only if you say yes in setup. External applications go to the company's own site.
- It never types identity numbers, bank or card details; you do that.
- Everything stays on your machine. Your data leaves it only through the application forms you approved and as search keywords sent to job APIs. Company research sends only the company's name.

## Prior art this borrows from

- [career-ops-hq/career-ops](https://github.com/career-ops-hq/career-ops): scoring dimensions, story bank, "reformulate, never fabricate", and a number check before generating documents.
- [LeoLaborie/claude-apply](https://github.com/LeoLaborie/claude-apply): deterministic scanning of public ATS APIs, with Claude used only for reading and writing; a filter explainer.
- [neonwatty/job-apply-plugin](https://github.com/neonwatty/job-apply-plugin): fail-closed answers, and uncertain submits held for checking instead of retried.
- [suxrobGM/jobpilot](https://github.com/suxrobGM/jobpilot): daily limit and a "needs you" queue.
- [speedyapply/JobSpy](https://github.com/speedyapply/JobSpy): job-board scraping (optional dependency), including LinkedIn's direct apply URLs.
- [wodsuz/EasyApplyJobsBot](https://github.com/wodsuz/EasyApplyJobsBot), [GodsScion/Auto_job_applier_linkedIn](https://github.com/GodsScion/Auto_job_applier_linkedIn): LinkedIn Easy Apply flows. They skip external applications, which is the gap this plugin's company-site layer fills.
- [Resume-Matcher](https://github.com/srbhr/Resume-Matcher) and similar tools: comparing a CV with job postings. Here it runs across all your applications and covers the portfolio too.
- Wikipedia's "Signs of AI writing" guide: the pattern list behind `writecheck.py`.
