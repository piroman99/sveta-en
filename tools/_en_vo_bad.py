import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'sveta_stories', 'tools'))
sys.path.insert(0, HERE)
import _build as ru_build  # noqa: E402
import _en_vo_plan as P  # noqa: E402

story = sys.argv[1]
want = sys.argv[2:]
ru = json.load(open(P.RU_PLAN[story], encoding='utf-8'))
ru_pages = {(p['node'], p['p']): p['segs'] for p in ru['pages']}
nodes, _m, _x = ru_build.parse_script(P.EN_SCRIPT[story])
for nd in nodes:
    for i, pg in enumerate(nd['pages']):
        key = '%s:%d' % (nd['id'], i)
        if want and key not in want:
            continue
        segs = ru_pages.get((nd['id'], i)) or []
        ch = P.chunks(pg['tx'])
        if len(segs) == len(ch):
            continue
        print('\n=== %s' % key)
        print('RU segs:', [(s['role'], s['text'][:60]) for s in segs])
        print('EN chunks:')
        for k, t in ch:
            print('   [%s] %s' % (k, t[:110]))
