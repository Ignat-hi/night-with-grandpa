"""W94 anims repair v2.

State at start: /Game/GN_Character/GN_Grandpa_v43 = fixed mesh; GN_Grandpa_Skeleton = original
(untouched, referenced by mesh + cloak + old mesh). The four GN_Grandpa_Anim_* packages
reference a deleted skeleton and must be replaced by fresh imports anyway.

Recipe:
    0) delete the four broken anim packages (renamed-in-place from the failed attempt)
    1) fresh full FBX import into /Game/TempW94gfix2
    2) delete the duplicate temp mesh (live GN_Grandpa_v43 is the same geometry)
    3) rename temp skeleton -> /Game/GN_Character/GN_Grandpa_SkeletonFixed
       (the rename rewrites the anim packages' references automatically)
    4) rename the four fresh AnimSequence packages into /Game/GN_Character
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

TMP = "/Game/TempW94gfix2"
NAME = "Probe94_GFIX2"
FBX = r"E:\GNight\_staging\w35globals\gn_v43_fix3.fbx"
LIVE = "/Game/GN_Character"
NEW_SKEL = LIVE + "/GN_Grandpa_SkeletonFixed"
RENAMES = {
    NAME + "GN_Endo_GN_Charge": "GN_Grandpa_Anim_GN_Endo_GN_Charge",
    NAME + "GN_Endo_GN_Grab":   "GN_Grandpa_Anim_GN_Endo_GN_Grab",
    NAME + "GN_Endo_GN_Idle":   "GN_Grandpa_Anim_GN_Endo_GN_Idle",
    NAME + "GN_Endo_GN_Walk":   "GN_Grandpa_Anim_GN_Endo_GN_Walk",
}
OUT = r"E:\GNight\_staging\w94_anims_repair2.json"

EAD = unreal.EditorAssetLibrary

# 0) delete broken anims
for dst in RENAMES.values():
    p = LIVE + "/" + dst
    a = EAD.load_asset(p)
    if a is not None:
        print("deleted broken", p, "->", EAD.delete_asset(p))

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
task.set_editor_property("destination_path", TMP)
task.set_editor_property("destination_name", NAME)
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
print("import done")
listed = sorted(str(x) for x in EAD.list_assets(TMP, False, False))
print("temp assets:", json.dumps(listed))

# 2) delete duplicate temp mesh
mesh_tmp = TMP + "/" + NAME
a = EAD.load_asset(mesh_tmp)
if a is not None:
    print("deleted temp mesh", mesh_tmp, "->", EAD.delete_asset(mesh_tmp))

# 3) rename temp skeleton to GN_Grandpa_SkeletonFixed
skel_tmp = TMP + "/" + NAME + "_Skeleton"
a = EAD.load_asset(skel_tmp)
print("temp skeleton exists:", a is not None)
print("rename skeleton -> GN_Grandpa_SkeletonFixed:", EAD.rename_asset(skel_tmp, NEW_SKEL))

# 4) rename anims into GN_Character
renamed = []
for src_name, dst_name in RENAMES.items():
    src = TMP + "/" + src_name
    dst = LIVE + "/" + dst_name
    if EAD.load_asset(src) is None:
        print("MISSING fresh anim:", src)
        continue
    ok = EAD.rename_asset(src, dst)
    print("renamed", src, "->", dst, "ok:", ok)
    renamed.append(dst)

# 5) verification
skel = EAD.load_asset(NEW_SKEL)
mesh = EAD.load_asset(LIVE + "/GN_Grandpa_v43")
print("fixed skeleton loaded:", skel is not None, "mesh loaded:", mesh is not None)
for dst in renamed:
    a = EAD.load_asset(dst)
    try:
        s = a.get_editor_property("skeleton")
        print("loaded", dst.rsplit("/", 1)[-1], "skeleton =", s.get_path_name() if s else None)
    except Exception as exc:
        print("loaded", dst.rsplit("/", 1)[-1], "skeleton err:", exc)
if skel is not None:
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
    json.dump({"renamed": renamed, "skeleton": NEW_SKEL}, fh, indent=1)
print("wrote", OUT)
