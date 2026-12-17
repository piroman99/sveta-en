import json

for p in ('novella/sveta_stories/data/vo_plan_vn2.json',
          'novella/sveta_stories/data/vo_plan.json',
          'novella/sveta/data/vo_plan.json'):
    d = json.load(open(p, encoding='utf-8'))
    print('==', p)
    for r, v in d['voices'].items():
        print('  %-11s %-10s %-22s %s' % (r, v.get('voice'), v.get('model', 'gemini'),
                                          (v.get('style') or '')[:70]))
