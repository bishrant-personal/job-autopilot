#!/usr/bin/env python3
"""Where else a company shows itself in public, for when its site says little or doesn't want to be read by a program.

Used through `company.py places <JOB-ID|name>`. Every place is asked under our own name. Pages follow robots.txt;
Wikipedia, GitHub, Apple podcasts, Hacker News, Bluesky and the job boards are asked through the public APIs they document. Each result says whose words it holds ("own" or "others") and whether it is surely this company.

Left out on purpose: YouTube feeds, Reddit, Trustpilot, Google News (their robots.txt says no), LinkedIn and
Instagram (the person's own browser only), employee review sites, and archive copies of pages that refused us.
"""
import html
import json
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import company as C  # noqa: E402
import jobsearch as S  # noqa: E402

Q = urllib.parse.quote
SUBDOMAINS = ("careers", "jobs", "life", "blog", "engineering", "design", "newsroom", "handbook", "about")
FEEDS = ("feed", "rss.xml", "blog/feed", "blog/rss.xml", "feed.xml")
# Titles that tell how people work there, before product news.
WORK = re.compile(r"\bhow (?:we|our|the team)\b|\bwhy we\b|culture|values|principles|remote|hiring|onboarding|our team|craft|behind the|lessons?|mistakes?|redesign|rebrand|"
                  r"(?:design|engineering|product)[- ](?:process|team|crits?|critiques?|principles|reviews?)|\bat work\b", re.I)
NOT_VOICE = re.compile(r"^(?:community|forum|help|support|status|developers?|docs|api|open|play|app|shop|store)\.", re.I)  # on their domain, but customers or manuals
STOCK = re.compile(r"\bstocks?\b|\bshares?\b|shareholder|valuation|price target|\banalysts?\b|better buy|\bearnings\b|\([A-Z]{2,5}\)|\bNASDAQ\b|\bNYSE\b", re.I)
PLACES = re.compile(r"^https?://(?:www\.)?(github|youtube|vimeo|medium|dribbble|behance|instagram|linkedin|bsky|threads|substack|tiktok)\.(?:com|app|net)/(?!(?:embed|intent|share|sharer|login|signup|watch|video|player|p)(?:[/?]|$)|\d)([\w@./%-]+)", re.I)


