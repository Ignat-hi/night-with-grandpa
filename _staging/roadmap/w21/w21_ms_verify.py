r"""
w21_ms_verify.py -- W21 stage 3: a FRESH editor process re-opens the five authored MetaSound
assets and grades them against the contract.

This runs in a new editor process (the runner starts one per stage), so nothing here can be
satisfied by builder state left over from stage 1 or stage 2: every asset is re-opened from
disk and graded.

WHAT IS GATED, AND WITH WHICH INSTRUMENT
----------------------------------------
1. GRAPH INPUTS.  The builder's GetGraphInputNames (MetasoundBuilderBase.h:337) with each
   input's declared type from FindGraphInputNode's OutDataType (:270).  Contract: exactly
   InSurface:Int32, InThreatState:Int32, InIntensity:Float on MS_GN_Footstep; ZERO USER
   inputs on every stinger.  ONE MORE INPUT IS ENGINE-OWNED, NOT CONTRACT: the Source
   template's UE.Source.OnPlay, which CreateSourceBuilder requires
   (MetasoundBuilderSubsystem.cpp:1153-1170) and no script can remove.  Measured 2026-12-10
   (stage-1 log copy); every input gate below compares against contract |
   w21_common.SOURCE_TEMPLATE_INPUTS, and a stinger fails only on inputs BEYOND that set.
2. NODE INSTANCES (best effort, and the limits are named).  The serialized document:
       UMetaSoundSource::RootMetasoundDocument       EditAnywhere   MetasoundSource.h:139-140
         -> document.RootGraph                       EditAnywhere   MetasoundFrontendDocument.h:2065-2066
         -> graph_class.PagedGraphs                  EditAnywhere   :1957-1958
         -> graph.Nodes                              EditAnywhere   :1918-1919
   Per-instance class identity comes from the node's own Name.  The frontend node
   constructor sets Name to the class NAME only -- `Name(InClass.Metadata.GetClassName()
   .Name.ToString())` at MetasoundFrontendDocument.cpp:675-678 -- and the builder's
   AddNodeByClassInternal leaves it alone (its finalizer at
   MetasoundFrontendDocumentBuilder.cpp:1949-1950 is a no-op), so a Wave Player node is
   named "Wave Player", an Add (Audio) node "Add", a Trigger Select (6) node
   "Trigger Select (6)".  Node member properties are plain UPROPERTY() and are NOT
   readable through get_editor_property; the struct's export_text() is the readable route
   (the project already measured export_text on node handles:
   author_audio_zones.py:4359).  The first Name="..." in a node's export is the node's own
   Name; later ones belong to its Interface / InputLiterals.
   Interface members are nodes too, and their Name is set to the member name, not the class
   (SetNodeAndVertexNames at MetasoundFrontendDocumentBuilder.cpp:1254-1262 and :1380-1383).
   A source built by CreateSourceBuilder therefore also contains "On Play" (the input node
   whose output handle CreateSourceBuilder returns, :1153-1170) and, for a one-shot, the
   "On Finished" output node (:1172-1189) plus the audio-output node found by
   FindInterfaceOutputNodes (:1116-1140, named "Audio Out" as the engine's own tests spell
   it -- MetasoundDynamicInterfaceNodeConfigTests.cpp:49).  MEASURED 2026-12-10: those
   interface members serialize under their FULL names -- UE.Source.OnPlay,
   UE.Source.OneShot.OnFinished, UE.OutputFormat.Mono.Audio:0 -- plus an "Input" template
   plumbing node (4 on the footstep, 1 on a stinger); PLUMBING_NAMES carries exactly the
   measured spelling.  Those structural names, the
   user's graph inputs (InSurface / InThreatState / InIntensity on the footstep) and the
   template plumbing ("Reroute"/"UE.Reroute", "Input"/"UE.Input.Template", "Audio
   Analyzer"/"UE.Audio Analyzer" -- MetasoundFrontendNodeTemplateReroute.cpp:181,
   MetasoundFrontendNodeTemplateInput.cpp:121,
   MetasoundFrontendNodeTemplateAudioAnalyzer.cpp:27) are ALLOWLISTED but never required:
   the gate is the exact count of the AUDIO classes, and any other class name is a failure.
   EXPECTED FOOTSTEP CONTENT: 18 Wave Player + 3 RandomInt32 + 3 Trigger Select (6)
   + 1 Trigger Select (3) + 17 Add = 42 content nodes (plus the structural ones above).
   EXPECTED STINGER CONTENT: exactly 1 Wave Player and no other audio node.
   If any node's export_text() is unreadable/unparseable the census is marked
   UNTRUSTWORTHY: the composition gate is then NOT applied (it is named UNVERIFIED in the
   verdict), and the total count still is.
3. BYTES (the brief's secondary check).  The exact set of referenced wave paths, the
   chooser class names and the contract input names.  A package cannot reference a path
   whose string is absent, but the UE name table is DEDUPLICATED, so a count here is
   presence, never instances (design_metasound.md 1.1).
4. FILES ON DISK.  The two ORIGINAL orphans (MS_GN_Stinger, MS_GN_Whisper) are present at
   their ORIGINAL paths with their pre-lane sha256 (untouched -- the lead's 2026-12-10
   correction), and their *_LEGACY_w21 names are ABSENT; MS_GN_Ambience's sha256 equals the
   stage-2 baseline (it was not touched); the footstep's sha256 equals the one stage 1 saved.
   The footstep's own legacy copy is recorded only: its old path carries the rebuilt asset.

PASS only if every gate above holds.  Anything the instruments cannot read is printed as
UNVERIFIED and is not silently converted into either a pass or a fail.
"""

