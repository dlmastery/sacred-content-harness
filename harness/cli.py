"""python3 -m harness COMMAND. Every command is safe to run again."""
import argparse, json, shutil, sys
from pathlib import Path
from . import audit, people, plan, render, site, sources, work
from .gates import GATES, release, status
from .store import ROOT, STAGES, Project, load_profile, write


def show(x):
    print(json.dumps(x, ensure_ascii=False, indent=1))


def main(argv=None):
    a = argparse.ArgumentParser(prog="harness", description="Accurate devotional videos, books and a website, for any tradition")
    a.add_argument("-C", "--folder", default=".", help="the library folder")
    s = a.add_subparsers(dest="cmd", required=True)

    def cmd(name, text, *args):
        q = s.add_parser(name, help=text)
        for x in args:
            x = x if isinstance(x, tuple) else (x, {})
            q.add_argument(x[0], **x[1])

    opt, flag = (lambda n, **k: (n, k)), (lambda n: (n, dict(action="store_true")))
    cmd("init", "start a library", "dir", opt("--tradition", required=True), opt("--title", required=True))
    cmd("add", "add an item", "item", opt("--title", required=True), opt("--kind", required=True), opt("--figure", required=True), opt("--reference"), opt("--count", type=int), opt("--series"), opt("--grading"), opt("--priority", type=int))
    cmd("source", "open a page and take or compare the text", "item", "url", flag("--base"), opt("--units"), opt("--json-path"), opt("--edition"), opt("--licence"))
    cmd("translation", "take a published translation from its own address", "item", "lang", "url", opt("--json-path", required=True), opt("--name", required=True), opt("--licence", required=True))
    cmd("prompt", "write a task for a model", "item", opt("name", choices=["meaning", "review", "picture", "picture-check"]))
    cmd("delegate", "give the task to the model set for a role", "item", opt("name", choices=["meaning", "review", "picture", "picture-check"]), opt("--role", required=True))
    cmd("take", "take finished work in", "item", opt("what", choices=["meaning", "review", "picture", "check", "voice"]), "file", opt("--by", required=True), opt("--figure"), opt("--shows", default=""), opt("--ai", choices=["yes", "no"]), opt("--licence"), opt("--kind", choices=["human", "synthetic"]), opt("--music", choices=["yes", "no"]), flag("--another"))
    cmd("settle", "decide an open review note", "item", opt("index", type=int), opt("outcome", choices=["applied", "declined", "settled"]), "reason", opt("--new"))
    cmd("recite", "make recordings with the approved voice", "item")
    cmd("film", "make the film", "item")
    cmd("book", "make the book", "item")
    cmd("share", "record where an item can be seen", "item", "where", "url")
    cmd("gate", "test one stage", "item", opt("stage", choices=STAGES + ["ready"]))
    cmd("status", "where every item stands", opt("item", nargs="?"))
    cmd("next", "the next jobs, in order", opt("-n", type=int, default=5))
    cmd("progress", "counts, speed and time left")
    cmd("ask", "ask the owner one question", "question", opt("--scope"), opt("--target"))
    cmd("answer", "write down the owner's answer", opt("number", type=int), "text", flag("--yes"), flag("--no"))
    cmd("applied", "an answer has been acted on", opt("number", type=int), "how")
    cmd("approve", "record an approval by a named person", "scope", opt("--target", default="all"), opt("--who", required=True), opt("--role", default="", help="for example: priest, imam, teacher, owner"), flag("--no"))
    cmd("skip", "let one item go without sound or film, with a reason", "item", opt("stage", choices=["voiced", "filmed"]), "reason")
    cmd("feedback", "turn the owner's correction into a lasting rule", "area", "rule")
    cmd("site", "build the website")
    cmd("critic", "write the task for a fresh critic of the website")
    cmd("audit", "check the whole library, the site and the owner's list")
    cmd("doctor", "check this computer and the harness itself")
    x = a.parse_args(argv)
    if x.cmd == "init":
        load_profile(x.tradition)
        d = Path(x.dir)
        if (d / "project.toml").exists():
            sys.exit("this folder already holds a library")
        d.mkdir(parents=True, exist_ok=True)
        t = (ROOT / "templates" / "project.toml").read_text(encoding="utf-8")
        (d / "project.toml").write_text(t.replace("@TRADITION@", x.tradition).replace("@TITLE@", x.title.replace('"', "'")), encoding="utf-8")
        return print(f"Library ready in {d}. Read skills/start-here/SKILL.md next.")
    if x.cmd == "doctor":
        return sys.exit(audit.doctor())
    p = Project(x.folder)
    i = getattr(x, "item", None)
    if i and x.cmd != "add" and i not in p.ids():
        sys.exit(f"no item called {i}")
    if x.cmd == "add":
        if i in p.ids():
            sys.exit(f"{i} is already in the library")
        write(p.path(i, "item.json"), {k: v for k, v in dict(id=i, title=x.title, kind=x.kind, figure=x.figure, reference=x.reference, count=x.count, series=x.series, grading=x.grading, priority=x.priority).items() if v is not None})
        show(GATES["found"](p, i) or "added")
    elif x.cmd == "source":
        r = sources.add(p, i, x.url, x.json_path, x.edition, x.licence, x.base, x.units)
        show(dict(parts=len(r["units"]), problems=GATES["sourced"](p, i)))
    elif x.cmd == "translation":
        sources.translation(p, i, x.lang, x.url, x.json_path, x.name, x.licence)
        show(GATES["meant"](p, i) or "passed")
    elif x.cmd == "prompt":
        print(work.prompt(p, i, x.name) / "TASK.md")
    elif x.cmd == "delegate":
        print(*work.delegate(p, i, x.name, x.role))
    elif x.cmd == "take":
        if x.what == "meaning":
            work.take_meaning(p, i, x.file, x.by)
        elif x.what == "review":
            work.take_review(p, i, x.file, x.by)
        elif x.what == "picture":
            if not x.figure or x.ai is None:
                sys.exit("a picture needs --figure and --ai yes|no")
            work.take_picture(p, i, x.file, x.figure, [q.strip() for q in x.shows.split(",") if q.strip()], x.by, x.ai == "yes", x.licence, x.another)
        elif x.what == "check":
            work.take_check(p, i, x.file, x.by)
        else:
            if not x.kind or not x.music:
                sys.exit("say --kind human|synthetic and --music yes|no")
            work.take_voice(p, i, x.file, x.kind, reciter=x.by if x.kind == "human" else None, licence=x.licence, voice=x.by if x.kind == "synthetic" else None, music=x.music == "yes")
        show(dict(at=status(p, i)[1], problems=status(p, i)[2]))
    elif x.cmd == "settle":
        work.settle(p, i, x.index, x.outcome, x.reason, x.new)
    elif x.cmd == "recite":
        work.synth(p, i)
    elif x.cmd in ("film", "book"):
        need = [g for g in STAGES[:STAGES.index("filmed")] if x.cmd == "film" or g != "voiced"]      # a book needs no recording
        bad = [f"{g}: {b}" for g in need for b in GATES[g](p, i)]
        if bad:
            sys.exit("not ready:\n" + "\n".join(bad))
        print(getattr(render, x.cmd)(p, i))
    elif x.cmd == "share":
        work.share(p, i, x.where, x.url)
    elif x.cmd == "gate":
        bad = release(p, i) if x.stage == "ready" else GATES[x.stage](p, i)
        show(bad or "passed")
        sys.exit(bool(bad))
    elif x.cmd == "status":
        for r in plan.table(p):
            if not i or r["id"] == i:
                print(f"{r['id']:32} {r['last'] or '-':10} -> {r['at'] or 'finished'}" + (f": {r['problems'][0]}" if r["problems"] else ""))
                for b in r["problems"][1:] if i else []:
                    print(" " * 50 + b)
    elif x.cmd == "next":
        show(plan.next_jobs(p, x.n))
    elif x.cmd == "progress":
        for r in plan.progress(p):
            print(f"{r['stage']:10} {r['done']:6}/{r['total']:<6} left {r['left']:<6} last day {r['last_day']:<5}" + (f" about {r['days_left']} days" if r["days_left"] else ""))
        wait, undone = people.waiting(p)
        print(f"questions waiting for the owner: {len(wait)}; answers not acted on: {len(undone)}")
    elif x.cmd == "ask":
        people.ask(p, x.question, x.scope, x.target)
    elif x.cmd == "answer":
        people.answer(p, x.number, x.text, True if x.yes else False if x.no else None)
    elif x.cmd == "applied":
        people.applied(p, x.number, x.how)
    elif x.cmd == "approve":
        people.approve(p, x.scope, x.target, not x.no, x.who, x.role)
    elif x.cmd == "skip":
        q = p.get(i, "item.json")
        q.setdefault("skip", {})[x.stage] = x.reason
        p.put(i, "item.json", q)
        print(f"Now a person must agree: approve \"skip {x.stage}\" --target {i} --who NAME")
    elif x.cmd == "feedback":
        print(people.feedback(p, x.rule, x.area))
    elif x.cmd == "site":
        print(site.build(p))
    elif x.cmd == "critic":
        print(work.critic(p))
    elif x.cmd == "audit":
        sys.exit(audit.library(p))
