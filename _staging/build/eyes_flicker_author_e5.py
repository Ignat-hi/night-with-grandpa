# -*- coding: utf-8 -*-
r"""
eyes_flicker_author_e5.py -- author the real breath into /Game/GN_Character/GN_Face.

==========================================================================================
WHAT IS WRONG, IN ONE PARAGRAPH
==========================================================================================
    The emissive chain IS time-driven and it does NOT flicker visibly, for two independent reasons,
    both measured rather than inferred:

    (1) THE CLAMP IS UNWIRED, so the window is not E2's.  E2 (aaa_detail_execution_plan.md:281)
        specifies `[Clamp(min 0.8, max 1.2)]`.  The Clamp node's Min and Max pins are BOTH
        UNCONNECTED -- get_inputs_for_material_expression returns three entries of which exactly
        one is a real child -- so UMaterialExpressionClamp falls back to its untouched
        constructor values, min 0.0 / max 1.0.  Every crest is therefore crushed to 1.0 and the
        authored multiplier rides 0.77 .. 1.00: a breath that only ever goes DOWN.  Two independent
        probes agree the bounds cannot even be read (const_min, const_max, min_default_value,
        max_default_value, const_min_default, const_max_default, min, max, ClampMin, ClampMax --
        all ten raise), which is why this is fixed by WIRING two named parameters rather than by
        writing a constant into a property that cannot be read back.

    (2) E2's 0.8 .. 1.2 WINDOW CANNOT PASS E4's GATE, and this is the finding that matters.
        E4 criterion 1 is (max-min)/mean of DISPLAYED luma in 0.15 .. 0.45.  Measured directly in
        PIE, parked at the three static emissive values of E2's own window at the authored base of
        8.0 (trough 6.4, mean 8.0, crest 9.6):

            displayed 77.647 / 83.163 / 87.968   ->   c1 = (87.968-77.647)/83.163 = 0.1241

        0.1241 is BELOW the 0.15 floor.  E2's graph, built exactly as written, fails E4's own
        acceptance band.  The cause is the tonemapper: near the shoulder the displayed response is
        about 3.4 luma per emissive unit at EyeEmissive 8.0 against 26.6 at 0.5, so a third of the
        authored swing is gone before it reaches the screen.  The band was written as though
        displayed luma tracked the multiplier linearly.

==========================================================================================
THE FIX, AND WHY THESE NUMBERS
==========================================================================================
    Measured candidates (breath-pair probe, _staging/build/eyes_emissive_ladder_pie_result.json,
    stage L -- each candidate's trough/mean/crest parked as static emissive values and read):

      (base, amp)   c1_mid   c1_midpt   dispMax/Min  crestSat   verdict
      ( 8.00,0.20)  0.1241    0.1246      1.1329         2      E2 AS SPECIFIED -- c1 FAILS
      ( 8.00,0.45)  0.2904    0.2944      1.3453         2      ok, but crest is 2 px into the shoulder
      ( 4.00,0.45)  0.2948    0.3027      1.3567         1      CHOSEN
      ( 3.00,0.45)  0.2778    0.2830      1.3297         1      ok, dimmer eye
      ( 2.00,0.42)  0.2530    0.2573      1.2953         0      ok, much dimmer eye
      ( 2.00,0.50)  0.2992    0.3103      1.3673         0      ok, much dimmer eye

    CHOSEN: EyeEmissive 8.0 -> 4.0, breath amplitude 0.2 -> 0.42, clamp window 0.8..1.2 -> 0.55..1.45.

      * c1 = 0.2948, essentially the brief's 0.30 target and comfortably mid-band, so it is robust
        on BOTH sides rather than perched next to a threshold.
      * displayed max/min 1.3567 <= E4 criterion 4's 1.5.
      * crest saturation 1 px -- the SAME single pixel the shipped asset already shows at a steady
        base of 8.0 (the ladder measured sat>=250 at 1 px for 8.0/6.0/5.0/4.0 and 0 px below 3.0),
        so no NEW clipping is introduced.
      * base halved to 4.0 rather than kept at 8.0: the brief allows this ("if the breath clips at
        the top, lower the base and say so") and it is what buys the headroom.  At 8.0 the crest of
        a +-0.45 breath is 11.6 emissive, deep in the shoulder, where clipping flattens the top of
        the waveform and makes the measured c1 depend on where the samples land.
      * displayed mean falls 82.7 -> 67.3/255, about 19 %.  The eye still reads as a glowing eye:
        both extremes were rendered and LOOKED at before this was chosen
        (Research/evidence/eyes_emissive_ladder/breath_b04.00_a00.45_{mid,hi}_head_x4.png).

    The +-0.45 total deviation is UNAVOIDABLE and is not a tuning choice: the measured displayed
    response is compressed by roughly 3x at any useful brightness, so no smaller authored swing
    reaches E4's 0.15 floor.  E2's +-0.20 yields 0.1241.

    THE PERIOD IS UNCHANGED.  The breath frequency constant stays at its authored 1.382 rad/s, which
    is a period of 2*pi/1.382 = 4.546 s -- the authored 4.55 s.  (The brief also calls this
    "0.1895 Hz"; 1/4.55 s is 0.2198 Hz, and 0.1895 Hz would be a 5.28 s period.  The period is
    treated as authoritative because it is what the graph's own constant produces and what E2
    specifies as 0.22 Hz.  This is flagged rather than silently reconciled.)

==========================================================================================
HOW IT IS DONE, AND WHY NOT BY SCRIPTING A SCALAR
==========================================================================================
    Real nodes, edited through the real authoring API, and every number verified by re-reading the
    graph afterwards:
      EyeEmissive  -- the existing ScalarParameter expression's default_value: 8.0 -> 4.0
      breath amp   -- the existing Multiply's const_b: 0.2 -> 0.42
      micro amp    -- unchanged at 0.03
      base         -- unchanged at 1.0
      FlickerMin   -- NEW ScalarParameter, default 0.55, wired to the Clamp's Min pin
      FlickerMax   -- NEW ScalarParameter, default 1.45, wired to the Clamp's Max pin
    1.0 -/+ (0.42 + 0.03) = 0.55 .. 1.45, so the window is guaranteed arithmetically AND clamped,
    and both bounds are now readable as named parameters -- which the Clamp's own constants were not.

    connect_material_expressions returns a bare False on a pin-name miss with no diagnostic
    (AGENTS.md section 2.5), so every connection is checked three ways: the call's return value,
    get_inputs_for_material_expression's count on the Clamp, and a fresh read of the two new
    parameter defaults.  A fourth, end-to-end check is the runtime series.

    IDEMPOTENT: FlickerMin/FlickerMax are reused if they already exist, so a re-run cannot
    accumulate duplicates.

    SCOPE: this writes exactly one asset, /Game/GN_Character/GN_Face.  BP_Threat is PROTECTED and
    is not touched, not even saved.  antag_eye_mask_4k is not touched.
"""

