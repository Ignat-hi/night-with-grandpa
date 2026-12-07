"""w154: cape width per height band + a cloth-on render of the hip/arm region.

Answers one question: at what height is the cape narrower than the arm, i.e. where
does the endoskeleton punch through the cloth? Reports cloth x-extent and metal
x-extent per 10 cm z band, then renders the all-slots mesh from the front so the
relationship is visible instead of inferred.

Writes _staging/w154_bands.json and _staging/w154_{full,hip}.png
"""
import bpy
import json
import math
import os

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
OUTJ = r"E:\GNight\_staging\w154_bands.json"
OUTD = r"E:\GNight\_staging"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
ob = bpy.data.objects["GN_Grandpa"]
me = ob.data

bands = []
for z0 in range(0, 200, 10):
    z1 = z0 + 10
    row = {"z_cm": [z0, z1]}
    for slot, name in ((1, "metal"), (2, "cloth"), (0, "face")):
        xs = []
        for poly in me.polygons:
            if poly.material_index != slot:
                continue
            for vi in poly.vertices:
                co = me.vertices[vi].co
                if z0 <= co.z * 100 < z1:
                    xs.append(co.x * 100)
        if xs:
            row[name] = [round(min(xs), 1), round(max(xs), 1)]
    bands.append(row)

with open(OUTJ, "w", encoding="utf-8") as f:
    json.dump({"bands": bands}, f, indent=2)

print(f"{'z band':>10}  {'metal x':>18}  {'cloth x':>18}   verdict")
for r in bands:
    m = r.get("metal")
    c = r.get("cloth")
    verdict = ""
    if m and c:
        if m[0] < c[0] - 0.5 or m[1] > c[1] + 0.5:
            verdict = "METAL OUTSIDE CLOTH"
        else:
            verdict = "inside"
    print(f"{r['z_cm'][0]:4d}-{r['z_cm'][1]:3d}  "
          f"{(str(m) if m else '-'):>18}  {(str(c) if c else '-'):>18}   {verdict}")

# ---------------------------------------------------------------- renders
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 760
scene.render.resolution_y = 1100

world = bpy.data.worlds.new("W")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.06, 0.06, 0.07, 1)
scene.world = world

def add_sun(name, rot, energy):
    d = bpy.data.lights.new(name, type="SUN")
    d.energy = energy
    o = bpy.data.objects.new(name, d)
    o.rotation_euler = rot
    scene.collection.objects.link(o)

add_sun("key", (math.radians(72), 0, math.radians(18)), 2.6)
add_sun("fill", (math.radians(78), 0, math.radians(205)), 1.4)
add_sun("rim", (math.radians(95), 0, math.radians(115)), 2.0)

cam_data = bpy.data.cameras.new("C")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("C", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def shoot(path, ortho_scale, cz, y=-6.0):
    cam_data.ortho_scale = ortho_scale
    cam.location = (0.0, y, cz)
    cam.rotation_euler = (math.radians(90), 0, 0)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("wrote", path)

shoot(os.path.join(OUTD, "w154_full.png"), 2.10, 0.95)
shoot(os.path.join(OUTD, "w154_hip.png"), 0.95, 0.92)
print("DONE")
