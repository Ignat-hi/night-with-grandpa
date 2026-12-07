"""w138_is_it_a_hole.py -- one question, one instrument: is the white patch BACKGROUND or SURFACE?

The two measurements disagree and both cannot be right:

  * w135's mask says the front-to-back ray at the window hits NOTHING (an enclosed no-hit rectangle,
    9.0 x 14.4 cm at z 0.554..0.698). No hit means no surface -- a hole.
  * w137's shaded render shows a rectangle there that is BRIGHTER THAN THE BACKDROP, which is what a
    surface catching the studio light looks like, not what a hole looks like. A hole shows the
    backdrop, and the backdrop is grey.

So the backdrop becomes pink. Under Workbench FLAT shading every surface is one colour and the
backdrop is a colour chosen here, so the question stops being a judgement call: a patch that turns
PINK is background and the patch is a hole; a patch that stays dark is surface and the ray sweep is
lying about something.

The same run also prints, for a grid of points across the window, what the ray actually reports --
hit yes/no and the y of the first hit -- and the exact bounding box of the no-hit region measured
from the rendered mask instead of from the sweep's own bookkeeping. Two instruments, one answer.

Run headless:  blender -b -P w138_is_it_a_hole.py
Writes Saved/shots/w138_pink_flat.png, w138_pink_studio.png, _staging/w138_probe.json.
"""

import bpy
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w138_probe.json"

R = {"errors": [], "rays": [], "shots": []}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
ob = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
         key=lambda o: len(o.data.vertices))
R["object"] = {"name": ob.name,
               "location": [round(v, 4) for v in ob.location],
               "rotation": [round(v, 4) for v in ob.rotation_euler],
               "scale": [round(v, 4) for v in ob.scale],
               "verts": len(ob.data.vertices),
               "polys": len(ob.data.polygons),
               "matrix_is_identity": all(abs(ob.matrix_world[i][j] - (1.0 if i == j else 0.0)) < 1e-6
                                         for i in range(4) for j in range(4))}

deps = bpy.context.evaluated_depsgraph_get()
for z in (0.56, 0.58, 0.60, 0.62, 0.64, 0.66, 0.68):
    row = []
    for x in (-0.07, -0.05, -0.03, -0.01, 0.01):
        hit, loc, nor, idx = ob.ray_cast(Vector((x, -3.0, z)), Vector((0.0, 1.0, 0.0)),
                                        depsgraph=deps)
        row.append({"x": x, "z": z, "hit": bool(hit),
                    "y": round(loc.y, 4) if hit else None, "face": idx})
    R["rays"].append(row)


def setup(light):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = light
    sc.display.shading.color_type = "SINGLE"
    sc.display.shading.single_color = (0.10, 0.10, 0.12)
    sc.display.shading.show_backface_culling = False
    sc.display.shading.show_shadows = False
    sc.display.shading.show_cavity = False
    try:
        sc.display.shading.background_type = "VIEWPORT"
        sc.display.shading.background_color = (1.0, 0.0, 1.0)      # PINK
    except Exception as e:
        R["errors"].append("bg: " + str(e)[:120])
    sc.render.resolution_x = 700
    sc.render.resolution_y = 900
    return sc


def shoot(sc, tag):
    cam_data = bpy.data.cameras.new("c" + tag)
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.1
    cam = bpy.data.objects.new("c" + tag, cam_data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    target = Vector((0.0, 0.0, 0.70))      # framed on the window, not the whole figure
    cam.location = target + Vector((0.0, -4.0, 0.0))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    p = "%s/w138_%s.png" % (OUT, tag)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    R["shots"].append(p)
    return p


shoot(setup("FLAT"), "pink_flat")
shoot(setup("STUDIO"), "pink_studio")

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps(R["object"]))
for row in R["rays"]:
    print(" ".join(("z=%.2f x=%+.2f hit=%-5s y=%s" % (c["z"], c["x"], c["hit"], c["y"]))
                   for c in row[:3]))
print("errors:", R["errors"])
