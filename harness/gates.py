"""The gates. Each returns a list of problems; an empty list means the stage is passed.
No gate trusts a note that says 'done': it looks at the work itself."""
import re, shutil, subprocess
from . import text as T
from .store import STAGES, file_sha, sha


def g_found(p, i):
    x, bad = p.get(i, "item.json", {}), []
    for k in ("id", "title", "kind", "figure"):
        if not x.get(k):
            bad.append(f"item.json has no {k}")
    if x.get("id") != i:
        bad.append("item.json id is not the folder name")
    if x.get("kind") and x["kind"] not in p.profile["library"]["kinds"]:
        bad.append(f"kind {x['kind']!r} is not in this tradition's list")
    known = {g for q in p.profile["library"]["groups"] for g in q["figures"]} | set(p.settings.get("more_figures", []))
    if known and x.get("figure") and x["figure"] not in known:
        bad.append(f"figure {x['figure']!r} is in no group; correct it, or add it to more_figures in project.toml")
    return bad


def exact_kind(p, x):
    s = p.profile["sources"]
    return s["exact"] and (not s["exact_kinds"] or x.get("kind") in s["exact_kinds"])


def g_sourced(p, i):
    s, x, t = p.profile["sources"], p.get(i, "item.json", {}), p.get(i, "text.json")
    if not t or not t.get("units"):
        return ["text.json is missing"]
    bad, units, src = [], t["units"], t.get("sources", [])
    if [u["n"] for u in units] != list(range(1, len(units) + 1)):
        bad.append("units are not numbered 1, 2, 3 ... without gaps")
    if any(not u["text"].strip() for u in units):
        bad.append("a unit is empty")
    if not x.get("count"):
        bad.append("say how many parts the whole text has (count), so a piece can never pass for the whole")
    elif x["count"] != len(units):
        bad.append(f"the item promises {x['count']} parts but the text has {len(units)}")
    for q in src:
        host = T.domain(q.get("url"))
        if not host:
            bad.append("a source has no web address")
        elif T.within(host, s["never_use"]):
            bad.append(f"{host} is on the never-use list")
        if not q.get("licence"):
            bad.append(f"{host}: write down its licence or terms, even if it says none are stated")
        if not q.get("opened"):
            bad.append(f"{host}: nobody opened this page (a model may have invented it)")
    strict = exact_kind(p, x)
    if strict:
        ed = src[:1] if src and T.from_publisher(src[0].get("url"), s["canonical_editions"].get(src[0].get("edition"), [])) else []
        if not ed:
            bad.append("the text must come from a canonical edition, fetched from its own publisher: " + "; ".join(f"{k} ({', '.join(v)})" for k, v in s["canonical_editions"].items()))
        if t.get("sha256") != sha("\n".join(u["text"] for u in units)):
            bad.append("the text was changed after it was fetched")
    trusted = any(q.get("units") and q.get("opened") and T.within(T.domain(q.get("url")), s["trusted_alone"]) for q in src[:1])
    proven = {T.domain(q["url"]) for q in src if q.get("units") and q.get("opened")}
    if not trusted and len(proven) < s["minimum"]:
        bad.append(f"{len(proven)} proven source(s); {s['minimum']} different sites are needed")
    for q in src:
        got = q.get("units") or []
        if not got:
            continue
        if len(got) != len(units):
            bad.append(f"{T.domain(q['url'])} has {len(got)} parts, not {len(units)}")
            continue
        low = [(u["n"], T.agree(u["text"], g, "exact" if strict else s["compare"])) for u, g in zip(units, got)]
        low = [z for z in low if z[1] < (1.0 if strict else s["agreement"])]
        if low:
            bad.append(f"{T.domain(q['url'])} disagrees at {[(n, round(v, 2)) for n, v in low[:6]]}")
    if s["reference_required"] and not x.get("reference"):
        bad.append("no exact reference (book, chapter, verse, or collection and number)")
    if s["reference_required"] and x.get("reference") and not re.search(r"\d", x["reference"]) and not x["reference"].count(","):
        bad.append("the reference is too vague: give chapter and verse, a number, or the work and its edition")
    if x.get("kind") in s["grading_required_for"] and not re.search(r"\S.*;.*\S", x.get("grading") or ""):
        bad.append(f"a {x['kind']} needs its grading and who graded it, written as: GRADE; GRADER")
    return bad


