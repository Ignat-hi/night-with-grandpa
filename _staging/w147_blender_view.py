"""w147_blender_view.py -- the same mesh, the same angle, a plain material, no Unreal.

w146 proved the az-270 band is closed and front-facing, and w145_ab proved the black rectangles
survive with the cloth sim off. So they are drawn by something in the RENDER path, not by a hole
and not by the simulation. That leaves the material, the normals and shadowing, and all three can
be iterated in Blender in seconds.

Three renders of the cloth submesh alone, from az 270 (the angle the rectangles appear at):
  * w147_diffuse_270.png  -- plain white diffuse, light at the camera. A geometric feature shows;
                             a material/shadow-only artefact does not.
  * w147_normal_270.png   -- emission = world normal as RGB. A flipped or folded patch is obvious.
  * w147_uv_270.png       -- emission = UV as RGB. A UV/texture feature is obvious.

Run headless:  blender -b -P w147_blender_view.py
"""

import bpy
import bmesh
import math
from mathutils import Vector

FBX = r"E:/GNight/Art/GN_Grandpa_v43.fbx"
CLOTH_SLOT = 2
AZ = 270.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
src = max([o for o in bpy.context.scene.objects if o.type == "MESH"],
          key=lambda o: len(o.data.vertices))

me = bpy.data.meshes.new("cloth_only")
ob = bpy.data.objects.new("cloth_only", me)
bpy.context.scene.collection.objects.link(ob)
ob.matrix_world = src.matrix_world.copy()

bm_src = bmesh.new()
bm_src.from_mesh(src.data)
bm_cloth = bmesh.new()
vmap = {}
uv_layer_src = bm_src.loops.layers.uv.active
uv_layer_dst = bm_cloth.loops.layers.uv.new("UVMap")
for f in bm_src.faces:
    if f.material_index != CLOTH_SLOT:
        continue
    nv = []
    for v in f.verts:
        if v.index not in vmap:
            vmap[v.index] = bm_cloth.verts.new(v.co)
        nv.append(vmap[v.index])
    try:
        nf = bm_cloth.faces.new(nv)
    except ValueError:
        continue
    if uv_layer_src:
        for loop_src, loop_dst in zip(f.loops, nf.loops):
            loop_dst[uv_layer_dst].uv = loop_src[uv_layer_src].uv
bm_cloth.to_mesh(me)
bm_src.free()
bm_cloth.free()
me.update()
ob.data.materials.clear()

# the import leaves every source object in the scene; hide them or the "cloth only" render
# includes the body and the face card (measured: it did, on the first run of this script)
for o in list(bpy.context.scene.objects):
    if o is not ob:
        bpy.data.objects.remove(o, do_unlink=True)

# ---- materials -------------------------------------------------------------------------------
def make_emit(name, kind):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    if kind == "normal":
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sep.inputs[0])
        # normal is -1..1, map to 0..1
        comb = nt.nodes.new("ShaderNodeCombineXYZ")
        for i in range(3):
            madd = nt.nodes.new("ShaderNodeMath")
            madd.operation = "MULTIPLY_ADD"
            madd.inputs[1].default_value = 0.5
            madd.inputs[2].default_value = 0.5
            nt.links.new(sep.outputs[i], madd.inputs[0])
            nt.links.new(madd.outputs[0], comb.inputs[i])
        nt.links.new(comb.outputs[0], em.inputs["Color"])
    elif kind == "uv":
        uv = nt.nodes.new("ShaderNodeTexCoord")
        nt.links.new(uv.outputs["UV"], em.inputs["Color"])
    else:
        em.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


mat_diffuse = bpy.data.materials.new("plain")
mat_diffuse.use_nodes = True
bsdf = mat_diffuse.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1.0)
    bsdf.inputs["Roughness"].default_value = 1.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.0

for m in (mat_diffuse, make_emit("nrm", "normal"), make_emit("uvc", "uv")):
    ob.data.materials.append(m)

# ---- camera at az 270, level, at the engine camera's measured height -------------------------
cam_data = bpy.data.cameras.new("cam")
cam_data.lens = 50.0
cam_data.sensor_width = 36.0
cam = bpy.data.objects.new("cam", cam_data)
bpy.context.scene.collection.objects.link(cam)

az = math.radians(AZ)
cam_loc = Vector((math.cos(az) * 4.0, math.sin(az) * 4.0, 0.95))
cam.location = cam_loc
direction = Vector((0.0, 0.0, 0.95)) - cam_loc
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
bpy.context.scene.camera = cam

# light at the camera (this is what the project's fill light does)
sun_data = bpy.data.lights.new("sun", type="SUN")
sun_data.energy = 4.0
sun = bpy.data.objects.new("sun", sun_data)
bpy.context.scene.collection.objects.link(sun)
sun.location = cam_loc
sun.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

world = bpy.data.worlds.new("w")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.02, 0.02, 0.03, 1.0)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4

sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = 900
sc.render.resolution_y = 900
sc.render.film_transparent = False

for slot, name in ((0, "diffuse"), (1, "normal"), (2, "uv")):
    for i in range(len(ob.data.materials)):
        ob.data.materials[i]  # noqa
    ob.material_slots[0].link = "OBJECT"
    ob.active_material_index = 0
    # assign the material to all cloth faces
    for poly in me.polygons:
        poly.material_index = 0
    ob.data.materials[0] = (mat_diffuse, make_emit("nrm", "normal"), make_emit("uvc", "uv"))[slot]
    sc.render.filepath = r"E:/GNight/_staging/w147_%s_270.png" % name
    bpy.ops.render.render(write_still=True)
    print("rendered", sc.render.filepath)
