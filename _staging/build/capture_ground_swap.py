# -*- coding: utf-8 -*-
r"""
capture_eyes_gate.py  --  the deterministic eyes gate for Night with Grandpa, UE 5.8.3.

AGENTS.md 2.6 requires every geometry/material iteration to end with a verdict on an actual
render, judged from the image.  That gate has failed three sessions running, in three different
ways, and each failure burned a wave.  This script is the fix: ONE deterministic, re-runnable
capture harness that removes all three confounds before any agent is allowed to look at a pixel.

    THE THREE CONFOUNDS IT KILLS
      1. EXPOSURE.  CaptureViewport renders ONE frame before auto-exposure converges, so a dark
         scene reads as near-pure black.  Already measured in Research/CAPTURE_EXPOSURE_ARTIFACT.md
         (mean_lum 3-50 on ~140 shots vs 120-153 on the gate shots).  THIS SCRIPT: takes
         SETTLE_FRAMES captures of a motionless camera, computes Rec.601 luminance of EVERY one,
         keeps only the LAST, and prints the whole ramp.  A ramp that is still climbing is
         reported as EXPOSURE-NOT-SETTLED and FAILS the run -- because a verdict on an unsettled
         frame is the exact failure being eliminated.  A settled frame whose mean luminance is
         below NEAR_BLACK_MEAN is reported as NEAR-BLACK-CHECK-FRAME and also FAILS, per
         docs/topic/tooling-contracts.md section 5: "an odd capture is a camera bug until proven
         otherwise".  A black frame therefore cannot be reported as a dark scene.

      2. TEMPORAL RECONSTRUCTION.  The project runs r.AntiAliasingMethod=4 (TSR) with
         r.TemporalAA.Upsampling=True and r.NGX.DLSS.Enable=1.  Every captured frame is a
         temporal reconstruction with NO history -- one frame into a filter that expects many.  One
         lane measured a regular lattice that reads exactly like a checkerboard placeholder; a
         competing lane proved the material graphs were clean.  NEITHER VERDICT IS TRUSTWORTHY
         UNTIL THIS IS NEUTRALISED.  THIS SCRIPT: reads the method, applies a documented non-temporal
         set for the duration of the capture, READS EVERY VALUE BACK, and fails loudly if a cvar
         refused the set.  A silent no-op here is the whole trap, so it is never allowed to be
         silent.

      3. PER-ACTOR vs PER-MATERIAL.  The checkerboard appears on some actors and not others in the
         same level at the same instant, so the cause is not a whole-material-graph problem.
         THIS SCRIPT: resolves the per-actor material identity itself, from inside the editor, and
         writes it into the sidecar.  The MCP object bridge CANNOT do this -- ObjectTools
         .get_properties returns null for every object-REFERENCE value -- but `unreal` can.  See
         OBJECT REFERENCES below.

RUN LOCATION
    DRY (safe default), standalone python, imports NO `unreal`, writes NOTHING:
        E:\GNight\.tools\mp-venv\Scripts\python.exe ^
            E:\GNight\_staging\build\capture_eyes_gate.py
    REAL, inside the editor:
        UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject ^
            -ExecutePythonScript=E:/GNight/_staging/build/capture_eyes_gate.py

    *** MODE IS A CONSTANT, NOT A FLAG. ***  `-ExecutePythonScript=` forwards NEITHER argv NOR the
    environment block into the script, so a trailing `--real` and a GN_EYES_MODE=REAL env var both
    silently do nothing.  ingest_level_materials.py learned that the hard way.  --dry-run/--real
    are still accepted, but only for the STANDALONE interpreter, where argv is real.

WRITES -- REAL mode only, and only these:
        E:\GNight\Saved\shots\gate_<level>_<NN>_<slug>.png          the artifact
        E:\GNight\Saved\shots\gate_<level>_<NN>_<slug>.txt          the sidecar (see SIDECAR FIELDS)
        E:\GNight\_staging\build\capture_eyes_gate_ledger.json       the results ledger
    Never: Config/, any .uasset, any .umap, any Source/ file.  The only cvar writes are
    `r.AntiAliasingMethod` etc. via the console, and every one is restored before the script exits.

===========================================================================================
ENGINE FACTS.  Every line was read out of C:\Users\Ignat\UE5.8\UE_5.8 on this machine, this
session.  Nothing is assumed.  `unreal.TextureSourceColorSpace`, `MovieSceneCinematicCameraTrack`
and `AReverbZone` were all proven absent in 5.8.3 this session, so existence is PROBED, never
assumed, and a missing symbol is a report line rather than a traceback.
===========================================================================================

  1. THE LOG BRIDGE.  These three ARE registered, in one method table, and `log` is explicitly
     documented as writing to the LogPython category -- which is what lands every say() line in
     Saved\Logs\NightWithGrandpa.log:
       PythonScriptPlugin/Source/PythonScriptPlugin/Private/PyCore.cpp:2066
           { "log", PyCFunctionCast(&Log), METH_VARARGS,
             "log(arg: Any) -> None -- log the given argument as information in the LogPython
              category" }
       PyCore.cpp:2067  "log_warning" ... in the LogPython ca[tegory]
       PyCore.cpp:2068  "log_error"    ... in the LogPython ca[tegory]

  2. THE CONSOLE BRIDGE.  The class is python-named `unreal.SystemLibrary` by its ScriptName meta,
     NOT by its C++ name:
       Runtime/Engine/Classes/Kismet/KismetSystemLibrary.h:101-102
           UCLASS(meta=(ScriptName="SystemLibrary"), MinimalAPI)
           class UKismetSystemLibrary : public UBlueprintFunctionLibrary
     and the cvar surface is:
       KismetSystemLibrary.h:604  static ENGINE_API void ExecuteConsoleCommand(
                                     const UObject* WorldContextObject, const FString& Command,
                                     class APlayerController* SpecificPlayer = NULL);
       KismetSystemLibrary.h:613  static ENGINE_API FString GetConsoleVariableStringValue(const FString&)
       KismetSystemLibrary.h:622  static ENGINE_API float  GetConsoleVariableFloatValue(const FString&)
       KismetSystemLibrary.h:631  static ENGINE_API int32  GetConsoleVariableIntValue(const FString&)
       KismetSystemLibrary.h:640  static ENGINE_API bool   GetConsoleVariableBoolValue(const FString&)
       KismetSystemLibrary.h:215  static ENGINE_API FString GetEngineVersion();
     So: cvars ARE readable AND writable from inside the editor.  This is why the manual ini edit
     is the FALLBACK and not the only path.  fix_navmesh.py:168-170 records the arity trap:
     execute_console_command(None, cmd, True) fails with "Cannot nativize 'bool' as
     'SpecificPlayer'".  Pass (world, cmd) or (world, cmd, None).  verify_loop.py:252 uses the
     three-arg form with an explicit None, so both are attempted here.

  3. EDITOR SUBSYSTEMS.  All three exist and are MinimalAPI + script-exposed:
       Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:48   UCLASS(MinimalAPI)
       Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:166  UNREALED_API TArray<AActor*> GetAllLevelActors();
       Editor/UnrealEd/Public/Subsystems/UnrealEditorSubsystem.h:16  UCLASS(MinimalAPI)
       Editor/UnrealEd/Public/Subsystems/UnrealEditorSubsystem.h:49  UNREALED_API UWorld* GetEditorWorld();
       Editor/LevelEditor/Public/LevelEditorSubsystem.h:37           UCLASS(MinimalAPI)
       Editor/LevelEditor/Public/LevelEditorSubsystem.h:167          UE_API bool LoadLevel(const FString& AssetPath);
     Fetched with unreal.get_editor_subsystem(...), which is the 5.2+ spelling -- the old
     "create an instance" route is explicitly deprecated and names this function in the message:
       PythonScriptPlugin/Source/PythonScriptPlugin/Private/PyUtil.cpp:805-808
     NOTE THE FILE PATH: LevelEditorSubsystem.h is at Editor/LevelEditor/Public/, NOT under
     Editor/UnrealEd/Public/Subsystems/.  A search of the wrong directory finds nothing and reads as
     "the subsystem does not exist".

  4. OBJECT REFERENCES -- THE ANSWER TO THE `get_properties` TRAP.
     ObjectTools.get_properties returns null for every object-REFERENCE value through the MCP
     bridge (Research/eyes_tower_home_2026-09-29.md:161-171: StaticMesh, overrideMaterials,
     overlayMaterial and 7 others all null, while non-object values resolved normally).  That is a
     defect of the MCP serialisation layer, NOT of the engine, and it is why the per-actor slot
     question was unanswerable through MCP.  From INSIDE the editor, `unreal` serialises the same
     references perfectly:
       PythonScriptPlugin/.../PyWrapperObject.cpp:1132   { "get_editor_property", ... }
       PythonScriptPlugin/.../PyWrapperObject.cpp:1128   { "get_path_name", METH_NOARGS, ... }
       PythonScriptPlugin/.../PyWrapperObject.cpp:1125   { "get_name", METH_NOARGS, ... }
       Runtime/Engine/Classes/Components/MeshComponent.h:118
           ENGINE_API virtual int32 GetNumMaterials() const override;
       Runtime/Engine/Classes/Components/MeshComponent.h:119
           ENGINE_API virtual UMaterialInterface* GetMaterial(int32 ElementIndex) const override;
     => actor -> get_components -> component.get_editor_property("static_mesh") ->
        component.get_material(i) -> get_path_name() is the whole chain, and it works.
     There is ALSO a typed MCP route that would have worked: StaticMeshTools.get_material_slots
     takes a `mesh` and returns the slots as its declared output.  It was not used here because the
     harness is already inside the editor and `unreal` gives it the actor->component hop that the
     MCP toolsets do not expose.  Recorded so the next lane does not spend a wave rediscovering it.

  5. THE TEMPORAL TEST.  This is the engine's own definition, not a heuristic:
       Runtime/Engine/Public/SceneUtils.h:44-54
           enum EAntiAliasingMethod : int {
             AAM_None = 0, AAM_FXAA = 1, AAM_TemporalAA = 2,
             AAM_MSAA = 3, AAM_TSR = 4, AAM_SMAA = 5, AAM_MAX };
       Runtime/Engine/Public/SceneUtils.h:56-60
           inline bool IsTemporalAccumulationBasedMethod(EAntiAliasingMethod M)
           {   return M == AAM_TemporalAA || M == AAM_TSR; }
     => a frame is a temporal reconstruction iff r.AntiAliasingMethod is 2 or 4.  This script uses
        exactly that predicate, so the warning it prints is not an opinion.

  6. THE PROJECT'S OWN AA/DLSS STATE, measured on disk, not remembered:
       Config\DefaultEngine.ini:261   r.DefaultFeature.AutoExposure=True
       Config\DefaultEngine.ini:269   r.TemporalAA.Upsampling=True
       Config\DefaultEngine.ini:270   r.AntiAliasingMethod=4        (and AGAIN at :391 -- the key
                                       is written twice, which is legal ini but means an edit must
                                       change BOTH lines or the second one wins)
       Config\DefaultEngine.ini:274   r.ScreenPercentage.Default=100.000000
       Config\DefaultEngine.ini:485   r.NGX.DLSS.Enable=1            <- the DLSS master switch, and
                                       the single most important line for the temporal confound
       Config\DefaultEngine.ini:584-586
           [/Script/DLSS.DLSSSettings]
           bEnableDLSSInEditorViewports=True
           bEnableDLSSInPlayInEditorViewports=True
       Config\DefaultScalability.ini:658-662  [AntiAliasingQuality@3] r.TSR.History.ScreenPercentage=200
     CORRECTION to a common claim: r.TSR.History.ScreenPercentage=200 is NOT in DefaultEngine.ini.
     It is DefaultScalability.ini:662 under the [AntiAliasingQuality@3] tier, so it only applies
     when that quality level is active.  The values that ARE unconditional are
     DefaultEngine.ini:270 and :485.
     The cvar names themselves are registered by the project plugin, not the engine:
       E:\GNight\Plugins\DLSS\Source\DLSS\Private\DLSSUpscaler.cpp:41   TEXT("r.NGX.DLSS.Enable"), 0,
       E:\GNight\Plugins\DLSS\Source\DLSS\Private\DLSSUpscaler.cpp:49   TEXT("r.NGX.DLSS.Preset"),
       E:\GNight\Plugins\DLSS\Source\DLSS\Private\DLSSUpscaler.cpp:1259  FindConsoleVariable(TEXT("r.TemporalAA.Upscaler"))

  7. CVAR PRIORITY -- WHY READ-BACK IS MANDATORY.  r.AntiAliasingMethod and r.ScreenPercentage are
     set by the project setting (ECVF_SetByProjectSetting), so a console set can be REJECTED as
     lower-priority and silently ignored.  DefaultEngine.ini:150-162 records exactly this shape for
     a sibling cvar: "Set CVar [[r.Lumen.HardwareRayTracing.HitLighting.LightingMode:0]]" with
     "'SetByGameSetting'".  A rejected set returns no error, which is indistinguishable from
     success unless the value is read back.  THEREFORE every set in this script is followed by a
     read-back, and a set that did not take is a FAILURE, not a warning.  When that happens the
     script prints the exact ini lines the operator must edit by hand and refuses to call the
     capture trustworthy.  It will not emit a temporal frame and call it art.

===========================================================================================
MCP CONTRACTS HANDLED HERE.  Each one cost a session.  Full list and log citations:
docs/topic/tooling-contracts.md sections 1-5.
===========================================================================================
  A. `CaptureViewport` REQUIRES all SIX `annotations` keys.  A partial object fails the schema with
     'Function "CaptureViewport", input param "annotations" needs a default value', and the frame
     that comes back is NOT the frame that was asked for.  ANNOTATIONS below sends all six, with
     values chosen to draw nothing.
  B. `classFilter` must be a UCLASS refPath -- {"refPath": "/Script/Engine.StaticMeshActor"} -- not
     an actor.  An actor refPath returns "... is not valid Class for property 'ClassFilter'".
  C. The payload is `returnValue.image.data`.  `returnValue.image` is a DICT, so len() on it is 2,
     which is exactly what an empty capture looks like.  _image_bytes() asserts the type and
     reports the length IN CHARACTERS, never the content.
  D. `returnValue` arrives as an EITHER an object or a JSON string depending on the transport
     (Saved/shots/shot.ps1:19-21 hit this: "returnValue is ALREADY an object here - re-parsing
     stringifies it as @{...} and throws").  _parse_return() accepts both and says which it got.
  E. The MCP endpoint answers with text/event-stream, so the JSON sits on a `data:` line.
  F. Requests must NOT go through a proxy on this machine (`-NoProxy` in the PowerShell wrapper,
     _staging/unreal_mcp_lib.ps1:2-19).  The opener here is built with an empty ProxyHandler so
     the loopback address cannot be intercepted.
  G. BASE64 NEVER LEAVES THIS PROCESS.  It is decoded to bytes and dropped immediately; it is never
     stored in the result dict, never printed, and never written to the ledger.  _scrub() truncates
     any oversized diagnostic string as a second line of defence.
  H. set_actor_transform treats OMITTED fields as IDENTITY and once zeroed 27 actors
     (docs/topic/tooling-contracts.md 2.1).  This script NEVER calls it.  It only ever calls
     SetCameraTransform, and it READS BACK with GetCameraTransform before every capture, because a
     camera aimed away from the subject is indistinguishable from a dark subject and has been
     mistaken for one before (docs/topic/tooling-contracts.md section 5).

SIDECAR FIELDS -- emitted per shot, in this order, so a verdict is never read off an image alone:
    shot, gate_id, order (n of m), level, level_package, engine_version, captured_utc
    camera_location_cm, camera_rotation_deg, camera_fov, camera_readback_ok, camera_readback_delta_cm
    exposure_settle_frames, exposure_mean_lum_series, exposure_settled, exposure_settle_delta
    lum_mean, lum_min, lum_max, lum_p05, lum_p95, lum_frac_clipped, png_w, png_h, png_bytes
    frame_verdict  (OK / EXPOSURE-NOT-SETTLED / NEAR-BLACK-CHECK-FRAME / LIKELY-CAMERA-ERROR)
    temporal_active, temporal_method, temporal_neutralised, temporal_set_results
    cvar_in_force (every cvar read, with the value actually seen)
    actors_in_frame (n) and the roster
    material_census (per-actor, resolved via `unreal` -- NOT via the MCP object bridge)
    mcp_contracts_applied
    warnings, failures
"""