def _promises(p, words):
    return [w for w in p.profile["meaning"]["never_say"] if re.search(rf"\b{re.escape(w)}\b", words, re.I)]


def g_meant(p, i):
    m, t, s = p.get(i, "meaning.json"), p.get(i, "text.json", {}), p.profile["meaning"]
    if not m:
        return ["meaning.json is missing"]
    bad, units = [], t.get("units", [])
    if len(m.get("units", [])) != len(units):
        return [f"{len(m.get('units', []))} meanings for {len(units)} parts"]
    langs = p.settings.get("languages") or s["languages"]
    for u, q in zip(m["units"], units):
        if u.get("text_sha") != sha(q["text"]):
            bad.append(f"part {q['n']}: the meaning was written for a different text")
        for g in langs:
            w = (u.get("meaning") or {}).get(g, "").strip()
            if not w:
                bad.append(f"part {q['n']}: no meaning in {g}")
            elif T.script_share(w, g) < s["script_share"]:
                bad.append(f"part {q['n']}: the {g} meaning is not written in its own script")
            else:
                bad += [f"part {q['n']}: says {b!r}, which is a promise or claim" for b in _promises(p, w)]
    if s["mode"] == "published":
        for g in langs:
            e = (m.get("editions") or {}).get(g, {})
            if not all(e.get(k) for k in ("name", "url", "licence", "opened", "sha256")):
                bad.append(f"{g}: a published translation, brought in with the translation command, is required")
            elif e["sha256"] != sha("\n".join((u.get("meaning") or {}).get(g, "") for u in m["units"])):
                bad.append(f"{g}: the published translation was altered")
    elif not m.get("writer"):
        bad.append("who wrote the meanings is not recorded")
    return bad


def g_reviewed(p, i):
    r, m = p.get(i, "review.json"), p.get(i, "meaning.json", {})
    if p.profile["meaning"]["mode"] == "published" and not r:
        r = {"reviewer": "published edition", "notes": [], "meaning_sha": sha(_flat(m))}
    if not r:
        return ["review.json is missing"]
    bad = []
    if r.get("reviewer") == m.get("writer"):
        bad.append("the writer reviewed its own work")
    if r.get("meaning_sha") != sha(_flat(m)):
        bad.append("the meanings changed after the review")
    left = [n for n in r.get("notes", []) if n.get("outcome") not in ("applied", "declined", "settled")]
    if left:
        bad.append(f"{len(left)} review note(s) have no outcome")
    bad += [f"note on part {n.get('n')} was declined without a reason" for n in r.get("notes", []) if n.get("outcome") == "declined" and not n.get("reason")]
    if p.profile["people"]["learned_reader"] and not p.approved("texts", i):
        bad.append("a learned reader of this tradition has not approved this text or its series")
    return bad


def _flat(m):
    return "\n".join(f"{g}:{w}" for u in m.get("units", []) for g, w in sorted((u.get("meaning") or {}).items()))


LIVING = r"\b(person|people|man|men|woman|women|child|children|baby|boy|girl|face|figure|portrait|hand|animal|bird|horse|camel|sheep|lamb|lion|fish|dove|cow|dog|cat|angel|saint|prophet|crowd|silhouette|statue)\b"


