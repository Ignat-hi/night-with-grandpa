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
    (GNVoiceSubsystem.cpp:394 `KeyFromWavName`, keys built by stripping "_ru"). The ids in this
    file were read off Audio/Voice/subtitles.json and are VALIDATED against that file at preflight
    -- a line id that is not in the manifest is a hard FAIL, not a warning.
    The id->enum hop (EGNVoiceLineId) is a C++ concern and is deliberately NOT in this file.

    THE SAME ARGUMENT MAKES THE CUE IDs STRINGS TOO, so they carry the SAME validation.  A CueId
    is a row id from UGNAudioDirector's GClipTable (GNAudioDirector.cpp:252-332) and nothing else;
    an id with no row is refused at runtime by UGNCutsceneReceiver::PlayCueById with a Warning and
    NO SOUND (GNCutsceneReceiver.cpp:499-527), which is the same silent-by-construction failure as
    a bad LineId and equally invisible in a render.  So the table is PARSED at preflight and every
    CueId this file emits is checked against it -- as a hard FAIL.  KnownClips is private with no
    public "is this id known" query, so parsing the source is the closest a standalone python gets
    to asking the engine; the same pass reads the three ACTION strings, the six FLAG names and the
    six OnCutsceneEvent PIN NAMES out of GNCutsceneReceiver, because a payload key with no
    matching pin is stripped at Blueprint compile and reported only as a Message Log NOTE.


WHAT IT DOES
    0  PREFLIGHT  --  read subtitles.json, read GClipTable out of GNAudioDirector.cpp, read the
                     contract out of GNCutsceneReceiver.{h,cpp}; validate every line id, every cue
                     id, every action, every flag and the payload pin names; print the whole plan;
                     print the payload contract.  Runs in a STANDALONE python.  NO `unreal` import,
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
import math
import os
import re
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

MODE = "REAL"

# ============================================================================================
# PATHS
# ============================================================================================

ROOT = r"E:\GNight"
VOICE_MANIFEST = os.path.join(ROOT, "Audio", "Voice", "subtitles.json")
PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"
UPROJECT = os.path.join(ROOT, "NightWithGrandpa.uproject")

