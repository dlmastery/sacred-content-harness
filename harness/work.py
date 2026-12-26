"""Takes work from models and people. Everything is checked and stamped here before it enters the library."""
import datetime, json, os, re, shutil, subprocess, time, urllib.request
from pathlib import Path
from .gates import _flat, _probe, inputs
from .store import ROOT, file_sha, read, sha, write


def _fill(name, data):
    t = (ROOT / "prompts" / f"{name}.md").read_text(encoding="utf-8")
    lost = [k for k in re.findall(r"\{\{(\w+)\}\}", t) if k not in data]
    if lost:
        raise SystemExit(f"prompt {name} needs {lost}")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(data[m[1]]), t)


def prompt(p, item, name):
    """Writes the task file for a model. The sacred text is put in by the program, never typed by a model."""
    x, t, m, f = p.get(item, "item.json", {}), p.get(item, "text.json", {}), p.get(item, "meaning.json", {}), p.profile
    langs = p.settings.get("languages") or f["meaning"]["languages"]
    ex = f["meaning"].get("examples", [])
    data = dict(
        tradition=f["name"], title=x.get("title"), kind=x.get("kind"), figure=x.get("figure"), count=len(t.get("units", [])), languages=", ".join(langs),
        respect="\n".join("- " + r for r in f["respect"]["rules"]), never_say=", ".join(f["meaning"]["never_say"]),
        examples="\n\n".join(f"Text: {e['text']}\nGood: {e['good']}\nWrong: {e['wrong']}\nWhy: {e['why']}" for e in ex) or "(none yet: add real mistakes your reviewers find)",
        text="\n".join(f"{u['n']}. {u['text']}" for u in t.get("units", [])),
        meanings="\n".join(f"{u['n']}. {q['text']}\n" + "\n".join(f"   {g}: {w}" for g, w in u["meaning"].items()) for u, q in zip(m.get("units", []), t.get("units", []))),
        shape=json.dumps({"units": [{"n": 1, "meaning": {g: "..." for g in langs}}]}, ensure_ascii=False),
        picture_rules="\n".join("- " + r for r in f["pictures"]["rules"]), never_show=", ".join(f["pictures"]["never_show"]) or "(nothing listed)",
        picture_mode=f["pictures"]["mode"], known=json.dumps(f["pictures"].get("marks", {}).get(x.get("figure"), "look it up in two references first"), ensure_ascii=False), checks="\n".join("- " + r for r in f["pictures"]["check"]))
    out = p.path(item, "tasks", name)
    out.mkdir(parents=True, exist_ok=True)
    (out / "TASK.md").write_text(_fill(name, data), encoding="utf-8")
    return out


def critic(p):
    rules = [f["rule"] for f in read(p.dir / "feedback.json", [])] + p.profile["respect"]["rules"]
    out = p.dir / "critic"
    out.mkdir(exist_ok=True)
    (out / "TASK.md").write_text(_fill("site-critic", dict(tradition=p.profile["name"], respect="\n".join("- " + r for r in rules))), encoding="utf-8")
    return out / "TASK.md"


