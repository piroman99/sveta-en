#!/usr/bin/env python3
"""План английской озвучки: кто читает каждый сегмент каждой страницы.

Структура EN-сборки 1:1 с русской (те же узлы, те же страницы), поэтому роли
берём из русского плана озвучки, а тексты — из английского сценария.
Реплики — внешние кавычки “…” (внутренние ‘…’ остаются внутри).

    python3 tools/_en_vo_plan.py            # сводка
    python3 tools/_en_vo_plan.py stayed     # одна история

Пишет _work/vo_plan_<story>.json:
  {"voices": {роль: {voice, style}}, "pages": [{node, p, segs: [{role, text}]}]}
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'sveta_stories', 'tools'))
import _build as ru_build  # noqa: E402

WORK = os.path.join(ROOT, '_work')
STORIES = ('ordinary_day', 'weekend', 'stayed')
RU_PLAN = {
    'ordinary_day': os.path.join(WS, 'novella', 'sveta', 'data', 'vo_plan.json'),
    'weekend': os.path.join(WS, 'novella', 'sveta_stories', 'data', 'vo_plan.json'),
    'stayed': os.path.join(WS, 'novella', 'sveta_stories', 'data', 'vo_plan_vn2.json'),
}
EN_SCRIPT = {
    'ordinary_day': os.path.join(ROOT, 'assets', 'script_ordinary_day.en.txt'),
    'weekend': os.path.join(ROOT, 'assets', 'script_weekend.en.txt'),
    'stayed': os.path.join(ROOT, 'assets', 'script_stayed.en.txt'),
}

STYLE = {
    'narr': 'Male audiobook narrator: calm, unhurried, quiet, with a faint dry smile; '
            'no baritone drama, no newsreader pomposity. Clear diction, live pauses, '
            'as if telling it to someone close.',
    'sveta': 'Young woman, eighteen, first-year student: speaks quietly, briefly, '
             'sometimes as if not finishing the thought. No coyness, no childishness.',
    'sveta_narr': 'Woman in her forties remembering herself at eighteen: softer, slower '
                  'than the young voice, warm but restrained, no self-pity.',
    'kostya': 'Young man, twenty, from a working family: quiet, short sentences, pauses, '
              'as if choosing his words; restrained dignity, much left unsaid.',
    'kostya_narr': 'Man in his forties telling his own life aloud: level, dry, unhurried.',
    'olya': 'Young woman, nineteen, lively and quick: warm, bright, a touch teasing; '
            'not shrill.',
    'mama': 'Woman of about forty-five: even, quiet, dry and tired; no tenderness, '
            'no anger — the calm certainty of someone used to being obeyed.',
    'prep': 'Man of about fifty, lecturing in a classroom: measured, dry, a little bored.',
    'ark': 'Man of about forty, a 1990s businessman: low, confident, unhurried; '
           'knows his own worth without boasting.',
    'milic': 'Policeman on duty: quiet, clipped, official, no emotion.',
    'otec': 'Man of about fifty-five, in a suit, with money: even, proud, sparing with words.',
    'mater': 'Woman of about sixty, grey-haired, formal: careful, slightly cold, '
             'held back by awkwardness rather than contempt.',
    'rebenok': 'A very quiet child’s voice, almost a whisper, slow, with long pauses.',
    'vrach': 'Male doctor, urgent but controlled.',
    'vrach2': 'Male doctor, second voice, urgent but controlled.',
    'vrach3': 'Male doctor, third voice, urgent but controlled.',
    'vrach_uzi': 'Female doctor performing an ultrasound: calm, professional, kind.',
    'meds': 'Female nurse, urgent but controlled.',
}


def ru_voices():
    out = {}
    for path in RU_PLAN.values():
        d = json.load(open(path, encoding='utf-8'))
        for r, v in d['voices'].items():
            out.setdefault(r, v)
    return out


def sig_of(role, rv):
    v = dict(rv.get(role) or rv['narr'])
    v.pop('style', None)
    voice = v.get('voice')
    model = v.get('model', 'gemini-3.8-flash-tts')
    if role in STYLE:
        v['style'] = STYLE[role]
    elif 'style' in v:
        v.pop('style')
    v['voice'] = voice
    v['model'] = model
    return v


def quotes(tx):
    out = []
    depth = 0
    start = -1
    for i, ch in enumerate(tx):
        if ch == '“':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '”':
            if depth:
                depth -= 1
                if depth == 0 and start >= 0:
                    out.append((start, i + 1, tx[start + 1:i]))
                    start = -1
    return out


def chunks(tx):
    """[('n', текст вне кавычек) | ('q', текст реплики)] по порядку."""
    qs = quotes(tx)
    out = []
    pos = 0
    for a, b, q in qs:
        if a > pos:
            out.append(('n', tx[pos:a]))
        out.append(('q', q))
        pos = b
    if pos < len(tx):
        out.append(('n', tx[pos:]))
    out = [(k, t.strip()) for k, t in out if t.strip()]
    # куски без букв и цифр (тире между репликами) не озвучиваются
    return [(k, t) for k, t in out if any(c.isalnum() for c in t)]


# Страницы, где перевод перестроил реплики: роли по порядку чанков;
# None — приклеить чанк к предыдущему сегменту (одна фраза, а не две).
OVERRIDES = {
    ('ordinary_day', 'koridor', 7): ['narr', None, 'narr'],
    ('weekend', 'utro', 2): ['narr', None, None, None, None],
    ('weekend', 'utro', 4): ['narr', 'mama', 'narr', 'sveta', 'mama', 'narr', None, 'narr'],
    ('weekend', 'skameyka', 9): ['sveta', 'kostya', 'narr'],
    ('weekend', 'skameyka', 11): ['sveta', 'kostya', 'sveta'],
    ('stayed', 'chetverg', 10): ['narr', None, 'narr'],
    ('stayed', 'vtornik', 7): ['milic', 'narr', 'milic', 'narr', 'milic'],
    ('stayed', 'koridor', 2): ['narr', 'vrach', 'vrach3', 'vrach2'],
    ('stayed', 'ostatsya', 46): ['sveta', 'narr', 'sveta'],
    ('stayed', 'ostatsya', 79): ['sveta_narr', None, 'sveta_narr'],
    ('stayed', 'uiti', 20): ['kostya_narr', None, None, None, None, None, None, 'mama'],
}


def build(story):
    ru = json.load(open(RU_PLAN[story], encoding='utf-8'))
    rv = ru_voices()
    nodes, _music, _meta = ru_build.parse_script(EN_SCRIPT[story])
    ru_pages = {(p['node'], p['p']): p['segs'] for p in ru['pages']}
    pages, bad = [], []
    for nd in nodes:
        for i, pg in enumerate(nd['pages']):
            tx = pg['tx']
            ch = chunks(tx)
            ov = OVERRIDES.get((story, nd['id'], i))
            if ov is not None:
                if len(ov) != len(ch):
                    bad.append((nd['id'], i, 'override %d != чанков %d' % (len(ov), len(ch)),
                                len(ch)))
                    continue
                segs = []
                for role, (_k, text) in zip(ov, ch):
                    if role is None:
                        segs[-1]['text'] += ' ' + text
                    else:
                        segs.append({'role': role, 'text': text})
                pages.append({'node': nd['id'], 'p': i, 'segs': segs})
                continue
            segs = ru_pages.get((nd['id'], i))
            if segs is None:
                bad.append((nd['id'], i, 'нет страницы в русском плане', len(ch)))
                continue
            if len(segs) != len(ch):
                bad.append((nd['id'], i, 'сегментов ru %d != en %d' % (len(segs), len(ch)),
                            len(ch)))
                continue
            pages.append({'node': nd['id'], 'p': i,
                          'segs': [{'role': s['role'], 'text': c[1]}
                                   for s, c in zip(segs, ch)]})
    voices = {}
    for p in pages:
        for s in p['segs']:
            if s['role'] not in voices:
                voices[s['role']] = sig_of(s['role'], rv)
    out = {'story': story, 'voices': voices, 'pages': pages}
    os.makedirs(WORK, exist_ok=True)
    path = os.path.join(WORK, 'vo_plan_%s.json' % story)
    json.dump(out, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    nseg = sum(len(p['segs']) for p in pages)
    nch = sum(len(s['text']) for p in pages for s in p['segs'])
    print('%-13s страниц %3d, сегментов %3d, знаков %6d, проблемных %d'
          % (story, len(pages), nseg, nch, len(bad)))
    for b in bad[:40]:
        print('   ! %s:%s  %s  (en чанков %s)' % b)
    return out, bad


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else 'all'
    for s in (STORIES if arg == 'all' else (arg,)):
        build(s)
