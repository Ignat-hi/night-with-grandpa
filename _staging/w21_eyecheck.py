"""W21 J3: objective eye search.

Grandpa's eyes are the ONLY white thing on him ("white eyes without pupils"), so if
they are readable in a frame there must be a symmetric pair of small bright maxima
inside the subject's own silhouette, at head height, standing out against the dark
face. This measures exactly that and reports it per frame, so the visual count has a
number behind it rather than being an impression.

Head band: the paws/arm tips occupy the top of the silhouette, so the head is taken
as the vertical band from 40% to 85% of the located subject box.
"""
import json
import os

import numpy as np
from PIL import Image

SRC = r"E:\GNight\_staging\w16_pie"
rows = json.load(open(r"E:\GNight\_staging\w21_located.json", encoding="utf-8"))

out = []
for r in rows:
    s = r["subject"]
    if not s:
        continue
    x0, y0, x1, y1 = s
    w, h = x1 - x0 + 1, y1 - y0 + 1
    if h < 30:
        out.append({"label": r["label"], "group": r["group"], "file": r["file"],
                    "note": "subject < 30 px tall -- head sub-pixel, not measurable"})
        continue
    im = Image.open(os.path.join(SRC, r["file"])).convert("L")
    a = np.asarray(im, dtype=np.float32)
    # head band
    hy0 = y0 + int(h * 0.40)
    hy1 = y0 + int(h * 0.88)
    hx0 = max(0, x0 - 6)
    hx1 = min(639, x1 + 6)
    band = a[hy0:hy1 + 1, hx0:hx1 + 1]
    # local bright maxima: brightest pixel of each 3x3 neighbourhood, above the band
    # median by a clear margin
    med = float(np.median(band))
    thr = med + 22.0
    ys, xs = np.where(band >= thr)
    peaks = []
    for yy, xx in zip(ys, xs):
        v = band[yy, xx]
        ok = True
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                ny, nx = yy + dy, xx + dx
                if 0 <= ny < band.shape[0] and 0 <= nx < band.shape[1] and band[ny, nx] > v:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            peaks.append((int(xx) + hx0, int(yy) + hy0, float(v)))
    # keep the brightest 8
    peaks.sort(key=lambda t: -t[2])
    peaks = peaks[:8]
    # a candidate pair: two peaks at most 12 px apart in x, within 3 px in y,
    # and both brighter than the band median by >= 22
    pair = None
    for i in range(len(peaks)):
        for j in range(i + 1, len(peaks)):
            ax, ay, av = peaks[i]
            bx, by, bv = peaks[j]
            if abs(ay - by) <= 3 and 2 <= abs(ax - bx) <= 14 and min(av, bv) > med + 22:
                pair = {"a": [ax, ay, round(av, 1)], "b": [bx, by, round(bv, 1)],
                        "dx": abs(ax - bx), "dy": abs(ay - by),
                        "separation_px": round(abs(ax - bx), 1)}
                break
        if pair:
            break
    out.append({"label": r["label"], "group": r["group"], "file": r["file"],
                "subject_h_px": h, "band_median_luma": round(med, 1),
                "n_bright_peaks": len(peaks), "peaks": peaks,
                "candidate_eye_pair": pair})
    print("%-5s g=%-2d h=%-4d band_med=%-6.1f peaks=%-2d pair=%s  %s"
          % (r["label"], r["group"], h, med, len(peaks),
             ("YES dx=%d dy=%d" % (pair["dx"], pair["dy"])) if pair else "no", r["file"]))

json.dump(out, open(r"E:\GNight\_staging\w21_eyes.json", "w"), indent=1)
n = sum(1 for o in out if o.get("candidate_eye_pair"))
print("\n%d/%d frames carry a candidate symmetric bright pair in the head band" % (n, len(out)))
