#!/usr/bin/env python3
"""Install Job Autopilot from an unzipped copy. Run by the person's AI, not by the person.

    python scripts/install.py [--with-jobspy] [--with-playwright] [--dest <folder>] [--check]

1. Checks Python and installs the spreadsheet helper (openpyxl) if missing.
2. Copies the plugin to a stable folder (default ~/JobAutopilot-plugin), so deleting the download is safe.
3. If the `claude` command exists (Claude Code in a terminal), registers and installs the plugin.
   Otherwise prints the clicks for the Claude desktop app.
Prints JSON with plain-language `say` lines to pass on to the person.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent
SKIP = {".git", ".inbox", "__pycache__"}


def say(obj, code=0):
    sys.stdout.buffer.write((json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    sys.exit(code)


def pip_install(pkgs):
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "-U", *pkgs], capture_output=True, text=True)
    if r.returncode != 0:  # some Pythons (Microsoft Store, venvs) refuse --user
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-U", *pkgs], capture_output=True, text=True)
    return r.returncode == 0, (r.stderr or r.stdout)[-400:]


def copy_plugin(dest):
    if dest.resolve() == SRC:
        return False
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(SRC, dest, ignore=lambda d, names: [n for n in names if n in SKIP or n.endswith(".pyc")])
    return True


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dest", default=str(Path.home() / "JobAutopilot-plugin"))
    p.add_argument("--with-jobspy", action="store_true", help="LinkedIn/Indeed search without the browser (Python 3.10+)")
    p.add_argument("--with-playwright", action="store_true", help="read JavaScript-only job pages without the browser")
    p.add_argument("--check", action="store_true", help="only report what is installed")
    a = p.parse_args()
    steps, problems = [], []

    v = sys.version_info
    if v < (3, 9):
        say({"ok": False, "say": [f"This computer has Python {v.major}.{v.minor}; the add-on needs 3.9 or newer.",
                                  "Windows: open the Microsoft Store, search 'Python 3.12', press Get, then tell me 'done'.",
                                  "Mac: I'll guide you through the installer from python.org."]}, 1)
    steps.append(f"Python {v.major}.{v.minor} is ready.")

    try:
        import openpyxl  # noqa: F401
        steps.append("The spreadsheet helper is already installed.")
    except ImportError:
        if a.check:
            problems.append("The spreadsheet helper (openpyxl) is not installed yet.")
        else:
            ok, err = pip_install(["openpyxl"])
            (steps if ok else problems).append("Installed the spreadsheet helper." if ok else
                                               f"Could not install the spreadsheet helper: {err.strip()[-200:]}")
    if not a.check:
        ok, err = pip_install(["playwright", "keyring"])  # uses the Chrome or Edge already on the computer
        (steps if ok else problems).append("Installed the helper window for applying on company sites, and the password keeper." if ok else
                                           f"Could not install the company-site helper: {err.strip()[-160:]}")
    for flag, pkgs, label in ((a.with_jobspy, ["python-jobspy"], "the LinkedIn/Indeed search helper"),
                              (a.with_playwright, ["playwright"], "the page reader")):
        if flag and not a.check:
            ok, err = pip_install(pkgs)
            if ok and pkgs == ["playwright"]:
                subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], capture_output=True)
            (steps if ok else problems).append(f"Installed {label}." if ok else f"Skipped {label}: {err.strip()[-160:]}")

    dest = Path(a.dest).expanduser()
    if not a.check:
        moved = copy_plugin(dest)
        steps.append(f"Copied the add-on to {dest} (the download can be deleted)." if moved else f"The add-on lives in {dest}.")
    claude = shutil.which("claude")
    plugin_file = SRC.parent / "job-autopilot.plugin"
    app_steps = {
        "claude_chat_or_cowork": [
            "In the Claude app, click Customize, then Plugins, then Add, then Upload plugin.",
            "Choose the file job-autopilot.plugin (or the job-autopilot zip) and press Install or Accept.",
            "Start a new chat and say: set up Job Autopilot.",
        ],
        "claude_code_in_the_app": [
            f"In the Code tab, type:  /plugin marketplace add {dest}",
            "Then type:  /plugin install job-autopilot@job-autopilot",
            "Then type:  /reload-plugins   (or close and reopen the app)",
            "Then say: set up Job Autopilot.",
        ],
    }
    if claude and not a.check:
        r1 = subprocess.run([claude, "plugin", "marketplace", "add", str(dest)], capture_output=True, text=True)
        if r1.returncode != 0 and "already" in (r1.stderr + r1.stdout).lower():
            subprocess.run([claude, "plugin", "marketplace", "update", "job-autopilot"], capture_output=True, text=True)
        r2 = subprocess.run([claude, "plugin", "install", "job-autopilot@job-autopilot"], capture_output=True, text=True)
        if r2.returncode != 0 and "already" in (r2.stderr + r2.stdout).lower():
            r2 = subprocess.run([claude, "plugin", "update", "job-autopilot@job-autopilot"], capture_output=True, text=True)
        if r2.returncode == 0:
            steps.append("Installed the add-on in Claude Code. Restart Claude Code (or type /reload-plugins) to switch it on.")
        else:
            problems.append("The automatic install didn't go through; the clicks below do the same thing.")
    say({"ok": not problems, "say": steps + problems, "plugin_folder": str(dest),
         "terminal_found": bool(claude), "plugin_file": str(plugin_file) if plugin_file.exists() else "",
         "if_not_installed_yet": app_steps,
         "after_install": "Say 'set up Job Autopilot'. It asks where to keep your job folder, then what it needs to know about you."})


if __name__ == "__main__":
    main()