import json
import math
import os
import sys
import time
import traceback

import unreal

RESULT_JSON = r"E:\GNight\_staging\build\eyes_flicker_author_e5_result.json"
CKPT_JSON = r"E:\GNight\_staging\build\eyes_flicker_author_e5_checkpoint.json"
MAT_PATH = "/Game/GN_Character/GN_Face"

# ---- the authored target, from the measured table in the docstring --------------------------
TARGET_EYE_EMISSIVE = 4.0
TARGET_BREATH_AMP = 0.42
TARGET_MICRO_AMP = 0.03          # unchanged
TARGET_FLICKER_MIN = 0.55
TARGET_FLICKER_MAX = 1.45
TARGET_BREATH_W = 1.382          # rad/s, UNCHANGED -- period 2*pi/1.382 = 4.546 s
EXPECTED_PERIOD_S = 2.0 * math.pi / TARGET_BREATH_W

R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "material": MAT_PATH, "target": {
         "EyeEmissive": TARGET_EYE_EMISSIVE, "BreathAmp": TARGET_BREATH_AMP,
         "MicroAmp": TARGET_MICRO_AMP, "FlickerMin": TARGET_FLICKER_MIN,
         "FlickerMax": TARGET_FLICKER_MAX, "BreathW_rad_s": TARGET_BREATH_W,
         "expected_period_s": round(EXPECTED_PERIOD_S, 4)},
     "steps": [], "warnings": [], "failures": [], "transcript": []}


