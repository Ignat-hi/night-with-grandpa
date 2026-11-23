"""w300_sample.py -- mean colour of a rectangle, so "darker" is a number, not an impression.

WHY. The cloak change is one number in one asset (BaseColor 57,57,62 sRGB). If the A/B pair
is judged by eye only, a different exposure, a lamp in shot or a different distance can
produce the answer the reader expects. Two frames, one identical crop box, two means.

Usage:
  python _staging\\w300_sample.py <image.png> <x0> <y0> <x1> <y1> [label]

Prints count, mean R/G/B, min, max and the mean luminance. ASCII only, Python 3, PIL.
"""

import sys

from PIL import Image


def main(argv):
    if len(argv) < 6:
        print(__doc__)
        return 2

    path = argv[1]
    x0, y0, x1, y1 = (int(v) for v in argv[2:6])
    label = argv[6] if len(argv) > 6 else path

    im = Image.open(path).convert('RGB')
    w, h = im.size
    x0 = max(0, min(x0, w - 1))
    y0 = max(0, min(y0, h - 1))
    x1 = max(x0 + 1, min(x1, w))
    y1 = max(y0 + 1, min(y1, h))

    box = im.crop((x0, y0, x1, y1))
    px = list(box.getdata())
    n = len(px)

    sr = sum(p[0] for p in px)
    sg = sum(p[1] for p in px)
    sb = sum(p[2] for p in px)
    lum = sum(0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2] for p in px)

    print('%s  box=(%d,%d,%d,%d) %dx%d  n=%d' % (label, x0, y0, x1, y1, x1 - x0, y1 - y0, n))
    print('  mean RGB   %.1f, %.1f, %.1f' % (sr / n, sg / n, sb / n))
    print('  mean lum   %.1f' % (lum / n))
    print('  min/max R  %d / %d' % (min(p[0] for p in px), max(p[0] for p in px)))
    print('  min/max G  %d / %d' % (min(p[1] for p in px), max(p[1] for p in px)))
    print('  min/max B  %d / %d' % (min(p[2] for p in px), max(p[2] for p in px)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
