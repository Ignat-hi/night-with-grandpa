# -*- coding: utf-8 -*-
r"""
eyes_probe_time_wiring.py -- is the MaterialExpressionTime actually WIRED into the emissive chain,
or is it an orphan expression sitting in the graph?

WHY THIS IS THE QUESTION THE OTHER PROBES CANNOT ANSWER
    Two PIE series now agree that the eye brightness does not breathe:
        EyeEmissive 4.0  (SATURATED,  coreMax 251.0 on all 30 samples) -> c1 = 0.02429
        EyeEmissive 0.8  (UNSATURATED, boxMax 198.3)                 -> c1 = 0.05010
    The second run removes the clipping confound, so "the render does not show the breath" is no
    longer explainable by a blown-out highlight. What is left is one of exactly two things:

      (A) Time ticks, but the Time node is NOT CONNECTED to the Sines. The 1.382 / 0.42 / 45.87 /
          0.03 constants would all be present and correct while the compiled chain multiplies the
          Time output by nothing. The graph LOOKS authored and is inert.
      (B) Time ticks and IS connected, and something engine-side freezes it.

    (A) and (B) are distinguished by REACHABILITY, which is a property of the graph and needs no
    render at all. That makes this the cheapest decisive probe available, and it is read-only.

API DISCIPLINE -- THIS IS THE PART THAT HAS CRASHED THE EDITOR BEFORE
    Only `get_inputs_for_material_expression` is used. The pin-name API native-crashes this build
    (EXCEPTION_ACCESS_VIOLATION in UnrealEditor-MaterialEditor.dll) and
    `get_material_expression_input_names` crashes with it, so neither is called. Reachability is
    therefore established from the CHILD EDGES the safe API returns, not from pin names.

    NO CYCLE DETECTION, DELIBERATELY. id() is not usable as a key here: the API returns a fresh
    Python wrapper per call, wrappers are collected as the walk proceeds, and CPython recycles
    id(), so a `seen` set prunes legitimate second visits. A material graph is acyclic by
    construction -- the compiler rejects a cycle -- so the depth limit alone bounds the walk.
    Identity is keyed on the node's PATH NAME, which is stable.
"""

import json
import os
import time
import traceback

import unreal  # noqa: F401

MAT = "/Game/GN_Character/GN_Face"
OUT = os.path.join(r"E:\GNight\_staging\build", "eyes_probe_time_wiring_result.json")
ROWS = []
R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "material": MAT, "mode": "READ-ONLY -- no expression is written", "errors": []}
T0 = time.time()


def say(m=""):
    ROWS.append(str(m))
    try:
        unreal.log("[WIRING] %s" % m)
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


def key_of(node):
    """Stable identity: the object's path name. Never id()."""
    try:
        return str(node.get_path_name())
    except Exception:
        try:
            return str(node.get_name())
        except Exception:
            return "unnameable"


def cls_of(node):
    try:
        return type(node).__name__
    except Exception:
        return "unknown"


def walk(ml, mat, node, depth=0, parent=None, edges=None, seen=None, reach=None):
    """Recursive descent over CHILD edges only. Records (parent_key, child_key, child_class)."""
    if node is None or depth > 24:
        return
    k = key_of(node)
    if edges is None:
        edges, seen, reach = [], set(), set()
    if parent is not None:
        edges.append({"parent": parent, "parent_class": cls_of_by_key[parent] if parent in cls_of_by_key else None,
                      "child": k, "child_class": cls_of(node)})
    reach.add(k)
    if k in seen:
        return
    seen.add(k)
    cls_of_by_key[k] = cls_of(node)
    try:
        kids = ml.get_inputs_for_material_expression(mat, node)
    except Exception as exc:
        R["errors"].append("get_inputs_for_material_expression(%s): %s: %s" % (cls_of(node), type(exc).__name__, exc))
        return
    for c in (kids or []):
        if c is None:
            continue
        walk(ml, mat, c, depth + 1, k, edges, seen, reach)


cls_of_by_key = {}


