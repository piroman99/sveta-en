"""Extract user-visible Russian strings from the engine files for translation.

Reads vn/app.js, vn/age.js, vn/index.html (RU engine), writes a JSON list of
unique strings that still need an English counterpart:
  novella/sveta_en/_work/ui_strings.json  (ru -> "" placeholders)
Comments are skipped for the JS files.
"""
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RU = ROOT.parent / "sveta_stories" / "vn"
CYR = re.compile(r"[А-Яа-яЁё]")
STR = re.compile(r'"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'|`((?:[^`\\]|\\.)*)`')


def js_strings(text):
    out = []
    for line in text.splitlines():
        # strip // comments that are not inside a string (rough but enough)
        s = line
        i = 0
        buf = []
        while i < len(s):
            c = s[i]
            if c in "\"'`":
                q = c
                j = i + 1
                while j < len(s):
                    if s[j] == "\\":
                        j += 2
                        continue
                    if s[j] == q:
                        break
                    j += 1
                lit = s[i:j + 1]
                if q != "`" and CYR.search(lit):
                    out.append(lit[1:-1])
                elif q == "`" and CYR.search(lit):
                    out.append(lit)
                i = j + 1
                continue
            if c == "/" and s[i:i + 2] == "//":
                break
            i += 1
    return out


def html_strings(html):
    out = []
    # visible text between tags (skip comments)
    body = re.sub(r"<!--.*?-->", "", html, flags=re.S)
    for m in re.finditer(r">([^<>]+)<", body):
        t = m.group(1).strip()
        if t and CYR.search(t):
            out.append(t)
    for m in re.finditer(r'\b(?:title|placeholder|aria-label|alt|content)="([^"]+)"', body):
        t = m.group(1).strip()
        if t and CYR.search(t):
            out.append(t)
    return out


def main():
    seen = []
    for name in ("app.js", "age.js"):
        txt = (RU / name).read_text(encoding="utf-8")
        for s in js_strings(txt):
            if CYR.search(s) and s not in seen:
                seen.append(s)
    for s in html_strings((RU / "index.html").read_text(encoding="utf-8")):
        if s not in seen:
            seen.append(s)
    out = ROOT / "_work" / "ui_strings.json"
    cur = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    for s in seen:
        cur.setdefault(s, "")
    out.write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
    print("strings:", len(seen), "->", out)
    for s in seen:
        print("  |", s.replace("\n", " ")[:120])


if __name__ == "__main__":
    main()
