# W33 Blender repair v4: same cm bake as repair2/3, but calls the exporter's
# save() DIRECTLY (bypassing the operator) to pass add_leaf_bones=False --
# the operator no longer exposes it, yet save() honors it (export_fbx_bin.py).
# Output: a SEPARATE file, never overwriting the proven cm file.
import json
import sys

sys.path.insert(
    0, r"C:\Program Files\Blender Foundation\Blender 5.2\5.2\scripts\addons_core")

OUT_FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm26.fbx"
OUT_JSON = r"E:\GNight\_staging\w33_blender_repair5.json"

import bpy
from io_scene_fbx import export_fbx_bin


class _Op:
    def report(self, *a):
        print("W33-REPAIR4 report:", a, flush=True)
        return set()


bpy.ops.import_scene.fbx(filepath=r"E:\GNight\Art\GN_Grandpa_v43.fbx",
                         use_anim=False)

for name in ("Camera", "Light", "Cube"):
    ob = bpy.data.objects.get(name)
    if ob is not None:
        bpy.data.objects.remove(ob, do_unlink=True)

for ob in bpy.data.objects:
    if ob.type == "MESH" and "Grandpa" in ob.name:
        for v in ob.data.vertices:
            v.co = (v.co[0] * 100.0, v.co[1] * 100.0, v.co[2] * 100.0)
        ob.data.update()
arm = None
for ob in bpy.data.objects:
    if ob.type == "ARMATURE":
        arm = ob
        break
bpy.context.view_layer.objects.active = arm
# NOTE: bones deliberately NOT scaled here. The 5.2 exporter multiplies bone
# translations x100 on export (measured) while passing mesh verts through, so
# feeding metre bones (0.95) + cm verts (190) should land file bones at ~95.
# If the diagnosis disagrees, this comment is wrong -- read the bytes.
bpy.ops.object.mode_set(mode="EDIT")
nb = sum(1 for _ in arm.data.edit_bones)
bpy.ops.object.mode_set(mode="OBJECT")

bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 0.01
bpy.context.scene.unit_settings.length_unit = "CENTIMETERS"

export_fbx_bin.save(
    _Op(), bpy.context, filepath=OUT_FBX, use_selection=False, bake_anim=False,
    use_armature_deform_only=False, add_leaf_bones=False,
    apply_unit_scale=False, global_scale=1.0,
    apply_scale_options="FBX_SCALE_NONE",
    axis_forward="-Z", axis_up="Y", bake_space_transform=False,
    use_metadata=False, use_custom_props=False)

with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump({"out": OUT_FBX, "add_leaf_bones": False}, fh, indent=1)
print("W33-REPAIR4 wrote", OUT_JSON, flush=True)
