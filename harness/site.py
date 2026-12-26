"""Builds the website from the files. Visitors see only finished things: no counts of what is missing, no workshop talk."""
import html, json, shutil
from .gates import GATES, release, skipped
from .store import ROOT, STAGES


def ready(p, i):
    """On the public website once everything passes and people have approved it."""
    return not release(p, i)


def data(p):
    f, out = p.profile, []
    for i in p.ids():
        if not ready(p, i):
            continue
        x, t, m = p.get(i, "item.json"), p.get(i, "text.json"), p.get(i, "meaning.json")
        v, k, s = p.get(i, "voice.json") or {}, p.get(i, "film.json"), p.get(i, "shared.json") or {}
        film = next((q["file"] for q in k["files"]), None) if k and f["films"]["make"] and not skipped(p, i, "filmed") and not GATES["filmed"](p, i) else None
        out.append(dict(id=i, title=x["title"], kind=x["kind"], figure=x["figure"], ref=". ".join(filter(None, [x.get("reference"), x.get("grading")])), pic=(p.get(i, "picture.json") or {}).get("file"),
                        text=[u["text"] for u in t["units"]], meaning=[u["meaning"] for u in m["units"]], sound=[u["file"] for u in v.get("units", [])] if v and f["recitation"]["mode"] != "none" and not skipped(p, i, "voiced") and not GATES["voiced"](p, i) else [],
                        film=film, links={n: q["url"] for n, q in s.items()}))
    used = {g for q in f["library"]["groups"] for g in q["figures"]}
    groups = [dict(q, figures=[g for g in q["figures"] if any(o["figure"] == g for o in out)]) for q in f["library"]["groups"]]
    rest = sorted({o["figure"] for o in out} - used)
    if rest:
        groups.append(dict(name="More", figures=rest))
    return dict(title=p.settings["title"], tradition=f["name"], languages=p.settings.get("languages") or f["meaning"]["languages"], groups=[g for g in groups if g["figures"]], items=out,
                stops=f["day"]["stops"], day_note=f["day"].get("note", ""), festivals=[q for q in f.get("festivals", []) if not q["name"].startswith("Add your")], most=f["library"]["most_in_a_list"], look=f["look"], motion=p.settings.get("motion", True))


def build(p):
    d = data(p)
    if not d["items"]:
        raise SystemExit("nothing may be shown yet. Run: gate ITEM ready")
    out = p.dir / "site"
    for old in ("items", "pictures"):      # nothing withdrawn stays behind
        shutil.rmtree(out / old, ignore_errors=True)
    out.mkdir(exist_ok=True)
    for f in ("index.html", "app.js", "app.css"):
        t = (ROOT / "templates" / "site" / f).read_text(encoding="utf-8")
        for k, v in d["look"].items():
            t = t.replace(f"@{k}@", v)
        (out / f).write_text(t.replace("@title@", html.escape(d["title"], quote=True)).replace("@lang@", d["languages"][0]), encoding="utf-8")
    (out / "data.js").write_text("const DATA=" + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + ";", encoding="utf-8")
    for o in d["items"]:
        q = out / "items" / o["id"]
        q.mkdir(parents=True, exist_ok=True)
        for f in ["book.html"] + o["sound"] + ([o["film"]] if o["film"] else []):
            (q / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p.path(o["id"], f), q / f)
        if o["pic"]:
            (out / "pictures").mkdir(exist_ok=True)
            shutil.copy2(p.dir / o["pic"], out / o["pic"])
    return f"{out}/index.html with {len(d['items'])} items"
