"""Zip the ordered RU engine strings with the EN translation lines.

Reads  novella/sveta_en/_work/ui_en.txt  (one EN line per extracted RU
string, same order as _en_ui_extract.py prints) and writes
_work/ui_strings.json {ru: en}. Verifies count and non-empty keys.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _en_ui_extract as ex  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def ordered_keys():
    keys = []
    for name in ("app.js", "age.js"):
        txt = (ex.RU / name).read_text(encoding="utf-8")
        for s in ex.js_strings(txt):
            if ex.CYR.search(s) and s not in keys:
                keys.append(s)
    for s in ex.html_strings((ex.RU / "index.html").read_text(encoding="utf-8")):
        if s not in keys:
            keys.append(s)
    return keys


def main():
    keys = ordered_keys()
    lines = (ROOT / "_work" / "ui_en.txt").read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    print("keys %d, en lines %d" % (len(keys), len(lines)))
    if len(keys) != len(lines):
        sys.exit("line count mismatch")
    m = {}
    for k, v in zip(keys, lines):
        m[k] = v
        print("%-60s | %s" % (k.replace("\n", " ")[:60], v[:60]))
    (ROOT / "_work" / "ui_strings.json").write_text(
        json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ok ->", ROOT / "_work" / "ui_strings.json")


if __name__ == "__main__":
    main()
