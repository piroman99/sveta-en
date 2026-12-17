#!/usr/bin/env python3
"""Убрать из stayed манифест-записи и файлы сегментов, которых больше нет в плане.

ostatsya:46 склеена в один сегмент (sveta), поэтому ostatsya_46_1 и ostatsya_46_2
больше не нужны — ни в _work (mp3/wav), ни в собранной папке stayed/audio/vo/.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WORK = os.path.join(ROOT, '_work')
STORY = 'stayed'

plan = json.load(open(os.path.join(WORK, 'vo_plan_%s.json' % STORY), encoding='utf-8'))
keys = set()
for rec in plan['pages']:
    for k, _seg in enumerate(rec['segs']):
        keys.add('%s_%02d_%d' % (rec['node'], rec['p'], k))

manp = os.path.join(WORK, 'vo_manifest_%s.json' % STORY)
man = json.load(open(manp, encoding='utf-8'))
stale = sorted(k for k in man if k not in keys)
print('лишних в манифесте:', stale)
for k in stale:
    man.pop(k)
    for p in (os.path.join(WORK, 'vo_mp3_%s' % STORY, k + '_0.mp3'),
              os.path.join(WORK, 'vo_mp3_%s' % STORY, k + '_0.wav'),
              os.path.join(WORK, 'vo_raw_%s' % STORY, k + '_0.wav'),
              os.path.join(WORK, 'vo_raw_%s' % STORY, k + '_0.mp3')):
        if os.path.exists(p):
            os.remove(p)
            print('  удалён', p)
json.dump(man, open(manp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('манифест: было %d, стало %d, ключей в плане %d'
      % (len(man) + len(stale), len(man), len(keys)))

# собранная папка: mp3, на которые больше нет ссылок в content.js
import re  # noqa: E402
cont = open(os.path.join(ROOT, STORY, 'content.js'), encoding='utf-8').read()
used = set(re.findall(r'audio/vo/([A-Za-z0-9_]+)\.mp3', cont))
vodir = os.path.join(ROOT, STORY, 'audio', 'vo')
orph = sorted(f for f in os.listdir(vodir) if f.endswith('.mp3') and f[:-4] not in used)
print('осиротевших в сборке:', orph)
for f in orph:
    if 'dry' in sys.argv[1:]:
        break
    os.remove(os.path.join(vodir, f))
    print('  удалён', f)
