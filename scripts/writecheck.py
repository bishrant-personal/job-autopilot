#!/usr/bin/env python3
"""job-autopilot writecheck: flag the patterns that make application writing read as machine-generated.

Deterministic, no network. Categories follow Wikipedia's "Signs of AI writing" guide plus
application-specific clichés. The person's own habits (quoted in profile/style.md, or listed
on an "Allowed:" line there) are never flagged.

    python writecheck.py <file or text> [--kind letter|answer|story|bullets|message] [--style path]

Prints JSON: score (0-100), pass, findings [{rule, severity, text, line, fix}], stats.
Pass = no high findings and score >= 85. Fix every high and medium finding, then re-run.
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# (rule, severity, regex, fix)
RULES = [
    # application clichés
    ("cliche-opening", "high", r"\bI am writing to (express|apply|submit)|\bI('m| am) writing (to|in regard)",
     "Open with substance: the match, a result or the company's problem."),
    ("formal-opening", "medium", r"\bplease (accept|find) (my|attached)",
     "Fine for formal public-sector letters that expect it; otherwise open with substance."),
    ("cliche-emotion", "high", r"\bI (was|am) (so |very |truly )?(thrilled|excited|delighted|eager|honou?red) to\b|\bexcited (about|by) the (opportunity|prospect)",
     "Cut the feeling; show interest through a specific reason."),
    ("cliche-fit", "high", r"\b(perfect|ideal|great|strong|excellent) fit\b|\bI believe I (would be|am) (a|an|the)\b|\bI am confident (that )?I\b|\bdream (job|role|company)\b",
     "Let the proof argue the fit; delete the claim."),
    ("cliche-close", "high", r"\bI look forward to hearing from you\b|\bat your earliest convenience\b|\bthank you for (your )?(time and )?consideration\b|\bI would welcome the opportunity\b",
     "Use the person's own close from style.md, or a plain next step."),
    ("cliche-self", "high", r"\b(results|detail)[- ]oriented\b|\bresults[- ]driven\b|\bteam player\b|\bgo-getter\b|\bself-starter\b|\bproven track record\b|\bhit the ground running\b|\bwear many hats\b|\bthink outside the box\b|\bpassionate about\b|\bhard[- ]working\b",
     "Replace the label with the thing they did."),
    ("flattery", "medium", r"\b(industry leader|world-class|renowned|esteemed|reputation for excellence|innovative company|cutting-edge company)\b|\byour company'?s mission resonates\b",
     "Name a concrete product, customer or problem instead."),
    ("value-echo", "medium", r"\b(?:I|my|me)\b[^.\n]{0,60}\b(?:shares?|aligns? (?:\w+ )?with|aligned (?:\w+ )?with|fits?(?: \w+)? with|match(?:es)?|embod(?:y|ies)|live by|believe in) (?:your|the company'?s)(?: \w+){0,2} (?:values?|mission|culture|vision|principles)\b|"
                             r"\byour(?: \w+){0,2} (?:values?|mission|culture|vision|principles) (?:\w+ )?(?:(?:aligns?|match(?:es)?) (?:\w+ )?(?:my|mine|me|with)|mirrors? my|speaks? to me|reflects? my)\b",
     "Don't say the values match: tell something the person did that a reader with those values would respect."),
    ("self-praise", "medium", r"\b(strong|excellent|exceptional|outstanding|great|superb|solid) (\w+ )?(communication|interpersonal|organi[sz]ational|leadership|analytical|problem[- ]solving|design|creative|technical|writing|people) (skills|abilities|ability)\b|\bkeen eye for\b|\beye for detail\b|\bquick learner\b",
     "Nobody believes a label. Tell the moment that shows it, or cut it."),
    ("plea", "medium", r"\b(given the (chance|opportunity)|if given|I hope (you will|to be) consider(ed)?|please consider me|I would be (honou?red|grateful))\b",
     "Offer something instead: the piece of work you would start with or show them."),
    # AI vocabulary
    ("ai-word", "medium", r"\b(delve|delves|delving|tapestry|testament|underscores?|underscoring|pivotal|crucial|intricate|intricacies|interplay|foster(s|ing|ed)?|garner(s|ed)?|showcas(e|es|ing|ed)|vibrant|enhanc(e|es|ing|ed)|leverag(e|es|ing|ed)|synerg(y|ies)|seamless(ly)?|robust|holistic|dynamic|cutting-edge|innovative|spearhead(ed|ing)?|elevat(e|es|ing|ed)|empower(s|ing|ed)?|unlock(s|ing|ed)?|harness(es|ing|ed)?|realm|embark(ed|ing)?|resonat(e|es|ed)|invaluable|meticulous(ly)?|paramount|multifaceted|ever-evolving|game-chang(er|ing)|transformative|streamlin(e|ed|ing))\b",
     "Use a plain verb or the concrete thing."),
    ("ai-landscape", "medium", r"\b(landscape|journey|navigat(e|ing|ed) (the|a|complex)|in today'?s (fast-paced|ever-changing|digital)|rapidly (evolving|changing)|evolving landscape|fast-paced environment)\b",
     "Drop the scene-setting; start at the point."),
    ("transition", "medium", r"(^|[.!?]\s+)(Additionally|Moreover|Furthermore|In addition|Consequently|Ultimately|In conclusion|Overall|Notably|Importantly),",
     "Link ideas through content, not connector words."),
    # structures
    ("negative-parallel", "medium", r"\bnot (just|only|merely|simply) [^.]{1,60}?,? but( also)?\b|\bit'?s not (just )?(about )?[^.,]{1,40}, it'?s\b|\bisn'?t just\b|\bmore than just\b",
     "Say the positive claim directly."),
    ("ing-tail", "medium", r",\s(highlighting|underscoring|emphasi[sz]ing|showcasing|reflecting|ensuring|fostering|demonstrating|contributing to|cementing|solidifying|reinforcing|illustrating)\b",
     "End the sentence; make the result its own sentence with a real subject."),
    ("copula-dodge", "low", r"\b(serves as|stands as|acts as a testament|boasts (a|an)|represents a (shift|step))\b",
     "Use 'is' or 'has'."),
    ("vague", "low", r"\b(various|numerous|a (wide )?(range|variety) of|a plethora of|myriad|countless|key stakeholders|cross-functional synergies)\b",
     "Name the actual things, or a number."),
    ("hedge-filler", "low", r"\b(I (truly |really )?(believe|feel|think) (that )?|it is (important|worth) (to note|noting)|it'?s worth noting|in order to|the fact that|needless to say|at the end of the day)\b",
     "Cut it; state the point."),
    ("intensifier", "low", r"\b(very|really|truly|deeply|incredibly|extremely|highly|genuinely|absolutely|basically|literally)\b",
     "Delete, or use a more precise word."),
    ("generic-end", "medium", r"\b(exciting times ahead|the future is bright|make a (meaningful|lasting|real) (impact|difference)|contribute to (your|the) (team'?s )?success|add value to your (team|organi[sz]ation))\b",
     "End on the specific problem they would take on."),
    ("chatbot-artifact", "high", r"\b(I hope this (helps|message finds you|email finds you)|Certainly!|As an AI|Here is (a|the) (draft|revised)|Feel free to)\b|\[(Company|Name|Role|Hiring Manager)[^\]]*\]",
     "Remove assistant chatter and unfilled placeholders."),
]
EN, EM = chr(0x2013), chr(0x2014)  # built at runtime so formatters cannot rewrite them
DASH = re.compile(rf"\s[{EN}{EM}]\s|{EM}|\s--\s")
TRIPLET = re.compile(r"\b(\w+(?:\s\w+)?), (\w+(?:\s\w+)?),? and (\w+(?:\s\w+)?)\b")
EMOJI = re.compile("[" + chr(0x1F300) + "-" + chr(0x1FAFF) + chr(0x2600) + "-" + chr(0x27BF) + "]")
MARKDOWN = re.compile(r"(^|\n)\s*(#{1,6}\s|[-*]\s|\d+\.\s)|\*\*[^*]+\*\*")
SEVERITY_COST = {"high": 10, "medium": 5, "low": 2}
LIMITS = {"letter": (150, 320), "answer": (5, 200), "story": (70, 200), "bullets": (10, 160), "message": (20, 130)}


def allowances(style_path):
    """Quoted phrases and an 'Allowed:' line in style.md are the person's own habits."""
    if not style_path or not Path(style_path).exists():
        return set(), False
    s = Path(style_path).read_text(encoding="utf-8")
    allowed = {q.strip().lower() for q in re.findall(r'"([^"\n]{2,80})"', s)}
    m = re.search(r"(?im)^\s*[-*]?\s*allowed\s*:\s*(.+)$", s)
    if m:
        allowed |= {x.strip().strip('"').lower() for x in m.group(1).split(",") if x.strip()}
    uses_dashes = any(w in allowed for w in ("em dash", "em dashes", "dashes", EM))
    return allowed, uses_dashes


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def sentences(text):
    body = re.sub(r"\s+", " ", text)
    return [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", body) if len(x.split()) >= 2]


TURN = re.compile(r"\b(but|so|because|instead|until|then|though|although|yet|after|once|when|rather than|turned out|since)\b", re.I)


def body_paragraphs(text):
    """Paragraphs of the letter itself, without greeting and sign-off."""
    return [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.split()) >= 10]