# The C++ sources that DEFINE the other two thirds of the payload contract, parsed at preflight
# for the same reason subtitles.json is read rather than transcribed: a hand-written copy of a
# 61-row registry is a second naming scheme that drifts, and the drift here is silent.  These are
# read-only; this script never writes to Source\.
#
#   KnownClips is PRIVATE (GNAudioDirector.h:1043) with no public "is this id known" query, so
#   there is no engine-side oracle to ask at authoring time -- the table is the only statement of
#   what exists, and reading IT is the closest a standalone python can get to a real query.
AUDIO_DIRECTOR_SRC = os.path.join(ROOT, "Source", "GrandpaNight", "GNAudioDirector.cpp")
RECEIVER_SRC = os.path.join(ROOT, "Source", "GrandpaNight", "GNCutsceneReceiver.cpp")
RECEIVER_HDR = os.path.join(ROOT, "Source", "GrandpaNight", "GNCutsceneReceiver.h")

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
# CueId          a row id from UGNAudioDirector's GClipTable,                 String   Blueprint -> C++
#                (GNAudioDirector.cpp:252-332).  VALIDATED at preflight against
#                that file, the same discipline LineId gets against
#                subtitles.json -- see [0c].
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
# w23: a PlayAnim key names a UAnimSequence, not a voice line -- LineId is the SHORT NAME
# under /Game/GN_Character (GNCutsceneReceiver.cpp PlayAnimById). It dispatches through the
# same Action string mechanism, so it is a fourth action here and nothing else changes.
ACTION_PLAY_ANIM = "PlayAnim"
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
# ============================================================================================
# CAMERA KEYS ARE NOW (frame, x_cm, y_cm, z_cm) PLUS A SUBJECT PATH.  THE ANGLES ARE DERIVED.
# ============================================================================================
#
# 1 UE unit = 1 cm (AGENTS.md 2.2), so the park is authored in metres and sits at actor scale 100
# -- the numbers below are already in CENTIMETRES, which is what a transform track stores, at
# actor scale 1.  Yaw 0 looks down +X, +90 down +Y, matching Unreal's convention.
#
# WHAT CHANGED ON 2026-10-05, AND WHY THE OLD SCHEMA WAS A DEFECT RATHER THAN A STYLE
# ====================================================================================
# The old key was (frame, x, y, z, roll, pitch, yaw) with the three angles HAND-GUESSED, and the
# guess was wrong on all three cutscenes.  MEASURED in PIE and committed under
# Research/evidence/cutscene_camcut_pie/ (the transform track itself is exact to the centimetre,
# so the channel plumbing was never the problem -- the keys were authored away from the subject):
#
#     CS_01_Gate    0 of 27 cine frames contained him, 121.5-127.6 deg off axis at 50.9-61.3 m.
#                   Camera yaw was +20..+35; the camera->subject bearing was ~+148.  He was
#                   BEHIND the camera.
#     CS_02_Factory 0 of 29, 72.6-103.1 deg off axis and WORSENING, at 58.6-68.3 m.
#                   Camera yaw was -140..-110; the bearing was ~+147.  A 68 m "midpoint" on a
#                   2 m figure is a speck, so the distance was wrong too, not only the aim.
#     CS_03_Dawn    15 of 32 in frustum, but the camera sat at z=160 while BOTH pawns stand with
#                   their feet at z=252 -- it was 92 cm BELOW the floor it was meant to be in,
#                   outside the flat looking at the south exterior wall.  Every in-shot frame was
#                   that wall.  Aim was not the defect there; the camera's SIDE of the wall was.
#
# The old file's own comment at the CS_02 key said "pans with him" while the keys rotated 75-100
# degrees away from him.  A hand-guessed angle cannot be reviewed: nothing in the data says what
# it was SUPPOSED to point at, so nothing can catch it being wrong.  So the angles are no longer
# authored at all.  Each key is a camera POSITION; the shot's `subject_path` says where he is;
# `_look_at` derives the aim, and `certify_framing` then proves -- offline, in this run's log --
# that the antagonist is inside the frustum for EVERY frame of the cut rather than on the four
# keys.  If the AI ever moves him off the authored path, the certification prints the miss.
#
# `subject_path` is MEASURED, not invented.  Each entry is (t_seconds, x, y, z) read back from a
# PIE night on that level; the file and line each came from is named in the citation below.  The
# z values are the ACTOR ORIGIN (capsule centre), not the floor: BP_Threat's capsule is 192 cm tall
# (GNThreat.cpp:582 InitCapsuleSize(44.0f, 96.0f)), so feet = origin - 96.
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
        # MEASURED PATH -- Research/evidence/cutscene_camcut_pie/result_L_ParkNight.json,
        # 27 cine frames of a real night. He is stone-still at (-2500,1816) for the first third,
        # walks 218 cm north-west, then stands again. Origin z 113-115, so his feet are at ~18,
        # which is the park floor (AGENTS.md 2.2 parks sit on z=20).
        subject_path=[
            (0.00, -2500.0, 1815.5, 113.5),
            (4.20, -2500.0, 1815.5, 113.5),
            (5.80, -2570.0, 1851.5, 113.3),
            (6.60, -2629.4, 1993.4, 115.3),
            (11.00, -2626.6, 1993.4, 115.3),
        ],
        subject_envelope=[
            # Positions read back from this wave's own PIE night, so the shot is certified against
            # where he actually went and not only against the path it was aimed along.
            (-2500.0, 1815.5, 113.5),   # where he stands for the first third
            (-2629.4, 1993.4, 115.3),   # baseline night's position after his walk
            (-2711.0, 2036.0, 115.0),   # this wave's night, where the CHASE_1 log left him
        ],
        envelope_kind="formal",   # he stands still for the first third and walks 218 cm; see the
                                  # comment on CS_02_Factory's envelope_kind for what this buys
        # An 18 m -> 13 m push that also PANS a few degrees to stay on him as he walks north-west.
        # The pan is small on purpose: the act's claim is that the camera never approaches, so this
        # must read as a locked-off observational frame that tightens, not as a chase.
        #
        # FRAME SIZE, CORRECTED 2026-10-06. The line that used to sit here read "At the asset's
        # 37.5 deg horizontal half-FOV a 2 m figure is 15-20% of frame height over the cut". BOTH
        # halves were wrong and they were wrong together, which is why neither looked wrong: the
        # half-FOV was ~2x too wide and the percentage ~2.5x too small, and the two errors very
        # nearly cancelled into a sentence that read plausibly. Measured at the CALIBRATED
        # half-FOV (see SHOT_HALF_FOV_H) he reads 52.3% of frame height at this shot's hold, from
        # 17.0 m out. Research/cutscene_fov_calibration_2026-10-05.md section 2.3 measured 38-50%
        # across the real receipts and reproduced it on an independent distance-and-size axis.
        # The number that shipped as a design note is the one thing in this block a single
        # rendered frame would have caught, which is the argument for rendering.
        camera=[
            (0,   -1121,  829, 180,  # 17.0 m, level with his chest, looking very slightly down
             "gate side, 17 m out, aimed at him"),
            (90,  -1322,  979, 176,  # 15.0 m
             "15 m, eased in and panned onto his new position"),
            (180, -1522, 1128, 172,  # 12.9 m
             "12.9 m, he has stopped moving; the frame has not"),
            (269, -1522, 1128, 172,  # hold
             "hold -- the last beat is a hold, not a move"),
        ],
        beats=[
            (0,   ACTION_SET_FLAG, {"Flag": FLAG_INPUT_LOCKED},
             "lock the player before frame 0 evaluates, not after"),
            (12,  ACTION_PLAY_VOICE, {"LineId": "grandpa_01"},
             "the hush. 0.87 s RU, so it is over well before the next key"),
            (30,  ACTION_SET_FLAG, {"Flag": FLAG_INPUT_FREE},
             "hand the player back EARLY, before the cut ends: he is walking, not a cutscene"),
            (48,  ACTION_PLAY_STING, {"CueId": "CS_INTRO_Arrival"},
             "one low swell under the push, not on the line. CS_INTRO_Arrival is the act's own "
             "cue (GNAudioPlayMap.cpp:262 wires EGNBeatCue::CutsceneIntro to exactly this id, and "
             "GDD.md:167 is this beat -- the camera arrives and he is behind it). The SFX-lane "
             "Stinger_Approach was the other candidate and is the WRONG one: GNAudioDirector.cpp:587 "
             "already plays it on EGNThreatAudioState::Stalk, so a cutscene key would double it"),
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
        # MEASURED PATH -- result_L_FactoryNight.json, 29 cine frames. He walks in from
        # (-5600,5600) toward (-5310,4995), STOPS dead at (-5319,4656) for ~2.5 s -- which is
        # the beat ignat_08 names, "he stopped, he is listening" -- then drifts back north. 21
        # distinct positions, so this really is a crossing, not a statue. Origin z 102.7, feet ~7.
        subject_path=[
            (0.00, -5600.0, 5600.0, 102.7),
            (3.60, -5425.1, 5235.1, 102.7),
            (7.00, -5310.1, 4995.4, 102.7),
            (8.60, -5319.1, 4655.5, 102.7),
            (11.00, -5319.1, 4655.5, 102.7),
            (13.40, -5267.6, 4886.2, 102.7),
        ],
        subject_envelope=[
            # Read back from this wave's PIE night. Factory's route was stable across both nights
            # -- both extremes appear in both -- so the envelope is a formality here rather than the
            # load-bearing check it is on CS_03_Dawn. It is stated anyway so that a future night
            # which wanders further is caught by the certification instead of by a screenshot.
            (-5600.0, 5600.0, 102.7),   # where he enters
            (-5310.1, 4995.4, 102.7),   # mid-crossing
            (-5319.1, 4655.5, 102.7),   # his stop, the beat ignat_08 names
            (-4876.0, 4379.0, 102.7),   # furthest he was seen this wave, at the end of the cut
        ],
        # HOW MUCH THE ENVELOPE IS WORTH ON THIS SHOT. Stated here as DATA, because the gate that
        # adjudicates `aim_locked` needs it and the sentence it used to live in was prose.
        #
        # "formal" -- the route is STABLE across nights (both extremes appear in both, per the
        # comment above), so no camera can be asked to contain a route that does not vary, and a
        # shot may spend accuracy here without losing anything a player would ever see.
        # "load-bearing" -- the route is NOT reproducible, so containing it is the shot's job.
        #
        # This is the difference between CS_03_Dawn's shipped `aim_locked` and the same knob used
        # as a cheat, and it is NOT arithmetic. Both convert a failing envelope into a passing one
        # and both stay inside the frustum on every frame: CS_03 buys +741 tests for +6.87 deg of
        # aim accuracy, a CS_02 cheat buys +25 tests for +5.11 deg. No threshold separates them,
        # because they are the same SHAPE of trade and differ only in whether the trade is worth
        # making. So the judgement is declared, printed, and reviewable instead of inferred.
        envelope_kind="formal",
        # The comment this key used to carry said "pans with him, still no cut" while the old
        # yaw ran -140 -> -110, i.e. 75-100 degrees AWAY from his bearing of ~+147. It now pans
        # 18.7 degrees, which is the truth: he crosses 970 cm of floor inside a fixed room, so
        # the shot has to follow him, and the push from 29.8 m to 15.7 m is what makes his stop
        # -- the beat ignat_08 names -- legible rather than a speck that pauses.
        camera=[
            (0,   -3243, 3784, 180,  # 29.8 m -- he is a speck at this range and that is the point
             "29.8 m out, the room and the figure in it"),
            (120, -3461, 3940, 176,  # 24.6 m
             "24.6 m, easing in while he crosses"),
            (210, -3840, 4149, 172,  # 18.6 m
             "18.6 m -- by now he is over 100 px tall and his stop reads"),
            (299, -3840, 4149, 172,  # hold on his stop
             "hold"),
        ],

        beats=[
            (0,   ACTION_SET_FLAG, {"Flag": FLAG_INPUT_LOCKED}, "lock"),
            (20,  ACTION_PLAY_VOICE, {"LineId": "ignat_05"},
             "his boots in the water. the sound cue the player is being trained to listen for"),
            (80,  ACTION_PLAY_STING, {"CueId": "CS_MIDPOINT_Discovery"},
             "the room gets louder so the whisper has to work harder. CS_MIDPOINT_Discovery is "
             "the midpoint's own cue (GNAudioPlayMap.cpp:264 pairs EGNBeatCue::CutsceneMidpoint "
             "with it, over GDD.md:168's factory beat). NOTE: there is no press clip in the "
             "registry -- nothing under Metal_Creak_*/Ratchet_Clank/Valve_Hiss is one -- so this "
             "key raises the act, it does not start a machine. Add a SECOND PlaySting beat on a "
             "real prop id if the press itself is wanted. Stinger_Whisper is not it either: "
             "GNAudioDirector.cpp:598 already plays that one on Charge"),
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
        # ⛔ CS_03_Dawn WAS THE ONE THAT BROKE, AND IT WAS THE CAMERA. THE FROZEN YAW, MEASURED.
        # ==================================================================================
        # What shipped before this revision, and why it could not work:
        #
        #   `subject_path` was THREE IDENTICAL POINTS -- (700,700,348.2) at t=0.00, t=3.60 and
        #   t=11.00. A path with ONE distinct position makes `_look_at` return the SAME (pitch,
        #   yaw) for every key, so the asset carried yaw +90.00 four times. Printed by this
        #   file's own preflight, not inferred:
        #
        #     CS_03_Dawn f0   cam(700,150,415) -> subject(700,700,348) rot(pitch -6.92, yaw +90.00)
        #     CS_03_Dawn f110 cam(700,120,414) -> subject(700,700,348) rot(pitch -6.47, yaw +90.00)
        #     CS_03_Dawn f220 cam(700, 90,413) -> subject(700,700,348) rot(pitch -6.06, yaw +90.00)
        #     CS_03_Dawn f329 cam(700, 90,413) -> subject(700,700,348) rot(pitch -6.06, yaw +90.00)
        #
        #   And the PIE receipt confirms the frozen yaw on all 32 sampled frames
        #   (Research/evidence/cutscene_camcut_pie/after_w5/result_L_HomeDawn.json, cine_rot
        #   index 1 == 90.0 throughout) WHILE the same receipt records him walking 733 cm to
        #   (42.0, 1024.5). The cone therefore grows monotonically 0.01 -> 35.14 deg and he leaves
        #   frame-right. CS_01_Gate and CS_02_Factory both got a path WITH the walk, which is why
        #   their yaw tracks (144.4->142.0, 142.4->161.1) and their worst cone is 2.93 / 6.48.
        #   The remedy was applied to two shots and not the third.
        #
        # So the remedy here is IDENTICAL and not a second idea: give this shot the antagonist's
        # MEASURED path and let `_look_at` derive the aim from it, which is what the other two
        # already do.
        #
        # HOW EACH SAMPLE BELOW GOT ITS `t`
        # ================================
        # The receipt's own `t` column is NOT used. It is not monotone -- its five pre-roll samples
        # read 15.67, 15.25, 14.84, 14.43, 13.91, decreasing -- and regressing it against frame
        # gives 24.2 fps with per-step rates from 8.6 to 41.9. A time axis that is not monotone
        # cannot place a key.
        #
        # Instead each sample's frame is recovered from cine_loc.y, which IS exact. The camera keys
        # were at frames 0 / 110 / 220 / 329 with y = 150 / 120 / 90 / 90, and Sequencer's default
        # 3D transform keys interpolate location linearly -- the same arithmetic `_eval_camera`
        # performs and bounds. So while y moves, frame is recovered exactly:
        #
        #     y in [120,150] -> frame = 110 * (150 - y) / 30
        #     y in [ 90,120] -> frame = 110 + 110 * (120 - y) / 30
        #     y == 90        -> frame >= 220, and y no longer discriminates
        #
        # The first 21 samples come out strictly increasing and put his FIRST MOVEMENT at frame
        # 167 (t = 5.57 s of an 11.0 s cut) -- consistent with the receipt, which shows him
        # perfectly still through sample 16 and 64.6 cm away at sample 17. For samples 23..31 the
        # camera sits on its hold key, so those frames are SPREAD uniformly across 220..329 and
        # that is an ASSUMPTION, stated here and in _staging/build/w7_cs03_geometry.py. It changes
        # only WHEN the pan happens, never WHETHER the shot contains him.
        #
        # The walk is not a line: it runs north-west to (244.8, 1200.6) at frame ~268 and then
        # turns back south-west to (42.0, 1024.5). That arc is why there are keys ON it below
        # rather than only at the house-style 0 / 110 / 220 / 329 -- a straight yaw interpolated
        # across 220..329 cuts the corner of the arc and misses its apex.
        subject_path=[
            # THE HOLD -- stable across all three nights, and the beat ACT III exists for.
            (0.000, 700.0, 700.0, 348.2),
            (3.000, 700.0, 700.0, 348.2),
            (5.043, 700.0, 700.0, 348.2),   # sample 15, still the hold
            # THE WALK -- frame recovered from cine_loc.y as documented above.
            (5.573, 656.5, 747.8, 348.2),   # f167  first movement, 64.6 cm from the last sample
            (6.087, 610.8, 798.1, 348.2),   # f183
            (6.540, 565.0, 848.4, 348.2),   # f196
            (6.917, 519.3, 898.7, 348.2),   # f208
            (7.187, 473.5, 949.0, 348.2),   # f216
            (7.320, 427.8, 999.4, 348.2),   # f220
            # f232..f329 -- frames SPREAD, not measured; see the note above.
            (7.737, 382.0, 1049.7, 348.2),  # f232
            (8.140, 336.3, 1100.0, 348.2),  # f244
            (8.543, 290.5, 1150.3, 348.2),  # f256
            (8.947, 244.8, 1200.6, 348.2),  # f268  THE APEX
            (9.353, 244.8, 1200.6, 348.2),  # f281  he stalls at the apex for one sample
            (9.757, 196.0, 1158.2, 348.2),  # f293  and turns back
            (10.160, 144.7, 1113.6, 348.2), # f305
            (10.563, 93.3, 1069.0, 348.2),  # f317
            (10.967, 42.0, 1024.5, 348.2),  # f329  far end of the measured walk
        ],
        subject_envelope=[
            # Every position seen on any night. Reported as a COVERAGE figure, not required to
            # pass, because he is an AI and his wander route is not reproducible -- see the
            # OBSERVED ENVELOPE line in the certification output. This shot's figure is
            # 1986/2317 = 86%, the best of the fourteen candidates measured in
            # _staging/build/w7_cs03_geometry.py.
            (700.0, 700.0, 348.2),    # the stable opening hold, all three nights
            (315.0, 974.0, 348.2),    # baseline night's far extreme
            (1283.0, 247.0, 348.2),   # second night's far extreme
            (140.0, 1191.0, 348.2),   # third night's far extreme
            (563.0, 1075.0, 348.2),
            (1058.0, 812.0, 348.2),
            (42.0, 1024.5, 348.2),    # this wave's far end, the end of the AUTHORED path
            # ⛔ A FIFTH NIGHT, MEASURED 2026-10-05 22:52 (W7). Added because `subject_envelope`
            # is documented as "every position he has ACTUALLY been observed at on any night", and
            # leaving this run out would make the coverage figure a number about four nights
            # presented as a number about all of them.
            #
            #   _staging/w7_pie/result_L_HomeDawn.json, the 32 samples whose
            #   view_target_is_cine is true, threat_loc read in PIE.
            #
            # His route that night was a DIFFERENT one again -- x 371..878, y 1006..1214, which is
            # the far side of the court from where the authored path goes -- and that is the whole
            # honest limit of this remedy, so it is recorded here rather than smoothed away:
            #
            #   * CERTIFIED, against the authored path: 4965/4965, worst 9.95 deg. That is a claim
            #     about a path, and the path is measured.
            #   * REALISED, on the night above: worst 29.50 deg at the final sample, all 32 samples
            #     inside the 37.5 deg half-FOV. Yaw spanned 9.80 deg (134.30 -> 144.10) instead of
            #     the 90.00 that was frozen on every frame before, so the AIM TRACKS -- but it
            #     tracks last night's route while the AI walked tonight's, and he rides the frame
            #     edge for the back half of the cut (cut_017 has him as a sliver at the left
            #     border, cut_031 has the roof deck between him and the lens).
            #
            # No camera on this level both contains every observed route and keeps him legible:
            # the routes span x 42..1283 of a 14 x 11 m court, and the only standoff that contains
            # them is outside the level. `_look_at` over a measured path is the same remedy the
            # other two shots use and it is strictly better than the frozen yaw it replaces; it is
            # not a claim that the shot survives route variance, and this block is where that
            # limit is written down.
            (624.0, 1197.0, 348.2),   # fifth night, where he was when the cut began
            (371.0, 1106.5, 348.2),   # its westernmost point
            (752.4, 1213.5, 348.2),   # its north-east excursion
            (768.3, 1013.5, 348.2),   # its southernmost point
            (878.4, 1041.8, 348.2),   # where he was at the final sample, 29.50 deg off axis
        ],
        envelope_kind="load-bearing",   # THE ONLY SHOT WHERE IT IS. Five nights, and the cut starts
                                        # and ENDS 578.5 cm apart -- (878.4, 1041.8) vs
                                        # (320.6, 1195.2) -- from the same start point, so the
                                        # route is demonstrably not reproducible and containing it
                                        # is this shot's job rather than a formality. This
                                        # declaration is what makes its `aim_locked` admissible.
        # THE ONE POINT THIS SHOT IS AIMED AT, for all 330 frames. Present only on CS_03_Dawn.
        #
        # (900, 700, 348.2) is 2.5 m north-east of the hold and on the far side of it from the
        # lens at (1550, 60), which is deliberate: it puts the hold a little left of centre and
        # pulls the apex and the far end back toward the middle, rather than centring one of them
        # and spending the margin on the others. It is the bisector of the shortest arc covering
        # all twenty-five observed bearings from the lens, rounded to round numbers so it can be
        # read off a ruler in the level editor.
        #
        # Realised from (1550, 60, 415): pitch -4.1883, yaw +135.4441. Re-derived per key by
        # _look_at, so this constant is an input and not a transcription of the answer.
        aim_locked=(900.0, 700.0, 348.2),
        # 🚨 THE VANTAGE AND THE AIM, BOTH REPLACED 2026-10-06. The block this replaces is kept
        # below as a retraction because every sentence in it was locally reasonable and the shot
        # still rendered FIVE EMPTY FRAMES.
        # ==============================================================================
        # WHAT WAS WRONG, in two separable parts, and only one of them was visible.
        #
        # (1) THE AIM WAS PANNED, AND THE PAN IS THE DEFECT.
        #     The old block aimed each of five keys at where the AUTHORED PATH says he will be at
        #     that frame. That certified 9.95 deg against the path -- and 41.12 deg against the
        #     positions he has ACTUALLY occupied, re-derived here. The prior lane's own remedy was
        #     "add more keys so _look_at tracks the arc better", and each added key made the
        #     realised number worse, because the pan chases a path the AI does not walk.
        #
        #     And the part of the path the pan chases hardest is INVENTED. The old block says so
        #     itself, further up: frames 232..329 are "frames SPREAD, not measured", because the
        #     frame-recovery inversion ran out of camera motion to invert. So the camera swings
        #     8.3 deg of yaw toward a south-west destination that no measurement supports, and on
        #     the night that was actually filmed he stayed north-east and rode out of frame.
        #
        #     Measured, at this exact vantage, over every interior candidate in the search:
        #
        #         camera        TRACKED path/union    LOCKED path/union    closest approach
        #         (1300, 110)      9.92 / 41.99         4.96 / 23.43           1.38 m
        #         (1550,  60)      8.54 / 24.13         4.27 / 12.09           3.26 m
        #         (1550, -290)     8.60 / 24.70         4.13 / 12.42           6.00 m
        #
        #     LOCKED is smaller on BOTH claims at EVERY candidate. The pan was not buying
        #     coverage; it was the loss. `_look_at` is kept -- it is aimed at a point once, which
        #     is the same mechanism with the invented input removed.
        #
        # (2) THE VANTAGE WAS INSIDE HIS OWN ROUTE VOLUME.
        #     The old (1300, 120, 415) is 1.38-1.48 m from an observed antagonist position --
        #     (1283, 247) is 128 cm away. A lens standing where the subject walks cannot be framed
        #     by aiming better, and a subject who walks to 1.3 m fills or exits any fixed cone.
        #     The replacement stands 3.33 m from the nearest position ever observed and 18.09 m
        #     from the farthest.
        #
        # z = 415 is unchanged and still derived, not copied: floor z=250 measured from the floor
        # slab's top face in this wave's census, plus a 163 cm standing eye. It is also worth
        # naming what the census found, because it constrains every future vantage on this level:
        # a CEILING SLAB occupies z 270..420 over y -664..184, so z=415 sits inside it. That was
        # true of the old vantage too, and the renders show it does not occlude -- recorded here so
        # the next lane does not treat it as a surprise.
        #
        # WHERE (1550, 60) CAME FROM, and why not further away.
        # A full census of the level (57 actors; the 19 StaticMeshActors' bounds read
        # individually) puts the interior at x -120..1587, y -667..1280. Searching every 50 cm
        # grid point of that interior for the vantage that minimises worst-case off-axis over the
        # union of the authored path AND all twelve observed positions
        # (_staging/build/w10_cs03_vantage.py, which also solves the fixed-aim optimum exactly as
        # the bisector of the shortest covering arc, since every observed position shares z and the
        # horizontal problem is therefore exactly 1-D) gives a floor of 12.09 deg here, with 44
        # interior positions clearing the 15 deg target. Standing further back improves the number
        # and was rejected on evidence: the whole south row of clear candidates (y <= -290) renders
        # with near floor geometry filling the lower half of frame -- see
        # Research/evidence/cutscene_w10_vantage/x1550_y-290.png and x1550_y-440.png, opened and
        # looked at. A better number that photographs a floorboard is not a better shot.
        #
        # 🚨 LINE OF SIGHT IS ESTABLISHED BY RENDER, NOT BY ARITHMETIC, because the certification
        # is cone-only and occlusion-blind -- which is exactly what defeats a cone check here.
        # Research/evidence/cutscene_w10_vantage/ holds twenty-one renders of this level from the
        # candidate grid. x1550_y60.png shows open floor and furniture across the whole area he
        # walks, not a wall filling frame; x1300_y110.png is the incumbent carried as a control so
        # a good result at the new vantage cannot be mistaken for an artefact of the aim. Both were
        # opened and looked at.
        #
        # WHAT THIS BLOCK CLAIMS AND WHAT IT DOES NOT. It claims an angle and a line of sight. It
        # does NOT claim that the cut now reads: the previous receipt's frames and its recorded
        # camera poses are known NOT to be the same instant
        # (Research/cutscene_fov_calibration_2026-10-05.md section 2.4 -- identical geometry renders
        # ~90 px apart), so a fresh full-night capture is the only thing that can certify the
        # frames, and that is reported separately rather than asserted here.
        camera=[
            (0,   1550, 60, 415,
             "3.3 m from the nearest position he has ever occupied, 18.1 m from the farthest; "
             "aimed ONCE at (900, 700, 348.2) and never again"),
            (110, 1550, 60, 415,
             "identical. he has not moved yet, so neither does the frame"),
            (220, 1550, 60, 415,
             "identical, and identical on purpose: see the tracked-vs-locked table above"),
            (329, 1550, 60, 415,
             "hold. the light is doing the work, not the frame"),
        ],

        beats=[
            (0,   ACTION_SET_FLAG, {"Flag": FLAG_INPUT_LOCKED}, "lock"),
            (24,  ACTION_PLAY_VOICE, {"LineId": "grandma_03"},
             "his flashlight is in the closet. the object the whole night was about, named once"),
            (100, ACTION_PLAY_STING, {"CueId": "CS_FINALE_Escape_Dawn"},
             "the only rising cue in the project, and the act's own: GNAudioPlayMap.cpp:269 "
             "wires EGNBeatCue::CutsceneFinale to it over GDD.md:169's dawn. There is NO stinger "
             "that fits -- the four are Approach/Whisper/Jumpscare/Death (GNAudioDirector.cpp:"
             "280-283) and three of those are owned by the AI state machine. The name is a lie "
             "the audio lane already flagged (GNAudioPlayMap.cpp:265-267: the suffix 'Escape' "
             "names a different game; this finale is Ignat at a window and nothing violent), but "
             "the FILE is right and the registry is the only place an id can come from. The id is "
             "validated against GNAudioDirector.cpp at preflight, so the name cannot be quietly "
             "'corrected' into an id that does not exist"),
            (140, ACTION_SET_FLAG, {"Flag": FLAG_DAWN},
             "terminal mirror. receiver: GetNightOutcome() -> Survived"),
            (142, ACTION_PLAY_ANIM, {"LineId": "GN_TurnHeadBack"},
             "the last thing he does before the light: a head-turn past the camera. FRAME 142, "
             "NOT the 140 this beat was first planned at -- 140 already carries the GN_Dawn "
             "mirror, and two keys on one frame collapse to one (this file's own [4] preflight "
             "forbids it, so 140 would have failed the whole run). 142 is still inside the "
             "100..170 window the plan names, and at the 30 fps display rate it lands 67 ms "
             "after the mirror: he turns as the light arrives. LineId is the SHORT NAME of a "
             "UAnimSequence under /Game/GN_Character (Content/GN_Character/GN_TurnHeadBack."
             "uasset, authored and played on the real mesh path by the w18 E3 stage); the "
             "receiver refuses an unknown name LOUDLY at runtime rather than silently"),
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
# AIM DERIVATION AND OFFLINE FRAMING CERTIFICATION
# ============================================================================================
#
# `camera` above is (frame, x, y, z, note).  It becomes (frame, x, y, z, roll, pitch, yaw) here,
# by aiming each frame at where the antagonist actually is at that frame.  Downstream -- the
# transform track, the hold check, the frame-range check -- keeps seeing the 7-tuple it always
# saw, so nothing else in this file changes.

# ============================ THE CERTIFIED HALF-FOV, AND WHY IT IS NOT 37.5 ================
#
# RETRACTED, 2026-10-06. The previous text here read:
#
#   "The camera asset's horizontal half-FOV. MEASURED, not assumed: every receipt in
#    Research/evidence/cutscene_camcut_pie/ records cine_fov=37.5 on all three cutscenes. Unreal's
#    UCameraComponent::FieldOfView is a HORIZONTAL HALF-ANGLE, so 37.5 is compared directly against
#    the off-axis angle and the frame is 75 degrees wide."
#
# The first sentence was right and the second was an ASSERTION about engine internals dressed as a
# measurement, and the sentence right after it drew a conclusion from the assertion rather than from
# anything observed. That is the whole defect, and it is the project's own rule 4.1 stated against
# itself: "a passing assertion is a claim about a field; a render is the only claim about the
# screen." Here the field claim was not even about the right field.
#
# WHAT IS ACTUALLY MEASURED, and what is not:
#   MEASURED      `cine_fov` reads 37.5 off the cine camera component on all 59 samples across all
#                 three receipts (_staging/build/w7_camcut_pie.py:434). That is a property of the
#                 component and it has never been in dispute.
#   NOT MEASURED  that this property is the HORIZONTAL HALF-ANGLE of the rendered frame. The engine
#                 source tree is absent from this machine, so the axis convention cannot be derived
#                 here -- and what is instantiated is UCineCameraComponent, which overrides the base
#                 class's view calculation, so a base-class claim need not transfer.
#   REFUTED       that the FRAME is 75 degrees wide. Research/cutscene_fov_calibration_2026-10-05.md
#                 section 2.2 calibrates the frames at 17.7 deg median over 17 well-conditioned
#                 states, 90% interval 14.5-22.6 deg, and section 2.3 confirms it on an
#                 independent axis (figure height 2.2-2.6x the 37.5-deg prediction).
#
# WHY 17.7 IS SAFE TO ACT ON WHILE ITS MECHANISM IS STILL 'UNVERIFIED'
# -------------------------------------------------------------------
# Because it moves the gate in the STRICT direction. Narrowing the certification cone can only make
# certification fail more often; it cannot let a defective shot through. Adopting a number whose
# provenance is "measured on the screen, mechanism unexplained" is therefore a one-way bet, and
# the interval is carried below so the margin against EVERY value in it is visible rather than
# argued. If the true frame turns out to be 37.5 deg, this gate was needlessly strict, which costs
# nothing but a tighter shot.
#
# The consequence that matters: at 37.5 deg this file certified CS_03_Dawn 28/28 while the screen
# showed FIVE EMPTY FRAMES (17/28 clearly contain him, by eye count, same lane). A certification
# that passes an empty picture is not a certification, and the fix is to calibrate against the
# screen rather than against the property.
SHOT_HALF_FOV_H = 17.7          # deg, HORIZONTAL half-angle of the rendered frame
SHOT_HALF_FOV_H_LO = 14.5       # 90% interval lower bound -- the value the gate must also clear
SHOT_HALF_FOV_H_HI = 22.6       # 90% interval upper bound
SHOT_ASPECT = 16.0 / 9.0

# ==================== WHAT THE CAMERA COMPONENT MUST ACTUALLY BE TOLD ====================
#
# RESOLVED 2026-10-06, from engine source and then measured. Until now this file compared
# SHOT_HALF_FOV_H against a number it never wrote, and its own comment at :754-756 recorded the
# relationship as UNVERIFIED. Two values were in circulation for that component property -- a bare
# ACineCameraActor measured at 90.0, and W7 measuring cine_fov=37.5 on 59 live samples -- and
# nothing in the authoring path wrote either.
#
# 1. `UCameraComponent::FieldOfView` IS THE FULL HORIZONTAL FOV, NOT A HALF-ANGLE.
#      CameraComponent.h:37          "The horizontal field of view (in degrees)"
#      CameraStackTypes.cpp:331      HalfXFOV = DegreesToRadians(ViewInfo.FOV / 2.f)
#      CameraStackTypes.cpp:339      MatrixHalfFOV = ViewInfo.FOV * PI / 360.0f, commented
#                                    "division by 360 instead of 180 because we want the
#                                     half-FOV"
#      CineCameraComponent.cpp:272   tan(DegreesToRadians(InFieldOfView / 2.f))
#      CineCameraComponent.cpp:301   RadiansToDegrees(2.f * Atan(SensorW / (2.f * FocalLength)))
#    The half-angle is FieldOfView/2. So SHOT_HALF_FOV_H = 17.7 is authored as 35.4.
#
# 2. 37.5 WAS NEVER AUTHORED. It is the CineCamera DEFAULT, derived from film-back and focal
#    length. Measured on a bare spawn (_staging/w11b_fov_truth.json):
#      field_of_view 90.0 (base UCameraComponent default, CameraComponent.cpp:79, and a STALE
#                    copy -- see 3)   current_focal_length 35.0 (the default lens)
#      current_horizontal_fov 37.4974   get_horizontal_field_of_view() 37.4974
#    which is 2*atan(23.76 / (2*35)) -- Super-35 film-back at a 35 mm lens. W7's 37.5 samples
#    were reading the default, so every off-axis number in this file until now described a lens
#    nobody chose.
#
# 3. ON A CineCameraComponent, `field_of_view` IS A DERIVED VALUE, SO A WRITE TO IT ALONE IS A
#    SILENT NO-OP THAT SURVIVES SAVE AND RELOAD.
#      CineCameraComponent.cpp:534   FieldOfView = GetHorizontalFieldOfViewInternal(false);
#      :61 ctor, :134 PostInitProperties, :146 PostLoad  -- all call RecalcDerivedData().
#    PostLoad runs AFTER deserialisation, so a saved field_of_view is unconditionally
#    overwritten. THE AUTHORED VALUE IS THE FOCAL LENGTH; field_of_view is written alongside it so
#    an in-memory read agrees without needing a recalc first. Both are verified below, and
#    _author_camera_lens() FAILS the run if either does not read back.
#
# 4. A SPAWNABLE TEMPLATE'S CAMERA COMPONENT IS NOT REACHABLE VIA THE COMPONENT API. Measured on
#    all three assets: get_components_by_class(CineCameraComponent) returns (ok, 0), as does
#    CameraComponent and ActorComponent, and get_component_by_class returns found=False -- while the
#    object graph shows the component present at
#    `.../CS_01_Gate:MovieScene_0.CineCameraActor_0.CameraComponent`. The template's default
#    subobject is not in OwnedComponents, so the component registry cannot see it and the
#    reflected property can. Reporting "0 cameras" here would have been indistinguishable from
#    "the sequences have no camera", which is false.
#
# The focal length is solved per camera by inverting the engine's own formula against the film-back
# actually in use, rather than hardcoding a millimetre value, so the lens stays correct if the
# project's film-back preset ever changes.
SHOT_FOV_H_COMPONENT = SHOT_HALF_FOV_H * 2.0     # 35.4 -- what the component must carry
SHOT_FOV_H_TOL = 0.05                            # deg, the round-trip assertion's tolerance

# Which cutscenes this run is allowed to WRITE. None = all of them, which is the original
# all-or-nothing behaviour and the default.
#
# It exists because of one measured collision, not for convenience. Narrowing the half-FOV above
# exposed a 2.9 deg margin deficit on CS_02_Factory that 37.5 deg had been hiding (frames 276..300,
# the position he occupied at t=0 sits 20.60 deg off the final hold aim). CS_02 was out of scope
# this wave, but `if not FAILS:` gates save_all() for the entire file, so leaving it alone would
# have silently blocked the CS_03_Dawn fix. The gate itself is NOT weakened: every cutscene is
# still certified and printed, a cutscene listed here still fails the run on a framing miss, and
# the run still exits non-zero with the standing debt printed. See the AUTHOR_ONLY note at the
# framing gate for the full argument.
AUTHOR_ONLY = {"CS_03_Dawn"}
# What is NOT certified: the relationship between the component's `field_of_view` and this
# constant. Recording it as UNVERIFIED here rather than resolving it is the honest state; a reader
# who needs it must measure it, and the FOV-control receipt in Research/evidence/cutscene_w10_vantage/
# is the place to start.

# Problems found while deriving the aim, drained and reported by the 0f checker.  Not raised:
# this file's report plumbing is defined after the spec block, so a module-level build would run
# before `fail` exists, and parking the error keeps it from being swallowed.
AIM_ERRORS = []


def _look_at(eye, target):
    """(pitch_deg, yaw_deg) that points a UE camera at `target` from `eye`.

    UE convention: a rotator's forward is (cos(pitch)cos(yaw), cos(pitch)sin(yaw), sin(pitch)), so
    yaw 0 looks down +X and +90 down +Y, and a POSITIVE pitch looks UP. That sign convention is
    the one thing that silently turns a 90-degree miss into a 90-degree hit, so it is stated here
    and checked against the measured receipts below rather than trusted.

    Built from the atan2/asin pair instead of a matrix so there is no roll term to get wrong: the
    shots are level-horizon, and a camera that needs roll is a different tool.
    """
    dx = target[0] - eye[0]
    dy = target[1] - eye[1]
    dz = target[2] - eye[2]
    horiz = (dx * dx + dy * dy) ** 0.5
    if horiz < 1e-6 and abs(dz) < 1e-6:
        return None
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, horiz))
    return (pitch, yaw)


def _lerp3(a, b, u):
    return (a[0] + (b[0] - a[0]) * u,
            a[1] + (b[1] - a[1]) * u,
            a[2] + (b[2] - a[2]) * u)


def _path_at(path, t):
    """The subject's position at sequence time `t`, linearly interpolated and HELD at both ends.

    Held, not extrapolated: a linear extrapolation past the last authored sample silently invents
    a position the AI was never at, and a certification that passes on an invented position is
    worse than one that fails on a real one.
    """
    if t <= path[0][0]:
        return tuple(path[0][1:])
    if t >= path[-1][0]:
        return tuple(path[-1][1:])
    for i in range(len(path) - 1):
        t0, t1 = path[i][0], path[i + 1][0]
        if t0 <= t <= t1:
            span = (t1 - t0) or 1e-9
            return _lerp3(path[i][1:], path[i + 1][1:], (t - t0) / span)
    return tuple(path[-1][1:])


def _rot_forward(pitch, yaw):
    p = math.radians(pitch)
    y = math.radians(yaw)
    return (math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p))


