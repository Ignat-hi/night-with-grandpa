"""w280_weld_hood.py -- close the gap between the floating hood and the shoulder plate.

THE MEASUREMENT THAT SENT ME HERE. A clay close-up from below (w279_low.png) shows the garment as
two shells: a closed-top hood TUBE whose bottom rim is cut at an angle, floating a few centimetres
ABOVE a flat shoulder plate with a stepped lip. w278 tried to "slope the shoulder" at z 146..154 and
moved 302 vertices by at most 2.0 cm -- because the geometry is 2 cm lower: z=144 holds 578 vertices
out to r=28.8 cm and by z=147 the widest is 18.5 cm. A 3 cm step, and the hood rim hovers over it.

So there is nothing to slope. The hood has to MEET the plate. This script:

  1. enumerates every boundary loop (vertex count, perimeter, z range, mean radius, angular span),
     which identifies the hood's bottom rim as the highest closed rim and the neck opening as the
     small loop below it -- no guessing from a picture;
  2. drops the hood by the measured gap plus a 1 cm overlap, so the rim sinks into the plate
     instead of hovering;
  3. renders the same six clay frames.

A pure rigid drop is deliberately chosen over welding: it cannot tear the sheet, cannot change the
vertex count, and the skinning is untouched. If the rim's radius turns out to be wider than the
plate's outer edge, the log says so and the drop is skipped rather than smearing the hood.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v2.blend"
DST = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v3.blend"
SHOTS = r"E:/GNight/_staging"
REPORT = r"E:/GNight/_staging/w280_weld_hood.json"

GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

R = {"errors": [], "loops": [], "ops": {}, "shots": []}


def L(m):
    print("[w280] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects[GARMENT]
body = bpy.data.objects.get(BODY)
M = obj.matrix_world
co = [M @ v.co for v in obj.data.vertices]
cx = sum(p.x for p in co) / len(co)
cy = sum(p.y for p in co) / len(co)


def polar(p):
    return math.hypot(p.x - cx, p.y - cy), math.degrees(math.atan2(p.y - cy, p.x - cx))


me = obj.data
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()

# ---- 1. every boundary loop -------------------------------------------------------------------
adj = {}
for e in bm.edges:
    if len(e.link_faces) != 1:
        continue
    a, b = e.verts
    adj.setdefault(a, []).append((b, e))
    adj.setdefault(b, []).append((a, e))
seen, loops = set(), []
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
    ps = [M @ v.co for v in verts]
    perim = sum((M @ e.verts[0].co - M @ e.verts[1].co).length for e in edges)
    rs = [polar(p)[0] for p in ps]
    ths = sorted(polar(p)[1] for p in ps)
    # angular span, wrapping
    gaps = [(ths[(i + 1) % len(ths)] - ths[i]) % 360.0 for i in range(len(ths))] if len(ths) > 1 else [360.0]
    span = 360.0 - max(gaps)
    loops.append({
        "n": len(verts), "perimeter_cm": round(100 * perim, 1),
        "z_cm": [round(100 * min(p.z for p in ps), 1), round(100 * max(p.z for p in ps), 1)],
        "r_cm": [round(100 * min(rs), 1), round(100 * max(rs), 1)],
        "ang_span_deg": round(span, 1),
        "_verts": list(verts),
    })
loops.sort(key=lambda d: -d["z_cm"][1])
R["loops"] = [{k: v for k, v in d.items() if k != "_verts"} for d in loops]
save()
for d in R["loops"]:
    L("loop n=%-5d z=%-12s r=%-14s span=%-6s perim=%s" % (
        d["n"], d["z_cm"], d["r_cm"], d["ang_span_deg"], d["perimeter_cm"]))

# ---- 2. the drop -------------------------------------------------------------------------------
# The hood rim: the highest rim that is a closed ring of a tube (perimeter 0.5..3.0 m, all verts
# above the shoulder plate's own z range). The plate top: the highest vertex BELOW that rim whose
# radius is beyond the neck, i.e. the plate surface the rim should land on.
hood = next((d for d in loops if 50.0 <= d["perimeter_cm"] <= 300.0 and d["z_cm"][0] > 130.0), None)
if hood is None:
    R["errors"].append("no hood rim identified; nothing moved")
    save()
    raise SystemExit(0)

rim_min_z = hood["z_cm"][0] / 100.0
rim_r_max = hood["r_cm"][1] / 100.0
plate = [p for p in co if 1.35 <= p.z < rim_min_z - 0.002 and polar(p)[0] > 0.15]
plate_top = max((p.z for p in plate), default=None)
R["ops"]["hood_rim_cm"] = [hood["z_cm"][0], hood["z_cm"][1], hood["r_cm"][1], hood["perimeter_cm"]]
R["ops"]["plate_top_cm"] = round(100 * plate_top, 1) if plate_top else None

delta = 0.0
if plate_top is None:
    R["errors"].append("no plate found below the rim; nothing moved")
elif rim_r_max > 0.30:
    R["errors"].append("hood rim radius %.1f cm exceeds the shoulder; drop skipped" % (100 * rim_r_max))
else:
    delta = rim_min_z - plate_top + 0.010   # 1 cm of overlap, so the rim sinks in
    if delta <= 0.002:
        R["errors"].append("hood rim already meets the plate (gap %.1f cm); nothing moved"
                           % (100 * (rim_min_z - plate_top)))
        delta = 0.0
R["ops"]["drop_cm"] = round(100 * delta, 1)

moved = 0
if delta > 0.0:
    Minv = M.inverted()
    for v in bm.verts:
        p = M @ v.co
        if p.z >= rim_min_z - 0.002:
            v.co = Minv @ Vector((p.x, p.y, p.z - delta))
            moved += 1
R["ops"]["verts_dropped"] = moved
bm.to_mesh(me)
me.update()
co2 = [M @ v.co for v in me.vertices]
R["ops"]["z_after_cm"] = [round(100 * min(p.z for p in co2), 1),
                          round(100 * max(p.z for p in co2), 1)]
save()
L("drop=%.1fcm verts=%d z=%s" % (100 * delta, moved, R["ops"]["z_after_cm"]))
bpy.ops.wm.save_as_mainfile(filepath=DST)

# ---- 3. clay renders ---------------------------------------------------------------------------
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
sh.curvature_ridge_factor = 1.2
sh.curvature_valley_factor = 1.2
sh.show_shadows = True
sh.shadow_intensity = 0.55
sh.background_type = "VIEWPORT"
sh.background_color = (0.14, 0.15, 0.17)
sc.display.render_aa = "8"

cd = bpy.data.cameras.new("c")
cd.type = "ORTHO"
cd.ortho_scale = 2.05
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
sc.camera = cam
FRONT = math.radians(270.0)
z_mid = 0.5 * (min(p.z for p in co2) + max(p.z for p in co2))


def shoot(tag, az, body_on, ortho=2.05, zc=None, elev=0.0):
    if body is not None:
        body.hide_render = not body_on
    cd.ortho_scale = ortho
    a = FRONT + math.radians(az)
    zz = z_mid if zc is None else zc
    loc = Vector((cx + 4.0 * math.cos(a), cy + 4.0 * math.sin(a), zz + elev))
    cam.location = loc
    cam.rotation_euler = (Vector((cx, cy, zz)) - loc).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(SHOTS, "w280_%s.png" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"tag": tag, "png": path})
    save()


shoot("cloak_front", 0.0, False)
shoot("cloak_left", 90.0, False)
shoot("cloak_three_quarter", 315.0, False)
shoot("body_front", 0.0, True)
shoot("zoom_low", 45.0, False, ortho=0.78, zc=z_mid + 0.42, elev=-0.12)
L("DONE shots=%d errors=%d" % (len(R["shots"]), len(R["errors"])))
save()
