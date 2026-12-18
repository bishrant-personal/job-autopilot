---
name: application-writing
description: Write job-application text that sounds like the person and gets read: cover letters, answers to application questions ("why us", "why you", salary, gaps, weaknesses), resume bullets, STAR stories and follow-up notes. Use whenever Job Autopilot drafts or reviews any text that goes into an application, or when the user asks to write, improve or review a cover letter, answer, resume line or story.
---

# Application writing

Recruiters skim. A hiring manager reads the first two lines, then looks for proof. Every piece of text has one job: make the reader believe *this person has already done the thing this role needs*, in the person's own voice.

## The four rules

1. **Proof over adjectives.** Never "passionate, results-driven team player". Always a real thing they did, at a real scale, with a real result, taken from the tracker (Experience, Works, Stories). No proof in the tracker, no claim. The posting is proof of what *they* want, never of what the person has done.
2. **Their words, not ours.** Follow `profile/style.md`: sentence length, openings, sign-off, contractions, spelling variant. If a sentence could appear in anyone's letter, rewrite or cut it.
3. **Mirror the posting, do not copy it.** Use the posting's key nouns for the skills it asks for (ATS keyword match, and it shows you read it), but never paste its sentences back.
4. **Short.** Cover letter 180 to 300 words unless the style guide says otherwise. Short answers: the field's size decides. Cut anything that does not add proof or a reason.

## Before writing anything

Gather, from `tracker.py brief` and the posting, a short plan (keep it in your head, do not print it):

```
Problem:    what goes wrong for them if this job stays empty, in one line
One line:   what the reader should be able to repeat about this person tomorrow
Moment:     the one true scene that proves it: what was wrong, the turn, what changed
Need 1/2/3: the three things this role most needs (from the posting's must-haves, not the perks)
Proof:      for each need, the strongest matching story / experience row / work item
Hook:       one specific reason for this company, from `company.py show <ID>`: something they value or are busy with that meets something the person did
Tone:       how the company writes, and how far the person's own voice goes towards it
Gap:        the biggest mismatch, and whether to address it (only if the posting makes it a must-have)
Ask:        the close they use in their own letters
```

If a need has no proof, do not invent one: lead with the needs that do.

## Pieces (read only what the task needs)

| Read | When |
|---|---|
| `references/cover-letter.md` | any cover letter |
| `references/messages.md` | a note to someone at the company, a follow-up, a thank-you after an interview |
| `references/answers.md` | short answers to application questions, by question type |
| `references/stories-and-bullets.md` | STAR+R stories, resume bullets |
| `references/narrative.md` | shaping a story or letter arc: ABT, STAR+R, the turn, stakes, openings and endings |
| `references/techniques.md` | sentence and paragraph craft, plain language, editing passes |
| `references/voice-and-ai-tells.md` | sounding like the person, not generated |
| `references/samples.md` | 50 worked examples by type (openings, letters, proof, why-us, closings, answers, stories, bullets, before/after). Read the 3-5 that match the task, never the whole file; borrow the move, never the facts or phrases |
| `references/knowledge.md` | how hiring works: ATS, recruiter screens, regional norms, salary, legal questions, scams |

## Review gate (every piece, before it is saved or typed into a form)

Score 1 to 5 on each; anything under 4 gets one rewrite, then re-score:

| Check | 5 looks like |
|---|---|
| Specific | Names their real work, numbers and tools; would not fit another applicant |
| Relevant | Every paragraph maps to a need in the posting |
| Fits the company | One true link between what they value and what the person did, shown and not claimed; formality close to theirs |
| Story | Something is at stake, the person makes a choice, something changes. A stranger could retell it after one read |
| Convincing | Answers the reader's likeliest doubt, and lets the facts make the point without saying what they prove |
| Voice | Matches `style.md`; reads like their samples, not like a template |
| Truth | `checks.py facts` passes; no number, skill, name, credential or years claim missing from the tracker |
| Human | `writecheck.py` passes (score 85+, no high findings) and it reads like their samples |
| Safe | `checks.py privacy` has no high findings; nothing personal the form did not ask for |
| Clean | No typos; the company and role names are exactly right |

## The check loop (mandatory, max 3 rounds)

```bash
W="python ${CLAUDE_PLUGIN_ROOT}/scripts/writecheck.py"; C="python ${CLAUDE_PLUGIN_ROOT}/scripts/checks.py"
$W letters/JOB-0001.md --kind letter          # AI tells: clichés, AI vocabulary, em dashes, triplets, -ing tails, flat rhythm
$C facts letters/JOB-0001.md --job JOB-0001   # every claim backed by the tracker or the posting
$C privacy letters/JOB-0001.md                # nothing sensitive or about other people
```

Fix every high and medium finding in the person's voice (not by swapping in a synonym from the same family), then re-run. `writecheck` honours the person's habits: anything quoted in `style.md` or listed on an `Allowed:` line there is never flagged. Unsupported facts are removed or confirmed with the person, never kept on hope. After three rounds, show the person what is still flagged.

## Hard limits

- Never invent employers, titles, dates, metrics, degrees, certifications, tools, team sizes or outcomes.
- Never claim a skill the person did not list, even if the posting wants it. Say how they would get there only if their style allows and it is true (e.g. "I have used X's sibling Y for 3 years").
- Do not mention salary, visa, age, health, family or other protected topics in a letter unless the form asks.
- The company name, role title and hiring manager (if named) must be exactly as in the posting.
