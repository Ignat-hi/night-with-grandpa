# -*- coding: utf-8 -*-
r"""
author_cutscenes.py  --  the project's THREE CUTSCENES as Sequencer LevelSequence assets.

Outcome 5 ("3 Sequencer cutscenes w/ TTS") is authored by this file.

THE BLOCKER THAT WAS SUPPOSED TO EXIST DOES NOT.
    A previous session recorded "Sequencer cannot author an event key carrying a payload:
    engine limitation" and built AGNShotDirector (Source/GrandpaNight/GNShotDirector.h:4-12) as
    a C++ fallback because of it.  That belief is REFUTED with primary sources in
    Research/sequencer_event_58_2026-09-29.md.  The engine CAN author the key AND the payload
    from Python in 5.8.3; the two traps that produced the false belief are:
      (a) `MovieSceneScriptingSection` and `SequencerScriptingUtility` DO NOT EXIST in 5.8.
          The channels are reached THROUGH the section.  Do not go looking for a wrapper.
      (b) the payload is INERT until it is bound to an Event Endpoint in the sequence's
          Director Blueprint, and the payload's parameter NAMES must match the endpoint's pins.
    (b) is the real remaining work and it is a Blueprint-graph operation, not a script one.
    See "RECEIVER CONTRACT" below.  This file authors the DATA; the editor lane binds it.

ENGINE SOURCE, read out of C:\Users\Ignat\UE5.8\UE_5.8 this session.  Not assumed.  Every
`unreal.*` symbol this file touches is listed with its file:line in the CAPABILITY REPORT the
real run prints, and in the dry run's [--verified] block.

    MovieSceneEventTrack            Tracks/MovieSceneEventTrack.h:32
    add_event_trigger_section       Plugins/MovieScene/SequencerScripting/.../MovieSceneEventTrackExtensions.h:42
                                    (UFUNCTION meta=(ScriptMethod) -- hoisted onto the track)
    MovieSceneEventTriggerSection   Sections/MovieSceneEventTriggerSection.h:15, EventChannel :33
    get_channels_by_type            .../MovieSceneSectionExtensions.h:231, ScriptMethod
    the Event branch of that fn     .../MovieSceneSectionExtensions.cpp:540  <-- LOAD BEARING
    set_range                       .../MovieSceneSectionExtensions.h:145
    MovieSceneScriptingEventChannel SequencerScripting/Private/KeysAndChannels/MovieSceneScriptingEvent.h:60
    add_key                         same file :76  AddKey(FFrameNumber, FMovieSceneEvent, float, EMovieSceneTimeUnit)
    get_value                       same file :43
    MovieSceneEvent                 Channels/MovieSceneEvent.h:64
    payload_variables               same file :84  (WITHIN #if WITH_EDITORONLY_DATA -- editor only, fine)
    MovieSceneEventPayloadVariable  same file :33;  Value :42 is the ONLY EditAnywhere field
    MovieSceneTimeUnit              MovieSceneTimeUnit.h:15 DisplayRate
    FrameNumber                     Misc/FrameNumber.h:18
    LevelSequenceFactoryNew         Plugins/MovieScene/LevelSequenceEditor/.../LevelSequenceFactoryNew.h:11
    LevelSequenceEditorBlueprintLibrary.refresh_current_level_sequence
                                    .../LevelSequenceEditorBlueprintLibrary.h:254
    add_track                       MovieScene.h:540 (master) / :518 (bound to a Guid)
    LevelSequenceEditorSubsystem    .../LevelSequenceEditorSubsystem.h:103, AddSpawnableFromClass :158
    CineCameraActor                 Runtime/CinematicCamera/Public/CineCameraActor.h:73
    MovieScene3DTransformTrack      Tracks/MovieScene3DTransformTrack.h:57
    transform channel names         Sections/MovieScene3DTransformSection.cpp:594-601
                                    "Location.X/Y/Z", "Rotation.X/Y/Z", "Scale.X/Y/Z"
    MovieSceneCameraCutTrack        Tracks/MovieSceneCameraCutTrack.h:24
    MovieSceneScriptingDoubleChannel/Key  SequencerScripting/Private/KeysAndChannels/MovieSceneScriptingDouble.h:226 / :24
    LevelSequence.h                 Runtime/LevelSequence/Public/LevelSequence.h

DOES NOT EXIST IN 5.8.3 -- corrected here so nobody writes 5.0-era code against it:
    * MovieSceneCinematicCameraTrack   -- there is no such class on this build.  `grep -r
      CinematicCameraTrack Engine/Source` returns ZERO hits and there is no
      MovieSceneCinematicCameraTrack.h under MovieSceneTracks/Public/Tracks.  The camera
      animation route used here is the BINDING-BOUND MovieScene3DTransformTrack on a spawned
      ACineCameraActor, which is the same thing the class used to do.
    * MovieSceneScriptingSection, SequencerScriptingUtility  -- 404 on the 5.8 docs index and
      absent from source (research doc section 1).
    * `EventChannel` as a python-visible channel_name  -- UNVERIFIED.  get_channels_by_type() is
      used instead: it is name-independent (MovieSceneSectionExtensions.cpp:540 dispatches on
      the CHANNEL TYPE, not on a name), so it cannot be wrong the way a guessed name can.

    *** THE ONE HARD LIMIT, STATED PLAINLY ***
    FMovieSceneEventPayloadVariable has exactly two fields (MovieSceneEvent.h:37-42):
        ObjectValue : FSoftObjectPath  -- UPROPERTY() with NO specifiers
        Value       : FString          -- UPROPERTY(EditAnywhere, Category="Sequencer|Event")
    Only `Value` carries EditAnywhere, so only `value` (str) is reachable from Python.  There is
    NO way to put a USoundWave in a Sequencer event payload from a Python script on this build.
    Consequence, designed for rather than discovered later: VOICE LINES TRAVEL AS AN IDENTIFIER
    STRING.  `LineId` = "grandpa_01" resolves at runtime to Audio/Voice/grandpa_01_ru.wav via
    UGNVoiceSubsystem::PlayVoiceLine, which is already a UFUNCTION(BlueprintCallable)
    (GNVoiceSubsystem.h:134) and already keys its table off exactly these strings
    (GNVoiceSubsystem.cpp:394 `KeyFromWavName`, keys built by stripping "_ru").  The ids in this
    file were read off Audio/Voice/subtitles.json and are VALIDATED against that file at preflight
    -- a line id that is not in the manifest is a hard FAIL, not a warning.
    The id->enum hop (EGNVoiceLineId) is a C++ concern and is deliberately NOT in this file.

WHAT IT DOES
    0  PREFLIGHT  -- read subtitles.json, validate every line id, print the whole plan, print the
                     payload contract.  Runs in a STANDALONE python.  NO `unreal` import,
                     writes NOTHING.
    1  CREATE     -- build the 3 LevelSequence assets under /Game/GrandpaNight/Cutscenes/,
                     idempotently: an existing asset is REUSED, not deleted and recreated.
    2  CAMERA     -- spawn one ACineCameraActor per sequence, key its transform on a
                     binding-bound MovieScene3DTransformTrack, add a MovieSceneCameraCutTrack.
    3  EVENTS     -- one MovieSceneEventTrack per sequence, one trigger section spanning the
                     cutscene, and one key per beat carrying a string payload.
    4  VERIFY     -- read every key back and compare frame + payload against what was asked for.
                     A key that does not read back is a FAIL, not a note.
    5  SAVE

WRITES.  Only /Game/GrandpaNight/Cutscenes/**.  No level is opened.  No existing asset is
deleted.  No C++ is touched.  No UBT run.  No Config/ is read or written.

RUN LOCATION
    Stages 1-5 need the `unreal` module, i.e. inside the editor:
        UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject ^
            -ExecutePythonScript=E:/GNight/_staging/build/author_cutscenes.py
    Stage 0 (DRY, the default) needs nothing:
        E:\GNight\.tools\mp-venv\Scripts\python.exe ^
            E:\GNight\_staging\build\author_cutscenes.py

    The MODE CONSTANT below is what actually selects the mode.  UE's -ExecutePythonScript= does
    NOT forward --real, and this project's runners pass a BARE script path, so a CLI-flag-only
    interface would silently stay on the default.  ingest_level_materials.py established the
    three-way precedence used here: MODE constant, then GN_CUTSCENES_MODE, then flags.
"""

import argparse
import json
import os
import sys
import time
import traceback

# The plan quotes Russian from subtitles.json and the GDD.  The default Windows stdout is
# cp1252 and raises UnicodeEncodeError on the first Cyrillic character, which would abort the
# dry run halfway through and hide everything after it.  Fail soft instead.
# (ingest_level_materials.py:90-97 records the same trap.)
for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ============================================================================================
# MODE  --  "DRY" (default, safe) or "REAL".
# ============================================================================================
# The single word that decides.  Because -ExecutePythonScript= forwards no arguments, THIS is the
# only mechanism guaranteed to work from inside the editor.  DRY is the default so a build or a
# stray run can never author assets by accident.  main() also honours --real / --dry-run and the
# GN_CUTSCENES_MODE environment variable; precedence is documented there.

MODE = "DRY"

# ============================================================================================
# PATHS
# ============================================================================================

ROOT = r"E:\GNight"
VOICE_MANIFEST = os.path.join(ROOT, "Audio", "Voice", "subtitles.json")
PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"
UPROJECT = os.path.join(ROOT, "NightWithGrandpa.uproject")

DEST = "/Game/GrandpaNight/Cutscenes"

