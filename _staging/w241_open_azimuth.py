"""w241_open_azimuth.py -- where is the front opening, on the evidence?

The generator's own gate (shape.front_opening_survives) is the arbiter: no skirt vertex may sit
inside |azimuth - cut| < 0.9 rad below the collar band. So the cut is not a taste question --
it is the azimuth that emptiest satisfies that criterion. This script scores every candidate
cut on a 0.5-degree grid against the real sheet, and also reports the largest angular gap, so
the rule chosen is the one the geometry actually supports rather than the one that looks tidy.

Read-only.
"""

import json
import math

SHEET = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.cape_sheet.json"
PIN_Z0_CM = 129.51
HALF_WEDGE_RAD = 0.9

with open(SHEET, encoding="utf-8") as fh:
    d = json.load(fh)

verts = d["verts_cm"]
comp = d["component"]
skirt = [v for v, c in zip(verts, comp) if c == 0]

xs = [v[0] for v in skirt]
ys = [v[1] for v in skirt]
cx = 0.5 * (min(xs) + max(xs))
cy = 0.5 * (min(ys) + max(ys))

az = [math.degrees(math.atan2(v[1] - cy, v[0] - cx)) % 360.0 for v in skirt]
zs = [v[2] for v in skirt]


def wrap(a):
    while a <= -180.0:
        a += 360.0
    while a > 180.0:
        a -= 360.0
    return a


def count_below(cut):
    n = 0
    for a, z in zip(az, zs):
        if abs(wrap(a - cut)) < math.degrees(HALF_WEDGE_RAD) and z < PIN_Z0_CM:
            n += 1
    return n


best = (1 << 30, 0.0)
cut = 0.0
while cut < 360.0:
    n = count_below(cut)
    if n < best[0]:
        best = (n, cut)
    cut += 0.5

print("skirt verts", len(skirt))
for probe in (82.5, 90.5, 262.5, 269.5, 277.5):
    print("  cut %6.1f deg -> %4d verts in the wedge below %.2f cm"
          % (probe, count_below(probe), PIN_Z0_CM))
print("BEST cut %.1f deg -> %d verts in the wedge" % (best[1], best[0]))

# largest angular gap, as a second independent opinion
srt = sorted(az)
best_gap, best_mid = 0.0, 0.0
for k in range(len(srt)):
    a0 = srt[k]
    a1 = srt[(k + 1) % len(srt)] + (360.0 if k + 1 == len(srt) else 0.0)
    gap = a1 - a0
    if gap > best_gap:
        best_gap, best_mid = gap, (a0 + gap / 2.0) % 360.0
print("largest angular gap %.2f deg, midpoint %.2f deg" % (best_gap, best_mid))

# which way does the body face, for the record: the face section spans y -1.3..8.2
print("note: slot 0 (GN_Face) spans y -1.3..8.2 in the engine, so +Y is the front")