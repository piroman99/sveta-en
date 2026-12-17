#!/usr/bin/env python3
"""Screenshot the new «All stories» link on the title and end screens of a built
EN story, and verify that it really opens the story picker.
"""
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
EN_ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(EN_ROOT))
CHROME = os.path.join(WS, '.playwright-browsers', 'chromium-1243',
                      'chrome-linux64', 'chrome')
OUT = os.path.join(WS, '.tmp', 'en_site')
os.makedirs(OUT, exist_ok=True)


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(EN_ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]

report = {}
args = ['--autoplay-policy=no-user-gesture-required']
with sync_playwright() as p:
    b = (p.chromium.launch(executable_path=CHROME, args=args)
         if os.path.exists(CHROME) else p.chromium.launch(args=args))
    for w, h, tag in ((1280, 800, 'desk'), (390, 844, 'phone')):
        page = b.new_page(viewport={'width': w, 'height': h})
        # title screen
        page.goto(BASE + '/weekend/index.html?age=0&instant=1')
        page.wait_for_timeout(900)
        page.evaluate('''() => { const a = document.querySelector('#back-stories');
            return a ? a.getBoundingClientRect().toJSON() : null; }''')
        box = page.evaluate('''() => { const a = document.querySelector('#back-stories');
            const r = a.getBoundingClientRect();
            return {x: r.x, y: r.y, w: r.width, h: r.height,
                    href: a.getAttribute('href'), text: a.textContent.trim()}; }''')
        report[tag + '_title'] = box
        page.screenshot(path=os.path.join(OUT, 'back_%s_title.png' % tag))
        # end screen (?node=99 -> enterEnd())
        page.goto(BASE + '/weekend/index.html?age=0&instant=1&credits=0&node=99')
        page.wait_for_timeout(900)
        box = page.evaluate('''() => { const a = document.querySelector('#e-back');
            const r = a.getBoundingClientRect();
            return {x: r.x, y: r.y, w: r.width, h: r.height,
                    href: a.getAttribute('href'), text: a.textContent.trim()}; }''')
        report[tag + '_end'] = box
        page.screenshot(path=os.path.join(OUT, 'back_%s_end.png' % tag))
        # click it from the end screen -> must land on the picker
        page.click('#e-back')
        page.wait_for_timeout(1200)
        report[tag + '_click_url'] = page.url
        report[tag + '_click_title'] = page.title()
        report[tag + '_cards'] = page.eval_on_selector_all(
            'a', 'els => els.map(e => e.getAttribute("href")).filter(Boolean)')
        page.screenshot(path=os.path.join(OUT, 'back_%s_picker.png' % tag))
        page.close()
    b.close()

print(json.dumps(report, indent=1, ensure_ascii=False))
