import json
import os
import subprocess

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
OUT = os.path.join(WS, '.tmp', 'en_vo')
FF = os.path.join(WS, '.probe', '.lib', 'imageio_ffmpeg', 'binaries',
                  'ffmpeg-linux-x86_64-v7.0.2')
rows = []
for f in sorted(os.listdir(OUT)):
    if not f.endswith('.mp3'):
        continue
    p = os.path.join(OUT, f)
    r = subprocess.run([FF, '-hide_banner', '-i', p, '-af', 'volumedetect', '-f', 'null', '-'],
                       capture_output=True, text=True)
    dur = mean = peak = None
    for line in r.stderr.splitlines():
        if 'Duration:' in line:
            h, m, s = line.split('Duration:')[1].split(',')[0].strip().split(':')
            dur = round(int(h) * 3600 + int(m) * 60 + float(s), 2)
        if 'mean_volume' in line:
            mean = float(line.split(':')[-1].replace('dB', '').strip())
        if 'max_volume' in line:
            peak = float(line.split(':')[-1].replace('dB', '').strip())
    rows.append({'file': f, 'dur': dur, 'mean': mean, 'peak': peak,
                 'bytes': os.path.getsize(p)})
for r in rows:
    print('%-22s %6.2f с  mean %6.1f dB  peak %6.1f dB  %7d Б'
          % (r['file'], r['dur'], r['mean'], r['peak'], r['bytes']))
json.dump(rows, open(os.path.join(OUT, '_report.json'), 'w', encoding='utf-8'), indent=1)
print('всего', len(rows))
