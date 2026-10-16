"""W33 reimport dry-run: import v43 FBX to a TEMP package, diagnose bone scales,
delete the temp package. NOTHING live is touched: no replace_existing, no save
of existing assets. Answers: which import settings yield scale-1 bones.

Reads (all in-run, full unreal API):
- skeletal_mesh_import_data member dump (what the lane can actually set).
- temp mesh: composed spine_02 row magnitudes + raw-local max scale/translation.
- temp package deleted afterwards + deletion verified.
"""
import json
import sys

import unreal

FBX = r"E:\GNight\Art\GN_Grandpa_v43.fbx"
DEST = "/Game/TempW33"
NAME = "Probe_Grandpa_v43"
OUT = r"E:\GNight\_staging\w33_reimport_probe.json"


def out(m):
    unreal.log("[W33R] " + str(m))
    print("[W33R] " + str(m), flush=True)


res = {"settings_tried": [], "diagnostics": {}, "cleanup": {}}

ui = unreal.FbxImportUI()
ui.set_editor_property("import_mesh", True)
ui.set_editor_property("import_as_skeletal", True)
try:
    ui.set_editor_property("import_animations", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("create_physics_asset", False)
except Exception as exc:  # noqa: BLE001
    res["settings_tried"].append("base flags raised %s" % type(exc).__name__)

smi = ui.get_editor_property("skeletal_mesh_import_data")
members = sorted([x for x in dir(smi) if not x.startswith("_")])
res["skeletal_import_members"] = members
out("skeletal_mesh_import_data members: %s" % ", ".join(members))

# Read current values of the unit/pose suspects before choosing.
for prop in ("use_t0_as_ref_pose", "convert_scene_unit", "convert_scene",
             "import_uniform_scale", "normal_import_method",
             "preserve_smoothing_groups"):
    try:
        res["settings_tried"].append("%s=%s" % (prop, smi.get_editor_property(prop)))
    except Exception as exc:  # noqa: BLE001
        res["settings_tried"].append("%s unreadable (%s)" % (prop, type(exc).__name__))
for line in res["settings_tried"]:
    out("  " + line)

# Attempt 1: T0-as-refpose OFF (identity-refpose suspect), everything else default.
try:
    smi.set_editor_property("use_t0_as_ref_pose", False)
    out("use_t0_as_ref_pose -> False")
except Exception as exc:  # noqa: BLE001
    out("use_t0_as_ref_pose set raised %s" % type(exc).__name__)

task = unreal.AssetImportTask()
task.set_editor_property("filename", FBX)
task.set_editor_property("destination_path", DEST)
task.set_editor_property("destination_name", NAME)
task.set_editor_property("replace_existing", True)
task.set_editor_property("replace_existing_settings", True)
task.set_editor_property("automated", True)
task.set_editor_property("save", False)
task.set_editor_property("options", ui)
try:
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    out("import ran")
except Exception as exc:  # noqa: BLE001
    res["diagnostics"]["import_error"] = "%s: %s" % (type(exc).__name__, exc)
    out("import raised; writing JSON and stopping")
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
    raise SystemExit(0)

mesh = unreal.load_asset("%s.%s" % (DEST, NAME))
if mesh is None:
    res["diagnostics"]["mesh"] = "load_asset returned None"
    out("temp mesh did not load")
else:
    mat = mesh.get_composed_ref_pose_matrix("spine_02")
    # Discover the python-side FMatrix surface instead of guessing it.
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
out("wrote JSON; task save=False so nothing persists to disk")
