# When something fails

Every failure gets three things, in this order:
1. **Do the fix** from the table if it is Claude's to do (one retry at most).
2. **Record it**: `tracker.py issue-add --json '[{"Job ID":"JOB-0007","Stage":"Apply","Type":"<type>","What happened":"<one line, what you saw>","Next step":"<one line, what fixes it>","Owner":"You|Claude","Retry":"Yes|No"}]'`. Set the job's status in the same breath.
3. **Move on** to the next job. One stuck job never stops the run.

Tell the person at the end of the run, grouped: "3 need you: ..." with the next step for each. The Dashboard's "What needs you" list shows the same.

## General principles

- **Fail closed.** If unsure whether something worked, assume it did not and say so. Never mark `Applied` without a confirmation on the page.
- **Never retry a submit blindly.** A submit that may have gone through becomes `Unconfirmed`. Retrying risks a duplicate application, which looks worse than a missed one.
- **Never work around a gate.** Company-site sign-ins and accounts are yours through `sitebrowser.py` (`company-sites.md`). Captchas, bot checks, phone codes, payments and assessments are the person's.
- **One retry, then record.** Retrying the same action three times wastes the run and can trip rate limits.
- **Keep what was typed.** Before giving up on a half-filled form, write any answers typed so far to Extra Fields (`Timing: After applying`, `State: Drafted - check`) so the next attempt is fast.

## Search stage

| Type | Symptom | Do | Status / owner |
|---|---|---|---|
| search-source-failed | `jobsearch.py run` lists an error for a company board | 404: the token is wrong. Run `jobsearch.py detect <careers URL>`, fix the Companies row. Timeout or 5xx: skip, it retries next run | Issue only if it fails twice; Owner Claude |
| search-source-failed | "no public board and no Careers URL" | Add the company's careers page URL to Companies; the `sites` source then reads it (Playwright only if needed) | Note in Companies `Notes` |
| search-source-failed | "(site)" error: blocked | The careers page has a bot check or robots.txt refusal. Search it in the person's browser | Note in Companies `Notes` |
| rate-limited | HTTP 429 from a feed, Workday or JobSpy | Stop that source for this run. Do not loop. Cached results are reused for 6-24h | Issue, Owner Claude, Retry Yes |
| (none) | Zero candidates | Run `jobsearch.py explain "<a title they want>"` to see which filter drops it; then loosen `Title must include any`, `Posted within days`, `Locations` with the person | Ask the person |
| (none) | Too many weak candidates | Tighten `Title exclude`, add `Must have keywords`, raise `Minimum match` | Ask the person |
| (none) | A warning says changes "could not be written" | They were made while Excel had the file open, and the row is gone now. They are kept in `not-written.jsonl`: tell the person which, and enter them again if still wanted | No issue |
| bot-check | `jobsearch.py page` or the browser shows a challenge page (Cloudflare, "verify you are human", press-and-hold) | Never work around it. Open the page in the person's own browser; they pass the check themselves, then continue | Needs you, Owner You |
| (none) | `page` says robots.txt disallows it | Read it in the person's browser instead (a person browsing is fine; the script is not) | No issue |
| (none) | `page` returns very little text and no Playwright | Page needs JavaScript: read it in the browser, or install Playwright (`doctor` shows how) | No issue |
| posting-closed | The job page says closed, 404s or redirects to the careers home | Do not shortlist; if already shortlisted, set `Closed` | Closed |
| duplicate | Same job under another board or a repost | Keep the company's own ATS link, skip the rest | Skip silently |

## Pre-scan and apply stage

