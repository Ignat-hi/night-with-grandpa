"""W22 -- independent second count: symmetric bright-pair search inside the subject box.

W21 used this as a cross-check and found its only positives were on floodlit geometry
the locator mis-picked. It is kept here for exactly the same reason: it can REFUTE a
"clearly readable" label, it cannot confirm one. The label of record remains the `read`
of every PNG (cs03_render_verification_spec 4.7 -- "do not automate it").

Usage:  py _staging/w22_eyepairs.py <tag>
"""
import sys, os, io, json, glob
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
import numpy as np
from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
tag = sys.argv[1]
rowspath = r"E:\GNight\_staging\w22_luma_%s.json" % tag
rows = json.load(io.open(rowspath, encoding="utf-8"))
by = {r["file"]: r for r in rows}

print("%-24s %6s %6s %7s %7s %7s" % ("file", "boxW", "boxH", "maxL",
                                      "pairs>=150", "pairsthr"))
for p in sorted(glob.glob(os.path.join(SRC, "%s_W22_g*.png" % tag))):
    f = os.path.basename(p)
    r = by.get(f)
    if not r or not r.get("subject"):
        print("%-24s   NO LOCATED SUBJECT" % f)
        continue
    g = np.asarray(Image.open(p).convert("L"), dtype=np.float32)
    x0, y0, x1, y1 = r["subject"]
    sub = g[y0:y1 + 1, x0:x1 + 1]
    h, w = sub.shape
    best = None
    for thr in (150, 170, 200):
        m = sub >= thr
        # two bright blobs, roughly at the same height, separated horizontally
        ys, xs = np.nonzero(m)
        cnt = 0
        if len(xs) >= 2:
            for i in range(len(xs)):
                for j in range(i + 1, len(xs)):
                    if abs(ys[i] - ys[j]) <= max(2, 0.12 * h) and \
                       abs(xs[i] - xs[j]) >= 0.25 * w:
                        cnt += 1
        if cnt:
            best = (thr, cnt)
            break
    print("%-24s %6d %6d %7.0f %7s %7s" % (f, w, h, sub.max(),
                                           best[1] if best else 0,
                                           best[0] if best else "-"))
