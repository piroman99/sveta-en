#!/usr/bin/env python3
"""Кастинг молодых голосов (Света 18, Костя 20): перебор голосов + монтаж.

    python3 tools/_en_vo_cast2.py            # пробный прогон (без трат)
    python3 tools/_en_vo_cast2.py go         # сгенерировать и склеить

Пишет .tmp/en_vo/cast_female.mp3 и cast_male.mp3 — подряд, через 0.7 с паузы,
в порядке, который печатается (его и называть Ивану).
"""
import os
import shutil
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
WS = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
if not os.environ.get('PLUSVIBE_API_KEY'):
    os.environ['PLUSVIBE_API_KEY'] = open(
        os.path.join(WS, 'novella', 'zaryanka', '.pv_key'), encoding='utf-8').read().strip()
import pv  # noqa: E402

OUT = os.path.join(WS, '.tmp', 'en_vo', 'cast2')
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
MODEL = 'gemini-3.8-flash-tts'

F_STYLE = ('Young woman of eighteen: light, clear, unforced voice; not a mature woman, '
           'no husky or smoky timbre, no coyness, no childish squeak. Speaks quietly and '
           'briefly, sometimes as if not finishing the thought.')
M_STYLE = ('Young man of nineteen or twenty: light, unforced voice, not deep and not a '
           'grown man; quiet, short sentences, small pauses; restrained dignity, much left '
           'unsaid. Not a boy.')

FEMALE = ['Aoede', 'Callirrhoe', 'Kore', 'Leda', 'Autonoe', 'Despina', 'Vindemiatrix',
          'Pulcherrima', 'Sulafat', 'Zephyr']
MALE = ['Puck', 'Charon', 'Fenrir', 'Orus', 'Enceladus', 'Iapetus', 'Umbriel', 'Algenib',
        'Rasalgethi', 'Achird']

F_TEXT = ('I don’t even have a corner of my own. And there isn’t one in sight. '
          'I can’t even get a kitten—Mom wouldn’t allow it.')
M_TEXT = ('Nobody chooses where to be born. After that, everyone is on their own. '
          'It’s easy with you. Like with a brother.')


def dur(path):
    try:
        with wave.open(path) as w:
            return round(w.getnframes() / float(w.getframerate()), 2)
    except Exception:
        return -1.0


def one(key, voice, style, text):
    opts = {'gemini_voice': voice, 'engine': 'flash', 'style_instructions': style}
    files, st = pv.generate_to_files(MODEL, text, opts, outdir=OUT, name=key,
                                     max_price_rub=6)
    got = files[0]
    mp3 = os.path.join(OUT, key + '.mp3')
    if os.path.splitext(got)[1].lower() != '.mp3':
        r = subprocess.run([FF, '-y', '-i', got, '-ar', '44100', '-ac', '1',
                            '-b:a', '96k', mp3], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError('ffmpeg: ' + r.stderr[-200:])
        for f in files:
            if os.path.exists(f) and f != mp3:
                os.remove(f)
    return mp3, float(st.get('priceRub') or 0)


def montage(paths, out):
    gap = os.path.join(OUT, '_gap.wav')
    subprocess.run([FF, '-y', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono',
                    '-t', '0.7', gap], capture_output=True)
    lst = os.path.join(OUT, '_list.txt')
    with open(lst, 'w', encoding='utf-8') as fh:
        for i, p in enumerate(paths):
            fh.write("file '%s'\n" % p.replace("'", "'\\''"))
            if i != len(paths) - 1:
                fh.write("file '%s'\n" % gap)
    r = subprocess.run([FF, '-y', '-f', 'concat', '-safe', '0', '-i', lst,
                        '-c:a', 'libmp3lame', '-b:a', '96k', out],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('concat: ' + r.stderr[-300:])
    return out


def main():
    go = 'go' in sys.argv[1:]
    print('женских %d, мужских %d, знаков %d, оценка ~%.2f ₽'
          % (len(FEMALE), len(MALE), len(FEMALE) * len(F_TEXT) + len(MALE) * len(M_TEXT),
             (len(FEMALE) * len(F_TEXT) + len(MALE) * len(M_TEXT)) * 5.0 / 1000))
    if not go:
        print('(пробный прогон; повтори с go)')
        return
    os.makedirs(OUT, exist_ok=True)
    spent = 0.0
    made = {'female': [], 'male': []}
    for kind, voices, style, text in (('female', FEMALE, F_STYLE, F_TEXT),
                                      ('male', MALE, M_STYLE, M_TEXT)):
        for n, voice in enumerate(voices, 1):
            key = '%s_%02d_%s' % (kind, n, voice)
            try:
                mp3, price = one(key, voice, style, text)
            except Exception as e:  # noqa: BLE001
                print('  FAIL %-22s %s' % (voice, str(e)[:120]))
                continue
            spent += price
            made[kind].append((voice, mp3))
            print('  %2d %-14s %5.2f с  %.2f ₽' % (n, voice, dur(mp3), price))
    print('итого %.2f ₽' % spent)
    for kind in ('female', 'male'):
        if len(made[kind]) < 2:
            continue
        out = montage([p for _v, p in made[kind]], os.path.join(OUT, '..', 'cast_%s.mp3' % kind))
        print('%s: %s (%d голосов) %s'
              % (kind, os.path.basename(out), len(made[kind]),
                 ', '.join(v for v, _p in made[kind])))
        print('   порядок: %s' % ', '.join('%d %s' % (i, v)
                                           for i, (v, _p) in enumerate(made[kind], 1)))


if __name__ == '__main__':
    main()
