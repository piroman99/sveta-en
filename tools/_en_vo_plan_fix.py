"""One-off: align the EN VO plans with Ivan's cast letter (2026-12-17).

- ark -> Iapetus (Alnilam is the narrator now; two roles must not share a voice)
- sveta_narr -> Sulafat, kostya_narr -> Rasalgethi (same voice as the young role,
  older style — exactly how the RU line aged them: Despina/Charon + older style)
- elevenlabs opts.language_code ru -> en (the text is English)
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "_work")

OLD_SVETA = ("Woman in her forties remembering herself at eighteen: softer, slower "
             "than the young voice, warm but restrained, no self-pity.")
OLD_KOSTYA = "Man in his forties telling his own life aloud: level, dry, unhurried."

for story in ("ordinary_day", "stayed"):
    p = os.path.join(WORK, "vo_plan_%s.json" % story)
    d = json.load(open(p, encoding="utf-8"))
    v = d["voices"]
    changed = []
    if "ark" in v and v["ark"].get("voice") == "Alnilam":
        v["ark"]["voice"] = "Iapetus"
        changed.append("ark->Iapetus")
    if "sveta_narr" in v:
        v["sveta_narr"]["voice"] = "Sulafat"
        v["sveta_narr"]["style"] = OLD_SVETA
        changed.append("sveta_narr->Sulafat")
    if "kostya_narr" in v:
        v["kostya_narr"]["voice"] = "Rasalgethi"
        v["kostya_narr"]["style"] = OLD_KOSTYA
        changed.append("kostya_narr->Rasalgethi")
    for role, cfg in v.items():
        opts = cfg.get("opts") or {}
        if opts.get("language_code") == "ru":
            opts["language_code"] = "en"
            changed.append("%s lang->en" % role)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(story, ":", ", ".join(changed) or "no change")
