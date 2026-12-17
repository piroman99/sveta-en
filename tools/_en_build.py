#!/usr/bin/env python3
"""Build an English story folder for the sveta-en site.

    python3 tools/_en_build.py ordinary_day | weekend | stayed | all

Takes the engine and every asset (16:9 frames, music, sfx) from the Russian
build it was translated from — no new generation, 0 ₽ — translates the engine
UI strings with _work/ui_strings.json, writes content.js from
assets/script_<story>.en.txt and stamps ?v=<ver> into index.html.

There is no English voice-over yet: pages carry no `vo`, so the voice button
is simply idle.
"""
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # novella/sveta_en
NOV = ROOT.parent                       # novella
WS = NOV.parent
sys.path.insert(0, str(NOV / "sveta_stories" / "tools"))
sys.path.insert(0, str(NOV))
import _build as ru_build               # noqa: E402  (parse_script, CREDITS)
import _vn_cache as cache               # noqa: E402

UI = json.loads((ROOT / "_work" / "ui_strings.json").read_text(encoding="utf-8"))
UI_SORTED = sorted(UI.items(), key=lambda kv: -len(kv[0]))
CYR = re.compile(r"[А-Яа-яЁё]")

EN_TEXT_CREDIT = {
    "h": "English text",
    "rows": ["Translation|anthropic/claude-opus-4.8",
             "Editing|google/gemini-4-carbon"],
    "notes": ["Both models via PlusVibe; the voice-over of the Russian "
              "original is not included"],
}
LICENSE_CREDIT = {"h": "License", "rows": ["MIT"],
                  "notes": ["© 2026 Ivan S. Karpoukhin"]}
THANKS_CREDIT = {"h": "Thanks", "rows": ["Ekaterina Senina · Pyotr Palamarchuk"],
                 "notes": ["Watched and gave useful advice"]}
ENGINE_CREDIT = {"h": "Built with", "rows": ["Engine|“Zaryanka” · web novel"]}


def credits_day():
    return [
        {"h": "Made by", "rows": ["Ivan Karpoukhin · piroman99", "nanobot 🐈"],
         "notes": ["Frame selection and decisions — Ivan; text, frames and build — nanobot"]},
        THANKS_CREDIT,
        {"h": "Frames and music",
         "rows": ["Illustrations|gpt-image-2", "Theme|lyria-3-5"],
         "notes": ["Frames 16:9 from data/frames.json prompts; one theme for the whole novella"]},
        EN_TEXT_CREDIT,
        dict(ENGINE_CREDIT, notes=["Moscow, October 1996. All characters are fictional."]),
        LICENSE_CREDIT,
    ]


def credits_weekend():
    return [
        {"h": "Made by", "rows": ["Ivan Karpoukhin · piroman99", "nanobot 🐈"],
         "notes": ["Story, edits and frame selection — Ivan; text, frames and build — nanobot"]},
        THANKS_CREDIT,
        {"h": "Frames, voices and music",
         "rows": ["Illustrations|gpt-image-2", "Voices|gemini-3.8-flash-tts",
                  "Themes “Day Off” and “Weekday”|lyria-3-5"],
         "notes": ["Frames 16:9 from data/frames.json prompts; four voices in the Russian "
                   "original, voiced page by page"]},
        EN_TEXT_CREDIT,
        dict(ENGINE_CREDIT, notes=["Moscow, October 1996. All characters are fictional."]),
        LICENSE_CREDIT,
    ]


