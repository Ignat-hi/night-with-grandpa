# -*- coding: utf-8 -*-
r"""
pin_state_probe.py -- is each ConstB in GN_Face's emissive chain LIVE or dead text?

WHY THIS IS A SEPARATE LAUNCH
    get_inputs_for_material_expression (MaterialEditingLibrary.h:337) is a different native call
    from get_material_expressions (:141) and get_editor_property. The pin-NAME APIs at :325 and
    :333 are already documented in this project as native-crashing UnrealEditor-MaterialEditor.dll
    (eyes_probe_time_wiring.py:21-25), and an earlier revision of the census that inlined this walk
    took the editor down with it at 19:39 -- dying mid MAP LOAD of L_ParkNight with no Python
    traceback and no receipt. So this probe writes its receipt after EVERY node: a crash still
    leaves a partial result naming the node that killed it, which is more useful than nothing.

THE QUESTION
    A MaterialExpressionMultiply only consults ConstB when pin B is UNCONNECTED. Multiply_4 and
    Multiply_5 both carry ConstB = 1.0. If either has B wired, that 1.0 is never read -- it is dead
    text in the package, and a value census alone would list it as a live gain. Deciding liveness
    from values alone is exactly the mistake that made the clamp look live in an earlier revision.

READ-ONLY. Touches no asset, saves nothing, exits.
"""

import json
import os
import time
import traceback

import unreal  # noqa: F401

OUT = r"E:\GNight\_staging\build\pin_state.json"
FACE = "/Game/GN_Character/GN_Face.GN_Face"
MEL = unreal.MaterialEditingLibrary

ROWS = []
R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "material": FACE, "mode": "READ-ONLY", "errors": [], "nodes": {}}
NPINS = {"MaterialExpressionMultiply": 2, "MaterialExpressionAdd": 2, "MaterialExpressionClamp": 3,
         "MaterialExpressionLinearInterpolate": 3}


def say(m=""):
    ROWS.append(str(m))
    try:
        unreal.log("[PINS] %s" % m)
    except Exception:
        pass


def flush():
    R["transcript"] = ROWS
    try:
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(R, fh, indent=1, default=str)
    except Exception:
        pass


def cls_of(n):
    try:
        return type(n).__name__
    except Exception:
        return "unknown"


def main():
    face = unreal.load_asset(FACE)
    if face is None:
        R["fatal"] = "GN_Face did not load"
        return 1
    exprs = list(MEL.get_material_expressions(face) or [])
    say("GN_Face: %d expressions" % len(exprs))
    flush()

    interesting = []
    for x in exprs:
        cn = cls_of(x)
        if cn not in NPINS:
            continue
        short = str(x.get_path_name()).rsplit(":", 1)[-1]
        rec = {"class": cn, "n_pins": NPINS[cn]}
        for p in ("const_a", "const_b"):
            try:
                rec[p] = float(x.get_editor_property(p))
            except Exception:
                rec[p] = None
        # THE call under test. Flush before it so a crash names the node.
        flush()
        try:
            kids = list(MEL.get_inputs_for_material_expression(face, x) or [])
            # MEASURED CORRECTION, 2026-10-04. The first version of this probe treated
            # len(kids) as "number of CONNECTED inputs" and concluded that every ConstB in the
            # material was dead -- which implies the breath chain is inert, the exact opposite of
            # the measured truth. The array is PIN-SIZED, not connected-sized: it came back
            # ['MaterialExpressionTime', 'NoneType'] for a 2-pin Multiply, i.e. one slot per pin
            # with a null in the unwired one. So the connected count is the number of NON-NULL
            # entries, and a ConstB is live only when its own slot is null.
            rec["n_connected"] = len(kids)
            rec["feeds"] = [cls_of(c) for c in kids]
            rec["n_non_null"] = len([c for c in kids if c is not None])
            rec["null_slots"] = [i for i, c in enumerate(kids) if c is None]
        except Exception as exc:
            rec["raised"] = "%s: %s" % (type(exc).__name__, exc)
            rec["n_connected"] = None
            rec["n_non_null"] = None
            rec["feeds"] = None
        if rec["n_non_null"] is not None:
            rec["const_a_LIVE"] = rec["n_non_null"] < 1
            rec["const_b_LIVE"] = rec["n_non_null"] < 2
        R["nodes"][short] = rec
        interesting.append(short)
        say("%-34s %-38s pins=%s arr=%s NONNULL=%s feeds=%s constA_LIVE=%s constB_LIVE=%s a=%s b=%s"
            % (short, cn, rec["n_pins"], rec.get("n_connected"), rec.get("n_non_null"),
               rec.get("feeds"), rec.get("const_a_LIVE"), rec.get("const_b_LIVE"),
               rec.get("const_a"), rec.get("const_b")))
        flush()

    say("")
    say("-- SUMMARY --")
    live_amp = []
    for k, v in R["nodes"].items():
        if v["class"] != "MaterialExpressionMultiply" or not v.get("const_b_LIVE"):
            continue
        b = v.get("const_b")
        if b is not None and 0.0 < abs(b) < 0.999:
            live_amp.append((k, b))
    for k, b in sorted(live_amp, key=lambda t: -abs(t[1])):
        say("   LIVE amplitude %-34s = %s   <-- sets the crest" % (k, b))
    dead = [k for k, v in R["nodes"].items()
            if v["class"] in ("MaterialExpressionMultiply", "MaterialExpressionAdd",
                              "MaterialExpressionLinearInterpolate")
            and v.get("const_b_LIVE") is False]
    for k in sorted(dead):
        say("   DEAD ConstB   %-34s = %s  (its pin is wired; the constant is never read)"
            % (k, R["nodes"][k].get("const_b")))
    offs = [v.get("const_b") for k, v in R["nodes"].items()
            if v["class"] == "MaterialExpressionAdd" and v.get("const_b_LIVE")]
    R["live_amplitudes"] = sorted([b for _, b in live_amp], key=lambda x: -abs(x))
    R["live_offsets"] = offs
    R["dead_constb_nodes"] = sorted(dead)
    crest = (max(offs) if offs else 0.0) + sum(abs(b) for _, b in live_amp)
    trough = (max(offs) if offs else 0.0) - sum(abs(b) for _, b in live_amp)
    R["crest_from_connectivity"] = round(crest, 6)
    R["trough_from_connectivity"] = round(trough, 6)
    say("")
    say("crest  = %s + sum(%s) = %.4f" % (max(offs) if offs else 0.0,
                                          [round(b, 4) for _, b in live_amp], crest))
    say("trough = %s - sum(%s) = %.4f" % (max(offs) if offs else 0.0,
                                          [round(b, 4) for _, b in live_amp], trough))
    say("clamp window [FlickerMin, FlickerMax] = [0.550000011920929, 1.4500000476837158]")
    say("=> clamp is INERT (never clips): %s"
        % (abs(0.550000011920929 - trough) < 0.005 and abs(1.4500000476837158 - crest) < 0.005))
    return 0


try:
    code = main()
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