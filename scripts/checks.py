#!/usr/bin/env python3
"""job-autopilot checks: fact check and personal-data check for anything that leaves the machine.

    python checks.py facts   <file or text> [--job JOB-0001] [--said]   (--said: only lines starting with "> ")
    python checks.py privacy <file or text> [--kind letter|answer|field] [--label "Form question"]
    python checks.py audit                  # where personal data sits in the data folder, and risks

Facts: every number, name, skill, credential and years-of-experience claim in a draft must be backed
by the person's own data (tracker sheets + profile/*.md). The job posting and the saved company notes
back facts about the company only.
Privacy: flags identity numbers, bank and card data, secrets, protected characteristics and other
people's contact details before they are put into a letter, an answer or a form field.
Both print JSON and never send anything anywhere.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tracker as T  # noqa: E402

TEXT_SHEETS = ("Profile", "Experience", "Education", "Works", "Stories", "Answer Bank", "Writing", "Documents")
HAND_FILES = ("profile/understanding.md", "profile/context.md")
NUM = re.compile(r"(?<![\w.])([$€£₹]?\d[\d,]*(?:\.\d+)?\s?(?:%|x|k|m|bn|\+)?)(?![\w])", re.I)
CAP_SEQ = re.compile(r"\b([A-Z][a-zA-Z0-9&'-]*[a-zA-Z0-9](?:\s+(?:of|for|de|la)?\s*[A-Z][a-zA-Z0-9&'-]*[a-zA-Z0-9]){0,4})")
SKILL_CUE = re.compile(r"\b(?:experience (?:with|in)|proficient (?:in|with)|skilled in|expert(?:ise)? in|fluent in|"
                       r"certified (?:in|as)|built (?:it )?(?:with|in)|using|worked with|hands-on with)\s+([^.;:\n]{2,90})", re.I)
YEARS = re.compile(r"\b(\d{1,2})\+?\s*(?:years?|yrs?)(?:'|’)?\s+(?:of\s+)?(?:experience|exp\b|in\b|working|designing|building|leading)", re.I)
CRED = re.compile(r"\b(PhD|Ph\.D\.|doctorate|master'?s|MBA|M\.?Sc|M\.?A\.|bachelor'?s|B\.?Sc|B\.?A\.|B\.?Tech|B\.?E\.|"
                  r"diploma|certificat(?:e|ion)|certified|licen[cs]ed|chartered|CPA|PMP|CFA|ACCA)\b", re.I)
ABSOLUTE = re.compile(r"\b(the first|the only|single-handedly|entire company|best in|#1|number one|world'?s|"
                      r"always|never failed|100%)\b", re.I)
COMMON_CAPS = set("""I I'm I've I'd My We Our The A An In On At For To Of And But Or So If As When While After Before
This That These Those It Its Dear Hello Hi Thanks Thank Best Regards Sincerely Kind Yours Warm Cheers
Monday Tuesday Wednesday Thursday Friday Saturday Sunday January February March April May June July August
September October November December Mr Ms Mrs Dr Team Hiring Manager Recruiter Hiring-Manager PS P.S.
Remote Hybrid Senior Junior Lead Staff Principal Head Director Manager Engineer Designer Product Data
English""".split())

# A sentence about the applicant, and the ways a sentence can mention something without claiming it.
MINE = re.compile(r"\b(I|I'm|I've|I'd|my|we|our|me)\b")
NOT_A_CLAIM = re.compile(r"\b(haven'?t|have not|hadn'?t|don'?t|do not|never|not yet|no experience|new to|learning|learn|would|could|can|want to|"
                         r"I'd|I'll|will|hope to|like to|instead of|rather than|asks? for|asking for|posting|advert|ad says)\b", re.I)
LEADING = re.compile(r"\bI(?:'ve| have| also)? (led|managed|headed|directed|founded|owned|oversaw|supervised|mentored|launched)\b", re.I)
LEAD_STEMS = {"led": "led|lead", "managed": "manag", "headed": "head", "directed": "direct", "founded": "found", "owned": "own", "oversaw": "overs",
              "supervised": "supervis", "mentored": "mentor", "launched": "launch"}
FAMILIAR = re.compile(r"\b(I(?:'ve| have)? (?:long |always |recently |often )?(?:admired|followed|loved|been following|been a (?:fan|customer|user)|use|used|shop|shopped|eat|eaten)"
                      r"(?: at| of| with)? (?:your|you)\b[^.\n]{0,40}|as (?:a|an) (?:long-?time |loyal |regular )?(?:customer|user|fan|reader) of (?:your|yours)\b[^.\n]{0,30})", re.I)


# "I read your post": Claude read it. True only once the person has read it too.
READ_IT = re.compile(r"\bI(?:'ve| have)? (?:just |recently |once )?(?:read|watched|came across|listened to|heard|saw|enjoyed|loved)\b[^.\n]{0,50}?(?<!job )\b"
                     r"(?:posts?|articles?|talks?|interviews?|blogs?|podcasts?|videos?|essays?|newsletters?|handbook|case stud(?:y|ies)|write-?ups?)\b[^.\n]{0,40}", re.I)


def plain_words(s):
    return re.findall(r"[a-z0-9']+", s.replace("\u2019", "'").lower())


def pasted(text, theirs, mine, n=8):
    """Runs of n or more words copied from the posting or the company's pages, outside quotation marks."""
    def grams(w):
        return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}
    source, own_words = grams(plain_words(theirs)), grams(plain_words(mine))
    found, last = [], -n
    toks = list(re.finditer(r"[A-Za-z0-9'\u2019]+", re.sub(r'["\u201c][^"\u201d\n]{3,300}["\u201d]', lambda m: "." * len(m.group(0)), text)))
    words = [plain_words(t.group(0)) for t in toks]
    for i in range(len(toks) - n + 1):
        g = tuple(w[0] if w else "" for w in words[i:i + n])
        if g in source and g not in own_words and i >= last + n:
            found.append((toks[i].start(), toks[i + n - 1].end()))
            last = i
    return found


