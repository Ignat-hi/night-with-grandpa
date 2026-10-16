"""W33 reimport probe run 8 (final probe): full ref-pose dump of the FRESH
import via AnimPose.to_dict/get_bone_names/get_ref_bone_pose. Verdict: does a
default-settings import reproduce GN_Endo=100? save=False: nothing persists."""
import json
import sys

import unreal

FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm28.fbx"
DEST = "/Game/TempW33"
NAME = "Probe_CM28_v43"
OUT = r"E:\GNight\_staging\w33_reimport_probe28.json"


def out(m):
    unreal.log("[W33R] " + str(m))
    print("[W33R] " + str(m), flush=True)


res = {"pose": {}, "errors": []}

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", False)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
smi = ui.get_editor_property("skeletal_mesh_import_data")
for prop, val in [("use_t0_as_ref_pose", False), ("convert_scene_unit", False)]:
    try:
        smi.set_editor_property(prop, val)
        res.setdefault("sets", []).append("%s->%s" % (prop, val))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s: %s" % (prop, type(exc).__name__))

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
mesh = skel = None
for p in listed:
    if p.endswith("Probe_CM28_v43") and "Skeleton" not in p:
        mesh = ead.load_asset(p)
    if "Skeleton" in p:
        skel = ead.load_asset(p)
        res["pose"]["skel_path"] = p
if skel is None:
    res["errors"].append("skeleton not loadable")
else:
    rp = skel.get_reference_pose()
    try:
        names = rp.get_bone_names()
        res["pose"]["names"] = [str(x) for x in names]
        out("bones: %d" % len(names))
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("get_bone_names: %s" % type(exc).__name__)
        names = []
    for bn in names:
        bns = str(bn)
        try:
            t = rp.get_ref_bone_pose(bn)
            loc = t.translation
            scl = t.scale3d if hasattr(t, "scale3d") else t.scale
            res["pose"][bns] = {"t": (loc.x, loc.y, loc.z),
                                "s": (scl.x, scl.y, scl.z)}
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s: %s" % (bns, type(exc).__name__))
    for bns, v in res["pose"].items():
        if bns in ("names", "skel_path") or not isinstance(v, dict):
            continue
        out("  %s t=(%.1f,%.1f,%.1f) s=(%.2f,%.2f,%.2f)" % (
            bns, v["t"][0], v["t"][1], v["t"][2], v["s"][0], v["s"][1], v["s"][2]))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote JSON; save=False so nothing persists")
