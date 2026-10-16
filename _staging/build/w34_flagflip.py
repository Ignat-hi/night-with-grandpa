"""W34 flag flip: set bConsiderClusterBeforePoseForMeshBindPose=True on the
translator settings CDO, persist, import cm25 temp, full diagnosis.
If skeletal bounds turn sane, the flag is the fix and persistence is next.
save=False on the import: nothing persists except the settings change."""
import json
import sys

import unreal

FBX = r"E:\GNight\_staging\blender\out\GN_Grandpa_v43_cm25.fbx"
DEST = "/Game/TempW33"
NAME = "Probe_FLAG_v43"
OUT = r"E:\GNight\_staging\w34_flagflip.json"


def out(m):
    unreal.log("[W34G] " + str(m))
    print("[W34G] " + str(m), flush=True)


res = {"flag": {}, "pose": {}, "bounds": {}, "errors": []}

cdo = unreal.InterchangeFbxTranslatorSettings.get_default_object()
names_tried = ["bConsiderClusterBeforePoseForMeshBindPose",
               "b_consider_cluster_before_pose_for_mesh_bind_pose"]
done = False
for nm in names_tried:
    try:
        before = cdo.get_editor_property(nm)
        cdo.set_editor_property(nm, True)
        after = cdo.get_editor_property(nm)
        res["flag"] = {"name": nm, "before": bool(before), "after": bool(after)}
        out("flag %s: %s -> %s" % (nm, before, after))
        done = True
        break
    except Exception as exc:  # noqa: BLE001
        res["errors"].append("%s: %s" % (nm, type(exc).__name__))
if not done:
    res["errors"].append("flag not settable under either spelling")
try:
    cdo.save_settings()
    out("save_settings called")
except Exception as exc:  # noqa: BLE001
    res["errors"].append("save_settings: %s" % type(exc).__name__)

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
out("import ran")

ead = unreal.EditorAssetLibrary
listed = [str(x) for x in ead.list_assets(DEST, True, False)]
mesh = skel = None
for p in listed:
    if p.endswith(NAME) and "Skeleton" not in p:
        mesh = ead.load_asset(p)
    if "Skeleton" in p and NAME in p:
        skel = ead.load_asset(p)
if skel is not None:
    rp = skel.get_reference_pose()
    names = [str(x) for x in rp.get_bone_names()]
    res["pose"]["bones"] = len(names)
    smax = 0.0
    for bn in names:
        try:
            t = rp.get_ref_bone_pose(bn)
            s = t.scale3d if hasattr(t, "scale3d") else t.scale
            smax = max(smax, s.x, s.y, s.z)
        except Exception as exc:  # noqa: BLE001
            res["errors"].append("%s: %s" % (bn, type(exc).__name__))
    res["pose"]["max_scale"] = round(smax, 3)
    out("bones=%d max_scale=%s" % (len(names), round(smax, 3)))
if mesh is not None:
    b = mesh.get_bounds()
    res["bounds"] = {"ext": (round(b.box_extent.x, 1), round(b.box_extent.y, 1),
                             round(b.box_extent.z, 1)),
                     "org": (round(b.origin.x, 1), round(b.origin.y, 1),
                             round(b.origin.z, 1))}
    out("mesh ext=%s org=%s" % (res["bounds"]["ext"], res["bounds"]["org"]))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote JSON; import save=False so only the settings change persists")
