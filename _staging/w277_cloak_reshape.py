"""w277_cloak_reshape.py -- give the garment a cloak's silhouette, in the authored source.

WHY THIS LANE EXISTS, with the numbers it answers (Research/w271_cloak_tear_2026-11-16.md S4):

  torso band 120-150 cm   gap 0 deg      -> a CLOSED ring, i.e. a shroud, not a cloak
  every opening           195-210 deg    -> the head is at 269.7 deg, so the front is 60-75 deg off
  hem radius              23.0-34.5 cm   -> a 46-69 cm tube around a ~190 cm figure
  crown                   5.2-6.8 cm, closing ABOVE the head -> the "candle flame" peak
  shoulders / folds       none           -> the sheet is a surface of revolution

None of that can come from the solver: a simulation adds motion to a surface, it cannot add a cut.
So this script edits `GN_Cloth_Source` -- the garment, which is a SEPARATE, fully skinned object
(16 715 verts, 16 715/16 715 weighted, ARMATURE -> GN_Endo; measured by _staging/w275_blend_census.py)
-- and leaves `GN_Grandpa` and the armature untouched.

FOUR OPERATIONS, all expressed in the garment's OWN azimuth, so nothing here assumes which way the
Blender mesh faces after the FBX axis conversion:

  1. OPEN THE FRONT.  The mesh already has an opening; the script measures where it is (largest
     contiguous empty azimuth run per height band) and EXTENDS it down through the torso as a V.
     That is why the front is derived, not hard-coded: the UE-side measurement says 195-210 deg and
     the face says 269.7 deg, but those are UE coordinates and this is Blender's.
  2. FLARE THE HEM.   radial scale 1.0 above the hip, rising to ~1.6 at the hem: 23-34 cm -> 38-55 cm.
  3. ROUND THE CROWN. Vertices above the head bone's tip are damped toward a skull-sized dome, so the
     hood stops being a cone that closes above the skull.
  4. CUT FOLDS.       radial ripple, amplitude 0 at the shoulder and ~9 % at the hem, 7 lobes. Folds
     must come from geometry; at rest the solver has nothing to fold.

Vertex groups are per-vertex attributes and are never touched, so the skinning survives. Faces are
deleted for the opening; vertices left with no faces are removed.

Writes Art/WIP/GN_Cloak_Candidate_v1.blend (the source file is opened read-only), and renders six
Workbench clay frames -- four garment-only azimuths and two with the body -- because the verdict that
matters is the silhouette, and it is cheaper than a UE re-import (which is the step that produced the
Y-mirror defect in w167).
"""

import json
import math
import os

import bpy
from mathutils import Vector

SRC = r"E:/GNight/Art/WIP/GN_Endo_v46_ClothPrep.blend"
DST = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v1.blend"
SHOTS = r"E:/GNight/_staging"
REPORT = r"E:/GNight/_staging/w277_reshape.json"

GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"
ARMATURE = "GN_Endo"

# --- tuning ------------------------------------------------------------------------------------
HEM_FLARE = 1.60          # radial multiplier at the hem
HIP_FRACTION = 0.42       # of total garment height, above which the flare has faded out
OPEN_TOP_FRACTION = 0.72  # the V opening stops at this height (chest / clasp)
OPEN_HALF_DEG_TOP = 11.0  # opening half-width at the top of the V
OPEN_HALF_DEG_HEM = 44.0  # ... and at the hem
CROWN_DAMP = 0.30         # how much of the peak above the skull survives
CROWN_SKULL_R = 0.135     # metres; the dome the hood is pulled toward
FOLD_LOBES = 7
FOLD_AMP_HEM = 0.09
FOLD_AMP_TOP = 0.015

R = {"errors": [], "census": {}, "ops": {}, "shots": []}