import json
import os
import re
import sys
import traceback

W21_DIR = r"E:\GNight\_staging\roadmap\w21"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
BUILD_DIR = r"E:\GNight\_staging\build"
for p in (W21_DIR, W10A_DIR, BUILD_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402
import author_audio_zones as AZ                                 # noqa: E402
import w21_common as W                                          # noqa: E402

OUT_JSON = os.path.join(W21_DIR, "w21_ms_verify.json")
STAGE1_JSON = os.path.join(W21_DIR, "w21_ms_footstep.json")
STAGE2_JSON = os.path.join(W21_DIR, "w21_ms_stingers.json")

FOOTSTEP = W.D_META + "/MS_GN_Footstep"
FOOTSTEP_LEGACY = "MS_GN_Footstep_LEGACY_w21"

STINGERS = [("MS_GN_Stinger_Approach", "Stinger_Approach"),
            ("MS_GN_Stinger_Whisper", "Stinger_Whisper"),
            ("MS_GN_Stinger_Jumpscare", "Stinger_Jumpscare"),
            ("MS_GN_Stinger_Death", "Stinger_Death")]
ALL_STINGER_WAVES = [w for _n, w in STINGERS]

# The two ORIGINAL orphans stay untouched at these paths (lead correction 2026-12-10); their
# *_LEGACY_w21 names must NOT exist.  The pre-lane sha256 lives in the stage-2 backups.
ORPHANS = ["MS_GN_Stinger", "MS_GN_Whisper"]
BACKUP_DIR = os.path.join(W21_DIR, "backup")

AMB = "MS_GN_Ambience"

INPUT_SPEC = {"InSurface": "Int32", "InThreatState": "Int32", "InIntensity": "Float"}
SURFACE_BANKS = W.SURFACE_BANKS
WAVES_PER_SURFACE = W.WAVES_PER_SURFACE

# Node Names are class NAMES only (see the module docstring for the constructor cite).
EXPECTED_FOOTSTEP_AUDIO = {
    "Wave Player": 18,
    "RandomInt32": 3,
    "Trigger Select (6)": 3,
    "Trigger Select (3)": 1,
    "Add": 17,
}
EXPECTED_FOOTSTEP_CONTENT_TOTAL = sum(EXPECTED_FOOTSTEP_AUDIO.values())   # 42
FOOTSTEP_EXTRA_NAMES = {"InSurface", "InThreatState", "InIntensity"}
# Structural nodes every CreateSourceBuilder graph carries (interface members + template
# plumbing).  Allowlisted, never required -- the gate is the AUDIO class counts.
# MEASURED 2026-12-10 (stage-3 run w21_ms_verify_20261210-022716Z): the interface members
# serialize under their FULL names, not the display names guessed in the first draft --
# UE.Source.OnPlay (input), UE.Source.OneShot.OnFinished (output) and
# UE.OutputFormat.Mono.Audio:0 (the format-specific audio output), plus the template
# "Input" plumbing node.  Those four names are what the census actually printed for every
# one of the five assets; the display-name spellings are kept as harmless extras because an
# allowlist entry is never required.
PLUMBING_NAMES = {"UE.Source.OnPlay", "UE.Source.OneShot.OnFinished",
                  "UE.OutputFormat.Mono.Audio:0", "Input",
                  "On Play", "On Finished", "Audio Out",
                  "Reroute", "UE.Reroute", "UE.Input.Template",
                  "Audio Analyzer", "UE.Audio Analyzer"}

EXPECTED_STINGER_AUDIO = {"Wave Player": 1}

# Names that must exist somewhere in the package's name table.  "Add (Audio)" is
# deliberately NOT here: the class is {UE, Add, Audio} and its display string is built at
# runtime, so the "(Audio)" spelling may legitimately be absent from the package bytes.
CLASS_NEEDLES = ["Wave Player", "Trigger Select (3)", "Trigger Select (6)", "RandomInt32"]


# ------------------------------------------------------------------------------ files / json
def load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh), None
    except Exception as exc:                                      # noqa: BLE001
        return None, "%s: %s" % (type(exc).__name__, str(exc)[:200])


