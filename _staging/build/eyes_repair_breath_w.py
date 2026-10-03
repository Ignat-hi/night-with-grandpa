# eyes_repair_breath_w.py -- put BOTH frequency constants on GN_Face back to their authored values,
#                           and prove which node is which before writing either.
#
# THE DAMAGE THIS REPAIRS.  eyes_set_breath_w.py tried to identify the breath frequency node by
# walking upstream and pairing each Sine's input Multiply with "the amplitude".  Its loop read BOTH
# fields off the SAME node, so the recorded "amplitude" was really the frequency: it printed the
# branches as (0.30) and (45.87) and then chose "the larger amplitude", i.e. the MICRO, and wrote
# 1.382 over the micro's 45.87.  So the asset was left with
#     breath frequency 0.30   (probe value, must be 1.382)
#     micro  frequency 1.382  (WRONG, overwrote 45.87)
#
# THE IDENTIFICATION, DONE CORRECTLY.  Walking upstream from the emissive root, the breath branch is
#     amplitudeMultiply -> Sine -> frequencyMultiply -> Time
# so the AMPLITUDE is the Multiply that appears ABOVE a Sine (the Sine's consumer) and the FREQUENCY
# is the Multiply that appears BELOW a Sine (the Sine's input).  Those are two different nodes and
# confusing them is the whole bug.  Two dictionaries are filled during one upstream walk -- one
# keyed by the Sine for its consumer's const_b, one keyed by the Sine for its input Multiply -- and
# the breath is then the Sine whose CONSUMER amplitude is the larger (0.42 against 0.03).
#
# EVERY WRITE IS GATED ON THE OBSERVED STATE.  The script refuses unless it actually sees breath=0.30
# and micro=45.87 first, and it prints both before and both after.  A repair script that trusts its
# own selector is how the previous mistake compounded.
#
# Writes one asset.  BP_Threat is not touched.

import json
import math
import os
import time
import traceback

import unreal

RESULT_JSON = r"E:\GNight\_staging\build\eyes_repair_breath_w_result.json"
MAT_PATH = "/Game/GN_Character/GN_Face"

BREATH_W = 1.382
MICRO_W = 45.87
# What the script REQUIRES to observe before it will write anything.
EXPECT_BREATH_BEFORE = 0.30
EXPECT_MICRO_BEFORE = 1.382
TOL = 0.02

R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "targets": {"breath": BREATH_W, "micro": MICRO_W},
     "warnings": [], "failures": [], "transcript": []}


