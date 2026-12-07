"""W94 anims temp: full import into /Game/TempW94gfix, then rewire the fresh AnimSequences'
skeleton to the live GN_Grandpa_Skeleton and rename them into /Game/GN_Character."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/TempW94gfix"
NAME = "Probe94_GFIX"
FBX = r"E:\GNight\_staging\w35globals\gn_v43_fix3.fbx"
OUT = r"E:\GNight\_staging\w94_anims_temp.json"

LIVE_SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
LIVE_DEST = "/Game/GN_Character"
RENAMES = {
    NAME + "GN_Endo_GN_Charge": "GN_Grandpa_Anim_GN_Endo_GN_Charge",
    NAME + "GN_Endo_GN_Grab":   "GN_Grandpa_Anim_GN_Endo_GN_Grab",
    NAME + "GN_Endo_GN_Idle":   "GN_Grandpa_Anim_GN_Endo_GN_Idle",
    NAME + "GN_Endo_GN_Walk":   "GN_Grandpa_Anim_GN_Endo_GN_Walk",
}

EAD = unreal.EditorAssetLibrary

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
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
print("import done")
listed = sorted(str(x) for x in EAD.list_assets(DEST, False, False))
print("temp assets:", json.dumps(listed))

live_skel = EAD.load_asset(LIVE_SKEL)
print("live skeleton loaded:", live_skel is not None)

renamed = []
for src_name, dst_name in RENAMES.items():
    src = DEST + "/" + src_name
    dst = LIVE_DEST + "/" + dst_name
    a = EAD.load_asset(src)
    if a is None:
        print("MISSING fresh anim:", src)
        continue
    # print its skeleton reference and set it to the live skeleton
    try:
        skel = a.get_editor_property("skeleton")
        print(src, "skeleton =", skel.get_path_name() if skel else None)
    except Exception as exc:
        print(src, "skeleton read err:", exc)
    try:
        a.set_editor_property("skeleton", live_skel)
        print("   skeleton rewired ->", LIVE_SKEL)
    except Exception as exc:
        print("   skeleton set err:", exc)
    EAD.save_asset(src, only_if_is_dirty=False)
    ok = EAD.rename_asset(src, dst)
    print("   renamed ->", dst, "ok:", ok)
    renamed.append(dst)

# drop the temp mesh and temp skeleton, keep everything clean
for src_name in (NAME + "_Skeleton", NAME):
    src = DEST + "/" + src_name
    a = EAD.load_asset(src)
    if a is not None:
        ok = EAD.delete_asset(src)
        print("deleted", src, "->", ok)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump({"renamed": renamed}, fh, indent=1)
print("wrote", OUT)
