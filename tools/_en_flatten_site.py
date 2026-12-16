import os, shutil

root = 'novella/sveta_en'
site = os.path.join(root, 'site')
if not os.path.isdir(site):
    print('нет папки', site); raise SystemExit
for name in ('index.html', 'favicon.ico'):
    a = os.path.join(site, name)
    if os.path.exists(a):
        shutil.move(a, os.path.join(root, name))
        print('move', name)
img_a, img_b = os.path.join(site, 'img'), os.path.join(root, 'img')
if os.path.isdir(img_a):
    if os.path.isdir(img_b):
        for f in os.listdir(img_a):
            shutil.move(os.path.join(img_a, f), os.path.join(img_b, f))
        os.rmdir(img_a)
    else:
        shutil.move(img_a, img_b)
    print('move img/')
shutil.rmtree(site)
print('site/ убрана')
for r, d, f in os.walk(root):
    for x in f:
        print('   ', os.path.join(r, x).replace(root + '/', ''))
