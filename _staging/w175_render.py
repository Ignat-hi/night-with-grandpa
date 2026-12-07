"""w175_render.py -- the render gate for w174's staged file, plus the boundary-edge audit.

Two jobs, because they are the same job: whether the three repairs actually read as repairs is a
question only a rendered frame answers, and the +16 boundary edges the repair reported (934 -> 950)
has to be attributed to real geometry rather than assumed harmless.

Materials are rebuilt here rather than imported: the FBX carries no images at all (0 in file), so
the face is bound to Art/WIP/antag_face_4k.png by hand, which is what the UE material samples.

Run:  "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b -P w175_render.py
Out:  Saved/shots/w175/*.png  +  _staging/w175_render.json
"""

import bpy
import bmesh
import json
import math
import os
from mathutils import Vector

FBX = r"E:/GNight/_staging/w174_patched.fbx"
SRC = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
FACE_TEX = r"E:/GNight/Art/WIP/antag_face_4k.png"
OUT = r"E:/GNight/Saved/shots/w175"
REPORT = r"E:/GNight/_staging/w175_render.json"
os.makedirs(OUT, exist_ok=True)
R = {"errors": []}


def log(m):
    print("[w175] " + str(m))


def mat_simple(name, rgb, rough, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    m.use_backface_culling = False
    return m


def mat_face():
    m = bpy.data.materials.new("GN_Face_R")
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(FACE_TEX)
    tex.interpolation = "Linear"
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.58
    bsdf.inputs["Metallic"].default_value = 0.0
    m.use_backface_culling = False
    return m


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    o = [x for x in bpy.context.scene.objects if x.type == "MESH"][0]
    return o


# ---------------------------------------------------------------- boundary audit on the staged file
o = load(FBX)
me = o.data
log("staged: verts=%d polys=%d materials=%s" % (
    len(me.vertices), len(me.polygons), [m.name for m in me.materials if m]))

bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
bnd = [e for e in bm.edges if len(e.link_faces) == 1]
bands = {}
for e in bnd:
    c = (e.verts[0].co + e.verts[1].co) / 2
    key = "%d-%d cm z" % (int(c.z * 100) // 10 * 10, int(c.z * 100) // 10 * 10 + 10)
    b = bands.setdefault(key, {"n": 0, "y": [9, -9], "x": [9, -9]})
    b["n"] += 1
    b["y"][0] = min(b["y"][0], round(c.y * 100, 1))
    b["y"][1] = max(b["y"][1], round(c.y * 100, 1))
    b["x"][0] = min(b["x"][0], round(c.x * 100, 1))
    b["x"][1] = max(b["x"][1], round(c.x * 100, 1))
R["staged"] = {"verts": len(me.vertices), "polys": len(me.polygons),
               "boundary_edges": len(bnd), "bands": bands}
log("boundary edges=%d" % len(bnd))
for k in sorted(bands):
    b = bands[k]
    log("   %-12s n=%4d y=%.1f..%.1f x=%.1f..%.1f" % (k, b["n"], b["y"][0], b["y"][1],
                                                       b["x"][0], b["x"][1]))
bm.free()

# ---------------------------------------------------------------- materials
mi = {m.name: i for i, m in enumerate(me.materials) if m}
mat_face_obj = mat_face()
mat_metal_obj = mat_simple("GN_Metal_R", (0.40, 0.40, 0.43), 0.34, 0.85)
mat_cloth_obj = mat_simple("GN_Cloth_R", (0.030, 0.030, 0.036), 0.92, 0.0)
order = []
for i in range(len(me.materials)):
    nm = me.materials[i].name if me.materials[i] else ""
    if nm.startswith("GN_Face"):
        order.append(mat_face_obj)
    elif nm.startswith("GN_Metal"):
        order.append(mat_metal_obj)
    else:
        order.append(mat_cloth_obj)
me.materials.clear()
for m in order:
    me.materials.append(m)
R["material_order"] = [m.name for m in order]
log("materials rebuilt: %s" % R["material_order"])

# ---------------------------------------------------------------- stage
sc = bpy.context.scene
engines = [e.identifier for e in
           bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
    if cand in engines:
        sc.render.engine = cand
        break
log("engine=%s (available %s)" % (sc.render.engine, engines))
if sc.render.engine == "CYCLES":
    sc.cycles.samples = 24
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

# floor, so the soles can be judged against a real plane
bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, 0))
floor = bpy.context.active_object
floor.data.materials.append(mat_simple("floor", (0.20, 0.20, 0.21), 0.75, 0.0))


def light(name, loc, energy, size, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, type="AREA")
    d.energy = energy
    d.size = size
    d.color = color
    ob = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    tgt = Vector((0.0, 0.0, 1.30))
    ob.rotation_euler = (tgt - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


light("key", (-1.10, -1.35, 2.30), 320, 2.0, (1.0, 0.95, 0.88))
light("fill", (1.40, -0.90, 1.60), 120, 2.5, (0.80, 0.86, 1.0))
light("rim", (0.35, 1.60, 2.10), 200, 1.6, (0.85, 0.90, 1.0))

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam


def shoot(name, loc, target, ortho=None, lens=60, res=(1100, 1100)):
    cam.location = Vector(loc)
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = "PERSP"
        cam.data.lens = lens
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    log("shot " + name)


HEAD = (0.0, -0.06, 1.63)
SH = (0.0, 0.02, 1.46)
FEET = (0.0, -0.13, 0.06)

shoot("head_front", (0.0, -1.55, 1.66), HEAD, lens=85)
shoot("head_side", (1.55, -0.10, 1.66), HEAD, lens=85)
shoot("head_34", (1.05, -1.15, 1.80), HEAD, lens=85)
shoot("head_back34", (0.95, 1.15, 1.78), (0.0, 0.10, 1.60), lens=85)
shoot("shoulders_front", (0.0, -1.60, 1.50), SH, lens=70)
shoot("shoulders_side", (1.60, 0.06, 1.50), SH, lens=70)
shoot("shoulders_back", (0.0, 1.60, 1.50), SH, lens=70)
shoot("shoulders_high", (0.70, -0.95, 2.05), SH, lens=70)
shoot("feet_front", (0.0, -1.30, 0.30), FEET, lens=90)
shoot("feet_side", (1.30, -0.16, 0.22), FEET, lens=90)
shoot("feet_34", (0.75, -0.95, 0.42), FEET, lens=90)
shoot("body_front", (0.0, -3.10, 1.20), (0.0, 0.0, 0.98), lens=60)
shoot("body_side", (3.10, -0.05, 1.20), (0.0, 0.0, 0.98), lens=60)
shoot("body_back", (0.0, 3.10, 1.20), (0.0, 0.0, 0.98), lens=60)

with open(REPORT, "w") as f:
    json.dump(R, f, indent=1)
log("wrote " + REPORT)
