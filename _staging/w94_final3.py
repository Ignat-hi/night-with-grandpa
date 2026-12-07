"""W94 final v3: replace the antagonist family in the order that cannot break loads.

Delete order matters: anims FIRST (they reference the skeleton), then mesh, then skeleton.
Each asset is deletable while the assets it depends on still exist. The previous attempts
deleted the skeleton first, which made the anims unloadable, which crashed delete_asset and
made the editor quit mid-script.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/GN_Character"
NAME = "GN_Grandpa_v43"
FBX = r"E:\GNight\_staging\w35globals\gn_v43_fix3.fbx"
OUT = r"E:\GNight\_staging\w94_final3.json"

EAD = unreal.EditorAssetLibrary

DELETE_LIST = (DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Charge",
               DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Grab",
               DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Idle",
               DEST + "/GN_Grandpa_Anim_GN_Endo_GN_Walk",
               DEST + "/GN_Grandpa_v43",
               DEST + "/GN_Grandpa_Skeleton")

for p in DELETE_LIST:
    print("delete", p, "->", EAD.delete_asset(p))

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", True)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", DEST)
task.set_editor_property("destination_name", NAME)
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", True)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
print("import done")
listed = sorted(str(x) for x in EAD.list_assets(DEST, False, False))
print("GN_Character assets:", json.dumps(listed))

print("rename Skeleton:",
      EAD.rename_asset(DEST + "/" + NAME + "_Skeleton", DEST + "/GN_Grandpa_Skeleton"))

NEW_ANIMS = {
    NAME + "GN_Endo_GN_Charge": "GN_Grandpa_Anim_GN_Endo_GN_Charge",
    NAME + "GN_Endo_GN_Grab":   "GN_Grandpa_Anim_GN_Endo_GN_Grab",
    NAME + "GN_Endo_GN_Idle":   "GN_Grandpa_Anim_GN_Endo_GN_Idle",
    NAME + "GN_Endo_GN_Walk":   "GN_Grandpa_Anim_GN_Endo_GN_Walk",
}
for src_name, dst_name in NEW_ANIMS.items():
    src = DEST + "/" + src_name
    print("rename", src, "->", DEST + "/" + dst_name, "=>",
          EAD.rename_asset(src, DEST + "/" + dst_name))

mesh = EAD.load_asset(DEST + "/" + NAME)
mats = [EAD.load_asset(m) for m in
        (DEST + "/GN_Face", DEST + "/GN_Metal", DEST + "/GN_Cloth")]
slots = mesh.get_editor_property("materials")
for i, slot in enumerate(slots):
    slot.set_editor_property("material_interface", mats[i])
mesh.set_editor_property("materials", slots)
phys = EAD.load_asset(DEST + "/GN_Grandpa_PhysicsAsset")
mesh.set_editor_property("physics_asset", phys)
EAD.save_asset(DEST + "/" + NAME, only_if_is_dirty=False)

b = mesh.get_bounds()
print("bounds half=[%.2f, %.2f, %.2f] origin=[%.2f, %.2f, %.2f] sphere=%.2f" % (
    b.box_extent.x, b.box_extent.y, b.box_extent.z,
    b.origin.x, b.origin.y, b.origin.z, b.sphere_radius))
skel = mesh.get_editor_property("skeleton")
print("skeleton:", skel.get_path_name())
rp = skel.get_reference_pose()
names = [str(x) for x in rp.get_bone_names()]
bad = []
for bn in names:
    ref = rp.get_ref_bone_pose(bn)
    sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
    if any(abs(c - 1.0) > 1e-3 for c in (sc.x, sc.y, sc.z)):
        bad.append(bn)
print("bones:", len(names), "bad_scales:", json.dumps(bad))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump({"ok": True, "n_bones": len(names), "bad_scales": bad}, fh, indent=1)
print("wrote", OUT)