import argparse
import base64
import json
import os
import re
import struct
import sys
import threading
import time
import traceback
import types
import zlib

# The report quotes ASCII engine identifiers.  The default Windows stdout is cp1252 and raises
# UnicodeEncodeError on the first non-ASCII character, which would abort the run and hide
# everything after it.  Fail soft instead.  (ingest_level_materials.py does the same.)
for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ============================================================================================
# MODE -- "DRY" (default, writes nothing, imports no `unreal`) or "REAL".  Flip this ONE word.
#
# Why a constant and not a flag: -ExecutePythonScript= forwards neither argv nor the environment
# into this process, so a flag-only script runs its dry path inside the editor and looks like it
# did nothing.  Same reasoning as setup_cloak_cloth.py:28-32 and author_audio_zones.py:29-34.
# ============================================================================================
MODE = "REAL"


# ---------------------------------------------------------------------------
# 1.  PATHS
# ---------------------------------------------------------------------------

PROJECT = r"E:\GNight"
UPROJECT = os.path.join(PROJECT, "NightWithGrandpa.uproject")
SHOTS_DIR = os.path.join(PROJECT, "Saved", "shots")
SLUG_PREFIX = "metalswap_"
LEDGER_JSON = os.path.join(PROJECT, "_staging", "build", "capture_ground_swap_ledger.json")
CONFIG_INI = os.path.join(PROJECT, "Config", "DefaultEngine.ini")
PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"

# The MCP endpoint the editor's plugin serves.  Same address as _staging/unreal_mcp_lib.ps1:2.
MCP_BASE = "http://127.0.0.1:8000/mcp"
MCP_PROTOCOL_VERSION = "2025-06-18"
TOOLSET_APP = "EditorToolset.EditorAppToolset"

# --- capture determinism -------------------------------------------------------------------
SETTLE_FRAMES = 6          # captures per shot; only the LAST is kept as the artifact
SETTLE_GAP_S = 0.7         # seconds between settle captures (CaptureViewport costs ~1 s each)
SETTLE_EPS_LUM = 2.0       # mean-lum difference below which exposure counts as converged
NEAR_BLACK_MEAN = 8.0      # settled mean luminance at or below this = a camera bug, not a dark scene
MCP_TIMEOUT_S = 120        # a fresh MCP handshake plus a 1.4 MB capture
MCP_REACH_ATTEMPTS = 10
MCP_REACH_GAP_S = 3.0
GATE_MAX_FRAMES = 60000    # watchdog on the tick pump only; ~16 min at 60 fps, never a call timeout
# The watchdog no longer ABANDONS the run.  When it expires it grants this many further ticks and
# lets the in-flight request resolve, because ending a tick-pump run with a request live is the
# 29.09 crash (see the MCP CLIENT banner).  7200 frames = MCP_TIMEOUT_S at 60 fps, i.e. exactly as
# long as the socket itself is willing to wait: past this the socket has given up, not the watchdog.
GATE_GRACE_FRAMES = 7200
# A BACKSTOP, not a wait.  retire() is only ever reached with the worker idle, where the join
# returns in microseconds, so anything approaching this number means the worker misbehaved -- and
# retire() reports that as a failure rather than sitting here.
WORKER_JOIN_TIMEOUT_S = 2.0

# --- temporal neutralisation -----------------------------------------------------------------
# AAM_FXAA = 1 is the first value in EAntiAliasingMethod that IsTemporalAccumulationBasedMethod()
# rejects (SceneUtils.h:47, :56-60), so it is the cheapest single-frame, history-free method.
AA_NEUTRAL = 1
CVARS_TO_READ = (
    "r.AntiAliasingMethod",
    "r.TemporalAA.Upsampling",
    "r.TemporalAA.Upscaler",
    "r.TSR.History.ScreenPercentage",
    "r.NGX.DLSS.Enable",
    "r.NGX.DLSS.Preset",
    "r.ScreenPercentage.Default",
    "r.DefaultFeature.AutoExposure",
    "r.DefaultFeature.AutoExposure.Method",
    "r.DefaultFeature.AntiAliasing",
    "r.MSAACount",
    "r.CustomDepthTemporalAAJitter",
)
# (cvar, value to set, why, ini line to edit if the set is rejected)
NEUTRAL_SET = (
    ("r.AntiAliasingMethod", str(AA_NEUTRAL),
     "AAM_FXAA=1: the first history-free method (SceneUtils.h:47, :56-60)",
     "Config\\DefaultEngine.ini:270 AND :391 -- both lines, they are written twice"),
    ("r.TemporalAA.Upsampling", "0",
     "stop the temporal upsampler from claiming the frame",
     "Config\\DefaultEngine.ini:269"),
    ("r.NGX.DLSS.Enable", "0",
     "DLSS-SR is a neural temporal reconstruction; off for the gate",
     "Config\\DefaultEngine.ini:485"),
    ("r.TSR.History.ScreenPercentage", "100",
     "TSR history at 1:1 instead of the 2x the top quality tier asks for",
     "Config\\DefaultScalability.ini:662 (tier [AntiAliasingQuality@3])"),
    ("r.ScreenPercentage.Default", "100",
     "no render-scale resample in front of the material",
     "Config\\DefaultEngine.ini:274"),
)

# --- MCP capture contract (trap A and B) -----------------------------------------------------
# ALL SIX keys are mandatory.  maxLabels=0 and maxLabelDistance=0 draw nothing; gridExtent=0 and
# gridHeight=0 draw nothing; gridSpacing=100 with extent 0 draws no grid lines.  classFilter is a
# UCLASS refPath, never an actor path.
ANNOTATIONS = {
    "gridSpacing": 100,
    "gridExtent": 0,
    "gridHeight": 0,
    "maxLabelDistance": 0,
    "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
    "maxLabels": 0,
}

# ---------------------------------------------------------------------------
# 2.  SHOT TABLE
#
# A shot NAME is a contract: the same name must always mean the same camera pose, so successive
# gates are comparable frame-for-frame.  Do not renumber or re-slug an existing name.
#
# The Tower and Home tables are transcribed from the last real capture run, so they reproduce
# those frames exactly:
#     Saved/shots/capture_tower.py:3-8   and   Saved/shots/capture_home.py:3-8
# (capture_home.py:11 reads LEVEL = "L_TowerNight" -- a copy-paste error in that file, which is
# exactly the kind of thing a named shot table prevents.)
#
# Park and Factory have NO transcribed table.  Their entries are deliberately PENDING.  This script
# does not invent camera coordinates: a fabricated pose produces a confident verdict about a frame
# nobody asked for.  Fill the coords in here, cite where they came from, and drop the PENDING key.
# ---------------------------------------------------------------------------

def _shot(slug, x, y, z, yaw, pitch, note=""):
    return {"slug": slug, "x": float(x), "y": float(y), "z": float(z),
            "yaw": float(yaw), "pitch": float(pitch), "note": note}


LEVELS = {
    "L_TowerNight": {
        "package": "/Game/GrandpaNight/Maps/L_TowerNight",
        "shots": [
            _shot("wide_interior", -450, -450, 420, 45, 18,
                  "pump hall corner, looking up (capture_tower.py:4)"),
            _shot("close_texture", 150, -200, 520, 41, 2,
                  "catwalk railing at readable scale (capture_tower.py:5)"),
            _shot("void_check", 0, 0, 340, 45, 10,
                  "dead centre of the pump hall; THE enclosure shot (capture_tower.py:6)"),
            _shot("catwalk_void", 400, 0, 2000, 0, 0,
                  "tower top looking down the catwalk; the known-good shot (capture_tower.py:7)"),
        ],
    },
    "L_HomeDawn": {
        "package": "/Game/GrandpaNight/Maps/L_HomeDawn",
        "shots": [
            _shot("wide_interior", 120, -580, 165, 24, -1,
                  "room corner (capture_home.py:4)"),
            _shot("close_texture", 330, -100, 150, -38, -8,
                  "furniture cluster at ~3.7 m (capture_home.py:5)"),
            _shot("void_check", 1450, -500, 190, 156, -2,
                  "far corner looking back down the room (capture_home.py:6)"),
            _shot("exterior", 780, -900, 400, 0, -22,
                  "outside looking at the house; THE ground shot (capture_home.py:7)"),
        ],
    },
    "L_ParkNight": {
        "package": "/Game/GrandpaNight/Maps/L_ParkNight",
        # AUTHORED 2026-10-01 from measured PIE positions, not invented:
        #   player=(-2500,4400,100)          _staging\H_runH_allgn.log
        #   threat actor=(-5600,5600,103)    _staging\pie_L_ParkNight*.log
        #   ground floor at z=20, park 36 m x 32 m  (AGENTS.md 2.2)
        # Poses are look-at targets expressed as (x, y, z, pitch, yaw) matching
        # _shot(). The park's documented OPEN item is (b) "no buildings/walls/
        # fence", so `exterior` is framed from OUTSIDE the boundary looking in:
        # that is the shot that can prove or refute it, and nothing else can.
        "shots": [
            _shot("wide_interior", -2000, 3000, 600, -56, -8,
                  "across the park from the PlayerStart side toward the centre"),
            _shot("close_texture", 300, 300, 220, 200, -14,
                  "ground at readable scale; tests the documented 10 m tile grid"),
            _shot("void_check", 0, 0, 500, 45, -18,
                  "dead centre of the park; THE enclosure shot"),
            _shot("exterior", -5000, 6000, 1400, -50, -10,
                  "from outside the 36x32 m boundary looking in; settles OPEN item (b)"),
        ],
    },
    "L_FactoryNight": {
        "package": "/Game/GrandpaNight/Maps/L_FactoryNight",
        # AUTHORED 2026-10-01 from measured PIE positions:
        #   player=(5600,-5600,89)           _staging\pie_L_FactoryNight.log
        #   threat actor=(-5600,5600,103)    same log
        #   navmesh floor z=10               same log (nav_mesh=(-5600,5600,10))
        "shots": [
            _shot("wide_interior", 5600, -5600, 700, 135, -4,
                  "from the spawn side across the 109-actor factory floor"),
            _shot("close_texture", -3000, 3000, 260, -45, -3,
                  "floor beside the threat's patrol area at readable scale"),
            _shot("void_check", 0, 0, 600, 45, -20,
                  "dead centre of the factory floor; THE enclosure shot"),
            _shot("exterior", -9000, 9000, 1600, -45, -7,
                  "from outside the shell looking at the building"),
        ],
    },
}

DEFAULT_LEVEL = "L_TowerNight"

# Which levels a REAL run covers.  A CONSTANT, for the same reason MODE is a constant and not a
# flag: -ExecutePythonScript= forwards neither argv nor the environment into this process, so
# `UnrealEditor.exe ... --level L_HomeDawn` is parsed by UNREAL, not by argparse, and the run
# silently re-executed the default level.  That was measured, not assumed: a pass launched with
# `--level L_HomeDawn` on the command line came back as gate_id=towernight_..._r3 and wrote four
# TOWER frames.  Set this to a one-tuple to run a single level.
RUN_LEVELS = ("L_ParkNight",)

# ---------------------------------------------------------------------------
# 3.  RESULT STATE
# ---------------------------------------------------------------------------

ROWS, WARNS, NOTES, FAILS = [], [], [], []
CAPS = {}
RESULT = {
    "mode": None, "engine": None, "level": None, "gate_id": None,
    "started_utc": None, "elapsed_s": None,
    "cvars_before": {}, "cvars_neutral": {}, "cvars_after": {},
    "temporal": {}, "level_load": {}, "actor_roster": {},
    "mcp_contracts_applied": [], "shots": [],
    "warnings": [], "notes": [], "failures": [], "capabilities": {},
}
U = None
MCP = None


# ===========================================================================
# OUTPUT
# ===========================================================================

def _scrub(msg):
    """Second line of defence for contract G.  No diagnostic string may carry an image payload."""
    s = str(msg)
    if len(s) > 4000:
        return s[:400] + " ...[TRUNCATED, %d chars total; this is an image payload, not a message]" % len(s)
    return s


def say(msg=""):
    line = _scrub(msg)
    ROWS.append(line)
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))
    # Inside the editor every line lands in Saved\Logs\NightWithGrandpa.log under LogPython
    # (PyCore.cpp:2066).  Outside it, the ImportError is expected and the print above already ran.
    try:
        U.log(line)
    except Exception:
        pass


def warn(msg):
    msg = _scrub(msg)
    WARNS.append(msg)
    RESULT["warnings"].append(msg)
    say("  WARN  " + msg)


def note(msg):
    msg = _scrub(msg)
    NOTES.append(msg)
    RESULT["notes"].append(msg)
    say("  NOTE  " + msg)


def fail(msg):
    msg = _scrub(msg)
    FAILS.append(msg)
    RESULT["failures"].append(msg)
    say("  FAIL  " + msg)


def banner(title):
    say("")
    say("=" * 78)
    say(title)
    say("=" * 78)


# ===========================================================================
# PNG -- pure stdlib decode, so the luminance numbers need no third-party imaging library
# and are computed from the exact bytes that were written to disk.
# ===========================================================================

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def png_size(blob):
    """(w, h) straight out of IHDR.  No decode -- the cheap size assertion."""
    if not blob.startswith(PNG_SIG):
        raise ValueError("not a PNG (bad signature)")
    if blob[12:16] != b"IHDR":
        raise ValueError("no IHDR chunk")
    w, h = struct.unpack(">II", blob[16:24])
    return w, h


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)