def get(url):
    """A public API, asked as its documentation says."""
    req = urllib.request.Request(url, headers={"User-Agent": S.UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def page(url, title, text, by, kind="page"):
    return {"url": url, "kind": kind, "title": title[:120], "read": datetime.now().strftime("%Y-%m-%d"), "text": text, "by": by}


def link(where, title, url, by="own", date="", sure=True, text=""):
    return {"where": where, "title": " ".join(html.unescape(title or "").split())[:140], "url": url, "by": by, **({"date": date[:10]} if date else {}),
            **({} if sure else {"check": "same company?"}), **({"about": " ".join(text.split())[:220]} if text else {})}


def allowed(url):
    if not S.robots_allows(url):
        raise PermissionError("robots.txt says no")
    return S.http_text(url)


def under(h, dom):
    """dropbox.com is not box.com."""
    return bool(dom) and (h == dom or h.endswith("." + dom))


def mentions(dom, text):
    return bool(dom) and re.search(rf"(?<![\w-]){re.escape(dom)}(?![\w-])", (text or "").lower()) is not None


def like_name(company, slug):
    """A profile called almost like the company: duolingo, duolingohq, design-doordash, lftechnology for LF Technology."""
    a, b = (re.sub(r"[\W_]", "", x.lower()) for x in (company, slug))
    a = re.sub(r"(?:inc|ltd|llc|gmbh|pvtltd)$", "", a)
    return a == b or (len(a) > 4 and a in b) or (len(b) > 4 and b in a)


def named(company, text):
    return bool(re.search(rf"(?<!\w){re.escape(company)}(?!\w)", text or ""))


def slug_title(url):
    return re.sub(r"[-_]+", " ", urllib.parse.unquote(urllib.parse.urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1])).strip().capitalize()


def map_links(site, most=14):
    """The site's own list of pages: values, about, team and careers pages first, then its newest posts on how it works."""
    dom = C.base_host(C.host(site))
    todo, seen, found = [], set(), {}
    try:
        robots = S.http_text(site.rstrip("/") + "/robots.txt")
        todo = [u.strip() for u in re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots)]
    except Exception:
        pass
    todo = (todo or [site.rstrip("/") + "/sitemap.xml"])[:4]
    while todo and len(seen) < 8:
        u = todo.pop(0)
        if u in seen or u.endswith(".gz") or not under(C.host(u), dom):
            continue
        seen.add(u)
        try:
            xml = allowed(u)
        except Exception:
            continue
        entries = [(html.unescape(m.group(1)).strip(), (re.search(r"<lastmod>\s*([^<\s]+)", m.group(2)) or [None, ""])[1])
                   for m in re.finditer(r"(?is)<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)(?:\]\]>)?\s*</loc>(.*?)(?=<loc>|\Z)", xml)]
        if "<sitemapindex" in xml[:2000].lower():
            children = [e[0] for e in entries]
            children.sort(key=lambda x: 0 if re.search(r"page|blog|post|about|career|news|en\b", x, re.I) else 1)
            todo += children[:6]
            continue
        for url, date in entries:
            found[url] = date
    rows = []
    for url, date in found.items():
        path = urllib.parse.urlsplit(url).path
        if path in ("", "/") or C.SKIP.search(path) or re.match(r"/(?!en\b)[a-z]{2}(?:-[a-z]{2,4})?/", path, re.I) or not under(C.host(url), dom):
            continue  # other languages repeat the same page
        parts = path.strip("/").split("/")
        parts = parts[1:] if re.fullmatch(r"en(?:-\w+)?", parts[0], re.I) and len(parts) > 1 else parts
        post = any(C.KINDS[k][0] == "blog" for k in [C.kind_of("/" + x) for x in parts[:-1]] if k is not None)
        if post:
            kind = "blog"
        elif len(parts) <= 2 and len(re.split(r"[-_]", parts[-1])) <= 4 and (k := C.kind_of("/" + parts[0])) is not None:
            kind = C.KINDS[k][0]
        else:
            continue  # "/clients/insurance-company" is not about this company
        rows.append((kind, len(parts) - 1, url, date if re.match(r"\d{4}-\d{2}-\d{2}", date or "") else ""))
    top = sorted((r for r in rows if r[0] != "blog"), key=lambda r: ([k[0] for k in C.KINDS].index(r[0]), r[1], len(r[2])))
    count, keep = Counter(), []
    for r in top:
        if count[r[0]] < 4:
            count[r[0]] += 1
            keep.append(r)
    posts = sorted((r for r in rows if r[0] == "blog" and r[1] >= 1), key=lambda r: (not WORK.search(slug_title(r[2])), r[3] and -int(re.sub(r"\D", "", r[3])[:8] or 0) or 0))
    return [{**link("site map", slug_title(u), u, date=d), "kind": k} for k, _, u, d in keep[:most - 5] + posts[:most - len(keep[:most - 5])]]


def site_map(ctx):
    return [], map_links(ctx["site"]) if ctx["site"] else []


def for_ai(ctx):
    """llms.txt: pages the company itself points AI readers to."""
    if not ctx["site"]:
        return [], []
    text = allowed(ctx["site"].rstrip("/") + "/llms.txt")
    if "<html" in text[:500].lower():
        return [], []
    got = [(t, u) for t, u in re.findall(r"\[([^\]]{3,120})\]\((https?://[^)\s]+)\)", text) if C.own(u)]
    got.sort(key=lambda x: (C.kind_of(urllib.parse.urlsplit(x[1]).path, x[0]) is None, not WORK.search(x[0])))
    return [], [link("llms.txt (made for AI)", t, u) for t, u in got[:6]]


def subdomains(ctx):
    dom = ctx["domain"]
    if not dom:
        return [], []

    def there(name):
        try:
            return bool(socket.getaddrinfo(f"{name}.{dom}", 443))
        except OSError:
            return False
    if there("zz-nothing-here-91"):  # every name answers: proves nothing
        return [], []
    with ThreadPoolExecutor(6) as ex:
        live = [n for n, ok in zip(SUBDOMAINS, ex.map(there, SUBDOMAINS)) if ok]
    return [], [link("subdomain", n, f"https://{n}.{dom}/") for n in live]


