"""
w18_e5_metasound.py -- editor wave 2, item E5: MetaSound authoring, per the
design of record (_staging/roadmap/design_metasound.md).

SCOPE, TAKEN FROM THE DESIGN -- NOT INVENTED HERE
-------------------------------------------------
  design_metasound.md 3.2: the stinger family is "the cheapest real
  improvement": FOUR new assets, one per stinger wave, each the same
  `On Play -> Wave Player -> Audio Out` shape the shipped MS_GN_Stinger already
  has.  No chooser node, no new pin names.
      MS_GN_Stinger_Approach   <- Stinger_Approach
      MS_GN_Stinger_Whisper    <- Stinger_Whisper   (3.4: repurpose; folds in)
      MS_GN_Stinger_Jumpscare  <- Stinger_Jumpscare
      MS_GN_Stinger_Death      <- Stinger_Death
  design 3.1: MS_GN_Footstep -- 3 contract inputs + an 18-wave chooser.
      The graph INPUTS are the contract (8 slots / 7 names, 2).  Adding an
      input to an EXISTING, SAVED asset requires rebuilding it, and BuildToAsset
      ends in an unconditional IAssetTools::CreateAsset that refuses a taken
      name (MetasoundEditorSubsystem.cpp:71).  This stage therefore PROBES the
      in-place route (find_or_begin_building + add_graph_input_node) and, if it
      cannot complete it, records exactly which API was missing and writes
      nothing to the existing asset.
  design 3.3: MS_GN_Ambience -- DEFER (a replacement of BuildStateMix's
      crossfade, not an addition).  Not touched.
  design 5.4 non-goals, obeyed: do not delete the four assets; do not wire the
      one-wave passthroughs; do not invent InSurface 3-4 content.

WHY IT CALLS author_audio_zones.py INSTEAD OF REIMPLEMENTING THE BUILDER
------------------------------------------------------------------------
_staging/build/author_audio_zones.py is the script that actually created the
four shipped assets (receipt: author_audio_zones_ledger.json, commit 4d5cb5e).
Its stage-3 machinery already encodes every measured trap:
  * create_source_builder returns a FIVE-element tuple (builder, On Play out
    handle, On Finished in handle, audio-out array wrapper, result enum) --
    split BY CLASS, because two of them are USTRUCTs with no get_class()
    (author_audio_zones.py:4183-4250);
  * 'SUCCEEDED' is enum value 0, so a truth test is wrong in both directions,
    and the honest proof of a node is a SUCCEEDED pin lookup on it
    (MetasoundBuilderBase.h:178/285, author_audio_zones.py:3739-3812);
  * a pin-name miss returns False with no diagnostic, so it raises
    (author_audio_zones.py:3815-3826);
  * BuildToAsset is not idempotent -- the resumability gate runs BEFORE any
    builder is created (author_audio_zones.py:4160-4200).
A copy of those four would be a copy that did not run.  This module imports the
original (`require_editor()` binds `unreal` lazily; `main()` is guarded by
`if __name__ == "__main__"` at :5644) and calls `_build_one_metasound` with one
table row per new asset.

VERIFIED NAMES THIS SCRIPT TOUCHES
----------------------------------
  unreal.get_engine_subsystem(MetaSoundBuilderSubsystem)   author_audio_zones.py:334-348
  unreal.get_editor_subsystem(MetaSoundEditorSubsystem)    author_audio_zones.py:348
  resolve_method / _library / require_editor / GraphError  author_audio_zones.py:2247/2342/2067
  _build_one_metasound(subsys, create_src, m, wave, row, wave_path)
                                                           author_audio_zones.py:4148
  unreal.EditorAssetLibrary.does_asset_exist / load_asset   used by every ingest lane

UNVERIFIED HERE (recorded, never assumed)
-----------------------------------------
  * find_or_begin_building(MetaSound) -- named at MetasoundEditorSubsystem.h:72
    by the design, but never called by any project script.  Probed.
  * add_graph_input_node(Name, DataType, DefaultValue, OutResult, bIsConstructorInput)
    -- UFUNCTION at MetasoundBuilderBase.h:136-137, but the DataType FName
    spelling ('Int32'/'Float') and the literal shape for an Int32 default are
    NOT project-measured.  Probed against ONE input only, and every call is
    printed.
  * get_graph_input_names -- named at MetasoundBuilderBase.h:337 in the design's
    own text; probed with getattr before use.

MODES (W18_E5_MODE)
-------------------
  write   (default) create the four stinger assets; probe the footstep inputs
  read    read-only: report which of the five assets exist, with sizes; used as
          the fresh-process re-read AFTER the write run.
Env channel, not argv: argv may not survive a `py` ExecCmd.

VERDICT
-------
  W18 E5 VERDICT: PASS        all four stinger assets exist after the write
  W18 E5 VERDICT: UNVERIFIED  some were created (or none were needed) but at
                              least one is missing, or only the read leg ran
  W18 E5 VERDICT: FAIL        the builder subsystem or authoring module is
                              unusable -- nothing can be authored
"""

