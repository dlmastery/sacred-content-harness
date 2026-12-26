"""Opens pages itself. A link or a text that only a model reported never counts as a source."""
import datetime, html, json, re, urllib.error, urllib.parse, urllib.request, urllib.robotparser
from . import text as T
from .gates import exact_kind
from .store import sha

AGENT = "Mozilla/5.0 (compatible; sacred-content-harness/1.0)"


class Guard(urllib.request.HTTPRedirectHandler):
    """A redirect may not lead to a blocked site."""
    def __init__(self, never):
        self.never = never

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if T.within(T.domain(newurl), self.never):
            raise SystemExit(f"the address leads to {T.domain(newurl)}, which is on the never-use list")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, never=()):
    if not T.domain(url):
        raise ValueError("only http and https addresses are opened")
    q = urllib.parse.urlsplit(url)
    robots = urllib.robotparser.RobotFileParser(f"{q.scheme}://{q.netloc}/robots.txt")
    try:
        with urllib.request.urlopen(urllib.request.Request(robots.url, headers={"User-Agent": AGENT}), timeout=20) as r:
            robots.parse(r.read(500_000).decode("utf-8", "replace").splitlines())
        if not robots.can_fetch("sacred-content-harness", url):
            raise SystemExit(f"{q.netloc} asks programs not to read this address (robots.txt). Use another source, or write and ask.")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise SystemExit(f"{q.netloc} does not let programs read its rules (robots.txt), so nothing is read there")
    with urllib.request.build_opener(Guard(never)).open(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
        raw = r.read(20_000_000)
        kind = r.headers.get_content_charset() or "utf-8"
    return raw.decode(kind, "replace")


def page_text(raw):
    raw = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", raw)
    return html.unescape(re.sub(r"(?s)<[^>]+>", " ", raw))


def pick(data, path):
    """'verses.*.text' walks into a JSON answer; * means every entry."""
    now = [data]
    for k in path.split("."):
        nxt = []
        for d in now:
            if k == "*":
                nxt += list(d.values()) if isinstance(d, dict) else list(d)
            else:
                nxt.append(d[int(k)] if isinstance(d, list) else d[k])
        now = nxt
    return [str(x).strip() for x in now]


def find(units, page, mode):
    """The passage of the page that best matches each part, so differences between editions are kept and shown."""
    if mode == "exact":
        q, at, out = T.exact(page), 0, []      # each part must come after the one before it, so nothing is repeated or moved
        for u in units:
            k = q.find(T.exact(u), at)
            out.append(u if k >= 0 else "")
            at = k + len(T.exact(u)) if k >= 0 else at
        return out
    import difflib
    big, out, at = T.loose(page), [], 0
    for u in units:
        a = T.loose(u)
        k = big.find(a, at)      # only after the part before it, so one passage never proves two parts
        if k >= 0:
            out.append(big[k:k + len(a)])
            at = k + len(a)
            continue
        votes = {}
        for j in range(0, max(1, len(a) - 7), 3):
            g = a[j:j + 8]
            z = big.find(g, at)
            while z >= 0 and len(g) > 3:
                votes[(z - j) // 12] = votes.get((z - j) // 12, 0) + 1
                z = big.find(g, z + 1)
        if not votes:
            out.append("")
            continue
        s0 = max(votes, key=votes.get) * 12
        lo = max(at, s0 - 15)
        w = big[lo:s0 + len(a) + 40]
        bl = [b for b in difflib.SequenceMatcher(None, a, w, autojunk=False).get_matching_blocks() if b.size > 2]
        out.append(w[max(0, bl[0].b - bl[0].a):bl[-1].b + bl[-1].size + max(0, len(a) - bl[-1].a - bl[-1].size)] if bl else "")
        at = lo + bl[-1].b + bl[-1].size if bl else at
    return out


def add(p, item, url, json_path=None, edition=None, licence=None, base=False, units_file=None):
    s = p.profile["sources"]
    if T.within(T.domain(url), s["never_use"]):
        raise SystemExit(f"{T.domain(url)} is on this tradition's never-use list")
    raw = fetch(url, s["never_use"])
    t = p.get(item, "text.json", {}) or {}
    if json_path:
        units = pick(json.loads(raw), json_path)
    elif base:
        if not units_file:
            raise SystemExit("For a web page give --units FILE, one part to a line, copied from the page. The program checks every line against the page.")
        units = [q.strip() for q in open(units_file, encoding="utf-8") if q.strip()]
        lost = [n + 1 for n, (u, g) in enumerate(zip(units, find(units, page_text(raw), "exact"))) if not g]
        if lost:
            raise SystemExit(f"These lines are not on the page letter for letter, in this order: {lost}. Copy them again; never retype.")
    else:
        units = find([u["text"] for u in t.get("units", [])], page_text(raw), "exact" if exact_kind(p, p.get(item, "item.json", {})) else s["compare"])
    rec = dict(url=url, opened=datetime.date.today().isoformat(), page_sha=sha(raw), edition=edition, licence=licence, units=units)
    if base:
        t = dict(units=[dict(n=n + 1, text=u) for n, u in enumerate(units)], sha256=sha("\n".join(units)), sources=[rec])
    else:
        if not t.get("units"):
            raise SystemExit("Add the main source first, with --base")
        t["sources"] = [q for q in t.get("sources", []) if q["url"] != url] + [rec]
    p.put(item, "text.json", t)
    return rec


def translation(p, item, lang, url, json_path, name, licence):
    """Takes a published translation, part by part, from the page itself. No model touches it."""
    if not (name and licence):
        raise SystemExit("name the translation and its licence")
    t, units = p.get(item, "text.json"), pick(json.loads(fetch(url, p.profile["sources"]["never_use"])), json_path)
    if len(units) != len(t["units"]):
        raise SystemExit(f"the translation has {len(units)} parts, the text {len(t['units'])}; nothing was taken")
    m = p.get(item, "meaning.json") or dict(units=[dict(n=u["n"], text_sha=sha(u["text"]), meaning={}) for u in t["units"]], editions={})
    for u, w in zip(m["units"], units):
        u["meaning"][lang] = html.unescape(re.sub(r"<sup.*?</sup>|<[^>]+>", "", w)).strip()
    m.setdefault("editions", {})[lang] = dict(name=name, url=url, licence=licence, opened=datetime.date.today().isoformat(), sha256=sha("\n".join(u["meaning"][lang] for u in m["units"])))
    m.pop("writer", None)
    p.put(item, "meaning.json", m)
