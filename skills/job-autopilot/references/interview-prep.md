# Interview prep

For one real interview: what they will ask, which of the person's true stories answers it, and what to ask back. (`interview.md` is the setup conversation, not this.)

## 1. Collect

- `jobsearch.py posting <ID>`, the letter in `letters/`, `tracker.py fields --job <ID>`: what was promised must match what is said.
- `company.py show <ID>`. Missing or `stale`: one `company-scout`.
- Their files per `INDEX.md`, row "Interview prep".
- Ask once, only what's missing: the date, the time and whose time zone it is in, how long, who with, what kind (screen, manager, task, panel, a recorded or AI interview), the link. Never convert a time before you know its zone.
- Fewer than 4 saved stories: ask for the missing ones now, with two or three pointed questions drawn from the posting.

## 2. Write `interviews/<JOB-ID>-<company>.md` (two pages at most)

```
# <Company>, <Role>: <date, with whom, how long>
## In one minute        who they are and what this job is there to fix, with links
## The one thing        the sentence they should remember afterwards (same as in the letter; no letter: from the strongest story)
## Likely questions     8, most likely first. Each: the question, why they ask, which story, then its first line as "> ..."
## The hard one         the doubt about this person, and an honest answer in two sentences as "> ..."
## Salary               their own number from Profile; none saved: "decide yours before the call"
## Ask them             4 questions that only fit this company, from its notes
## Before you start     link, time in their time zone, files to have open, who to call if it fails
```

- Questions come from the posting's must-haves, the gaps, and what the company says it values. Label them "likely", never "they will ask".
- One story can serve several questions, but use at least 4 different ones. No story fits: write "no story yet" there, help them find a true one, save it to **Stories**.
- Give first lines and the facts in order, not scripts. Learned answers sound learned.
- Lines they would say start with `> `. `checks.py facts <page> --job <ID> --said` checks only those; the rest of the page is times and company facts.

## 3. Practise (offer it)

Play the interviewer. One question at a time, then wait. After each answer, two lines: what landed, and the one change that helps most (too long, no result, "we" instead of "I", the question not answered). Let them try again. Five questions are plenty. Never hand them a better story than the true one.

Practice is for before. Don't feed answers during a live interview or do a test for them.

## 4. Afterwards

Ask what was asked and what was hard. Save new stories and answers, draft the thank-you (`messages.md`), set the job to `Interview` with the next date in Notes.
