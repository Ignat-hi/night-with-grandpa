"""w300_highlights.py -- how much near-white specular the subject's box carries.

WHY. The cloak's recorded defect was `chrome`: sharp white streak highlights where a rough cloth
should have none, because its Metallic came from a texture mask and its Base Colour from a
texture. The new material pins Metallic 0, Roughness 0.9 and flat charcoal, so the change that
matters is the loss of those blown highlights - and a mean RGB barely moves when 2 % of the box
is white. This counts them instead.

Usage: python _staging\\w300_highlights.py <a.png> <b.png> <x0> <y0> <x1> <y1> [threshold]
"""

import sys

from PIL import Image


def report(tag, px, thr):
    n = float(len(px))
    hot = [p for p in px if p[0] >= thr and p[1] >= thr and p[2] >= thr]
    mid = [p for p in px if min(p) >= thr * 0.6]
    print('  %-6s px=%6d  >=%d all-ch: %5d (%.2f%%)   >=%d: %5d (%.2f%%)'
          % (tag, len(px), thr, len(hot), 100.0 * len(hot) / n,
             int(thr * 0.6), len(mid), 100.0 * len(mid) / n))
    return len(hot)


def main(argv):
    if len(argv) < 7:
        print(__doc__)
        return 2
    thr = int(argv[7]) if len(argv) > 7 else 120
    a = Image.open(argv[1]).convert('RGB')
    b = Image.open(argv[2]).convert('RGB')
    box = tuple(int(v) for v in argv[3:7])
    pa = list(a.crop(box).getdata())
    pb = list(b.crop(box).getdata())
    print('box=%s threshold=%d' % (str(box), thr))
    ha = report('before', pa, thr)
    hb = report('after', pb, thr)
    print('  specular highlight pixels: %d -> %d  (%+d, %+.1f%% of box)'
          % (ha, hb, hb - ha, 100.0 * (hb - ha) / float(len(pa))))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
