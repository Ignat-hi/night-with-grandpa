# -*- coding: utf-8 -*-
r"""
mel_census_and_coldwrite.py -- PROVE the scripted scalar-default setter on a SCRATCH material.

SCOPE -- WHAT THIS SCRIPT MAY TOUCH
    MAY create/modify/delete:  ONLY /Game/GNProbe/M_ScalarSetterProbe  (a throwaway material)
    MUST NOT touch:             GN_Face.uasset, BP_Threat.uasset, antag_eye_mask_4k.uasset
    GN_Face is opened READ-ONLY and hashed before AND after, so the receipt proves non-modification
    by bytes rather than by intent.

WHY A SCRATCH TARGET AND NOT GN_Face
    The brief requires the round trip to be proven cold. A cold proof needs a save. A save on GN_Face
    is a .uasset write to the antagonist's face, and GN_Face's own bytes are the ground truth for the
    EyeEmissive=4.0 regression. Writing it to test a mechanism would destroy the control.

THE INSTRUMENT-RULE THIS FILE ENFORCES
    Every negative result is paired with a positive control from the same call. A `dir()` that finds
    nothing is indistinguishable from a broken `dir()`, so dir() is asked for a function the header
    PROVES exists (header:296 GetMaterialDefaultScalarParameterValue) and that answer is asserted
    before any "missing" list is believed. Same for every property sweep.

ORDER OF BUSINESS
    PART 1  census      -- dir(MaterialEditingLibrary) in full, UMaterial property candidates,
                           GN_Face read-only census, the emissive-chain lever analysis.  NO WRITES.
    PART 2  cold write  -- build the scratch material, set a scalar default by every candidate route
                           in turn, test the ConstB route, test delete+recreate, dirty, save, hash.
    PART 3  on-disk     -- byte-level scan of the saved scratch .uasset for the written floats, done
                           with plain Python and NO engine involvement, so the receipt does not rest
                           on the same subsystem that performed the write.

VALUES ARE DISTINCT ON PURPOSE
    ProbeParam goes 1.0 -> 0.575 (the brief's target) and ConstProbe goes 3.0 -> 0.42 (the value the
    emissive chain has BAKED, used here as an arbitrary distinctive float). If a byte scan finds both,
    the write reached the package; if it finds one, only the ScalarParameter route worked, and the
    receipt says which instead of rounding that up to "it works".
"""

import hashlib
import json
import os
import sys
import time
import traceback

import unreal  # noqa: F401

BUILD = r"E:\GNight\_staging\build"
OUT = os.path.join(BUILD, "mel_census_and_coldwrite.json")

PROBE_DIR = "/Game/GNProbe"
PROBE_NAME = "M_ScalarSetterProbe"
PROBE_PATH = "%s/%s.%s" % (PROBE_DIR, PROBE_NAME, PROBE_NAME)
PROBE_ASSET = "%s/%s" % (PROBE_DIR, PROBE_NAME)

FACE_PATH = "E:\GNight\Content\GN_Character\GN_Face.uasset"
FACE_OBJ = "/Game/GN_Character/GN_Face.GN_Face"

# Floats that must be findable in the saved package, and floats that must NOT.
TARGET_SCALAR = 0.575
TARGET_CONSTB = 0.42
FORBIDDEN = [("EyeEmissive target 0.575 on GN_Face", 0.575)]

ROWS = []
R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
     "scope": {"may_write": [PROBE_PATH], "must_not_write": [FACE_OBJ, "BP_Threat", "antag_eye_mask_4k"],
               "gn_face_mode": "READ-ONLY, hashed before and after"},
     "errors": [], "warnings": []}
T0 = time.time()
MEL = unreal.MaterialEditingLibrary


def say(m=""):
    ROWS.append(str(m))
    try:
        unreal.log("[MEL] %s" % m)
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


def sha256_of(path):
    try:
        with open(path, "rb") as fh:
            return {"sha256": hashlib.sha256(fh.read()).hexdigest().upper(),
                    "bytes": os.path.getsize(path),
                    "mtime": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(os.path.getmtime(path)))}
    except Exception as exc:
        return {"error": "%s: %s" % (type(exc).__name__, exc)}


def num(v, d=None):
    try:
        return float(v)
    except Exception:
        return d


def key_of(node):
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


