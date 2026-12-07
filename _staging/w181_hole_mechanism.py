"""w181_hole_mechanism.py -- how can a see-through gap have no boundary edges?

w179: 34 of 126 camera rays through one screen block hit nothing within 20 m, both on the source
and on the staged file, and the mirrored block on the other side of the head misses none.
w177: the mesh has 934 boundary edges, all of them in the skirt hem (840) or on the face plate's
border (94). The hood contributes none. A gap with no boundary edge is impossible for a 2-manifold
surface, so one of those two measurements is describing something other than what I think.

This resolves it with a third instrument and without guessing:
 1. a BVH of the mesh, ray_cast on it at fine resolution (much finer than bmesh helpers), so the
    hole's extent is measured in pixels rather than eyeballed;
 2. for a miss ray, BVHTree.find_nearest at points marching along the ray, reporting the distance
    to the closest surface and whether that surface faces the ray -- a hairline crack and a missing
    patch are different animals and the distances tell them apart;
 3. the two faces adjacent to the closest point, with their areas and normal directions.

Run: blender -b -P w181_hole_mechanism.py -- <fbx> <out.json>
"""

import bpy
import bmesh
import json
import math
import sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
FBX = argv[0]
OUT = argv[1]
R = {"fbx": FBX}


def log(m):
    print("[w181] " + str(m))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
me = o.data
slots = [m.name if m else "(none)" for m in me.materials]

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
tree = BVHTree.FromBMesh(bm, epsilon=0.0)
log("BVH built: %d faces" % len(bm.faces))

cam_data = bpy.data.cameras.new("c")
cam_data.lens = 85
cam = bpy.data.objects.new("c", cam_data)
bpy.context.collection.objects.link(cam)
cam.location = Vector((0.0, -1.55, 1.66))
cam.rotation_euler = (Vector((0.0, -0.06, 1.63)) - cam.location).to_track_quat("-Z", "Y").to_euler()
bpy.context.view_layer.update()
qd = cam.matrix_world.to_quaternion()
half = math.atan(18.0 / 85.0)
W = H = 1100


def ray(px, py):
    u = (px / W) * 2.0 - 1.0
    v = 1.0 - (py / H) * 2.0
    return qd @ Vector((u * math.tan(half), v * math.tan(half), -1.0)).normalized()


# ---- 1. fine coverage map of the block ------------------------------------------------------
misses, hits = [], []
for py in range(340, 520, 2):
    for px in range(690, 810, 2):
        loc, nrm, idx, dist = tree.ray_cast(cam.location, ray(px, py), 20.0)
        if loc is None:
            misses.append((px, py))
        else:
            hits.append((px, py, round(dist * 100, 2),
                         slots[bm.faces[idx].material_index] if idx is not None else "?"))
R["miss_px"] = len(misses)
R["total_px"] = len(misses) + len(hits)
if misses:
    R["miss_bbox_px"] = [min(m[0] for m in misses), max(m[0] for m in misses),
                         min(m[1] for m in misses), max(m[1] for m in misses)]
    # world width/height of the hole at the hood's depth, from the nearest hits around it
log("fine scan: %d/%d missing over %s" % (
    R["miss_px"], R["total_px"], R.get("miss_bbox_px")))
if hits:
    R["hit_distance_cm"] = [min(h[2] for h in hits), max(h[2] for h in hits)]
    log("   hit distances along the block: %.2f..%.2f cm" % tuple(R["hit_distance_cm"]))

# ---- 2. walk a miss ray and ask how far the nearest surface is ------------------------------
if misses:
    mid = misses[len(misses) // 2]
    d = ray(*mid)
    march = []
    for step in range(0, 2600, 50):          # 0 .. 130 cm in 2.5 cm steps
        p = cam.location + d * (step / 1000.0)
        near = tree.find_nearest(p, 0.5)
        if near[0] is None:
            continue
        loc, nrm, idx, dist = near
        march.append({"s_cm": round(step / 10.0, 1),
                      "dist_cm": round(dist * 100, 3),
                      "slot": slots[bm.faces[idx].material_index] if idx is not None else "?",
                      "at_cm": [round(c * 100, 2) for c in loc],
                      "nrm": [round(c, 3) for c in nrm]})
    march.sort(key=lambda m: m["dist_cm"])
    R["nearest_along_miss_ray"] = march[:8]
    log("   closest surface to the miss ray:")
    for m in march[:8]:
        log("      %.3f cm away at s=%.1f cm hmm %s n=%s  at %s" % (
            m["dist_cm"], m["s_cm"], m["slot"], m["nrm"], m["at_cm"]))

# ---- 3. the boundary of the hole, in mesh terms ----------------------------------------------
# every edge whose two faces lie one on each side of the hole: approximate by taking all faces
# within 3 cm of the hole's centre and reporting those that the miss rays pass beside.
if misses:
    cxs = [m[0] for m in misses]
    cys = [m[1] for m in misses]
    cx, cy = sum(cxs) / len(cxs), sum(cys) / len(cys)
    R["hole_centre_px"] = [round(cx, 1), round(cy, 1)]
    d = ray(cx, cy)
    near = tree.find_nearest(cam.location + d * 1.55, 3.0)
    if near[0] is not None:
        loc, nrm, idx, dist = near
        R["hole_centre_world_cm"] = [round(c * 100, 2) for c in loc]
        R["hole_centre_dist_cm"] = round(dist * 100, 3)
        log("   hole centre ray: nearest surface %.3f cm away at %s" % (
            round(dist * 100, 3), R["hole_centre_world_cm"]))
        # faces adjacent to that closest triangle
        f0 = bm.faces[idx]
        ring = []
        for e in f0.edges:
            for f in e.link_faces:
                if f.index != f0.index:
                    ring.append({"idx": f.index, "slot": slots[f.material_index],
                                 "area_cm2": round(f.calc_area() * 1e4, 4),
                                 "centre": [round(c * 100, 2) for c in f.calc_center_median()],
                                 "normal": [round(c, 2) for c in f.normal],
                                 "verts": [v.index for v in f.verts]})
        R["adjacent_faces"] = ring[:8]
        R["closest_face"] = {"idx": f0.index, "slot": slots[f0.material_index],
                             "area_cm2": round(f0.calc_area() * 1e4, 4),
                             "centre": [round(c * 100, 2) for c in f0.calc_center_median()],
                             "normal": [round(c, 2) for c in f0.normal],
                             "verts": [v.index for v in f0.verts],
                             "edge_face_counts": [len(e.link_faces) for e in f0.edges]}
        log("   closest face %s area=%.4f cm2 verts=%s edge_face_counts=%s" % (
            slots[f0.material_index], f0.calc_area() * 1e4,
            [v.index for v in f0.verts], [len(e.link_faces) for e in f0.edges]))
        for f in ring[:6]:
            log("      ring %s area=%.4f centre=%s n=%s" % (
                f["slot"], f["area_cm2"], f["centre"], f["normal"]))

bm.free()
with open(OUT, "w") as f:
    json.dump(R, f, indent=1)
log("wrote " + OUT)