def credits_stayed():
    return [
        {"h": "Made by", "rows": ["Ivan Karpoukhin · piroman99", "nanobot 🐈"],
         "notes": ["Story, edits and frame selection — Ivan; text, frames, voices and build — nanobot"]},
        THANKS_CREDIT,
        {"h": "Frames", "rows": ["Illustrations|gpt-image-2"],
         "notes": ["Frames 16:9 from data/frames.json prompts; no painted-over or collaged frames"]},
        {"h": "Voices of the Russian original",
         "rows": ["Narration and characters|gemini-3.8-flash-tts",
                  "Doctors and nurses|elevenlabs-v4-tts"],
         "notes": ["Seventeen voices, voiced page by page"]},
        {"h": "Music and sounds",
         "rows": ["“Day Off”, “Weekday”, “After — Empty”|lyria-3-5",
                  "“After — Life” and the teaser music|suno v6",
                  "Scene sounds|elevenlabs-sound-effects-v3"],
         "notes": ["Five themes for two endings; shots, misfire, siren and monitor beep are "
                   "separate files"]},
        EN_TEXT_CREDIT,
        dict(ENGINE_CREDIT, notes=["Moscow, November 1996. All characters are fictional."]),
        LICENSE_CREDIT,
    ]


STORIES = {
    "ordinary_day": {
        "script": "assets/script_ordinary_day.en.txt",
        "out": "ordinary-day",
        "ru": NOV / "sveta" / "vn",
        "story": "en_day",
        "title": "An Ordinary Day of Sveta",
        "episode": "",
        "end": "",
        "end_kicker": "",
        "byline": "Moscow, 1996",
        "credits": credits_day,
        "cr_music": None,
        "teaser": "_work/teasers/teaser_day_en.mp4",
        "tab": "An Ordinary Day of Sveta — Sveta Stories",
    },
    "weekend": {
        "script": "assets/script_weekend.en.txt",
        "out": "weekend",
        "ru": NOV / "sveta_stories" / "vn",
        "story": "en_weekend",
        "title": "How Sveta Spent Her Day Off",
        "episode": "and What Came of It",
        "end": "",
        "end_kicker": "",
        "byline": "Moscow, 1996",
        "credits": credits_weekend,
        "cr_music": None,
        "teaser": "_work/teasers/teaser_weekend_en.mp4",
        "tab": "How Sveta Spent Her Day Off and What Came of It — Sveta Stories",
    },
    "stayed": {
        "script": "assets/script_stayed.en.txt",
        "out": "stayed",
        "ru": NOV / "sveta_stories" / "vn2",
        "story": "en_stayed",
        "title": "How Sveta Stayed",
        "episode": "November 1996",
        "end": "End of Episode Two",
        "end_kicker": "End of Episode Two",
        "byline": "Moscow, 1996",
        "credits": credits_stayed,
        "cr_music": "stories_teaser_cue_a_0.mp3",
        "teaser": "_work/teasers/teaser_stayed_en.mp4",
        "tab": "How Sveta Stayed — Sveta Stories",
    },
}

ENGINE = ["app.js", "style.css", "index.html", "sw.js", "age.js", "age.css"]
ENGINE_IMG = ["img/logo.png"]


def translate_ui(text):
    for ru, en in UI_SORTED:
        if ru in text:
            text = text.replace(ru, en)
    return text


def cyr_strings(js):
    out = []
    for line in js.splitlines():
        s = line
        for m in re.finditer(r'"([^"\n]*)"|\'([^\'\n]*)\'', s):
            lit = m.group(1) or m.group(2) or ""
            if CYR.search(lit):
                out.append(lit)
    return out


def cyr_html(html):
    body = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    out = []
    for m in re.finditer(r">([^<>]+)<", body):
        if CYR.search(m.group(1)):
            out.append(m.group(1).strip())
    for m in re.finditer(r'\b(?:title|placeholder|aria-label|alt|content)="([^"]+)"', body):
        if CYR.search(m.group(1)):
            out.append(m.group(1).strip())
    return out


