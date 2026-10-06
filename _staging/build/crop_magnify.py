# -*- coding: utf-8 -*-
r"""
crop_magnify.py  --  crop a region out of a capture PNG and magnify it, so a claim about what is
visible in a frame can be made from the pixels rather than from a 60x60 mean.

WHY THIS EXISTS.  The gate's instrument is a luminance number over a 60x60 window, and a luminance
number cannot answer "are there two intact eyes".  Measured on this project already: the first
locator scored windows by MEAN and, on a night frame where the antagonist is a near-black
silhouette against a moonlit ground plane, it selected the GROUND (patch mean 60.21, median 60.03)
and produced twelve lum60 values for paving.  A number that is confidently about the wrong surface
is worse than no number, so the eye has to be looked at, and at 1.5 m the head occupies roughly a
fifth of a 1526x862 frame, which is not enough to judge.

    USAGE (standalone, writes only under E:\GNight\Research\evidence\):
        python crop_magnify.py <src.png> <dst.png> <x> <y> <w> <h> <scale> [--brightness N]

    --brightness N divides every channel by N before writing.  A night frame's face sits at
    Rec.601 5-15/255; without this the crop is a black rectangle and "I looked and saw nothing"
    becomes indistinguishable from "the tool failed".  The divisor is recorded in the filename so
    a brightened crop is never mistaken for the render.

READ-ONLY on its input.  Writes one PNG per call.  Touches no .uasset and no project source.
"""

import os
import sys

from PIL import Image

OUT_DIR = r"E:\GNight\Research\evidence\eyes_flicker_e4"


def crop(src, dst, x, y, w, h, scale, brightness=1.0):
    im = Image.open(src).convert("RGB")
    W, H = im.size
    if x < 0 or y < 0 or x + w > W or y + h > H:
        raise SystemExit("crop (%d,%d %dx%d) does not fit in %s which is %dx%d"
                         % (x, y, w, h, src, W, H))
    out = im.crop((x, y, x + w, y + h))
    out = out.resize((w * scale, h * scale), Image.NEAREST)
    if brightness and brightness != 1.0:
        out = out.point(lambda v: min(255, int(v / brightness)))
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    out.save(dst)
    # Re-read the file that was written and report from THAT, so the numbers describe the artifact
    # on disk and not the in-memory buffer that produced it.
    chk = Image.open(dst).convert("RGB")
    px = list(chk.getdata())
    lum = [0.299 * r + 0.587 * g + 0.114 * b for r, g, b in px]
    lum.sort()
    n = len(lum)
    print("%s  %dx%d  from %s crop(%d,%d %dx%d) x%d brightness/%.1f"
          % (dst, chk.size[0], chk.size[1], os.path.basename(src), x, y, w, h, scale, brightness))
    print("   min %.2f  p05 %.2f  p50 %.2f  p95 %.2f  p99 %.2f  max %.2f  mean %.2f"
          % (lum[0], lum[int(n * .05)], lum[n // 2], lum[int(n * .95)],
             lum[min(n - 1, int(n * .99))], lum[-1], sum(lum) / n))
    # The single brightest pixel and where it is, so "the glow is here" is a located fact.
    best = max(range(n), key=lambda i: lum[i])
    bx, by = best % chk.size[0], best // chk.size[0]
    print("   brightest pixel %.2f at (%d,%d) in the magnified crop" % (lum[best], bx, by))
    return dst


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 7:
        raise SystemExit(__doc__)
    b = 1.0
    if "--brightness" in a:
        i = a.index("--brightness")
        b = float(a[i + 1])
        del a[i:i + 2]
    crop(a[0], a[1], int(a[2]), int(a[3]), int(a[4]), int(a[5]), int(a[6]), b)