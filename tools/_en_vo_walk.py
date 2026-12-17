#!/usr/bin/env python3
"""Walk forward through a built EN story in headless Chromium at a human tap rate
and report, page by page, whether the voice really started playing.

Usage: python3 tools/_en_vo_walk.py <story> <nodeIndex> <fromPage> <toPage> [tapMs]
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
p0 = int(sys.argv[3]) if len(sys.argv) > 3 else 8
p1 = int(sys.argv[4]) if len(sys.argv) > 4 else 15
tap = int(sys.argv[5]) if len(sys.argv) > 5 else 1500


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(EN_ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]

errors = []

STATE = '''() => {
  const v = document.querySelector('#voice');
  return {paused: v.paused, t: +v.currentTime.toFixed(2), dur: v.duration,
          src: (v.currentSrc || '').split('/').pop().split('?')[0],
          err: v.error ? v.error.code : 0,
          q: (window.__DBG && window.__DBG.voice.q) || 0,
          pageno: document.querySelector('#pageno').textContent};
}'''

args = ['--autoplay-policy=no-user-gesture-required']
with sync_playwright() as p:
    b = (p.chromium.launch(executable_path=CHROME, args=args)
         if os.path.exists(CHROME) else p.chromium.launch(args=args))
    url = '%s/%s/index.html?age=0&auto=0&instant=0&music=0&node=%s&page=%s' % (
        BASE, story, node, p0)
    page = b.new_page(viewport={'width': 390, 'height': 844})
    page.on('console', lambda m: errors.append('%s: %s' % (m.type, m.text)))
    page.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    page.goto(url)
    page.wait_for_timeout(800)
    page.mouse.click(195, 500)          # gesture for audio
    for want in range(p0, p1 + 1):
        st = page.evaluate(STATE)
        print('pageno=%-3s %s' % (st['pageno'], json.dumps(st)))
        page.mouse.click(195, 500)      # tap to advance / finish typing
        page.wait_for_timeout(tap)
        # check again after the tap, before the next one
        st2 = page.evaluate(STATE)
        print('   after-tap %s' % json.dumps(st2))
    b.close()

print('--- console')
for e in errors[:40]:
    print(e)
