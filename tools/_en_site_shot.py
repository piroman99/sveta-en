#!/usr/bin/env python3
"""Скриншоты английской витрины в headless Chromium: 1280x900 и 390x844."""
import os

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
EN_ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(EN_ROOT))
SITE = os.path.join(EN_ROOT, 'index.html')
OUTDIR = os.path.join(WS, '.tmp', 'en_site')
os.makedirs(OUTDIR, exist_ok=True)

VIEWS = [('desk', 1280, 900), ('mob', 390, 844)]
CHROME = os.path.join(WS, '.playwright-browsers', 'chromium-1243',
                      'chrome-linux64', 'chrome')


def launch(p):
    if os.path.exists(CHROME):
        return p.chromium.launch(executable_path=CHROME)
    return p.chromium.launch()


errors, bad = [], []
with sync_playwright() as p:
    b = launch(p)
    for name, w, h in VIEWS:
        page = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1)
        page.on('console', lambda m: errors.append('%s: %s' % (m.type, m.text))
                if m.type == 'error' else None)
        page.on('pageerror', lambda e: errors.append('pageerror: %s' % e))
        page.on('response', lambda r: bad.append('%d %s' % (r.status, r.url))
                if r.status >= 400 else None)
        page.goto('file://' + SITE, wait_until='load')
        page.wait_for_timeout(600)
        shot = os.path.join(OUTDIR, 'en_site_%s.png' % name)
        page.screenshot(path=shot, full_page=True)
        info = page.evaluate("""() => {
          const imgs = [...document.images].map(i => ({src: i.currentSrc.split('/').pop(),
                                                       w: i.naturalWidth, h: i.naturalHeight}));
          return {imgs,
                  hScroll: document.documentElement.scrollWidth > window.innerWidth + 1,
                  cards: document.querySelectorAll('a.card').length,
                  soon: document.querySelectorAll('.card.soon').length,
                  links: document.querySelectorAll('a.link').length,
                  title: document.title};
        }""")
        print('%s %dx%d -> %s' % (name, w, h, shot))
        print('   title:', info['title'])
        print('   карточек-ссылок:', info['cards'], '| слот soon:', info['soon'],
              '| внешних ссылок:', info['links'], '| гор. прокрутка:', info['hScroll'])
        for i in info['imgs']:
            print('   img %-16s %dx%d' % (i['src'], i['w'], i['h']))
    b.close()

print('console errors:', errors or 'нет')
print('bad responses:', bad or 'нет')
