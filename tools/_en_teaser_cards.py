#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""English teaser title cards (1280x720 PNG) for the three EN builds.

    python3 tools/_en_teaser_cards.py

Mirrors the three Russian in-game teaser cards, same layouts, English wording:

  card_day_en.png     <- novella/sveta/_frames/_title_card.png
                         Russo One caps + red rule + "Moscow, 1996"
  card_weekend_en.png <- novella/sveta_stories/_shots/teaser_card_1280x720.png
                         Georgia h1 + italic episode + rule + date (Lato)
  card_stayed_en.png  <- novella/sveta_stories/_shots/card_soft_1280x720.png
                         "Moscow, 1996" + red rule + 18+ badge (--k 1.42? no: 16:9 = 1.0)

Out: novella/sveta_en/_work/teasers/. Rendered by headless Chromium (0 rub).
"""
import functools
import http.server
import json
import os
import socketserver
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)            # novella/sveta_en
WS = os.path.dirname(os.path.dirname(ROOT))
ZT = os.path.join(WS, "novella", "zaryanka", "tools")
sys.path.insert(0, ZT)
from _cdp import Browser                 # noqa: E402

OUT = os.path.join(ROOT, "_work", "teasers")
RUSSO_SRC = os.path.join(WS, "teaser_lyod", "fonts", "RussoOne.ttf")
LATO_URL = "/weekend/fonts/lato-bold.woff2"

W, H = 1280, 720

# ---------------------------------------------------------------- day card
HTML_DAY = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>card-day-en</title>
<style>
@font-face{font-family:RussoOne; src:url("RussoOne.ttf") format("truetype");
  font-weight:400; font-style:normal; font-display:block}
@font-face{font-family:LatoBold; src:url("__LATO__") format("woff2");
  font-weight:400; font-style:normal; font-display:block}
*{margin:0; padding:0; box-sizing:border-box}
html,body{width:100%; height:100%; overflow:hidden}
body{
  background:radial-gradient(ellipse 300px 150px at 50% 50%, #1b1116 0%, #06080d 100%);
  color:#eef1f5; display:flex; align-items:center; justify-content:center; text-align:center;
}
#card{display:flex; flex-direction:column; align-items:center}
h1{
  font-family:RussoOne, sans-serif; font-weight:400; font-size:64px;
  text-transform:uppercase; letter-spacing:.02em; line-height:1;
  white-space:nowrap; color:#eef1f5;
}
.rule{width:120px; height:2px; background:#dc2626}
.date{
  font-family:LatoBold, sans-serif; font-size:26px; letter-spacing:.03em;
  color:#969eb2;
}
</style></head>
<body><div id="card">
  <h1 id="tt">An Ordinary Day of Sveta</h1>
  <div class="rule" id="rule"></div>
  <div class="date">Moscow, 1996</div>
</div>
<script>
window.__fit = function () {
  var h = document.getElementById("tt");
  var card = document.getElementById("card");
  var maxW = 1050;
  var fs = 84;
  h.style.fontSize = fs + "px";
  // natural width of the nowrap title
  function tw() { return h.getBoundingClientRect().width; }
  while (tw() > maxW && fs > 20) { fs -= 0.5; h.style.fontSize = fs + "px"; }
  // vertical rhythm follows the cap height of the fitted title (RU card:
  // cap band ~62 px, gap to rule 33 px, rule -> date 39 px)
  var rect = h.getBoundingClientRect();
  var cap = rect.height;                     // glyph box ~ cap height (line-height:1)
  var gap1 = Math.round(cap * 0.52);
  var gap2 = Math.round(cap * 0.60);
  document.getElementById("rule").style.marginTop = gap1 + "px";
  document.querySelector(".date").style.marginTop = gap2 + "px";
  return JSON.stringify({fs: fs, w: Math.round(tw()), h1h: Math.round(cap)});
};
</script></body></html>
"""

# ------------------------------------------------------------ weekend card
HTML_WEEKEND = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>card-weekend-en</title>
<style>
@font-face{font-family:LatoBold; src:url("__LATO__") format("woff2");
  font-weight:400; font-style:normal; font-display:block}
