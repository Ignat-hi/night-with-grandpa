r"""
w21_common.py -- shared helpers for the W21 MetaSound authoring wave.

Owned by the W21 lane (E:\GNight\_staging\roadmap\w21).  Not a stage script; imported by
w21_ms_footstep.py / w21_ms_stingers.py / w21_ms_verify.py, each of which runs INSIDE the
editor through E:\GNight\_staging\roadmap\w19\w19_run.ps1 with -ScriptPath overrides
(one editor process per stage, route 'file', -ExecutePythonScript).

WHAT IS MEASURED HERE, AND THE INSTRUMENT LIMITS
-----------------------------------------------
* BYTE SCAN.  A UE package's NAME TABLE is plain bytes (latin-1 safe) and it is
  DEDUPLICATED: "Wave Player" appearing once means the CLASS NAME exists once, never that
  one node INSTANCE exists.  The load-bearing directions are (a) ABSENCE -- a graph cannot
  hold a node class whose name is not in its package, and (b) the exact SET of referenced
  asset paths.  design_metasound.md 1.1 states the same limit and proves the instrument on
  a positive/negative control in the same corpus.
* DOCUMENT NODE COUNT.  Attempted through the asset's own serialized document:
      UMetaSoundSource::RootMetasoundDocument   UPROPERTY(EditAnywhere)  MetasoundSource.h:139-140
        -> FMetasoundFrontendDocument.RootGraph        UPROPERTY(EditAnywhere)  :2065-2066
        -> FMetasoundFrontendGraphClass.PagedGraphs    UPROPERTY(EditAnywhere)  :1957-1958
        -> FMetasoundFrontendGraph.Nodes               UPROPERTY(EditAnywhere)  :1918-1919
  A property is script-visible to get_editor_property when it carries an editor specifier;
  the 2026-12-08 PhysicsAsset failure was a property with NO specifier at all (AGENTS.md 4,
  PhysicsAsset row), which is not this case.  The brief names GetDocumentConstAccessPtr()
  (MetasoundSource.h:363) -- that returns a raw C++ pointer, is expected NOT to be
  pythonized, and is probed and recorded either way; the property route above is the
  documented fallback and every probe names which route answered.
* GRAPH INPUTS come from the builder itself (GetGraphInputNames,
  MetasoundBuilderBase.h:337) and their TYPES from FindGraphInputNode's OutDataType
  out-parameter (:270).  This is the authoritative in-editor check; the byte scan is the
  secondary check the brief asks for.
* Everything that can fail raises through AZ's own helpers (GraphError / MissingAPI) and is
  caught by the stage, which prints a FAIL verdict instead of a traceback-only log.
"""

import hashlib
import os
import re
import time

import author_audio_zones as AZ

CONTENT_ROOT = r"E:\GNight\Content"
D_META = "/Game/Audio/MetaSound"
D_SFX = "/Game/Audio/SFX"

# The engine's own source template contributes ONE graph input of its own, named for the
# interface member: UE.Source.OnPlay.  MEASURED 2026-12-10 (stage-1 run, editor log copy
# _staging/roadmap/w21/logs/w21_ms_footstep_20261210-020105Z.log.copy): after the three
# contract inputs were added, GetGraphInputNames read back
#     ['UE.Source.OnPlay', 'InSurface', 'InThreatState', 'InIntensity'].
# The engine source says why: CreateSourceBuilder builds the root graph from the Source
# template and REQUIRES its OnPlay input (MetasoundBuilderSubsystem.cpp:1153-1170); the
# one-shot OnFinished is a graph OUTPUT (:1172-1189).  The template input cannot be
# removed, so "exactly three graph inputs" (design 3.1) is refuted by measurement: the
# contract is the three USER inputs PLUS this engine-owned one.  Every input-name gate in
# this wave compares against contract_inputs | SOURCE_TEMPLATE_INPUTS.
SOURCE_TEMPLATE_INPUTS = {"UE.Source.OnPlay"}


# ----------------------------------------------------------------------------- output
def say(msg=""):
    line = "[w21] " + str(msg)
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))


def verdict(line):
    """The stage's final verdict line -- printed bare so the runner's regex sees it whole."""
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))


def iso():
    return time.strftime("%Y-%m-%d %H:%M:%S")


# ----------------------------------------------------------------------------- files
def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def content_path(package_path):
    r"""/Game/Audio/MetaSound/MS_X -> E:\GNight\Content\Audio\MetaSound\MS_X.uasset"""
    if not package_path or not package_path.startswith("/Game/"):
        return None
    return os.path.join(CONTENT_ROOT, package_path[len("/Game/"):].replace("/", "\\")) + ".uasset"


