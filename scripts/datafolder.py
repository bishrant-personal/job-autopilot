"""The data folder as a small workspace: one router (INDEX.md), one Markdown file per topic.

tracker.xlsx stays the store for tables (jobs, fields, issues, profile rows). After every save the
profile sheets are written out as Markdown so Claude reads only the slice a task needs instead of
the whole workbook. Hand-written files (understanding, context, style) are never overwritten.
"""
from pathlib import Path

GENERATED_NOTE = "<!-- Generated from tracker.xlsx on every save. Change the sheet (or tracker.py), not this file. -->"

# file -> (title, sheets/sections it comes from, sensitive?)
GENERATED = {
    "profile/personal.md": ("Personal details", "Profile: Identity, Contact, Links, Eligibility, Voluntary", True),
    "profile/skills.md": ("Skills and summary", "Profile: Work", False),
    "profile/experience.md": ("Experience", "Experience", False),
    "profile/education.md": ("Education", "Education", False),
    "profile/works.md": ("Works and portfolio", "Works", False),
    "profile/stories.md": ("Stories (STAR+R)", "Stories", False),
    "profile/answers.md": ("Answer bank", "Answer Bank", False),
    "profile/preferences.md": ("What they are looking for", "Preferences", False),
    "profile/documents.md": ("Documents", "Documents", False),
}

HAND = {
    "profile/understanding.md": """# Understanding

What Claude has learned about this person beyond the facts. Update it after setup and whenever
something new comes up. Keep it short; bullets are fine.

## What they want next and why

## What they are proud of (in their words)

## How they talk about themselves

## Strengths a reader should notice first

## Things to avoid saying or implying

## Open questions to ask them
""",
    "profile/context.md": """# Context

The person's situation right now. Facts that change; date each line.

## Search status
(when they started, how many applied, any interviews)

## Timeline and constraints
(notice period, visa, relocation, dates they cannot start)

## Notes from past sessions
""",
}

ROUTES = [
    ("Start of a session", "INDEX.md only, then `tracker.py where`"),
    ("Search and score jobs", "preferences.md, skills.md, understanding.md (first section)"),
    ("Cover letter", "style.md, understanding.md, stories.md, experience.md, works.md and skills.md for the proof; personal.md only for name and contact line; the posting from `jobsearch.py posting <ID>`; the company from `company.py show <ID>`"),
    ("Form answers / extra fields", "answers.md, personal.md, context.md; for \"why us\" and other long answers also stories.md and `company.py show <ID>`"),
    ("Resume bullets", "experience.md, stories.md, works.md"),
    ("Interview prep", "stories.md, experience.md, works.md, answers.md; the letter and Extra Fields sent for that job; the posting and `company.py show <ID>`"),
    ("Message to someone at the company", "style.md, stories.md; `company.py show <ID>`"),
    ("What to improve (CV, portfolio, skills)", "`growth.py report`, then IMPROVE.md from the last review"),
    ("Fact check a draft", "`tracker.py factcheck` (reads the tracker itself)"),
    ("Privacy check before submit", "`checks.py privacy` (reads the tracker itself)"),
]

PERSONAL_SECTIONS = {"Identity", "Contact", "Links", "Eligibility", "Voluntary"}


def _md_cell(v):
    return str(v).replace("\n", " ").replace("|", "/").strip()


def _kv_md(rows, sections):
    out, last = [], None
    for r in rows:
        if r.get("Section") not in sections or r.get("Value") in (None, ""):
            continue
        if r["Section"] != last:
            out.append(f"\n## {r['Section']}\n")
            last = r["Section"]
        out.append(f"- **{r.get('Field')}:** {_md_cell(r['Value'])}")
    return out


def _records_md(rows, title_keys, skip=()):
    out = []
    for r in rows:
        head = " / ".join(_md_cell(r[k]) for k in title_keys if r.get(k))
        out.append(f"\n## {head or 'Untitled'}\n")
        for k, v in r.items():
            if k in title_keys or k in skip or v in (None, ""):
                continue
            out.append(f"- **{k}:** {_md_cell(v)}")
    return out


