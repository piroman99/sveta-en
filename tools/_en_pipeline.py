#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Перевод сценариев «Светы» на английский через PlusVibe chat-модели.

  python3 novella/sveta_en/tools/_en_pipeline.py <story> extract
  python3 novella/sveta_en/tools/_en_pipeline.py <story> translate [--model M] [--chunk N]
  python3 novella/sveta_en/tools/_en_pipeline.py <story> edit      [--model M] [--chunk N]
  python3 novella/sveta_en/tools/_en_pipeline.py <story> render
  python3 novella/sveta_en/tools/_en_pipeline.py <story> status

Состояние: novella/sveta_en/_work/<story>.json
  blocks — структура сценария (blank / raw / text / node / meta / fork)
  items  — всё, что переводится (kind: text | label | meta | fork)
  cost   — суммарный расход по x-pv-cost-rub
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EN_ROOT = os.path.dirname(HERE)                       # novella/sveta_en
WS = os.path.dirname(os.path.dirname(EN_ROOT))        # корень workspace
WORK = os.path.join(EN_ROOT, '_work')
GUIDE = os.path.join(HERE, '_en_guide.md')

sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
os.environ.setdefault(
    'PLUSVIBE_API_KEY',
    open(os.path.join(WS, 'novella', 'zaryanka', '.pv_key'), encoding='utf-8').read().strip())
import pv  # noqa: E402

MODEL_TR = 'anthropic/claude-opus-4.8'
MODEL_ED = 'google/gemini-4-carbon'
CHUNK = 8000

STORIES = {
    'ordinary_day': {
        'src': 'novella/sveta/assets/script.txt',
        'title_ru': 'Обычный день Светы',
        'title_en': 'An Ordinary Day of Sveta',
        'out': 'novella/sveta_en/assets/script_ordinary_day.en.txt',
    },
    'weekend': {
        'src': 'novella/sveta_stories/assets/script.txt',
        'title_ru': 'Как Света провела выходной и что из этого вышло',
        'title_en': 'How Sveta Spent Her Day Off and What Came of It',
        'out': 'novella/sveta_en/assets/script_weekend.en.txt',
    },
    'stayed': {
        'src': 'novella/sveta_stories/assets/script2.txt',
        'title_ru': 'Как Света осталась',
        'title_en': 'How Sveta Stayed',
        'out': 'novella/sveta_en/assets/script_stayed.en.txt',
    },
}

HEADER = """# Script: {title}. Moscow, 1996.
# Format: a line "# node: id | Chapter | frame" starts a node, a blank line
# separates pages and everything else is the text of a page.
# "# music: key | file.mp3" turns the music on for the whole novella.
# "@bg name" gives a page its own frame; "@music/@fx/@sfx key" — page effects.
# "# fork: node | label A | node A | label B | node B" — a choice at the end of a node.
"""


# ------------------------------------------------------------------ helpers
def guide():
    return open(GUIDE, encoding='utf-8').read()


def chat(model, system, user, max_tokens=8000, temperature=0.25):
    body = {
        'model': model,
        'messages': [{'role': 'system', 'content': system},
                     {'role': 'user', 'content': user}],
        'max_tokens': max_tokens,
        'temperature': temperature,
    }
    d, cost = pv._req('POST', '/v1/chat/completions', body, timeout=600)
    ch = d.get('choices') or []
    txt = (ch[0].get('message') or {}).get('content') if ch else ''
    usd = float(cost) if cost else 0.0
    usage = d.get('usage') or {}
    return txt or '', usd, usage


def grab_lines(raw, expect):
    """Достаёт из ответа модели JSON-объект со списком строк длины expect."""
    s = raw.strip()
    if s.startswith('```'):
        s = re.sub(r'^```[a-zA-Z]*\s*', '', s)
        s = re.sub(r'\s*```$', '', s)
    i, j = s.find('{'), s.rfind('}')
    if i < 0 or j <= i:
        raise ValueError('в ответе нет JSON: %r' % raw[:200])
    obj = json.loads(s[i:j + 1])
    for k, v in obj.items():
        if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
            if len(v) == expect:
                return [x.strip() for x in v]
    raise ValueError('нет списка строк длины %d: ключи %s' % (expect, list(obj)))


