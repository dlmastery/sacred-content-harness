"""Looks for everything an owner has ever had to point out. Run it after every working session."""
import json, re, shutil, sys, tomllib
from . import people, plan
from .gates import GATES, inputs
from .store import ROOT, STAGES, load_profile

WORKSHOP = r"being prepared|coming soon|\b0 ready\b|\bTODO\b|lorem ipsum|undefined|\bNaN\b|placeholder|not yet (made|available)|work in progress|show more"


def site_problems(p):
    out, d = [], p.dir / "site"
    if not (d / "index.html").exists():
        return out
    for f in list(d.glob("*.html")) + [d / "app.js", d / "app.css"]:
        t = f.read_text(encoding="utf-8")
        for w in sorted({m[0] for m in re.finditer(WORKSHOP, re.sub(r"//.*|/\*.*?\*/", "", t) if f.suffix != ".html" else re.sub(r"<[^>]+>", " ", t), re.I)}):
            if not (f.suffix == ".js" and w == "undefined"):
                out.append(f"SITE-WORDS {f.name}: visitors would see {w!r}")
        flat = re.sub(r"\s", "", t)
        if "writing-mode:vertical" in flat:
            out.append(f"SITE-UPRIGHT {f.name}: words run sideways")
        if "object-fit:cover" in flat:
            out.append(f"SITE-WHOLE {f.name}: a painting is cropped")
        if re.search(r"overflow-x:(auto|scroll)", flat) and f.suffix == ".css" and "@media" not in flat:
            out.append(f"SITE-FIT {f.name}: sideways scrolling")
    raw = (d / "data.js").read_text(encoding="utf-8")
    x = json.loads(raw[raw.index("{"):raw.rindex("}") + 1].replace("<\\/", "</"))
    most = x["most"]
    if len(x["groups"]) > most:
        out.append(f"SITE-TEN: {len(x['groups'])} groups on one level; at most {most}")
    out += [f"SITE-TEN: {len(g['figures'])} subjects in {g['name']!r}; split the group" for g in x["groups"] if len(g["figures"]) > most]
    from .site import ready
    here = {o["id"] for o in x["items"]}
    out += [f"SITE-COMPLETE: {i} is finished but not on the website; build it again" for i in p.ids() if i not in here and ready(p, i)]
    out += [f"SITE-LINKS: {o['id']} points to a missing file {q}" for o in x["items"] for q in ["book.html"] + o["sound"] + ([o["film"]] if o["film"] else []) if not (d / "items" / o["id"] / q).exists()]
    return out


def library(p):
    bad, rows = [], plan.table(p)
    wait, undone = people.waiting(p)
    bad += [f"OWNER-APPLY: answer {q['id']} was given but nothing was done: {q['question']}" for q in undone]
    bad += [f"OWNER-STALE: question {q['id']} asks for something already approved" for q in wait if q.get("scope") and p.approved(q["scope"], q.get("target"))]
    pics = {}
    for r in rows:
        c = p.get(r["id"], "picture.json")
        if c and not c.get("checks"):
            bad.append(f"PIC-FORGOTTEN: the picture of {r['id']} was never sent to a checker")
        for k in (c or {}).get("checks", [])[-1:]:
            if k["verdict"] == "FAIL":
                pics.setdefault(c["file"], []).append(r["id"])
        s = p.get(r["id"], "shared.json")
        if s and (any(GATES[g](p, r["id"]) for g in STAGES[:-2]) or any(q.get("made_from") != inputs(p, r["id"]) for q in s.values())):
            bad.append(f"SHARED-CHANGED: {r['id']} was changed after it was shared; share the corrected copy, then hide the old one")
    bad += [f"PIC-REDRAW: {f} failed its check and holds up {len(v)} item(s)" for f, v in pics.items()]
    bad += [f"SRC-NINETY: only {len([r for r in rows if r['at']])} unfinished items; look for more sources"] if len([r for r in rows if r["at"]]) < p.settings.get("keep_ahead", 20) else []
    bad += site_problems(p)
    print("\n".join(bad) or "Nothing found.")
    return bool(bad)


def doctor():
    bad, note = [], []
    if sys.version_info < (3, 11):
        bad.append("Python 3.11 or newer is needed")
    for t, why in (("ffmpeg", "films"), ("ffprobe", "checking sound and films"), ("node", "the website tapping test")):
        if not shutil.which(t):
            note.append(f"{t} is missing: needed for {why}")
    try:
        from .render import chrome
        chrome()
    except SystemExit:
        note.append("Chrome or Chromium is missing: needed for films and the website test")
    rules = tomllib.loads((ROOT / "rules" / "rules.toml").read_text(encoding="utf-8"))["rule"]
    ids = [r["id"] for r in rules]
    if len(ids) != len(set(ids)):
        bad.append("two rules share an id")
    skills = {f.parent.name: f.read_text(encoding="utf-8") for f in (ROOT / "skills").glob("*/SKILL.md")}
    code = "\n".join(f.read_text(encoding="utf-8") for f in list((ROOT / "harness").glob("*.py")) + list((ROOT / "tools").glob("*")) if f.is_file())
    for r in rules:
        if r["skill"] not in skills:
            bad.append(f"{r['id']}: no skill called {r['skill']}")
        elif r["id"] not in skills[r["skill"]]:
            bad.append(f"{r['id']} is not mentioned in skills/{r['skill']}/SKILL.md")
        if r["by"] == "program" and not re.search(rf"\b{re.escape(r['check'])}\b", code):
            bad.append(f"{r['id']}: its check {r['check']} does not exist")
        if r["by"] == "model" and not (ROOT / "prompts" / f"{r['check']}.md").exists():
            bad.append(f"{r['id']}: there is no prompt {r['check']}")
    for n, t in skills.items():
        bad += [f"skills/{n} names {q}, which is not a rule" for q in set(re.findall(r"\b[A-Z]{3,9}-[A-Z]{2,10}\b", t)) - set(ids)]
    for f in (ROOT / "traditions").glob("*.toml"):
        q = load_profile(f)
        if len(q["library"]["groups"]) > q["library"]["most_in_a_list"]:
            bad.append(f"{f.name}: too many groups")
    print("\n".join(["PROBLEM " + b for b in bad] + ["note: " + n for n in note]) or "All good.")
    print(f"{len(ids)} rules, {len(skills)} skills: {sum(r['by'] == 'program' for r in rules)} rules checked by program, {sum(r['by'] == 'model' for r in rules)} by a second model, {sum(r['by'] == 'person' for r in rules)} by a person")
    return bool(bad)
