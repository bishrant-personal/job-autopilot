# Job Autopilot: start here

Job Autopilot finds jobs that fit you and helps you apply. It learns about you once, searches company job pages and job sites, and keeps everything in an Excel file on your computer. It writes your cover letters in your own voice and fills in the applications you approve.

You don't need to be technical. You talk to Claude; Claude does the rest and tells you when it needs you.

## 1. Install it (2 minutes)

**Easiest: give this file to Claude.** Drop the zip (or `job-autopilot.plugin`) into a Claude chat and say:

> Install this for me.

Claude follows the instructions in `FOR-YOUR-AI.md`. If it needs you to click something, it will say exactly what.

**From GitHub (Claude Code, gets updates):** type `/plugin marketplace add bishrant-personal/job-autopilot`, then `/plugin install job-autopilot@job-autopilot`. To get new features later, type `/plugin`, open **Marketplaces**, pick `job-autopilot` and choose **Update marketplace**, then restart Claude.

**Or by hand, in the Claude app:**
- *Claude chat or Cowork:* Customize, then Plugins, then Add, then Upload plugin. Pick `job-autopilot.plugin`, then press Install.
- *Claude Code (the Code tab):* unzip the file, then type `/plugin marketplace add <the unzipped folder>`, then `/plugin install job-autopilot@job-autopilot`, then `/reload-plugins`.
- *Claude Code in a terminal:* `python scripts/install.py` from the unzipped folder.

## 2. Set it up (about 15 minutes, once)

Say **"set up Job Autopilot"**. Claude asks:

- where to keep your job folder (your Excel tracker and notes live there, on your computer);
- for your resume, 3 to 5 cover letters you wrote, your education papers and any work samples;
- what jobs you want, where, and what you won't accept;
- which companies you'd love to work for;
- which browser it may use, whether to use LinkedIn, and whether it may make accounts on company job sites for you.

It only asks what your documents didn't already answer.

## 3. Use it

Just say what you want, in your own words:

| Say | What happens |
|---|---|
| "Find me jobs" | It searches for your role and similar ones, picks the best matches and opens your tracker so you can approve. Then it researches those companies and drafts the letters. Jobs where you miss a requirement are shown separately, so you can decide to try anyway. |
| "Apply to the ones I approved" | It goes to each company's site, signs in, fills in the form and sends it, one at a time. It tells you what needs you. |
| "What is this company like?" | It reads what the company publishes and tells you what they care about, with links. Your letters use it, so they fit the company as well as the job. |
| "Only jobs I can take" | It does this on its own: a "remote" job that hires only in the US or Brazil is left out when you live in Nepal. Tell it every country where you may work. |
| "Is this job real?" | It checks that the company still lists the job, that it isn't already near the end, and that it isn't a scam. It does this for every job it finds, and again right before applying. |
| "Nobody is replying" | It shows which applications deserve one follow-up, writes it for you to send, and tells you which to let go. |
| "I have an interview on Friday" | It gives you likely questions, your own story for each, good questions to ask, and a practice round. |
| "What should I improve?" | It looks at the jobs you applied to and tells you what to add to your CV, what your portfolio is missing, and which skills keep coming up. It also does this by itself after every 5 applications. |
| "What needs me?" | A short list of questions only you can answer, and anything that got stuck. |
| "Open my job tracker" | Opens the Excel file. |
| "Find jobs every weekday at 8am" | Sets up an automatic search (see below). |
| "Why didn't it apply?" | It explains in plain words and fixes it with you. |
| "Help" | A short guide and where things stand. |

## Automatic runs

Ask, for example, "look for remote design jobs every weekday at 8am" or "send me a summary every Friday".

- **In the Claude app (Code tab):** Claude sets it up as a scheduled task, or shows you the four clicks. It runs while the app is open and your computer is awake.
- **In a terminal:** Claude adds it to your computer's own scheduler.

Automatic runs search, shortlist and draft. They only submit applications if you turn that on, and even then only for jobs you approved.

## What it will never do

- Make things up about you. If it doesn't know, it asks.
- Apply to a job you didn't approve.
- Message anyone for you. It writes the message, you send it.
- Pay for anything. If a site asks for money, it stops and tells you.
- Type ID numbers or bank details. You do those.
- See your passwords. They stay in your computer's own keychain.
- Get past "are you human?" checks. It fills in everything first, so all you do is tick the box.
- Send your information anywhere except the applications you approved.

## Where your things are

Your job folder (you choose where in setup) holds:
- `tracker.xlsx`, your job tracker;
- `INDEX.md` and a `profile` folder with notes about you;
- your letters.

Claude tells you where it is at the start of every session, and finds it again by itself next time.