def png_pixels(blob):
    """-> (w, h, channels, rows) with PNG filters 0-4 undone.  8-bit depth only.

    The reader is the same shape as _staging/build/checkerboard_diagnosis.py:100-143, which is
    proven against this project's own captures.  16-bit PNGs are refused rather than misread.
    """
    if not blob.startswith(PNG_SIG):
        raise ValueError("not a PNG (bad signature)")
    pos, idat, w, h, depth, ctype = 8, bytearray(), 0, 0, 0, 0
    while pos < len(blob):
        ln = struct.unpack(">I", blob[pos:pos + 4])[0]
        typ = blob[pos + 4:pos + 8]
        if typ == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", blob[pos + 8:pos + 18])
        elif typ == b"IDAT":
            idat += blob[pos + 8:pos + 8 + ln]
        elif typ == b"IEND":
            break
        pos += 12 + ln
    if depth != 8:
        raise ValueError("unsupported PNG bit depth %d (only 8 is read)" % depth)
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if channels is None:
        raise ValueError("unsupported PNG colour type %d" % ctype)
    raw = zlib.decompress(bytes(idat))
    stride = w * channels
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[i]
        i += 1
        line = bytearray(raw[i:i + stride])
        i += stride
        if f == 1:
            for x in range(channels, stride):
                line[x] = (line[x] + line[x - channels]) & 255
        elif f == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride):
                a = line[x - channels] if x >= channels else 0
                line[x] = (line[x] + ((a + prev[x]) >> 1)) & 255
        elif f == 4:
            for x in range(stride):
                a = line[x - channels] if x >= channels else 0
                c = prev[x - channels] if x >= channels else 0
                line[x] = (line[x] + _paeth(a, prev[x], c)) & 255
        elif f != 0:
            raise ValueError("unknown PNG filter type %d" % f)
        rows.append(bytes(line))
        prev = line
    return w, h, channels, rows


