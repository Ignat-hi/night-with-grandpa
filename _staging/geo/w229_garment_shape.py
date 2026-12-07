"""w229: the SHAPE of the garment, measured -- where the cloth exists and where it is open.

WHY. Six close-up frames disagree with each other about which way the character faces: at yaw 0
with `cloth_blend_weight=0` the sheet reads as a closed shroud with no face, and at the same yaw
with blend 1 the face is exposed. Reading images cannot settle that, because the garment and the
sim are two different surfaces and I do not know the authored garment's orientation in the first
place. So this measures it instead of arguing about it.

WHAT IT ANSWERS.

  1. For each height band, an angular occupancy map in 15-degree bins around the vertical axis:
     where does garment geometry exist, and where is there a contiguous gap? A cloak has a gap at
     the front over the torso and a gap at the face; a shroud has none.
  2. Where the FACE is (slot 0 centroid, above the neck) as an angle, so the garment's front and
     the head's front can be compared directly. If those two differ by ~90 degrees, the garment is
     rotated about the vertical axis relative to the body, which no solver setting can fix.
  3. Slot 1 (the metal body) gets the same map as a CONTROL, so a gap in the garment can be read
     against the body that is standing inside it.

Angles are reported in the mesh's own local frame as `atan2(y, x)` degrees, 0 = +X, increasing
towards +Y. Read-only. Writes _staging/w229_garment_shape.json.
"""
import math

import bpy

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUT = r"E:\GNight\_staging\w229_garment_shape.json"
BINS = 24          # 15 degrees
BAND = 15.0

BANDS = [
    ("hem",        0.0, 40.0),
    ("shins",     40.0, 80.0),
    ("thighs",    80.0, 120.0),
    ("torso",    120.0, 150.0),
    ("shoulder", 150.0, 165.0),
    ("hood",     165.0, 185.0),
    ("crown",    185.0, 200.0),
]

S = {"source": FBX, "errors": [], "bins": BINS, "bands": {}}


def bin_of(x, y):
    a = math.degrees(math.atan2(y, x))
    if a < 0:
        a += 360.0
    return int(a // BAND) % BINS


def slot_verts(me, mat):
    faces = [p for p in me.polygons if p.material_index == mat]
    used = sorted({vi for p in faces for vi in p.vertices})
    return [me.vertices[vi].co for vi in used]


def map_band(coords, lo, hi):
    counts = [0] * BINS
    rad = [[] for _ in range(BINS)]
    n = 0
    for c in coords:
        z = c.z * 100.0
        if z < lo or z >= hi:
            continue
        n += 1
        b = bin_of(c.x, c.y)
        counts[b] += 1
        rad[b].append(math.hypot(c.x, c.y) * 100.0)
    if n == 0:
        return {"verts": 0}
    # longest contiguous run of empty bins, wrapping
    best_len, best_start = 0, None
    run = 0
    for i in range(BINS * 2):
        b = i % BINS
        if counts[b] == 0:
            run += 1
            if run > best_len:
                best_len, best_start = run, (i - run + 1) % BINS
        else:
            run = 0
    best_len = min(best_len, BINS)
    return {
        "verts": n,
        "bins": counts,
        "map": "".join("#" if c else "." for c in counts),
        "r_mean": [round(sum(r) / len(r), 1) if r else None for r in rad],
        "empty_run_deg": best_len * BAND,
        "empty_run_from_deg": None if best_start is None else best_start * BAND,
        "empty": best_len == BINS,
    }


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
obj = bpy.data.objects["GN_Grandpa"]
me = obj.data
S["materials"] = [m.name if m else None for m in me.materials]

slot = {}
for i in range(len(me.materials)):
    slot[i] = slot_verts(me, i)
    S["slots_%d_verts" % i] = len(slot[i])

for label, lo, hi in BANDS:
    row = {}
    for idx, tag in ((2, "garment"), (1, "body")):
        row[tag] = map_band(slot.get(idx, []), lo, hi)
    S["bands"][label] = row
    g = row["garment"]
    b = row["body"]
    print("[w229] %-9s garment %s gap=%sdeg@%s | body %s"
          % (label, g.get("map", "-"), g.get("empty_run_deg"), g.get("empty_run_from_deg"),
             b.get("map", "-")))

# Where does the face look? Slot 0 above z=150, as a centroid direction.
face = [c for c in slot.get(0, []) if c.z * 100.0 > 150.0]
if face:
    cx = sum(c.x for c in face) / len(face)
    cy = sum(c.y for c in face) / len(face)
    cz = sum(c.z for c in face) / len(face)
    S["face"] = {"n": len(face), "centroid_cm": [round(cx * 100, 2), round(cy * 100, 2),
                                                 round(cz * 100, 2)],
                 "angle_deg": round(math.degrees(math.atan2(cy, cx)) % 360.0, 2),
                 "radius_cm": round(math.hypot(cx, cy) * 100, 2)}
    print("[w229] face centroid", S["face"])

# And the garment's own centroid per band, so a viewer can tell lean from rotation.
for label, lo, hi in BANDS:
    pts = [c for c in slot.get(2, []) if lo <= c.z * 100.0 < hi]
    if not pts:
        continue
    cx = sum(c.x for c in pts) / len(pts)
    cy = sum(c.y for c in pts) / len(pts)
    S["bands"][label]["garment_centroid_cm"] = [round(cx * 100, 2), round(cy * 100, 2)]
    S["bands"][label]["garment_centroid_deg"] = round(
        math.degrees(math.atan2(cy, cx)) % 360.0, 2)

with open(OUT, "w") as fh:
    import json
    fh.write(json.dumps(S, indent=1))
print("[w229] wrote", OUT)
