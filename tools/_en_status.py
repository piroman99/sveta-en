import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for s in ("ordinary_day", "weekend", "stayed"):
    d = json.loads((ROOT / "_work" / f"{s}.json").read_text(encoding="utf-8"))
    items = d["items"]
    ru = sum(len(i["ru"]) for i in items)
    en = sum(len(i.get("en") or "") for i in items)
    print(f"{s}: {len(items)} строк, ru {ru} зн. -> en {en} зн., расход {d.get('cost', 0):.2f} RUB")
    for lg in d.get("log", []):
        print("   ", lg)
