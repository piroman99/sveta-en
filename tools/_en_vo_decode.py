#!/usr/bin/env python3
"""Decode every shipped VO mp3 of a built EN story inside Chromium and report
duration / RMS / peak, flagging silent or broken files.

Usage: python3 tools/_en_vo_decode.py [story]
"""
import json
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
EN_ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(EN_ROOT))
CHROME = os.path.join(WS, '.playwright-browsers', 'chromium-1243',
                      'chrome-linux64', 'chrome')
story = sys.argv[1] if len(sys.argv) > 1 else 'weekend'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(EN_ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = 'http://127.0.0.1:%d' % srv.server_address[1]

vdir = os.path.join(EN_ROOT, story, 'audio', 'vo')
files = sorted(f for f in os.listdir(vdir) if f.endswith('.mp3'))
print('files', len(files))

JS = '''async (urls) => {
  const ctx = new (window.OfflineAudioContext || window.webkitOfflineAudioContext)(1, 1, 44100);
  const out = [];
  for (const u of urls) {
    try {
      const r = await fetch(u, {cache: 'no-store'});
      const b = await r.arrayBuffer();
      const buf = await ctx.decodeAudioData(b.slice(0));
      const d = buf.getChannelData(0);
      let sum = 0, peak = 0;
      for (let i = 0; i < d.length; i++) { const v = d[i]; sum += v * v; if (Math.abs(v) > peak) peak = Math.abs(v); }
      out.push({u: u, dur: +buf.duration.toFixed(3), rms: +Math.sqrt(sum / d.length).toFixed(4),
                peak: +peak.toFixed(4), bytes: b.byteLength});
    } catch (e) {
      out.push({u: u, err: String(e)});
    }
  }
  return out;
}'''

args = ['--autoplay-policy=no-user-gesture-required']
with sync_playwright() as p:
    b = (p.chromium.launch(executable_path=CHROME, args=args)
         if os.path.exists(CHROME) else p.chromium.launch(args=args))
    page = b.new_page()
    page.goto(BASE + '/weekend/index.html?age=0&instant=1')
    urls = ['/%s/audio/vo/%s' % (story, f) for f in files]
    res = page.evaluate(JS, urls)
    b.close()

bad = []
for r in res:
    name = r['u'].split('/')[-1]
    if r.get('err'):
        print('%-22s ERR %s' % (name, r['err']))
        bad.append(name)
        continue
    flag = ''
    if r['rms'] < 0.01:
        flag = '  <-- SILENT'
        bad.append(name)
    print('%-22s %6.2fs rms %.4f peak %.3f %8dB%s' % (
        name, r['dur'], r['rms'], r['peak'], r['bytes'], flag))
print('---')
print('decoded %d, bad %d %s' % (len(res), len(bad), bad))