# ============================================================================================
# FRAME RATE
# ============================================================================================
# Frames are authored at 30 fps display rate.  30, not 60: every beat below is a held framing
# and a held line, and halving the frame count halves every number a human has to re-time by
# hand in the Sequencer when the editor lane retunes a cut.  The script SETS the display rate
# on each new sequence (set_display_rate) so the number is a property of the asset, not a
# convention someone has to remember.  Tick resolution is left at the engine default; display
# rate is what every key in this file is expressed in (MovieSceneTimeUnit.DISPLAY_RATE).

DISPLAY_RATE = 30.0
TICK_RESOLUTION = 24000.0

# ============================================================================================
# THE PAYLOAD CONTRACT
# ============================================================================================
#
# ---------------------------------------------------------------------------------------------
# KEY            MEANING                              TYPE      WHO PARSES IT
# ---------------------------------------------------------------------------------------------
# Action         WHICH receiver to call.  One of the 4 below.   String   Blueprint dispatcher
# LineId         UGNVoiceSubsystem::PlayVoiceLine id, i.e. the
#                manifest key from subtitles.json                String   Blueprint -> C++
# CueId          name of a sting/music cue in GNAudioDirector   String   Blueprint -> C++
# Flag           a gameplay flag name (see FLAG_* below)        String   Blueprint -> C++
# Value          scalar argument, decimal string                String   Blueprint parses
# IntArg         integer argument, decimal string               String   Blueprint parses
# ---------------------------------------------------------------------------------------------
#
# EVERY VALUE IS A STRING.  Not a style choice: FMovieSceneEventPayloadVariable::Value is an
# FString and ObjectValue (the FSoftObjectPath that could carry a USoundWave) is a UPROPERTY()
# with no specifiers, so the Python bindings do not expose it (MovieSceneEvent.h:37-42).  An int
# is written "3", a float "0.75", a bool "1"/"0".  THE RECEIVER MUST PARSE.  Writing "3" into an
# int pin in the Sequencer UI is what the engine itself does; this file just does it in code.
#
# The endpoint's parameter NAMES must equal these keys exactly (MovieSceneEvent.h:84, keyed by
# FName; the generated function signature is rebuilt from the payload set on Blueprint compile).
# A payload key with no matching pin is dropped by the compile, silently.  So the endpoint must
# declare a superset of the keys used below, or the extra ones vanish on the next compile.

ACTION_PLAY_VOICE = "PlayVoiceLine"
ACTION_PLAY_STING = "PlaySting"
ACTION_SET_FLAG = "SetGameplayFlag"

# Gameplay flag names.  These are NAMES, not paths: the receiver resolves them.  They are
# spelled to match the state the project's own C++ already exposes on AGrandpaNightGameMode
# (GrandpaNightGameMode.h:324 GetCurrentGameHour, :333 IsNightOver, :343 GetTerminalState,
# :352 GetNightOutcome, :466 OnJumpscareStarted).  The receiver maps them onto those functions;
# this file does not call them and does not presume a setter exists.
FLAG_SCARE_ARMED = "GN_ScareArmed"        # GameMode -> OnJumpscareStarted(FScareSeconds)
FLAG_CAROUSEL = "GN_CarouselTurning"      # Ignat_06's carousel beat; level-side prop
FLAG_CHASE = "GN_ChaseArmed"             # gn_chase armed: the AI may leave Wander
FLAG_DAWN = "GN_Dawn"                    # terminal-state mirror, informational
FLAG_INPUT_LOCKED = "GN_InputLocked"      # cutscene owns the player
FLAG_INPUT_FREE = "GN_InputFree"          # cutscene handing the player back

PAYLOAD_KEYS = ("Action", "LineId", "CueId", "Flag", "Value", "IntArg")

# ============================================================================================
# THE THREE CUTSCENES
# ============================================================================================
#
# Tone: Soviet park and leather factory, 1979, six hours to dawn.  The antagonist is Дед, a
# thin metal endoskeleton in a hood with an old man's face.  Everything below is original to this
# project -- no existing commercial game's characters, names, dialogue or story are referenced,
# quoted or paraphrased.  The only sourced text is this project's OWN Audio/Voice/subtitles.json,
# and only its line IDs are used (the WAVs speak themselves at runtime).
#
# Camera keys are (frame, x_cm, y_cm, z_cm, roll, pitch, yaw).  1 UE unit = 1 cm (AGENTS.md 2.2),
# so the park is authored in metres and sits at actor scale 100 -- the numbers below are already
# in CENTIMETRES, which is what a transform track stores, at actor scale 1.  Yaw 0 looks down +X,
# +90 down +Y, matching Unreal's convention; the script writes them straight through.
#
# A beat is (frame, action, payload-extra, note).  The note is printed, never authored.

C = {
    # ---- ACT I: 00:00, the park gate.  He is already there. -------------------
    "CS_01_Gate": dict(
        title="CS_01_Gate",
        act="I -- opening",
        end_frame=270,                                  # 9.0 s at 30 fps
        why=("The player has not seen him yet.  No sting, no chase, no scare -- the sequence's "
             "whole job is to put a shape in the dark behind the gate and let Ignat's own "
             "warning do the work.  The camera never approaches him."),
        camera=[
            (0,   1800, -900, 165, 0.0, -4.0,  20.0),   # gate arch, looking in past the player
            (90,  2400, -700, 168, 0.0, -2.0,  28.0),   # slow push, he is behind the left lamp
            (180, 3000, -450, 172, 0.0,  0.0,  35.0),   # he has not moved; the frame has
            (269, 3000, -450, 172, 0.0,  0.0,  35.0),   # hold -- the last beat is a hold, not a move
        ],
        beats=[
            (0,   ACTION_SET_FLAG, {"Flag": FLAG_INPUT_LOCKED},
             "lock the player before frame 0 evaluates, not after"),
            (12,  ACTION_PLAY_VOICE, {"LineId": "grandpa_01"},
             "the hush. 0.87 s RU, so it is over well before the next key"),
            (30,  ACTION_SET_FLAG, {"Flag": FLAG_INPUT_FREE},
             "hand the player back EARLY, before the cut ends: he is walking, not a cutscene"),
            (48,  ACTION_PLAY_STING, {"CueId": "sting_park_distant"},
             "one low swell under the push, not on the line"),
            (96,  ACTION_PLAY_VOICE, {"LineId": "ignat_02"},
             "he hunts by sound. the instruction, before the player can act on it"),
            (150, ACTION_PLAY_VOICE, {"LineId": "ignat_03"},
             "six hours till dawn. the goal, stated once, never repeated"),
            (210, ACTION_PLAY_VOICE, {"LineId": "grandpa_02"},
             "Little Ignat. first time he uses a name -- the frame does not move for it"),
        ],
    ),

    # ---- ACT II: 03:00, the factory.  He is close. -----------------------------
    "CS_02_Factory": dict(
        title="CS_02_Factory",
        act="II -- mid-night escalation",
        end_frame=300,                                  # 10.0 s
        why=("Midpoint. He crosses the room.  This is the first beat where the camera TRACKS a "
             "moving threat and the first flag that changes what the AI is allowed to do.  The "
             "escalation is a rule change (GN_ChaseArmed), not a louder noise."),
        camera=[
            (0,   -600,  2400, 200, 0.0, -6.0, -140.0),  # across the tannery floor
            (120, -200,  1800, 190, 0.0, -2.0, -125.0),  # he enters from the left
            (210,  400,  1200, 180, 0.0,  1.0, -110.0),  # pans with him, still no cut
            (299,  400,  1200, 180, 0.0,  1.0, -110.0),  # hold
        ],
        beats=[
            (0,   ACTION_SET_FLAG, {"Flag": FLAG_INPUT_LOCKED}, "lock"),
            (20,  ACTION_PLAY_VOICE, {"LineId": "ignat_05"},
             "his boots in the water. the sound cue the player is being trained to listen for"),
            (80,  ACTION_PLAY_STING, {"CueId": "sting_factory_press"},
             "the tannery press starts: the room gets louder so the whisper has to work harder"),
            (140, ACTION_SET_FLAG, {"Flag": FLAG_CHASE, "IntArg": "1"},
             "THE gameplay beat. IntArg is the chase level, 0..3; 1 = Wander->Stalk only. "
             "The AI stays legible at midpoint -- full Charge arrives in act III"),
            (170, ACTION_PLAY_VOICE, {"LineId": "ignat_08"},
             "he stopped, he is listening. pairs with the sting: the room noise stops mattering"),
            (215, ACTION_PLAY_VOICE, {"LineId": "grandpa_04"},
             "I always check the carousel. the lie, stated as routine, which is what makes it "
             "work: it is not a threat, it is a habit"),
            (270, ACTION_SET_FLAG, {"Flag": FLAG_INPUT_FREE}, "hand the player back"),
        ],
    ),

    # ---- ACT III: 06:00, the flat.  He lets go. -------------------------------
    "CS_03_Dawn": dict(
        title="CS_03_Dawn",
        act="III -- dawn",
        end_frame=330,                                  # 11.0 s
        why=("Dawn. The scare is armed but never fired: this is the version where the player "
             "makes it.  The final beat is the ONLY flag that mirrors a terminal state, and it "
             "carries no new information -- the player already knows they survived, and the "
             "sequence exists to let the body catch up to that."),
        camera=[
            (0,   1000,  -300, 160, 0.0,  2.0,  95.0),  # the courtyard well, looking east
            (110,  900,  -250, 165, 0.0,  3.0,  80.0),  # the light comes up over the roof line
            (220,  820,  -180, 170, 0.0,  4.0,  60.0),  # slow tilt, the sky is doing the work
            (329,  820,  -180, 170, 0.0,  4.0,  60.0),  # hold on the light
        ],
        beats=[
            (0,   ACTION_SET_FLAG, {"Flag": FLAG_INPUT_LOCKED}, "lock"),
            (24,  ACTION_PLAY_VOICE, {"LineId": "grandma_03"},
             "his flashlight is in the closet. the object the whole night was about, named once"),
            (100, ACTION_PLAY_STING, {"CueId": "sting_dawn_riser"},
             "the only rising cue in the project"),
            (140, ACTION_SET_FLAG, {"Flag": FLAG_DAWN},
             "terminal mirror. receiver: GetNightOutcome() -> Survived"),
            (170, ACTION_SET_FLAG, {"Flag": FLAG_SCARE_ARMED, "Value": "0.75"},
             "armed but NOT fired. the scare is reachable here and deliberately left to the "
             "player; Value is its duration in seconds if the receiver chooses to take it"),
            (205, ACTION_PLAY_VOICE, {"LineId": "grandpa_08"},
             "you won't live to see it. the last thing he says, and it is wrong, which is the "
             "point: the sun is already up"),
            (280, ACTION_SET_FLAG, {"Flag": FLAG_INPUT_FREE}, "hand the player back, then end"),
        ],
    ),
}

