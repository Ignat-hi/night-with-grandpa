"""w240_azimuth.py -- which azimuth does the sheet's front opening actually sit at?

The engine measurement is unambiguous about the correspondence: the sim sheet's vertex set is
the bound section's vertex set with Y negated (nearest-neighbour max 0.000 cm, against 32.89 cm
in the identity frame). What that does NOT yet say is which of the two frames the garment's
opening faces, and the sign of the correction depends on it.

So measure it instead of reading it off a comment. The opening is a wedge: a sector of the
cylinder that has no surface in it. For each 5-degree azimuth bin this counts the skirt's
vertices, and the empty sector is the opening.
"""

import json
import math

SHEET = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.cape_sheet.json"

with open(SHEET, encoding="utf-8") as fh:
    d = json.load(fh)

verts = d["verts_cm"]
comp = d["component"]

# the skirt only: the hood is component 1 and it wraps all the way round the skull
skirt = [v for v, c in zip(verts, comp) if c == 0]
xs = [v[0] for v in skirt]
ys = [v[1] for v in skirt]
cx = 0.5 * (min(xs) + max(xs))
cy = 0.5 * (min(ys) + max(ys))

BINS = 72
hist = [0] * BINS
for v in skirt:
    a = math.degrees(math.atan2(v[1] - cy, v[0] - cx)) % 360.0
    hist[int(a / (360.0 / BINS)) % BINS] += 1

empty = [i * (360.0 / BINS) for i, n in enumerate(hist) if n == 0]
print("skirt verts", len(skirt), "centre", round(cx, 2), round(cy, 2))
print("empty 5-deg bins (degrees):", [round(e, 1) for e in empty])
print("histogram (deg:count):")
print("  " + "  ".join("%d:%d" % (i * 5, n) for i, n in enumerate(hist)))

# The engine measurement says the section is this set with y negated, so print the same
# histogram for that frame: its empty bins are where the GARMENT's opening is.
hist2 = [0] * BINS
for v in skirt:
    a = math.degrees(math.atan2(-(v[1] - cy), v[0] - cx)) % 360.0
    hist2[int(a / (360.0 / BINS)) % BINS] += 1
empty2 = [i * (360.0 / BINS) for i, n in enumerate(hist2) if n == 0]
print("in the SECTION frame (y negated) empty bins:", [round(e, 1) for e in empty2])