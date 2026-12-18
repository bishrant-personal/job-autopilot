#!/usr/bin/env python3
"""Job-site accounts. Passwords live in the computer's own keychain (Windows Credential Manager, macOS
Keychain, Secret Service), never in the tracker, the data folder, the chat or any output of this script.

    accounts.py list                         sites with a saved account (no passwords)
    accounts.py add <site> [--user <email>]  opens a small window where the person types their password
    accounts.py reveal <site>                shows a saved password in a window on the person's screen
    accounts.py remove <site>

`sitebrowser.py signin` / `signup` read and write these. A password is only ever typed into the exact
site it was saved for, over https.
"""
import argparse
import json
import secrets
import string
import sys
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tracker as T  # noqa: E402

SERVICE = "job-autopilot"
LOCAL = {"127.0.0.1", "localhost"}


def site_of(value):
    """'https://acme.wd5.myworkdayjobs.com/en-US/x' or 'acme.wd5...' -> the exact host."""
    v = str(value).strip().lower()
    return (urlsplit(v if "//" in v else f"//{v}").hostname or "").removeprefix("www.")


def ring():
    try:
        import keyring
        from keyring.backends import fail
    except ImportError:
        T.out({"error": "The password keeper is not installed", "fix": "python -m pip install --user keyring"}, 1)
    if isinstance(keyring.get_keyring(), fail.Keyring):
        T.out({"error": "This computer has no keychain I can use",
               "fix": "The person signs in themselves in the helper window; the session is remembered."}, 1)
    return keyring


def index_file(home):
    return Path(home) / "accounts.json"


def index(home):
    f = index_file(home)
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def note(home, site, **data):
    """Remember facts about an account. Never a password."""
    idx = index(home)
    idx[site] = {**idx.get(site, {}), **data}
    index_file(home).write_text(json.dumps(idx, indent=1), encoding="utf-8")


def find(home, url):
    """Account for this page, or None. Exact host only, so a look-alike site never gets a password."""
    parts = urlsplit(url)
    site = site_of(url)
    if parts.scheme != "https" and parts.hostname not in LOCAL:
        return None
    acc = index(home).get(site)
    return {"site": site, **acc} if acc else None


def password(site, user):
    return ring().get_password(f"{SERVICE}:{site}", user)


def save(home, site, user, pw, **data):
    ring().set_password(f"{SERVICE}:{site}", user, pw)
    note(home, site, user=user, saved=T.now(), failed=None, **data)


def new_password(n=18):
    """Meets the usual rules: upper, lower, digit and symbol, with symbols most sites accept."""
    sets = (string.ascii_uppercase, string.ascii_lowercase, string.digits, "!@#$%")
    chars = [secrets.choice(s) for s in sets] + [secrets.choice("".join(sets)) for _ in range(n - 4)]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def window(title, text, secret=None):
    """Ask for a password (secret=None) or show one, on the person's own screen."""
    try:
        import tkinter as tk
        root = tk.Tk()
    except Exception as e:
        T.out({"error": f"Could not open a window here ({str(e)[:80]})",
               "fix": "The person signs in themselves in the helper window; the session is remembered."}, 1)
    root.title(title)
    root.attributes("-topmost", True)
    tk.Label(root, text=text, justify="left", wraplength=380, padx=16, pady=12).pack(anchor="w")
    box = tk.Entry(root, width=44, show="" if secret else "*")
    box.pack(padx=16)
    if secret:
        box.insert(0, secret)
    got = {}

    def done(*_):
        got["value"] = box.get()
        root.destroy()
    tk.Button(root, text="Close" if secret else "Save", command=done, padx=12).pack(pady=12)
    root.bind("<Return>", done)
    box.focus_force()
    root.mainloop()
    return got.get("value", "")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--home")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    s = sub.add_parser("add"); s.add_argument("site"); s.add_argument("--user")
    s = sub.add_parser("reveal"); s.add_argument("site")
    s = sub.add_parser("remove"); s.add_argument("site")
    a = p.parse_args()
    home = T.resolve_home(a.home)
    if a.cmd == "list":
        T.out({"accounts": [{"site": k, **v} for k, v in sorted(index(home).items())]})
    site = site_of(a.site)
    acc = index(home).get(site, {})
    if a.cmd == "add":
        user = a.user or acc.get("user") or T.kv_dict(T.load(home, replay=False)[0]["Profile"]).get("Email")
        if not user:
            T.out({"error": "Which email does this account use? Pass --user"}, 1)
        pw = window("Job Autopilot: save a sign-in",
                    f"Password for {site}\nAccount: {user}\n\nIt is kept in this computer's own keychain. Claude never sees it.")
        if not pw:
            T.out({"ok": False, "note": "The window was closed without a password."})
        save(home, site, user, pw, made_by="person")
        T.out({"ok": True, "site": site, "user": user})
    if not acc:
        T.out({"error": f"No saved account for {site}"}, 1)
    if a.cmd == "reveal":
        window("Job Autopilot: your password", f"{site}\nAccount: {acc['user']}", password(site, acc["user"]) or "(not found)")
        T.out({"ok": True, "note": "Shown on the person's screen only."})
    if a.cmd == "remove":
        try:
            ring().delete_password(f"{SERVICE}:{site}", acc["user"])
        except Exception:
            pass
        idx = index(home)
        idx.pop(site, None)
        index_file(home).write_text(json.dumps(idx, indent=1), encoding="utf-8")
        T.out({"ok": True, "removed": site, "note": "Removed here. The account on the site itself still exists."})


if __name__ == "__main__":
    main()
