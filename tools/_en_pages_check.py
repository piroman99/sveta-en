#!/usr/bin/env python3
"""Сверка живого GitHub Pages с репо побайтово (sveta-en).

    python3 tools/_en_pages_check.py [--wait СЕК]

Берёт список файлов сайта из git (index.html, img/, favicon.ico, три сборки),
качает каждый по https://piroman99.github.io/sveta-en/<путь> и сравнивает md5.
Пока Pages отстаёт, повторяет до --wait секунд (по умолчанию 480).
"""
import hashlib
import os
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = 'https://piroman99.github.io/sveta-en/'
SITE_DIRS = ('ordinary-day/', 'weekend/', 'stayed/')
SITE_TOP = ('index.html', 'favicon.ico', 'img/')

wait = 480
for i, a in enumerate(sys.argv):
    if a == '--wait' and i + 1 < len(sys.argv):
        wait = int(sys.argv[i + 1])


def md5(b):
    return hashlib.md5(b).hexdigest()


files = subprocess.run(['git', '-C', ROOT, 'ls-files'], capture_output=True, text=True).stdout.split()
site = [f for f in files if f.startswith(SITE_DIRS) or f.startswith(SITE_TOP)]
print('файлов сайта в репо:', len(site))


def fetch(path):
    url = BASE + path
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, b''
        except Exception as e:  # noqa: BLE001
            last = str(e)
            time.sleep(1)
    return -1, last.encode()


def check_one(rel):
    code, body = fetch(rel)
    if code != 200:
        return rel, 'HTTP %s' % code, False
    local = open(os.path.join(ROOT, rel), 'rb').read()
    if md5(body) != md5(local):
        return rel, 'md5 %s != %s (%d vs %d Б)' % (md5(body)[:8], md5(local)[:8],
                                                   len(body), len(local)), False
    return rel, 'ok', True


t0 = time.time()
while True:
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(check_one, site))
    bad = [r for r in res if not r[2]]
    print('прогон %.0f с: ok %d / %d' % (time.time() - t0, len(res) - len(bad), len(res)))
    if not bad:
        break
    if time.time() - t0 > wait:
        print('НЕ СОВПАЛО %d:' % len(bad))
        for rel, why, _ in bad[:40]:
            print('   ', rel, '—', why)
        sys.exit(1)
    time.sleep(15)

# живые ссылки витрины
for url in (BASE, BASE + 'ordinary-day/', BASE + 'weekend/', BASE + 'stayed/'):
    code, _ = fetch(url[len(BASE):])
    print('%-55s %s' % (url, code))
print('ИТОГ: Pages == репо побайтово (%d файлов)' % len(site))
