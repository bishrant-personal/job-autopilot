# Sounding like the person, not like generated text

Recruiters now see many machine-written letters and spot them fast. Text that reads generated gets skimmed and binned. Write like the samples in `profile/samples/`, as summarised in `profile/style.md`.

## Cut on sight

- Openers: "I am writing to express my interest", "I was excited to come across", "I am thrilled", "As a passionate...".
- Filler intensifiers: truly, deeply, incredibly, extremely, highly, genuinely.
- Buzzwords: leverage, synergy, cutting-edge, innovative, dynamic, fast-paced, results-driven, detail-oriented, team player, go-getter, rockstar, spearheaded (unless it is their word), robust, seamless, holistic.
- Generated-text tells: "delve", "tapestry", "landscape", "navigate the complexities", "in today's ever-evolving", "I'd be remiss", "not only... but also" stacks, "it's worth noting", "furthermore/moreover" chains.
- Triplet lists of adjectives ("creative, strategic, and collaborative").
- Em dashes, unless the person's samples use them. Use commas, full stops or parentheses instead.
- Restating the job title or the company name in every paragraph.
- Ending on a question or on "I look forward to hearing from you at your earliest convenience".

## Do instead

- Vary sentence length the way their samples do. Read the draft and compare the rhythm with one sample paragraph.
- Use their recurring phrases from `style.md` sparingly (once per letter at most).
- Concrete nouns over abstractions: "the billing page" not "the user experience".
- Active voice; "I" for their actions.
- Plain verbs: made, built, ran, fixed, wrote, cut, grew.
- One idea per sentence.

## Self-check

Read the draft as the hiring manager with 40 others in the queue:
1. After the first two lines, do I know who this is and why they fit? If not, rewrite the opening.
2. Is there one sentence only this person could have written? If not, add a real detail from a Story.
3. Would I believe every claim? Run `checks.py facts <file> --job <ID>`.
4. Does a machine pass find tells I missed? Run `writecheck.py <file> --kind letter|answer` and fix every high and medium finding.
4. Could this letter go to a different company by changing the name? If yes, the hook is too weak.