def other_sites(ctx):
    """Sites and profiles the home page links to: the company names them itself, so they are surely its own."""
    out, seen = [], set()
    for m in re.finditer(r'(?is)<a\b[^>]{0,600}?href=["\'](https?://[^"\'#\s]{4,300})', ctx["raw"]):
        u = html.unescape(m.group(1))
        h, p = C.host(u), PLACES.match(u)
        if under(h, ctx["domain"]):
            continue
        key = f"{p.group(1)}/{p.group(2).split('/')[0]}".lower() if p else h
        if key in seen:
            continue
        seen.add(key)
        if p:
            browser = p.group(1).lower() in ("linkedin", "instagram", "youtube", "tiktok", "threads")
            slug = p.group(2).strip("/")
            if p.group(1).lower() == "medium" and slug.count("/") and not like_name(ctx["company"], slug.split("/")[0]):
                continue  # a client's or partner's post
            out.append({**link(p.group(1).lower(), slug, u.split("?")[0], sure=like_name(ctx["company"], re.sub(r"^(?:company|user|c|channel)/", "", slug).split("/")[0])), **({"how": "person's browser only"} if browser else {})})
        elif C.own(u) and C.named_like(u, ctx["company"]) and not NOT_VOICE.match(h) and not re.search(r"zendesk|statuspage|freshdesk|intercom|shopify", h):
            out.append(link("another site of theirs", h, u.split("?")[0]))
    return [], out[:14]


def feed_items(xml):
    for m in re.finditer(r"(?is)<(item|entry)\b.*?</\1>", xml or ""):
        x = m.group(0)
        tag = lambda n: " ".join(S.plain(re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(rf"(?is)<{n}\b[^>]*>(.*?)</{n}>", x) or [None, ""])[1])).split())  # noqa: E731
        url = tag("link") or (re.search(r'(?i)<link\b[^>]*href=["\']([^"\']+)', x) or [None, ""])[1]
        author = tag("dc:creator") or (re.search(r"(?is)<author\b.*?<name>(.*?)</name>", x) or [None, ""])[1]
        if url.startswith("http"):
            yield {"title": tag("title"), "url": html.unescape(url), "date": when(tag("pubDate") or tag("published") or tag("updated")), "author": author.strip()[:60]}


def when(s):
    for fmt, n in (("%Y-%m-%d", 10), ("%a, %d %b %Y", 16), ("%d %b %Y", 11)):
        try:
            return datetime.strptime(s.strip()[:n].strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""


def feeds(ctx):
    """The blog's feed: newest posts with who wrote them. Authors are the people worth reading."""
    if not ctx["site"]:
        return [], []
    said = [urllib.parse.urljoin(ctx["site"], html.unescape(u)) for t in re.findall(r"(?i)<link\b[^>]*(?:rss|atom)\+xml[^>]*>", ctx["raw"]) for u in re.findall(r'(?i)href=["\']([^"\']+)', t)]
    for u in said[:2] + [ctx["site"].rstrip("/") + "/" + f for f in FEEDS]:
        try:
            items = list(feed_items(allowed(u)))
        except Exception:
            continue
        if items:
            items.sort(key=lambda i: not WORK.search(i["title"]))  # newest first stays the order inside each half
            mine = lambda u: under(C.host(u), ctx["domain"])  # noqa: E731  (some feeds point to what others wrote about them)
            return [], [{**link("feed", i["title"], i["url"], "own" if mine(i["url"]) else "others", i["date"]), **({"author": i["author"]} if i["author"] else {})} for i in items[:8]]
    return [], []


def team_blogs(ctx):
    """Design and engineering teams often write on Medium, under the company's name. Not every blog with the name is theirs."""
    name = re.sub(r"[^a-z0-9]+", "-", ctx["company"].lower()).strip("-")
    if len(name) < 3:
        return [], []
    newest, out = (datetime.now() - timedelta(days=3 * 365)).strftime("%Y-%m-%d"), []
    for slug in (f"{name}-design", f"design-{name}", f"{name}-engineering", f"{name}-techblog", f"{name}-tech", name):
        try:
            xml = allowed("https://medium.com/feed/" + slug)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                break
            continue
        title = " ".join(S.plain(re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(r"(?is)<title>(.*?)</title>", xml) or [None, ""])[1])).split()).removesuffix(" - Medium")
        if not named(ctx["company"].lower(), title.lower()):
            continue
        sure = mentions(ctx["domain"], xml)
        items = sorted((i for i in feed_items(xml) if i["date"] >= newest), key=lambda i: not WORK.search(i["title"]))
        out += [{**link("team blog: " + title[:50], i["title"], i["url"].split("?")[0], "own", i["date"], sure), **({"author": i["author"]} if i["author"] else {})} for i in items[:5]]
        if len(out) >= 8:
            break
    return [], out


