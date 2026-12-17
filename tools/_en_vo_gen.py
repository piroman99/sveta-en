#!/usr/bin/env python3
"""English voice-over for the sveta-en stories (gemini-3.8-flash-tts).

    python3 tools/_en_vo_gen.py weekend            # what is missing, no spend
    python3 tools/_en_vo_gen.py weekend go         # synthesise the missing bits
    python3 tools/_en_vo_gen.py all go             # all three stories

Plan:   _work/vo_plan_<story>.json   (roles, texts, page/node keys)
Cast:   _work/vo_cast.json           (optional overrides, wins over the plan)
        {"narr": "Alnilam", "sveta": "Aoede", "kostya": "Charon",
         "styles": {"sveta": "..."}}
Out:    _work/vo_raw_<story>/<key>_0.wav   (master, mean level -20 dB)
        _work/vo_mp3_<story>/<key>_0.mp3   (what the build copies)
        _work/vo_manifest_<story>.json     (key -> text/voice/dur/price)

Idempotent: a segment counts as done only when the manifest text, role, voice
and style all match the plan — changing a voice therefore re-records it.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # novella/sveta_en
WS = os.path.dirname(os.path.dirname(ROOT))       # workspace

sys.path.insert(0, os.path.join(WS, 'novella', 'zaryanka', 'tools'))
if not os.environ.get('PLUSVIBE_API_KEY'):
    kp = os.path.join(WS, 'novella', 'zaryanka', '.pv_key')
    if os.path.exists(kp):
        os.environ['PLUSVIBE_API_KEY'] = open(kp, encoding='utf-8').read().strip()
import pv  # noqa: E402

FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
WORK = os.path.join(ROOT, '_work')
MODEL = 'gemini-3.8-flash-tts'
CAP = float(os.environ.get('VO_CAP', '150'))
STORIES = ('ordinary_day', 'weekend', 'stayed')


def say_of(text):
    """Text for the synthesiser: no typographic quotes, dashes as commas."""
    t = text.replace('\u201c', '').replace('\u201d', '').replace('\u2018', '')
    t = t.replace('\u2019', "'").replace('\u00ab', '').replace('\u00bb', '')
    t = re.sub(r'\s*[\u2014\u2013]\s*', ', ', t)
    t = re.sub(r'\s+', ' ', t).strip(' ,')
    return t


def wav_dur(path):
    try:
        with wave.open(path) as w:
            return round(w.getnframes() / float(w.getframerate()), 2)
    except Exception:
        return -1.0


def _vol(path):
    r = subprocess.run([FF, '-hide_banner', '-i', path, '-af', 'volumedetect',
                        '-f', 'null', '-'], capture_output=True, text=True)
    mean = peak = None
    for line in r.stderr.splitlines():
        if 'mean_volume' in line:
            mean = float(line.split(':')[-1].replace('dB', '').strip())
        if 'max_volume' in line:
            peak = float(line.split(':')[-1].replace('dB', '').strip())
    return mean, peak


def normalize_wav(path, target=-20.0, peak_max=-1.5):
    mean, peak = _vol(path)
    if mean is None or peak is None:
        return 0.0
    gain = target - mean
    if peak + gain > peak_max:
        gain = peak_max - peak
    if abs(gain) < 0.5:
        return 0.0
    tmp = path + '.norm.wav'
    r = subprocess.run([FF, '-y', '-i', path, '-af', 'volume=%.2fdB' % gain,
                        '-ar', '44100', '-ac', '1', tmp], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('ffmpeg (norm): ' + r.stderr[-200:])
    os.replace(tmp, path)
    return round(gain, 1)


def load_cast():
    p = os.path.join(WORK, 'vo_cast.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def run_story(story, go, cast, spent_box):
    PLAN = os.path.join(WORK, 'vo_plan_%s.json' % story)
    MAN = os.path.join(WORK, 'vo_manifest_%s.json' % story)
    RAW = os.path.join(WORK, 'vo_raw_%s' % story)
    MP3 = os.path.join(WORK, 'vo_mp3_%s' % story)
    plan = json.load(open(PLAN, encoding='utf-8'))
    voices = plan['voices']
    styles = cast.get('styles') or {}

    def role_cfg(role):
        v = dict(voices[role])
        if cast.get(role):
            v['voice'] = cast[role]
        if styles.get(role):
            v['style'] = styles[role]
        return v

    man = json.load(open(MAN, encoding='utf-8')) if os.path.exists(MAN) else {}
    force = set(x.strip() for x in os.environ.get('VO_FORCE', '').split(',') if x.strip())

    todo = []
    for rec in plan['pages']:
        for k, seg in enumerate(rec['segs']):
            key = '%s_%02d_%d' % (rec['node'], rec['p'], k)
            text = say_of(seg['text'])
            v = dict(role_cfg(seg['role']))
            if seg.get('style'):          # по-сегментная подача из плана
                v['style'] = seg['style']
            sig = hashlib.md5(('%s|%s|%s|%s' % (text, seg['role'], v['voice'],
                                                v.get('style') or '')).encode('utf-8')
                              ).hexdigest()[:16]
            m = man.get(key)
            have = (m and m.get('sig') == sig
                    and os.path.exists(os.path.join(MP3, key + '_0.mp3'))
                    and os.path.exists(os.path.join(RAW, key + '_0.wav')))
            if key in force:
                have = False
            if not have:
                todo.append((key, text, seg['role'], v, sig))

    chars = sum(len(t) for _, t, _, _, _ in todo)
    print('\n== %s: сегментов %d, не хватает %d, знаков %d, оценка ~%.2f ₽'
          % (story, sum(len(r['segs']) for r in plan['pages']), len(todo), chars,
             chars * 4.96 / 1000))
    if not todo:
        return
    if not go:
        for key, text, role, v, sig in todo[:12]:
            print('  %-18s %-7s %-10s %s' % (key, role, v['voice'], text[:60]))
        if len(todo) > 12:
            print('  ... и ещё %d' % (len(todo) - 12))
        return

    os.makedirs(RAW, exist_ok=True)
    os.makedirs(MP3, exist_ok=True)
    for key, text, role, v, sig in todo:
        if spent_box['spent'] >= CAP:
            print('STOP: cap %.0f ₽' % CAP)
            return
        model = v.get('model') or MODEL
        opts = {}
        if model.startswith('gemini'):
            opts['gemini_voice'] = v['voice']
            opts['engine'] = 'flash'
            if v.get('style'):
                opts['style_instructions'] = v['style']
        else:
            opts['voice'] = v['voice']
        try:
            files, st = pv.generate_to_files(model, text, opts, outdir=RAW,
                                            name=key + '_0', max_price_rub=6)
            got = files[0]
            wav = os.path.join(RAW, key + '_0.wav')
            if os.path.splitext(got)[1].lower() != '.wav':
                r = subprocess.run([FF, '-y', '-i', got, '-ar', '44100', '-ac', '1', wav],
                                   capture_output=True, text=True)
                if r.returncode != 0:
                    raise RuntimeError('ffmpeg (to wav): ' + r.stderr[-200:])
                for f in files:
                    if os.path.exists(f):
                        os.remove(f)
            else:
                if os.path.abspath(got) != os.path.abspath(wav):
                    os.replace(got, wav)
                for f in files[1:]:
                    if os.path.exists(f):
                        os.remove(f)
            gain = normalize_wav(wav)
            mp3 = os.path.join(MP3, key + '_0.mp3')
            r = subprocess.run([FF, '-y', '-i', wav, '-ar', '44100', '-ac', '1',
                                '-b:a', '96k', mp3], capture_output=True, text=True)
            if r.returncode != 0:
                raise RuntimeError('ffmpeg: ' + r.stderr[-200:])
            price = float(st.get('priceRub') or 0)
            spent_box['spent'] += price
            man[key] = {'sig': sig, 'role': role, 'voice': v['voice'], 'model': model,
                        'file': key + '_0.wav', 'text': text,
                        'dur': wav_dur(wav), 'price': round(price, 2)}
            with open(MAN, 'w', encoding='utf-8') as fh:
                json.dump(man, fh, ensure_ascii=False, indent=1)
            print('  OK %-18s %-7s %-10s %5.2f с %s %.2f ₽'
                  % (key, role, v['voice'], man[key]['dur'],
                     ('уровень %+.1f дБ' % gain) if gain else '', price))
        except Exception as e:
            print('  FAIL %s (%s): %s' % (key, role, e))


def main():
    args = [a for a in sys.argv[1:]]
    go = 'go' in args
    args = [a for a in args if a != 'go']
    stories = [a for a in args if a in STORIES]
    if not stories or 'all' in args:
        stories = list(STORIES)
    cast = load_cast()
    if cast:
        print('каст:', {k: v for k, v in cast.items() if k in ('narr', 'sveta', 'kostya')})
    box = {'spent': 0.0}
    for s in stories:
        run_story(s, go, cast, box)
    if go:
        print('\nитого потрачено %.2f ₽' % box['spent'])


if __name__ == '__main__':
    main()
