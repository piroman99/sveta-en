import json
import re
from pathlib import Path

NOV = Path(__file__).resolve().parent.parent.parent


def load(p):
    t = (NOV / p).read_text(encoding="utf-8")
    t = t[t.index("window.VN = ") + len("window.VN = "):]
    t = t.rstrip().rstrip(";")
    return json.loads(t)


a = load("sveta/vn/content.js")
b = load("sveta_stories/vn/content.js")
print("sveta top keys:", sorted(a.keys()))
print("stories top keys:", sorted(b.keys()))
for name, d in (("sveta", a), ("stories", b)):
    keys = set()
    ndkeys = set()
    for nd in d["nodes"]:
        ndkeys.update(nd.keys())
        for pg in nd["pages"]:
            keys.update(pg.keys())
    print(name, "node keys:", sorted(ndkeys))
    print(name, "page keys:", sorted(keys))
print("sveta extra top:", sorted(set(a) - set(b)))
print("stories extra top:", sorted(set(b) - set(a)))