*{margin:0; padding:0; box-sizing:border-box}
html,body{width:100%; height:100%; overflow:hidden}
body{
  background:radial-gradient(62% 62% at 50% 42%, #12161f 0%, #05070b 100%);
  color:#eef0f4; font-family:Georgia,"Times New Roman",serif;
  display:flex; align-items:center; justify-content:center; text-align:center;
}
#card{width:100%; padding:0 8%}
.kicker{
  font-family:LatoBold, sans-serif; font-size:13px; letter-spacing:.34em;
  text-transform:uppercase; color:#9aa3b2; margin-bottom:34px;
}
h1{
  font-size:58px; font-weight:400; letter-spacing:.06em; line-height:1.16;
  text-wrap:balance; max-width:16em; margin:0 auto 10px;
}
.ep{font-size:23px; font-style:italic; color:#9aa3b2; letter-spacing:.02em}
.date{
  font-family:LatoBold, sans-serif; font-size:15px; letter-spacing:.30em;
  text-transform:uppercase; color:#c9d1de; margin-top:52px;
}
.rule{width:56px; height:1px; background:#dc2626; margin:0 auto 22px; opacity:.85}
</style></head>
<body><div id="card">
  <p class="kicker">Sveta · Stories</p>
  <h1>How Sveta Spent Her Day Off</h1>
  <p class="ep">and What Came of It</p>
  <div class="rule" style="margin-top:46px"></div>
  <p class="date">Moscow, 1996</p>
</div></body></html>
"""

# ------------------------------------------------------------- stayed card
HTML_STAYED = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>card-stayed-en</title>
<style>
@font-face{font-family:LatoBold; src:url("__LATO__") format("woff2");
  font-weight:400; font-style:normal; font-display:block}
*{margin:0; padding:0; box-sizing:border-box}
html,body{width:100%; height:100%; overflow:hidden}
body{
  background:radial-gradient(64% 64% at 50% 44%, #14181f 0%, #05070b 100%);
  color:#eef0f4; font-family:Georgia,"Times New Roman",serif;
  display:flex; align-items:center; justify-content:center; text-align:center;
  position:relative;
  --k: 1.0;
}
#card{width:100%; padding:0 9%}
.kicker{
  font-family:LatoBold, sans-serif; font-size:calc(13px * var(--k)); letter-spacing:.36em;
  text-transform:uppercase; color:#9aa3b2; margin-bottom:calc(34px * var(--k));
}
h1{
  font-size:calc(58px * var(--k)); font-weight:400; letter-spacing:.08em; line-height:1.14;
  max-width:14em; margin:0 auto;
}
.rule{width:calc(52px * var(--k)); height:1px; background:#dc2626;
      margin:calc(38px * var(--k)) auto 0; opacity:.85}
.badge{
  position:absolute; right:26px; bottom:24px;
  font-family:LatoBold, sans-serif; font-size:calc(17px * var(--k)); letter-spacing:.04em;
  color:#fff; background:#dc2626; padding:4px 9px; border-radius:4px; line-height:1;
  opacity:.92;
}
</style></head>
<body><div id="card">
  <p class="kicker">Sveta · Stories</p>
  <h1>Moscow, 1996</h1>
  <div class="rule"></div>
</div><span class="badge">18+</span></body></html>
"""

JS_FIT = "window.__fit ? window.__fit() : 'null'"

JS_PROBE = r"""
(function(){
  function r(sel){ var e=document.querySelector(sel); if(!e) return null;
    var b=e.getBoundingClientRect(); return {x:Math.round(b.left), y:Math.round(b.top),
      w:Math.round(b.width), h:Math.round(b.height), r:Math.round(b.right), b:Math.round(b.bottom)}; }
  var out={kicker:r('.kicker'), tt:r('h1'), ep:r('.ep'), date:r('.date'), badge:r('.badge'),
           vw:window.innerWidth, vh:window.innerHeight};
  out.fits = true;
  for (var k in out) { if (out[k] && out[k].r !== undefined) {
    if (out[k].x < 0 || out[k].r > out.vw || out[k].y < 0 || out[k].b > out.vh) out.fits = false; } }
  return JSON.stringify(out);
})()
"""


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def serve(root):
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0),
                                          functools.partial(Handler, directory=root))
    srv.daemon_threads = True
    srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def render(port, html_name, out_name, fit):
    b = Browser(1600, 1000)
    try:
        b.send("Emulation.setDeviceMetricsOverride", width=W, height=H,
               deviceScaleFactor=1, mobile=False)
        b.navigate("http://127.0.0.1:%d/_work/teasers/%s" % (port, html_name), wait=1.5)
        if fit:
            print("   fit:", b.js(JS_FIT))
        d = json.loads(b.js(JS_PROBE))
        out = os.path.join(OUT, out_name)
        b.shot(out)
    finally:
        b.close()
    print("  %-22s %s" % (out_name, "fits" if d["fits"] else "OVERFLOW"))
    for k in ("kicker", "tt", "ep", "date", "badge"):
        v = d.get(k)
        if v:
            print("    %-7s x=%-4d y=%-4d w=%-4d h=%-3d right=%-4d bottom=%-4d"
                  % (k, v["x"], v["y"], v["w"], v["h"], v["r"], v["b"]))
    if not d["fits"]:
        raise SystemExit("card does not fit: " + out_name)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    import shutil
    shutil.copy2(RUSSO_SRC, os.path.join(OUT, "RussoOne.ttf"))
    pages = [("card-day-en.html", HTML_DAY, "card_day_en.png", True),
             ("card-weekend-en.html", HTML_WEEKEND, "card_weekend_en.png", False),
             ("card-stayed-en.html", HTML_STAYED, "card_stayed_en.png", False)]
    for name, html, _, _ in pages:
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
            fh.write(html.replace("__LATO__", LATO_URL))
    srv, port = serve(ROOT)
    try:
        for name, _, png, fit in pages:
            print(name)
            render(port, name, png, fit)
    finally:
        srv.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