def file_info(package_path):
    path = content_path(package_path)
    if path is None:
        return {"exists": False, "error": "not a /Game/ path"}
    if not os.path.exists(path):
        return {"exists": False, "path": path}
    st = os.stat(path)
    return {
        "exists": True,
        "path": path,
        "bytes": st.st_size,
        "mtime": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(st.st_mtime)),
        "sha256": sha256_file(path),
    }


def scan(package_path, needles):
    """Count each needle in the package bytes.  Returns (counts_dict, error_or_None).

    latin-1 with replacement never raises on binary, and every needle here is ASCII.
    """
    path = content_path(package_path)
    try:
        with open(path, "rb") as fh:
            blob = fh.read()
    except OSError as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)
    text = blob.decode("latin-1", "replace")
    return {n: text.count(n) for n in needles}, None


# ----------------------------------------------------------------------------- properties
def get_prop(obj, *names):
    """get_editor_property over candidate (pythonized) names.  Returns (value, used_or_detail)."""
    last = None
    for nm in names:
        try:
            return obj.get_editor_property(nm), nm
        except Exception as exc:                                  # noqa: BLE001
            last = "%s: %s" % (type(exc).__name__, str(exc)[:160])
    return None, "unreadable (%s)" % last


def document_node_count(asset):
    """(count_or_None, detail).  See the module docstring for the property chain and cites."""
    if asset is None:
        return None, "asset is null"
    doc, used = get_prop(asset, "root_metasound_document", "RootMetasoundDocument")
    if doc is None:
        return None, "asset.root_metasound_document -> %s" % used
    root, used2 = get_prop(doc, "root_graph")
    if root is None:
        return None, "document.root_graph -> %s" % used2
    pages, used3 = get_prop(root, "paged_graphs")
    graph = None
    route = None
    if pages is not None:
        try:
            pl = list(pages)
        except Exception:                                         # noqa: BLE001
            pl = []
        if pl:
            graph = pl[0]
            route = "PagedGraphs[0] of %d page(s)" % len(pl)
    if graph is None:
        g2, used4 = get_prop(root, "graph")
        if g2 is not None:
            graph = g2
            route = "deprecated .graph via %s" % used4
    if graph is None:
        return None, "no page graph reachable (paged_graphs -> %s)" % used3
    nodes, used5 = get_prop(graph, "nodes")
    if nodes is None:
        return None, "%s.nodes -> %s" % (route, used5)
    try:
        return len(nodes), "%s; nodes via %s" % (route, used5)
    except Exception as exc:                                      # noqa: BLE001
        return None, "len(nodes) failed under %s: %s" % (route, exc)


# ----------------------------------------------------------------------------- builder
def begin_building(editor, asset):
    """(builder_or_None, detail).  Unpacks FindOrBeginBuilding's tuple BY TYPE.

    MEASURED (w18 E5, 2026-12-09): find_or_begin_building returns a TUPLE
    (builder, EMetaSoundBuilderResult); calling a builder method on the tuple raised
    "'tuple' object has no attribute 'add_graph_input_node'" and the w18 probe therefore
    measured nothing.  The builder is the element whose type name contains "Builder" and
    neither "Handle" nor "Result" -- the 2026-09-29 unpack bug was exactly a "Builder"
    substring test that matched both handle structs too (author_audio_zones.py:4190-4205).
    """
    try:
        ret = editor.find_or_begin_building(asset)
    except Exception as exc:                                      # noqa: BLE001
        return None, "find_or_begin_building raised %s: %s" % (type(exc).__name__, str(exc)[:300])
    vals = list(ret) if isinstance(ret, tuple) else [ret]
    builder = None
    result = None
    for v in vals:
        if v is None:
            continue
        tn = type(v).__name__
        if "Result" in tn:
            result = repr(v)
            continue
        if "Builder" in tn and "Handle" not in tn:
            builder = v
    return builder, "raw=%r result=%s" % (ret, result)


def graph_input_names(builder):
    """(names_list_or_None, detail) from the builder's own GetGraphInputNames (:337)."""
    if builder is None:
        return None, "builder is null"
    fn, _nm = AZ.resolve_method(builder, "get_graph_input_names", "get_graph_input_names")
    if fn is None:
        return None, "get_graph_input_names missing on the builder"
    try:
        ret = fn()
    except Exception as exc:                                      # noqa: BLE001
        return None, "get_graph_input_names raised %s: %s" % (type(exc).__name__, str(exc)[:300])
    vals, ok = AZ._unpack(ret)
    if not ok:
        return None, "get_graph_input_names reported failure (%r)" % (ret,)
    if not vals:
        return [], "returned no array (raw=%r)" % (ret,)
    try:
        return [str(x) for x in vals[0]], "raw=%r" % (ret,)
    except Exception as exc:                                      # noqa: BLE001
        return None, "iteration failed: %s (raw=%r)" % (exc, ret)