def job_ads(ctx):
    """What all their job ads repeat is how they describe themselves; the list of roles shows what they are building."""
    b = ctx["board"]
    if not b.get("token") and ctx["site"]:  # the careers page usually leads to the board
        for u in [x["url"] for x in C.links(ctx["raw"], ctx["site"]) if x["kind"] == "careers"][:2] or [ctx["site"].rstrip("/") + "/careers"]:
            try:
                b = S.ats_in_html(u, allowed(u)) or {}
            except Exception:
                continue
            if b.get("token"):
                break
    if b.get("ats") not in S.ATS_FETCH or not b.get("token"):
        return [], []
    ads = S.ATS_FETCH[b["ats"]](b["token"], ctx["company"], None)
    texts = [a["description_untrusted"] for a in ads if a.get("description_untrusted")]
    lines = Counter(ln for t in texts for ln in {" ".join(x.split()) for x in t.split("\n")} if len(ln.split()) >= 6)
    need = max(3, len(texts) * 0.5)
    order = {ln: i for i, ln in enumerate(" ".join(x.split()) for x in "\n".join(texts[:5]).split("\n"))}
    shared = sorted((ln for ln, n in lines.items() if n >= need), key=lambda ln: order.get(ln, 10 ** 6))
    if not ads:
        return [], []
    roles = Counter(a["role"] for a in ads)
    body = "\n".join(["What their job ads repeat:"] * bool(shared) + shared[:60] + ["", f"Open roles now ({len(ads)}):"] + [f"{r}" for r in list(roles)[:60]])
    url = ads[0]["link"].split("?")[0].rsplit("/jobs/", 1)[0].rsplit("/j/", 1)[0] if "/jobs/" in ads[0]["link"] else ads[0]["link"]
    return [page(url, f"{ctx['company']}: all job ads", body, "own", "careers")], []


def wikipedia(ctx):
    """Only an article that links to the company's own domain."""
    if not ctx["domain"]:
        return [], []
    api = "https://en.wikipedia.org/w/api.php?action=query&format=json"
    d = get(f"{api}&generator=search&gsrlimit=4&gsrsearch={Q(ctx['company'] + ' company')}&prop=extlinks&ellimit=max&elquery={Q(ctx['domain'])}")
    key = C.norm(ctx["company"])
    hits = [(len(p.get("extlinks", [])) + 10 * (C.norm(re.sub(r"\(.*", "", p["title"])) == key), p["title"]) for p in d.get("query", {}).get("pages", {}).values() if p.get("extlinks")]
    hits = [h for h in hits if h[0] >= 3]
    if not hits:
        return [], []
    title = max(hits)[1]
    d = get(f"{api}&prop=extracts&explaintext=1&titles={Q(title)}")
    text = next(iter(d["query"]["pages"].values())).get("extract", "")
    return ([page("https://en.wikipedia.org/wiki/" + Q(title.replace(" ", "_")), title, text, "others", "wikipedia")] if len(text) > 200 else []), []


def github(ctx):
    """Their organisation page and its readme. Only when their site links to it, or it names their domain."""
    linked = next((m.group(2).split("/")[0] for m in (PLACES.match(html.unescape(u)) for u in re.findall(r'https?://(?:www\.)?github\.com/[^"\'<>\s]+', ctx["raw"])) if m and like_name(ctx["company"], m.group(2).split("/")[0])), "")
    name = linked or re.sub(r"[^a-z0-9-]", "", (ctx["domain"] or "").split(".")[0])
    if not name:
        return [], []
    org = get(f"https://api.github.com/orgs/{Q(name)}")
    if not linked and not mentions(ctx["domain"], f"{org.get('blog')} {str(org.get('email')).split('@')[-1]}"):
        return [], []
    parts = [org.get("name") or "", org.get("description") or ""]
    try:
        parts.append(S.plain(S.http_text(f"https://raw.githubusercontent.com/{Q(name)}/.github/HEAD/profile/README.md")))
    except Exception:
        pass
    repos = get(f"https://api.github.com/orgs/{Q(name)}/repos?sort=pushed&per_page=60")
    repos = sorted((r for r in repos if not r.get("fork")), key=lambda r: (not re.search(r"handbook|culture|values|guide|principles", r["name"], re.I), -r["stargazers_count"]))
    parts += ["", "Projects:"] + [f"{r['name']}: {r['description']}" for r in repos[:12] if r.get("description")]
    text = "\n".join(p for p in parts if p is not None)
    links = [link("github", r["name"], r["html_url"]) for r in repos if re.search(r"handbook|culture|values|principles", r["name"], re.I)][:3]
    return ([page(f"https://github.com/{name}", f"{name} on GitHub", text, "own", "github")] if len(text) > 120 else []), links


