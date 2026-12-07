"""w293_hole.py -- is the rectangle a HOLE or a SURFACE? One test, no inference.

The w292 thigh crop shows two sharp-cornered rectangles low on the skirt. A grey-on-grey clay
render cannot separate "you are seeing the backdrop through a hole" from "you are seeing a face
whose normal points away from the light", and this project has already burned a lane on exactly that
ambiguity (the w283 "shadow tiles" reading, refuted by show_shadows=False).

So: render the garment alone against a saturated RED background. Red inside the rectangle means the
ray passes through the garment -- a hole. Grey means the garment is there and the rectangle is
geometry. Nothing else in the frame can produce red except the background.

Four frames, same camera as w288/w292 so they line up with the ones already on disk.

Read-only on v4. Writes _staging/w293_*.png + _staging/w293_hole.json.

Run: blender -b -P w293_hole.py
"""

import json
import math
import os

import bpy
from mathutils import Vector

V4 = r"E:/GNight/Art/WIP/GN_Cloak_Candidate_v4.blend"
SHOTS = r"E:/GNight/_staging"
REPORT = r"E:/GNight/_staging/w293_hole.json"
GARMENT = "GN_Cloth_Source"
BODY = "GN_Grandpa"

R = {"errors": [], "shots": []}


def L(m):
    print("[w293] " + str(m))


try:
    bpy.ops.wm.open_mainfile(filepath=V4)
    obj = bpy.data.objects[GARMENT]
    body = bpy.data.objects.get(BODY)
    me = obj.data
    M = obj.matrix_world
    world = [M @ v.co for v in me.vertices]
    cx = sum(p.x for p in world) / len(world)
    cy = sum(p.y for p in world) / len(world)
    z_mid = 0.5 * (min(p.z for p in world) + max(p.z for p in world))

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
    sh.background_color = (1.0, 0.0, 0.0)     # <-- the instrument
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
        path = os.path.join(SHOTS, "w293_%s.png" % tag)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        R["shots"].append({"tag": tag, "png": path})
        L("shot %s" % path)

    shoot("red_body_front", 0.0, True)
    shoot("red_cloak_front", 0.0, False)
    shoot("red_thigh_front", 0.0, True, ortho=0.55, zc=0.72)
    shoot("red_cloak_thigh", 0.0, False, ortho=0.55, zc=0.72)

    # boundary-edge census, to test the "hole" reading against the topology directly: w282 measured
    # 863 boundary edges "all at the hem". A hole at thigh height must add a loop near z 0.6.
    counts = {}
    for p in me.polygons:
        vs = list(p.vertices)
        for i in range(len(vs)):
            k = tuple(sorted((vs[i], vs[(i + 1) % len(vs)])))
            counts[k] = counts.get(k, 0) + 1
    bnd = [k for k, c in counts.items() if c == 1]
    zs = sorted(round(me.vertices[v].co.z * 100, 1) for k in bnd for v in k)
    hist = {}
    for z in zs:
        b = int(z // 5) * 5
        hist[str(b)] = hist.get(str(b), 0) + 1
    R["boundary_edges"] = len(bnd)
    R["boundary_z_histogram_5cm"] = dict(sorted(hist.items(), key=lambda kv: int(kv[0])))
    L("boundary edges=%d z-hist=%s" % (len(bnd), R["boundary_z_histogram_5cm"]))
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-1200:])
    L("ERROR " + R["errors"][-1])

with open(REPORT, "w") as fh:
    json.dump(R, fh, indent=1, default=str)
L("DONE shots=%d errors=%d" % (len(R["shots"]), len(R["errors"])))