def g_pictured(p, i):
    c, x, s = p.get(i, "picture.json"), p.get(i, "item.json", {}), p.profile["pictures"]
    if not c:
        return ["picture.json is missing"]
    bad = []
    f = p.dir / c.get("file", "")
    if not c.get("file") or not f.is_file():
        return ["the picture file is missing"]
    if c.get("sha256") != file_sha(f):
        bad.append("the picture changed after it was checked")
    say = lambda w: re.sub(r"s$", "", str(w).lower().strip())
    shown = {say(w) for w in c.get("shows", [])} | {say(w) for k in c.get("checks", []) for w in k.get("shows", [])}
    words = " ".join(sorted(shown))
    if not c.get("shows"):
        bad.append("picture.json does not list what the picture shows")
    never = {w for w in s["never_show"] if re.search(rf"\b{re.escape(say(w))}s?\b", words)}
    if never:
        bad.append("this tradition does not show: " + ", ".join(sorted(never)))
    if s["mode"] in ("no_living_beings", "text_only") and re.search(LIVING, words):
        bad.append("only writing, patterns, buildings and landscape are allowed")
    if s["mode"] == "text_only" and shown - {"writing", "calligraphy", "pattern", "border", "colour"}:
        bad.append("only writing and pattern are allowed")
    if s["mode"] == "figures" and c.get("figure") not in (x.get("figure"), "neutral"):
        bad.append(f"this is a picture of {c.get('figure')}, not of {x.get('figure')}")
    if c.get("made_by_ai") is None:
        bad.append("say whether AI made the picture")
    ok = [k for k in c.get("checks", []) if k.get("sha256") == c.get("sha256") and k.get("checker") != c.get("maker")]
    ok = list({k["checker"]: k for k in ok}.values())
    if s["mode"] != "figures" and any(k.get("living_beings") for k in ok):
        bad.append("the checker saw a living being")
    if s["mode"] == "figures" and any(k.get("right_figure") is not True for k in ok):
        bad.append(f"the checker did not confirm that this is {x.get('figure')}")
    if len(ok) < s["independent_checks"]:
        bad.append(f"{len(ok)} independent check(s) of this exact picture; {s['independent_checks']} needed")
    if any(not k.get("shows") for k in ok):
        bad.append("the checker did not write down what the picture shows")
    bad += [f"{k['checker']} failed it: {'; '.join(k.get('errors', []))[:200]}" for k in ok if k.get("verdict") != "PASS"]
    return bad


def _probe(f):
    exe = shutil.which("ffprobe")
    if not exe:
        raise SystemExit("ffprobe is needed for this check. Install ffmpeg.")
    r = subprocess.run([exe, "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration", "-of", "default=nw=1", str(f)], capture_output=True, text=True)
    d = dict(q.split("=", 1) for q in r.stdout.splitlines() if "=" in q)
    return {"seconds": float(d.get("duration") or 0), "width": int(d.get("width") or 0), "height": int(d.get("height") or 0), "sound": "codec_type=audio" in r.stdout}


def g_voiced(p, i):
    v, t, s = p.get(i, "voice.json"), p.get(i, "text.json", {}), p.profile["recitation"]
    if s["mode"] == "none" or skipped(p, i, "voiced"):
        return []
    if not v:
        return ["voice.json is missing"]
    bad = []
    if s["mode"] == "human_only" and v.get("kind") != "human":
        bad.append("this tradition's setting allows only a human reciter for the sacred text")
    if v.get("kind") == "human" and not (v.get("reciter") and v.get("licence")):
        bad.append("name the reciter and the permission or licence")
    if v.get("kind") == "synthetic" and (not p.settings.get("approved_voice") or v.get("voice") != p.settings["approved_voice"]):
        bad.append("this is not the approved voice; one approved voice is used for everything")
    if len(v.get("units", [])) != len(t.get("units", [])):
        bad.append(f"{len(v.get('units', []))} recordings for {len(t.get('units', []))} parts")
    for u, q in zip(v.get("units", []), t.get("units", [])):
        f = p.path(i, u.get("file", "?"))
        if not f.is_file():
            bad.append(f"part {q['n']}: sound file missing")
        elif u.get("text_sha") != sha(q["text"]):
            bad.append(f"part {q['n']}: the recording is of a different text")
        elif u.get("sha256") != file_sha(f):
            bad.append(f"part {q['n']}: the sound file was replaced; take the recordings in again")
        elif not _probe(f)["sound"] or _probe(f)["seconds"] < .3:
            bad.append(f"part {q['n']}: the recording is empty")
    if v.get("music") is None:
        bad.append("say whether there is music under the recitation")
    if v.get("music") and not s["music_with_sacred_text"]:
        bad.append("music under the sacred text is off for this tradition")
    return bad


def g_filmed(p, i):
    s, x, bad = p.profile["films"], p.get(i, "item.json", {}), []
    if not s["make"] or skipped(p, i, "filmed"):
        return []
    f = p.get(i, "film.json")
    if not f:
        return ["film.json is missing"]
    if f.get("made_from") != inputs(p, i):
        bad.append("the text, meaning, picture or voice changed after the film was made")
    for k in f.get("files", []):
        q = p.path(i, k["file"])
        if not q.is_file():
            bad.append(f"{k['file']} is missing")
            continue
        d = _probe(q)
        if not d["width"] or d["seconds"] <= 0:
            bad.append(f"{k['file']} has no moving picture")
            continue
        tall = d["height"] > d["width"]
        limit = s["short_max_seconds"] if tall else s["long_max_seconds"]
        if d["seconds"] > limit and not (not tall and x.get("kind") in s["any_length_kinds"]):
            bad.append(f"{k['file']} is {d['seconds']:.0f}s; the limit is {limit}s")
        if not d["sound"] and p.profile["recitation"]["mode"] != "none":
            bad.append(f"{k['file']} has no sound")
    return bad or ([] if f.get("files") else ["no film files"])