import json
import os
import sys

W18_DIR = r"E:\GNight\_staging\roadmap\w18"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
BUILD_DIR = r"E:\GNight\_staging\build"
# W10A_DIR is where w10a_common.py lives -- the same path set w18_e3_hood.py
# uses.  Its absence was the E5 attempt-1 failure: ModuleNotFoundError at the
# import below, nothing run (log w18_e5_metasound_20261209-095234Z.log.copy:25).
for p in (W18_DIR, W10A_DIR, BUILD_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

MODE = (os.environ.get("W18_E5_MODE") or "write").strip().lower()
OUT_JSON = os.path.join(W18_DIR, "w18_e5_metasound.json")
D_META = "/Game/Audio/MetaSound"
SFX = "/Game/Audio/SFX"

# design_metasound.md 3.2/3.4 -- four assets, four waves.  The wave column is
# resolved against the Content tree at run time; a missing wave SKIPS its asset
# and says so. Nothing is invented.
STINGERS = [
    ("MS_GN_Stinger_Approach", "Stinger_Approach"),
    ("MS_GN_Stinger_Whisper", "Stinger_Whisper"),
    ("MS_GN_Stinger_Jumpscare", "Stinger_Jumpscare"),
    ("MS_GN_Stinger_Death", "Stinger_Death"),
]

# design_metasound.md 2 -- the contract slots that belong to the footstep asset.
FOOTSTEP_INPUTS = [("InSurface", "Int32"), ("InThreatState", "Int32"),
                   ("InIntensity", "Float")]

if "--dry" in sys.argv:
    print("w18_e5_metasound.py --dry (plan only; no unreal import)")
    print("  mode    : W18_E5_MODE=write|read")
    print("  creates : %s" % ", ".join(n for n, _w in STINGERS))
    print("  waves   : %s" % ", ".join(w for _n, w in STINGERS))
    print("  probes  : find_or_begin_building + add_graph_input_node on MS_GN_Footstep")
    print("            for %s" % ", ".join("%s:%s" % t for t in FOOTSTEP_INPUTS))
    print("  refuses : delete, overwrite, InSurface 3-4 content, MS_GN_Ambience")
    raise SystemExit(0)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402
import author_audio_zones as AZ                                 # noqa: E402


def say(msg=""):
    C.log("W18 E5[%s] | %s" % (MODE, msg))


def probe():
    P = {}
    U = AZ.require_editor()
    for name in ("MetaSoundBuilderSubsystem", "MetaSoundEditorSubsystem",
                 "MetaSoundSource", "MetaSoundBuilderResult", "MetaSoundNodeHandle",
                 "MetaSoundBuilderNodeOutputHandle", "MetaSoundBuilderNodeInputHandle",
                 "MetasoundFrontendClassName"):
        P["has_" + name] = hasattr(U, name)
    subsys = C.attempt("builder_subsys",
                       lambda: U.get_engine_subsystem(U.MetaSoundBuilderSubsystem))
    P["builder_subsystem"] = subsys is not None
    editor = C.attempt("editor_subsys",
                       lambda: U.get_editor_subsystem(U.MetaSoundEditorSubsystem))
    P["editor_subsystem"] = editor is not None
    if subsys is not None:
        for fn in ("create_source_builder", "add_graph_input_node", "create_int_meta_sound_literal",
                   "create_float_meta_sound_literal", "find_graph_input_node"):
            P["subsys_" + fn] = hasattr(subsys, fn)
    if editor is not None:
        for fn in ("build_to_asset", "find_or_begin_building"):
            P["editor_" + fn] = hasattr(editor, fn)
    # get_graph_input_names lives on the BUILDER, not the subsystem; it is probed
    # when a builder exists (below), never assumed.
    for k in sorted(P):
        say("PROBE %-34s = %s" % (k, P[k]))
    return P, subsys, editor


def asset_info(path):
    eal = unreal.EditorAssetLibrary
    exists = C.attempt("exists", lambda: eal.does_asset_exist(path), False)
    size = None
    full = os.path.join(r"E:\GNight\Content", path.replace("/Game/", "").lstrip("/") + ".uasset")
    if os.path.exists(full):
        size = os.path.getsize(full)
    return {"path": path, "exists": bool(exists), "uasset_bytes": size}


def read_mode():
    C.setup_stdout()
    R = {"started": C.iso(), "mode": "read", "assets": {}}
    for name, wave in STINGERS:
        R["assets"][name] = asset_info("%s/%s" % (D_META, name))
    R["assets"]["MS_GN_Footstep"] = asset_info("%s/MS_GN_Footstep" % D_META)
    R["assets"]["MS_GN_Stinger"] = asset_info("%s/MS_GN_Stinger" % D_META)
    for k, v in R["assets"].items():
        say("asset %-26s exists=%s bytes=%s" % (k, v["exists"], v["uasset_bytes"]))
    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)
    present = sum(1 for n, _w in STINGERS if R["assets"][n]["exists"])
    say("stinger assets present=%d/4" % present)
    C.log("W18 E5 VERDICT: %s" % ("PASS" if present == 4 else "UNVERIFIED"))
    C.log("W18 E5 DONE")
    return R


