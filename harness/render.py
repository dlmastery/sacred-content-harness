"""Books and film cards are drawn by the browser, so every script in the world is shaped correctly."""
import html, os, shutil, subprocess, tempfile
from .gates import inputs, _probe
from .store import write

e = html.escape


def chrome():
    exe = os.environ.get("CHROME") or next((c for c in ("google-chrome", "chromium", "chromium-browser", "chrome") if shutil.which(c)), None)
    if not exe:
        raise SystemExit("Chrome or Chromium is needed. Install it, or set CHROME=/path/to/it")
    return exe


def css(p):
    k = p.profile["look"]
    return f""":root{{--ink:{k['ink']};--paper:{k['paper']};--accent:{k['accent']};--glow:{k['glow']};--night:{k['night']}}}
*{{box-sizing:border-box}}body{{margin:0;font:19px/1.65 {k['title_font']}}}h1,h2{{font-family:{k['title_font']};line-height:1.2;text-wrap:balance}}.sacred{{font-family:{k['script_font']};direction:{k['direction']};unicode-bidi:isolate}}img{{max-width:100%;object-fit:contain}}"""


def picture_tag(p, i, depth, cls="art"):
    c = p.get(i, "picture.json") or {}
    if not c.get("file"):
        return ""
    alt = "Painting: " + ", ".join(c.get("shows", []))
    return f'<img class="{cls}" src="{depth}{e(c["file"])}" alt="{e(alt)}">'


def book(p, i):
    """One idea to a page, the painting whole, always light paper, and it prints."""
    x, t, m, f = p.get(i, "item.json"), p.get(i, "text.json"), p.get(i, "meaning.json"), p.profile
    langs = p.settings.get("languages") or f["meaning"]["languages"]
    title = x["title"] if isinstance(x["title"], str) else x["title"].get(langs[0]) or next(iter(x["title"].values()))
    note = "" if m.get("editions") is None else " ".join(f"{e(v['name'])}, {e(v['licence'])}." for v in m["editions"].values())
    pages = [f'<section class="page cover" data-part="cover">{picture_tag(p, i, "../../")}<h1>{e(title)}</h1><p>{e(x.get("reference", ""))}</p></section>']
    pages.append('<section class="page" data-part="text"><h2>The text</h2>' + "".join(f'<p class="sacred big" id="u{u["n"]}">{e(u["text"])}</p>' for u in t["units"]) + "</section>")
    if "words" in f["books"]["parts"]:
        w = [(u["n"], q) for u in m["units"] for q in u.get("words", [])]
        pages.append('<section class="page" data-part="words"><h2>Word by word</h2><dl>' + ("".join(f'<dt class="sacred">{e(q["word"])}</dt><dd>{e(q["meaning"])}</dd>' for _, q in w) or "") + "</dl></section>")
    pages.append('<section class="page" data-part="meaning"><h2>The meaning</h2>' + "".join(f'<div class="unit"><p class="sacred">{e(q["text"])}</p>' + "".join(f'<p lang="{g}">{e(u["meaning"][g])}</p>' for g in langs) + "</div>" for u, q in zip(m["units"], t["units"])) + f'<p class="small">{note}</p></section>')
    pages.append('<section class="page" data-part="practice"><h2>Learn it by heart</h2><p>Cover one line, say it, then look.</p>' + "".join(f'<details><summary>Line {u["n"]}</summary><p class="sacred big">{e(u["text"])}</p></details>' for u in t["units"]) + "</section>")
    src = "".join(f'<li><a href="{e(s["url"])}">{e(s.get("edition") or s["url"].split("/")[2])}</a>, read {s["opened"]}{". " + e(s["licence"]) if s.get("licence") else ""}</li>' for s in t["sources"])
    ai = " The painting was made with AI and checked by a second reviewer." if (p.get(i, "picture.json") or {}).get("made_by_ai") else ""
    pages.append(f'<section class="page" data-part="source"><h2>Where this comes from</h2><ul>{src}</ul><p>{e(x.get("grading", ""))}{ai}</p></section>')
    doc = f"""<!doctype html><html lang="{langs[0]}"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{e(title)}</title><style>{css(p)}
html{{color-scheme:light;background:var(--night)}}main{{max-width:820px;margin:0 auto;padding:24px 16px}}.page{{background:var(--paper);color:var(--ink);padding:clamp(24px,6vw,64px);margin:0 0 24px;border-radius:6px;box-shadow:0 0 0 2px var(--glow),0 14px 40px #0006}}.page h1,.page h2{{color:var(--accent);text-align:center}}.cover{{text-align:center}}.art{{display:block;margin:0 auto 20px;max-height:74vh;border:6px double var(--glow)}}.big{{font-size:1.4em;text-align:center}}.unit{{margin:0 0 26px;padding:0 0 20px;border-bottom:1px solid #0002}}.small{{font-size:.85em}}dt{{font-size:1.2em;color:var(--accent)}}a{{color:var(--accent)}}summary{{min-height:44px;padding:8px 0;cursor:pointer}}
@media print{{html{{background:none}}.page{{box-shadow:none;break-after:page;margin:0}}}}</style><main>{''.join(pages)}</main></html>"""
    out = p.path(i, "book.html")
    out.write_text(doc, encoding="utf-8")
    write(p.path(i, "book.json"), dict(file="book.html", made_from=inputs(p, i)))
    return out


