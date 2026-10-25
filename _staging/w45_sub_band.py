# w45_sub_band.py -- second instrument (PIL) for the subtitle question in the packaged build.
#
# The C# probe samples the band x 200..1080, y 600..700 on the RAW PrintWindow image (which keeps the
# 31 px title bar) at threshold 200. This re-measures the same band independently, adds a per-row strip
# histogram so a bright HUD element that is not a subtitle can be told apart from a line of text, and
# reports the band's own mean and max so "0 pixels" cannot be an artefact of a dark band.
#
# ASCII only, Python 3, PIL. Usage: python _staging\w45_sub_band.py <png> [<png> ...]

import os
import sys
from PIL import Image

X0, X1 = 200, 1080
Y0, Y1 = 560, 715          # generous: a subtitle sits low-centre, the row strips show where it is


def measure(path):
    im = Image.open(path).convert('L')
    w, h = im.size
    band = im.crop((X0, Y0, min(X1, w), min(Y1, h)))
    px = list(band.getdata())
    n = len(px)
    mean = sum(px) / float(n) if n else 0.0
    over200 = sum(1 for v in px if v > 200)
    over170 = sum(1 for v in px if v > 170)
    mx = max(px) if px else 0
    strips = []
    for ys in range(Y0, min(Y1, h), 20):
        row = im.crop((X0, ys, min(X1, w), min(ys + 20, h)))
        strips.append((ys, sum(1 for v in row.getdata() if v > 200)))
    return im.size, mean, mx, over200, over170, strips


def main(argv):
    if len(argv) < 2:
        print('usage: w45_sub_band.py <png> [<png> ...]')
        return 2
    print('%-42s %9s %6s %4s %7s %7s  %s' % ('file', 'size', 'mean', 'max', 'px>200', 'px>170', 'strips y:px>200'))
    for p in argv[1:]:
        if not os.path.exists(p):
            print('%-42s MISSING' % os.path.basename(p))
            continue
        size, mean, mx, o200, o170, strips = measure(p)
        blob = ' '.join('%d:%d' % (y, c) for y, c in strips if c > 0)
        print('%-42s %9s %6.2f %4d %7d %7d  %s' % (
            os.path.basename(p), '%dx%d' % size, mean, mx, o200, o170, blob if blob else '(none)'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
