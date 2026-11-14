"""w248_diff.py -- score the w247 frames, where the body pose is frozen.

Every pair is scored over three regions and the background is the control. The instrument is only
trustworthy if `z1` vs `z1b` (blend 1 vs blend 1, identical settings, same frozen pose) is near
zero: that is the noise floor, and without it a large `z1` vs `z0` proves nothing.
"""

import json

from PIL import Image, ImageChops

SHOTS = r"E:\GNight\Saved\shots"
OUT = r"E:\GNight\_staging\w248_diff.json"

PAIRS = [
    ("z1", "z0", "blend 1 vs blend 0, SAME frozen pose (the A/B)"),
    ("z1", "z1b", "blend 1 vs blend 1 (noise floor)"),
    ("z1", "z1c", "settled vs settled, 40 ticks apart (converged?)"),
    ("z1c", "swing", "body back in place, sheet still moving (inertia)"),
    ("z1c", "zsettle", "after the impulse: swinging vs settled"),
    ("z1", "zsettle", "pre-impulse vs post-impulse settled"),
]

REGIONS = {
    "cape": (0.38, 0.30, 0.62, 0.99),
    "background": (0.70, 0.05, 0.98, 0.35),
}


def load(tag):
    return Image.open("%s/w247_%s.png" % (SHOTS, tag)).convert("RGB")


def score(a, b, box):
    w, h = a.size
    l, t, r, bt = (int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))
    ca, cb = a.crop((l, t, r, bt)), b.crop((l, t, r, bt))
    d = ImageChops.difference(ca, cb).convert("L")
    px = list(d.getdata())
    n = len(px)
    over8 = sum(1 for v in px if v > 8)
    over32 = sum(1 for v in px if v > 32)
    return {"pixels": n, "pct_over8": round(100.0 * over8 / n, 2),
            "pct_over32": round(100.0 * over32 / n, 2),
            "mean_abs": round(sum(px) / float(n), 3), "max": max(px)}


rows = []
for ta, tb, why in PAIRS:
    a, b = load(ta), load(tb)
    row = {"pair": "%s vs %s" % (ta, tb), "why": why}
    for name, box in REGIONS.items():
        row[name] = score(a, b, box)
    rows.append(row)
    print("%-16s %-52s cape over8=%6.2f%% over32=%6.2f%% mean=%7.3f | bg over8=%5.2f%%"
          % (row["pair"], why, row["cape"]["pct_over8"], row["cape"]["pct_over32"],
             row["cape"]["mean_abs"], row["background"]["pct_over8"]))

with open(OUT, "w") as fh:
    json.dump({"rows": rows, "regions": REGIONS}, fh, indent=1)
print("wrote", OUT)

for tag in ("z0", "z1", "z1b", "z1c", "imp_out", "swing", "zsettle"):
    im = load(tag)
    w, h = im.size
    box = (int(0.38 * w), int(0.30 * h), int(0.62 * w), int(0.99 * h))
    c = im.crop(box)
    c.resize((c.size[0] * 2, c.size[1] * 2), Image.LANCZOS).save(
        "%s/w248_crop_%s.png" % (SHOTS, tag))
print("crops written")