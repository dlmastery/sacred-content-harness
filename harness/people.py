"""The owner's questions, answers and corrections. An answer that is not acted on is an error the audit reports."""
import datetime
from .store import read, write

now = lambda: datetime.datetime.now().isoformat(timespec="seconds")


def ask(p, question, scope=None, target=None):
    q = read(p.dir / "questions.json", [])
    if any(x["question"] == question for x in q):
        raise SystemExit("this was already asked; never ask twice")
    q.append(dict(id=len(q) + 1, question=question, scope=scope, target=target, asked=now()))
    write(p.dir / "questions.json", q)


def answer(p, number, text, yes=None):
    q = read(p.dir / "questions.json", [])
    x = next(x for x in q if x["id"] == number)
    x.update(answer=text, answered=now())
    if x.get("scope") and yes is not None:
        approve(p, x["scope"], x.get("target") or "all", yes, text)
        x["applied"] = now()
    write(p.dir / "questions.json", q)


def applied(p, number, how):
    q = read(p.dir / "questions.json", [])
    next(x for x in q if x["id"] == number).update(applied=now(), how=how)
    write(p.dir / "questions.json", q)


def approve(p, scope, target="all", yes=True, who="owner", role=""):
    a, x = p.approvals(), dict(scope=scope, target=target, decision="yes" if yes else "no", who=who, role=role, when=now())
    if scope in ("texts", "pictures", "voice") or scope.startswith("skip "):
        ids = [i for i in p.ids() if target in ("all", i, (p.get(i, "item.json") or {}).get("series"))]
        x["seen"] = {i: p.seen(scope, i) for i in ids}
    a.append(x)
    write(p.dir / "approvals.json", a)


def feedback(p, words, area):
    """Every correction from the owner becomes a rule of this library, kept for good."""
    f = read(p.dir / "feedback.json", [])
    f.append(dict(id=f"OWN-{len(f) + 1:03}", area=area, rule=words, when=now(), check=None))
    write(p.dir / "feedback.json", f)
    return f[-1]["id"]


def waiting(p):
    q = read(p.dir / "questions.json", [])
    return [x for x in q if not x.get("answer")], [x for x in q if x.get("answer") and not x.get("applied")]