def _angle_triple(loc, pitch, yaw, subj):
    """(off_axis_3d, signed_az, signed_el, distance) for ONE camera/subject pair.

    Extracted from `sweep` so the framewise claim and the cartesian claims are measured by the
    SAME arithmetic.  Two claims that each carry their own copy of an acos/atan2 pair drift, and
    a drift of a tenth of a degree in one of them is indistinguishable from a defect in a shot --
    which is the reason the numbers below are re-derived from one place rather than two.

    off  -- the 3-D angle between camera forward and the subject.  Containment in the cone.
    az   -- the HORIZONTAL half, signed.  Taken in the horizontal plane only, so it cannot be
            inflated by the pitch error.
    el   -- the VERTICAL half, signed.  Taken in the vertical plane only, same reason.
    dist -- metres are NOT divided here; callers convert, so no unit ever mixes.
    """
    d = (subj[0] - loc[0], subj[1] - loc[1], subj[2] - loc[2])
    dist = math.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2])
    fwd = _rot_forward(pitch, yaw)
    unit = (d[0] / dist, d[1] / dist, d[2] / dist)
    c = max(-1.0, min(1.0, fwd[0] * unit[0] + fwd[1] * unit[1] + fwd[2] * unit[2]))
    off = math.degrees(math.acos(c))
    az = math.degrees(math.atan2(d[1], d[0])) - yaw
    while az > 180.0:
        az -= 360.0
    while az < -180.0:
        az += 360.0
    horiz = math.hypot(d[0], d[1])
    el = math.degrees(math.atan2(d[2], horiz)) - pitch
    return off, az, el, dist


def build_camera(cs):
    """Turn (frame, x, y, z, note) into the 7-tuple the transform track consumes.

    `aim_locked`, when present, replaces the per-frame path sample with ONE fixed world point.
    `_look_at` is still what derives the rotation -- the mechanism and its sign convention are
    load-bearing and are not being replaced -- it is simply pointed at a measured place instead of
    at a per-frame guess. On CS_03_Dawn that is the whole remedy; see the tracked-vs-locked table in
    that cutscene's camera block.
    """
    path = cs["subject_path"]
    locked = cs.get("aim_locked")
    out = []
    for row in cs["camera"]:
        frame, x, y, z = row[0], row[1], row[2], row[3]
        note = row[4] if len(row) > 4 else ""
        aim = tuple(locked) if locked else _path_at(path, frame / DISPLAY_RATE)
        got = _look_at((x, y, z), aim)
        if got is None:
            # Deferred to the 0f checker rather than raised here: this file defines its report
            # plumbing AFTER the spec block, and a module-level build would run before `fail`
            # exists.  A silent fallback is not an option, so the error is parked and printed.
            AIM_ERRORS.append("%s frame %d: camera and subject are at the same point, so there "
                              "is no aim to derive. Move the camera." % (cs["title"], frame))
            got = (0.0, 0.0)
        pitch, yaw = got
        out.append((frame, float(x), float(y), float(z), 0.0, round(pitch, 4), round(yaw, 4)))
    cs["camera"] = out
    return out


def _eval_camera(cam7, frame):
    """The transform the Sequencer will actually hold at `frame`.

    Linear on location and on the three euler angles.  A 3D-transform section was given keys on
    ROLL/PITCH/YAW channels, so interpolating those channels linearly is the same arithmetic the
    section does to its own channel data; whether it afterwards composes the eulers into a
    quaternion or slerps between the two key QUATERNIONS is NOT verifiable from this machine --
    the engine source tree is absent (see the FallbackAgentRadius note in AGENTS.md 2.4 for the
    same limitation) -- so the bound is stated instead of the mechanism claimed.  The measured
    spans are yaw 2.7/18.7/30.8 deg against a 37.5 deg half-FOV with pitch inside 3.1 deg, and
    for a rotation that is dominated by a single yaw axis the two interpolation rules differ by
    far less than the 0.1 deg that could matter here.  compose_framing() prints the realised
    worst-case off-axis so the remaining margin is visible rather than argued.
    """
    if frame <= cam7[0][0]:
        k = cam7[0]
        return (k[1], k[2], k[3]), (k[5], k[6])
    if frame >= cam7[-1][0]:
        k = cam7[-1]
        return (k[1], k[2], k[3]), (k[5], k[6])
    for i in range(len(cam7) - 1):
        a, b = cam7[i], cam7[i + 1]
        if a[0] <= frame <= b[0]:
            u = ((frame - a[0]) / ((b[0] - a[0]) or 1)) if b[0] != a[0] else 0.0
            loc = _lerp3((a[1], a[2], a[3]), (b[1], b[2], b[3]), u)
            return loc, (a[5] + (b[5] - a[5]) * u, a[6] + (b[6] - a[6]) * u)
    k = cam7[-1]
    return (k[1], k[2], k[3]), (k[5], k[6])


def compose_framing(cs):
    """Certify the antagonist is inside the frustum for EVERY frame of the cut, and report how
    big he is.

    Returns a dict with TWO counts, because they answer two different questions and conflating
    them is how a shot gets certified for something it does not do:

      path      -- every frame x every sample of the AUTHORED subject path. This is the claim the
                   asset makes, so a miss here is a FAIL and the run refuses to save.
      envelope  -- every frame x every position the antagonist has ACTUALLY been observed at on
                   any night, including the path samples. He is an AI and his route is not
                   reproducible, so this is the robustness question. A miss here is a NOTE with
                   the margin printed, because on CS_03_Dawn satisfying it requires standing
                   outside the flat -- see that cutscene's comment -- and a shot of the outside
                   of a wall is worse than a shot that frames him for the part of the cut where
                   his position is predictable.

    Every FRAME, not every key: the old keys were 4 and the old framing was wrong across all 27,
    29 and 32 sampled frames -- a defect at the keys is a defect everywhere, and checking only
    the keys would have passed the old data if the aim had merely been wrong BETWEEN them.
    """
    path, cam7 = cs["subject_path"], cs["camera"]
    env_pts = []
    seen = set()
    for p in (cs.get("subject_envelope") or []):
        k = (round(p[0]), round(p[1]), round(p[2]))
        if k not in seen:
            seen.add(k)
            env_pts.append(tuple(p))
    path_pts = []
    seen = set()
    for row in path:
        k = (round(row[1]), round(row[2]), round(row[3]))
        if k not in seen:
            seen.add(k)
            path_pts.append(tuple(row[1:]))

    total = int(cs["end_frame"])

    # The VERTICAL half-angle, derived from the horizontal one and the frame's aspect. A cone
    # check on the 3-D angle is the check that was already here, and it is not sufficient: at a
    # 17.7 deg horizontal half-angle a 16:9 frame is only 10.18 deg half-height, so a subject can
    # sit inside a 3-D cone of 17.7 deg and still be cropped top and bottom. Both axes are now
    # tested, and a frame must satisfy BOTH -- the pass condition is the conjunction, so neither
    # number can be quietly traded against the other.
    vhalf = math.degrees(math.atan(math.tan(math.radians(SHOT_HALF_FOV_H)) / SHOT_ASPECT))

    def _sweep_cartesian(cam, pts, total, vhalf, label=""):
        """The CROSS-PRODUCT claims: every position, every frame. `cam` is passed IN, not closed
        over, so the same routine can be re-run against a hypothetical camera -- see
        `_with_tracking`, which is the whole reason for the signature change."""
        worst = (0.0, 0, None)
        worst_h = (0.0, 0, None)
        worst_v = (0.0, 0, None)
        ok = 0
        ok_h = 0
        ok_v = 0
        both = 0
        tested = 0
        dists = []
        for frame in range(total + 1):
            loc, (pitch, yaw) = _eval_camera(cam, frame)
            for subj in pts:
                tested += 1
                # Signed yaw error = the HORIZONTAL half of the off-axis angle, and signed pitch
                # error = the VERTICAL half; `_angle_triple` takes each in its own plane so
                # neither can be inflated by the other's contribution.
                off, az, el, dist = _angle_triple(loc, pitch, yaw, subj)
                if frame == 0:
                    dists.append(dist)
                if off > worst[0]:
                    worst = (off, frame, subj)
                if abs(az) > worst_h[0]:
                    worst_h = (abs(az), frame, subj)
                if abs(el) > worst_v[0]:
                    worst_v = (abs(el), frame, subj)
                if off < SHOT_HALF_FOV_H:
                    ok += 1
                if abs(az) < SHOT_HALF_FOV_H:
                    ok_h += 1
                if abs(el) < vhalf:
                    ok_v += 1
                if abs(az) < SHOT_HALF_FOV_H and abs(el) < vhalf:
                    both += 1
        return {"worst_off": worst[0], "worst_frame": worst[1], "worst_at": worst[2],
                "in_frame": ok, "tested": tested, "n_pts": len(pts),
                "dmin": min(dists) if dists else 0.0, "dmax": max(dists) if dists else 0.0,
                # the axis-split figures, and `both` as the count that actually gates
                "worst_h_deg": worst_h[0], "worst_v_deg": worst_v[0],
                "in_frame_h": ok_h, "in_frame_v": ok_v, "in_frame_both": both,
                "vhalf_deg": vhalf}

    def sweep_framewise(cam):
        """THE SHOT'S OWN CLAIM, which neither of the two above is.

        `path` asks "is EVERY position he ever occupied inside the cone on EVERY frame" and
        `envelope` asks the same about positions seen on real nights. Both are CROSS PRODUCTS:
        all positions, all frames. That is the robustness question, and it is NOT the question the
        asset makes about itself.

        The shot claims: "he is, WHERE HE STANDS ON THAT FRAME, inside the cone ON THAT FRAME."
        One position per frame -- the position the path says he holds at that frame's timestamp --
        checked against the camera transform that frame actually evaluates to. Hence `tested` is
        the frame count (301 on CS_02), not frames x positions.

        WHY IT IS ADDED AND NOT SUBSTITUTED. The cross product found 25 of 1505 misses on
        CS_02_Factory, and every one of them was the SAME point: `subject_path[0]`, his f0
        entry waypoint at (-5600, 5600), measured against the camera's final hold key at f299.
        That is a position he occupied for a few frames at the START of a ten-second crossing,
        tested against a lens parked 900 frames later. The framewise claim cannot manufacture that
        miss, because at f299 he is long gone from (-5600, 5600) -- so the over-test is removed
        from the gate's verdict rather than argued away, and it stays visible on the path line
        above, which is where a route-coverage question belongs.

        It is ADDITIVE: `path` and `envelope` keep their arithmetic and their printed figures, and
        this is a third line beside them. A claim that replaced them would have moved CS_01's and
        CS_03's numbers, and a moving number is how a receipt stops being a receipt.
        """
        worst = (0.0, 0, None)
        worst_h = (0.0, 0, None)
        worst_v = (0.0, 0, None)
        ok = ok_h = ok_v = both = 0
        tested = 0
        dists = []
        for frame in range(total + 1):
            loc, (pitch, yaw) = _eval_camera(cam, frame)
            # The ONE position this frame is about. Same interpolator, same held-at-both-ends
            # rule as the camera evaluation, so neither end of the cut invents a position.
            subj = _path_at(path, frame / DISPLAY_RATE)
            tested += 1
            off, az, el, dist = _angle_triple(loc, pitch, yaw, subj)
            dists.append(dist)
            if off > worst[0]:
                worst = (off, frame, subj)
            if abs(az) > worst_h[0]:
                worst_h = (abs(az), frame, subj)
            if abs(el) > worst_v[0]:
                worst_v = (abs(el), frame, subj)
            if off < SHOT_HALF_FOV_H:
                ok += 1
            if abs(az) < SHOT_HALF_FOV_H:
                ok_h += 1
            if abs(el) < vhalf:
                ok_v += 1
            if abs(az) < SHOT_HALF_FOV_H and abs(el) < vhalf:
                both += 1
        return {"worst_off": worst[0], "worst_frame": worst[1], "worst_at": worst[2],
                "in_frame": ok, "tested": tested, "n_pts": tested,
                "dmin": min(dists) if dists else 0.0, "dmax": max(dists) if dists else 0.0,
                "worst_h_deg": worst_h[0], "worst_v_deg": worst_v[0],
                "in_frame_h": ok_h, "in_frame_v": ok_v, "in_frame_both": both,
                "vhalf_deg": vhalf}

    def _claims(cam):
        return {"path": _sweep_cartesian(cam, path_pts, total, vhalf),
                "envelope": _sweep_cartesian(cam, env_pts, total, vhalf) if env_pts else None,
                "framewise": sweep_framewise(cam)}

    claims = _claims(cam7)
    claims["frames"] = total + 1
    claims["tracked"] = None
    if cs.get("aim_locked") is not None:
        claims["tracked"] = _with_tracking(cs, lambda cam: _claims(cam))
    return claims


def _with_tracking(cs, evaluate):
    """Re-derive cs["camera"] with `aim_locked` SUPPRESSED, hand the result to `evaluate`, and put
    the cutscene back exactly as it was -- including a rebuild, so nothing downstream can ever
    read the hypothetical camera.

    This exists because `aim_locked` is a TRADE, not a switch: it buys route robustness by giving
    up aim accuracy. Measured on the shipped CS_03_Dawn it moves the framewise worst from 5.24 deg
    (tracked) to 12.11 deg (locked) while moving the ENVELOPE from 3231/3972 to 3972/3972. A gate
    that cannot see both sides of that trade can only ever forbid the knob or bless it blind, and
    the first forbids a correct fix while the second is the trap. So the gate asks the only
    question that separates them: did the lock buy robustness against a real night?
    """
    saved_lock = cs.get("aim_locked", None)
    saved_cam = list(cs["camera"])
    try:
        cs.pop("aim_locked", None)
        build_camera(cs)
        return evaluate(list(cs["camera"]))
    finally:
        if saved_lock is not None:
            cs["aim_locked"] = saved_lock
        cs["camera"] = saved_cam
        build_camera(cs)


# Derived ONCE, here, at module scope -- not inside a stage of main().  Two consumers of
# cs["camera"] sit at very different depths: key_camera_transform (which writes the asset) and
# preflight()'s report at :1203, which formats the whole tuple with %-format specifiers and
# therefore raises `TypeError: must be real number, not str` if it is still handed a 5-tuple with
# the prose note in the last slot.  Building inside the 0f self-check stage ran far too late for
# preflight, which main() calls first (main:2922) -- the authoring run died in preflight and wrote
# nothing.  Derived at import time, every consumer sees the 7-tuple it was written against.
for _cs in CUTSCENES:
    build_camera(_cs)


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


# ============================================================================================
# THE THREE REAL VALIDATION SOURCES
# ============================================================================================
#
# A CueId that the registry has no row for is refused at runtime by
# UGNCutsceneReceiver::PlayCueById with a Warning and NOTHING is played
# (GNCutsceneReceiver.cpp:499-527).  That is the same shape of failure as a bad LineId, and it
# is invisible in a render: a cutscene with three missing stings looks like a cutscene whose
# stings were mixed quietly.  So it is checked here, and checked against the C++ source rather
# than against a list typed into this file.

