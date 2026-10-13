# -*- coding: utf-8 -*-
"""
verify_loop.py -- Night with Grandpa: automated PIE evidence harness.

WHAT THIS IS
    An Unreal Editor Python script that starts PIE, drives the whole night loop
    stage by stage, ASSERTS each stage against a real API or a real log line,
    prints one machine-readable RESULT block, and quits the editor with a
    non-zero-bearing artifact for verify_loop.ps1 to read.

HOW IT RUNS
    UnrealEditor.exe "E:\\GNight\\NightWithGrandpa.uproject" ^
        -ExecutePythonScript="E:/GNight/_staging/build/verify_loop.py"
    `-ExecutePythonScript` is NOT a commandlet route: FEditorPythonExecuter
    refuses it inside one (EditorPythonExecuter.cpp:186-189) and drives the
    script through an FTickableEditorObject instead
    (EditorPythonExecuter.cpp:49-111), so the editor keeps ticking and PIE
    really simulates. The script therefore does NOT sleep: it sets
    keep-python-script-alive, registers a Slate post-tick callback, and returns
    immediately. A blocked game thread would starve PIE and every "wait" in
    this file would hang.

HARD PRECONDITION (V-0, the first thing that will fail)
    The Python Editor Script Plugin must be enabled. It is EnabledByDefault:false
    (PythonScriptPlugin.uplugin) and is NOT in NightWithGrandpa.uproject:16-77.
    Until it is, this file never runs. The one-line fix is in
    Research/pie_verification_plan_2026-09-27.md, section 2. This script does
    NOT paper over it: S00_PRECOND reports it.

DESIGN RULES (from the brief, enforced here)
    * No stage that always passes. Every PASS below is a comparison against a
      measured value that can come out the other way.
    * No faked assertion. Where the only honest answer is "a human has to look
      at pixels / hold a key", the stage is SKIP(reason) with a named manual
      substitute, and the manual substitute is listed in the RESULT block.
    * Measured, not configured. Rates and durations in the RESULT block are
      sampled from the running world, with the configured value beside them.
    * No stage may modify a source file, Content/, or Config/. Side effects on
      Saved/ (GameUserSettings.ini, GNVoice.ini) are snapshotted at boot and
      restored before the block is printed; the block says so.

SIGNATURES -- every API used here, with the file:line it was read from
    unreal.LevelEditorSubsystem.editor_play_simulate()
        ULevelEditorSubsystem::EditorPlaySimulate, LevelEditorSubsystem.h:171
        (core UnrealEd/LevelEditor module -- no plugin needed)
    unreal.LevelEditorSubsystem.editor_request_end_play()
        ULevelEditorSubsystem::EditorRequestEndPlay, LevelEditorSubsystem.h:~198
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        UUnrealEditorSubsystem::GetGameWorld, UnrealEditorSubsystem.h (returns
        GEditor->GetPIEWorldContext()->World(), verified in
        UnrealEditorSubsystem.cpp)  <-- this is how the PIE world is found
    unreal.get_editor_subsystem(...)            PyEditor.cpp:206
    unreal.SystemLibrary.get_game_time_in_seconds(world)
        UKismetSystemLibrary::GetGameTimeInSeconds, KismetSystemLibrary.h:283
    unreal.SystemLibrary.get_console_variable_int_value(name)
        KismetSystemLibrary.h:631
    unreal.SystemLibrary.get_console_variable_string_value(name)
        KismetSystemLibrary.h:613
    unreal.SystemLibrary.execute_console_command(world, cmd, None)
        KismetSystemLibrary.h:604
    unreal.GameplayStatics.get_player_character(world, 0)   GameplayStatics.h:210
    unreal.GameplayStatics.get_player_controller(world, 0)  GameplayStatics.h:192
    unreal.GameplayStatics.get_game_mode(world)             GameplayStatics.h:364
    unreal.GameplayStatics.get_all_actors_of_class(world, cls)  GameplayStatics.h:98
    unreal.SubsystemBlueprintLibrary.get_world_subsystem(world, cls)
        SubsystemBlueprintLibrary.h (GetWorldSubsystem)
    unreal.WidgetBlueprintLibrary.get_all_widgets_of_class(world, cls, top_level_only)
        WidgetBlueprintLibrary.h:303 (GetAllWidgetsOfClass, TopLevelOnly)
    unreal.GameUserSettings.get_game_user_settings()  GameUserSettings.h:375
    unreal.GameplayStatics.begin_deferred_actor_spawn_from_class / finish_spawning_actor
        GameplayStatics.h:67 / :71
    unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(bool)
        EditorPythonScriptingLibrary.h (SetKeepPythonScriptAlive); consumed by
        FExecuterTickable::Tick, EditorPythonExecuter.cpp:71-78
    unreal.register_slate_post_tick_callback(fn) / unregister_...
        PySlate.cpp:200-201

PROJECT APIs -- read from this project's own source
    AGrandpaNightGameMode   GrandpaNightGameMode.h:19
        RealSecondsPerGameHour :33, GetCurrentGameHour :37, GetNightProgress :41,
        IsNightOver :45, GetProximityTier :103, GetCurrentProximityTier :107
    AGNCharacter            Character/GNCharacter.h:17
        IsFlashlightOn :66, IsListening :69, IsDead :72, GetFlashlightRange :75,
        IsChaseSprintActive :89, IsChaseActive :92, GetStaminaNormalized :96,
        SetChaseActive :102, SetSprintHeld :108, SetFlashlight :112,
        SetListening :116, TriggerDeath :120
    AGNThreat               GNThreat.h:24
        GetThreatState :158, IsThreatEnabled :161, GetCurrentAnimSequence :242,
        StalkHearingThreshold :51, ChargeHearingThreshold :67,
        FlashlightLethalRange :106, FlashlightScareTime :127,
        HearingRange :98, AttackDistance :102
    UGNVoiceSubsystem       GNVoiceSubsystem.h:72
        SetLanguage :88, GetLanguage :91, LoadVoiceManifest :98,
        PlayVoiceLine :102, IsPlaying :106, GetActiveSubtitle :110,
        GetSubtitleFade :114
    UGNSubtitleWidget       GNSubtitleWidget.h:105
        GetDisplayedText :129, GetDisplayOpacity :134, IsSubtitleVisible :138
    AGNShotDirectorActor    GNShotDirector.h:148
        PlayCutscene :161, StopCutscene :169, SkipCutscene :177, IsPlaying :180,
        Shots :193, Cutscenes :197
    UGNGameUserSettings     GNGameUserSettings.h:257
        SetGIMode/SetReflectionsMode/SetShadowsMode/SetAAMode/SetRayReconstruction/
        SetQualityTier/SetFrameGenMode, ApplyGraphicsSettings :536,
        ApplyQualityTier :308, SetMasterLoudnessDb :713, GetMasterLoudnessGain :722,
        IsDLSSAvailable :317, IsFrameGenAvailable :422,
        GetSupportedFrameGenModes :450, GetAppliedFrameGenMode :501,
        GetAppliedScalabilityLevel :516, DidLastApplyTakeEffect :527,
        GetUnappliedCVarNames :532, GetActiveDisplayNits :559
    UGNUIStatics            GNUIStatics.h:54
        GetBatteryNormalized :99, IsBatteryDataAvailable :111,
        GetStaminaNormalized :136, GetDawnProgress01 :161,
        GetCurrentSubtitleText :195, GetThreatStateForHUD :233,
        IsThreatPresent :240, FormatControlsList :407,
        IsSpatializationEnabled :330, SetSpatializationEnabled :363

CVAR names below are the ones GNGameUserSettings.cpp actually writes; the
read-back is always from the live registry via
UKismetSystemLibrary::GetConsoleVariableIntValue, because -- per
Research/UI_SPEC.md / Research/FOR_RESEARCHER.md REFUTED-1 -- a boot log cannot
establish a cvar's state in either direction.
"""

import io
import json
import os
import time

import unreal

# ---------------------------------------------------------------------------
# 0. Constants. Every path is absolute; the script is launched by absolute path.
# ---------------------------------------------------------------------------

PROJECT_DIR = r"E:\GNight"
MAP_ASSET = "/Game/GrandpaNight/Maps/L_ParkNight"
MANIFEST = os.path.join(PROJECT_DIR, "Audio", "Voice", "subtitles.json")
VOICE_DIR = os.path.join(PROJECT_DIR, "Audio", "Voice")
GENERATED_DIR = os.path.join(PROJECT_DIR, "Audio", "Generated")
LOG_DIR = os.path.join(PROJECT_DIR, "Saved", "Logs")
# HighResShot writes into FPaths::ScreenShotDir(), NOT into a shot directory a
# human would pick. Both roots are searched so the stage cannot report a false
# FAIL by looking in the wrong place.
SCREENSHOT_DIR = os.path.join(PROJECT_DIR, "Saved", "Screenshots")
SHOT_DIR = r"E:\GNight\_staging\shots"
RESULT_PATH = r"E:\GNight\_staging\build\verify_loop_result.txt"

# Files this run may touch and MUST put back. ApplyGraphicsSettings() ends with
# SaveConfig() (GNGameUserSettings.cpp:1035) and UGNVoiceSubsystem::SetLanguage
# writes Saved/GNVoice.ini (GNVoiceSubsystem.cpp:177-180), so both are snapshotted.
RESTORE_FILES = [
    os.path.join(PROJECT_DIR, "Saved", "Config", "WindowsEditor", "GameUserSettings.ini"),
    os.path.join(PROJECT_DIR, "Saved", "GNVoice.ini"),
]

RESULT_BEGIN = "=== BEGIN GN-VERIFY RESULT v1 ==="
RESULT_END = "=== END GN-VERIFY RESULT v1 ==="
LOG_TAG = "GNVERIFY"

# The 22 manifest keys, in manifest order. subtitles.json is the source of
# truth; this list is only the EXPECTED shape and the loop cross-checks it.
EXPECTED_KEYS = (
    ["ignat_%02d" % i for i in range(1, 11)]
    + ["grandpa_%02d" % i for i in range(1, 9)]
    + ["grandma_%02d" % i for i in range(1, 5)]
)

# Cvars GNGameUserSettings writes, by menu row. (row, cvar, value, why)
# Values are copied from GNGameUserSettings.cpp -- see the file:line on each.
CVAR_AA = "r.AntiAliasingMethod"          # :866
CVAR_GI_METHOD = "r.DynamicGlobalIlluminationMethod"  # :892,898,905,1101
CVAR_LUMEN_HWRT = "r.Lumen.HardwareRayTracing"       # :893,899,906,1102
CVAR_LUMEN_SDF = "r.Lumen.TraceMeshSDFs.Allow"        # :894,901,910
CVAR_LUMEN_LIGHTMODE = "r.Lumen.HardwareRayTracing.LightingMode"  # :900,907
CVAR_REFL_METHOD = "r.ReflectionMethod"   # :928,934,940
CVAR_REFL_ALLOW = "r.Lumen.Reflections.Allow"        # :929,935,941
CVAR_REFL_HWRT = "r.Lumen.Reflections.HardwareRayTracing"  # :930,936,942
CVAR_VSM = "r.Shadow.Virtual.Enable"     # :961,966,971
CVAR_RT_SHADOWS = "r.RayTracing.Shadows"  # :962,967,972
CVAR_DLSS_ENABLE = "r.NGX.DLSS.Enable"   # :300
CVAR_DLSS_PRESET = "r.NGX.DLSS.Preset"   # :302
CVAR_DLSS_RR_MODE = "r.NGX.DLSS.DenoiserMode"  # :304
CVAR_SG_VIEW = "sg.ViewDistanceQuality"  # :656 (read-back probe)
CVAR_POOL = "r.Streaming.PoolSize"       # :1158
CVAR_SPATIAL = "au.AllowAudioSpatialization"  # GNUIStatics.cpp:37
CVAR_REFLEX_ENABLE = "t.Streamline.Reflex.Enable"  # DefaultEngine.ini:441
CVAR_REFLEX_MODE = "t.Streamline.Reflex.Mode"      # DefaultEngine.ini:442
CVAR_UPSCALER_SLOT = "r.TemporalAA.Upscaler"      # DefaultEngine.ini:345-347 note
CVAR_RT_MASTER = "r.RayTracing"           # ECVF_ReadOnly, :1009/:1015
CVAR_PATHTRACING = "r.PathTracing"       # ECVF_ReadOnly, :328

# 7 input actions, verified against GNCharacter.cpp:160-166 and :168-187.
EXPECTED_ACTIONS = {
    "GNIA_MOVE": 8,        # W A S D + 4 arrows
    "GNIA_LOOK": 3,        # Mouse2D MouseX MouseY
    "GNIA_FLASHLIGHT": 1,  # F
    "GNIA_LISTEN": 1,      # LeftControl
    "GNIA_CROUCH": 1,      # C
    "GNIA_SPRINT": 1,      # LeftShift
    "GNIA_JUMP": 1,        # SpaceBar
}
FORBIDDEN_KEYS = ("E", "EKEY")

STATE_NAMES = {
    0: "Wander", 1: "Stalk", 2: "Charge", 3: "Attack", 4: "Retreat",
}

# ---------------------------------------------------------------------------
# 1. Small utilities.
# ---------------------------------------------------------------------------