def shot(page, png, w, h):
    subprocess.run([chrome(), "--headless=new", "--hide-scrollbars", "--no-first-run", "--force-device-scale-factor=1", "--virtual-time-budget=1500", f"--window-size={w},{h}", f"--screenshot={png}", page.as_uri()], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    if not png.exists():
        raise SystemExit("the browser made no picture of the card")


def encoder():
    """The graphics chip's encoder when it really works (about a seventh of the heat), otherwise the normal one."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=size=256x256:duration=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
    return ["-c:v", "h264_nvenc", "-cq", "21"] if r.returncode == 0 else ["-c:v", "libx264", "-crf", "20", "-preset", "medium"]


def film(p, i):
    """A card for each part, shown while it is recited, with its meaning. Up to the short limit it is tall, otherwise wide."""
    x, t, m, v, f = p.get(i, "item.json"), p.get(i, "text.json"), p.get(i, "meaning.json"), p.get(i, "voice.json"), p.profile
    langs = (p.settings.get("languages") or f["meaning"]["languages"])[:2]
    title = x["title"] if isinstance(x["title"], str) else x["title"].get(langs[0]) or next(iter(x["title"].values()))
    silent = f["recitation"]["mode"] == "none"
    secs = [max(4.0, len(u["text"]) / 9) for u in t["units"]] if silent else [_probe(p.path(i, u["file"]))["seconds"] + 1.2 for u in v["units"]]
    total = sum(secs) + 3
    tall = total <= f["films"]["short_max_seconds"]
    w, h = (1080, 1920) if tall else (1920, 1080)
    if total > (f["films"]["short_max_seconds"] if tall else f["films"]["long_max_seconds"]) and x["kind"] not in f["films"]["any_length_kinds"]:
        raise SystemExit(f"{total / 60:.0f} minutes is over the limit; this item needs the owner's exception")
    with tempfile.TemporaryDirectory(dir=p.path(i)) as tmp:
        from pathlib import Path
        tmp, parts = Path(tmp), []
        art = picture_tag(p, i, p.dir.as_uri() + "/")

        def card(n, inside):
            page = tmp / f"{n}.html"
            page.write_text(f"""<!doctype html><meta charset="utf-8"><style>{css(p)}html,body{{height:100%;background:var(--night);color:#fff}}body{{display:grid;{'grid-template-rows:50% 50%' if tall else 'grid-template-columns:44% 56%'};overflow:hidden}}.art{{width:100%;height:100%;object-fit:contain;padding:36px}}.w{{padding:{'10px 70px 90px' if tall else '60px 90px 60px 30px'};display:flex;flex-direction:column;justify-content:center;text-align:center;gap:22px;min-height:0}}.t{{color:var(--glow);font-size:34px}}.s{{font-size:64px;line-height:1.5}}.m{{font-size:38px;line-height:1.5;color:#ffeccc}}</style>{art or '<div></div>'}<div class="w">{inside}</div><script>const w=document.querySelector('.w');let k=1;while(k>.3&&[...w.children].reduce((a,b)=>a+b.offsetHeight+22,0)>w.clientHeight-20){{k-=.04;w.querySelectorAll('.s').forEach(e=>e.style.fontSize=64*k+'px');w.querySelectorAll('.m').forEach(e=>e.style.fontSize=38*k+'px')}}</script>""", encoding="utf-8")
            shot(page, tmp / f"{n}.png", w, h)

        card(0, f'<div class="s">{e(title)}</div><div class="t">{e(x.get("reference", ""))}</div>')
        for n, (u, q) in enumerate(zip(t["units"], m["units"]), 1):
            card(n, f'<div class="t">{e(title)} · {n} / {len(t["units"])}</div><div class="s sacred">{e(u["text"])}</div>' + "".join(f'<div class="m" lang="{g}">{e(q["meaning"][g])}</div>' for g in langs))
        for n, s in enumerate([3.0] + secs):
            parts.append(f"file '{n}.png'\nduration {s:.3f}\n")
        (tmp / "list.txt").write_text("".join(parts) + f"file '{len(secs)}.png'\n")
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt"]
        if silent:
            cmd += ["-t", f"{total:.3f}"]
        else:
            for u in v["units"]:
                cmd += ["-i", str(p.path(i, u["file"]))]
            k = len(secs)
            cmd += ["-filter_complex", "".join(f"[{n + 1}:a]aresample=48000,aformat=channel_layouts=stereo,apad=whole_dur={s:.3f},atrim=0:{s:.3f}[a{n}];" for n, s in enumerate(secs)) + "".join(f"[a{n}]" for n in range(k)) + f"concat=n={k}:v=0:a=1,adelay=3000:all=1,loudnorm=I=-16:TP=-1.5[a]", "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "160k", "-t", f"{total:.3f}"]
        out = p.path(i, "tall.mp4" if tall else "wide.mp4")
        subprocess.run(cmd + encoder() + ["-r", "30", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-f", "mp4", str(out) + ".part"], cwd=tmp, check=True)
        os.replace(str(out) + ".part", out)
    write(p.path(i, "film.json"), dict(made_from=inputs(p, i), seconds=round(total, 1), files=[dict(file=out.name)]))
    return out
