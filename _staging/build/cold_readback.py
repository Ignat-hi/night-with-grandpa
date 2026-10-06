# -*- coding: utf-8 -*-
r"""
cold_readback.py -- THE RECEIPT. Read the scratch material in a BRAND NEW editor process.

WHY THIS FILE IS SEPARATE FROM THE WRITER
    The project's own lesson, in the writer's own docstring: "In-process success is not evidence."
    A value read back by the same UObject instance that just wrote it proves only that Python
    assigned a float to a property. It does not prove the value survived serialisation, that the
    package was dirtied, or that a save happened at all. Three separate prior runs in this project
    reported "save_asset -> True" over a byte-identical file with an unchanged mtime.

    So this script is launched by a DIFFERENT process, after the editor has been killed and
    relaunched. Nothing in memory from the write survives.

WHAT COUNTS AS A PASS HERE
    All four must hold, or the round trip is a FAIL and is reported as one:
      R1  the package on disk carries the written float32 (no engine involved in this check)
      R2  the cold process reads ProbeParam back through the expression object
      R3  the cold process reads ProbeParam back through MEL.get_material_default_scalar_parameter_value
      R4  the cold process reads the baked ConstB back, i.e. the amplitude lever survived too
    A None from any getter is recorded as a FAILED READ-BACK, never as "no override present" --
    that conflation is what made the previous lane call an unverifiable method a working one.

GN_Face is read here too, to establish that the control value is STILL 4.0 and that no run in this
lane moved it. Read-only, hashed.
"""

import hashlib
import json
import os
import time
import traceback

import unreal  # noqa: F401

BUILD = r"E:\GNight\_staging\build"
OUT = os.path.join(BUILD, "cold_readback.json")

PROBE_ASSET = "/Game/GNProbe/M_ScalarSetterProbe"
PROBE_OBJ = "/Game/GNProbe/M_ScalarSetterProbe.M_ScalarSetterProbe"
PROBE_DISK = r"E:\GNight\Content\GNProbe\M_ScalarSetterProbe.uasset"
FACE_OBJ = "/Game/GN_Character/GN_Face.GN_Face"
FACE_DISK = r"E:\GNight\Content\GN_Character\GN_Face.uasset"

TARGET_SCALAR = 0.575
TARGET_CONSTB = 0.42

ROWS = []
R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "process": "COLD -- separate editor process from the writer", "errors": [], "warnings": []}
T0 = time.time()
MEL = unreal.MaterialEditingLibrary


def say(m=""):
    ROWS.append(str(m))
    try:
        unreal.log("[COLD] %s" % m)
    except Exception:
        pass


def flush():
    R["transcript"] = ROWS
    R["elapsed_s"] = round(time.time() - T0, 2)
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(R, fh, indent=1, default=str)
    except Exception as exc:
        try:
            say("could not write receipt: %s: %s" % (type(exc).__name__, exc))
        except Exception:
            pass


def sha256_of(p):
    try:
        with open(p, "rb") as fh:
            return {"sha256": hashlib.sha256(fh.read()).hexdigest().upper(),
                    "bytes": os.path.getsize(p),
                    "mtime": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(p)))}
    except Exception as exc:
        return {"error": "%s: %s" % (type(exc).__name__, exc)}


def num(v):
    try:
        return float(v)
    except Exception:
        return None


