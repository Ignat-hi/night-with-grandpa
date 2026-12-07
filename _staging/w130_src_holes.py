"""w130_src_holes.py -- is the bright window at pelvis height in the SOURCE geometry?

THE CONFLICT THIS RESOLVES. w129 counted every boundary loop in Art/GN_Grandpa_v43.fbx: 11 of them,
and the 10 cloth ones all sit at z ~= 0.20-0.23 m with a 13-15 cm z extent -- the torn hem. There is
NO closed loop anywhere near pelvis height (z ~= 0.9 m), so the source has no hole there by that
measure. Yet w119_front_cloak (a re-shot frame, after the w127 ref-pose repair) shows a bright window
at exactly that height through which the distant ground is visible, and w121 showed the same window
before the repair.

A boundary loop is the right test for a hole in a surface, but it is not the only way to see through
one: a face can be MISSING without leaving a boundary if the vertices were never shared, and the
silhouette test is blind to nothing. So this renders the source with the background WHITE and the
cloth DARK -- every gap through the garment, whatever its cause, becomes a white patch that can be
counted rather than argued about.

Two frames: the cloth alone, and the whole figure, both from the FACE side. In this FBX the face card
is at y = -0.079 .. -0.026, so the figure's front is -Y (the UE convention's +X is a different axis
frame -- that mapping cost a whole wave, w119).

Run headless:  blender -b -P w130_src_holes.py
Writes Saved/shots/w130_src_cloth_front.png and w130_src_all_front.png plus _staging/w130_src.json.
"""

import bpy
import bmesh
import json
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w130_src.json"

R = {"fbx": FBX, "errors": [], "shots": [], "deleted": {}}

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)

meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    R["errors"].append("no mesh")
    raise SystemExit
ob = max(meshes, key=lambda o: len(o.data.vertices))
me = ob.data
mats = [m.name if m else "None" for m in me.materials]
R["materials"] = mats

# a dark cloth-ish material so any white pixel is a gap, never a highlight
dark = bpy.data.materials.new("W130Dark")
dark.use_nodes = True
bsdf = dark.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.03, 0.03, 0.035, 1.0)
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = 0.9
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0

sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "FLAT"
sc.display.shading.color_type = "SINGLE"
sc.display.shading.single_color = (0.02, 0.02, 0.025)
sc.display.shading.show_backface_culling = False
sc.render.resolution_x = 900
sc.render.resolution_y = 1200
sc.render.film_transparent = False
sc.world = bpy.data.worlds.new("W") if sc.world is None else sc.world
sc.world.use_nodes = True
try:
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
except Exception as e:
    R["errors"].append("world: " + str(e)[:120])
# Workbench uses its own background; set it too so both agree
try:
    sc.display.shading.background_type = "VIEWPORT"
    sc.display.shading.background_color = (1, 1, 1)
except Exception as e:
    R["errors"].append("wb bg: " + str(e)[:120])

cam_data = bpy.data.cameras.new("cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 2.1
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
target = Vector((0.0, 0.0, 0.96))
cam.location = target + Vector((0.0, -4.0, 0.0))
d = target - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def shoot(name):
    p = OUT + "/" + name + ".png"
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    R["shots"].append({"name": name, "png": p})


# ---- frame 1: the whole figure -------------------------------------------------------------
shoot("w130_src_all_front")

# ---- frame 2: cloth only, by deleting every face that is not GN_Cloth -----------------------
cloth_slots = [i for i, n in enumerate(mats) if n == "GN_Cloth"]
if not cloth_slots:
    R["errors"].append("no GN_Cloth slot")
else:
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    kill = [f for f in bm.faces if f.material_index not in cloth_slots]
    R["deleted"]["faces"] = len(kill)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.update()
    R["deleted"]["remaining_faces"] = len(me.polygons)
    # keep only the cloth slot so the indices still line up
    shoot("w130_src_cloth_front")

with open(REPORT, "w") as fh:
    fh.write(json.dumps(R, indent=1))
print(json.dumps(R, indent=1))
