"""W33 reimport probe run 7: open the AnimPose from Skeleton.get_reference_pose,
dump bone names + scales + translations. Verdict: fresh-import GN_Endo scale.
save=False: nothing persists."""
import json
import sys

import unreal

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
DEST = "/Game/TempW33"
NAME = "Probe_Grandpa_v43"
OUT = r"E:\GNight\_staging\w33_reimport_probe7.json"


def out(m):
    unreal.log("[W33R] " + str(m))
    print("[W33R] " + str(m), flush=True)


res = {"bones": [], "errors": []}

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
else:
    rp = skel.get_reference_pose()
    res["animpose_dir"] = sorted([x for x in dir(rp) if not x.startswith("_")])
    out("AnimPose attrs: %s" % res["animpose_dir"])
    for attr in ("bones", "transforms", "bone_names", "names", "pose",
                 "bone_transforms", "ref_pose"):
        try:
            v = getattr(rp, attr)
            v = v() if callable(v) else v
            res["bones"].append({attr: str(v)[:1500]})
            out("%s -> %s" % (attr, str(v)[:300]))
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s: %s" % (attr, type(exc).__name__))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote JSON; save=False so nothing persists")
