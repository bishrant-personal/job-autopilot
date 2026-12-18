# Company research

So the letter fits the company as well as the role. Enough to write two true, specific sentences and to get the tone right; not a report.

When: an approved job at Full or Standard effort that gets a letter or asks "why us", and before an interview. `effort.md` says how deep, and `company.py` stops at that limit. Once per company (`company.py need <IDs>` lists who is missing); notes stay good for 90 days. Asked about a company by name: no job or approval needed. Scheduled runs can't search the web: `read` and `places` need no search. Skip it for agencies hiding the employer's name: research the agency and you describe the wrong company.

## What to look for

| `about` | Look for | Ignore |
|---|---|---|
| `what` | What they make, for whom, in plain words | Slogans |
| `value` | A value that costs them something ("we publish our failed tests") | "Integrity, innovation, excellence" with nothing behind it |
| `culture` | How a week looks: writing or meetings, remote or not, who decides, how they review work | Perks, office photos |
| `now` | What they are busy with: a launch, a new market, a rebuild. With a date, under a year old | Old news, share price |
| `person` | Someone on the team or the hiring manager: what they published about the work | Anything private |
| `tone` | How they write: plain or formal, dry or warm, long or short | |

The best find is one where values, work and the posting meet: they say it, they do it, and this job needs it.

## Where to look

`company.py read` takes the company's own site; with a thin home page it also uses the site map. `company.py places` asks everywhere else at once, in about 20 seconds:

| Place | Best for | Whose words |
|---|---|---|
| Job ads: what all of them repeat, and the open roles | `value`, `culture`, what they are building. Works when the site itself refuses | Theirs |
| Site map, llms.txt, subdomains, sister sites | Values, handbook, life-at and careers pages the menu hides | Theirs |
| Team blogs on Medium, the feed, posts shared on Hacker News | How they work, with dates and author names (`person`) | Theirs |
| GitHub, Bluesky | Tone, handbooks, what they share | Theirs |
| Podcasts | Founders and team leads describing the work | Others |
| Wikipedia, news | `what`, `now` | Others |

- `check: same company?` = found by name only. Make sure before using it: many companies share a name.
- `whose_words: others`: fine for `what` and `now`. A value or way of working needs the company's own page, or a named person who works there.
- A value or way of working older than 3 years: look for a newer page first; none, then keep it with its date.
- Small local companies often have only the site, the job ads and a careers page. Say it's thin; don't pad.

**Pages that refuse a program** come back in `open_in_browser`. Nothing gets past the refusal: no disguised reader, no archive copy. With the person there, the main session opens at most 3 of them in the person's own browser, reads what is on the screen and stores it with `read <ID> --url <url> --text @file`; a "verify you are human" box is theirs to click. Same for the company's LinkedIn page and Instagram. Nobody there: leave it and use the other places.

## Saving

`company.py save <JOB-ID> --json @file`:

```json
{"notes": [
  {"about": "value", "point": "They fix files they didn't make.", "quote": "We fix the file we opened, even when it isn't ours", "url": "https://.../values"},
  {"about": "now", "point": "Opening a second print room.", "quote": "...", "url": "...", "date": "2026-11"},
  {"about": "person", "name": "Priya Example", "role": "head of design", "team": true, "point": "Wrote why they print in two colours.", "quote": "...", "url": "..."}],
 "tone": ["Short, dry sentences. Contractions. No exclamation marks."]}
```

Full: 5 to 10 notes. Standard: 2 to 4. Save after every round: it adds to what is there (`--replace` starts over) and says whether it is `enough`. `point` is your words, `quote` is theirs, word for word, 40 words at most, from a page that `company.py read` has read. The script drops a note whose quote isn't on its page.

`"team": true` = from the team this job is in: its blog, a post, talk or interview by someone on it, about how they do the work or what they just made. For a designer that is a redesign write-up, not the company handbook. From that piece save two notes: what they believe about the craft, in their own words ("value"), and how they worked on it ("culture"). These notes make the strongest letters, so notes are not `enough` without one. One web search usually finds it, which is why it comes first. The search, `more_links` and (at Full) `places` gave nothing: save `"no_team": "where you looked"` beside `notes`, and it is no longer asked for.

## People

Their professional, public work only: posts, talks, interviews, the team page. Two or three people at most, and something from the last two years. Nothing by the team: a founder's piece on how they work will do, or no person at all. One search for this is enough. Never personal accounts, family, age, photos, home town or anything they didn't publish about work. LinkedIn profiles are not read by script; in the person's own browser, only the people the posting names. Employee review sites: not a source for a letter.

## Using it

- Tone changes how formal and how long the letter is. The person's voice stays: `style.md` wins every conflict.
- A value is shown, never claimed. Not "I share your value of craft" but the afternoon they redrew the files nobody would see.
- One or two company details in a letter. More reads like homework.
- No honest link between the person and what the company values: write about the role's problem instead.
- If what they publish clashes with what the person wants (`understanding.md`, deal-breakers), tell the person in one line. It's their decision.
