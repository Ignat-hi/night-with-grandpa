# w45_title_box.py -- is the front end still drawn? Count the title glyphs, no eyes required.
#
# The gate's instrument, extracted so it can be re-run over saved captures: count pixels brighter than
# 180 inside the title's own box (x 40..340, y 55..130). The shipped front end measures ~2055 there; a
# closed front end measures 0. The box is fixed in IMAGE coordinates, which include the 31 px
# PrintWindow title bar, so it works on any capture from this harness.
#
# ASCII only, Python 3, PIL. Usage: python _staging\w45_title_box.py <png-or-dir> [...]

import os
import sys
from PIL import Image

BOX = (40, 55, 340, 130)
BRIGHT = 180


def title_px(path):
    im = Image.open(path).convert('L').crop(BOX)
    return sum(1 for v in im.getdata() if v > BRIGHT)


def iter_pngs(arg):
    if os.path.isdir(arg):
        for name in sorted(os.listdir(arg)):
            if name.lower().endswith('.png'):
                yield os.path.join(arg, name)
    else:
        yield arg


def main(argv):
    if len(argv) < 2:
        print('usage: w45_title_box.py <png-or-dir> [...]')
        return 2
    print('%-52s %8s  %s' % ('file', 'title_px', 'front_end'))
    for arg in argv[1:]:
        for p in iter_pngs(arg):
            n = title_px(p)
            print('%-52s %8d  %s' % (p, n, 'DRAWN' if n > 300 else 'gone'))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
