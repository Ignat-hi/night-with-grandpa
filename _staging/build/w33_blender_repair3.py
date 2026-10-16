# W33 Blender repair v2: delete tip bones (if unweighted), export with
# FBX_SCALE_NONE (the ALL variant scaled bones x100 while passing verts through;
# measured). Scene stays cm; declaration patched to 1.0 afterwards as before.
import json

import bpy

OUT_FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.fbx"
OUT_JSON = r"E:\GNight\_staging\w33_blender_repair3.json"
res = {"deleted_bones": [], "weighted_tips": [], "errors": []}

bpy.ops.import_scene.fbx(filepath=r"E:\GNight\Art\GN_Grandpa_v43.fbx",
                         use_anim=False)

# mesh vertex data x100 + armature bones x100 (same as v1)
for ob in bpy.data.objects:
    if ob.type == "MESH" and "Grandpa" in ob.name:
        for v in ob.data.vertices:
            v.co = (v.co[0] * 100.0, v.co[1] * 100.0, v.co[2] * 100.0)
        ob.data.update()
for ob in bpy.data.objects:
    if ob.type == "ARMATURE":
        arm = ob
        break
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for b in arm.data.edit_bones:
    b.head = (b.head[0] * 100.0, b.head[1] * 100.0, b.head[2] * 100.0)
    b.tail = (b.tail[0] * 100.0, b.tail[1] * 100.0, b.tail[2] * 100.0)
bpy.ops.object.mode_set(mode="OBJECT")

# tip bones: check deform weights, delete only if clean
me = bpy.data.objects["GN_Grandpa"].data
tips = [b.name for b in arm.data.bones if b.name.endswith("_end")]
for tn in tips:
    vg = me.vertex_groups.get(tn)
    users = 0
    if vg is not None:
        gi = vg.index
        for v in me.vertices:
            try:
                w = v.groups[gi].weight
                if w > 0.0:
                    users += 1
                    break
            except Exception:
                continue
    # also check use_deform flag
    deform = arm.data.bones[tn].use_deform
    if users == 0 and not deform:
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="EDIT")
        arm.data.edit_bones.remove(arm.data.edit_bones[tn])
        bpy.ops.object.mode_set(mode="OBJECT")
        res["deleted_bones"].append(tn)
    else:
        res["weighted_tips"].append({"bone": tn, "weighted_verts": users,
                                     "use_deform": bool(deform)})
print("W33-REPAIR2 deleted=%s kept=%s" % (res["deleted_bones"],
                                          res["weighted_tips"]), flush=True)

for name in ("Camera", "Light", "Cube"):
    ob = bpy.data.objects.get(name)
    if ob is not None:
        bpy.data.objects.remove(ob, do_unlink=True)

bpy.context.scene.unit_settings.system = "METRIC"
bpy.context.scene.unit_settings.scale_length = 0.01
bpy.context.scene.unit_settings.length_unit = "CENTIMETERS"
bpy.ops.export_scene.fbx(
    filepath=OUT_FBX, use_selection=False, bake_anim=False,
    use_armature_deform_only=True,
    apply_unit_scale=False, global_scale=1.0,
    apply_scale_options="FBX_SCALE_NONE",
    axis_forward="-Z", axis_up="Y",
    bake_space_transform=False)

with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
print("W33-REPAIR2 wrote", OUT_JSON, flush=True)
