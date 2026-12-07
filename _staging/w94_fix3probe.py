"""W94 fix3: import res patched cmanim3 (GN_Endo rotation zeroed) and measure gates."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

DEST = "/Game/TempW94fix3"
NAME = "Probe94_FIX3"
FBX = r"E:\GNight\_staging\w35globals\gn_v43_fix3.fbx"
OUT = r"E:\GNight\_staging\w94_fix3_probe.json"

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
listed = [str(x) for x in EAD.list_assets(DEST, True, False)]
print("imported:", json.dumps(listed))
mesh = skel = None
for p in listed:
    if "Skeleton" in p:
        skel = EAD.load_asset(p)
    elif p.endswith("." + NAME):
        mesh = EAD.load_asset(p)
res = {"files": listed, "errors": []}
if mesh is not None:
    b = mesh.get_bounds()
    res["bounds"] = {
        "half": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
        "origin": [b.origin.x, b.origin.y, b.origin.z],
        "sphere": b.sphere_radius,
    }
    print("bounds half=[%.4f, %.4f, %.4f] origin=[%.4f, %.4f, %.4f] sphere=%.4f" % (
        b.box_extent.x, b.box_extent.y, b.box_extent.z,
        b.origin.x, b.origin.y, b.origin.z, b.sphere_radius))
if skel is not None:
    rp = skel.get_reference_pose()
    names = [str(x) for x in rp.get_bone_names()]
    bad = []
    for bn in names:
        ref = rp.get_ref_bone_pose(bn)
        sc = ref.scale3d if hasattr(ref, "scale3d") else ref.scale
        if any(abs(c - 1.0) > 1e-3 for c in (sc.x, sc.y, sc.z)):
            bad.append(bn)
    res["bones"] = len(names)
    res["bad_scales"] = bad
    print("bones:", len(names), "bad_scales:", json.dumps(bad))
else:
    res["errors"].append("skeleton not found")
anims = sorted(p for p in listed if NAME + "GN" in p)
res["anims"] = anims
print("anims:", json.dumps(anims))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1)
print("wrote", OUT)
