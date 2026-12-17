import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "_work")

def plan_keys(story):
    p = json.load(open(os.path.join(WORK, "vo_plan_%s.json" % story)))
    keys = []
    for pg in p.get("pages") or []:
        node, pn = pg["node"], pg["p"]
        for i, s in enumerate(pg.get("segs") or []):
            keys.append("%s_%02d_%d" % (node, pn, i))
    return keys

for story in ("ordinary_day", "weekend", "stayed"):
    d = os.path.join(WORK, "vo_mp3_" + story)
    have = {f[:-4] for f in os.listdir(d)} if os.path.isdir(d) else set()
    keys = plan_keys(story)
    miss = [k for k in keys if k not in have]
    extra = sorted(k for k in have if k not in keys)
    print("%-13s plan %4d  mp3 %4d  missing %4d  extra %3d" % (story, len(keys), len(have), len(miss), len(extra)))
    if miss:
        print("   missing:", ", ".join(miss[:20]))
    if extra:
        print("   extra:", ", ".join(extra[:10]))
