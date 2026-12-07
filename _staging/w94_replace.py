"""W94 replace: reimport the antagonist mesh from the clean cm FBX, in-place.

Order:
  1) import cm36 with destination_name=GN_Grandpa_v43 -> new mesh + new skeleton
  2) rename /Game/GN_Character/GN_Grandpa_v43_Skeleton -> /Game/GN_Character/GN_Grandpa_Skeleton
     (UE rename updates references automatically)
  3) assign GN_Face / GN_Metal / GN_Cloth to the mesh's slots
  4) assign GN_Grandpa_PhysicsAsset to the mesh
  5) print verification
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/GN_Character"
NAME = "GN_Grandpa_v43"
FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm36.fbx"
OLD_SKEL = "/Game/GN_Character/GN_Grandpa_v43_Skeleton"
NEW_SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
OUT = r"E:\GNight\_staging\w94_replace.json"

EAD = unreal.EditorAssetLibrary

# 1) import
ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", False)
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

listed = [str(x) for x in EAD.list_assets(DEST, False, False)]
print("assets in GN_Character:", json.dumps(sorted(listed)))

mesh = EAD.load_asset(DEST + "/GN_Grandpa_v43")
print("mesh loaded:", mesh is not None)

# 2) rename skeleton
skel = EAD.load_asset(OLD_SKEL)
print("new skeleton exists:", skel is not None)
if skel is not None:
    ok = EAD.rename_asset(OLD_SKEL, NEW_SKEL)
    print("rename skeleton ->", NEW_SKEL, "ok:", ok)

# 3) materials
mats = ["/Game/GN_Character/GN_Face",
        "/Game/GN_Character/GN_Metal",
        "/Game/GN_Character/GN_Cloth"]
loaded = [EAD.load_asset(m) for m in mats]
print("materials loaded:", [m is not None for m in loaded])
slots = mesh.get_editor_property("materials")
for i, slot in enumerate(slots):
    slot.set_editor_property("material_interface", loaded[i])
mesh.set_editor_property("materials", slots)

# 4) physics asset
phys = EAD.load_asset("/Game/GN_Character/GN_Grandpa_PhysicsAsset")
print("physics asset loaded:", phys is not None)
mesh.set_editor_property("physics_asset", phys)

# save mesh
EAD.save_asset(DEST + "/GN_Grandpa_v43", only_if_is_dirty=False)
print("saved mesh")

# verify
mesh = EAD.load_asset(DEST + "/GN_Grandpa_v43")
b = mesh.get_bounds()
print("bounds half=[%.2f, %.2f, %.2f] origin=[%.2f, %.2f, %.2f] sphere=%.2f" % (
    b.box_extent.x, b.box_extent.y, b.box_extent.z,
    b.origin.x, b.origin.y, b.origin.z, b.sphere_radius))
print("physics asset:", mesh.get_editor_property("physics_asset").get_path_name() if mesh.get_editor_property("physics_asset") else None)
print("materials:", [m.get_editor_property("material_interface").get_path_name() for m in mesh.get_editor_property("materials")])
print("skeleton:", mesh.get_editor_property("skeleton").get_path_name() if mesh.get_editor_property("skeleton") else None)
rp = mesh.get_editor_property("skeleton").get_reference_pose()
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