def inputs(p, i):
    """A fingerprint of everything a film or book is made from."""
    x = p.get(i, "item.json", {})
    parts = [str([x.get(k) for k in ("title", "reference", "grading", "kind")])] + [str(p.get(i, n)) for n in ("text.json", "meaning.json", "voice.json")]
    c = p.get(i, "picture.json") or {}
    return sha("|".join(parts + [c.get("sha256", "")]))


def g_booked(p, i):
    b = p.get(i, "book.json")
    if not p.profile["books"]["make"]:
        return []
    if not b:
        return ["book.json is missing"]
    f, bad = p.path(i, b.get("file", "?")), []
    if not f.is_file():
        return ["the book file is missing"]
    if b.get("made_from") != inputs(p, i):
        bad.append("something changed after the book was made")
    h = f.read_text(encoding="utf-8")
    body = {m[1]: m[2] for m in re.finditer(r'<section[^>]*data-part="([\w-]+)"[^>]*>(.*?)</section>', h, re.S)}
    lost = [part for part in p.profile["books"]["parts"] if len(re.sub(r"<[^>]+>|\s", "", body.get(part, ""))) < 3]
    if lost:
        bad.append("the book lacks: " + ", ".join(lost))
    import html as H
    plain = H.unescape(h)
    if any(u["text"] not in plain for u in p.get(i, "text.json", {}).get("units", [])):
        bad.append("the book does not hold the whole text")
    if "<img" not in body.get("cover", "<img"):
        bad.append("the cover has no painting")
    if "object-fit:cover" in h.replace(" ", "") or "writing-mode:vertical" in h.replace(" ", ""):
        bad.append("a painting is cropped or words run sideways")
    return bad


def g_shared(p, i):
    s = p.get(i, "shared.json") or {}
    need = [d["name"] for d in p.settings.get("destinations", []) if d.get("first")]
    return _places(p, i, s, need)


def _places(p, i, s, need):
    bad = [f"not on {n} yet" for n in need if not (s.get(n) or {}).get("url")]
    bad += [f"{n}: the link did not open for a visitor who is not signed in" for n in need if (s.get(n) or {}).get("url") and not s[n].get("opened")]
    return bad + [f"{n} still shows an older copy" for n in need if (s.get(n) or {}).get("url") and s[n].get("made_from") != inputs(p, i)]


def skipped(p, i, st):
    """One item may go without sound or film when a person agreed, for example a chant no reciter can do."""
    return st in ("voiced", "filmed") and bool((p.get(i, "item.json", {}).get("skip") or {}).get(st)) and p.approved(f"skip {st}", i)


def release(p, i):
    """Everything that must be true before anybody outside sees the item. Run it before uploading."""
    bad = [f"{st}: {q}" for st in STAGES[:-2] for q in GATES[st](p, i)]
    for need in p.profile["people"]["approve_before_publishing"]:
        if need == "voice" and (p.profile["recitation"]["mode"] == "none" or skipped(p, i, "voiced")):
            continue
        if not p.approved(need, i):
            bad.append(f"no person has approved: {need}")
    if p.profile["people"]["community_questions"] and not p.approved("community"):
        bad.append("nobody of the community has answered the questions in set-up-tradition (approve community --who NAME --role ROLE)")
    return bad


def g_published(p, i):
    bad = release(p, i)
    s = p.get(i, "shared.json") or {}
    need = [d["name"] for d in p.settings.get("destinations", [])]
    return bad + _places(p, i, s, need)


GATES = {k: globals()["g_" + k] for k in STAGES}


def status(p, i):
    """(last stage passed, first stage not passed, its problems)"""
    last = None
    for st in STAGES:
        bad = GATES[st](p, i)
        if bad:
            return last, st, bad
        last = st
    return last, None, []
