# Cover letters

## Find the story before the first sentence

A letter convinces when it argues one thing. Settle these first; if one is blank, look again in the stories, then ask the person.

1. **Their problem.** What goes wrong at this company if nobody good takes this job? Read it from the duties, not the perks. ("Twelve cafes, each printing its own menu.")
2. **The one sentence** you want the reader to repeat to a colleague the next day. ("She's the one who got two cafes to look like one brand.") Everything that doesn't serve it goes.
3. **The moment.** One real scene that proves it: what was wrong, what the person noticed or decided that someone else might not have, what changed. No such moment in the data: ask for it. Don't write around it.
4. **The doubt.** The reason this reader might say no (fewer years, another field, a missing tool). Answer it once, plainly, with the nearest true thing, or leave it out if the posting doesn't care.

Then write three different openings from the patterns below and keep the one that could not be sent anywhere else.

## Fit the company

Read `company.py show <ID>` (how it is made: `company-research.md`). Then:

1. Find the one note that meets a true thing in the person's data. They write "we fix the file we opened, even when it isn't ours"; she redrew a menu file nobody had asked her to touch. That is the second half of the letter's argument.
2. Tell the person's side and let the reader make the link. "I share your values", "your mission resonates" and "my work aligns with your culture" prove nothing, and `writecheck` flags them.
3. Lean towards their tone: a casual company gets contractions and a shorter letter, a formal one full sentences and titles. Only as far as the person's own samples go.
4. Their own phrase at most once, short, in quotation marks. Never their sentences as if they were the person's.
5. No true link: write about the role's problem. Don't invent a shared passion.

"I read your post" is a claim about the person. Write "Your post on X says...", and put the link in `open_questions` so they can read it before anyone asks them about it.

## What convinces, honestly

| Move | How | Not |
|---|---|---|
| Start with their problem | Name it in the reader's own terms, then show the person has met it before | Telling them who they are or praising them |
| Let the reader conclude | Show the decision and its result, then stop | "This shows I am a strategic thinker" |
| Show judgement | Say why they chose it: "I cut the colours to two because the kitchens print in black" | A list of tasks done |
| Be exact about size | "Two cafes, one printer, three weeks" | "Extensive experience with major clients" |
| Admit one small true thing | "I haven't run a team this size. I have been the only designer for four stores at once" | Apologising, or hiding a must-have gap |
| Carry it forward | One line on what they would look at first in this job, as an offer | Promising results nobody can promise |

Persuasion never adds a fact. A story gets stronger by choosing a better true detail, not by improving a weak one: no invented scene, feeling, quote, customer, number or love for the company's product. "I've used your app for years" needs the person to have said so.

## Shape (adapt to the person's style guide; this is the default)

| Part | Length | What it does |
|---|---|---|
| Opening | 1-2 sentences | Their problem or the person's moment, tied to *this* role. Starts with substance. |
| The story | 3-6 sentences | The strongest match told as it happened: what was wrong, the turn, what changed. This is most of the letter. |
| Second proof | 1-3 sentences | A different need from the posting, told shorter. Skip it when it would dilute the first. |
| Why them | 1-2 sentences | What draws them to the company, tied to something concrete in the posting or the company's own words. |
| Close | 1-2 sentences | Pick up the opening's detail and offer something concrete, then their sign-off. Not begging. |

Total 180-300 words. One page, always.

## Openings

Bad (generic, cut these): "I am writing to apply for...", "I was thrilled to see...", "As a passionate...", "I believe I would be a great fit...", "My name is X and...".

Good patterns (use the one closest to their samples):
- **Lead with the match:** "I've spent four years building design systems for B2B products, and your Platform Designer role is the same problem at a bigger scale."
- **Lead with a result:** "Last year I cut our checkout drop-off by a fifth by rebuilding the address step. Your posting's focus on conversion is why I'm writing."
- **Lead with the company:** "Your move to usage-based pricing is the kind of change I helped ship at Acme, where I redesigned billing for 3,000 accounts."

The result-led opening only works with a real, tracker-backed number.

## Proof paragraphs

- One story per paragraph. Situation in a clause, action in a sentence, result in a sentence.
- Use "I" for what they did and "we" for team results, honestly.
- Name tools and methods the posting names, *if* the person used them.
- Numbers make it real, but only the tracker's numbers (`checks.py facts` enforces this).
- Prefer the posting's must-haves over its nice-to-haves.

## "Why this company"

Pull one concrete thing from the company notes or the posting: how they work, what they are busy with, a customer group, a technical problem. Connect it to something the person cares about or has done. If nothing concrete is visible, use the role's problem instead of flattery. Never "your company's reputation", "industry leader", "innovative culture".

## Close

Match their samples. Default: "I'd be glad to talk about how I could help [team] with [the problem]. Thank you for reading." Then their sign-off and name.

## Telling the story

- Open inside the situation, not before it. Cut the first sentence of the draft and see if it got better; it often does.
- Put tension in the middle: "but", "then", "instead". Two facts joined by "and" are a list.
- One sensory or physical detail is enough (the taped-over menu, the 6am print run), and only if the person told you it.
- Slow down at the decision, speed through the background.
- End the paragraph on the result. No sentence explaining what it proves.
- Plain words carry feeling better than feeling words. Never write "passionate"; write what they stayed late to fix.
- Read it as the person would say it across a table. If they wouldn't say it aloud, change it.

## Tailoring levels (pick by Match score to save effort)

| Match | Effort |
|---|---|
| 85+ | Fully tailored: both proofs picked for this posting, a specific company hook |
| 70-84 | Template-plus: their best general letter structure, swap in the two most relevant proofs and the hook |
| < 70 | Not shortlisted, no letter |

## Format and files

- Save as `letters/<JOB-ID>-<company-slug>.md`. No address block unless the person's samples have one.
- Uploads: convert to PDF (or DOCX if the form asks). File name: `<Full Name> - Cover Letter - <Company>.pdf`.
- Text boxes: paste plain text, keep paragraph breaks, no markdown symbols.

## Example (illustrative only, never reuse its facts)

> Four years of building design systems for B2B tools taught me that the hard part is adoption, not components. Your Platform Designer posting puts adoption first, which is why I'm applying.
>
> At Acme I led our design system from a Figma file to a coded library used by 40 engineers. I ran fortnightly office hours, wrote the contribution guide, and tracked usage per team; within a year, 9 of our 11 product teams built new screens only from the system.
>
> I also ran the research behind our onboarding redesign: 18 customer interviews, three prototype rounds, and a new setup flow that cut time-to-first-project from two days to one afternoon.
>
> Northwind's plan to open the platform to partners is the same shift we went through, from one internal team to many outside contributors. I'd like to help design for that.
>
> I'd be glad to talk about how I could help the platform team. Thanks for reading.
>
> Sam