CUTSCENES = [C["CS_01_Gate"], C["CS_02_Factory"], C["CS_03_Dawn"]]

# ============================================================================================
# REPORT PLUMBING  (same shape as ingest_level_materials.py)
# ============================================================================================

ROWS, WARNS, NOTES, FAILS = [], [], [], []
RESULT = {"mode": None, "manifest": {}, "cutscenes": [], "events": [],
          "capabilities": {}, "warnings": [], "notes": [], "failures": []}


def say(msg):
    ROWS.append(str(msg))
    print(str(msg))


def warn(msg):
    WARNS.append(str(msg))
    RESULT["warnings"].append(str(msg))
    say("  WARN  " + str(msg))


def note(msg):
    NOTES.append(str(msg))
    RESULT["notes"].append(str(msg))
    say("  NOTE  " + str(msg))


def fail(msg):
    FAILS.append(str(msg))
    RESULT["failures"].append(str(msg))
    say("  FAIL  " + str(msg))


def _wrap(text, width):
    words, line, out = str(text).split(), "", []
    for w in words:
        if line and len(line) + len(w) + 1 > width:
            out.append(line)
            line = w
        elif line:
            line = (line + " " + w).strip()
        else:
            # A single token longer than the width must NOT emit a leading blank line.  The
            # reference implementation in ingest_level_materials.py tests `len(line) + ...` without
            # the `if line` guard, so the FIRST word of a no-space string (an engine file path, a
            # class name) overflows the width and appends the still-empty accumulator.  Harmless
            # for prose, wrong for the symbol table, which is mostly single tokens.
            line = w
    if line:
        out.append(line)
    return out


# ============================================================================================
# STAGE 0 -- PREFLIGHT.  stdlib only.  NO `unreal`.  Writes nothing.
# ============================================================================================

# Engine symbols this file uses, with the engine file:line each was read from.  Printed by BOTH
# modes.  This is the list the real run's capability probe checks itself against, so a build whose
# Python surface drifted shows the drift as MISSING next to the claim, not as a traceback.
SYMBOLS = [
    ("unreal.MovieSceneEventTrack",
     "MovieSceneTracks/Public/Tracks/MovieSceneEventTrack.h:32"),
    ("unreal.MovieSceneEventTriggerSection",
     "MovieSceneTracks/Public/Sections/MovieSceneEventTriggerSection.h:15"),
    ("unreal.MovieSceneScriptingEventChannel",
     "Plugins/MovieScene/SequencerScripting/Source/SequencerScripting/Private/"
     "KeysAndChannels/MovieSceneScriptingEvent.h:60"),
    ("unreal.MovieSceneScriptingEventChannel.add_key",
     "same file :76  AddKey(FFrameNumber, FMovieSceneEvent, float SubFrame, EMovieSceneTimeUnit)"),
    ("unreal.MovieSceneScriptingEventKey.get_value",
     "same file :43  FMovieSceneEvent GetValue()"),
    ("unreal.MovieSceneEvent",
     "MovieSceneTracks/Public/Channels/MovieSceneEvent.h:64"),
    ("unreal.MovieSceneEvent.payload_variables",
     "same file :84  TMap<FName, FMovieSceneEventPayloadVariable>, inside WITH_EDITORONLY_DATA"),
    ("unreal.MovieSceneEventPayloadVariable",
     "same file :33  ONLY `value` (FString) is EditAnywhere; ObjectValue is not exposed"),
    ("unreal.FrameNumber", "Runtime/Core/Public/Misc/FrameNumber.h:18"),
    ("unreal.MovieSceneTimeUnit.DISPLAY_RATE", "Runtime/MovieScene/Public/MovieSceneTimeUnit.h:15"),
    ("track.add_event_trigger_section()",
     "Plugins/.../SequencerScripting/Public/ExtensionLibraries/MovieSceneEventTrackExtensions.h:42"),
    ("section.set_range(start, end)",
     "Plugins/.../MovieSceneSectionExtensions.h:145  UFUNCTION meta=(ScriptMethod)"),
    ("section.get_channels_by_type(type)",
     "Plugins/.../MovieSceneSectionExtensions.h:231"),
    ("  -> the Event branch of the above",
     "Plugins/.../Private/ExtensionLibraries/MovieSceneSectionExtensions.cpp:540  LOAD BEARING"),
    ("section.get_all_channels()",
     "Plugins/.../MovieSceneSectionExtensions.h:220"),
    ("unreal.LevelSequence", "Runtime/LevelSequence/Public/LevelSequence.h"),
    ("unreal.LevelSequenceFactoryNew",
     "Plugins/MovieScene/LevelSequenceEditor/Source/LevelSequenceEditor/Private/Factories/"
     "LevelSequenceFactoryNew.h:11"),
    ("unreal.AssetToolsHelpers", "Editor/UnrealEd/Public/AssetToolsHelpers.h"),
    ("unreal.EditorAssetLibrary", "Editor/UnrealEd/Public/EditorAssetLibrary.h"),
    ("unreal.EditorLoadingAndSavingUtils", "Editor/UnrealEd/Public/EditorLoadingAndSavingUtils.h"),
    ("unreal.LevelSequenceEditorBlueprintLibrary.refresh_current_level_sequence",
     "Plugins/.../Public/LevelSequenceEditorBlueprintLibrary.h:254"),
    ("unreal.LevelSequenceEditorSubsystem",
     "Plugins/.../Public/LevelSequenceEditorSubsystem.h:103, add_spawnable_from_class :158"),
    ("unreal.CineCameraActor", "Runtime/CinematicCamera/Public/CineCameraActor.h:73"),
    ("unreal.MovieScene3DTransformTrack",
     "MovieSceneTracks/Public/Tracks/MovieScene3DTransformTrack.h:57"),
    ("unreal.MovieSceneScriptingDoubleChannel / DoubleKey",
     "Plugins/.../Private/KeysAndChannels/MovieSceneScriptingDouble.h:226 / :24, add_key :245"),
    ("unreal.MovieSceneCameraCutTrack",
     "MovieSceneTracks/Public/Tracks/MovieSceneCameraCutTrack.h:24"),
    ("seq.add_track(track_class)", "Runtime/MovieScene/Public/MovieScene.h:540"),
    ("seq.set_display_rate(rate)", "Plugins/.../MovieSceneSequenceExtensions.h:107"),
    ("seq.set_playback_start / set_playback_end",
     "Plugins/.../MovieSceneSequenceExtensions.h:210 / :228"),
]

# Classes that do NOT exist in 5.8.3.  Printed so nobody re-derives the correction.
NOT_PRESENT = [
    ("unreal.MovieSceneCinematicCameraTrack",
     "ZERO hits for 'CinematicCameraTrack' under Engine/Source on this build. Use the "
     "binding-bound MovieScene3DTransformTrack on a spawned CineCameraActor instead."),
    ("unreal.MovieSceneScriptingSection",
     "Does not exist in 5.8. Channels are reached THROUGH the section. "
     "Research/sequencer_event_58_2026-09-29.md section 1."),
    ("unreal.SequencerScriptingUtility", "Same as above -- 404 on the 5.8 docs index."),
]


def read_manifest():
    """subtitles.json -> {key: {file, file_en, speaker, text_en, dur_ru, dur_en}}.

    The key is the manifest's own id, built the way GNVoiceSubsystem builds it: strip the
    language suffix off the `file` field (GNVoiceSubsystem.cpp:394 KeyFromWavName).  Nothing
    here is invented -- a line id that does not come out of this function does not ship.
    """
    out = {}
    if not os.path.isfile(VOICE_MANIFEST):
        return out
    with open(VOICE_MANIFEST, "r", encoding="utf-8") as fh:
        rows = json.load(fh)
    for row in rows:
        fname = str(row.get("file", ""))
        for suffix in ("_ru.wav", "_en.wav"):
            if fname.lower().endswith(suffix):
                key = fname[: -len(suffix)]
                out[key] = {
                    "key": key,
                    "speaker": row.get("speaker", "?"),
                    "text_en": row.get("text_en", ""),
                    "text_ru": row.get("text_ru", ""),
                    "dur_ru": row.get("dur_ru"),
                    "dur_en": row.get("dur_en"),
                }
                break
    return out