def footstep_wave_names():
    """The 18 names from disk enumeration (stage 1's roster, re-derived from the file list)."""
    eal = AZ._library()
    banks, ok, detail = W.enumerate_footstep_roster(eal)
    names = [wn for b in SURFACE_BANKS for wn in (banks or {}).get(b, [])]
    return names, ok, detail


# ------------------------------------------------------------------------------ census
_NAME_ANY_RE = re.compile(r'Name\s*=\s*"([^"]*)"')


def node_name(txt):
    """The node's own Name from its export text (first Name= occurrence)."""
    m = _NAME_ANY_RE.search(txt)
    return m.group(1) if m else None


def class_census(asset):
    """(counts_by_name|None, total|None, detail|dict, trustworthy|bool).

    counts_by_name maps the node's exported Name to its instance count on the page with the
    most nodes (the root page; extra empty pages cannot be the root).  detail records the
    route, every page's totals, the variants seen and one raw export sample for the receipt.
    """
    detail = {}
    if asset is None:
        return None, None, {"error": "asset is null"}, False
    doc, d1 = W.get_prop(asset, "root_metasound_document", "RootMetasoundDocument")
    if doc is None:
        return None, None, {"error": "root_metasound_document -> %s" % d1}, False
    root, d2 = W.get_prop(doc, "root_graph")
    if root is None:
        return None, None, {"error": "document.root_graph -> %s" % d2}, False
    pages, d3 = W.get_prop(root, "paged_graphs")
    graphs = []
    if pages is not None:
        try:
            graphs = list(pages)
        except Exception:                                         # noqa: BLE001
            graphs = []
    route = "paged_graphs[%d]" % len(graphs)
    if not graphs:
        g, d4 = W.get_prop(root, "graph")
        if g is not None:
            graphs = [g]
            route = "deprecated .graph (%s)" % d4
    if not graphs:
        return None, None, {"error": "no page graph reachable (paged_graphs -> %s)" % d3}, False

    per_page = []
    best = None
    for gi, g in enumerate(graphs):
        nodes, d5 = W.get_prop(g, "nodes")
        if nodes is None:
            per_page.append({"page": gi, "error": d5})
            continue
        try:
            nl = list(nodes)
        except Exception as exc:                                  # noqa: BLE001
            per_page.append({"page": gi, "error": "list failed: %s" % exc})
            continue
        counts = {}
        parsed = 0
        fails = []
        sample = None
        for nd in nl:
            try:
                txt = nd.export_text()
            except Exception as exc:                              # noqa: BLE001
                fails.append("export_text: %s: %s" % (type(exc).__name__, str(exc)[:120]))
                continue
            if sample is None:
                sample = txt[:500]
            nm = node_name(txt)
            key = nm if nm else "?"
            counts[key] = counts.get(key, 0) + 1
            parsed += 1
        per_page.append({"page": gi, "total": len(nl), "parsed": parsed,
                         "failures": len(fails), "first_failure": (fails[0] if fails else None),
                         "counts": counts})
        if best is None or len(nl) > best[1]:
            best = (counts, len(nl), parsed, len(fails), sample)

    detail["route"] = route
    detail["pages"] = per_page
    if best is None:
        return None, None, detail, False
    counts, total, parsed, nfail, sample = best
    detail["sample_export"] = sample
    trustworthy = (total > 0 and parsed == total and nfail == 0 and "?" not in counts)
    return counts, total, detail, trustworthy


