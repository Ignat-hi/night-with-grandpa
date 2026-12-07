"""W94 fix C: import fixed_c (factor 1.0) and print ref pose."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/TempW94c"
NAME = "Probe94_C"
FBX = r"E:\GNight\_staging\w35globals\gn_v43_fixed_c.fbx"

EAD = unreal.EditorAssetLibrary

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
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
listed = [str(x) for x in EAD.list_assets(DEST, True, False)]
print("imported:", json.dumps(listed))
skel = None
for p in listed:
    if "Skeleton" in p:
        skel = EAD.load_asset(p)
        break
if skel is None:
    raise SystemExit("skeleton not found")
rp = skel.get_reference_pose()
names = [str(x) for x in rp.get_bone_names()]
for bn in names:
    ref = rp.get_ref_bone_pose(bn)
    sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
    rot = ref.rotation.rotator()
    if bn in ("GN_Endo", "root", "pelvis", "spine_02", "head"):
        print("  %-10s t=(%9.4f,%9.4f,%9.4f) s=(%9.4f,%9.4f,%9.4f) r=(%6.1f,%6.1f,%6.1f)" % (
            bn, ref.translation.x, ref.translation.y, ref.translation.z,
            sc.x, sc.y, sc.z, rot.roll, rot.pitch, rot.yaw))
bad = {bn: (lambda r: (r.scale3d if hasattr(r, "scale3d") else r.scale))(rp.get_ref_bone_pose(bn))
       for bn in names
       if any(abs(c - 1.0) > 1e-3 for c in ((lambda r: (r.scale3d if hasattr(r, "scale3d") else r.scale))(rp.get_ref_bone_pose(bn))))}
print("bad_scales:", json.dumps({k: [v.x, v.y, v.z] for k, v in bad.items()}))
