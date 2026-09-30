# -*- coding: utf-8 -*-
"""DECISIVE probe for the cutscene-binding contradiction. Read-only with respect to disk.

THE CONTRADICTION THIS SETTLES
  A fresh-process verifier reports bindings=1 for CS_01_Gate / CS_02_Factory / CS_03_Dawn.
  An earlier check reported binding_count 0 for all three. Both are recorded; nobody
  has said which is right or under what condition each is true.

THE HYPOTHESIS UNDER TEST (from a web lane)
  The project's own root-cause note says the recommended API
  ULevelSequenceEditorSubsystem::AddSpawnableFromClass "returns an empty proxy and
  creates nothing", and therefore that the UE_DEPRECATED
  MovieSceneSequenceExtensions::AddSpawnableFromClass is the one that works.
  The lane instead says the recommended API does not silently no-op -- it errors with
    LogLevelSequenceEditor: Error: AddSpawnableFromClass requires that the requested
    sequence %ls be open in the editor
  and that the real fix is to OPEN the sequence in the editor first, then close it.

WHAT THE ENGINE SOURCE ACTUALLY SAYS (read 2026-09-30, this build)
  Engine/Plugins/MovieScene/LevelSequenceEditor -- NOTE: this is a PLUGIN in 5.8, not
  Engine/Source/Editor/LevelSequenceEditor. The latter path does not exist and a
  search of it returns nothing. Source of truth used here:
    Plugins/MovieScene/LevelSequenceEditor/Source/LevelSequenceEditor/
      Private/LevelSequenceEditorSubsystem.cpp:1647-1680   AddSpawnableFromClass
      Private/LevelSequenceEditorSubsystem.cpp:864-876    GetActiveSequencer
      Private/LevelSequenceEditorSubsystem.cpp:724-732    OnSequencerCreated
      Private/LevelSequenceEditorBlueprintLibrary.cpp:37-45   OpenLevelSequence
      Private/LevelSequenceEditorBlueprintLibrary.cpp:108-114 CloseLevelSequence
      Private/LevelSequenceEditorBlueprintLibrary.cpp:683-686 SetSequencer

  AddSpawnableFromClass has FOUR exit paths, and only ONE of them logs anything:
    :1649-1653  no active sequencer at all        -> return empty proxy, SILENT, no log
    :1655-1659  sequencer has no focused sequence -> return empty proxy, SILENT, no log
    :1661-1665  focused sequence != the argument  -> logs the Error at :1663, empty proxy
    :1667-1671  null ClassToSpawn                 -> logs the Error at :1669, empty proxy
    :1673-1679  SUCCESS -> FSequencerUtilities::CreateBinding, real guid

  So the web lane is RIGHT that the API is not a no-op by design, and it is
  RIGHT that the precondition is "be open in the editor" -- but it is OVER-GENERAL in
  saying the API always errors. It does NOT error in the case that actually occurs
  here. In a headless -ExecutePythonScript run there is no Sequencer at all, so
  GetActiveSequencer() returns nullptr and the call takes the :1650 SILENT branch.
  The project read that silence as "the API is broken" and switched to the
  deprecated extension. The API was never broken; it was never given its precondition.

  Note also :871 -- GetActiveSequencer only returns a sequencer whose FOCUSED sequence
  IsA<ULevelSequence>. And :1661 compares that focused sequence against the argument.

WHAT THIS SCRIPT MEASURES
  For each of the three sequences, the binding count under four states:
    S1 CLOSED           route A (subsystem)   -> baseline + after
    S2 OPEN             route A (subsystem)   -> baseline + after
    S3 CLOSED AGAIN     route A (subsystem)   -> after   (proves S2's result was the
                                                      OPEN state and not call ordering)
    S4 OPEN-THEN-CLOSE  count after closing   -> does the binding survive the close?
  plus route B (the deprecated extension, which is what author_cutscenes.py actually
  uses) for comparison, and the camera_binding_id of the persisted camera cut.

  Head-counting note: get_bindings returns a TArray WRAPPER, not a python list, so
  isinstance(x, list) is False. This script uses len() everywhere and never
  isinstance(). The 29.09 probe_binding_persist.py gated its whole verdict on
  isinstance(..., list) and therefore printed no counts at all -- that is why two
  lanes believed different things about the same run.

SAFETY -- THIS SCRIPT MUST NOT MODIFY THE PROJECT
  It never calls save_asset, save_dirty_packages, save_dirty_packages_with_lease or
  any packaging call. It adds bindings IN MEMORY ONLY, closes every asset editor it
  opened, and the caller hashes the three .uasset files before and after to prove
  nothing was written. The in-memory counts below are DELTAS, not asset state; the
  one number that describes the asset is BASELINE, printed before any mutation.

  Headless viability: this runs under -ExecutePythonScript with the editor KEEPING
  TICKING (FEditorPythonExecuter refuses scripts inside a commandlet, and
  open_level_sequence needs a tick to finish creating the asset editor), so it is a
  slate-post-tick state machine, not a straight-line script.

USAGE
  pwsh -File E:\GNight\_staging\build\run_probe_cutscene_bindings.ps1
  (or drive it by hand: UnrealEditor.exe <uproject> -ExecutePythonScript=<this file>)
"""

