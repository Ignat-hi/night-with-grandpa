"""W33 reimport probe run 3: import temp (save=False), survey the python-side
bone-pose surface on mesh/skeleton/ref-skeleton, read whatever reads.
Nothing persists (save=False)."""
import json
import sys

import unreal

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
DEST = "/Game/TempW33"
NAME = "Probe_Grandpa_v43"
OUT = r"E:\GNight\_staging\w33_reimport_probe2.json"


def out(m):
    unreal.log("[W33R] " + str(m))
    print("[W33R] " + str(m), flush=True)


res = {"survey": {}, "reads": {}}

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
    out("t0 set raised %s" % type(exc).__name__)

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
out("import ran")

ead = unreal.EditorAssetLibrary
listed = [str(x) for x in ead.list_assets(DEST, True, False)]
out("listed: %s" % (listed[:6],))
mesh = skel = None
for p in listed:
    if p.endswith("Probe_Grandpa_v43") and "_Skeleton" not in p:
        mesh = ead.load_asset(p)
        out("mesh path: %s loaded=%s" % (p, mesh is not None))
    if p.endswith("Probe_Grandpa_v43_Skeleton"):
        skel = ead.load_asset(p)
        out("skel path: %s loaded=%s" % (p, skel is not None))
out("mesh=%s skel=%s" % (mesh is not None, skel is not None))
if mesh is None:
    res["reads"]["mesh"] = "None"
else:
    res["survey"]["mesh_boneish"] = sorted(
        [x for x in dir(mesh)
         if not x.startswith("_") and ("bone" in x.lower() or "ref" in x.lower()
                                       or "pose" in x.lower() or "skel" in x.lower())])
    out("mesh boneish: %s" % res["survey"]["mesh_boneish"])
    for attr in ("get_ref_skeleton", "get_skeleton", "get_ref_pose_matrix",
                 "ref_skeleton", "skeleton"):
        try:
            val = getattr(mesh, attr)
            val = val() if callable(val) else val
            res["reads"]["mesh." + attr] = str(val)[:200]
        except Exception as exc:  # noqa: BLE001
            res["reads"]["mesh." + attr] = "RAISED %s" % type(exc).__name__
    for k, v in res["reads"].items():
        out("  %s -> %s" % (k, v))
if skel is None:
    res["reads"]["skel"] = "None"
else:
    res["survey"]["skel_boneish"] = sorted(
        [x for x in dir(skel)
         if not x.startswith("_") and ("bone" in x.lower() or "ref" in x.lower()
                                       or "pose" in x.lower())])
    out("skel boneish: %s" % res["survey"]["skel_boneish"])

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote JSON; save=False so nothing persists")