def load(story):
    p = os.path.join(WORK, story + '.json')
    if not os.path.exists(p):
        sys.exit('нет %s — сначала extract' % p)
    return json.load(open(p, encoding='utf-8'))


def save(story, d):
    os.makedirs(WORK, exist_ok=True)
    with open(os.path.join(WORK, story + '.json'), 'w', encoding='utf-8') as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------- extract
def cmd_extract(story):
    cfg = STORIES[story]
    lines = open(os.path.join(WS, cfg['src']), encoding='utf-8').read().splitlines()
    blocks, items = [], []
    seen_node = False
    skipped_header = 0

    def add_item(kind, ru):
        items.append({'id': len(items), 'kind': kind, 'ru': ru, 'en': None})
        return len(items) - 1

    for raw in lines:
        line = raw.rstrip('\n')
        if line.startswith('#'):
            body = line.lstrip('#').strip()
            if body.startswith('node:'):
                seen_node = True
                parts = [p.strip() for p in body[len('node:'):].split('|')]
                if len(parts) != 3:
                    sys.exit('битая строка узла: %r' % line)
                lab = add_item('label', parts[1])
                blocks.append({'k': 'node', 'id': parts[0], 'bg': parts[2], 'label': lab})
            elif body.startswith('music:'):
                blocks.append({'k': 'raw', 'text': line})
            elif body.startswith('fork:'):
                parts = [p.strip() for p in body[len('fork:'):].split('|')]
                if len(parts) != 5:
                    sys.exit('битая строка развилки: %r' % line)
                a = add_item('fork', parts[1])
                b = add_item('fork', parts[3])
                blocks.append({'k': 'fork', 'node': parts[0], 'a': a, 'na': parts[2],
                               'b': b, 'nb': parts[4]})
            elif ':' in body and body.split(':', 1)[0].strip() in ('end', 'title', 'episode'):
                k_, _, v_ = body.partition(':')
                it = add_item('meta', v_.strip())
                blocks.append({'k': 'meta', 'key': k_.strip(), 'item': it})
            elif not seen_node:
                skipped_header += 1        # русская шапка-инструкция — не нужна
            else:
                blocks.append({'k': 'raw', 'text': line})
            continue
        if line.strip().startswith('@'):
            blocks.append({'k': 'raw', 'text': line})
            continue
        if not line.strip():
            blocks.append({'k': 'blank'})
            continue
        it = add_item('text', line)
        blocks.append({'k': 'text', 'item': it})

    data = {'story': story, 'src': cfg['src'], 'title_ru': cfg['title_ru'],
            'title_en': cfg['title_en'], 'blocks': blocks, 'items': items,
            'cost': 0.0, 'log': []}
    save(story, data)
    kinds = {}
    for it in items:
        kinds[it['kind']] = kinds.get(it['kind'], 0) + 1
    print('extract %s: %d блоков, %d переводимых единиц %s, шапка пропущена (%d стр.)'
          % (story, len(blocks), len(items), kinds, skipped_header))