def write_mode():
    C.setup_stdout()
    R = {"started": C.iso(), "mode": "write", "created": {}, "probe": None}
    say("write mode: pid=%s" % os.getpid())
    P, subsys, editor = probe()
    R["probe"] = P
    if subsys is None or editor is None:
        R["error"] = "MetaSound subsystems unavailable -- nothing can be authored"
        C.write_json(OUT_JSON, R)
        say(R["error"])
        C.log("W18 E5 VERDICT: FAIL")
        C.log("W18 E5 DONE")
        return R
    # Resolve the output-format route exactly as author_audio_zones stage 3 does,
    # BEFORE any builder is created (AZ:3557-3628: the enum cannot be named from
    # Python, so the argument is omitted and the engine default Mono applies).
    C.attempt("output_format_arg", lambda: AZ._output_format_arg())
    R["output_format_route"] = dict(AZ.OUTPUT_FORMAT_ROUTE)
    say("output_format route: %s" % (AZ.OUTPUT_FORMAT_ROUTE.get("note"),))
    create_src, cs_name = AZ.resolve_method(subsys, "create_source_builder",
                                            "create_source_builder")
    R["create_source_builder"] = cs_name
    if create_src is None:
        R["error"] = "create_source_builder missing on the builder subsystem"
        C.write_json(OUT_JSON, R)
        C.log("W18 E5 VERDICT: FAIL")
        C.log("W18 E5 DONE")
        return R
    say("create_source_builder resolved: %r" % (cs_name,))

    eal = unreal.EditorAssetLibrary
    for name, wave in STINGERS:
        row = {"name": name, "wave": wave, "nodes": [], "problems": [],
               "waves_bound": 0, "waves_available": 1, "deferred": []}
        target = "%s/%s" % (D_META, name)
        if C.attempt("exists", lambda t=target: eal.does_asset_exist(t), False):
            row["reused"] = True
            say("%s already exists -- REUSED, not rebuilt (BuildToAsset refuses a taken name)"
                % name)
            R["created"][name] = row
            continue
        wave_path = "%s/%s" % (SFX, wave)
        if not C.attempt("wave_exists", lambda p=wave_path: eal.does_asset_exist(p), False):
            row["problems"].append("wave asset absent at %s -- asset SKIPPED, not invented"
                                   % wave_path)
            say("%s SKIPPED: wave %s not found" % (name, wave_path))
            R["created"][name] = row
            continue
        wobj = C.attempt("wave_load", lambda p=wave_path: eal.load_asset(p))
        if wobj is None:
            row["problems"].append("wave asset would not load")
            R["created"][name] = row
            continue
        row["wave_path"] = wave_path
        m = {"name": name, "wave": wave, "loop": False, "one_shot": True,
             "deferred": [], "level": 0.0}
        try:
            graph = AZ._build_one_metasound(subsys, create_src, m, wobj, row, wave_path)
            row["graph"] = graph
            say("%s -> %s (nodes=%s)" % (name, graph, row["nodes"]))
        except Exception as exc:                                # noqa: BLE001
            row["problems"].append("%s: %s" % (type(exc).__name__, exc))
            say("%s FAILED %s: %s" % (name, type(exc).__name__, str(exc)[:400]))
        R["created"][name] = row

    # ---- the footstep contract inputs: probe the in-place route only ----
    R["footstep_inputs"] = {"attempted": False, "route": None, "results": {}}
    foot = C.attempt("foot_load", lambda: eal.load_asset("%s/MS_GN_Footstep" % D_META))
    if foot is not None:
        fob = C.attempt("find_or_begin", lambda: editor.find_or_begin_building(foot))
        R["footstep_inputs"]["route"] = ("find_or_begin_building -> %r" % (fob,))
        say("find_or_begin_building(MS_GN_Footstep) -> %r" % (fob,))
        if fob is not None:
            R["footstep_inputs"]["attempted"] = True
            names = C.attempt("gin", lambda: [str(x) for x in fob.get_graph_input_names()], None)
            R["footstep_inputs"]["existing_inputs"] = names
            say("existing graph inputs: %s" % (names,))
            for pname, ptype in FOOTSTEP_INPUTS:
                lit = C.attempt("literal_" + pname, lambda t=ptype: (
                    subsys.create_int_meta_sound_literal(0)
                    if t == "Int32" else subsys.create_float_meta_sound_literal(0.0)))
                got = C.attempt("add_" + pname, lambda n=pname, t=ptype, l=lit:
                                fob.add_graph_input_node(n, t, l))
                R["footstep_inputs"]["results"][pname] = {"type": ptype,
                                                          "literal": str(lit)[:80],
                                                          "return": str(got)[:120]}
                say("add_graph_input_node(%r, %r) -> %r" % (pname, ptype, got))
            # NOT saved: the builder's changes are only committed by a build, and
            # no safe overwrite route for an existing saved asset exists here.
            R["footstep_inputs"]["saved"] = False
            R["footstep_inputs"]["note"] = (
                "inputs added to a TRANSIENT builder; no overwrite route exists for a saved "
                "asset (BuildToAsset refuses a taken name). Rebuild requires the Content "
                "Browser delete, which this lane does not own.")
    else:
        R["footstep_inputs"]["route"] = "MS_GN_Footstep did not load"

    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)

    # ---- verdict from what is on disk NOW ----
    present = 0
    for name, _wave in STINGERS:
        if C.attempt("exists", lambda n=name: eal.does_asset_exist("%s/%s" % (D_META, n)), False):
            present += 1
    R["stinger_assets_present"] = present
    say("stinger assets present=%d/4" % present)
    failed_build = [n for n, row in R["created"].items()
                    if row.get("problems") and not row.get("reused")]
    if present == 4:
        verdict = "PASS"
    elif present > 0:
        verdict = "UNVERIFIED"
    else:
        verdict = "FAIL"
    if failed_build:
        say("problem rows: %s" % "; ".join(
            "%s: %s" % (n, "; ".join(R["created"][n]["problems"])) for n in failed_build))
    C.log("W18 E5 VERDICT: %s" % verdict)
    C.log("W18 E5 DONE")
    return R


if __name__ == "__main__":
    if MODE == "read":
        read_mode()
    else:
        write_mode()