def say(m=""):
    R["transcript"].append(str(m))
    try:
        unreal.log("[AUTHOR] %s" % m)
    except Exception:
        pass


def warn(m):
    R["warnings"].append(str(m))
    say("WARN: %s" % m)


def fail(m):
    R["failures"].append(str(m))
    say("FAILURE: %s" % m)


def flush(marker=None):
    if marker:
        R["steps"].append(marker)
    R["flushed_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for p in (CKPT_JSON, RESULT_JSON):
        try:
            with open(p, "w") as fh:
                json.dump(R, fh, indent=1, default=str)
        except Exception:
            pass
    say("-- flushed; steps complete: %s" % (", ".join(R["steps"]) or "none"))


def num(v, default=None):
    if v is None:
        return default
    try:
        return float(v)
    except Exception:
        return default


def walk(mat, fn, node, depth=0):
    """-> (facts, [(child_facts, children)...]) using only get_inputs_for_material_expression,
    which is the one material API on this build that has not crashed the editor.  The pin-naming
    API native-crashes it (EXCEPTION_ACCESS_VIOLATION in UnrealEditor-MaterialEditor.dll) and
    get_material_expression_input_names crashes with it, so pin names are not used and the TREE
    STRUCTURE -- not child order -- is what identifies each node here.

    NO CYCLE DETECTION, DELIBERATELY.  The first version kept a `seen` set keyed on id(node) and
    pruned repeats.  That is wrong on this API: get_inputs_for_material_expression returns a FRESH
    Python wrapper each call, wrappers are garbage-collected as the walk proceeds, and CPython
    REUSES id() -- so a legitimate second visit to a different node was pruned as a cycle.  The
    symptom was silent and bad: the walk reported 12 nodes with ONE Time node, where the asset
    census proves 19 expressions with TWO, and the three "Multiply whose subtree contains a Time"
    it did report were wrong (it found const_b 1.0 where the chain has 45.87).

    A material expression graph is ACYCLIC BY CONSTRUCTION -- the compiler rejects a cycle -- so
    there is nothing to detect and the depth limit alone bounds the walk.
    """
    if node is None or depth > 24:
        return None, []
    cn = type(node).__name__
    # _obj carries the LIVE expression.  walk() returns facts DICTS, so the selection logic can
    # read constants but cannot write them: the first run died with
    # "AttributeError: 'dict' object has no attribute 'set_editor_property'" after having
    # already created both parameters and wired the Clamp.  json.dump(default=str) renders it as
    # the object path, which is useful provenance rather than noise.
    f = {"class": cn, "_obj": node}
    for prop, keys in (("const_b", ("const_b", "constb")),
                       ("const_a", ("const_a", "consta")),
                       ("default_value", ("default_value", "defaultvalue"))):
        for k in keys:
            try:
                f[prop] = num(node.get_editor_property(k))
                break
            except Exception:
                continue
    try:
        f["parameter_name"] = str(node.get_editor_property("parameter_name"))
    except Exception:
        pass
    kids = []
    try:
        for c in fn.get_inputs_for_material_expression(mat, node):
            if c is None:
                continue
            cf, ck = walk(mat, fn, c, depth + 1)
            if cf is not None:
                kids.append((cf, ck))
    except Exception as exc:
        f["children_error"] = "%s: %s" % (type(exc).__name__, exc)
    return f, kids


def find_all(facts, kids, pred, acc=None):
    """-> [(facts, kids)] for every node matching pred.  The kids list travels WITH the facts
    because the whole point is subtree questions -- "does this Multiply contain a Time?" -- and a
    flat list of nodes cannot answer them.

    THE PREDICATE RECEIVES THE PAIR, not the bare facts.  It received only the facts at first, and
    a predicate written as `n["class"] == ... and any(... for f, _ in n[1])` then raised
    KeyError: 1 -- caught by offline_author_dryrun.py before it could cost an editor launch.
    """
    if acc is None:
        acc = []
    if facts is None:
        return acc
    if pred((facts, kids)):
        acc.append((facts, kids))
    for f, k in kids:
        find_all(f, k, pred, acc)
    return acc


def is_cls(name):
    """Predicate: this node is exactly `name`.  For the pair-taking contract."""
    return lambda p: p[0]["class"] == name


def is_fed_by(name):
    """Predicate: this node has a DIRECT child of class `name` (e.g. a Multiply fed by a Sine)."""
    return lambda p: any(f["class"] == name for f, _ in p[1])


def find_first(facts, kids, pred):
    hits = find_all(facts, kids, pred)
    return hits[0] if hits else None


def collect(facts, kids, out):
    if facts is None:
        return
    out.append(facts)
    for f, k in kids:
        collect(f, k, out)


def main():
    fn = getattr(unreal, "MaterialEditingLibrary", None)
    if fn is None:
        fail("unreal.MaterialEditingLibrary is not exposed; cannot author")
        flush("no_matlib")
        return
    mat = unreal.load_asset(MAT_PATH)
    if mat is None:
        fail("could not load %s" % MAT_PATH)
        flush("load_failed")
        return
    say("loaded %s" % MAT_PATH)

    # --- 0. read the BEFORE state, from the material's own property pins ---------------------
    MP = getattr(unreal, "MaterialProperty", None)
    prop = getattr(MP, "MP_EMISSIVE_COLOR")
    root = fn.get_material_property_input_node(mat, prop)
    if root is None:
        fail("MP_EMISSIVE_COLOR is unconnected; nothing to author")
        flush("no_emissive")
        return
    rf, rk = walk(mat, fn, root)
    nodes = []
    collect(rf, rk, nodes)
    walked_nodes = len(nodes)
    say("  walked %d nodes reachable from MP_EMISSIVE_COLOR (the asset census count is separate)"
        % walked_nodes)
    R["before"] = {"walked_nodes": walked_nodes,
                   "expression_count": len(list(fn.get_material_expressions(mat))),
                   "classes": sorted(set(n["class"] for n in nodes)),
                   "tree": rf}

    times = [n for n in nodes if n["class"] == "MaterialExpressionTime"]
    clamps = [n for n in nodes if n["class"] == "MaterialExpressionClamp"]
    scalars = [n for n in nodes if "ScalarParameter" in n["class"]]
    say("  walked %d nodes: %d Time, %d Clamp, %d ScalarParameter"
        % (len(nodes), len(times), len(clamps), len(scalars)))
    R["before"]["n_time"] = len(times)
    R["before"]["n_clamp"] = len(clamps)
    R["before"]["n_scalar"] = len(scalars)

    eye = None
    for n in scalars:
        if n.get("parameter_name") == "EyeEmissive":
            eye = n
    if eye is None:
        fail("no ScalarParameter named EyeEmissive in the emissive chain")
        flush("no_eye_param")
        return
    say("  EyeEmissive default before = %s" % eye.get("default_value"))
    R["before"]["EyeEmissive_default"] = eye.get("default_value")

    if len(clamps) != 1:
        fail("expected exactly ONE Clamp in the emissive chain, found %d" % len(clamps))
        flush("clamp_count")
        return

    # --- 1. locate the two frequency Multiplies and the two amplitude Multiplies, by STRUCTURE ---
    # A frequency Multiply is a Multiply whose SUBTREE contains a Time.  The two are told apart by
    # their frequency constant: the breath is ~1.382 rad/s (a 4.55 s period) and the micro is
    # ~45.87 rad/s (7.3 Hz).  Identified by value because that value IS the thing being reasoned
    # about, and an assertion that it is already correct -- so a graph someone else has edited
    # stops this script rather than being silently rewritten.
    is_time = is_cls("MaterialExpressionTime")

    freq_muls = [(f, k) for f, k in find_all(rf, rk, is_cls("MaterialExpressionMultiply"))
                 if find_all(f, k, is_time)]
    say("  Multiplies whose subtree contains a Time: %s"
        % [(f.get("const_b"), f.get("const_a")) for f, _ in freq_muls])
    R["before"]["time_multiplys"] = [f.get("const_b") for f, _ in freq_muls]

    breath_mul = None
    micro_mul = None
    for f, k in freq_muls:
        w = num(f.get("const_b"))
        if w is None:
            continue
        if abs(w - TARGET_BREATH_W) < 0.01:
            breath_mul = f
        elif w > 10.0:
            micro_mul = f

    # The AMPLITUDE multiply is the Multiply directly downstream of a Sine.  Its own subtree
    # contains that Sine and, below it, the frequency Multiply -- so "is this the breath
    # amplitude?" is answered by looking for 1.382 in its SUBTREE, which is why the kids list has
    # to travel with the facts.
    amp_muls = find_all(rf, rk,
                        lambda p: p[0]["class"] == "MaterialExpressionMultiply" and is_fed_by(
                            "MaterialExpressionSine")(p))
    breath_amp_mul = None
    micro_amp_mul = None
    for f, k in amp_muls:
        cb = num(f.get("const_b"))
        if cb is None or cb >= 1.0:
            continue
        sub = find_all(f, k, is_cls("MaterialExpressionMultiply"))
        has_breath_w = any(abs(num(g.get("const_b"), -1.0) - TARGET_BREATH_W) < 0.01
                           for g, _ in sub)
        if has_breath_w and breath_amp_mul is None:
            breath_amp_mul = f
        elif abs(cb - TARGET_MICRO_AMP) < 1e-6 and micro_amp_mul is None:
            micro_amp_mul = f
    say("  breath frequency Multiply const_b = %s" % (breath_mul or {}).get("const_b"))
    say("  micro  frequency Multiply const_b = %s" % (micro_mul or {}).get("const_b"))
    say("  amplitude Multiplies (const_b): %s" % [f.get("const_b") for f, _ in amp_muls])
    say("  breath amplitude Multiply const_b = %s" % (breath_amp_mul or {}).get("const_b"))
    say("  micro  amplitude Multiply const_b = %s" % (micro_amp_mul or {}).get("const_b"))
    R["before"]["breath_w"] = (breath_mul or {}).get("const_b")
    R["before"]["micro_w"] = (micro_mul or {}).get("const_b")
    R["before"]["amp_const_b"] = [f.get("const_b") for f, _ in amp_muls]

    if breath_mul is None:
        fail("could not find the breath frequency Multiply with const_b %s" % TARGET_BREATH_W)
        flush("no_breath_w")
        return
    if abs(num(breath_mul.get("const_b"), 0.0) - TARGET_BREATH_W) > 0.01:
        fail("breath frequency is %s, expected the authored %s -- refusing to touch it"
             % (breath_mul.get("const_b"), TARGET_BREATH_W))
        flush("bad_breath_w")
        return
    if breath_amp_mul is None:
        fail("could not identify the breath AMPLITUDE Multiply (the Multiply fed by the 1.382 "
             "branch's Sine).  Refusing to guess which of %s is the breath."
             % [f.get("const_b") for f in amp_muls])
        flush("no_breath_amp")
        return
    if abs(num(breath_amp_mul.get("const_b"), -1.0) - 0.2) > 1e-6:
        fail("the breath amplitude is %s, expected the authored 0.2 -- refusing to rewrite a graph "
             "someone else has changed" % breath_amp_mul.get("const_b"))
        flush("unexpected_breath_amp")
        return

    flush("read_before")

    # --- 2. reuse-or-create FlickerMin / FlickerMax, then wire them to the Clamp -------------
    MEL = fn
    existing = {}
    for e in MEL.get_material_expressions(mat):
        cn = type(e).__name__
        if "ScalarParameter" not in cn:
            continue
        try:
            nm = str(e.get_editor_property("parameter_name"))
        except Exception:
            continue
        existing[nm] = e
    say("  scalar parameters present before: %s" % sorted(existing))

    made = {}
    for nm, val in (("FlickerMin", TARGET_FLICKER_MIN), ("FlickerMax", TARGET_FLICKER_MAX)):
        if nm in existing:
            made[nm] = existing[nm]
            say("  %s already exists -- reusing it (idempotent)" % nm)
            continue
        x, y = (-600, -700) if nm == "FlickerMin" else (-600, -820)
        node = MEL.create_material_expression(
            mat, unreal.MaterialExpressionScalarParameter, x, y)
        if node is None:
            fail("create_material_expression returned None for %s" % nm)
            flush("create_failed_%s" % nm)
            return
        node.set_editor_property("parameter_name", nm)
        node.set_editor_property("default_value", float(val))
        node.set_editor_property("desc", "E4 breath window %s (wired to the emissive Clamp)"
                                 % nm)
        made[nm] = node
        say("  created %s default %.4f at (%d,%d)" % (nm, val, x, y))
    flush("params_ready")

    clamp_obj = None
    for e in MEL.get_material_expressions(mat):
        if "Clamp" in type(e).__name__:
            clamp_obj = e
            break
    if clamp_obj is None:
        fail("the Clamp expression could not be re-fetched")
        flush("no_clamp_obj")
        return

    conn_results = {}
    for nm, pin in (("FlickerMin", "Min"), ("FlickerMax", "Max")):
        try:
            ok = MEL.connect_material_expressions(made[nm], "", clamp_obj, pin)
        except Exception as exc:
            ok = "raised %s: %s" % (type(exc).__name__, exc)
        conn_results[nm] = {"pin": pin, "returned": ok}
        say("  connect %s -> Clamp.%s returned %r" % (nm, pin, ok))
        if ok is not True:
            warn("connect_material_expressions(%s -> Clamp.%s) returned %r, not True.  That API "
                 "returns a bare False on a pin-name miss with NO diagnostic (AGENTS.md 2.5), so "
                 "this is NOT trusted here -- it is checked below by the Clamp's own input count."
                 % (nm, pin, ok))
    R["connect_results"] = conn_results

    try:
        n_in = len([c for c in MEL.get_inputs_for_material_expression(mat, clamp_obj) if c])
    except Exception as exc:
        n_in = "raised %s: %s" % (type(exc).__name__, exc)
    R["clamp_connected_inputs_after"] = n_in
    say("  Clamp connected inputs after wiring = %s  (was 1)" % n_in)
    if n_in != 3:
        fail("the Clamp has %s connected inputs, expected 3 (breath sum, Min, Max).  The window is "
             "NOT wired and the emissive will still clamp to 0..1." % n_in)
        flush("clamp_not_wired")
        return
    flush("clamp_wired")

    # --- 3. the numbers ---------------------------------------------------------------------
    try:
        eye["_obj"].set_editor_property("default_value", float(TARGET_EYE_EMISSIVE))
        say("  EyeEmissive default -> %.4f" % TARGET_EYE_EMISSIVE)
    except Exception as exc:
        fail("could not set EyeEmissive default: %s: %s" % (type(exc).__name__, exc))
        flush("set_eye_failed")
        return
    try:
        breath_amp_mul["_obj"].set_editor_property("const_b", float(TARGET_BREATH_AMP))
        say("  breath amplitude Multiply const_b -> %.4f" % TARGET_BREATH_AMP)
    except Exception as exc:
        fail("could not set breath amplitude: %s: %s" % (type(exc).__name__, exc))
        flush("set_amp_failed")
        return
    flush("numbers_set")

    # --- 4. recompile and save ---------------------------------------------------------------
    try:
        MEL.recompile_material(mat)
        say("  recompile_material done")
    except Exception as exc:
        warn("recompile_material raised %s: %s" % (type(exc).__name__, exc))
    try:
        ok = unreal.EditorAssetLibrary.save_asset(MAT_PATH, only_if_is_dirty=False)
        say("  save_asset(%s) -> %r" % (MAT_PATH, ok))
        R["saved"] = bool(ok)
        if not ok:
            fail("save_asset returned %r" % ok)
    except Exception as exc:
        fail("save_asset raised %s: %s" % (type(exc).__name__, exc))
        R["saved"] = False
    flush("saved")

    # --- 5. verify by re-reading the material -------------------------------------------------
    root2 = MEL.get_material_property_input_node(mat, getattr(MP, "MP_EMISSIVE_COLOR"))
    rf2, rk2 = walk(mat, fn, root2)
    nodes2 = []
    collect(rf2, rk2, nodes2)
    after = {"tree": rf2}
    for n in nodes2:
        if "ScalarParameter" in n["class"]:
            after.setdefault("scalars", {})[str(n.get("parameter_name"))] = n.get("default_value")
        if n["class"] == "MaterialExpressionClamp":
            after["clamp_connected_inputs"] = len(n.get("_kids", []) or []) or None
    amps = sorted(num(n.get("const_b")) for n in nodes2
                  if n["class"] == "MaterialExpressionMultiply" and num(n.get("const_b")) is not None
                  and 0.0 < num(n.get("const_b")) < 1.0)
    after["small_const_b_multiplys"] = amps
    R["after"] = after
    say("  scalars after: %s" % after.get("scalars"))
    say("  small Multiply const_b values after (the amplitudes): %s" % amps)

    checks = {
        "EyeEmissive_is_4": abs(num(after.get("scalars", {}).get("EyeEmissive"), -1) - 4.0) < 1e-4,
        "FlickerMin_is_0.55": abs(num(after.get("scalars", {}).get("FlickerMin"), -1) - 0.55) < 1e-4,
        "FlickerMax_is_1.45": abs(num(after.get("scalars", {}).get("FlickerMax"), -1) - 1.45) < 1e-4,
        "breath_amp_is_0.42": any(abs(a - 0.42) < 1e-4 for a in amps),
        "clamp_has_3_inputs": n_in == 3,
        "saved": bool(R.get("saved")),
    }
    R["checks"] = checks
    say("")
    for k, v in checks.items():
        say("  %-22s %s" % (k, "PASS" if v else "FAIL"))
    bad = [k for k, v in checks.items() if not v]
    if bad:
        fail("post-write verification failed: %s" % bad)

    # --- 6. the arithmetic the graph now performs --------------------------------------------
    lo = 1.0 - (TARGET_BREATH_AMP + TARGET_MICRO_AMP)
    hi = 1.0 + (TARGET_BREATH_AMP + TARGET_MICRO_AMP)
    R["arithmetic"] = {
        "multiplier_unclamped": [round(lo, 4), round(hi, 4)],
        "multiplier_clamped": [max(TARGET_FLICKER_MIN, lo), min(TARGET_FLICKER_MAX, hi)],
        "emissive_range_at_base_%.1f" % TARGET_EYE_EMISSIVE: [
            round(TARGET_EYE_EMISSIVE * max(TARGET_FLICKER_MIN, lo), 4),
            round(TARGET_EYE_EMISSIVE * min(TARGET_FLICKER_MAX, hi), 4)],
        "period_s": round(EXPECTED_PERIOD_S, 4),
        "period_note": "the brief states 4.55 s AND 0.1895 Hz; those disagree (1/4.55 = 0.2198 Hz). "
                       "The authored constant 1.382 rad/s gives 4.546 s, which matches the period "
                       "and E2's 0.22 Hz, so the period is treated as authoritative.",
    }
    say("")
    say("  multiplier window (clamped): %s" % R["arithmetic"]["multiplier_clamped"])
    say("  emissive range at the authored base: %s"
        % R["arithmetic"]["emissive_range_at_base_%.1f" % TARGET_EYE_EMISSIVE])
    say("  breath period: %.4f s (%.4f Hz)" % (EXPECTED_PERIOD_S, 1.0 / EXPECTED_PERIOD_S))
    flush("verified")


try:
    main()
except Exception:
    R["fatal"] = traceback.format_exc()
    try:
        unreal.log_error("[AUTHOR] FATAL\n%s" % R["fatal"])
    except Exception:
        pass
R["done"] = True
flush("done")