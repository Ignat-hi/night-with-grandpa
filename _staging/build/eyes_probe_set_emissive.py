# -*- coding: utf-8 -*-
r"""
eyes_probe_set_emissive.py -- set GN_Face's EyeEmissive scalar parameter to ONE value. Nothing else.

WHY THIS EXISTS
    The PIE series at EyeEmissive 4.0 measured coreMax = 251.0 and clipped_px = 1 on ALL 30 samples.
    A pixel pinned at 251/255 cannot display a breath: both extremes of the multiplier clip to the
    same white. So "the bright-pixel mean does not move" is CONFOUNDED -- it is what a saturated
    render looks like whether MaterialExpressionTime ticks or not. The brief's 5x-slower probe is
    confounded for the same reason and would return "still constant" on a healthy material.

    To test the hypothesis that matters -- IS TIME FROZEN -- the saturation has to be removed first.
    Lowering the emissive base is the minimal edit that does that: the multiplier, the period, the
    amplitude, the clamp window and every expression stay exactly as authored.

    EMISSIVE MATH.  multiplier = Clamp(1.0 + 0.42*sin(1.382*t) + 0.03*sin(45.87*t), 0.55, 1.45),
    so multiplier in [0.55, 1.45] and emissive = EyeEmissive * multiplier.
        EyeEmissive 4.0 -> [2.20, 5.80]   MEASURED CLIPPED at 251
        EyeEmissive 0.8 -> [0.44, 1.16]   the probe: a 2.6x ratio, below the clip point

THIS SCRIPT IS REVERSIBLE AND IS NOT A FIX
    It is a measurement, not a repair. Nothing here claims the shipped value 4.0 is wrong; it claims
    only that 4.0 cannot answer the question. The caller records the SHA256 before and after and the
    asset is restored from a byte copy afterwards.

SCOPE -- exactly one expression is touched
    Only the ScalarParameter whose parameter_name == "EyeEmissive" has its default_value written. No
    expression is created, deleted, wired, moved or recompiled. The breath frequency constant is
    NOT touched, so the period is identical between the baseline and the probe and the two series
    are directly comparable.
"""

import json
import os
import sys
import time
import traceback

import unreal  # noqa: F401

MAT = "/Game/GN_Character/GN_Face"
PARAM = "EyeEmissive"
OUT = os.path.join(r"E:\GNight\_staging\build", "eyes_probe_set_emissive_result.json")
ROWS = []
R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "material": MAT, "parameter": PARAM, "errors": []}


def say(m=""):
    ROWS.append(str(m))
    try:
        unreal.log("[PROBE] %s" % m)
    except Exception:
        pass


def flush():
    R["transcript"] = ROWS
    R["elapsed_s"] = round(time.time() - T0, 2)
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(R, fh, indent=1, default=str)
    except Exception:
        say("could not write receipt: %s" % traceback.format_exc())


def num(v, d=None):
    try:
        return float(v)
    except Exception:
        return d


T0 = time.time()