import unreal

LOG_TAG = "[GNCUT]"
SEQS = ("CS_01_Gate", "CS_02_Factory", "CS_03_Dawn")
DIR = "/Game/GrandpaNight/Cutscenes/"

# Frame budgets. Opening an asset editor is not guaranteed to be complete in the
# same frame, so every wait is a budget rather than a fixed sleep.
OPEN_BUDGET = 180
CLOSE_BUDGET = 120

_state = {"i": 0, "phase": "START", "wait": 0, "rec": {}, "note": None,
          "finished": False, "tick": None}
_lines = []
_seq = {"asset": None, "seq": None}


def say(msg):
    text = "%s %s" % (LOG_TAG, msg)
    _lines.append(text)
    unreal.log(text)


def keepalive(flag):
    """Set the editor's keep-python-alive flag, tolerating the name change.

    MEASURED 2026-09-30, this build: the C++ class is UEditorPythonScriptingLibrary
    but it is declared
        UCLASS(meta=(ScriptName="EditorPythonScripting"))
    at PythonScriptPlugin/Source/PythonScriptPlugin/Private/EditorUtilities/
    EditorPythonScriptingLibrary.h:12, so the PYTHON name is unreal.EditorPythonScripting.
    unreal.EditorPythonScriptingLibrary does not exist and raises
        AttributeError: module 'unreal' has no attribute 'EditorPythonScriptingLibrary'
    Try both, and report which one answered, rather than letting this kill the run --
    a harness that dies on its own exit call produces no measurement at all.
    """
    for name in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
        cls = getattr(unreal, name, None)
        if cls is None:
            continue
        try:
            cls.set_keep_python_script_alive(bool(flag))
            return name
        except Exception as exc:
            say("  %s.set_keep_python_script_alive(%s) RAISED %s: %s"
                % (name, flag, type(exc).__name__, str(exc)[:70]))
    return None


def binding_count(seq):
    """len() only. get_bindings hands back a TArray wrapper, never a python list."""
    if seq is None:
        return -1
    try:
        return len(unreal.MovieSceneSequenceExtensions.get_bindings(seq))
    except Exception as exc:
        say("  binding_count RAISED %s: %s" % (type(exc).__name__, str(exc)[:90]))
        return -1


def proxy_report(proxy):
    """Distinguish a real proxy from the empty one the silent branch hands back.

    The empty proxy prints as <Struct 'MovieSceneBindingProxy' {binding_id: {},
    sequence: None}> -- binding_id empty AND sequence None. A real one carries a
    non-zero guid and a sequence. report this rather than a bare truthiness check,
    because a handle is not evidence and a count is.
    """
    if proxy is None:
        return "proxy=None"
    raw = getattr(proxy, "binding_id", None)
    seq_ref = getattr(proxy, "sequence", None)
    guid = "?"
    if raw is not None:
        try:
            guid = str(raw.get_editor_property("guid"))
        except Exception:
            guid = "?"
    return "proxy{guid=%s sequence=%s}" % (guid[:34], "None" if seq_ref is None else "set")


