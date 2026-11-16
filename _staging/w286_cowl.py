"""w286_cowl.py -- project the hood forward over the face instead of behind it.

TWO MEASUREMENTS, both new this run, and one of them kills a hypothesis of mine:

1. THE FACE IS NOT IN THE HOOD. Blender-space, same frame for both:
       face plate GN_Face   y -7.9 .. -2.6   centroid -4.4   z 151.5..173.8
       hood island          y -1.7 .. +16.4  (mouth faces -Y, i.e. forward)
       head bone            head (0,-6,158)  tail (0,-8,180)
   The hood's mouth plane is at y = -1.7 and the face plate's FRONT is at y = -7.9, so the face
   stands 2.7..6.2 cm PROUD of the cowl. That is the "photo card pasted on" reading, and it is
   geometry, not shading: a hood whose rim is behind the face cannot frame it.

2. THE RECTANGLES ARE NOT SHADOWS. w283 re-rendered with show_shadows off and the same two flat
   rectangles are in the same places, so my shadow-tile explanation is REFUTED. They are also not
   holes: w282 found no boundary edge above 28 cm anywhere in the skirt. They remain UNEXPLAINED and
   are recorded as such rather than dressed in a cause. (w282's structure -- a double-walled bag whose
   layers meet at a seam -- is the only reading so far that fits "visible on both sides, no boundary
   edge", but it is untested and this script does not act on it.)

THE FIX, and why it is a shear rather than a move. A rigid -Y translation of the whole hood would put
the mouth in front of the face but would drag the hood's back from y=+16.4 to +9.1, leaving the back
of the skull uncovered. So the front is projected forward and the back is left where it is:

    dy = -7.5 cm * w,   w = clamp((8.0 - y_cm) / 8.0, 0, 1)

Full projection at y <= 0, fading to nothing by y = +8 cm. The mouth rim ends up at y = -9.2, i.e.
1.3 cm in front of the face plate's frontmost vertex, so the face sits recessed in the cowl; the hood
still reaches y = +16.4 at the back, so nothing is uncovered.

Renders the frames that answer the question: the garment alone, the body inside it, and a head
close-up with the body -- the last one is where a hood either reads or does not.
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
REPORT = r"E:/GNight/_staging/w286_cowl.json"

GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

PUSH = 0.075        # metres of forward projection at the front of the hood
FADE_Y = 0.080      # metres; projection fades to zero by this y

R = {"errors": [], "ops": {}, "shots": []}


def L(m):
    print("[w286] " + str(m))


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
bm.faces.ensure_lookup_table()
co = {v.index: (M @ v.co) for v in bm.verts}

top = max(bm.verts, key=lambda v: co[v.index].z)
stack, hood = [top], {top}
while stack:
    v = stack.pop()
    for e in v.link_edges:
        for nb in e.verts:
            if nb not in hood:
                hood.add(nb)
                stack.append(nb)

before = {"y": [round(100 * min(co[v.index].y for v in hood), 1),
                round(100 * max(co[v.index].y for v in hood), 1)]}
moved, worst = 0, 0.0
for v in hood:
    p = co[v.index]
    w = max(0.0, min(1.0, (FADE_Y - p.y) / FADE_Y))
    if w <= 1e-6:
        continue
    dy = -PUSH * w
    v.co = Minv @ Vector((p.x, p.y + dy, p.z))
    moved += 1
    worst = max(worst, -dy)

bm.normal_update()
bm.to_mesh(me)
me.update()
co2 = {i: (M @ v.co) for i, v in enumerate(me.vertices)}
after = {"y": [round(100 * min(co2[v.index].y for v in hood), 1),
               round(100 * max(co2[v.index].y for v in hood), 1)]}
R["ops"] = {"hood_verts": len(hood), "moved": moved, "max_push_cm": round(100 * worst, 1),
            "hood_y_before_cm": before["y"], "hood_y_after_cm": after["y"],
            "face_plate_y_cm": [-7.9, -2.6],
            "recess_cm": round(after["y"][0] - (-7.9), 1)}
save()
L("hood y %s -> %s cm, moved=%d, mouth is %.1f cm in front of the face plate" % (
    before["y"], after["y"], moved, R["ops"]["recess_cm"]))

bpy.ops.wm.save_as_mainfile(filepath=DST)

# ---- clay, shadows off ------------------------------------------------------------------------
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
allp = list(co2.values())
cx = sum(p.x for p in allp) / len(allp)
cy = sum(p.y for p in allp) / len(allp)
z_mid = 0.5 * (min(p.z for p in allp) + max(p.z for p in allp))


def shoot(tag, az, body_on=False, ortho=2.05, zc=None):
    if body is not None:
        body.hide_render = not body_on
    cd.ortho_scale = ortho
    a = math.radians(270.0 + az)
    zz = z_mid if zc is None else zc
    loc = Vector((cx + 4.0 * math.cos(a), cy + 4.0 * math.sin(a), zz))
    cam.location = loc
    cam.rotation_euler = (Vector((cx, cy, zz)) - loc).to_track_quat("-Z", "Y").to_euler()
    path = os.path.join(SHOTS, "w286_%s.png" % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"tag": tag, "png": path, "bytes": os.path.getsize(path)})
    save()


shoot("cloak_front", 0.0)
shoot("cloak_three_quarter", 315.0)
shoot("body_front", 0.0, True)
shoot("head_front", 0.0, True, ortho=0.85, zc=1.62)
shoot("head_three_quarter", 40.0, True, ortho=0.85, zc=1.62)
L("DONE shots=%d" % len(R["shots"]))
save()