| Type | Symptom | Do | Status / owner |
|---|---|---|---|
| login-wall | Sign-in page before the form | `sitebrowser.py signin`. No saved account: `signup`, or the person signs in once in the helper window. Password refused: do not retry, `accounts.py add <site>` | Issue only if it still fails: Needs you, Owner You, Retry Yes |
| account-required | "Create an account" (Workday, iCIMS, Taleo) | `sitebrowser.py signup` if `Create accounts` is yes; blank: ask once | Issue only if refused: Needs you, Owner You, Retry Yes |
| email-code | The site emailed a code or link | `Email codes` = read: take it from their open mail tab. Otherwise ask | Needs you, Owner You, Retry Yes |
| payment | The site asks for money | Stop. Tell the person what, how much, the link, and that it may be a scam | Needs you, Owner You, Retry No |
| captcha | Captcha, "verify you are human", Cloudflare check | Fill everything first, then the person ticks it in the window (`wait`) and you continue | Needs you, Owner You |
| bot-check | `denied`: the site refuses the helper window | Use the person's own browser for that job. Do not retry in the helper window | Issue if that fails too |
| assessment | Timed test, coding challenge, personality test, video interview | Never take it. Record with the link | Needs you, Owner You, Retry No |
| iframe-form | Field extractor returns no fields but `frames` has an ATS URL | Open the frame URL directly, extract again | No issue if it works |
| field-not-registering | Typed value disappears, or "required" error stays after filling | Use the browser's typing / form-input tool instead of setting `.value` by script; click out of the field (blur); for dropdowns open the list and click the option | Issue if still failing, Owner Claude |
| upload-failed | Resume or letter upload shows no file, or wrong format error | Check the file exists (`doctor`), convert to PDF, try the upload tool again once. Some sites want a drag-drop: use the file-upload tool on the hidden `input[type=file]` | Blocked, Owner You if it still fails |
| required-unknown | Required question with no safe answer in the tracker | Record the question as `Needs you` in Extra Fields with the options; stop this job | Needs you, Owner You |
| multi-step-stuck | "Next" does nothing, same step repeats | Re-extract fields and look for a required field that is not `filled` (often a hidden radio or a checkbox). Scroll the form; check for an error banner text | Blocked if still stuck, Owner Claude |
| page-error | 500 page, blank form, "something went wrong" | Reload once. Still broken: record | Blocked, Retry Yes |
| browser-disconnected | Browser tools stop responding or tab is gone | Re-run the browser's tab-context call, open a new tab, resume from the job in `Applying` | Issue if it repeats, Owner You (restart browser / extension) |

## Submit stage

| Type | Symptom | Do | Status / owner |
|---|---|---|---|
| posting-closed | `submit` says closed, or the reply says the role was filled | Don't send. A reply "we'll keep you in mind": note it with the date, it is a contact worth writing to later | Closed |
| (none) | `submit` says late | Tell the person why; send only if they name the job | Ready, held back |
| submit-unconfirmed | Clicked submit, no "thank you" / confirmation text | Wait a few seconds and read the page again once. Still nothing: do NOT click again | Unconfirmed, Owner You ("check your email for a confirmation") |
| duplicate | "You have already applied" | It went through earlier | Applied, note "already applied" |
| fact-check | `checks.py facts` lists a number, name, skill, credential or years claim not in the tracker | Remove it or ask the person to confirm and add the fact to Experience/Stories | Fix before submit, no issue |
| writing | `writecheck.py` fails after 3 rounds | Show the person the remaining findings; their call | Needs you if they want to rewrite |
| privacy | `checks.py privacy` finds an ID, bank, card or password value | Remove it. If the form requires it, the person types it themselves | Needs you, Owner You |
| tracker-lost | `where` says no tracker but the person has one | `where --find`, then `--home <path>` or `tracker.py move` to where it should live | Fixed |
| tracker-busy | "Another job-autopilot write is still running" | Wait a few seconds and retry; a lock older than 2 minutes clears itself | None |
| linkedin-check | LinkedIn shows a security check, captcha, restriction or limit | Stop LinkedIn for the day, continue with other sources (`linkedin.md`) | Issue `bot-check`, Owner You |
| linkedin-login | LinkedIn shows a sign-in wall | Ask the person to sign in, then resume from the open job | Paused |

## Tracker and environment

| Type | Symptom | Do |
|---|---|---|
| tracker-locked | A write returns `"queued": true` | Normal while Excel is open. Remind the person once to save and close Excel; queued changes are written on the next write |
| (none) | `openpyxl is missing` | `python -m pip install openpyxl` |
| (none) | Script not found | Glob `**/job-autopilot/scripts/tracker.py` under `~/.claude/plugins` |
| (none) | Workbook looks old or broken | Close Excel, then `tracker.py restyle` (keeps all rows, writes a backup next to it) |
| (none) | A job stays `Applying` after a crash | `tracker.py doctor` lists it. Check the site or email: set `Applied` or back to `Ready` |

## Recovering a run

Start every apply run with `tracker.py doctor`. It lists jobs stuck in `Applying` or `Unconfirmed`, missing files, the queue, and open issues. Resolve those first (ask the person about the unconfirmed ones), then continue with the approved list.

When the person fixes something on their side (signed in, made the account, answered the question), set the issue `Fixed` (`issue-set ISS-0003 --json '{"State":"Fixed"}'`) and the job back to `Ready`.