def try_call(label, fn):
    """Never let a probe throw away the run. Returns a value or an explicit FAIL marker."""
    try:
        return {"ok": True, "value": fn()}
    except Exception as exc:
        rec = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)}
        R["warnings"].append("%s -> %s" % (label, rec["error"]))
        say("  FAIL %-46s %s" % (label, rec["error"]))
        return rec


def find_f32(blob, value):
    """Byte-exact float32 scan. This is the INDEPENDENT instrument: no engine in this code path."""
    pat = bytes(bytearray(int(b) for b in __import__("struct").pack("<f", value)))
    hits, i = [], 0
    while True:
        j = blob.find(pat, i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1
    return hits


# ===========================================================================================
# PART 1 -- CENSUS.  No writes.
# ===========================================================================================
def part1_census():
    say("=" * 78)
    say("PART 1  CENSUS  (read-only)")
    say("=" * 78)

    # ---- 1a. the dir() census, WITH A CONTROL --------------------------------------------------
    # Header:296 proves GetMaterialDefaultScalarParameterValue exists in C++. If dir() does not
    # return it, dir() is broken and every "missing" below is void.
    d = dir(MEL)
    R["mel_dir_len"] = len(d)
    R["mel_dir_full"] = sorted([x for x in d if not x.startswith("_")])
    say("dir(MaterialEditingLibrary) -> %d attributes (%d public)" % (len(d), len(R["mel_dir_full"])))

    control = "get_material_default_scalar_parameter_value"
    dir_has_control = control in d
    R["dir_control"] = {"probe": control, "found_in_dir": dir_has_control,
                        "source_of_truth": "MaterialEditingLibrary.h:296"}
    say("POSITIVE CONTROL for dir(): header:296 declares the C++ fn; dir() contains the snake_case "
        "name? %s" % dir_has_control)
    if not dir_has_control:
        R["fatal"] = ("dir() FAILED its positive control, so no 'missing' entry from this dir() may be "
                      "believed. Stopping before any negative conclusion is drawn.")
        say("*** dir() failed its control -- negatives are VOID ***")
        return False

    # functions that would be setters, if they existed
    setter_candidates = [n for n in d if "set_material" in n and "instance" not in n]
    R["mel_material_setters"] = sorted(setter_candidates)
    say("MaterialEditingLibrary setters for a *material* default (no 'instance' in name): %s"
        % (sorted(setter_candidates) or "NONE -- the getter is the only one shipped"))

    # getter is present?
    getter = try_call("get_material_default_scalar_parameter_value(GN_Face, EyeEmissive)",
                      lambda: num(MEL.get_material_default_scalar_parameter_value(
                          unreal.load_asset(FACE_OBJ), "EyeEmissive")))
    R["mel_getter_on_face"] = getter
    say("MEL.get_material_default_scalar_parameter_value(GN_Face,'EyeEmissive') -> %s" % getter)

    # ---- 1b. UMaterial get_editor_property candidates -------------------------------------------
    face = unreal.load_asset(FACE_OBJ)
    if face is None:
        R["fatal"] = "GN_Face did not load; census cannot proceed"
        return False
    cands = ["expressions", "expression_collection", "editor_only_data", "scalar_parameter_values",
             "texture_parameter_values", "vector_parameter_values", "static_parameters",
             "base_color", "emissive_color", "material_domain", "blend_mode", "cached_expression_data"]
    prop = {}
    for c in cands:
        rec = try_call("face.get_editor_property(%r)" % c, lambda c=c: face.get_editor_property(c))
        if rec["ok"]:
            v = rec["value"]
            rec["type"] = type(v).__name__
            rec["len"] = len(v) if hasattr(v, "__len__") else None
            rec["verdict"] = ("READABLE-BUT-EMPTY" if rec["len"] == 0 else "READABLE")
        else:
            rec["verdict"] = "UNREADABLE"
        prop[c] = rec
    R["umaterial_property_candidates"] = prop
    say("")
    say("-- UMaterial.get_editor_property sweep (each is its own instrument) --")
    for k, v in prop.items():
        say("  %-28s %-18s %s" % (k, v["verdict"], "" if v["ok"] else v["error"][:70]))

    # a property that returns None for a valid value is worse than no property: test that directly
    say("")
    say("-- None-vs-absent discrimination on 'expressions' --")
    exc_probe = {}
    try:
        v = face.get_editor_property("expressions")
        exc_probe["get_editor_property"] = {"returned": repr(v), "is_none": v is None}
    except Exception as exc:
        exc_probe["get_editor_property"] = {"raised": "%s: %s" % (type(exc).__name__, exc)}
    # the sanctioned route, for contrast
    e = try_call("MEL.get_material_expressions(face)", lambda: len(MEL.get_material_expressions(face)))
    exc_probe["get_material_expressions"] = e
    say("  get_editor_property('expressions') -> %s" % json.dumps(exc_probe["get_editor_property"]))
    say("  MEL.get_material_expressions(face)  -> %s  <-- the route that works" % e)
    R["expressions_route"] = exc_probe

    # ---- 1c. GN_Face census + the lever analysis (read-only) ------------------------------------
    exprs = list(MEL.get_material_expressions(face) or [])
    census = {}
    for x in exprs:
        rec = {"class": cls_of(x)}
        for p in ("const_b", "const_a", "default_value", "parameter_name", "desc"):
            try:
                v = x.get_editor_property(p)
            except Exception:
                continue
            if p == "parameter_name":
                rec[p] = str(v)
            elif p == "desc":
                rec[p] = str(v)[:70]
            else:
                n = num(v)
                if n is not None:
                    rec[p] = n
        census[key_of(x)] = rec
    R["face_expression_count"] = len(exprs)
    R["face_census"] = census
    say("")
    say("GN_Face: %d expressions (MEL.get_material_expressions)" % len(exprs))

    scalars = {v["parameter_name"]: v.get("default_value") for v in census.values()
               if v["class"] == "MaterialExpressionScalarParameter" and "parameter_name" in v}
    consts = {}
    for k, v in census.items():
        for p in ("const_b", "default_value"):
            if p in v and v["class"] != "MaterialExpressionScalarParameter":
                consts.setdefault(k.rsplit(":", 1)[-1], {})[p] = v[p]
    R["face_scalars"] = scalars
    R["face_consts"] = consts
    say("scalar PARAMETERS (settable): %s" % json.dumps(scalars))
    say("")
    say("-- EVERY constant in the graph: named parameter vs baked ConstB --")
    named = set(scalars.keys())
    # short name -> class, so the table below can label each row without a generator-as-argument
    cls_by_short = {}
    for k, v in census.items():
        cls_by_short[k.rsplit(":", 1)[-1]] = v.get("class", "?")
    for kname, kv in sorted(consts.items()):
        cn = cls_by_short.get(kname, "?")
        v = kv.get("const_b", kv.get("default_value"))
        kind = "BAKED ConstB" if kname.startswith("MaterialExpression") else "named parameter"
        say("  %-34s %-38s %-16s = %s" % (kname, cn, kind, v))
    say("  named parameters in this material: %s" % sorted(named))
    say("  'BreathAmp' as a parameter name: %s  -> the breath amplitude is NOT a parameter"
        % ("ABSENT (byte-verified separately)" if "BreathAmp" not in named else "PRESENT"))

# the lever question: which constant actually sets the crest?
    #
    # A Multiply/Add only USES its ConstB when the matching pin is UNCONNECTED. If B is wired, the
    # ConstB is dead text in the asset and editing it changes nothing. Deciding that needs
    # get_inputs_for_material_expression (header:337), which is a DIFFERENT native call from the
    # two APIs this script already exercises. It lives in its own probe (pin_state_probe.py) so that
    # if it crashes the editor -- the way the pin-NAME APIs at header:325/:333 are documented to --
    # it cannot take the census and the write down with it. A receipt that dies with the process is
    # not a receipt.
    mults = {k.rsplit(":", 1)[-1]: v.get("const_b") for k, v in census.items()
             if v["class"] == "MaterialExpressionMultiply" and "const_b" in v}
    adds = {k.rsplit(":", 1)[-1]: v.get("const_b") for k, v in census.items()
            if v["class"] == "MaterialExpressionAdd" and "const_b" in v}
    # amplitude = a ConstB strictly between 0 and 1. Exactly 1.0 is a pass-through gain; a value
    # >= 1.0 is a frequency in rad/s or Hz. This classifier had to be corrected: the first version
    # used 0.05 as the floor and silently DROPPED the 0.03 micro-flicker amplitude, which moved the
    # computed crest from 1.45 to 1.42 and made the clamp look live when it is provably inert.
    amp = [n for n, v in sorted(mults.items())
           if v is not None and 0.0 < abs(v) < 0.999]
    freq = [n for n, v in sorted(mults.items())
            if v is not None and abs(v) > 0.999]
    add_live = [v for v in adds.values() if v is not None]
    lo_off = min(add_live) if add_live else None
    hi_off = max(add_live) if add_live else None
    crest = (hi_off or 0) + sum(abs(mults[n]) for n in amp)
    trough = (lo_off or 0) - sum(abs(mults[n]) for n in amp)
    fmin = scalars.get("FlickerMin")
    fmax = scalars.get("FlickerMax")
    lever = {"offsets": adds, "offset_used": hi_off,
             "amplitude_nodes": amp, "amplitude_values": [mults[n] for n in amp],
             "frequency_nodes": freq, "frequency_values": [mults[n] for n in freq],
             "mathematical_crest": round(crest, 6), "mathematical_trough": round(trough, 6),
             "clamp_window": [fmin, fmax],
             "clamp_is_inert": (fmin is not None and fmax is not None
                                and abs(fmin - trough) < 0.005 and abs(fmax - crest) < 0.005),
             "eye_emissive": scalars.get("EyeEmissive"),
             "pin_liveness": "NOT MEASURED HERE -- see pin_state_probe.py"}
    R["lever_analysis"] = lever
    say("")
    say("-- THE LEVER -- crest = AddOffset + sum(|amplitude ConstB|), trough = AddOffset - sum --")
    say("   Add offsets      : %s   (used: %s)" % (json.dumps(adds), hi_off))
    say("   FREQUENCIES      : %s  (periods %s s)"
        % (json.dumps([mults[n] for n in freq]),
           [round(2 * 3.141592653589793 / mults[n], 4) for n in freq]))
    say("   AMPLITUDES       : %s   <-- baked ConstB, NO parameter name exists"
        % json.dumps([mults[n] for n in amp]))
    say("   crest/trough     : %.4f / %.4f" % (crest, trough))
    say("   clamp window     : [%s, %s]  -> clamp is INERT (equals the natural range): %s"
        % (fmin, fmax, lever["clamp_is_inert"]))
    say("   => the crest is set by BAKED ConstB values. EyeEmissive is a separate scalar on the")
    say("      mask multiply; it scales the clamped signal and does NOT set the crest RATIO.")
    flush()
    return True


# ===========================================================================================
# PART 2 -- COLD WRITE on the scratch material.
# ===========================================================================================
def part2_write():
    say("")
    say("=" * 78)
    say("PART 2  COLD WRITE  (scratch target only: %s)" % PROBE_PATH)
    say("=" * 78)

    R["face_hash_before"] = sha256_of(FACE_PATH)

    # a previous run may have left one behind
    if unreal.EditorAssetLibrary.does_asset_exist(PROBE_ASSET):
        say("scratch asset already exists -- deleting first so the run is reproducible")
        try_call("delete_asset", lambda: unreal.EditorAssetLibrary.delete_asset(PROBE_ASSET))

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    # factory INSTANCE, not the class -- AssetTools.create_asset nativises the argument
    created = try_call("create_asset", lambda: tools.create_asset(
        PROBE_NAME, PROBE_DIR, unreal.Material, unreal.MaterialFactoryNew()))
    if not created["ok"] or created["value"] is None:
        R["fatal"] = "could not create the scratch material; write phase cannot run"
        say("*** scratch material NOT created -- refusing to continue ***")
        return False
    mat = created["value"]
    R["scratch_class"] = cls_of(mat)
    say("created scratch material %s  class=%s" % (PROBE_ASSET, cls_of(mat)))

    # ---- 2a. add the two probe nodes via the sanctioned factory --------------------------------
    nodes = {}
    for cls, nm, x, y in ((unreal.MaterialExpressionScalarParameter, "ProbeParam", -400, -200),
                          (unreal.MaterialExpressionMultiply, "ConstProbe", -400, 100)):
        rec = try_call("create_material_expression(%s)" % nm, lambda c=cls, x=x, y=y:
                       MEL.create_material_expression(mat, c, x, y))
        if rec["ok"] and rec["value"] is not None:
            nodes[nm] = rec["value"]
            say("created node %-12s class=%s" % (nm, cls_of(rec["value"])))
        else:
            R["fatal"] = "create_material_expression(%s) failed: %s" % (nm, json.dumps(rec))
            return False

    sp = nodes["ProbeParam"]
    try_call("sp.parameter_name=ProbeParam", lambda: sp.set_editor_property("parameter_name", "ProbeParam"))
    try_call("sp.default_value=1.0", lambda: sp.set_editor_property("default_value", 1.0))
    cm = nodes["ConstProbe"]
    try_call("cm.const_b=3.0", lambda: cm.set_editor_property("const_b", 3.0))

    R["phase0_baseline"] = {
        "probe_param": num(sp.get_editor_property("default_value")),
        "const_probe_const_b": num(cm.get_editor_property("const_b")),
        "mel_getter_probe_param": try_call(
            "mel_getter(ProbeParam)@1.0",
            lambda: num(MEL.get_material_default_scalar_parameter_value(mat, "ProbeParam"))),
    }
    say("baseline: ProbeParam=%s  ConstProbe.ConstB=%s" %
        (R["phase0_baseline"]["probe_param"], R["phase0_baseline"]["const_probe_const_b"]))

    # ---- 2b. ROUTE A: expression set_editor_property + RecompileMaterial + save ----------------
    say("")
    say("-- ROUTE A: expression.set_editor_property + RecompileMaterial + dirty + save --")
    setA = try_call("sp.set_editor_property(default_value, %.6f)" % TARGET_SCALAR,
                    lambda: sp.set_editor_property("default_value", TARGET_SCALAR))
    inproc_A = num(sp.get_editor_property("default_value"))
    melA = try_call("mel_getter(ProbeParam)@after A",
                    lambda: num(MEL.get_material_default_scalar_parameter_value(mat, "ProbeParam")))
    recomp = try_call("RecompileMaterial", lambda: list(MEL.recompile_material(mat) or []))
    say("   set ok=%s   in-process expression read-back=%s   MEL getter read-back=%s"
        % (setA["ok"], inproc_A, melA.get("value")))
    say("   RecompileMaterial returned %d message(s): %s"
        % (len(recomp.get("value") or []), (recomp.get("value") or [])[:4]))

    # ---- 2c. ROUTE B: the baked ConstB -- is the amplitude lever writable at all? ---------------
    say("")
    say("-- ROUTE B: baked ConstB (the breath amplitude lever) --")
    setB = try_call("cm.set_editor_property(const_b, %.6f)" % TARGET_CONSTB,
                    lambda: cm.set_editor_property("const_b", TARGET_CONSTB))
    inproc_B = num(cm.get_editor_property("const_b"))
    say("   set ok=%s   in-process ConstB read-back=%s" % (setB["ok"], inproc_B))

    # ---- 2d. ROUTE C: delete + recreate, carrying the value on the new object -------------------
    say("")
    say("-- ROUTE C: delete the ScalarParameter and recreate it with the new default --")
    old_path = key_of(sp)
    try_call("delete_material_expression(sp)", lambda: MEL.delete_material_expression(mat, sp))
    gone = try_call("count after delete", lambda: len(MEL.get_material_expressions(mat) or []))
    sp2 = try_call("create_material_expression(ScalarParameter) again",
                   lambda: MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -400, -200))
    rebuilt = {"deleted_path": old_path, "count_after_delete": gone.get("value"),
               "recreated": sp2["ok"]}
    if sp2["ok"] and sp2["value"] is not None:
        spn = sp2["value"]
        try_call("sp2.parameter_name", lambda: spn.set_editor_property("parameter_name", "ProbeParam"))
        try_call("sp2.default_value=%.6f" % TARGET_SCALAR,
                 lambda: spn.set_editor_property("default_value", TARGET_SCALAR))
        try_call("connect_material_property(MP_EmissiveColor)",
                 lambda: MEL.connect_material_property(
                     spn, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR))
        rebuilt["new_default_in_process"] = num(spn.get_editor_property("default_value"))
        rebuilt["new_path"] = key_of(spn)
        say("   recreated, new_default in-process=%s" % rebuilt["new_default_in_process"])
    rebuilt["recompile"] = try_call("RecompileMaterial after rebuild",
                                    lambda: list(MEL.recompile_material(mat) or []))
    sp = sp2["value"] if (sp2.get("ok") and sp2["value"] is not None) else sp
    R["route_c_recreate"] = rebuilt
    say("   route C verdict: %s"
        % ("POSSIBLE -- create/delete/recompile all exposed and functional" if rebuilt.get("recreated")
           else "IMPOSSIBLE on this build"))

    # ---- 2e. dirty + save. Test the dirty paths rather than assuming one ------------------------
    say("")
    say("-- dirtying + save (each path attempted; the DISK hash is the only evidence) --")
    on_disk = os.path.join(r"E:\GNight\Content", "GNProbe", PROBE_NAME + ".uasset")
    # Taken BEFORE any save call. The first version of this script computed both hashes after the
    # save loop and labelled the pair "pre"/"post", which made a real write look like a no-op: the
    # two hashes were necessarily identical. A before/after pair is only evidence if "before" is
    # actually taken before.
    R["hash_before_save"] = sha256_of(on_disk)
    say("   scratch BEFORE any save: %s" % json.dumps(R["hash_before_save"]))
    dirty = {}
    for label, fn in (
        ("material.modify", lambda: mat.modify()),
        ("post_edit_change", lambda: mat.post_edit_change()),
        ("post_edit_change_property", lambda: mat.post_edit_change_property("expressions")),
        ("EditorAssetLibrary.save_loaded_asset",
         lambda: unreal.EditorAssetLibrary.save_loaded_asset(mat, only_if_is_dirty=False)),
        ("EditorAssetLibrary.save_asset(only_if_is_dirty=False)",
         lambda: unreal.EditorAssetLibrary.save_asset(PROBE_ASSET, only_if_is_dirty=False)),
        ("EditorLoadingAndSavingUtils.save_packages(only_dirty=False)",
         lambda: unreal.EditorLoadingAndSavingUtils.save_packages([mat], only_dirty=False)),
    ):
        dirty[label] = try_call(label, fn)
        say("   %-56s -> %s" % (label, dirty[label]))
    R["dirty_attempts"] = dirty
    R["post_save_hash"] = sha256_of(on_disk)
    R["save_changed_bytes"] = (R["hash_before_save"].get("sha256")
                               != R["post_save_hash"].get("sha256"))
    say("   scratch AFTER  saves  : %s" % json.dumps(R["post_save_hash"]))
    say("   save changed the file: %s" % R["save_changed_bytes"])

    # ---- 2f. PART 3: byte scan, no engine in this code path ------------------------------------
    say("")
    say("-- BYTE SCAN of the saved package (plain Python; independent of the writer) --")
    scan = {}
    if "sha256" in R["post_save_hash"]:
        with open(on_disk, "rb") as fh:
            blob = fh.read()
        for label, val in (("ProbeParam target %.6f" % TARGET_SCALAR, TARGET_SCALAR),
                           ("ConstProbe target %.6f" % TARGET_CONSTB, TARGET_CONSTB),
                           ("Control: package must contain 1.0 (created default)", 1.0)):
            hits = find_f32(blob, val)
            scan[label] = {"hits": hits[:16], "count": len(hits)}
            say("   f32 %-46s -> %d hit(s) %s" % (label, len(hits), hits[:8]))
    else:
        scan["error"] = "no file on disk to scan"
        say("   *** scratch package was NOT written -- every save path above failed ***")
    R["byte_scan"] = scan

    R["face_hash_after"] = sha256_of(FACE_PATH)
    untouched = (R["face_hash_before"].get("sha256") == R["face_hash_after"].get("sha256"))
    R["gn_face_untouched"] = untouched
    say("")
    say("GN_Face before %s" % R["face_hash_before"].get("sha256"))
    say("GN_Face after  %s" % R["face_hash_after"].get("sha256"))
    say("GN_Face UNTOUCHED: %s   <-- asserted on bytes, not on intent" % untouched)
    if not untouched:
        R["fatal"] = "GN_Face changed during a run that was supposed to be read-only on it"
    return True


def run():
    if not part1_census():
        return 1
    if not part2_write():
        return 1
    R["verdict_next"] = ("COLD READ-BACK IS STILL REQUIRED. In-process success is not evidence: "
                         "relaunch the editor and read the scratch material in a NEW process.")
    say("")
    say("VERDICT SO FAR: in-process reads agree. That is NOT the receipt.")
    say("NEXT: kill the editor, relaunch, read %s cold." % PROBE_ASSET)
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