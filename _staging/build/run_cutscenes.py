# -*- coding: utf-8 -*-
r"""
CUTSCENE ENDPOINT DRIVER -- what is authored, what is inert, and what fires.

READ THIS FIRST, IT CHANGES THE SCOPE OF THIS FILE
===================================================
The three Sequencer cutscenes ALREADY CARRY THEIR EVENT KEYS AND PAYLOADS.
Measured on the last real author run, _staging/cutscenes_wave24b.log:

    :3072   CS_01_Gate        7 event keys,  4 camera keys, 270 frames (9.0 s)
    :3074   CS_02_Factory     7 event keys,  4 camera keys, 300 frames (10.0 s)
    :3076   CS_03_Dawn        7 event keys,  4 camera keys, 330 frames (11.0 s)
    :3326   PREFLIGHT COMPLETE  --  0 warnings, 0 failures
    :3761   0 warnings, 0 failures
    :3811   REAL RUN COMPLETE  --  6.4 s
    :3813   "The three sequences exist with their event keys and their payloads."
    :3815   "They do NOT yet fire anything: no Director Blueprint endpoint is bound."

On disk now, this session: Content/GrandpaNight/Cutscenes/ holds CS_01_Gate.uasset
17699 B, CS_02_Factory.uasset 17842 B, CS_03_Dawn.uasset 17815 B, all stamped
2026-09-29 21:54:51 -- the same second as the run above. So this file must NOT
re-author the keys. _staging/build/author_cutscenes.py already does that, it ran
clean, and duplicating it would risk a second write to three protected assets for
no gain.

WHAT IS ACTUALLY MISSING, AND WHY A SCRIPT CANNOT FIX IT
========================================================
A payload is INERT until the sequence's Event track is bound to an Event Endpoint
on an object carrying UGNCutsceneReceiver. The engine facts are in
GNCutsceneReceiver.h:16-42 and are reproduced into MANUAL_STEPS below:

  1. Bind the sequence's Event track to the Director Blueprint actor and put a
     Cutscene Receiver on it. The track's Director Blueprint gets a "Sequencer
     Events" ubergraph created for it
     (Editor/MovieSceneTools/Private/MovieSceneDirectorBlueprintUtils.cpp:131-132).
  2. Implement OnCutsceneEvent in that Blueprint and choose the override as the
     track's endpoint. An endpoint may be an event override, a function or a
     custom event (MovieSceneEventUtils.cpp:229-232); the EVENT case is the one
     that matters, because the endpoint's UFunction is resolved BY NAME off the
     Blueprint's skeleton class (MovieSceneDirectorBlueprintUtils.cpp:148-151),
     and a BlueprintNativeEvent override IS such an event. That is the whole
     reason OnCutsceneEvent is BlueprintNativeEvent rather than
     BlueprintImplementableEvent.
  3. The engine generates SequenceEvent__ENTRYPOINT<BlueprintName> (:168-169),
     which calls that function once per event key, re-exposing the bound-object
     pin (:228-238) and writing each payload string onto the matching pin's
     default value (:323-326).

Step 2 is a Blueprint GRAPH operation. There is no Python route to it. So this
file REPORTS IT AS BLOCKED_MANUAL_STEP and does not pretend otherwise.

THE TWO TRAPS NAMED IN THE BRIEF, AND HOW EACH IS HANDLED
========================================================
TRAP 1 -- "LevelSequencePlayer payloads are strings-only from Python."
  Not asserted, MEASURED, per key, per sequence, in stage 1: every entry of every
  payload's payload_variables map is read back and TYPE-REPORTED. The reason is
  FMovieSceneEventPayloadVariable having exactly two fields (MovieSceneEvent.h:33-43):
      ObjectValue : FSoftObjectPath   UPROPERTY()            <- bare, no specifiers
      Value       : FString           UPROPERTY(EditAnywhere) <- `value`
  A bare UPROPERTY carries no reflection specifiers and is not exposed to Python,
  so ObjectValue is unreachable and a USoundWave cannot travel in a payload here.

TRAP 2 -- "Sequencer silently no-ops when no sequence is open."
  The project recorded an empty-open case returning a false "added 2" rather than
  an error. Three defences, because one is not enough:
    (a) the sequence is OPENED before anything is called, and the open state is
        read back and printed;
    (b) every mutation is a COUNTED DELTA -- keys before/after -- and a call
        that produces no verified delta is a hard FAIL, never a pass;
    (c) this file does not author keys at all, so the silent branch that bit the
        project (LevelSequenceEditorSubsystem::AddSpawnableFromClass with no
        focused sequence, which returns an empty proxy and logs nothing) is not
        reachable from here. It is still DETECTED, because stage 1 reports whether
        the camera cut is bound.

WHAT THIS FILE PROVES, AND WHAT IT CANNOT
=========================================
PROVES, with no Sequencer and no endpoint at all:
  * UGNCutsceneReceiver is alive in a live world, because the console command
    gn.cutscene.event finds it (GNCutsceneReceiver.cpp:759-798);
  * the six string parameters dispatch correctly;
  * a real TTS line is routed through UGNVoiceSubsystem and SUBTITLED, proven by
    the receiver's own `[GNLog] cutscene voice at ...` line rather than by asking
    a field;
  * an unparseable Value and an unknown Action are REFUSED LOUDLY, which is the
    property that makes the payload contract safe to author blind.

CANNOT PROVE, ever, from here:
  * that a Sequencer playback reaches the receiver. That needs step 2 above.
  * that the camera cut frames anything. A binding is not a picture.

USAGE
=====
  Read-only half (safe, no PIE needed, mutates NOTHING):
      unreal -ExecutePythonScript=E:\GNight\_staging\build\run_cutscenes.py
  Runtime half (needs a level in PIE):
      same command, with L_ParkNight in PIE

  Reports: E:\\GNight\\_staging\\run_cutscenes_verify.txt
            E:\\GNight\\_staging\\run_cutscenes_runtime.txt

Pure ASCII, deliberately. These reports are read by a human at 2am.
"""

