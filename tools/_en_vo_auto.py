#!/usr/bin/env python3
"""Walk a built EN story in AUTO mode in headless Chromium, logging each page's voice.

Usage: python3 tools/_en_vo_auto.py <story> <nodeIndex> <fromPage> [seconds]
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
p0 = sys.argv[3] if len(sys.argv) > 3 else '10'
secs = float(sys.argv[4]) if len(sys.argv) > 4 else 60.0


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(EN_ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]

errors = []
STATE = '''() => {
  const v = document.querySelector('#voice');
  return {p: document.querySelector('#pageno').textContent,
          paused: v.paused, t: +v.currentTime.toFixed(2),
          dur: isFinite(v.duration) ? +v.duration.toFixed(2) : null,
          src: (v.currentSrc || '').split('/').pop().split('?')[0],
          err: v.error ? v.error.code : 0,
          q: (window.__DBG && window.__DBG.voice.q) || 0,
          auto: document.querySelector('#t-auto') ? document.querySelector('#t-auto').classList.contains('off') : null};
}'''

args = ['--autoplay-policy=no-user-gesture-required']
with sync_playwright() as p:
    b = (p.chromium.launch(executable_path=CHROME, args=args)
         if os.path.exists(CHROME) else p.chromium.launch(args=args))
    url = '%s/%s/index.html?age=0&instant=0&music=0&node=%s&page=%s' % (
        BASE, story, node, p0)
    page = b.new_page(viewport={'width': 390, 'height': 844})
    page.on('console', lambda m: errors.append('%s: %s' % (m.type, m.text)))
    page.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    page.goto(url)
    page.wait_for_timeout(700)
    page.mouse.click(195, 500)        # gesture -> music/voice unlocked
    page.wait_for_timeout(300)
    # turn auto on via the toggle button
    page.evaluate('''() => { const b = document.querySelector('#t-auto');
        if (b && b.classList.contains('off')) b.click(); }''')
    t0 = time.time()
    last = None
    while time.time() - t0 < secs:
        st = page.evaluate(STATE)
        key = (st['p'], st['src'], st['q'])
        if key != last:
            print('%5.1fs %s' % (time.time() - t0, json.dumps(st)))
            last = key
        page.wait_for_timeout(400)
    b.close()

print('--- console')
for e in errors[:30]:
    print(e)
