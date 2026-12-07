"""w139_verify_patch.py -- did the patch close the BACK window without damaging the back?

w138 proved the window is background, not surface: with a pink backdrop the patch of interest turns
PINK (Saved/shots/w138_pink_flat.png), and the same frame with studio shading shows the reason it
reads as a rectangle -- the cape is OPEN AT THE FRONT (we see its inner back surface behind the rib
cage), and the window is in that BACK surface, so a front view looks straight through the garment.

So the thing to verify is not "is the front closed" but "is the back closed, and is the rest of the
back still there". w137 cut 175 faces and refilled, which is more than a window needs, and its
three-quarter render looked unchanged simply because the back was not in view.

This renders ORIGINAL and PATCHED from the SAME two cameras -- front and back -- against pink, framed
on the window, and prints the arithmetic. Both files are stock (w137 staged its result; Art/ is
untouched), so this is a comparison, not a repair.

Run headless:  blender -b -P w139_verify_patch.py
Writes Saved/shots/w139_{orig,patch}_{front,back}.png and _staging/w139_verify.json.
"""

import bpy
import json
from mathutils import Vector

ORIG = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
PATCHED = r"E:/GNight/_staging/w137_patched.fbx"
OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w139_verify.json"

R = {"errors": [], "shots": [], "counts": {}}


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    ob = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
             key=lambda o: len(o.data.vertices))
    return ob


def shoot(ob, tag, side):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "SINGLE"
    sc.display.shading.single_color = (0.30, 0.30, 0.34)
    sc.display.shading.show_backface_culling = False
    sc.display.shading.show_shadows = False
    sc.display.shading.show_cavity = True
    try:
        sc.display.shading.background_type = "VIEWPORT"
        sc.display.shading.background_color = (1.0, 0.0, 1.0)
    except Exception:
        pass
    sc.render.resolution_x = 700
    sc.render.resolution_y = 900
    cam_data = bpy.data.cameras.new("c_%s_%s" % (tag, side))
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 1.2         # tight on the window's height band
    cam = bpy.data.objects.new("c_%s_%s" % (tag, side), cam_data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    target = Vector((0.0, 0.0, 0.70))
    y = -4.0 if side == "front" else 4.0
    cam.location = target + Vector((0.0, y, 0.0))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = "%s/w139_%s_%s.png" % (OUT, tag, side)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    R["shots"].append(p)


def count_open(ob, side):
    """How many rays through the window band hit nothing, from the given side."""
    deps = bpy.context.evaluated_depsgraph_get()
    n = 0
    tot = 0
    x = -0.12
    while x <= 0.05:
        z = 0.52
        while z <= 0.73:
            tot += 1
            d = Vector((0.0, 1.0, 0.0)) if side == "front" else Vector((0.0, -1.0, 0.0))
            o = Vector((x, -3.0, z)) if side == "front" else Vector((x, 3.0, z))
            if not ob.ray_cast(o, d, depsgraph=deps)[0]:
                n += 1
            z += 0.004
        x += 0.004
    return n, tot


ob = load(ORIG)
R["counts"]["orig"] = {"verts": len(ob.data.vertices), "polys": len(ob.data.polygons),
                       "open_front": count_open(ob, "front"),
                       "open_back": count_open(ob, "back")}
shoot(ob, "orig", "front")
shoot(ob, "orig", "back")

ob2 = load(PATCHED)
R["counts"]["patch"] = {"verts": len(ob2.data.vertices), "polys": len(ob2.data.polygons),
                        "open_front": count_open(ob2, "front"),
                        "open_back": count_open(ob2, "back")}
shoot(ob2, "patch", "front")
shoot(ob2, "patch", "back")

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps(R["counts"], indent=1))