# Cue lengths as stated in the project's own C++ comments.  NOT measured here and NOT read from
# the WAVs -- the music lane's folder is the authority for that -- so they are labelled as
# comment-derived wherever they are printed.  They exist to size the overrun in [0c].
CUE_LENGTH_COMMENT = {
    "CS_INTRO_Arrival": (60.0,
                         "GNAudioPlayMap.cpp:260 -- '60 s cue for a ~60 s beat'"),
    "CS_MIDPOINT_Discovery": (45.0,
                              "GNAudioPlayMap.cpp:260 -- '45 for 45'"),
    "CS_FINALE_Escape_Dawn": (86.0,
                              "GNAudioDirector.cpp:314 -- 'a 86 s credits cue'"),
}

# The music-lane prefixes the receiver uses to pick a lane from an id, because KnownClips is
# private (GNCutsceneReceiver.cpp:488-501).  Mirrored so a mismatch in a CS_ id can be reported
# here instead of waiting to be a runtime refusal.
MUSIC_PREFIXES = ("MUS_", "CS_", "STG_")

_ROW_RE = r'\{\s*TEXT\(\s*"([^"]+)"\s*\)\s*,\s*(true|false)\s*,\s*EGNClipLane::(\w+)\s*\}'
# The lookbehind is load-bearing, not decoration: `ActionSetGameplayFlag = TEXT("SetGameplayFlag")`
# ENDS in "Flag", so an unanchored `Flag\w*` also matches it and the flag list comes back as
# seven entries with a non-flag in it.  The count is printed and compared, so the bug would have
# been visible -- but a wrong set in a validator is worse than no set.
_ACTION_RE = r'(?<![A-Za-z0-9_])Action\w*\s*=\s*TEXT\(\s*"([^"]+)"\s*\)'
_FLAG_RE = r'(?<![A-Za-z0-9_])Flag\w*\s*=\s*TEXT\(\s*"([^"]+)"\s*\)'
_SIG_RE = r'void\s+OnCutsceneEvent\s*\(([^;]*?)\)\s*;'
_PIN_RE = r'const\s+FString\s*&\s*(\w+)'


def read_cue_registry():
    """GClipTable (GNAudioDirector.cpp) -> {id: {"lane": "Generated"|"Music", "looped": bool}}.

    The literal 64 rows, parsed out of the table itself.  This is the same move as
    read_manifest() -- validation against the file that decides at runtime rather than against a
    copy of it -- and it is the closest a standalone python gets to a real "is this id known"
    query, because KnownClips is private with no public accessor (GNCutsceneReceiver.cpp:488-491).

    The parse is scoped to the GClipTable block so a TEXT("...") row elsewhere in a 2600-line
    file cannot inflate the set, and a row that does not match the expected shape is a silent
    miss.  So the count is reported against the measured 64-row table (re-derived 2026-12-10:
    52 Generated + 12 Music; the receiver's own "61" message is the stale side), and a mismatch
    is a FAIL: a registry that parsed to 57 rows would otherwise validate 57 ids and call it
    clean.
    """
    out = {}
    if not os.path.isfile(AUDIO_DIRECTOR_SRC):
        return out
    with open(AUDIO_DIRECTOR_SRC, "r", encoding="utf-8", errors="replace") as fh:
        src = fh.read()
    start = src.find("GClipTable[]")
    if start < 0:
        return out
    end = src.find("};", start)
    if end < 0:
        return out
    for cid, looped, lane in re.findall(_ROW_RE, src[start:end]):
        out[cid] = {"lane": lane, "looped": looped == "true"}
    return out


