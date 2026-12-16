import difflib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(os.path.dirname(HERE), '_work')
story = sys.argv[1]
lo = int(sys.argv[2]) if len(sys.argv) > 2 else 0
hi = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6
d = json.load(open(os.path.join(WORK, story + '.taste.json'), encoding='utf-8'))
print('%s: changed %d, cost %.2f' % (story, len(d['changed']), d['cost']))
toks = re.compile(r'\S+\s*')


def wdiff(a, b):
    ax, bx = toks.findall(a), toks.findall(b)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ax, bx).get_opcodes():
        if op == 'equal':
            out.append(''.join(ax[i1:i2]))
        elif op == 'delete':
            out.append('[-' + ''.join(ax[i1:i2]).rstrip() + '-] ')
        elif op == 'insert':
            out.append('{+' + ''.join(bx[j1:j2]).rstrip() + '+} ')
        else:
            out.append('[-' + ''.join(ax[i1:i2]).rstrip() + '-]{+' + ''.join(bx[j1:j2]).rstrip() + '+} ')
    return ''.join(out).strip()


for k, ch in enumerate(d['changed']):
    if k < lo or k >= hi:
        continue
    print('\n#%d (id %d, %s)' % (k, ch['id'], ch['kind']))
    print('  ' + wdiff(ch['before'], ch['after']))
