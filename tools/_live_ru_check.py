import json, urllib.request, ssl

ctx = ssl.create_default_context()
def head(url):
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
            data = r.read(200000)
            return r.status, len(data), r.headers.get("Content-Type", "")
    except Exception as e:
        return "ERR", str(e)[:80], ""

urls = [
    "https://sveta1996.ru/",
    "https://sveta1996.ru/obyknovennyy-den/",
    "https://sveta1996.ru/vyhodnoy/",
    "https://sveta1996.ru/ostalas/",
    "https://sveta1996.ru/ostalas/audio/vo/chetverg_00_0.mp3",
    "https://sveta1996.ru/vyhodnoy/audio/vo/utro_00_0.mp3",
]
for u in urls:
    print(head(u), u)
