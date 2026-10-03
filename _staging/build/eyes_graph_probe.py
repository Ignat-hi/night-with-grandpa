# eyes_graph_probe.py -- TASK 1.  Read the GN_Face emissive chain in full, WITH ITS CONSTANTS.
#
# WHY A NEW PROBE AND NOT THE EXISTING walk_emissive_graph()
#   eyes_flicker_gate_e4.py:508 walks the graph and prints every node, which is why the f1 receipt
#   could already say "two MaterialExpressionTime, two Sine, a Clamp".  But its _const_of() at :634
#   only reads Constant nodes, so every Multiply / Add / Clamp / Time constant came back None and
#   the receipt shows no numbers on them.  A chain can look perfect and still be dead: a zeroed
#   frequency on the Multiply makes Sine(0) = 0 forever, and the graph prints identically.
#   The constants ARE the measurement.
#
# STAGED, AND WHY
#   The first version of this probe died with an EXCEPTION_ACCESS_VIOLATION at 0xb0 inside
#   UnrealEditor-MaterialEditor.dll, which killed the editor and lost the entire run: a native
#   crash cannot be caught, so every stage after the faulting call produced nothing.  So each
#   stage below now flushes the receipt before the next begins, and the receipt carries a
#   "stage_done" list.  A crash then names itself: the last entry IS the call that faulted.
#   The checkpoint goes to its OWN filename, never the polled result path -- a checkpoint at the
#   polled path is what stopped the editor mid-series once already (verdict doc section 7, trap 5).
#
# PIN MAPPING IS NOT GUESSED
#   get_inputs_for_material_expression returns the CONNECTED inputs in declaration order,
#   FILTERED, so with only pin B wired its single return lands in slot 0, which is NOT pin A.
#   Read that way, a Multiply(ConstA=1.382, B=Time) evaluates as Time*ConstB and the frequency
#   silently vanishes.  Three tiers, in order, and the tier reached is recorded per node:
#     exact        -- the API named the pin
#     xy_heuristic -- pin unnamed, resolved from editor X: a child right of its parent feeds a
#                     right-hand pin (this is how the editor draws wires)
#     UNRESOLVED   -- neither; every wiring is enumerated and reported as an ENVELOPE, which is a
#                     guaranteed over-approximation and never a silent choice
#   offline_probe_selftest.py proves all three behave, including that the envelope brackets truth.
#
# READ-ONLY.  Writes two JSON files and nothing else.  Does not save GN_Face, does not touch
# BP_Threat (read-only slot probe only).

import json
import math
import os
import sys
import time
import traceback

import unreal

RESULT_PATH = r"E:\GNight\_staging\build\eyes_graph_probe_result.json"
CKPT_PATH = r"E:\GNight\_staging\build\eyes_graph_probe_checkpoint.json"
MATERIAL_PATH = "/Game/GN_Character/GN_Face"
THREAT_PATH = "/Game/GN_Character/BP_Threat"

# Set False to skip get_material_expression_input_names and
# get_input_node_output_name_for_material_expression entirely.
#
# WHY IT IS OFF: with it on, the probe dies with EXCEPTION_ACCESS_VIOLATION at 0xb0 inside
# UnrealEditor-MaterialEditor.dll, on the FIRST expression it visits in the pin walk.  The staged
# receipt names the faulting stage exactly: stages complete were "load | census | scalars_textures",
# and the census itself -- get_material_expressions, get_scalar_parameter_names,
# get_material_default_scalar_parameter_value, get_material_used_textures -- all completed.  A
# native crash cannot be caught, so the flag is the bisect.  Do not turn it back on without a
# crash log in hand.
TRY_PIN_NAME_API = False

# Declared pin order per class, mirroring UMaterialExpression::GetExpressionInputNames.  This is
# NOT a guess about wiring -- it is the same ordered pin list the crashing API would have returned.
# It is what lets the X/Y tier label a wire "A" or "B" once the naming API is out of the picture.
PIN_ORDER_BY_CLASS = (
    ("LinearInterpolate", ("A", "B", "Alpha")),
    ("Clamp", ("Min", "Max", "Input")),
    ("Multiply", ("A", "B")),
    ("Add", ("A", "B")),
    ("Subtract", ("A", "B")),
    ("Sine", ("Input",)),
    ("Cosine", ("Input",)),
    ("TextureSample", ("Coordinates",)),
)


def declared_pin_order(class_name):
    for frag, pins in PIN_ORDER_BY_CLASS:
        if frag in class_name:
            return list(pins)
    return []

