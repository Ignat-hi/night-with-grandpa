"""w281_shoulder_cone.py -- replace the shoulder UNDERCUT with a slope.

WHAT THE MEASUREMENTS ACTUALLY SAY (this is the third reading; the first two were wrong):

  w277  "the hem is a candle"          -> true, fixed: the flare gives r 39 -> 64 cm at the hem
  w278  "there is a flat shelf at z 150" -> it moved 302 verts by 2 cm because the geometry is lower
  w279  "the hood floats above the plate" -> the zoom LOOKS like two shells with an air gap
  w280  boundary-loop census            -> REFUTES the gap: the highest rim is a 23-vertex loop at
                                           z 137..140.5 (r 26..29). There is NO boundary at z 145..150,
                                           so the hood and the plate are ONE continuous surface.

The real defect is a PINCH: r_max is 28.8 cm at z=144 and 18.5 cm at z=147 -- a 10 cm change over
3 cm of height, i.e. a 73 degree undercut. That is why it renders as a table edge with a shadow
line under it: it IS an overhang, and a smoothed-shaded sheet under a light from above is dark
immediately beneath it.

So the fix is not a weld and not a drop; it is the ordinary garment slope the mesh never got:

    drop(z, r) = max(0, r - 10.5 cm) * 0.47      inside z 139..149, ramped to zero at the edges

which maps the horizontal ring onto a cone: 10.5 cm radius stays put, 29 cm radius drops 8.7 cm.
The hood's lower rings are inside that band too, so they are pulled down onto the shoulder -- the
transition becomes one continuous surface, which is exactly what a hood sitting on a cloak does.

Reads Art/WIP/GN_Cloak_Candidate_v2.blend, writes ..._v3.blend, renders five clay frames including
the same low zoom that showed the undercut, so the before/after are the same instrument.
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
REPORT = r"E:/GNight/_staging/w281_shoulder_cone.json"

GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

BAND_LO, BAND_HI = 1.390, 1.492
R_FREE = 0.105     # metres of radius that does not move
K = 0.47           # metres of drop per metre of radius beyond R_FREE
RAMP = 0.012       # metres of smooth join at each edge of the band

R = {"errors": [], "ops": {}, "shots": []}


def L(m):
    print("[w281] " + str(m))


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

me = obj.data
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
Minv = M.inverted()


def profile(pts, lo=136, hi=156):
    out = []
    for zc in range(lo, hi):
        z0, z1 = zc / 100.0, (zc + 1) / 100.0
        rs = [math.hypot(p.x - cx, p.y - cy) for p in pts if z0 <= p.z < z1]
        if rs:
            out.append({"z_cm": zc, "n": len(rs), "r_max_cm": round(100 * max(rs), 1)})
    return out


R["ops"]["profile_before"] = profile(co)

moved, worst = 0, 0.0
for v in bm.verts:
    p = M @ v.co
    if not (BAND_LO <= p.z <= BAND_HI):
        continue
    r = math.hypot(p.x - cx, p.y - cy)
    drop = max(0.0, r - R_FREE) * K
    if drop <= 0.0:
        continue
    # smooth the join at both edges of the band so the new slope meets the sheet, not a crease
    e = min(p.z - BAND_LO, BAND_HI - p.z)
    w = min(1.0, e / RAMP)
    drop *= w
    if drop > 1e-6:
        v.co = Minv @ Vector((p.x, p.y, p.z - drop))
        moved += 1
        worst = max(worst, drop)

R["ops"]["verts_dropped"] = moved
R["ops"]["max_drop_cm"] = round(100 * worst, 1)
bm.to_mesh(me)
me.update()
co2 = [M @ v.co for v in me.vertices]
R["ops"]["profile_after"] = profile(co2)
R["ops"]["z_cm"] = [round(100 * min(p.z for p in co2), 1), round(100 * max(p.z for p in co2), 1)]
save()
L("dropped=%d max=%.1fcm" % (moved, 100 * worst))
bpy.ops.wm.save_as_mainfile(filepath=DST)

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
sh.curvature_ridge_factor = 1.3
sh.curvature_valley_factor = 1.3
sh.show_shadows = True
sh.shadow_intensity = 0.55
sh.background_type = "VIEWPORT"
sh.background_color = (0.14, 0.15, 0.17)
sc.display.render_aa = "8"

cd = bpy.data.cameras.new("c")
cd.type = "ORTHO"
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
sc.camera = cam
FRONT = math.radians(270.0)
z_mid = 0.5 * (min(p.z for p in co2) + max(p.z for p in co2))


def shoot(tag, az, body_on=False, ortho=2.05, zc=None, elev=0.0):
    if body is not None:
        body.hide_render = not body_on
    cd.ortho_scale = ortho
    a = FRONT + math.radians(az)
    zz = z_mid if zc is None else zc
    loc = Vector((cx + 4.0 * math.cos(a), cy + 4.0 * math.sin(a), zz + elev))
    cam.location = loc
    cam.rotation_euler = (Vector((cx, cy, zz)) - loc).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(SHOTS, "w281_%s.png" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"tag": tag, "png": path})
    save()


shoot("cloak_front", 0.0)
shoot("cloak_left", 90.0)
shoot("cloak_three_quarter", 315.0)
shoot("body_front", 0.0, True)
shoot("zoom_low", 45.0, False, ortho=0.78, zc=1.455, elev=-0.12)
L("DONE shots=%d" % len(R["shots"]))
save()
