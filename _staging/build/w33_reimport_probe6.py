"""W33 reimport probe run 6: read the FRESH import's reference pose via
Skeleton.get_reference_pose (discovered run 5) + bone tree. The verdict this
answers: does a default-settings import reproduce GN_Endo=100 (FBX-side bake,
needs Blender re-export) or scale-1 (import-settings incident, reimport fixes)?
save=False: nothing persists."""
import json
import sys

import unreal

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
DEST = "/Game/TempW33"
NAME = "Probe_Grandpa_v43"
OUT = r"E:\GNight\_staging\w33_reimport_probe6.json"


def out(m):
    unreal.log("[W33R] " + str(m))
    print("[W33R] " + str(m), flush=True)


res = {"refpose": {}, "errors": []}

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", False)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
try:
    ui.get_editor_property("skeletal_mesh_import_data").set_editor_property(
        "use_t0_as_ref_pose", False)
except Exception as exc:  # noqa: BLE001
    res["errors"].append("t0: %s" % type(exc).__name__)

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

ead = unreal.EditorAssetLibrary
listed = [str(x) for x in ead.list_assets(DEST, True, False)]
skel = None
for p in listed:
    if p.endswith("Probe_Grandpa_v43_Skeleton"):
        skel = ead.load_asset(p)
if skel is None:
    res["errors"].append("skeleton not loadable")
    out("no skeleton")
else:
    try:
        rp = skel.get_reference_pose()
        res["refpose"]["raw"] = str(rp)[:3000]
        out("get_reference_pose -> %s" % str(rp)[:600])
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("get_reference_pose: %s: %s"
                             % (type(exc).__name__, str(exc)[:160]))
        out("get_reference_pose raised; see errors")

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote JSON; save=False so nothing persists")