def render(wb, rows_fn):
    prof = rows_fn(wb["Profile"])
    pages = {
        "profile/personal.md": _kv_md(prof, PERSONAL_SECTIONS),
        "profile/skills.md": _kv_md(prof, {"Work"}),
        "profile/experience.md": _records_md(rows_fn(wb["Experience"]), ("Title", "Company"), ()),
        "profile/education.md": _records_md(rows_fn(wb["Education"]), ("Degree", "School")),
        "profile/works.md": _records_md(rows_fn(wb["Works"]), ("Title",)),
        "profile/stories.md": _records_md(rows_fn(wb["Stories"]), ("Title",)),
        "profile/answers.md": _records_md(rows_fn(wb["Answer Bank"]), ("Question",), ("Last used",)),
        "profile/preferences.md": _kv_md(rows_fn(wb["Preferences"]),
                                         {r.get("Section") for r in rows_fn(wb["Preferences"])}),
        "profile/documents.md": _records_md(rows_fn(wb["Documents"]), ("Name",)),
    }
    return pages


def export(home, wb, rows_fn):
    """Write the generated pages and INDEX.md. Cheap: only files whose text changed are touched."""
    home = Path(home)
    sizes = {}
    for rel, lines in render(wb, rows_fn).items():
        title, src, sensitive = GENERATED[rel]
        warn = "\n> Sensitive. Read only for forms that ask for these details; never paste into letters or prompts to other services.\n" if sensitive else ""
        body = f"# {title}\n{GENERATED_NOTE}\nSource: {src}.\n{warn}" + ("\n".join(lines) if lines else "\n_(empty so far)_") + "\n"
        f = home / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        if not f.exists() or f.read_text(encoding="utf-8") != body:
            f.write_text(body, encoding="utf-8")
        sizes[rel] = len(body)
    for rel, tmpl in HAND.items():
        f = home / rel
        if not f.exists():
            f.write_text(tmpl, encoding="utf-8")
        sizes[rel] = f.stat().st_size
    style = home / "profile" / "style.md"
    if style.exists():
        sizes["profile/style.md"] = style.stat().st_size
    write_index(home, sizes)
    guard(home)


def write_index(home, sizes):
    rows = []
    for rel in sorted(sizes):
        kind = "generated" if rel in GENERATED else "hand-written"
        sens = " (sensitive)" if rel in GENERATED and GENERATED[rel][2] else ""
        rows.append(f"| [{rel}]({rel}) | {kind}{sens} | ~{max(1, sizes[rel] // 4)} |")
    text = "\n".join([
        "# Job Autopilot data folder",
        "",
        "This is a router: read the row for the task, then open only those files.",
        "",
        "## By task",
        "",
        "| Task | Read |",
        "|---|---|",
        *[f"| {a} | {b} |" for a, b in ROUTES],
        "",
        "## Files",
        "",
        "| File | Kind | Tokens |",
        "|---|---|---|",
        *rows,
        "| tracker.xlsx | the store: jobs, extra fields, issues, all profile rows | open with /job-autopilot:sheet |",
        "| letters/ | drafts, one per job, and short messages | |",
        "| interviews/ | prep pages, one per job | |",
        "| companies/ | what each company says about itself, with the source of every line | |",
        "| docs/ | resume, transcripts, certificates | |",
        "",
        "Generated files change through tracker.py. Hand-written files are edited directly.",
        "Private: this folder holds personal data. It is excluded from git by its own .gitignore.",
        "",
    ])
    f = Path(home) / "INDEX.md"
    if not f.exists() or f.read_text(encoding="utf-8") != text:
        f.write_text(text, encoding="utf-8")


def guard(home):
    """Keep personal data out of any git repo the folder may sit in."""
    gi = Path(home) / ".gitignore"
    if not gi.exists():
        gi.write_text("# Personal job-search data: never commit.\n*\n", encoding="utf-8")


def in_git_repo(home):
    for d in [Path(home), *Path(home).parents]:
        if (d / ".git").exists():
            return str(d)
    return None
