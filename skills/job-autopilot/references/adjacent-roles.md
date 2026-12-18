# Adjacent roles and stretch jobs

People search for one title and miss jobs they could do under another. Every hunt covers three groups, stored in Jobs `Fit`:

| Fit | Meaning | Where it comes from |
|---|---|---|
| **Primary** | A role they asked for, at or above `Minimum match` | Target roles |
| **Adjacent** | Another title with much the same work, skills and requirements, at or above `Minimum match` | Adjacent roles |
| **Stretch** | Either of the above where they miss some requirements: score from `Stretch minimum match` up to `Minimum match` | Scoring |

## Building the adjacent list (setup, or the first hunt)

1. `jobsearch.py adjacent` gives a starting list for their target roles.
2. Compare it with what they have really done (skills, experience, works). Keep a role when they can show at least half of what it usually asks. Drop the rest. Add titles the list misses, including what the same job is called in their country or industry.
3. Show it in one line: "I'll also look for Brand Designer, Visual Designer and Marketing Designer: same layout and brand work. Anything to drop?" Save with `kv Preferences --json '{"Adjacent roles":"..."}'`. Carry on if they don't answer.

Example, Graphic Designer: Brand, Visual, Marketing, Social Media, Presentation, Packaging and Production Designer share most of the work. Web or UI Designer fits if they have shown screens. Motion Designer fits if they have moving work. Art Director is usually a stretch on seniority.

`Title exclude` still applies to every group. `Include adjacent roles` = no turns it off.

## Scoring

- Score an adjacent job on its requirements, not its title. Same work under another name loses nothing.
- Do not raise a score to get a job in. A low score with honest gaps is what makes a stretch job useful.
- Stretch covers: fewer years than asked, one or two missing tools, no experience in that industry, a level up.
- Never stretch over a hard stop: a licence, degree or clearance the law or the posting makes essential, no sponsorship when they need it, a deal-breaker, pay clearly below their minimum.

## Showing them

`job-add` with `Fit` and, for stretch, `Gaps`: what is missing, plainly ("asks 5 years, you have 3; no Figma in your profile"). List stretch jobs under their own heading, after the others, best first, at most `Stretch jobs shown` (they do not use up `Shortlist size`):

> **Worth a try, though you don't meet everything**
> `JOB-0012 | Acme | Senior Brand Designer | 58 | Missing: 5 years (you have 3)`

The person decides. "Approve all" means Primary and Adjacent; stretch jobs need to be named, or marked Yes in the sheet.

## Writing for them

- Adjacent: lead with the shared work, in the posting's words for it. Never rename a past job title.
- Stretch: lead with the strongest match. Mention a gap only if the posting makes it a must-have, in one sentence, with the nearest real thing they have done. Never claim the missing skill, in the letter or in a form field.
