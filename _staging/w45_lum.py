import os, sys
from PIL import Image

d = r'E:\GNight\_staging\w45_betafix1'
names = ['k000.png','k002.png','live.png','hover.png','c000.png','walkA.png','walkB.png',
         'esc1.png','resume_hover.png','esc2.png','n000.png','n020.png']
hdr = '%-16s %6s %5s %4s %8s %7s' % ('file', 'mean', 'p99', 'max', 'px>20', 'px>60')
print(hdr)
for n in names:
    p = os.path.join(d, n)
    if not os.path.exists(p):
        continue
    im = Image.open(p).convert('L')
    w, h = im.size
    im = im.crop((0, 31, w, h))          # drop the 31 px PrintWindow title bar
    px = sorted(im.getdata())
    mean = sum(px) / float(len(px))
    print('%-16s %6.2f %5d %4d %8d %7d' % (
        n, mean, px[int(len(px) * 0.99)], px[-1],
        sum(1 for v in px if v > 20), sum(1 for v in px if v > 60)))
