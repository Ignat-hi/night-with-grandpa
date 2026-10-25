# w45_veil_measure.py -- was the front end really covering the scene, and did it really leave?
#
# The gate's `title_text_px` proves the TITLE left. It does not prove the VEIL left. This measures the
# frame twice: mean luminance and the count of pixels above 20, over the content area only (the 31 px
# PrintWindow title bar is excluded so the numbers are comparable with the C# instrument's Mean).
#
# Region x 4..1276, y 31..720 = 1272 * 689 = 876408 px, which is the count quoted in the receipt.
#
# ASCII only, Python 3, PIL. Usage: python _staging\w45_veil_measure.py <a.png> [b.png ...]

import sys
from PIL import Image

BOX = (4, 31, 1276, 720)
DARK = 20


def measure(path):
    im = Image.open(path).convert('L').crop(BOX)
    px = list(im.getdata())
    n = len(px)
    total = sum(px)
    above = sum(1 for v in px if v > DARK)
    return n, total / float(n) if n else 0.0, above


def main(argv):
    if len(argv) < 2:
        print('usage: w45_veil_measure.py <a.png> [b.png ...]')
        return 2
    print('%-34s %10s %8s %10s' % ('file', 'px', 'mean', 'above_%d' % DARK))
    for p in argv[1:]:
        n, mean, above = measure(p)
        print('%-34s %10d %8.2f %10d' % (p.split('\\')[-1], n, mean, above))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