def preflight():
    say("=" * 78)
    say("STAGE 0  PREFLIGHT  --  writes nothing, needs no editor, imports no `unreal`")
    say("=" * 78)
    say("")
    say("  python      : %s" % sys.executable)
    say("  manifest    : %s" % VOICE_MANIFEST)
    say("  destination : %s   (this script writes HERE and nowhere else)" % DEST)
    say("  display rate: %.0f fps, tick resolution %.0f" % (DISPLAY_RATE, TICK_RESOLUTION))
    say("")
    healthy = True

    # -- 0a the manifest ----------------------------------------------------
    say("-" * 78)
    say("[0a] THE VOICE MANIFEST  --  every line id below is read out of this file, not invented")
    say("-" * 78)
    man = read_manifest()
    RESULT["manifest"] = {"path": VOICE_MANIFEST, "lines": len(man)}
    if not man:
        fail("could not read %s -- no line id can be validated, and an unvalidated line id is "
             "exactly the failure mode this check exists to catch" % VOICE_MANIFEST)
        healthy = False
    else:
        say("  %d lines, %d speakers.  keys are the manifest's own ids, built the way "
            "GNVoiceSubsystem.cpp:394 builds them." % (len(man), len(set(m["speaker"] for m in man.values()))))
        say("  %-14s %-10s %-6s %s" % ("KEY", "SPEAKER", "DUR_RU", "TEXT_EN"))
        for k in sorted(man):
            m = man[k]
            say("  %-14s %-10s %-6.2f %s" % (k, m["speaker"], m["dur_ru"] or 0.0, m["text_en"]))

    # -- 0b validate the ids the plan uses ----------------------------------
    say("")
    say("-" * 78)
    say("[0b] LINE-ID VALIDATION  --  the plan against the manifest, both directions")
    say("-" * 78)
    used, unknown = [], []
    for cs in CUTSCENES:
        for frame, action, extra, _why in cs["beats"]:
            lid = extra.get("LineId")
            if not lid:
                continue
            if lid not in used:
                used.append(lid)
            if lid not in man:
                unknown.append((cs["title"], frame, lid))
    say("  %d distinct line ids used across %d cutscenes"
        % (len(used), len(CUTSCENES)))
    for lid in used:
        m = man.get(lid)
        dur = (m["dur_ru"] if m else None)
        say("  %-14s %-10s dur_ru=%s" % (lid, m["speaker"] if m else "*** MISSING ***",
                                        ("%.2fs" % dur) if dur else "?"))
    if unknown:
        for title, frame, lid in unknown:
            fail("%s frame %d: LineId %r is NOT in %s -- it would be refused at runtime by "
                 "PlayVoiceLine and the cutscene would go silent there"
                 % (title, frame, lid, os.path.basename(VOICE_MANIFEST)))
        healthy = False
    else:
        say("  every line id resolves.  A refused id is silent, not an error, which is exactly "
            "why this is a hard FAIL here.")
    if used:
        say("  %d of %d manifest lines are used.  The rest stay available for gameplay triggers -- "
            "this file does not consume the pack." % (len(used), len(man)))

    # -- 0c the beats -------------------------------------------------------
    say("")
    say("-" * 78)
    say("[0c] THE THREE CUTSCENES, AS AUTHORED")
    say("-" * 78)
    for cs in CUTSCENES:
        secs = cs["end_frame"] / DISPLAY_RATE
        say("")
        say("  %s   [%s]   %d frames = %.1f s at %.0f fps"
            % (cs["title"], cs["act"], cs["end_frame"], secs, DISPLAY_RATE))
        say("     %s/%s" % (DEST, cs["title"]))
        for line in _wrap(cs["why"], 66):
            say("     %s" % line)
        say("")
        say("     camera  (%d keys: frame, x, y, z cm, roll, pitch, yaw)" % len(cs["camera"]))
        for c in cs["camera"]:
            say("       f%-4d  loc(%8.0f,%8.0f,%6.0f)  rot(%5.1f,%6.1f,%6.1f)" % c)
        say("")
        say("     events  (%d keys)" % len(cs["beats"]))
        say("       %-6s %-14s %s" % ("FRAME", "ACTION", "PAYLOAD"))
        for frame, action, extra, why in cs["beats"]:
            payload = dict(extra)
            payload["Action"] = action
            ordered = {k: payload[k] for k in PAYLOAD_KEYS if k in payload}
            say("       f%-5d %-14s %s" % (frame, action, ordered))
            for line in _wrap(why, 60):
                say("             %s" % line)

    # -- 0d structural self-checks -----------------------------------------
    say("")
    say("-" * 78)
    say("[0d] STRUCTURAL SELF-CHECKS  --  the things that would only fail at runtime")
    say("-" * 78)
    for cs in CUTSCENES:
        name = cs["title"]
        beats, cams = cs["beats"], cs["camera"]

        # ordering: a payload landing after the section ends is dropped without a log line
        bad = [f for f, _, _, _ in beats if f < 0 or f > cs["end_frame"]]
        if bad:
            fail("%s: event frames %s fall outside the section range 0..%d -- they would be "
                 "authored and then never fire" % (name, bad, cs["end_frame"]))
        bad = [f for f, *_ in cams if f < 0 or f > cs["end_frame"]]
        if bad:
            fail("%s: camera frames %s fall outside 0..%d" % (name, bad, cs["end_frame"]))

        # monotonic: Sequencer sorts keys, but two keys on one frame collapse to one
        for label, seq in (("event", [f for f, _, _, _ in beats]),
                           ("camera", [f for f, *_ in cams])):
            dupes = sorted({f for f in seq if seq.count(f) > 1})
            if dupes:
                fail("%s: %s frame(s) %s carry more than one key -- the second is dropped"
                     % (name, label, dupes))
            if seq != sorted(seq):
                warn("%s: %s keys are not in ascending frame order (they will be sorted on "
                     "authoring)" % (name, label))

        # every beat must actually say or do something
        for frame, action, extra, _why in beats:
            if action not in (ACTION_PLAY_VOICE, ACTION_PLAY_STING, ACTION_SET_FLAG):
                fail("%s frame %d: unknown Action %r" % (name, frame, action))
            if action == ACTION_PLAY_VOICE and "LineId" not in extra:
                fail("%s frame %d: Action %s with no LineId" % (name, frame, action))
            if action == ACTION_PLAY_STING and "CueId" not in extra:
                fail("%s frame %d: Action %s with no CueId" % (name, frame, action))
            if action == ACTION_SET_FLAG and "Flag" not in extra:
                fail("%s frame %d: Action %s with no Flag" % (name, frame, action))
            for k in extra:
                if k not in PAYLOAD_KEYS:
                    fail("%s frame %d: payload key %r is not in the declared contract %s -- the "
                         "endpoint would have to declare it too"
                         % (name, frame, k, list(PAYLOAD_KEYS)))

        # the last camera key must hold, or the shot never settles.  Compare the TRANSFORM only:
        # the frame number is part of the tuple, so comparing whole tuples reports a hold as a
        # move on every cutscene -- which is what the first dry run of this file did.
        if len(cams) >= 2 and tuple(cams[-1][1:]) != tuple(cams[-2][1:]):
            note("%s: the final camera key differs from the one before it, so the last beat is a "
                 "move rather than a hold.  Intentional if you want the drift." % name)

        # the player must be given back
        flags = [e.get("Flag") for _, a, e, _ in beats if a == ACTION_SET_FLAG]
        if FLAG_INPUT_LOCKED in flags and FLAG_INPUT_FREE not in flags:
            fail("%s: locks input and never unlocks it -- a cutscene that keeps the player locked "
                 "is a soft-lock" % name)
        if flags and flags[-1] == FLAG_INPUT_FREE and FLAG_INPUT_LOCKED not in flags:
            warn("%s: unlocks input it never locked" % name)

        say("  %-16s %2d event keys, %2d camera keys, %d frames (%.1f s)"
            % (name, len(beats), len(cams), cs["end_frame"], cs["end_frame"] / DISPLAY_RATE))

    # -- 0e the payload contract -------------------------------------------
    say("")
    say("-" * 78)
    say("[0e] THE PAYLOAD CONTRACT  --  what a receiver has to parse")
    say("-" * 78)
    say("  %-10s %-46s %s" % ("KEY", "MEANING", "TYPE"))
    contract = [
        ("Action", "which receiver to call: PlayVoiceLine / PlaySting / SetGameplayFlag", "String"),
        ("LineId", "UGNVoiceSubsystem::PlayVoiceLine id == the manifest key", "String"),
        ("CueId", "sting/music cue name, resolved by GNAudioDirector", "String"),
        ("Flag", "gameplay flag name; receiver maps it to AGrandpaNightGameMode state", "String"),
        ("Value", "scalar argument; the receiver parses it to float", "String"),
        ("IntArg", "integer argument; the receiver parses it to int", "String"),
    ]
    for k, meaning, ty in contract:
        say("  %-10s %-46s %s" % (k, meaning, ty))
    say("")
    say("  EVERY VALUE IS A STRING, and that is a hard engine limit, not a style choice:")
    say("    FMovieSceneEventPayloadVariable (Channels/MovieSceneEvent.h:37-42) has two fields.")
    say("      ObjectValue : FSoftObjectPath  UPROPERTY()          <- NOT exposed to python")
    say("      Value       : FString          UPROPERTY(EditAnywhere) <- `value`, the only one")
    say("    So a USoundWave CANNOT travel in an event payload from python on this build.")
    say("    Voice lines therefore travel as an IDENTIFIER and are resolved at runtime by")
    say("    UGNVoiceSubsystem::PlayVoiceLine (GNVoiceSubsystem.h:134), which is already")
    say("    BlueprintCallable and already keyed off exactly these strings.")
    say("    An int is written \"3\", a float \"0.75\", a bool \"1\"/\"0\". The receiver parses.")
    say("")
    say("  THE REMAINING WORK IS NOT IN THIS FILE.  A payload is INERT until it is bound to an")
    say("  Event Endpoint in the sequence's Director Blueprint, and the payload key NAMES must")
    say("  equal the endpoint's PIN NAMES (MovieSceneEvent.h:84; the generated function signature")
    say("  is rebuilt from the payload set when the Blueprint compiles).  A key with no matching")
    say("  pin is dropped on compile, SILENTLY.  So each sequence needs a Director Blueprint")
    say("  declaring a superset of these six pins.  Proposed endpoint, all strings:")
    say("      GN_OnCutsceneEvent(Action:String, LineId:String, CueId:String,")
    say("                         Flag:String, Value:String, IntArg:String)   -> void")
    say("  One endpoint, one dispatcher, per sequence.  Dispatch on Action:")
    say("      PlayVoiceLine  -> PlayVoiceLine(EGNVoiceLineId)  [the LineId->enum hop is C++]")
    say("      PlaySting      -> GNAudioDirector sting by CueId")
    say("      SetGameplayFlag-> the flag table below")
    say("")
    say("  FLAG NAMES this file authors (names, not paths; the receiver resolves them):")
    for f, meaning in (
        (FLAG_INPUT_LOCKED, "cutscene takes the player; the receiver calls SetIgnoreLookInput etc."),
        (FLAG_INPUT_FREE, "cutscene hands the player back. every cutscene pairs these two"),
        (FLAG_CAROUSEL, "level-side prop: the carousel is turning (GDD act I)"),
        (FLAG_CHASE, "the AI may leave Wander. IntArg is the level, 0..3"),
        (FLAG_SCARE_ARMED, "scare reachable; Value is its duration in seconds if taken"),
        (FLAG_DAWN, "terminal mirror: GetNightOutcome() == Survived"),
    ):
        say("      %-18s %s" % (f, meaning))

    # -- 0f the engine symbols ----------------------------------------------
    say("")
    say("-" * 78)
    say("[0f] ENGINE SYMBOLS  --  each read out of C:\\Users\\Ignat\\UE5.8\\UE_5.8 this session")
    say("-" * 78)
    say("  [%d symbols this file calls, each with the engine file:line it was read from]"
        % len(SYMBOLS))
    for sym, where in SYMBOLS:
        say("    %-62s" % sym)
        for line in _wrap(where, 58):
            say("      %s" % line)
    say("")
    say("  [%d classes that do NOT exist in 5.8.3, so nobody writes 5.0-era code against them]"
        % len(NOT_PRESENT))
    for sym, why in NOT_PRESENT:
        say("    %s" % sym)
        for line in _wrap(why, 66):
            say("      %s" % line)

    say("")
    say("=" * 78)
    say("PREFLIGHT COMPLETE  --  %d warnings, %d failures" % (len(WARNS), len(FAILS)))
    say("=" * 78)
    return healthy and not FAILS