def find_f32(blob, value):
    pat = bytes(bytearray(int(b) for b in __import__("struct").pack("<f", value)))
    hits, i = [], 0
    while True:
        j = blob.find(pat, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1
    return hits


def close_enough(a, b, tol=1e-5):
    return a is not None and abs(a - b) < tol


def run():
    say("=" * 78)
    say("COLD READ-BACK -- new editor process, no memory carried over")
    say("=" * 78)
    R["scratch_disk"] = sha256_of(PROBE_DISK)
    say("scratch package on disk: %s" % json.dumps(R["scratch_disk"]))

    mat = unreal.load_asset(PROBE_OBJ)
    if mat is None:
        R["fatal"] = "the scratch material did not load COLD -- it was never written, or the save failed"
        say("*** scratch material did NOT load cold ***")
        return 1
    say("loaded %s  class=%s" % (PROBE_OBJ, type(mat).__name__))

    exprs = list(MEL.get_material_expressions(mat) or [])
    say("cold expression count: %d" % len(exprs))
    R["cold_expression_count"] = len(exprs)

    sp = None
    cm = None
    for x in exprs:
        c = type(x).__name__
        if c == "MaterialExpressionScalarParameter":
            sp = x
        elif c == "MaterialExpressionMultiply":
            cm = x
    scalars = {}
    for x in exprs:
        if type(x).__name__ == "MaterialExpressionScalarParameter":
            try:
                scalars[str(x.get_editor_property("parameter_name"))] = num(
                    x.get_editor_property("default_value"))
            except Exception as exc:
                scalars[str(x.get_editor_property("parameter_name"))] = "UNREADABLE %s" % exc
    R["cold_scalars"] = scalars
    say("cold scalar PARAMETERS: %s" % json.dumps(scalars))

    # R2 -- expression route
    r2 = {"value": scalars.get("ProbeParam")}
    r2["pass"] = close_enough(r2["value"], TARGET_SCALAR)
    R["R2_expression_readback"] = r2
    say("")
    say("R2  expression.get_editor_property('default_value') on ProbeParam = %s   -> %s"
        % (r2["value"], "PASS" if r2["pass"] else "FAIL"))

    # R3 -- the sanctioned one-call getter
    try:
        v = num(MEL.get_material_default_scalar_parameter_value(mat, "ProbeParam"))
        r3 = {"value": v, "pass": close_enough(v, TARGET_SCALAR)}
    except Exception as exc:
        r3 = {"value": "THREW %s: %s" % (type(exc).__name__, exc), "pass": False}
    R["R3_mel_getter_readback"] = r3
    say("R3  MEL.get_material_default_scalar_parameter_value(ProbeParam) = %s   -> %s"
        % (r3["value"], "PASS" if r3["pass"] else "FAIL"))

    # R4 -- the baked ConstB: is the breath-amplitude lever writable and durable?
    r4 = {"value": num(cm.get_editor_property("const_b")) if cm is not None else "NO Multiply NODE"}
    r4["pass"] = close_enough(r4["value"], TARGET_CONSTB)
    R["R4_constb_readback"] = r4
    say("R4  baked Multiply.ConstB = %s (target %.6f)   -> %s"
        % (r4["value"], TARGET_CONSTB, "PASS" if r4["pass"] else "FAIL"))

    # R1 -- byte scan, no engine in this path
    r1 = {}
    if "sha256" in R["scratch_disk"]:
        with open(PROBE_DISK, "rb") as fh:
            blob = fh.read()
        hs = find_f32(blob, TARGET_SCALAR)
        hb = find_f32(blob, TARGET_CONSTB)
        h1 = find_f32(blob, 1.0)
        r1 = {"f32_0.575_hits": hs, "f32_0.42_hits": hb, "f32_1.0_hits": len(h1),
              "pass": len(hs) > 0}
        say("")
        say("R1  f32 0.575 in the saved package: %d hit(s) %s" % (len(hs), hs[:8]))
        say("    f32 0.42  in the saved package: %d hit(s) %s" % (len(hb), hb[:8]))
        say("    f32 1.0   (created default)    : %d hit(s)" % len(h1))
    else:
        r1 = {"pass": False, "error": "no package on disk"}
    R["R1_byte_scan"] = r1
    say("R1  -> %s" % ("PASS" if r1.get("pass") else "FAIL"))

    # the control: GN_Face must still read 4.0 and must be byte-identical to HEAD
    say("")
    say("-- CONTROL: GN_Face must be untouched, EyeEmissive still 4.0 --")
    face = unreal.load_asset(FACE_OBJ)
    ctrl = {}
    if face is not None:
        ctrl["mel_getter_EyeEmissive"] = num(
            MEL.get_material_default_scalar_parameter_value(face, "EyeEmissive"))
        fe = list(MEL.get_material_expressions(face) or [])
        ctrl["expression_count"] = len(fe)
        ctrl["scalars"] = {}
        for x in fe:
            if type(x).__name__ == "MaterialExpressionScalarParameter":
                ctrl["scalars"][str(x.get_editor_property("parameter_name"))] = num(
                    x.get_editor_property("default_value"))
    ctrl["disk"] = sha256_of(FACE_DISK)
    ctrl["expected_sha256"] = "9108D87D026D00ADBB53D7D59D4D90E29671246AC6D57AA5DCD21DFE2DE63DDF"
    ctrl["unchanged"] = ctrl["disk"].get("sha256") == ctrl["expected_sha256"]
    ctrl["eye_emissive_still_4"] = ctrl.get("scalars", {}).get("EyeEmissive") == 4.0
    R["control_gn_face"] = ctrl
    say("   EyeEmissive (MEL getter)   = %s" % ctrl.get("mel_getter_EyeEmissive"))
    say("   EyeEmissive (expression)   = %s" % ctrl.get("scalars", {}).get("EyeEmissive"))
    say("   GN_Face sha256             = %s" % ctrl["disk"].get("sha256"))
    say("   GN_Face unchanged vs HEAD  = %s   EyeEmissive still 4.0 = %s"
        % (ctrl["unchanged"], ctrl["eye_emissive_still_4"]))

    checks = [r1.get("pass"), r2["pass"], r3["pass"], r4["pass"]]
    R["round_trip_pass"] = all(bool(c) for c in checks)
    R["checks"] = {"R1_byte_scan": r1.get("pass"), "R2_expression": r2["pass"],
                   "R3_mel_getter": r3["pass"], "R4_constb": r4["pass"],
                   "control_gn_face_unchanged": ctrl["unchanged"]}
    say("")
    say("=" * 78)
    say("COLD ROUND TRIP: %s   (%s)"
        % ("PASS -- all four gates" if R["round_trip_pass"] else "FAIL",
           json.dumps(R["checks"])))
    say("=" * 78)
    return 0 if R["round_trip_pass"] else 2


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