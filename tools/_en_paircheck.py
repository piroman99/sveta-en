"""Side-by-side sanity check: RU script2.txt vs EN script_stayed.en.txt.

Aligns on structural lines (@bg/@music/@fx/@sfx/# node/# fork/blank) and
reports where the page structure differs, plus pages whose EN/RU length ratio
is far from normal.
"""
import difflib
from pathlib import Path

root = Path(__file__).resolve().parent.parent
ru = (root.parent / "sveta_stories" / "assets" / "script2.txt").read_text(encoding="utf-8").splitlines()
en = (root / "assets" / "script_stayed.en.txt").read_text(encoding="utf-8").splitlines()


def struct(lines):
    out = []
    for i, l in enumerate(lines, 1):
        s = l.strip()
        if s.startswith("# node:") or s.startswith("# fork:"):
            out.append((i, s.split("|")[0].strip()))
        elif s.startswith("@"):
            out.append((i, s.split()[0]))
    return out


sr, se = struct(ru), struct(en)
sm = difflib.SequenceMatcher(a=[x[1] for x in sr], b=[x[1] for x in se])
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != "equal":
        print(f"{tag}: RU {sr[i1:i2]} vs EN {se[j1:j2]}")
print("structure equal:", sr == se, len(sr), len(se))

# page-by-page length check on the EN file order
def pages(lines):
    cur, start = [], 1
    res = []
    for i, l in enumerate(lines, 1):
        s = l.strip()
        if not s:
            if cur:
                res.append((start, " ".join(cur)))
                cur = []
        elif s.startswith("@") or s.startswith("#"):
            continue
        else:
            if not cur:
                start = i
            cur.append(s)
    if cur:
        res.append((start, " ".join(cur)))
    return res

pr, pe = pages(ru), pages(en)
print("pages ru/en:", len(pr), len(pe))
for k, ((ia, a), (ib, b)) in enumerate(zip(pr, pe), 1):
    ra = len(b) / max(len(a), 1)
    if ra < 0.80:
        print(f"\n#{k} ru@{ia} en@{ib} LEN {len(a)}->{len(b)} x{ra:.2f}\nRU: {a}\nEN: {b}")
