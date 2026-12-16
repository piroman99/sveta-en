import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'novella', 'sveta', 'tools'))
import importlib.util
spec = importlib.util.spec_from_file_location('_sveta_build', 'novella/sveta/tools/_sveta_build.py')
m = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(m)
except SystemExit as e:
    print('import exit', e)
except Exception as e:
    print('import err', type(e).__name__, e)

nodes, music = m.parse_script('novella/sveta_en/assets/script_ordinary_day.en.txt')
print('узлов', len(nodes), '| страниц', sum(len(n['pages']) for n in nodes), '| музыка', music)
for n in nodes:
    print('  %-11s %-16s %2d стр.  bg=%s' % (n['id'], n['label'], len(n['pages']), n['bg']))
