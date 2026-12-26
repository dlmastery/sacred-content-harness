"""What to do next, always the same answer for the same files."""
import time
from .store import STAGES
from .gates import status

SKILL = {"found": "build-catalogue", "sourced": "prove-texts", "meant": "write-meanings", "reviewed": "review-meanings", "pictured": "make-pictures", "voiced": "record-recitation", "filmed": "make-films", "booked": "make-books", "shared": "share-and-publish", "published": "share-and-publish"}
HEAVY = {"filmed"}


def table(p):
    out = []
    for i in p.ids():
        x = p.get(i, "item.json", {})
        last, at, bad = status(p, i)
        out.append(dict(id=i, title=x.get("title", i), kind=x.get("kind"), figure=x.get("figure"), last=last, at=at, problems=bad, priority=x.get("priority")))
    return out


def order(p, rows):
    """Kinds in the tradition's order; inside a kind one figure after another, so no figure waits for the end."""
    kinds, turn, out = p.profile["library"]["priority"], {}, []
    rank = lambda r: (r["priority"] if r["priority"] is not None else 50, kinds.index(r["kind"]) if r["kind"] in kinds else 99)
    for r in sorted(rows, key=lambda r: (rank(r), r["id"])):
        k = (rank(r), r["figure"])
        turn[k] = turn.get(k, 0) + 1
        out.append((rank(r), turn[k], -(STAGES.index(r["last"]) if r["last"] else -1), r["id"], r))
    return [z[-1] for z in sorted(out, key=lambda z: z[:-1])]


def next_jobs(p, n=5):
    rows = [r for r in table(p) if r["at"]]
    return [dict(item=r["id"], title=r["title"], stage=r["at"], skill=SKILL[r["at"]], problems=r["problems"][:5]) for r in order(p, rows)][:n]


def progress(p):
    """Counted, never typed. An expected time is given only from work finished in the last day."""
    rows, now, out = table(p), time.time(), []
    passed = lambda r, st: r["at"] is None or STAGES.index(r["at"]) > STAGES.index(st)
    files = {"sourced": "text.json", "meant": "meaning.json", "reviewed": "review.json", "pictured": "picture.json", "voiced": "voice.json", "filmed": "film.json", "booked": "book.json", "shared": "shared.json"}
    for st in STAGES:
        ok = [r for r in rows if passed(r, st)]
        t = [p.path(r["id"], files[st]).stat().st_mtime for r in ok if st in files and p.path(r["id"], files[st]).exists()]
        day = sum(x > now - 86400 for x in t)
        left = len(rows) - len(ok)
        out.append(dict(stage=st, done=len(ok), total=len(rows), left=left, last_day=day, days_left=round(left / day, 1) if day and left else None))
    return out
