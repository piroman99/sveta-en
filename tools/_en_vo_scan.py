"""List every page of a built EN story with its VO file and whether that file exists.

Usage: python3 tools/_en_vo_scan.py weekend
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
story = sys.argv[1] if len(sys.argv) > 1 else "weekend"
base = os.path.join(ROOT, story)
src = open(os.path.join(base, "content.js"), encoding="utf-8").read()
raw = src[src.index("{"): src.rindex("}") + 1]
D = json.loads(raw)

n = 0
missing = []
for node in D["nodes"]:
    for i, pg in enumerate(node["pages"], 1):
        n += 1
        vo = pg.get("vo") or ""
        files = vo if isinstance(vo, list) else ([vo] if vo else [])
        ok = bool(files) and all(os.path.exists(os.path.join(base, f)) for f in files)
        if not ok:
            missing.append(n)
        flag = "ok " if ok else "MISS"
        print("%3d %-10s %2d/%-2d %s %-28s %s" % (
            n, node["id"], i, len(node["pages"]), flag,
            ",".join(files) if files else "-", (pg.get("vwho") or "-")))
print("---")
print("pages=%d missing=%d %s" % (n, len(missing), missing))
