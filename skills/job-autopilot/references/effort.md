# Effort: how much each job gets

Nothing costly happens before the person approves a job. After that, the work fits the chance. `effort.py` decides and `company.py` enforces it, so never pick a level by feel.

## The three levels

| | **Full** | **Standard** | **Light** |
|---|---|---|---|
| For | A strong match, worth the most care | A good match | A long shot, or a form that asks for no writing |
| Company research | Up to 8 pages and 3 web searches, other places when needed | Up to 5 pages and 1 web search | None; old notes are used |
| Enough when the notes have | A value, how they work, something from the past year, something from the team the job is in, 5 notes in all | A value or how they work, what they do or are busy with, something from the team the job is in | - |
| Letter | Story plan, three openings, 3 samples | The same steps, from fewer company notes | 100 to 150 words from the posting, only if the form requires one |
| Long answers | Story and company notes | Story, and one company note | 2 or 3 sentences from the posting and their data |
| Second read (`draft-reviewer`) | Always | Only if flagged | None |

The same at every level: true facts only, `writecheck.py`, `checks.py facts`, `checks.py privacy`, the person's approval.

## How a level is chosen (first rule that fits)

1. The person set `Effort` in Jobs, or said it in chat (`job-set <ID> --json '{"Effort":"Full"}'`).
2. They have an interview: Full research.
3. The form asks for no letter and no long answer: Light.
4. Stretch: Standard, because the letter has to deal with what is missing.
5. Match at or above `Full effort from` (85): Full, for the best `Full effort jobs per day` (3). The next ones get Standard.
6. Match at or above `Minimum match`: Standard. Below it: Light.

`Highest effort` in Preferences caps rules 4 to 6. One company with several jobs is read once, at the highest level among them.

## Control points

| # | When | Question | No means |
|---|---|---|---|
| 1 | After scoring | Did they approve it? | On hold: no form reading, research or letter |
| 2 | Before any work | Is it open, real and early enough (`postcheck.py`)? | On hold with the reason |
| 3 | After reading the form | Does it ask for writing? | Light: no research |
| 4 | After every `company.py save` | `enough`? | Look only for `missing`, until `stop` |
| 5 | After the draft | Do the checks pass, with nothing flagged? | Second read, one rewrite, then ask the person |
| 6 | Before submit | Approved, checked today, every answer confirmed? | Not sent |

Flagged (point 5) = a check still fails after its rounds, the writer has no real story, or the letter is for a stretch job.

## Prepare

For approved jobs, from a hunt or at the start of an apply run:

1. `postcheck.py <IDs>` for those not checked today.
2. **Read the forms.** `form-scout` agents, 2-3 jobs each, one message (`jobsearch.py fields "<link>" --job <ID>`). Returned as `needs_browser`: `sitebrowser.py open "<link>"`, read the fields once, don't fill, sign in or submit, then `effort.py form <ID> --letter yes|optional|no --long <how many long questions>`.
3. **`effort.py plan`.** Say it in one line: "2 get full effort, 3 standard, 1 light because the form asks for no letter."
4. **Research** the jobs whose `research.do` is `research`: one `company-scout` per company, with the job ID and `only_missing` if given, all in one message. `open_in_browser` pages: only at Full with thin notes and the person there, at most 3.
5. **Write** what `letter` and `long_answers` say: one `letter-writer` per job, with its level and company questions, in one message.
6. **Second read** by `review`: one `draft-reviewer` per draft. `revise`: one rewrite.
7. `effort.py done <IDs>`.

They want more for one job: set `Effort` to Full and plan again; only what is missing gets added. They want to save usage: `Highest effort` = standard or light.

**Scheduled runs** can't ask. They use `--ahead` with `effort.py plan` and every `company.py` command: the best `Prepare ahead` (3) jobs are prepared before approval, the rest wait.
