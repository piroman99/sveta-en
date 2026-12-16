"""Checks that every @bg/@music/@fx/@sfx/@fork directive in the EN script
equals the RU one (tokens only, labels of the fork may be translated)."""
from pathlib import Path

root = Path(__file__).resolve().parent.parent
ru = (root.parent / "sveta_stories" / "assets" / "script2.txt").read_text(encoding="utf-8").splitlines()
en = (root / "assets" / "script_stayed.en.txt").read_text(encoding="utf-8").splitlines()

def dirs(lines):
    out = []
    for i, l in enumerate(lines, 1):
        s = l.strip()
        if s.startswith("@") or s.startswith("# node:") or s.startswith("# fork:") or s.startswith("# music:") or s.startswith("# title:") or s.startswith("# episode:"):
            out.append((i, s))
    return out

dr, de = dirs(ru), dirs(en)
print("directives ru/en:", len(dr), len(de))
bad = 0
for (ia, a), (ib, b) in zip(dr, de):
    if a.startswith("# node:"):
        ta, tb = [x.strip() for x in a.split("|")], [x.strip() for x in b.split("|")]
        if ta[0] != tb[0] or ta[2] != tb[2]:
            print("NODE", ia, a, "||", b); bad += 1
    elif a.startswith("# fork:"):
        ta, tb = [x.strip() for x in a.split("|")], [x.strip() for x in b.split("|")]
        if ta[0] != tb[0] or ta[2:] != tb[2:]:
            print("FORK", ia, a, "||", b); bad += 1
    elif a.startswith("# music:"):
        ta, tb = [x.strip() for x in a.split("|")], [x.strip() for x in b.split("|")]
        if ta[1:] != tb[1:]:
            print("MUSIC", ia, a, "||", b); bad += 1
    elif a != b:
        print("DIR", ia, a, "||", ib, b); bad += 1
print("mismatches:", bad)
