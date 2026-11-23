"""w300_abstat.py -- the cloak delta as numbers, over the SAME box of two frames.

WHY. "Darker" judged by eye on two near-black cloaks is an impression, and this project has a
long record of impressions turning into wrong numbers. The two packaged frames come from the
same camera, the same bearing and the same park, so the box is the only thing that has to be
held constant. Three statistics, because a mean over a dark subject hides everything:

  mean      per-channel mean over the whole box (background included - reported for honesty)
  body      per-channel mean over pixels that are DARKER than the box's 60th percentile in
            BOTH frames, i.e. the cloak, not the gravel behind it
  folds     per-channel mean of the brightest 10 % of pixels inside `body`, which is where a
            base colour actually shows up (specular striping along the pleats)

Usage: python _staging\\w300_abstat.py <before.png> <after.png> <x0> <y0> <x1> <y1>
"""

import sys

from PIL import Image


def lum(p):
    return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]


def stats(name, px):
    n = float(len(px))
    m = [sum(p[i] for p in px) / n for i in range(3)]
    print('  %-7s n=%6d  mean RGB %6.2f %6.2f %6.2f  lum %6.2f'
          % (name, len(px), m[0], m[1], m[2], lum(m)))
    return m


def main(argv):
    if len(argv) < 7:
        print(__doc__)
        return 2

    a = Image.open(argv[1]).convert('RGB')
    b = Image.open(argv[2]).convert('RGB')
    box = tuple(int(v) for v in argv[3:7])
    pa = list(a.crop(box).getdata())
    pb = list(b.crop(box).getdata())
    if len(pa) != len(pb):
        print('box size mismatch')
        return 2

    print('BEFORE %s\nAFTER  %s\nbox=%s' % (argv[1].split('\\')[-1], argv[2].split('\\')[-1], str(box)))
    ma = stats('mean', pa)
    mb = stats('mean', pb)

    # A pixel belongs to the subject when it is dark in BOTH frames. The 60th percentile is
    # deliberately loose: the cloak is the darkest large object in the shot, the gravel behind
    # it the brightest, so the cut lands in the gap between them rather than on either.
    la = sorted(lum(p) for p in pa)
    lb = sorted(lum(p) for p in pb)
    cut = min(la[int(0.60 * len(la))], lb[int(0.60 * len(lb))])
    da = [p for p in pa if lum(p) <= cut]
    db = [p for p in pb if lum(p) <= cut]
    ma2 = stats('body', da)
    mb2 = stats('body', db)

    fa = sorted(da, key=lum)[int(0.90 * len(da)):]
    fb = sorted(db, key=lum)[int(0.90 * len(db)):]
    ma3 = stats('folds', fa)
    mb3 = stats('folds', fb)

    print('  delta  mean %+6.2f %+6.2f %+6.2f' % tuple(mb[i] - ma[i] for i in range(3)))
    print('  delta  body %+6.2f %+6.2f %+6.2f' % tuple(mb2[i] - ma2[i] for i in range(3)))
    print('  delta  fold %+6.2f %+6.2f %+6.2f' % tuple(mb3[i] - ma3[i] for i in range(3)))
    print('  cut=%.1f  body_px before=%d after=%d' % (cut, len(da), len(db)))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
