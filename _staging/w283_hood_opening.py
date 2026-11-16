"""w283_hood_opening.py -- the hood has no face opening, and two "defects" were my own instrument.

w282 MEASURED THE STRUCTURE, and it corrects three of my own readings:

  island A  10 259 verts, 19 705 faces, 863 boundary edges, z 12.7..144.0   the SKIRT
            the 863 boundary edges are the 11 ragged hem loops (every one at z 13..28), so the skirt
            is a sealed bag: no hole anywhere except the tattered mouth.
  island B   6 372 verts, 12 744 faces,   0 boundary edges, z 143.6..181.9   the HOOD
            ZERO boundary edges. It is a WATERTIGHT CLOSED SHELL -- a loaf, not a hood. There is no
            opening for the face, which is why the face plate has to sit in front of it and reads
            as a photo card pasted on a blob.

  so the "rectangular holes" in the w281 three-quarter frame are NOT holes: the skirt has no
  boundary above 28 cm, so nothing can be missing there. They are clean-edged grey rectangles on a
  curved surface with flat edges -- Workbench's shadow-map tiles, i.e. an artefact of the setting I
  chose (show_shadows, intensity 0.55). This script renders with shadows OFF to confirm, rather
  than recording a defect the renderer invented.

THE FIX. Cut the face opening the hood never had: delete the hood island's faces inside a front
window (azimuth 270 +/- 50 deg, z 147..176 cm), then drop the vertices that leaves with no faces.
The crown above 176 cm stays closed -- a hood's top is closed -- and the back and sides stay closed.

Everything else is left alone: the skirt, the flare, the folds and the skin weights are untouched,
and no vertex outside the hood's front window moves. Renders four clay frames with shadows OFF and
one with the body, which is the frame that answers "does he read as a hooded figure".
"""

import json
import math
import os

import bmesh
import bpy
from mathutils import Vector

SRC = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v3.blend"
DST = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
SHOTS = r"E:/GNight/_staging"
REPORT = r"E:/GNight/_staging/w283_hood_opening.json"

GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

FRONT_DEG = 270.0
HALF_DEG = 50.0
Z_LO, Z_HI = 1.470, 1.760

R = {"errors": [], "ops": {}, "shots": []}


def L(m):
    print("[w283] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))


bpy.ops.wm.open_mainfile(filepath=SRC)
obj = bpy.data.objects[GARMENT]
body = bpy.data.objects.get(BODY)
M = obj.matrix_world
me = obj.data

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bm.faces.ensure_lookup_table()
co = {v.index: (M @ v.co) for v in bm.verts}

# ---- the hood island: the one holding the highest vertex (w282: it is the z 143.6..181.9 one) ----
top_v = max(bm.verts, key=lambda v: co[v.index].z)
stack, hood_verts = [top_v], {top_v}
while stack:
    v = stack.pop()
    for e in v.link_edges:
        for nb in e.verts:
            if nb not in hood_verts:
                hood_verts.add(nb)
                stack.append(nb)
hood_faces = set()
for v in hood_verts:
    hood_faces.update(v.link_faces)
R["ops"]["hood"] = {"verts": len(hood_verts), "faces": len(hood_faces),
                    "z_cm": [round(100 * min(co[v.index].z for v in hood_verts), 1),
                             round(100 * max(co[v.index].z for v in hood_verts), 1)]}

# the hood's own centre, so the window is symmetric on the garment rather than on the scene origin
hx = sum(co[v.index].x for v in hood_verts) / len(hood_verts)
hy = sum(co[v.index].y for v in hood_verts) / len(hood_verts)

half = math.radians(HALF_DEG)
cut = []
for f in hood_faces:
    ps = [co[v.index] for v in f.verts]
    zc = sum(p.z for p in ps) / len(ps)
    if not (Z_LO <= zc <= Z_HI):
        continue
    inside = True
    for p in ps:
        d = math.atan2(p.y - hy, p.x - hx) - math.radians(FRONT_DEG)
        d = (d + math.pi) % (2.0 * math.pi) - math.pi
        if abs(d) > half:
            inside = False
            break
    if inside:
        cut.append(f)

faces_before = len(bm.faces)
if not cut:
    R["errors"].append("no hood faces fell inside the face window; nothing cut")
else:
    bmesh.ops.delete(bm, geom=cut, context="FACES_ONLY")
loose = [v for v in bm.verts if not v.link_faces]
if loose:
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
bm.faces.ensure_lookup_table()

R["ops"]["faces_cut"] = len(cut)
R["ops"]["loose_verts_removed"] = len(loose)
R["ops"]["faces"] = [faces_before, len(bm.faces)]
R["ops"]["verts"] = [len(me.vertices), len(bm.verts)]

bm.to_mesh(me)
me.update()
save()
L("hood window: cut=%d loose=%d faces %d->%d verts->%d" % (
    len(cut), len(loose), faces_before, len(me.polygons), len(me.vertices)))

bpy.ops.wm.save_as_mainfile(filepath=DST)

# ---- clay renders: shadows OFF, because the last set's "square holes" were shadow tiles ---------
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
sh.show_shadows = False          # <-- the setting that drew the "holes"
sh.background_type = "VIEWPORT"
sh.background_color = (0.14, 0.15, 0.17)
sc.display.render_aa = "8"

cd = bpy.data.cameras.new("c")
cd.type = "ORTHO"
cd.ortho_scale = 2.05
cam = bpy.data.objects.new("c", cd)
sc.collection.objects.link(cam)
sc.camera = cam
cx = sum(p.x for p in co.values()) / len(co)
cy = sum(p.y for p in co.values()) / len(co)
z_mid = 0.5 * (min(p.z for p in co.values()) + max(p.z for p in co.values()))
ZS = [p.z for p in (M @ v.co for v in me.vertices)]
z_mid = 0.5 * (min(ZS) + max(ZS))


def shoot(tag, az, body_on=False, ortho=2.05, zc=None, elev=0.0):
    if body is not None:
        body.hide_render = not body_on
    cd.ortho_scale = ortho
    a = math.radians(FRONT_DEG + az)
    zz = z_mid if zc is None else zc
    loc = Vector((cx + 4.0 * math.cos(a), cy + 4.0 * math.sin(a), zz + elev))
    cam.location = loc
    cam.rotation_euler = (Vector((cx, cy, zz)) - loc).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(SHOTS, "w283_%s.png" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"tag": tag, "png": path, "bytes": os.path.getsize(path)})
    save()


shoot("cloak_front", 0.0)
shoot("cloak_three_quarter", 315.0)
shoot("cloak_left", 90.0)
shoot("body_front", 0.0, True)
shoot("head_front", 0.0, True, ortho=0.80, zc=1.60)
L("DONE shots=%d errors=%d" % (len(R["shots"]), len(R["errors"])))
save()