def graph_input_types(builder, names):
    """{name: (type_or_UNKNOWN, detail)} from FindGraphInputNode's OutDataType (:270)."""
    out = {}
    if builder is None:
        return {n: ("UNKNOWN", "builder is null") for n in names}
    fn, _nm = AZ.resolve_method(builder, "find_graph_input_node", "find_graph_input_node")
    if fn is None:
        return {n: ("UNKNOWN", "find_graph_input_node missing on the builder") for n in names}
    for n in names:
        try:
            ret = fn(n)
        except Exception as exc:                                  # noqa: BLE001
            out[n] = ("UNKNOWN", "raised %s: %s" % (type(exc).__name__, str(exc)[:200]))
            continue
        vals, ok = AZ._unpack(ret)
        dtype = None
        for v in vals:
            tn = type(v).__name__
            if isinstance(v, str) or tn in ("Name", "str"):
                dtype = str(v)
        out[n] = (dtype if dtype else "UNKNOWN",
                  "ok=%s types=%s" % (ok, [type(v).__name__ for v in vals]))
    return out


def pick_output_handle(vals):
    """The FMetaSoundBuilderNodeOutputHandle among a call's return values, by type name."""
    U = AZ.require_editor()
    cls = getattr(U, "MetaSoundBuilderNodeOutputHandle", None)
    if cls is not None:
        for v in vals:
            try:
                if isinstance(v, cls):
                    return v
            except Exception:                                     # noqa: BLE001
                continue
    for v in vals:
        if "OutputHandle" in type(v).__name__:
            return v
    return None


def float_literal(subsys, value):
    """(literal_or_None, status).  Dedicated FLOAT literal -- see the note.

    AZ._meta_literal_float tries CreateBoolMetaSoundLiteral FIRST (it was written for the
    Wave Player's bool 'Loop' pin), and a bool literal is the wrong default for an
    InIntensity:Float graph input.  So the float factory is resolved directly here.
    """
    for fname in ("create_float_meta_sound_literal", "create_float_metasound_literal"):
        fn, _nm = AZ.resolve_method(subsys, fname)
        if fn is None:
            continue
        try:
            lit, ok = AZ._unpack(fn(float(value)))
        except Exception as exc:                                  # noqa: BLE001
            return None, "%s(%r) raised %s: %s" % (fname, value, type(exc).__name__, str(exc)[:200])
        if ok and lit:
            return lit[0], "ok"
        return None, "%s(%r) returned no literal (ok=%r)" % (fname, value, ok)
    return None, ("CreateFloatMetaSoundLiteral MISSING on unreal.MetaSoundBuilderSubsystem "
                  "(MetasoundBuilderSubsystem.h:207-208)")


def split_create_returns(U, vals):
    """Split CreateSourceBuilder's five returns BY CLASS (the 2026-09-29 lesson).

    Returns dict(builder, on_play, on_finished, audio_ins, result).  The audio-out array
    arrives as a UE Array wrapper, not a Python list, so anything sequence-like that is not
    one of the four known classes is consumed as that array (author_audio_zones.py:4246-4269).
    """
    out = {"builder": None, "on_play": None, "on_finished": None,
           "audio_ins": [], "result": None}
    for v in vals:
        if v is None:
            continue
        matched = None
        for cname in ("MetaSoundSourceBuilder", "MetaSoundBuilderNodeOutputHandle",
                      "MetaSoundBuilderNodeInputHandle", "MetaSoundBuilderResult"):
            cls = getattr(U, cname, None)
            if cls is None:
                continue
            try:
                if isinstance(v, cls):
                    matched = cname
                    break
            except Exception:                                     # noqa: BLE001
                continue
        if matched == "MetaSoundSourceBuilder":
            out["builder"] = v
        elif matched == "MetaSoundBuilderNodeOutputHandle":
            out["on_play"] = v
        elif matched == "MetaSoundBuilderNodeInputHandle":
            out["on_finished"] = v
        elif matched == "MetaSoundBuilderResult":
            out["result"] = v
        else:
            tn = type(v).__name__
            if hasattr(v, "__len__") and hasattr(v, "__iter__"):
                try:
                    out["audio_ins"] = list(v)
                except Exception:                                 # noqa: BLE001
                    pass
    if out["builder"] is None:
        for v in vals:
            if v is None:
                continue
            tn = type(v).__name__
            if "Builder" in tn and "Handle" not in tn and "Result" not in tn:
                out["builder"] = v
                break
    return out


