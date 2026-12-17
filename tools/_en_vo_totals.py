import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, "_work")
tot = 0.0
totp = 0.0
for st in ("ordinary_day", "weekend", "stayed"):
    m = json.load(open(os.path.join(WORK, "vo_manifest_%s.json" % st)))
    d = sum(v.get("dur", 0) for v in m.values())
    p = sum((v.get("price") or 0) for v in m.values())
    tot += d
    totp += p
    print("%-13s segs %3d  %6.1f s = %d:%02d  %.2f RUB" % (st, len(m), d, int(d // 60), int(d % 60), p))
print("total %.1f s = %d:%02d, %.2f RUB" % (tot, int(tot // 60), int(tot % 60), totp))
