"""Применить вычитанные вкусом правки (_work/<story>.taste.json) к items.

Строки, у которых есть override (render берёт его), пропускаются — там свой текст.

    python3 _en_taste_apply.py all
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _en_pipeline as P  # noqa: E402

STORIES = ('ordinary_day', 'weekend', 'stayed')


def apply_one(story):
    d = P.load(story)
    tp = os.path.join(P.WORK, story + '.taste.json')
    if not os.path.exists(tp):
        print('%s: нет taste.json — пропуск' % story)
        return
    t = json.load(open(tp, encoding='utf-8'))
    ov = P.load_overrides(story)
    items = d['items']
    byid = {it['id']: it for it in items}
    applied, skipped, stale = 0, [], []
    for ch in t['changed']:
        it = byid[ch['id']]
        if it['en'] != ch['before']:
            stale.append(ch['id'])
            continue
        if it['ru'] in ov:
            skipped.append(ch['id'])
            continue
        it['en'] = ch['after']
        applied += 1
    d['cost'] = round(d.get('cost', 0.0) + t['cost'], 4)
    d['log'].append({'step': 'taste', 'model': t['model'], 'cost': t['cost'],
                     'items': t['items'], 'changed': len(t['changed']),
                     'applied': applied})
    P.save(story, d)
    print('%s: правок %d, применено %d, пропущено из-за override %d %s, устарело %d %s'
          % (story, len(t['changed']), applied, len(skipped), skipped,
             len(stale), stale))


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else 'all'
    for s in (STORIES if arg == 'all' else (arg,)):
        apply_one(s)
