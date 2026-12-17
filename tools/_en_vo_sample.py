#!/usr/bin/env python3
"""Проба английских голосов: один и тот же текст читают несколько голосов.

    python3 tools/_en_vo_sample.py            # пробный прогон (без трат)
    python3 tools/_en_vo_sample.py go         # сгенерировать mp3 в _work/vo_samples

Голоса — gemini-3.8-flash-tts (как в русской линии), но текст и подача
английские: проверяем, кто читает по-английски достойно.
"""
import os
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

OUT = os.path.join(WS, '.tmp', 'en_vo')
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')

MODEL = 'gemini-3.8-flash-tts'
NARR_STYLE = ('Male audiobook narrator: calm, unhurried, quiet, with a faint dry smile; '
              'no baritone drama, no newsreader pomposity. Clear diction, live pauses, '
              'as if telling it to someone close.')

NARR_TEXT = ('Half past eleven. The vent window had been open all night, and the room '
             'was cold. The apartment was quiet; the radio muttered in the kitchen, and '
             'out in the yard someone was beating a carpet, pausing between dull thuds.')

CAST = [
    ('narr_Iapetus', 'Iapetus', NARR_STYLE, NARR_TEXT),
    ('narr_Charon', 'Charon', NARR_STYLE, NARR_TEXT),
    ('narr_Orus', 'Orus', NARR_STYLE, NARR_TEXT),
    ('narr_Alnilam', 'Alnilam', NARR_STYLE, NARR_TEXT),
    ('narr_Schedar', 'Schedar', NARR_STYLE, NARR_TEXT),
    ('sveta_Despina', 'Despina',
     'Young woman, eighteen, first-year student: speaks quietly, briefly, sometimes as if '
     'not finishing the thought. No coyness, no childishness.',
     'I don’t even have a corner of my own. And there isn’t one in sight.'),
    ('kostya_Charon', 'Charon',
     'Young man, twenty, from a working family: quiet, short sentences, pauses, as if '
     'choosing his words; restrained dignity, much left unsaid.',
     'Nobody chooses where to be born. After that, everyone is on their own.'),
]


def dur(path):
    try:
        with wave.open(path) as w:
            return round(w.getnframes() / float(w.getframerate()), 2)
    except Exception:
        return -1.0


def main():
    go = 'go' in sys.argv[1:]
    only = [a for a in sys.argv[1:] if a != 'go']
    todo = [c for c in CAST if not only or c[0] in only]
    chars = sum(len(c[3]) for c in todo)
    print('голосов %d, знаков %d, оценка ~%.2f ₽' % (len(todo), chars, chars * 5.7 / 1000))
    for key, voice, _st, _tx in todo:
        print('  %-16s %s' % (key, voice))
    if not go:
        print('(пробный прогон; повтори с go)')
        return
    os.makedirs(OUT, exist_ok=True)
    spent = 0.0
    for key, voice, style, text in todo:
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
        price = float(st.get('priceRub') or 0)
        spent += price
        print('  OK %-16s %5.2f с  %.2f ₽' % (key, dur(mp3), price))
    print('итого %.2f ₽, файлы в %s' % (spent, OUT))


if __name__ == '__main__':
    main()
