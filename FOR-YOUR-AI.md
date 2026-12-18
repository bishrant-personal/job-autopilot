# For the AI installing Job Autopilot

The person handed you this plugin and wants it working. They are probably not a developer. Do the work yourself, explain in plain words, and ask them only for clicks you cannot make. Rules for explaining are in `skills/job-autopilot/references/plain-help.md`.

## 1. Work out where you are running

| You are | You can tell because | Install path |
|---|---|---|
| Claude Code in a terminal | the `claude` command exists (`claude --version` works) | 2A |
| Claude Code in the desktop app (Code tab) | you have Bash, but no `claude` command | 2B |
| Claude chat or Cowork in the app | you can't run commands on their computer, or you run in a sandbox | 2C |

## Quickest when there is internet: from GitHub

In Claude Code (app or terminal) the person types `/plugin marketplace add bishrant-personal/job-autopilot`, then `/plugin install job-autopilot@job-autopilot`, then `/reload-plugins`. Updates: they type `/plugin`, open **Marketplaces**, pick `job-autopilot` and choose **Update marketplace**, or you run `claude plugin marketplace update job-autopilot` and then `claude plugin update job-autopilot@job-autopilot`; then restart. The first command alone only refreshes the list. Then run `python scripts/install.py --check` from the installed copy only if the spreadsheet helper is missing (doctor says so).

## 2A. Terminal

1. Unzip if needed. Run `python scripts/install.py` from the plugin folder (`py` on some Windows machines). It installs the spreadsheet helper, copies the plugin to `~/JobAutopilot-plugin`, registers it and installs it.
2. Pass its `say` lines on to the person in plain words.
3. Ask them to restart Claude Code (or type `/reload-plugins`).

## 2B. Claude Code in the desktop app

1. Run `python scripts/install.py`. Same as above, but it can't register the plugin, so it prints the steps.
2. Ask the person to type these three lines into the message box, one at a time (they are app commands, so only they can type them):
   ```
   /plugin marketplace add <plugin_folder from the installer output>
   /plugin install job-autopilot@job-autopilot
   /reload-plugins
   ```
3. Check it worked: `/job-autopilot:help` should exist.

## 2C. Claude chat or Cowork

1. The plugin installs from the file itself: Customize, then Plugins, then Add, then Upload plugin. Pick `job-autopilot.plugin` (or the zip). If you can build files, make the `.plugin` from the folder's contents (a zip whose root has `.claude-plugin/plugin.json`).
2. Tell the person the clicks. Then start a new chat.
3. Here, the helper programs run in a temporary workspace. The job folder must live **inside the folder they shared with Claude**, or it disappears when the session ends. Setup handles this; mention it once.
4. Chat mode ignores the plugin's parallel agents. Do the same work one step at a time.

## 3. After installing

Tell the person, in two or three sentences:
- what Job Autopilot does;
- that they can now say "set up Job Autopilot";
- that it keeps everything on their computer and asks before anything is sent.

Then run setup if they want to start now. Every later session starts by saying where their tracker is (`tracker.py where`).

## 4. Requests to recognise later

The `job-autopilot` skill handles plain requests ("find me jobs", "apply", "what needs me", "open my tracker", "why didn't it apply", "schedule a search every morning", "I have an interview", "is this job real", "help"). Commands: `/job-autopilot:setup`, `hunt`, `apply`, `interview`, `improve`, `doctor`, `sheet`, `schedule`, `help`.

## 5. Optional extras (ask first, one line each)

- `python scripts/install.py --with-jobspy`: searches LinkedIn and Indeed without opening the browser (needs Python 3.10+).
- `python scripts/install.py --with-playwright`: also downloads a browser for reading job pages in the background. Applying on company sites does not need it when Chrome or Edge is installed.
- Claude in Chrome extension: lets Claude fill in applications in their Chrome. They install it from the Chrome Web Store and sign in.