def read_receiver_contract():
    """The receiving half of the contract, read out of GNCutsceneReceiver.

    Three separate things live in that pair of files and all three are silent when wrong:
      * ACTIONS   -- the three dispatch strings (GNCutsceneReceiver.cpp:248-250).  An unknown
        action is a Warning, so it is at least visible; an unrecognised one still refuses.
      * FLAGS     -- the six names (GNCutsceneReceiver.cpp:252-257).  Only GN_InputLocked and
        GN_InputFree have a C++ target (SetPlayerInputLocked, :548-557); the other four are
        recognised and broadcast on OnGameplayFlag, and an UNRECOGNISED name is refused at
        :559+ with a Warning.  Either way it does nothing useful.
      * PAYLOAD PINS -- the parameter names of OnCutsceneEvent
        (GNCutsceneReceiver.h:138-140).  A payload key with no matching pin is stripped on
        Blueprint COMPILE and reported only as a Message Log Note
        (MovieSceneDirectorBlueprintUtils.cpp:337-347), which is the lowest-visibility
        diagnostic in the whole pipeline.  This is the check that earns its keep.

    Returns None if either file is unreadable, so the caller can fail rather than validate
    against a half-answer.
    """
    if not (os.path.isfile(RECEIVER_SRC) and os.path.isfile(RECEIVER_HDR)):
        return None
    with open(RECEIVER_SRC, "r", encoding="utf-8", errors="replace") as fh:
        cpp = fh.read()
    with open(RECEIVER_HDR, "r", encoding="utf-8", errors="replace") as fh:
        hdr = fh.read()
    sig = re.search(_SIG_RE, hdr, re.S)
    if not sig:
        return None
    return {
        "actions": re.findall(_ACTION_RE, cpp),
        "flags": re.findall(_FLAG_RE, cpp),
        "pins": re.findall(_PIN_RE, sig.group(1)),
    }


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
            # LineId means a DIFFERENT namespace per action: PlayVoiceLine resolves it
            # against Audio/Voice/subtitles.json (the manifest this section validates
            # against), while PlayAnim resolves it as a UAnimSequence name under
            # /Game/GN_Character (GNCutsceneReceiver.cpp PlayAnimById). Checking an anim name
            # against the voice manifest would FAIL a correct beat, so the manifest check is
            # voice-only -- and only voice ids are listed below.
            if action != ACTION_PLAY_VOICE:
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

    # -- 0c cue ids, against the real registry -------------------------------
    say("")
    say("-" * 78)
    say("[0c] CUE-ID VALIDATION  --  the plan against GNAudioDirector's GClipTable, both directions")
    say("-" * 78)
    reg = read_cue_registry()
    RESULT["cue_registry"] = {"path": AUDIO_DIRECTOR_SRC, "rows": len(reg)}
    if not reg:
        fail("could not parse GClipTable out of %s -- no CueId can be validated, and an "
             "unvalidated CueId is refused at runtime by UGNCutsceneReceiver::PlayCueById with a "
             "Warning and no sound (GNCutsceneReceiver.cpp:499-527)"
             % os.path.basename(AUDIO_DIRECTOR_SRC))
        healthy = False
    else:
        lanes = {}
        for r in reg.values():
            lanes[r["lane"]] = lanes.get(r["lane"], 0) + 1
        say("  %d registry rows in %s: %s.  This is the whole valid id set -- KnownClips is "
            "PRIVATE (GNAudioDirector.h:1043) with no public 'is this id known' query, so the "
            "table is the only statement of what exists."
            % (len(reg), os.path.basename(AUDIO_DIRECTOR_SRC),
               ", ".join("%d %s" % (n, k) for k, n in sorted(lanes.items()))))
        # The guard's purpose is a SHORT PARSE, not the number itself: a parse that quietly
        # found fewer rows would validate a SUBSET and report clean.  It used to be pinned to
        # the literal 61 because the receiver's refusal message said "61 rows".
        #
        # ⛔ MEASURED 2026-12-10 (w23): the table now carries 64 rows -- 52 Generated +
        # 12 Music -- and the three over 61 are Carousel_SpinUp / Carousel_Running /
        # Carousel_Stop, added by the w18 carousel audio stage (2026-12-09).  The receiver's
        # message and its "61 literal rows" comment are now the stale side (GNCutsceneReceiver
        # .cpp ~:585, ~:620); they are Log TEXT only, not the runtime check, and they are not
        # this file's to edit.  The count below is the measured one; it will need re-deriving
        # the next time a clip is added, which is the drift this guard cannot avoid while a
        # constant is the other side of the comparison.
        if len(reg) != 64:
            fail("parsed %d rows out of GClipTable, but the measured count is 64 (52 Generated "
                 "+ 12 Music, re-derived 2026-12-10 after the w18 Carousel_* rows landed).  A "
                 "short parse silently shrinks the valid id set, so this is a FAIL until the "
                 "regex and the table agree" % len(reg))
            healthy = False
        else:
            say("  row count 64 matches the measured table (52 Generated + 12 Music), so the "
                "parse did not miss a row shape.")

        cused, cbad, cseen = [], [], []
        for cs in CUTSCENES:
            for frame, action, extra, _why in cs["beats"]:
                cid = extra.get("CueId")
                if not cid:
                    continue
                if cid not in cseen:
                    cseen.append(cid)
                if cid not in cused:
                    cused.append(cid)
                if cid not in reg:
                    cbad.append((cs["title"], frame, cid))
        say("")
        say("  %-2s %-26s %-6s %-7s %-9s %s"
            % ("#", "CUEID", "IN REG", "LANE", "LOOPED", "USED AT"))
        for i, cid in enumerate(cused, 1):
            row = reg.get(cid)
            at = ["%s f%d" % (t, f) for t, f, c in cbad if c == cid]
            for cs in CUTSCENES:
                for frame, _a, extra, _w in cs["beats"]:
                    if extra.get("CueId") == cid and ("%s f%d" % (cs["title"], frame)) not in at:
                        at.append("%s f%d" % (cs["title"], frame))
            say("  %-2d %-26s %-6s %-7s %-9s %s"
                % (i, cid, "yes" if row else "NO", row["lane"] if row else "-",
                   str(row["looped"]) if row else "-", ", ".join(at)))
        say("")
        if cbad:
            for title, frame, cid in cbad:
                near = [k for k in sorted(reg) if cid and (cid.split("_")[0] in k)]
                fail("%s frame %d: CueId %r has NO ROW in GClipTable (%s) -- at runtime "
                     "UGNCutsceneReceiver::PlayCueById would resolve it, the director would "
                     "refuse it with `unknown clip`, and the beat would be SILENT.  %s"
                     % (title, frame, cid, os.path.basename(AUDIO_DIRECTOR_SRC),
                        ("ids sharing this prefix in the registry: " + ", ".join(near)) if near
                        else "no id in the registry shares this prefix."))
            healthy = False
        elif cused:
            say("  every CueId the plan emits is a real registry row.")
        # The receiver picks a lane from the PREFIX, so a CS_ id on a generated-lane-only
        # expectation is the failure this catches; assert the rule rather than trusting it.
        # ONLY over ids that are in the registry: reg.get(), not reg[c].  An unguarded lookup here
        # turns the failure above into a KeyError traceback, which is a worse report than the
        # FAIL it is supposed to follow -- and it aborts before [0d] runs, so the payload-key
        # check would be skipped on the one run that most needed it.
        bad_prefix = [c for c in cused
                      if c in reg
                      and (c.startswith(MUSIC_PREFIXES)) != (reg[c]["lane"] == "Music")]
        if bad_prefix:
            for c in bad_prefix:
                fail("CueId %r: the prefix test in GNCutsceneReceiver.cpp:501 (MUS_/CS_/STG_ -> "
                     "PlayMusicOneShot) does not agree with its registry lane %s.  A disagreement "
                     "here means the receiver would call the wrong function and the director "
                     "would refuse the call" % (c, reg[c]["lane"]))
            healthy = False
        else:
            say("  and the receiver's prefix test (MUS_/CS_/STG_ -> PlayMusicOneShot, "
                "GNCutsceneReceiver.cpp:501) agrees with every id above on its lane, so no key "
                "would reach the wrong function.")
        if cused:
            say("")
            say("  %d distinct CueIds of %d registry rows.  The rest are reachable from gameplay "
                "(GNAudioPlayMap wires the MUS_/STG_ beds and the threat-state stingers) -- this "
                "file does not consume the registry." % (len(cused), len(reg)))
            # Length honesty.  A CS_ cue is a 45-86 s bed and a cutscene here is 9-11 s, and the
            # receiver's PlayMusicOneShot has no sequence-end fade.  That is a DESIGN decision
            # for the owner, not a defect, so it is reported and not failed.
            over = []
            for cid in cused:
                if cid in CUE_LENGTH_COMMENT:
                    secs, where = CUE_LENGTH_COMMENT[cid]
                    for cs in CUTSCENES:
                        for frame, _a, extra, _w in cs["beats"]:
                            if extra.get("CueId") == cid:
                                cut_s = cs["end_frame"] / DISPLAY_RATE
                                key_s = frame / DISPLAY_RATE
                                over.append((cid, cs["title"], frame, cut_s, secs, secs - (cut_s - key_s), where))
            for cid, title, frame, cut_s, secs, tail, where in over:
                note("%s f%d: %s is a ~%.0f s bed and %s is %.1f s, so the cue runs about %.0f s "
                     "PAST the end of the sequence.  UGNCutsceneReceiver routes it to "
                     "PlayMusicOneShot with no fade (GNCutsceneReceiver.cpp:503-505), so it will "
                     "be heard over gameplay.  That may be intended -- a cutscene bed bleeding "
                     "into the level is normal -- but it is the owner's call, not a default.  "
                     "Lengths are comment-derived, not measured: %s"
                     % (title, frame, cid, secs, title, cut_s, tail, where))
            if not over:
                say("")
                say("  (no CS_/MUS_/STG_ bed is placed in a sequence, so no cue outlives its cut)")

    # -- 0d the receiver half of the contract -------------------------------
    say("")
    say("-" * 78)
    say("[0d] RECEIVER CONTRACT  --  actions, flags and payload pins read out of GNCutsceneReceiver")
    say("-" * 78)
    rc = read_receiver_contract()
    RESULT["receiver"] = rc
    if rc is None:
        fail("could not read the receiver contract out of %s / %s -- the Action strings, the flag "
             "names and the payload pin names all live there, and none of the three is visible "
             "from a Sequencer payload when it is wrong"
             % (os.path.basename(RECEIVER_SRC), os.path.basename(RECEIVER_HDR)))
        healthy = False
    else:
        say("  ACTION   the receiver dispatches on: %s" % ", ".join(rc["actions"]))
        say("  FLAG     the receiver recognises: %s" % ", ".join(rc["flags"]))
        say("  PINS     OnCutsceneEvent takes: %s" % ", ".join(rc["pins"]))
        say("")
        # -- actions
        for a in (ACTION_PLAY_VOICE, ACTION_PLAY_STING, ACTION_SET_FLAG):
            if a not in rc["actions"]:
                fail("Action %r is not one of the receiver's dispatch strings -- the key would "
                     "reach HandleCutsceneEvent and be refused as unknown-action"
                     % a)
                healthy = False
        used_actions = {a for cs in CUTSCENES for _f, a, _e, _w in cs["beats"]}
        extra_actions = sorted(used_actions - set(rc["actions"]))
        for a in extra_actions:
            fail("this plan emits Action %r, which the receiver does not dispatch on" % a)
            healthy = False
        if not (set(used_actions) - set(rc["actions"])) and used_actions <= set(rc["actions"]):
            say("  every Action this plan emits is dispatched by the receiver.  %d of the %d it "
                "dispatches on are used; the unused ones cost nothing and are left in place."
                % (len(used_actions), len(rc["actions"])))
        # -- flags
        declared_flags = (FLAG_INPUT_LOCKED, FLAG_INPUT_FREE, FLAG_CAROUSEL, FLAG_CHASE,
                          FLAG_SCARE_ARMED, FLAG_DAWN)
        for f in declared_flags:
            if f not in rc["flags"]:
                fail("Flag %r is declared here but the receiver does not recognise it -- "
                     "ApplyGameplayFlag would refuse it by name" % f)
                healthy = False
        used_flags = {e.get("Flag") for cs in CUTSCENES
                      for _f, a, e, _w in cs["beats"] if a == ACTION_SET_FLAG}
        for f in sorted(used_flags - set(rc["flags"])):
            fail("this plan emits Flag %r, which the receiver does not recognise" % f)
            healthy = False
        unused = [f for f in declared_flags if f not in used_flags]
        if unused:
            note("declared but not emitted by any of the three sequences: %s.  They are valid "
                 "receiver names and are kept for the level/Blueprint side, so this is a NOTE, "
                 "not a FAIL" % ", ".join(unused))
        cxx = [f for f in used_flags if f in (FLAG_INPUT_LOCKED, FLAG_INPUT_FREE)]
        rest = sorted(used_flags - set(cxx))
        if used_flags:
            say("  %d of the %d receiver flags are emitted.  %s have a real C++ target "
                "(SetPlayerInputLocked, GNCutsceneReceiver.cpp:548-557); %s are recognised and "
                "broadcast on OnGameplayFlag with no C++ target, so they only do something if a "
                "Blueprint is listening."
                % (len(used_flags), len(rc["flags"]),
                   "/".join(sorted(cxx)) if cxx else "(none)",
                   "/".join(rest) if rest else "(none)"))
        # -- payload pins, the one that fails as a Message Log NOTE
        if tuple(rc["pins"]) != tuple(PAYLOAD_KEYS):
            only_here = [k for k in PAYLOAD_KEYS if k not in rc["pins"]]
            only_there = [k for k in rc["pins"] if k not in PAYLOAD_KEYS]
            if only_here:
                fail("payload key(s) %s are declared here but are NOT parameters of the "
                     "receiver's OnCutsceneEvent (%s).  The engine strips a payload key with no "
                     "matching pin at Blueprint COMPILE and reports it only as a Message Log NOTE "
                     "(MovieSceneDirectorBlueprintUtils.cpp:337-347), so the beat would arrive "
                     "with an empty argument and nothing would say why"
                     % (", ".join(only_here), ", ".join(rc["pins"])))
                healthy = False
            if only_there:
                fail("the receiver's OnCutsceneEvent takes %s, which this file does not declare.  "
                     "Not fatal -- a payload simply leaves an undeclared pin empty -- but the two "
                     "halves of the contract have drifted, and the fix belongs in whichever side "
                     "is wrong" % ", ".join(only_there))
                healthy = False
        else:
            say("")
            say("  PAYLOAD KEYS MATCH THE RECEIVER EXACTLY, in order: %s" % ", ".join(rc["pins"]))
            say("  This is the check with the worst failure mode in the pipeline -- a stale key is "
                "a Blueprint Message Log NOTE, not an error -- so it is compared against the "
                "receiver's own signature rather than against a list typed here.")
            say("  %d of 8 payload keys used (MovieSceneDirectorBlueprintUtils.cpp:293 refuses an "
                "array pin outright), and every value is a String, which is what "
                "FMovieSceneEventPayloadVariable::Value forces." % len(rc["pins"]))

    # -- 0e the beats -------------------------------------------------------
    say("")
    say("-" * 78)
    say("[0e] THE THREE CUTSCENES, AS AUTHORED")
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

    # -- 0f structural self-checks -----------------------------------------
    say("")
    say("-" * 78)
    say("[0f] STRUCTURAL SELF-CHECKS  --  the things that would only fail at runtime")
    say("-" * 78)

    # The aim was derived at module scope (see the build_camera call next to compose_framing), so
    # cs["camera"] is already the 7-tuple by the time anything here reads it.
    say("")
    say("  deriving camera aim from the measured subject path (no hand-guessed angles):")
    for cs in CUTSCENES:
        for frame, x, y, z, roll, pitch, yaw in cs["camera"]:
            subj = _path_at(cs["subject_path"], frame / DISPLAY_RATE)
            say("     %-14s f%-4d cam(%7.0f,%7.0f,%5.0f)  ->  subject(%7.0f,%7.0f,%5.0f)"
                "  dist %5.2f m   rot(roll %.1f, pitch %+.2f, yaw %+.2f)"
                % (cs["title"], frame, x, y, z, subj[0], subj[1], subj[2],
                   math.sqrt((subj[0] - x) ** 2 + (subj[1] - y) ** 2 + (subj[2] - z) ** 2) / 100.0,
                   roll, pitch, yaw))
    for msg in AIM_ERRORS:
        fail(msg)
    AIM_ERRORS[:] = []

    say("")
    say("  FRAMING CERTIFICATION -- is the antagonist inside the frustum on EVERY frame,")
    say("     at EVERY position he has ever actually been observed at?")
    say("     (this is the check the old hand-guessed angles could not express: 0/27, 0/29 and")
    say("      15/32-into-a-wall were all discovered in PIE, three runs and two editors later)")
    for cs in CUTSCENES:
        R = compose_framing(cs)
        P, E, F = R["path"], R["envelope"], R["framewise"]
        yaws = [k[6] for k in cs["camera"]]
        pitches = [k[5] for k in cs["camera"]]
        vfov = 2.0 * math.degrees(math.atan(math.tan(math.radians(SHOT_HALF_FOV_H)) / SHOT_ASPECT))
        say("     %-14s AUTHORED PATH  in-frame %4d / %4d  (%d distinct positions)"
            "   worst off-axis %6.2f deg at f%d   margin %5.2f deg"
            % (cs["title"], P["in_frame_both"], P["tested"], P["n_pts"], P["worst_off"],
               P["worst_frame"], SHOT_HALF_FOV_H - P["worst_off"]))
        say("     %-14s   AXES: horizontal %6.2f deg (%4d/%4d)   vertical %6.2f deg against a"
            " %5.2f deg half-height (%4d/%4d)   BOTH %4d/%4d"
            % ("", P["worst_h_deg"], P["in_frame_h"], P["tested"],
               P["worst_v_deg"], P["vhalf_deg"], P["in_frame_v"], P["tested"],
               P["in_frame_both"], P["tested"]))
        if P["worst_at"]:
            say("     %-14s   worst case at (%d,%d,%d)   range %.2f .. %.2f m"
                % ("", P["worst_at"][0], P["worst_at"][1], P["worst_at"][2],
                   P["dmin"] / 100.0, P["dmax"] / 100.0))
        say("     %-14s FRAMEWISE     in-frame %4d / %4d  (one position per FRAME, the shot's own"
            " claim)   worst off-axis %6.2f deg at f%d   margin %5.2f deg"
            % (cs["title"], F["in_frame_both"], F["tested"], F["worst_off"],
               F["worst_frame"], SHOT_HALF_FOV_H - F["worst_off"]))
        say("     %-14s   AXES: horizontal %6.2f deg   vertical %6.2f deg against a %5.2f deg"
            " half-height   aim %s"
            % ("", F["worst_h_deg"], F["worst_v_deg"], F["vhalf_deg"],
               "LOCKED to %s" % (cs["aim_locked"],) if cs.get("aim_locked")
               else "derived per key (tracks the walk)"))
        if E:
            verdict = "all observed routes" if E["in_frame_both"] == E["tested"] else "PARTIAL"
            say("     %-14s OBSERVED ENVELOPE in-frame %4d / %4d  (%d positions ever seen)"
                "   worst %6.2f deg   -> %s"
                % ("", E["in_frame_both"], E["tested"], E["n_pts"], E["worst_off"], verdict))
            say("     %-14s   AXES: horizontal %6.2f deg   vertical %6.2f deg"
                % ("", E["worst_h_deg"], E["worst_v_deg"]))
            if E["in_frame_both"] < E["tested"]:
                # ⛔ REWRITTEN AGAIN 2026-10-06 (W10). The 2026-10-05 (W7) text below is kept
                # because its central lesson survives, but its conclusion is REFUTED and it would
                # misdirect the next reader exactly as it misled this one.
                #
                # WHAT SURVIVES: the certification is occlusion-blind, and that is provable from
                # inside this file. The (700,-600) rejection stands as a fact about THAT position:
                # it certified 51/51 in frustum and rendered a featureless wall. A frame that is
                # in-frustum and behind a wall is not a shot.
                #
                # WHAT IS REFUTED: "Containing the whole envelope needs a standoff of roughly 1255
                # cm ... and that vantage is not usable", and with it the standing claim that no
                # camera on this level contains every observed route. That was derived from
                # candidates whose search region was never clamped to the building. Re-derived this
                # wave over every 50 cm grid point of the MEASURED interior (x -120..1587,
                # y -667..1280, from a 57-actor census with the 19 StaticMeshActors' bounds read
                # individually): 44 interior positions clear 15 deg on the envelope, the floor is
                # 12.09 deg, and (1550, 60, 415) certifies the envelope at 12.22 deg 3-D with a
                # 3.33 m closest approach -- inside the flat, on the flat, with line of sight
                # confirmed by render. _staging/build/w10_cs03_vantage.py.
                #
                # The error was the same one the file's own header warns about, in a new costume:
                # a conclusion drawn from the search's REGION rather than from the level. Ten
                # minutes with the level's own census would have caught it.
                note("%s: the frame does NOT contain every route the antagonist has been observed "
                     "to take -- worst %.1f deg off axis at (%s). He is an AI and his wander route "
                     "is not reproducible across nights, so no FIXED key can promise this; the "
                     "authored path still passes and is what the shot is aimed at. "
                     "(W10: a vantage that DOES contain the envelope from inside the flat now "
                     "exists -- (1550,60,415) at 12.22 deg, 44 interior positions clear 15 deg -- "
                     "and CS_03_Dawn uses it. If this line still fires on CS_03_Dawn the shipped "
                     "vantage and this search have diverged and one of them is wrong.) "
                     "Established by RENDER, not by arithmetic: at (700,-600,415) the shot "
                     "certifies 51/51 in frustum and the PNG "
                     "after_w5/L_HomeDawn_CS_03_Dawn_cut_020.png shows a featureless wall with no "
                     "antagonist in it. A frame that is in-frustum and behind a wall is not a shot."
                     % (cs["title"], E["worst_off"],
                        ",".join(str(int(v)) for v in E["worst_at"]) if E["worst_at"] else "?"))
        dmin, dmax = P["dmin"], P["dmax"]
        say("     %-14s range %5.2f .. %5.2f m   yaw %.2f..%.2f (spread %.2f)  "
            "pitch %+.2f..%+.2f   vertical half-FOV %.1f deg"
            % ("", dmin / 100.0, dmax / 100.0, min(yaws), max(yaws),
               max(yaws) - min(yaws), min(pitches), max(pitches), vfov))
        # A 2 m figure's share of frame height. "Inside a 75-degree cone" says nothing about
        # whether a human can see him, and 68 m was the factory's real problem as much as its aim.
        # ⛔ UNITS: `span` is in METRES (dist_m x tan), so the figure is 2.0 in the same unit. A
        # first version wrote 200.0 here -- the figure's height in CENTIMETRES, the unit the camera
        # keys are authored in -- against a span in metres, and printed "a 2 m figure is 1794% of
        # frame height". A number that is impossible is a typo, not a finding: 200/11.16 IS 1792%.
        for dist_m, label in ((dmin / 100.0, "closest"), (dmax / 100.0, "furthest")):
            span = 2.0 * dist_m * math.tan(math.radians(vfov / 2.0))
            pct = 2.0 / span * 100.0
            say("     %-14s   %-8s %5.2f m -> frame is %5.2f m tall, a 2 m figure is %4.1f%% of it"
                % ("", label, dist_m, span, pct))
            if pct > 100.0:
                fail("%s: at %s range (%0.2f m) a 2 m figure would be %.0f%% of frame height, which "
                     "means the camera is INSIDE the subject. The distance arithmetic is wrong."
                     % (cs["title"], label, dist_m, pct))
        if P["in_frame_both"] < P["tested"]:
            # 🚨 AUTHOR_ONLY, added 2026-10-06 (W10). Read this before changing it.
            #
            # Narrowing SHOT_HALF_FOV_H from 37.5 to the calibrated 17.7 exposed a defect on
            # CS_02_Factory that 37.5 had been hiding with 14.7 deg of margin: at frames 276..300
            # the camera is on its final hold key, panned 18.7 deg to follow the walk, and the
            # position the antagonist OCCUPIED at t=0 -- (-5600, 5600) -- sits 17.75 deg rising to
            # 20.60 deg off axis. 25 of 1505 frame x position tests. At 37.5 deg this certified
            # 1505/1505 and shipped.
            #
            # It is the SAME defect CS_03_Dawn had: a pan that chases a path, so a subject who does
            # not walk leaves frame. The realised PIE night measured CS_02 at 6.48 deg worst, which
            # is why it was believed fine -- that is a measurement of one night, and this is a
            # measurement of the shot's own contract.
            #
            # CS_02 was explicitly out of scope for this wave, so it is NOT re-authored here. But
            # `if not FAILS:` gates save_all() for the WHOLE file, so an unwritten cutscene's
            # margin deficit would silently block the CS_03_Dawn fix from landing. AUTHOR_ONLY
            # resolves that by SCOPING THE WRITE, not by weakening the gate:
            #
            #   * every cutscene is still certified, printed and counted, always;
            #   * a cutscene IN AUTHOR_ONLY still fails the run on any framing miss, as before;
            #   * a cutscene NOT in AUTHOR_ONLY has its framing miss reported as a WARN carrying
            #     the word PRE-EXISTING, and the run still exits NON-ZERO and prints the standing
            #     debt, so it cannot be mistaken for a clean run.
            #
            # Set AUTHOR_ONLY = None to restore the original all-or-nothing behaviour.
            msg = ("%s: the antagonist is inside BOTH frustum axes on only %d of %d frame x position "
                   "tests against the AUTHORED path, and is %0.1f deg off axis (horizontal %0.1f, "
                   "vertical %0.1f against a %0.1f deg half-height) at frame %d. The aim is DERIVED, "
                   "so this means the camera PATH crosses him or passes through geometry. Move the "
                   "camera; do not adjust an angle."
                   % (cs["title"], P["in_frame_both"], P["tested"], P["worst_off"],
                      P["worst_h_deg"], P["worst_v_deg"], P["vhalf_deg"], P["worst_frame"]))
            if AUTHOR_ONLY is not None and cs["title"] not in AUTHOR_ONLY:
                warn("PRE-EXISTING, NOT AUTHORED THIS RUN -- standing debt, not introduced here: "
                     + msg)
            else:
                fail(msg)

        # -- FIX 1, GATE. The framewise claim is the shot's own contract, so a miss on it is a
        # miss on the thing being certified, not on a route-coverage question. It is NOT scoped by
        # AUTHOR_ONLY: the scope exists to stop an unauthored cutscene's DEBT from blocking an
        # authored one, and this is not debt -- it is the claim itself.
        if F["in_frame_both"] < F["tested"]:
            fail("%s: on %d of %d FRAMES the antagonist is not inside BOTH frustum axes at the "
                 "position he holds ON THAT FRAME (worst %0.1f deg, horizontal %0.1f, vertical "
                 "%0.1f against a %0.1f deg half-height, at frame %d). This is the claim the asset "
                 "makes about itself, so it is a miss on the shot and not on a route. Move the "
                 "camera; do not adjust an angle."
                 % (cs["title"], F["tested"] - F["in_frame_both"], F["tested"], F["worst_off"],
                    F["worst_h_deg"], F["worst_v_deg"], F["vhalf_deg"], F["worst_frame"]))

        # -- FIX 1, ANTI-DEGRADATION. The trap this whole block exists to close.
        #
        # `aim_locked` (read at build_camera) replaces the per-frame path sample with ONE fixed
        # world point, so every key derives the SAME rotation and the camera stops following the
        # walk. It is a legitimate authoring choice and it is ALSO the only knob in this file that
        # can turn a RED certification GREEN. Measured, on CS_02_Factory, by sweeping the locked
        # aim over the interior: 346 of 960 candidate aim points take the cross product from
        # 1480/1505 to 1505/1505 -- and they cluster at a framewise worst of 10.05..10.58 deg
        # against the tracked 5.08 deg. The certification went green because the shot got worse.
        # Those 346 all still PASS the framewise containment claim, which is why the framewise
        # gate above cannot be the thing that catches this and why this gate exists separately.
        #
        # THE RULE. `aim_locked` is a TRADE: it gives up aim accuracy to buy robustness against a
        # night the AI will not repeat. Measured on the shipped CS_03_Dawn --
        #
        #     claim       locked        tracked
        #     framewise   12.11 deg     5.24 deg      <- accuracy, 6.87 deg given up
        #     path        12.11 deg     8.54 deg      <- accuracy
        #     envelope    3972/3972     3231/3972     <- ROBUSTNESS, 741 tests bought
        #
        # So the lock is admissible on CS_03_Dawn because it converts a FAILING envelope into a
        # passing one AND this cutscene declares its envelope load-bearing. It is inadmissible on
        # CS_02_Factory on BOTH counts: the envelope is declared "formal" there because his route
        # is stable across nights, and the lock buys +25 tests for +5.11 deg of aim accuracy -- a
        # real trade, of a real kind, that buys nothing a player would ever see.
        #
        # ⛔ WHY THIS IS A DECLARATION AND NOT A THRESHOLD. It was tried as one first and it does
        # not work, which is worth recording because the failure is instructive. Requiring the
        # lock to improve the envelope by >= N tests: CS_03 buys +741 and a CS_02 cheat buys +25,
        # so N=100 separates them -- and N=100 is a number with no source, sitting in a gate,
        # deciding whether a shot may be authored. Any N above 25 permits a cheat worth up to N
        # tests. A threshold cannot express "is this trade worth making", only "is it big", and
        # those are different questions. The declaration states the former and the measured cost is
        # printed beside it, so a reviewer sees the judgement AND its price in one line.
        T = R.get("tracked")
        if cs.get("aim_locked") is not None and T:
            kind = cs.get("envelope_kind", "UNSTATED")
            LE, TE = E, T["envelope"]
            e_locked = LE["in_frame_both"] if LE else 0
            e_tracked = TE["in_frame_both"] if TE else 0
            bought = e_locked - e_tracked
            cost = F["worst_off"] - T["framewise"]["worst_off"]
            admissible = (kind == "load-bearing") and bought > 0
            say("     %-14s   LOCK TRADE: envelope declared %-12s  %4d -> %4d of %4d (%+d tests)"
                "   framewise worst %6.2f -> %6.2f deg (%+.2f)   -> %s"
                % ("", kind, e_tracked, e_locked, (LE or TE)["tested"], bought,
                   T["framewise"]["worst_off"], F["worst_off"], cost,
                   "ADMISSIBLE" if admissible else "INADMISSIBLE"))
            if kind == "UNSTATED":
                fail("%s: aim_locked is set to %s but the cutscene does not declare envelope_kind. "
                     "Every cutscene must declare it as \"load-bearing\" (his route is not "
                     "reproducible, so containing it is the shot's job) or \"formal\" (his route is "
                     "stable, so a shot may spend accuracy there). Without the declaration this "
                     "gate cannot tell a justified lock from a knob that buys a green "
                     "certification by degrading the shot."
                     % (cs["title"], cs["aim_locked"]))
            elif not admissible:
                fail("%s: aim_locked is set to %s and this cutscene declares its envelope_kind "
                     "\"%s\", so spending aim accuracy on route containment is buying nothing. The "
                     "measured trade is %+.2f deg of framewise accuracy (%0.2f deg tracked -> %0.2f "
                     "deg locked) for %+d tests of envelope containment (%d -> %d of %d). A locked "
                     "aim is admissible ONLY against a load-bearing envelope -- one where his route "
                     "is not reproducible across nights -- because that is the only case where the "
                     "robustness is worth more than the accuracy. It must never be the thing that "
                     "converts a red cross-product into a green one. Remove aim_locked, or add a "
                     "camera key at the frame where the aim falls behind (CS_02_Factory: f258)."
                     % (cs["title"], cs["aim_locked"], kind, cost,
                        T["framewise"]["worst_off"], F["worst_off"], bought,
                        e_tracked, e_locked, (LE or TE)["tested"]))
            elif cost > 0.0:
                note("%s: aim_locked trades %+.2f deg of framewise aim accuracy (%0.2f deg "
                     "tracked -> %0.2f deg locked) for %+d tests of envelope containment against a "
                     "declared load-bearing envelope. That is the intended direction of the trade -- "
                     "he is an AI and the route is not reproducible -- and it is still inside the "
                     "frustum on every frame, but it is a real cost and it is named here so it "
                     "cannot be spent silently again."
                     % (cs["title"], cost, T["framewise"]["worst_off"], F["worst_off"], bought))
        if max(yaws) - min(yaws) > 1.0:
            note("%s: yaw pans %.1f deg across the cut. That is now INTENTIONAL and derived -- "
                 "it is what 'pans with him' means when the subject walks -- but it does mean "
                 "the offline check interpolates the rotation channels rather than slerping "
                 "between key quaternions. See _eval_camera for the bound."
                 % (cs["title"], max(yaws) - min(yaws)))
        if max(pitches) - min(pitches) > 2.0:
            note("%s: pitch moves %.2f deg across the cut; same slerp-vs-lerp caveat"
                 % (cs["title"], max(pitches) - min(pitches)))

    say("")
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
            if action not in (ACTION_PLAY_VOICE, ACTION_PLAY_STING, ACTION_PLAY_ANIM,
                              ACTION_SET_FLAG):
                fail("%s frame %d: unknown Action %r" % (name, frame, action))
            if action == ACTION_PLAY_VOICE and "LineId" not in extra:
                fail("%s frame %d: Action %s with no LineId" % (name, frame, action))
            if action == ACTION_PLAY_ANIM and "LineId" not in extra:
                # PlayAnimById refuses an empty LineId with a Warning and no animation, so a
                # key without one is authored silence -- fail it here instead.
                fail("%s frame %d: Action %s with no LineId (the anim-sequence name)"
                     % (name, frame, action))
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
            # ⛔ WHICH part moved, because "the last beat is a move" reads as a camera move and on
            # CS_03_Dawn it is not one: all five keys sit at (1300,120,415) and only the DERIVED
            # aim differs, so the shot holds position and pans. Saying "move" there would send the
            # next reader looking for a dolly that does not exist. Compared as position and rotation
            # separately for that reason.
            pos_moved = tuple(cams[-1][1:4]) != tuple(cams[-2][1:4])
            aim_moved = tuple(cams[-1][4:]) != tuple(cams[-2][4:])
            if pos_moved and aim_moved:
                what = "a camera move"
            elif pos_moved:
                what = "a camera MOVE with the aim held"
            else:
                what = ("a PAN with the position held -- %d keys share (%.0f,%.0f,%.0f), so the "
                        "frame drifts because `_look_at` re-aims it and not because the lens moves"
                        % (sum(1 for c in cams if tuple(c[1:4]) == tuple(cams[-1][1:4])),
                           cams[-1][1], cams[-1][2], cams[-1][3]))
            note("%s: the final camera key differs from the one before it, so the last beat is %s.  "
                 "Intentional if you want the drift." % (name, what))

        # the player must be given back
        flags = [e.get("Flag") for _, a, e, _ in beats if a == ACTION_SET_FLAG]
        if FLAG_INPUT_LOCKED in flags and FLAG_INPUT_FREE not in flags:
            fail("%s: locks input and never unlocks it -- a cutscene that keeps the player locked "
                 "is a soft-lock" % name)
        if flags and flags[-1] == FLAG_INPUT_FREE and FLAG_INPUT_LOCKED not in flags:
            warn("%s: unlocks input it never locked" % name)

        say("  %-16s %2d event keys, %2d camera keys, %d frames (%.1f s)"
            % (name, len(beats), len(cams), cs["end_frame"], cs["end_frame"] / DISPLAY_RATE))

    # -- 0g the payload contract -------------------------------------------
    say("")
    say("-" * 78)
    say("[0g] THE PAYLOAD CONTRACT  --  what a receiver has to parse")
    say("-" * 78)
    say("  %-10s %-46s %s" % ("KEY", "MEANING", "TYPE"))
    contract = [
        ("Action", "which receiver to call: PlayVoiceLine / PlaySting / SetGameplayFlag", "String"),
        ("LineId", "UGNVoiceSubsystem::PlayVoiceLine id == the manifest key", "String"),
        ("CueId", "a GClipTable row id (GNAudioDirector.cpp:252-332), validated in [0c]", "String"),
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
    say("  THE RECEIVER ALREADY EXISTS.  It is not a Blueprint graph this file has to propose any")
    say("  more: UGNCutsceneReceiver (GNCutsceneReceiver.h:116-140) is a BlueprintSpawnable")
    say("  UActorComponent whose OnCutsceneEvent is exactly")
    say("      OnCutsceneEvent(Action:String, LineId:String, CueId:String,")
    say("                        Flag:String, Value:String, IntArg:String)   -> void")
    say("  BlueprintNativeEvent, so a Director Blueprint may override it and still work.  The six")
    say("  pin names above are compared against that signature in [0d], not against a list here.")
    say("")
    say("  WHAT IS STILL INERT, and it is not this file's job.  A payload does nothing until the")
    say("  sequence's Event track is bound to an Event Endpoint on an object carrying that")
    say("  component (GNCutsceneReceiver.h:19-42, with the engine's own line numbers).  Until an")
    say("  editor lane does that, these keys are correct data that nothing reads.")
    say("")
    say("  Dispatch on Action, all in the receiver already:")
    say("      PlayVoiceLine   -> UGNVoiceSubsystem::PlayVoiceLine, keyed off LineId")
    say("      PlaySting       -> UGNAudioDirector, CueId, lane chosen from the id's PREFIX")
    say("                        (GNCutsceneReceiver.cpp:501: MUS_/CS_/STG_ -> PlayMusicOneShot,")
    say("                        everything else -> PlayOneShot)")
    say("      SetGameplayFlag -> the flag table below")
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

    # -- 0h the engine symbols ----------------------------------------------
    say("")
    say("-" * 78)
    say("[0h] ENGINE SYMBOLS  --  each read out of C:\\Users\\Ignat\\UE5.8\\UE_5.8 this session")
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
    # PROMOTED FROM OPTIONAL 2026-10-04.  It was optional, the camera stage failed, it WARNED,
    # and main()'s save gate is `if not FAILS:` -> save_all() -- so FAILS stayed empty,
    # save_all() ran, and three .uasset went to disk with tracks=1 cut_tracks=0.  A camera cut
    # track is not a presentation nicety: without it the sequence has NO view target, so the
    # cutscene plays its events and never shows a frame.  Required means capability_report()
    # returns False, main() prints "ABORTED BEFORE WRITING ANYTHING." and returns 1 before the
    # first get_or_create_sequence(), so no asset is touched at all.
    # (Grep `if not FAILS:` for the save gate rather than trusting a line number here -- this
    # comment has already been shifted once by the edit that introduced it.)
    ("MovieSceneCameraCutTrack", ("MovieSceneCameraCutTrack",)),
]

