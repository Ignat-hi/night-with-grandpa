"""W21 J3: deterministic subject localisation.

The projection in w21_project.py lags the rendered frame by one screenshot hitch
(~0.45 s), during which the subject covers ~100 cm laterally, so a projected box is
not reliable to within a crop. This locates the subject from the PIXELS instead.

Signature used: the antagonist is a DARK silhouette standing ABOVE the ground line
against a bright dawn sky. So:
  1. sky_ref  = median luminance of the top 12% rows (pure sky, no subject).
  2. horizon  = the first row, scanning down, where more than half the row is
                darker than sky_ref - 18 (i.e. the ground/building band begins).
  3. subject  = the largest connected run of pixels above the horizon that are darker
                than sky_ref - 45.
A control column is printed for every frame: the count of dark pixels found, and the
bounding box, so a frame with no subject in it reports 0 rather than inventing one.
"""
import json
import os

import numpy as np
from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
OUTDIR = r"E:\GNight\_staging\w21_located"
os.makedirs(OUTDIR, exist_ok=True)

labels = ["LIVE", "A", "C", "G"]
frames = []
for lab in labels:
    for grp in range(0, 10):
        p = os.path.join(SRC, "%s_W21_g%03d.png" % (lab, grp))
        if os.path.exists(p):
            frames.append((lab, grp, p))

rows = []
for lab, grp, p in frames:
    g = np.asarray(Image.open(p).convert("L"), dtype=np.float32)
    H, W = g.shape
    sky_ref = float(np.median(g[: max(1, int(H * 0.12)), :]))
    horizon = 0
    for y in range(H):
        if float(np.mean(g[y, :] < sky_ref - 18.0)) > 0.5:
            horizon = y
            break
    if horizon == 0:
        horizon = int(H * 0.55)
    dark = (g[:horizon, :] < sky_ref - 45.0)
    # largest connected dark component by simple column-run labelling
    best = None
    colsum = dark.sum(axis=0)
    xs = np.where(colsum > 0)[0]
    # split into horizontal bands separated by fully-bright columns
    if len(xs):
        splits = np.where(np.diff(xs) > 6)[0]
        groups = np.split(xs, splits + 1)
        for xg in groups:
            if len(xg) < 2:
                continue
            sub = dark[:, xg[0]:xg[-1] + 1]
            ys = np.where(sub.sum(axis=1) > 0)[0]
            if len(ys) < 2:
                continue
            area = int(sub.sum())
            cand = (area, int(xg[0]), int(ys[0]), int(xg[-1]), int(ys[-1]), int(colsum[xg].max()))
            if best is None or area > best[0]:
                best = cand
    rec = {"label": lab, "group": grp, "file": os.path.basename(p), "sky_ref": round(sky_ref, 1),
           "horizon": horizon, "subject": None, "dark_px": 0}
    if best:
        area, x0, y0, x1, y1, tall = best
        rec.update({"subject": [x0, y0, x1, y1], "dark_px": area,
                    "w": x1 - x0 + 1, "h": y1 - y0 + 1, "tallest_col_dark": tall})
        print("%-5s g=%-2d sky=%.1f horizon=%-3d SUBJECT x[%3d..%3d] y[%3d..%3d] %3dx%-3d dark=%d  %s"
              % (lab, grp, sky_ref, horizon, x0, x1, y0, y1, x1 - x0 + 1, y1 - y0 + 1, area, rec["file"]))
    else:
        print("%-5s g=%-2d sky=%.1f horizon=%-3d NO SUBJECT (dark_px=0)  %s"
              % (lab, grp, sky_ref, horizon, 0, rec["file"]))
    rows.append(rec)

json.dump(rows, open(r"E:\GNight\_staging\w21_located.json", "w"), indent=1)
print("\n%d frames, %d with a located subject"
      % (len(rows), sum(1 for r in rows if r["subject"])))
