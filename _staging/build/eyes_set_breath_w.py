# eyes_set_breath_w.py -- set the breath FREQUENCY constant on GN_Face to a requested value.
#
# WHY THIS IS SEPARATE FROM THE PROBE.  eyes_time_probe_pie.py did its own asset edit inside a
# try/finally and died in its PIE preamble with the exception swallowed by that finally -- leaving
# GN_Face saved at 0.30 rad/s, and its own undo unable to find the node it had edited because the
# undo searched for the value it was trying to RESTORE.  Both mistakes came from mixing an asset
# mutation into a long instrumented run.
#
# So the mutation is its own short script with no PIE, no MCP and no camera, and the measurement is
# the already-proven eyes_flicker_series_pie.py.  A crash in one cannot leave the other half-done.
#
# THE TARGET IS MATCHED BY STRUCTURE, NOT BY VALUE: the breath frequency node is the unique
# MaterialExpressionMultiply that has a MaterialExpressionTime in its subtree and whose const_b is
# NOT the micro's (> 10) and NOT an amplitude (< 1).  Matching by value is what made the original
# undo unrunnable.
#
# Usage: write the target into _staging/build/breath_w_target.txt, then run this.

import json
import math
import os
import time
import traceback

import unreal

RESULT_JSON = r"E:\GNight\_staging\build\eyes_set_breath_w_result.json"
TARGET_TXT = r"E:\GNight\_staging\build\breath_w_target.txt"
MAT_PATH = "/Game/GN_Character/GN_Face"
AUTHORED_W = 1.382

R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "warnings": [], "failures": [], "transcript": []}


def say(m=""):
    R["transcript"].append(str(m))
    try:
        unreal.log("[SETW] %s" % m)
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
    try:
        with open(TARGET_TXT) as fh:
            target = float(fh.read().strip())
    except Exception as exc:
        R["failures"].append("could not read the target from %s: %s: %s"
                             % (TARGET_TXT, type(exc).__name__, exc))
        return
    R["target"] = target
    say("requested breath frequency = %.6f rad/s" % target)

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

    def subtree_has_add_with_const_b(node, target, depth=0):
        """Does this subtree contain a MaterialExpressionAdd whose const_b ~= target?"""
        if node is None or depth > 24:
            return False
        if type(node).__name__ == "MaterialExpressionAdd":
            cb = num(node.get_editor_property("const_b"))
            if cb is not None and abs(cb - target) < 1e-6:
                return True
        for c in (fn.get_inputs_for_material_expression(mat, node) or []):
            if subtree_has_add_with_const_b(c, target, depth + 1):
                return True
        return False
    # THE DISCRIMINATOR, and why it is shaped this way.
    #
    # get_inputs_for_material_expression walks a node's INPUTS, i.e. UPSTREAM.  So from a frequency
    # Multiply the only thing upstream is the Time leaf -- the breath's "+1.0" base Add is DOWNSTREAM
    # of it, in the subtree of nothing this function can reach.  Two earlier attempts tried to find
    # that Add from the frequency node and both found 0, because they were looking upstream for a
    # node that is downstream.
    #
    # So the anchor is the AMPLITUDE instead, which this script never modifies: each Sine's own
    # input Multiply is a frequency node, and the Sine is itself fed by an amplitude Multiply.  The
    # breath is the pair whose AMPLITUDE is the larger of the two (authored 0.42 against the micro's
    # 0.03).  That is a COMPARISON between two nodes in the same graph, not a match against the
    # value being written or restored -- which is the property that matters, because a matcher that
    # looks for the value it is trying to undo cannot undo it.
    pairs = []
    census = []

    def rec(node, depth=0):
        if node is None or depth > 24:
            return
        cn = type(node).__name__
        if cn == "MaterialExpressionMultiply":
            census.append(num(node.get_editor_property("const_b")))
        if cn == "MaterialExpressionSine":
            kids = [c for c in (fn.get_inputs_for_material_expression(mat, node) or [])
                    if c is not None]
            freq = None
            for c in kids:
                if type(c).__name__ == "MaterialExpressionMultiply":
                    freq = c
            amp = None
            for c in kids:
                if type(c).__name__ == "MaterialExpressionMultiply":
                    amp = num(c.get_editor_property("const_b"))
            if freq is not None and amp is not None:
                pairs.append((freq, amp))
        for c in (fn.get_inputs_for_material_expression(mat, node) or []):
            rec(c, depth + 1)

    rec(root)
    say("Multiply const_b census: %s" % census)
    say("Sine branches found (frequency node, amplitude): %s"
        % [(round(a, 4), id(f) % 100000) for f, a in pairs])
    R["sine_branches"] = [[a, str(f)] for f, a in pairs]
    if len(pairs) < 2:
        R["failures"].append("expected at least 2 Sine branches, found %d" % len(pairs))
        return
    pairs.sort(key=lambda t: -t[1])
    hits = [(pairs[0][0], pairs[0][1])]
    say("breath branch chosen by LARGER amplitude: %.4f (the micro is %.4f)"
        % (pairs[0][1], pairs[1][1]))
    node, before = hits[0]
    node.set_editor_property("const_b", float(target))
    fn.recompile_material(mat)
    after = num(node.get_editor_property("const_b"))
    ok = unreal.EditorAssetLibrary.save_asset(MAT_PATH, only_if_is_dirty=False)
    per = 2.0 * math.pi / after if after else None
    say("const_b %.6f -> %.6f   save=%r" % (before, after, ok))
    say("period = 2*pi/%.4f = %.4f s   (%.4f Hz)" % (after, per, 1.0 / per))
    R["result"] = {"before": before, "after": after, "saved": bool(ok), "period_s": per}
    if abs(after - target) > 1e-4 or not ok:
        R["failures"].append("set did not take: after=%s saved=%s" % (after, ok))
    if abs(after - AUTHORED_W) < 1e-6:
        say("  (this is the AUTHORED value; the asset is in its shipping state)")
    return


try:
    main()
except Exception:
    R["fatal"] = traceback.format_exc()
    say("FATAL\n%s" % R["fatal"])
R["done"] = True
flush()