def run():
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
    ml = unreal.MaterialEditingLibrary
    exprs = list(ml.get_material_expressions(mat) or [])
    R["n_expressions"] = len(exprs)
    say("GN_Face: %d expressions" % len(exprs))

    # ---- the census, keyed by stable path name, so every later question is answerable ----------
    census = {}
    for e in exprs:
        k = key_of(e)
        rec = {"class": cls_of(e)}
        for prop in ("const_b", "const_a", "default_value", "parameter_name", "desc"):
            try:
                v = e.get_editor_property(prop)
            except Exception:
                continue
            if prop == "parameter_name":
                rec[prop] = str(v)
            elif prop == "desc":
                rec[prop] = str(v)[:60]
            else:
                n = num(v)
                if n is not None:
                    rec[prop] = n
        census[k] = rec
        cls_of_by_key[k] = rec["class"]
    R["census"] = census

    times = [k for k, v in census.items() if v["class"] == "MaterialExpressionTime"]
    R["time_nodes"] = [{"key": k, **census[k]} for k in times]
    say("Time nodes in the asset: %d" % len(times))
    for k in times:
        say("  %s" % k)

    breath_mul = [k for k, v in census.items()
                  if v["class"] == "MaterialExpressionMultiply"
                  and v.get("const_b") is not None and abs(v["const_b"] - 1.382) < 0.01]
    micro_mul = [k for k, v in census.items()
                 if v["class"] == "MaterialExpressionMultiply"
                 and v.get("const_b") is not None and abs(v["const_b"] - 45.87) < 0.05]
    R["breath_multiply_nodes"] = breath_mul
    R["micro_multiply_nodes"] = micro_mul
    say("breath Multiply (const_b 1.382): %d   micro Multiply (const_b 45.87): %d"
        % (len(breath_mul), len(micro_mul)))

    # ---- reachability from every expression, so an orphan is detectable at all -----------------
    reach_by_root = {}
    edges_by_root = {}
    for e in exprs:
        cls_of_by_key.clear()
        edges, seen, reach = [], set(), set()
        walk(ml, mat, e, 0, None, edges, seen, reach)
        reach_by_root[key_of(e)] = reach
        edges_by_root[key_of(e)] = edges

    R["reach_counts"] = {k: len(v) for k, v in reach_by_root.items()}

    # Which nodes can each Time node REACH?  A Time node that reaches nothing is an orphan.
    R["time_reach"] = {}
    for k in times:
        R["time_reach"][k] = sorted(reach_by_root.get(k, set()))

    # Is each Time node reachable FROM the breath Multiply (i.e. does Time feed it)?
    def feeds(src, dst):
        return dst in reach_by_root.get(src, set())

    R["time_feeds_breath_multiply"] = {k: [b for b in breath_mul if feeds(k, b)] for k in times}
    R["time_feeds_micro_multiply"] = {k: [m for m in micro_mul if feeds(k, m)] for k in times}

    say("")
    say("-- DOES EACH TIME NODE FEED THE 1.382 MULTIPLY? --")
    for k in times:
        hit = R["time_feeds_breath_multiply"][k]
        say("  %s -> breath 1.382 multiply: %s" % (k.rsplit('.', 2)[-2:], "YES " + str(hit) if hit else "NO  *** ORPHAN ***"))
    say("-- DOES EACH TIME NODE FEED THE 45.87 MULTIPLY? --")
    for k in times:
        hit = R["time_feeds_micro_multiply"][k]
        say("  %s -> micro 45.87 multiply: %s" % (k.rsplit('.', 2)[-2:], "YES " + str(hit) if hit else "NO  *** ORPHAN ***"))

    # What actually feeds each breath Multiply?
    say("")
    say("-- WHAT FEEDS THE 1.382 MULTIPLY (its child edges) --")
    R["breath_children"] = {}
    for b in breath_mul:
        kids = []
        for e in edges_by_root.get(b, []):
            if e["parent"] == b:
                kids.append({"child_class": e["child_class"], "child": e["child"]})
        R["breath_children"][b] = kids
        say("  %s <- %s" % (b.rsplit('.', 2)[-2:], [x["child_class"] for x in kids] or "NOTHING -- const-only node"))

    # The single most decisive question: is ANY Time node reachable from the emissive output path?
    # Walk every expression and record which reach a Time node.
    say("")
    say("-- WHICH EXPRESSIONS REACH A TIME NODE? --")
    reach_time = {}
    for k, reach in reach_by_root.items():
        hits = [census[t]["class"] for t in times if t in reach]
        if hits:
            reach_time[k] = hits
    R["expressions_reaching_time"] = reach_time
    for k, v in sorted(reach_time.items()):
        say("  %-34s reaches %s" % (census.get(k, {}).get("class", "?") + " " + k.rsplit('.', 2)[-1], v))
    if not reach_time:
        say("  *** NO EXPRESSION REACHES A TIME NODE -- both Time nodes are ORPHANS ***")

    # Scalar parameters actually in use
    scalars = {v["parameter_name"]: v.get("default_value") for v in census.values()
               if v["class"] == "MaterialExpressionScalarParameter" and "parameter_name" in v}
    R["scalars"] = scalars
    say("")
    say("scalar parameters: %s" % json.dumps(scalars, default=str))

    verdict_orphan = not reach_time
    R["verdict_time_is_orphan"] = verdict_orphan
    R["verdict"] = ("BOTH MaterialExpressionTime nodes are ORPHANS -- they reach nothing, so no "
                    "expression consumes their output. The breath chain is authored but INERT."
                    if verdict_orphan else
                    "Time nodes ARE reachable downstream; the graph is wired.")
    say("")
    say("VERDICT: %s" % R["verdict"])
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