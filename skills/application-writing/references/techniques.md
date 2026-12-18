# Techniques: sentences, paragraphs and editing

Read before drafting and again before the editing passes. The person's `profile/style.md` overrides any default here.

## Plain language

**Orwell's six rules** (George Orwell, "Politics and the English Language", 1946), applied:

| Rule | In an application |
|---|---|
| 1. No figure of speech you are used to seeing in print | Cut "hit the ground running", "wear many hats", "move the needle". Say what happened. |
| 2. No long word where a short one will do | "utilise" to "use", "commence" to "start", "facilitate" to "run" |
| 3. If a word can be cut, cut it | "I was responsible for the management of" to "I managed" |
| 4. Active, not passive | "The process was redesigned" to "I redesigned the process" (it also puts the person in the sentence) |
| 5. No jargon or foreign phrase if an everyday word exists | "synergies", "ideation", "bandwidth" to "shared work", "ideas", "time". Keep the posting's real technical terms. |
| 6. Break any rule sooner than write something barbarous | A passive is fine when the actor does not matter: "The guide is now used by 11 teams." |

**Plain-language guidance** (US Federal Plain Language Guidelines, the GOV.UK style guide):

- Write for a busy reader who is skimming. Main point first.
- Use "I" for the person and "you" for the company.
- Average 15 to 20 words a sentence. One idea per sentence where you can.
- Common words. Cut or explain internal team names, codenames and acronyms an outsider would not know.

## Sentence rhythm

- Vary length. Three sentences of the same length read like a list, and the reader drifts.
- After a long sentence that carries context, a short one lands the point.
- Do not start three sentences in a row with "I". Lead some with the time, the object or the result.

> Before: I joined when the team had no testing process. I wrote a test plan for the mobile app. I trained the team on it. Bugs in releases fell by half.
> After: I joined a team with no testing process, so I wrote a test plan for the mobile app and ran two sessions to train everyone on it. Release bugs fell by half.

**Read-aloud test:** read the draft at speaking pace. Where breath runs out, split the sentence. Where you stumble, rewrite. Where it sounds like a brochure, it is not the person's voice yet.

## Verbs

Strong, concrete verbs carry the action. Nominalisations (verbs turned into nouns) bury it and add words.

| Nominalised | Verb |
|---|---|
| made a decision | decided |
| conducted an analysis of | analysed |
| provided assistance to | helped |
| carried out an investigation into | investigated |
| gave a presentation on | presented |
| made an improvement to | improved |
| achieved a reduction in | cut |
| was involved in the creation of | created (or "helped create", if that is the truth) |
| had responsibility for | ran, owned |
| performed a review of | reviewed |
| reached an agreement with | agreed with |
| took the lead on | led |

Weak verbs that hide what happened: "worked on", "helped with", "was involved in", "assisted", "handled", "supported". Replace with the real action: built, wrote, ran, shipped, cut, raised, negotiated, trained, migrated, tested, designed, replaced.

## Concision

| Wordy | Tight |
|---|---|
| in order to | to |
| due to the fact that | because |
| at this point in time | now |
| in the event that | if |
| has the ability to | can |
| on a daily basis | daily |
| with regard to | about |
| in spite of the fact that | although |
| prior to | before |
| a large number of | many, or the actual number |
| was able to reduce | reduced |
| played a key role in | say the role: led, built, wrote |
| a wide range of skills | name the two that matter |
| it is worth noting that | (cut) |
| I am writing to express my interest in | (cut; open with the hook) |

## Specificity ladder

S. I. Hayakawa's "ladder of abstraction" (*Language in Thought and Action*): the higher the rung, the vaguer the claim. Application writing lives on the bottom rung. To climb down, keep asking "for example?" until you reach a noun you can picture and, ideally, a number.

| Rung | Example 1: process | Example 2: writing | Example 3: customers |
|---|---|---|---|
| Abstract | I add value to teams. | I am a strong communicator. | I care about customers. |
| General | I improve processes. | I write documentation. | I talk to users. |
| Specific | I streamlined reporting. | I wrote the API docs for our payments service. | I ran user interviews for the booking feature. |
| Concrete | I turned the weekly sales report from a three-hour manual job into a scheduled export. | I wrote the payments API guide that cut integration questions in support from about 30 a week to 8. | I interviewed 14 clinic receptionists, and their top complaint, double bookings, became next quarter's main fix. |

## Paragraphing

- One idea per paragraph: one need from the posting, one story, or one reason.
- The first sentence carries the point. This is BLUF ("bottom line up front", from US military writing) and Barbara Minto's Pyramid Principle: answer first, support after.
- Then the proof. Then, if needed, one sentence linking it to this role.
- Two to four sentences per paragraph in a letter. In a form field, five lines already looks like a wall.

> Before: In 2022 I joined the operations team. The team handled about 200 orders a day and used spreadsheets. A few months in, I proposed moving to an order system and led the rollout. As a result, errors dropped by 40%.
> After: I cut order errors by 40% by moving our team from spreadsheets to an order system. I proposed the move a few months after joining, then led the rollout across 200 orders a day.

