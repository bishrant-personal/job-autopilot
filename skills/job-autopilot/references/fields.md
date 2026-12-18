# Form fields: find them, sort them, record the extras

## 1. Pull every field in one call

Run this with the browser's JavaScript tool (`javascript_tool` in Chrome, `browser_evaluate` in Playwright) on the application page. It returns a compact list instead of a page dump or a screenshot.

The extractor lives in `scripts/extract_fields.js` (one source for both paths). Read it once per run and pass its contents to the browser's JavaScript tool (`javascript_tool` in Chrome, `browser_evaluate` in Playwright MCP). For public forms (Greenhouse, Lever, Workable, Recruitee, Breezy, Personio) `jobsearch.py fields <url>` runs the same extractor headless, with no browser needed, and is what parallel agents use.

`sitebrowser.py open` and `state` run it for you on company sites.

It returns `{url, step, fields:[{ref, label, type, required, options, value, filled, selector}], frames}`.

- `fields` empty or only a search box, and `frames` not empty: the form lives in an iframe. Open that URL directly in the same tab and run the script again. (A frame next to a full field list is usually a captcha widget; ignore it.)
- A required question that points elsewhere ("complete this other form first", an external assessment link) is an extra field with `Needs you`.
- Multi-step forms (Workday, iCIMS, LinkedIn Easy Apply): run it on each step. Questions that show up only on later steps are recorded with `Timing: After applying`.

## 2. Sort each field

| Kind | Examples | Answer from |
|---|---|---|
| Standard | name, email, phone, location, LinkedIn, website, GitHub, resume upload, cover letter upload/text | Profile, Documents, `letters/<ID>-<company-slug>.md` |
| Known | work authorization, sponsorship, salary, start date, notice, relocation, years of experience, "how did you hear" (answer: the job board in `Source`) | Profile eligibility fields, Answer Bank |
| Voluntary | gender, race, veteran, disability | Preferences `Voluntary questions` |
| **Extra** | everything else: "Why us?", "Describe a project...", portfolio password, specific tool questions, "Are you comfortable with...", custom yes/no, essays | Drafted or `Needs you` |

Only **extra** fields go to the **Extra Fields** sheet. Standard and known fields are not recorded per job (the profile is the record), unless their value had to be guessed or a required one is missing in the profile: then add it as an extra with `Needs you`.

## 3. Record extras

One `field-add` call per job with all its extras:

```json
[{"Job ID":"JOB-0003","Question":"Why do you want to join Acme?","Type":"textarea","Required":"Yes",
  "Options":"","Answer":"<drafted in their voice>","Source":"Drafted","Timing":"Before applying","Save to bank":"No"}]
```

- `Answer` filled → state becomes `Drafted - check`. `Answer` empty → `Needs you`.
- Yes/no or select questions with a factual answer in the tracker: answer them and set `Source: Profile` or `Answer bank`.
- Set `Save to bank: Yes` for questions that look reusable across jobs ("Do you have experience with Figma?"), so `promote` adds the confirmed answer to the Answer Bank and the next job is answered without asking.
- The Jobs `Open fields` count updates itself.

## 4. During the actual application

- Fill from the tracker, then run the extraction again and check `filled` for every required field before submitting.
- Any new extra question: answer it from the tracker or the Answer Bank if possible and record it with `Timing: After applying`, `State: Submitted` and the exact answer typed. If it cannot be answered safely and is required, stop this job: `Needs you`, keep the tab state as it is, move to the next job.
- After a successful submit, set every extra of that job to `Submitted`.

## ATS notes

- **Greenhouse** (`boards.greenhouse.io`, `job-boards.greenhouse.io`): single page, resume upload + text fields; custom questions at the bottom; often embedded via iframe.
- **Lever** (`jobs.lever.co`): single page, "Additional information" textarea is optional; custom cards below.
- **Ashby** (`jobs.ashbyhq.com`): single page, React inputs: type with real keystrokes, not by setting `.value`.
- **Workday** (`*.myworkdayjobs.com`): needs an account per company (`sitebrowser.py signup`); multi-step; resume parsing autofills, then check every step. It often shows a human check first.
- **LinkedIn Easy Apply**: multi-step modal; saved answers from the person's LinkedIn appear prefilled, check them against the tracker.
- **SmartRecruiters, iCIMS, Jobvite, BambooHR**: multi-step; same loop per step.

Typing: for React-controlled inputs prefer the browser tool's typing or form-input tool over setting `.value` in JavaScript, or the site will not register the change.
