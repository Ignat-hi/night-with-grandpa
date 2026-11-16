"""w287_collar.py -- the collar's flaps are RADIAL, so smooth the radius around the azimuth.

THE TAB SIGNS. w281 dropped vertices in z 139..149 by `max(0, r - 10.5) * 0.47` -- a function of
radius only -- and the collar still renders as a flat band with two rectangular flaps. A drop that
depends on r cannot remove a feature that varies with THETA: a radial flap stays a flap, it just
moves down with the rest of its radius. So the thing to flatten is the radius as a function of
azimuth, not as a function of height.

WHAT THIS DOES, in one band (z 131.5..150.5 cm, r > 5 cm -- the collar, between the skirt's rim and
the hood's base):

    for each 5 degree azimuth bin: take the MEDIAN radius of its vertices
    median (not mean, so a few tatter spikes cannot drag a bin)
    then a 5-bin moving average over azimuth, and each vertex is moved radially to its bin's
    smoothed radius, keeping its own angle and its own height.

Median-then-smooth is chosen because the flaps are wide features and the tatters are narrow ones:
a median rejects a spike inside its own bin, the moving average removes the wide flaps, and nothing
moves in z at all. The report prints the largest radial correction, so a smoothing pass that
accidentally flattens something structural is visible as an implausibly large number rather than
being judged from a picture.

Reads `..._v4.blend`, writes `..._v5.blend`. The committed v4 is untouched, so a worse result costs
one file, not the candidate.
"""

import json
import math
import os
import statistics

import bmesh
import bpy
from mathutils import Vector

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
DST = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v5.blend"
SHOTS = r"E:/GNight/_staging"
REPORT = r"E:/GNight/_staging/w287_collar.json"

GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

Z_LO, Z_HI = 1.315, 1.505
R_MIN = 0.050
BINS = 72            # 5 degrees
SMOOTH = 2           # +/- bins in the moving average
BLEND = 0.85         # how much of the correction to apply

R = {"errors": [], "ops": {}, "shots": []}


def L(m):
    print("[w287] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects[GARMENT]
body = bpy.data.objects.get(BODY)
M = obj.matrix_world
Minv = M.inverted()
me = obj.data

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
co = {v.index: (M @ v.co) for v in bm.verts}
cx = sum(p.x for p in co.values()) / len(co)
cy = sum(p.y for p in co.values()) / len(co)
allz = [p.z for p in co.values()]
z_mid = 0.5 * (min(allz) + max(allz))

band = []
for v in bm.verts:
    p = co[v.index]
    if Z_LO <= p.z <= Z_HI:
        r = math.hypot(p.x - cx, p.y - cy)
        if r > R_MIN:
            th = math.degrees(math.atan2(p.y - cy, p.x - cx)) % 360.0
            band.append((v, p, r, th, int(th / (360.0 / BINS)) % BINS))
R["ops"]["band_verts"] = len(band)
if not band:
    R["errors"].append("empty band")
    save()
    raise SystemExit(0)

bins = {}
for v, p, r, th, b in band:
    bins.setdefault(b, []).append(r)
med = {b: statistics.median(rs) for b, rs in bins.items()}
R["ops"]["bins_occupied"] = len(med)

sm = {}
for b in range(BINS):
    vals = [med[(b + k) % BINS] for k in range(-SMOOTH, SMOOTH + 1) if (b + k) % BINS in med]
    sm[b] = sum(vals) / len(vals) if vals else med.get(b)

R["ops"]["r_median_cm"] = [round(100 * med[b], 1) if b in med else None for b in range(BINS)]
R["ops"]["r_smoothed_cm"] = [round(100 * sm[b], 1) if sm[b] else None for b in range(BINS)]

moved, worst, total = 0, 0.0, 0.0
for v, p, r, th, b in band:
    target = sm.get(b)
    if not target:
        continue
    r_new = r + (target - r) * BLEND
    d = abs(r_new - r)
    if d < 1e-6:
        continue
    k = r_new / r
    v.co = Minv @ Vector((cx + (p.x - cx) * k, cy + (p.y - cy) * k, p.z))
    moved += 1
    worst = max(worst, d)
    total += d

R["ops"]["moved"] = moved
R["ops"]["max_correction_cm"] = round(100 * worst, 1)
R["ops"]["mean_correction_cm"] = round(100 * total / moved, 2) if moved else 0.0
bm.to_mesh(me)
me.update()
save()
L("band=%d moved=%d max=%.1fcm mean=%.2fcm" % (len(band), moved,
                                               R["ops"]["max_correction_cm"],
                                               R["ops"]["mean_correction_cm"]))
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
sh.show_shadows = False
sh.background_type = "VIEWPORT"
sh.background_color = (0.14, 0.15, 0.17)
sc.display.render_aa = "8"

cd = bpy.data.cameras.new("c")
cd.type = "ORTHO"
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(tag, az, body_on=False, ortho=2.05, zc=None):
    if body is not None:
        body.hide_render = not body_on
    cd.ortho_scale = ortho
    a = math.radians(270.0 + az)
    zz = z_mid if zc is None else zc
    loc = Vector((cx + 4.0 * math.cos(a), cy + 4.0 * math.sin(a), zz))
    cam.location = loc
    cam.rotation_euler = (Vector((cx, cy, zz)) - loc).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(SHOTS, "w287_%s.png" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"tag": tag, "png": path})
    save()


shoot("body_front", 0.0, True)
shoot("cloak_three_quarter", 315.0)
shoot("collar", 20.0, True, ortho=0.95, zc=1.40)
shoot("head_front", 0.0, True, ortho=0.85, zc=1.62)
L("DONE shots=%d" % len(R["shots"]))
save()