def sentence_at(text, pos):
    start = max(text.rfind(x, 0, pos) for x in (". ", "! ", "? ", "\n")) + 1
    ends = [e for e in (text.find(x, pos) for x in (". ", "! ", "? ", "\n")) if e >= 0]
    return text[start:min(ends) + 1 if ends else len(text)].strip()


def read_target(t):
    p = Path(t)
    if len(t) < 260 and p.exists():
        raw = p.read_bytes()
        for enc in ("utf-8", "cp1252", "latin-1"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
    return t


def corpus(home, wb):
    parts = []
    for name in TEXT_SHEETS:
        if name in wb.sheetnames:
            for d in T.rows(wb[name]):
                parts.extend(str(v) for v in d.values())
    for rel in HAND_FILES:
        f = Path(home) / rel
        if f.exists():
            parts.append(f.read_text(encoding="utf-8"))
    style = Path(T.paths(home)["style"])
    return "\n".join(parts), (style.read_text(encoding="utf-8") if style.exists() else "")


def job_context(wb, job_id, home):
    if not job_id:
        return ""
    for d in T.rows(wb["Jobs"]):
        if d.get("ID") == job_id:
            text = " ".join(str(v) for v in d.values()) + " " + T.read_company(home, d.get("Company", ""))
            saved = T.read_posting(home, d)
            if saved:
                return text + " " + saved
            cand = Path(home) / "cache" / "candidates-latest.json"
            if cand.exists():
                try:
                    for c in json.loads(cand.read_text(encoding="utf-8")).get("candidates", []):
                        if c.get("link") == d.get("Link"):
                            text += " " + c.get("description_untrusted", "")
                except Exception:
                    pass
            return text
    return ""


def num_core(s):
    return re.sub(r"[^\d.]", "", s.replace(",", "")).strip(".")


def years_known(wb):
    prof = T.kv_dict(wb["Profile"]) if hasattr(T, "kv_dict") else {}
    stated = re.findall(r"\d+", str(prof.get("Years of experience", "")))
    best = max(map(int, stated)) if stated else 0
    yrs = []
    for d in T.rows(wb["Experience"]):
        s = re.findall(r"(19|20)\d{2}", str(d.get("Start", "")))
        if s:
            start = int(re.search(r"(?:19|20)\d{2}", str(d["Start"])).group(0))
            e = re.search(r"(?:19|20)\d{2}", str(d.get("End", "")))
            end = int(e.group(0)) if e else int(T.now("%Y"))
            yrs.append((start, end))
    span = (max(e for _, e in yrs) - min(s for s, _ in yrs)) if yrs else 0
    return max(best, span)


def facts(home, text, job_id=None):
    wb, _ = T.load(home)
    known_text, style = corpus(home, wb)
    job = job_context(wb, job_id, home)
    # What is true of the person comes only from their own data. The posting may back facts about the company,
    # never "I have used X": a skill, degree or number that only the posting mentions is borrowed, not proven.
    mine, lower_known = known_text.lower(), (known_text + " " + job).lower()
    my_nums = {num_core(m.group(1)) for m in NUM.finditer(known_text)}
    known_nums = my_nums | {num_core(m.group(1)) for m in NUM.finditer(job)}
    BORROWED = "Only the posting says this, not the person's data. Remove it, or ask the person and add it to their data first."

    def borrowed(pos):
        s = sentence_at(text, pos)
        return bool(MINE.search(s)) and not NOT_A_CLAIM.search(s) and not re.search(r"\byours?\b(?:\W+\w+){0,4}\W*$", text[max(0, pos - 45):pos], re.I)
    claims, flagged = [], []

    def add(kind, claim, ok, sev, ctx, fix, span=None):
        if span and not ok:
            if any(span[0] < e and s_ < span[1] for s_, e in flagged):
                return
            flagged.append(span)
        claims.append({"kind": kind, "claim": claim.strip()[:90], "supported": ok, "severity": None if ok else sev,
                       "context": ctx.replace("\n", " ")[:140], "fix": None if ok else fix})

    def ctx_of(m):
        return text[max(0, m.start() - 50):m.end() + 50]

    ky = years_known(wb)
    for m in YEARS.finditer(text):
        n = int(m.group(1))
        add("years", m.group(0), bool(ky and n <= ky), "high", ctx_of(m),
            f"The tracker supports about {ky} years. Use that, or update Profile 'Years of experience'.", m.span())
    for m in NUM.finditer(text):
        core = num_core(m.group(1))
        if not core or len(core.replace(".", "")) >= 7:  # long digit runs are phones/IDs: the privacy check owns them
            continue
        if len(core) == 4 and core.startswith(("19", "20")) and core in known_nums:
            continue
        if core in known_nums and core not in my_nums and borrowed(m.start(1)):
            add("number", m.group(1), False, "high", ctx_of(m), BORROWED, m.span(1))
            continue
        add("number", m.group(1), core in known_nums, "high", ctx_of(m),
            "Use the exact figure from the tracker, or add the fact to Experience/Works/Stories first.", m.span(1))
    for m in CRED.finditer(text):
        term = m.group(1)
        ok = re.sub(r"'s$|\.", "", term.lower()) in (mine if MINE.search(sentence_at(text, m.start())) else lower_known).replace(".", "")
        ok = ok or bool(NOT_A_CLAIM.search(sentence_at(text, m.start())))
        if term.lower() in ("certified", "certification", "certificate") and not ok:
            nxt = re.match(r"[\s\w]{0,30}", text[m.end():]).group(0)
            ok = any(w.lower() in lower_known for w in re.findall(r"[A-Z][A-Za-z]+", nxt))
        add("credential", term, ok, "high", ctx_of(m),
            "Only name degrees and certificates listed in Education or Documents.", m.span())
    for m in SKILL_CUE.finditer(text):
        for item in re.split(r",|\band\b|\bor\b|/", m.group(1)):
            item = item.strip(" .()'\"").strip()
            words = item.split()
            if not item or len(words) > 4 or item.lower() in ("the", "a", "my", "our", "it"):
                continue
            key = words[-1].lower() if len(words) > 1 and words[0].lower() in ("a", "an", "the", "my") else item.lower()
            pos = text.find(item, m.start(1))
            if key not in mine and key in lower_known:
                if borrowed(max(pos, 0)):
                    add("skill", item, False, "high", ctx_of(m), BORROWED, (pos, pos + len(item)) if pos >= 0 else None)
                continue
            add("skill", item, key in mine, "medium", ctx_of(m),
                "Only claim skills and tools listed in Profile (Top skills, Tools), Experience or Works.",
                (pos, pos + len(item)) if pos >= 0 else None)
    for m in LEADING.finditer(text):
        verb = m.group(1).lower()
        add("strength", m.group(0), bool(re.search(rf"\b({LEAD_STEMS[verb]})", mine)), "medium", ctx_of(m),
            "Nothing in the person's data says they did this at that level. Use the word their data uses (helped, designed, ran).", m.span())
    row = next((d for d in T.rows(wb["Jobs"]) if d.get("ID") == job_id), {})
    employer = set(re.findall(r"\w+", f"{row.get('Company', '')} {row.get('Role', '')}".lower()))
    for m in FAMILIAR.finditer(text):
        add("personal", m.group(0), bool(row.get("Company")) and str(row["Company"]).lower() in mine, "high", ctx_of(m),
            "Using or following the company is a fact about the person. Keep it only if they said so; add it to context.md first.", m.span())
    for m in READ_IT.finditer(text):
        told = any(re.search(r"\b(?:read|watched|listened)\b", ln) and str(row.get("Company") or "\0").lower() in ln for ln in mine.split("\n"))
        add("personal", m.group(0), told, "medium", ctx_of(m),
            "Say what it says, not that the person read it (\"Your post on X says...\"). Keep \"I read\" only once the person has read it: give them the link, then note it in context.md.", m.span())
    notes = T.read_company(home, row.get("Company", ""))
    posting = T.read_posting(home, row) if row else ""
    for person, what in re.findall(r"^- \*\*(.+?)\*\*(.*)$", notes, re.M):
        m = re.search(rf"\b{re.escape(person)}\b", text, re.I)
        if m and person.lower() not in (posting + " " + known_text).lower():
            add("person", person, False, "medium", ctx_of(m),
                "This person was looked up, the posting does not name them. Keep the name only next to something they published; otherwise talk about the team.", m.span())
    for a, b in pasted(text, posting + "\n" + notes, known_text):
        add("pasted", text[a:b], False, "medium", text[max(0, a - 30):b + 30], "These are the company's own words. Say it in the person's words, or put a short phrase in quotation marks.", (a, b))
    seen = set()
    for m in CAP_SEQ.finditer(text):
        # "At Google" and "Your Brand Designer" start with an ordinary word: look at the name behind it.
        name, at = m.group(1), m.start(1)
        while name.split() and name.split()[0] in COMMON_CAPS | {"Your", "You"}:
            cut = re.match(r"\S+\s*", name).end()
            name, at = name[cut:], at + cut
        name = name.strip(" .'")
        if not name:
            continue
        span = (at, at + len(name))
        at_start = at == m.start(1) and ( m.start() == 0 or text[max(0, m.start() - 2):m.start()].strip() in (".", "!", "?", "", ":"))
        if name in seen or (at_start and len(name.split()) == 1) or len(name) < 3:
            continue
        seen.add(name)
        if name.lower() in lower_known and name.lower() not in mine and not set(re.findall(r"\w+", name.lower())) & employer and \
                re.search(r"\b(in|with|using|via|on|know|used|learned)\s+(?:\w+(?:,| and)\s+)*$", text[max(0, at - 40):at], re.I) and borrowed(at):
            add("tool", name, False, "high", ctx_of(m), BORROWED, span)
            continue
        if name.lower() in lower_known or name.lower() in style.lower():
            continue
        add("name", name, False, "medium", ctx_of(m),
            "A company, product, school or person not in the tracker or the posting. Check it, or remove it.", span)
    for m in ABSOLUTE.finditer(text):
        add("absolute", m.group(0), False, "low", ctx_of(m), "Absolute claims invite doubt. Keep only if the tracker proves it.")
    bad = [c for c in claims if not c["supported"]]
    order = {"high": 0, "medium": 1, "low": 2}
    bad.sort(key=lambda c: order[c["severity"]])
    T.out({"ok": not any(c["severity"] == "high" for c in bad), "checked": len(claims), "unsupported": bad,
           "next": "Fix every high item before the person sees the draft; ask the person about medium items you cannot settle."})


# ---------------------------------------------------------------- privacy

def luhn(digits):
    d = [int(x) for x in digits][::-1]
    total = sum(d[0::2]) + sum(sum(divmod(2 * x, 10)) for x in d[1::2])
    return total % 10 == 0


PRIVACY = [
    # (rule, severity, regex, why)
    ("us-ssn", "high", r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b", "US Social Security number"),
    ("uk-nino", "high", r"\b[A-CEGHJ-PR-TW-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b", "UK National Insurance number"),
    ("in-aadhaar", "high", r"\b[2-9]\d{3}\s\d{4}\s\d{4}\b", "Aadhaar number"),
    ("in-pan", "high", r"\b[A-Z]{5}\d{4}[A-Z]\b", "PAN number"),
    ("passport", "high", r"\bpassport\s*(?:no\.?|number|#)?\s*(?:is\s*)?[:#]?\s*(?=[A-Z0-9]*\d)[A-Z0-9]{6,9}\b", "Passport number"),
    ("national-id", "high", r"\b(?:citizenship|national id|nid|id card|driver'?s licen[cs]e)\s*(?:no\.?|number|#)?\s*(?:is\s*)?[:#]?\s*(?=[A-Z0-9-]*\d)[A-Z0-9-]{5,}\b", "Government ID number"),
    ("iban", "high", r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}\b", "Bank account (IBAN)"),
    ("bank", "high", r"\b(?:account|acct|routing|sort code|swift|ifsc)\s*(?:no\.?|number|#)?\s*(?:is\s*)?[:#]?\s*(?=[A-Z0-9-]*\d)[A-Z0-9-]{6,}\b", "Bank details"),
    ("secret", "high", r"\b(?:password|passcode|pin|otp)\s*[:=]\s*\S+|\b(?:sk|pk|ghp|xox[bp])[-_][A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}", "A password, code or key"),
    ("dob", "medium", r"\b(?:date of birth|d\.?o\.?b\.?|born on|born in \d{4}|birthday)\b", "Date of birth"),
    ("age", "medium", r"\bI(?:'m| am) \d{2}\b(?! (?:years? of|yrs))|\b\d{2} years old\b|\baged \d{2}\b", "Age"),
    ("marital", "medium", r"\b(?:married|single|divorced|widowed|my (?:husband|wife|spouse|partner)|marital status)\b", "Marital status or family"),
    ("children", "medium", r"\b(?:my (?:kids|children|son|daughter|baby)|pregnan\w*|maternity|paternity)\b", "Children or pregnancy"),
    ("religion", "medium", r"\b(?:christian|muslim|hindu|buddhist|jewish|sikh|atheist|religio\w+|church|mosque|temple)\b", "Religion"),
    ("health", "medium", r"\b(?:diagnos\w+|illness|disorder|surgery|therapy|medication|disabilit\w+|chronic|mental health|cancer|adhd|autis\w+)\b", "Health or disability"),
    ("ethnicity", "medium", r"\b(?:race|ethnicity|caste|nationality)\b", "Ethnicity, caste or nationality"),
    ("politics", "medium", r"\b(?:political party|voted for|union member\w*)\b", "Political views or union membership"),
    ("orientation", "medium", r"\b(?:sexual orientation|gay|lesbian|bisexual|transgender|queer)\b", "Sexual orientation or gender identity"),
    ("criminal", "medium", r"\b(?:criminal record|convicted|conviction|arrested|jail|prison)\b", "Criminal record"),
    ("salary-history", "low", r"\b(?:current|previous|last) (?:salary|ctc|pay|compensation)\b", "Salary history (some places bar employers from asking)"),
    ("address", "low", r"\b\d{1,5}\s+(?:[A-Z][a-z]+\s){1,3}(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Marg|Tole|Boulevard|Blvd|Drive|Dr)\b", "Street address"),
]
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
PHONE = re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{7,16}\d)(?!\d)")
CARD = re.compile(r"(?<![\d+])(?:\d{4}[ -]){3}\d{1,7}(?!\d)|(?<![\d+])\d{13,19}(?!\d)")
DATE = re.compile(r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}$|^\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}$")
ASKED = {  # a form label that asks for the item makes it expected there
    "dob": r"birth|dob|age", "age": r"age|birth", "address": r"address|street|where do you live",
    "ethnicity": r"ethnic|race|nationality|citizen", "health": r"disab|health|accommodat",
    "orientation": r"orientation|gender|lgbt", "criminal": r"criminal|convict|background",
    "salary-history": r"salary|compensation|ctc", "marital": r"marital",
    "passport": r"passport", "national-id": r"id|licen", "in-pan": r"pan", "in-aadhaar": r"aadhaar",
}
NEVER_IN_FORMS = {"secret", "bank", "iban", "us-ssn", "uk-nino", "card"}