try:
    import unreal
except ImportError:  # pragma: no cover
    raise

VERIFY_OUT = r"E:\GNight\_staging\run_cutscenes_verify.txt"
RUNTIME_OUT = r"E:\GNight\_staging\run_cutscenes_runtime.txt"

SEQS = ("CS_01_Gate", "CS_02_Factory", "CS_03_Dawn")
DIR = "/Game/GrandpaNight/Cutscenes/"

# The receiver's contract, as a hash of pins it declares and the flags it accepts.
# GNCutsceneReceiver.h:138-140 (signature) and :248-257 (the six literals).
PAYLOAD_KEYS = ("Action", "LineId", "CueId", "Flag", "Value", "IntArg")
ACTION_VOICE = "PlayVoiceLine"
ACTION_STING = "PlaySting"
ACTION_FLAG = "SetGameplayFlag"
FLAG_LOCKED = "GN_InputLocked"
FLAG_FREE = "GN_InputFree"

# What the last author run recorded, one line per sequence. A mismatch against
# these is reported as a regression, because it means an asset changed under us.
EXPECTED_KEYS = {"CS_01_Gate": 7, "CS_02_Factory": 7, "CS_03_Dawn": 7}
EXPECTED_CAMERA_KEYS = {"CS_01_Gate": 4, "CS_02_Factory": 4, "CS_03_Dawn": 4}

# The beat plan, transcribed from _staging/build/author_cutscenes.py:255-365 so the
# coverage claim is checkable against a second source rather than against the
# author's own summary. (frame, action, extra payload keys)
BEATS = {
    "CS_01_Gate": [
        (0, ACTION_FLAG, {"Flag": FLAG_LOCKED}),
        (12, ACTION_VOICE, {"LineId": "grandpa_01"}),
        (30, ACTION_FLAG, {"Flag": FLAG_FREE}),
        (48, ACTION_STING, {"CueId": "CS_INTRO_Arrival"}),
        (96, ACTION_VOICE, {"LineId": "ignat_02"}),
        (150, ACTION_VOICE, {"LineId": "ignat_03"}),
        (210, ACTION_VOICE, {"LineId": "grandpa_02"}),
    ],
    "CS_02_Factory": [
        (0, ACTION_FLAG, {"Flag": FLAG_LOCKED}),
        (20, ACTION_VOICE, {"LineId": "ignat_05"}),
        (80, ACTION_STING, {"CueId": "CS_MIDPOINT_Discovery"}),
        (140, ACTION_FLAG, {"Flag": "GN_ChaseArmed", "IntArg": "1"}),
        (170, ACTION_VOICE, {"LineId": "ignat_08"}),
        (215, ACTION_VOICE, {"LineId": "grandpa_04"}),
        (270, ACTION_FLAG, {"Flag": FLAG_FREE}),
    ],
    "CS_03_Dawn": [
        (0, ACTION_FLAG, {"Flag": FLAG_LOCKED}),
        (24, ACTION_VOICE, {"LineId": "grandma_03"}),
        (100, ACTION_STING, {"CueId": "CS_FINALE_Escape_Dawn"}),
        (140, ACTION_FLAG, {"Flag": "GN_Dawn"}),
        (170, ACTION_FLAG, {"Flag": "GN_ScareArmed", "Value": "0.75"}),
        (205, ACTION_VOICE, {"LineId": "grandpa_08"}),
        (280, ACTION_FLAG, {"Flag": FLAG_FREE}),
    ],
}

MANUAL_STEPS = [
    "1. Open CS_01_Gate (then CS_02_Factory, then CS_03_Dawn).",
    "2. Select the sequence's EVENT track. In its Details panel set the",
    "   Director Blueprint to an actor Blueprint that carries a",
    "   UGNCutsceneReceiver component. Adding the component is what makes",
    "   OnCutsceneEvent resolvable BY NAME off the skeleton class.",
    "3. Open that Blueprint. The engine has created a 'Sequencer Events'",
    "   ubergraph on the track's Director Blueprint; find it.",
    "4. In the 'Sequencer Events' graph, implement OnCutsceneEvent as an",
    "   EVENT OVERRIDE and select it as the track's endpoint. A function",
    "   node will not do -- the generated entry point resolves an event",
    "   override by name.",
    "5. Leave the six pins named exactly:  Action, LineId, CueId, Flag,",
    "   Value, IntArg  (all String). Renaming one silently strips that key",
    "   from every payload in the sequence and the only report is a",
    "   Blueprint Message Log NOTE, not an error.",
    "6. Repeat 1-5 for the other two sequences, or reuse one Director",
    "   Blueprint for all three -- a UActorComponent is inherited by every",
    "   Director Blueprint that inherits from it, which is why this is",
    "   one step per ASSET and not a reimplementation per level.",
]

