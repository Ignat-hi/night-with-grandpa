"""w300_diff.py -- how different are two frames, and where. ASCII only.

Usage: python _staging\\w300_diff.py <a.png> <b.png> [c.png ...]
"""

import itertools
import sys

from PIL import Image, ImageChops


def main(argv):
    paths = argv[1:]
    if len(paths) < 2:
        print(__doc__)
        return 2
    ims = {p: Image.open(p).convert('RGB') for p in paths}
    for a, b in itertools.combinations(paths, 2):
        d = ImageChops.difference(ims[a], ims[b]).convert('L')
        hist = d.histogram()
        nonzero = sum(hist[1:])
        # mean difference over the whole frame, and over the differing pixels only
        total = sum(i * c for i, c in enumerate(hist))
        mean_all = total / float(sum(hist))
        mean_diff = total / float(nonzero) if nonzero else 0.0
        print('%s vs %s' % (a.split('\\')[-1], b.split('\\')[-1]))
        print('  bbox=%s differing_px=%d mean_all=%.2f mean_where_differing=%.1f'
              % (d.getbbox(), nonzero, mean_all, mean_diff))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
