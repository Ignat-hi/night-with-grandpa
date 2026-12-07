"""w145_sweep_side.py -- is the see-through in the MESH, or is it the cloth SIM?

WHY. w119's in-engine turnaround (the post-repair asset) shows two sharp black rectangles
through the cloak in the az-270 view, and jagged black shapes on the front panels in the
front_head view. A rectangle is not a tatter, so "the patch worked" and "there is nothing
there" cannot both be true. The candidate that matters is the SIMULATION: the render mesh was
patched, but the ChaosClothAsset's sim->render mapping was authored against the PREVIOUS
topology, and w144 deliberately kept the existing wrappers instead of re-binding.

This measures the MESH, offline, with no sim in the loop:

  * the cloth material's faces are separated into their own object, so the metal skeleton
    inside the cape cannot stand in front of a hole and hide it;
  * a ray grid is swept from FIVE azimuths (0 front, 90, 180, 270, 315) -- w135 only ever
    swept the front, which is why a side-view hole was never in any measurement;
  * a no-hit region only counts as a HOLE when it does not touch the border of the sweep
    (w135's rule: outside the silhouette every ray misses too);
  * the cloth submesh's boundary edges are grouped into loops and located, so a new boundary
    introduced by the patch would show up as a loop near the window instead of a stitched rim.

Run headless:  blender -b -P w145_sweep_side.py
Writes _staging/w145_side_mask_<az>.png and _staging/w145_sweep_side.json.
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
REPORT = r"E:/GNight/_staging/w145_sweep_side.json"
CLOTH_SLOT = 2

AZIMUTHS = [0.0, 90.0, 180.0, 270.0, 315.0]
SW = {"u": 0.50, "z0": -0.05, "z1": 2.00, "step": 0.008, "dist": 3.0}

R = {"errors": [], "cloth": {}, "azimuths": [], "boundary_loops": []}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
src = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
          key=lambda o: len(o.data.vertices))
R["cloth"]["source_object"] = src.name
R["cloth"]["verts"] = len(src.data.vertices)
R["cloth"]["polys"] = len(src.data.polygons)
R["cloth"]["materials"] = [m.name if m else None for m in src.data.materials]

# ---- separate the cloth faces into their own object ------------------------------------------
me = bpy.data.meshes.new("cloth_only")
ob = bpy.data.objects.new("cloth_only", me)
bpy.context.scene.collection.objects.link(ob)
src_mw = src.matrix_world.copy()
ob.matrix_world = src_mw

bm_src = bmesh.new()
bm_src.from_mesh(src.data)
bm_src.faces.ensure_lookup_table()
bm_cloth = bmesh.new()
vmap = {}
cloth_faces = 0
for f in bm_src.faces:
    if f.material_index != CLOTH_SLOT:
        continue
    cloth_faces += 1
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
me.update()
R["cloth"]["cloth_faces"] = cloth_faces
R["cloth"]["cloth_verts"] = len(me.vertices)

# ---- boundary loops of the cloth submesh -----------------------------------------------------
bm_cloth.faces.ensure_lookup_table()
bm_cloth.edges.ensure_lookup_table()
boundary = [e for e in bm_cloth.edges if len(e.link_faces) == 1]
R["cloth"]["boundary_edges"] = len(boundary)
nonmanifold = [e for e in bm_cloth.edges if len(e.link_faces) > 2]
R["cloth"]["nonmanifold_edges"] = len(nonmanifold)

# group boundary edges into loops by shared verts
adj = {}
for e in boundary:
    a, b = e.verts
    adj.setdefault(a.index, set()).add(b.index)
    adj.setdefault(b.index, set()).add(a.index)
seen = set()
loops = []
for vi in list(adj.keys()):
    if vi in seen:
        continue
    stack = [vi]
    seen.add(vi)
    comp = []
    while stack:
        cur = stack.pop()
        comp.append(cur)
        for nb in adj.get(cur, ()):
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    loops.append(comp)
for comp in loops:
    co = [me.vertices[i].co for i in comp]
    xs = [c.x for c in co]
    ys = [c.y for c in co]
    zs = [c.z for c in co]
    R["boundary_loops"].append({
        "verts": len(comp),
        "x_cm": [round(min(xs) * 100, 2), round(max(xs) * 100, 2)],
        "y_cm": [round(min(ys) * 100, 2), round(max(ys) * 100, 2)],
        "z_cm": [round(min(zs) * 100, 2), round(max(zs) * 100, 2)],
    })
bm_cloth.free()

deps = bpy.context.evaluated_depsgraph_get()

# ---- ray sweeps -------------------------------------------------------------------------------
import math


def sweep(az_deg):
    az = math.radians(az_deg)
    cam_dir = Vector((math.cos(az), math.sin(az), 0.0))       # from figure toward camera
    ray_dir = -cam_dir                                         # what the ray travels along
    right = Vector((-math.sin(az), math.cos(az), 0.0))

    us = []
    u = -SW["u"]
    while u <= SW["u"] + 1e-9:
        us.append(round(u, 4))
        u += SW["step"]
    zs = []
    z = SW["z0"]
    while z <= SW["z1"] + 1e-9:
        zs.append(round(z, 4))
        z += SW["step"]

    mask = []
    for z in zs:
        row = []
        for u in us:
            p = right * u + Vector((0.0, 0.0, z)) + cam_dir * SW["dist"]
            hit = ob.ray_cast(p, ray_dir, depsgraph=deps)[0]
            row.append(bool(hit))
        mask.append(row)

    cols, rows = len(us), len(zs)
    open_cells = [(c, r) for r in range(rows) for c in range(cols) if not mask[r][c]]
    seen_c = set()
    regions = []
    for seed in open_cells:
        if seed in seen_c:
            continue
        seen_c.add(seed)
        stack = [seed]
        comp = []
        while stack:
            c, r = stack.pop()
            comp.append((c, r))
            for nc, nr in ((c + 1, r), (c - 1, r), (c, r + 1), (c, r - 1)):
                if 0 <= nc < cols and 0 <= nr < rows and (nc, nr) not in seen_c and not mask[nr][nc]:
                    seen_c.add((nc, nr))
                    stack.append((nc, nr))
        cc = [p[0] for p in comp]
        rr = [p[1] for p in comp]
        touches = (min(cc) == 0 or max(cc) == cols - 1 or min(rr) == 0 or max(rr) == rows - 1)
        regions.append({
            "cells": len(comp),
            "u_cm": [round(us[min(cc)] * 100, 1), round(us[max(cc)] * 100, 1)],
            "z_cm": [round(zs[min(rr)] * 100, 1), round(zs[max(rr)] * 100, 1)],
            "width_cm": round((us[max(cc)] - us[min(cc)]) * 100.0, 1),
            "height_cm": round((zs[max(rr)] - zs[min(rr)]) * 100.0, 1),
            "touches_sweep_border": touches,
        })
    regions.sort(key=lambda r: -r["cells"])

    # PNG: white = no hit (see-through), black = hit
    img = bpy.data.images.new("m%d" % int(az_deg), width=cols, height=rows, alpha=False)
    px = [0.0] * (cols * rows * 4)
    for r in range(rows):
        for c in range(cols):
            v = 1.0 if not mask[r][c] else 0.0
            i = ((rows - 1 - r) * cols + c) * 4
            px[i] = v
            px[i + 1] = v
            px[i + 2] = v
            px[i + 3] = 1.0
    img.pixels = px
    img.filepath_raw = r"E:/GNight/_staging/w145_side_mask_%d.png" % int(az_deg)
    img.file_format = "PNG"
    img.save()

    return {
        "azimuth": az_deg,
        "cols": cols, "rows": rows, "step_m": SW["step"],
        "open_cells": len(open_cells),
        "hit_cells": rows * cols - len(open_cells),
        "enclosed_regions": [r for r in regions if not r["touches_sweep_border"]],
        "border_regions": len([r for r in regions if r["touches_sweep_border"]]),
        "all_regions_top5": regions[:5],
    }


for az in AZIMUTHS:
    R["azimuths"].append(sweep(az))
    print("az=%6.1f  open=%d  enclosed=%d" % (
        az, R["azimuths"][-1]["open_cells"], len(R["azimuths"][-1]["enclosed_regions"])))

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))

print("=== cloth submesh ===")
print(json.dumps(R["cloth"], indent=1))
print("=== boundary loops (%d) ===" % len(R["boundary_loops"]))
for lp in R["boundary_loops"]:
    print("  verts=%3d  x=%7.1f..%7.1f  y=%7.1f..%7.1f  z=%6.1f..%6.1f cm"
          % (lp["verts"], lp["x_cm"][0], lp["x_cm"][1], lp["y_cm"][0], lp["y_cm"][1],
             lp["z_cm"][0], lp["z_cm"][1]))
print("=== ENCLOSED no-hit regions per azimuth (a hole is enclosed) ===")
for a in R["azimuths"]:
    print("az=%6.1f  enclosed=%d" % (a["azimuth"], len(a["enclosed_regions"])))
    for reg in a["enclosed_regions"]:
        print("   cells=%5d u=%7.1f..%7.1f z=%6.1f..%6.1f  %.1f x %.1f cm"
              % (reg["cells"], reg["u_cm"][0], reg["u_cm"][1],
                 reg["z_cm"][0], reg["z_cm"][1], reg["width_cm"], reg["height_cm"]))
print("report ->", REPORT)