# ----------------------------------------------------------------- translate
def cmd_translate(story, model=None, chunk=None, only_empty=True):
    d = load(story)
    model = model or MODEL_TR
    chunk = chunk or CHUNK
    todo = [it for it in d['items'] if not (only_empty and it.get('en'))]
    if not todo:
        print('translate: всё уже переведено'); return
    sysmsg = (guide() + '\n\nТы переводишь сценарий визуальной новеллы с русского на английский. '
                       'Верни ТОЛЬКО JSON вида {"lines": [...]}.')
    cost_all = 0.0
    batches = []
    cur, cur_ch = [], 0
    for it in todo:
        n = len(it['ru'])
        if cur and cur_ch + n > chunk:
            batches.append(cur); cur, cur_ch = [], 0
        cur.append(it); cur_ch += n
    if cur:
        batches.append(cur)
    for bi, batch in enumerate(batches, 1):
        payload = json.dumps({'lines': [it['ru'] for it in batch]}, ensure_ascii=False)
        user = ('Переведи каждую строку массива "lines" на английский, по правилам из системного '
                'сообщения. Строк на входе: %d — строк в "lines" на выходе должно быть ровно %d, '
                'в том же порядке. Ответ — только JSON {"lines": [...]}.\n\n'
                % (len(batch), len(batch))) + payload
        for attempt in range(3):
            try:
                txt, cost, usage = chat(model, sysmsg, user, temperature=0.25)
                cost_all += cost
                out = grab_lines(txt, len(batch))
                break
            except Exception as e:                       # noqa: BLE001
                print('  батч %d, попытка %d: %s' % (bi, attempt + 1, str(e)[:200]))
                if attempt == 2:
                    raise
                user = user + '\n\nОшибка прошлого ответа: %s. Верни ровно JSON.' % str(e)[:200]
        for it, en in zip(batch, out):
            it['en'] = en
        print('  батч %d/%d: %d строк, %.1f кБ входа -> %.2f RUB (tok %s/%s)'
              % (bi, len(batches), len(batch), len(payload) / 1024, cost,
                 usage.get('prompt_tokens'), usage.get('completion_tokens')))
        save(story, d)
    d['cost'] = round(d.get('cost', 0.0) + cost_all, 4)
    d['log'].append({'step': 'translate', 'model': model, 'cost': round(cost_all, 4),
                     'items': len(todo)})
    save(story, d)
    print('translate: %d строк, модель %s, итого %.2f RUB' % (len(todo), model, cost_all))


# ---------------------------------------------------------------------- edit
def cmd_edit(story, model=None, chunk=None):
    d = load(story)
    model = model or MODEL_ED
    chunk = chunk or CHUNK
    todo = [it for it in d['items'] if it.get('en')]
    sysmsg = (guide() + '\n\nТы литературный редактор англоязычной прозы. Тебе дают пары '
                       '{"ru": оригинал, "en": перевод}. Отредактируй английский: он должен '
                       'читаться так, будто написан англоязычным автором, при этом смысл, '
                       'детали, имена и число строк не меняются. Верни ТОЛЬКО JSON {"lines": [...]}.')
    cost_all = 0.0
    batches, cur, cur_ch = [], [], 0
    for it in todo:
        n = len(it['ru'])
        if cur and cur_ch + n > chunk:
            batches.append(cur); cur, cur_ch = [], 0
        cur.append(it); cur_ch += n
    if cur:
        batches.append(cur)
    changed = 0
    for bi, batch in enumerate(batches, 1):
        payload = json.dumps({'pairs': [{'ru': it['ru'], 'en': it['en']} for it in batch]},
                             ensure_ascii=False)
        user = ('Отредактируй "en" в каждой паре. Пар на входе: %d — строк в "lines" на выходе '
                'должно быть ровно %d, в том же порядке. Ответ — только JSON {"lines": [...]}.\n\n'
                % (len(batch), len(batch))) + payload
        out = None
        for attempt in range(3):
            try:
                txt, cost, usage = chat(model, sysmsg, user, temperature=0.15)
                cost_all += cost
                out = grab_lines(txt, len(batch))
                break
            except Exception as e:                       # noqa: BLE001
                print('  батч %d, попытка %d: %s' % (bi, attempt + 1, str(e)[:200]))
                if attempt == 2:
                    raise
                user = user + '\n\nОшибка прошлого ответа: %s. Верни ровно JSON.' % str(e)[:200]
        for it, en in zip(batch, out):
            if en != it['en']:
                changed += 1
            it['en'] = en
        print('  батч %d/%d: %d строк, %.2f RUB (tok %s/%s)'
              % (bi, len(batches), len(batch), cost,
                 usage.get('prompt_tokens'), usage.get('completion_tokens')))
        save(story, d)
    d['cost'] = round(d.get('cost', 0.0) + cost_all, 4)
    d['log'].append({'step': 'edit', 'model': model, 'cost': round(cost_all, 4),
                     'items': len(todo), 'changed': changed})
    save(story, d)
    print('edit: %d строк, изменено %d, модель %s, итого %.2f RUB'
          % (len(todo), changed, model, cost_all))


