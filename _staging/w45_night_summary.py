"""Independent summary of the packaged night series: PIL only, no C#, so it is a second instrument."""
import os
import glob
from PIL import Image

d = r'E:\GNight\_staging\w45_betafix1'
files = sorted(glob.glob(os.path.join(d, 'n*.png')))
prev = None
print('%-10s %6s %7s %7s %9s' % ('frame', 'mean', 'px>20', 'px>60', 'diff_prev'))
for p in files:
    im = Image.open(p).convert('L')
    w, h = im.size
    im = im.crop((0, 31, w, h))
    px = list(im.getdata())
    mean = sum(px) / float(len(px))
    gt20 = sum(1 for v in px if v > 20)
    gt60 = sum(1 for v in px if v > 60)
    diff = ''
    if prev is not None and prev.size == im.size:
        a = prev.load()
        b = im.load()
        n = 0
        for y in range(0, h - 31, 2):
            for x in range(0, w, 2):
                if a[x, y] != b[x, y]:
                    n += 1
        diff = str(n)
    prev = im
    print('%-10s %6.2f %7d %7d %9s' % (os.path.basename(p), mean, gt20, gt60, diff))
