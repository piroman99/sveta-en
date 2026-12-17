import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
os.environ.setdefault(
    'PLUSVIBE_API_KEY',
    open(os.path.join(WS, 'novella', 'zaryanka', '.pv_key'), encoding='utf-8').read().strip())
import pv  # noqa: E402

print('balance', json.dumps(pv.balance(), ensure_ascii=False))
for s in ('ordinary_day', 'weekend', 'stayed'):
    p = os.path.join(os.path.dirname(HERE), '_work', s + '.json')
    d = json.load(open(p, encoding='utf-8'))
    texts = [it for it in d['items'] if it['kind'] == 'text']
    ch = sum(len(it['en'] or '') for it in texts)
    print('%-13s страниц %3d  знаков en %6d  ~озвучка gemini %.0f RUB / elevenlabs %.0f RUB'
          % (s, len(texts), ch, ch * 4.79 / 1000, ch * 10.84 / 1000))
