"""w183_id34.py -- what are the wedges that appeared on the face after the bend?

The bend receded the plate's sides by 2.33 cm and the 3/4 frame grew dark faceted wedges across the
nose and the mouth corners that were absent in w182's previous frame. Those are either the metal
skull coming through the face or the cloth behind it. One ID frame at the same camera answers it by
hue: slot 0 red (face), 1 green (metal), 2 blue (cloth), background black.
"""

import bpy
import os
from mathutils import Vector

FBX = r"E:/GNight/_staging/w174_patched.fbx"
OUT = r"E:/GNight/Saved/shots/w183"


def log(m):
    print("[w183] " + str(m))


os.makedirs(OUT, exist_ok=True)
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
    bg.inputs[1].default_value = 0.0

cols = [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]
for i, nm in enumerate(slots):
    m = bpy.data.materials.new("ID_%d" % i)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*cols[i % 3], 1.0)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    me.materials[i] = m
log("poly counts %s" % {slots[i]: sum(1 for p in me.polygons if p.material_index == i)
                        for i in range(len(slots))})

cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 85
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.collection.objects.link(cam)
sc.camera = cam
cam.location = Vector((1.05, -1.15, 1.80))
cam.rotation_euler = (Vector((0.0, -0.06, 1.63)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = os.path.join(OUT, "id_34.png")
bpy.ops.render.render(write_still=True)
log("shot id_34")
