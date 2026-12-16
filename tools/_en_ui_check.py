import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
raw = (ROOT / "_work" / "ui_en.txt").read_text(encoding="utf-8").split("\n")
for i, l in enumerate(raw, 1):
    if l != l.rstrip():
        print("trailing space line", i, repr(l))
m = json.loads((ROOT / "_work" / "ui_strings.json").read_text(encoding="utf-8"))
for k in ["С ", "всего ", "ещё не начато · всего ", " из ", "пройдено до стр. ",
          "загрузка ", "Скорость: ", " · сейчас ", ", стр. ", "не понял: «",
          "» · нужно 1…", " или «alley 4»", " · ещё не начато"]:
    print(repr(k), "->", repr(m.get(k)))