def probe_document_api(asset):
    """What the asset itself answers about its document, recorded verbatim."""
    out = {"asset_loaded": asset is not None}
    if asset is None:
        return out
    out["has_get_document_const_access_ptr"] = bool(
        C.attempt("hasattr_get_document_const_access_ptr",
                  lambda: hasattr(asset, "get_document_const_access_ptr"), False))
    try:
        out["dir_document_names"] = [a for a in dir(asset) if "document" in a.lower()][:12]
    except Exception as exc:                                      # noqa: BLE001
        out["dir_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:200])
    return out


def inspect_full(editor, path, needles):
    """W.inspect_meta_asset plus the per-instance census.  Read-only; nothing is saved."""
    rec = W.inspect_meta_asset(editor, path, needles)
    eal = AZ._library()
    asset = None
    try:
        asset = eal.load_asset(path)
    except Exception as exc:                                      # noqa: BLE001
        rec["load_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:300])
    rec["document_api"] = probe_document_api(asset)
    counts, total, detail, trust = class_census(asset)
    rec["census"], rec["census_total"] = counts, total
    rec["census_detail"], rec["census_trustworthy"] = detail, trust
    return rec


# ------------------------------------------------------------------------------ grading
def grade_inputs(rec, spec):
    """spec=None means ZERO USER inputs required (the engine template's own may be present).

    The engine's Source template contributes UE.Source.OnPlay and CreateSourceBuilder cannot
    build without it (MetasoundBuilderSubsystem.cpp:1153-1170; measured 2026-12-10), so the
    expected set is always spec | SOURCE_TEMPLATE_INPUTS and a stinger fails only on inputs
    BEYOND the template.
    """
    fails = []
    names = rec.get("inputs")
    if names is None:
        fails.append("GetGraphInputNames unreadable: %s" % (rec.get("inputs_detail"),))
        return fails
    if spec is None:
        extra = sorted(set(names) - W.SOURCE_TEMPLATE_INPUTS)
        if extra:
            fails.append("user graph inputs present on a one-wave stinger: %r (all=%r)"
                         % (extra, names))
        return fails
    expected = set(spec) | W.SOURCE_TEMPLATE_INPUTS
    if set(names) != expected:
        fails.append("graph inputs %r != contract %r (contract %r + engine template %r)"
                     % (names, sorted(expected), sorted(spec),
                        sorted(W.SOURCE_TEMPLATE_INPUTS)))
        return fails
    types = rec.get("input_types") or {}
    for n, want in sorted(spec.items()):
        got = types.get(n)
        if got is None or str(want).lower() not in str(got).lower():
            fails.append("input %s type %r does not carry %r" % (n, got, want))
    return fails


def grade_census(rec, expected_audio, allowed_extra):
    """Exact per-class instance counts when the census is trustworthy; extras audited."""
    fails = []
    trust = rec.get("census_trustworthy")
    census = rec.get("census")
    total = rec.get("census_total")
    if census is None:
        rec["node_check"] = "UNVERIFIED (%s)" % (
            (rec.get("census_detail") or {}).get("error") or "census unreadable")
        return fails
    left = dict(census)
    for cls, want in sorted(expected_audio.items()):
        have = left.pop(cls, 0)
        if have != want:
            fails.append("node class %r count %d != %d" % (cls, have, want))
    for cls, have in sorted(left.items()):
        if cls in allowed_extra:
            continue
        fails.append("unexpected node class %r x%d" % (cls, have))
    if not trust:
        rec["node_check"] = ("PARTIAL/UNTRUSTWORTHY (parsed %s of %s nodes; composition NOT "
                             "gated)" % (sum(census.values()), total))
    elif fails:
        rec["node_check"] = "CENSUS MISMATCH"
    else:
        rec["node_check"] = "CENSUS exact (%d content nodes + allowed extras)" % sum(
            expected_audio.values())
    return fails


def grade_scan(rec, needles_required, needles_absent, waves_required):
    fails = []
    counts = rec.get("scan")
    if counts is None:
        fails.append("byte scan failed: %s" % (rec.get("scan_error"),))
        return fails
    for k in needles_required:
        if counts.get(k, 0) < 1:
            fails.append("byte scan: %r absent" % k)
    for k in needles_absent:
        if counts.get(k, 0) > 0:
            fails.append("byte scan: %r PRESENT (must be absent)" % k)
    missing = [w for w in waves_required if counts.get(w, 0) < 1]
    if missing:
        fails.append("byte scan: wave refs missing: %s" % missing)
    return fails


# ------------------------------------------------------------------------------ main
def main():
    C.setup_stdout()
    say = W.say
    R = {"started": W.iso(), "stage": "w21_ms_verify", "pid": os.getpid(),
         "assets": {}, "legacy": {}, "problems": [], "checks": []}
    try:
        caps, subsys, editor = W.probe_caps()
        R["probe"] = caps
        for k in sorted(caps):
            say("PROBE %-40s = %s" % (k, caps[k]))
        if editor is None:
            raise AZ.MissingAPI("MetaSoundEditorSubsystem unavailable -- the document builders "
                                "cannot be created, so NOTHING can be verified")
        eal = unreal.EditorAssetLibrary

        s1, s1_err = load_json(STAGE1_JSON)
        s2, s2_err = load_json(STAGE2_JSON)
        R["stage_json"] = {"stage1": (STAGE1_JSON if s1 is not None else s1_err),
                           "stage2": (STAGE2_JSON if s2 is not None else s2_err)}

        wave_names, roster_ok, roster_detail = footstep_wave_names()
        R["roster"] = {"ok": roster_ok, "detail": roster_detail, "waves": wave_names}
        say("ROSTER %s ok=%s waves=%d" % (roster_detail, roster_ok, len(wave_names)))

        # ---- 1. the footstep ----------------------------------------------------------
        fs = inspect_full(editor, FOOTSTEP,
                          wave_names + CLASS_NEEDLES + ["InSurface", "InThreatState",
                                                        "InIntensity", "On Play",
                                                        "UE.Source.OnPlay", "MetaSoundSource"])
        say("INPUTS %s names=%r types=%r" % (FOOTSTEP, fs.get("inputs"), fs.get("input_types")))
        say("NODES  %s count=%s (%s) census=%r total=%s trustworthy=%s"
            % (FOOTSTEP, fs.get("node_count"), fs.get("node_count_detail"),
               fs.get("census"), fs.get("census_total"), fs.get("census_trustworthy")))
        fs["failures"] = []
        fs["failures"] += grade_inputs(fs, INPUT_SPEC)
        fs["failures"] += grade_scan(
            fs, needles_required=(CLASS_NEEDLES + ["InSurface", "InThreatState", "InIntensity",
                                                   "UE.Source.OnPlay"]),
            needles_absent=[], waves_required=wave_names)
        fs["failures"] += grade_census(fs, EXPECTED_FOOTSTEP_AUDIO,
                                       PLUMBING_NAMES | FOOTSTEP_EXTRA_NAMES)
        if not roster_ok:
            fs["failures"].append("footstep roster is not 3 x 6 (%s)" % roster_detail)
        if fs.get("census_total") is not None and not fs.get("census_trustworthy"):
            # total-only cross-check against stage 1's own same-process readback
            s1_count = ((s1 or {}).get("readback") or {}).get("node_count")
            if s1_count is not None and fs["census_total"] != s1_count:
                fs["failures"].append("node total %s != stage-1 readback %s (drift between "
                                      "processes)" % (fs["census_total"], s1_count))
        if s1 is not None:
            fs["sha_matches_stage1"] = ((s1.get("after") or {}).get("sha256")
                                        == (fs.get("file") or {}).get("sha256"))
        fs["ok"] = not fs["failures"]
        R["assets"]["MS_GN_Footstep"] = fs
        say("FOOTSTEP ok=%s failures=%s" % (fs["ok"], fs["failures"]))

        # ---- 2. the four stingers ------------------------------------------------------
        for name, wave in STINGERS:
            path = W.D_META + "/" + name
            rec = inspect_full(editor, path,
                               ALL_STINGER_WAVES + CLASS_NEEDLES + ["On Play", "UE.Source.OnPlay",
                                                                    "MetaSoundSource"]
                               + ["InSurface", "InThreatState", "InIntensity"])
            say("INPUTS %s names=%r types=%r" % (name, rec.get("inputs"), rec.get("input_types")))
            say("NODES  %s count=%s (%s) census=%r total=%s trustworthy=%s"
                % (name, rec.get("node_count"), rec.get("node_count_detail"),
                   rec.get("census"), rec.get("census_total"), rec.get("census_trustworthy")))
            rec["failures"] = []
            rec["failures"] += grade_inputs(rec, None)
            rec["failures"] += grade_scan(
                rec, needles_required=["Wave Player", "UE.Source.OnPlay"],
                needles_absent=[w for w in ALL_STINGER_WAVES if w != wave]
                + ["Trigger Select (3)", "Trigger Select (6)", "RandomInt32",
                   "InSurface", "InThreatState", "InIntensity"],
                waves_required=[wave])
            rec["failures"] += grade_census(rec, EXPECTED_STINGER_AUDIO, PLUMBING_NAMES)
            if s2 is not None:
                s2rec = (((s2.get("targets") or {}).get(name) or {}).get("record") or {})
                rec["sha_matches_stage2"] = ((s2rec.get("file") or {}).get("sha256")
                                             == (rec.get("file") or {}).get("sha256"))
                s2count = s2rec.get("node_count")
                if (s2count is not None and rec.get("census_total") is not None
                        and rec["census_total"] != s2count):
                    rec["failures"].append("node total %s != stage-2 readback %s"
                                           % (rec["census_total"], s2count))
            rec["ok"] = not rec["failures"]
            R["assets"][name] = rec
            say("STINGER %-26s ok=%s failures=%s" % (name, rec["ok"], rec["failures"]))

        # ---- 3. the two ORIGINAL orphans are present and UNTOUCHED ---------------------
        # Lead correction 2026-12-10: nothing is moved, renamed or deleted.  The gate is
        # (a) the original path exists, (b) its sha256 equals the pre-lane backup, and
        # (c) the *_LEGACY_w21 name does NOT exist.  The footstep's legacy copy is recorded
        # only: its old path carries the REBUILT asset by design.
        for old in ORPHANS:
            old_info = W.file_info(W.D_META + "/" + old)
            legacy_info = W.file_info(W.D_META + "/" + old + "_LEGACY_w21")
            bak = os.path.join(BACKUP_DIR, old + ".uasset.bak")
            expected = W.sha256_file(bak) if os.path.exists(bak) else None
            sha_untouched = (expected is not None
                             and old_info.get("sha256") == expected)
            entry = {"old": old, "file": old_info, "legacy_name_file": legacy_info,
                     "expected_sha256": expected, "sha_untouched": sha_untouched,
                     "ok": bool(old_info.get("exists")) and not legacy_info.get("exists")
                           and sha_untouched}
            R["legacy"][old] = entry
            say("ORPHAN %-22s present=%s sha_untouched=%s legacy_name_present=%s ok=%s"
                % (old, old_info.get("exists"), sha_untouched,
                   legacy_info.get("exists"), entry["ok"]))
            if not entry["ok"]:
                R["problems"].append("orphan not untouched: %s (present=%s sha_untouched=%s "
                                     "legacy_name_present=%s)"
                                     % (old, old_info.get("exists"), sha_untouched,
                                        legacy_info.get("exists")))
        fs_legacy = W.file_info(W.D_META + "/" + FOOTSTEP_LEGACY)
        R["legacy"][FOOTSTEP_LEGACY] = {"old": "MS_GN_Footstep", "new": FOOTSTEP_LEGACY,
                                        "new_file": fs_legacy,
                                        "ok": None,
                                        "note": "recorded only: the old path carries the "
                                                "rebuilt live asset by design"}
        say("LEGACY %-22s -> %s present=%s (recorded; the old path carries the rebuilt asset)"
            % ("MS_GN_Footstep", FOOTSTEP_LEGACY, fs_legacy.get("exists")))

        # the three live targets the old names must NOT shadow
        for live in ("MS_GN_Footstep",) + tuple(n for n, _w in STINGERS):
            exists = bool(C.attempt("live_exists_" + live,
                                    lambda p=W.D_META + "/" + live: eal.does_asset_exist(p),
                                    False))
            R.setdefault("live", {})[live] = exists
            if not exists:
                R["problems"].append("live asset missing: %s" % live)

        # ---- 4. ambience: untouched, compared by hash ---------------------------------
        amb_now = W.file_info(W.D_META + "/" + AMB)
        amb_base = (s2 or {}).get("ambience") or {}
        R["ambience"] = {"now": amb_now, "stage2": amb_base}
        if not amb_now.get("exists"):
            R["problems"].append("MS_GN_Ambience absent")
        elif amb_base.get("sha256"):
            R["ambience"]["sha_unchanged"] = amb_base["sha256"] == amb_now.get("sha256")
            if not R["ambience"]["sha_unchanged"]:
                R["problems"].append("MS_GN_Ambience CHANGED since stage 2 (sha256 differs)")
        else:
            R["ambience"]["sha_unchanged"] = None
            say("AMBIENCE baseline hash unavailable (stage-2 json) -- UNVERIFIED, not failed")

        # ---- verdict -------------------------------------------------------------------
        a = R["assets"]
        foot_ok = bool(a.get("MS_GN_Footstep", {}).get("ok"))
        sting_ok = sum(1 for n, _w in STINGERS if a.get(n, {}).get("ok"))
        legacy_ok = sum(1 for e in R["legacy"].values() if e.get("ok") is True)
        node_checks = {n: a[n].get("node_check") for n in a}
        unverified = [n for n in a if str(a[n].get("node_check", "")).startswith("UNVERIFIED")
                      or str(a[n].get("node_check", "")).startswith("PARTIAL")]
        ok = (foot_ok and sting_ok == len(STINGERS) and legacy_ok == len(ORPHANS)
              and not R["problems"]
              and R["ambience"].get("sha_unchanged") is not False)
        R["verdict"] = {"footstep_ok": foot_ok, "stingers_ok": sting_ok,
                        "legacy_ok": legacy_ok, "problems": len(R["problems"]),
                        "ambience_sha_unchanged": R["ambience"].get("sha_unchanged"),
                        "node_checks": node_checks, "unverified_nodes": unverified}
        try:
            C.write_json(OUT_JSON, R)
        except Exception as exc:                                  # noqa: BLE001
            say("JSON WRITE FAILED: %s: %s" % (type(exc).__name__, str(exc)[:300]))
        say("W21 VERIFY DONE")
        W.verdict("W21 VERIFY VERDICT: %s footstep=%s stingers=%d/%d orphans=%d/%d "
                  "ambience_untouched=%s nodes=%s unverified=%s problems=%d"
                  % ("PASS" if ok else "FAIL", foot_ok, sting_ok, len(STINGERS), legacy_ok,
                     len(ORPHANS), R["ambience"].get("sha_unchanged"), node_checks,
                     unverified or "none", len(R["problems"])))
        return R
    except Exception as exc:                                      # noqa: BLE001
        tb = traceback.format_exc()
        R["problems"].append("%s: %s" % (type(exc).__name__, str(exc)[:600]))
        R["traceback"] = tb[-2000:]
        say("FAILURE %s: %s" % (type(exc).__name__, str(exc)[:600]))
        try:
            C.write_json(OUT_JSON, R)
        except Exception as exc3:                                 # noqa: BLE001
            say("JSON WRITE FAILED: %s: %s" % (type(exc3).__name__, str(exc3)[:300]))
        say("W21 VERIFY DONE")
        W.verdict("W21 VERIFY VERDICT: FAIL problems=%d first=%s"
                  % (len(R["problems"]), R["problems"][0][:300]))
        return R


if __name__ == "__main__":
    main()