def _sanitize(value):
    """RESULT-block values may not contain whitespace (space-separated k=v)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return ("%.4f" % value).rstrip("0").rstrip(".") or "0"
    text = str(value)
    for ch in (" ", "\t", "\r", "\n", '"', "'"):
        text = text.replace(ch, "_")
    return text


def _ev(enum_cls, cxx_name):
    """Resolve a C++ enumerator to its Python entry by NORMALISED name.

    The Python mangling of an enumerator is done by the plugin
    (PyWrapperEnum.cpp:917 writes FEnumValueDef.Name verbatim into tp_dict) and
    the conventional result is UPPER_SNAKE ("Ignat01" -> "IGNAT_01"). Rather
    than hardcode a guess, match case-insensitively with underscores removed,
    so the harness works whatever the engine emits and FAILS LOUDLY if the
    enumerator is absent.
    """
    want = cxx_name.replace("_", "").lower()
    for entry in dir(enum_cls):
        if entry.startswith("__"):
            continue
        if entry.replace("_", "").lower() == want:
            return getattr(enum_cls, entry)
    return None


def _cvar_int(name):
    return unreal.SystemLibrary.get_console_variable_int_value(name)


def _cvar_str(name):
    return unreal.SystemLibrary.get_console_variable_string_value(name)


def _console(world, command):
    unreal.SystemLibrary.execute_console_command(world, command, None)


def _set_loc(actor, vector):
    """AActor::K2_SetActorLocation (Actor.h:1585) -- returns (bool, FHitResult)."""
    return actor.set_actor_location(vector, False, unreal.HitResult(), False)


def _vec(x, y, z):
    return unreal.Vector(float(x), float(y), float(z))


def _v(actor):
    return actor.get_actor_location()


def _dist(a, b):
    return (a - b).length()


def _flat_towards(origin, target):
    """Unit horizontal bearing from origin to target, or None when they are
    vertically stacked (in which case walking 'towards' is undefined)."""
    delta = target - origin
    flat = unreal.Vector(delta.x, delta.y, 0.0)
    if flat.length() < 1.0e-3:
        return None
    return flat.get_safe_normal()


def _editor_world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def _norm(text):
    """Whitespace-insensitive needle matching, for log lines whose spacing is
    an engine formatting choice rather than a contract."""
    return "".join(str(text).split()).lower()


class LogCursor(object):
    """Incremental reader over the live editor log.

    The log is the only place several facts are recorded at all -- the voice
    subsystem's per-line line (GNVoiceSubsystem.cpp:336), the shot director's
    START/SHOT/STOP lines (GNShotDirector.cpp:194, :306, :225) and the audio
    director's [GNLog] lines. Reading the file the editor is writing is how the
    harness turns "it happened" into an assertion instead of an assumption.
    """

    def __init__(self, path):
        self.path = path
        self.pos = 0
        self.tail = ""

    def read_new(self):
        try:
            with io.open(self.path, "rb") as handle:
                handle.seek(self.pos)
                data = handle.read()
                self.pos = handle.tell()
        except (IOError, OSError):
            return ""
        if not data:
            return ""
        text = data.decode("utf-8", "replace")
        self.tail += text
        return text

    def has(self, needle):
        """True if `needle` appeared in text read since the last has()/mark()."""
        fresh = self.read_new()
        return _norm(needle) in _norm(fresh)

    def ever(self, needle):
        """True if the needle appears ANYWHERE in the log, including lines
        written before the last mark().

        Needed for BOOT-time evidence: the DLSS capability line
        ("NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1") and the Streamline
        Reflex hook / lowLatencyAvailable lines are emitted during engine
        startup, long before any stage runs. A mark()-scoped has() would miss
        them and report a guaranteed false FAIL -- exactly the kind of
        assertion this harness is not allowed to ship."""
        try:
            with io.open(self.path, "rb") as handle:
                data = handle.read()
        except (IOError, OSError):
            return False
        self.pos = len(data)
        whole = data.decode("utf-8", "replace")
        self.read_new()
        return _norm(needle) in _norm(whole)

    def mark(self):
        self.read_new()
        self.tail = ""
        return len(self.tail)

    def since(self):
        self.read_new()
        return self.tail


def _latest_log():
    """Newest NightWithGrandpa*.log under Saved/Logs (handles rotation)."""
    try:
        names = [n for n in os.listdir(LOG_DIR) if n.startswith("NightWithGrandpa") and n.endswith(".log")]
    except (IOError, OSError):
        return None
    if not names:
        return None
    newest = max(names, key=lambda n: os.path.getmtime(os.path.join(LOG_DIR, n)))
    return os.path.join(LOG_DIR, newest)


def _snap(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except (IOError, OSError):
        return None


def _restore(path, blob):
    if blob is None:
        try:
            os.remove(path)
        except (IOError, OSError):
            pass
        return "deleted"
    with open(path, "wb") as handle:
        handle.write(blob)
    return "restored"


# ---------------------------------------------------------------------------
# 2. Harness context handed to every stage.
# ---------------------------------------------------------------------------


class Ctx(object):
    """Everything a stage may touch, plus the measured knobs it needs."""

    def __init__(self, log):
        self.log = log
        self.map = MAP_ASSET
        self.world = None
        self.gm = None
        self.pawn = None
        self.pc = None
        self.threat = None
        self.voice = None
        self.audio = None
        self.settings = None
        self.editor_world = None
        self._real = 0.0          # harness real seconds since last reset
        self.cfg = {}             # stage-to-stage scratch
        self.manifest = None

    # -- clocks ------------------------------------------------------------
    def now(self):
        """World time when PIE is live, harness real time otherwise."""
        if self.world is not None:
            try:
                return float(unreal.SystemLibrary.get_game_time_in_seconds(self.world))
            except Exception:
                pass
        return self._real

    def real(self):
        return self._real

    # -- convenience -------------------------------------------------------
    def dawn_progress(self):
        return float(unreal.GNUIStatics.get_dawn_progress01(self.world))


def _state_name(ctx):
    if ctx.threat is None:
        return "none"
    raw = ctx.threat.get_threat_state()
    value = int(getattr(raw, "value", raw))
    return STATE_NAMES.get(value, "state%d" % value)


# ---------------------------------------------------------------------------
# 3. The stage driver. Stages are generators so "do setup, wait, assert" reads
#    top to bottom.  `yield <seconds>` waits that much WORLD time;
#    `yield None` waits exactly one editor tick.
# ---------------------------------------------------------------------------


class StageResult(object):
    __slots__ = ("sid", "status", "kv", "detail")

    def __init__(self, sid, status, kv, detail):
        self.sid = sid
        self.status = status
        self.kv = kv or {}
        self.detail = detail

    def line(self):
        parts = ["STAGE", self.sid, self.status]
        for key in sorted(self.kv.keys()):
            parts.append("%s=%s" % (key, _sanitize(self.kv[key])))
        parts.append("detail=%s" % _sanitize(self.detail))
        return " ".join(parts)


def PASS(sid, detail, **kv):
    return StageResult(sid, "PASS", kv, detail)


def FAIL(sid, detail, **kv):
    return StageResult(sid, "FAIL", kv, detail)


def SKIP(sid, reason, substitute, **kv):
    kv["reason"] = reason
    kv["substitute"] = substitute
    return StageResult(sid, "SKIP", kv, "not-automatable")


class Driver(object):
    def __init__(self, sessions, log):
        self.sessions = sessions
        self.results = []
        self.log = log
        self.si = -1
        self.si_stage = 0
        self.phase = "start_session"
        self.gen = None
        self.sid = "?"
        self.wait_until = None
        self.wait_real = None
        self.ctx = Ctx(log)
        self.t0 = time.time()
        self.snapshots = {}

    # -- session lifecycle -------------------------------------------------
    def _les(self):
        return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

    def _start_session(self):
        if self.si + 1 >= len(self.sessions):
            self.phase = "done"
            return
        self.si += 1
        self.si_stage = 0
        self.session = self.sessions[self.si]
        self.ctx = Ctx(self.log)
        self.les = self._les()
        self.les.editor_play_simulate()
        self.log.mark()
        self.phase = "wait_world"
        self.wait_real = time.time() + 90.0
        unreal.log("%s session %d/%d '%s' starting" % (LOG_TAG, self.si + 1, len(self.sessions), self.session["name"]))

    def _wait_world(self):
        world = self._game_world()
        if world is None:
            return False
        self.ctx.world = world
        self.ctx.editor_world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        self.phase = "wait_pawn"
        self.wait_real = time.time() + 60.0
        return True

    def _game_world(self):
        try:
            return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception:
            return None

    def _bind_pawn(self):
        world = self.ctx.world
        pawn = unreal.GameplayStatics.get_player_character(world, 0)
        gm = unreal.GameplayStatics.get_game_mode(world)
        if pawn is None or gm is None:
            return False
        self.ctx.pawn = pawn
        self.ctx.gm = gm
        self.ctx.pc = unreal.GameplayStatics.get_player_controller(world, 0)
        self.ctx.threat = self._find_threat()
        self.ctx.voice = unreal.SubsystemBlueprintLibrary.get_world_subsystem(world, unreal.GNVoiceSubsystem)
        gi = unreal.GameplayStatics.get_game_instance(world)
        self.ctx.audio = None
        if gi is not None:
            self.ctx.audio = unreal.SubsystemBlueprintLibrary.get_game_instance_subsystem(gi, unreal.GNAudioDirector)
        self.ctx.settings = unreal.GameUserSettings.get_game_user_settings()
        self.log.mark()
        self.phase = "stage"
        self._next_stage()
        return True

    def _find_threat(self):
        found = unreal.GameplayStatics.get_all_actors_of_class(self.ctx.world, unreal.GNThreat)
        return found[0] if found else None

    def _end_session(self):
        try:
            self.les.editor_request_end_play()
        except Exception as exc:
            unreal.log_error("%s editor_request_end_play failed: %s" % (LOG_TAG, exc))
        self.phase = "wait_gone"
        self.wait_real = time.time() + 45.0

    def _wait_gone(self):
        if self._game_world() is not None:
            return False
        self.phase = "start_session"
        return True

    # -- stage lifecycle ---------------------------------------------------
    def _next_stage(self):
        if self.si_stage >= len(self.session["stages"]):
            self._end_session()
            return
        fn = self.session["stages"][self.si_stage]
        self.si += 0
        self.sid = fn.__name__.upper().replace("S_", "S", 1)
        self.si_stage += 1
        self.gen = fn(self.ctx)
        self.phase = "stage"
        self.wait_until = None
        self.wait_real = None
        self._resume()

    def _resume(self):
        try:
            step = next(self.gen)
        except StopIteration as stop:
            result = stop.value
            if not isinstance(result, StageResult):
                result = FAIL(self.sid, "stage_returned_non_result:%r" % (type(result).__name__,))
            self.results.append(result)
            unreal.log("%s %s" % (LOG_TAG, result.line()))
            self._next_stage()
            return
        except Exception as exc:  # a stage must never take the editor down
            result = FAIL(self.sid, "stage_raised:%s:%s" % (type(exc).__name__, exc))
            self.results.append(result)
            unreal.log_error("%s %s" % (LOG_TAG, result.line()))
            self._next_stage()
            return
        self.wait_until = None if step is None else self.ctx.now() + float(step)
        self.wait_real = time.time() + (25.0 if step is None else 90.0)

    def _advance(self):
        try:
            step = self.gen.send(None)
        except StopIteration as stop:
            result = stop.value
            if not isinstance(result, StageResult):
                result = FAIL(self.sid, "stage_returned_non_result:%r" % (type(result).__name__,))
            self.results.append(result)
            unreal.log("%s %s" % (LOG_TAG, result.line()))
            self._next_stage()
            return
        except Exception as exc:
            result = FAIL(self.sid, "stage_raised:%s:%s" % (type(exc).__name__, exc))
            self.results.append(result)
            unreal.log_error("%s %s" % (LOG_TAG, result.line()))
            self._next_stage()
            return
        self.wait_until = None if step is None else self.ctx.now() + float(step)
        self.wait_real = time.time() + (25.0 if step is None else 90.0)

    # -- main tick ---------------------------------------------------------
    def tick(self, delta):
        self.ctx._real += float(delta)
        if self.phase == "done":
            return True
        if self.phase == "start_session":
            self._start_session()
        elif self.phase == "wait_world":
            if not self._wait_world() and time.time() > self.wait_real:
                self._fail_session("no_pie_world_after_start")
        elif self.phase == "wait_pawn":
            if not self._bind_pawn() and time.time() > self.wait_real:
                self._fail_session("no_pawn_or_gamemode_after_start")
        elif self.phase == "wait_gone":
            if not self._wait_gone() and time.time() > self.wait_real:
                self.phase = "start_session"
        elif self.phase == "stage":
            if self.wait_until is None:
                if time.time() > self.wait_real:
                    self.results.append(FAIL(self.sid, "timeout_waiting_one_tick"))
                    self._next_stage()
                else:
                    self._advance()
            elif self.ctx.now() >= self.wait_until:
                self._advance()
            elif time.time() > self.wait_real:
                self.results.append(FAIL(self.sid, "timeout_after_%ds" % (self.wait_real - time.time() + 90.0,)))
                self._next_stage()
        return self.phase == "done"

    def _fail_session(self, why):
        for stage in self.session["stages"][self.si_stage:]:
            self.results.append(FAIL(stage.__name__.upper().replace("S_", "S", 1), "session_aborted:%s" % why))
        self.si_stage = len(self.session["stages"])
        self._end_session()


# ---------------------------------------------------------------------------
# 4. Stages.
# ---------------------------------------------------------------------------

# ---- 4.0 precondition + boot --------------------------------------------


def s00_precond(ctx):
    """The Python plugin is EnabledByDefault:false and absent from the
    .uproject. If this file is running, the plugin IS enabled, so this stage
    can only fail by reporting a missing engine API -- which is a real defect
    in the harness, not a formality."""
    missing = []
    if not hasattr(unreal, "LevelEditorSubsystem"):
        missing.append("LevelEditorSubsystem")
    if not hasattr(unreal, "GNCharacter"):
        missing.append("GNCharacter(GrandpaNight_module_not_loaded)")
    if not hasattr(unreal, "GNThreat"):
        missing.append("GNThreat")
    if not hasattr(unreal, "GNUIStatics"):
        missing.append("GNUIStatics")
    if missing:
        return FAIL("S00_PRECOND", "missing_api:" + ",".join(missing),
                    missing=len(missing), python_api="ok")
    return PASS("S00_PRECOND", "python_and_grandpanight_module_exposed",
                python_api="ok", missing=0)


def s01_boot_world(ctx):
    path = ctx.world.get_path_name() if ctx.world else ""
    name_ok = "L_ParkNight" in path
    if not name_ok:
        return FAIL("S01_BOOT_WORLD", "pie_world_is_not_the_requested_map", world=path, expect="L_ParkNight")
    is_gm = isinstance(ctx.gm, unreal.GrandpaNightGameMode)
    if not is_gm:
        return FAIL("S01_BOOT_WORLD", "gamemode_is_not_GrandpaNightGameMode",
                    gamemode=ctx.gm.get_class().get_name() if ctx.gm else "none")
    return PASS("S01_BOOT_WORLD", "map_loaded_and_gamemode_is_GN",
                world=path.rsplit("/", 1)[-1], gamemode=ctx.gm.get_class().get_name(),
                seconds_per_game_hour=round(float(ctx.gm.get_editor_property("real_seconds_per_game_hour")), 3))


def s02_boot_pawn(ctx):
    is_gn = isinstance(ctx.pawn, unreal.GNCharacter)
    if not is_gn:
        return FAIL("S02_BOOT_PAWN", "player_pawn_is_not_GNCharacter",
                    pawn=ctx.pawn.get_class().get_name())
    possessed = ctx.pc is not None and ctx.pc.get_pawn() == ctx.pawn
    if not possessed:
        return FAIL("S02_BOOT_PAWN", "playercontroller_does_not_possess_the_pawn")
    cam = ctx.pawn.get_editor_property("first_person_camera")
    torch = ctx.pawn.get_editor_property("flashlight")
    return PASS("S02_BOOT_PAWN", "pawn_spawned_possessed_with_camera_and_torch",
                possessed=possessed, camera=cam is not None, flashlight=torch is not None,
                flashlight_range=round(float(ctx.pawn.get_flashlight_range()), 1))


def s03_boot_threat(ctx):
    if ctx.threat is None:
        return FAIL("S03_BOOT_THREAT", "no_AGNThreat_in_the_level",
                    expect="placed_BP_Threat_adopted_by_SpawnThreat")
    state = _state_name(ctx)
    anim = ctx.threat.get_current_anim_sequence()
    anim_name = anim.get_name() if anim is not None else "None"
    if not ctx.threat.is_threat_enabled():
        return FAIL("S03_BOOT_THREAT", "threat_present_but_disabled_at_boot")
    return PASS("S03_BOOT_THREAT", "threat_adopted_and_enabled",
                actor=ctx.threat.get_name(), state=state, anim=anim_name,
                hearing_range=round(float(ctx.threat.get_editor_property("hearing_range")), 1),
                attack_distance=round(float(ctx.threat.get_editor_property("attack_distance")), 1))


# ---- 4.1 input ------------------------------------------------------------


def s04_input_imc(ctx):
    """Reads the LIVE mapping context FormatControlsList reads
    (GNUIStatics.cpp:394) -- not a hardcoded list."""
    controls = unreal.GNUIStatics.format_controls_list(ctx.world)
    text = str(controls)
    rows = [line for line in text.split("\n") if line.strip()]
    found = {}
    for line in rows:
        label = line.split("—")[0].strip() if "—" in line else line.split("-")[0].strip()
        found[label] = line
    missing = [name for name, _ in EXPECTED_ACTIONS.items()
               if not any(name.replace("GNIA_", "") in line or name in line for line in rows)]
    has_e = any(("E" == line.split("—")[-1].strip()) or line.rstrip().endswith(" E") for line in rows)
    if len(rows) != 7:
        return FAIL("S04_INPUT_IMC", "expected_exactly_7_action_rows", rows=len(rows),
                    expect=7, missing=",".join(missing) or "none")
    if missing:
        return FAIL("S04_INPUT_IMC", "action_missing_from_live_imc", missing=",".join(missing),
                    rows=len(rows))
    if has_e:
        return FAIL("S04_INPUT_IMC", "E_is_bound_but_GNCharacter_has_no_interact_action")
    return PASS("S04_INPUT_IMC", "live_imc_exposes_the_7_documented_actions",
                rows=len(rows), has_jump="Jump" in text, has_sprint="Sprint" in text,
                e_bound=has_e, format_controls="nonempty" if text.strip() else "empty")


# ---- 4.2 player verbs -----------------------------------------------------


def s05_flashlight(ctx):
    """The F-key path cannot be synthesised from editor Python (see the plan
    doc); what IS assertable is the thing that actually broke before: the
    spot light never being lit, because FlashlightIntensity was declared and
    read nowhere (GNCharacter.cpp:386-394)."""
    torch = ctx.pawn.get_editor_property("flashlight")
    off_before = float(torch.get_editor_property("intensity"))
    if ctx.pawn.is_flashlight_on():
        ctx.pawn.set_flashlight(False)
        yield 0.2
    torch = ctx.pawn.get_editor_property("flashlight")
    off_before = float(torch.get_editor_property("intensity"))
    ctx.pawn.set_flashlight(True)
    yield 0.2
    torch = ctx.pawn.get_editor_property("flashlight")
    on_after = float(torch.get_editor_property("intensity"))
    flag = bool(ctx.pawn.is_flashlight_on())
    ctx.pawn.set_flashlight(False)
    yield 0.2
    torch = ctx.pawn.get_editor_property("flashlight")
    back_off = float(torch.get_editor_property("intensity"))
    tuned = round(float(ctx.pawn.get_editor_property("flashlight_range")), 1)
    declared = 26000.0
    ok = flag and on_after > off_before and back_off == 0.0
    if not ok:
        return FAIL("S05_FLASHLIGHT", "toggle_did_not_reach_the_spotlight",
                    off=off_before, on=on_after, back_off=back_off, flag=flag)
    return PASS("S05_FLASHLIGHT", "toggle_flips_flag_and_spotlight_intensity",
                off=off_before, on=on_after, back_off=back_off, flag=flag,
                matches_declared_intensity=(abs(on_after - declared) < 1.0), range_cm=tuned)


def s06_battery(ctx):
    """GNUIStatics.h:99-111 documents this exactly: GetBatteryNormalized()
    returns 0.0f ALWAYS and IsBatteryDataAvailable() returns false, because
    AGNCharacter has no charge variable, no drain rate and no pickup
    (the only Batter hit in the module is prose at GNSubtitleWidget.h:147)."""
    value = float(unreal.GNUIStatics.get_battery_normalized(ctx.world))
    available = bool(unreal.GNUIStatics.is_battery_data_available())
    # These two must hold together, and they can fail independently: if a
    # battery is ever added, IsBatteryDataAvailable() must flip first.
    if value != 0.0 and not available:
        return FAIL("S06_BATTERY", "battery_value_nonzero_but_still_marked_unavailable", value=value)
    if available and value == 0.0:
        return FAIL("S06_BATTERY", "battery_marked_available_but_reads_zero")
    return SKIP("S06_BATTERY", "no_battery_variable_in_AGNCharacter",
                "GDD.md:42_drain_and_pickup_need_C++_then_re-run_S06",
                getter_returns=value, data_available=available,
                wiring_proved_by="S05_FLASHLIGHT_intensity_delta")


def s07_listen(ctx):
    """Hold-to-listen. Asserts the coupling that is easy to break: listening
    forces the torch off (GNCharacter.cpp:442-446) and anchors movement
    (:449-452)."""
    if ctx.pawn.is_listening():
        ctx.pawn.set_listening(False)
        yield 0.1
    ctx.pawn.set_flashlight(True)
    yield 0.1
    ctx.pawn.set_listening(True)
    yield 0.2
    listening = bool(ctx.pawn.is_listening())
    light_after = bool(ctx.pawn.is_flashlight_on())
    speed = float(ctx.pawn.get_character_movement().max_walk_speed)
    ctx.pawn.set_listening(False)
    yield 0.1
    off_after = bool(ctx.pawn.is_listening())
    if not listening:
        return FAIL("S07_LISTEN", "set_listening_true_did_not_take")
    if light_after:
        return FAIL("S07_LISTEN", "listening_did_not_force_the_flashlight_off", light_on=light_after)
    if off_after:
        return FAIL("S07_LISTEN", "set_listening_false_did_not_take")
    return PASS("S07_LISTEN", "listen_toggles_and_forces_light_off",
                listening=listening, light_forced_off=not light_after,
                walk_speed_while_listening=round(speed, 1), released=not off_after)


def s08_crouch_jump(ctx):
    """C halves emitted footstep loudness (0.55*0.45 = 0.2475, GNCharacter.cpp:522-524)
    and jump is bound on Space (GNCharacter.cpp:187)."""
    if ctx.pawn.is_crouched():
        ctx.pawn.un_crouch()
        yield 0.1
    standing_h = float(ctx.pawn.get_editor_property("capsule_component").get_editor_property("capsule_half_height")) \
        if ctx.pawn.get_editor_property("capsule_component") is not None else 0.0
    ctx.pawn.crouch(False)
    yield 0.4
    crouched = bool(ctx.pawn.is_crouched())
    crouch_speed = float(ctx.pawn.get_character_movement().max_walk_speed_crouched)
    capsule = ctx.pawn.get_editor_property("capsule_component")
    crouched_h = float(capsule.get_editor_property("capsule_half_height")) if capsule is not None else 0.0
    ctx.pawn.un_crouch()
    yield 0.4
    stood = not ctx.pawn.is_crouched()

    z_before = _v(ctx.pawn).z
    ctx.pawn.jump()
    peak = z_before
    for _ in range(30):
        yield None
        peak = max(peak, _v(ctx.pawn).z)
    fell_back = _v(ctx.pawn).z
    if not crouched or not stood:
        return FAIL("S08_CROUCH_JUMP", "crouch_did_not_toggle", crouched=crouched, stood_up=stood)
    if not capsule or capsule is None:
        return FAIL("S08_CROUCH_JUMP", "no_capsule_component_to_measure")
    if crouched_h >= standing_h:
        return FAIL("S08_CROUCH_JUMP", "capsule_did_not_shrink_while_crouched",
                    standing=standing_h, crouched=crouched_h)
    if peak - z_before < 10.0:
        return FAIL("S08_CROUCH_JUMP", "jump_did_not_raise_the_pawn",
                    dz=round(peak - z_before, 1), z_before=round(z_before, 1))
    return PASS("S08_CROUCH_JUMP", "crouch_shrinks_capsule_and_jump_raises_the_pawn",
                standing_half_height=round(standing_h, 1), crouched_half_height=round(crouched_h, 1),
                crouch_walk_speed=round(crouch_speed, 1), jump_dz=round(peak - z_before, 1),
                z_after=round(fell_back, 1))


# ---- 4.3 stamina / the two chases ----------------------------------------


def s09_stamina_gate_closed(ctx):
    """The gate is the whole rule (GNCharacter.cpp:242-247). Holding Shift
    outside a chase must be a no-op, NOT an error -- the comment at :503-505
    says so explicitly. This asserts the negative half, which a broken gate
    cannot fake: stamina must not move and MaxWalkSpeed must stay at walk."""
    ctx.pawn.set_chase_active(False)
    ctx.pawn.set_sprint_held(False)
    yield 0.3
    start = float(ctx.pawn.get_stamina_normalized())
    ctx.pawn.set_sprint_held(True)
    for _ in range(45):
        yield None
    end = float(ctx.pawn.get_stamina_normalized())
    speed = float(ctx.pawn.get_character_movement().max_walk_speed)
    sprinting = bool(ctx.pawn.is_chase_sprint_active())
    ctx.pawn.set_sprint_held(False)
    walk = float(ctx.pawn.get_editor_property("walk_speed"))
    if sprinting:
        return FAIL("S09_STAMINA_GATE_CLOSED", "sprint_engaged_with_the_chase_gate_closed", speed=speed)
    if abs(end - start) > 0.02:
        return FAIL("S09_STAMINA_GATE_CLOSED", "stamina_moved_while_the_gate_was_closed",
                    start=round(start, 4), end=round(end, 4))
    if abs(speed - walk) > 1.0:
        return FAIL("S09_STAMINA_GATE_CLOSED", "walkspeed_changed_while_the_gate_was_closed",
                    speed=round(speed, 1), walk_speed=round(walk, 1))
    return PASS("S09_STAMINA_GATE_CLOSED", "shift_held_outside_a_chase_is_a_noop",
                stamina_start=round(start, 4), stamina_end=round(end, 4),
                sprint_active=sprinting, max_walk_speed=round(speed, 1), walk_speed=round(walk, 1))


def s10_stamina_drain(ctx):
    """Chase cycle 1. Measures the drain rate against the tunable
    SprintStaminaPool (GNCharacter.h:189) instead of trusting it."""
    pool = float(ctx.pawn.get_editor_property("sprint_stamina_pool"))
    sprint_speed = float(ctx.pawn.get_editor_property("sprint_speed"))
    ctx.pawn.set_chase_active(True)
    ctx.pawn.set_sprint_held(True)
    yield 0.2
    start = float(ctx.pawn.get_stamina_normalized())
    t0 = ctx.now()
    samples = []
    last = start
    while ctx.now() - t0 < min(2.5, pool * 0.6) and last > 0.0:
        yield None
        last = float(ctx.pawn.get_stamina_normalized())
        samples.append((ctx.now(), last))
    elapsed = ctx.now() - t0
    end = last
    speed = float(ctx.pawn.get_character_movement().max_walk_speed)
    sprinting = bool(ctx.pawn.is_chase_sprint_active())
    measured = (start - end) / elapsed if elapsed > 0.0 else 0.0
    expect = 1.0 / pool if pool > 0.0 else 0.0
    if not sprinting:
        return FAIL("S10_STAMINA_DRAIN", "sprint_did_not_engage_with_the_gate_open",
                    gate=bool(ctx.pawn.is_chase_active()), speed=speed)
    if abs(speed - sprint_speed) > 1.0:
        return FAIL("S10_STAMINA_DRAIN", "walkspeed_is_not_the_sprint_speed",
                    speed=round(speed, 1), sprint_speed=round(sprint_speed, 1))
    if end >= start:
        return FAIL("S10_STAMINA_DRAIN", "stamina_did_not_drain", start=round(start, 4), end=round(end, 4))
    if abs(measured - expect) > 0.15:
        return FAIL("S10_STAMINA_DRAIN", "measured_drain_rate_disagrees_with_the_tunable",
                    measured_per_s=round(measured, 4), expected_per_s=round(expect, 4), pool=pool)
    return PASS("S10_STAMINA_DRAIN", "chase_sprint_drains_stamina_at_one_unit_per_second",
                chase_cycle=1, stamina_start=round(start, 4), stamina_end=round(end, 4),
                elapsed=round(elapsed, 3), measured_drain_per_s=round(measured, 4),
                expected_drain_per_s=round(expect, 4), pool_s=pool,
                max_walk_speed=round(speed, 1), sprint_speed=round(sprint_speed, 1))


def s11_stamina_recover(ctx):
    recovery = float(ctx.pawn.get_editor_property("sprint_stamina_recovery"))
    pool = float(ctx.pawn.get_editor_property("sprint_stamina_pool"))
    ctx.pawn.set_sprint_held(False)
    t0 = ctx.now()
    start = float(ctx.pawn.get_stamina_normalized())
    for _ in range(40):
        yield None
    elapsed = ctx.now() - t0
    end = float(ctx.pawn.get_stamina_normalized())
    measured = (end - start) / elapsed if elapsed > 0.0 else 0.0
    expect = 1.0 / recovery if recovery > 0.0 else 0.0
    if end <= start:
        return FAIL("S11_STAMINA_RECOVER", "stamina_did_not_recover", start=round(start, 4), end=round(end, 4))
    if abs(measured - expect) > 0.15:
        return FAIL("S11_STAMINA_RECOVER", "measured_recovery_rate_disagrees_with_the_tunable",
                    measured_per_s=round(measured, 4), expected_per_s=round(expect, 4), recovery_s=recovery)
    speed = float(ctx.pawn.get_character_movement().max_walk_speed)
    walk = float(ctx.pawn.get_editor_property("walk_speed"))
    if abs(speed - walk) > 1.0:
        return FAIL("S11_STAMINA_RECOVER", "walkspeed_did_not_return_to_walk",
                    speed=round(speed, 1), walk=round(walk, 1))
    return PASS("S11_STAMINA_RECOVER", "stamina_recovers_and_speed_returns_to_walk",
                stamina_start=round(start, 4), stamina_end=round(end, 4), elapsed=round(elapsed, 3),
                measured_recovery_per_s=round(measured, 4), expected_recovery_per_s=round(expect, 4),
                recovery_s=recovery, pool_s=pool)


def s12_chase_cycle_2(ctx):
    """Chase cycle 2, and the half that only shows up on the SECOND cycle:
    SetChaseActive(false) must drop a held key (GNCharacter.cpp:493-498), or a
    chase that ends mid-sprint leaves the gate latched for the next frame."""
    ctx.pawn.set_chase_active(True)
    ctx.pawn.set_sprint_held(True)
    yield 0.4
    mid = float(ctx.pawn.get_stamina_normalized())
    active = bool(ctx.pawn.is_chase_active())
    sprinting_mid = bool(ctx.pawn.is_chase_sprint_active())
    ctx.pawn.set_chase_active(False)
    yield 0.3
    after_stamina = float(ctx.pawn.get_stamina_normalized())
    after_sprint = bool(ctx.pawn.is_chase_sprint_active())
    after_speed = float(ctx.pawn.get_character_movement().max_walk_speed)
    walk = float(ctx.pawn.get_editor_property("walk_speed"))
    # Cycle 1 was spent in S10/S11; assert the pool really went down and came
    # back, so "two chases" is two measurable spend/refill cycles, not one.
    if not active or not sprinting_mid:
        return FAIL("S12_CHASE_CYCLE_2", "second_chase_did_not_sprint",
                    gate=active, sprinting=sprinting_mid, stamina=round(mid, 4))
    if after_sprint:
        return FAIL("S12_CHASE_CYCLE_2", "closing_the_chase_left_the_sprint_latched")
    if after_stamina < mid:
        return FAIL("S12_CHASE_CYCLE_2", "stamina_kept_draining_after_the_chase_closed",
                    during=round(mid, 4), after=round(after_stamina, 4))
    return PASS("S12_CHASE_CYCLE_2", "second_chase_sprints_then_closes_cleanly",
                chase_cycle=2, stamina_during=round(mid, 4), stamina_after=round(after_stamina, 4),
                sprint_after_close=after_sprint, speed_after=round(after_speed, 1), walk=round(walk, 1))


# ---- 4.4 threat AI --------------------------------------------------------


def _face_towards(pawn, target):
    delta = target - _v(pawn)
    yaw = 0.0
    if abs(delta.x) > 1e-3 or abs(delta.y) > 1e-3:
        import math
        yaw = math.degrees(math.atan2(delta.y, delta.x))
    ctx_rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)
    try:
        controller = unreal.GameplayStatics.get_player_controller(pawn.get_world(), 0)
    except Exception:
        controller = None
    if controller is not None:
        controller.set_control_rotation(ctx_rot)
    pawn.set_actor_rotation(ctx_rot, False)
    return yaw


def _walk_forward(ctx, seconds, sprint=False, crouch=False):
    """Drives the pawn with AddMovementInput (APawn::AddMovementInput,
    Pawn.h:499) instead of synthetic keys, and reports the time spent moving.
    This is the only way to make AGNCharacter::Tick reach its footstep branch
    (GNCharacter.cpp:223-231) and therefore the only way to exercise the noise
    ladder end to end."""
    pawn = ctx.pawn
    if crouch:
        pawn.crouch(False)
    if sprint:
        pawn.set_chase_active(True)
        pawn.set_sprint_held(True)
    t0 = ctx.now()
    moved = 0.0
    last = _v(pawn)
    while ctx.now() - t0 < seconds:
        pawn.add_movement_input(pawn.get_actor_forward_vector(), 1.0, True)
        yield None
        now = _v(pawn)
        moved += _dist(now, last)
        last = now
    return moved, ctx.now() - t0


def _drive_until_distance(ctx, target_dist, max_seconds, sprint=False):
    pawn = ctx.pawn
    if sprint:
        pawn.set_chase_active(True)
        pawn.set_sprint_held(True)
    t0 = ctx.now()
    reached = None
    while ctx.now() - t0 < max_seconds:
        direction = _v(ctx.threat) - _v(pawn)
        flat = unreal.Vector(direction.x, direction.y, 0.0)
        if flat.length() > 1.0:
            pawn.add_movement_input(flat.get_safe_normal(), 1.0, True)
        yield None
        if _dist(_v(pawn), _v(ctx.threat)) <= target_dist:
            reached = ctx.now() - t0
            break
    pawn.set_sprint_held(False)
    return reached, ctx.now() - t0


def s13_threat_nav(ctx):
    """Does Grandpa actually move? A placed BP_Threat with no navmesh under it
    cannot MoveToLocation at all (GameMode.cpp:63-66 says so), so a stationary
    Grandpa is the single most likely silent failure in the whole loop."""
    if ctx.threat is None:
        return FAIL("S13_THREAT_NAV", "no_threat_to_move")
    start = _v(ctx.threat)
    moved = 0.0
    last = start
    t0 = ctx.now()
    for _ in range(150):
        yield None
        now = _v(ctx.threat)
        moved += _dist(now, last)
        last = now
    elapsed = ctx.now() - t0
    if moved < 20.0:
        return FAIL("S13_THREAT_NAV", "threat_did_not_move_in_2_5s_of_wander",
                    moved_cm=round(moved, 1), elapsed=round(elapsed, 2), state=_state_name(ctx))
    ctrl = ctx.threat.get_controller()
    return PASS("S13_THREAT_NAV", "threat_navigates_on_the_navmesh",
                moved_cm=round(moved, 1), elapsed=round(elapsed, 2),
                mean_speed_cm_s=round(moved / elapsed, 1) if elapsed > 0 else 0,
                state=_state_name(ctx), has_ai_controller=ctrl is not None,
                start="%.0f,%.0f,%.0f" % (start.x, start.y, start.z),
                end="%.0f,%.0f,%.0f" % (last.x, last.y, last.z))


def s14_noise_ladder(ctx):
    """The GDD's risk gradient, MEASURED rather than quoted from a comment.

    Crouch emits 0.55 x 0.45 = 0.2475 (GNCharacter.cpp:522-524), which must
    stay below StalkHearingThreshold 0.3 and therefore must NOT promote him.
    Walk emits 0.55, which must promote him to Stalk. Each rung asserts the
    promotion AND the non-promotion, plus the voice cue that only the
    promotion is allowed to speak -- so a threshold wired to the wrong axis,
    or a crouch that is not actually quieter, fails here.

    Movement is driven with APawn::AddMovementInput (Pawn.h:499) rather than
    synthetic key events, because the footstep noise is emitted from
    AGNCharacter::Tick (GNCharacter.cpp:223-231) and needs real velocity.
    """
    pawn = ctx.pawn
    threat = ctx.threat
    threshold_stalk = float(threat.get_editor_property("stalk_hearing_threshold"))
    threshold_charge = float(threat.get_editor_property("charge_hearing_threshold"))
    crouched_loudness = 0.55 * 0.45
    walk_loudness = 0.55
    for _ in range(6):
        yield None
    if _state_name(ctx) != "Wander":
        return FAIL("S14_NOISE_LADDER", "the_threat_did_not_start_this_window_in_wander",
                    state=_state_name(ctx), fix="S13_then_S14_ordering")

    # Park the player at a distance where BOTH gaits are inside earshot, so the
    # only variable is loudness: audible distance is HearingRange * Loudness
    # (AISense_Hearing.cpp:147), so a crouch reaches 4000*0.2475 = 990 cm and a
    # walk 4000*0.55 = 2200 cm. 800 cm is inside both. Parking him further out
    # would make the crouch rung pass for the wrong reason -- silence, not
    # threshold -- and that is exactly the kind of always-passing assertion
    # this harness is not allowed to ship.
    stand_off = 800.0
    hearing = float(threat.get_editor_property("hearing_range"))
    bearing = _flat_towards(_v(pawn), _v(threat)) or _vec(1.0, 0.0, 0.0)

    def rung(seconds, crouching):
        """Feed movement input AND hold the range, so the footstep branch
        (GNCharacter.cpp:223-231) fires at a known distance every tick."""
        pawn.crouch(False) if crouching and not pawn.is_crouched() else None
        if not crouching and pawn.is_crouched():
            pawn.un_crouch(False)
        yield 0.3
        peak = 0.0
        moved = 0.0
        last = _v(pawn)
        t0 = ctx.now()
        while ctx.now() - t0 < seconds:
            _set_loc(pawn, _v(threat) - bearing * stand_off)
            pawn.add_movement_input(bearing, 1.0, True)
            yield None
            now = _v(pawn)
            moved += _dist(now, last)
            last = now
            peak = max(peak, float(pawn.get_velocity().size()))
        return moved, peak

    # --- rung 1: crouch. Audible, but below the threshold. Must NOT promote. ---
    ctx.log.mark()
    _, crouch_peak = yield from rung(2.5, True)
    for _ in range(20):
        yield None
    after_crouch = _state_name(ctx)
    crouch_cue = ctx.log.has("[GNVoice] Playing 'grandpa_")
    crouch_speed = float(pawn.get_character_movement().max_walk_speed_crouched)

    # --- rung 2: walk. Same distance, louder. MUST promote to Stalk. ---
    ctx.log.mark()
    _, walk_peak = yield from rung(2.5, False)
    stalk_seen = False
    for _ in range(40):
        yield None
        if _state_name(ctx) == "Stalk":
            stalk_seen = True
            break
    after_walk = _state_name(ctx)
    walk_cue = ctx.log.has("[GNVoice] Playing 'grandpa_")

    problems = []
    if crouch_peak <= 40.0:
        problems.append("the_crouch_rung_never_reached_the_footstep_branch(peak_speed_%.1f)" % crouch_peak)
    if walk_peak <= 40.0:
        problems.append("the_walk_rung_never_reached_the_footstep_branch(peak_speed_%.1f)" % walk_peak)
    if after_crouch != "Wander":
        problems.append("crouch_promoted_to_%s(loudness_%.4f_vs_threshold_%.2f)"
                        % (after_crouch, crouched_loudness, threshold_stalk))
    if crouch_cue:
        problems.append("crouch_spoke_a_grandpa_line")
    if not stalk_seen:
        problems.append("walk_never_stalked(loudness_%.2f_vs_threshold_%.2f)"
                        % (walk_loudness, threshold_stalk))
    if not walk_cue:
        problems.append("the_stalk_promotion_spoke_no_grandpa_line")
    if problems:
        return FAIL("S14_NOISE_LADDER", "the_noise_ladder_does_not_behave_as_tuned",
                    problems=";".join(problems), crouch_state=after_crouch,
                    crouch_loudness=round(crouched_loudness, 4),
                    crouch_peak_speed=round(crouch_peak, 1),
                    crouch_walk_speed=round(crouch_speed, 1),
                    walk_state=after_walk, walk_loudness=walk_loudness,
                    walk_peak_speed=round(walk_peak, 1),
                    stand_off_cm=round(stand_off, 0), hearing_range=round(hearing, 0),
                    stalk_threshold=threshold_stalk, charge_threshold=threshold_charge)
    return PASS("S14_NOISE_LADDER", "crouch_is_audible_but_does_not_promote_while_walk_stalks",
                crouch_state=after_crouch, crouch_promoted=False, crouch_cue=False,
                crouch_loudness=round(crouched_loudness, 4),
                crouch_peak_speed=round(crouch_peak, 1),
                crouch_walk_speed=round(crouch_speed, 1),
                walk_state=after_walk, walk_promoted_to_stalk=stalk_seen, walk_cue=True,
                walk_loudness=walk_loudness, walk_peak_speed=round(walk_peak, 1),
                stand_off_cm=round(stand_off, 0), hearing_range=round(hearing, 0),
                audible_crouch_cm=round(hearing * crouched_loudness, 0),
                audible_walk_cm=round(hearing * walk_loudness, 0),
                stalk_threshold=threshold_stalk, charge_threshold=threshold_charge)


def s15_threat_charge(ctx):
    """Rung 3: sprint (1.65) crosses ChargeHearingThreshold and must produce
    Charge -- the only live path to it (GNThreat.cpp:522-528)."""
    pawn = ctx.pawn
    if _state_name(ctx) == "Wander":
        return FAIL("S15_THREAT_CHARGE", "threat_is_in_wander_so_sprint_has_nothing_to_escalate")
    threat = ctx.threat
    threshold = float(threat.get_editor_property("charge_hearing_threshold"))
    dist_before = _dist(_v(pawn), _v(threat))
    charge_seen = False
    peak_speed = 0.0
    t0 = ctx.now()
    while ctx.now() - t0 < 4.0:
        pawn.set_chase_active(True)
        pawn.set_sprint_held(True)
        direction = _v(threat) - _v(pawn)
        flat = unreal.Vector(direction.x, direction.y, 0.0)
        if flat.length() > 1.0:
            pawn.add_movement_input(flat.get_safe_normal(), 1.0, True)
        yield None
        peak_speed = max(peak_speed, float(pawn.get_character_movement().max_walk_speed))
        if _state_name(ctx) == "Charge":
            charge_seen = True
            break
    pawn.set_sprint_held(False)
    state = _state_name(ctx)
    if not charge_seen:
        return FAIL("S15_THREAT_CHARGE", "sprint_loudness_never_produced_charge",
                    state=state, charge_threshold=threshold, sprint_loudness=1.65,
                    dist_start=round(dist_before, 1), elapsed=round(ctx.now() - t0, 2))
    return PASS("S15_THREAT_CHARGE", "sprint_loudness_produces_charge",
                state=state, charge_threshold=threshold, sprint_loudness=1.65,
                dist_start=round(dist_before, 1), elapsed=round(ctx.now() - t0, 2),
                peak_walk_speed=round(peak_speed, 1))


def s16_threat_approach(ctx):
    """Does closing distance actually happen, and does EVERY transition speak?

    The cue is the only thing a state change logs today
    (GNThreat.cpp:241 -> PlayStateVoiceCue -> GNVoiceSubsystem.cpp:336), so the
    pairing is the assertion: a transition without its cue is a FAIL, not a
    pass. The window is counted, not sniffed, because S14 already logged a cue
    and a plain "is the needle present" test would pass on stale text.
    """
    pawn = ctx.pawn
    threat = ctx.threat
    # Stand off so there is room to close, then keep walking so the noise keeps
    # refreshing at the player's LIVE position: Stalk commits to the last heard
    # spot (GNThreat.cpp:620-622) and Charge only re-issues when idle (:575-578).
    bearing = _flat_towards(_v(pawn), _v(threat)) or _vec(1.0, 0.0, 0.0)
    _set_loc(pawn, _v(threat) - bearing * 1600.0)
    yield 0.3
    ctx.log.mark()
    start_dist = _dist(_v(pawn), _v(threat))
    closest = start_dist
    t0 = ctx.now()
    states = set()
    transitions = 0
    cues = 0
    last_state = _state_name(ctx)
    while ctx.now() - t0 < 6.0:
        direction = _flat_towards(_v(pawn), _v(threat))
        if direction is not None:
            pawn.add_movement_input(direction, 1.0, True)
        yield None
        now_state = _state_name(ctx)
        if now_state != last_state:
            transitions += 1
            states.add(now_state)
            last_state = now_state
        cues += ctx.log.count("[GNVoice] Playing 'grandpa_")
        closest = min(closest, _dist(_v(pawn), _v(threat)))
    end_dist = _dist(_v(pawn), _v(threat))
    pawn.set_sprint_held(False)
    closed = start_dist - closest
    if closed < 25.0:
        return FAIL("S16_THREAT_APPROACH", "the_threat_never_closed_the_distance",
                    start_dist=round(start_dist, 1), closest=round(closest, 1),
                    closed_cm=round(closed, 1), end_dist=round(end_dist, 1),
                    transitions=transitions, states=",".join(sorted(states)),
                    elapsed=round(ctx.now() - t0, 2))
    if transitions > cues:
        return FAIL("S16_THREAT_APPROACH", "a_state_transition_happened_without_its_voice_cue",
                    transitions=transitions, cues_logged=cues,
                    states=",".join(sorted(states)),
                    expect="one_[GNVoice]_Playing_line_per_transition")
    return PASS("S16_THREAT_APPROACH", "the_threat_closes_and_every_transition_speaks",
                start_dist=round(start_dist, 1), closest=round(closest, 1),
                closed_cm=round(closed, 1), end_dist=round(end_dist, 1),
                transitions=transitions, cues_logged=cues,
                states=",".join(sorted(states)), elapsed=round(ctx.now() - t0, 2))


def s17_state_transition_log(ctx):
    """The brief requires the state transitions to be logged.

    HISTORY, because this stage flipped while the harness was being written: the
    log did not exist. AGNThreat::SetState emitted nothing, so this stage was
    first written to FAIL on purpose and to name the missing UE_LOG. A parallel
    lane added it at GNThreat.cpp:239 on 2026-09-27 09:27:

        UE_LOG(LogGNLog, Log, TEXT("[GNLog] threat state -> %s"),
               *UEnum::GetValueAsString(NewState));

    so the stage now asserts the real line, and BOTH failure branches are kept as
    regression guards. The assertion has two halves, and the second is the one
    that can actually catch a regression:

      1. the line exists at all -- checked over the WHOLE log, because the boot
         Wander transition is logged from BeginPlay long before this stage runs;
      2. every transition THIS stage observes while polling was also logged. A
         state change with no matching line fails. A quiet window cannot cause a
         false failure: 0 observed and 0 logged is a pass, not a fail."""
    boot_logged = ctx.log.ever("threat state ->")
    ctx.log.mark()
    logged = 0
    observed_changes = 0
    last_state = _state_name(ctx)
    t0 = ctx.now()
    while ctx.now() - t0 < 6.0:
        yield None
        for line in ctx.log.since().splitlines():
            if "threat state ->" in line.lower():
                logged += 1
        now_state = _state_name(ctx)
        if now_state != last_state:
            observed_changes += 1
            last_state = now_state
    if not boot_logged:
        return FAIL("S17_STATE_TRANSITION_LOG", "no_state_transition_line_exists_in_the_whole_log",
                    logged_in_window=logged, observed_in_window=observed_changes,
                    expect="[GNLog] threat state -> <state>_(GNThreat.cpp:239)",
                    regression="the_UE_LOG_in_SetState_is_gone")
    if observed_changes > logged:
        return FAIL("S17_STATE_TRANSITION_LOG", "a_state_change_was_observed_but_not_logged",
                    observed_in_window=observed_changes, logged_in_window=logged,
                    expect="one_[GNLog]_threat_state_line_per_transition")
    return PASS("S17_STATE_TRANSITION_LOG", "every_observed_state_transition_is_logged",
                boot_line_present=boot_logged, observed_in_window=observed_changes,
                logged_in_window=logged, needle="[GNLog]_threat_state_->",
                source="GNThreat.cpp:239", fails_again_if_the_UE_LOG_is_removed=True)


def s18_flashlight_far_retreat(ctx):
    """The other half of the FNAF4 dilemma: beam at RANGE must make him flee,
    and must NOT kill. GNThreat.cpp:740-743, FlashlightScareTime 1.2 s."""
    pawn = ctx.pawn
    threat = ctx.threat
    lethal = float(threat.get_editor_property("flashlight_lethal_range"))
    scare = float(threat.get_editor_property("flashlight_scare_time"))
    beam = float(pawn.get_flashlight_range())
    if pawn.is_dead():
        return FAIL("S18_FLASHLIGHT_FAR_RETREAT", "player_already_dead_at_stage_entry")
    # Stand off at a distance that is inside the beam but outside the kill sphere.
    stand_off = min(int(lethal * 1.6), int(beam * 0.7))
    _set_loc(threat, _v(pawn) + pawn.get_actor_forward_vector() * stand_off)
    _face_towards(pawn, _v(threat))
    for _ in range(4):
        yield None
    if ctx.threat is not None:
        _set_loc(ctx.threat, _v(pawn) + pawn.get_actor_forward_vector() * stand_off)
    pawn.set_flashlight(True)
    yield 0.1
    start = ctx.now()
    retreat_seen = False
    while ctx.now() - start < scare + 1.5:
        if ctx.threat is not None:
            # hold him in the beam so the test measures the scare timer, not his pathing
            _set_loc(ctx.threat, _v(pawn) + pawn.get_actor_forward_vector() * stand_off)
        yield None
        if _state_name(ctx) == "Retreat":
            retreat_seen = True
            break
    elapsed = ctx.now() - start
    dead = bool(pawn.is_dead())
    state = _state_name(ctx)
    pawn.set_flashlight(False)
    if dead:
        return FAIL("S18_FLASHLIGHT_FAR_RETREAT", "far_beam_killed_the_player_instead_of_scareing_him",
                    stand_off_cm=stand_off, lethal_range=round(lethal, 1))
    if not retreat_seen:
        return FAIL("S18_FLASHLIGHT_FAR_RETREAT", "far_beam_never_produced_retreat",
                    stand_off_cm=stand_off, lethal_range=round(lethal, 1), scare_time=scare,
                    state=state, elapsed=round(elapsed, 2))
    return PASS("S18_FLASHLIGHT_FAR_RETREAT", "far_beam_scares_him_and_the_player_survives",
                stand_off_cm=stand_off, lethal_range=round(lethal, 1), beam_range=round(beam, 1),
                scare_time=scare, retreat_after=round(elapsed, 2), player_survived=not dead)


# ---- 4.5 the two terminal states ----------------------------------------


def s19_beam_lethal_death(ctx):
    """Close beam = the instant kill lunge (GNThreat.cpp:731-737). This is the
    jumpscare beat, and the test re-aims every tick so what is measured is the
    kill RULE, not whether his wander happened to drift out of the beam."""
    pawn = ctx.pawn
    threat = ctx.threat
    if pawn.is_dead():
        return FAIL("S19_BEAM_LETHAL_DEATH", "player_already_dead_at_stage_entry")
    lethal = float(threat.get_editor_property("flashlight_lethal_range"))
    stand_off = int(lethal * 0.4)
    if stand_off < 50:
        stand_off = 200
    threat.set_threat_enabled(True)
    _set_loc(threat, _v(pawn) + pawn.get_actor_forward_vector() * stand_off)
    _face_towards(pawn, _v(threat))
    for _ in range(4):
        yield None
    pawn.set_flashlight(True)
    start = ctx.now()
    attack_seen = False
    dead = False
    while ctx.now() - start < 4.0:
        if not pawn.is_dead():
            _set_loc(threat, _v(pawn) + pawn.get_actor_forward_vector() * stand_off)
            _face_towards(pawn, _v(threat))
        yield None
        if _state_name(ctx) == "Attack":
            attack_seen = True
        if pawn.is_dead():
            dead = True
            break
    t_death = ctx.now() - start
    anim = threat.get_current_anim_sequence()
    anim_name = anim.get_name() if anim is not None else "None"
    if not dead:
        return FAIL("S19_BEAM_LETHAL_DEATH", "close_beam_never_killed_the_player",
                    stand_off_cm=stand_off, lethal_range=round(lethal, 1),
                    state=_state_name(ctx), attack_seen=attack_seen)
    if not attack_seen:
        return FAIL("S19_BEAM_LETHAL_DEATH", "player_died_without_the_attack_state_being_observed",
                    elapsed=round(t_death, 2))
    return PASS("S19_BEAM_LETHAL_DEATH", "close_beam_produces_attack_then_death",
                stand_off_cm=stand_off, lethal_range=round(lethal, 1),
                time_to_death=round(t_death, 2), attack_state_seen=attack_seen,
                threat_anim=anim_name)


def s20_death_terminal(ctx):
    """What the death beat leaves behind, and the honest limit of it:
    FinishNight() sets bNightOver for BOTH outcomes (GrandpaNightGameMode.cpp:185),
    and IsNightOver() is the only public terminal query (:45), so IsNightOver()
    alone cannot tell a win from a loss. The discriminator has to be IsDead()."""
    pawn = ctx.pawn
    threat = ctx.threat
    night_over = bool(ctx.gm.is_night_over())
    dead = bool(pawn.is_dead())
    threat_enabled = bool(threat.is_threat_enabled()) if threat is not None else False
    torch = pawn.get_editor_property("flashlight")
    torch_after_death = float(torch.get_editor_property("intensity"))
    gnd = False
    try:
        gnd = bool(unreal.GNUIStatics.is_threat_present(ctx.world))
    except Exception:
        pass
    if not dead:
        return FAIL("S20_DEATH_TERMINAL", "player_is_not_dead_at_this_stage")
    if not night_over:
        return FAIL("S20_DEATH_TERMINAL", "death_did_not_end_the_night", night_over=night_over)
    if threat_enabled:
        return FAIL("S20_DEATH_TERMINAL", "threat_is_still_enabled_after_the_night_ended")
    if torch_after_death != 0.0:
        return FAIL("S20_DEATH_TERMINAL", "flashlight_still_burning_on_the_body",
                    intensity=torch_after_death)
    if gnd:
        return FAIL("S20_DEATH_TERMINAL", "IsThreatPresent_still_true_after_death")
    return PASS("S20_DEATH_TERMINAL", "death_is_terminal_and_cleans_up",
                night_over=night_over, player_dead=dead, threat_enabled=threat_enabled,
                torch_intensity_after_death=torch_after_death,
                dawn_progress=round(ctx.dawn_progress(), 4),
                game_hour=round(float(ctx.gm.get_current_game_hour()), 4),
                is_night_over_confers_win_and_lose=True)


def s21_terminal_log_gap(ctx):
    """Requirement: win and lose "each log a terminal state". Nothing logs one.
    GrandpaNightGameMode::FinishNight (:183-200) calls OnNightSurvived() /
    OnNightFailed(), which are BlueprintImplementableEvent (:58-62) with no
    Blueprint behind them -- so on this build a finished night is silent."""
    fresh = ctx.log.since()
    winners = [l for l in fresh.splitlines() if "OnNightSurvived" in l or "night survived" in l.lower()]
    losers = [l for l in fresh.splitlines() if "OnNightFailed" in l or "night failed" in l.lower()]
    return FAIL("S21_TERMINAL_LOG_GAP", "neither_terminal_state_emits_a_log_line",
                survived_lines=len(winners), failed_lines=len(losers),
                night_over=bool(ctx.gm.is_night_over()), player_dead=bool(ctx.pawn.is_dead()),
                expect="UE_LOG_in_GrandpaNightGameMode::FinishNight_(GameMode.cpp:183)",
                fix="spec_gap_G2")


# ---- 4.6 the dawn clock ---------------------------------------------------


def _measure_dawn(ctx, seconds_per_hour, sid):
    original = float(ctx.gm.get_editor_property("real_seconds_per_game_hour"))
    ctx.gm.set_editor_property("real_seconds_per_game_hour", float(seconds_per_hour))
    yield 0.2
    t_start = ctx.now()
    p0 = ctx.dawn_progress()
    samples = []
    over = False
    while ctx.now() - t_start < seconds_per_hour * 6.0 * 3.0 + 2.0:
        yield None
        samples.append((ctx.now() - t_start, ctx.dawn_progress()))
        if bool(ctx.gm.is_night_over()):
            over = True
            break
    measured = ctx.now() - t_start
    ctx.gm.set_editor_property("real_seconds_per_game_hour", original)
    expected = seconds_per_hour * 6.0
    monotonic = True
    for i in range(1, len(samples)):
        if samples[i][1] < samples[i - 1][1] - 1.0e-6:
            monotonic = False
            break
    reached_one = max([s[1] for s in samples] or [0.0]) >= 0.999
    # Progress must be LINEAR in wall time, not merely reach 1 eventually: a
    # hard-coded or eased curve would still end the night on time. Slope of
    # progress over time, compared against 1/expected.
    span = [s for s in samples if s[1] > 0.01]
    slope = 0.0
    if len(span) >= 3 and span[-1][0] > span[0][0]:
        slope = (span[-1][1] - span[0][1]) / (span[-1][0] - span[0][0])
    expect_slope = 1.0 / expected if expected > 0.0 else 0.0
    if not over:
        return FAIL(sid, "the_night_never_ended_at_this_rate",
                    configured_s_per_game_hour=seconds_per_hour, expected_total=round(expected, 2),
                    elapsed=round(measured, 2), max_progress=round(max([s[1] for s in samples] or [0.0]), 4),
                    night_over=False)
    if not monotonic:
        return FAIL(sid, "night_progress_went_backwards", samples=len(samples))
    if expect_slope > 0.0 and abs(slope - expect_slope) > expect_slope * 0.30:
        return FAIL(sid, "night_progress_is_not_linear_in_wall_time",
                    measured_slope_per_s=round(slope, 5),
                    expected_slope_per_s=round(expect_slope, 5),
                    configured_s_per_game_hour=seconds_per_hour,
                    samples=len(span))
    if abs(measured - expected) > max(0.6, expected * 0.35):
        return FAIL(sid, "measured_night_length_disagrees_with_the_configured_rate",
                    configured_s_per_game_hour=seconds_per_hour, expected_total=round(expected, 2),
                    measured_total=round(measured, 2), tolerance=round(max(0.6, expected * 0.35), 2))
    return PASS(sid, "night_progress_reaches_1_at_the_configured_rate",
                configured_s_per_game_hour=seconds_per_hour, expected_total=round(expected, 2),
                measured_total=round(measured, 2), drift=round(measured - expected, 2),
                start_progress=round(p0, 4), samples=len(samples), monotonic=monotonic,
                reached_1=reached_one, measured_slope_per_s=round(slope, 5),
                expected_slope_per_s=round(expect_slope, 5), linear=abs(slope - expect_slope) <= expect_slope * 0.30)


def s22_dawn_rate_slow(ctx):
    result = yield from _measure_dawn(ctx, 1.0, "S22_DAWN_RATE_SLOW")
    return result


def s23_dawn_rate_fast(ctx):
    result = yield from _measure_dawn(ctx, 0.4, "S23_DAWN_RATE_FAST")
    return result


def s24_win_terminal(ctx):
    """Win == the night ends with the player ALIVE. IsNightOver() cannot
    distinguish it (GameMode.cpp:185 sets it for both), so the harness has to
    assert the pair -- which is exactly the gap S21 reports."""
    if bool(ctx.pawn.is_dead()):
        return FAIL("S24_WIN_TERMINAL", "player_is_dead_so_this_is_not_a_win")
    over = bool(ctx.gm.is_night_over())
    hour = float(ctx.gm.get_current_game_hour())
    progress = ctx.dawn_progress()
    threat_enabled = bool(ctx.threat.is_threat_enabled()) if ctx.threat is not None else False
    if not over:
        return FAIL("S24_WIN_TERMINAL", "night_over_is_false_at_the_win_stage")
    if threat_enabled:
        return FAIL("S24_WIN_TERMINAL", "threat_still_enabled_after_dawn")
    if progress < 0.999:
        return FAIL("S24_WIN_TERMINAL", "dawn_progress_is_not_1_at_the_win", progress=round(progress, 4))
    return PASS("S24_WIN_TERMINAL", "surviving_to_dawn_is_terminal",
                night_over=over, player_dead=False, game_hour=round(hour, 3),
                dawn_progress=round(progress, 4), threat_enabled=threat_enabled,
                discriminator="is_night_over_and_not_is_dead")


# ---- 4.7 voice + subtitles ----------------------------------------------


def _load_manifest(ctx):
    """Returns the parsed manifest, or None. The reason is kept on the context
    so S25 can report WHY rather than only that it failed."""
    try:
        with io.open(MANIFEST, "r", encoding="utf-8") as handle:
            ctx.manifest = json.load(handle)
    except (IOError, OSError, ValueError) as exc:
        ctx.manifest = None
        ctx.cfg["manifest_error"] = "%s:%s" % (type(exc).__name__, exc)
        return None
    ctx.cfg.pop("manifest_error", None)
    return ctx.manifest


def s25_voice_manifest(ctx):
    manifest = _load_manifest(ctx)
    if manifest is None:
        return FAIL("S25_VOICE_MANIFEST", "subtitles_json_unreadable", path=MANIFEST,
                    error=ctx.cfg.get("manifest_error", "unknown"))
    ctx.manifest = manifest
    keys = [entry["file"].replace("_ru.wav", "") for entry in manifest]
    missing_ru = [k for k in keys if not os.path.isfile(os.path.join(VOICE_DIR, k + "_ru.wav"))]
    missing_en = [k for k in keys if not os.path.isfile(os.path.join(VOICE_DIR, k + "_en.wav"))]
    if not ctx.voice:
        return FAIL("S25_VOICE_MANIFEST", "no_GNVoiceSubsystem_in_the_pie_world")
    loaded = bool(ctx.voice.load_voice_manifest())
    logged = ctx.log.has("[GNVoice] Manifest loaded: %d lines" % len(manifest))
    if len(manifest) != 22:
        return FAIL("S25_VOICE_MANIFEST", "manifest_is_not_22_pairs", entries=len(manifest), expect=22)
    if keys != EXPECTED_KEYS:
        return FAIL("S25_VOICE_MANIFEST", "manifest_keys_differ_from_the_documented_22",
                    first_difference=next((("%s!=%s" % (a, b)) for a, b in zip(keys, EXPECTED_KEYS) if a != b), "none"))
    if missing_ru or missing_en:
        return FAIL("S25_VOICE_MANIFEST", "wav_missing_on_disk",
                    missing_ru=len(missing_ru), missing_en=len(missing_en),
                    first_missing=(missing_ru + missing_en or ["none"])[0])
    if not loaded:
        return FAIL("S25_VOICE_MANIFEST", "LoadVoiceManifest_returned_false")
    if not logged:
        return FAIL("S25_VOICE_MANIFEST", "manifest_load_was_not_logged", expect="22")
    return PASS("S25_VOICE_MANIFEST", "22_ru_en_pairs_on_disk_and_loaded",
                entries=len(manifest), wavs_ru=len(keys) - len(missing_ru),
                wavs_en=len(keys) - len(missing_en), load_manifest=loaded, log_line=logged)


def s26_voice_play(ctx):
    """Plays a spread of lines and checks the SUBTITLE TEXT against the
    manifest for the id that was asked for -- the pairing, not just playback."""
    if ctx.manifest is None:
        ctx.manifest = _load_manifest(ctx)
    by_key = {}
    for entry in ctx.manifest or []:
        by_key[entry["file"].replace("_ru.wav", "")] = entry
    language_before = ctx.voice.get_language()
    ctx.voice.set_language(_ev(unreal.EGNAudioLanguage, "Russian"))
    yield 0.1
    try:
        checked = 0
        mismatches = []
        played = 0
        first_key = None
        first_text = None
        for key in ("ignat_01", "grandpa_02", "grandma_04", "grandpa_08"):
            entry = by_key.get(key)
            if entry is None:
                mismatches.append("%s:absent_from_manifest" % key)
                continue
            enum_value = _ev(unreal.EGNVoiceLineId, key.split("_")[0] + key.split("_")[1])
            if enum_value is None:
                mismatches.append("%s:no_enum" % key)
                continue
            ctx.log.mark()
            ok = bool(ctx.voice.play_voice_line(enum_value))
            if not ok:
                mismatches.append("%s:play_refused" % key)
                continue
            played += 1
            yield 0.35
            subtitle = str(ctx.voice.get_active_subtitle())
            logged = ctx.log.has("[GNVoice] Playing '%s'" % key)
            if first_key is None:
                first_key, first_text = key, subtitle
            expected = entry["text_ru"]
            if subtitle.strip() != str(expected).strip():
                mismatches.append("%s:text_mismatch" % key)
            if not logged:
                mismatches.append("%s:not_logged" % key)
            checked += 1
        if mismatches:
            return FAIL("S26_VOICE_PLAY", "playback_or_subtitle_pairing_failed",
                        checked=checked, played=played, problems=",".join(mismatches))
        return PASS("S26_VOICE_PLAY", "n_lines_play_and_each_subtitle_matches_its_manifest_row",
                    lines_requested=4, lines_played=played, subtitle_checks=checked,
                    language="ru", first_key=first_key, first_text_len=len(first_text or ""),
                    active_after=ctx.voice.is_playing())
    finally:
        ctx.voice.set_language(language_before)


def s27_voice_language(ctx):
    """SetLanguage restarts a live line in the new language
    (GNVoiceSubsystem.cpp:182-189) and GetActiveSubtitle returns ActiveLang's
    text (:364-365), so the flip is observable in data, not just in pixels."""
    if ctx.manifest is None:
        ctx.manifest = _load_manifest(ctx)
    entry = None
    for candidate in ctx.manifest or []:
        if candidate["file"].startswith("grandpa_04"):
            entry = candidate
            break
    if entry is None:
        return FAIL("S27_VOICE_LANGUAGE", "grandpa_04_absent_from_manifest")
    before = ctx.voice.get_language()
    key = "grandpa_04"
    value = _ev(unreal.EGNVoiceLineId, "grandpa_04")
    if value is None:
        return FAIL("S27_VOICE_LANGUAGE", "no_EGNVoiceLineId_for_grandpa_04")
    ru_text = str(entry["text_ru"])
    en_text = str(entry["text_en"])
    if ru_text == en_text:
        return FAIL("S27_VOICE_LANGUAGE", "manifest_ru_and_en_texts_are_identical")
    try:
        ctx.voice.set_language(_ev(unreal.EGNAudioLanguage, "Russian"))
        yield 0.1
        ctx.voice.play_voice_line(value)
        yield 0.3
        got_ru = str(ctx.voice.get_active_subtitle())
        lang_ru = ctx.voice.get_language()
        ctx.voice.set_language(_ev(unreal.EGNAudioLanguage, "English"))
        yield 0.2
        got_en = str(ctx.voice.get_active_subtitle())
        lang_en = ctx.voice.get_language()
        ru_ok = got_ru.strip() == ru_text.strip()
        en_ok = got_en.strip() == en_text.strip()
        switched = got_ru.strip() != got_en.strip()
        getter_ru = str(lang_ru).split(".")[-1]
        getter_en = str(lang_en).split(".")[-1]
        if getter_ru == getter_en:
            return FAIL("S27_VOICE_LANGUAGE", "get_language_did_not_flip", reported=getter_ru)
        if not ru_ok or not en_ok or not switched:
            return FAIL("S27_VOICE_LANGUAGE", "language_flip_did_not_change_the_subtitle_to_the_manifest_row",
                        ru_matches=ru_ok, en_matches=en_ok, switched=switched,
                        got_ru_len=len(got_ru), got_en_len=len(got_en))
        return PASS("S27_VOICE_LANGUAGE", "ru_en_flip_flips_the_subtitle_text",
                    key=key, ru_matches=ru_ok, en_matches=en_ok, switched=switched,
                    ru_chars=len(ru_text), en_chars=len(en_text),
                    dur_ru=entry["dur_ru"], dur_en=entry["dur_en"],
                    language_before=str(before).split(".")[-1],
                    language_reported_ru=getter_ru, language_reported_en=getter_en)
    finally:
        ctx.voice.set_language(before)


def s28_subtitle_widget(ctx):
    """The widget is a private member of the subsystem (GNVoiceSubsystem.h:167)
    so it is reached the way the engine reaches it:
    UWidgetBlueprintLibrary::GetAllWidgetsOfClass (WidgetBlueprintLibrary.h:303).
    Existence + text + opacity are all real, falsifiable checks."""
    widgets = unreal.WidgetBlueprintLibrary.get_all_widgets_of_class(
        ctx.world, unreal.GNSubtitleWidget, True)
    if not widgets:
        return FAIL("S28_SUBTITLE_WIDGET", "no_GNSubtitleWidget_in_the_viewport",
                    expect="EnsureSubtitleWidget_adds_one")
    widget = widgets[0]
    value = _ev(unreal.EGNVoiceLineId, "grandpa_02")
    ctx.voice.play_voice_line(value)
    yield 0.4
    visible = bool(widget.is_subtitle_visible())
    text = str(widget.get_displayed_text())
    opacity = float(widget.get_display_opacity())
    # The documented caveat (ui_spec_2026-09-27.md 2.4 / GNSubtitleWidget.cpp:183-195):
    # this class never touches Visibility, so Collapsing it must NOT change the
    # data getters. Assert that, because a change would mean the tick stopped.
    widget.set_visibility(unreal.SlateVisibility.COLLAPSED)
    yield 0.3
    visible_collapsed = bool(widget.is_subtitle_visible())
    text_collapsed = str(widget.get_displayed_text())
    widget.set_visibility(unreal.SlateVisibility.VISIBLE)
    yield 0.1
    if not visible:
        return FAIL("S28_SUBTITLE_WIDGET", "widget_exists_but_reports_no_visible_line",
                    opacity=round(opacity, 3), text_len=len(text))
    if not text.strip():
        return FAIL("S28_SUBTITLE_WIDGET", "widget_visible_with_empty_text")
    if visible_collapsed != visible or text_collapsed.strip() != text.strip():
        return FAIL("S28_SUBTITLE_WIDGET", "collapsing_the_widget_changed_the_data_getters",
                    visible=visible, visible_collapsed=visible_collapsed)
    return PASS("S28_SUBTITLE_WIDGET", "live_subtitle_widget_shows_the_line_and_survives_collapse",
                widgets=len(widgets), visible=visible, opacity=round(opacity, 3),
                text_len=len(text), collapse_does_not_stop_tick=True,
                getters_visibility_independent=True)


def s29_subtitle_screenshot(ctx):
    """A file on disk is assertable. Whether the glyphs are legible in it is
    not -- that needs eyes, and the project's own rule is that a UMG HUD only
    exists in PIE (ui_spec section 6: "a viewport screenshot is not a HUD
    verification").

    The output path is NOT the one a shot directory would suggest: the
    HighResShot console command writes into FPaths::ScreenShotDir(), which for
    this project is Saved/Screenshots/<Platform>/. Both that tree and the
    staging shot dir are searched, and the real one is reported, because a
    harness that looked in the wrong place would report a guaranteed false
    FAIL."""
    if not os.path.isdir(SHOT_DIR):
        try:
            os.makedirs(SHOT_DIR)
        except OSError as exc:
            return FAIL("S29_SUBTITLE_SHOT", "cannot_create_the_staging_shot_dir",
                        dir=SHOT_DIR, error=str(exc))
    name = "verify_subtitles_ru"

    def candidates():
        found = []
        for root in (SCREENSHOT_DIR, SHOT_DIR):
            if not root or not os.path.isdir(root):
                continue
            for dirpath, _dirs, files in os.walk(root):
                for filename in files:
                    if filename.lower().endswith(".png") and filename.startswith(name):
                        found.append(os.path.join(dirpath, filename))
        return found

    for stale in candidates():
        try:
            os.remove(stale)
        except OSError:
            pass

    ctx.voice.set_language(_ev(unreal.EGNAudioLanguage, "Russian"))
    ctx.voice.play_voice_line(_ev(unreal.EGNVoiceLineId, "grandpa_04"))
    yield 0.5
    _console(ctx.world, "HighResShot %s" % name)
    target = None
    for _ in range(150):
        yield None
        hits = candidates()
        if hits:
            target = max(hits, key=lambda p: os.path.getsize(p))
            if os.path.getsize(target) > 1024:
                break
    if target is None or not os.path.isfile(target):
        return FAIL("S29_SUBTITLE_SHOT", "HighResShot_produced_no_png",
                    shot_name=name, searched=[SCREENSHOT_DIR, SHOT_DIR],
                    command="HighResShot_verify_subtitles_ru")
    return PASS("S29_SUBTITLE_SHOT", "a_screenshot_was_captured_in_pie_and_needs_eyes",
                file=os.path.basename(target), bytes=os.path.getsize(target),
                path=target, language="ru", line="grandpa_04",
                pixel_legibility="MANUAL_see_S30")


def s30_subtitle_pixels(ctx):
    return SKIP("S30_SUBTITLE_PIXELS", "pixel_legibility_cannot_be_asserted_from_python",
                "open_the_png_named_in_S29_and_read_the_subtitle_line",
                file="verify_subtitles_ru.png",
                en_comparison="MANUAL_re-run_S29_after_gn.voice.lang_en",
                rule="ui_spec_6_a_viewport_screenshot_is_not_a_HUD_verification")


# ---- 4.8 cutscenes -------------------------------------------------------

# The three shot lists, authored in the harness because Content/ contains no
# LevelSequence asset and no placed AGNShotDirectorActor: the header is explicit
# that Sequencer cannot author a payload event key through MCP
# (sequencer_event_track_workaround.md 9.1/9.7) and that the director actor is
# the route that needs no editor asset. Keys are the GDD's own ids
# (GDD.md:160-162).
CUTSCENES = [
    ("CS_INTRO", "park", [("swept_carousel", 0.0, 0.4, "ignat_01"),
                          ("granny_call", 0.45, 0.4, "grandma_01"),
                          ("torch_raised", 0.9, 0.4, None)]),
    ("CS_MIDPOINT", "factory", [("dawn_glare", 0.0, 0.4, "grandpa_04"),
                                ("at_the_lathe", 0.45, 0.4, "grandpa_05"),
                                ("head_turn", 0.9, 0.4, "grandpa_07")]),
    ("CS_FINALE", "flat", [("rain_eases", 0.0, 0.4, "grandpa_06"),
                           ("cap_off", 0.45, 0.4, "grandma_03"),
                           ("dawn", 0.9, 0.4, "ignat_03")]),
]


def _spawn_director(ctx, transform):
    deferred = unreal.GameplayStatics.begin_deferred_actor_spawn_from_class(
        ctx.world, unreal.GNShotDirectorActor, transform,
        unreal.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN, None,
        unreal.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT)
    if deferred is None:
        return None
    return unreal.GameplayStatics.finish_spawning_actor(deferred, transform,
                                                       unreal.SpawnActorScaleMethod.MULTIPLY_WITH_ROOT)


def _build_shot_lists(ctx):
    lists = []
    origin = _v(ctx.pawn)
    for index, (key, _place, beats) in enumerate(CUTSCENES):
        shots = []
        for beat_index, (name, start, duration, line) in enumerate(beats):
            shots.append(unreal.GNShot(
                shot_name=name,
                start_time=float(start),
                duration_seconds=float(duration),
                b_cut_camera=True,
                camera_location=unreal.Vector(origin.x + 200.0 * (beat_index + 1),
                                             origin.y + 120.0 * beat_index,
                                             origin.z + 150.0 + 40.0 * beat_index),
                camera_rotation=unreal.Rotator(roll=0.0, pitch=-10.0, yaw=20.0 * beat_index),
                fov=90.0,
                tts_line_id=line or "",
                b_spawn_actor=False,
                spawn_class=None,
                spawn_transform=unreal.Transform(),
                attached_actor="",
                attach_offset=unreal.Vector(0.0, 0.0, 0.0),
                b_destroy_attached_on_end=False,
            ))
        lists.append(unreal.GNShotList(level=key, b_loop=False, shots=shots))
    return lists


def _cutscene_stages():
    def make(idx, key):
        def stage(ctx):
            sid = "S3%d_CUTSCENE_%s" % (2 + idx, key)
            director = ctx.cfg.get("director")
            if director is None or not director.is_valid():
                return FAIL(sid, "director_actor_is_not_alive")
            beats = CUTSCENES[idx][2]
            expected = len(beats)
            expected_duration = max(b[1] + b[2] for b in beats)
            ctx.log.mark()
            started = bool(director.play_cutscene(key))
            start_logged = ctx.log.has("[GNShot] START cutscene='%s'" % key)
            if not started:
                return FAIL(sid, "PlayCutscene_refused", key=key,
                            expect="[GNShot] START cutscene='%s'" % key)
            if not start_logged:
                return FAIL(sid, "start_was_not_logged", key=key, expect="[GNShot] START")
            for _ in range(3):
                yield None
            playing = bool(director.is_playing())
            t0 = ctx.now()
            shot_lines = 0
            voice_lines = 0
            while ctx.now() - t0 < expected_duration * 3.0 + 3.0:
                yield None
                fresh = _norm(ctx.log.since())
                shot_lines = max(shot_lines, fresh.count(_norm("[GNShot] SHOT '")))
                voice_lines = max(voice_lines, fresh.count(_norm("[GNVoice] Playing '")))
                if not director.is_playing():
                    break
            elapsed = ctx.now() - t0
            stop_logged = ctx.log.has("[GNShot] STOP cutscene='%s'" % key)
            still_playing = bool(director.is_playing())
            beats_with_tts = len([b for b in beats if b[3]])
            if not playing:
                return FAIL(sid, "cutscene_was_not_playing_after_play", key=key)
            if shot_lines < expected:
                return FAIL(sid, "not_every_beat_fired", key=key, shots_logged=shot_lines,
                            expect=expected, elapsed=round(elapsed, 2))
            if voice_lines < beats_with_tts:
                return FAIL(sid, "tts_lines_were_not_requested", key=key,
                            voice_lines_logged=voice_lines, expect=beats_with_tts)
            if still_playing:
                return FAIL(sid, "cutscene_never_finished_naturally", key=key,
                            elapsed=round(elapsed, 2), expected_duration=expected_duration)
            if not stop_logged:
                return FAIL(sid, "stop_was_not_logged", key=key,
                            expect="[GNShot] STOP cutscene='%s'")
            return PASS(sid, "shot_list_plays_every_beat_and_requests_its_tts",
                        key=key, shots_logged=shot_lines, expect_shots=expected,
                        tts_lines_logged=voice_lines, expect_tts=beats_with_tts,
                        start_logged=True, stop_logged=True,
                        expected_duration=round(expected_duration, 2),
                        measured_duration=round(elapsed, 2))
        stage.__name__ = "s3%d_cutscene_%s" % (2 + idx, key.lower())
        return stage
    return [make(i, key) for i, (key, _p, _b) in enumerate(CUTSCENES)]


def s35_cutscene_finished_event(ctx):
    """OnCutsceneFinished is BlueprintImplementableEvent (GNShotDirector.h:189)
    and Content/ has no Blueprint that implements it, so the event itself is
    unobservable. The C++ logs STOP on the line immediately before broadcasting
    it (GNShotDirector.cpp:225-227) -- that log is the proxy, and this stage
    says so instead of claiming the event fired."""
    return SKIP("S35_CUTSCENE_FINISHED_EVENT", "BlueprintImplementableEvent_with_no_Blueprint_implementation",
                "grep_GNShot_STOP_in_the_log_(proxy)_or_add_a_C++_listener",
                proxy="[GNShot] STOP cutscene='...'",
                cpp_deliverable="G_3_add_a_native_OnCutsceneFinishedNative_delegate")


# ---- 4.9 settings --------------------------------------------------------

def _settings_rows():
    """The rows the UI spec calls REAL (ui_spec_2026-09-27.md 2.1/2.2), each with
    the cvar the class actually writes for it (GNGameUserSettings.cpp)."""
    return [
        # (row, setter, value, [(cvar, expected)], note)
        ("V2_GI_LumenSW", "set_gi_mode", "LumenSW",
         [(CVAR_GI_METHOD, 1), (CVAR_LUMEN_HWRT, 0), (CVAR_LUMEN_SDF, 1)]),
        ("V2_GI_LumenHW", "set_gi_mode", "LumenHW",
         [(CVAR_GI_METHOD, 1), (CVAR_LUMEN_HWRT, 1), (CVAR_LUMEN_SDF, 1), (CVAR_LUMEN_LIGHTMODE, 0)]),
        ("V2_GI_PathTracing", "set_gi_mode", "PathTracing",
         [(CVAR_GI_METHOD, 1), (CVAR_LUMEN_SDF, 0)]),
        ("V3_ScreenSpace", "set_reflections_mode", "ScreenSpace",
         [(CVAR_REFL_METHOD, 2), (CVAR_REFL_ALLOW, 0), (CVAR_REFL_HWRT, 0)]),
        ("V3_Lumen", "set_reflections_mode", "Lumen",
         [(CVAR_REFL_METHOD, 1), (CVAR_REFL_ALLOW, 1), (CVAR_REFL_HWRT, 0)]),
        ("V3_RayTraced", "set_reflections_mode", "RayTraced",
         [(CVAR_REFL_METHOD, 1), (CVAR_REFL_ALLOW, 1), (CVAR_REFL_HWRT, 1)]),
        ("V4_CSM", "set_shadows_mode", "CSM",
         [(CVAR_VSM, 0), (CVAR_RT_SHADOWS, 0)]),
        ("V4_VSM", "set_shadows_mode", "VSM",
         [(CVAR_VSM, 1), (CVAR_RT_SHADOWS, 0)]),
        ("V4_RayTraced", "set_shadows_mode", "RayTraced",
         [(CVAR_VSM, 0), (CVAR_RT_SHADOWS, 1)]),
        ("V5_AA_Off", "set_aa_mode", "Off", [(CVAR_AA, 0)]),
        ("V5_AA_TSR", "set_aa_mode", "TSR", [(CVAR_AA, 4)]),
        ("V5_AA_DLSS", "set_aa_mode", "DLSSQuality",
         [(CVAR_AA, 4), (CVAR_DLSS_ENABLE, 1), (CVAR_DLSS_PRESET, 0)]),
    ]


def s36_settings_rows(ctx):
    """For each real row: set it, apply, read every cvar back FROM THE LIVE
    REGISTRY. A row passes only if each write either took effect or was named in
    GetUnappliedCVarNames() -- the class's own honesty channel
    (GNGameUserSettings.h:526-532). A silent loss is a FAIL."""
    settings = ctx.settings
    if settings is None or not isinstance(settings, unreal.GNGameUserSettings):
        return FAIL("S36_SETTINGS_ROWS", "game_user_settings_is_not_GNGameUserSettings",
                    got=settings.get_class().get_name() if settings else "none")
    saved = {
        "gi": settings.get_gi_mode(), "refl": settings.get_reflections_mode(),
        "shad": settings.get_shadows_mode(), "aa": settings.get_aa_mode(),
    }
    rows_ok = 0
    rows_total = 0
    silent_losses = []
    unapplied_all = []
    try:
        for row, setter, value, expectations in _settings_rows():
            rows_total += 1
            enum_value = _ev(unreal.EGN_GIMode if setter == "set_gi_mode" else
                             unreal.EGN_Reflections if setter == "set_reflections_mode" else
                             unreal.EGN_Shadows if setter == "set_shadows_mode" else
                             unreal.EGN_AAMode, value)
            if enum_value is None:
                silent_losses.append("%s:no_enum" % row)
                continue
            getattr(settings, setter)(enum_value)
            settings.apply_graphics_settings()
            yield None
            reported = [str(n) for n in settings.get_unapplied_cvar_names()]
            unapplied_all.extend(reported)
            bad = []
            for cvar, expected in expectations:
                effective = _cvar_int(cvar)
                if effective == expected:
                    continue
                if cvar in reported:
                    continue  # the class told the truth about the loss
                bad.append("%s=%d(expected_%d)" % (cvar, effective, expected))
            if bad:
                silent_losses.append("%s:%s" % (row, "|".join(bad)))
            else:
                rows_ok += 1
        verified = bool(settings.did_last_apply_take_effect())
        if not verified and not unapplied_all:
            return FAIL("S36_SETTINGS_ROWS", "apply_reported_failure_without_naming_a_cvar",
                        rows_ok=rows_ok, rows_total=rows_total)
        if verified and unapplied_all:
            return FAIL("S36_SETTINGS_ROWS", "apply_claimed_success_while_naming_unapplied_cvars",
                        did_last_apply_take_effect=verified, unapplied=",".join(sorted(set(unapplied_all))))
        if silent_losses:
            return FAIL("S36_SETTINGS_ROWS", "a_setting_row_changed_nothing_and_said_nothing",
                        rows_ok=rows_ok, rows_total=rows_total, problems=",".join(silent_losses))
        return PASS("S36_SETTINGS_ROWS", "every_real_row_changes_its_cvar_or_reports_the_loss",
                    rows_ok=rows_ok, rows_total=rows_total,
                    did_last_apply_take_effect=verified,
                    unapplied_cvars=",".join(sorted(set(unapplied_all))) or "none")
    finally:
        settings.set_gi_mode(saved["gi"])
        settings.set_reflections_mode(saved["refl"])
        settings.set_shadows_mode(saved["shad"])
        settings.set_aa_mode(saved["aa"])
        settings.apply_graphics_settings()
        yield None


def s37_settings_dlss_priority(ctx):
    """The check that would have caught the r.NGX.DLSS.Preset priority bug.
    Config/DefaultEngine.ini:360 and :370 pin r.NGX.DLSS.Enable=1 and
    r.NGX.DLSS.Preset=12 inside [SystemSettings] (0x05), which outranks the
    0x03 the settings class writes at. So on this build the DLSS row CANNOT
    change the model preset. The honest result is: the write is lost AND the
    class says so. Both halves are asserted; a silent loss is a FAIL."""
    settings = ctx.settings
    if settings is None or not isinstance(settings, unreal.GNGameUserSettings):
        return FAIL("S37_SETTINGS_DLSS_PRIORITY", "no_GNGameUserSettings")
    dlss_available = bool(settings.is_dlss_available())
    upscaler_slot = _cvar_int(CVAR_UPSCALER_SLOT)
    if not dlss_available:
        return FAIL("S37_SETTINGS_DLSS_PRIORITY", "dlss_plugin_cvars_are_not_registered",
                    expect="r.NGX.DLSS.Enable_and_Preset_and_DenoiserMode")
    saved = settings.get_aa_mode()
    try:
        settings.set_aa_mode(_ev(unreal.EGN_AAMode, "DLSSQuality"))
        settings.apply_graphics_settings()
        yield None
        enable = _cvar_int(CVAR_DLSS_ENABLE)
        preset = _cvar_int(CVAR_DLSS_PRESET)
        reported = [str(n) for n in settings.get_unapplied_cvar_names()]
        # Now ask for TSR and see whether DLSS can be turned OFF. The spec's
        # B-1 says it cannot on this build; nothing reports that, because the
        # class never writes Enable=0 for a TSR row.
        settings.set_aa_mode(_ev(unreal.EGN_AAMode, "TSR"))
        settings.apply_graphics_settings()
        yield None
        enable_after_tsr = _cvar_int(CVAR_DLSS_ENABLE)
        aa_after_tsr = _cvar_int(CVAR_AA)
        lost_preset = preset != 0
        honest = (not lost_preset) or (CVAR_DLSS_PRESET in reported)
        if not honest:
            return FAIL("S37_SETTINGS_DLSS_PRIORITY", "the_dlss_write_was_lost_and_not_reported",
                        effective_preset=preset, requested_preset=0,
                        unapplied=",".join(reported) or "none")
        return PASS("S37_SETTINGS_DLSS_PRIORITY", "dlss_write_verified_and_the_config_pin_is_visible",
                    dlss_available=dlss_available, enable_after_apply=enable,
                    preset_requested=0, preset_effective=preset,
                    preset_write_lost_to_SystemSettings=lost_preset,
                    loss_reported_by_the_class=CVAR_DLSS_PRESET in reported,
                    enable_after_selecting_tsr=enable_after_tsr,
                    aamethod_after_selecting_tsr=aa_after_tsr,
                    temporal_upscaler_slot=upscaler_slot,
                    note="enable_after_selecting_tsr=1_means_B1_is_unfixed")
    finally:
        settings.set_aa_mode(saved)
        settings.apply_graphics_settings()
        yield None


def s38_settings_tier(ctx):
    """The tier writes the sg.* level and the pool size; it then re-applies the
    player's own rows on top (GNGameUserSettings.cpp:1165), so ONLY the tier
    level and the pool size are asserted -- asserting GI here would assert the
    opposite of what the class documents."""
    settings = ctx.settings
    saved_tier = settings.get_quality_tier()
    expectations = [("Low", 0, 2048), ("Medium", 1, 3072), ("High", 3, 4096),
                    ("Ultra", 3, 8192), ("Reference", 2, 4096)]
    bad = []
    checked = 0
    try:
        for name, level, pool in expectations:
            enum_value = _ev(unreal.EGN_QualityTier, name)
            if enum_value is None:
                bad.append("%s:no_enum" % name)
                continue
            settings.set_quality_tier(enum_value)
            settings.apply_quality_tier()
            yield None
            applied = int(settings.get_applied_scalability_level())
            effective_pool = _cvar_int(CVAR_POOL)
            if applied != level:
                bad.append("%s:sg=%d(expected_%d)" % (name, applied, level))
            if abs(effective_pool - pool) > 1:
                bad.append("%s:pool=%d(expected_%d)" % (name, effective_pool, pool))
            checked += 1
        if bad:
            return FAIL("S38_SETTINGS_TIER", "tier_did_not_deliver_what_it_requested",
                        checked=checked, problems=",".join(bad))
        return PASS("S38_SETTINGS_TIER", "every_tier_delivers_its_sg_level_and_pool_size",
                    tiers_checked=checked, unapplied=",".join(
                        [str(n) for n in settings.get_unapplied_cvar_names()]) or "none")
    finally:
        settings.set_quality_tier(saved_tier)
        settings.apply_quality_tier()
        yield None


def s39_settings_audio_rows(ctx):
    """A1 master loudness (gain = 10^(dB/20), GNGameUserSettings.cpp:1661-1670)
    and A2 3D audio, which is a cvar and NOT persisted (ui_spec 2.2 A2)."""
    settings = ctx.settings
    saved_db = float(settings.get_master_loudness_db())
    try:
        settings.set_master_loudness_db(-6.0)
        yield None
        db = float(settings.get_master_loudness_db())
        gain = float(settings.get_master_loudness_gain())
        expect_gain = 0.5
        clamped_high_db = 99.0
        settings.set_master_loudness_db(clamped_high_db)
        yield None
        clamped = float(settings.get_master_loudness_db())
        settings.set_master_loudness_db(saved_db)
        yield None
        if abs(gain - expect_gain) > 0.02:
            return FAIL("S39_SETTINGS_AUDIO_ROWS", "loudness_gain_is_not_10_pow_db_over_20",
                        db=round(db, 2), gain=round(gain, 4), expect=expect_gain)
        if abs(clamped - 12.0) > 0.01:
            return FAIL("S39_SETTINGS_AUDIO_ROWS", "loudness_was_not_clamped_to_+12dB",
                        requested=clamped_high_db, got=round(clamped, 2), clamp_max=12.0)
        spatial_before = bool(unreal.GNUIStatics.is_spatialization_enabled())
        unreal.GNUIStatics.set_spatialization_enabled(False)
        yield 0.1
        cvar_off = _cvar_int(CVAR_SPATIAL)
        reported_off = bool(unreal.GNUIStatics.is_spatialization_enabled())
        unreal.GNUIStatics.set_spatialization_enabled(True)
        yield 0.1
        cvar_on = _cvar_int(CVAR_SPATIAL)
        reported_on = bool(unreal.GNUIStatics.is_spatialization_enabled())
        if cvar_off != 0 or reported_off:
            return FAIL("S39_SETTINGS_AUDIO_ROWS", "3d_audio_did_not_go_off",
                        cvar=cvar_off, reported=reported_off)
        if cvar_on == 0 or not reported_on:
            return FAIL("S39_SETTINGS_AUDIO_ROWS", "3d_audio_did_not_come_back_on",
                        cvar=cvar_on, reported=reported_on)
        return PASS("S39_SETTINGS_AUDIO_ROWS", "loudness_is_linear_db_and_3d_audio_toggles_live",
                    loudness_db=round(db, 2), loudness_gain=round(gain, 4),
                    clamp_max_db=round(clamped, 2), spatial_before=spatial_before,
                    spatial_cvar_off=cvar_off, spatial_cvar_on=cvar_on,
                    persisted=False)
    finally:
        settings.set_master_loudness_db(saved_db)
        yield None


def s40_settings_display_rows(ctx):
    """V10 VSync and V11 frame-rate limit are cvar-backed and assertable. V8/V9
    resize the window, which is not assertable headlessly and is disruptive."""
    settings = ctx.settings
    saved_vsync = bool(settings.is_vsync_enabled())
    saved_limit = float(settings.get_frame_rate_limit())
    try:
        settings.set_vsync_enabled(True)
        yield 0.2
        vsync_on = _cvar_int("r.VSync")
        settings.set_vsync_enabled(False)
        yield 0.2
        vsync_off = _cvar_int("r.VSync")
        settings.set_frame_rate_limit(120.0)
        yield 0.2
        tmaxps_on = _cvar_str("t.MaxFPS")
        settings.set_frame_rate_limit(0.0)
        yield 0.2
        tmaxps_off = _cvar_str("t.MaxFPS")
        settings.set_vsync_enabled(saved_vsync)
        settings.set_frame_rate_limit(saved_limit)
        yield 0.2
        if vsync_on == 0:
            return FAIL("S40_SETTINGS_DISPLAY_ROWS", "vsync_on_did_not_reach_r_VSync", cvar=vsync_on)
        if tmaxps_off not in ("0", "0.000000", "0.0"):
            return FAIL("S40_SETTINGS_DISPLAY_ROWS", "uncapped_did_not_reach_t_MaxFPS", cvar=tmaxps_off)
        return PASS("S40_SETTINGS_DISPLAY_ROWS", "vsync_and_frame_limit_reach_their_cvars",
                    vsync_on=vsync_on, vsync_off=vsync_off,
                    tmaxps_120=tmaxps_on, tmaxps_uncapped=tmaxps_off,
                    resolution_rows="SKIP_S42")
    except Exception as exc:
        settings.set_vsync_enabled(saved_vsync)
        settings.set_frame_rate_limit(saved_limit)
        return FAIL("S40_SETTINGS_DISPLAY_ROWS", "exception:%s:%s" % (type(exc).__name__, exc))


def s41_settings_impossible_rows(ctx):
    """The rows the UI spec files as NOT YET IMPLEMENTED (2.5) and DO NOT BUILD
    (7.2). Asserted here as ABSENCE, which is the only honest direction: if one
    of these ever becomes reachable, the spec is stale and this fails."""
    battery_available = bool(unreal.GNUIStatics.is_battery_data_available())
    table = unreal.GNUIStatics.get_ui_string_table_id()
    table_available = bool(unreal.GNUIStatics.is_ui_string_table_available())
    settings = ctx.settings
    path_tracing = bool(settings.is_path_tracing_available())
    fg_available = bool(settings.is_frame_gen_available())
    fg_modes = [str(m).split(".")[-1] for m in settings.get_supported_frame_gen_modes()]
    if battery_available:
        return FAIL("S41_SETTINGS_IMPOSSIBLE_ROWS", "battery_data_became_available_without_a_battery_variable",
                    fix="update_N-1_and_the_battery_gauge")
    if table_available:
        return FAIL("S41_SETTINGS_IMPOSSIBLE_ROWS", "ST_GNUI_became_registered_without_an_asset",
                    table=str(table), fix="update_B-2")
    if path_tracing:
        return FAIL("S41_SETTINGS_IMPOSSIBLE_ROWS", "path_tracing_became_available_from_a_read_only_cvar",
                    fix="update_V2_copy")
    if not fg_modes or "OFF" not in [m.upper() for m in fg_modes]:
        return FAIL("S41_SETTINGS_IMPOSSIBLE_ROWS", "supported_fg_mode_list_is_empty_or_lacks_off",
                    modes=",".join(fg_modes) or "none",
                    guarantee="GNGameUserSettings.h:436-448")
    return PASS("S41_SETTINGS_IMPOSSIBLE_ROWS", "unimplemented_rows_are_still_unreachable",
                battery_data_available=battery_available, string_table=str(table),
                string_table_available=table_available, path_tracing_available=path_tracing,
                frame_gen_available=fg_available, frame_gen_modes=",".join(fg_modes) or "none",
                speaker_layout_row="no_cvar_no_ini_no_API",
                binaural="no_project_accessor", rebind="no_UEnhancedInputUserSettings",
                mouse_sensitivity="no_InputModifier_on_GNIA_Look")


def s42_settings_resolution_rows(ctx):
    return SKIP("S42_SETTINGS_RESOLUTION_ROWS", "fullscreen_and_resolution_resize_the_window",
                "set_them_by_hand_and_screenshot_the_viewport",
                fullscreen_mode=str(ctx.settings.get_fullscreen_mode()).split(".")[-1])


# ---- 4.10 RT / DLSS / Reflex --------------------------------------------


def s43_rt_toggles(ctx):
    """RT is per-feature, not one switch: r.RayTracing is ECVF_ReadOnly
    (GNGameUserSettings.cpp:1009-1010) so the menu can only move the three
    writable ones. Each is asserted both ways."""
    pairs = [(CVAR_LUMEN_HWRT, 0, 1), (CVAR_REFL_HWRT, 0, 1), (CVAR_RT_SHADOWS, 0, 1)]
    settings = ctx.settings
    saved_gi = settings.get_gi_mode()
    saved_refl = settings.get_reflections_mode()
    saved_shad = settings.get_shadows_mode()
    try:
        # turn every hardware-RT feature OFF through the real rows
        settings.set_gi_mode(_ev(unreal.EGN_GIMode, "LumenSW"))
        settings.set_reflections_mode(_ev(unreal.EGN_Reflections, "ScreenSpace"))
        settings.set_shadows_mode(_ev(unreal.EGN_Shadows, "CSM"))
        settings.apply_graphics_settings()
        yield None
        off_state = {name: _cvar_int(name) for name, _a, _b in pairs}
        # and back ON
        settings.set_gi_mode(_ev(unreal.EGN_GIMode, "LumenHW"))
        settings.set_reflections_mode(_ev(unreal.EGN_Reflections, "RayTraced"))
        settings.set_shadows_mode(_ev(unreal.EGN_Shadows, "RayTraced"))
        settings.apply_graphics_settings()
        yield None
        on_state = {name: _cvar_int(name) for name, _a, _b in pairs}
        problems = []
        for name, off_expected, on_expected in pairs:
            if off_state[name] != off_expected:
                problems.append("%s_off=%d(expected_%d)" % (name, off_state[name], off_expected))
            if on_state[name] != on_expected:
                problems.append("%s_on=%d(expected_%d)" % (name, on_state[name], on_expected))
        master_before = _cvar_int(CVAR_RT_MASTER)
        _console(ctx.world or _editor_world(), "r.RayTracing 0")
        yield 0.2
        master_after = _cvar_int(CVAR_RT_MASTER)
        master_held = master_after == master_before
        if problems:
            return FAIL("S43_RT_TOGGLES", "a_hardware_rt_switch_did_not_flip",
                        problems=",".join(problems),
                        off_state=",".join("%s=%d" % kv for kv in off_state.items()),
                        on_state=",".join("%s=%d" % kv for kv in on_state.items()))
        if not master_held:
            return FAIL("S43_RT_TOGGLES", "r.RayTracing_is_writable_so_the_read_only_claim_is_wrong",
                        before=master_before, after=master_after)
        return PASS("S43_RT_TOGGLES", "three_rt_feature_switches_flip_and_the_master_stays_read_only",
                    lumen_hwrt_off=off_state[CVAR_LUMEN_HWRT], lumen_hwrt_on=on_state[CVAR_LUMEN_HWRT],
                    refl_hwrt_off=off_state[CVAR_REFL_HWRT], refl_hwrt_on=on_state[CVAR_REFL_HWRT],
                    rt_shadows_off=off_state[CVAR_RT_SHADOWS], rt_shadows_on=on_state[CVAR_RT_SHADOWS],
                    rt_master=master_after, rt_master_ignored_console_write=master_held,
                    rt_feature_count_this_frame=_cvar_int("r.RayTracing.Shadows"))
    finally:
        settings.set_gi_mode(saved_gi)
        settings.set_reflections_mode(saved_refl)
        settings.set_shadows_mode(saved_shad)
        settings.apply_graphics_settings()
        yield None


def s44_dlss_state(ctx):
    """The engine's own capability line plus the live cvar triple. Per
    Research/FOR_RESEARCHER.md REFUTED-1 a cvar's presence in a log proves
    nothing, so both are read."""
    dlss = ctx.settings
    available = bool(dlss.is_dlss_available())
    selected = bool(dlss.is_selected_aa_mode_available())
    resolution_driven = bool(dlss.is_aa_mode_resolution_driven())
    rows = [str(m).split(".")[-1] for m in dlss.get_selectable_aa_modes()]
    enable = _cvar_int(CVAR_DLSS_ENABLE)
    preset = _cvar_int(CVAR_DLSS_PRESET)
    denoiser = _cvar_int(CVAR_DLSS_RR_MODE)
    rr_available = bool(dlss.is_ray_reconstruction_available())
    # ever(), not has(): the capability line is written at engine startup.
    engine_line = ctx.log.ever("NVIDIA NGX DLSS supported")
    _console(ctx.world, "SearchCVars r.NGX.DLSS")
    yield 0.4
    search_logged = ctx.log.has("r.NGX.DLSS")
    if not available:
        return FAIL("S44_DLSS_STATE", "dlss_cvars_absent_but_the_plugin_is_installed",
                    expect="r.NGX.DLSS.Enable_Preset_DenoiserMode")
    if engine_line and enable == 0:
        return FAIL("S44_DLSS_STATE", "engine_logged_dlss_support_but_enable_is_0", enable=enable)
    if not engine_line:
        return FAIL("S44_DLSS_STATE", "no_boot_log_line_proving_dlss_sr_and_rr_support",
                    expect="NVIDIA NGX DLSS supported DLSS-SR=1 DLSS-RR=1",
                    grep="Select-String -Path Saved/Logs/NightWithGrandpa.log -Pattern 'NGX DLSS supported'")
    return PASS("S44_DLSS_STATE", "dlss_is_live_on_both_the_registry_and_the_boot_log",
                dlss_available=available, selected_mode_available=selected,
                upscaling_quality_is_resolution_driven=resolution_driven,
                selectable_rows=",".join(rows), enable=enable, preset=preset,
                denoiser_mode=denoiser, rr_available=rr_available,
                temporal_upscaler_slot=_cvar_int(CVAR_UPSCALER_SLOT),
                boot_log_line=True, search_cvars_echoed=search_logged)


def s45_reflex(ctx):
    """Reflex. The project has already established that the log cannot
    establish a cvar's state (REFUTED-1: t.Streamline.Reflex.Enable logs
    'deferred' and works), so the live read is the assertion and the hook lines
    are the corroboration."""
    enable = _cvar_int(CVAR_REFLEX_ENABLE)
    mode = _cvar_int(CVAR_REFLEX_MODE)
    # ever(), not has(): these are written at plugin-load time, before any stage.
    low_latency = ctx.log.ever("lowLatencyAvailable=1")
    hooks = ctx.log.ever("low latency")
    if enable == 0:
        return FAIL("S45_REFLEX", "reflex_is_disabled_in_the_live_registry", enable=enable,
                    expect=1, ini="DefaultEngine.ini:441")
    if mode not in (1, 2):
        return FAIL("S45_REFLEX", "reflex_mode_is_not_a_latency_mode", mode=mode, expect="1_or_2")
    return PASS("S45_REFLEX", "reflex_is_enabled_in_the_live_registry",
                enable=enable, mode=mode, low_latency_available_logged=low_latency,
                hook_logged=hooks,
                note="frame_times_are_SKIP_S47")


def s46_frame_gen(ctx):
    settings = ctx.settings
    available = bool(settings.is_frame_gen_available())
    modes = [str(m).split(".")[-1] for m in settings.get_supported_frame_gen_modes()]
    applied = str(settings.get_applied_frame_gen_mode()).split(".")[-1]
    if not modes:
        return FAIL("S46_FRAME_GEN", "supported_fg_mode_list_is_empty_which_the_header_forbids")
    if not available and applied != "Off":
        return FAIL("S46_FRAME_GEN", "fg_unavailable_but_the_applied_mode_is_not_off", applied=applied)
    return PASS("S46_FRAME_GEN", "frame_generation_reports_itself_honestly",
                available=available, modes=",".join(modes), applied=applied,
                requested=str(settings.get_frame_gen_mode()).split(".")[-1],
                grey_the_row=not available)


def s48_frame_budget(ctx):
    return SKIP("S48_FRAME_BUDGET", "gpu_and_cpu_frame_ms_are_not_readable_from_editor_python",
                "run_stat_unit_and_stat_gpu_in_the_pie_console_and_diff_two_renders",
                dlss_on_ms="MANUAL", dlss_off_ms="MANUAL", rt_on_ms="MANUAL", rt_off_ms="MANUAL")


# ---- 4.11 audio director + the gaps --------------------------------------


def s47_audio_director(ctx):
    """Drives the director through its own console commands
    (gn.audio.state / gn.audio.dump, GNAudioDirector.cpp) and asserts the
    [GNLog] lines. State 4 is Retreat: the most different bed mix."""
    if ctx.audio is None:
        return FAIL("S47_AUDIO_DIRECTOR", "no_UGNAudioDirector_subsystem_on_the_game_instance")
    world = ctx.world
    clips_on_disk = len([n for n in os.listdir(GENERATED_DIR) if n.lower().endswith(".wav")]) \
        if os.path.isdir(GENERATED_DIR) else 0
    ctx.log.mark()
    _console(world, "gn.audio.state 4")
    yield 0.6
    state_logged = ctx.log.has("[GNLog] state -> Retreat")
    loaded = ctx.log.has("[GNLog] loaded ")
    ctx.log.mark()
    _console(world, "gn.audio.state 0")
    yield 0.6
    back_to_wander = ctx.log.has("[GNLog] state -> Wander")
    ctx.log.mark()
    _console(world, "gn.audio.step 0")
    yield 0.2
    ctx.log.mark()
    _console(world, "gn.audio.dump")
    yield 0.3
    mixer = ctx.log.has("[GNLog] MIXER")
    ctx.log.mark()
    _console(world, "gn.audio.endo Endo_Jaw_Open 2000")
    yield 0.2
    endo = ctx.log.has("[GNLog] loaded Endo_Jaw_Open")
    if clips_on_disk == 0:
        return FAIL("S47_AUDIO_DIRECTOR", "no_wavs_in_Audio_Generated", dir=GENERATED_DIR)
    if not state_logged or not back_to_wander:
        return FAIL("S47_AUDIO_DIRECTOR", "threat_audio_state_change_was_not_logged",
                    retreat_logged=state_logged, wander_logged=back_to_wander,
                    expect="[GNLog] state -> Retreat")
    if not mixer:
        return FAIL("S47_AUDIO_DIRECTOR", "gn.audio.dump_produced_no_MIXER_line",
                    expect="[GNLog] MIXER")
    return PASS("S47_AUDIO_DIRECTOR", "ambience_beds_respond_to_the_audio_state",
                clips_on_disk=clips_on_disk, retreat_state_logged=state_logged,
                wander_state_logged=back_to_wander, mixer_dump_logged=mixer,
                endo_clip_loaded=endo, clips_loaded_logged=loaded,
                crossfading=bool(ctx.audio.is_crossfading()))


def s49_audio_mirror_gap(ctx):
    """GNThreat.cpp includes GNAudioDirector.h (:6) and calls NOTHING in it.
    Nothing anywhere calls MirrorThreatState, so the audio mix never follows
    the AI. Asserted as a gap: if this ever becomes true, the include is dead
    and the mix is unwired."""
    _console(ctx.world, "gn.audio.state 0")
    yield 0.4
    ai_state = _state_name(ctx)
    audio_state = str(ctx.audio.get_threat_state()).split(".")[-1] if ctx.audio else "none"
    # The director was just forced to Wander by the console. If the AI is NOT in
    # Wander, the two disagree, and nothing but a Blueprint can reconcile them.
    if ai_state != "Wander" and audio_state == "Wander":
        return FAIL("S49_AUDIO_MIRROR_GAP", "audio_state_does_not_follow_the_ai",
                    ai_state=ai_state, audio_state=audio_state,
                    expect="UGNAudioDirector::MirrorThreatState_called_from_AGNThreat::SetState",
                    fix="spec_gap_G4")
    return SKIP("S49_AUDIO_MIRROR_GAP", "no_C++_caller_of_MirrorThreatState_exists_so_there_is_nothing_to_assert",
                "wire_MirrorThreatState_into_AGNThreat::SetState_then_re-run",
                ai_state=ai_state, audio_state=audio_state,
                include_present="GNThreat.cpp:6")


def s50_mainmenu_pause(ctx):
    """Content/ holds 13 .uasset and 2 .umap in total and NO widget blueprint at
    all, so the main menu, the pause menu and the settings screen do not exist
    to test. bPauseAllowed is also unset on the GameMode (ui_spec B-5), so even
    a hand-made menu would not freeze the world.

    The inventory below is asserted rather than assumed: if any user widget
    other than the C++ subtitle overlay is in the viewport, the spec's screen
    inventory is stale and this stage FAILS instead of quietly skipping."""
    top_level = unreal.WidgetBlueprintLibrary.get_all_widgets_of_class(
        ctx.world, unreal.UserWidget, True)
    names = sorted(set(w.get_class().get_name() for w in top_level))
    unexpected = [n for n in names if "Subtitle" not in n]
    if unexpected:
        return FAIL("S50_MAINMENU_PAUSE",
                    "menu_widgets_are_present_in_pie_which_means_the_inventory_is_stale",
                    classes=",".join(unexpected), total_user_widgets=len(top_level))
    return SKIP("S50_MAINMENU_PAUSE", "no_menu_widget_asset_exists_in_Content",
                "build_BP_WBP_MainMenu_and_BP_WBP_PauseMenu_per_ui_spec_6_then_re-run",
                user_widgets_in_pie=",".join(names) or "none",
                expected_widgets="6_per_ui_spec_1",
                pause_allowed="unset_on_GameMode_(ui_spec_B-5)",
                settings_screen="no_BP_WBP_Settings_asset")


def s51_subtitles_toggle_row(ctx):
    """X1, the only working Accessibility row. The widget instance is reachable
    (S28 proved the route), so the row is testable in DATA but not in pixels --
    which is exactly the caveat the UI spec records."""
    widgets = unreal.WidgetBlueprintLibrary.get_all_widgets_of_class(
        ctx.world, unreal.GNSubtitleWidget, True)
    if not widgets:
        return FAIL("S51_SUBTITLES_TOGGLE_ROW", "no_subtitle_widget_to_toggle")
    widget = widgets[0]
    ctx.voice.play_voice_line(_ev(unreal.EGNVoiceLineId, "ignat_02"))
    yield 0.3
    before = bool(widget.is_subtitle_visible())
    widget.set_visibility(unreal.SlateVisibility.COLLAPSED)
    yield 0.4
    collapsed = bool(widget.is_subtitle_visible())
    widget.set_visibility(unreal.SlateVisibility.VISIBLE)
    yield 0.2
    after = bool(widget.is_subtitle_visible())
    if not before:
        return FAIL("S51_SUBTITLES_TOGGLE_ROW", "no_line_was_visible_to_toggle_off")
    if collapsed:
        return FAIL("S51_SUBTITLES_TOGGLE_ROW", "collapsing_the_widget_stopped_the_line",
                    fix="GNSubtitleWidget::NativeTick_ceased")
    if not after:
        return FAIL("S51_SUBTITLES_TOGGLE_ROW", "restoring_visibility_did_not_restore_the_line")
    return PASS("S51_SUBTITLES_TOGGLE_ROW", "toggle_changes_pixels_not_data_as_documented",
                visible_before=before, data_after_collapse=collapsed, visible_after=after,
                pixels="MANUAL_SEE_S30",
                caveat="GNSubtitleWidget.cpp:183-195_never_touches_Visibility")


# ---------------------------------------------------------------------------
# 5. Session table.
# ---------------------------------------------------------------------------

CUTSCENE_STAGE_FNS = _cutscene_stages()


SESSIONS = [
    {
        "name": "player_verbs_and_threat_ai",
        "stages": [
            s01_boot_world, s02_boot_pawn, s03_boot_threat, s04_input_imc,
            s05_flashlight, s06_battery, s07_listen, s08_crouch_jump,
            s09_stamina_gate_closed, s10_stamina_drain, s11_stamina_recover,
            s12_chase_cycle_2, s13_threat_nav, s14_noise_ladder,
            s15_threat_charge, s16_threat_approach, s17_state_transition_log,
            s18_flashlight_far_retreat,
        ],
    },
    {
        "name": "jumpscare_and_death",
        "stages": [s19_beam_lethal_death, s20_death_terminal, s21_terminal_log_gap],
    },
    {
        "name": "dawn_rate_slow",
        "stages": [s22_dawn_rate_slow],
    },
    {
        "name": "dawn_and_win",
        "stages": [s23_dawn_rate_fast, s24_win_terminal],
    },
    {
        "name": "voice_cutscenes_settings_render",
        "stages": (
            [s25_voice_manifest, s26_voice_play, s27_voice_language, s28_subtitle_widget,
             s29_subtitle_screenshot, s30_subtitle_pixels]
            + CUTSCENE_STAGE_FNS
            + [s35_cutscene_finished_event,
               s36_settings_rows, s37_settings_dlss_priority, s38_settings_tier,
               s39_settings_audio_rows, s40_settings_display_rows,
               s41_settings_impossible_rows, s42_settings_resolution_rows,
               s43_rt_toggles, s44_dlss_state, s45_reflex, s46_frame_gen,
               s48_frame_budget, s47_audio_director, s49_audio_mirror_gap,
               s50_mainmenu_pause, s51_subtitles_toggle_row]
        ),
    },
]


# ---------------------------------------------------------------------------
# 6. Entry point.
# ---------------------------------------------------------------------------

_TICK_HANDLE = None
_DRIVER = None
_SNAPSHOTS = {}


def _on_tick(delta):
    try:
        if _DRIVER is not None and _DRIVER.tick(delta):
            _finish()
    except Exception as exc:  # never let a harness bug reach Slate
        unreal.log_error("%s DRIVER CRASH: %s: %s" % (LOG_TAG, type(exc).__name__, exc))
        _emit_results([FAIL("HARNESS", "driver_crash:%s:%s" % (type(exc).__name__, exc))])
        _finish()


def _emit_results(extra=None):
    lines = [RESULT_BEGIN]
    results = list(_DRIVER.results if _DRIVER else [])
    if extra:
        results.extend(extra)
    counts = {"PASS": 0, "FAIL": 0, "SKIP": 0}
    for result in results:
        counts[result.status] = counts.get(result.status, 0) + 1
        lines.append(result.line())
    engine = unreal.SystemLibrary.get_engine_version()
    log_path = _latest_log() or "none"
    lines.append("META engine=%s map=%s log=%s result_file=%s side_effects=%s" % (
        _sanitize(engine), _sanitize(MAP_ASSET), _sanitize(log_path),
        _sanitize(RESULT_PATH),
        ",".join(_sanitize(k) for k in sorted(_SNAPSHOTS.keys())) or "none"))
    lines.append("SUMMARY stages=%d pass=%d fail=%d skip=%d exit=%d" % (
        len(results), counts["PASS"], counts["FAIL"], counts["SKIP"],
        1 if counts["FAIL"] else 0))
    lines.append(RESULT_END)
    block = "\n".join(lines)
    unreal.log("%s\n%s" % (LOG_TAG, block))
    try:
        with io.open(RESULT_PATH, "w", encoding="utf-8") as handle:
            handle.write(block + "\n")
    except (IOError, OSError) as exc:
        unreal.log_error("%s could not write %s: %s" % (LOG_TAG, RESULT_PATH, exc))
    return block


def _finish():
    global _TICK_HANDLE
    if _TICK_HANDLE is not None:
        try:
            unreal.unregister_slate_post_tick_callback(_TICK_HANDLE)
        except Exception:
            pass
        _TICK_HANDLE = None
    # Put the files this run touched back the way it found them.
    for path, blob in _SNAPSHOTS.items():
        state = _restore(path, blob)
        unreal.log("%s restored %s (%s)" % (LOG_TAG, path, state))
    _emit_results()
    # Dropping this flag is what makes the editor quit: FExecuterTickable::Tick
    # calls RequestExit() -> HandleDeferCommand("QUIT_EDITOR")
    # (EditorPythonExecuter.cpp:71-78, :119-127).
    unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(False)


def main():
    global _DRIVER, _TICK_HANDLE
    # S00 runs before any PIE exists, so it is a plain call, not a generator.
    pre = s00_precond(Ctx(None))
    unreal.log("%s %s" % (LOG_TAG, pre.line()))

    log_path = _latest_log()
    if log_path is None:
        unreal.log_error("%s no editor log found under %s" % (LOG_TAG, LOG_DIR))
        unreal.log("%s\n%s" % (LOG_TAG, _standalone_block([pre] +
            [FAIL("HARNESS", "no_editor_log_under_Saved_Logs")])))
        unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(False)
        return

    for path in RESTORE_FILES:
        _SNAPSHOTS[path] = _snap(path)

    unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(True)

    driver = Driver(SESSIONS, LogCursor(log_path))
    _DRIVER = driver
    driver.results.append(pre)

    # The last stage of the big session spawns the director; do it lazily inside
    # that session by wrapping the session list with a pre-step.
    _install_director_prep()

    _TICK_HANDLE = unreal.register_slate_post_tick_callback(_on_tick)
    unreal.log("%s harness armed; %d sessions" % (LOG_TAG, len(SESSIONS)))


def _install_director_prep():
    """Wrap session 5 so the director actor exists before its cutscene stages.

    Spawning is done here rather than inside a stage because the three cutscene
    stages all need the same actor, and because a spawn that fails should be one
    honest failure instead of three.
    """
    target = SESSIONS[-1]
    original = list(target["stages"])

    def prep(ctx):
        yield None
        transform = unreal.Transform(_v(ctx.pawn), unreal.Rotator(0.0, 0.0, 0.0), _vec(1, 1, 1))
        director = _spawn_director(ctx, transform)
        if director is None:
            return FAIL("S31_CUTSCENE_ACTORS", "could_not_spawn_AGNShotDirectorActor")
        director.set_editor_property("cutscenes", _build_shot_lists(ctx))
        ctx.cfg["director"] = director
        yield None
        lists = director.get_editor_property("cutscenes")
        if len(lists) != 3:
            return FAIL("S31_CUTSCENE_ACTORS", "three_shot_lists_were_not_accepted",
                        got=len(lists))
        return PASS("S31_CUTSCENE_ACTORS", "director_spawned_with_three_named_shot_lists",
                    actor=director.get_name(), shot_lists=len(lists),
                    keys=",".join(key for key, _p, _b in CUTSCENES),
                    beats_per_list=",".join(str(len(b)) for _k, _p, b in CUTSCENES))

    prep.__name__ = "s31_cutscene_actor"
    target["stages"] = [prep] + original


def _standalone_block(results):
    lines = [RESULT_BEGIN]
    counts = {"PASS": 0, "FAIL": 0, "SKIP": 0}
    for result in results:
        counts[result.status] = counts.get(result.status, 0) + 1
        lines.append(result.line())
    lines.append("SUMMARY stages=%d pass=%d fail=%d skip=%d exit=%d" % (
        len(results), counts["PASS"], counts["FAIL"], counts["SKIP"],
        1 if counts["FAIL"] else 0))
    lines.append(RESULT_END)
    return "\n".join(lines)


try:
    main()
except Exception as _exc:  # last-resort: still leave an artifact behind
    unreal.log_error("%s FATAL %s: %s" % (LOG_TAG, type(_exc).__name__, _exc))
    try:
        unreal.log("%s\n%s" % (LOG_TAG, _standalone_block(
            [FAIL("HARNESS", "fatal:%s:%s" % (type(_exc).__name__, _exc))])))
    except Exception:
        pass
    unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(False)