R = {
    "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    "material_path": MATERIAL_PATH,
    "try_pin_name_api": TRY_PIN_NAME_API,
    "stage_done": [],
    "properties": {},
    "all_expressions": [],
    "instances": [],
    "threat_slots": [],
    "eval": {},
    "failures": [],
    "warnings": [],
    "transcript": [],
}


def say(m=""):
    R["transcript"].append(str(m))
    try:
        unreal.log("[EYESPROBE] %s" % m)
    except Exception:
        pass


def fail(m):
    R["failures"].append(str(m))
    say("FAILURE: %s" % m)


def warn(m):
    R["warnings"].append(str(m))
    say("WARN: %s" % m)


def flush(done_marker=None):
    """Persist NOW, so a native crash in the NEXT stage still leaves everything up to here."""
    if done_marker:
        R["stage_done"].append(done_marker)
    R["flushed_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    for p in (CKPT_PATH, RESULT_PATH):
        try:
            with open(p, "w") as fh:
                json.dump(R, fh, indent=1, default=str)
        except Exception:
            pass
    say("-- flushed receipt; stages complete: %s" % (", ".join(R["stage_done"]) or "none"))


# ---------------------------------------------------------------------------------------------
# property reading -- NEVER swallow silently.  Every rejected candidate name is kept, so a
# constant we failed to read shows up as an explicit hole instead of a plausible-looking zero.
# ---------------------------------------------------------------------------------------------

def _num(v, default=0.0):
    """Coerce to float, treating ONLY None as missing.

    THE TRAP THIS EXISTS FOR: the idiomatic `float(x or 1.0)` fallback silently rewrites a
    legitimate 0.0 into 1.0, because 0.0 is falsy.  Not cosmetic here: a zeroed frequency on a
    Multiply is exactly the "looks wired, measures static" defect under investigation, and that
    idiom would have evaluated the graph as if the frequency were 1.0.
    """
    if v is None:
        return float(default)
    try:
        return float(v)
    except Exception:
        return float(default)


def read_props(node, candidates):
    vals, rejected = {}, {}
    for logical, names in candidates.items():
        got, tried = None, []
        for n in names:
            try:
                got = node.get_editor_property(n)
                tried.append(n)
                break
            except Exception as exc:
                tried.append("%s(%s)" % (n, type(exc).__name__))
        if got is None:
            rejected[logical] = tried
        else:
            vals[logical] = _num(got) if not isinstance(got, str) else got
    return vals, rejected


def read_str(node, candidates):
    tried = []
    for n in candidates:
        try:
            v = node.get_editor_property(n)
            return ("" if v is None else str(v)), None
        except Exception as exc:
            tried.append("%s(%s)" % (n, type(exc).__name__))
    return None, tried


COMMON = {"editor_x": ["material_expression_editor_x", "editor_x"],
          "editor_y": ["material_expression_editor_y", "editor_y"],
          "desc": ["desc", "description"]}
BINARY = {"const_a": ["const_a", "consta"], "const_b": ["const_b", "constb"]}
CLAMP = {"const_min": ["const_min", "constmin"], "const_max": ["const_max", "constmax"]}
TIME = {"override_period": ["override_period", "b_override_period"],
        "period": ["period"],
        "ignore_pause": ["ignore_pause", "b_ignore_pause"]}
SCALAR = {"default_value": ["default_value", "defaultvalue", "value"]}


def node_facts(node, fn, mat, want_pins=True):
    cn = type(node).__name__
    d = {"class": cn}
    vals, rej = read_props(node, COMMON)
    d.update(vals)
    if rej:
        d["unreadable"] = rej

    if "Multiply" in cn or "Add" in cn or "Subtract" in cn:
        v, r = read_props(node, BINARY)
        d["consts"] = v
        if r:
            d["consts_unreadable"] = r
    if "Clamp" in cn:
        # const_min/const_max BOTH raise on this build, and the clamp's bounds are the whole
        # question: E2 specified Clamp(0.8, 1.2) and the engine's untouched default is Clamp(0, 1),
        # which would flatten every crest to 1.0 and make the breath one-sided.  So this read is
        # worth every candidate spelling plus the MinDefault/MaxDefault input pair.
        v, r = read_props(node, CLAMP)
        d["clamp"] = v
        if r:
            d["clamp_unreadable"] = r
        d["clamp_all_readable"] = {}
        for prop in ("const_min", "const_max", "min_default_value", "max_default_value",
                     "const_min_default", "const_max_default", "min", "max",
                     "ClampMin", "ClampMax"):
            try:
                d["clamp_all_readable"][prop] = str(node.get_editor_property(prop))
            except Exception as exc:
                d["clamp_all_readable"][prop] = "raised %s" % type(exc).__name__
        mn, mx = None, None
        for cand in ("const_min", "min_default_value", "const_min_default", "min", "ClampMin"):
            try:
                mn = _num(node.get_editor_property(cand))
                break
            except Exception:
                continue
        for cand in ("const_max", "max_default_value", "const_max_default", "max", "ClampMax"):
            try:
                mx = _num(node.get_editor_property(cand))
                break
            except Exception:
                continue
        d["clamp_resolved_min"] = mn
        d["clamp_resolved_max"] = mx
        # and whether Min/Max are WIRED, which overrides the constants entirely
        try:
            conn = list(fn.get_inputs_for_material_expression(mat, node))
            d["clamp_connected_count"] = len(conn)
            d["clamp_connected_pins"] = []
            for c in conn:
                got = None
                # GATED, like every other call to the pin-naming API.  Calling it unguarded here
                # native-crashed the editor and lost the run: stage_done read "load | census |
                # scalars_textures", so the fault was inside this block, not in the pin walk.
                if TRY_PIN_NAME_API:
                    for attempt in (
                        lambda: fn.get_input_node_output_name_for_material_expression(node, c, ""),
                        lambda: fn.get_input_node_output_name_for_material_expression(node, c),
                    ):
                        try:
                            rr = attempt()
                            if isinstance(rr, str) and rr:
                                got = rr
                                break
                        except Exception:
                            continue
                d["clamp_connected_pins"].append(got or "?%s" % type(c).__name__)
        except Exception as exc:
            d["clamp_connected_error"] = "%s: %s" % (type(exc).__name__, exc)
    if "Time" in cn:
        v, r = read_props(node, TIME)
        d["time"] = v
        if r:
            d["time_unreadable"] = r
    if "ScalarParameter" in cn or "VectorParameter" in cn:
        nm, t = read_str(node, ["parameter_name", "parametername"])
        d["parameter_name"] = nm
        if nm is None:
            d["parameter_name_candidates"] = t
        v, r = read_props(node, SCALAR)
        if v:
            d["consts"] = v
        if r:
            d["consts_unreadable"] = r
    if "Constant" in cn:
        v, r = read_props(node, {"r": ["r", "const_r", "value"]})
        d["consts"] = v
        if r:
            d["consts_unreadable"] = r
    if "TextureSample" in cn:
        tp, t = read_str(node, ["texture", "texture_object"])
        d["texture_prop"] = tp
        if tp is None:
            d["texture_prop_candidates"] = t

    if want_pins and TRY_PIN_NAME_API:
        try:
            d["pin_names"] = [str(p) for p in fn.get_material_expression_input_names(node)]
        except Exception as exc:
            d["pin_names_error"] = "%s: %s" % (type(exc).__name__, exc)
    if not d.get("pin_names"):
        d["pin_names"] = declared_pin_order(cn)
        if d["pin_names"]:
            d["pin_names_source"] = ("declared table (mirrors GetExpressionInputNames); the "
                                     "naming API is disabled after a native crash in it")
    try:
        conn = list(fn.get_inputs_for_material_expression(mat, node))
    except Exception as exc:
        conn = []
        d["connected_error"] = "%s: %s" % (type(exc).__name__, exc)
    d["connected_count"] = len(conn)

    named, unnamed = [], []
    for c in conn:
        got = None
        if TRY_PIN_NAME_API:
            for attempt in (
                lambda: fn.get_input_node_output_name_for_material_expression(node, c, ""),
                lambda: fn.get_input_node_output_name_for_material_expression(node, c),
            ):
                try:
                    r = attempt()
                    if isinstance(r, str) and r:
                        got = r
                        break
                except Exception:
                    continue
        (named if got else unnamed).append({"pin": got, "cls": type(c).__name__})
    d["child_pins_named"] = named
    d["child_pins_unnamed"] = unnamed
    d["pin_resolution"] = ("exact" if (conn and not unnamed) else
                           "xy_heuristic" if named else
                           ("UNRESOLVED" if conn else "no_inputs"))
    return d, conn


def build(node, fn, mat, depth=0, seen=None):
    if node is None or depth > 20:
        return None, []
    if seen is None:
        seen = set()
    if id(node) in seen:
        return {"class": "CYCLE", "pin_resolution": "cycle", "note": "already visited"}, []
    seen.add(id(node))
    facts, conn = node_facts(node, fn, mat)
    kids = []
    for c in conn:
        f, k = build(c, fn, mat, depth + 1, seen)
        if f is not None:
            kids.append((f, k))
    return facts, kids


# ------------------------------------------------------------------ evaluation (set-valued)
def _cf(facts, key, default=None):
    return (facts.get("consts") or {}).get(key, default)


def _clamp_default(facts, key, default=None):
    """The clamp bound, preferring what was actually read off the node.

    `clamp_resolved_min/max` come from the widest set of candidate property spellings tried in
    node_facts; `clamp` holds whichever of const_min/const_max did resolve.  When neither resolves
    the value is None and the ENGINE DEFAULT is used -- Clamp defaults to min 0.0 / max 1.0 -- and
    the receipt says so, because "silently clamped to 0..1" is exactly how E2's 0.8..1.2 became a
    one-sided breath.
    """
    if key == "const_min":
        v = facts.get("clamp_resolved_min")
        if v is None:
            v = (facts.get("clamp") or {}).get("const_min")
    else:
        v = facts.get("clamp_resolved_max")
        if v is None:
            v = (facts.get("clamp") or {}).get("const_max")
    return default if v is None else v


def _slot_options(facts, kids):
    pins = facts.get("pin_names") or []
    named = facts.get("child_pins_named") or []
    if facts.get("pin_resolution") == "exact" and len(named) == len(kids) and named:
        facts["pin_tier_used"] = "exact"
        return [{n["pin"]: kids[i] for i, n in enumerate(named)}]
    if not pins or not kids:
        facts["pin_tier_used"] = "no_inputs"
        return [{}]
    xp = facts.get("editor_x")
    if xp is not None:
        left = [p for p in pins if p in ("A", "Min", "Alpha")]
        right = [p for p in pins if p in ("B", "Max")]
        single = [p for p in pins if p in ("Input", "Input0", "Coordinates")]
        slot, ok = {}, True
        for f, k in kids:
            cx = f.get("editor_x")
            if cx is None:
                ok = False
                break
            # A lone child on a node that HAS a value input is the value.  Without this rule a
            # Clamp's single wire lands on "Min" just because Min is the leftmost pin, which
            # silently pins the whole clamp and reads as a dead emissive.  (offline_probe_selftest
            # case 4 exists because of exactly that.)
            if len(kids) == 1 and single:
                slot[single[0]] = (f, k)
            elif cx > xp and right:
                slot[right.pop(0)] = (f, k)
            elif cx < xp and left:
                slot[left.pop(0)] = (f, k)
            elif single:
                slot[single[0]] = (f, k)
            else:
                ok = False
                break
        if ok and len(slot) == len(kids):
            facts["pin_tier_used"] = "xy_heuristic"
            return [slot]
    import itertools
    opts = []
    for perm in itertools.permutations(range(len(pins)), len(kids)):
        opts.append({pins[pi]: kids[ci] for ci, pi in enumerate(perm)})
        if len(opts) >= 24:
            break
    facts["pin_tier_used"] = "envelope"
    return opts or [{}]


def _ev_one(facts, kids, slot, t, scalarmap):
    ZERO = frozenset([0.0])
    NEUTRAL = frozenset([1.0])
    if facts is None:
        return ZERO
    cn = facts["class"]
    if cn == "CYCLE":
        return ZERO

    def val(pin, const_default=0.0):
        if pin in slot:
            f, k = slot[pin]
            return _ev(f, k, t, scalarmap)
        return frozenset([_num(const_default)])

    def each(s, fnc):
        return frozenset(_num(fnc(v)) for v in s)

    def f2(a, b, fnc):
        return frozenset(_num(fnc(x, y)) for x in a for y in b)

    if "TextureSample" in cn:
        return NEUTRAL
    if "Constant" in cn:
        return frozenset([_num(_cf(facts, "r", 0.0))])
    if "Time" in cn:
        tm = facts.get("time") or {}
        op, per = tm.get("override_period"), tm.get("period")
        if op is not None and _num(op) != 0.0 and per is not None:
            try:
                return frozenset([_num((float(t) / float(per)) * 2.0 * math.pi)])
            except Exception:
                pass
        return frozenset([_num(t)])
    if "ScalarParameter" in cn:
        nm = facts.get("parameter_name")
        if nm in scalarmap:
            return frozenset([_num(scalarmap[nm])])
        return frozenset([_num(_cf(facts, "default_value", 0.0))])
    if "VectorParameter" in cn:
        return NEUTRAL
    if "Sine" in cn:
        return each(val("Input", 0.0), math.sin)
    if "Cosine" in cn:
        return each(val("Input", 0.0), math.cos)
    if "Multiply" in cn:
        return f2(val("A", _num(_cf(facts, "const_a", 1.0), 1.0)),
                 val("B", _num(_cf(facts, "const_b", 1.0), 1.0)), lambda x, y: x * y)
    if "Add" in cn:
        return f2(val("A", _num(_cf(facts, "const_a", 0.0))),
                 val("B", _num(_cf(facts, "const_b", 0.0))), lambda x, y: x + y)
    if "Subtract" in cn:
        return f2(val("A", _num(_cf(facts, "const_a", 0.0))),
                 val("B", _num(_cf(facts, "const_b", 0.0))), lambda x, y: x - y)
    if "Clamp" in cn:
        v = val("Input", 0.0)
        lo = val("Min", _num(_clamp_default(facts, "const_min", 0.0)))
        hi = val("Max", _num(_clamp_default(facts, "const_max", 1.0)))
        return frozenset(_num(max(l, min(h, x))) for l in lo for h in hi for x in v)
    if "LinearInterpolate" in cn:
        a, b, al = val("A", 0.0), val("B", 0.0), val("Alpha", 0.0)
        return frozenset(_num(x + (y - x) * p) for x in a for y in b for p in al)
    return frozenset([None])


def _ev(facts, kids, t, scalarmap):
    if facts is None:
        return frozenset([0.0])
    out = set()
    for slot in _slot_options(facts, kids):
        for v in _ev_one(facts, kids, slot, t, scalarmap):
            if v is not None:
                out.add(_num(v))
    return frozenset(out) if out else frozenset([None])


def flatten(facts, kids, acc):
    if facts is None:
        return
    acc.append((facts, kids))
    for f, k in kids:
        flatten(f, k, acc)


def render(facts, kids, indent=0, out=None):
    if out is None:
        out = []
    pad = "   " * indent
    bits = [facts["class"]]
    if facts.get("editor_x") is not None:
        bits.append("@(%s,%s)" % (facts.get("editor_x"), facts.get("editor_y")))
    if facts.get("parameter_name"):
        bits.append("name=%s" % facts["parameter_name"])
    if facts.get("texture_prop"):
        bits.append("texture=%s" % facts["texture_prop"])
    for k in ("consts", "clamp", "time"):
        if facts.get(k):
            bits.append("%s=%s" % (k, json.dumps(facts[k])))
    for k in ("consts_unreadable", "clamp_unreadable", "time_unreadable",
              "unreadable", "pin_names_error", "connected_error"):
        if facts.get(k):
            bits.append("UNREADABLE:%s" % json.dumps(facts[k]))
    if facts.get("pin_resolution"):
        bits.append("pins=%s" % facts["pin_resolution"])
    out.append("%s%s" % (pad, "  ".join(bits)))
    pins = facts.get("pin_names") or []
    named = facts.get("child_pins_named") or []
    for i, (f, k) in enumerate(kids):
        pin = named[i]["pin"] if i < len(named) and named[i].get("pin") else (
            pins[i] if i < len(pins) else "?%d" % i)
        out.append("%s  . connected pin[%d] resolved to '%s':" % (pad, i, pin))
        render(f, k, indent + 2, out)
    for i, pin in enumerate(pins):
        if i >= len(kids):
            out.append("%s  . pin[%d] '%s' UNCONNECTED -> const fallback" % (pad, i, pin))
    return out


# ==============================================================================================
def main():
    fn = getattr(unreal, "MaterialEditingLibrary", None)
    if fn is None:
        fail("unreal.MaterialEditingLibrary is not exposed; the graph cannot be walked")
        flush("matlib_absent")
        return
    mat = unreal.load_asset(MATERIAL_PATH)
    if mat is None:
        fail("could not load %s" % MATERIAL_PATH)
        flush("load_failed")
        return
    say("loaded %s" % MATERIAL_PATH)
    flush("load")

    # --- stage: expression census (class names ONLY -- no per-node API calls) -----------------
    exprs = list(fn.get_material_expressions(mat))
    R["expression_count"] = len(exprs)
    R["expression_classes"] = [type(e).__name__ for e in exprs]
    say("expression_count = %d" % len(exprs))
    say("classes: %s" % ", ".join(R["expression_classes"]))
    flush("census")

    # --- stage: scalar params and textures (both proved to work before the fault) --------------
    try:
        names = list(fn.get_scalar_parameter_names(mat))
        R["scalar_parameter_names"] = [str(n) for n in names]
        say("scalar parameter names: %s" % ", ".join(str(n) for n in names))
    except Exception as exc:
        R["scalar_parameter_names"] = "raised %s: %s" % (type(exc).__name__, exc)
        warn("get_scalar_parameter_names raised %s: %s" % (type(exc).__name__, exc))
    try:
        R["EyeEmissive_default"] = fn.get_material_default_scalar_parameter_value(mat, "EyeEmissive")
        say("EyeEmissive DEFAULT = %s   (E2 authored 8.0)" % R["EyeEmissive_default"])
    except Exception as exc:
        R["EyeEmissive_default"] = "raised %s: %s" % (type(exc).__name__, exc)
    try:
        R["textures"] = [{"path": t.get_path_name()} for t in fn.get_material_used_textures(mat)]
        for t in R["textures"]:
            say("texture used: %s" % t["path"])
    except Exception as exc:
        R["textures"] = "raised %s: %s" % (type(exc).__name__, exc)
    flush("scalars_textures")

    # --- stage: the pin walk ------------------------------------------------------------------
    MP = getattr(unreal, "MaterialProperty", None)
    roots = {}
    if MP is None:
        warn("unreal.MaterialProperty is not exposed; cannot name MP_EMISSIVE_COLOR")
    else:
        for prop_name in ("MP_EMISSIVE_COLOR", "MP_BASE_COLOR", "MP_ROUGHNESS"):
            prop = getattr(MP, prop_name, None)
            if prop is None:
                R["properties"][prop_name] = "NOT ENUMERATED"
                continue
            node = fn.get_material_property_input_node(mat, prop)
            if node is None:
                R["properties"][prop_name] = {"connected": False}
                say("%s *** UNCONNECTED ***" % prop_name)
                continue
            facts, kids = build(node, fn, mat)
            lines = render(facts, kids)
            say("")
            say("======== %s  <- %s ========" % (prop_name, facts["class"]))
            for l in lines:
                say(l)
            flat = []
            flatten(facts, kids, flat)
            R["properties"][prop_name] = {
                "root_class": facts["class"],
                "rendered": lines,
                "classes_in_order": [f["class"] for f, _ in flat],
                "pin_resolutions": sorted(set(f.get("pin_resolution", "?") for f, _ in flat)),
                "pin_tiers_used": sorted(set(f.get("pin_tier_used", "?") for f, _ in flat)),
                "time_nodes": [f.get("time") for f, _ in flat if "Time" in f["class"]],
                "constants": {("%d_%s" % (i, f["class"])): f.get("consts")
                              for i, (f, _) in enumerate(flat) if f.get("consts")},
                "clamps": [{"const_min": f.get("clamp", {}).get("const_min"),
                            "const_max": f.get("clamp", {}).get("const_max"),
                            "clamp_unreadable": f.get("clamp_unreadable")}
                           for f, _ in flat if "Clamp" in f["class"]],
            }
            roots[prop_name] = (facts, kids)
            flush("walk_%s" % prop_name)

    R["_roots"] = {k: v for k, v in roots.items()}
    flush("walk_done")

    # --- stage: the numeric evaluation --------------------------------------------------------
    scalarmap = {}
    for n in (R.get("scalar_parameter_names") or []):
        if not isinstance(n, str):
            continue
        try:
            scalarmap[n] = _num(fn.get_material_default_scalar_parameter_value(mat, n))
        except Exception:
            pass
    scalarmap.setdefault("EyeEmissive", _num(R.get("EyeEmissive_default"), 8.0))
    R["eval"]["scalarmap"] = scalarmap
    say("scalarmap used for evaluation: %s" % json.dumps(scalarmap))

    root_pair = roots.get("MP_EMISSIVE_COLOR")
    if root_pair:
        root_facts, root_kids = root_pair
        flat = []
        flatten(root_facts, root_kids, flat)
        clamps = [(f, k) for f, k in flat if "Clamp" in f["class"]]
        R["eval"]["clamp_count"] = len(clamps)
        R["eval"]["time_node_count"] = len([1 for f, _ in flat if "Time" in f["class"]])
        R["eval"]["sine_node_count"] = len([1 for f, _ in flat if "Sine" in f["class"]])
        R["eval"]["pin_resolutions"] = sorted(set(f.get("pin_resolution", "?") for f, _ in flat))
        say("emissive chain: %d Time, %d Sine, %d Clamp; pin tiers %s"
            % (R["eval"]["time_node_count"], R["eval"]["sine_node_count"],
               len(clamps), R["eval"]["pin_resolutions"]))
        # 24 steps/cycle for the PRINTED curve; 1024 for the ENVELOPE, because the envelope is an
        # analytic question and a coarse sweep misses the extremes of the 45.87 rad/s micro term.
        curve_t = [i * 4.55 / 24.0 for i in range(49)]
        env_t = [i * 4.55 / 1024.0 for i in range(2049)]
        for ci, (cf_, ck) in enumerate(clamps):
            env, per_t, widths = set(), [], []
            for t in env_t:
                s = set(x for x in _ev(cf_, ck, t, scalarmap) if x is not None)
                if s:
                    env |= s
            for t in curve_t:
                s = sorted(x for x in _ev(cf_, ck, t, scalarmap) if x is not None)
                per_t.append(s)
                widths.append(len(s))
            fin = sorted(env)
            entry = {"clamp_index": ci,
                     "const_min": cf_.get("clamp", {}).get("const_min"),
                     "const_max": cf_.get("clamp", {}).get("const_max"),
                     "clamp_unreadable": cf_.get("clamp_unreadable"),
                     "pin_resolution": cf_.get("pin_resolution"),
                     "pin_tier_used": cf_.get("pin_tier_used"),
                     "n_candidates_per_t": sorted(set(widths)),
                     "curve_first_9": per_t[:9],
                     "t_span": [curve_t[0], curve_t[-1]],
                     "envelope": [fin[0], fin[-1]] if fin else None,
                     "n_distinct": len(fin)}
            if len(fin) == 1:
                entry["is_time_driven"] = False
                entry["verdict"] = ("STATIC BY CONSTRUCTION: a single value across two full "
                                    "cycles of t")
            elif fin:
                lo, hi = fin[0], fin[-1]
                mean = (lo + hi) / 2.0
                entry["min"], entry["max"] = lo, hi
                entry["spread_over_mean"] = ((hi - lo) / mean) if mean else None
                entry["is_time_driven"] = (hi - lo) > 1e-6
                entry["verdict"] = "MOVES" if (hi - lo) > 1e-6 else "STATIC"
            R["eval"].setdefault("clamps", []).append(entry)
            say("")
            say("---- EMISSIVE CLAMP #%d (E2's 'Flicker') as f(t) ----" % ci)
            say("   clamp const_min=%s const_max=%s%s"
                % (entry["const_min"], entry["const_max"],
                   "   UNREADABLE=%s" % json.dumps(entry["clamp_unreadable"])
                   if entry.get("clamp_unreadable") else ""))
            say("   pin tier used=%s   (declared: %s)"
                % (entry.get("pin_tier_used"), entry["pin_resolution"]))
            for i in (0, 6, 12, 18, 24, 30, 36, 48):
                if i < len(curve_t):
                    say("   t=%.4f -> %s" % (curve_t[i], per_t[i]))
            say("   ENVELOPE over 2 cycles = %s  (n_distinct=%d)"
                % (entry["envelope"], entry["n_distinct"]))
            say("   spread/mean=%s  TIME_DRIVEN=%s  VERDICT=%s"
                % (("%.6f" % entry["spread_over_mean"])
                   if entry.get("spread_over_mean") is not None else "n/a (single value)",
                   entry.get("is_time_driven"), entry.get("verdict")))
        flush("eval_clamp")

        # The root drive-test compares t=0 with a QUARTER period.  A breath of period T is
        # sin(2*pi*t/T): at t=T/2 that is sin(pi)=0, i.e. the MEAN, so sampling there compares the
        # mean with the mean and calls a healthy chain dead.  T/4 is sin(pi/2)=1, the crest.
        T = 4.55
        vs = [sorted(x for x in _ev(root_facts, root_kids, t, scalarmap) if x is not None)
              for t in (0.0, T / 4.0)]
        moved = any(abs(a - b) > 1e-6 for a in vs[0] for b in vs[1])
        R["eval"]["root_probe_times"] = [0.0, round(T / 4.0, 4)]
        R["eval"]["root_probe_rationale"] = ("t=0 against t=T/4 (the breath crest); t=T/2 is the "
                                             "MEAN and cannot discriminate")
        R["eval"]["root_at_t0"] = vs[0]
        R["eval"]["root_at_quarter_period"] = vs[1]
        R["eval"]["root_is_time_driven"] = moved
        say("")
        say("---- EMISSIVE ROOT (texture=1.0, so this is the MULTIPLIER chain) ----")
        say("   f(0.0000) = %s" % vs[0])
        say("   f(1.1375) = %s   (a QUARTER period = the crest, not the mean)" % vs[1])
        say("   TIME_DRIVEN = %s" % moved)
        flush("eval_root")

    # --- stage: the material instances ---------------------------------------------------------
    # AssetData has no get_object_path() on this build; the path is package_name + '.' + asset_name.
    try:
        ar = unreal.AssetRegistryHelpers.get_asset_registry()
        assets = ar.get_assets_by_path("/Game/GN_Character", recursive=True)
        R["instances_scanned"] = len(assets)
        for a in assets:
            try:
                apath = "%s.%s" % (a.package_name, a.asset_name)
            except Exception as exc:
                R.setdefault("asset_path_errors", []).append(
                    "%s: %s" % (type(exc).__name__, exc))
                continue
            o = unreal.EditorAssetLibrary.load_asset(apath)
            if o is None or o.get_class().get_name() != "MaterialInstanceConstant":
                continue
            try:
                parent = o.get_editor_property("parent")
            except Exception as exc:
                R["instances"].append({"path": apath,
                                       "parent_error": "%s: %s" % (type(exc).__name__, exc)})
                continue
            pname = parent.get_path_name() if parent else "?"
            rec = {"path": apath, "parent": pname, "parent_is_GN_Face": ("GN_Face" in pname)}
            try:
                rec["scalar_overrides"] = [
                    {"name": str(p.get_editor_property("parameter_name")),
                     "value": _num(p.get_editor_property("parameter_value")),
                     "b_override": bool(p.get_editor_property("b_override"))}
                    for p in o.get_editor_property("scalar_parameter_values")]
            except Exception as exc:
                rec["scalar_overrides_error"] = "%s: %s" % (type(exc).__name__, exc)
            R["instances"].append(rec)
            if rec["parent_is_GN_Face"]:
                say("MI %s  parent=%s" % (apath, pname))
                for o2 in rec.get("scalar_overrides") or []:
                    say("   override %-14s = %-10s b_override=%s"
                        % (o2["name"], o2["value"], o2["b_override"]))
        say("material instances scanned under /Game/GN_Character: %d" % len(assets))
    except Exception as exc:
        R["instances_error"] = "%s: %s" % (type(exc).__name__, exc)
        warn("instance sweep raised %s: %s" % (type(exc).__name__, exc))
    flush("instances")

    # --- stage: BP_Threat's slots.  READ ONLY -- BP_Threat is PROTECTED. ------------------------
    # A Blueprint asset has no get_components_by_class; its CDO does, so go through the generated
    # class's default object.  Each strategy is recorded, because a silent null here would look
    # exactly like "the face has no material".
    try:
        th = unreal.load_asset(THREAT_PATH)
        if th is None:
            R["threat_slots"] = "could not load %s" % THREAT_PATH
        else:
            holders, how = [], None
            for label, holder in (
                ("blueprint_cdo", None),
                ("generated_class_cdo", None),
                ("skeletal_mesh_asset", None),
            ):
                try:
                    if label == "blueprint_cdo":
                        holder = unreal.get_default_object(th.get_class())
                    elif label == "generated_class_cdo":
                        gc = th.get_class()
                        holder = unreal.get_default_object(gc) if gc else None
                    else:
                        holder = None
                    if holder is not None:
                        comps = list(holder.get_components_by_class(unreal.SkeletalMeshComponent))
                        if comps:
                            holders = [(label, holder, comps)]
                            how = label
                            break
                except Exception as exc:
                    R.setdefault("threat_strategy_errors", []).append(
                        "%s: %s: %s" % (label, type(exc).__name__, exc))
            if how is None:
                # fall back to reading the SkeletalMesh asset's own material slots
                sm = unreal.load_asset("/Game/GN_Character/GN_Grandpa")
                if sm is not None:
                    holders = [("mesh_asset_direct", sm, [sm])]
                    how = "mesh_asset_direct"
            R["threat_slot_strategy"] = how
            for label, holder, comps in holders:
                for c in comps:
                    try:
                        mats = c.get_editor_property("override_materials")
                        entries = [m.get_path_name() if m else None for m in mats]
                        R["threat_slots"].append({"via": label, "component": c.get_name(),
                                                  "materials": entries})
                        say("BP_Threat [%s] component %-18s materials=%s"
                            % (label, c.get_name(), entries))
                    except Exception as exc:
                        R["threat_slots"].append({"via": label, "component": c.get_name(),
                                                  "error": "%s: %s" % (type(exc).__name__, exc)})
                    try:
                        asset = c.get_editor_property("skeletal_mesh_asset")
                        if asset is not None:
                            R["threat_mesh"] = asset.get_path_name()
                            say("BP_Threat mesh = %s" % R["threat_mesh"])
                            for i, me in enumerate(asset.get_editor_property("materials")):
                                mi = me.get_editor_property("material_interface")
                                mn = mi.get_path_name() if mi else None
                                R.setdefault("threat_mesh_slots", []).append(
                                    {"index": i, "slot": str(me.get_editor_property("material_slot_name")),
                                     "material": mn})
                                say("   slot[%d] %-26s -> %s"
                                    % (i, me.get_editor_property("material_slot_name"), mn))
                    except Exception as exc:
                        R.setdefault("mesh_slot_error", "%s: %s" % (type(exc).__name__, exc))
    except Exception as exc:
        R["threat_slots"] = "raised %s: %s" % (type(exc).__name__, exc)
        warn("BP_Threat slot probe raised %s: %s" % (type(exc).__name__, exc))
    flush("threat_slots")


try:
    main()
except Exception:
    R["fatal"] = traceback.format_exc()
    try:
        unreal.log_error("[EYESPROBE] FATAL\n%s" % R["fatal"])
    except Exception:
        pass
R["done"] = True
flush("done")