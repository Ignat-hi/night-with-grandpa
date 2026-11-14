"""w246_diff.py -- measure what changed between the w245 frames, and where.

The claim to test is not "the pictures look different" but "the CLOTH moved": so every pair is
scored over three regions, and the background region is the control. If the background moves as
much as the cape, the frames differ because of TAA/lighting noise, not because of cloth.

  s1   vs s0     two ticks apart, blend 1 vs blend 0  -> the simulation is what shapes the cape
  s1   vs s1b    two ticks apart, blend 1 vs blend 1  -> the NOISE FLOOR for the pair above
  s1c  vs swing  body back in place, cloth still displaced -> inertia
  s1c  vs settl  the cloth returning to its settled shape

Read-only. Prints a table; no project change.
"""

import json

from PIL import Image, ImageChops

SHOTS = r"E:\GNight\Saved\shots"
OUT = r"E:\GNight\_staging\w246_diff.json"

PAIRS = [
    ("s1", "s0", "blend 1 vs blend 0, 2 ticks apart (the A/B)"),
    ("s1", "s1b", "blend 1 vs blend 1, 2 ticks apart (noise floor)"),
    ("s1c", "swing", "body back in place, cloth still displaced (inertia)"),
    ("s1c", "settled", "settled drape vs settled drape, 45 ticks apart"),
]

# fractional boxes (left, top, right, bottom)
REGIONS = {
    "cape": (0.38, 0.30, 0.62, 0.99),
    "background": (0.70, 0.05, 0.98, 0.35),
}


def load(tag):
    return Image.open("%s/w245_%s.png" % (SHOTS, tag)).convert("RGB")


def score(a, b, box):
    w, h = a.size
    l, t, r, bt = (int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))
    ca = a.crop((l, t, r, bt))
    cb = b.crop((l, t, r, bt))
    d = ImageChops.difference(ca, cb).convert("L")
    px = list(d.getdata())
    n = len(px)
    over8 = sum(1 for v in px if v > 8)
    over32 = sum(1 for v in px if v > 32)
    mean = sum(px) / float(n)
    return {"pixels": n, "pct_over8": round(100.0 * over8 / n, 2),
            "pct_over32": round(100.0 * over32 / n, 2),
            "mean_abs": round(mean, 3), "max": max(px)}


rows = []
for tag_a, tag_b, why in PAIRS:
    a, b = load(tag_a), load(tag_b)
    row = {"pair": "%s vs %s" % (tag_a, tag_b), "why": why}
    for name, box in REGIONS.items():
        row[name] = score(a, b, box)
    rows.append(row)
    print("%-14s %-46s cape over8=%5.2f%% mean=%6.3f | bg over8=%5.2f%% mean=%6.3f"
          % (row["pair"], why, row["cape"]["pct_over8"], row["cape"]["mean_abs"],
             row["background"]["pct_over8"], row["background"]["mean_abs"]))

with open(OUT, "w") as fh:
    json.dump({"rows": rows, "regions": REGIONS}, fh, indent=1)
print("wrote", OUT)

# side-by-side crops for the eyes: the A/B and the inertia frame
for tag in ("s0", "s1", "s1b", "s1c", "imp_out", "swing", "settled"):
    im = load(tag)
    w, h = im.size
    box = (int(0.38 * w), int(0.30 * h), int(0.62 * w), int(0.99 * h))
    c = im.crop(box)
    c = c.resize((c.size[0] * 2, c.size[1] * 2), Image.LANCZOS)
    c.save("%s/w246_crop_%s.png" % (SHOTS, tag))
print("crops written")