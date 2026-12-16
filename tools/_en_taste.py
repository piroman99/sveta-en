"""Третий, независимый проход «на слух»: только английский текст, без русского.

Читает _work/<story>.json (уже переведённое и отредактированное), гоняет по
батчам через сильную модель, просит трогать ТОЛЬКО строки, которые читаются
как перевод (неловкий порядок слов, калька, лишний пафос, странный ритм).
Пишет кандидатов в _work/<story>.taste.json; с --apply применяет их к items
и сохраняет (после этого — render и сборка).

    python3 _en_taste.py stayed
    python3 _en_taste.py stayed --apply
    python3 _en_taste.py all --model anthropic/claude-opus-5.5
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import _en_pipeline as P  # noqa: E402

MODEL = 'anthropic/claude-opus-5.5'
CHUNK = 8000
STORIES = ('ordinary_day', 'weekend', 'stayed')

SYS_TAIL = (
    '\n\nТы англоязычный литературный редактор и читатель. Тебе дают ТОЛЬКО английские строки '
    'художественной прозы (рассказ девушки 1996 года в Москве). Ты не видишь оригинал — судишь '
    'на слух. Если строка звучит так, будто её написал англоязычный автор, верни её БАЙТ В БАЙТ '
    'как есть. Меняй строку ТОЛЬКО когда она выдаёт перевод: странный порядок слов, калька, '
    'неестественная идиома, канцелярит, лишняя патетика, оборванный ритм, неверный выбор слова. '
    'Правь минимально — вкус, а не пересказ: смысл, детали, имена, факты, время, многоточия и '
    'типографика (curl-quotes “…”, закрытое тире word—word, один знак …) остаются. '
    'Число строк на выходе = числу на входе, порядок тот же. Ничего не добавлять и не '
    'выбрасывать. Верни ТОЛЬКО JSON вида {"lines": [...]}.')


def batches_of(todo, chunk):
    out, cur, cur_ch = [], [], 0
    for it in todo:
        n = len(it['en'])
        if cur and cur_ch + n > chunk:
            out.append(cur)
            cur, cur_ch = [], 0
        cur.append(it)
        cur_ch += n
    if cur:
        out.append(cur)
    return out


def run(story, model, chunk, apply, sample):
    d = P.load(story)
    todo = [it for it in d['items'] if it.get('en')]
    sysmsg = P.guide() + SYS_TAIL
    bs = batches_of(todo, chunk)
    cost_all = 0.0
    changed = []
    for bi, batch in enumerate(bs, 1):
        payload = json.dumps({'lines': [it['en'] for it in batch]}, ensure_ascii=False)
        user = ('Прочитай каждую строку массива "lines" как англоязычный читатель. Строк на входе: '
                '%d — строк в "lines" на выходе должно быть ровно %d, в том же порядке. Не трогай '
                'строку, если она уже звучит естественно. Ответ — только JSON {"lines": [...]}.\n\n'
                % (len(batch), len(batch))) + payload
        out = None
        for attempt in range(3):
            try:
                txt, cost, usage = P.chat(model, sysmsg, user, temperature=0.2)
                cost_all += cost
                out = P.grab_lines(txt, len(batch))
                break
            except Exception as e:  # noqa: BLE001
                print('  батч %d, попытка %d: %s' % (bi, attempt + 1, str(e)[:200]))
                if attempt == 2:
                    raise
                user = user + '\n\nОшибка прошлого ответа: %s. Верни ровно JSON.' % str(e)[:200]
        nch = 0
        for it, new in zip(batch, out):
            if new != it['en']:
                nch += 1
                changed.append({'id': it['id'], 'kind': it['kind'],
                                'before': it['en'], 'after': new})
        print('  батч %d/%d: %d строк, изменено %d, %.2f RUB (tok %s/%s)'
              % (bi, len(bs), len(batch), nch, cost,
                 usage.get('prompt_tokens'), usage.get('completion_tokens')))
    res = {'story': story, 'model': model, 'cost': round(cost_all, 4),
           'items': len(todo), 'changed': changed}
    with open(os.path.join(P.WORK, story + '.taste.json'), 'w', encoding='utf-8') as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print('taste %s: %d строк, изменено %d (%.1f%%), модель %s, %.2f RUB'
          % (story, len(todo), len(changed), 100.0 * len(changed) / max(1, len(todo)),
             model, cost_all))
    for ch in changed[:sample]:
        print('\n  #%d [%s]' % (ch['id'], ch['kind']))
        print('   - ' + ch['before'])
        print('   + ' + ch['after'])
    if apply:
        byid = {it['id']: it for it in d['items']}
        for ch in changed:
            byid[ch['id']]['en'] = ch['after']
        d['cost'] = round(d.get('cost', 0.0) + cost_all, 4)
        d['log'].append({'step': 'taste', 'model': model, 'cost': round(cost_all, 4),
                         'items': len(todo), 'changed': len(changed)})
        P.save(story, d)
        print('  применено к items (%s)' % story)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('story', choices=list(STORIES) + ['all'])
    ap.add_argument('--model', default=MODEL)
    ap.add_argument('--chunk', type=int, default=CHUNK)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--sample', type=int, default=0)
    a = ap.parse_args()
    for s in (STORIES if a.story == 'all' else (a.story,)):
        print('=== %s' % s)
        run(s, a.model, a.chunk, a.apply, a.sample)


if __name__ == '__main__':
    main()
