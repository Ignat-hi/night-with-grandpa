"""w109_bfbx_render.py -- look at the SOURCE model with no Unreal in the path.

Every judgement so far has been of an Unreal render, and Unreal has already been shown to add
artefacts this project has spent weeks chasing (a 0.59 component scale, a Chaos cloth bound to
section 2, an inflated bounds reading). Before deciding whether the geometry needs reauthoring,
the file itself has to be LOOKED at, in a renderer that has none of those variables.

Four views around Z at a fixed distance, lit by a sun and a fill, at bind pose, straight from
Art/GN_Grandpa_v43.fbx.

Writes Saved/shots/bfbx_v43_az{000,090,180,270}.png
"""

import bpy
import math
import os
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
OUT = r"E:/GNight/Saved/shots"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print("[W109] meshes: %s" % [o.name for o in meshes])

# bounds of everything visible, in world space
pts = []
for ob in meshes:
    for corner in ob.bound_box:
        pts.append(ob.matrix_world @ Vector(corner))
xs = [p.x for p in pts]
ys = [p.y for p in pts]
zs = [p.z for p in pts]
centre = Vector(((min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0,
                 (min(zs) + max(zs)) / 2.0))
size = Vector((max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
height = max(size.z, 0.1)
print("[W109] centre=%s size=%s" % (tuple(round(v, 3) for v in centre),
                                    tuple(round(v, 3) for v in size)))

# scene
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
except Exception:
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        scene.render.engine = "BLENDER_WORKBENCH"
print("[W109] engine=%s" % scene.render.engine)

scene.render.resolution_x = 760
scene.render.resolution_y = 960
scene.render.film_transparent = False
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.055, 0.07, 1.0)
world.node_tree.nodes["Background"].inputs[1].default_value = 1.2

# lights: a key from camera side and a rim from behind
key = bpy.data.objects.new("key", bpy.data.lights.new("key", type="AREA"))
key.data.energy = 900.0
key.data.size = 4.0
bpy.context.collection.objects.link(key)

fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", type="AREA"))
fill.data.energy = 350.0
fill.data.size = 6.0
bpy.context.collection.objects.link(fill)

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 50.0
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam


def look_at(obj, target):
    d = target - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


dist = height * 1.9
for az in (0, 90, 180, 270):
    a = math.radians(az)
    cam.location = Vector((centre.x + math.cos(a) * dist,
                           centre.y + math.sin(a) * dist,
                           centre.z + height * 0.10))
    look_at(cam, centre)
    # key light beside the camera, rim opposite
    key.location = Vector((centre.x + math.cos(a + 0.7) * dist * 0.8,
                           centre.y + math.sin(a + 0.7) * dist * 0.8,
                           centre.z + height * 0.9))
    look_at(key, centre)
    fill.location = Vector((centre.x + math.cos(a + math.pi) * dist,
                            centre.y + math.sin(a + math.pi) * dist,
                            centre.z + height * 0.5))
    look_at(fill, centre)
    path = os.path.join(OUT, "bfbx_v43_az%03d.png" % az)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("[W109] wrote %s" % path)
