"""w146_probe_rect.py -- what are those two black rectangles, exactly.

w145_sweep_side.py answered "is there a hole through the whole garment" and the answer was no
(the only enclosed see-through at az 270 is a 2.4 x 4.8 cm notch at z 166..171, the hood/shoulder
gap). But a hole that reveals the cape's OWN lining is a hit, not a miss, so that instrument is
blind to it by construction. w145_ab.py then proved the rectangles survive with p.ClothPhysics 0,
so they are in the mesh and not in the sim.

This measures the first hit's DEPTH and its NORMAL SIGN over the rectangle region:

  * depth tells a hole from a surface: the cape's outer wall and its lining are ~5 cm apart
    (w140: outer y~0.227, lining y~0.173), so a rectangle whose first hit is 5 cm deeper is a
    hole in the near wall looking into the cavity, and one whose first hit is 20-40 cm deeper is
    a hole looking through to the far side;
  * dot(normal, ray) tells a front face from a back face. A two-sided material lights a back face
    with a flipped normal, and a surface whose normal faces away from every light renders dark --
    which is what a black rectangle on an otherwise lit sheet looks like.

Run headless:  blender -b -P w146_probe_rect.py
Writes _staging/w146_probe.json and _staging/w146_depth.png (depth quantised, hole = bright).
"""

import bpy
import bmesh
import json
import math
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w146_probe.json"
PNG = r"E:/GNight/_staging/w146_depth.png"
CLOTH_SLOT = 2

# region of interest, in the az-270 frame's own axes: u = right = +X, z up
U0, U1, Z0, Z1, STEP = -0.18, 0.18, 0.25, 0.85, 0.004
AZ = 270.0
DIST = 3.0

R = {"errors": [], "hits": {}, "rows": [], "depth_hist": {}}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
src = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
          key=lambda o: len(o.data.vertices))

me = bpy.data.meshes.new("cloth_only")
ob = bpy.data.objects.new("cloth_only", me)
bpy.context.scene.collection.objects.link(ob)
ob.matrix_world = src.matrix_world.copy()

bm_src = bmesh.new()
bm_src.from_mesh(src.data)
bm_cloth = bmesh.new()
vmap = {}
for f in bm_src.faces:
    if f.material_index != CLOTH_SLOT:
        continue
    nv = []
    for v in f.verts:
        if v.index not in vmap:
            vmap[v.index] = bm_cloth.verts.new(v.co)
        nv.append(vmap[v.index])
    try:
        bm_cloth.faces.new(nv)
    except ValueError:
        pass
bm_cloth.to_mesh(me)
bm_src.free()
bm_cloth.free()
me.update()
deps = bpy.context.evaluated_depsgraph_get()

az = math.radians(AZ)
cam_dir = Vector((math.cos(az), math.sin(az), 0.0))
ray_dir = -cam_dir
right = Vector((-math.sin(az), math.cos(az), 0.0))

us = []
u = U0
while u <= U1 + 1e-9:
    us.append(round(u, 4))
    u += STEP
zs = []
z = Z0
while z <= Z1 + 1e-9:
    zs.append(round(z, 4))
    z += STEP

depth = [[None for _ in us] for _ in zs]
backface = [[None for _ in us] for _ in zs]
face_idx = [[None for _ in us] for _ in zs]

hits = 0
backs = 0
for ri, z in enumerate(zs):
    for ci, u in enumerate(us):
        p = right * u + Vector((0.0, 0.0, z)) + cam_dir * DIST
        ok, loc, nrm, fi = ob.ray_cast(p, ray_dir, depsgraph=deps)
        if not ok:
            continue
        hits += 1
        d = (loc - p).length
        depth[ri][ci] = d
        # a back face is one whose normal points along the ray
        dot = nrm.dot(ray_dir)
        backface[ri][ci] = bool(dot > 0.0)
        face_idx[ri][ci] = fi
        if dot > 0.0:
            backs += 1

R["hits"] = {"cells": len(us) * len(zs), "hit": hits, "backface": backs,
             "frontface": hits - backs}

# depth histogram, 5 mm bins
bins = {}
for ri in range(len(zs)):
    for ci in range(len(us)):
        d = depth[ri][ci]
        if d is None:
            continue
        b = round(d * 100.0 / 0.5) * 0.5
        bins[b] = bins.get(b, 0) + 1
R["depth_hist"] = {("%.1fcm" % k): v for k, v in sorted(bins.items())}

# ---- per-row report of the region that looked black: depth and backface fraction -------------
rows_out = []
for ri, z in enumerate(zs):
    ds = [d for d in depth[ri] if d is not None]
    bs = [b for b in backface[ri] if b is not None]
    if not ds:
        rows_out.append({"z_cm": round(z * 100, 1), "hits": 0})
        continue
    rows_out.append({
        "z_cm": round(z * 100, 1),
        "hits": len(ds),
        "min_cm": round(min(ds) * 100, 2),
        "max_cm": round(max(ds) * 100, 2),
        "mean_cm": round(sum(ds) / len(ds) * 100, 2),
        "backface_frac": round(sum(1 for b in bs if b) / max(1, len(bs)), 3),
        "deep_cells": sum(1 for d in ds if d * 100 > min(ds) * 100 + 2.0),
    })
R["rows"] = rows_out

# ---- depth PNG: bright = deep (a hole), dark = near surface ---------------------------------
img = bpy.data.images.new("w146", width=len(us), height=len(zs), alpha=False)
px = [0.0] * (len(us) * len(zs) * 4)
dmin = min(d for d in (depth[r][c] for r in range(len(zs)) for c in range(len(us))) if d is not None)
dmax = max(d for d in (depth[r][c] for r in range(len(zs)) for c in range(len(us))) if d is not None)
for ri in range(len(zs)):
    for ci in range(len(us)):
        d = depth[ri][ci]
        v = 0.0 if d is None else (d - dmin) / max(1e-9, dmax - dmin)
        i = ((len(zs) - 1 - ri) * len(us) + ci) * 4
        # back faces tinted red so the two causes are separable in one look
        if backface[ri][ci]:
            px[i], px[i + 1], px[i + 2] = 1.0, v * 0.35, v * 0.35
        else:
            px[i], px[i + 1], px[i + 2] = v, v, v
        px[i + 3] = 1.0
img.pixels = px
img.filepath_raw = PNG
img.file_format = "PNG"
img.save()

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))

print("=== hits ===")
print(json.dumps(R["hits"], indent=1))
print("=== depth histogram (5 mm bins, cm) ===")
print(json.dumps(R["depth_hist"], indent=1))
print("=== rows (z_cm, hits, min/max/mean depth cm, backface frac, deep cells) ===")
for row in rows_out:
    if row.get("hits", 0) == 0:
        print("z=%6.1f  NO HITS" % row["z_cm"])
    else:
        print("z=%6.1f  hits=%3d  depth %6.2f..%6.2f (mean %6.2f)  backface=%.3f  deep=%d"
              % (row["z_cm"], row["hits"], row["min_cm"], row["max_cm"], row["mean_cm"],
                 row["backface_frac"], row["deep_cells"]))
print("png ->", PNG)