def story_findings(text):
    """What makes a letter forgettable even when every sentence is clean."""
    paras, found = body_paragraphs(text), []
    if not paras:
        return found

    def add(rule, sev, quote, fix):
        found.append({"rule": rule, "severity": sev, "text": quote[:80], "line": line_of(text, max(0, text.find(quote[:30]))), "fix": fix})
    first = paras[0]
    concrete = re.search(r"\d|\byou(r|'re)?\b", first, re.I) or re.search(r"(?<=[a-z,;] )[A-Z][a-z]{2,}", first)
    if not concrete:
        add("vague-opening", "medium", first, "The first paragraph could open any letter. Put in something only this job or this person has: their problem, a place, a number, a moment.")
    if not re.search(r"\byou(r|rs|'re|'ve)?\b", text, re.I):
        add("reader-missing", "medium", first, "The letter never speaks to the reader. Tie the proof to a problem in their posting.")
    if not any(TURN.search(p) and re.search(r"\bI\b", p) for p in paras):
        add("no-turn", "medium", paras[min(1, len(paras) - 1)], "Nothing changes in this letter: it lists. Tell one story with a problem, what the person noticed or decided, and what happened.")
    for p in paras:
        starts = re.findall(r"(?:^|[.!?]\s+)I(?:'ve| have| also)? \w+(?:ed|t|n|d|e)\b", p)
        if len(starts) >= 4 and len(starts) >= 0.8 * len(sentences(p)):
            add("resume-in-prose", "medium", p, "Four or more 'I did' sentences in a row read like a resume. Keep the one that matters and tell how it went.")
    return found


