# Writing in the person's voice

## Distil the style once

Read every sample in `profile/samples/` one time, during setup (2 is the floor, 3-5 is better). Write `profile/style.md` (under 60 lines) so later runs never reread the samples:

```
# Writing style: <name>
## Voice      (3-5 bullets: formal or casual, warm or dry, confident or modest, first-person habits)
## Shape      (typical length in words, paragraph count, how they open, how they close, sign-off)
## Sentences  (average length, short punchy vs long, use of lists, contractions yes/no)
## Words      (phrases they reuse, words they favour, spelling variant: US/UK)
## Never      (things absent from every sample: buzzwords, exclamation marks, "I am writing to apply...", em dashes, etc.)
## Evidence   (how they cite achievements: numbers, named products, outcomes)
## Opening lines (2-3 real openings, quoted)
## Closing lines (2-3 real closings, quoted)
```

Also write the same rules as rows in the **Writing** sheet (`Trait`, `Rule`, `Example`) so the person can read and edit them in Excel. If they edit the sheet, rebuild `style.md` from it.

## Writing letters and answers

Use the `application-writing` skill for every letter, answer, story and bullet: its plan, patterns, review gate and check loop (`writecheck`, `checks.py facts`, `checks.py privacy`). Inputs: the files `INDEX.md` routes to for the task, and the posting text. Nothing else.

Saving:
- Letter: `letters/<JOB-ID>-<company-slug>.md`, then `job-set <ID> --json '{"Cover letter":"<full path>"}'`. If the form wants a file, convert to PDF next to it (`<Full Name> - Cover Letter - <Company>.pdf`) with any local tool (pandoc, Word, or python-docx + docx2pdf).
- Answers: `field-add` with `Source: Drafted` (or `Answer bank` / `Story` / `Profile` when taken from there).
