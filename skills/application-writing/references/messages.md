# Short messages to people

Most applications get no answer, and a person who knows your name is the best cure. These are messages the person sends themselves, one at a time, to someone with a reason to care. You draft; you never send.

## Who to write to

Best first: someone they already know there (ask them), the hiring manager or recruiter named in the posting, someone on the team who published something about the work (`company.py show <ID>`, People). Nobody fits: no message. Never guess an email address, never write to several people at one company.

## The four messages

| Message | When | Length | Says |
|---|---|---|---|
| Ask someone they know | Before applying | 50-90 words | The role, why it fits in one fact, and an easy way to say no |
| Hello to the team | Right after applying, best matches only (85+) | LinkedIn note: 280 characters. Message: 50-100 words | One thing about their work, one thing the person did that meets it, that they applied |
| Follow-up | Once, 10 days after applying (`tracker.py quiet`) | 40-80 words | The role and date, one new useful thing (a piece of work, an idea), a yes/no question |
| Thank you | Within a day of an interview | 50-90 words | One thing from the conversation and what it made them think (ask them both, never make it up), the next step |

## Rules

- One ask, small enough to answer from a phone. Never "pick your brain", "any update?", "just checking in".
- No name known: ask for it, or open with "Hi,". Never a `[name]` blank.
- Nothing about how long they have been looking. No flattery, no CV in the message.
- "Your post on two-colour printing says..." is fine. "I loved your post" only if the person read it: give them the link first.
- No mention of where the name was found. Nothing personal about the reader.
- They sent the follow-up: `tracker.py log --job <ID> --action followup-sent`, so it is never sent twice.
- After one follow-up, stop. `stop_waiting` in `tracker.py quiet` (45 days): say kindly that it is most likely a no, and move on.

Check: `writecheck.py <file> --kind message`, `checks.py facts <file> --job <ID>`, `checks.py privacy <file>`. Save as `letters/<ID>-message.md`, `-followup.md` or `-thanks.md`, show it ready to copy with the link to the person's profile or the address in the posting. After they say it went, add a job note with the date.

## Example (illustrative only, never reuse its facts)

> Hi Priya, your piece on printing in two colours explains a fight I lost at a cafe last spring. I redrew their menu in black and one red so it would survive the kitchen printer. I applied for the Print Lead role today. If it's useful, I can send the before and after.