# ----------------------------------------------------------------------------- probes
def probe_caps():
    """(caps_dict, builder_subsystem, editor_subsystem), recording what actually answered.

    Includes the brief's own `ConnectGraphInputNode` name: on this 5.9 build there is NO
    such UFUNCTION.  The connection call is ConnectNodes (MetasoundBuilderBase.h:197, with
    the node/name overload at :237); ConnectGraphInputToNode (:235) is C++-only and carries
    no UFUNCTION macro, so Python cannot call it.  Probed so the log records the answer.
    """
    U = AZ.require_editor()
    P = {}
    for name in ("MetaSoundBuilderSubsystem", "MetaSoundEditorSubsystem", "MetaSoundSource",
                 "MetaSoundBuilderResult", "MetaSoundNodeHandle",
                 "MetaSoundBuilderNodeOutputHandle", "MetaSoundBuilderNodeInputHandle",
                 "MetasoundFrontendClassName", "MetaSoundFrontendLiteral"):
        P["has_" + name] = hasattr(U, name)
    subsys = None
    editor = None
    try:
        subsys = U.get_engine_subsystem(U.MetaSoundBuilderSubsystem)
    except Exception as exc:                                      # noqa: BLE001
        P["builder_subsystem_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:200])
    try:
        editor = U.get_editor_subsystem(U.MetaSoundEditorSubsystem)
    except Exception as exc:                                      # noqa: BLE001
        P["editor_subsystem_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:200])
    if subsys is not None:
        for fn in ("create_source_builder", "create_int_meta_sound_literal",
                   "create_float_meta_sound_literal", "create_object_meta_sound_literal",
                   "find_source_builder", "connect_graph_input_node"):
            P["subsys_" + fn] = hasattr(subsys, fn)
    if editor is not None:
        for fn in ("build_to_asset", "find_or_begin_building",
                   "find_or_create_graph_input_metadata", "connect_graph_input_node"):
            P["editor_" + fn] = hasattr(editor, fn)
    return P, subsys, editor


# ----------------------------------------------------------------------------- shared inspection
def inspect_meta_asset(editor, path, needles):
    """One asset's full evidence record: file, byte scan, builder inputs/types, node count.

    Read-only.  FindOrBeginBuilding returns a builder against the asset's document; nothing
    is ever saved from an inspect, so the asset on disk is untouched by this function.
    """
    rec = {"path": path, "file": file_info(path)}
    if not rec["file"].get("exists"):
        return rec
    counts, err = scan(path, needles)
    rec["scan"], rec["scan_error"] = counts, err
    eal = AZ._library()
    asset = None
    try:
        asset = eal.load_asset(path)
    except Exception as exc:                                      # noqa: BLE001
        rec["load_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:300])
    b, d = begin_building(editor, asset) if asset is not None else (None, "asset did not load")
    rec["builder_detail"] = d
    names, nd = graph_input_names(b) if b is not None else (None, d)
    rec["inputs"], rec["inputs_detail"] = names, nd
    rec["input_types"] = ({k: v[0] for k, v in graph_input_types(b, names).items()}
                          if (b is not None and names) else {})
    rec["node_count"], rec["node_count_detail"] = document_node_count(asset)
    return rec


# ----------------------------------------------------------------------------- shared roster
SURFACE_BANKS = ("WetConcrete", "Gravel", "MetalGrate")
WAVES_PER_SURFACE = 6

FOOTSTEP_RE = re.compile(r"^Footstep_(WetConcrete|Gravel|MetalGrate)_(\d{2})$")


def enumerate_footstep_roster(eal):
    """({surface: [wave names sorted]}, all_ok, detail) from the live Content tree.

    Never invents a wave name: the roster IS the measurement, and a bank that is not
    exactly WAVES_PER_SURFACE long fails the stage before anything is authored.
    """
    try:
        listed = eal.list_assets(D_SFX)
    except Exception as exc:                                      # noqa: BLE001
        return None, False, "list_assets(%s) raised %s: %s" % (D_SFX, type(exc).__name__, str(exc)[:200])
    banks = {b: [] for b in SURFACE_BANKS}
    others = []
    for obj in listed:
        leaf = str(obj).split(".")[0].rsplit("/", 1)[-1]
        m = FOOTSTEP_RE.match(leaf)
        if m:
            banks[m.group(1)].append(leaf)
        elif leaf.startswith("Footstep_"):
            others.append(leaf)
    for b in banks:
        banks[b].sort()
    total = sum(len(v) for v in banks.values())
    ok = all(len(banks[b]) == WAVES_PER_SURFACE for b in SURFACE_BANKS)
    detail = ("total=%d banks=%s other Footstep_* ignored=%s"
              % (total, {b: len(banks[b]) for b in SURFACE_BANKS}, sorted(others)))
    return banks, ok, detail