def L(m):
    print("[w277] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


def bands(zs, rs, zmin, zmax, n=9, bins=24):
    """Per-band mean radius and the largest contiguous EMPTY azimuth run, in degrees."""
    out = []
    h = (zmax - zmin) / float(n)
    for i in range(n):
        lo = zmin + i * h
        hi = lo + h
        acc = [[] for _ in range(bins)]
        for z, r, th in zs:
            if lo <= z < hi or (i == n - 1 and z == zmax):
                b = int(((th + 360.0) % 360.0) / (360.0 / bins)) % bins
                acc[b].append(r)
        empty = [b for b in range(bins) if not acc[b]]
        # largest contiguous empty run, wrapping
        best = (0, 0, 0)
        if len(empty) == bins:
            best = (360.0, 0.0, 0.0)
        elif empty:
            seen = set()
            for b in empty:
                if b in seen:
                    continue
                run = []
                j = b
                while j % bins in empty:
                    run.append(j % bins)
                    seen.add(j % bins)
                    j += 1
                    if len(run) > bins:
                        break
                if len(run) > best[0]:
                    c0 = run[0] * (360.0 / bins)
                    span = len(run) * (360.0 / bins)
                    best = (span, (c0 + span / 2.0) % 360.0, float(len(run)))
        rs_in = [r for v in acc for r in v]
        out.append({
            "band_cm": [round(lo * 100.0, 1), round(hi * 100.0, 1)],
            "verts": len(rs_in),
            "r_mean_cm": round(100.0 * (sum(rs_in) / len(rs_in)), 1) if rs_in else None,
            "r_min_cm": round(100.0 * min(rs_in), 1) if rs_in else None,
            "r_max_cm": round(100.0 * max(rs_in), 1) if rs_in else None,
            "gap_deg": round(best[0], 1),
            "gap_center_deg": round(best[1], 1),
            "occupied_bins": bins - len(empty),
        })
    return out


bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects.get(GARMENT)
if obj is None:
    raise RuntimeError("no object named %r" % GARMENT)
body = bpy.data.objects.get(BODY)
arm = bpy.data.objects.get(ARMATURE)

M = obj.matrix_world
co_w = [M @ v.co for v in obj.data.vertices]
zs = [p.z for p in co_w]
zmin, zmax = min(zs), max(zs)
cx = sum(p.x for p in co_w) / len(co_w)
cy = sum(p.y for p in co_w) / len(co_w)

meas = []
for p in co_w:
    r = math.hypot(p.x - cx, p.y - cy)
    th = math.degrees(math.atan2(p.y - cy, p.x - cx))
    meas.append((p.z, r, th))

R["census"]["garment"] = {
    "verts": len(obj.data.vertices),
    "faces": len(obj.data.polygons),
    "z_cm": [round(100.0 * zmin, 1), round(100.0 * zmax, 1)],
    "verts_weighted": sum(1 for v in obj.data.vertices
                          if any(g.weight > 0.0 for g in v.groups)),
    "groups": len(obj.vertex_groups),
    "matrix_world": [round(x, 4) for row in obj.matrix_world for x in row],
}
R["census"]["bands_before"] = bands(meas, None, zmin, zmax)

# --- the head, from the armature, so the crown and the opening are body-relative -----------------
head_top = None
bone_z = {}
if arm is not None:
    AM = arm.matrix_world
    for b in arm.data.bones:
        hz = (AM @ b.head_local).z
        tz = (AM @ b.tail_local).z
        bone_z[b.name] = [round(100.0 * hz, 1), round(100.0 * tz, 1)]
        if b.name == "head":
            head_top = max(hz, tz)
R["census"]["bones_cm"] = bone_z
if head_top is None:
    head_top = zmin + 0.83 * (zmax - zmin)
    R["errors"].append("no 'head' bone; head_top fell back to 83% of the garment height")
R["census"]["head_top_cm"] = round(100.0 * head_top, 1)

# --- which azimuth is the front? the garment's own longest opening, weighted toward the hood -----
gaps = [(b["gap_deg"], b["gap_center_deg"], b["band_cm"]) for b in R["census"]["bands_before"]
        if b["gap_deg"] >= 20.0]
if gaps:
    wsum = sum(g[0] for g in gaps)
    th_front = sum(g[0] * g[1] for g in gaps) / wsum
else:
    th_front = 0.0
    R["errors"].append("no band had a >= 20 deg opening; front assumed at 0 deg")
th_front %= 360.0
R["census"]["front_deg"] = round(th_front, 1)
R["census"]["front_evidence"] = [{"gap_deg": g[0], "centre_deg": g[1], "band_cm": g[2]} for g in gaps]

# --- reshape ------------------------------------------------------------------------------------
import bmesh  # noqa: E402

me = obj.data
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()

z_hip = zmin + HIP_FRACTION * (zmax - zmin)
z_open_hi = zmin + OPEN_TOP_FRACTION * (zmax - zmin)

moved = 0
for v in bm.verts:
    p = M @ v.co
    dx, dy = p.x - cx, p.y - cy
    r = math.hypot(dx, dy)
    th = math.atan2(dy, dx)
    if r < 1e-6:
        continue
    r_new = r

    # 2. flare the hem
    if p.z < z_hip:
        t = (z_hip - p.z) / max(z_hip - zmin, 1e-6)
        r_new *= 1.0 + (HEM_FLARE - 1.0) * (t ** 1.5)

    # 3. round the crown toward a skull-sized dome
    z_new = p.z
    if p.z > head_top:
        f = (p.z - head_top) / max(zmax - head_top, 1e-6)
        cap = max(CROWN_SKULL_R, r * 0.92)
        r_new = r_new + (min(r_new, cap) - r_new) * min(1.0, 1.2 * f)
        z_new = head_top + (p.z - head_top) * CROWN_DAMP * (1.0 - 0.35 * f)

    # 4. folds, growing toward the hem
    tz = 1.0 - max(0.0, min(1.0, (p.z - zmin) / max(zmax - zmin, 1e-6)))
    amp = FOLD_AMP_TOP + (FOLD_AMP_HEM - FOLD_AMP_TOP) * tz
    r_new *= 1.0 + amp * math.sin(FOLD_LOBES * th)

    if abs(r_new - r) > 1e-9 or abs(z_new - p.z) > 1e-9:
        k = r_new / r
        v.co = M.inverted() @ Vector((cx + dx * k, cy + dy * k, z_new))
        moved += 1

R["ops"]["verts_moved"] = moved

# 1. open the front: extend the existing opening downward as a V through the torso
cut = []
for f in bm.faces:
    vs = [(M @ v.co) for v in f.verts]
    zc = sum(p.z for p in vs) / len(vs)
    if zc < zmin + 0.01 or zc > z_open_hi:
        continue
    t = 1.0 - (zc - zmin) / max(z_open_hi - zmin, 1e-6)   # 0 at the top, 1 at the hem
    half = math.radians(OPEN_HALF_DEG_TOP + (OPEN_HALF_DEG_HEM - OPEN_HALF_DEG_TOP) * t)
    inside = True
    for p in vs:
        d = math.atan2(p.y - cy, p.x - cx) - math.radians(th_front)
        d = (d + math.pi) % (2.0 * math.pi) - math.pi
        if abs(d) > half:
            inside = False
            break
    if inside:
        cut.append(f)

faces_before = len(bm.faces)
if cut:
    bmesh.ops.delete(bm, geom=cut, context="FACES_ONLY")
loose = [v for v in bm.verts if not v.link_faces]
if loose:
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
R["ops"]["faces_deleted"] = len(cut)
R["ops"]["loose_verts_removed"] = len(loose)
R["ops"]["faces_before"] = faces_before
bm.to_mesh(me)
me.update()
R["ops"]["faces_after"] = len(me.polygons)
R["ops"]["verts_after"] = len(me.vertices)

co2 = [obj.matrix_world @ v.co for v in me.vertices]
R["census"]["z_after_cm"] = [round(100.0 * min(p.z for p in co2), 1),
                             round(100.0 * max(p.z for p in co2), 1)]
meas2 = [(p.z, math.hypot(p.x - cx, p.y - cy),
          math.degrees(math.atan2(p.y - cy, p.x - cx))) for p in co2]
R["census"]["bands_after"] = bands(meas2, None, zmin, zmax)
R["census"]["weights_kept"] = sum(1 for v in me.vertices
                                  if any(g.weight > 0.0 for g in v.groups))
save()
L("reshaped: moved=%d faces_cut=%d faces %d->%d verts=%d" % (
    moved, len(cut), faces_before, len(me.polygons), len(me.vertices)))

bpy.ops.wm.save_as_mainfile(filepath=DST)

# --- clay renders: four garment-only azimuths plus two with the body -----------------------------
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

cam_data = bpy.data.cameras.new("w277_cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 2.05
cam = bpy.data.objects.new("w277_cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

z_mid = 0.5 * (zmin + zmax)


def shoot(tag, az_deg, body_on):
    if body is not None:
        body.hide_render = not body_on
    a = math.radians(th_front + az_deg)
    d = 4.0
    loc = Vector((cx + d * math.cos(a), cy + d * math.sin(a), z_mid))
    cam.location = loc
    cam.rotation_euler = (Vector((cx, cy, z_mid)) - loc).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(SHOTS, "w277_%s.png" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"tag": tag, "az_from_front_deg": az_deg, "body": body_on,
                       "th_front_deg": round(th_front, 1), "png": path,
                       "bytes": os.path.getsize(path) if os.path.exists(path) else 0})
    save()


for az, tag in ((0.0, "cloak_front"), (90.0, "cloak_left"),
                (180.0, "cloak_back"), (270.0, "cloak_right")):
    shoot(tag, az, False)
shoot("body_front", 0.0, True)
shoot("body_side", 90.0, True)

L("DONE shots=%d errors=%d" % (len(R["shots"]), len(R["errors"])))
save()
