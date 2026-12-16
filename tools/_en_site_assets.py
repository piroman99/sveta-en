import os, shutil

src = 'out/sprinthost/site'
dst = 'novella/sveta_en'
names = ['favicon.ico', 'img/icon.png', 'img/poster.jpg',
         'img/thumb_1.jpg', 'img/thumb_2.jpg', 'img/thumb_3.jpg']
for n in names:
    a = os.path.join(src, n)
    b = os.path.join(dst, n)
    os.makedirs(os.path.dirname(b), exist_ok=True)
    if not os.path.exists(a):
        print('нет файла', a); continue
    shutil.copy2(a, b)
    print('%-22s %8d Б' % (n, os.path.getsize(b)))
