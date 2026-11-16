"""w284_hood_diag.py -- where is the hood's front, and is there any face at 270 deg at all?

w283 cut NOTHING: 0 faces fell inside azimuth 270 +/- 50 deg and z 147..176 cm. So for the HOOD, the
front is not at 270 deg -- or the hood has no faces in that z range -- and both possibilities need
data before another cut. (For the SKIRT, 270 deg is measured: every ring from z 15 to 105 has a 100 deg
azimuthal gap there, and the face plate sits at UE y = -5.29 cm, i.e. -Y.)

Prints, for the hood island only:
  z histogram of its faces (5 cm bins), the min/max y (which way it leans), and the azimuth
  histogram of its face centroids inside z 147..176 -- the exact window w283 tried to cut.
Then prints the same azimuth histogram restricted to the whole hood, so a front that is not 270 is
visible rather than assumed.
"""

import json
import math

import bmesh
import bpy

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v3.blend"
REPORT = r"E:/GNight/_staging/w284_hood_diag.json"
GARMENT = "GN_Cloth_Source"

bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects[GARMENT]
M = obj.matrix_world
bm = bmesh.new()
bm.from_mesh(obj.data)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()
co = {v.index: (M @ v.co) for v in bm.verts}

top = max(bm.verts, key=lambda v: co[v.index].z)
stack, hood = [top], {top}
while stack:
    v = stack.pop()
    for e in v.link_edges:
        for nb in e.verts:
            if nb not in hood:
                hood.add(nb)
                stack.append(nb)
hfaces = set()
for v in hood:
    hfaces.update(v.link_faces)

R = {"hood": {"verts": len(hood), "faces": len(hfaces)}, "errors": []}


def L(m):
    print("[w284] " + str(m))


zs = [co[v.index].z for v in hood]
ys = [co[v.index].y for v in hood]
xs = [co[v.index].x for v in hood]
R["hood"]["z_cm"] = [round(100 * min(zs), 1), round(100 * max(zs), 1)]
R["hood"]["x_cm"] = [round(100 * min(xs), 1), round(100 * max(xs), 1)]
R["hood"]["y_cm"] = [round(100 * min(ys), 1), round(100 * max(ys), 1)]
hx = sum(xs) / len(xs)
hy = sum(ys) / len(ys)
R["hood"]["centre_cm"] = [round(100 * hx, 1), round(100 * hy, 1)]
L("hood verts=%d faces=%d z=%s x=%s y=%s centre=(%.1f,%.1f)cm" % (
    len(hood), len(hfaces), R["hood"]["z_cm"], R["hood"]["x_cm"], R["hood"]["y_cm"],
    100 * hx, 100 * hy))

# z histogram of faces
zh = {}
for f in hfaces:
    zc = int(100 * sum(co[v.index].z for v in f.verts) / len(f.verts)) // 5 * 5
    zh[zc] = zh.get(zc, 0) + 1
R["hood"]["z_hist_cm"] = {str(k): v for k, v in sorted(zh.items())}
L("z hist: " + str(R["hood"]["z_hist_cm"]))


def az_hist(faces, lo, hi, bins=36, centre=None):
    cx, cy = centre if centre else (hx, hy)
    h = [0] * bins
    n = 0
    for f in faces:
        ps = [co[v.index] for v in f.verts]
        zc = sum(p.z for p in ps) / len(ps)
        if not (lo <= zc <= hi):
            continue
        px = sum(p.x for p in ps) / len(ps)
        py = sum(p.y for p in ps) / len(ps)
        th = math.degrees(math.atan2(py - cy, px - cx))
        h[int(((th + 360.0) % 360.0) / (360.0 / bins)) % bins] += 1
        n += 1
    return h, n


for lo, hi, tag in ((1.47, 1.76, "window_147_176"), (1.436, 1.82, "all")):
    h, n = az_hist(hfaces, lo, hi)
    R["hood"]["az_" + tag] = {"n": n, "bins": h}
    L("%s n=%d az bins(10deg from 0): %s" % (tag, n, h))
    occupied = [i for i, v in enumerate(h) if v]
    L("%s occupied deg: %s" % (tag, [i * 10 for i in occupied]))

# and the same for the SKIRT at 120..140 cm, as the control that says 270 is right for it
skirt = [v for v in bm.verts if v not in hood]
sfaces = set()
for v in skirt:
    sfaces.update(v.link_faces)
h2, n2 = az_hist([f for f in sfaces if f.verts[0] not in hood], 1.20, 1.40, centre=(0.0, 0.0))
R["skirt_control"] = {"n": n2, "bins": h2}
L("skirt 120..140 n=%d az bins: %s" % (n2, h2))

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1, default=str))
L("DONE")
