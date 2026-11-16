"""w288_unseal.py -- delete the skirt bag's top seal, so the sheet ends at the shoulder line.

WHY, from three failed displacements (Research/w277_cloak_shape_2026-11-16.md S8):

  w278  profile band 2 cm too high                       302 verts, 2.0 cm   no change
  w281  cone: drop = max(0, r-10.5)*0.47                 1 935 verts, 8.7 cm no change
  w287  radial: median radius per 5 deg bin, smoothed     3 466 verts, 7.2 cm no change

and the close-up that explains all three: the "collar plate" is a thick HORIZONTAL ANNULUS with a
tattered under-rim, i.e. the skirt bag's TOP SEAL. w282 measured the same thing from the other side --
the skirt island is closed above 28 cm, its only boundary edges are at the hem. A seal is a face in
the ZY/Z=const plane; no function of radius or of azimuth can give it a slope, which is why every
profile fix left it a plate.

THE CUT. Delete the skirt island's faces whose centroid is above z = 130 cm AND inside r = 26 cm.
That removes the horizontal cap and the inner rim around the neck, and keeps the sheet's own outer
wall, which already reaches r ~ 29 cm at z 144. The garment then terminates at a shoulder edge
instead of a table top.

WHAT IT COSTS, and it is reported rather than assumed: the deleted geometry carries `clavicle_L/R`
weights (638 + 635 verts garment-wide). This script counts how many weighted vertices actually go, per
group, so the cloth-author consequences are a number in the log and not a surprise at rebind time.

Reads `..._v4.blend` (the committed, verified candidate -- NOT v5, whose radial pass gave nothing),
writes `..._v6.blend`, renders four clay frames. Nothing in Content/ or the shipped blend is touched.
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
DST = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v6.blend"
SHOTS = r"E:/GNight/_staging"
REPORT = r"E:/GNight/_staging/w288_unseal.json"

GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

Z_CUT = 1.300      # metres; everything above this that is inside R_CUT goes
R_CUT = 0.260

R = {"errors": [], "ops": {}, "shots": []}


def L(m):
    print("[w288] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects[GARMENT]
body = bpy.data.objects.get(BODY)
M = obj.matrix_world
me = obj.data
co = {i: (M @ v.co) for i, v in enumerate(me.vertices)}
cx = sum(p.x for p in co.values()) / len(co)
cy = sum(p.y for p in co.values()) / len(co)
z_mid = 0.5 * (min(p.z for p in co.values()) + max(p.z for p in co.values()))

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()

# the skirt island: everything except the hood (the island holding the highest vertex)
top = max(bm.verts, key=lambda v: (M @ v.co).z)
stack, hood = [top], {top}
while stack:
    v = stack.pop()
    for e in v.link_edges:
        for nb in e.verts:
            if nb not in hood:
                hood.add(nb)
                stack.append(nb)
skirt = [v for v in bm.verts if v not in hood]
R["ops"]["islands"] = {"skirt_verts": len(skirt), "hood_verts": len(hood)}

# group names, to report which weights the cut removes
gname = {g.index: g.name for g in obj.vertex_groups}


def weights_of(bv):
    """BMVert carries no vertex-group data; the deform weights live on the mesh vertex it came from,
    and bmesh.from_mesh preserves indices, so read through `me` by index."""
    out = {}
    i = bv.index
    if i < 0 or i >= len(me.vertices):
        return out
    for g in me.vertices[i].groups:
        n = gname.get(g.group)
        if n and g.weight > 0.0:
            out[n] = round(g.weight, 3)
    return out


cut, kept_z = [], []
for f in bm.faces:
    if all(v in hood for v in f.verts):
        continue
    ps = [M @ v.co for v in f.verts]
    zc = sum(p.z for p in ps) / len(ps)
    r = math.hypot(sum(p.x for p in ps) / len(ps) - cx, sum(p.y for p in ps) / len(ps) - cy)
    if zc > Z_CUT and r < R_CUT:
        cut.append(f)
    else:
        kept_z.append(zc)

R["ops"]["faces_in_skirt_cut"] = len(cut)
R["ops"]["skirt_top_after_cm"] = round(100 * max(kept_z), 1) if kept_z else None

# which verts die (only those whose every face is cut)
cut_set = set(cut)
dying = [v for v in bm.verts if v.link_faces and all(f in cut_set for f in v.link_faces)]
loss = {}
for v in dying:
    for n, w in weights_of(v).items():
        loss[n] = loss.get(n, 0) + 1
R["ops"]["verts_removed"] = len(dying)
R["ops"]["weights_lost_by_group"] = dict(sorted(loss.items(), key=lambda kv: -kv[1]))

faces_before = len(bm.faces)
verts_before = len(bm.verts)
if cut:
    bmesh.ops.delete(bm, geom=cut, context="FACES_ONLY")
loose = [v for v in bm.verts if not v.link_faces]
if loose:
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
R["ops"]["faces"] = [faces_before, len(bm.faces)]
R["ops"]["verts"] = [verts_before, len(bm.verts)]
bm.to_mesh(me)
me.update()
save()
L("cut=%d faces %d->%d verts %d->%d skirt top -> %s cm" % (
    len(cut), faces_before, len(me.polygons), verts_before, len(me.vertices),
    R["ops"]["skirt_top_after_cm"]))
L("weights lost: %s" % R["ops"]["weights_lost_by_group"])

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
    path = os.path.join(SHOTS, "w288_%s.png" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"tag": tag, "png": path})
    save()


shoot("body_front", 0.0, True)
shoot("cloak_three_quarter", 315.0)
shoot("collar", 20.0, True, ortho=0.95, zc=1.40)
shoot("head_front", 0.0, True, ortho=0.85, zc=1.62)
L("DONE shots=%d errors=%d" % (len(R["shots"]), len(R["errors"])))
save()
