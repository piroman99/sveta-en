#!/usr/bin/env python3
"""Fail-injection probe: the first request for a VO file is aborted, the retry
must recover (engine retry added 2026-12-17).

Usage: python3 tools/_en_vo_retry.py [story] [nodeIndex] [pageIndex]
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
pg = sys.argv[3] if len(sys.argv) > 3 else '11'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(EN_ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]

STATE = '''() => {
  const v = document.querySelector('#voice');
  return {p: document.querySelector('#pageno').textContent,
          paused: v.paused, t: +v.currentTime.toFixed(2),
          dur: isFinite(v.duration) ? +v.duration.toFixed(2) : null,
          src: (v.currentSrc || '').split('/').pop(),
          err: v.error ? v.error.code : 0,
          q: (window.__DBG && window.__DBG.voice.q) || 0};
}'''

args = ['--autoplay-policy=no-user-gesture-required']
with sync_playwright() as p:
    b = (p.chromium.launch(executable_path=CHROME, args=args)
         if os.path.exists(CHROME) else p.chromium.launch(args=args))
    page = b.new_page(viewport={'width': 390, 'height': 844})
    killed = {}

    def route(r):
        u = r.request.url
        if 'skameyka_12_0.mp3' in u and not killed.get('a'):
            killed['a'] = 1
            print('ABORT first request:', u.split('/')[-1])
            r.abort()
            return
        r.continue_()

    page.route('**/skameyka_12_0.mp3*', route)
    url = '%s/%s/index.html?age=0&auto=0&instant=1&music=0&node=%s&page=%s' % (
        BASE, story, node, pg)
    page.goto(url)
    page.wait_for_timeout(600)
    page.mouse.click(195, 500)
    t0 = time.time()
    while time.time() - t0 < 9:
        print('%4.1fs %s' % (time.time() - t0, json.dumps(page.evaluate(STATE))))
        page.wait_for_timeout(900)
    b.close()