def route_a(seq):
    """ULevelSequenceEditorSubsystem::AddSpawnableFromClass. The NON-deprecated route."""
    try:
        inst = unreal.get_editor_subsystem(unreal.LevelSequenceEditorSubsystem)
    except Exception as exc:
        return None, "subsystem-unavailable %s: %s" % (type(exc).__name__, str(exc)[:70])
    try:
        return inst.add_spawnable_from_class(seq, unreal.CineCameraActor), None
    except Exception as exc:
        return None, "RAISED %s: %s" % (type(exc).__name__, str(exc)[:110])


def route_b(seq):
    """MovieSceneSequenceExtensions::AddSpawnableFromClass. What author_cutscenes.py uses."""
    try:
        return unreal.MovieSceneSequenceExtensions.add_spawnable_from_class(
            seq, unreal.CineCameraActor), None
    except Exception as exc:
        return None, "RAISED %s: %s" % (type(exc).__name__, str(exc)[:110])


def sequencer_state():
    """What the engine itself thinks is open. Both of these read the same static
    (CurrentSequencer, set by SetSequencer at LevelSequenceEditorBlueprintLibrary.cpp:683)."""
    out = []
    for fn in ("get_current_level_sequence", "get_focused_level_sequence"):
        try:
            out.append("%s=%s" % (fn.replace("get_", "").replace("_level_sequence", ""),
                                  getattr(unreal.LevelSequenceEditorBlueprintLibrary, fn)()))
        except Exception as exc:
            out.append("%s RAISED %s" % (fn, type(exc).__name__))
    return " ".join(str(x) for x in out)


def report_cut(seq, label):
    """Read the persisted MovieSceneCameraCutTrack and its camera_binding_id.

    bindings=1 is only half a claim. The other half is whether the cut actually
    points at that binding -- the rootcause note's whole point was that an unbound
    camera cut is a broken cutscene even though the sequences are not empty.
    """
    try:
        tracks = unreal.MovieSceneSequenceExtensions.get_tracks(seq)
    except Exception as exc:
        say("  %s: get_tracks RAISED %s" % (label, type(exc).__name__))
        return
    say("  %s: tracks=%d" % (label, len(tracks)))
    for t in tracks:
        tname = type(t).__name__
        try:
            secs = t.get_sections()
        except Exception as exc:
            say("    %s: get_sections RAISED %s" % (tname, type(exc).__name__))
            continue
        say("    %s sections=%d" % (tname, len(secs)))
        for s in secs:
            try:
                cid = s.get_editor_property("camera_binding_id")
            except Exception:
                continue  # event-track sections have no camera_binding_id; expected
            try:
                guid = str(cid.get_editor_property("guid"))
                bname = str(cid.get_editor_property("binding_name"))
            except Exception:
                guid, bname = str(cid)[:40], "?"
            zero = guid.strip("0") == "" and guid != ""
            say("      camera_binding_id guid=%s name=%s %s"
                % (guid[:34], bname, "<-- ALL-ZERO / UNBOUND" if zero else ""))


def close_all():
    """Return to the state this script found: nothing open in any sequencer."""
    try:
        unreal.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
    except Exception:
        pass
    try:
        unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).close_all_asset_editors()
    except Exception:
        pass


def open_seq(seq):
    """LevelSequenceEditorBlueprintLibrary::OpenLevelSequence -> AssetEditorSubsystem::
    OpenEditorForAsset. This is what populates ULevelSequenceEditorSubsystem::Sequencers
    (OnSequencerCreated, :728), which is what GetActiveSequencer() (:864) reads."""
    try:
        return unreal.LevelSequenceEditorBlueprintLibrary.open_level_sequence(seq), None
    except Exception as exc:
        return None, "RAISED %s: %s" % (type(exc).__name__, str(exc)[:110])


