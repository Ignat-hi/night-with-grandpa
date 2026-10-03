# eyes_api_surface.py -- enumerate the material APIs this build actually exposes.
#
# WHY: eyes_emissive_ladder_pie.py failed with
#   AttributeError: type object 'MaterialEditingLibrary' has no attribute
#   'set_material_scalar_parameter_value'
# and png_fastpath.cluster_blobs(blobs, merge_px) takes a list of BLOBS, not (field, threshold).
# Both were guessed.  Guessing an API name on a build where two calls have already native-crashed
# is how a run is lost, so this enumerates instead.  Nothing is written except one receipt.
#
# READ-ONLY.  Touches no asset and saves nothing.

import json
import os
import sys
import time

import unreal

OUT = r"E:\GNight\_staging\build\eyes_api_surface_result.json"
R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "warnings": [], "failures": [], "transcript": []}


def say(m=""):
    R["transcript"].append(str(m))
    try:
        unreal.log("[APISURF] %s" % m)
    except Exception:
        pass


def names_of(obj):
    try:
        return sorted([n for n in dir(obj) if not n.startswith("_")])
    except Exception as exc:
        return ["raised %s: %s" % (type(exc).__name__, exc)]


def main():
    R["unreal_version"] = str(getattr(unreal, "SystemLibrary", None) and
                              unreal.SystemLibrary.get_engine_version() or "?")

    mel = getattr(unreal, "MaterialEditingLibrary", None)
    R["MaterialEditingLibrary_present"] = mel is not None
    if mel is not None:
        R["MaterialEditingLibrary"] = names_of(mel)
        say("MaterialEditingLibrary: %d public names" % len(R["MaterialEditingLibrary"]))
        for n in R["MaterialEditingLibrary"]:
            say("   %s" % n)

    for cls in ("MaterialInstanceConstant", "MaterialInstanceDynamic",
                "MaterialEditingLibrary", "SkeletalMeshComponent", "StaticMeshComponent"):
        o = getattr(unreal, cls, None)
        if o is None:
            R.setdefault("classes_absent", []).append(cls)
            say("%s: NOT EXPOSED" % cls)
            continue
        R[cls] = names_of(o)

    # scalar-parameter setters, wherever they may live
    hits = []
    for cls in ("MaterialInstanceConstant", "MaterialInstanceDynamic",
                "MaterialEditingLibrary", "SkeletalMeshComponent"):
        for n in R.get(cls) or []:
            ln = n.lower()
            if "scalar" in ln or "parameter" in ln:
                hits.append("%s.%s" % (cls, n))
    R["scalar_parameter_api_candidates"] = sorted(set(hits))
    say("")
    say("scalar/parameter API candidates:")
    for h in sorted(set(hits)):
        say("   %s" % h)

    # the ScalarParameter expression's own writable properties
    mat = unreal.load_asset("/Game/GN_Character/GN_Face")
    if mat is None:
        R["failures"].append("could not load GN_Face")
        return
    fn = getattr(unreal, "MaterialEditingLibrary", None)
    try:
        exprs = list(fn.get_material_expressions(mat))
    except Exception as exc:
        R["failures"].append("get_material_expressions raised %s: %s" % (type(exc).__name__, exc))
        return
    for e in exprs:
        cn = type(e).__name__
        if "ScalarParameter" in cn:
            R["scalar_expression_class"] = cn
            R["scalar_expression_props"] = {}
            for p in ("parameter_name", "default_value", "value", "const_a", "const_b",
                      "group", "sort_priority", "desc"):
                try:
                    R["scalar_expression_props"][p] = str(e.get_editor_property(p))
                except Exception as exc:
                    R["scalar_expression_props"][p] = "raised %s" % type(exc).__name__
            say("")
            say("ScalarParameter expression %s:" % cn)
            for k, v in R["scalar_expression_props"].items():
                say("   %-16s %s" % (k, v))
        if "Clamp" in cn:
            R["clamp_expression_class"] = cn
            R["clamp_expression_props"] = {}
            for p in ("const_min", "const_max", "min_default_value", "max_default_value",
                      "min", "max", "desc"):
                try:
                    R["clamp_expression_props"][p] = str(e.get_editor_property(p))
                except Exception as exc:
                    R["clamp_expression_props"][p] = "raised %s" % type(exc).__name__
            say("")
            say("Clamp expression %s -- EVERY candidate bound name:" % cn)
            for k, v in R["clamp_expression_props"].items():
                say("   %-20s %s" % (k, v))
        if cn == "MaterialExpressionTime":
            R["time_expression_props"] = {}
            for p in ("ignore_pause", "override_period", "period", "desc"):
                try:
                    R["time_expression_props"][p] = str(e.get_editor_property(p))
                except Exception as exc:
                    R["time_expression_props"][p] = "raised %s" % type(exc).__name__
            say("")
            say("Time expression:")
            for k, v in R["time_expression_props"].items():
                say("   %-20s %s" % (k, v))


try:
    main()
except Exception:
    import traceback
    R["fatal"] = traceback.format_exc()
R["done"] = True
try:
    with open(OUT, "w") as fh:
        json.dump(R, fh, indent=1, default=str)
    unreal.log("[APISURF] receipt -> %s" % OUT)
except Exception:
    unreal.log_error("[APISURF] could not write receipt")