def best_posts(ctx):
    """Pages on their domain that many people shared on Hacker News: usually the ones that show how they think."""
    if not ctx["domain"]:
        return [], []
    d = get(f"https://hn.algolia.com/api/v1/search?query={Q(ctx['domain'])}&restrictSearchableAttributes=url&tags=story&hitsPerPage=30")
    hits = [h for h in d.get("hits", []) if h.get("url") and under(C.host(h["url"]), ctx["domain"]) and not NOT_VOICE.match(C.host(h["url"])) and (h.get("points") or 0) >= 5
            and int(h["created_at"][:4]) >= datetime.now().year - 6 and urllib.parse.urlsplit(h["url"]).path not in ("", "/")]
    hits.sort(key=lambda h: (not WORK.search(h["title"]), -(int(h["created_at"][:4]) >= datetime.now().year - 3), -h["points"]))
    return [], [link("shared on Hacker News", h["title"], h["url"], date=h["created_at"]) for h in hits[:6]]


def podcasts(ctx):
    """Talks with people who work there. A name search, so each one has to be checked."""
    d = get(f"https://itunes.apple.com/search?term={Q(ctx['company'])}&media=podcast&entity=podcastEpisode&limit=40")
    since, pages, links = (datetime.now() - timedelta(days=3 * 365)).strftime("%Y-%m-%d"), [], []
    for e in d.get("results", []):
        title, text = e.get("trackName", ""), S.plain(e.get("description", ""))
        sure = mentions(ctx["domain"], text)
        if not named(ctx["company"], title) or STOCK.search(title) or e.get("releaseDate", "") < since or not (sure or re.search(r"\b(?:founder|ceo|cto|head of|lead|director|designer|engineer|manager|vp|chief|pm)\b", f"{title} {text[:600]}", re.I)):
            continue
        url = e.get("trackViewUrl", "").split("&")[0]
        links.append(link("podcast: " + e.get("collectionName", "")[:60], title, url, "others", e.get("releaseDate", ""), bool(sure), text))
        pages.append(page(url, title, text, "others", "podcast"))
        if len(links) == 4:
            break
    return pages, links


def news(ctx):
    """Recent headlines. A name search: the name has to be in the headline."""
    u = f"https://www.bing.com/news/search?q={Q(chr(34) + ctx['company'] + chr(34))}&format=rss"
    since = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
    out = [link("news", i["title"], (urllib.parse.parse_qs(urllib.parse.urlsplit(i["url"]).query).get("url") or [i["url"]])[0], "others", i["date"], False)
           for i in feed_items(allowed(u)) if named(ctx["company"], i["title"]) and i["date"] >= since and not STOCK.search(i["title"])
           and sum(ord(ch) > 0x24F for ch in i["title"]) < len(i["title"]) / 3]  # readable for the letter writer
    return [], out[:5]


def bluesky(ctx):
    """Their posts, when the account's name is their own domain."""
    if not ctx["domain"]:
        return [], []
    d = get(f"https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed?actor={Q(ctx['domain'])}&limit=30&filter=posts_no_replies")
    posts = [p["post"]["record"].get("text", "") for p in d.get("feed", []) if p["post"]["author"]["handle"] == ctx["domain"]]
    text = "\n".join(p for p in posts if len(p.split()) > 5)
    return ([page(f"https://bsky.app/profile/{ctx['domain']}", "Bluesky posts", text, "own", "social")] if len(text) > 300 else []), []


ASK = {"site map": site_map, "llms.txt": for_ai, "subdomains": subdomains, "other sites": other_sites, "feed": feeds, "team blogs": team_blogs, "job ads": job_ads, "wikipedia": wikipedia,
       "github": github, "best posts": best_posts, "podcasts": podcasts, "news": news, "bluesky": bluesky}


def ask_all(ctx):
    """(pages, links, {place: what came back}). One place failing never stops the others."""
    def one(item):
        name, fn = item
        try:
            pages, links = fn(ctx)
            return name, pages, links, f"{len(pages)} read, {len(links)} links" if pages or links else "nothing"
        except PermissionError as e:
            return name, [], [], str(e)
        except urllib.error.HTTPError as e:
            return name, [], [], "nothing" if e.code in (400, 404) else f"no answer ({e.code})"
        except Exception as e:
            return name, [], [], f"no answer ({type(e).__name__})"
    pages, links, asked, seen = [], [], {}, set()
    with ThreadPoolExecutor(6) as ex:
        for name, p, ls, said in ex.map(one, ASK.items()):
            asked[name] = said
            pages += p
            for x in ls:
                key = re.sub(r"^https?://(?:www\.)?", "", x["url"]).rstrip("/").lower()
                if key not in seen:
                    seen.add(key)
                    links.append(x)
    return pages, links, asked
