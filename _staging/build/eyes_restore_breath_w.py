# eyes_restore_breath_w.py -- put the breath frequency constant back to the authored 1.382 rad/s.
#
# WHY THIS FILE EXISTS.  eyes_time_probe_pie.py retuned the breath to 0.30 rad/s and saved, then
# died before its probe series.  Its restore step FAILED for a self-inflicted reason: the finder
# searched for a Multiply whose const_b equals the AUTHORED value, and after the retune no such
# node existed -- so the very function meant to undo the edit could no longer find the node it had
# edited.  The asset was left at 0.30 rad/s, a 20.94 s breath, which is not what was authored.
#
# So the restore is a separate, minimal script whose matcher takes the value to look for as an
# ARGUMENT rather than hardcoding the target.  That is the whole fix: an undo routine must be able
# to find what it changed without assuming the change has already been undone.
#
# The match is unambiguous: GN_Face contains exactly one Multiply whose subtree contains a
# MaterialExpressionTime and whose const_b is near 0.30.  The other Multiplies are the micro
# frequency 45.87, the two amplitudes 0.42 and 0.03, and the texture/parameter multiplies at 1.0.
#
# READ-ONLY except for the single property it must repair.  Writes one receipt.  Does not touch
# BP_Threat.

import json
import math
import os
import sys
import time
import traceback

import unreal

RESULT_JSON = r"E:\GNight\_staging\build\eyes_restore_breath_w_result.json"
MAT_PATH = "/Game/GN_Character/GN_Face"
WANT = 0.30          # the probe value to find
RESTORE = 1.382      # the authored value
TOL = 0.02

R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "want": WANT, "restore": RESTORE, "warnings": [], "failures": [], "transcript": []}


def say(m=""):
    R["transcript"].append(str(m))
    try:
        unreal.log("[RESTOREW] %s" % m)
    except Exception:
        pass


def flush():
    try:
        with open(RESULT_JSON, "w") as fh:
            json.dump(R, fh, indent=1, default=str)
    except Exception:
        pass


def num(v, d=None):
    try:
        return float(v)
    except Exception:
        return d


def main():
    fn = getattr(unreal, "MaterialEditingLibrary", None)
    if fn is None:
        R["failures"].append("MaterialEditingLibrary not exposed")
        return
    mat = unreal.load_asset(MAT_PATH)
    if mat is None:
        R["failures"].append("could not load %s" % MAT_PATH)
        return

    MP = getattr(unreal, "MaterialProperty")
    root = fn.get_material_property_input_node(mat, getattr(MP, "MP_EMISSIVE_COLOR"))
    if root is None:
        R["failures"].append("MP_EMISSIVE_COLOR is unconnected")
        return

    def subtree_has_time(node, depth=0):
        if node is None or depth > 24:
            return False
        if type(node).__name__ == "MaterialExpressionTime":
            return True
        for c in (fn.get_inputs_for_material_expression(mat, node) or []):
            if subtree_has_time(c, depth + 1):
                return True
        return False

    hits, seen = [], []

    def rec(node, depth=0):
        if node is None or depth > 24:
            return
        cn = type(node).__name__
        if cn == "MaterialExpressionMultiply":
            cb = num(node.get_editor_property("const_b"))
            seen.append(cb)
            if cb is not None and abs(cb - WANT) < TOL and subtree_has_time(node):
                hits.append((node, cb))
        for c in (fn.get_inputs_for_material_expression(mat, node) or []):
            rec(c, depth + 1)

    rec(root)
    say("all Multiply const_b seen in the emissive chain: %s" % seen)
    say("nodes matching const_b ~= %.2f with a Time in the subtree: %d"
        % (WANT, len(hits)))
    R["all_const_b"] = seen
    if len(hits) != 1:
        R["failures"].append("expected exactly 1 match at const_b~%.2f, found %d -- refusing to "
                             "guess which node to rewrite" % (WANT, len(hits)))
        return
    node, before = hits[0]
    node.set_editor_property("const_b", float(RESTORE))
    fn.recompile_material(mat)
    after = num(node.get_editor_property("const_b"))
    ok = unreal.EditorAssetLibrary.save_asset(MAT_PATH, only_if_is_dirty=False)
    period = 2.0 * math.pi / after if after else None
    say("const_b %.6f -> %.6f   save=%r" % (before, after, ok))
    say("breath period = 2*pi/%.4f = %.4f s  (%.4f Hz)" % (after, period, 1.0 / period))
    R["result"] = {"before": before, "after": after, "saved": bool(ok), "period_s": period}
    if abs(after - RESTORE) > 1e-4 or not ok:
        R["failures"].append("restore did not take: after=%s saved=%s" % (after, ok))


try:
    main()
except Exception:
    R["fatal"] = traceback.format_exc()
    say("FATAL\n%s" % R["fatal"])
R["done"] = True
flush()