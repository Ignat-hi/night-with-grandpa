"""w249_mask.py -- the cape's SILHOUETTE, not its pixels.

WHY. In the frozen-pose frames the rigid controls (face, gravel, railing, column) differ by
<= 0.35 % while the cape region differs by ~33 % -- so the difference is genuinely the sheet, but
a per-pixel score cannot say WHAT changed, and the sheet's own normal-map texture moves with it.
The shape is the claim, so measure the shape:

    cape mask = bright AND neutral  (the sheet is near-white; the endoskeleton is warm brown, the
               background dark, the gravel warm-grey and darker)

and then report, per frame: pixel count, bounding box, the lowest (hem) row, and the width of the
mask at several heights. Both the A/B (z1 vs z0) and the drift (z1 vs z1b vs z1c) become numbers.

Read-only; writes _staging/w249_mask.json.
"""

import json

from PIL import Image

SHOTS = r"E:\GNight\Saved\shots"
OUT = r"E:\GNight\_staging\w249_mask.json"
TAGS = ["z0", "z1", "z1b", "z1c", "imp_out", "swing", "zsettle"]

# the subject band; wide enough that the cape's outer edges are inside it
BAND = (0.30, 0.05, 0.72, 1.00)
V_MIN = 85          # brightness floor for "the sheet is lit"
SAT_MAX = 18        # |max-min| across the channels: the sheet is neutral, the metal is not


def cape_mask(im):
    w, h = im.size
    l, t, r, bt = (int(BAND[0] * w), int(BAND[1] * h), int(BAND[2] * w), int(BAND[3] * h))
    crop = im.crop((l, t, r, bt)).convert("RGB")
    cw, ch = crop.size
    px = crop.load()
    rows = []
    for y in range(ch):
        xs = []
        for x in range(cw):
            rr, gg, bb = px[x, y]
            v = 0.299 * rr + 0.587 * gg + 0.114 * bb
            if v >= V_MIN and (max(rr, gg, bb) - min(rr, gg, bb)) <= SAT_MAX:
                xs.append(x)
        rows.append(xs)
    return crop.size, rows


def report(tag):
    im = Image.open("%s/w247_%s.png" % (SHOTS, tag))
    (cw, ch), rows = cape_mask(im)
    count = sum(len(xs) for xs in rows)
    ys = [y for y, xs in enumerate(rows) if len(xs) >= 3]
    if not ys:
        return {"tag": tag, "pixels": 0}
    lo, hi = min(ys), max(ys)
    widths = {}
    for frac in (0.30, 0.50, 0.70, 0.85, 0.95):
        y = ys[0] + int((ys[-1] - ys[0]) * frac)
        xs = rows[min(y, ch - 1)]
        widths["w%d" % int(frac * 100)] = (max(xs) - min(xs) + 1) if len(xs) >= 3 else 0
    return {"tag": tag, "pixels": count,
            "hem_row": lo, "top_row": hi,
            "hem_frac": round(lo / float(ch), 4),
            "hem_width": widths["w95"],
            "span": lo - hi + 1, "widths": widths}


res = [report(t) for t in TAGS]
base = next(r for r in res if r["tag"] == "z1")
print("%-9s %8s %8s %9s %9s" % ("tag", "pixels", "hem_row", "hem_frac", "span"))
for r in res:
    print("%-9s %8d %8d %9.4f %9d   d_px=%+7d  d_hem=%+5d"
          % (r["tag"], r["pixels"], r["hem_row"], r["hem_frac"], r["span"],
             r["pixels"] - base["pixels"], r["hem_row"] - base["hem_row"]))
print()
print("widths at 30/50/70/85/95 %% of the mask's vertical span:")
for r in res:
    print("%-9s %s" % (r["tag"], r["widths"]))

with open(OUT, "w") as fh:
    json.dump({"band": BAND, "v_min": V_MIN, "sat_max": SAT_MAX, "frames": res}, fh, indent=1)
print("\nwrote", OUT)