def privacy(home, text, kind="letter", label=""):
    own = {}
    try:
        wb, _ = T.load(home)
        own = {k: str(v) for k, v in T.kv_dict(wb["Profile"]).items() if v}
        voluntary = {k: own.get(k, "") for k in ("Gender", "Ethnicity", "Veteran status", "Disability status")}
    except SystemExit:
        voluntary = {}
    own_email = own.get("Email", "").lower()
    own_digits = re.sub(r"\D", "", own.get("Phone", ""))
    found, spans = [], []

    def add(rule, sev, match, why, fix, span=None):
        if span:
            if any(span[0] < e and s_ < span[1] for s_, e in spans):
                return
            spans.append(span)
        found.append({"rule": rule, "severity": sev, "text": match.strip()[:60], "why": why, "fix": fix})

    for m in CARD.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if 13 <= len(digits) <= 19 and luhn(digits):
            add("card", "high", m.group(0), "Payment card number",
                "Never put this in an application. A real employer does not need card details.", m.span())
    for rule, sev, pat, why in PRIVACY:
        for m in re.finditer(pat, text, re.I if rule not in ("in-pan", "uk-nino", "iban") else 0):
            if kind == "field" and label and rule in ASKED and re.search(ASKED[rule], label, re.I):
                if rule in ("ethnicity", "health", "orientation") and not voluntary.get(
                        {"ethnicity": "Ethnicity", "health": "Disability status", "orientation": "Gender"}[rule]):
                    add(rule, "medium", m.group(0), why + " (voluntary question)",
                        "The person has not chosen an answer: use 'I don't wish to answer' or ask them.")
                continue
            if rule in NEVER_IN_FORMS or sev == "high":
                fix = "Never put this in an application. Remove it; if a form insists, stop and ask the person to enter it themselves."
            elif kind == "field":
                fix = "The form did not ask for this. Leave it out."
            else:
                fix = "Not needed in a letter or answer. Leave it out unless the person chose to share it."
            add(rule, sev, m.group(0), why, fix, m.span())
    for m in EMAIL.finditer(text):
        if m.group(0).lower() != own_email:
            add("other-email", "medium", m.group(0), "Someone else's email address",
                "Share a referee's details only with their consent and only where the form asks.")
    for m in PHONE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        if len(digits) < 8 or (own_digits and digits.endswith(own_digits[-8:])):
            continue
        if re.fullmatch(r"(19|20)\d{2}\s*[-–]\s*(19|20)\d{2}", m.group(0).strip()) or DATE.match(m.group(0).strip()):
            continue
        add("other-phone", "medium", m.group(0), "A phone number that is not the person's",
            "Check it. Referee numbers need their consent.", m.span())
    order = {"high": 0, "medium": 1, "low": 2}
    found.sort(key=lambda f: order[f["severity"]])
    T.out({"ok": not any(f["severity"] == "high" for f in found), "kind": kind, "findings": found,
           "next": ("Remove high items. For medium items, keep them only if the person chose to share them "
                    "for this application. Tell the person what you removed.")})


