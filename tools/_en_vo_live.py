#!/usr/bin/env python3
"""Probe a single built EN page in headless Chromium: does its voice play?

Usage: python3 tools/_en_vo_live.py <story> <nodeIndex> <pageIndex> [seconds]
Prints the voice element state over time plus any media/console errors and the
network answers for audio/vo/*.mp3.
"""
import json
import os
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
EN_ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(EN_ROOT))
CHROME = os.path.join(WS, '.playwright-browsers', 'chromium-1243',
                      'chrome-linux64', 'chrome')

story = sys.argv[1] if len(sys.argv) > 1 else 'weekend'
node = sys.argv[2] if len(sys.argv) > 2 else '3'
pg = sys.argv[3] if len(sys.argv) > 3 else '12'
secs = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(EN_ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]

errors, net = [], []


def launch(p):
    args = ['--autoplay-policy=no-user-gesture-required']
    if os.path.exists(CHROME):
        return p.chromium.launch(executable_path=CHROME, args=args)
    return p.chromium.launch(args=args)


with sync_playwright() as p:
    b = launch(p)
    url = '%s/%s/index.html?age=0&auto=0&instant=1&music=0&node=%s&page=%s' % (
        BASE, story, node, pg)
    page = b.new_page(viewport={'width': 1280, 'height': 900})
    page.on('console', lambda m: errors.append('%s: %s' % (m.type, m.text)))
    page.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    page.on('response', lambda r: net.append((r.status, r.url.split('/')[-1]))
            if '/audio/' in r.url else None)
    page.goto(url)
    page.wait_for_timeout(1200)
    # autoplay policy off, but the engine also wants a gesture in shot mode
    page.mouse.click(640, 450)
    t0 = time.time()
    while time.time() - t0 < secs:
        st = page.evaluate('''() => {
            const v = document.querySelector('#voice');
            const d = window.__DBG && window.__DBG.voice;
            return {paused: v.paused, t: +v.currentTime.toFixed(2),
                    dur: v.duration, src: (v.currentSrc || '').split('/').pop(),
                    err: v.error ? (v.error.code + '/' + v.error.message) : '',
                    rsrc: v.getAttribute('src'), q: d && d.q, files: d && d.files,
                    who: d && d.who, pageno: document.querySelector('#pageno').textContent};
        }''')
        print(json.dumps(st, ensure_ascii=False))
        page.wait_for_timeout(700)
    b.close()

print('--- net')
for s, u in net:
    print(s, u)
print('--- errors')
for e in errors:
    print(e)