**First-sentence test:** list only the first sentence of each paragraph. If that list does not read as the whole argument, reorder or rewrite.

## Transitions without connector words

Avoid opening sentences with "Additionally", "Moreover", "Furthermore", "In addition" or "Also". They announce a list, not a line of thought, and they are common AI tells. Link ideas through the content instead.

| Move | Example |
|---|---|
| Repeat a key word | "...the test plan cut release bugs by half. That plan is now the template for every team." |
| End on a question the next paragraph answers | "...but the reports were still late. The fix turned out not to be technical." |
| Time or sequence | "Six months later, ..." / "On my first day, ..." |
| State the real contrast | "That worked at 200 orders a day. At 2,000, it would not." |
| Cause and effect | "Once the data sat in one place, sales could check stock levels themselves." |
| Link to the posting | "Your posting asks for the same thing at a larger scale." |
| Point back with "this" or "that" plus a noun | "That habit is what I would bring to your support team." |
| No transition at all | Often the paragraph break is the transition. |

## Tone by company type

The company's own pages beat this table: `company.py show <ID>` ends with how they write. Use the table when there are no notes.

| Type | Reader looks for | Tone | Typical length | Do | Avoid |
|---|---|---|---|---|---|
| Startup | Range, speed, ownership | Direct, informal, contractions fine | 150 to 250 words | Show things shipped end to end; name their product | Formality, long career histories |
| Enterprise | Scale, reliability, working across teams | Professional, measured | 250 to 350 words | Scale numbers, stakeholders, process | Slang, "move fast" bravado |
| Public sector | Evidence against stated criteria | Formal, plain | As the form sets; follow the criteria order | Address each criterion by name with an example, often STAR | Sales tone, claims without evidence |
| Academic | Depth, rigour, fit with research or teaching | Formal, precise | Often 1 to 2 pages | Name methods, publications, courses taught | Marketing language, vague "impact" |
| Agency | Craft, client results, range | Confident, with some personality | Short | Client problem, idea, result; link the portfolio | Generic praise of their work |

## Mirroring the posting without copying it

- Pull out the posting's key nouns: tools, methods, domain terms, the exact skill phrases in the requirements.
- Use the posting's term for a skill the person has. Resume says "UXR", posting says "user research": write "user research". ATS matching is often literal.
- Put each key term in a sentence with proof, once or twice. Never as a keyword list.
- Never paste posting sentences back. "You thrive in ambiguity" must not become "I thrive in ambiguity". Show it with a story.
- Never add a keyword the person lacks. The fact pass catches skills that are not in the tracker.
- If the posting spells out an acronym, do the same once: "search engine optimisation (SEO)".

> Posting: "Experience with stakeholder management and SQL reporting."
> Copying: "I have extensive experience with stakeholder management and SQL reporting."
> Mirroring: "Stakeholder management was most of the job: I agreed the metrics with each of three regional directors, then wrote the SQL reports they use in their monthly review."

## Editing passes, in order

One pass, one target. Order matters: do not polish sentences you are about to cut.

1. **Structure pass.** Does the piece follow its arc (hook, proof, ask; or STAR+R)? Does every paragraph map to a need in the posting? Run the first-sentence test. Move or cut whole paragraphs.
2. **Proof pass.** Every claim has evidence beside it. Adjectives with no evidence are cut or replaced with a story. Each need in the plan has its proof.
3. **Cut pass (aim for minus 20%).** Count words before and after. Remove throat-clearing openers, restated points, hedges ("I think", "quite", "very"), every phrase from the concision table, and any sentence that would fit another applicant's letter.
4. **Voice pass.** Read one of the person's samples, then the draft. Match `style.md`: sentence length, contractions, openings, sign-off, spelling variant, formality. Swap any word they would not use.
5. **AI-tell pass.** Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/writecheck.py <file>` and fix every flag: banned words, dashes, connector openers, lists of three, mirrored sentence pairs. See `voice-and-ai-tells.md`.
6. **Fact pass.** Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/checks.py facts <file> --job <ID>`. Every number, employer, title, date, tool and skill the person claims must be in their own data; the posting saying it is not enough. Remove anything unsupported, or confirm it with the person.
7. **Read-aloud pass.** Read at speaking pace. Fix stumbles, breathless sentences, repeated words and typos. Check the company name, role title and hiring manager against the posting.

If the read-aloud pass changes wording, rerun passes 5 and 6.

## Final checklist

- [ ] The first sentence is specific to this company and role and could not go in another letter.
- [ ] Each body paragraph answers one need from the posting, with one story or fact as proof.
- [ ] The person is the subject of the action verbs; "we" appears only for shared results.
- [ ] `checks.py facts` passes: every number, tool, title and date is in the tracker.
- [ ] `writecheck.py` reports no flags.
- [ ] The posting's key terms appear for skills the person has; no posting sentence is copied.
- [ ] Length is on target (letter 180 to 300 words, or the field limit) after the 20% cut.
- [ ] Sentence lengths vary; no three sentences in a row start with "I".
- [ ] It sounds like the person's samples: contractions, spelling and sign-off match `style.md`.
- [ ] Company name, role title and hiring manager match the posting exactly, and one read aloud runs without a stumble.
