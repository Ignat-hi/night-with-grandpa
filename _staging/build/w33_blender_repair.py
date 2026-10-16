# W33 Blender repair (v43): bake centimetres into a NEW file. Never touches Art/.
# Reads Art/GN_Grandpa_v43.fbx, writes _staging/blender/out/GN_Grandpa_v43_cm.fbx.
# Repair: delete junk objects (Camera/Light/default Cube); scale MESH VERTEX DATA
# x100 (object scale stays 1); scale ARMATURE BONE head/tail x100 in EDIT mode
# (armature object scale stays 1, rolls untouched); scene units to cm.
# Vertex groups, weights, UVs are per-vertex data and survive uniform scaling.
# Run: blender --background --python w33_blender_repair.py
import json
import sys

OUT_FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm.fbx"
OUT_JSON = r"E:\GNight\_staging\w33_blender_repair.json"

import bpy

res = {"deleted": [], "scaled": {}, "errors": []}

bpy.ops.import_scene.fbx(filepath=r"E:\GNight\Art\GN_Grandpa_v43.fbx",
                         use_anim=False)

# 1. delete junk (default-scene leftovers, not referenced by anything)
for name in ("Camera", "Light", "Cube"):
    ob = bpy.data.objects.get(name)
    if ob is not None:
        bpy.data.objects.remove(ob, do_unlink=True)
        res["deleted"].append(name)

# 2. mesh vertex data x100 (GN_Grandpa only; nothing else mesh-like remains)
mesh_obs = [o for o in bpy.data.objects if o.type == "MESH"]
res["scaled"]["meshes"] = []
for ob in mesh_obs:
    me = ob.data
    n = 0
    for v in me.vertices:
        v.co = (v.co[0] * 100.0, v.co[1] * 100.0, v.co[2] * 100.0)
        n += 1
    me.update()
    res["scaled"]["meshes"].append({"name": ob.name, "verts": n,
                                    "obj_scale": tuple(ob.scale)})
    print("W33-REPAIR mesh %s verts=%d obj_scale=%s"
          % (ob.name, n, tuple(round(s, 3) for s in ob.scale)), flush=True)

# 3. armature bones x100 in EDIT mode (head/tail; rolls preserved by construction)
arm_obs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
res["scaled"]["armatures"] = []
for ob in arm_obs:
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    nb = 0
    for b in ob.data.edit_bones:
        b.head = (b.head[0] * 100.0, b.head[1] * 100.0, b.head[2] * 100.0)
        b.tail = (b.tail[0] * 100.0, b.tail[1] * 100.0, b.tail[2] * 100.0)
        nb += 1
    bpy.ops.object.mode_set(mode="OBJECT")
    res["scaled"]["armatures"].append({"name": ob.name, "bones": nb,
                                       "obj_scale": tuple(ob.scale)})
    print("W33-REPAIR armature %s bones=%d obj_scale=%s"
          % (ob.name, nb, tuple(round(s, 3) for s in ob.scale)), flush=True)

# 4. scene units: CENTIMETRES so the exporter passes the (already-cm) numbers
# through unscaled. (A metre scene makes the exporter "convert" 95->9500;
# measured round-trip.) The exporter then declares UnitScaleFactor=100, which
# UE honors with another x100 -- so the declaration is byte-patched to 1.0
# afterwards (w33_fbxpatch.py). Numbers cm + declaration 1.0 = passthrough.
bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 0.01
bpy.context.scene.unit_settings.length_unit = "CENTIMETERS"

# 5. export (record every non-default for the receipt)
bpy.ops.export_scene.fbx(
    filepath=OUT_FBX, use_selection=False, bake_anim=False,
    apply_unit_scale=False, global_scale=1.0,
    apply_scale_options="FBX_SCALE_ALL",
    axis_forward="-Z", axis_up="Y",
    bake_space_transform=False)
res["export"] = {"file": OUT_FBX, "apply_unit_scale": False, "global_scale": 1.0,
                 "apply_scale_options": "FBX_SCALE_ALL", "bake_anim": False,
                 "why": "numbers are already cm post-repair; exporter must pass "
                        "them through unchanged. 5.2 API: apply_unit_scale, "
                        "not apply_unit. Verification decides."}

with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
print("W33-REPAIR wrote", OUT_JSON, flush=True)
