"""W23 J1 -- the head-vs-dark-box offset is the real discriminator. Fit it, do not assume.

Why: the W21 locator's dark box is the SILHOUETTE, whose top is the head. The projection
of a height h must land at that top. Fitting h against 32 frames tells us where the head
actually projects, and the offset (projected - measured) is then a measured quantity.

This script sweeps h from 60 to 300 cm and reports the mean residual, so the head height
is derived rather than inherited. Then the crops.

Usage:  py _staging/w23_hfit.py AFTER1
"""
import json
import math
import os

import numpy as np
from PIL import Image

CAM = (1550.0, 60.0, 415.0)
AIM = (900.0, 700.0, 348.2)
W, H = 640, 360
LUMA = r"E:\GNight\_staging\w22_luma_%s.json"


def sub(a, b):
    return np.array([a[0] - b[0], a[1] - b[1], a[2] - b[2]], dtype=float)


def main(tag):
    luma = {r["file"]: r for r in json.load(open(LUMA % tag, encoding="utf-8"))}
    res = json.load(open(r"E:\GNight\_staging\w22_result_L_HomeDawn.json", encoding="utf-8"))
    s, seen = [], set()
    for x in res["samples"]:
        fn = os.path.basename(x["shot"])
        if fn in seen or not os.path.exists(x["shot"]) or not x.get("threat_loc"):
            continue
        if not fn.startswith(tag):
            continue
        seen.add(fn)
        s.append(x)

    f = sub(AIM, CAM)
    f /= np.linalg.norm(f)
    r = np.cross([0.0, 0.0, 1.0], f)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    hfov = s[0]["lens"]["fov_derived"]
    fpx = (W * 0.5) / math.tan(math.radians(hfov) * 0.5)

    def pos(p, h):
        v = sub((p[0], p[1], p[2] + h), CAM)
        return W * 0.5 + fpx * float(np.dot(v, r)) / float(np.dot(v, f)), \
               H * 0.5 - fpx * float(np.dot(v, u)) / float(np.dot(v, f))

    print("%-8s %-10s %-10s %-9s %s" % ("h_cm", "dx_mean", "dy_mean", "dy_top", "dy_bot"))
    best = None
    for h in range(40, 320, 8):
        dxs, dtop, dbot = [], [], []
        for x in s:
            rr = luma.get(os.path.basename(x["shot"]))
            if not rr or not rr.get("subject"):
                continue
            x0, y0, x1, y1 = rr["subject"]
            px, py = pos(x["threat_loc"], h)
            dxs.append(px - (x0 + x1) / 2.0)
            dtop.append(py - y0)
            dbot.append(py - y1)
        if not dxs:
            continue
        row = (h, float(np.mean(dxs)), float(np.mean(dtop)), float(np.mean(dbot)),
               float(np.std(dxs)))
        print("h=%-4.0f dx=%+7.2f  dy_top=%+7.2f  dy_bot=%+7.2f  sd(dx)=%.1f"
              % (row[0], row[1], row[2], row[3], row[4]))
        if best is None or abs(row[2]) < abs(best[2]):
            best = row
    print("\nbest fit by |dy_top|: h=%.0f  dx=%+.2f  dy_top=%+.2f  dy_bot=%+.2f"
          % (best[0], best[1], best[2], best[3]))


if __name__ == "__main__":
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else "AFTER1")
