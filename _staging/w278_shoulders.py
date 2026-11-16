"""w278_shoulders.py -- turn the flat shoulder shelf into a slope, and close the small holes.

WHAT w277 LEFT (Research/evidence frames, clay Workbench, garment only + with the body):

  ok    the hem flares: r_max 39.3 -> 64.2 cm, and the silhouette reads as a cloak, not a candle
  ok    the front is open from the hem to 140 cm (the chest band was the only closed part)
  BAD   a FLAT HORIZONTAL SHELF at z ~ 150 cm, r 7..29, with a rectangular tab on each side. This
        is the "flat chest slab" the 11-14 frame showed, and it is why the garment reads as a
        BUCKET with a hood perched on top instead of one garment.
  BAD   two SQUARE HOLES in the sheet (z ~ 72 cm and z ~ 48 cm, ~5 cm), clean geometric edges --
        modelling artefacts, not tatters
  ok-ish the hood is now ~7 cm above the skull instead of closing 10 cm above it

THE SHOULDER. A shoulder is a slope: from the neck ring (r ~ 6.5 cm, z ~ 157) down and out to the
shoulder tip (r ~ 29 cm, z ~ 140). The authored mesh instead puts that ring in a horizontal plane,
so every vertex from the neck to the shoulder tip sits at the same height and renders as a table
edge. The fix here is a pure height remap inside the shelf band -- radius is NOT touched, so the
silhouette widens exactly as much as it already did and only the profile changes:

    z_new = z_neck - (r - r_neck) * K        K = 0.55, ramped to zero at the band's edges
                                             so the join is a slope, not a step

THE HOLES. Boundary edge loops are grouped by connectivity and each group's perimeter is measured;
a group under 30 cm is a hole in the sheet (tatters and the front opening and the hem are metres
long) and is filled with `holes_fill`. Every filled hole is reported with its size, so a fill that
swallows a tatter would be visible in the log as an unexpectedly large loop, never silent.

Reads Art/WIP/GN_Cloak_Candidate_v1.blend, writes Art/WIP/GN_Cloak_Candidate_v2.blend, and renders
five clay frames. Nothing in the shipped source or in UE is touched by this lane yet.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v1.blend"
DST = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v2.blend"
SHOTS = r"E:/GNight/_staging"
REPORT = r"E:/GNight/_staging/w278_shoulders.json"

GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

SHELF_LO, SHELF_HI = 1.462, 1.540   # metres; the band that contains the horizontal plane
SHELF_CORE = 1.500                  # the plane's own height
SLOPE_K = 0.55                      # cm of drop per cm of radius
NECK_R = 0.065                      # metres
Z_NECK = 1.570
HOLE_MAX_PERIM = 0.30               # metres; anything smaller is a hole, not a hem

R = {"errors": [], "census": {}, "ops": {}, "shots": []}


def L(m):
    print("[w278] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects.get(GARMENT)
body = bpy.data.objects.get(BODY)
if obj is None:
    raise RuntimeError("no %r" % GARMENT)
M = obj.matrix_world

co = [M @ v.co for v in obj.data.vertices]
cx = sum(p.x for p in co) / len(co)
cy = sum(p.y for p in co) / len(co)
R["census"]["z_cm"] = [round(100.0 * min(p.z for p in co), 1),
                       round(100.0 * max(p.z for p in co), 1)]

# ---- fine profile around the shelf, so the slope is placed on measurement ----------------------
prof = []
for zc in range(135, 166):
    z0, z1 = zc / 100.0, (zc + 1) / 100.0
    rs = [math.hypot(p.x - cx, p.y - cy) for p in co if z0 <= p.z < z1]
    if rs:
        prof.append({"z_cm": zc, "n": len(rs), "r_min_cm": round(100 * min(rs), 1),
                     "r_max_cm": round(100 * max(rs), 1),
                     "r_mean_cm": round(100 * sum(rs) / len(rs), 1)})
R["census"]["profile_135_165"] = prof

me = obj.data
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()
Minv = M.inverted()

# ---- 1. slope the shoulder --------------------------------------------------------------------
moved = 0
worst_drop = 0.0
for v in bm.verts:
    p = M @ v.co
    if not (SHELF_LO <= p.z <= SHELF_HI):
        continue
    r = math.hypot(p.x - cx, p.y - cy)
    if r <= NECK_R:
        continue
    # ramp the displacement to zero at the band's edges: smooth join, no step
    edge = min(p.z - SHELF_LO, SHELF_HI - p.z) / (0.5 * (SHELF_HI - SHELF_LO))
    w = max(0.0, min(1.0, edge * 2.0))
    z_target = Z_NECK - (r - NECK_R) * SLOPE_K
    z_new = p.z + (z_target - p.z) * w
    if z_new < p.z - 1e-6:
        worst_drop = max(worst_drop, p.z - z_new)
        v.co = Minv @ Vector((p.x, p.y, z_new))
        moved += 1
R["ops"]["shoulder_verts_sloped"] = moved
R["ops"]["shoulder_max_drop_cm"] = round(100.0 * worst_drop, 1)

# ---- 2. close the small holes -----------------------------------------------------------------
bd = [e for e in bm.edges if len(e.link_faces) == 1]
adj = {}
for e in bd:
    a, b = e.verts
    adj.setdefault(a, []).append((b, e))
    adj.setdefault(b, []).append((a, e))
seen = set()
comps = []
for v0 in adj:
    if v0 in seen:
        continue
    stack, verts, edges = [v0], set(), set()
    seen.add(v0)
    while stack:
        v = stack.pop()
        verts.add(v)
        for nb, e in adj.get(v, []):
            edges.add(e)
            if nb not in seen:
                seen.add(nb)
                stack.append(nb)
    comps.append(edges)

holes = []
for edges in comps:
    perim = sum((M @ e.verts[0].co - M @ e.verts[1].co).length for e in edges)
    if perim < HOLE_MAX_PERIM:
        zs = [ (M @ v.co).z for e in edges for v in e.verts ]
        holes.append({"perimeter_cm": round(100 * perim, 1), "edges": len(edges),
                      "z_cm": [round(100 * min(zs), 1), round(100 * max(zs), 1)]})
R["ops"]["boundary_loops"] = len(comps)
R["ops"]["holes_found"] = holes
filled = 0
before_faces = len(bm.faces)
for edges in comps:
    perim = sum((M @ e.verts[0].co - M @ e.verts[1].co).length for e in edges)
    if perim >= HOLE_MAX_PERIM:
        continue
    try:
        bmesh.ops.holes_fill(bm, edges=list(edges), sides=0)
        filled += 1
    except Exception as exc:
        R["errors"].append("holes_fill: %s" % str(exc)[:200])
bm.faces.ensure_lookup_table()
R["ops"]["holes_filled"] = filled
R["ops"]["faces_before"] = before_faces
R["ops"]["faces_after"] = len(bm.faces)

bm.to_mesh(me)
me.update()
co2 = [obj.matrix_world @ v.co for v in me.vertices]
R["census"]["z_after_cm"] = [round(100.0 * min(p.z for p in co2), 1),
                             round(100.0 * max(p.z for p in co2), 1)]
save()
L("sloped=%d max_drop=%.1fcm holes=%d/%d faces=%d" % (
    moved, 100 * worst_drop, filled, len(holes), len(me.polygons)))

bpy.ops.wm.save_as_mainfile(filepath=DST)

# ---- clay renders -----------------------------------------------------------------------------
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.render.resolution_x = 720
sc.render.resolution_y = 1020
sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"
sh = sc.display.shading
sh.light = "STUDIO"
sh.color_type = "SINGLE"
sh.single_color = (0.62, 0.62, 0.63)
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.curvature_ridge_factor = 1.0
sh.curvature_valley_factor = 1.0
sh.show_shadows = True
sh.shadow_intensity = 0.55
sh.background_type = "VIEWPORT"
sh.background_color = (0.14, 0.15, 0.17)
sc.display.render_aa = "8"

cam_data = bpy.data.cameras.new("w278_cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 2.05
cam = bpy.data.objects.new("w278_cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
z_mid = 0.5 * (min(p.z for p in co2) + max(p.z for p in co2))
FRONT = math.radians(270.0)   # measured in w277: the garment's own opening


def shoot(tag, az_deg, body_on):
    if body is not None:
        body.hide_render = not body_on
    a = FRONT + math.radians(az_deg)
    loc = Vector((cx + 4.0 * math.cos(a), cy + 4.0 * math.sin(a), z_mid))
    cam.location = loc
    cam.rotation_euler = (Vector((cx, cy, z_mid)) - loc).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(SHOTS, "w278_%s.png" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"tag": tag, "az": az_deg, "body": body_on, "png": path})
    save()


for az, tag in ((0.0, "cloak_front"), (90.0, "cloak_left"),
                (180.0, "cloak_back"), (315.0, "cloak_three_quarter")):
    shoot(tag, az, False)
shoot("body_front", 0.0, True)

L("DONE shots=%d errors=%d" % (len(R["shots"]), len(R["errors"])))
save()