def is_open_for(seq):
    for fn in ("get_current_level_sequence", "get_focused_level_sequence"):
        try:
            cur = getattr(unreal.LevelSequenceEditorBlueprintLibrary, fn)()
        except Exception:
            continue
        if cur is not None and cur.get_path_name() == seq.get_path_name():
            return True
    return False


def start_sequence(idx):
    name = SEQS[idx]
    path = DIR + name
    _state["i"] = idx
    _state["rec"] = {}
    close_all()
    asset = unreal.load_asset(path)
    _seq["asset"] = asset
    _seq["seq"] = asset
    say("")
    say("=" * 74)
    say("SEQUENCE %s  (%s)" % (name, path))
    say("=" * 74)
    if asset is None:
        say("  LOAD FAILED -- cannot continue")
        _state["phase"] = "NEXT"
        return
    # The one number that describes the ASSET, taken before anything is mutated.
    _state["rec"]["baseline"] = binding_count(asset)
    say("  BASELINE (asset as it stands on disk, nothing mutated yet): bindings=%d"
        % _state["rec"]["baseline"])
    say("  sequencer state at baseline: %s" % sequencer_state())
    report_cut(asset, "BASELINE")
    _state["phase"] = "S1_CLOSED_ROUTE_A"
    _state["wait"] = CLOSE_BUDGET


def do_s1():
    seq = _seq["seq"]
    say("")
    say("  S1  CLOSED  +  route A (LevelSequenceEditorSubsystem, non-deprecated)")
    say("      sequencer state: %s" % sequencer_state())
    before = binding_count(seq)
    say("      before=%d" % before)
    proxy, err = route_a(seq)
    after = binding_count(seq)
    _state["rec"]["s1_before"] = before
    _state["rec"]["s1_after"] = after
    if err:
        say("      %s" % err)
    say("      %s" % proxy_report(proxy))
    say("      after=%d   DELTA=%+d   -> %s"
        % (after, after - before,
           "CREATED A BINDING" if after > before else "NO-OP (silent)"))
    _state["phase"] = "S2_OPEN_REQ"
    _state["wait"] = 0


def do_s2_open():
    seq = _seq["seq"]
    say("")
    say("  S2  OPEN the sequence, then route A")
    res, err = open_seq(seq)
    say("      open_level_sequence -> %s%s" % (res, "" if err is None else "  " + err))
    _state["phase"] = "S2_OPEN_WAIT"
    _state["wait"] = 0
    _state["open_budget"] = 0


def do_s2_wait():
    _state["open_budget"] = _state.get("open_budget", 0) + 1
    if is_open_for(_seq["seq"]):
        say("      sequencer is open for this sequence after %d frame(s): %s"
            % (_state["open_budget"], sequencer_state()))
        _state["phase"] = "S2_OPEN_ROUTE_A"
        return
    if _state["open_budget"] >= OPEN_BUDGET:
        say("      DID NOT OPEN within %d frames. sequencer state: %s"
            % (OPEN_BUDGET, sequencer_state()))
        say("      -> S2 is INCONCLUSIVE on this build; the precondition cannot be met "
            "from a headless script.")
        _state["phase"] = "S3_CLOSED_AGAIN"
        return
    _state["wait"] = 0


def do_s2_route_a():
    seq = _seq["seq"]
    before = binding_count(seq)
    say("      before=%d" % before)
    proxy, err = route_a(seq)
    after = binding_count(seq)
    _state["rec"]["s2_before"] = before
    _state["rec"]["s2_after"] = after
    if err:
        say("      %s" % err)
    say("      %s" % proxy_report(proxy))
    say("      after=%d   DELTA=%+d   -> %s"
        % (after, after - before,
           "CREATED A BINDING" if after > before else "NO-OP"))
    _state["phase"] = "S4_CLOSE_AFTER"
    _state["wait"] = 0


