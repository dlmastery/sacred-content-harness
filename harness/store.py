"""Files are the only state. Every status is worked out from them, so nothing goes stale and a power cut loses nothing."""
import hashlib, json, os, tomllib, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGES = ["found", "sourced", "meant", "reviewed", "pictured", "voiced", "filmed", "booked", "shared", "published"]


def read(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write(path, data):
    """Write beside the file, then swap, so a power cut never leaves half a file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def sha(text):
    return hashlib.sha256(unicodedata.normalize("NFC", text).encode()).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_profile(name_or_path):
    """A tradition file on top of the defaults, so a missing setting is always the careful one."""
    p = Path(name_or_path)
    if not p.exists():
        p = ROOT / "traditions" / f"{name_or_path}.toml"
    if not p.exists():
        raise SystemExit(f"No tradition file called {name_or_path}. See the traditions folder.")
    base = tomllib.loads((ROOT / "traditions" / "_defaults.toml").read_text(encoding="utf-8"))
    return merge(base, tomllib.loads(p.read_text(encoding="utf-8")))


class Project:
    """One library: project.toml (settings) and items/<id>/ (the work)."""

    def __init__(self, folder="."):
        self.dir = Path(folder).resolve()
        f = self.dir / "project.toml"
        if not f.exists():
            raise SystemExit(f"{self.dir} is not a library yet. Run: python3 -m harness init FOLDER --tradition NAME")
        self.settings = tomllib.loads(f.read_text(encoding="utf-8"))
        tradition = self.settings["tradition"]
        local = self.dir / "tradition.toml"
        self.profile = load_profile(local if local.exists() else tradition)
        self.profile = merge(self.profile, self.settings.get("override", {}))

    def ids(self):
        d = self.dir / "items"
        return sorted(p.name for p in d.iterdir() if (p / "item.json").exists()) if d.exists() else []

    def path(self, item, *parts):
        if not item or "/" in item or item.startswith("."):
            raise ValueError(f"bad item name {item!r}")
        return self.dir.joinpath("items", item, *parts)

    def get(self, item, name, default=None):
        return read(self.path(item, name), default)

    def put(self, item, name, data):
        write(self.path(item, name), data)

    def approvals(self):
        return read(self.dir / "approvals.json", [])

    def approved(self, scope, item=None):
        """The newest decision that covers this item. An approval covers only what the person saw: the items
        that existed then, unchanged. New or changed work is shown to them again."""
        series = (self.get(item, "item.json", {}) or {}).get("series") if item else None
        for a in reversed(self.approvals()):
            if a["scope"] == scope and a.get("target", "all") in ("all", item, series):
                if a["decision"] != "yes" or item is None or "seen" not in a:
                    return a["decision"] == "yes"
                if a["seen"].get(item) == self.seen(scope, item):
                    return True
        return False

    def seen(self, scope, item):
        """What a person looks at when approving: texts with meanings, the picture, or the voice."""
        if scope == "voice":
            v = self.get(item, "voice.json") or {}
            return sha(f"{v.get('kind')}|{v.get('voice')}|{v.get('reciter')}")
        if scope == "pictures":
            return (self.get(item, "picture.json") or {}).get("sha256", "")
        return sha(json.dumps([self.get(item, "text.json", {}).get("units"), [u.get("meaning") for u in (self.get(item, "meaning.json") or {}).get("units", [])], self.get(item, "item.json", {}).get("reference")], ensure_ascii=False))
