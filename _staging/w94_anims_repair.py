"""W94 anims repair: fresh full import into /Game/TempW94gfix2, then move only the four
AnimSequence packages into /Game/GN_Character. The temp skeleton stays alive because the
renamed anim packages reference it (read-only skeleton property).
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/TempW94gfix2"
NAME = "Probe94_GFIX2"
FBX = r"E:\GNight\_staging\w35globals\gn_v43_fix3.fbx"
LIVE_DEST = "/Game/GN_Character"
RENAMES = {
    NAME + "GN_Endo_GN_Charge": "GN_Grandpa_Anim_GN_Endo_GN_Charge",
    NAME + "GN_Endo_GN_Grab":   "GN_Grandpa_Anim_GN_Endo_GN_Grab",
    NAME + "GN_Endo_GN_Idle":   "GN_Grandpa_Anim_GN_Endo_GN_Idle",
    NAME + "GN_Endo_GN_Walk":   "GN_Grandpa_Anim_GN_Endo_GN_Walk",
}
OUT = r"E:\GNight\_staging\w94_anims_repair.json"

EAD = unreal.EditorAssetLibrary

# 0) delete the broken renamed packages left from the previous step (they reference a
#    deleted skeleton)
for dst in RENAMES.values():
    p = LIVE_DEST + "/" + dst
    if EAD.load_asset(p) is not None:
        ok = EAD.delete_asset(p)
        print("deleted broken", p, "->", ok)

# 1) fresh full import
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

# 2) delete the temp mesh (identical to live GN_Grandpa_v43) to avoid a 26 MB duplicate
mesh_tmp = DEST + "/" + NAME
a = EAD.load_asset(mesh_tmp)
if a is not None:
    print("deleted temp mesh", mesh_tmp, "->", EAD.delete_asset(mesh_tmp))

# 3) rename the four fresh anim sequences into /Game/GN_Character
renamed = []
for src_name, dst_name in RENAMES.items():
    src = DEST + "/" + src_name
    dst = LIVE_DEST + "/" + dst_name
    if EAD.load_asset(src) is None:
        print("MISSING fresh anim:", src)
        continue
    ok = EAD.rename_asset(src, dst)
    print("renamed", src, "->", dst, "ok:", ok)
    renamed.append(dst)

# 4) sanity: load everything from the live paths again
live_skel = EAD.load_asset(LIVE_DEST + "/GN_Grandpa_Skeleton")
print("live skeleton loaded:", live_skel is not None)
mesh = EAD.load_asset(LIVE_DEST + "/GN_Grandpa_v43")
print("live mesh loaded:", mesh is not None)
for dst in renamed:
    a = EAD.load_asset(dst)
    if a is None:
        print("LOAD FAIL", dst)
        continue
    try:
        skel = a.get_editor_property("skeleton")
        print("loaded", dst.rsplit("/", 1)[-1], "skeleton =", skel.get_path_name() if skel else None)
    except Exception as exc:
        print("loaded", dst.rsplit("/", 1)[-1], "skeleton err:", exc)

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump({"renamed": renamed}, fh, indent=1)
print("wrote", OUT)
