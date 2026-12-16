#!/usr/bin/env python3
"""18+ gate check for an English build (headless Chromium, local http server)."""
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
EN_ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(EN_ROOT))
OUTDIR = os.path.join(WS, '.tmp', 'en_site')
os.makedirs(OUTDIR, exist_ok=True)
CHROME = os.path.join(WS, '.playwright-browsers', 'chromium-1243', 'chrome-linux64', 'chrome')
SID = sys.argv[1] if len(sys.argv) > 1 else 'stayed'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(EN_ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = 'http://127.0.0.1:%d' % srv.server_address[1]

errors = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=CHROME) if os.path.exists(CHROME) else p.chromium.launch()
    page = b.new_page(viewport={'width': 390, 'height': 844})
    page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
    page.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
    page.goto(base + '/' + SID + '/index.html?age=1', wait_until='load')
    page.wait_for_timeout(700)
    page.screenshot(path=os.path.join(OUTDIR, 'en_%s_gate.png' % SID))
    print('gate:', page.evaluate("""() => ({
      ttl: (document.querySelector('.ag-ttl') || {}).textContent,
      ep: (document.querySelector('.ag-ep') || {}).textContent,
      sub: (document.querySelector('.ag-sub') || {}).textContent,
      warn: (document.querySelector('.ag-warn') || {}).textContent,
      warn2: (document.querySelector('.ag-warn2') || {}).textContent,
      yes: (document.querySelector('#ag-yes') || {}).textContent,
      no: (document.querySelector('#ag-no') || {}).textContent,
      foot: (document.querySelector('.ag-foot') || {}).textContent,
    })"""))
    page.click('#ag-no')
    page.wait_for_timeout(500)
    page.click('.agc')
    page.wait_for_timeout(400)
    page.screenshot(path=os.path.join(OUTDIR, 'en_%s_kid.png' % SID))
    print('kid:', page.evaluate("""() => ({
      ttl: (document.querySelector('.ag-ttl2') || {}).textContent,
      kidp: (document.querySelector('.ag-kidp') || {}).innerText,
      verdict: (document.querySelector('#ag-verdict') || {}).textContent,
      back: (document.querySelector('#ag-back') || {}).textContent,
      card: (document.querySelector('.agc.flip .agc-front') || {}).innerText,
    })"""))
    b.close()
print('console errors:', errors or 'нет')
