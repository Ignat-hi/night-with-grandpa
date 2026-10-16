"""W33 reimport probe run 2: same temp import, then FIND the asset via the
asset registry (load_asset by path failed in run 1), diagnose bone scales,
report. Still save=False: nothing persists to disk."""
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


res = {"found": [], "diagnostics": {}}

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
ui.set_editor_property("import_animations", False)
ui.set_editor_property("import_materials", False)
ui.set_editor_property("import_textures", False)
ui.set_editor_property("create_physics_asset", False)
smi = ui.get_editor_property("skeletal_mesh_import_data")
try:
    smi.set_editor_property("use_t0_as_ref_pose", False)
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
try:
    listed = ead.list_assets(DEST, True, False)
    res["found"] = [str(x) for x in listed]
except Exception as exc:  # noqa: BLE001
    res["found"] = ["list_assets raised %s" % type(exc).__name__]
out("listed under %s: %s" % (DEST, res["found"][:8]))

mesh = None
for p in res["found"]:
    if "Probe_Grandpa_v43" in p and p.endswith("Probe_Grandpa_v43"):
        mesh = ead.load_asset(p)
        res["diagnostics"]["loaded_from"] = p
        break
if mesh is None:
    # fallback: try the constructed path and the registry by name
    for cand in ("%s.%s" % (DEST, NAME),):
        try:
            mesh = unreal.load_asset(cand)
            if mesh is not None:
                res["diagnostics"]["loaded_from"] = cand + " (load_asset)"
                break
        except Exception:
            continue
if mesh is None:
    res["diagnostics"]["mesh"] = "still not loadable"
    out("temp mesh still not loadable")
else:
    mat = mesh.get_composed_ref_pose_matrix("spine_02")
    res["diagnostics"]["fmatrix_dir"] = sorted(
        [x for x in dir(mat) if not x.startswith("_")])
    out("FMatrix attrs: %s" % res["diagnostics"]["fmatrix_dir"])
    got = {}
    for expr in ("mat.m[0][0]", "mat.x_plane", "mat.get_origin()",
                 "mat.transform_position(unreal.Vector(0,0,0))",
                 "mat.get_scaled_axis(0)", "mat.get_scale_vector()"):
        try:
            got[expr] = str(eval(expr))[:120]  # noqa: S307 -- local probe only
        except Exception as exc:  # noqa: BLE001
            got[expr] = "RAISED %s" % type(exc).__name__
    res["diagnostics"]["matrix_probes"] = got
    for k, v in got.items():
        out("  %s -> %s" % (k, v))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("wrote JSON; save=False so nothing persists")
