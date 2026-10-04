#!/usr/bin/env python
"""
api_probe_5_8.py -- ONE fast, PIE-free probe of every API this lane is about to call.

WHY THIS FILE EXISTS.  Two consecutive 8-minute PIE launches were lost to API guesses:
`unreal.GameplayStatics.get_game_time_in_seconds` does not exist on this build, and
`unreal.EditorLevelLibrary.get_all_level_actors()` returns empty in PIE while logging
"The Editor is currently in a play mode."  Both presented as a hung run with nothing on disk.
AGENTS.md's tooling-contracts section is a list of exactly these, so the rule is: probe the
surface once, print what EXISTS, and only then write the call.

It touches no asset, saves nothing, starts no PIE, and exits.  Run it with a bare
-ExecutePythonScript= (no appended arguments -- FParse::Value stops at the first space).
"""

from __future__ import print_function

import json
import os
import sys

sys.path.insert(0, r"E:\GNight\_staging\build")

import unreal  # noqa: E402

OUT = r"E:\GNight\_staging\build\api_probe_5_8.json"
REC = {"unreal": {}, "notes": []}


def have(obj, names):
    """Which of `names` exist on `obj`.  Presence only -- nothing is CALLED."""
    got, missing = [], []
    for n in names:
        if hasattr(obj, n):
            got.append(n)
        else:
            missing.append(n)
    return {"present": got, "missing": missing}


def main():
    # ---- 1. GameplayStatics: the clock + the material setters + actor enumeration
    REC["unreal"]["GameplayStatics"] = have(unreal.GameplayStatics, [
        "get_game_time_in_seconds", "get_time_seconds", "get_real_time_seconds",
        "is_game_paused", "set_game_paused",
        "get_all_actors_of_class", "get_all_actors_in_level",
        "get_player_controller",
    ])

    # ---- 2. World: the in-world time accessors, which is where TimeSeconds actually lives
    w = None
    try:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    except Exception as exc:
        REC["notes"].append("get_game_world raised %s: %s" % (type(exc).__name__, exc))
    if w is None:
        try:
            w = unreal.EditorLevelLibrary.get_editor_world()
        except Exception as exc:
            REC["notes"].append("get_editor_world raised %s: %s" % (type(exc).__name__, exc))
    REC["world_class"] = w.get_class().get_name() if w is not None else None
    REC["unreal"]["World"] = have(w, [
        "get_current_time", "get_time_seconds", "get_real_time_seconds",
        "get_actors", "get_game_instance", "get_first_player_controller",
    ]) if w is not None else {"present": [], "missing": ["(no world)"]}

    # ---- 3. MaterialEditingLibrary: the setter/getter pair the two-point protocol depends on
    REC["unreal"]["MaterialEditingLibrary"] = have(unreal.MaterialEditingLibrary, [
        "set_material_instance_scalar_parameter_value",
        "get_material_instance_scalar_parameter_value",
        "set_material_scalar_parameter_value",
        "get_material_scalar_parameter_value",
        "update_material_instance",
    ])

    # ---- 4. The Face material's expression graph, and whether EyeEmissive is where we think it is
    face = unreal.load_asset("/Game/GN_Character/GN_Face.GN_Face")
    REC["face_loaded"] = face is not None
    REC["face_class"] = face.get_class().get_name() if face is not None else None
    exprs = None
    for route in ("expression_collection", "expressions"):
        try:
            if route == "expression_collection":
                ec = face.get_editor_property("expression_collection")
                exprs = list(ec.get_editor_property("expressions"))
            else:
                exprs = list(face.get_editor_property(route))
            REC["exprs_route"] = route
            break
        except Exception as exc:
            REC.setdefault("exprs_route_errors", []).append("%s: %s: %s"
                                                           % (route, type(exc).__name__, exc))
    REC["n_expressions"] = len(exprs) if exprs is not None else None
    scalars = []
    for e in (exprs or []):
        try:
            cn = e.get_class().get_name()
        except Exception:
            continue
        if "ScalarParameter" not in cn and "VectorParameter" not in cn:
            continue
        rec = {"class": cn}
        try:
            rec["parameter_name"] = str(e.get_editor_property("parameter_name"))
        except Exception as exc:
            rec["parameter_name"] = "UNREADABLE %s" % exc
        if "ScalarParameter" in cn:
            try:
                rec["default_value"] = float(e.get_editor_property("default_value"))
            except Exception as exc:
                rec["default_value"] = "UNREADABLE %s" % exc
            try:
                rec["group"] = str(e.get_editor_property("group"))
            except Exception:
                rec["group"] = None
        scalars.append(rec)
    REC["parameter_nodes"] = scalars

    # ---- 5. The offline PNG helper the crops depend on
    try:
        import png_fastpath as F
        REC["unreal"]["png_fastpath"] = have(F, ["rect_luma", "write_magnified", "read_magnified"])
    except Exception as exc:
        REC["unreal"]["png_fastpath"] = {"present": [], "missing": ["import failed: %s" % exc]}

    # ---- 6. The cvars this lane sets, read back so a missing one is a PRINT, not a surprise
    cv = unreal.SystemLibrary.get_console_variable_string_value
    ci = unreal.SystemLibrary.get_console_variable_int_value
    REC["cvars"] = {}
    for name in ("r.AntiAliasingMethod", "r.DefaultFeature.AntiAliasing",
                 "r.DefaultFeature.AutoExposure", "r.DefaultFeature.AutoExposure.Method",
                 "r.NGX.DLSS.Enable", "r.BloomIntensity", "r.EyeAdaptation.ExposureBias",
                 "r.Tonemapper", "r.Tonemapper.Sharpen", "r.DefaultFeature.MotionBlur"):
        try:
            REC["cvars"][name] = {"int": ci(name), "str": cv(name)}
        except Exception as exc:
            REC["cvars"][name] = {"error": "%s: %s" % (type(exc).__name__, exc)}

    with open(OUT, "w") as fh:
        json.dump(REC, fh, indent=1, sort_keys=True)
    unreal.log("API PROBE -> %s" % OUT)
    unreal.log(json.dumps(REC, indent=1, sort_keys=True)[:6000])


main()