# -------------------------------------------------------------------- render
def load_overrides(story):
    p = os.path.join(WORK, story + '.overrides.json')
    if os.path.exists(p):
        return json.load(open(p, encoding='utf-8'))
    return {}


def norm(s):
    s = s.replace("'", '’')
    s = re.sub(r' {2,}', ' ', s)
    return s.strip()


def cmd_render(story):
    d = load(story)
    missing = [it['id'] for it in d['items'] if not it.get('en')]
    if missing:
        sys.exit('не переведено %d единиц (id %s...)' % (len(missing), missing[:5]))
    its = d['items']
    ov = load_overrides(story)
    known = set(it['ru'] for it in its)
    for k in ov:
        if k not in known:
            print('  ВНИМАНИЕ: overrides-ключ не найден в сценарии: %r' % k[:80])
    applied = 0
    for it in its:
        if it['ru'] in ov:
            it['en'] = ov[it['ru']]
            applied += 1
    out = [HEADER.format(title=d['title_en']).rstrip('\n')]
    for b in d['blocks']:
        k = b['k']
        if k == 'blank':
            out.append('')
        elif k == 'raw':
            out.append(b['text'])
        elif k == 'text':
            out.append(norm(its[b['item']]['en']))
        elif k == 'node':
            out.append('# node: %s | %s | %s' % (b['id'], norm(its[b['label']]['en']), b['bg']))
        elif k == 'meta':
            out.append('# %s: %s' % (b['key'], norm(its[b['item']]['en'])))
        elif k == 'fork':
            out.append('# fork: %s | %s | %s | %s | %s'
                       % (b['node'], norm(its[b['a']]['en']), b['na'],
                          norm(its[b['b']]['en']), b['nb']))
        else:
            sys.exit('неизвестный блок %r' % b)
    text = '\n'.join(out) + '\n'
    path = os.path.join(WS, STORIES[story]['out'])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(text)
    n_nodes = sum(1 for b in d['blocks'] if b['k'] == 'node')
    n_pages = sum(1 for b in d['blocks'] if b['k'] == 'text')
    print('render -> %s: %d узлов, %d страниц, %d знаков; overrides применено %d'
          % (STORIES[story]['out'], n_nodes, n_pages, len(text), applied))


# -------------------------------------------------------------------- status
def cmd_status(story):
    d = load(story)
    its = d['items']
    done = sum(1 for it in its if it.get('en'))
    ru = sum(len(it['ru']) for it in its)
    en = sum(len(it['en'] or '') for it in its)
    print('%s: единиц %d, переведено %d, знаков ru %d -> en %d, расход %.2f RUB'
          % (story, len(its), done, ru, en, d.get('cost', 0.0)))
    for lg in d['log']:
        print('  ', lg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('story', choices=list(STORIES))
    ap.add_argument('step', choices=['extract', 'translate', 'edit', 'render', 'status'])
    ap.add_argument('--model')
    ap.add_argument('--chunk', type=int)
    a = ap.parse_args()
    if a.step == 'extract':
        cmd_extract(a.story)
    elif a.step == 'translate':
        cmd_translate(a.story, a.model, a.chunk)
    elif a.step == 'edit':
        cmd_edit(a.story, a.model, a.chunk)
    elif a.step == 'render':
        cmd_render(a.story)
    else:
        cmd_status(a.story)


if __name__ == '__main__':
    main()
