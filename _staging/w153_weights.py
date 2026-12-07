"""w153: shoe/bone weights + clean offline renders of the skeleton and feet.

1. Rebuilds the metal island map and, for the shoe boxes (8 verts, z < 8 cm) and the
   ankle balls (5.2 cm cubes at z 7.4..12.6), reports the dominant vertex groups so we
   know which bones carry them.
2. Renders (a) metal-only front ortho, (b) metal-only feet close-up, (c) all-slots front
   ortho, with flat three-point lighting. No Unreal, no night lighting, no tone mapping.

Writes _staging/w153_weights.json and _staging/w153_{metal,feet,full}.png
"""
import bpy
import bmesh
import json
import math
import os

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUTJ = r"E:\GNight\_staging\w153_weights.json"
OUTD = r"E:\GNight\_staging"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)

ob = bpy.data.objects["GN_Grandpa"]
me = ob.data
gnames = [g.name for g in ob.vertex_groups]

bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()

metal_faces = [f for f in bm.faces if f.material_index == 1]
parent = {}
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
def union(a, b):
    ra, rb = find(a), find(b)
    if ra != rb:
        parent[rb] = ra
for f in metal_faces:
    parent[f.index] = f.index
v2f = {}
for f in metal_faces:
    for v in f.verts:
        v2f.setdefault(v.index, []).append(f.index)
for v, fs in v2f.items():
    for o in fs[1:]:
        union(fs[0], o)
islands = {}
for f in metal_faces:
    islands.setdefault(find(f.index), []).append(f)

groups = []
for root, fs in islands.items():
    vids = set()
    for f in fs:
        for v in f.verts:
            vids.add(v.index)
    zs = [bm.verts[i].co.z * 100 for i in vids]
    xs = [bm.verts[i].co.x * 100 for i in vids]
    if len(vids) == 8 and max(zs) < 8.0:
        label = "shoe"
    elif len(vids) == 178 and 7.0 < min(zs) < 8.0 and max(zs) < 13.0:
        label = "ankle_ball"
    else:
        continue
    tally = {}
    for vi in vids:
        for g in me.vertices[vi].groups:
            nm = gnames[g.group]
            tally[nm] = round(tally.get(nm, 0.0) + g.weight, 4)
    top = sorted(tally.items(), key=lambda kv: -kv[1])[:4]
    groups.append({
        "label": label,
        "verts": len(vids),
        "x_cm": [round(min(xs), 2), round(max(xs), 2)],
        "z_cm": [round(min(zs), 2), round(max(zs), 2)],
        "weights": top,
    })
bm.free()

with open(OUTJ, "w", encoding="utf-8") as f:
    json.dump({"parts": groups}, f, indent=2)
print("=== shoe / ankle bone weights ===")
for g in groups:
    print(f"{g['label']:10s} x{g['x_cm']} z{g['z_cm']} -> {g['weights']}")

# ---------------------------------------------------------------- renders
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 700
scene.render.resolution_y = 1100
scene.render.film_transparent = False

world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.05, 0.06, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
scene.world = world

def add_sun(name, rot, energy):
    d = bpy.data.lights.new(name, type="SUN")
    d.energy = energy
    o = bpy.data.objects.new(name, d)
    o.rotation_euler = rot
    scene.collection.objects.link(o)

add_sun("key", (math.radians(70), 0, math.radians(20)), 3.0)
add_sun("fill", (math.radians(75), 0, math.radians(200)), 1.2)
add_sun("rim", (math.radians(100), 0, math.radians(120)), 1.5)

cam_data = bpy.data.cameras.new("C")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("C", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def shoot(path, ortho_scale, cx, cz, y=-6.0):
    cam_data.ortho_scale = ortho_scale
    cam.location = (cx, y, cz)
    cam.rotation_euler = (math.radians(90), 0, 0)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("wrote", path)

# cloth hidden for the skeleton passes
cloth_polys = [p.index for p in me.polygons if p.material_index == 2]
face_polys = [p.index for p in me.polygons if p.material_index == 0]

# (a) metal only, full body: hide cloth + face by removing those faces temporarily
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="DESELECT")
bpy.ops.object.mode_set(mode="OBJECT")
for p in me.polygons:
    p.select = p.material_index in (0, 2)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.delete(type="FACE")
bpy.ops.object.mode_set(mode="OBJECT")
print("metal-only polys:", len(me.polygons))
shoot(os.path.join(OUTD, "w153_metal.png"), 2.10, 0.0, 0.95)
shoot(os.path.join(OUTD, "w153_feet.png"), 0.55, 0.0, 0.13, y=-6.0)

print("DONE")
