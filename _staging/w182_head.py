"""w182_head.py -- re-render the head after the rim went dark, nothing else changed.

Identical rig to w178's lit pass (key 48 W / fill 18 W / rim 30 W, same cameras, same materials),
reduced to the views the face fix has to answer for. Kept separate so the frame is comparable to
Saved/shots/w178/lit/head_front.png with one variable moved: the rim's UV.
"""

import bpy
import json
import os
from mathutils import Vector

FBX = r"E:/GNight/_staging/w174_patched.fbx"
FACE_TEX = r"E:/GNight/Art/WIP/antag_face_4k.png"
OUT = r"E:/GNight/Saved/shots/w182"
os.makedirs(OUT, exist_ok=True)


def log(m):
    print("[w182] " + str(m))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
me = o.data
slots = [m.name if m else "(none)" for m in me.materials]

sc = bpy.context.scene
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
    if cand in engines:
        sc.render.engine = cand
        break
sc.render.resolution_x = 1100
sc.render.resolution_y = 1100
sc.render.film_transparent = False
if sc.world is None:
    sc.world = bpy.data.worlds.new("W")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.055, 0.06, 0.07, 1.0)
    bg.inputs[1].default_value = 1.0


def mat_simple(name, rgb, rough, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.use_backface_culling = False
    return m


def mat_face():
    m = bpy.data.materials.new("GN_Face_R")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(FACE_TEX)
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.58
    m.use_backface_culling = False
    return m


built = []
for nm in slots:
    if nm.startswith("GN_Face"):
        built.append(mat_face())
    elif nm.startswith("GN_Metal"):
        built.append(mat_simple("GN_Metal_R", (0.42, 0.42, 0.46), 0.34, 0.85))
    else:
        built.append(mat_simple("GN_Cloth_R", (0.030, 0.030, 0.036), 0.92, 0.0))
for i, m in enumerate(built):
    me.materials[i] = m
log("slots=%s poly_counts=%s" % (slots, {slots[i]: sum(1 for p in me.polygons if p.material_index == i)
                                         for i in range(len(slots))}))

bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(mat_simple("floor", (0.19, 0.19, 0.20), 0.72, 0.0))


def light(name, loc, energy, size, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, type="AREA")
    d.energy = energy
    d.size = size
    d.color = color
    ob = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector((0.0, 0.0, 1.30)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


light("key", (-1.10, -1.35, 2.30), 48, 2.0, (1.0, 0.96, 0.90))
light("fill", (1.40, -0.90, 1.60), 18, 2.5, (0.80, 0.86, 1.0))
light("rim", (0.35, 1.60, 2.10), 30, 1.6, (0.85, 0.90, 1.0))

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam

HEAD = (0.0, -0.06, 1.63)
VIEWS = [("head_front", (0.0, -1.55, 1.66), HEAD, 85),
         ("head_side", (1.55, -0.10, 1.66), HEAD, 85),
         ("head_34", (1.05, -1.15, 1.80), HEAD, 85),
         ("head_low34", (0.85, -0.95, 1.36), (0.0, -0.02, 1.66), 85),
         ("shoulders_front", (0.0, -1.60, 1.50), (0.0, 0.02, 1.46), 70),
         ("shoulders_side", (1.60, 0.06, 1.50), (0.0, 0.02, 1.46), 70)]
for name, loc, tgt, lens in VIEWS:
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    cam.data.type = "PERSP"
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    log("shot " + name)
log("done")
