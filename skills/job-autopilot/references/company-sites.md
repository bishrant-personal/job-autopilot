# Applying on company sites

Most jobs, including most LinkedIn ones, end on the company's own site. `scripts/sitebrowser.py` drives those in the **helper window**: a normal Chrome or Edge window with its own profile in the data folder, so sign-ins made in it are remembered. Each command returns the page `kind`, the fields with a `ref`, and a `say` line with the next move. No screenshots needed.

```bash
W="python ${CLAUDE_PLUGIN_ROOT}/scripts/sitebrowser.py"
$W open "<link>" --title "<role>"   # unwraps LinkedIn links, refuses optional cookies, presses Apply, follows new tabs, picks "Apply manually", stops at the form
$W fill --json @answers.json        # [{"ref":"f0-3","value":"Nepal"}]: text, dropdown, radio, checkbox, date
$W upload --file "<resume>"         # --kind "cover" for the letter, or --ref
$W next                             # multi-step forms; refuses while required fields are empty
$W submit --job JOB-0007            # approved jobs only, once
$W signin | signup | wait | go | state | click "<text>" | shot | stop
```

Tell the person once per run: "I'm opening a helper window for company sites. Leave it open; I'll tell you if I need a click."

## The loop

1. `open` with the job's `Link` and role.
2. Act on `kind`:

| kind | Do |
|---|---|
| `form` | `fill` every field you can answer (`fields.md` sorting), `upload` the resume, then `next` or `submit` |
| `review` | Compare with the tracker, then `submit` |
| `login`, `login-choice`, `signup` | Next section |
| `code`, `check-email` | Preferences `Email codes`: `ask` = ask the person for the code; `read` = read the newest message from that company in their open mail tab, take only the code or link. Never read other mail |
| `captcha` | Say what to click, then `wait`. Nobody there: Issue `captcha`, `Needs you`, next job |
| `payment` | Stop. Tell the person what is being charged, how much and the link, and that real employers rarely charge applicants. Issue `payment`, `Needs you`. Never type card details or press pay |
| `denied` | The site refused the helper window. Use the person's own browser (`browser.md`) for that job. Do not retry here |
| `done` | Confirmed |
| `already-applied` / `closed` | Set that status |
| `other` | Read `buttons`, `click` the one that leads to the application; at most three tries, then `shot`, then Issue `page-error` |

3. `fill` returns `problems` (with the real options when none matched), `still_required`, and `new_questions` that appeared because of an answer. Deal with all three before moving on.
4. `submit` refuses a job that `postcheck.py` hasn't seen today, or found `closed`, `late` or `scam?`. Check it, or ask the person; `--person-said-apply` only when they named this job after hearing why. It returns `result`: `confirmed` → `Applied` with the confirmation text. `not sent` → fix and submit again. `captcha` → `wait`, then `submit` again if the form is still there. `unconfirmed` → `Unconfirmed`, never again.
5. `stop` at the end of the run.

## Signing in for the person

In this order:

1. **Already signed in**: the helper window remembers.
2. **Saved account**: `signin`. The password goes from the computer's keychain straight into the page. You never see it, and it is only typed on the exact site it was saved for. One try; a refused password is not tried again.
3. **No account yet**: `signup`, if Preferences `Create accounts` is `yes`. It uses the person's email and a new strong password, accepts the required terms, leaves marketing boxes empty, and saves the account. Say `tell_person` in the summary. If the setting is blank, ask once and save the answer.
4. **They already have an account there**: `accounts.py add <site>` opens a small window where they type the password themselves. Or they sign in once in the helper window while you `wait`.

Never ask for a password in chat, and never type one with `fill` or another browser tool. If the person pastes one in chat, do not use it: point them to the small window and suggest changing it. A code from an authenticator app or phone for Google, LinkedIn or email is always theirs.

`accounts.py list` shows the sites; `accounts.py reveal <site>` shows a password on their screen only.

## Captchas

Not solved, not bypassed. They cost the person one click at most:
- Fill and upload everything first; `submit` then stops at `ask`.
- `wait` brings the window forward and carries on as soon as the box is ticked.
- Several waiting? Collect them and do them in one sitting at the end of the run.

## When the helper window cannot be used

Cowork or chat, no Chrome or Edge, or Preferences `Company sites` = `browser`: use the browser in `browser.md`. Run `scripts/apply_page.js` with its JavaScript tool for the same `kind`, buttons and blockers, and `scripts/extract_fields.js` for the fields, then follow the same table. Signing in there is the person's step, or their browser's saved password.
