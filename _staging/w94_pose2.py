"""W94 fix re-probe: import FIXED fbx into /Game/TempW94, print ref pose."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w94_fixed_b_pose.json"
DEST = "/Game/TempW94"
FBX = r"E:\GNight\_staging\w35globals\gn_v43_fixed_b.fbx"
NAME = "Probe94_FIXEDB_pose"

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
    if "Skeleton" in p and NAME in p:
        skel = EAD.load_asset(p)
        break
if skel is None:
    raise SystemExit("skeleton not found in %r" % listed)
rp = skel.get_reference_pose()
names = [str(x) for x in rp.get_bone_names()]
rows = {}
for bn in names:
    ref = rp.get_ref_bone_pose(bn)
    sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
    rot = ref.rotation.rotator()
    rows[bn] = {
        "t": [round(v, 6) for v in (ref.translation.x, ref.translation.y, ref.translation.z)],
        "s": [round(v, 6) for v in (sc.x, sc.y, sc.z)],
        "r": [round(v, 6) for v in (rot.roll, rot.pitch, rot.yaw)],
    }
bad = {k: v["s"] for k, v in rows.items() if any(abs(c - 1.0) > 1e-3 for c in v["s"])}
print("bone count:", len(names))
print("bad_scales:", json.dumps(bad))
for bn in ["GN_Endo", "root", "pelvis", "spine_02", "head"]:
    if bn in rows:
        v = rows[bn]
        print("  %-12s t=(%10.4f,%10.4f,%10.4f) s=(%10.4f,%10.4f,%10.4f)" % (
            bn, v["t"][0], v["t"][1], v["t"][2], v["s"][0], v["s"][1], v["s"][2]))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(rows, fh, indent=1)
print("wrote", OUT)
