# Answers to application questions

Check the Answer Bank first; a confirmed answer to the same question (small wording differences ignored) is reused as is, then trimmed to the field's length. New answers follow the patterns below, in the person's voice, and are saved to the Extra Fields sheet as `Drafted - check`.

## Length by field

| Field | Length |
|---|---|
| One-line input | 3-15 words, no full stop needed |
| Textarea, no limit stated | 60-150 words |
| Stated limit | 80-95% of the limit, never over |
| "Anything else?" (optional) | Skip unless there is something specific and useful (portfolio password, a relevant link, an availability note) |

## Patterns by question type

**Why do you want to work here?**
One concrete thing about the company (`company.py show <ID>`, else the posting) + why it matters to the person + what they would bring. 3-4 sentences. No flattery words.

**Why are you a good fit / why should we hire you?**
Top two needs from the posting, one proof each from the tracker, one line on how they work. Proof-first.

**Tell us about yourself.**
Present (current role and focus) → past (the one or two experiences that led here) → future (why this role is the next step). 80-120 words. Not a life story.

**Describe a project you are proud of / a challenge you faced.**
Pick the Story whose skills best match the posting. STAR+R compressed: situation (1 sentence), task (1), action (2-3, "I"), result (1, with the tracker's number), reflection (optional 1).

**What is your greatest strength / weakness?**
Strength: one strength the posting needs + proof. Weakness: a real but not disqualifying one, from the person (Answer Bank). If not in the bank, `Needs you`; do not invent a personal weakness.

**Salary expectations.**
Use Profile `Salary expectation` exactly. Number-only field: the number (midpoint if a range is given and the field takes one number). Text field: "Based on the role's scope, I'm looking for <range>, and I'm open to discussing the full package." Missing: `Needs you`.

**Notice period / start date / relocation / authorization / sponsorship.**
Facts from Profile. Missing or ambiguous: `Needs you`. Never guess sponsorship or authorization.

**How did you hear about us?**
The job's `Source` (LinkedIn, the company website, a job board name). Referral only if the person says so.

**Years of experience with X.**
From Experience dates and Skills. If X is not in the tracker, `Needs you` (never round up from a related tool).

**Yes/no skill or comfort questions ("Are you comfortable with on-call?").**
Answer from the tracker or the Answer Bank. A "no" that disqualifies is still the truthful answer; flag it in Notes and let the person decide whether to apply.

**Gap in employment.**
Only if asked. One neutral sentence from the person's own explanation (Answer Bank). Missing: `Needs you`.

**Portfolio / work samples / links.**
From Profile links and Works. Passwords for protected portfolios come only from the person.

**Diversity / voluntary self-identification.**
Preferences `Voluntary questions`: `decline` → "Prefer not to say / Decline to self-identify". Never infer.

**Legal attestations, background checks, non-compete, criminal history.**
Only from a confirmed Answer Bank entry. Otherwise `Needs you`.

## Reuse

Mark `Save to bank: Yes` for answers that will come up again (salary, notice, why remote, tool experience). After the person confirms, `tracker.py promote` moves them into the Answer Bank so the next application does not ask.
