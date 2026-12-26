"""Comparing sacred texts: strict where a tradition needs it exact, forgiving only about spacing and punctuation elsewhere."""
import difflib, re, unicodedata, urllib.parse

SCRIPTS = {"te": (0x0C00, 0x0C7F), "hi": (0x0900, 0x097F), "sa": (0x0900, 0x097F), "ta": (0x0B80, 0x0BFF), "kn": (0x0C80, 0x0CFF), "ml": (0x0D00, 0x0D7F), "bn": (0x0980, 0x09FF), "gu": (0x0A80, 0x0AFF), "pa": (0x0A00, 0x0A7F), "ar": (0x0600, 0x06FF), "ur": (0x0600, 0x06FF), "fa": (0x0600, 0x06FF), "he": (0x0590, 0x05FF), "el": (0x0370, 0x03FF), "ru": (0x0400, 0x04FF), "am": (0x1200, 0x137F), "th": (0x0E00, 0x0E7F), "si": (0x0D80, 0x0DFF), "bo": (0x0F00, 0x0FFF), "zh": (0x4E00, 0x9FFF), "ja": (0x3040, 0x9FFF), "ko": (0xAC00, 0xD7AF)}


def exact(t):
    """Same letters and same marks. What may differ: how Unicode stores them, line ends, the invisible
    byte-order mark, and the tatweel, a stroke that only stretches an Arabic word on the page.
    The library itself always keeps the text exactly as the edition gave it."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", t).replace("\ufeff", "").replace("\u0640", "")).strip()


def loose(t):
    """Letters and vowel signs only, for comparing two editions with different punctuation or spacing."""
    t = unicodedata.normalize("NFC", t).casefold()
    return "".join(c for c in t if unicodedata.category(c)[0] in "LM")


def agree(a, b, mode="loose"):
    f = exact if mode == "exact" else loose
    a, b = f(a), f(b)
    if mode == "exact":
        return 1.0 if a == b and a else 0.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() if a and b else 0.0


def script_share(t, lang):
    """How much of a text is really in the script of its language."""
    if lang not in SCRIPTS:
        return 1.0
    lo, hi = SCRIPTS[lang]
    letters = [c for c in t if unicodedata.category(c)[0] in "LM"]
    return sum(lo <= ord(c) <= hi for c in letters) / len(letters) if letters else 0.0


def domain(url):
    try:
        q = urllib.parse.urlsplit(url or "")
        host = (q.hostname or "").lower().rstrip(".") if q.scheme in ("http", "https") else ""
    except ValueError:
        host = ""
    return host[4:] if host.startswith("www.") else host


def from_publisher(url, places):
    """places are 'site.org' or 'site.org/owner/repository'; on shared sites the owner's path must match too."""
    host, path = domain(url), urllib.parse.urlsplit(url or "").path.strip("/").lower()
    for q in places:
        h, _, rest = q.lower().partition("/")
        if (host == h or host.endswith("." + h)) and (path + "/").startswith(rest.strip("/") + "/" if rest else ""):
            return True
    return False


def within(host, sites):
    return any(host == s or host.endswith("." + s) for s in sites)