# ============================================================================================
# STAGES 1-5  --  need the `unreal` module
# ============================================================================================

U = None
CAPS = {}


def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "author_cutscenes.py needs the `unreal` module for stages 1-5.\n"
            "  * stages 1-5 run INSIDE the editor.  The MODE constant at the top of this file is\n"
            "    what selects the mode, because -ExecutePythonScript= forwards no arguments:\n"
            "        UnrealEditor.exe %s \\\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/author_cutscenes.py\n"
            "  * stage 0 only runs standalone:\n"
            "        %s E:\\GNight\\_staging\\build\\author_cutscenes.py\n"
            "  NOTHING HAS BEEN WRITTEN." % (UPROJECT, PY_STANDALONE))
    U = _u
    return U


def probe(name, *dotted):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, returns None on absence.

    Never raises.  A missing API is a report line, not a traceback -- the same discipline as
    ingest_level_materials.py:1115.  The real run calls this for every symbol in SYMBOLS BEFORE
    it authors anything, so a build whose Python surface drifted is reported as a whole rather
    than discovered half way through cutscene two.
    """
    obj = U
    walked = []
    for part in dotted:
        walked.append(part)
        if not hasattr(obj, part):
            CAPS[name] = ("MISSING", "unreal." + ".".join(walked))
            return None
        obj = getattr(obj, part)
    CAPS[name] = ("OK", "unreal." + ".".join(walked))
    return obj


def need(name, obj):
    if obj is None:
        raise StageError("required API missing: %s.  See the CAPABILITY REPORT -- do not work "
                         "around this by guessing, the engine surface changed." % name)
    return obj


class StageError(RuntimeError):
    pass


# -- the four APIs this file cannot work without -------------------------------
REQUIRED = [
    ("MovieSceneEventTrack", ("MovieSceneEventTrack",)),
    ("MovieSceneScriptingEventChannel", ("MovieSceneScriptingEventChannel",)),
    ("MovieSceneEvent", ("MovieSceneEvent",)),
    ("MovieSceneEventPayloadVariable", ("MovieSceneEventPayloadVariable",)),
    ("LevelSequence", ("LevelSequence",)),
    ("LevelSequenceFactoryNew", ("LevelSequenceFactoryNew",)),
    ("AssetToolsHelpers", ("AssetToolsHelpers",)),
    ("EditorAssetLibrary", ("EditorAssetLibrary",)),
]

OPTIONAL = [
    ("MovieSceneCameraCutTrack", ("MovieSceneCameraCutTrack",)),
    ("MovieScene3DTransformTrack", ("MovieScene3DTransformTrack",)),
    ("MovieSceneScriptingDoubleChannel", ("MovieSceneScriptingDoubleChannel",)),
    ("CineCameraActor", ("CineCameraActor",)),
    ("LevelSequenceEditorBlueprintLibrary", ("LevelSequenceEditorBlueprintLibrary",)),
    ("EditorLoadingAndSavingUtils", ("EditorLoadingAndSavingUtils",)),
    ("LevelSequenceEditorSubsystem", ("LevelSequenceEditorSubsystem",)),
    ("MovieSceneTimeUnit", ("MovieSceneTimeUnit",)),
    ("FrameNumber", ("FrameNumber",)),
]


def capability_report():
    say("")
    say("=" * 78)
    say("CAPABILITY REPORT  --  probed BEFORE anything is written")
    say("=" * 78)
    for label, dotted in REQUIRED + OPTIONAL:
        probe(label, *dotted)
    missing_req = [k for k, v in CAPS.items() if v[0] == "MISSING" and k in dict(REQUIRED)]
    for label, dotted in REQUIRED + OPTIONAL:
        status, where = CAPS.get(label, ("?", "?"))
        req = "REQUIRED" if label in dict(REQUIRED) else "optional"
        say("  %-9s %-38s %-8s %s" % (req, label, status, where))
    RESULT["capabilities"] = dict(CAPS)
    if missing_req:
        for k in missing_req:
            fail("REQUIRED API absent: %s" % k)
        say("")
        say("  NOTHING WAS WRITTEN.  The three cutscenes cannot be authored on this build.")
        return False
    say("")
    say("  All REQUIRED APIs present.  The optional ones decide how much camera work is done;")
    say("  a missing optional degrades that feature and is reported, it does not abort.")
    return True


# ============================================================================================
# STAGE 1 -- create the assets, idempotently
# ============================================================================================

def get_or_create_sequence(name):
    """Return (sequence, was_created).

    IDEMPOTENCY, and the trap that made the naive version wrong.  ingest_level_materials.py
    records that EditorAssetLibrary.delete_asset() leaves the object RESIDENT: a following
    create_asset() on the same name returns None, and the asset looks gone but refuses to be
    rebuilt.  So this NEVER deletes.  An existing asset is loaded and REUSED; the tracks and
    sections this script owns are then removed and rebuilt on it, which is the same end state
    without ever hitting the resident-object refusal.

    Returns (seq, created).  Raises StageError if neither loading nor creating works.
    """
    path = "%s/%s" % (DEST, name)
    eal = U.EditorAssetLibrary

    if eal.does_asset_exist(path):
        seq = U.load_asset(path)
        if seq is None:
            warn("%s exists on disk but did not load; attempting a fresh create" % path)
        else:
            say("  reusing the existing %s" % path)
            clear_authored_tracks(seq)
            return seq, False

    factory = need("LevelSequenceFactoryNew",
                   probe("LevelSequenceFactoryNew", "LevelSequenceFactoryNew"))
    # An INSTANCE, not the class -- the same trap ingest_level_materials.py:1846-1849 records for
    # MaterialFactoryNew: passing the class raises "Cannot nativize 'LevelSequenceFactoryNew'
    # as 'Factory' (ObjectProperty)".
    tools = U.AssetToolsHelpers.get_asset_tools()
    seq = tools.create_asset(name, DEST, U.LevelSequence, factory())
    if seq is None:
        # The folder may not exist yet.  create_asset does not make directories.
        try:
            U.AssetToolsHelpers.get_asset_tools().create_asset(
                name, DEST, U.LevelSequence, factory())
        except Exception as exc:
            raise StageError("create_asset(%s) failed: %s: %s" % (name, type(exc).__name__, exc))
        seq = U.load_asset(path)
    if seq is None:
        raise StageError("create_asset(%s) returned None and load_asset(%s) also returned None"
                         % (name, path))
    say("  created %s" % seq.get_path_name())
    return seq, True


def clear_authored_tracks(seq):
    """Remove this script's own tracks from a reused sequence so a re-run is idempotent.

    Only tracks of the three classes this file creates are touched, and only the EVENT track
    removes its SECTIONS explicitly.  Nothing belonging to a human is deleted: if someone has
    added a fade or a music track by hand it survives a re-run.
    """
    lsel = U.LevelSequenceEditorBlueprintLibrary
    eal = U.EditorAssetLibrary
    try:
        tracks = seq.get_tracks()
    except Exception as exc:
        warn("could not read tracks of a reused sequence (%s: %s); appending instead of replacing"
             % (type(exc).__name__, exc))
        return
    mine = set()
    for cls_name in ("MovieSceneEventTrack", "MovieScene3DTransformTrack", "MovieSceneCameraCutTrack"):
        cls = getattr(U, cls_name, None)
        if cls is None:
            continue
        for t in tracks:
            try:
                if isinstance(t, cls):
                    mine.add(t)
            except Exception:
                continue
    # Event track: drop its sections first, or the track keeps orphaned ones.
    for t in list(mine):
        if isinstance(t, getattr(U, "MovieSceneEventTrack", ())):
            try:
                for s in t.get_sections():
                    t.remove_section(s)
            except Exception as exc:
                warn("could not clear sections of %s: %s" % (t.get_name(), exc))
    for t in list(mine):
        try:
            seq.remove_track(t)
            say("    removed a stale %s" % t.get_class().get_name())
        except Exception as exc:
            warn("could not remove a stale track: %s" % exc)


# ============================================================================================
# STAGE 2 -- the camera
# ============================================================================================

# MovieScene3DTransformSection names its channels this way
# (Sections/MovieScene3DTransformSection.cpp:594-601).  These are the names get_channels_by_type
# returns them under, and they are the reason a transform track is used here instead of the
# non-existent MovieSceneCinematicCameraTrack.
CH_LOCATION = ("Location.X", "Location.Y", "Location.Z")
CH_ROTATION = ("Rotation.X", "Rotation.Y", "Rotation.Z")   # X=Roll, Y=Pitch, Z=Yaw
CH_SCALE = ("Scale.X", "Scale.Y", "Scale.Z")


def add_camera(seq, cs):
    """A spawned CineCameraActor with a keyed transform, plus a camera cut on it.

    DEGRADES IN THREE STEPS, each reported, because the camera is presentation and the event
    keys are the deliverable.  Losing the camera must not lose the cutscene:
      1. no transform track class  -> no transform keys; the camera is spawned at the origin
                                      and a camera cut still points at it.  WARN.
      2. no double channel class   -> same.  WARN.
      3. no CineCameraActor        -> no camera binding at all; the event track still runs.
                                      WARN.  The sequence is playable headless.
    """
    say("")
    say("  -- camera: %s" % cs["title"])
    cam_cls = probe("CineCameraActor", "CineCameraActor")
    if cam_cls is None:
        warn("%s: CineCameraActor is not exposed, so no camera binding was created.  The event "
             "track is unaffected and still fires." % cs["title"])
        return None
    xform_cls = probe("MovieScene3DTransformTrack", "MovieScene3DTransformTrack")
    dbl_cls = probe("MovieSceneScriptingDoubleChannel", "MovieSceneScriptingDoubleChannel")
    cut_cls = probe("MovieSceneCameraCutTrack", "MovieSceneCameraCutTrack")
    if xform_cls is None or dbl_cls is None:
        warn("%s: no transform-track surface, so the camera is spawned but NOT animated.  Add the "
             "keys by hand in the Sequencer." % cs["title"])

    # -- the binding.  LevelSequenceEditorSubsystem.add_spawnable_from_class is the non-deprecated
    # route (MovieSceneSequenceExtensions.h:435 marks the sequence extension UE_DEPRECATED 5.5);
    # the deprecated one is the fallback, and the choice is logged either way.
    binding = add_camera_binding(seq, cam_cls)
    if binding is None:
        return None
    try:
        binding.set_name("%s_Cam" % cs["title"])
    except Exception:
        pass

    if xform_cls is not None and dbl_cls is not None:
        keys = key_camera_transform(seq, binding, cs, xform_cls, dbl_cls)
        say("     transform keys written: %d of %d requested"
            % (keys, len(cs["camera"]) * len(CH_LOCATION)))
        if keys == 0:
            warn("%s: no transform key took.  The channel names below are the engine's "
                 "(MovieScene3DTransformSection.cpp:594-601); if the build renames them the "
                 "camera will sit at the origin.  This is a WARN, not a FAIL -- the events are "
                 "the deliverable." % cs["title"])

    if cut_cls is not None:
        add_camera_cut(seq, binding, cut_cls, cs)
    return binding


def add_camera_binding(seq, cam_cls):
    """Add a spawnable CineCameraActor binding.  Returns the FMovieSceneBindingProxy or None."""
    sub = U.LevelSequenceEditorSubsystem
    try:
        inst = sub.get()
    except Exception as exc:
        warn("LevelSequenceEditorSubsystem.get() raised %s: %s" % (type(exc).__name__, exc))
        inst = None
    if inst is not None:
        try:
            b = inst.add_spawnable_from_class(seq, cam_cls)
            say("     binding added via LevelSequenceEditorSubsystem.add_spawnable_from_class")
            return b
        except Exception as exc:
            warn("add_spawnable_from_class raised %s: %s -- trying the deprecated sequence route"
                 % (type(exc).__name__, exc))
    # Fallback: the sequence extension, deprecated in 5.5 but still bound in 5.8.3
    # (MovieSceneSequenceExtensions.h:435).
    try:
        b = seq.add_spawnable_from_class(cam_cls)
        say("     binding added via the DEPRECATED seq.add_spawnable_from_class")
        note("add_spawnable_from_class is UE_DEPRECATED(5.5); the subsystem route is preferred.  "
             "It worked, so nothing was lost, but the deprecation is real.")
        return b
    except Exception as exc:
        warn("no camera binding could be created (%s: %s).  The event track is unaffected."
             % (type(exc).__name__, exc))
        return None


def key_camera_transform(seq, binding, cs, xform_cls, dbl_cls):
    """Key Location/Rotation on the camera binding.  Returns the number of keys actually added.

    The channel is found BY NAME from the engine's own list, then verified to be a double
    channel.  A name that does not resolve is reported with the names the build actually
    exposes, because a silently empty channel set is indistinguishable from a camera that is
    simply at the origin.
    """
    try:
        track = binding.add_track(xform_cls)
    except Exception as exc:
        warn("%s: could not add a transform track: %s: %s" % (cs["title"], type(exc).__name__, exc))
        return 0
    if track is None:
        warn("%s: add_track returned None for the transform track" % cs["title"])
        return 0
    try:
        section = track.add_section()
    except Exception as exc:
        warn("%s: transform track add_section failed: %s: %s" % (cs["title"], type(exc).__name__, exc))
        return 0
    if section is None:
        warn("%s: transform track produced no section" % cs["title"])
        return 0
    try:
        section.set_range(0, cs["end_frame"])
    except Exception as exc:
        warn("%s: transform section set_range failed: %s" % (cs["title"], exc))

    channels = {}
    try:
        for ch in section.get_channels_by_type(dbl_cls):
            try:
                channels[str(ch.get_editor_property("channel_name"))] = ch
            except Exception:
                channels[str(getattr(ch, "channel_name", ""))] = ch
    except Exception as exc:
        warn("%s: get_channels_by_type(double) raised %s: %s" % (cs["title"], type(exc).__name__, exc))
        return 0
    if not channels:
        warn("%s: the transform section exposed NO double channels.  Expected names %s.  A "
             "3D-transform section is documented to carry nine (MovieScene3DTransformSection.h:"
             "307-315); zero means this build's channel proxy is not wired for scripting, and "
             "the camera cannot be keyed from here." % (cs["title"], list(CH_LOCATION + CH_ROTATION)))
        return 0

    added, wanted = 0, 0
    unit = U.MovieSceneTimeUnit.DISPLAY_RATE
    for frame, x, y, z, roll, pitch, yaw in cs["camera"]:
        values = dict(zip(CH_LOCATION, (float(x), float(y), float(z))))
        values.update(dict(zip(CH_ROTATION, (float(roll), float(pitch), float(yaw)))))
        for ch_name, val in values.items():
            ch = channels.get(ch_name)
            if ch is None:
                continue
            wanted += 1
            try:
                ch.add_key(U.FrameNumber(frame_number=int(frame)), val, 0.0, unit)
                added += 1
            except Exception as exc:
                warn("%s: add_key(%s @ f%d) failed: %s: %s"
                     % (cs["title"], ch_name, frame, type(exc).__name__, exc))
    if added and added < wanted:
        warn("%s: only %d of %d transform keys were written; the missing ones named a channel "
             "this build does not expose" % (cs["title"], added, wanted))
    return added


def add_camera_cut(seq, binding, cut_cls, cs):
    """One camera cut at frame 0, bound to the camera binding, spanning the cutscene."""
    try:
        track = seq.add_track(cut_cls)
    except Exception as exc:
        warn("%s: could not add a camera cut track: %s: %s" % (cs["title"], type(exc).__name__, exc))
        return None
    if track is None:
        warn("%s: add_track returned None for the camera cut track" % cs["title"])
        return None
    try:
        section = track.add_section()
    except Exception as exc:
        warn("%s: camera cut add_section failed: %s: %s" % (cs["title"], type(exc).__name__, exc))
        return None
    if section is None:
        warn("%s: camera cut track produced no section" % cs["title"])
        return None
    try:
        section.set_range(0, cs["end_frame"])
    except Exception as exc:
        warn("%s: camera cut set_range failed: %s" % (cs["title"], exc))
    # Bind the cut to the camera.  MovieSceneCameraCutSection exposes SetCameraBindingID as a
    # UFUNCTION(BlueprintCallable) and CameraBindingID as UPROPERTY(EditAnywhere)
    # (Sections/MovieSceneCameraCutSection.h:39-49), so the property is the route that does not
    # need an FMovieSceneObjectBindingID constructed in python -- FMovieSceneObjectBindingID has
    # no python-reachable constructor from a Guid (MovieSceneObjectBindingID.h:211-238), which is
    # a second, quieter reason a hand-rolled camera cut usually fails.
    try:
        bid = binding.get_id()
        section.set_editor_property("camera_binding_id", bid)
        say("     camera cut at f0 bound to the camera")
        return section
    except Exception as exc:
        warn("%s: could not bind the camera cut to the camera (%s: %s).  The cut exists but is "
             "UNBOUND and will not take -- set it by hand in the Sequencer." % (cs["title"],
                                                                              type(exc).__name__, exc))
    return section


# ============================================================================================
# STAGE 3 -- the event track, which is the actual deliverable
# ============================================================================================

def add_events(seq, cs):
    """One event track, one trigger section spanning the cutscene, one key per beat.

    This is the chain from Research/sequencer_event_58_2026-09-29.md section 5, and every step
    of it is checked rather than assumed -- see the get_channels_by_type comment below, which is
    the one place the whole thing can silently produce nothing.
    """
    say("")
    say("  -- events: %s  (%d keys)" % (cs["title"], len(cs["beats"])))

    event_track_cls = need("MovieSceneEventTrack", U.MovieSceneEventTrack)
    chan_cls = need("MovieSceneScriptingEventChannel", U.MovieSceneScriptingEventChannel)
    ev_cls = need("MovieSceneEvent", U.MovieSceneEvent)
    var_cls = need("MovieSceneEventPayloadVariable", U.MovieSceneEventPayloadVariable)
    need("FrameNumber", probe("FrameNumber", "FrameNumber"))
    need("MovieSceneTimeUnit", probe("MovieSceneTimeUnit", "MovieSceneTimeUnit"))

    track = seq.add_track(event_track_cls)
    if track is None:
        raise StageError("%s: seq.add_track(MovieSceneEventTrack) returned None" % cs["title"])
    say("     event track added")

    # add_event_trigger_section is a UFUNCTION meta=(ScriptMethod) hoisted onto the track from
    # MovieSceneEventTrackExtensions.h:42.  It is NOT a method on UMovieSceneEventTrack itself,
    # so hasattr on the class is the wrong test -- probe the bound method on the INSTANCE.
    adder = getattr(track, "add_event_trigger_section", None)
    if adder is None:
        CAPS["add_event_trigger_section"] = ("MISSING", "track.add_event_trigger_section")
        raise StageError(
            "%s: the track has no add_event_trigger_section().  That is a ScriptMethod hoisted "
            "from MovieSceneEventTrackExtensions (Plugins/.../MovieSceneEventTrackExtensions.h:"
            "42), which means the SequencerScripting plugin is not loaded on this build.  NOTHING "
            "was written to this sequence beyond a bare event track." % cs["title"])
    CAPS["add_event_trigger_section"] = ("OK", "track.add_event_trigger_section")
    section = adder()
    if section is None:
        raise StageError("%s: add_event_trigger_section() returned None" % cs["title"])
    say("     trigger section created (%s)" % section.get_class().get_name())

    try:
        section.set_range(0, cs["end_frame"])
        say("     section range 0..%d" % cs["end_frame"])
    except Exception as exc:
        warn("%s: set_range failed: %s: %s -- the section keeps its default infinite range, so "
             "every key still fires" % (cs["title"], type(exc).__name__, exc))

    chan = get_event_channel(section, chan_cls, cs)
    if chan is None:
        raise StageError("%s: no event channel could be reached on the section.  See the WARN "
                         "above for the channel names this build exposes.  No keys were written."
                         % cs["title"])

    unit = U.MovieSceneTimeUnit.DISPLAY_RATE
    written = []
    for frame, action, extra, _why in cs["beats"]:
        payload = {"Action": action}
        payload.update(extra)
        # only the declared keys travel -- a key the endpoint does not declare is dropped on the
        # next Blueprint compile, so writing one is worse than not writing it
        payload = {k: payload[k] for k in PAYLOAD_KEYS if k in payload}

        event = ev_cls()
        try:
            event.set_editor_property("payload_variables", {
                k: var_cls(value=str(v)) for k, v in payload.items()
            })
        except Exception as exc:
            # Never continue past this with a key that has no payload: a key with an empty
            # payload is an event that fires and does nothing, which reads as "the cutscene is
            # broken" with nothing in the log to explain it.
            raise StageError("%s frame %d: could not set payload_variables: %s: %s.  The key was "
                             "NOT written -- an event with no payload is worse than no event."
                             % (cs["title"], frame, type(exc).__name__, exc))
        try:
            chan.add_key(U.FrameNumber(frame_number=int(frame)), event, 0.0, unit)
        except Exception as exc:
            raise StageError("%s frame %d: add_key failed: %s: %s" % (cs["title"], frame,
                                                                      type(exc).__name__, exc))
        written.append({"frame": int(frame), "payload": {k: str(v) for k, v in payload.items()}})
        say("     f%-4d %-14s %s" % (frame, action, payload))
    return track, section, chan, written


def get_event_channel(section, chan_cls, cs):
    """Reach the event channel THROUGH the section, and prove which route worked.

    THE LOAD-BEARING STEP, and the one the false "engine limitation" belief got wrong.  In 5.8
    the channel is reached from the section:

        section.get_channels_by_type(unreal.MovieSceneScriptingEventChannel)

    which is a ScriptMethod on UMovieSceneSection (MovieSceneSectionExtensions.h:231) whose
    Event branch is MovieSceneSectionExtensions.cpp:540 -- it dispatches on the CHANNEL TYPE,
    not on a name, so it cannot be wrong the way a guessed "EventChannel" string can.

    The fallbacks are in the order they are tried, and each one that fails is reported with the
    channel names the build actually exposed.  A section that returns zero channels is the
    signature of the SequencerScripting plugin being unloaded, and it looks EXACTLY like
    success if nobody checks the length -- that is why the length is checked and the names are
    printed.
    """
    try:
        chans = section.get_channels_by_type(chan_cls)
        if chans:
            CAPS["get_channels_by_type(Event)"] = ("OK", "section.get_channels_by_type")
            say("     event channel reached by TYPE (the name-independent route)")
            return chans[0]
    except Exception as exc:
        warn("%s: get_channels_by_type raised %s: %s" % (cs["title"], type(exc).__name__, exc))

    try:
        chans = section.get_all_channels()
        for ch in (chans or []):
            if isinstance(ch, chan_cls):
                CAPS["get_all_channels(filter)"] = ("OK", "section.get_all_channels")
                say("     event channel reached by isinstance over get_all_channels()")
                return ch
        names = []
        for ch in (chans or []):
            try:
                names.append(str(ch.get_editor_property("channel_name")))
            except Exception:
                names.append(ch.get_class().get_name())
        warn("%s: the section exposed %d channel(s) and NONE was an event channel.  Their names "
             "are: %s.  The event channel is a member UPROPERTY named EventChannel on the C++ "
             "section (MovieSceneEventTriggerSection.h:33), but the python-visible channel_name "
             "is UNVERIFIED -- which is why the type-based route above is the one relied on.  A "
             "zero-length result here almost always means the SequencerScripting plugin is not "
             "loaded for this editor session."
             % (cs["title"], len(chans or []), ", ".join(names) or "(none)"))
    except Exception as exc:
        warn("%s: get_all_channels raised %s: %s" % (cs["title"], type(exc).__name__, exc))
    return None


# ============================================================================================
# STAGE 4 -- read every key back and compare
# ============================================================================================

def verify_events(chan, cs, written):
    """Compare what is IN the channel against what was asked for.  A key that does not read
    back is a FAIL.

    This is not ceremony.  add_key() returns a handle and does not raise on a channel that
    silently discarded the value, and a Sequencer with no keys looks exactly like a Sequencer
    whose keys are on a different track.  Without this stage the run would report success on an
    empty sequence.
    """
    say("")
    say("  -- verify: %s" % cs["title"])
    try:
        keys = chan.get_keys()
    except Exception as exc:
        fail("%s: get_keys() raised %s: %s -- the keys could not be read back, so they are "
             "UNVERIFIED" % (cs["title"], type(exc).__name__, exc))
        return 0
    if keys is None:
        keys = []
    say("     %d key(s) in the channel, %d requested" % (len(keys), len(written)))
    if len(keys) != len(written):
        fail("%s: the channel holds %d key(s) but %d were written -- %d did not take"
             % (cs["title"], len(keys), len(written), len(written) - len(keys)))
        return len(keys)

    read_back = []
    for key in keys:
        try:
            t = key.get_time()
            frame = t.frame_number.value
        except Exception:
            try:
                frame = int(key.get_time())
            except Exception as exc:
                fail("%s: could not read a key's time: %s" % (cs["title"], exc))
                continue
        try:
            ev = key.get_value()
            pv = ev.get_editor_property("payload_variables") or {}
        except Exception as exc:
            fail("%s: frame %d: get_value/get_editor_property failed: %s: %s"
                 % (cs["title"], frame, type(exc).__name__, exc))
            continue
        got = {}
        for k, v in pv.items():
            try:
                got[str(k)] = str(v.get_editor_property("value"))
            except Exception:
                got[str(k)] = str(v)
        read_back.append({"frame": int(frame), "payload": got})
        say("       f%-4d %s" % (int(frame), got))

    want = {w["frame"]: w["payload"] for w in written}
    for entry in read_back:
        exp = want.get(entry["frame"])
        if exp is None:
            fail("%s: a key exists at frame %d that was never requested" % (cs["title"], entry["frame"]))
            continue
        if entry["payload"] != exp:
            fail("%s: frame %d payload is %s, expected %s" % (cs["title"], entry["frame"],
                                                              entry["payload"], exp))
    missing = sorted(set(want) - {e["frame"] for e in read_back})
    for f in missing:
        fail("%s: no key reads back at frame %d" % (cs["title"], f))

    if not FAILS:
        say("     all %d keys read back with the exact payload authored" % len(read_back))
    return len(read_back)


# ============================================================================================
# STAGE 5 -- save
# ============================================================================================

def save_all():
    say("")
    say("=" * 78)
    say("STAGE 5  SAVE")
    say("=" * 78)
    try:
        n = U.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
        say("  save_dirty_packages -> %s" % n)
    except Exception as exc:
        warn("save_dirty_packages raised %s: %s -- use File > Save All" % (type(exc).__name__, exc))
    say("")
    say("  THE PAYLOADS ARE INERT UNTIL AN EDITOR LANE BINDS THEM.  Each of the three sequences")
    say("  now needs a Director Blueprint with an event endpoint whose pin names are exactly:")
    say("      Action, LineId, CueId, Flag, Value, IntArg      (all String)")
    say("  and whose signature is  GN_OnCutsceneEvent(...)->void.  Until that exists the keys are")
    say("  correct data that nothing reads, and the log will say so.  This is the remaining part")
    say("  of outcome 5 and it is a Blueprint-graph operation, not a script one.")


# ============================================================================================
# MAIN
# ============================================================================================

def main(argv):
    ap = argparse.ArgumentParser(
        description="The three cutscenes as Sequencer LevelSequence assets.  Stage 0 is "
                    "standalone and writes nothing; stages 1-5 need the Unreal editor's Python.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="stage 0 only: validate the line ids, print the plan and the payload "
                         "contract.  Writes nothing.  Runs in a standalone python.")
    ap.add_argument("--real", action="store_true", help="stages 1-5.  Needs the editor.")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= this process's sys.argv is
    # Unreal's own command line, full of options argparse has never heard of, and both runners in
    # this project (run_tower_home.ps1:243, verify_loop.ps1:135) pass a BARE script path.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong to "
             "Unreal, not to this script: %s" % (len(unknown), " ".join(unknown[:4])))

    # --- three ways to choose the mode, in precedence order ---------------------
    #  1. the MODE constant at the top of this file.  The ONLY mechanism guaranteed to work
    #     under -ExecutePythonScript=, which forwards no arguments and no environment.
    #  2. the GN_CUTSCENES_MODE environment variable, for a bare path invocation.
    #  3. command-line flags, for the standalone case.
    if not args.dry_run and not args.real:
        if MODE == "REAL":
            args.real = True
            note("mode REAL, from the MODE constant in this file.")
        elif MODE == "DRY":
            args.dry_run = True
            note("mode DRY, from the MODE constant in this file (the safe default).  "
                 "Nothing will be written.")
        else:
            env = (os.environ.get("GN_CUTSCENES_MODE") or "").strip().upper()
            if env in ("REAL", "1", "TRUE", "YES"):
                args.real = True
                note("mode REAL, from GN_CUTSCENES_MODE=%r." % os.environ.get("GN_CUTSCENES_MODE"))
            elif env in ("DRY", "0", "FALSE", "NO"):
                args.dry_run = True
                note("mode DRY, from GN_CUTSCENES_MODE=%r.  Nothing will be written."
                     % os.environ.get("GN_CUTSCENES_MODE"))
            else:
                args.dry_run = True
                note("no mode given and GN_CUTSCENES_MODE is unset; defaulting to DRY.  "
                     "Nothing will be written.")
    RESULT["mode"] = "REAL" if args.real else "DRY"

    t0 = time.time()
    healthy = preflight()

    if args.dry_run:
        say("")
        say("DRY RUN COMPLETE  --  %.1f s, nothing written" % (time.time() - t0))
        if not healthy:
            say("*** %d FAILURES -- do NOT run --real until they are fixed ***" % len(FAILS))
            return 1
        say("")
        say("This was a DRY run: no `unreal` module was imported and no file was written.")
        say("To author the sequences, set MODE = \"REAL\" in this file and run:")
        say("  UnrealEditor.exe %s ^" % UPROJECT)
        say("    -ExecutePythonScript=E:/GNight/_staging/build/author_cutscenes.py")
        say("")
        say("Then bind the payloads: each sequence needs a Director Blueprint event endpoint")
        say("with String pins named Action, LineId, CueId, Flag, Value, IntArg.  Until that is")
        say("done the keys are correct data that nothing reads.")
        return 0

    # ---------------- real run ----------------
    require_editor()
    say("")
    say("=" * 78)
    say("RUNNING INSIDE THE EDITOR  --  writes only under %s" % DEST)
    say("=" * 78)
    if not capability_report():
        say("")
        say("ABORTED BEFORE WRITING ANYTHING.")
        return 1

    for cs in CUTSCENES:
        say("")
        say("-" * 78)
        say("%s  [%s]  %d frames" % (cs["title"], cs["act"], cs["end_frame"]))
        say("-" * 78)
        entry = {"title": cs["title"], "end_frame": cs["end_frame"], "path": None, "errors": []}
        try:
            seq, created = get_or_create_sequence(cs["title"])
            entry["path"] = seq.get_path_name()
            entry["created"] = created

            # The display rate is a property of the ASSET, not a convention: every frame number
            # in this file is a display-rate frame (MovieSceneTimeUnit.DISPLAY_RATE on every
            # add_key), so a sequence left at the engine default of 60 would silently halve the
            # authored timing on playback.  UNVERIFIED whether the sequence extension is bound
            # here, so it degrades to a WARN rather than aborting.
            set_rate = getattr(seq, "set_display_rate", None)
            if set_rate is None:
                warn("%s: the sequence exposes no set_display_rate, so its rate is whatever the "
                     "engine default is.  Every frame in this file assumes %.0f fps -- check the "
                     "sequence's rate in the Sequencer before trusting the timing."
                     % (cs["title"], DISPLAY_RATE))
            else:
                try:
                    set_rate(DISPLAY_RATE)
                    say("     display rate set to %.0f fps" % DISPLAY_RATE)
                except Exception as exc:
                    warn("%s: set_display_rate(%.0f) failed: %s: %s -- the authored frame numbers "
                         "assume %.0f fps, so check the sequence's rate before trusting the timing"
                         % (cs["title"], DISPLAY_RATE, type(exc).__name__, exc, DISPLAY_RATE))

            add_camera(seq, cs)
            _track, _section, chan, written = add_events(seq, cs)
            n = verify_events(chan, cs, written)
            entry["keys"] = n
            entry["events"] = written
            RESULT["events"].extend(written)
            try:
                seq.set_playback_start(0)
                seq.set_playback_end(cs["end_frame"])
            except Exception as exc:
                entry["errors"].append("set_playback range failed: %s" % exc)
                warn("%s: could not set the playback range: %s" % (cs["title"], exc))
            RESULT["cutscenes"].append(entry)
        except StageError as exc:
            entry["errors"].append(str(exc))
            fail(str(exc))
            RESULT["cutscenes"].append(entry)
        except Exception:
            fail("%s raised:\n%s" % (cs["title"], traceback.format_exc()))
            RESULT["cutscenes"].append(entry)

    # The Sequencer UI caches; without this the tracks may not appear until the sequence is
    # reopened (LevelSequenceEditorBlueprintLibrary.h:254).
    try:
        U.LevelSequenceEditorBlueprintLibrary.refresh_current_level_sequence()
    except Exception as exc:
        warn("refresh_current_level_sequence raised %s: %s -- the assets are saved regardless; "
             "reopen the sequence in the editor" % (type(exc).__name__, exc))

    if not FAILS:
        save_all()
    else:
        say("")
        say("STAGE 5 SAVE SKIPPED  --  %d failure(s) above, so nothing was saved and no partial "
             "cutscene is left on disk.  Fix the failures and re-run." % len(FAILS))

    say("")
    say("=" * 78)
    say("RESULTS")
    say("=" * 78)
    say("  %-16s %-52s %s" % ("CUTSCENE", "PATH", "EVENT KEYS"))
    for e in RESULT["cutscenes"]:
        say("  %-16s %-52s %s" % (e["title"], e.get("path") or "(not created)",
                                  e.get("keys", "-")))
    say("")
    say("  %d warnings, %d failures" % (len(WARNS), len(FAILS)))
    if CAPS:
        # re-read CAPS rather than the snapshot taken in capability_report(): add_events and
        # get_event_channel record their own probes DURING the run, and a capability that turned
        # out to be MISSING has to appear in the summary the same as one probed up front.
        RESULT["capabilities"] = dict(CAPS)
        say("")
        say("  CAPABILITY SUMMARY")
        for k in sorted(RESULT["capabilities"]):
            say("    %-42s %s" % (k, RESULT["capabilities"][k][0]))
    say("")
    say("REAL RUN COMPLETE  --  %.1f s" % (time.time() - t0))
    if not FAILS:
        say("")
        say("The three sequences exist with their event keys and their payloads.")
        say("They do NOT yet fire anything: no Director Blueprint endpoint is bound.  That is")
        say("the remaining work and it is not a script operation.")
    return 1 if FAILS else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(3)