def reused_opening(text, path):
    """The same opening sent to another company is the quickest way to look generic."""
    f = Path(path)
    paras = body_paragraphs(text)
    if not paras or not f.exists() or f.parent.name != "letters":
        return []

    def runs(s, n=9):
        w = re.findall(r"[a-z0-9']+", s.lower())
        return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
    mine = runs(paras[0])
    for other in sorted(f.parent.glob("*.md")):
        if other == f or re.search(r"-(followup|message|thanks)", other.name) or other.stem.split("-")[:2] == f.stem.split("-")[:2]:
            continue
        theirs = body_paragraphs(other.read_text(encoding="utf-8"))
        hit = mine & runs(theirs[0]) if theirs else None
        if hit:
            return [{"rule": "reused-opening", "severity": "medium", "text": sorted(hit)[0], "line": 1,
                     "fix": f"{other.name} opens with the same words. The proof may repeat; the opening must belong to this job."}]
    return []


def check(text, kind="letter", style=None, path=""):
    allowed, dashes_ok = allowances(style)
    findings = []

    def add(rule, sev, match, pos, fix):
        if match.strip().lower() in allowed or any(match.strip().lower() in a for a in allowed if len(a) > 6):
            return
        findings.append({"rule": rule, "severity": sev, "text": match.strip()[:80], "line": line_of(text, pos), "fix": fix})

    for rule, sev, pat, fix in RULES:
        for m in re.finditer(pat, text, re.I | re.M):
            add(rule, sev, m.group(0), m.start(), fix)
    if not dashes_ok:
        for m in DASH.finditer(text):
            add("em-dash", "medium", text[max(0, m.start() - 20):m.end() + 20], m.start(),
                "Use a comma, full stop, colon or parentheses (unless style.md allows dashes).")
    triplets = list(TRIPLET.finditer(text))
    if len(triplets) >= 2:
        for m in triplets[1:]:
            add("rule-of-three", "low", m.group(0), m.start(), "Break up stacked triplets; keep the one that matters.")
    if text.count("!") > (0 if kind in ("letter", "story") else 1):
        add("exclamation", "medium", "!", text.index("!"), "Remove exclamation marks.")
    for m in EMOJI.finditer(text):
        add("emoji", "high", m.group(0), m.start(), "Remove emoji.")
    if kind in ("letter", "story", "answer", "message"):
        for m in MARKDOWN.finditer(text):
            add("markdown", "medium", m.group(0), m.start(), "Plain prose: no headings, bold or bullet lists here.")

    sents = sentences(text)
    lengths = [len(x.split()) for x in sents]
    words = len(text.split())
    stats = {"words": words, "sentences": len(sents),
             "avg_sentence": round(statistics.mean(lengths), 1) if lengths else 0,
             "sentence_variation": round(statistics.pstdev(lengths) / statistics.mean(lengths), 2) if len(lengths) > 1 else None}
    if len(lengths) >= 5 and stats["sentence_variation"] is not None and stats["sentence_variation"] < 0.3:
        findings.append({"rule": "flat-rhythm", "severity": "medium", "text": f"sentence lengths {lengths[:8]}", "line": 1,
                         "fix": "Vary rhythm: add a short sentence after a long one; split or join a few."})
    for x in sents:
        if len(x.split()) > 38:
            findings.append({"rule": "long-sentence", "severity": "low", "text": x[:80], "line": line_of(text, text.find(x[:20])),
                             "fix": "Split it; one idea per sentence."})
    starts = [x.split()[0].lower().strip('"(') for x in sents if x.split()]
    run = 1
    for a, b in zip(starts, starts[1:]):
        run = run + 1 if a == b else 1
        if run == 3:
            findings.append({"rule": "same-start", "severity": "low", "text": f"3 sentences in a row start with '{a}'", "line": 1,
                             "fix": "Start one of them differently (object first, a time phrase, the result)."})
    first_person = sum(1 for s_ in starts if s_ == "i")
    if kind == "letter" and sents and first_person / len(sents) > 0.6:
        findings.append({"rule": "i-heavy", "severity": "low", "text": f"{first_person}/{len(sents)} sentences start with 'I'", "line": 1,
                         "fix": "Lead some sentences with the work, the result or the company."})
    lo, hi = LIMITS.get(kind, (0, 10 ** 6))
    if words and not (lo <= words <= hi):
        findings.append({"rule": "length", "severity": "low", "text": f"{words} words", "line": 1,
                         "fix": f"Aim for {lo}-{hi} words for a {kind}, unless the form or style.md says otherwise."})

    if kind == "letter" and words >= 80:
        findings += story_findings(text) + (reused_opening(text, path) if path else [])

    cost = sum(SEVERITY_COST[f["severity"]] for f in findings)
    score = max(0, 100 - cost)
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (order[f["severity"]], f["line"]))
    counts = {k: sum(1 for f in findings if f["severity"] == k) for k in ("high", "medium", "low")}
    return {"score": score, "pass": counts["high"] == 0 and score >= 85, "counts": counts, "stats": stats,
            "findings": findings,
            "next": "Fix every high and medium finding in the person's voice, then run writecheck again (max 3 rounds)."}


def main():
    p = argparse.ArgumentParser(description="Flag AI-sounding patterns in application writing")
    p.add_argument("target", help="file path, or the text itself")
    p.add_argument("--kind", choices=list(LIMITS), default="letter")
    p.add_argument("--style", help="style.md path (default: the tracker's profile/style.md)")
    a = p.parse_args()
    from checks import read_target
    text = read_target(a.target)
    style = a.style
    if not style:
        try:
            import tracker as T
            style = T.paths(T.resolve_home())["style"]
        except Exception:
            style = None
    res = check(text, a.kind, style, a.target if len(a.target) < 260 else "")
    sys.stdout.buffer.write((json.dumps(res, ensure_ascii=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
