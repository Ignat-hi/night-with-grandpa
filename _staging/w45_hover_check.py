"""Did the pointer register at all? Compare the row band in live.png (pointer away) with hover1.png."""
import os
from PIL import Image

d = r'E:\GNight\_staging\w45_clickretry1'


def band_lum(path, x, y0, y1):
    im = Image.open(path).convert('L')
    vals = [im.getpixel((x, y)) for y in range(y0, y1)]
    return sum(vals) / float(len(vals))


def diff(a, b):
    ia, ib = Image.open(a).convert('RGB'), Image.open(b).convert('RGB')
    pa, pb = ia.load(), ib.load()
    n = 0
    for y in range(0, ib.size[1], 2):
        for x in range(0, ib.size[0], 2):
            if pa[x, y] != pb[x, y]:
                n += 1
    return n


for name in ['live.png', 'hover1.png', 'hover2.png']:
    p = os.path.join(d, name)
    if not os.path.exists(p):
        print(name, 'MISSING')
        continue
    # row 0 occupies image y 166..195 (client 135..164 + the 31 px title bar)
    print('%-12s row0_lum=%5.1f  row1_lum=%5.1f  row2_lum=%5.1f' % (
        name, band_lum(p, 400, 170, 191), band_lum(p, 400, 202, 223), band_lum(p, 400, 239, 260)))

print('diff live->hover1 =', diff(os.path.join(d, 'live.png'), os.path.join(d, 'hover1.png')))
print('diff hover1->hover2 =', diff(os.path.join(d, 'hover1.png'), os.path.join(d, 'hover2.png')))
