"""w178_render.py -- the render gate, second attempt: ID pass first, then a properly exposed rig.

The w175 frames could not be judged: the hood rendered at RGB 204-228 though its albedo is 0.030.
The w176 probe established the reason is the rig, not the materials -- 320 W of area light at
~2 m from a 2 m softbox really does push a 0.030 albedo to ~0.25 linear, and slot 2 (GN_Cloth)
genuinely owns 32 590 polygons spanning z 12.7..189.6 cm, so the hood is not wearing the face
material. Everything here is therefore a lighting change plus an ID pass that makes the slot
mapping legible without depending on exposure at all.

ID pass: each slot becomes a pure emission colour (slot 0 red, 1 green, 2 blue). A frame then says
which slot owns which surface by hue alone -- no shading, no specular, no exposure.

Lit pass: key 48 W / fill 18 W / rim 30 W (was 320 / 120 / 200), which should land the dark cloth
around sRGB 55-75 and leave the metal bright enough to read its shape.

Run:  blender -b -P w178_render.py
Out:  Saved/shots/w178/id/*.png  Saved/shots/w178/lit/*.png
"""

import bpy
import json
import os
from mathutils import Vector

FBX = r"E:/GNight/_staging/w174_patched.fbx"
FACE_TEX = r"E:/GNight/Art/WIP/antag_face_4k.png"
ROOT = r"E:/GNight/Saved/shots/w178"
ID = os.path.join(ROOT, "id")
LIT = os.path.join(ROOT, "lit")
os.makedirs(ID, exist_ok=True)
os.makedirs(LIT, exist_ok=True)
R = {"errors": []}


def log(m):
    print("[w178] " + str(m))


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
me = o.data
slots = [m.name if m else "(none)" for m in me.materials]
R["slots"] = slots
R["verts"] = len(me.vertices)
R["polys"] = len(me.polygons)
log("staged verts=%d polys=%d slots=%s" % (len(me.vertices), len(me.polygons), slots))

sc = bpy.context.scene
engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
    if cand in engines:
        sc.render.engine = cand
        break
log("engine=%s" % sc.render.engine)
sc.render.resolution_x = 1100
sc.render.resolution_y = 1100
sc.render.film_transparent = False
if sc.world is None:
    sc.world = bpy.data.worlds.new("W")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes.get("Background")

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam


def shoot(name, loc, target, folder, lens=60, res=(1100, 1100), ortho=None):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(folder, name + ".png")
    bpy.ops.render.render(write_still=True)
    log("shot %s" % os.path.join(os.path.basename(folder), name))


HEAD = (0.0, -0.06, 1.63)
SH = (0.0, 0.02, 1.46)
FEET = (0.0, -0.13, 0.06)

VIEWS = [
    ("head_front", (0.0, -1.55, 1.66), HEAD, 85, None),
    ("head_side", (1.55, -0.10, 1.66), HEAD, 85, None),
    ("head_34", (1.05, -1.15, 1.80), HEAD, 85, None),
    ("head_back34", (0.95, 1.15, 1.78), (0.0, 0.10, 1.60), 85, None),
    ("shoulders_front", (0.0, -1.60, 1.50), SH, 70, None),
    ("shoulders_side", (1.60, 0.06, 1.50), SH, 70, None),
    ("shoulders_back", (0.0, 1.60, 1.50), SH, 70, None),
    ("shoulders_high", (0.70, -0.95, 2.05), SH, 70, None),
    ("feet_front", (0.0, -1.30, 0.30), FEET, 90, None),
    ("feet_side", (1.30, -0.16, 0.22), FEET, 90, None),
    ("feet_34", (0.75, -0.95, 0.42), FEET, 90, None),
    ("feet_low", (0.55, -0.75, 0.09), (0.0, -0.10, 0.05), 90, None),
    ("body_front", (0.0, -3.10, 1.20), (0.0, 0.0, 0.98), 60, None),
    ("body_side", (3.10, -0.05, 1.20), (0.0, 0.0, 0.98), 60, None),
    ("body_back", (0.0, 3.10, 1.20), (0.0, 0.0, 0.98), 60, None),
]

# ------------------------------------------------------------------ ID pass
orig = list(me.materials)
id_cols = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]
id_mats = []
for i, (nm, col) in enumerate(zip(slots, id_cols)):
    m = bpy.data.materials.new("ID_%d_%s" % (i, nm))
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (col[0], col[1], col[2], 1.0)
    em.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    id_mats.append(m)
if bg:
    bg.inputs[1].default_value = 0.0
# NEVER me.materials.clear() here: emptying the collection resets every polygon's material_index to
# 0, so the whole model wears slot 0 and every surface renders as GN_Face. Measured on w175: the
# hood, the metal and the face all came back within 15 RGB of each other (204/210/219), reading as
# a "material assignment" bug when it was a slot-index bug. Replace in place, index for index.
if len(id_mats) != len(me.materials):
    raise RuntimeError("slot count changed: %d vs %d" % (len(id_mats), len(me.materials)))
for i, m in enumerate(id_mats):
    me.materials[i] = m
R["id_poly_counts"] = {slots[i]: sum(1 for p in me.polygons if p.material_index == i)
                       for i in range(len(slots))}
log("ID poly counts %s" % R["id_poly_counts"])
for name, loc, tgt, lens, _o in VIEWS:
    if name in ("head_front", "body_side", "feet_front", "shoulders_back"):
        shoot(name, loc, tgt, ID, lens=lens)

# ------------------------------------------------------------------ lit pass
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


lit = []
for nm in slots:
    if nm.startswith("GN_Face"):
        lit.append(mat_face())
    elif nm.startswith("GN_Metal"):
        lit.append(mat_simple("GN_Metal_R", (0.42, 0.42, 0.46), 0.34, 0.85))
    else:
        lit.append(mat_simple("GN_Cloth_R", (0.030, 0.030, 0.036), 0.92, 0.0))
for i, m in enumerate(lit):
    me.materials[i] = m
R["material_order"] = [m.name for m in lit]
R["lit_poly_counts"] = {slots[i]: sum(1 for p in me.polygons if p.material_index == i)
                        for i in range(len(slots))}
log("lit poly counts %s" % R["lit_poly_counts"])
for m in lit:
    b = m.node_tree.nodes.get("Principled BSDF")
    log("mat %-14s base=%s metal=%.2f rough=%.2f" % (
        m.name, tuple(round(v, 3) for v in b.inputs["Base Color"].default_value),
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value))

bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, 0))
floor = bpy.context.active_object
floor.data.materials.append(mat_simple("floor", (0.19, 0.19, 0.20), 0.72, 0.0))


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

for name, loc, tgt, lens, _o in VIEWS:
    shoot(name, loc, tgt, LIT, lens=lens)

with open(os.path.join(ROOT, "report.json"), "w") as f:
    json.dump(R, f, indent=1)
log("done")