def copy_file(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or src.stat().st_mtime > dst.stat().st_mtime or src.stat().st_size != dst.stat().st_size:
        shutil.copy2(src, dst)


def _md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def copy_voice(src, dst):
    """Копировать по СОДЕРЖИМОМУ, не по mtime: подмена mp3 старым файлом
    с более новым mtime уже давала чужую озвучку в русской сборке."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not (dst.exists() and dst.stat().st_size == src.stat().st_size
            and _md5(dst) == _md5(src)):
        shutil.copy2(src, dst)


def ensure_teaser(cfg, out_dir):
    """_work/teasers/teaser_<story>_en.mp4 -> <out>/media/teaser.mp4.

    English rebuild of the Russian in-game teaser: same plan, same frames, same
    music, only the title card is English (no voice in a teaser). Returns the
    path for content.js D.avm. If the source clip is missing but the committed
    copy is already in the build, it still counts — a rebuild from a fresh
    clone keeps the button.
    """
    dst = out_dir / "media" / "teaser.mp4"
    src = ROOT / cfg["teaser"] if cfg.get("teaser") else None
    if src and src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not (dst.exists() and dst.stat().st_size == src.stat().st_size
                and _md5(dst) == _md5(src)):
            shutil.copy2(src, dst)
    if dst.exists():
        print("  \u0442\u0438\u0437\u0435\u0440 media/teaser.mp4 %.2f \u041c\u0411"
              % (dst.stat().st_size / 1048576.0))
        return "media/teaser.mp4"
    print("  \u0442\u0438\u0437\u0435\u0440 \u2014 \u043d\u0435\u0442 \u0444\u0430\u0439\u043b\u0430, \u043a\u043d\u043e\u043f\u043a\u0438 \u0441\u043a\u0440\u044b\u0442\u044b")
    return ""


ENGINE_DIR = NOV / "sveta_stories" / "vn"   # один движок на все три истории


def install_engine(cfg, out_dir):
    ru = ENGINE_DIR
    for rel in ENGINE:
        copy_file(ru / rel, out_dir / rel)
    for rel in ENGINE_IMG:
        copy_file(ru / rel, out_dir / rel)
    fonts = ru / "fonts"
    if fonts.is_dir():
        for f in sorted(fonts.iterdir()):
            if f.is_file():
                copy_file(f, out_dir / "fonts" / f.name)

    # app.js / age.js / index.html: UI strings -> English
    for name in ("app.js", "age.js"):
        p = out_dir / name
        txt = translate_ui(p.read_text(encoding="utf-8"))
        if name == "age.js":
            txt = txt.replace("    sveta: NOTE,\n    stories: NOTE,\n    stories_vn2:",
                              "    en_day: NOTE,\n    en_weekend: NOTE,\n    en_stayed:")
            txt = txt.replace("'sveta.age.v1'", "'sveta.age.en.v1'")
            if "en_day: NOTE" not in txt:
                sys.exit("age.js: блок NOTES не переписан")
        left = cyr_strings(txt)
        if left:
            print("  ВНИМАНИЕ %s: остались русские строки (%d): %s"
                  % (name, len(left), left[:6]))
        p.write_text(txt, encoding="utf-8")

    idx = out_dir / "index.html"
    html = translate_ui(idx.read_text(encoding="utf-8"))
    html = html.replace('<html lang="ru">', '<html lang="en">')
    html = re.sub(r"<title>.*?</title>", "<title>%s</title>" % cfg["tab"], html, count=1, flags=re.S)
    # Выход из истории к выбору истории: на витрине сайта три рассказа, а из
    # самой игры вернуться было некуда (Иван 2026-12-17: «единственное, что ты
    # не сделал, — выхода из игры к выбору истории»). Корень сайта = ../index.html.
    if 'id="back-stories"' not in html:
        back = ('<a class="ghost back-link" id="%s" href="../index.html">'
                '&#8249; All stories</a>')
        html = re.sub(r'(<button id="toc-open"[^>]*>[^<]*</button>)',
                      lambda m: m.group(1) + '\n        ' + back % 'back-stories',
                      html, count=1)
        html = re.sub(r'(<button id="e-credits"[^>]*>[^<]*</button>)',
                      lambda m: m.group(1) + '\n          ' + back % 'e-back',
                      html, count=1)
    if 'a.ghost.back-link' not in html:
        html = html.replace('</head>', '''<style>
/* "ghost" link styled like a ghost button (button{} does not cover <a>) */
a.ghost.back-link{display:inline-block; text-decoration:none; white-space:nowrap;
  margin-top:.9em; padding:.7em 2.4em; border-radius:999px;
  font-family:inherit; font-size:clamp(15px,2.2vmin,22px); letter-spacing:.04em}
#end a.ghost.back-link{margin-top:0}
@media (max-aspect-ratio:1/1){a.ghost.back-link{padding:.45em 1.7em}}
</style>
</head>''', 1)
    left = cyr_html(html)
    if left:
        print("  ВНИМАНИЕ index.html: остались русские строки: %s" % left[:6])
    idx.write_text(html, encoding="utf-8")


def build(story):
    cfg = STORIES[story]
    out_dir = ROOT / cfg["out"]
    ru = cfg["ru"]
    out_dir.mkdir(parents=True, exist_ok=True)
    print("== %s -> %s/ (RU: %s)" % (story, cfg["out"], ru.relative_to(WS)))
    script = ROOT / cfg["script"]
    nodes, music, meta = ru_build.parse_script(str(script))
    install_engine(cfg, out_dir)

    # --- English voice-over (optional): _work/vo_manifest_<story>.json +
    #     _work/vo_mp3_<story>/. Pages whose every segment is recorded get
    #     "vo"/"vwho"; any missing segment leaves the page silent.
    vo_man, vo_plan, vo_mp3 = {}, {}, ROOT / "_work" / ("vo_mp3_" + story)
    vman_p = ROOT / "_work" / ("vo_manifest_" + story + ".json")
    vplan_p = ROOT / "_work" / ("vo_plan_" + story + ".json")
    if vman_p.exists() and vplan_p.exists():
        vo_man = json.loads(vman_p.read_text(encoding="utf-8"))
        pl = json.loads(vplan_p.read_text(encoding="utf-8"))
        for rec in pl["pages"]:
            vo_plan[(rec["node"], rec["p"])] = rec["segs"]

    # --- music: key -> audio/<file>, файлы берём из русской сборки
    music_map = {}
    for key, fname in music:
        src = ru / "audio" / fname
        if not src.exists():
            sys.exit("нет файла %s" % src)
        copy_file(src, out_dir / "audio" / fname)
        music_map[key] = "audio/" + fname
    if cfg["cr_music"]:
        src = ru / "audio" / cfg["cr_music"]
        if src.exists():
            copy_file(src, out_dir / "audio" / cfg["cr_music"])
            music_map["cr"] = "audio/" + cfg["cr_music"]
    music_key = list(music_map)[0] if music_map else None

    # --- frames
    def frame(name):
        src = ru / "img" / (name + ".webp")
        if not src.exists():
            sys.exit("нет кадра %s в %s" % (name, ru))
        copy_file(src, out_dir / "img" / (name + ".webp"))
        return "img/%s.webp" % name

    out_nodes, chapters, total = [], [], 0
    vo_sigs, vo_pages, vo_segments = [], 0, 0
    targets = set(o["node"] for nd in nodes for o in nd.get("fork", []))
    for nd in nodes:
        bg = frame(nd["bg"])
        pages = []
        prev_music = nd.get("music") or music_key
        for pi, page in enumerate(nd["pages"]):
            o = {"tx": page["tx"]}
            if page.get("fx"):
                o["fx"] = page["fx"]
            pm = page.get("music") or prev_music
            if pm != prev_music:
                o["music"] = pm
                prev_music = pm
            if page.get("sfx"):
                key = page["sfx"]
                src = ru / "audio" / "sfx" / (key + ".mp3")
                if not src.exists():
                    sys.exit("нет звука %s в %s" % (key, ru))
                copy_file(src, out_dir / "audio" / "sfx" / (key + ".mp3"))
                o["sfx"] = "audio/sfx/%s.mp3" % key
                if page.get("sfx_duck") is not None:
                    o["sfxDuck"] = round(float(page["sfx_duck"]), 3)
            if page.get("bg"):
                o["bg"] = frame(page["bg"])
            segs = vo_plan.get((nd["id"], pi)) if vo_man else None
            if segs:
                files, who, sig = [], [], []
                ok = True
                for k, seg in enumerate(segs):
                    key = "%s_%02d_%d" % (nd["id"], pi, k)
                    src = vo_mp3 / (key + "_0.mp3")
                    if not vo_man.get(key) or not src.exists():
                        ok = False
                        break
                    dst = out_dir / "audio" / "vo" / (key + ".mp3")
                    copy_voice(src, dst)
                    files.append("audio/vo/%s.mp3" % key)
                    who.append(seg["role"])
                    sig.append("%s:%s" % (key, _md5(dst)[:8]))
                if ok:
                    o["vo"] = files[0] if len(files) == 1 else files
                    o["vwho"] = who[0] if len(who) == 1 else who
                    vo_sigs.append((nd["id"], pi, ",".join(sig)))
                    vo_pages += 1
                    vo_segments += len(files)
            pages.append(o)
        total += len(pages)
        rec = {"id": nd["id"], "t": "scene", "label": nd["label"],
               "music": nd.get("music") or music_key, "bg": bg, "pages": pages}
        if nd.get("fork"):
            rec["fork"] = nd["fork"]
        out_nodes.append(rec)
        if nd["id"] not in targets:
            chapters.append({"t": nd["label"], "items": [[nd["id"], ""]]})

    # voVer — кеш-бастинг URL озвучки: в хеш идёт md5 самого mp3, иначе после
    # переозвучки имя файла то же и браузер играет старый файл.
    vo_ver = 0
    if vo_sigs:
        h = hashlib.md5()
        for key in sorted(vo_sigs):
            h.update(("%s|%s|%s" % key).encode("utf-8"))
        vo_ver = int(h.hexdigest()[:8], 16)
        print("  озвучка: %d страниц / %d сегментов, voVer %d"
              % (vo_pages, vo_segments, vo_ver))
    elif vo_man:
        print("  \u0412\u041d\u0418\u041c\u0410\u041d\u0418\u0415 озвучка: ни одной полной страницы")

    teaser = ensure_teaser(cfg, out_dir)

    data = {
        "title": meta.get("title") or cfg["title"],
        "story": cfg["story"],
        "episode": meta.get("episode", cfg["episode"]),
        "endKicker": meta.get("end", cfg["end_kicker"]),
        "byline": cfg["byline"],
        "credits": cfg["credits"](),
        "crMusic": "cr" if cfg["cr_music"] and "cr" in music_map else "",
        "voVer": vo_ver,
        "avm": teaser,
        "music": music_map,
        "chars": {},
        "chapters": chapters,
        "nodes": out_nodes,
        "qr": "",
        "qrUrl": "",
        "qrNote": "",
    }
    body = json.dumps(data, ensure_ascii=False, indent=1)
    ver = cache.build_ver(str(out_dir), data, body)
    data["ver"] = ver
    body = json.dumps(data, ensure_ascii=False, indent=1)
    (out_dir / "content.js").write_text(
        "// Generated by tools/_en_build.py — do not edit by hand.\nwindow.VN = "
        + body + ";\n", encoding="utf-8")
    cache.stamp_index(str(out_dir), ver)
    print("  content.js: %d узлов / %d страниц, ver %s, музыка %s"
          % (len(out_nodes), total, ver, ", ".join(music_map) or "—"))
    for nd in out_nodes:
        print("    %-10s %-24s %3d стр." % (nd["id"], nd["label"], len(nd["pages"])))


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    todo = list(STORIES) if arg == "all" else [arg]
    for s in todo:
        if s not in STORIES:
            sys.exit("неизвестная история: %s" % s)
        build(s)


if __name__ == "__main__":
    main()