def do_s4_close():
    say("")
    say("  S4  CLOSE the sequence again, then re-count (does the binding survive?)")
    close_all()
    _state["phase"] = "S4_CLOSE_WAIT"
    _state["wait"] = 0
    _state["close_budget"] = 0


def do_s4_wait():
    _state["close_budget"] = _state.get("close_budget", 0) + 1
    if not sequencer_open():
        after = binding_count(_seq["seq"])
        _state["rec"]["s4_after_close"] = after
        say("      closed after %d frame(s). bindings=%d  (s2_after was %d) -> %s"
            % (_state["close_budget"], after, _state["rec"].get("s2_after", -1),
               "survived the close" if after == _state["rec"].get("s2_after")
               else "CHANGED ON CLOSE"))
        _state["phase"] = "S3_CLOSED_AGAIN"
        return
    if _state["close_budget"] >= CLOSE_BUDGET:
        say("      still open after %d frames" % CLOSE_BUDGET)
        _state["phase"] = "S3_CLOSED_AGAIN"
        return
    _state["wait"] = 0


def sequencer_open():
    for fn in ("get_current_level_sequence", "get_focused_level_sequence"):
        try:
            if getattr(unreal.LevelSequenceEditorBlueprintLibrary, fn)() is not None:
                return True
        except Exception:
            continue
    return False


def do_s3():
    seq = _seq["seq"]
    say("")
    say("  S3  CLOSED AGAIN  +  route A  (control: was S2 the open state, or the order?)")
    say("      sequencer state: %s" % sequencer_state())
    before = binding_count(seq)
    proxy, err = route_a(seq)
    after = binding_count(seq)
    _state["rec"]["s3_before"] = before
    _state["rec"]["s3_after"] = after
    if err:
        say("      %s" % err)
    say("      %s" % proxy_report(proxy))
    say("      before=%d after=%d DELTA=%+d -> %s"
        % (before, after, after - before,
           "CREATED A BINDING" if after > before else "NO-OP (silent)"))
    _state["phase"] = "S5_ROUTE_B"
    _state["wait"] = 0


def do_s5():
    seq = _seq["seq"]
    say("")
    say("  S5  route B, MovieSceneSequenceExtensions (the UE_DEPRECATED one that "
        "author_cutscenes.py actually uses)")
    before = binding_count(seq)
    proxy, err = route_b(seq)
    after = binding_count(seq)
    _state["rec"]["s5_before"] = before
    _state["rec"]["s5_after"] = after
    if err:
        say("      %s" % err)
    say("      %s" % proxy_report(proxy))
    say("      before=%d after=%d DELTA=%+d -> %s"
        % (before, after, after - before,
           "CREATED A BINDING" if after > before else "NO-OP"))
    _state["phase"] = "DONE_SEQ"


def do_done_seq():
    say("")
    say("  SUMMARY %s" % SEQS[_state["i"]])
    r = _state["rec"]
    say("    baseline(asset)   = %s" % r.get("baseline"))
    say("    S1 closed  A      %s -> %s" % (r.get("s1_before"), r.get("s1_after")))
    say("    S2 open    A      %s -> %s" % (r.get("s2_before"), r.get("s2_after")))
    say("    S4 after close    = %s" % r.get("s4_after_close"))
    say("    S3 closed  A      %s -> %s" % (r.get("s3_before"), r.get("s3_after")))
    say("    S5 deprecated B   %s -> %s" % (r.get("s5_before"), r.get("s5_after")))
    _state["phase"] = "NEXT"
    _state["wait"] = 0