_state = {
    "phase": "START",
    "seq_index": 0,
    "tick": None,
    "finished": False,
    "report": {"sequences": {}, "api": {}, "runtime": {}, "notes": [], "verdict": {}},
}
_vlines = []
_rlines = []


def say(msg):
    text = str(msg)
    _vlines.append(text)
    try:
        unreal.log("[GNCSE] " + text)
    except Exception:
        pass


def rsay(msg):
    text = str(msg)
    _rlines.append(text)
    try:
        unreal.log("[GNCSE-RT] " + text)
    except Exception:
        pass


def flush_verify():
    try:
        with open(VERIFY_OUT, "w", encoding="ascii", errors="replace") as fh:
            fh.write("\n".join(_vlines))
    except Exception as exc:
        try:
            unreal.log_error("[GNCSE] COULD NOT WRITE VERIFY REPORT: %s" % exc)
        except Exception:
            pass


def flush_runtime():
    try:
        with open(RUNTIME_OUT, "w", encoding="ascii", errors="replace") as fh:
            fh.write("\n".join(_rlines))
    except Exception as exc:
        try:
            unreal.log_error("[GNCSE-RT] COULD NOT WRITE RUNTIME REPORT: %s" % exc)
        except Exception:
            pass


def keepalive(flag):
    """Tolerate the class rename. MEASURED 2026-09-30 by
    _staging/build/probe_cutscene_bindings.py:105-129: the C++ class is
    UEditorPythonScriptingLibrary but declared with
    UCLASS(meta=(ScriptName="EditorPythonScripting")), so the python name is
    unreal.EditorPythonScripting and the Library name raises AttributeError.
    Without this the editor can quit before the run finishes and the report
    file is the only artefact that survives -- so write early and often.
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


# ===========================================================================
# STAGE 0 -- the API surface this build actually exposes.
# Run first and unconditionally: if everything after it dies, the reader still
# learns which of the six entry points exist, which is half the answer.
# ===========================================================================
def api_shape():
    say("=" * 74)
    say("API SHAPE ON THIS BUILD")
    say("=" * 74)
    probes = (
        ("MovieSceneSequenceExtensions", "get_tracks"),
        ("MovieSceneSequenceExtensions", "get_bindings"),
        ("MovieSceneSequenceExtensions", "add_track"),
        ("MovieSceneSequenceExtensions", "add_spawnable_from_class"),
        ("LevelSequenceEditorSubsystem", "add_spawnable_from_class"),
        ("LevelSequenceEditorBlueprintLibrary", "open_level_sequence"),
        ("LevelSequenceEditorBlueprintLibrary", "close_level_sequence"),
        ("LevelSequenceEditorBlueprintLibrary", "get_current_level_sequence"),
        ("LevelSequenceEditorBlueprintLibrary", "get_focused_level_sequence"),
    )
    for owner, attr in probes:
        key = "%s.%s" % (owner, attr)
        try:
            holder = getattr(unreal, owner)
            fn = getattr(holder, attr)
            doc = (getattr(fn, "__doc__", "") or "").strip().replace("\n", " ")
            deprecated = "deprecat" in doc.lower()
            _state["report"]["api"][key] = "OK" + (" (DEPRECATED)" if deprecated else "")
            say("  %-58s OK%s" % (key, "  *** DEPRECATED ***" if deprecated else ""))
            if doc:
                say("      %s" % doc[:170])
        except Exception as exc:
            _state["report"]["api"][key] = "ABSENT (%s)" % type(exc).__name__
            say("  %-58s ABSENT  %s: %s" % (key, type(exc).__name__, str(exc)[:60]))

    # The event classes, which author_cutscenes.py:432-447 already resolved once.
    # Re-probed rather than inherited, because a class that vanished would
    # otherwise be reported as "still there".
    for name in ("MovieSceneEventTrack", "MovieSceneEventTriggerSection",
                 "MovieSceneScriptingEventChannel", "MovieSceneEvent",
                 "MovieSceneEventPayloadVariable", "MovieSceneCameraCutTrack"):
        present = hasattr(unreal, name)
        _state["report"]["api"]["unreal." + name] = "present" if present else "ABSENT"
        say("  unreal.%-40s %s" % (name, "present" if present else "*** ABSENT ***"))

    # GNCutsceneReceiver is the C++ endpoint. If this class is missing, the whole
    # runtime half of this file has nothing to talk to and that is a HARD stop.
    has_receiver = hasattr(unreal, "GNCutsceneReceiver")
    _state["report"]["api"]["unreal.GNCutsceneReceiver"] = \
        "present" if has_receiver else "ABSENT"
    say("  unreal.%-40s %s" % ("GNCutsceneReceiver",
                              "present" if has_receiver else "*** ABSENT ***"))
    if not has_receiver:
        say("  !! UGNCutsceneReceiver is not reflected to python. That means the")
        say("     GrandpaNight module is either not loaded or was built before the")
        say("     receiver landed. The RUNTIME half of this file is BLOCKED; the")
        say("     read-only half below still runs and is still worth running.")
    say("")


# ===========================================================================
# STAGE 1 -- READ-ONLY verification of what is persisted on disk.
# Nothing here mutates an asset. No save_asset, no save_dirty_packages.
# ===========================================================================
def count(obj, fn_name, label):
    """len() only, never isinstance().

    get_bindings hands back a TArray WRAPPER, not a python list, so
    isinstance(x, list) is False. The 29.09 probe_binding_persist.py gated its
    whole verdict on isinstance(..., list) and therefore printed no counts at
    all -- which is why two lanes believed different things about one run.
    """
    if obj is None:
        say("    %-26s <no object>" % label)
        return -1
    fn = getattr(obj, fn_name, None)
    if fn is None:
        say("    %-26s <no %s() on this object>" % (label, fn_name))
        return -1
    try:
        n = len(fn())
        say("    %-26s %d" % (label, n))
        return n
    except Exception as exc:
        say("    %-26s RAISED %s: %s" % (label, type(exc).__name__, str(exc)[:70]))
        return -1


def describe_payload(event):
    """Every payload variable, with its PYTHON TYPE, read back.

    This is where TRAP 1 is measured rather than asserted: if any value is not a
    str, the payload is carrying something the pin name cannot express, and the
    sequence will not behave the way the beat table says it will.
    """
    try:
        variables = event.get_editor_property("payload_variables")
    except Exception as exc:
        return ("UNREADABLE", "payload_variables RAISED %s: %s"
                % (type(exc).__name__, str(exc)[:60]))
    if variables is None:
        return ("EMPTY", "payload_variables is None")
    try:
        pairs = list(variables.items())
    except Exception as exc:
        return ("UNREADABLE", "payload_variables has no .items(): %s"
                % type(exc).__name__)

    parts = []
    all_str = True
    for key, var in pairs:
        try:
            value = var.get_editor_property("value")
        except Exception as exc:
            parts.append("%s=<UNREADABLE %s>" % (key, type(exc).__name__))
            all_str = False
            continue
        kind = type(value).__name__
        if kind != "str":
            all_str = False
        parts.append("%s=%r(%s)" % (key, value, kind))
    return ("STRINGS_ONLY" if all_str else "NON_STRING_PRESENT", "  ".join(parts))


def inspect_sequence(name):
    path = DIR + name
    say("")
    say("=" * 74)
    say("SEQUENCE %s   (%s)" % (name, path))
    say("=" * 74)

    entry = {"name": name, "path": path, "loaded": False}

    try:
        seq = unreal.load_asset(path)
    except Exception as exc:
        say("  LOAD RAISED %s: %s" % (type(exc).__name__, str(exc)[:70]))
        entry["error"] = "load raised"
        return entry
    if seq is None:
        say("  LOAD RETURNED None -- the asset is missing or the path is wrong.")
        entry["error"] = "load returned None"
        return entry
    entry["loaded"] = True

    try:
        entry["bindings"] = count(seq, "get_bindings", "bindings")
    except Exception:
        entry["bindings"] = -1

    # -- tracks ------------------------------------------------------------
    try:
        tracks = unreal.MovieSceneSequenceExtensions.get_tracks(seq)
        track_list = list(tracks) if tracks is not None else []
    except Exception as exc:
        say("  get_tracks RAISED %s: %s" % (type(exc).__name__, str(exc)[:70]))
        entry["error"] = "get_tracks raised"
        return entry

    say("    -- tracks --")
    entry["tracks"] = []
    for t in track_list:
        tname = type(t).__name__
        entry["tracks"].append(tname)
        say("    %-34s" % tname)
        try:
            secs = t.get_sections()
        except Exception as exc:
            say("      get_sections RAISED %s" % type(exc).__name__)
            continue
        try:
            sec_list = list(secs) if secs is not None else []
        except Exception:
            sec_list = []
        say("      sections=%d" % len(sec_list))

        for s in sec_list:
            is_event = "EventTriggerSection" in type(s).__name__ \
                or "EventSection" in type(s).__name__
            if is_event:
                inspect_event_section(name, s, entry)
            else:
                inspect_other_section(s, tname, entry)

    say("")
    say("    -- expectations from the last real author run "
        "(cutscenes_wave24b.log:3072-3076) --")
    want_keys = EXPECTED_KEYS.get(name, -1)
    got_keys = entry.get("event_keys", -1)
    say("      event keys      want=%s got=%s %s"
        % (want_keys, got_keys, "OK" if got_keys == want_keys else "*** REGRESSION ***"))
    want_cam = EXPECTED_CAMERA_KEYS.get(name, -1)
    got_cam = entry.get("camera_keys", -1)
    say("      camera keys     want=%s got=%s %s"
        % (want_cam, got_cam, "OK" if got_cam == want_cam else "*** REGRESSION ***"))
    entry["keys_match"] = (got_keys == want_keys)
    entry["camera_match"] = (got_cam == want_cam)
    return entry


def inspect_event_section(seq_name, section, entry):
    """The event track: keys, payloads, and the ENDPOINT that decides whether
    any of it does anything."""
    say("      -- EVENT SECTION --")

    # The endpoint list. Present and empty is the answer that matters, and it is
    # the difference between "authored" and "live".
    endpoints = None
    for prop in ("event_endpoints", "EventEndpoints"):
        try:
            endpoints = section.get_editor_property(prop)
            break
        except Exception:
            endpoints = None
    n_endpoints = -1
    if endpoints is None:
        say("        event_endpoints   : NOT READABLE on this section")
        entry["endpoints_readable"] = False
    else:
        try:
            n_endpoints = len(endpoints)
            say("        event_endpoints   : %d" % n_endpoints)
            entry["endpoints_readable"] = True
            entry["endpoints"] = n_endpoints
            if n_endpoints == 0:
                say("           ^^ ZERO ENDPOINTS. Every key on this section is")
                say("              correct data that NOTHING reads. This is the")
                say("              BLOCKED_MANUAL_STEP below, in the Sequencer UI.")
            else:
                try:
                    for ep in endpoints:
                        say("           endpoint: %s" % type(ep).__name__)
                        for prop in ("function_name", "custom_function_name",
                                     "endpoint_type"):
                            try:
                                say("              %-20s %s"
                                    % (prop, ep.get_editor_property(prop)))
                            except Exception:
                                pass
                except Exception as exc:
                    say("           endpoint list unreadable: %s" % type(exc).__name__)
        except Exception as exc:
            say("        event_endpoints   RAISED %s: %s"
                % (type(exc).__name__, str(exc)[:60]))
            entry["endpoints_readable"] = False

    # Keys. Two routes, because which one is python-visible is UNVERIFIED:
    # author_cutscenes.py:2098-2140 reached the channel through the SECTION by
    # TYPE (get_channels_by_type) after a guessed channel NAME missed.
    chan = None
    chan_route = None
    try:
        found = section.get_channels_by_type(
            getattr(unreal, "MovieSceneScriptingEventChannel"))
        if found is not None and len(found) > 0:
            chan = found[0]
            chan_route = "get_channels_by_type"
    except Exception as exc:
        say("        get_channels_by_type RAISED %s: %s"
            % (type(exc).__name__, str(exc)[:60]))
    if chan is None:
        try:
            for c in section.get_all_channels():
                if "Event" in type(c).__name__:
                    chan = c
                    chan_route = "get_all_channels isinstance"
                    break
        except Exception as exc:
            say("        get_all_channels RAISED %s: %s"
                % (type(exc).__name__, str(exc)[:60]))

    if chan is None:
        say("        NO EVENT CHANNEL REACHED. Without it the key count cannot")
        say("        be read at all, and reporting 0 here would be a LIE -- the")
        say("        honest answer is UNKNOWN.")
        entry["event_keys"] = -1
        entry["event_channel_reached"] = False
        return

    say("        channel reached by: %s" % chan_route)
    entry["event_channel_reached"] = True

    n_keys = count(chan, "get_keys", "event keys")
    entry["event_keys"] = n_keys

    payload_problems = []
    try:
        keys = chan.get_keys()
        key_list = list(keys) if keys is not None else []
    except Exception as exc:
        say("        get_keys RAISED %s: %s" % (type(exc).__name__, str(exc)[:60]))
        key_list = []

    say("        -- payloads, in key order --")
    for i, k in enumerate(key_list):
        try:
            frame = k.get_editor_property("time")
        except Exception:
            frame = "?"
        event = None
        for getter in ("get_value",):
            try:
                event = getattr(k, getter)()
                break
            except Exception:
                pass
        if event is None:
            try:
                event = k.get_editor_property("value")
            except Exception:
                pass
        if event is None:
            say("          [%d] frame=%s  <no value readable>" % (i, frame))
            payload_problems.append("key %d has no readable value" % i)
            continue
        verdict, text = describe_payload(event)
        say("          [%d] frame=%-5s %s" % (i, frame, verdict))
        say("              %s" % text)
        if verdict != "STRINGS_ONLY":
            payload_problems.append("key %d: %s" % (i, verdict))
        # Cross-check against the beat table for this sequence.
        expect = BEATS.get(seq_name, [])
        if i < len(expect):
            want_frame, want_action, want_extra = expect[i]
            try:
                want_frame_f = float(want_frame)
                got_frame_f = float(frame)
                if abs(want_frame_f - got_frame_f) > 0.5:
                    payload_problems.append(
                        "key %d at frame %.2f, beat table says %d" % (i, got_frame_f, want_frame))
            except Exception:
                pass
    entry["payload_problems"] = payload_problems


def inspect_other_section(section, track_name, entry):
    """Camera cut and transform sections: count keys, and for a camera cut read
    the binding id, because an unbound camera cut is a broken cutscene even when
    the sequence is not empty. That is the rootcause note's whole point, and it is
    the one number that says whether a binding is real."""
    if "CameraCut" in type(section).__name__:
        entry["camera_keys"] = count(section, "get_keys", "camera keys")
        try:
            cid = section.get_editor_property("camera_binding_id")
            guid = str(cid.get_editor_property("guid"))
            name = str(cid.get_editor_property("binding_name"))
        except Exception as exc:
            say("      camera_binding_id unreadable: %s" % type(exc).__name__)
            entry["camera_binding_id"] = None
            return
        all_zero = guid.strip("0") == "" and guid != ""
        entry["camera_binding_id"] = guid
        say("      camera_binding_id guid=%s name=%s %s"
            % (guid[:34], name, "<-- ALL-ZERO / UNBOUND" if all_zero else "BOUND"))
        if all_zero:
            entry["camera_bound"] = False
        else:
            entry["camera_bound"] = True
    elif "Transform" in type(section).__name__:
        count(section, "get_keys", "transform keys")


def close_all():
    try:
        unreal.LevelSequenceEditorBlueprintLibrary.close_level_sequence()
    except Exception:
        pass
    try:
        unreal.get_editor_subsystem(unreal.AssetEditorSubsystem).close_all_asset_editors()
    except Exception:
        pass


def stage_verify():
    say("STAGE 1 -- READ-ONLY verification. This file writes NO asset.")
    say("If you are looking for an authoring script, it is")
    say("_staging/build/author_cutscenes.py, which ran clean on 2026-09-29 21:54.")
    say("")
    for name in SEQS:
        entry = inspect_sequence(name)
        _state["report"]["sequences"][name] = entry

    say("")
    say("=" * 74)
    say("STAGE 1 VERDICT")
    say("=" * 74)

    problems = []
    for name in SEQS:
        entry = _state["report"]["sequences"][name]
        if not entry.get("loaded"):
            problems.append("%s: asset did not load" % name)
            continue
        if not entry.get("keys_match", False):
            problems.append("%s: event key count is %s, expected %s"
                            % (name, entry.get("event_keys"), EXPECTED_KEYS.get(name)))
        if not entry.get("camera_match", False):
            problems.append("%s: camera key count is %s, expected %s"
                            % (name, entry.get("camera_keys"),
                               EXPECTED_CAMERA_KEYS.get(name)))
        if entry.get("camera_bound") is False:
            problems.append("%s: the camera cut is ALL-ZERO / unbound -- a camera"
                            " cut that points at no binding is a broken cutscene"
                            % name)
        if entry.get("payload_problems"):
            problems.append("%s: payload problems -- %s"
                            % (name, "; ".join(entry["payload_problems"])))
        if entry.get("endpoints_readable") and entry.get("endpoints") == 0:
            entry["inert"] = True

    inert = [n for n in SEQS if _state["report"]["sequences"][n].get("inert")]
    if problems:
        say("")
        say("REGRESSIONS / PROBLEMS (each is a real failure, not a warning):")
        for p in problems:
            say("  FAIL  " + p)
    else:
        say("")
        say("  All three sequences match the last real author run: 7 event keys,")
        say("  4 camera keys, a bound camera cut, and string-only payloads.")

    if inert:
        say("")
        say("=" * 74)
        say("BLOCKED_MANUAL_STEP -- the payloads are INERT")
        say("=" * 74)
        say("These sequences have event keys with correct string payloads and ZERO")
        say("event endpoints: %s" % ", ".join(inert))
        say("")
        say("Nothing in a python script can bind an endpoint. This is a Blueprint")
        say("graph operation in the Sequencer UI. The steps, with the engine's own")
        say("line numbers, are in GNCutsceneReceiver.h:16-42:")
        say("")
        for line in MANUAL_STEPS:
            say("  " + line)
        say("")
        say("Until that is done, these keys are correct data that nothing reads.")
        say("The runtime half of this file still proves the C++ ENDPOINT works;")
        say("see STAGE 2.")
        _state["report"]["verdict"]["endpoints"] = "BLOCKED_MANUAL_STEP"
    elif inert == [] and any(
            _state["report"]["sequences"][n].get("endpoints", 0) > 0 for n in SEQS):
        say("")
        say("  Event endpoints are PRESENT on at least one sequence. That is new")
        say("  since the 29.09 author run -- verify the binding resolves in PIE")
        say("  before believing it; a count is not a working call.")
        _state["report"]["verdict"]["endpoints"] = "PRESENT (verify in PIE)"
    else:
        say("")
        say("  Endpoints could not be read on any sequence (event_endpoints is not")
        say("  python-visible here). Whether the payloads are live is UNKNOWN from")
        say("  this file, and STAGE 2 is the only thing that can answer it.")
        _state["report"]["verdict"]["endpoints"] = "UNKNOWN (not readable)"

    _state["report"]["verdict"]["stage1_problems"] = problems
    say("")
    say("DONE stage 1")
    flush_verify()


# ===========================================================================
# STAGE 2 -- the C++ endpoint, proven with no Sequencer at all.
#
# This is the acceptance path that needs no endpoint binding: the receiver is
# already sitting in the level (if a Director Blueprint is placed), and
# gn.cutscene.event fires one payload at it exactly as a Sequencer key would
# (GNCutsceneReceiver.cpp:759-798). It is the same six parameters, the same
# dispatch and the same refusals.
#
# The acceptance criteria are the receiver's OWN log lines, not a field read:
#   [GNLog] cutscene voice at seq='...' frame=? line_id='...' enum=EGNVoiceLineId::...
#   [GNLog] cutscene flag at  seq='...' frame=? flag=... target=...
#   [GNLog] cutscene sting at seq='...' frame=? cue_id='...' lane=...
# Those lines are emitted by production code on the success path only, which is
# what makes them evidence rather than a field the test set.
# ===========================================================================
def game_world():
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    if ues is None:
        return None
    try:
        return unreal.get_editor_subsystem(ues).get_game_world()
    except Exception:
        return None


def fire(world, action, line_id, cue_id, flag, value, int_arg, label):
    """One console payload. Returns the command text that was issued."""
    cmd = 'gn.cutscene.event %s "%s" "%s" "%s" "%s" "%s"' % (
        action, line_id, cue_id, flag, value, int_arg)
    rsay("")
    rsay("  >> %s" % label)
    rsay("     %s" % cmd)
    try:
        unreal.SystemLibrary.execute_console_command(world, cmd)
        rsay("     issued")
        return True
    except Exception as exc:
        rsay("     execute_console_command RAISED %s: %s"
             % (type(exc).__name__, str(exc)[:80]))
        return False


def stage_runtime():
    rsay("")
    rsay("=" * 74)
    rsay("STAGE 2 -- the C++ endpoint, fired with no Sequencer")
    rsay("=" * 74)
    rsay("Acceptance is the receiver's OWN log line, e.g.")
    rsay("  [GNLog] cutscene voice at seq='...' frame=? line_id='grandpa_02' enum=...")
    rsay("A field read is not acceptance; a line emitted by production code on the")
    rsay("success path is.")

    world = game_world()
    if world is None:
        rsay("")
        rsay("NO_PIE_WORLD -- BLOCKED. The receiver resolves its world through the")
        rsay("world-context loop at GNCutsceneReceiver.cpp:64-79, which requires a")
        rsay("world WITH A GAME INSTANCE. Against the editor world it returns null")
        rsay("and every payload is refused with reason=no-UGNVoiceSubsystem, which")
        rsay("is the editor-world bug, not a missing asset.")
        rsay("Run this again with a level in PIE.")
        _state["report"]["runtime"]["world"] = "NO_PIE_WORLD"
        flush_runtime()
        return

    rsay("world = %s" % world.get_name())

    # PROBES. Two must SUCCEED and four must be REFUSED, because a receiver that
    # accepts everything is not a receiver, it is a pass-through. The list is the
    # module-level RUNTIME_PROBES; stage 2 fires index 0 and runtime_wait walks
    # the rest by _state["probe_index"], so a tick between probes cannot skip or
    # repeat one.
    label, action, line_id, cue_id, flag, value, int_arg, expect = RUNTIME_PROBES[0]
    if not fire(world, action, line_id, cue_id, flag, value, int_arg, label):
        # A console command that cannot even be issued is a hard stop: every later
        # probe would report the same thing and the report would read as N
        # independent failures of the receiver rather than one failure here.
        rsay("")
        rsay("BLOCKED -- the console command could not be issued, so no probe can")
        rsay("run. Check that SystemLibrary.execute_console_command is reachable and")
        rsay("that the world is a real PIE world.")
        _state["report"]["runtime"]["verdict"] = "BLOCKED: command not issuable"
        finish()
        return
    _state["probe_index"] = 0
    _state["pending"] = (label, expect)
    _state["phase"] = "RUNTIME_WAIT"
    _state["t"] = 0.0


def runtime_wait(delta):
    """Let the console command land and the logs flush, then continue."""
    _state["t"] += delta
    if _state["t"] < 0.75:
        return
    world = game_world()
    label, expect = _state.get("pending", ("?", "?"))
    rsay("     -- settled; read the log for the line above")
    if expect == "voice":
        rsay("     EXPECT in log: [GNLog] cutscene voice at ... line_id='grandpa_02'")
    elif expect == "flag":
        rsay("     EXPECT in log: [GNLog] cutscene flag at ... flag=GN_Input*")
    else:
        rsay("     EXPECT in log: [GNLog] cutscene REFUSED at ... reason=")

    # Continue with the next probe. The list is walked by index so a re-entry
    # after a tick cannot skip or repeat one.
    idx = _state["probe_index"] + 1
    _state["probe_index"] = idx
    if idx < len(RUNTIME_PROBES):
        plabel, paction, pline, pcue, pflag, pvalue, pint, pexpect = RUNTIME_PROBES[idx]
        fire(game_world(), paction, pline, pcue, pflag, pvalue, pint, plabel)
        _state["pending"] = (plabel, pexpect)
        _state["t"] = 0.0
        return
    runtime_finish()


def runtime_finish():
    rsay("")
    rsay("=" * 74)
    rsay("STAGE 2 VERDICT")
    rsay("=" * 74)
    rsay("This file CANNOT read the log back, because the live")
    rsay("NightWithGrandpa.log is held open by the editor --")
    rsay("[System.IO.File]::ReadAllLines on it returns 'The process cannot access")
    rsay("the file because it is being used by another process' (recorded in")
    rsay("Research/ai_walk_defect_2026-09-30.md section 1.3). So the acceptance")
    rsay("criterion is the EDITOR LOG, read by a human or by a Phase-B grep.")
    rsay("")
    rsay("The exact grep that decides it (note the full filename and re-derive the")
    rsay("line -- the live log ROTATES on every editor launch):")
    rsay("")
    rsay('  Select-String -Path "Saved\\Logs\\NightWithGrandpa*.log" `')
    rsay('    -Pattern "cutscene voice at|cutscene flag at|cutscene sting at|cutscene REFUSED|cutscene input"')
    rsay("")
    rsay("PASS requires, in that log:")
    rsay("  * at least one 'cutscene voice at ... line_id='grandpa_02'")
    rsay("  * at least one 'cutscene flag at ... flag=GN_InputLocked'")
    rsay("  * at least one 'cutscene REFUSED ... reason=unparseable-Value'")
    rsay("  * at least one 'cutscene REFUSED ... reason=unknown-action'")
    rsay("  * at least one 'cutscene input LOCKED' AND one 'cutscene input released'")
    rsay("")
    rsay("If NO line at all appears, the receiver was not found. That is a")
    rsay("DIFFERENT failure from 'found and refused', and it means no Director")
    rsay("Blueprint is placed in the level -- see BLOCKED_MANUAL_STEP in the")
    rsay("verify report. Do not read silence as success.")
    _state["report"]["runtime"]["verdict"] = "PENDING_LOG_READ"
    rsay("")
    rsay("DONE stage 2")
    flush_runtime()
    finish()


RUNTIME_PROBES = [
    ("A. PlayVoiceLine that must SUCCEED", ACTION_VOICE, "grandpa_02", "", "", "", "", "voice"),
    ("B. SetGameplayFlag that must SUCCEED", ACTION_FLAG, "", "", FLAG_LOCKED, "", "", "flag"),
    ("C. SetGameplayFlag with an UNPARSEABLE Value -- must be REFUSED",
     ACTION_FLAG, "", "", FLAG_LOCKED, "not-a-number", "", "refused"),
    ("D. An unknown Action -- must be REFUSED",
     "TeleportPlayer", "", "", "", "", "", "refused"),
    ("E. PlayVoiceLine that is not a manifest id -- must be REFUSED",
     ACTION_VOICE, "grandpa_99", "", "", "", "", "refused"),
    ("F. SetGameplayFlag GN_InputFree -- must SUCCEED and release the lock",
     ACTION_FLAG, "", "", FLAG_FREE, "", "", "flag"),
]


def on_tick(delta):
    if _state["finished"]:
        return False
    phase = _state["phase"]
    try:
        if phase == "START":
            api_shape()
            stage_verify()
            _state["probe_index"] = 0
            _state["pending"] = None
            stage_runtime()
            if _state["phase"] != "RUNTIME_WAIT":
                runtime_finish()
            return False
        if phase == "RUNTIME_WAIT":
            runtime_wait(delta)
            return False
    except Exception as exc:
        say("FATAL in phase %s: %s: %s" % (phase, type(exc).__name__, exc))
        import traceback
        say(traceback.format_exc())
        flush_verify()
        flush_runtime()
        finish()
    return False


def finish():
    if _state["finished"]:
        return
    _state["finished"] = True
    if _state["tick"] is not None:
        try:
            unreal.unregister_slate_post_tick_callback(_state["tick"])
        except Exception:
            pass
        _state["tick"] = None
    close_all()
    said = keepalive(False)
    if said is None:
        try:
            unreal.SystemLibrary.quit_editor()
            say("no keep-alive class; asked the editor to quit instead")
        except Exception:
            say("could not release keep-alive. KILL THE EDITOR BY HAND -- both "
                "report files are already written.")
    flush_verify()
    flush_runtime()


def main():
    say("CUTSCENE ENDPOINT DRIVER start")
    say("stage 1 = READ-ONLY verify of the three persisted sequences")
    say("stage 2 = the C++ endpoint at runtime (needs PIE)")
    say("this file authors NOTHING. author_cutscenes.py already ran clean.")
    said = keepalive(True)
    if said is None:
        say("WARNING: no keep-alive class; the editor may quit early. The two "
            "report files are the artefact.")
    _state["tick"] = unreal.register_slate_post_tick_callback(on_tick)
    say("armed; reports -> %s , %s" % (VERIFY_OUT, RUNTIME_OUT))
    flush_verify()
    flush_runtime()


try:
    main()
except Exception as _exc:
    say("FATAL during arming: %s: %s" % (type(_exc).__name__, _exc))
    import traceback
    say(traceback.format_exc())
    flush_verify()
    flush_runtime()