def luminance_stats(blob):
    """Rec.601 luminance, 0..255.  -> dict.

    The same weighting the project already uses (checkerboard_diagnosis.py:145-148), so gate
    numbers are comparable with every number already in the docs.  p05/p95 are reported because a
    mean alone hides a frame that is one blown highlight over a black field.
    """
    w, h, ch, rows = png_pixels(blob)
    step = max(1, (h // 220) or 1)      # ~220 rows is plenty for a stable mean and keeps it fast
    vals = []
    clip = 0
    for y in range(0, h, step):
        r = rows[y]
        for x in range(0, w, step):
            o = x * ch
            if ch >= 3:
                v = (r[o] * 299 + r[o + 1] * 587 + r[o + 2] * 114) / 1000.0
            else:
                v = float(r[o])
            vals.append(v)
            if v >= 250.0:
                clip += 1
    if not vals:
        raise ValueError("no pixels sampled")
    vals.sort()
    n = len(vals)
    return {
        "lum_mean": round(sum(vals) / n, 2),
        "lum_min": round(vals[0], 2),
        "lum_max": round(vals[-1], 2),
        "lum_p05": round(vals[int(n * 0.05)], 2),
        "lum_p95": round(vals[min(n - 1, int(n * 0.95))], 2),
        "lum_frac_clipped": round(100.0 * clip / n, 3),
        "png_w": w, "png_h": h, "png_bytes": len(blob),
    }


# ===========================================================================
# MCP CLIENT -- trap E and F
#
# TRANSPORT, AND WHY IT IS NOT A BLOCKING SOCKET ANY MORE.  Eight sessions produced zero images
# because of this, and the reason is structural, not a misconfiguration.
#
# MEASURED, 29.09, probe_http.py run under -ExecutePythonScript (see _probe2/result.json and
# NightWithGrandpa.log:3148-3152):
#     tcp_listen_after_s : 0.0        <- the plugin binds and accepts BEFORE the script even runs
#     initialize         : TimeoutError after 20 s, from the game thread
#     then, on frame [3], the frame after the script returned:
#         LogModelContextProtocol: Display: Client requested protocol version '2025-06-18' ...
#         LogModelContextProtocol: Initializing new session: a0dca82a...
#         LogHttpConnectionResponseWriteContext: Warning: WriteBytes sent -1/279 bytes
#         LogHttpConnection: Error: errors.com.epicgames.httpserver.socket_send_failure
# The request was received, processed and answered 20 SECONDS LATE -- one frame after the game
# thread stopped blocking -- and the 279-byte response was lost because the client had gone.
#
# So the listener is PUMPED FROM THE GAME THREAD.  It binds; it does not serve, while that thread
# is blocked.  A game-thread script that waits on a socket POST is waiting for a response only the
# blocked thread could produce.  That is the self-deadlock, and no retrying can fix it.
#
# THE FIX, in two parts, both required:
#   1. The POST runs on a WORKER THREAD.  Only the socket wait leaves the game thread.  Blocking
#      there is harmless: the worker is not the thread the listener is pumped from.
#   2. The game thread WAITS BY TICKING.  A single blocking join() would be the same deadlock with
#      extra steps, so the wait is a generator that yields once per editor frame.  Between frames
#      the editor ticks, the listener is pumped, the request is served, and the worker returns.
#
# Consequence, and it is the whole shape of the fix: the REAL path in this file is a GENERATOR
# state machine pumped from unreal.register_slate_post_tick_callback, not a straight-line call
# stack.  The settle gap is a tick-driven wait too, for a reason that matters: with a blocked game
# thread the renderer does not tick either, so time.sleep() would let wall-clock pass while
# auto-exposure advanced not at all, and the 6-frame ramp would measure nothing.
#
# ---------------------------------------------------------------------------------------------
# WHY THERE IS STILL ONE THREAD, AND WHY IT IS JOINED.  Read this before "simplifying" it away.
# ---------------------------------------------------------------------------------------------
# On 29.09 this file took the editor down with it.  The bundle showed IsRequestingExit=false, so it
# was not a teardown fault: the crashed thread was #112 of 112, thread id 149052, named `Unknown`
# (a `gn-mcp-*` worker is invisible to UE's thread registry), carrying 26 python311 frames and ZERO
# engine frames, faulting inside the pymalloc region about a second after shot 1 wrote its PNG.
# A use-after-free of a Python object, on a thread the editor destroyed while it was still running
# python.  Full analysis: Research/editor_crash_forensics_2026-09-29.md.
#
# So the OLD shape here was wrong in a way that has nothing to do with the deadlock above: it
# spawned a THREAD PER CALL (`_submit` did `th = threading.Thread(...); th.daemon = True; th.start()`
# and never joined), and it had at least two paths that stopped ticking with a request still in
# flight.  `daemon=True` is not "safe to abandon" -- it means "abandonable at interpreter exit",
# which is precisely the fault.  A tick-pump run that ends while a worker is inside urllib is a
# use-after-free waiting for the next process teardown.
#
# The worker therefore cannot simply be deleted -- part 1 of the fix above is load-bearing, and a
# "straight sequential loop" is a blocking POST on the game thread, i.e. the measured self-deadlock
# that produced zero images across eight sessions.  What CAN be removed is the whole fault CLASS:
#
#   * EXACTLY ONE worker thread per run, created lazily on the first request and reused for every
#     request after that.  Not one per call.  The process therefore holds one python thread the
#     editor could ever destroy underneath, instead of one per MCP call for the length of the run.
#   * It is JOINED, on the game thread, on EVERY exit path, before the tick callback is
#     unregistered.  `_shutdown` calls `MCP.retire_worker()` first, and the join is only ever
#     reached with the worker IDLE -- where it returns in microseconds, because retiring an idle
#     worker is a flag set, not socket I/O.  So the join cannot deadlock, which is the one thing
#     part 2 of the fix exists to prevent.
#   * NO exit path abandons a request.  The frame watchdog used to fire straight into `_shutdown`
#     with a request live; it now grants GATE_GRACE_FRAMES more ticks so the request can RESOLVE.
#   * If the worker is somehow still busy when the run ends, `retire_worker` refuses to join -- a
#     blocking join there would stop the listener being pumped and guarantee the timeout -- and
#     reports it as a FAILURE in _gate_run_done.json.  Loud, recorded, diagnosable.  Never silent.
#
# What is deliberately NOT here: `atexit`.  It would run during interpreter teardown, which is the
# exact moment this crash happens, and touching python from inside it is the bug, not the cure.
#
# WHAT WAS RULED OUT FIRST, so nobody re-litigates it:
#   * "the bridge does not bind under -Cmd" -- REFUTED.  It bound in 0.0 s here and in every prior
#     lane.  The earlier diagnosis was wrong about the symptom and right about the class.
#   * "just use the plugin-internal execute_tool()" -- MEASURED UNAVAILABLE.  execute_tool is a
#     global only inside a script the plugin itself dispatches.  Under -ExecutePythonScript it is
#     absent (_probe/02_result.json: has_execute_tool_global=false).  It IS reachable through
#     ProgrammaticToolset.execute_tool_script, but that sandbox imports only
#     {json, copy, math, datetime, time, re} -- no os, no base64, no zlib, no struct, no argparse --
#     so this harness cannot run in it, and there is no console-exec tool in it either, which
#     makes cvar neutralisation impossible.  Measured, not assumed; see Research note.
# ===========================================================================

def _http_post(url, body, session_id=None, timeout=MCP_TIMEOUT_S):
    """One POST against the MCP endpoint.  Proxies are explicitly disabled (trap F).

    Built here rather than at import time so DRY mode can import this file on a machine with no
    editor and no endpoint.
    """
    import urllib.request  # stdlib, and only touched on the REAL path
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Accept", "application/json, text/event-stream")
    req.add_header("Content-Type", "application/json")
    if session_id:
        req.add_header("Mcp-Session-Id", session_id)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
        return resp.headers.get("Mcp-Session-Id"), raw


def _sse_json(raw):
    """The endpoint answers text/event-stream, so the JSON lives on a `data:` line."""
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            candidate = line[5:].strip()
            if candidate:
                return json.loads(candidate)
    return json.loads(raw)


class Ticket(object):
    """A unit of work handed to the worker.  Mutable on purpose: the game thread polls .done once
    per tick and reads the result only once it is true.

    `fn` is held here rather than in a closure the worker closes over, so the request graph is
    explicit: the worker touches exactly one Ticket and nothing else.  The old per-call closure
    also held the request body and the client, which is how a live worker came to own a slice of
    state nothing could account for at teardown.
    """

    __slots__ = ("label", "fn", "done", "value", "error", "t0", "t1")

    def __init__(self, label, fn):
        self.label = label
        self.fn = fn
        self.done = False
        self.value = None
        self.error = None
        self.t0 = time.time()
        self.t1 = None

    def secs(self):
        return round((self.t1 or time.time()) - self.t0, 2)


class _McpWorker(object):
    """THE one python thread this file is allowed to have, and it is joined before the run ends.

    This is where the 29.09 crash lived: the old `_submit` below built a THREAD PER CALL and
    joined none of them, and `daemon=True` on an abandoned thread means "abandonable at
    interpreter exit" -- the fault, not a safety net.  The transport still needs a thread, because
    the game thread cannot block on the socket (see the banner above), but it needs exactly ONE,
    reused, with a lifetime this file ends at a point of its own choosing.

    Shape, and why it is this and not a queue: at most one request is EVER in flight, because every
    call site submits and then immediately waits.  A queue would be machinery for a concurrency
    that does not exist, so a second in-flight request is treated as the bug it is instead of
    being served.

    `retire()` is the half that matters.  It runs on the game thread while the editor is still
    alive, and it is only ever reached with the worker IDLE -- parked on an Event, not in a socket
    wait -- so it is a flag set plus a join, and cannot deadlock.  That is the one property the
    transport needs preserved: nothing retire() waits for may require the game thread to keep
    ticking, or part 2 of the fix above is undone.
    """

    def __init__(self):
        self._ready = threading.Event()      # game thread -> worker: a ticket is waiting for pickup
        self._done = threading.Event()       # worker -> game thread: idle again
        self._done.set()                     # a new Event starts CLEARED, so say so explicitly
        self._job = None
        self._stop = False
        self._retired = False
        # Still a daemon, and that is now a deliberate choice rather than an accident: retire() is
        # the thing that ends this thread, and on the one path where retire() cannot (a request
        # still in flight) a daemon thread dies WITH the interpreter instead of hanging the editor
        # on exit.  A hang is a worse failure than a recorded leak, and the leak is recorded --
        # see the two return values below and the FAILURE _shutdown raises on it.
        self._thread = threading.Thread(target=self._run, name="gn-mcp-worker")
        self._thread.daemon = True
        self._thread.start()

    def _run(self):
        while True:
            self._ready.wait()
            self._ready.clear()
            if self._stop:
                return
            ticket = self._job
            if ticket is None:
                continue
            self._job = None
            try:
                ticket.value = ticket.fn()
            except BaseException as exc:        # noqa: BLE001 - a worker must not die silently
                ticket.error = exc
            finally:
                ticket.t1 = time.time()
                # _done BEFORE ticket.done, and the order is load-bearing: wait_ticket() polls
                # ticket.done, so a game thread that can see done=True is then GUARANTEED to see
                # idle()==True too.  The other order lets a run finish inside the gap and then have
                # retire() misreport a request that has already landed as still in flight.
                self._done.set()
                ticket.done = True

    def idle(self):
        return self._done.is_set()

    def submit(self, ticket):
        if not self._done.is_set():
            raise RuntimeError(
                "gn-mcp-worker is busy: a second request was submitted before the first returned. "
                "Every call site in this file submits and then immediately waits, so this can only "
                "be a new bug -- and it is refused rather than queued, because two requests on one "
                "session id is not a concurrency this transport can answer.")
        self._job = ticket
        self._done.clear()
        self._ready.set()

    def retire(self, timeout):
        """Stop the worker and JOIN it.  -> (joined: bool, why: str).  Never raises.

        Refuses to join while a request is in flight.  A blocking join there would stop the game
        thread ticking, the listener would stop being pumped, the request could never be answered,
        and the join would burn the full timeout guaranteeing the very failure it was meant to
        prevent.  So it REPORTS instead, and _shutdown turns that report into a run-record
        FAILURE -- loud, recorded, diagnosable, and never silently shipped as a pass.
        """
        if self._retired:
            return True, "already retired"
        if not self._done.is_set():
            return False, ("a request was still in flight at teardown; NOT joined, because the "
                           "join cannot complete while the game thread is blocked and this run "
                           "must not hang the editor")
        self._stop = True
        self._ready.set()
        self._thread.join(timeout)
        if self._thread.is_alive():
            return False, ("join(%0.1fs) timed out on an idle worker; it did not exit" % timeout)
        self._retired = True
        return True, "joined"


def wait_ticket(t):
    """Generator: yield once per editor frame until the worker finishes, then return its value.

    Re-raises whatever the worker raised, so every existing `except` around a tool call keeps
    working unchanged.  The first slice of work always happens on the frame that starts the
    request, so a fast tool does not cost a frame of latency for nothing.
    """
    while not t.done:
        yield "await:%s" % t.label
    if t.error is not None:
        raise t.error
    return t.value


def wait_seconds(seconds, why=""):
    """Generator: tick for `seconds` of WALL clock instead of sleeping.

    A sleep here would freeze the renderer as well as the listener, so auto-exposure would not
    advance and the settle ramp would report a convergence that never happened.  Ticking is both
    slower-to-return and more honest, and it is what lets the listener serve anything at all.
    """
    deadline = time.time() + seconds
    while True:
        remaining = deadline - time.time()
        if remaining <= 0:
            return
        yield "wait:%.1f%s" % (remaining, why)


class McpClient(object):
    """Minimal JSON-RPC client for UE 5.8's ModelContextProtocol plugin.

    The handshake, the session header and the text/event-stream unwrap are transcribed from
    _staging/unreal_mcp_lib.ps1:4-69, which is the working PowerShell implementation in this repo.

    Every entry point is a TICK, not a call: `connect_beg` and `call_tool_beg` hand the work to
    THE ONE worker thread (see `_McpWorker` -- there is one, it is reused, and it is joined before
    this run ends) and return a Ticket, and the caller waits with `yield from wait_ticket(...)`.
    `connect` / `call_tool` are kept as blocking wrappers for DRY-mode documentation and for
    anyone who runs this OUTSIDE the editor process, where the game thread is not the one that
    has to stay responsive -- calling them from inside the editor is the bug, not the fix.
    """

    def __init__(self, base=MCP_BASE, timeout=MCP_TIMEOUT_S):
        self.base = base
        self.timeout = timeout
        self.session_id = None
        self._req_id = 0
        # The worker is created on the FIRST request, not here, so DRY mode imports this file on a
        # machine with no editor and still spawns no thread at all.  It is retired by retire_worker()
        # on every exit path; the old per-call threads this replaced were retired by nobody.
        self._worker = None
        self._retired = False

    def _next_id(self):
        self._req_id += 1
        return self._req_id

    def _submit(self, label, fn):
        """Hand fn to the one worker and return its Ticket.  Never raises on the game thread.

        urllib releases the GIL for the whole socket wait, so the game thread keeps running while
        the worker blocks; the brief GIL contention while json is parsed is microseconds.
        """
        if self._retired:
            raise RuntimeError("this MCP client has been retired: its worker thread is gone and "
                               "this run is over")
        if self._worker is None:
            self._worker = _McpWorker()
        t = Ticket(label, fn)
        self._worker.submit(t)
        return t

    def retire_worker(self, timeout=WORKER_JOIN_TIMEOUT_S):
        """Stop and JOIN the worker.  -> (joined: bool, why: str).  Safe to call twice; never raises.

        Called by _shutdown BEFORE the tick callback is unregistered, because after the unhook
        there is no frame loop left to keep the editor alive and no way to report anything.
        """
        if self._retired or self._worker is None:
            self._retired = True
            return True, "no worker was ever created" if self._worker is None else "already retired"
        joined, why = self._worker.retire(timeout)
        if joined:
            self._retired = True
            self._worker = None
        return joined, why

    # --- non-blocking, for the in-editor path ---------------------------------------------------

    def connect_beg(self):
        """-> Ticket for the initialize handshake."""
        rid = self._next_id()
        body = {
            "jsonrpc": "2.0", "id": rid, "method": "initialize",
            "params": {"protocolVersion": MCP_PROTOCOL_VERSION, "capabilities": {},
                       "clientInfo": {"name": "capture_eyes_gate", "version": "1.1"}},
        }

        def work():
            sid, raw = _http_post(self.base, body, timeout=self.timeout)
            if not sid:
                raise RuntimeError(
                    "MCP handshake returned no Mcp-Session-Id; the plugin answered without a "
                    "session header.  raw head: %s" % raw[:200])
            return sid

        t = self._submit("initialize", work)
        return t

    def initialized_beg(self, sid):
        """-> Ticket for notifications/initialized, which carries no id and returns no body."""
        def work():
            _http_post(self.base, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                       session_id=sid, timeout=self.timeout)
            return True
        t = self._submit("initialized", work)
        return t

    def call_tool_beg(self, toolset, tool, arguments):
        """-> Ticket whose value is the tool's return payload, with returnValue unwrapped.

        Raises RuntimeError on a transport error or a JSON-RPC error, exactly like the old
        blocking client, so no caller's error handling has to change.
        """
        if not self.session_id:
            raise RuntimeError("call_tool before connect: no Mcp-Session-Id")
        rid = self._next_id()
        body = {
            "jsonrpc": "2.0", "id": rid, "method": "tools/call",
            "params": {"name": "call_tool",
                       "arguments": {"toolset_name": toolset, "tool_name": tool,
                                     "arguments": arguments}},
        }
        sid = self.session_id

        def work():
            _, raw = _http_post(self.base, body, session_id=sid, timeout=self.timeout)
            msg = _sse_json(raw)
            if "error" in msg:
                raise RuntimeError("MCP error: %s" % _scrub(json.dumps(msg["error"])[:400]))
            result = msg.get("result", {})
            content = result.get("content")
            if isinstance(content, list) and content:
                return "\n".join(str(c.get("text", "")) for c in content)
            return result

        t = self._submit("call:%s" % tool, work)
        return t

    # --- blocking wrappers, NOT for the in-editor path ------------------------------------------

    def connect(self):
        t = self.connect_beg()
        while not t.done:
            time.sleep(0.05)
        if t.error is not None:
            raise t.error
        self.session_id = t.value
        _http_post(self.base, {"jsonrpc": "2.0", "method": "notifications/initialized"},
                   session_id=self.session_id, timeout=self.timeout)
        return self.session_id

    def call_tool(self, toolset, tool, arguments):
        t = self.call_tool_beg(toolset, tool, arguments)
        while not t.done:
            time.sleep(0.05)
        if t.error is not None:
            raise t.error
        return t.value


# --- trap D ------------------------------------------------------------------------------------

def _parse_return(text):
    """returnValue arrives as an object on one transport and a JSON string on the other.

    Saved/shots/shot.ps1:19-21: "returnValue is ALREADY an object here - re-parsing stringifies it
    as @{...} and throws".  So try the object form first and only parse when it is a string.
    """
    for _ in range(4):
        if isinstance(text, dict):
            if "returnValue" in text:
                text = text["returnValue"]
                continue
            return text
        if isinstance(text, str):
            stripped = text.strip()
            if not stripped:
                return {}
            try:
                text = json.loads(stripped)
            except ValueError:
                return text
            continue
        return text
    return text


def _image_bytes(return_value):
    """-> (png_bytes, None) or (None, reason).  Trap C, handled explicitly.

    `returnValue.image` is a DICT.  len() on it is 2, which is exactly what an empty capture looks
    like, and that is how two lanes concluded "no image" from a frame that had one.  So this
    asserts the TYPE of .data and reports its length in characters -- never the payload.
    """
    if not isinstance(return_value, dict):
        return None, "returnValue is a %s, not an object" % type(return_value).__name__
    image = return_value.get("image")
    if image is None:
        return None, "returnValue has no 'image' key (keys: %s)" % ",".join(
            sorted(return_value.keys()))[:200]
    if not isinstance(image, dict):
        return None, (
            "returnValue.image is a %s, not a dict -- if this is the len()==2 case, the payload "
            "is at returnValue.image.data" % type(image).__name__)
    data = image.get("data")
    if not isinstance(data, str):
        return None, "returnValue.image.data is a %s, not a str" % type(data).__name__
    # Decode BEFORE the length floor, so a corrupt payload is reported as corrupt rather than
    # misreported as "the frame did not render" just for being short.
    try:
        blob = base64.b64decode(data)
    except Exception as exc:
        return None, "returnValue.image.data is not decodable base64 (%s: %s, %d chars)" % (
            type(exc).__name__, exc, len(data))
    if not blob:
        return None, "returnValue.image.data decoded to 0 bytes -- the frame did not render"
    try:
        png_size(blob)
    except Exception as exc:
        return None, ("decoded to %d bytes but is not a usable PNG (%s) -- the payload is not a "
                      "viewport capture" % (len(blob), exc))
    return blob, None


# ===========================================================================
# EDITOR BRIDGE
# ===========================================================================

class MissingAPI(RuntimeError):
    pass


def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "capture_eyes_gate.py needs the `unreal` module for a REAL run.\n"
            "  * a real run happens INSIDE the editor:\n"
            "        UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject ^\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/capture_eyes_gate.py\n"
            "    and MODE at the top of this file must read \"REAL\".\n"
            "  * the dry run is standalone and writes nothing:\n"
            "        %s E:\\GNight\\_staging\\build\\capture_eyes_gate.py\n"
            "  NOTHING HAS BEEN WRITTEN." % PY_STANDALONE)
    U = _u
    return U


def probe(name, *dotted):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, returns None on absence.

    Never raises.  A symbol absent from this engine build is a report line, not a traceback --
    the same discipline as ingest_level_materials.py:1115, and the reason this script degrades
    instead of taking the editor down when the Python surface drifts.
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
        raise MissingAPI("required API missing: %s -- see the CAPABILITY REPORT. Do not work "
                         "around this by guessing; the engine source changed." % name)
    return obj


def probe_attr(name, obj, attr, owner=""):
    """hasattr-probe ONE attribute of an INSTANCE.

    probe() walks up from the `unreal` module, which is right for a static/UFUNCTION entry point
    (`unreal.SystemLibrary.get_engine_version`) and wrong for a subsystem method
    (`subsystem.get_editor_world`).  Asking the module for the latter silently records MISSING and
    then raises "'NoneType' object is not callable" one line later, which is exactly how this file
    died on its first tick-driven run: FOUR such probes existed -- get_editor_world, load_level,
    get_all_level_actors and get_path_name -- and all four are instance methods.
    """
    if obj is None:
        CAPS[name] = ("MISSING", "%s is None" % (owner or "object"))
        return None
    if not hasattr(obj, attr):
        CAPS[name] = ("MISSING", "%s.%s" % (owner or type(obj).__name__, attr))
        return None
    CAPS[name] = ("OK", "%s.%s" % (owner or type(obj).__name__, attr))
    return getattr(obj, attr)


def editor_world():
    ues_cls = need("UnrealEditorSubsystem", probe("UnrealEditorSubsystem", "UnrealEditorSubsystem"))
    ues = need("get_editor_subsystem(UnrealEditorSubsystem)",
               probe("get_editor_subsystem", "get_editor_subsystem")(ues_cls))
    world = need("UnrealEditorSubsystem.get_editor_world",
                 probe_attr("get_editor_world", ues, "get_editor_world", "UnrealEditorSubsystem"))
    return world


# ===========================================================================
# CVARS
# ===========================================================================

def cvar_string(name):
    fn = probe("cvar_string", "SystemLibrary", "get_console_variable_string_value")
    if fn is None:
        return None
    try:
        return fn(name)
    except Exception as exc:
        return "<error: %s>" % type(exc).__name__


def cvar_int(name):
    fn = probe("cvar_int", "SystemLibrary", "get_console_variable_int_value")
    if fn is None:
        return None
    try:
        return int(fn(name))
    except Exception:
        return None


def console_cmd(world, command, ctx_actor=None):
    """Send one console command.  Two traps, both hit for real on the first tick-driven run.

    TRAP 1 -- context object.  execute_console_command's first parameter is a WorldContextObject,
    and handing it the UWorld from get_editor_world() fails to nativize:
        "Cannot nativize 'World' as 'WorldContextObject' (ObjectProperty)"
    So the call is attempted with a real ACTOR first, which is a valid WorldContextObject, and
    only then with the world.  Before this fix the neutral set silently did nothing -- every gate
    frame was a DLSS + TSR temporal reconstruction while the report claimed neutrality.

    TRAP 2 -- arity.  (world, cmd, True) fails with "Cannot nativize 'bool' as 'SpecificPlayer'"
    (fix_navmesh.py:168-170), so try (ctx, cmd, None) first and fall back to (ctx, cmd)
    (verify_loop.py:252).
    """
    fn = probe("execute_console_command", "SystemLibrary", "execute_console_command")
    if fn is None:
        fn = probe("execute_console_command2", "KismetSystemLibrary", "execute_console_command")
    if fn is None:
        return False, "no console path: neither unreal.SystemLibrary.execute_console_command nor "\
                      "unreal.KismetSystemLibrary.execute_console_command is exposed"
    last = None
    contexts = []
    if ctx_actor is not None:
        contexts.append(("actor:%s" % ctx_actor.get_actor_label(), ctx_actor))
    if world is not None:
        contexts.append(("world", world))
    contexts.append(("none", None))
    for label, ctx in contexts:
        for args in ((ctx, command, None), (ctx, command)):
            try:
                fn(*args)
                return True, None
            except TypeError as exc:
                last = "%s: %s" % (label, exc)
            except Exception as exc:
                last = "%s: %s: %s" % (label, type(exc).__name__, exc)
    return False, "no arity/context worked: %s" % last


def console_actor():
    """A level actor usable as a WorldContextObject.  None if the level has none."""
    try:
        for a in level_actors():
            return a
    except Exception:
        pass
    return None


def read_cvars(names):
    out = {}
    for n in names:
        out[n] = cvar_string(n)
    return out


def is_temporal(aa_value):
    """Engine's own predicate.  EAntiAliasingMethod, Runtime/Engine/Public/SceneUtils.h:44-54 and
    IsTemporalAccumulationBasedMethod at :56-60 -- TAA(2) and TSR(4) accumulate, nothing else does.
    Unknown values are reported as temporal, because assuming a frame is clean when it is not is the
    failure this whole script exists to prevent."""
    if aa_value is None:
        return True, "r.AntiAliasingMethod is unreadable; ASSUMING temporal"
    try:
        aa = int(aa_value)
    except (TypeError, ValueError):
        return True, "r.AntiAliasingMethod is %r; ASSUMING temporal" % (aa_value,)
    if aa in (2, 4):
        return True, "r.AntiAliasingMethod=%d (AAM_TemporalAA/AAM_TSR, SceneUtils.h:56-60)" % aa
    return False, "r.AntiAliasingMethod=%d (not a temporal-accumulation method)" % aa


def apply_neutral(world, apply=True, ctx_actor=None):
    """Set the non-temporal cvar set, READ EVERY VALUE BACK, and report what actually took.

    A cvar that refuses a lower-priority set returns no error (Config/DefaultEngine.ini:150-162
    records this exact shape), so a set without a read-back is a silent no-op -- the exact class of
    failure that produced three contradictory verdicts about the checkerboard.  Here a rejected set
    is a FAILURE and the run refuses to call the capture trustworthy.
    """
    results = []
    for cvar, want, why, ini_hint in NEUTRAL_SET:
        before = cvar_string(cvar)
        if not apply:
            results.append({"cvar": cvar, "before": before, "applied": False,
                            "ok": None, "why": "apply=False"})
            continue
        ok, err = console_cmd(world, "%s %s" % (cvar, want), ctx_actor=ctx_actor)
        after = cvar_string(cvar)
        took = (after is not None and str(after).strip() == want)
        results.append({"cvar": cvar, "before": before, "want": want, "after": after,
                        "applied": bool(ok), "ok": took, "why": why, "ini_hint": ini_hint,
                        "error": err})
    return results


def restore_cvars(world, before, ctx_actor=None):
    """Put every cvar back to the value recorded BEFORE the neutral set was applied.

    Separate from apply_neutral() on purpose: apply_neutral() writes the NEUTRAL values, so calling
    it here would re-assert the neutral set instead of undoing it.  A previous draft of this file
    made exactly that mistake and would have left the editor session pinned to FXAA with DLSS off.
    """
    results = []
    for cvar, want, _why, _ini in NEUTRAL_SET:
        was = before.get(cvar)
        if was is None:
            results.append({"cvar": cvar, "before": was, "want": want, "after": None,
                            "applied": False, "ok": None, "error": "no recorded pre-run value"})
            continue
        was = str(was).strip()
        if not was:
            results.append({"cvar": cvar, "before": was, "want": was, "after": None,
                            "applied": False, "ok": None, "error": "pre-run value was empty"})
            continue
        ok, err = console_cmd(world, "%s %s" % (cvar, was), ctx_actor=ctx_actor)
        now = cvar_string(cvar)
        took = now is not None and str(now).strip() == was
        results.append({"cvar": cvar, "before": was, "want": was, "after": now,
                        "applied": bool(ok), "ok": took, "error": err})
    return results


def report_neutral(results, verb):
    say("")
    say("  %s" % verb)
    for r in results:
        if not r.get("applied"):
            say("    %-34s %-12s (not applied)" % (r["cvar"], _fmt(r.get("before"))))
            continue
        if r.get("ok"):
            say("    %-34s %-12s -> %-12s OK    %s" % (r["cvar"], _fmt(r.get("before")),
                                                      _fmt(r.get("after")), r["why"]))
        else:
            say("    %-34s %-12s -> %-12s REFUSED %s" % (r["cvar"], _fmt(r.get("before")),
                                                        _fmt(r.get("after")), r["why"]))
            say("        rejected: %s" % (r.get("error") or "no error -- the cvar is locked at a "
                                                                "higher set-by priority"))
            say("        edit by hand: %s" % r["ini_hint"])


def _fmt(v):
    if v is None:
        return "<unread>"
    s = str(v).strip()
    return s if len(s) <= 24 else s[:21] + "..."


# ===========================================================================
# LEVEL, ROSTER, MATERIAL CENSUS
# ===========================================================================

def load_level(package):
    les_cls = need("LevelEditorSubsystem", probe("LevelEditorSubsystem", "LevelEditorSubsystem"))
    les = need("get_editor_subsystem(LevelEditorSubsystem)",
               probe("get_editor_subsystem2", "get_editor_subsystem")(les_cls))
    fn = probe_attr("load_level", les, "load_level", "LevelEditorSubsystem")
    if fn is None:
        fail("unreal.LevelEditorSubsystem.load_level is not exposed (LevelEditorSubsystem.h:167). "
             "The gate cannot guarantee which level is open, so it refuses to capture.")
        return None
    try:
        ok = fn(package)
    except Exception as exc:
        fail("load_level(%s) raised %s: %s" % (package, type(exc).__name__, exc))
        return None
    if not ok:
        fail("load_level(%s) returned False" % package)
        return None
    note("level loaded: %s" % package)
    return package


def level_actors():
    eas_cls = need("EditorActorSubsystem", probe("EditorActorSubsystem", "EditorActorSubsystem"))
    eas = need("get_editor_subsystem(EditorActorSubsystem)",
               probe("get_editor_subsystem3", "get_editor_subsystem")(eas_cls))
    fn = probe_attr("get_all_level_actors", eas, "get_all_level_actors", "EditorActorSubsystem")
    if fn is None:
        return []
    try:
        return list(fn())
    except Exception as exc:
        warn("get_all_level_actors() raised %s: %s -- the sidecar roster will be empty"
             % (type(exc).__name__, exc))
        return []


def _ref_path(obj):
    if obj is None:
        return None
    # get_path_name() is a UObject instance method, not a module-level function.
    fn = probe_attr("get_path_name", obj, "get_path_name", type(obj).__name__)
    try:
        return fn() if fn is not None else str(obj)
    except Exception:
        return None


def material_census(actors):
    """Per-actor material identity -- the per-actor vs per-material discriminator.

    This is deliberately done through `unreal`, NOT through the MCP object bridge:
    ObjectTools.get_properties returns null for every object-REFERENCE value
    (Research/eyes_tower_home_2026-09-29.md:161-171), which is why that lane could not say which
    material a surface was using.  From inside the editor the same references serialise fine
    (PyWrapperObject.cpp:1132 get_editor_property, MeshComponent.h:118-119 GetNumMaterials/
    GetMaterial).

    SCOPE, honestly stated: this is a census of every static-mesh actor in the LEVEL, not a
    frustum test against the current camera.  A per-frame frustum cull would be faster but would
    silently drop actors, and a missing row reads exactly like "this actor has no material" --
    which is the wrong conclusion this function exists to prevent.  The full roster is small
    (Research/eyes_tower_home_2026-09-29.md measured 55 actors in L_TowerNight, 50 in L_HomeDawn),
    so the census is cheap and complete.  Match a row to a frame by comparing the roster the
    sidecar also prints.
    """
    rows = []
    for a in actors:
        try:
            label = a.get_actor_label()
        except Exception:
            try:
                label = a.get_name()
            except Exception:
                label = "<unnamed>"
        try:
            comps = a.get_components_by_class(U.StaticMeshComponent)
        except Exception:
            comps = []
        for comp in (comps or []):
            try:
                mesh = comp.get_editor_property("static_mesh")
            except Exception:
                mesh = None
            try:
                n = int(comp.get_num_materials())
            except Exception:
                n = 0
            mats = []
            for i in range(n):
                try:
                    mats.append(_ref_path(comp.get_material(i)))
                except Exception:
                    mats.append("<unreadable>")
            rows.append({
                "actor": label,
                "mesh": _ref_path(mesh),
                "slots": n,
                "materials": mats,
            })
    rows.sort(key=lambda r: (r["actor"] or "", r["mesh"] or ""))
    return rows


# ===========================================================================
# CAPTURE
# ===========================================================================

def shot_name(level, index, slug):
    """Level, gate order, slug.  A name is a contract -- see the shot table note above."""
    return "gate_%s_%02d_%s" % (level.lower().replace("l_", ""), index, slug)


def next_gate_id(level):
    """A monotonic, date-stamped id so successive gates are findable in one directory listing.

    Reads the gate_id out of the sidecars already on disk rather than trusting a counter in this
    file, so two lanes running the gate on the same day cannot collide, and a real number is
    reported even when no shot was ever captured.  Parses the `gate_id :` line, not the filename,
    because the filename is per-shot and the id is per-run.
    """
    stem = level.lower().replace("l_", "")
    run = 1
    if os.path.isdir(SHOTS_DIR):
        try:
            names = sorted(os.listdir(SHOTS_DIR))
        except OSError:
            names = []
        for fn in names:
            if not (fn.startswith("gate_%s_" % stem) and fn.endswith(".txt")):
                continue
            try:
                with open(os.path.join(SHOTS_DIR, fn), "r", encoding="utf-8", errors="replace") as fh:
                    for _ in range(24):          # gate_id is on line 3
                        line = fh.readline()
                        if not line:
                            break
                        m = re.match(r"\s*gate_id\s*:\s*\S*?_r(\d+)\s*$", line)
                        if m:
                            run = max(run, int(m.group(1)) + 1)
                            break
            except OSError:
                continue
    return "%s_%s_r%d" % (stem, time.strftime("%Y%m%d"), run)


def set_camera(xf):
    """SetCameraTransform, then READ BACK with GetCameraTransform.

    GENERATOR.  -> (return_value_or_None, delta_cm, error_or_None), yielded through the tick so
    neither call can block the thread that has to serve them.

    Always send the complete transform (trap H): this is not set_actor_transform, which treats an
    omitted field as identity, but a read-back costs one call and a camera aimed away from the
    subject is indistinguishable from a dark subject -- a mistake that has already been made twice
    (docs/topic/tooling-contracts.md section 5, mean luminance 3.5-4.0 for six frames in which
    Grandpa was not in shot at all).
    """
    try:
        yield from wait_ticket(
            MCP.call_tool_beg(TOOLSET_APP, "SetCameraTransform", {"transform": xf}))
    except Exception as exc:
        return None, -1.0, "SetCameraTransform failed: %s: %s" % (type(exc).__name__, _scrub(str(exc)))
    try:
        raw = yield from wait_ticket(MCP.call_tool_beg(TOOLSET_APP, "GetCameraTransform", {}))
    except Exception as exc:
        return None, -1.0, "GetCameraTransform failed: %s: %s" % (type(exc).__name__,
                                                                   _scrub(str(exc)))
    try:
        got = _parse_return(raw)
    except Exception as exc:
        return None, -1.0, "GetCameraTransform payload unreadable: %s: %s" % (
            type(exc).__name__, _scrub(str(exc)))
    if not isinstance(got, dict) or "location" not in got:
        return got, -1.0, "GetCameraTransform returned no location (%s)" % type(got).__name__
    loc = got.get("location") or {}
    try:
        dx = float(loc.get("x", 0.0)) - xf["location"]["x"]
        dy = float(loc.get("y", 0.0)) - xf["location"]["y"]
        dz = float(loc.get("z", 0.0)) - xf["location"]["z"]
        delta = (dx * dx + dy * dy + dz * dz) ** 0.5
    except Exception:
        return got, -1.0, "GetCameraTransform location was not three numbers"
    if delta > 1.0:
        return got, delta, ("camera read-back is %.1f cm from the requested transform -- the frame "
                            "is not the frame that was asked for" % delta)
    return got, delta, None


def capture_settled(xf, force_fail=False):
    """Take SETTLE_FRAMES captures of a motionless camera; keep only the LAST.

    GENERATOR.  Returns (png_bytes, series, error).  `series` is the mean-luminance ramp, which is
    the evidence that exposure actually converged -- Research/CAPTURE_EXPOSURE_ARTIFACT.md, and
    docs/topic/tooling-contracts.md section 3, both of which invalidate single-frame brightness
    readings for exactly this reason.

    The gap between frames is a TICK-DRIVEN wait, not a sleep.  That is the whole point of the
    ramp: auto-exposure only advances when the renderer runs, and the renderer only runs when the
    game thread is back in the frame loop.  Sleeping instead would produce six identical,
    unconverged frames and call the result settled.
    """
    if force_fail:
        return None, [], "fault injection: this capture was asked to fail on purpose"
    series, last, err = [], None, None
    for i in range(SETTLE_FRAMES):
        try:
            raw = yield from wait_ticket(MCP.call_tool_beg(TOOLSET_APP, "CaptureViewport", {
                "captureTransform": xf,
                "annotations": dict(ANNOTATIONS),   # trap A: all six keys, every call
                "bShowUI": False,
            }))
        except Exception as exc:
            err = "CaptureViewport call %d/%d raised %s: %s" % (
                i + 1, SETTLE_FRAMES, type(exc).__name__, _scrub(str(exc)))
            break
        blob, why = _image_bytes(_parse_return(raw))
        if blob is None:
            err = "capture %d/%d: %s" % (i + 1, SETTLE_FRAMES, why)
            break
        try:
            st = luminance_stats(blob)
        except Exception as exc:
            err = "capture %d/%d decoded but %s: %s" % (i + 1, SETTLE_FRAMES, type(exc).__name__, exc)
            break
        series.append(st["lum_mean"])
        last = (blob, st)
        if i < SETTLE_FRAMES - 1:
            yield from wait_seconds(SETTLE_GAP_S, " settle %d/%d" % (i + 1, SETTLE_FRAMES))
    if last is None:
        return None, series, err or "no capture succeeded"
    return last[0], series, None


def judge_frame(series, stats):
    """-> (verdict, reason).  The gate refuses to hand over a frame it cannot vouch for."""
    if len(series) < 2:
        return "EXPOSURE-NOT-SETTLED", "only %d capture(s); the ramp cannot be read" % len(series)
    delta = abs(series[-1] - series[-2])
    if delta > SETTLE_EPS_LUM:
        return "EXPOSURE-NOT-SETTLED", (
            "mean luminance still moving: %.2f -> %.2f (delta %.2f > %.2f) across %d frames"
            % (series[-2], series[-1], delta, SETTLE_EPS_LUM, len(series)))
    if stats["lum_mean"] <= NEAR_BLACK_MEAN:
        return "NEAR-BLACK-CHECK-FRAME", (
            "exposure is settled (delta %.2f) but mean luminance is %.2f <= %.1f.  Per "
            "docs/topic/tooling-contracts.md section 5 an odd capture is a CAMERA bug until proven "
            "otherwise -- check that the subject is in frame before calling the scene dark."
            % (delta, stats["lum_mean"], NEAR_BLACK_MEAN))
    if delta > SETTLE_EPS_LUM * 0.5:
        return "OK-BUT-DRIFTING", "settled, but the last step moved %.2f" % delta
    return "OK", "settled (delta %.2f), mean luminance %.2f" % (delta, stats["lum_mean"])


# ===========================================================================
# SIDECAR
# ===========================================================================

def write_sidecar(path, rec):
    lines = []
    add = lines.append
    add("# GATE SIDECAR v1 -- capture_eyes_gate.py")
    add("# The verdict is read from the PNG TOGETHER WITH THIS FILE.  An image alone is not evidence.")
    add("shot                 : %s" % rec["shot"])
    add("gate_id              : %s" % rec["gate_id"])
    add("order                : %d of %d" % (rec["order"], rec["order_total"]))
    add("level                : %s" % rec["level"])
    add("level_package        : %s" % rec["level_package"])
    add("engine_version       : %s" % rec["engine_version"])
    add("captured_utc         : %s" % rec["captured_utc"])
    add("png                  : %s  (%dx%d, %d bytes)"
        % (rec["png_path"], rec["png_w"], rec["png_h"], rec["png_bytes"]))
    add("")
    add("--- CAMERA ---")
    add("camera_location_cm   : x=%.1f y=%.1f z=%.1f" % (rec["cam_x"], rec["cam_y"], rec["cam_z"]))
    add("camera_rotation_deg  : pitch=%.1f yaw=%.1f roll=%.1f"
        % (rec["cam_pitch"], rec["cam_yaw"], rec["cam_roll"]))
    add("camera_fov           : %s" % rec["camera_fov"])
    add("camera_readback_ok   : %s" % rec["camera_readback_ok"])
    add("camera_readback_delta: %s cm" % rec["camera_readback_delta_cm"])
    if rec.get("camera_readback_error"):
        add("camera_readback_err : %s" % rec["camera_readback_error"])
    add("shot_note            : %s" % rec["note"])
    add("")
    add("--- EXPOSURE (trap: a single frame before the eye converges is not the scene) ---")
    add("settle_frames        : %d (last one kept, %d discarded)"
        % (SETTLE_FRAMES, SETTLE_FRAMES - 1))
    add("mean_lum_series      : %s" % ", ".join("%.2f" % v for v in rec["mean_lum_series"]))
    add("exposure_settled     : %s" % rec["exposure_settled"])
    add("settle_delta         : %.3f (threshold %.2f)"
        % (rec["settle_delta"], SETTLE_EPS_LUM))
    add("lum_mean             : %.2f   (near-black floor %.1f)"
        % (rec["lum_mean"], NEAR_BLACK_MEAN))
    add("lum_min              : %.2f" % rec["lum_min"])
    add("lum_max              : %.2f" % rec["lum_max"])
    add("lum_p05              : %.2f" % rec["lum_p05"])
    add("lum_p95              : %.2f" % rec["lum_p95"])
    add("frac_clipped         : %.3f %%" % rec["lum_frac_clipped"])
    add("frame_verdict        : %s" % rec["frame_verdict"])
    add("frame_verdict_reason : %s" % rec["frame_verdict_reason"])
    add("")
    add("--- TEMPORAL UPSCALER CONFOUND ---")
    add("temporal_active      : %s" % rec["temporal_active"])
    add("temporal_reason      : %s" % rec["temporal_reason"])
    add("temporal_neutralised : %s" % rec["temporal_neutralised"])
    for r in rec["temporal_set_results"]:
        add("  %-32s before=%-12s want=%-6s after=%-12s %s"
            % (r["cvar"], _fmt(r.get("before")), _fmt(r.get("want")), _fmt(r.get("after")),
               "OK" if r.get("ok") else ("REFUSED" if r.get("applied") else "not applied")))
    add("")
    add("--- CVARS IN FORCE AT CAPTURE ---")
    for k in sorted(rec["cvars_in_force"]):
        add("  %-42s = %s" % (k, rec["cvars_in_force"][k]))
    add("")
    add("--- ACTOR ROSTER IN THE LEVEL (%d) ---" % rec["actors_total"])
    add("# This is the WHOLE level, not a per-frame frustum test: a row that is off-camera is")
    add("# still listed, and a row that is MISSING means the actor is not in the level at all.")
    add("# Both are useful signals; a partial list would read like 'this actor has no material'.")
    for line in rec["actors_in_frame"]:
        add("  %s" % line)
    add("")
    add("--- MATERIAL CENSUS (per-actor, resolved via `unreal`, NOT via the MCP object bridge) ---")
    add("# ObjectTools.get_properties returns null for every object-REFERENCE value through the")
    add("# MCP bridge, which is why the per-actor slot identity was unanswerable that way.")
    add("# Per-actor, not per-material: find the actor that differs from its neighbours and the")
    add("# fault is on THAT ACTOR (an unassigned slot, an override).  If every actor is wrong the")
    add("# same way, the fault is the MATERIAL graph.  That split is the whole point of this block.")
    if rec["material_census"]:
        for r in rec["material_census"]:
            add("  %-34s mesh=%-52s slots=%d" % (r["actor"], r["mesh"], r["slots"]))
            for m in r["materials"]:
                add("      -> %s" % m)
    else:
        add("  (none resolved)")
    add("")
    add("--- MCP CONTRACTS APPLIED ---")
    for c in rec["mcp_contracts_applied"]:
        add("  %s" % c)
    add("")
    add("--- WARNINGS / FAILURES ON THIS SHOT ---")
    for w in rec["warnings"]:
        add("  WARN  %s" % w)
    for f in rec["failures"]:
        add("  FAIL  %s" % f)
    if not rec["warnings"] and not rec["failures"]:
        add("  (none)")
    add("")
    add("--- WHAT THIS FILE DOES NOT SETTLE ---")
    add("#  * Which MATERIAL a surface uses is read here, but a material CAN still be correct and")
    add("#    a surface still look like a placeholder if the SHADER compiled without its textures,")
    add("#    or if the mesh is on a different LOD group than the material expects.")
    add("#  * Editor gizmos leak into every capture even with bShowUI=false (axis widget, nav")
    add("#    buttons, light-bulb sprites, light-bounds wireframes, an ORIGIN widget).  They are not")
    add("#    content.  Ignore them when judging.")
    add("#  * UMG never appears: CaptureViewport renders the EDITOR viewport.")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


# ===========================================================================
# CAPTURE PASS
# ===========================================================================

MCP_CONTRACTS = [
    "CaptureViewport: all SIX annotations keys sent every call (gridSpacing, gridExtent, "
    "gridHeight, maxLabelDistance, classFilter, maxLabels). A partial object fails the schema and "
    "returns a different frame than the one asked for.",
    "annotations.classFilter is a UCLASS refPath (/Script/Engine.StaticMeshActor), never an actor "
    "path -- an actor refPath raises \"is not valid Class for property 'ClassFilter'\".",
    "Payload read at returnValue.image.data. returnValue.image is a DICT, so len() on it is 2 and "
    "looks exactly like an empty capture.",
    "returnValue accepted as an object OR as a JSON string; the transport decides which and the "
    "script says which it got instead of assuming.",
    "text/event-stream unwrapped: the JSON is on a 'data:' line.",
    "Proxies disabled for the loopback endpoint (empty ProxyHandler), matching -NoProxy in the "
    "PowerShell wrapper.",
    "set_actor_transform is NEVER called -- it treats omitted fields as identity and once zeroed "
    "27 actors. SetCameraTransform is used instead, and GetCameraTransform reads it back.",
    "base64 never leaves this process: decoded to bytes, measured, written as .png, and dropped.",
    "One worker thread per run, reused and JOINED in _shutdown before the tick callback is "
    "unregistered; no exit path abandons an in-flight request. A thread per call, never joined, "
    "faulted inside pymalloc and took the editor down on 29.09 -- see "
    "Research/editor_crash_forensics_2026-09-29.md.",
]


def run_pass(level, spec, args):
    """GENERATOR.  The whole capture pass, ticked one step per editor frame."""
    global MCP
    shots = spec["shots"]
    gate_id = next_gate_id(level)
    RESULT["gate_id"] = gate_id
    say("")
    say("  gate_id        : %s" % gate_id)
    say("  shots          : %d" % len(shots))
    say("  artifacts      : %s\\gate_%s_<NN>_<slug>.png + .txt"
        % (SHOTS_DIR, level.lower().replace("l_", "")))
    say("  settle         : %d frames, last kept, %.2fs apart, eps %.2f"
        % (SETTLE_FRAMES, SETTLE_GAP_S, SETTLE_EPS_LUM))
    say("  near-black     : settled mean <= %.1f is reported as a CAMERA bug, not a dark scene"
        % NEAR_BLACK_MEAN)
    say("  transport      : ONE worker thread + editor-tick pump, joined before this run ends")
    say("                    (see the MCP CLIENT banner -- the worker is load-bearing AND joined)")
    say("")

    # --- reach the editor -----------------------------------------------------------------
    try:
        MCP = McpClient()
    except Exception as exc:
        fail("could not construct the MCP client: %s: %s" % (type(exc).__name__, exc))
        return 0
    connected = False
    for attempt in range(1, MCP_REACH_ATTEMPTS + 1):
        try:
            ticket = MCP.connect_beg()
            sid = yield from wait_ticket(ticket)
            yield from wait_ticket(MCP.initialized_beg(sid))
            MCP.session_id = sid
            connected = True
            note("MCP session %s at %s (attempt %d, handshake %.2fs on a worker thread)"
                 % (sid[:12] + "...", MCP_BASE, attempt, ticket.secs()))
            break
        except Exception as exc:
            if attempt == MCP_REACH_ATTEMPTS:
                fail("MCP endpoint %s never answered after %d attempts: %s: %s"
                     % (MCP_BASE, MCP_REACH_ATTEMPTS, type(exc).__name__, _scrub(str(exc))))
            yield from wait_seconds(MCP_REACH_GAP_S, " mcp-retry")
    if not connected:
        return 0

    # --- world, level, roster -------------------------------------------------------------
    try:
        world = editor_world()
    except MissingAPI as exc:
        fail(str(exc))
        return 0
    RESULT["level_load"] = {"package": spec["package"]}
    if load_level(spec["package"]) is None:
        return 0
    yield from wait_seconds(1.0, " level-settle")
    actors = level_actors()

    # ---- GROUND MATERIAL DECISIVE TEST (injected 2026-10-01) --------------------
    # The carried state names this test as decisive and it has never been run:
    #   "visible 10 m tile grid on ground - H1 non-seamless texture vs
    #    H2 VSM/Lumen artifact, UNRESOLVED, decisive test = swap ground slot to
    #    M_MetalPlates006 and re-render same camera"
    # Same camera, same 6-frame settle, same cvar neutralisation. The ONLY
    # difference between this render set and the committed baseline is the ground
    # material, which is what makes the comparison worth anything.
    #
    # NOTHING IS SAVED. This is an in-memory override on editor objects; the
    # process exits without a level save, so L_ParkNight on disk is untouched and
    # the baseline stays authoritative. The before/after materials are printed and
    # recorded so a reviewer can see the swap actually happened rather than
    # assuming the two sets differ for some other reason.
    GROUND_MESH_HINTS = ("ground", "floor", "asphalt", "paving")
    TEST_MAT = "/Game/Art/AC_MetalPlates006/M_MetalPlates006"
    _test_mat = unreal.load_asset(TEST_MAT)
    RESULT["ground_swap"] = {"target": TEST_MAT, "loaded": _test_mat is not None,
                             "actors": []}
    if _test_mat is None:
        say("GROUND SWAP: %s did not load - the two render sets would be identical"
            % TEST_MAT)
    else:
        for _a in actors:
            try:
                _lbl = _a.get_name()
                _mesh = None
                for _p in ("static_mesh_component", "mesh"):
                    try:
                        _c = _a.get_editor_property(_p)
                    except Exception:
                        _c = None
                    if _c is None:
                        continue
                    try:
                        _mesh = _c.get_editor_property("static_mesh")
                    except Exception:
                        _mesh = None
                    if _mesh is not None:
                        break
                if _mesh is None:
                    continue
                _mn = _mesh.get_name().lower()
                if not any(h in _mn or h in _lbl.lower() for h in GROUND_MESH_HINTS):
                    continue
                _comp = _a.get_editor_property("static_mesh_component")
                _mats = list(_comp.get_editor_property("static_materials"))
                _before = [m.material_slot_name for m in _mats]
                _was = [m.material_interface for m in _mats]
                for _i, _m in enumerate(_mats):
                    _comp.set_material(_i, _test_mat)
                _comp.modify()
                _a.modify()
                RESULT["ground_swap"]["actors"].append(
                    {"label": _lbl, "mesh": _mesh.get_name(),
                     "slots": len(_mats), "before": [str(w) for w in _was],
                     "after": [str(_comp.get_material(i)) for i in range(len(_mats))]})
            except Exception as exc:
                RESULT["ground_swap"]["actors"].append(
                    {"error": "%s: %s" % (type(exc).__name__, exc)})
        _n = len(RESULT["ground_swap"]["actors"])
        say("GROUND SWAP: %d ground actor(s) re-slotted to %s (levels are NOT saved)"
            % (_n, TEST_MAT))
        for _r in RESULT["ground_swap"]["actors"]:
            say("   %s  mesh=%s  before=%s  after=%s"
                % (_r.get("label"), _r.get("mesh"), _r.get("before"), _r.get("after")))
    RESULT["actor_roster"] = {"count": len(actors)}
    note("%d actors in the level after load" % len(actors))

    # --- cvars before ---------------------------------------------------------------------
    cvars_before = read_cvars(CVARS_TO_READ)
    RESULT["cvars_before"] = cvars_before
    banner("CVARS IN FORCE BEFORE THE CAPTURE")
    for k in sorted(cvars_before):
        say("  %-42s = %s" % (k, cvars_before[k]))

    temporal, temporal_reason = is_temporal(cvar_int("r.AntiAliasingMethod"))
    dlss = cvar_int("r.NGX.DLSS.Enable")
    RESULT["temporal"] = {
        "active": temporal, "reason": temporal_reason, "dlss_enable": dlss,
        "method": cvars_before.get("r.AntiAliasingMethod"), "neutralised": None,
    }
    say("")
    ctx_actor = console_actor()
    note("console context object: %s"
         % (ctx_actor.get_actor_label() if ctx_actor is not None else "<none>"))
    if temporal or dlss:
        warn("TEMPORAL UPSCALER ACTIVE -- %s; r.NGX.DLSS.Enable=%s" % (temporal_reason, dlss))
        warn("every frame below is a temporal reconstruction with NO history, one frame into a "
             "filter that expects many.  A lattice artefact in these frames is NOT evidence of a "
             "checkerboard material until this is neutralised.")
        neutral = apply_neutral(world, apply=not args.keep_temporal, ctx_actor=ctx_actor)
        RESULT["temporal"]["neutralised"] = (
            all(r.get("ok") is True for r in neutral) if neutral else "NOT ATTEMPTED")
    else:
        note("no temporal upscaler detected (%s; r.NGX.DLSS.Enable=%s).  The frame is still a "
             "reconstruction, but not an accumulating one, so no neutralisation is needed."
             % (temporal_reason, dlss))
        neutral = apply_neutral(world, apply=False, ctx_actor=ctx_actor)
        RESULT["temporal"]["neutralised"] = "n/a -- no temporal upscaler was active"
    report_neutral(neutral, "CVAR NEUTRALISATION" if not args.keep_temporal else "CVAR READ-ONLY (kept)")
    # A cvar that was never APPLIED is exactly as fatal as one that was applied and refused, and
    # the old predicate could not see the difference: it only counted `applied and not ok`, so a
    # console path that no-ops -- which is what a World handed to a WorldContextObject parameter
    # does -- printed "(not applied)" five times and the run carried on capturing TSR + DLSS frames
    # while the sidecar claimed the temporal confound was handled.  The refusal is now total: if
    # we meant to neutralise and a cvar is not verifiably at its neutral value, that is a FAILURE.
    intended = not args.keep_temporal
    refused = [r for r in neutral if intended and not r.get("ok")]
    if refused:
        fail("%d cvar(s) are NOT verifiably at their neutral value: %s.  Until they take, every "
             "frame below is a TEMPORAL RECONSTRUCTION and no material verdict may be read from "
             "them.  Edit by hand:" % (len(refused), ", ".join(r["cvar"] for r in refused)))
        for r in refused:
            why = ("never applied -- " + (r.get("error") or "no error text")) if not r.get("applied") \
                else ("rejected -- " + (r.get("error") or "no error, the cvar is locked at a "
                                        "higher set-by priority"))
            say("      %-34s %s" % (r["cvar"], why))
            say("      %-34s edit %s" % ("", r["ini_hint"]))
    if args.keep_temporal:
        warn("--keep-temporal was passed: the capture is a temporal reconstruction by request. "
             "Every material verdict read from it is provisional.")
    RESULT["cvars_neutral"] = {r["cvar"]: r.get("after") for r in neutral}

    # --- the shot loop --------------------------------------------------------------------
    try:
        os.makedirs(SHOTS_DIR, exist_ok=True)
    except OSError as exc:
        fail("cannot create %s: %s" % (SHOTS_DIR, exc))
        return 0

    ok = 0
    total = len(shots)
    census_rows = None
    for index, shot in enumerate(shots, 1):
        name = shot_name(level, index, shot["slug"])
        shot_warns, shot_fails = [], []
        say("")
        say("-" * 78)
        say("SHOT %d/%d  %s" % (index, total, name))
        say("  %s" % shot.get("note", ""))

        xf = {
            "location": {"x": shot["x"], "y": shot["y"], "z": shot["z"]},
            "rotation": {"pitch": shot["pitch"], "yaw": shot["yaw"], "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0},
        }
        force = bool(args.prove_fail) and index == total
        if force:
            readback, cam_delta, rb_err = None, -1.0, \
                "fault injection: camera read-back skipped on purpose"
        else:
            readback, cam_delta, rb_err = yield from set_camera(xf)
        if rb_err:
            # A camera that did not land where it was asked to land is a FAILURE, never a warning:
            # a frame shot from the wrong place is a confident verdict about the wrong thing.
            shot_fails.append("camera: %s" % rb_err)

        cvars_now = read_cvars(CVARS_TO_READ)
        blob, series, cap_err = yield from capture_settled(xf, force_fail=force)
        if blob is None:
            fail("%s: %s" % (name, cap_err))
            RESULT["shots"].append({"shot": name, "ok": False, "error": cap_err})
            continue

        try:
            stats = luminance_stats(blob)
        except Exception as exc:
            fail("%s: captured but unmeasurable: %s: %s" % (name, type(exc).__name__, exc))
            RESULT["shots"].append({"shot": name, "ok": False, "error": "unmeasurable"})
            continue

        verdict, reason = judge_frame(series, stats)
        if verdict != "OK" and verdict != "OK-BUT-DRIFTING":
            msg = "%s: %s" % (name, reason)
            if args.allow_unsettled and verdict == "EXPOSURE-NOT-SETTLED":
                shot_warns.append(msg + " (downgraded to a warning by --allow-unsettled)")
            else:
                shot_fails.append(msg)

        # Injected 2026-10-01: the ground-swap run must NOT overwrite the committed
        # baseline renders. SLUG_PREFIX separates the two sets on disk, so
        # "metal plates" and "as shipped" can be compared side by side instead of
        # the second run silently replacing the first - which is the same
        # citation/destruction mistake as deleting a log a receipt points at.
        png_path = os.path.join(SHOTS_DIR, SLUG_PREFIX + name + ".png")
        # Written BEFORE the census and before the verdict, deliberately.  The first tick-driven
        # run took one shot and then took the editor down with an EXCEPTION_ACCESS_VIOLATION after
        # shot 2's captures; the artifact order is why shot 1 survived that crash at all.  A frame
        # is the expensive thing, and it is already in hand -- everything after this line is
        # annotation, so nothing that can fail is allowed to sit in front of it.
        try:
            with open(png_path, "wb") as fh:
                fh.write(blob)
        except OSError as exc:
            fail("%s: could not write %s: %s" % (name, png_path, exc))
            RESULT["shots"].append({"shot": name, "ok": False, "error": "png write failed"})
            continue

        if census_rows is None:
            census_rows = material_census(actors)
        else:
            # The census is LEVEL data: every row is identical for every shot in the level, so
            # recomputing it per shot is pure duplicated work and pure duplicated exposure to
            # whatever took the editor down last time.
            pass

        roster = []
        for a in actors:
            try:
                roster.append(a.get_actor_label())
            except Exception:
                try:
                    roster.append(a.get_name())
                except Exception:
                    roster.append("<unnamed>")
        roster.sort()

        rec = {
            "shot": name, "gate_id": gate_id, "order": index, "order_total": total,
            "level": level, "level_package": spec["package"],
            "engine_version": RESULT["engine"], "captured_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                              time.gmtime()),
            "png_path": png_path,
            "cam_x": shot["x"], "cam_y": shot["y"], "cam_z": shot["z"],
            "cam_pitch": shot["pitch"], "cam_yaw": shot["yaw"], "cam_roll": 0.0,
            "camera_fov": (readback or {}).get("cameraFOV", "n/a") if isinstance(readback, dict)
                          else "n/a",
            "camera_readback_ok": rb_err is None,
            "camera_readback_delta_cm": cam_delta,
            "camera_readback_error": rb_err or "",
            "note": shot.get("note", ""),
            "mean_lum_series": series,
            "exposure_settled": verdict not in ("EXPOSURE-NOT-SETTLED",),
            "settle_delta": abs(series[-1] - series[-2]) if len(series) >= 2 else -1.0,
            "frame_verdict": verdict, "frame_verdict_reason": reason,
            "temporal_active": temporal, "temporal_reason": temporal_reason,
            "temporal_neutralised": RESULT["temporal"]["neutralised"],
            "temporal_set_results": neutral,
            "cvars_in_force": cvars_now,
            "actors_total": len(roster), "actors_in_frame": roster,
            "material_census": census_rows,
            "mcp_contracts_applied": MCP_CONTRACTS,
            "warnings": shot_warns, "failures": shot_fails,
        }
        rec.update(stats)
        txt_path = os.path.join(SHOTS_DIR, SLUG_PREFIX + name + ".txt")
        try:
            write_sidecar(txt_path, rec)
        except OSError as exc:
            fail("%s: png written but the sidecar failed: %s" % (name, exc))
            RESULT["shots"].append({"shot": name, "ok": False, "error": "sidecar write failed"})
            continue

        for m in shot_fails:
            fail(m)
        for m in shot_warns:
            warn(m)
        say("  frame_verdict  : %s" % verdict)
        say("  mean_lum series: %s" % ", ".join("%.2f" % v for v in series))
        say("  lum mean/min/max/p05/p95: %.2f / %.2f / %.2f / %.2f / %.2f"
            % (stats["lum_mean"], stats["lum_min"], stats["lum_max"],
               stats["lum_p05"], stats["lum_p95"]))
        say("  png           : %s (%dx%d, %d bytes)" % (png_path, stats["png_w"], stats["png_h"],
                                                      stats["png_bytes"]))
        say("  sidecar       : %s" % txt_path)
        ok += 1
        RESULT["shots"].append({"shot": name, "ok": True, "verdict": verdict,
                                "mean_lum": stats["lum_mean"], "png": png_path, "txt": txt_path})

    # --- restore -----------------------------------------------------------------------------
    banner("RESTORING CVARS")
    back = restore_cvars(world, cvars_before, ctx_actor=ctx_actor)
    for r in back:
        if not r.get("applied"):
            say("  %-34s was %-12s NOT RESTORED (%s)" % (r["cvar"], _fmt(r.get("before")),
                                                        r.get("error")))
            warn("%s could not be restored: %s" % (r["cvar"], r.get("error")))
            continue
        if r.get("ok"):
            say("  %-34s was %-12s now %-12s restored" % (r["cvar"], _fmt(r.get("before")),
                                                         _fmt(r.get("after"))))
        else:
            say("  %-34s was %-12s now %-12s DIFFERS" % (r["cvar"], _fmt(r.get("before")),
                                                         _fmt(r.get("after"))))
            warn("%s did not return to its pre-run value (was %s, now %s).  This is a session cvar, "
                 "not a config write, so the next editor launch is unaffected -- but this editor "
                 "session now differs from the one the gate was run against."
                 % (r["cvar"], _fmt(r.get("before")), _fmt(r.get("after"))))
    after = read_cvars(CVARS_TO_READ)
    RESULT["cvars_after"] = after
    return ok


# ===========================================================================
# DRY REPORT
# ===========================================================================

def dry_report(argv, args):
    banner("DRY RUN -- capture_eyes_gate.py   MODE=%s" % MODE)
    say("no `unreal` import, no MCP call, no file written.  This is the preflight a lane runs")
    say("before it is allowed to take the editor.")

    banner("1. WHAT THE GATE DOES, IN ORDER")
    say("  1  reach the MCP endpoint at %s and open a session" % MCP_BASE)
    say("  2  load the level, then read the actor roster")
    say("  3  read the cvars in force and decide whether a temporal upscaler is active")
    say("  4  if it is, apply a documented non-temporal set, READ EVERY VALUE BACK, and FAIL if a")
    say("     cvar refused -- a silent no-op here is what produced two contradictory verdicts")
    say("  5  per shot: SetCameraTransform, then GetCameraTransform to read it back, then %d"
        % SETTLE_FRAMES)
    say("     captures of the motionless camera, keeping only the LAST")
    say("  6  measure Rec.601 luminance of EVERY settle frame and print the whole ramp")
    say("  7  write gate_<level>_<NN>_<slug>.png plus a sidecar .txt carrying the numbers")
    say("  8  restore every cvar it changed and report whether each one actually came back")
    say("  9  non-zero exit if any named shot could not be captured")

    banner("2. THE EXPOSURE RULE")
    say("  CaptureViewport renders ONE instantaneous frame.  r.DefaultFeature.AutoExposure is ON")
    say("  (Config/DefaultEngine.ini:261) and neither PostProcessVolume_0 overrides anything")
    say("  tonal, so a single frame reflects the eye's history, not the scene.")
    say("  This harness therefore takes %d captures and keeps the last (%.1fs apart)."
        % (SETTLE_FRAMES, SETTLE_GAP_S * (SETTLE_FRAMES - 1)))
    say("  Settled means the last two captures agree to within %.2f of mean luminance." % SETTLE_EPS_LUM)
    say("  The full ramp is in the sidecar so a reader can SEE the convergence, not take it on")
    say("  trust.")
    say("  A settled frame whose mean is <= %.1f is reported as NEAR-BLACK-CHECK-FRAME and FAILS."
        % NEAR_BLACK_MEAN)
    say("  Reason (docs/topic/tooling-contracts.md section 5): an odd capture is a camera bug")
    say("  until proven otherwise.  Look-at yaw was computed backwards once and six frames were")
    say("  read as \"he is too dark\" when he was not in shot at all.")

    banner("3. THE TEMPORAL CONFOUND, AND WHY IT GATES THE MATERIAL VERDICT")
    say("  Project state, measured on disk:")
    say("    Config/DefaultEngine.ini:270  r.AntiAliasingMethod=4   (AAM_TSR)")
    say("    Config/DefaultEngine.ini:391  r.AntiAliasingMethod=4   (SAME KEY, WRITTEN TWICE)")
    say("    Config/DefaultEngine.ini:269  r.TemporalAA.Upsampling=True")
    say("    Config/DefaultEngine.ini:485  r.NGX.DLSS.Enable=1       (DLSS master switch)")
    say("    Config/DefaultEngine.ini:584-586  bEnableDLSSIn[Editor|PlayInEditor]Viewports=True")
    say("    Config/DefaultScalability.ini:662  r.TSR.History.ScreenPercentage=200")
    say("      ^ CORRECTION: that last one is NOT in DefaultEngine.ini.  It is tier")
    say("        [AntiAliasingQuality@3], so it only applies when that quality level is active.")
    say("        The UNCONDITIONAL lines are :270 and :485.")
    say("")
    say("  Engine's own predicate, not a heuristic -- Runtime/Engine/Public/SceneUtils.h:44-54:")
    say("      AAM_None=0 AAM_FXAA=1 AAM_TemporalAA=2 AAM_MSAA=3 AAM_TSR=4 AAM_SMAA=5")
    say("    and SceneUtils.h:56-60 IsTemporalAccumulationBasedMethod() is true for 2 and 4 only.")
    say("  So a frame is a temporal reconstruction iff r.AntiAliasingMethod is 2 or 4.")
    say("")
    say("  WHY THIS GATES THE VERDICT: one lane measured a regular lattice from autocorrelation")
    say("  and called it a checkerboard placeholder; a competing lane proved the material graphs")
    say("  were clean.  Both were measuring an accumulating filter with no history.  NEITHER")
    say("  VERDICT IS TRUSTWORTHY until the cvar set below is verified in force.  The per-actor")
    say("  vs per-material split (some actors, not others, same level, same instant) is a third")
    say("  fact that neither reading explains, and the sidecar now carries the per-actor material")
    say("  census that settles it.")
    say("")
    say("  The neutral set this script applies for the duration of the capture, and restores after:")
    for cvar, want, why, ini_hint in NEUTRAL_SET:
        say("    %-34s = %-5s  %s" % (cvar, want, why))
        say("    %-34s   if refused: %s" % ("", ini_hint))
    say("")
    say("  THE LIMIT, STATED PLAINLY.  Config/DefaultEngine.ini:270 and :485 are project settings,")
    say("  so a console set can be REJECTED for priority and return no error -- DefaultEngine.ini")
    say("  :150-162 records that exact shape for a sibling cvar ('SetByGameSetting').  The script")
    say("  reads every value back, and a refused set is a FAILURE.  When that happens the operator")
    say("  must edit the cited ini lines by hand and restart the editor.  The script will NOT")
    say("  emit a temporal frame and call it art.  (There is no MCP cvar setter to fall back on:")
    say("  EditorToolset.EditorAppToolset has SearchCVars -- read only -- and no console exec.)")

    banner("4. SHOT TABLE (a name is a contract: the same name means the same pose)")
    for lvl in sorted(LEVELS):
        spec = LEVELS[lvl]
        say("")
        say("  %s  ->  %s" % (lvl, spec["package"]))
        if spec.get("PENDING"):
            say("      PENDING -- %s" % spec["PENDING"])
            say("      A REAL run against this level FAILS immediately and captures nothing.")
            continue
        for i, s in enumerate(spec["shots"], 1):
            say("      %-34s x=%-9.1f y=%-9.1f z=%-9.1f yaw=%-6.1f pitch=%-6.1f"
                % (shot_name(lvl, i, s["slug"]), s["x"], s["y"], s["z"], s["yaw"], s["pitch"]))
            say("          %s" % s["note"])
    say("")
    say("  default level: %s" % DEFAULT_LEVEL)

    banner("5. MCP CONTRACTS THIS SCRIPT HANDLES")
    for c in MCP_CONTRACTS:
        say("  - %s" % c)
    say("")
    say("  NOT HANDLED, AND WHY:")
    say("  - ObjectTools.get_properties returning null for every object-REFERENCE value is NOT")
    say("    worked around on the MCP side; the census is done through `unreal` instead, where")
    say("    PyWrapperObject.cpp:1132 get_editor_property and MeshComponent.h:118-119")
    say("    GetNumMaterials/GetMaterial serialise the same references without loss.")
    say("  - The cvar setter trap is NOT handled silently.  There is no MCP cvar setter, so if the")
    say("    in-editor console path is also unavailable the script FAILS and names the ini lines.")

    banner("6. SELF-CHECKS AVAILABLE STANDALONE")
    say("  py_compile :  %s -m py_compile _staging/build/capture_eyes_gate.py" % PY_STANDALONE)
    say("  dry run    :  %s _staging/build/capture_eyes_gate.py" % PY_STANDALONE)
    say("  fail path  :  %s _staging/build/capture_eyes_gate.py --prove-fail" % PY_STANDALONE)
    say("               (exits NON-ZERO through the same accounting a REAL run uses)")
    say("  no-unreal  :  import a module named 'unreal' that raises, then run the dry path;")
    say("               it must still exit 0, because DRY never imports it.")

    banner("7. TO GO LIVE")
    say("  1. Set MODE = \"REAL\" at the top of this file.  The editor forwards neither argv nor")
    say("     the environment, so this constant is the only switch that arrives.")
    say("  2. kill -> build -> relaunch, per AGENTS.md 2.3.  UBT refuses to run while the editor")
    say("     holds the Live Coding mutex, and exactly ONE lane may own the editor this wave.")
    say("  3. Give the editor lane EXACTLY:")
    say("       UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject ^")
    say("         -ExecutePythonScript=E:/GNight/_staging/build/capture_eyes_gate.py")
    say("  4. Read the SIDEcar, not the image, and only then open the PNG.")
    say("")
    say("=" * 78)
    say("DRY RUN COMPLETE  --  nothing written, no `unreal` imported, no MCP call made")
    if args.prove_fail:
        say("")
        say("--prove-fail: injecting one uncapturable shot into the real accounting path.")
        probe_slug = "FAILPROBE"
        probe_name = shot_name(args.level, len(LEVELS[args.level]["shots"]), probe_slug)
        say("  injected shot : %s (last of the table)" % probe_name)
        say("  cause         : the capture function is forced to fail, exactly as it would on a")
        say("                 transport error, a null payload, or an unreachable editor")
        say("  " + "-" * 74)
        # Go through the SAME recorder and the SAME exit predicate the REAL shot loop uses, so
        # this proves the fail path and not a parallel one.  In run_pass() a capture that returns
        # None is recorded by fail() and appended with ok=False; main() then returns
        # `1 if FAILS else 0`.  Both are reproduced here verbatim.
        fail("%s: fault injection -- the capture was asked to fail on purpose" % probe_name)
        RESULT["shots"].append({"shot": probe_name, "ok": False,
                                "error": "fault injection: this capture was asked to fail"})
        say("")
        say("  FAILS now holds %d entr(ies); the exit code is the same predicate main() uses."
            % len(FAILS))
        return 1 if FAILS else 0
    say("=" * 78)
    return 0


# ===========================================================================
# LEDGER + MAIN
# ===========================================================================

def dump_ledger():
    RESULT["capabilities"] = dict((k, list(v)) for k, v in CAPS.items())
    RESULT["warnings_count"] = len(WARNS)
    RESULT["failures_count"] = len(FAILS)
    RESULT["mcp_contracts_applied"] = MCP_CONTRACTS
    try:
        with open(LEDGER_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=2, ensure_ascii=False, default=str)
        say("")
        say("ledger -> %s" % LEDGER_JSON)
    except OSError as exc:
        warn("could not write the ledger (%s); the per-shot sidecars are still complete" % exc)


def main(argv):
    ap = argparse.ArgumentParser(
        description="Deterministic eyes gate for Night with Grandpa: settles exposure, neutralises "
                    "the temporal-upscaler confound, and emits a PNG plus a sidecar that carries "
                    "the numbers a verdict needs.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="plan only, standalone, writes nothing (this is the MODE=DRY default)")
    ap.add_argument("--real", action="store_true",
                    help="capture.  Needs the editor.  NOTE: under -ExecutePythonScript= this flag "
                         "never arrives; set the MODE constant at the top instead.")
    ap.add_argument("--level", default=DEFAULT_LEVEL, choices=sorted(LEVELS),
                    help="which level's shot table to run (default: %(default)s)")
    ap.add_argument("--keep-temporal", action="store_true",
                    help="do NOT neutralise the cvars; the run is then a temporal reconstruction by "
                         "request and every material verdict read from it is provisional")
    ap.add_argument("--allow-unsettled", action="store_true",
                    help="downgrade EXPOSURE-NOT-SETTLED from a failure to a warning.  Do not use "
                         "this to make a gate pass; it exists to show a moving ramp, not to hide one")
    ap.add_argument("--prove-fail", action="store_true",
                    help="DRY only.  Injects one uncapturable shot through the real accounting path "
                         "and exits NON-ZERO.  Proves the fail path without an editor.")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= this process's sys.argv is
    # Unreal's own command line, which carries options argparse has never heard of.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong to "
             "Unreal, not to this script: %s" % (len(unknown), " ".join(unknown[:4])))

    if not args.dry_run and not args.real:
        if MODE == "REAL":
            args.real = True
            note("mode REAL, from the MODE constant in this file.")
        elif MODE == "DRY":
            args.dry_run = True
            note("mode DRY, from the MODE constant in this file (the safe default). "
                 "Nothing will be written.")
        else:
            args.dry_run = True
            note("MODE reads %r, which is neither REAL nor DRY; defaulting to DRY. "
                 "Nothing will be written." % MODE)
    RESULT["mode"] = "REAL" if args.real else "DRY"
    RESULT["level"] = args.level
    t0 = time.time()
    RESULT["started_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    if args.dry_run:
        return dry_report(argv, args)

    # ------------------------------------------------------------------ real
    # Everything above this line is identical for DRY and REAL.  Below it the run becomes a
    # GENERATOR, because on the game thread the only way to wait for the MCP listener is to return
    # to the editor's tick -- see the MCP CLIENT banner for the measurement that forces this.
    spec = LEVELS[args.level]
    if spec.get("PENDING") and args.level in RUN_LEVELS:
        fail("%s has no shot table: %s  The harness will not invent camera coordinates -- a")
        fail("fabricated pose produces a confident verdict about a frame nobody asked for.  Add")
        fail("the poses to LEVELS in this file, cite their source, and drop the PENDING key.")
        RESULT["elapsed_s"] = round(time.time() - t0, 2)
        dump_ledger()
        return 1
    if args.level not in RUN_LEVELS:
        note("--level %s is not in RUN_LEVELS %s; RUN_LEVELS decides what a REAL run covers, "
             "because the editor forwards no argv.  Falling back to RUN_LEVELS."
             % (args.level, list(RUN_LEVELS)))
    return real_run(args, t0)


def real_run(args, t0):
    """GENERATOR.  The REAL path, one editor frame per yield.  Returns the exit code.

    One MCP session and one cvar neutralisation serve every level in RUN_LEVELS: the level is
    reloaded between passes, and the roster, census and cvars are re-read per level, but opening a
    second session would only re-run the handshake the tick pump has already proven works.
    """
    banner("REAL RUN -- capture_eyes_gate.py   MODE=%s" % MODE)
    say("writes only %s\\gate_*.png, %s\\gate_*.txt and %s"
        % (SHOTS_DIR, SHOTS_DIR, LEDGER_JSON))
    say("touches no .uasset, no .umap, no Config/ and no Source/ file.  Cvar writes are session")
    say("only and are restored before this script returns.")
    say("")
    say("levels         : %s" % ", ".join(RUN_LEVELS))
    say("TRANSPORT: the HTTP POST runs on ONE worker thread and this run is pumped from a slate")
    say("post-tick callback, because the MCP listener is pumped from the game thread.  Measured:")
    say("tcp accept 0.0 s, initialize timed out at 20 s, served one frame after the block cleared.")
    say("THREAD LIFETIME: exactly one worker, reused for every request, JOINED in _shutdown before")
    say("the tick callback is unregistered.  A worker per call, never joined, is what took the")
    say("editor down on 29.09; see the MCP CLIENT banner and Research/editor_crash_forensics.")

    need("unreal", require_editor())
    try:
        RESULT["engine"] = need("get_engine_version", probe("get_engine_version",
                                                             "SystemLibrary", "get_engine_version"))()
    except MissingAPI as exc:
        fail(str(exc))
        RESULT["elapsed_s"] = round(time.time() - t0, 2)
        dump_ledger()
        return 1
    say("engine          : %s" % RESULT["engine"])
    if not str(RESULT["engine"]).startswith("5.8"):
        warn("engine version is %r, not 5.8.x.  The engine facts cited in this file were read from")
        warn("5.8.3; a different major may have moved them.")

    ok = 0
    RESULT["per_level"] = []
    try:
        for level in RUN_LEVELS:
            spec = LEVELS.get(level)
            if spec is None or spec.get("PENDING"):
                warn("skipping %s: %s" % (level, (spec or {}).get("PENDING", "no such level")))
                continue
            before = len(FAILS)
            say("")
            banner("LEVEL PASS -- %s  (%s)" % (level, spec["package"]))
            got = yield from run_pass(level, spec, args)
            ok += got
            RESULT["per_level"].append({"level": level, "shots_captured": got,
                                        "new_failures": len(FAILS) - before})
    except MissingAPI as exc:
        fail(str(exc))

    banner("CAPABILITY REPORT")
    if not CAPS:
        say("  (nothing probed)")
    for k in sorted(CAPS):
        say("  %-34s %-8s %s" % (k, CAPS[k][0], CAPS[k][1]))

    RESULT["elapsed_s"] = round(time.time() - t0, 2)
    say("")
    say("REAL RUN COMPLETE  --  %.1f s, %d shots captured, %d warnings, %d failures"
        % (RESULT["elapsed_s"], ok, len(WARNS), len(FAILS)))
    say("")
    say("HOW TO READ THE RESULT")
    say("  1. Open every sidecar FIRST.  frame_verdict must be OK before the image means anything.")
    say("  2. temporal_neutralised must be True.  If it is False, no material verdict may be read")
    say("     from these frames -- fix the cvars (the sidecar names the ini lines) and re-run.")
    say("  3. Then read material_census per actor.  One actor on a different material than its")
    say("     neighbours is a PER-ACTOR fault (an unassigned slot, an override).  Every actor on")
    say("     a wrong material is a PER-MATERIAL fault (the graph itself).  That split is the")
    say("     whole point of the census column.")
    say("  4. Editor gizmos leak into every capture even with bShowUI=false.  Not content.")
    dump_ledger()
    if FAILS:
        say("")
        say("*** NOT CLEAN.  The exit code is non-zero and the ledger lists every failure. ***")
    return 1 if FAILS else 0


# ===========================================================================
# TICK PUMP -- the only correct way to run a generator on the game thread
# ===========================================================================

RUN_DONE = os.path.join(SHOTS_DIR, "_gate_run_done.json")


def drive(gen, tag="gate"):
    """Pump `gen` from a slate post-tick callback until it raises StopIteration.

    Why a tick callback and not a loop: the MCP listener is serviced during the editor's tick
    (measured -- see the MCP CLIENT banner), so the game thread has to be back in the frame loop
    for ANY request to be answered.  A `while not done: time.sleep(0.01)` here would reproduce the
    exact deadlock this file was rewritten to remove, with a smaller stack trace.

    Also sets KeepPythonScriptAlive.  EditorPythonExecuter.cpp:71-78 calls QUIT_EDITOR on the
    first tick after the script returns unless that flag is true, so without it the editor closes
    before the first capture is even requested.  That is the second half of "why did my run stop".
    """
    state = {"frames": 0, "last": None, "finished": False, "code": None, "granted": False}

    # Outside the editor there is no tick to be driven by, and no editor to serve the listener.
    # Drain the generator synchronously instead so require_editor()'s SystemExit -- which explains
    # exactly how to launch a real run -- reaches the operator instead of vanishing into a callback.
    if "unreal" not in sys.modules:
        try:
            import unreal                                   # noqa: F401 - presence check only
        except ImportError:
            say("")
            say("no `unreal` module: this process is not the editor, so the run cannot be ticked")
            say("and the MCP listener has no thread to be served from.  Falling through to the")
            say("normal startup checks, which will say how to launch a real run.")
            try:
                return gen.send(None)
            except StopIteration as stop:
                return stop.value

    def _tick(_delta):
        state["frames"] += 1
        if state["finished"]:
            return
        try:
            state["last"] = next(gen)
        except StopIteration as stop:
            state["finished"] = True
            state["code"] = stop.value
            _shutdown(tag, state)
            return
        except Exception as exc:
            state["finished"] = True
            fail("tick pump: %s: %s" % (type(exc).__name__, _scrub(str(exc))))
            traceback.print_exc()
            _shutdown(tag, state)
            return
        # A watchdog, not a timeout on the MCP calls: if the run somehow never finishes, say so in
        # a file rather than sitting there holding the editor forever.  It does NOT abandon the run
        # on expiry.  The first expiry grants GATE_GRACE_FRAMES more ticks so a request in flight
        # can RESOLVE, because ending a tick-pump run with a worker mid-socket is the 29.09 crash
        # this file used to walk into on its way out.
        if state["frames"] > GATE_MAX_FRAMES:
            if not state["granted"]:
                state["granted"] = True
                fail("tick pump exceeded %d frames; granting %d more (%d s at 60 fps) so an "
                     "in-flight request can RESOLVE instead of being abandoned with a live worker"
                     % (GATE_MAX_FRAMES, GATE_GRACE_FRAMES, GATE_GRACE_FRAMES // 60))
            elif state["frames"] > GATE_MAX_FRAMES + GATE_GRACE_FRAMES:
                state["finished"] = True
                fail("tick pump exceeded %d + %d frames; the run is being stopped.  Whatever "
                     "request was in flight did not resolve inside the full MCP timeout."
                     % (GATE_MAX_FRAMES, GATE_GRACE_FRAMES))
                _shutdown(tag, state)

    try:
        unreal_mod = sys.modules.get("unreal")
        if unreal_mod is None:
            import unreal as unreal_mod          # noqa: F811 - deliberate rebind inside function
        # UEditorPythonScriptingLibrary is declared with meta=(ScriptName="EditorPythonScripting"),
        # so the Python binding is `unreal.EditorPythonScripting` -- asking for the C++ class name
        # raises AttributeError and the editor then quits on the next tick with the run half dead.
        eps = None
        for attr in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
            eps = getattr(unreal_mod, attr, None)
            if eps is not None:
                break
        if eps is None:
            raise AttributeError(
                "neither unreal.EditorPythonScripting nor unreal.EditorPythonScriptingLibrary is "
                "exposed in this build; the editor would quit on the next tick and the run could "
                "never complete (EditorPythonExecuter.cpp:71-78)")
        eps.set_keep_python_script_alive(True)
        note("unreal.%s.set_keep_python_script_alive(True) -- the editor will NOT auto-quit after "
             "this script (EditorPythonExecuter.cpp:71-78)" % attr)
        handle = unreal_mod.register_slate_post_tick_callback(_tick)
    except Exception as exc:
        fail("could not register the post-tick callback: %s: %s" % (type(exc).__name__, exc))
        state["finished"] = True
        state["code"] = 1
        _shutdown(tag, state)
        return 1
    state["handle"] = handle
    note("post-tick callback registered; the run is now driven by the editor frame loop")
    return 0


def _shutdown(tag, state):
    """Unhook, record how the run ended, and leave the editor alone.  The caller kills it.

    THE WORKER IS RETIRED FIRST, and that order is the whole of the 29.09 fix.  The join has to
    happen while the editor is still alive and while this function is still running inside its
    frame callback.  Unhook first and the thread is orphaned with nothing left to report on it --
    which is exactly the state the crash bundle was taken in.
    """
    joined, why = True, "no MCP client was ever constructed, so no thread existed"
    if MCP is not None:
        try:
            joined, why = MCP.retire_worker()
        except Exception as exc:                # never let teardown raise: it would strand the tick
            joined, why = False, "retire_worker raised %s: %s" % (type(exc).__name__, exc)
    if joined:
        say("worker thread   : %s -- no python thread outlived this run" % why)
    else:
        fail("WORKER THREAD NOT JOINED -- %s.  This run did NOT exit cleanly, and the 29.09 "
             "use-after-free is NOT closed for it." % why)
    try:
        unreal_mod = sys.modules.get("unreal")
        if state.get("handle") is not None and unreal_mod is not None:
            unreal_mod.unregister_slate_post_tick_callback(state["handle"])
    except Exception:
        pass
    rec = {
        "tag": tag,
        "frames": state["frames"],
        "last_yield": state["last"],
        "exit_code": state["code"],
        "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "gate_id": RESULT.get("gate_id"),
        "shots": RESULT.get("shots"),
        "failures": RESULT.get("failures"),
        "warnings_count": len(WARNS),
        # Read this first if the crash comes back: False here means a live thread left the run.
        "worker_thread_joined": joined,
        "worker_thread_note": why,
    }
    try:
        with open(RUN_DONE, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, indent=2, default=str)
    except OSError as exc:
        say("could not write %s: %s" % (RUN_DONE, exc))
    say("")
    say("TICK PUMP FINISHED  --  %d frames, exit code %s" % (state["frames"], state["code"]))
    say("run record -> %s" % RUN_DONE)


if __name__ == "__main__":
    try:
        _ret = main(sys.argv[1:])
        # A REAL run returns a generator; a DRY run returns an int.  Both are honest, and the
        # difference is the fix, not an accident: only the in-editor path has to stay responsive.
        if isinstance(_ret, types.GeneratorType):
            drive(_ret)
        else:
            sys.exit(_ret)
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(2)
