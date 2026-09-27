# Analyze the CURRENT eye state of the face texture and the eye mask.
# Read-only. Prints measurements only.
import numpy as np
from PIL import Image

FACE = "E:/GNight/Art/WIP/antag_face_4k.png"
MASK = "E:/GNight/Art/WIP/antag_eye_mask_4k.png"
LM   = "E:/GNight/Art/WIP/antag_landmarks.txt"

# ---- landmark eye sets (MediaPipe FaceMesh contours) ----
R16 = [33, 7, 163, 144, 145, 153, 154, 155, 133, 173, 157, 158, 159, 160, 161, 246]
L15 = [263, 249, 390, 373, 374, 380, 381, 382, 362, 398, 384, 385, 386, 387, 388]

lm = {}
for line in open(LM, encoding="utf-8"):
    line = line.strip()
    if not line or line.startswith("#"):
        continue
    p = line.split()
    lm[int(p[0])] = (float(p[1]), float(p[2]))

fi = Image.open(FACE)
mi = Image.open(MASK)
print("FACE", fi.size, fi.mode)
print("MASK", mi.size, mi.mode)

S = fi.size[0] / 1080.0
print("scale 1080->face:", S)

# ---- landmark eye bboxes mapped into face 4320 space ----
for nm, idxs in (("R16", R16), ("L15", L15)):
    xs = [lm[i][0] * S for i in idxs]
    ys = [lm[i][1] * S for i in idxs]
    cx = (min(xs) + max(xs)) / 2.0
    cy = (min(ys) + max(ys)) / 2.0
    print(f"LM {nm}: x {min(xs):.1f}-{max(xs):.1f} (w {max(xs)-min(xs):.1f})  "
          f"y {min(ys):.1f}-{max(ys):.1f} (h {max(ys)-min(ys):.1f})  c=({cx:.1f},{cy:.1f})")

xr = [(lm[i][0] * S, lm[i][1] * S) for i in R16]
xl = [(lm[i][0] * S, lm[i][1] * S) for i in L15]
rc = ((min(p[0] for p in xr) + max(p[0] for p in xr)) / 2,
      (min(p[1] for p in xr) + max(p[1] for p in xr)) / 2)
lc = ((min(p[0] for p in xl) + max(p[0] for p in xl)) / 2,
      (min(p[1] for p in xl) + max(p[1] for p in xl)) / 2)
import math
tilt = math.degrees(math.atan2(lc[1] - rc[1], lc[0] - rc[0]))
print(f"LM eye-line tilt = {tilt:.3f} deg   (R c {rc[0]:.1f},{rc[1]:.1f}  L c {lc[0]:.1f},{lc[1]:.1f})")

# ---- flat-white rectangles in the face texture ----
f = np.asarray(fi.convert("RGB")).astype(np.int16)
white = np.all(f >= 254, axis=2)
print("FACE pure-white pixels:", int(white.sum()))

# column/row projection of white to find rectangles
cols = white.sum(axis=0)
rows = white.sum(axis=1)
def runs(v, thr):
    out = []
    inr = False
    for i, x in enumerate(v):
        if x > thr and not inr:
            inr = True; s = i
        elif x <= thr and inr:
            inr = False; out.append((s, i - 1))
    if inr: out.append((s, len(v) - 1))
    return out
cr = runs(cols, 50)
rr = runs(rows, 50)
print("FACE white col runs (thr50):", cr)
print("FACE white row runs (thr50):", rr)
for (x0, x1) in cr:
    for (y0, y1) in rr:
        sub = white[y0:y1 + 1, x0:x1 + 1]
        frac = sub.mean()
        if frac > 0.90:
            print(f"  RECT x {x0}-{x1} (w {x1-x0+1})  y {y0}-{y1} (h {y1-y0+1})  fill {frac*100:.1f}%")

# ---- the mask ----
m = np.asarray(mi.convert("L"))
nb = m > 8
print("MASK nonzero px:", int(nb.sum()), "of", m.size,
      "=> %.3f%%" % (100.0 * nb.sum() / m.size))
mc = nb.sum(axis=0)
mr = nb.sum(axis=1)
print("MASK col runs:", runs(mc, 20))
print("MASK row runs:", runs(mr, 20))
for (y0, y1) in runs(mr, 20):
    for (x0, x1) in runs(mc, 20):
        sub = nb[y0:y1 + 1, x0:x1 + 1]
        if sub.mean() > 0.5 and sub.sum() > 500:
            ys, xs = np.nonzero(sub)
            print(f"  BLOB x {x0}-{x1} (w {x1-x0+1})  y {y0}-{y1} (h {y1-y0+1})  "
                  f"fill {sub.mean()*100:.1f}%  peak {int(m[y0:y1+1, x0:x1+1].max())}")
            # aspect test: is it a plain ellipse? compare bbox fill to pi/4
            import math as _m
            a = (x1 - x0 + 1); b = (y1 - y0 + 1)
            print(f"        ellipse fill would be {_m.pi/4*100:.1f}%")
