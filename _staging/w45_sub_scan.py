"""Scan the saved packaged-build night frames for ANY text-like bright cluster.

Why this exists: the receipt records subtitle_band_text_px=0 from a gate that only
looked at two fixed bands. A subtitle drawn somewhere else would read as zero there
and still be on screen. This scans the whole lower 55% of every saved frame and
reports the brightest isolated cluster, so "no subtitle" is a claim about the frame
rather than about the band coordinates.

Usage: python _staging/w45_sub_scan.py <dir>
"""
import sys
import os
import glob

from PIL import Image


def clusters(img, y0, thr):
    """Return (count, bbox) of pixels >= thr inside rows [y0, h)."""
    w, h = img.size
    px = img.load()
    n = 0
    xmin, xmax, ymin, ymax = w, -1, h, -1
    for y in range(y0, h):
        for x in range(w):
            if px[x, y] >= thr:
                n += 1
                if x < xmin:
                    xmin = x
                if x > xmax:
                    xmax = x
                if y < ymin:
                    ymin = y
                if y > ymax:
                    ymax = y
    if n == 0:
        return 0, None
    return n, (xmin, ymin, xmax, ymax)


def main():
    d = sys.argv[1]
    files = sorted(glob.glob(os.path.join(d, "s*.png"))) + sorted(glob.glob(os.path.join(d, "k*.png")))
    if not files:
        print("NO_FILES")
        return 1
    first = Image.open(files[0]).convert("L")
    w, h = first.size
    print("FRAME=%dx%d files=%d" % (w, h, len(files)))
    y0 = int(h * 0.45)
    best = (0, None, None)
    for f in files:
        img = Image.open(f).convert("L")
        n, bb = clusters(img, y0, 190)
        tag = ""
        if bb is not None and (bb[2] - bb[0]) >= 20:
            tag = "  <== WIDE CLUSTER"
        if n > best[0]:
            best = (n, bb, os.path.basename(f))
        print("%-10s n=%-6d bbox=%s%s" % (os.path.basename(f), n, bb, tag))
    print("MAX n=%d bbox=%s file=%s" % best)
    return 0


if __name__ == "__main__":
    sys.exit(main())