def audit(home):
    """Where personal data lives in the data folder, and anything risky about where the folder sits."""
    import datafolder
    home = Path(home)
    notes = []
    repo = datafolder.in_git_repo(home)
    if repo:
        gi = home / ".gitignore"
        notes.append({"level": "warn" if not gi.exists() else "info",
                      "check": f"The data folder is inside the git repo {repo}.",
                      "fix": "Keep the folder's .gitignore (it holds '*'). Never push this folder."})
    s = str(home).lower()
    if any(x in s for x in ("onedrive", "dropbox", "google drive", "icloud")):
        notes.append({"level": "info", "check": "The folder syncs to a cloud drive.",
                      "fix": "Fine if that account is yours and private. Do not share the folder link."})
    wb, _ = T.load(home)
    for name in wb.sheetnames:
        if name.startswith("_") or name == "Dashboard":
            continue
        blob = "\n".join(str(v) for d in T.rows(wb[name]) for v in d.values())
        for rule, sev, pat, why in PRIVACY:
            if sev == "high" and re.search(pat, blob, re.I if rule not in ("in-pan", "uk-nino", "iban") else 0):
                notes.append({"level": "warn", "check": f"{why} found in the {name} sheet.",
                              "fix": "The tracker should not hold this. Delete it from the sheet; the person types it into forms themselves."})
    for f in (home / "docs").glob("*") if (home / "docs").exists() else []:
        if re.search(r"passport|ssn|aadhaar|citizenship|national.?id|licen[cs]e|bank|statement|pan.?card", f.name, re.I):
            notes.append({"level": "warn", "check": f"docs/{f.name} looks like an identity or bank document.",
                          "fix": "Keep it out of the data folder unless an employer asked for it; never upload it unasked."})
    T.out({"ok": not any(n["level"] == "warn" for n in notes), "home": str(home), "checks": notes,
           "stores": {"tracker.xlsx": "all profile rows, jobs, answers", "profile/personal.md": "contact and eligibility (sensitive)",
                      "letters/": "drafts", "docs/": "files the person gave"}})


def main():
    p = argparse.ArgumentParser(description="Fact and personal-data checks for job-autopilot")
    p.add_argument("--home")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("facts"); s.add_argument("target"); s.add_argument("--job")
    s.add_argument("--said", action="store_true", help="interview prep page: check only the lines the person would say (\"> ...\")")
    s = sub.add_parser("privacy"); s.add_argument("target")
    s.add_argument("--kind", choices=["letter", "answer", "field"], default="letter"); s.add_argument("--label", default="")
    sub.add_parser("audit")
    a = p.parse_args()
    home = T.resolve_home(a.home)
    if a.cmd == "facts":
        text = read_target(a.target)
        if a.said:
            text = "\n".join(m.strip() for m in re.findall(r"^\s*> ?(.+)$", text, re.M))
            if not text:
                T.out({"ok": False, "error": "No lines start with '> '. Put the lines the person would say on their own line like that."}, 1)
        facts(home, text, a.job)
    elif a.cmd == "privacy":
        privacy(home, read_target(a.target), a.kind, a.label)
    else:
        audit(home)


if __name__ == "__main__":
    main()