def run():
    value = None
    for arg in sys.argv[1:]:
        try:
            value = float(arg)
            break
        except Exception:
            continue
    if value is None:
        env = os.environ.get("GN_EYE_EMISSIVE", "")
        try:
            value = float(env)
        except Exception:
            value = None
    if value is None:
        # -ExecutePythonScript cannot pass argv and Start-Process will not reliably pass an env var,
        # so the value comes from a marker file.  Same reason the series script takes its phase tag
        # from a file: a phase that silently ran against the other phase's value would produce a
        # receipt that looks fine and describes the wrong probe.
        try:
            with open(os.path.join(r"E:\GNight\_staging\build", "eye_probe_value.txt"),
                      "r", encoding="utf-8") as _fh:
                value = float(_fh.read().strip())
            R["value_source"] = "marker file eye_probe_value.txt"
        except Exception as exc:
            R["value_source"] = "UNREADABLE (%s: %s)" % (type(exc).__name__, exc)
    R["requested_value"] = value
    if value is None:
        R["errors"].append("no numeric value supplied on argv or in GN_EYE_EMISSIVE")
        return 1

    mat = None
    for ldr in ("load_asset", "EditorAssetLibrary.load_asset"):
        obj = unreal
        try:
            for part in ldr.split("."):
                obj = getattr(obj, part)
            mat = obj(MAT)
            R["loader"] = "unreal." + ldr
            break
        except Exception as exc:
            R["errors"].append("%s: %s: %s" % (ldr, type(exc).__name__, exc))
    if mat is None:
        say("GN_Face did not load: %s" % R["errors"])
        return 1
    say("loaded %s via %s" % (MAT, R["loader"]))

    ml = unreal.MaterialEditingLibrary
    exprs = list(ml.get_material_expressions(mat) or [])
    say("expressions: %d" % len(exprs))
    hits = [e for e in exprs
            if type(e).__name__ == "MaterialExpressionScalarParameter"
            and str(e.get_editor_property("parameter_name")) == PARAM]
    R["n_matching_parameters"] = len(hits)
    if len(hits) != 1:
        say("expected EXACTLY ONE %s parameter, found %d -- refusing to guess" % (PARAM, len(hits)))
        R["errors"].append("parameter match count %d" % len(hits))
        return 1

    node = hits[0]
    before = num(node.get_editor_property("default_value"))
    R["before"] = before
    say("%s default before = %s" % (PARAM, before))
    if before is not None and abs(before - value) < 1e-6:
        say("already %.6f; nothing to write" % value)
        R["after"] = before
        R["saved"] = False
        return 0

    node.set_editor_property("default_value", float(value))
    after = num(node.get_editor_property("default_value"))
    R["after"] = after
    say("%s default -> %s" % (PARAM, after))

    # MARK THE PACKAGE DIRTY, EXPLICITLY.  The first version of this probe reported
    # "saved via EditorAssetLibrary.save_asset -> True" and wrote NOTHING: GN_Face.uasset came back
    # byte-identical with an OLD LastWriteTime.  set_editor_property on a UObject expression does not
    # dirty the package, so save_asset found nothing dirty and returned True anyway.  That is a false
    # success -- the log's own claim, not evidence -- and it is why the receipt now asserts on the
    # DISK, by hash, rather than on a return value.
    for dyr in ("mark_package_dirty", "modify"):
        try:
            getattr(mat, dyr)()
            R["dirty_method"] = "Material." + dyr
            say("mat.%s() called" % dyr)
            break
        except Exception as exc:
            R["errors"].append("mat.%s: %s: %s" % (dyr, type(exc).__name__, exc))

    ok = False
    # `save_asset(asset_to_save, only_if_is_dirty=True)` -- THE DEFAULT IS True.  Calling
    # save_asset(MAT) with one argument therefore SKIPS any package the engine still considers
    # clean, and returns True while writing nothing.  Two runs in a row reported
    # "save_asset returned -> True" with GN_Face.uasset byte-identical and an unchanged mtime.
    # The fix is only_if_is_dirty=False, and the receipt asserts on the DISK hash rather than on
    # any return value, because on this build the return value is not evidence of a write.
    for saver in ("EditorAssetLibrary.save_asset",):
        try:
            ok = bool(unreal.EditorAssetLibrary.save_asset(MAT, only_if_is_dirty=False))
            R["saver"] = saver + "(only_if_is_dirty=False)"
            break
        except Exception as exc:
            R["errors"].append("%s: %s: %s" % (saver, type(exc).__name__, exc))
    if not ok:
        try:
            ok = bool(unreal.EditorLoadingAndSavingUtils.save_packages([mat], only_dirty=False))
            R["saver"] = "EditorLoadingAndSavingUtils.save_packages(only_dirty=False)"
        except Exception as exc:
            R["errors"].append("save_packages: %s: %s" % (type(exc).__name__, exc))
    R["saved_returned"] = bool(ok)
    say("save_asset(only_if_is_dirty=False) returned -> %s  "
        "(a TRUE here is NOT evidence; the disk hash is)" % ok)

    # PROVE IT ON DISK, in this same process, before anyone trusts the return value.
    R["disk"] = {}
    try:
        import hashlib
        p = r"E:\GNight\Content\GN_Character\GN_Face.uasset"
        with open(p, "rb") as fh:
            R["disk"]["sha256"] = hashlib.sha256(fh.read()).hexdigest().upper()
        R["disk"]["bytes"] = os.path.getsize(p)
        R["disk"]["mtime"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(p)))
        say("disk sha256 %s  %d bytes  mtime %s"
            % (R["disk"]["sha256"], R["disk"]["bytes"], R["disk"]["mtime"]))
    except Exception as exc:
        R["errors"].append("disk read: %s: %s" % (type(exc).__name__, exc))
        say("could not hash the asset on disk: %s: %s" % (type(exc).__name__, exc))

    # read the clamp window and the breath frequency back, so the probe receipt proves the ONLY
    # thing that moved is the emissive base and the period is untouched.
    exprs2 = list(ml.get_material_expressions(mat) or [])
    scalars = {}
    consts = []
    for e in exprs2:
        cn = type(e).__name__
        try:
            pn = str(e.get_editor_property("parameter_name"))
            if cn == "MaterialExpressionScalarParameter":
                scalars[pn] = num(e.get_editor_property("default_value"))
        except Exception:
            pass
        for k in ("const_b", "default_value"):
            try:
                v = num(e.get_editor_property(k))
            except Exception:
                continue
            if v is not None and 0.01 < abs(v) < 1e6:
                consts.append({"class": cn, "prop": k, "value": v})
    breath = [c for c in consts if 1.0 <= c["value"] <= 2.0]
    rad = min(breath, key=lambda c: abs(c["value"] - 1.382))["value"] if breath else None
    R["after_state"] = {"scalars": scalars, "breath_rad_s": rad,
                        "period_s": (2.0 * 3.141592653589793 / rad) if rad else None,
                        "n_expressions": len(exprs2)}
    lo = min(0.55, 1.0 - 0.42 - 0.03)
    hi = max(1.45, 1.0 + 0.42 + 0.03)
    R["emissive_range"] = [round(float(value) * lo, 4), round(float(value) * hi, 4)]
    say("after: %d expressions, breath %.6f rad/s (period %.4f s), emissive range %s"
        % (len(exprs2), rad or 0.0, R["after_state"]["period_s"] or 0.0, R["emissive_range"]))
    say("scalars: %s" % json.dumps(scalars, default=str))
    return 0


try:
    code = run()
    R["done"] = True
    R["exit"] = code
except SystemExit:
    raise
except Exception:
    R["errors"].append(traceback.format_exc())
    say(traceback.format_exc())
    R["done"] = True
    R["exit"] = 1
flush()
say("wrote %s" % OUT)