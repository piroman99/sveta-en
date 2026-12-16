#!/usr/bin/env python3
"""Smoke check of the three English story builds in headless Chromium.

Opens  <site>/<story>/index.html?age=0&auto=0&instant=1  at 1280x900,
shoots the title screen and the first page, then walks through the pages
with the next button counting how many render text, checks assets (frames,
music) load, and reports console errors / 404s.
"""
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
CHROME = os.path.join(WS, '.playwright-browsers', 'chromium-1243',
                      'chrome-linux64', 'chrome')

STORIES = [a for a in sys.argv[1:] if not a.startswith('--')] or ['ordinary-day', 'weekend', 'stayed']


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(EN_ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]


def launch(p):
    if os.path.exists(CHROME):
        return p.chromium.launch(executable_path=CHROME)
    return p.chromium.launch()


errors, bad = [], []
with sync_playwright() as p:
    b = launch(p)
    for sid in STORIES:
        url = BASE + '/' + sid + '/index.html?age=0&auto=0&instant=1'
        page = b.new_page(viewport={'width': 1280, 'height': 900})
        page.on('console', lambda m, s=sid: errors.append('%s %s: %s' % (s, m.type, m.text))
                if m.type == 'error' else None)
        page.on('pageerror', lambda e, s=sid: errors.append('%s pageerror: %s' % (s, e)))
        page.on('response', lambda r, s=sid: bad.append('%s %d %s' % (s, r.status, r.url))
                if r.status >= 400 else None)
        page.goto(url, wait_until='load')
        page.wait_for_timeout(800)
        page.screenshot(path=os.path.join(OUTDIR, 'en_%s_title.png' % sid))
        info = page.evaluate("""() => ({
            title: document.title,
            tt: (document.getElementById('tt') || {}).textContent,
            tep: (document.getElementById('tep') || {}).textContent,
            start: (document.getElementById('start') || {}).textContent,
            nodes: (window.VN.nodes || []).length,
            pages: (window.VN.nodes || []).reduce((a, n) => a + n.pages.length, 0),
            story: window.VN.story,
        })""")
        print(sid, '|', info)
        page.click('#start')
        page.wait_for_timeout(700)
        page.screenshot(path=os.path.join(OUTDIR, 'en_%s_p1.png' % sid))
        p1 = page.evaluate("""() => ({
            text: (document.getElementById('text') || {}).textContent.slice(0, 90),
            ch: (document.getElementById('chlabel') || {}).textContent,
            pageno: (document.getElementById('pageno') || {}).textContent,
        })""")
        print('   p1:', p1)
        # walk 40 pages to see the text flows and nothing breaks
        empty = 0
        for _ in range(40):
            page.click('#next')
            page.wait_for_timeout(120)
            t = page.evaluate("() => (document.getElementById('text') || {}).textContent.trim().length")
            if not t:
                empty += 1
        page.screenshot(path=os.path.join(OUTDIR, 'en_%s_p40.png' % sid))
        print('   40 шагов: пустых страниц', empty)
        page.close()
    b.close()

print('console errors:', errors or 'нет')
print('bad responses:', bad or 'нет')
