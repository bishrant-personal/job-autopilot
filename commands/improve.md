---
description: Look across the jobs you applied to and say what to work on next: what your CV leaves out, what your portfolio doesn't show yet, and which skills keep coming up. Saves the list in the tracker's Improve sheet.
argument-hint: "[optional focus, e.g. 'only my portfolio']"
---

# /job-autopilot:improve

Load the `job-autopilot` skill and read `references/growth-review.md`.

Focus: $ARGUMENTS

1. `tracker.py where` (say its line once), then `growth.py report`. Missing postings: `jobsearch.py posting <ID>` for each, then again. Fewer than 3 applications: `report --all`, and say it rests on shortlisted jobs, not applications.
2. Read the CV and open the portfolio yourself, as the guide says.
3. Give the review, save the points with `tracker.py add Improve`, then `growth.py done`.
4. Offer to do the first one now.