def say(m=""):
    R["transcript"].append(str(m))
    try:
        unreal.log("[REPAIRW] %s" % m)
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

    def inputs(n):
        return [c for c in (fn.get_inputs_for_material_expression(mat, n) or []) if c is not None]

    # sine id -> (consumer amplitude const_b, input frequency node)
    amp_above = {}
    freq_below = {}

    def rec(node, depth=0):
        if node is None or depth > 24:
            return
        cn = type(node).__name__
        if cn == "MaterialExpressionMultiply":
            mine = num(node.get_editor_property("const_b"))
            for c in inputs(node):
                if type(c).__name__ == "MaterialExpressionSine":
                    # node sits ABOVE a Sine -> node is that branch's AMPLITUDE
                    amp_above[id(c)] = mine
        if cn == "MaterialExpressionSine":
            for c in inputs(node):
                if type(c).__name__ == "MaterialExpressionMultiply":
                    # node sits BELOW a Sine -> the child is that branch's FREQUENCY
                    freq_below[id(node)] = (c, num(c.get_editor_property("const_b")))
        for c in inputs(node):
            rec(c, depth + 1)

    rec(root)
    branches = []
    for sid, (fnode, fw) in freq_below.items():
        branches.append({"sine": sid, "freq_node": fnode, "freq_before": fw,
                         "amp": amp_above.get(sid)})
    say("Sine branches, with the AMPLITUDE read from the node ABOVE the Sine:")
    for b in branches:
        say("   frequency const_b = %-12s   amplitude const_b = %s"
            % (b["freq_before"], b["amp"]))
    R["branches"] = [{"freq_before": b["freq_before"], "amp": b["amp"]} for b in branches]

    usable = [b for b in branches if b["amp"] is not None and b["freq_before"] is not None]
    if len(usable) != 2:
        R["failures"].append("expected 2 identifiable Sine branches, got %d" % len(usable))
        return
    usable.sort(key=lambda b: -b["amp"])
    breath, micro = usable[0], usable[1]
    say("breath = the branch with the LARGER amplitude (%.4f vs %.4f)"
        % (breath["amp"], micro["amp"]))

    # ---- refuse unless reality matches what this repair expects to find -------------------
    if abs(breath["freq_before"] - EXPECT_BREATH_BEFORE) > TOL:
        R["failures"].append("breath frequency reads %s, expected the probe value %s -- refusing "
                             "to write" % (breath["freq_before"], EXPECT_BREATH_BEFORE))
        return
    if abs(micro["freq_before"] - EXPECT_MICRO_BEFORE) > TOL:
        R["failures"].append("micro frequency reads %s, expected %s -- refusing to write"
                             % (micro["freq_before"], EXPECT_MICRO_BEFORE))
        return
    say("observed state matches the expected damaged state; proceeding")

    breath["freq_node"].set_editor_property("const_b", float(BREATH_W))
    micro["freq_node"].set_editor_property("const_b", float(MICRO_W))
    fn.recompile_material(mat)
    ok = unreal.EditorAssetLibrary.save_asset(MAT_PATH, only_if_is_dirty=False)

    b_after = num(breath["freq_node"].get_editor_property("const_b"))
    m_after = num(micro["freq_node"].get_editor_property("const_b"))
    pb = 2.0 * math.pi / b_after if b_after else None
    say("")
    say("breath frequency %.6f -> %.6f   period %.4f s (%.4f Hz)"
        % (breath["freq_before"], b_after, pb, 1.0 / pb))
    say("micro  frequency %.6f -> %.6f   period %.4f s (%.4f Hz)"
        % (micro["freq_before"], m_after, 2.0 * math.pi / m_after, m_after / (2.0 * math.pi)))
    say("save -> %r" % ok)
    R["result"] = {"breath_before": breath["freq_before"], "breath_after": b_after,
                   "micro_before": micro["freq_before"], "micro_after": m_after,
                   "saved": bool(ok), "breath_period_s": pb}
    if abs(b_after - BREATH_W) > 1e-4 or abs(m_after - MICRO_W) > 1e-3 or not ok:
        R["failures"].append("repair did not take: breath=%s micro=%s saved=%s"
                             % (b_after, m_after, ok))

    # ---- independent re-read, from a fresh walk ------------------------------------------
    fn.recompile_material(mat)
    again = {}

    def rec2(node, depth=0):
        if node is None or depth > 24:
            return
        if type(node).__name__ == "MaterialExpressionMultiply":
            again.setdefault("const_b", []).append(num(node.get_editor_property("const_b")))
        for c in (fn.get_inputs_for_material_expression(mat, node) or []):
            rec2(c, depth + 1)

    rec2(root)
    say("post-repair const_b census: %s" % again.get("const_b"))
    R["post_census"] = again.get("const_b")
    expect = sorted([1.0, 1.0, 0.42, BREATH_W, 0.03, MICRO_W], key=lambda v: round(v, 3))
    got = sorted([v for v in (again.get("const_b") or []) if v is not None],
                 key=lambda v: round(v, 3))
    R["census_matches_expected"] = ([round(v, 3) for v in got]
                                   == [round(v, 3) for v in expect])
    say("census matches the authored graph: %s" % R["census_matches_expected"])
    if not R["census_matches_expected"]:
        R["failures"].append("post-repair census %s != expected %s" % (got, expect))


try:
    main()
except Exception:
    R["fatal"] = traceback.format_exc()
    say("FATAL\n%s" % R["fatal"])
R["done"] = True
flush()