def delegate(p, item, name, role):
    """Runs the command set for a role in project.toml. The model works in one folder and gets no keys."""
    r = p.settings.get("models", {}).get(role)
    if not r:
        raise SystemExit(f"project.toml has no [models.{role}]. Do the task in {p.path(item, 'tasks', name)}/TASK.md by hand, then use: take")
    out = prompt(p, item, name)
    (out / "out.json").unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if k in ("HOME", "PATH", "USER", "LANG", "CODEX_PATH", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS")}
    cmd = [c.format(task=out / "TASK.md", out=out, root=ROOT) for c in r["command"]]
    for go in range(r.get("tries", 3)):
        try:
            with open(out / "run.log", "a") as log:
                subprocess.run(cmd, cwd=out, env=env, stdout=log, stderr=log, timeout=r.get("timeout", 1800), check=True)
            json.loads((out / "out.json").read_text(encoding="utf-8"))
            return out / "out.json", r["name"]
        except (subprocess.SubprocessError, FileNotFoundError, ValueError):
            time.sleep(10 * go)
    raise SystemExit(f"{r['name']} did not finish after {r.get('tries', 3)} tries; see {out}/run.log")


def take_meaning(p, item, file, writer):
    t, o = p.get(item, "text.json"), read(file)
    units = o["units"]
    if [u["n"] for u in units] != [u["n"] for u in t["units"]]:
        raise SystemExit("the numbers do not match the text; nothing was taken")
    m = dict(writer=writer, doubts=o.get("doubts", []), units=[dict(n=q["n"], text_sha=sha(q["text"]), meaning={g: " ".join(w.split()) for g, w in u["meaning"].items()}) for u, q in zip(units, t["units"])])
    for a, b in zip(m["units"], units):
        if b.get("words"):
            a["words"] = [dict(word=str(w["word"]), meaning=str(w["meaning"])) for w in b["words"]]
    for k in ("essence",):
        if o.get(k):
            m[k] = o[k]
    p.put(item, "meaning.json", m)


def take_review(p, item, file, reviewer):
    """Certain corrections are applied by the program. Uncertain ones stay open until someone settles them."""
    m, notes = p.get(item, "meaning.json"), read(file)["notes"]
    if reviewer == m.get("writer"):
        raise SystemExit("the writer may not review its own work")
    by = {u["n"]: u for u in m["units"]}
    for n in notes:
        n.pop("outcome", None)      # only this program and a person decide what happens to a note
        have = by.get(n.get("n"), {}).get("meaning", {}).get(n.get("lang"))
        if have is None or have != n.get("old"):
            n["outcome"], n["reason"] = "declined", "the quoted wording is not in the meaning"
        elif n.get("sure") and n.get("new"):
            by[n["n"]]["meaning"][n["lang"]] = n["new"]
            n["outcome"] = "applied"
    p.put(item, "meaning.json", m)
    p.put(item, "review.json", dict(reviewer=reviewer, notes=notes, meaning_sha=sha(_flat(m))))
    return notes


def settle(p, item, index, outcome, reason, new=None):
    r, m = p.get(item, "review.json"), p.get(item, "meaning.json")
    n = r["notes"][index]
    if r.get("meaning_sha") != sha(_flat(m)):
        raise SystemExit("the meanings changed after this review; have them reviewed again")
    if outcome == "applied":
        for u in m["units"]:
            if u["n"] == n["n"]:
                u["meaning"][n["lang"]] = new or n["new"]
        p.put(item, "meaning.json", m)
    n.update(outcome=outcome, reason=reason)
    r["meaning_sha"] = sha(_flat(m))
    p.put(item, "review.json", r)


ROUNDS = 6


def take_picture(p, item, file, figure, shows, maker, ai, licence=None, another=False):
    src, mine = Path(file), []
    for f in (p.dir / "pictures").glob("*.json"):
        c = read(f)
        if c["figure"] == figure and c["sha256"] != file_sha(src):
            mine.append(c)
    good = [c for c in mine if c["checks"] and all(k["verdict"] == "PASS" for k in c["checks"])]
    if good and not another:
        raise SystemExit(f"{figure} already has an approved picture: {good[0]['file']}. Use it, or add --another if this figure is used very often.")
    tried = sum(any(k["verdict"] == "FAIL" for k in c["checks"]) for c in mine)
    if tried >= ROUNDS and not another:
        raise SystemExit(f"{tried} pictures of {figure} have failed. Start afresh with better references, then add --another.")
    dst = p.dir / "pictures" / f"{re.sub(r'[^a-z0-9]+', '-', figure.lower())}-{file_sha(src)[:8]}{src.suffix.lower()}"
    dst.parent.mkdir(exist_ok=True)
    if not dst.exists():
        shutil.copy(src, dst)
    old = read(dst.with_suffix(".json"), {})
    rec = dict(file=str(dst.relative_to(p.dir)), sha256=file_sha(dst), figure=figure, shows=shows, maker=maker, made_by_ai=ai, licence=licence, checks=old.get("checks", []))
    write(dst.with_suffix(".json"), rec)      # kept beside the picture: one approved picture serves every item of that figure
    p.put(item, "picture.json", rec)


def take_check(p, item, file, checker):
    c, o = p.get(item, "picture.json"), read(file)
    if o.get("verdict") not in ("PASS", "FAIL"):
        raise SystemExit("the verdict must be PASS or FAIL")
    if o["verdict"] == "FAIL" and not o.get("fix"):
        raise SystemExit("a FAIL needs an exact instruction for the correction")
    if checker == c.get("maker"):
        raise SystemExit("the maker may not check its own picture")
    c["checks"] = [k for k in c["checks"] if k["checker"] != checker] + [dict(o, checker=checker, sha256=c["sha256"], when=datetime.date.today().isoformat())]
    write((p.dir / c["file"]).with_suffix(".json"), c)
    p.put(item, "picture.json", c)


def take_voice(p, item, folder, kind, reciter=None, licence=None, voice=None, music=False):
    """Sound files 1.wav, 2.wav ... (or mp3, m4a, ogg), one for each part."""
    t, folder, units = p.get(item, "text.json"), Path(folder), []
    dst = p.path(item, "voice")
    dst.mkdir(exist_ok=True)
    for u in t["units"]:
        f = next((q for e in ("wav", "mp3", "m4a", "ogg") if (q := folder / f"{u['n']}.{e}").exists()), None)
        if not f:
            raise SystemExit(f"no recording for part {u['n']} in {folder}")
        if f.resolve().parent != dst.resolve():
            shutil.copy(f, dst / f.name)
        units.append(dict(n=u["n"], file=f"voice/{f.name}", text_sha=sha(u["text"]), sha256=file_sha(dst / f.name), seconds=round(_probe(f)["seconds"], 2)))
    p.put(item, "voice.json", dict(kind=kind, reciter=reciter, licence=licence, voice=voice, music=music, units=units))


def synth(p, item):
    r = p.profile["recitation"]
    if r["mode"] != "approved_synthetic":
        raise SystemExit(f"recitation is set to {r['mode']!r} for {p.profile['name']}: a machine voice is not used for the sacred text")
    v = p.settings.get("voice", {})
    if not v.get("command") or not p.settings.get("approved_voice"):
        raise SystemExit("set [voice] command and approved_voice in project.toml first, after a person has listened to a sample")
    out = p.path(item, "tasks", "voice")
    out.mkdir(parents=True, exist_ok=True)
    for u in p.get(item, "text.json")["units"]:
        (out / f"{u['n']}.txt").write_text(u["text"], encoding="utf-8")
        if not (out / f"{u['n']}.wav").exists() or read(out / f"{u['n']}.json", {}).get("voice") != p.settings["approved_voice"] or read(out / f"{u['n']}.json", {}).get("sha") != sha(u["text"]):
            subprocess.run([c.format(text=out / f"{u['n']}.txt", out=out / f"{u['n']}.wav", root=ROOT) for c in v["command"]], check=True)
            write(out / f"{u['n']}.json", dict(sha=sha(u["text"]), voice=p.settings["approved_voice"]))
    take_voice(p, item, out, "synthetic", voice=p.settings["approved_voice"])


def share(p, item, name, url):
    s = p.get(item, "shared.json", {}) or {}
    try:
        with urllib.request.urlopen(urllib.request.Request(url.split("#")[0], headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as q:
            opened = q.status < 400
    except (OSError, ValueError):
        opened = False
    s[name] = dict(url=url, opened=opened, made_from=inputs(p, item), when=datetime.datetime.now().isoformat(timespec="seconds"))
    p.put(item, "shared.json", s)