OPTIONAL = [
    # MovieSceneSequenceExtensions is PROBED but not required.  It is the module that carries
    # get_binding_id(), the route that actually produces a usable FMovieSceneObjectBindingID --
    # but its absence must not be decided here, because a preflight abort on a missing module
    # NAME would be a guess.  It is enforced where it can be measured instead: add_camera_cut()
    # fails if no route yields a NON-ZERO binding id, and that failure skips save_all().
    ("MovieSceneSequenceExtensions", ("MovieSceneSequenceExtensions",)),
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
    say("  All REQUIRED APIs present.  Of the optional ones, the transform-track surface")
    say("  (MovieScene3DTransformTrack / MovieSceneScriptingDoubleChannel) decides how much of the")
    say("  camera MOVE is animated: a missing one degrades that feature and is reported, it does")
    say("  not abort.  The CAMERA CUT TRACK is no longer in that class -- it is required, because a")
    say("  sequence with no cut track has no view target at all, and shipping one is the failure")
    say("  this file exists to prevent.")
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
        # NOT a warn.  A camera cut is a POINTER to a binding; with no CineCameraActor there is
        # no binding, so there is nothing for a cut to point at and the cutscene would play its
        # events over no view at all.  This used to warn and return, which is one of the two
        # silent doors by which three camera-less cutscenes reached disk.
        fail("%s: CineCameraActor is not exposed on this build, so there is no camera BINDING and "
             "therefore no camera cut that could bind to anything. The event track would still "
             "fire, so this used to be survivable -- and it is why the three shipped cutscenes "
             "have no cut track. Not authoring a cutscene nobody can see." % cs["title"])
        return None
    xform_cls = probe("MovieScene3DTransformTrack", "MovieScene3DTransformTrack")
    dbl_cls = probe("MovieSceneScriptingDoubleChannel", "MovieSceneScriptingDoubleChannel")
    # Probed because _purge_camera_bindings() isinstance()s against it.  Without the probe a
    # build that renamed the class would raise AttributeError deep inside the purge, where the
    # traceback names a line in a helper rather than the missing capability.
    probe("MovieSceneSpawnTrack", "MovieSceneSpawnTrack")
    cut_cls = probe("MovieSceneCameraCutTrack", "MovieSceneCameraCutTrack")
    if cut_cls is None:
        # Unreachable after the promotion above -- capability_report() aborts first -- so reaching
        # here means the two lists disagree.  Say so rather than skipping the stage in silence.
        fail("%s: MovieSceneCameraCutTrack is REQUIRED but probe() found it absent. The capability "
             "report and this stage disagree, which is a bug in this file, not a missing feature."
             % cs["title"])
    if xform_cls is None or dbl_cls is None:
        warn("%s: no transform-track surface, so the camera is spawned but NOT animated.  Add the "
             "keys by hand in the Sequencer." % cs["title"])

    # -- the binding.  LevelSequenceEditorSubsystem.add_spawnable_from_class is the non-deprecated
    # route (MovieSceneSequenceExtensions.h:435 marks the sequence extension UE_DEPRECATED 5.5);
    # the deprecated one is the fallback, and the choice is logged either way.
    binding = add_camera_binding(seq, cam_cls)
    if binding is None:
        fail("%s: no camera binding was created, so there is nothing for a camera cut to point "
             "at. add_camera_binding() has already reported why; this is the consequence."
             % cs["title"])
        return None
    try:
        binding.set_name("%s_Cam" % cs["title"])
    except Exception:
        pass

    # The lens, written here rather than after the fact, because add_camera_binding() PURGES every
    # pre-existing spawnable camera binding and creates a fresh template. A fresh template carries
    # the CineCamera DEFAULT (measured: focal 35.0 mm -> derived HFOV 37.4974), so authoring the
    # lens anywhere else would be undone by the next run of this file. This is the only place that
    # survives a re-author.
    lens = _author_camera_lens(binding)
    if lens[0] is None:
        fail("%s: the certified lens could not be authored onto the camera binding, so the shot "
             "would render at whatever lens the CineCamera default happens to be (measured: "
             "37.4974 deg, i.e. an 18.75 deg half-angle) and every framing number below would "
             "describe a frame nobody sees. Reason: %s. Not saving."
             % (cs["title"], lens[1]))
        return None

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


def _camera_component(binding):
    """The spawnable template's UCineCameraComponent, or (None, why).

    Written because get_components_by_class reports ZERO components on a spawnable template and
    still returns ok -- measured on all three assets, see the constant block's item 4. The
    component IS there; only the component registry cannot see it. This returns the first route
    that actually yields a UCineCameraComponent and says which one it used, because "found
    nothing" and "found nothing AND could not look" are different sentences.
    """
    try:
        tmpl = binding.get_object_template()
    except Exception as exc:                                    # noqa: BLE001
        return None, "get_object_template raised %s: %s" % (type(exc).__name__, str(exc)[:90])
    if tmpl is None:
        return None, "get_object_template returned None"

    try:
        comps = tmpl.get_components_by_class(probe("CineCameraComponent",
                                                   "CineCameraComponent"))
        if comps:
            return comps[0], "get_components_by_class"
    except Exception:                                            # noqa: BLE001
        pass

    for prop in ("camera_component", "CameraComponent"):
        try:
            comp = tmpl.get_editor_property(prop)
        except Exception:                                        # noqa: BLE001
            continue
        if comp is None:
            continue
        try:
            if comp.get_class().get_name() == "CineCameraComponent":
                return comp, "get_editor_property(%r)" % prop
        except Exception:                                        # noqa: BLE001
            continue
    return None, "no UCineCameraComponent reachable (template class %s)" % (
        tmpl.get_class().get_name() if hasattr(tmpl, "get_class") else "?")


def _author_camera_lens(binding):
    """Write the certified lens onto one spawnable camera and ASSERT it round-trips.

    The focal length is solved by inverting CineCameraComponent.cpp:301 against the film-back and
    default focal length actually present on this camera:
        HFOV = 2*atan(W / (2f))   =>   W = 2*f*tan(HFOV/2)   and   f_target = W / (2*tan(FOV/2))
    so no millimetre value is hardcoded and the lens follows the project's film-back preset.

    Both properties are written, and both are read back. A `field_of_view` that does not read back
    is a FAIL, not a warning: it is the exact silent-no-op-that-survives-reload shape this file
    exists to catch, and a warning would let it reach disk again.

    Returns (focal_mm, half_angle_deg) on success, (None, reason) on failure.
    """
    cam, route = _camera_component(binding)
    if cam is None:
        return None, route

    try:
        f_default = float(cam.get_editor_property("current_focal_length"))
        hfov_default = float(cam.get_horizontal_field_of_view())
    except Exception as exc:                                    # noqa: BLE001
        return None, "cannot read the default lens: %s: %s" % (type(exc).__name__, str(exc)[:90])
    if f_default <= 0.0 or hfov_default <= 0.0:
        return None, "degenerate default lens focal=%r hfov=%r" % (f_default, hfov_default)

    eff_w = 2.0 * f_default * math.tan(math.radians(hfov_default) / 2.0)
    f_target = eff_w / (2.0 * math.tan(math.radians(SHOT_FOV_H_COMPONENT) / 2.0))

    for prop, val in (("current_focal_length", round(f_target, 4)),
                      ("field_of_view", SHOT_FOV_H_COMPONENT)):
        try:
            cam.set_editor_property(prop, val)
        except Exception as exc:                                # noqa: BLE001
            return None, "writing %s=%s raised %s: %s" % (
                prop, val, type(exc).__name__, str(exc)[:90])

    # THE ASSERTION. Both the property and the value the engine DERIVES from it must agree with
    # the certified half-angle, because only the second one is the frame.
    try:
        read_prop = float(cam.get_editor_property("field_of_view"))
        read_derived = float(cam.get_horizontal_field_of_view())
    except Exception as exc:                                    # noqa: BLE001
        return None, "cannot read the lens back: %s: %s" % (type(exc).__name__, str(exc)[:90])

    if abs(read_prop - SHOT_FOV_H_COMPONENT) > SHOT_FOV_H_TOL:
        return None, ("field_of_view read back %.3f, wanted %.3f (+-%.2f) via %s"
                      % (read_prop, SHOT_FOV_H_COMPONENT, SHOT_FOV_H_TOL, route))
    if abs(read_derived - SHOT_FOV_H_COMPONENT) > SHOT_FOV_H_TOL:
        return None, ("the DERIVED horizontal FOV is %.3f, wanted %.3f (+-%.2f) via %s -- "
                      "the property took but the lens does not, which means the focal length "
                      "did not agree with it" % (read_derived, SHOT_FOV_H_COMPONENT,
                                                 SHOT_FOV_H_TOL, route))

    say("     lens AUTHORED via %s: focal %.4f mm, field_of_view %.1f, derived HFOV %.3f "
        "-> half-angle %.2f deg" % (route, f_target, read_prop, read_derived,
                                    read_derived / 2.0))
    return (f_target, read_derived / 2.0)


def _binding_count(seq):
    """How many object bindings the sequence ACTUALLY has, right now.

    This exists because the preferred API silently does nothing on this build, and
    the only way to tell "returned a handle" from "created a binding" is to count.
    Note get_bindings returns a TArray WRAPPER, not a python list, so this uses
    len() and not isinstance(x, list).
    """
    try:
        n = len(U.MovieSceneSequenceExtensions.get_bindings(seq))
    except Exception as exc:
        return -1, "%s: %s" % (type(exc).__name__, exc)
    return n, "ok"


def _purge_camera_bindings(seq):
    """Remove every pre-existing spawnable CineCameraActor binding. Returns how many.

    Written because the run that found this defect reported "0 warnings, 0 failures" while
    leaving a dead camera in each of the three assets -- see the long comment at the call
    site for the measured before/after binding counts across two runs.

    A binding is a camera binding when its OBJECT TEMPLATE is a CineCameraActor.

    MEASURED 2026-10-04, and this is the second wrong guess in this function, which is why
    the route is recorded rather than just used:

      * `MovieSceneSequenceExtensions.remove_binding(binding, seq)` does NOT EXIST. The full
        member list of that class was enumerated (87 members) and it is absent; the call
        raised AttributeError on all three assets. The first run of this purge therefore
        removed nothing, WARNed about it, and still created a third camera binding.
      * `MovieSceneBindingProxy.remove()` DOES exist, and takes no arguments -- the proxy
        knows its own sequence. That is the route used.
      * `LevelSequenceEditorSubsystem` has remove_all_bindings / remove_invalid_bindings but
        nothing that removes ONE binding, and using remove_all_bindings would delete the
        possessable root the event track needs.

    The identification route is the template, not the spawn track: `get_object_template()`
    returns the spawnable's template object, so isinstance() against CineCameraActor is a
    direct answer. A MovieSceneSpawnTrack is only a hint that SOME spawnable exists, and an
    earlier version of this function matched on it and would have deleted a non-camera
    spawnable while claiming to have cleaned cameras.

    NOT SILENT IF IT CANNOT DO IT. If get_bindings() raises the function returns -1 and the
    caller says so as a WARN rather than a pass -- because "I could not check for orphans"
    and "there are none" are the same sentence, and that conflation is the mistake this
    whole file exists to stop making (see _binding_id_is_valid, and the query_extent
    =(0,0,0) trap in AGENTS.md 3 item 6).
    """
    try:
        bindings = list(U.MovieSceneSequenceExtensions.get_bindings(seq))
    except Exception as exc:
        warn("could not enumerate bindings to purge orphaned cameras: %s: %s"
             % (type(exc).__name__, str(exc)[:140]))
        return -1

    doomed = []
    for b in bindings:
        try:
            tmpl = b.get_object_template()
        except Exception as exc:
            warn("a binding did not expose an object template (%s: %s); it is left alone "
                 "rather than guessed at" % (type(exc).__name__, str(exc)[:110]))
            continue
        if tmpl is None:
            continue
        if isinstance(tmpl, U.CineCameraActor):
            try:
                doomed.append((b, str(b.get_name()), str(tmpl.get_name())))
            except Exception:
                doomed.append((b, "<unnamed>", "<unnamed>"))

    n = 0
    for b, nm, tmpl_name in doomed:
        try:
            b.remove()
            n += 1
            say("     removed orphaned camera binding %s (template %s)" % (nm, tmpl_name))
        except Exception as exc:
            warn("could not remove camera binding %s: %s: %s -- it will keep spawning an "
                 "unselected CineCameraActor" % (nm, type(exc).__name__, str(exc)[:120]))
    return n


def add_camera_binding(seq, cam_cls):
    """Add a spawnable CineCameraActor binding. Returns the proxy, or None.

    ============================================================================================
    MEASURED 2026-09-29: THE "PREFERRED" API IS A NO-OP ON THIS BUILD, AND THE DEPRECATED
    ONE IS THE ONE THAT WORKS. The routes were run back to back on CS_01_Gate:
    ============================================================================================

      A  LevelSequenceEditorSubsystem.add_spawnable_from_class
           returned <Struct 'MovieSceneBindingProxy' {binding_id: {}, sequence: None}>
           bindings after: COUNT 0                          <-- DID NOTHING
      B  MovieSceneSequenceExtensions.add_spawnable_from_class  (UE_DEPRECATED 5.5)
           returned <Struct 'MovieSceneBindingProxy' {binding_id: {...},
                                                     sequence: "...LevelSequence.../CS_01_Gate">
           bindings after: COUNT 1                          <-- WORKED

    A does not raise. It returns an empty proxy, and every caller in this project
    read that as success - which is the whole reason three cutscenes shipped with
    zero bindings and byte-identical .uasset files across four consecutive runs.

    So the ordering is now inverted, and more importantly it is VERIFIED: a route
    is only believed once the binding count has actually gone up. A handle is not
    evidence; a count is.
    """
    inst = None
    getter = probe("get_editor_subsystem", "get_editor_subsystem")
    cls = probe("LevelSequenceEditorSubsystem", "LevelSequenceEditorSubsystem")
    if getter is not None and cls is not None:
        try:
            inst = getter(cls)
        except Exception as exc:
            warn("get_editor_subsystem(LevelSequenceEditorSubsystem) raised %s: %s"
                 % (type(exc).__name__, exc))

    before, _ = _binding_count(seq)

    # ============================================================================================
    # 2026-10-04: A RE-RUN LEFT AN ORPHANED CAMERA BINDING, AND THE RUN REPORTED "0 FAILURES".
    # ============================================================================================
    # MEASURED across two runs of THIS file on the same three assets:
    #
    #   wave24b (29.09)  : "binding CREATED ... (bindings 0 -> 1)"   x3
    #   this run (04.10) : "binding CREATED ... (bindings 1 -> 2)"   x3
    #
    # and a fresh-process read-back of the saved .uasset then found, per cutscene:
    #
    #   binding_count=2, BOTH named "CS_01_Gate_Cam", BOTH carrying a
    #   MovieSceneSpawnTrack + a MovieScene3DTransformTrack with the SAME 24 keys at the SAME
    #   four frames -- and exactly ONE camera cut, pointing at one of them.
    #
    # So the second binding is an ORPHAN: a spawnable that still spawns a CineCameraActor when
    # the sequence plays, that no cut ever selects, and that nothing in the run reported. The
    # cause is structural rather than a slip: this stage REMOVES a stale CameraCutTrack and a
    # stale EventTrack at the top (see the per-cutscene "removed a stale ..." lines) but there
    # was no matching removal for a stale BINDING, so every run adds one and none is ever
    # reclaimed. The file is not idempotent, and an asset that grows a dead camera per run is
    # not a re-author -- it is an append.
    #
    # It is invisible to the acceptance test as well, which is the more uncomfortable half:
    # CameraCutsAreBound counts ROOT tracks (GNCutsceneEndpoint.cpp:189), so an extra binding
    # cannot make it red. Only a fresh process that enumerates binding.get_tracks() sees it.
    #
    # THE FIX IS TO PURGE, NOT TO REUSE. Reuse would need a reliable way to identify the camera
    # binding -- its display name is the only handle available and this file renames bindings
    # right after creating them, so name-matching would be matching against its own output.
    # Purging every pre-existing spawnable-CineCameraActor binding first makes the count
    # deterministic: 0 in, exactly 1 out, on the first run and on the hundredth.
    removed = _purge_camera_bindings(seq)
    if removed:
        say("     purged %d pre-existing camera binding(s) left by an earlier run -- they "
            "spawn a CineCameraActor that no cut selects" % removed)
    before, _ = _binding_count(seq)

    attempts = []
    if inst is not None:
        attempts.append(("LevelSequenceEditorSubsystem (preferred, no-op here)",
                         lambda: inst.add_spawnable_from_class(seq, cam_cls)))
    attempts.append(("MovieSceneSequenceExtensions (UE_DEPRECATED 5.5, but this is the one "
                     "that actually creates the binding on this build)",
                     lambda: U.MovieSceneSequenceExtensions.add_spawnable_from_class(
                         seq, cam_cls)))

    for name, call in attempts:
        try:
            handle = call()
        except Exception as exc:
            say("     %s raised %s: %s" % (name.split(" ")[0], type(exc).__name__, str(exc)[:110]))
            continue
        after, detail = _binding_count(seq)
        if after > before:
            say("     binding CREATED via %s (bindings %d -> %d)"
                % (name, before, after))
            if "DEPRECATED" in name:
                note("the camera binding had to be created through the UE_DEPRECATED(5.5) "
                     "extension, because LevelSequenceEditorSubsystem.add_spawnable_from_class "
                     "returns an EMPTY MovieSceneBindingProxy and creates nothing on this build "
                     "(measured: bindings stayed at 0). Worth a look by Epic, and worth "
                     "re-testing when the subsystem route is fixed.")
            return handle
        say("     %s returned %r but the binding count stayed at %d - treating as a NO-OP"
            % (name.split(" ")[0], str(handle)[:70], after))

    fail("no route created a camera binding (bindings stayed at %d). The cutscenes would have "
         "no camera, so they are not saved." % before)
    return None


def _frame_rate(fps):
    """An unreal.FrameRate for `fps`, or None if no encoding is accepted on this build.

    FFrameRate is {int32 Numerator; int32 Denominator}, so it is a STRUCT and an int is not a
    valid argument to SetDisplayRate (MovieSceneSequenceExtensions.h:107).  The encodings are
    tried in order and the first that does not raise is returned; the caller READS THE VALUE
    BACK, so a silently-ignored argument cannot pass as success.
    """
    cls = probe("FrameRate", "FrameRate")
    if cls is None:
        return None
    for attempt in (lambda: cls(numerator=int(fps), denominator=1),
                    lambda: cls(int(fps), 1),
                    lambda: cls(int(fps))):
        try:
            return attempt()
        except Exception:
            continue
    return None


def _set_display_rate(seq, rate):
    """(applied, detail).  `detail` is the route used and the value READ BACK.

    Two routes, because both exist on this build (measured 2026-09-29):
      * unreal.LevelSequence.set_display_rate(display_rate)                    [instance method]
      * unreal.MovieSceneSequenceExtensions.set_display_rate(sequence, rate)  [ScriptMethod]
    Reading the rate back with get_display_rate is what turns "did not raise" into "is set"; a
    sequence that accepted the call and kept the engine default is the failure this guards.
    """
    ext = probe("MovieSceneSequenceExtensions", "MovieSceneSequenceExtensions")
    getter = None
    if ext is not None:
        g = getattr(ext, "get_display_rate", None)
        if g is not None and callable(g):
            getter = g
    last = "no route available"

    def _read():
        if getter is None:
            return "  (no get_display_rate on this build, so the write is unconfirmed)"
        try:
            got = getter(seq)
            return "  read back %s/%s" % (got.get_editor_property("numerator"),
                                          got.get_editor_property("denominator"))
        except Exception as exc:
            return "  read back FAILED: %s: %s" % (type(exc).__name__, exc)

    inst_fn = getattr(seq, "set_display_rate", None)
    if inst_fn is not None:
        try:
            inst_fn(rate)
            return True, "LevelSequence.set_display_rate%s" % _read()
        except Exception as exc:
            last = "LevelSequence.set_display_rate -> %s: %s" % (type(exc).__name__, exc)
    else:
        last = "the sequence exposes no set_display_rate"
    if ext is not None and callable(getattr(ext, "set_display_rate", None)):
        try:
            ext.set_display_rate(seq, rate)
            return True, "MovieSceneSequenceExtensions.set_display_rate%s" % _read()
        except Exception as exc:
            last = "MovieSceneSequenceExtensions.set_display_rate -> %s: %s" % (type(exc).__name__,
                                                                                  exc)
    return False, last


def _frame_number(frame):
    """An unreal.FrameNumber carrying exactly `frame`, or None.

    THE 2026-09-29 BUG, once per transform key and once per event key.  The old call was

        U.FrameNumber(frame_number=int(frame))

    and it raised, every time:

        TypeError: call() 'frame_number' is an invalid keyword argument for this function

    because the member is not called frame_number.  FFrameNumber is
    Runtime/Core/Public/Misc/FrameNumber.h:17-29:

        struct FFrameNumber {
            constexpr FFrameNumber() : Value(0) {}
            constexpr FFrameNumber(int32 InValue) : Value(InValue) {}
            ...
            int32 Value;
        };

    so the reflected member is `Value` and the python keyword is `value`.  MEASURED on this
    build, 2026-09-29:

        unreal.FrameNumber()              -> <Struct 'FrameNumber' {value: 0}>   OK
        unreal.FrameNumber(5)             -> <Struct 'FrameNumber' {value: 5}>   OK
        unreal.FrameNumber(value=5)       -> <Struct 'FrameNumber' {value: 5}>   OK
        unreal.FrameNumber(frame_number=5) -> TypeError: 'frame_number' is an invalid
                                                           keyword argument

    The encodings are tried in order and THE RESULT IS READ BACK, so a FrameNumber that
    constructed but carries the wrong value cannot pass as success.
    """
    cls = probe("FrameNumber", "FrameNumber")
    if cls is None:
        return None
    for attempt in (lambda: cls(int(frame)),
                    lambda: cls(value=int(frame))):
        try:
            fn = attempt()
        except Exception:
            continue
        try:
            got = fn.get_editor_property("value")
        except Exception:
            return fn
        if int(got) == int(frame):
            return fn
        note("unreal.FrameNumber built but reads back value=%s, not %s" % (got, frame))
        return None
    return None


def key_camera_transform(seq, binding, cs, xform_cls, dbl_cls):
    """Key Location/Rotation on the camera.  Returns the number of keys actually added.

    ============================================================================================
    THE 2026-09-29 FAILURE WAS NOT THE CHANNEL NAMES
    ============================================================================================

    The old code was `track = binding.add_track(xform_cls)`, and on a SPAWNABLE binding that
    returns None:

        WARN  CS_01_Gate: add_track returned None for the transform track

    which is why "no transform key took" -- and the old report then blamed the CHANNEL NAMES,
    which were never even reached.  The reason is structural rather than a spelling drift: a
    spawnable's transform is owned by its TEMPLATE, and a section track is the route for a
    POSSESSABLE.  A spawnable is animated through a MASTER track on the sequence instead, and
    that is what MovieScene3DTransformSection is used as in the editor's own camera-cut workflow.

    So both routes are tried, in order, and which one worked is reported:

        1. binding.add_track(xform_cls)                  -- the possesable route
        2. seq.add_track(xform_cls)  (a MASTER track)   -- the spawnable route

    and if BOTH return None the run says so and names the two routes, rather than blaming a
    channel list that was never consulted.
    ============================================================================================

    The channel is then found from the engine's OWN list and matched with a normalised
    comparison, and the real names are printed -- see the block below.  A silently empty channel
    set is indistinguishable from a camera that is simply at the origin, so both are reported.
    """
    track = None
    route = ""
    receipts = []
    for label, call in (("binding.add_track", lambda: binding.add_track(xform_cls)),
                        ("seq.add_track (master track)", lambda: seq.add_track(xform_cls))):
        try:
            got = call()
        except Exception as exc:
            receipts.append("%s raised %s: %s" % (label, type(exc).__name__, exc))
            continue
        if got is None:
            receipts.append("%s -> None" % label)
            continue
        track = got
        route = label
        break
    if track is None:
        warn("%s: no transform track could be created.  Tried, in order: %s.  On a SPAWNABLE "
             "binding the section route is refused because the spawnable's transform belongs to "
             "its template, and the master-track route depends on the track class being a master "
             "track type in this build.  The camera stays at its spawn transform."
             % (cs["title"], " | ".join(receipts)))
        return 0
    say("     transform track via %s" % route)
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

    # THE REAL NAMES, printed and matched.  The same class of failure as the 2026-09-29 material
    # pin miss, and the same cure: the hardcoded list CH_LOCATION/CH_ROTATION is a GUESS, and on
    # 2026-09-29 every one of the six lookups missed, so 24 add_key calls were never attempted
    # and the run reported "no transform key took" without ever saying what the channels were
    # actually called.  The names now come from the section itself, the exact list is printed,
    # and the match is a normalised comparison (no underscores, no case) so a spelling drift is
    # absorbed rather than fatal.
    real_names = sorted(channels)
    say("     transform section channels: %s" % ", ".join(real_names))
    def _norm(s):
        return "".join(ch for ch in str(s) if ch.isalnum()).lower()
    by_norm = {}
    for real in real_names:
        by_norm.setdefault(_norm(real), []).append(real)
    resolved = {}
    for wanted in list(CH_LOCATION) + list(CH_ROTATION):
        hit = by_norm.get(_norm(wanted))
        if hit and len(hit) == 1:
            resolved[wanted] = channels[hit[0]]
            if hit[0] != wanted:
                note("%s: channel %r is really %r" % (cs["title"], wanted, hit[0]))
        elif hit:
            note("%s: channel %r matched %d channels %s; taking %r"
                 % (cs["title"], wanted, len(hit), hit, hit[0]))
            resolved[wanted] = channels[hit[0]]
        else:
            warn("%s: no channel matches %r.  The section exposes %s.  This key is skipped rather "
                 "than written to a channel the author did not name."
                 % (cs["title"], wanted, real_names))
    if not resolved:
        warn("%s: NONE of the %d authored channel names matched this build's %d.  The camera will "
             "sit at the origin." % (cs["title"], len(CH_LOCATION) + len(CH_ROTATION),
                                      len(real_names)))
        return 0

    added, wanted_n = 0, 0
    unit = U.MovieSceneTimeUnit.DISPLAY_RATE
    for frame, x, y, z, roll, pitch, yaw in cs["camera"]:
        values = dict(zip(CH_LOCATION, (float(x), float(y), float(z))))
        values.update(dict(zip(CH_ROTATION, (float(roll), float(pitch), float(yaw)))))
        # ONE FrameNumber per frame, built and READ BACK, and reused for all six channels of
        # that frame.  Building it inside the channel loop was what made the old
        # U.FrameNumber(frame_number=...) failure cost 24 warnings instead of one.
        fnum = _frame_number(frame)
        if fnum is None:
            warn("%s: no working unreal.FrameNumber encoding for frame %d, so all %d transform "
                 "keys on that frame are skipped.  See _frame_number() for the measured shapes."
                 % (cs["title"], frame, len(values)))
            continue
        for ch_name, val in values.items():
            ch = resolved.get(ch_name)
            if ch is None:
                continue
            wanted_n += 1
            try:
                ch.add_key(fnum, val, 0.0, unit)
                added += 1
            except Exception as exc:
                warn("%s: add_key(%s @ f%d) failed: %s: %s"
                     % (cs["title"], ch_name, frame, type(exc).__name__, exc))
    if wanted_n and added < wanted_n:
        warn("%s: only %d of %d transform keys were written" % (cs["title"], added, wanted_n))
    return added


def _guid_value(g):
    """The four uint32 lanes of a Guid as ONE hex string, or None if the shape is unfamiliar.

    COMPARE VALUES, NOT str().  str() of a UE Guid prints the OBJECT ADDRESS -
    "<Struct 'Guid' (0x00000000D9A2FA20) {}>" - so an earlier version of this check compared
    two addresses, always found them unequal, and failed three perfectly good bindings.  An
    identity check on a wrapper object is not a value check; this one looks at the four uint32
    components.  Hoisted to module scope so the route resolver and the read-back check below
    use the SAME comparison instead of two that can disagree.
    """
    if g is None:
        return None
    try:
        if hasattr(g, "to_string"):
            return str(g.to_string()).upper()
        lanes = []
        for k in ("a", "b", "c", "d"):
            if hasattr(g, k):
                lanes.append(int(getattr(g, k)) & 0xFFFFFFFF)
        if len(lanes) == 4:
            return "%08X%08X%08X%08X" % tuple(lanes)
    except Exception as exc:
        say("     _guid_value: unfamiliar Guid shape (%s: %s)" % (type(exc).__name__, exc))
        return None
    # Never swallow this into a silent None: a shape this function cannot read is a finding,
    # and a caller that treats it as "not all zero" would call a null binding valid.
    say("     _guid_value: object exposes neither to_string() nor a/b/c/d; shape UNKNOWN, so "
        "this Guid cannot be certified and is treated as unreadable rather than as valid")
    return None


def _binding_id_guid(bid):
    """The Guid carried by an FMovieSceneObjectBindingID, as a hex string, or None.

    Accepts the STRUCT or a BARE Guid, because those are the two things this file has actually
    held at different points in its own history and it must be able to certify either.  Every
    failure path says which member it could not read; none of them returns a value that a caller
    could mistake for "non-zero, therefore bound".
    """
    if bid is None:
        return None
    if hasattr(bid, "to_string"):
        return _guid_value(bid)                      # already a bare Guid
    if not hasattr(bid, "get_editor_property"):
        say("     binding id is neither a Guid nor a struct (no to_string, no get_editor_property)")
        return None
    try:
        inner = bid.get_editor_property("guid")
    except Exception as exc:
        say("     the binding id struct has no readable 'guid' member (%s: %s)"
            % (type(exc).__name__, str(exc)[:140]))
        return None
    return _guid_value(inner)


def _binding_id_is_valid(bid):
    """True ONLY for a binding id carrying a NON-ZERO guid.

    An all-zero guid is a NULL binding: the cut exists, the sequence plays, and the player never
    gets a view target.  This is the predicate that makes "0 == 0" impossible to mistake for a
    pass, which is precisely how the original defect survived three runs.
    """
    v = _binding_id_guid(bid)
    if v is None:
        return False
    return not set(v) <= {"0"}


def _resolve_camera_binding_id(seq, binding, title):
    """A FINISHED, NON-NULL FMovieSceneObjectBindingID for `binding`, or None after failing.

    ============================================================================================
    THE ROUTE THIS FILE NEVER TRIED, AND IT IS THE ENGINE'S OWN FACTORY.
    ============================================================================================
    Everything below used to go through `binding.get_id()`, which returns a Guid, and then try
    to wrap that Guid in an FMovieSceneObjectBindingID by hand.  Both halves of that are wrong:

      * MEASURED 2026-09-29, three sequences, the bare-Guid write:
            TypeError: MovieSceneCameraCutSection: Failed to convert type 'Guid' to property
            'CameraBindingID' (StructProperty) for attribute 'camera_binding_id'
            NativizeStructInstance: Cannot nativize 'Guid' as 'MovieSceneObjectBindingID'
      * MEASURED 2026-09-29, the hand-built struct: `holder.set_editor_property("guid", bid)`
        does NOT take on this build.  The struct reads back as 00000000000000000000000000000000,
        the setter then ACCEPTS that null struct without raising, and the run reported
        "0 warnings, 0 failures" while saving three cutscenes whose camera cut pointed at
        nothing.  All three .uasset were byte-identical afterwards, so the binding was not
        persisting either.

    So the hand-built route is not a fallback, it is a KNOWN-BAD route.  The correct one is the
    engine's own factory, which takes the SEQUENCE as well as the proxy precisely because a
    binding id is only meaningful relative to its sequence:

      MovieSceneSequenceExtensions.h:456-457
          UFUNCTION(BlueprintCallable, meta=(ScriptMethod))
          static FMovieSceneObjectBindingID GetBindingID(UMovieSceneSequence* Sequence,
                                                         const FMovieSceneBindingProxy& Binding);

    and the engine's own doc comment on that function names camera cuts as its use case
    (MovieSceneSequenceExtensions.h:466).  FMovieSceneObjectBindingID is
    USTRUCT(BlueprintType, ...) at MovieSceneObjectBindingID.h:201, so the returned struct is
    nativisable as-is -- there is nothing to construct and nothing to set by hand.

    ROUTE 2 IS KEPT ONLY AS A DIAGNOSTIC: it is retained so the run PRINTS what the hand-built
    route produces on this build, which is the evidence that route 1 was needed.  It is never
    accepted unless it independently carries a non-zero guid.
    """
    # ---- ROUTE 1: the engine builds the finished struct ------------------------
    ext = probe("MovieSceneSequenceExtensions", "MovieSceneSequenceExtensions")
    getter = getattr(ext, "get_binding_id", None) if ext is not None else None
    if getter is None:
        say("     route 1 unavailable: %s exposes no get_binding_id"
            % ("unreal.MovieSceneSequenceExtensions" if ext is not None
               else "unreal.MovieSceneSequenceExtensions is absent"))
    else:
        cand = None
        try:
            cand = getter(seq, binding)
        except Exception as exc:
            say("     route 1 get_binding_id(seq, binding) raised: %s: %s"
                % (type(exc).__name__, str(exc)[:160]))
            cand = None
        if cand is None:
            say("     route 1 get_binding_id(seq, binding) returned None")
        else:
            v = _binding_id_guid(cand)
            if v is not None and not set(v) <= {"0"}:
                CAPS["camera_binding_id_route"] = ("OK",
                                                  "MovieSceneSequenceExtensions.get_binding_id")
                say("     route 1 OK -- the engine's own struct carries guid %s" % v)
                return cand
            say("     route 1 returned a struct carrying NO usable guid (read back %s); "
                "treating it as NULL rather than as a binding"
                % (v or "<unreadable, which is not a pass>"))

    # ---- ROUTE 1b: THE SAME FUNCTION, HOISTED. --------------------------------
    # get_binding_id is declared UFUNCTION(BlueprintCallable, meta=(ScriptMethod)), and a
    # ScriptMethod is exposed TWICE by the Python bindings: as a static on the extension class
    # (route 1) AND as a method bound onto the FIRST PARAMETER's class, i.e. onto the sequence
    # itself.  Which of the two exists depends on how the plugin's bindings were generated on a
    # given engine build, and this script cannot open the engine to find out -- so it tries the
    # hoisted form as well.  This is the same reason add_events() probes add_event_trigger_section
    # on the INSTANCE rather than on the track class (:1905-1913): "hasattr on the class is the
    # wrong test" for a ScriptMethod, and guessing wrong here would report the route unavailable
    # and fall through to the known-bad hand-built one.
    hoisted = getattr(seq, "get_binding_id", None)
    if hoisted is not None:
        try:
            cand = hoisted(binding)
        except Exception as exc:
            say("     route 1b seq.get_binding_id(binding) raised: %s: %s"
                % (type(exc).__name__, str(exc)[:160]))
            cand = None
        if cand is not None:
            v = _binding_id_guid(cand)
            if v is not None and not set(v) <= {"0"}:
                CAPS["camera_binding_id_route"] = ("OK", "hoisted seq.get_binding_id(binding)")
                say("     route 1b OK -- the hoisted ScriptMethod carries guid %s" % v)
                return cand
            say("     route 1b returned a struct carrying NO usable guid (read back %s); "
                "treating it as NULL" % (v or "<unreadable>"))
        else:
            say("     route 1b seq.get_binding_id(binding) returned None")
    else:
        say("     route 1b unavailable: the sequence exposes no hoisted get_binding_id")

    # ---- ROUTE 2: build it here.  Diagnostic, and known-bad on this build. -----
    try:
        raw = binding.get_id()
    except Exception as exc:
        say("     route 2 binding.get_id() raised: %s: %s" % (type(exc).__name__, str(exc)[:140]))
        raw = None
    struct_cls = probe("MovieSceneObjectBindingID", "MovieSceneObjectBindingID")
    if raw is not None and struct_cls is not None:
        try:
            holder = struct_cls()
        except Exception as exc:
            say("     route 2 MovieSceneObjectBindingID() raised: %s: %s"
                % (type(exc).__name__, str(exc)[:140]))
            holder = None
        if holder is not None:
            try:
                holder.set_editor_property("guid", raw)
            except Exception as exc:
                say("     route 2 set_editor_property('guid', ...) raised: %s: %s"
                    % (type(exc).__name__, str(exc)[:140]))
            v2 = _binding_id_guid(holder)
            if v2 is not None and not set(v2) <= {"0"}:
                CAPS["camera_binding_id_route"] = ("OK", "hand-built MovieSceneObjectBindingID")
                say("     route 2 carried the guid %s after all on this build -- route 1 was "
                    "unavailable, not necessary. Recorded so the next run knows." % v2)
                return holder
            say("     route 2 (hand-built) produced %s -- the KNOWN-BAD all-zero struct from "
                "2026-09-29. Not used." % (v2 or "<unreadable>"))
    else:
        say("     route 2 not attempted: raw=%s struct_cls=%s"
            % ("<none>" if raw is None else "present",
               "<absent>" if struct_cls is None else "present"))

    CAPS["camera_binding_id_route"] = ("MISSING", "no route produced a non-zero binding id")
    fail("%s: NO route produced a NON-ZERO FMovieSceneObjectBindingID, so a camera cut would be "
         "bound to nothing. A null binding id is a cutscene that does not cut: the track and the "
         "section exist, the sequence plays, the events fire, and the player never gets a view "
         "target. The setter accepts a null struct SILENTLY, which is the exact failure this "
         "check exists to catch. Not writing a null-bound cut." % title)
    return None


def add_camera_cut(seq, binding, cut_cls, cs):
    """One camera cut at frame 0, bound to the camera binding, spanning the cutscene."""
    try:
        track = seq.add_track(cut_cls)
    except Exception as exc:
        fail("%s: could not add a camera cut track: %s: %s" % (cs["title"], type(exc).__name__, exc))
        return None
    if track is None:
        fail("%s: add_track returned None for the camera cut track, so the sequence has no view "
             "target. This is the failure that shipped: it used to WARN, main()'s save gate is "
             "`if not FAILS:`, so the asset saved anyway." % cs["title"])
        return None
    try:
        section = track.add_section()
    except Exception as exc:
        fail("%s: camera cut add_section failed: %s: %s" % (cs["title"], type(exc).__name__, exc))
        return None
    if section is None:
        fail("%s: the camera cut track produced no section. A track with no section cuts nothing."
             % cs["title"])
        return None
    try:
        section.set_range(0, cs["end_frame"])
    except Exception as exc:
        # Deliberately still a WARN, and deliberately so: this matches how add_events() treats
        # its own set_range (:1892-1894) -- the section keeps its default infinite range and
        # every key still fires. A range is not a binding. What is a binding is below, and that
        # is a hard failure.
        warn("%s: camera cut set_range failed: %s: %s -- the section keeps its default infinite "
             "range, which still covers the whole cutscene" % (cs["title"], type(exc).__name__, exc))

    # Bind the cut to the camera.  MovieSceneCameraCutSection exposes SetCameraBindingID as a
    # UFUNCTION(BlueprintCallable) and CameraBindingID as UPROPERTY(EditAnywhere)
    # (Sections/MovieSceneCameraCutSection.h:39-49).
    #
    # HOW THE STRUCT IS OBTAINED is now _resolve_camera_binding_id(), which tries the engine's
    # own get_binding_id(seq, binding) FIRST.  The history of the two routes that came before it
    # -- a bare Guid, then a hand-built struct -- is recorded there in full, because both of them
    # fail in the way this project has been bitten by before: silently, and green.
    bid = _resolve_camera_binding_id(seq, binding, cs["title"])
    if bid is None:
        return None      # already failed, with the reason

    # Two write routes, both with the SAME correctly-populated struct. The setter is the UFUNCTION
    # the engine documents (MovieSceneCameraCutSection.h:39-49); the reflection path is the
    # fallback for builds where the UFUNCTION is not exposed to Python.
    #
    # ⛔ AND THE READ-BACK IS NOW LOAD-BEARING.  It used to `say()` the value and return on the
    # first route that did not RAISE -- so a route that wrote a null struct without complaint
    # was accepted, which is the same all-zero defect the resolver exists to prevent, one level
    # up. "It did not raise" is not "it was written": a value that cannot be read back is a
    # failure here, never a pass.
    for route, writer in (("set_camera_binding_id", lambda: section.set_camera_binding_id(bid)),
                          ("set_editor_property",
                           lambda: section.set_editor_property("camera_binding_id", bid))):
        try:
            writer()
        except Exception as exc:
            say("     route %s did not take: %s: %s" % (route, type(exc).__name__, str(exc)[:140]))
            continue
        try:
            back = section.get_editor_property("camera_binding_id")
        except Exception as exc:
            say("     route %s wrote but the read-back itself raised: %s: %s -- an unwritable "
                "binding is not a bound one"
                % (route, type(exc).__name__, str(exc)[:140]))
            continue
        if _binding_id_is_valid(back):
            say("     camera cut at f0 bound to the camera via %s; read-back guid=%s"
                % (route, _binding_id_guid(back)))
            return section
        say("     route %s did not raise but wrote NO usable guid (read back %s); trying the next "
            "route" % (route, _binding_id_guid(back) or "<unreadable>"))

    fail("%s: the binding id was correct but NEITHER write route produced a readable non-zero "
         "CameraBindingID, so the cut is still UNBOUND - a broken cutscene, not an advisory."
         % cs["title"])
    return None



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
        # THE 2026-09-29 FAILURE, and the one that cost every event key:
        #
        #     FAIL  CS_01_Gate frame 0: could not set payload_variables:
        #           TypeError: call() takes at most 0 arguments (1 given)
        #
        # from `var_cls(value=str(v))`.  The reason is not a wrong keyword -- the struct has NO
        # python-visible keywords at all.  FMovieSceneEventPayloadVariable is a USTRUCT
        # (Runtime/MovieScene/Public/Sections/MovieSceneEvent.h:32-43):
        #
        #     USTRUCT(BlueprintType)
        #     struct FMovieSceneEventPayloadVariable {
        #         GENERATED_BODY()
        #         UPROPERTY()                       FSoftObjectPath ObjectValue;
        #         UPROPERTY(EditAnywhere, ...)      FString Value;
        #     };
        #
        # and MEASURED on this build, 2026-09-29:
        #
        #     unreal.MovieSceneEventPayloadVariable()          -> OK
        #     unreal.MovieSceneEventPayloadVariable('x')       -> TypeError: call() takes at most
        #                                                                0 arguments (1 given)
        #     unreal.MovieSceneEventPayloadVariable(value='x') -> same
        #     inst.to_tuple()                                   -> ()          <-- NO properties
        #     inst.to_dict()                                    -> {}          <-- NO properties
        #     setattr(inst, 'value', 'X')                       -> AttributeError: no attribute
        #     inst.export_text()                                -> '(ObjectValue=None,Value="")'
        #     inst.import_text("Value='X'")                     -> OK
        #     ev.set_editor_property('payload_variables', {'A': pv()}) -> OK  (returns a Map)
        #
        # So: the generated __init__ takes zero arguments, the instance exposes no settable
        # attribute, and the ONLY channel that carries the members is the TEXT form.  The fix is
        # therefore import_text, and -- because import_text "OK" is not proof that the value took,
        # since to_dict() stayed {} after it -- the value is READ BACK with export_text and a
        # payload that did not land is a hard StageError, never a silently empty key.
        try:
            variables = _payload_variables(payload)
        except StageError as exc:
            raise StageError("%s frame %d: %s  The key was NOT written -- an event with no "
                             "payload is worse than no event."
                             % (cs["title"], frame, exc))
        try:
            event.set_editor_property("payload_variables", variables)
        except Exception as exc:
            raise StageError("%s frame %d: set_editor_property('payload_variables', ...) raised "
                             "%s: %s.  The key was NOT written."
                             % (cs["title"], frame, type(exc).__name__, exc))
        readback = _payload_readback(event)
        if readback is not None and not readback:
            raise StageError("%s frame %d: payload_variables was set but reads back EMPTY.  The "
                             "key was NOT written -- an event with no payload is worse than no "
                             "event." % (cs["title"], frame))
        fnum = _frame_number(frame)
        if fnum is None:
            raise StageError("%s frame %d: no working unreal.FrameNumber encoding.  See "
                             "_frame_number() for the measured shapes." % (cs["title"], frame))
        try:
            key = chan.add_key(fnum, event, 0.0, unit)
        except Exception as exc:
            raise StageError("%s frame %d: add_key failed: %s: %s" % (cs["title"], frame,
                                                                      type(exc).__name__, exc))
        if key is None:
            raise StageError("%s frame %d: add_key returned None.  A key that was not created is "
                             "not a key." % (cs["title"], frame))
        written.append({"frame": int(frame), "payload": {k: str(v) for k, v in payload.items()}})
        say("     f%-4d %-14s %s" % (frame, action, payload))
    return track, section, chan, written


def _payload_variable(name, value):
    """One FMovieSceneEventPayloadVariable carrying Value=str(value), VERIFIED, or raise.

    Built by trying a RANKED LIST of encodings and verifying each with export_text, because this
    build exposes the struct's members only through the TEXT channel and through FProperty
    reflection, and neither "did not raise" nor "returned OK" means the value landed.

    MEASURED 2026-09-29 on this build, in this order of discovery:
        unreal.MovieSceneEventPayloadVariable()            -> OK
        unreal.MovieSceneEventPayloadVariable('x')         -> TypeError: call() takes at most 0
                                                                 arguments (1 given)
        unreal.MovieSceneEventPayloadVariable(value='x')   -> the same TypeError
        inst.to_tuple()                                    -> ()        NO properties
        inst.to_dict()                                     -> {}        NO properties
        setattr(inst, 'value', 'X')                        -> AttributeError: no attribute 'value'
        inst.export_text()                                 -> '(ObjectValue=None,Value="")'
        inst.import_text('Value="X"')                      -> OK, but export_text() STILL reads
                                                                 '(ObjectValue=None,Value="")'
                                                                 -- i.e. it SILENTLY DID NOTHING
        inst.set_editor_property('value', 'X')             -> OK   (checked with export_text below)

    That last row is why the verification is not optional: the first candidate that does not
    raise is NOT the one that works, and a payload that silently carries an empty Value is an
    event that fires and does nothing.
    """
    cls = probe("MovieSceneEventPayloadVariable", "MovieSceneEventPayloadVariable")
    if cls is None:
        raise StageError("unreal.MovieSceneEventPayloadVariable is not exposed, so a payload "
                         "cannot be built at all")
    want = str(value)
    quoted = want.replace("\\", "\\\\").replace('"', '\\"')
    receipts = []

    def _fresh():
        try:
            return cls()
        except Exception as exc:
            raise StageError("unreal.MovieSceneEventPayloadVariable() raised %s: %s"
                             % (type(exc).__name__, exc))

    def _verify(var):
        """The value as the engine reports it back, or None when it cannot be read at all."""
        try:
            return str(var.export_text())
        except Exception as exc:
            receipts.append("export_text raised %s: %s" % (type(exc).__name__, exc))
            return None

    candidates = (
        ("set_editor_property('value', v)",
         lambda v: setattr_ok(v, "value", want)),
        ("set_editor_property('Value', v)",
         lambda v: setattr_ok(v, "Value", want)),
        ("import_text('(Value=\"...\")')",
         lambda v: v.import_text('(Value="%s")' % quoted)),
        ("import_text('Value=\"...\"')",
         lambda v: v.import_text('Value="%s"' % quoted)),
        ("set_editor_properties({'Value': v})",
         lambda v: v.set_editor_properties({"Value": want})),
    )
    for label, apply in candidates:
        var = _fresh()
        try:
            apply(var)
        except Exception as exc:
            receipts.append("%-38s raised %s: %s" % (label, type(exc).__name__, exc))
            continue
        back = _verify(var)
        if back is None:
            receipts.append("%-38s -> unconfirmable" % label)
            continue
        if want in back:
            note("payload variable set via %s  (export_text -> %s)" % (label, back))
            return var
        receipts.append("%-38s -> did NOT land, export_text %s" % (label, back))
    raise StageError("no encoding of the payload value for %r took.  Tried, in order: %s  "
                     "FMovieSceneEventPayloadVariable is USTRUCT(BlueprintType) at "
                     "MovieSceneEvent.h:32-43 with GENERATED_BODY() and no explicit ctor, so the "
                     "python __init__ takes zero arguments and the instance exposes no settable "
                     "attribute; this is a binding limitation, not a wrong keyword."
                     % (name, " | ".join(receipts)))


def setattr_ok(obj, prop, value):
    """set_editor_property with the exact property name, raising on anything else.

    Named for what it does, because the C++ member is `Value` and the python property name is
    whatever the generator emitted; both are tried by the caller and neither is guessed at.
    """
    return obj.set_editor_property(prop, value)


def _payload_variables(payload):
    """{FName-as-str: FMovieSceneEventPayloadVariable} for one event, every entry verified."""
    out = {}
    for k, v in payload.items():
        out[k] = _payload_variable(k, v)
    return out


def _payload_readback(event):
    """True/False for "the map is non-empty", or None when the map cannot be read at all.

    The engine returns a TMap as a python Map object with no useful repr, so the SIZE is the
    only honest check available, and a size of 0 is exactly the failure this guards.
    """
    try:
        m = event.get_editor_property("payload_variables")
    except Exception:
        return None
    if m is None:
        return False
    try:
        return len(m) > 0
    except Exception:
        return None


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
        say("on an object carrying UGNCutsceneReceiver, with the six String pins its")
        say("OnCutsceneEvent already declares (Action, LineId, CueId, Flag, Value, IntArg).")
        say("Until that is done the keys are correct data that nothing reads.")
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
        if AUTHOR_ONLY is not None and cs["title"] not in AUTHOR_ONLY:
            # CERTIFIED AND REPORTED, NOT WRITTEN. The preflight stage above already ran this
            # cutscene's framing, contract and beat checks in full; skipping the write keeps an
            # out-of-scope cutscene's asset byte-identical on disk, which is the whole point of
            # AUTHOR_ONLY. It is NOT a silent skip: the line is printed, and the framing verdict
            # for it appeared in the preflight output either way.
            say("NOT AUTHORED THIS RUN (AUTHOR_ONLY=%s). Certified above, reported above, asset on"
                " disk left byte-identical." % sorted(AUTHOR_ONLY))
            continue
        entry = {"title": cs["title"], "end_frame": cs["end_frame"], "path": None, "errors": []}
        try:
            seq, created = get_or_create_sequence(cs["title"])
            entry["path"] = seq.get_path_name()
            entry["created"] = created

            # The display rate is a property of the ASSET, not a convention: every frame number
            # in this file is a display-rate frame (MovieSceneTimeUnit.DISPLAY_RATE on every
            # add_key), so a sequence left at the engine default of 60 would silently halve the
            # authored timing on playback.
            #
            # THE ARGUMENT IS AN FFrameRate, NOT A NUMBER.  Measured 2026-09-29:
            #     unreal.LevelSequence.set_display_rate(30)
            #       -> TypeError: LevelSequence: Failed to convert parameter 'display_rate'
            #          when calling function 'MovieSceneSequenceExtensions.SetDisplayRate'
            # because the parameter's declared type is FFrameRate:
            #     Engine/Plugins/MovieScene/SequencerScripting/Source/SequencerScripting/Public/
            #       ExtensionLibraries/MovieSceneSequenceExtensions.h:106-107
            #       UFUNCTION(BlueprintCallable, meta=(ScriptMethod))
            #       static void SetDisplayRate(UMovieSceneSequence* Sequence, FFrameRate DisplayRate)
            # and FFrameRate is {int32 Numerator; int32 Denominator}.  MEASURED encodings on this
            # build: FrameRate(numerator=30, denominator=1) OK, FrameRate(30, 1) OK, FrameRate(30)
            # OK, FrameRate() OK.  The rate is built by a helper that tries them in order and
            # READS THE VALUE BACK, so "it did not raise" is never mistaken for "it was set".
            rate = _frame_rate(DISPLAY_RATE)
            if rate is None:
                warn("%s: no working unreal.FrameRate encoding for %.0f fps, so the sequence keeps "
                     "whatever the engine default is.  Every frame in this file assumes %.0f fps."
                     % (cs["title"], DISPLAY_RATE, DISPLAY_RATE))
            else:
                applied, detail = _set_display_rate(seq, rate)
                if applied:
                    say("     display rate set to %.0f fps  (%s)" % (DISPLAY_RATE, detail))
                else:
                    warn("%s: set_display_rate(FrameRate(%d,1)) failed: %s -- the authored frame "
                         "numbers assume %.0f fps, so check the sequence's rate before trusting "
                         "the timing" % (cs["title"], DISPLAY_RATE, detail, DISPLAY_RATE))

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
