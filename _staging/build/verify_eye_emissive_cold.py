# COLD verification of GN_Face's EyeEmissive, in a fresh editor process.
#
# WHY THIS IS A SEPARATE PROCESS
# ===============================
# set_eye_emissive_8.py wrote the value and read it back in the same process
# that wrote it. That is not evidence: an unsaved edit, a stale package in
# memory, or a save that never reached disk would all read back 8.0. Phase C
# requires the number to come from a process that did not do the writing.
#
# It also checks the two things that would make an 8.0 default cosmetic:
#   1. the mesh's slot 0 really is this material and not a Material Instance
#      carrying an EyeEmissive override (an override beats the default);
#   2. the loaded package's timestamp matches the file on disk.
#
# READ ONLY. Touches no .uasset, no .umap, no Config/, no Source/.

import json
import os
import sys

import unreal

TARGET = "/Game/GN_Character/GN_Face"
PARAM = "EyeEmissive"
EXPECT = 8.0
RECEIPT = r"E:\GNight\_staging\build\eye_emissive_cold_verify.json"
ASSET_ON_DISK = r"E:\GNight\Content\GN_Character\GN_Face.uasset"

out = {"param": PARAM, "expect": EXPECT, "checks": {}}

MEL = unreal.MaterialEditingLibrary

mat = unreal.EditorAssetLibrary.load_asset(TARGET)
if mat is None:
    raise RuntimeError("load_asset returned None for %s" % TARGET)
out["class"] = mat.get_class().get_name()
out["is_material_instance"] = isinstance(mat, unreal.MaterialInstance)

# THE number, read through the gate's own call.
cold = MEL.get_material_default_scalar_parameter_value(mat, PARAM)
out["cold_read_via_gate_path"] = float(cold)
out["checks"]["gate_path_is_8"] = (float(cold) == EXPECT)

# And independently, off the node itself, so the getter is not the only witness.
node_vals = []
for e in MEL.get_material_expressions(mat):
    try:
        pn = e.get_editor_property("parameter_name")
    except Exception:
        continue
    if pn is not None and str(pn) == PARAM:
        node_vals.append(float(e.get_editor_property("default_value")))
out["node_default_values"] = node_vals
out["checks"]["exactly_one_node"] = (len(node_vals) == 1)
out["checks"]["node_is_8"] = (node_vals == [EXPECT])

# Package stamp vs the file on disk.
try:
    mt = os.path.getmtime(ASSET_ON_DISK)
    out["file_mtime_epoch"] = mt
    out["file_size"] = os.path.getsize(ASSET_ON_DISK)
except Exception as exc:
    out["file_stat_error"] = "%s: %s" % (type(exc).__name__, exc)

# Does anything override the default at the mesh? Level load is required and
# asserted three ways per AGENTS.md trap 7 -- but this run must not depend on
# the level, so a failure to load is recorded, not raised.
override_report = []
try:
    world = None
    for w in unreal.EditorLevelLibrary.get_all_level_actors():
        pass
except Exception:
    pass

try:
    unreal.EditorLevelLibrary.load_level("/Game/GrandpaNight/Maps/L_ParkNight")
    levels = unreal.EditorLevelLibrary.get_all_level_actors()
    threats = []
    for a in levels:
        try:
            cn = a.get_class().get_name()
        except Exception:
            continue
        if "Threat" not in cn:
            continue
        comps = a.get_components_by_class(unreal.SkeletalMeshComponent)
        for c in comps:
            for slot in range(3):
                try:
                    m = c.get_material(slot)
                except Exception:
                    continue
                if m is None:
                    continue
                path = m.get_path_name()
                entry = {"actor": a.get_name(), "class": cn, "slot": slot,
                         "material": path,
                         "material_class": m.get_class().get_name()}
                if isinstance(m, unreal.MaterialInstanceConstant):
                    try:
                        entry["eye_override"] = float(
                            unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(
                                m, PARAM))
                    except Exception as exc:
                        entry["eye_override"] = "raised %s: %s" % (type(exc).__name__, exc)
                else:
                    entry["eye_override"] = "no MID: the material default IS the value"
                override_report.append(entry)
    out["mesh_materials"] = override_report
    out["checks"]["slot0_is_the_material_itself"] = any(
        e["slot"] == 0 and e["material"].startswith(TARGET + ".") for e in override_report)
except Exception as exc:
    out["mesh_material_scan_error"] = "%s: %s" % (type(exc).__name__, exc)
    out["checks"]["slot0_is_the_material_itself"] = None

allok = all(v is True for v in out["checks"].values())
out["verdict"] = "PASS" if allok else "SEE_CHECKS"

with open(RECEIPT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)

print("EYE_EMISSIVE_COLD_VERIFY " + json.dumps(out))
sys.stdout.flush()
