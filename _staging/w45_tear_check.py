# w45_tear_check.py -- a torn PrintWindow capture is detectable without eyes.
#
# A clean frame has ONE OS caption: dark glyph pixels in the title band occupy a narrow x range near the
# left edge (the window icon plus the text "NightWithGrandpa", roughly x 20..95). A torn frame repeats
# that caption across the width, so the rightmost dark glyph pixel in the title band jumps to x ~ 1000
# or beyond. Scanning stops at x 1100 so the min/max/close buttons (x > 1140) cannot masquerade as text.
#
# This exists because one torn frame had already been read as a lighting measurement before anyone
# noticed the tell. The tell is checkable in a loop, so it should never be an eyeball job again.
#
# ASCII only, Python 3, PIL. Usage: python _staging\w45_tear_check.py <dir-or-png> [...]

import os
import sys
from PIL import Image

Y0, Y1 = 6, 27
XMAX = 1100
DARK = 110
# A clean caption ends well before this; anything past it is a second copy of the caption.
CLEAN_RIGHT_EDGE = 200


def check(path):
    im = Image.open(path).convert('L')
    px = im.load()
    count = 0
    right = -1
    for y in range(Y0, Y1):
        for x in range(0, min(XMAX, im.size[0])):
            if px[x, y] < DARK:
                count += 1
                if x > right:
                    right = x
    return count, right


def iter_pngs(arg):
    if os.path.isdir(arg):
        for name in sorted(os.listdir(arg)):
            if name.lower().endswith('.png'):
                yield os.path.join(arg, name)
    else:
        yield arg


def main(argv):
    if len(argv) < 2:
        print('usage: w45_tear_check.py <dir-or-png> [...]')
        return 2
    print('%-46s %7s %7s  %s' % ('file', 'glyphs', 'right', 'verdict'))
    torn = 0
    total = 0
    for arg in argv[1:]:
        for p in iter_pngs(arg):
            total += 1
            count, right = check(p)
            ok = right <= CLEAN_RIGHT_EDGE
            if not ok:
                torn += 1
            print('%-46s %7d %7d  %s' % (p, count, right, 'clean' if ok else 'TORN'))
    print('torn=%d of %d' % (torn, total))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