def do_api_shape():
    """Record what the build actually exposes, so the deprecation claim is not inherited."""
    say("")
    say("=" * 74)
    say("API SHAPE ON THIS BUILD")
    say("=" * 74)
    for owner, attr in (
            ("LevelSequenceEditorSubsystem", "add_spawnable_from_class"),
            ("MovieSceneSequenceExtensions", "add_spawnable_from_class"),
            ("LevelSequenceEditorBlueprintLibrary", "open_level_sequence"),
            ("LevelSequenceEditorBlueprintLibrary", "close_level_sequence"),
            ("LevelSequenceEditorBlueprintLibrary", "get_current_level_sequence")):
        try:
            holder = getattr(unreal, owner)
            fn = getattr(holder, attr)
            doc = (getattr(fn, "__doc__", "") or "").strip().replace("\n", " ")
            say("  %s.%s" % (owner, attr))
            say("      doc: %s" % (doc[:200] if doc else "(none)"))
            if "deprecat" in doc.lower():
                say("      *** MARKED DEPRECATED IN THE PYTHON DOCSTRING ***")
        except Exception as exc:
            say("  %s.%s -> ABSENT %s: %s" % (owner, attr, type(exc).__name__, str(exc)[:60]))


HANDLERS = {
    # do_api_shape() runs once at module level, before the harness is armed.
    "START": lambda: start_sequence(0),
    "S1_CLOSED_ROUTE_A": do_s1,
    "S2_OPEN_REQ": do_s2_open,
    "S2_OPEN_WAIT": do_s2_wait,
    "S2_OPEN_ROUTE_A": do_s2_route_a,
    "S4_CLOSE_AFTER": do_s4_close,
    "S4_CLOSE_WAIT": do_s4_wait,
    "S3_CLOSED_AGAIN": do_s3,
    "S5_ROUTE_B": do_s5,
    "DONE_SEQ": do_done_seq,
}


def _on_tick(delta):
    global _state
    if _state["finished"]:
        return
    try:
        if _state["wait"] > 0:
            _state["wait"] -= 1
            return
        phase = _state["phase"]
        if phase == "NEXT":
            if _state["i"] + 1 < len(SEQS):
                start_sequence(_state["i"] + 1)
            else:
                finish()
            return
        fn = HANDLERS.get(phase)
        if fn is None:
            say("unknown phase %r -- finishing" % phase)
            finish()
            return
        fn()
    except Exception as exc:
        say("FATAL %s: %s" % (type(exc).__name__, exc))
        try:
            finish()
        except Exception:
            pass


def finish():
    global _state
    if _state["finished"]:
        return
    _state["finished"] = True
    close_all()
    say("")
    say("=" * 74)
    say("PROBE COMPLETE -- %d sequences" % len(SEQS))
    say("REMINDER: BASELINE is the asset. Every other number is an in-memory delta and")
    say("nothing was saved. Hash the three .uasset files to confirm.")
    say("=" * 74)
    if _state["tick"] is not None:
        try:
            unreal.unregister_slate_post_tick_callback(_state["tick"])
        except Exception:
            pass
        _state["tick"] = None
    said = keepalive(False)
    if said is None:
        # The header at EditorPythonScriptingLibrary.h:25 names quit_editor as the
        # supported alternative. Best effort only; if neither works the editor has
        # to be killed by the caller and the numbers in the log are still valid.
        try:
            unreal.SystemLibrary.quit_editor()
            say("keep-alive class absent; used SystemLibrary.quit_editor() instead")
        except Exception as exc:
            say("could not release keep-alive (%s: %s); kill the editor. "
                "THE NUMBERS ABOVE ARE STILL VALID -- they are in the log."
                % (type(exc).__name__, str(exc)[:70]))
    else:
        say("keep-alive released via %s" % said)


try:
    unreal.log("%s ===== probe start: open-vs-closed binding test =====" % LOG_TAG)
    # Report the API surface FIRST and unconditionally. If anything below this line
    # fails, the reader still learns which of the six entry points this build
    # actually exposes -- which is half the answer.
    do_api_shape()
    said = keepalive(True)
    if said is None:
        say("WARNING: no keep-alive class found; the editor may quit before the probe "
            "finishes. Proceeding anyway -- the log is the artefact.")
    _state["tick"] = unreal.register_slate_post_tick_callback(_on_tick)
    say("harness armed; states=%d" % len(SEQS))
except Exception as _exc:  # last-resort artifact
    unreal.log_error("%s FATAL %s: %s" % (LOG_TAG, type(_exc).__name__, _exc))
    keepalive(False)
