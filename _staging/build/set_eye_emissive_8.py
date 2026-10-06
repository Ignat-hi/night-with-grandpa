# Set GN_Face's EyeEmissive scalar default to the authored 8.0, and SAVE.
#
# WHY THIS SCRIPT HAS TO TOUCH THE EXPRESSION AND NOT THE LIBRARY
# ===============================================================
# MaterialEditingLibrary exposes GetMaterialDefaultScalarParameterValue
# (MaterialEditingLibrary.h:296) and this build has NO setter beside it -- the
# header declares exactly one default-scalar entry point and it is a getter.
# UMaterialExpressionScalarParameter::SetParameterValue
# (MaterialExpressionScalarParameter.h:77) exists but carries no UFUNCTION, so
# Python cannot reach it. The only writable handle is the node's own
# `DefaultValue` UPROPERTY (MaterialExpressionScalarParameter.h:28-29), which is
# precisely what the getter reads back.
#
# The E4 GATE READS THAT EXACT VALUE
# ===================================
# eyes_flicker_gate_e4.py:572 calls get_material_default_scalar_parameter_value
# (mat, "EyeEmissive") and recorded 64.0 on the 2026-10-03 run, against the
# authored 8.0. So the gate's own 6.4-9.6 sanity range assumes 8.0 and the
# render was sitting in the tonemapper shoulder. Same property, same read path.
#
# NO SILENT except
# ================
# AGENTS.md 2.5 records a bare `except: return None` around a bounds probe
# turning a crash into a silent "unreadable" eighty lines later. Every failure
# here propagates and the script exits non-zero.

import json
import sys

import unreal

TARGET = "/Game/GN_Character/GN_Face"
PARAM = "EyeEmissive"
WANT = 8.0
RECEIPT = r"E:\GNight\_staging\build\eye_emissive_set_result.json"

out = {
    "target": TARGET,
    "param": PARAM,
    "want": WANT,
    "steps": [],
}

MEL = getattr(unreal, "MaterialEditingLibrary", None)
EAL = getattr(unreal, "EditorAssetLibrary", None)
if MEL is None:
    raise RuntimeError("unreal.MaterialEditingLibrary is not exposed in this build")
if EAL is None:
    raise RuntimeError("unreal.EditorAssetLibrary is not exposed in this build")

mat = unreal.EditorAssetLibrary.load_asset(TARGET)
if mat is None:
    raise RuntimeError("load_asset returned None for %s" % TARGET)
out["loaded_class"] = mat.get_class().get_name()
out["steps"].append("loaded %s as %s" % (TARGET, out["loaded_class"]))

# Read BEFORE through the same call the gate uses, so the two numbers are
# comparable rather than merely similar.
try:
    before = MEL.get_material_default_scalar_parameter_value(mat, PARAM)
except Exception as exc:
    raise RuntimeError("the gate's own read path failed BEFORE the edit: %s: %s"
                       % (type(exc).__name__, exc))
out["before_via_gate_path"] = float(before)

exprs = list(MEL.get_material_expressions(mat))
out["expression_count"] = len(exprs)
target_expr = None
named = []
for e in exprs:
    try:
        pname = e.get_editor_property("parameter_name")
    except Exception:
        continue
    if pname is None:
        continue
    nm = str(pname)
    named.append(nm)
    if nm == PARAM:
        target_expr = e
out["named_parameters"] = named

if target_expr is None:
    raise RuntimeError("no expression carries parameter_name == %r; found %r"
                       % (PARAM, named))

out["node_class"] = target_expr.get_class().get_name()
out["before_node_default_value"] = float(target_expr.get_editor_property("default_value"))

# THE EDIT.
target_expr.set_editor_property("default_value", WANT)
out["after_node_default_value"] = float(target_expr.get_editor_property("default_value"))
if out["after_node_default_value"] != WANT:
    raise RuntimeError("set_editor_property did not take: %r"
                       % (out["after_node_default_value"],))

# Rebuild the shader so the uniform expression cache is not left stale, and
# report whatever the compiler says rather than discarding it.
errs = list(MEL.recompile_material(mat))
out["recompile_errors"] = [str(x) for x in errs]
out["steps"].append("recompile_material returned %d error(s)" % len(errs))

# Read back in-process. NOT EVIDENCE -- this is the same process that wrote it,
# and it is recorded only so a later cold read has something to differ from.
out["after_via_gate_path_in_process"] = float(
    MEL.get_material_default_scalar_parameter_value(mat, PARAM))

if not EAL.save_loaded_asset(mat, only_if_is_dirty=False):
    raise RuntimeError("save_loaded_asset returned False for %s" % TARGET)
out["steps"].append("save_loaded_asset OK")

with open(RECEIPT, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2)

print("EYE_EMISSIVE_SET " + json.dumps(out))
sys.stdout.flush()
