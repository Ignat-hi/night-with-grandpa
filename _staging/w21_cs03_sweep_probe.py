"""
w7_camcut_pie.py -- a FORK of _staging/build/w5_camcut_pie.py, and the fork is three paths.

WHY A FORK AND NOT THE ORIGINAL
==============================
This lane owns Content/GrandpaNight/Sequences/* and its own receipts under _staging/. The original
writes its PNGs and its result JSON into
Research/evidence/cutscene_camcut_pie/after_w5/, which is the evidence the audit of commit 5bfb381
cites by filename -- including the specific frames it opened to reach its verdict
(after_w5/L_HomeDawn_CS_03_Dawn_cut_025.png is the "four flat bands, no subject" frame). Running
the original would have OVERWRITTEN the receipts that a committed audit depends on, and a receipt
that changes under the reader who cites it is not a receipt.

So: same instrument, three redirected paths, and the log tag changed W5CAM -> W7CAM so the two
lanes can never be confused in the engine log either.

  CFG_PATH   _staging/w5_camcut_pie_config.json -> _staging/w16_cs03_sweep_config.json
  OUT_DIR    Research/evidence/cutscene_camcut_pie/after_w5/ -> _staging/w7_pie/
  log tag    [GNCAM] -> [W7CAM]

WHY _staging AND NOT Research/evidence
======================================
AGENTS.md 4.1 says a render nobody committed is a render that did not happen. These images are the
JOB 1 receipt, so at the end of this wave the ones that carry the claim get committed -- but that is
a deliberate act, made after the frames have been judged, not a side effect of a capture run
pointed at the evidence directory by default.

NOTHING ELSE IS CHANGED. The instrument's own reasoning -- why captureTransform cannot photograph a
Sequencer cut, why TakeHighResScreenShot is the receipt, why the window is sized from the measured
cue latency -- is left exactly as written, because that reasoning is correct and is not mine to
improve in a lane whose job is to reuse it.
"""
"""
cutscene_camcut_pie.py -- PROVE the Sequencer camera cut takes the view target in PIE, and
photograph what it frames.

STATUS: supersedes the version of this file written 2026-10-04, which had THREE faults and
was never run. All three are recorded because each one is a way a receipt can look like it
happened when it did not.

  FAULT 1 -- THE REPORTED ONE: no captureTransform, so 3/3 MCP CaptureViewport calls
             returned `input param "captureTransform" needs a default value` and produced
             0 images. That is an MCP-BRIDGE schema refusal, and it is irrelevant here:
             this script does not use the bridge at all. See `Why not CaptureViewport`.

  FAULT 2 -- THE SILENT ONE, and the reason 0 images would have happened even with a
             transform. The old `game_world()` used
                 unreal.EditorLevelLibrary.get_game_world()          # does not exist in 5.8
                 unreal.UnrealEditorSubsystem.get_game_worlds()     # does not exist in 5.8
             BOTH were probed and both are absent from 5.8 Python (probe1). The fallback
             was inside a bare `except: pass`, so `game_world()` returned None on every
             call, `sample()` returned None on every call, and `samples` stayed empty --
             a clean run and a totally broken instrument printing the same thing.
             The real accessors are `EditorLevelLibrary.get_pie_worlds()` and
             `UnrealEditorSubsystem.get_game_world()` (probe2, MEASURED member lists).

  FAULT 3 -- THE CALL-SHAPE ONE. The old sampler called
                 fn(0.0, 0, 0, path)
             on AutomationLibrary. Measured (probe1): that raises
                 TypeError: AutomationLibrary: Failed to convert parameter 'filename'
             The real signature (AutomationBlueprintFunctionLibrary.h:143, and the live
             docstring) is (res_x:int32, res_y:int32, filename:str, ...). The old shape is
             `take_automation_screenshot`'s.

WHY NOT CaptureViewport (measured on this engine, 2026-10-05)
============================================================
  EditorAppToolset.cpp:1076-1079  TOptional<FTransform> CaptureTransform, ...
  EditorAppToolset.cpp:1089       FEditorViewportClient* ViewportClient =
                                     GCurrentLevelEditingViewportClient;
Two independent reasons it cannot photograph the cut:
  1. It reads the LEVEL EDITING viewport. SLevelViewport.cpp:4991 swaps that for the PIE
     viewport on play and restores it at :5192, so `GCurrentLevelEditingViewportClient` is
     the editor's own client, not the one the Sequencer drives.
  2. Even if it were the right viewport, passing a captureTransform REPLACES the camera
     pose (:1117-1121 sets view location + rotation, :1129-1135 restores them after). The
     thing under test is the view target the engine chose. Pinning a camera of my own
     overwrites the evidence with my own framing -- which is exactly the failure mode the
     brief warns about, wearing the costume of a fix.
The instrument used instead is AutomationLibrary.take_high_res_screenshot, which routes
through AutomationBlueprintFunctionLibrary.cpp:1266
`LevelViewport->GetActiveViewport()->TakeHighResScreenShot()`. Under PIE that
`GetActiveViewport()` IS the swapped-in PIE viewport (SLevelViewport.cpp:4991), so the
frame is the game frame. And it is PROVEN on this machine:
Saved\\Screenshots\\WindowsEditor\\subtitles_while_voice_b1.png, 1 406 629 B, 03.10.2026.
Note :1235 `bNeedGameViewToggle = bForceGameView && !LevelViewport->IsInGameView()` --
with the default force_game_view=True the engine puts the level viewport into game view
itself, so no camera is imposed.

FIELDS vs SCREEN
================
This script records BOTH for every sample, and never treats one as the other:
  FIELD  -- PlayerController.get_view_target() -> is it a CineCameraActor?
  SCREEN -- a PNG named for the same sample index.
AGENTS.md 4.1: a passing assertion is a claim about a FIELD; a render is the only claim
about the SCREEN. The settings page shipped as one row with no Back button while the whole
suite was green.

THE THREE CUTSCENES ARE ON THREE DIFFERENT LEVELS
==================================================
`AGNCutsceneEndpoint::CutsceneForLevel` (GNCutsceneEndpoint.cpp:148-169) maps
L_ParkNight -> CS_01_Gate, L_FactoryNight -> CS_02_Factory, L_HomeDawn -> CS_03_Dawn, and
L_TowerNight -> NAME_None by design. So "capture all three on the park" is not possible:
one level resolves to exactly one cutscene. This script therefore takes the map from its
own config and runs once per level; the three receipts are three runs.

MEASURED PLAYBACK LENGTHS (probe2, so the window is sized from data not a guess)
  CS_01_Gate    exclusive_end=270 @ 30fps =  9.0 s
  CS_02_Factory exclusive_end=300 @ 30fps = 10.0 s
  CS_03_Dawn    exclusive_end=330 @ 30fps = 11.0 s

USAGE
  pwsh -File E:\\GNight\\_staging\\run_camcut_pie.ps1 -MapName L_ParkNight
"""

import json
import os
import time
import traceback

import unreal

# ---- config, written by run_camcut_pie.ps1 before the editor is launched -------
# ⛔ W20: the config path is a w20_* file, NOT w16_cs03_sweep_config.json. The w16
# harness rewrites its own config at :144 on every run, and this lane does not own
# that path; the probe and the harness were moved together so nothing outside
# _staging/w20_* is written.
# W21: the config is a w21_* file so nothing outside this lane's ownership is written.
CFG_PATH = r"E:\GNight\_staging\w21_cs03_sweep_config.json"
# w16_pie is APPEND-ONLY and owned by this lane, so the frames land where the brief
# says they may and the W16 sheets beside them stay untouched.
OUT_DIR = r"E:\GNight\_staging\w16_pie"

CFG = {}
try:
    with open(CFG_PATH) as fh:
        CFG = json.load(fh)
except Exception as exc:
    CFG = {}
    unreal.log("[W7CAM] CONFIG READ FAILED %s: %s" % (type(exc).__name__, exc))

MAP_WANTED = CFG.get("map", "L_ParkNight")
EXPECT_CS = CFG.get("cutscene", "")
SHOT_W = int(CFG.get("shot_w", 1280))
SHOT_H = int(CFG.get("shot_h", 720))
# Measured duration of this level's cutscene + slack, so the burst outlives the cut
# instead of being a guess. probe2 gave 270/300/330 frames at 30 fps.
CS_SECONDS = float(CFG.get("cs_seconds", 9.0))
# Long enough to catch the front end coming down and the cut firing, short enough that a
# failed night does not spin for the whole 360 s.
WINDOW_S = float(CFG.get("window_s", CS_SECONDS + 14.0))
NIGHT_S = float(CFG.get("night_s", 420.0))
SAMPLE_GAP_S = float(CFG.get("sample_gap_s", 0.30))
RUN_FULL_NIGHT = bool(CFG.get("full_night", True))
# Hold the editor open after finish() so the PowerShell harness can still reach :8000 and
# run the captureTransform CONTROL. MEASURED: without this the control always reported
# "connection refused (127.0.0.1:8000)", because finish() calls quit_editor() and the
# engine is gone before the harness's next statement. The harness kills it instead.
HOLD_EDITOR = bool(CFG.get("hold_editor", False))
# The harness boots the editor, connects MCP, loads the level and only then starts PIE, so
# this has to outlast all of that. It is a ceiling, not a wait: the tick proceeds the
# instant a PIE world appears.
WAIT_PIE_S = float(CFG.get("wait_pie_s", 300.0))

# W21: RESULT_PATH is NOT result_L_HomeDawn.json. That file is the receipt
# _staging/w16_RECEIPT.md cites by name (30 samples, 30 cine_frames); overwriting it
# would change a committed audit's evidence under its reader. This lane's result goes
# to its own file instead.
RESULT_PATH = r"E:\GNight\_staging\w21_result_%s.json" % MAP_WANTED

_r = {
    "map_wanted": MAP_WANTED,
    "cutscene_expected": EXPECT_CS,
    "config": CFG,
    "shot_w": SHOT_W,
    "shot_h": SHOT_H,
    "cs_seconds_measured_for_window": CS_SECONDS,
    "hold_editor": HOLD_EDITOR,
    "map_assert": {},
    "api": {},
    "pie_started": False,
    "autoplay_issued": False,
    "pawn": {},
    "samples": [],
    "cut": {},
    "screenshot": {"method": None, "fires": 0, "files": [], "bytes": []},
    "errors": [],
    "night": {},
    "verdict": None,
}


_tick_handle = [None]


def say(m):
    unreal.log("[W7CAM] %s" % m)


def dump():
    try:
        if not os.path.isdir(OUT_DIR):
            os.makedirs(OUT_DIR)
        with open(RESULT_PATH, "w") as fh:
            json.dump(_r, fh, indent=2, default=str)
        say("wrote %s" % RESULT_PATH)
    except Exception as exc:
        # Never swallow this. A receipt that cannot be written is the difference between a
        # measured run and a run that appears to have happened.
        say("COULD NOT WRITE RECEIPT: %s: %s" % (type(exc).__name__, exc))
        say(traceback.format_exc())


def _do_quit_editor():
    # Release the keep-alive FIRST, so the engine's own deferred QUIT_EDITOR runs even if
    # quit_editor() itself fails (EditorPythonExecuter.cpp:71).
    try:
        unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(False)
    except Exception:
        pass
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception as exc:
        say("quit_editor failed: %s: %s" % (type(exc).__name__, exc))


def quit_editor():
    """The guard every call site goes through.

    `HOLD_EDITOR` exists for one measured reason: the PowerShell harness runs the
    captureTransform CONTROL over MCP AFTER the night, and a control that always reports
    "connection refused (127.0.0.1:8000)" proves nothing. With the hold set, the editor
    stays up and the harness kills it once the control is done.
    """
    if HOLD_EDITOR:
        say("HOLD_EDITOR set -- NOT quitting; the harness will run the control and kill me")
        return
    _do_quit_editor()


# ==================================================================================
# THE WORLD. Three independent accessors, tried in order, EVERY one recorded.
# `EditorLevelLibrary.get_pie_worlds()` is the one probe2 measured as present.
# ==================================================================================
def game_world():
    # MEASURED: `get_pie_worlds()` requires `include_dedicated_server` positionally in 5.8
    # -- calling it bare raised TypeError 113 times in one run and filled the receipt's
    # error list with noise that hid everything else.
    try:
        ws = unreal.EditorLevelLibrary.get_pie_worlds(False)
        if ws:
            for w in ws:
                if "UEDPIE_0_" in w.get_name():
                    return w
            return ws[0]
    except Exception as exc:
        _r["errors"].append("get_pie_worlds: %s: %s" % (type(exc).__name__, exc))
    try:
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is not None:
            return w
    except Exception as exc:
        _r["errors"].append("UnrealEditorSubsystem.get_game_world: %s: %s"
                            % (type(exc).__name__, exc))
    return None


# ==================================================================================
# THE MAP, ASSERTED THREE INDEPENDENT WAYS (AGENTS.md 3 trap 7).
#   1. the EDITOR world name      -- sampled BEFORE PIE starts, because
#      `EditorLevelLibrary.get_editor_world()` returns None once PIE owns the tick
#      (MEASURED: it read 'L_ParkNight' pre-PIE and None post-PIE in the same run). An
#      assertion that can only be evaluated in a phase where it reads null is a gate that
#      does not work, so each of the three is captured in the phase where it is valid and
#      the verdict ANDs them, rather than all three being demanded simultaneously.
#   2. the PIE world name
#   3. the PIE world path name -- `World.get_map_name` DOES NOT EXIST in 5.8 Python
#      (probe3: hasattr False); get_path_name() returns
#      '/Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight.L_ParkNight'.
# A fourth, independent confirmation arrives from the engine itself and is asserted by the
# PowerShell harness, not here: LogPlayLevel's UEDPIE_0_<Map> copy line.
# EditorStartupMap is the park (Config/DefaultEngine.ini:3) whatever this believes.
# ==================================================================================
def assert_map(world, phase):
    got = _r["map_assert"]
    if phase == "pre-pie":
        try:
            ed = unreal.EditorLevelLibrary.get_editor_world()
            got["editor_world_at_script_start"] = ed.get_name() if ed else None
        except Exception as exc:
            got["editor_world_at_script_start"] = "EXC %s" % exc
    else:
        try:
            got["pie_world"] = world.get_name() if world else None
        except Exception as exc:
            got["pie_world"] = "EXC %s" % exc
        try:
            got["world_path_name"] = str(world.get_path_name()) if world else None
        except Exception as exc:
            got["world_path_name"] = "EXC %s" % exc

    for k in sorted(got):
        say("map_assert.%-28s = %r" % (k, got[k]))

    # The three independent ways, each captured where it can be true:
    #   editor_world_at_script_start  -- what the editor booted (EditorStartupMap is the
    #     park, Config/DefaultEngine.ini:3, so this is NOT the requested level for
    #     L_FactoryNight / L_HomeDawn and must not be asserted as such)
    #   editor_world_confirmed        -- the level the harness actually LOADED, handed in
    #     the config from the MCP bridge's own get_current_level, i.e. an independent
    #     channel from this script's Python
    #   pie_world + world_path_name   -- the world the cut actually played in
    #   plus, outside Python, the engine's own LogPlayLevel UEDPIE_0_<Map> copy line.
    need = ("editor_world_confirmed", "pie_world", "world_path_name")
    if all(k in got for k in need):
        got["all_three_agree"] = all(
            MAP_WANTED in str(got.get(k) or "") for k in need)
        say("map_assert ALL THREE AGREE = %s" % got["all_three_agree"])
        return got["all_three_agree"]
    # No level was loaded (the harness starts PIE itself), so fall back to the pair that
    # this script CAN see, and say which pair it used rather than pretending.
    pair = ("pie_world", "world_path_name")
    if all(k in got for k in pair):
        got["asserted_on"] = "pie_world + world_path_name (no editor_world_confirmed in config)"
        got["all_three_agree"] = all(MAP_WANTED in str(got.get(k) or "") for k in pair)
        say("map_assert (two-way fallback) AGREE = %s" % got["all_three_agree"])
        return got["all_three_agree"]
    return None


def probe_api():
    al = getattr(unreal, "AutomationLibrary", None)
    _r["api"]["AutomationLibrary"] = al is not None
    if al is not None:
        _r["api"]["take_high_res_screenshot"] = hasattr(al, "take_high_res_screenshot")
        try:
            _r["api"]["take_high_res_screenshot_doc"] = (al.take_high_res_screenshot.__doc__ or "")[:200]
        except Exception as exc:
            _r["api"]["take_high_res_screenshot_doc"] = "EXC %s" % exc
    _r["api"]["EditorLevelLibrary.get_pie_worlds"] = hasattr(
        unreal.EditorLevelLibrary, "get_pie_worlds")
    _r["api"]["UnrealEditorSubsystem.get_game_world"] = hasattr(
        unreal.UnrealEditorSubsystem, "get_game_world")
    _r["api"]["PlayerController.get_view_target"] = hasattr(
        unreal.PlayerController, "get_view_target")
    _r["api"]["CineCameraActor"] = hasattr(unreal, "CineCameraActor")
    for k in sorted(_r["api"]):
        say("api.%-44s = %s" % (k, _r["api"][k]))


# ==================================================================================
# THE PAWN GATE. AGENTS.md: a night no longer survives on the clock alone; the pawn must
# be alive and above the kill plane. A fallback spawn logs (0,0,0).
# ==================================================================================
def sample_pawn(world):
    # `PlayerController.get_pawn` DOES NOT EXIST in 5.8 Python -- measured on the first
    # real run: "AttributeError: 'PlayerController' object has no attribute 'get_pawn'",
    # and it killed the tick on its first sample. The member list (probe3) has
    # `get_controlled_pawn`. `GameplayStatics.get_player_character(world, 0)` is tried
    # too because it is the same call the product itself makes
    # (GrandpaNightGameMode.cpp:235) -- if the two disagree, that disagreement is the
    # finding, so both are recorded rather than one being preferred silently.
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    pawn = None
    how = None
    if pc is not None:
        try:
            pawn = pc.get_controlled_pawn()
            how = "PlayerController.get_controlled_pawn"
        except Exception as exc:
            _r["errors"].append("get_controlled_pawn: %s: %s" % (type(exc).__name__, exc))
    if pawn is None:
        try:
            pawn = unreal.GameplayStatics.get_player_character(world, 0)
            how = "GameplayStatics.get_player_character"
        except Exception as exc:
            _r["errors"].append("get_player_character: %s: %s" % (type(exc).__name__, exc))

    out = {"player_controller": pc.get_name() if pc else None,
           "pawn_source": how,
           "pawn": pawn.get_name() if pawn else None,
           "pawn_class": pawn.get_class().get_name() if pawn else None,
           "loc": None}
    if pawn:
        v = pawn.get_actor_location()
        out["loc"] = [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
    return out


def find_threat(world):
    """The antagonist. AGNThreat (GNThreat.h:23), spawned as BP_Threat_C_0 -- the census
    (probe3) found exactly one Character in the editor world and it was `BP_Threat_C_0`.
    He WALKS, so his position is what makes 'is he in frame' a measurement rather than an
    opinion."""
    try:
        actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Character)
    except Exception as exc:
        _r["errors"].append("threat census: %s: %s" % (type(exc).__name__, exc))
        return None
    for a in actors:
        cn = a.get_class().get_name()
        if "Threat" in cn or "Grandpa" in a.get_name():
            return a
    for a in actors:
        if a.get_class().get_name() in ("BP_Threat_C", "BP_Threat"):
            return a
    return actors[0] if len(actors) == 1 else None


def sample(t, world):
    """One observation: FIELD (view target) + SCREEN (a PNG)."""
    idx = len(_r["samples"])

    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    target = pc.get_view_target() if pc else None
    target_class = target.get_class().get_name() if target else None

    cine_actors = []
    if hasattr(unreal, "CineCameraActor"):
        try:
            cine_actors = sorted(a.get_name() for a in
                                 unreal.GameplayStatics.get_all_actors_of_class(
                                     world, unreal.CineCameraActor))
        except Exception as exc:
            _r["errors"].append("cine census: %s: %s" % (type(exc).__name__, exc))

    rec = {
        "n": idx,
        "t": round(t, 2),
        "world": world.get_name(),
        "view_target": target_class,
        "view_target_is_cine": target_class == "CineCameraActor",
        "view_target_actor": target.get_name() if target else None,
        "cine_actors": cine_actors,
        "shot": None,
    }

    if target is not None and target_class == "CineCameraActor":
        loc = target.get_actor_location()
        rot = target.get_actor_rotation()
        rec["cine_loc"] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
        rec["cine_rot"] = [round(rot.pitch, 1), round(rot.yaw, 1), round(rot.roll, 1)]
        try:
            cam = target.get_cine_camera_component()
            if cam is not None:
                rec["cine_fov"] = round(cam.get_editor_property("field_of_view"), 1)
        except Exception as exc:
            rec["cine_fov"] = "EXC %s" % exc
        # THE COMPOSITION QUESTION, measured. Is the antagonist actually in this shot?
        # `unreal.Vector` has no `dist` (probe3: hasattr False) but does have `length`,
        # so the subtraction is explicit rather than relying on a missing method.
        th = find_threat(world)
        if th is not None:
            tl = th.get_actor_location()
            rec["threat_name"] = th.get_name()
            rec["threat_loc"] = [round(tl.x, 1), round(tl.y, 1), round(tl.z, 1)]
            rec["threat_dist_cm"] = round((loc - tl).length(), 1)

    # ---- THE SCREEN. Correct shape per probe1: (res_x, res_y, filename). ----------
    if EXPECT_CS:
        path = os.path.join(OUT_DIR, "%s_%s_cut_%03d.png" % (MAP_WANTED, EXPECT_CS, idx))
    else:
        path = os.path.join(OUT_DIR, "%s_cut_%03d.png" % (MAP_WANTED, idx))
    try:
        if not os.path.isdir(OUT_DIR):
            os.makedirs(OUT_DIR)
        task = unreal.AutomationLibrary.take_high_res_screenshot(SHOT_W, SHOT_H, path)
        _r["screenshot"]["method"] = "take_high_res_screenshot"
        _r["screenshot"]["fires"] += 1
        rec["shot"] = path
        rec["shot_task"] = type(task).__name__
        _r["screenshot"]["files"].append(path)
    except Exception as exc:
        _r["errors"].append("shot %d: %s: %s" % (idx, type(exc).__name__, exc))
        rec["shot_error"] = "%s: %s" % (type(exc).__name__, exc)

    say("t=%6.2f  vt=%-16s cine=%-2d threat_d=%-9s shot=%s"
        % (t, target_class, len(cine_actors),
           rec.get("threat_dist_cm", "-"), os.path.basename(rec["shot"] or "NONE")))
    return rec


# ==================================================================================
# W16 CS_03_Dawn VANTAGE SWEEP -- one night, four vantages per STATE.
#
# The cut plays once (11 s), so "one night" cannot hold four vantages unless they are cycled
# across consecutive frames of the SAME cut: LIVE (the sequencer's own CS_03_Dawn_Cam_0, the
# shipped B = (1550,60,415) aim_locked), A (1300,120,415) path-tracked aim, C (1550,60,470)
# aim_locked, G (1550,250,470) aim = bisector of the shortest covering arc from G.
# Each slot: set the PlayerController view target, fire take_high_res_screenshot, and on the
# NEXT tick read the view target back -- `vt_ok` says whether the engine kept the view target
# I set through the world tick that precedes the frame the screenshot is rendered in.
# Lens is read off the LIVE view target (current_focal_length) and copied to every own camera;
# every record carries the three lens numbers and a lens_ok flag.
# ==================================================================================
import math

LABELS = ["LIVE", "A", "C", "G"]
DWELL_TICKS = int(CFG.get("dwell_ticks", 3))
LENS_WANT = 37.225
LENS_TOL = 0.05
FOV_WANT = 35.4
AIM_LOCKED = (900.0, 700.0, 348.2)
CAND = {"A": (1300.0, 120.0, 415.0), "C": (1550.0, 60.0, 470.0), "G": (1550.0, 250.0, 470.0)}
SUBJECT_PATH = [
    (0.000, 700.0, 700.0, 348.2), (3.000, 700.0, 700.0, 348.2), (5.043, 700.0, 700.0, 348.2),
    (5.573, 656.5, 747.8, 348.2), (6.087, 610.8, 798.1, 348.2), (6.540, 565.0, 848.4, 348.2),
    (6.917, 519.3, 898.7, 348.2), (7.187, 473.5, 949.0, 348.2), (7.320, 427.8, 999.4, 348.2),
    (7.737, 382.0, 1049.7, 348.2), (8.140, 336.3, 1100.0, 348.2), (8.543, 290.5, 1150.3, 348.2),
    (8.947, 244.8, 1200.6, 348.2), (9.353, 244.8, 1200.6, 348.2), (9.757, 196.0, 1158.2, 348.2),
    (10.160, 144.7, 1113.6, 348.2), (10.563, 93.3, 1069.0, 348.2), (10.967, 42.0, 1024.5, 348.2),
]
OBSERVED = [(700.0, 700.0), (315.0, 974.0), (1283.0, 247.0), (140.0, 1191.0), (563.0, 1075.0),
            (1058.0, 812.0), (42.0, 1024.5), (624.0, 1197.0), (371.0, 1106.5), (752.4, 1213.5),
            (768.3, 1013.5), (878.4, 1041.8)] + [(p[1], p[2]) for p in SUBJECT_PATH]

SW = {"live": None, "cams": {}, "k": 0, "dwell": 0, "group": 0, "t_cut0": None,
      "pending": None, "ended": False, "lens": {}, "aims": {}, "spawn_err": None}


def _look_at(eye, tgt):
    dx, dy, dz = tgt[0] - eye[0], tgt[1] - eye[1], tgt[2] - eye[2]
    return (math.degrees(math.atan2(dz, math.hypot(dx, dy))), math.degrees(math.atan2(dy, dx)))


def _bisector_aim(eye):
    bs = sorted(math.degrees(math.atan2(y - eye[1], x - eye[0])) % 360.0 for x, y in OBSERVED)
    gaps = [((bs[(i + 1) % len(bs)] - bs[i]) % 360.0, i) for i in range(len(bs))]
    g, i = max(gaps)
    mid = (bs[(i + 1) % len(bs)] + (360.0 - g) / 2.0) % 360.0
    R = math.hypot(AIM_LOCKED[0] - eye[0], AIM_LOCKED[1] - eye[1])
    return (eye[0] + R * math.cos(math.radians(mid)), eye[1] + R * math.sin(math.radians(mid)),
            AIM_LOCKED[2]), 360.0 - g, mid


def _path_at(t):
    if t <= SUBJECT_PATH[0][0]:
        return SUBJECT_PATH[0][1:]
    for a, b in zip(SUBJECT_PATH, SUBJECT_PATH[1:]):
        if a[0] <= t <= b[0]:
            u = 0.0 if b[0] == a[0] else (t - a[0]) / (b[0] - a[0])
            return tuple(a[i] + (b[i] - a[i]) * u for i in (1, 2, 3))
    return SUBJECT_PATH[-1][1:]


def _lens(cam_actor):
    c = cam_actor.get_cine_camera_component()
    return {"focal_mm": float(c.get_editor_property("current_focal_length")),
            "fov_prop": float(c.get_editor_property("field_of_view")),
            "fov_derived": float(c.get_horizontal_field_of_view())}


def _lens_ok(L):
    return (abs(L["focal_mm"] - LENS_WANT) <= LENS_TOL and abs(L["fov_prop"] - FOV_WANT) <= LENS_TOL
            and abs(L["fov_derived"] - FOV_WANT) <= LENS_TOL)


def _spawn_cams(w, live):
    L = _lens(live)
    SW["lens"]["live"] = L
    say("LIVE lens %s lens_ok=%s" % (json.dumps(L), _lens_ok(L)))
    found = {}
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.CineCameraActor):
        for lab in CAND:
            if a.actor_has_tag("W16_" + lab):
                found[lab] = a
    say("tagged cams in PIE world: %s" % sorted(found))
    for lab, pos in CAND.items():
        a = found.get(lab)
        if a is None:
            raise RuntimeError("no tagged camera W16_%s in the PIE world" % lab)
        comp = a.get_cine_camera_component()
        comp.set_editor_property("current_focal_length", L["focal_mm"])
        SW["lens"][lab] = _lens(a)
        say("cam %s %s lens %s lens_ok=%s" % (lab, a.get_name(), json.dumps(SW["lens"][lab]),
                                              _lens_ok(SW["lens"][lab])))
        if lab == "C":
            SW["aims"][lab] = {"aim": AIM_LOCKED}
        elif lab == "G":
            ap, arc, mid = _bisector_aim(pos)
            SW["aims"][lab] = {"aim": ap, "covering_arc_deg": round(arc, 2), "bisector_deg": round(mid, 2)}
        a.set_actor_location(unreal.Vector(pos[0], pos[1], pos[2]), False, False)
        SW["cams"][lab] = a
    _r["sweep_lens"] = SW["lens"]
    _r["sweep_aims"] = SW["aims"]

def _pose_cam(lab, cut_t):
    a = SW["cams"][lab]
    pos = CAND[lab]
    if lab == "A":
        aim = _path_at(cut_t)
    else:
        aim = SW["aims"][lab]["aim"]
    pitch, yaw = _look_at(pos, aim)
    a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw), False)
    return pitch, yaw


PRE = {"done": False, "tries": 0}


def pre_spawn_cams():
    """Python cannot spawn into a PIE world in 5.8 (no GameplayStatics.begin_deferred_*; only the
    editor-world spawners exist -- probe w16_probe_spawn.py). So the three candidate cameras are
    spawned into the EDITOR world once L_HomeDawn is loaded and before PIE starts; PIE copies the
    editor world, tags included. They are never saved: the editor is killed, not closed."""
    if PRE["done"]:
        return
    try:
        sub = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        ew = sub.get_editor_world()
        if ew is None or ew.get_name() != MAP_WANTED:
            return
        existing = [a for a in unreal.GameplayStatics.get_all_actors_of_class(ew, unreal.CineCameraActor)]
        for lab, p in CAND.items():
            if any(a.actor_has_tag("W16_" + lab) for a in existing):
                continue
            a = unreal.EditorLevelLibrary.spawn_actor_from_class(
                unreal.CineCameraActor, unreal.Vector(p[0], p[1], p[2]), unreal.Rotator(0, 0, 0))
            a.set_editor_property("tags", [unreal.Name("W16_" + lab)])
            a.set_actor_label("W16Cam_" + lab)
            say("pre-spawned %s -> %s in editor world %s" % (lab, a.get_name(), ew.get_name()))
        PRE["done"] = True
    except Exception as exc:
        PRE["tries"] += 1
        if PRE["tries"] < 5:
            say("pre_spawn_cams: %s: %s" % (type(exc).__name__, exc))

def sweep_tick(elapsed, w):
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    if pc is None:
        return
    vt = pc.get_view_target()
    vtn = vt.get_name() if vt else None
    if SW["pending"] is not None:
        rec = SW["pending"]
        SW["pending"] = None
        rec["vt_after_world_tick"] = vtn
        rec["vt_ok"] = (vtn == rec["want_vt"])
    if SW["ended"]:
        return
    if SW["live"] is None:
        if vt is not None and vt.get_class().get_name() == "CineCameraActor":
            SW["live"] = vt
            SW["t_cut0"] = unreal.GameplayStatics.get_time_seconds(w)
            try:
                _spawn_cams(w, vt)
            except Exception as exc:
                SW["spawn_err"] = "%s: %s" % (type(exc).__name__, exc)
                _r["errors"].append("spawn: %s" % SW["spawn_err"])
                say("SPAWN FAILED %s" % SW["spawn_err"])
                say(traceback.format_exc())
                SW["ended"] = True
        return
    cut_t = unreal.GameplayStatics.get_time_seconds(w) - SW["t_cut0"]
    live_ok = False
    try:
        live_ok = unreal.SystemLibrary.is_valid(SW["live"])
    except Exception:
        live_ok = False
    if (not live_ok) or cut_t > CS_SECONDS + 1.0:
        SW["ended"] = True
        say("sweep ended cut_t=%.2f live_valid=%s groups=%d" % (cut_t, live_ok, SW["group"]))
        try:
            pawn = pc.get_pawn()
            if pawn is not None:
                pc.set_view_target_with_blend(pawn, 0.0)
        except Exception as exc:
            say("restore view target failed: %s" % exc)
        return
    SW["dwell"] += 1
    if SW["dwell"] < DWELL_TICKS:
        return
    SW["dwell"] = 0
    lab = LABELS[SW["k"]]
    cam = SW["live"] if lab == "LIVE" else SW["cams"][lab]
    pose = None
    if lab != "LIVE":
        pose = _pose_cam(lab, cut_t)
    pc.set_view_target_with_blend(cam, 0.0)
    # W21: the filename carries the run identity, so a W16 frame from 2026-10-07 is
    # never replaced by this run's frame. w16_pie is APPEND-ONLY.
    path = os.path.join(OUT_DIR, "%s_W21_g%03d.png" % (lab, SW["group"]))
    rec = {"n": len(_r["samples"]), "t": round(cut_t, 3), "world": w.get_name(), "label": lab,
           "group": SW["group"], "want_vt": cam.get_name(), "view_target": "CineCameraActor",
           "view_target_is_cine": True, "view_target_actor": cam.get_name(), "cine_actors": [],
           "shot": path}
    loc = cam.get_actor_location()
    rot = cam.get_actor_rotation()
    rec["cine_loc"] = [round(loc.x, 1), round(loc.y, 1), round(loc.z, 1)]
    rec["cine_rot"] = [round(rot.pitch, 2), round(rot.yaw, 2), round(rot.roll, 2)]
    try:
        L = _lens(cam)
        rec["lens"] = L
        rec["lens_ok"] = _lens_ok(L)
    except Exception as exc:
        rec["lens_ok"] = False
        rec["lens_err"] = str(exc)
    th = find_threat(w)
    if th is not None:
        tl = th.get_actor_location()
        rec["threat_loc"] = [round(tl.x, 1), round(tl.y, 1), round(tl.z, 1)]
        rec["threat_dist_cm"] = round((loc - tl).length(), 1)
    try:
        task = unreal.AutomationLibrary.take_high_res_screenshot(SHOT_W, SHOT_H, path)
        _r["screenshot"]["method"] = "take_high_res_screenshot"
        _r["screenshot"]["fires"] += 1
        _r["screenshot"]["files"].append(path)
    except Exception as exc:
        rec["shot_error"] = "%s: %s" % (type(exc).__name__, exc)
        _r["errors"].append("shot %s: %s" % (path, rec["shot_error"]))
    _r["samples"].append(rec)
    SW["pending"] = rec
    say("t=%6.2f g=%03d %-4s threat=%s lens_ok=%s" % (cut_t, SW["group"], lab, rec.get("threat_loc"),
                                                       rec.get("lens_ok")))
    SW["k"] += 1
    if SW["k"] >= len(LABELS):
        SW["k"] = 0
        SW["group"] += 1

def finish(state):
    """The verdict, computed from the samples. Not asserted in prose.

    ⛔ IDEMPOTENT, and it has to be. `unregister_slate_post_tick_callback` does NOT take the
    callback -- it takes the handle `register_slate_post_tick_callback` returned, so passing
    the function raised
        TypeError: unregister_slate_post_tick_callback: Failed to convert argument
                   'function' to '_DelegateHandle'
    on EVERY tick after "done". That exception propagated into the tick's outer handler,
    which appended an error and called finish() again -- so the receipt was rewritten
    dozens of times, and the harness's Stop-Process caught one mid-write and left
    result_L_ParkNight.json truncated at line 2813 (81 776 B, no closing brace). A receipt
    that cannot be parsed is not a receipt, so both the handle and this guard are the fix.
    """
    if _r.get("finished"):
        return
    _r["finished"] = True
    say("FINISH (once)")
    samples = _r["samples"]
    cine_frames = [s for s in samples if s["view_target_is_cine"]]
    pawn_frames = [s for s in samples if s.get("view_target") == "GNCharacter"]
    targets = sorted(set(str(s.get("view_target")) for s in samples if s.get("view_target")))
    cine_names = sorted(set(n for s in samples for n in (s.get("cine_actors") or [])))
    with_cam = [s for s in cine_frames if s.get("cine_loc")]

    _r["cut"] = {
        "frames_total": len(samples),
        "frames_with_cine_view_target": len(cine_frames),
        "frames_with_pawn_view_target": len(pawn_frames),
        "distinct_view_targets": targets,
        "cine_actor_names_in_world": cine_names,
        "first_cine_t": cine_frames[0]["t"] if cine_frames else None,
        "last_cine_t": cine_frames[-1]["t"] if cine_frames else None,
        "cine_span_s": round(cine_frames[-1]["t"] - cine_frames[0]["t"], 2)
        if len(cine_frames) > 1 else 0.0,
        "cine_cam_transforms": [
            {"n": s["n"], "t": s["t"], "loc": s.get("cine_loc"),
             "rot": s.get("cine_rot"), "fov": s.get("cine_fov"),
             "threat_dist_cm": s.get("threat_dist_cm")} for s in with_cam[:12]
        ],
        "screenshots_requested": _r["screenshot"]["fires"],
    }
    # ⛔ A VERDICT MAY NOT BE A BOOLEAN BUILT ON ZERO SAMPLES.
    # This is the single worst failure shape in this project and it already happened once:
    # the first real run (camcut_L_ParkNight_015937.log) died on its first sample with
    # AttributeError, and still wrote result.json reading
    #     "CAMERA_CUT_TOOK_VIEW_TARGET": false, "samples": 0
    # which is indistinguishable, in that file, from a measured negative. A gate that
    # cannot fail is a gate that does not work (the same reasoning as
    # GNDawnGateFallbackFloorZ in GrandpaNightGameMode.cpp:1300). So with no samples the
    # verdict is the string "UNDETERMINED -- 0 samples", never a bool, and `errors` is
    # carried beside it so the reason is never a guess.
    if not samples:
        _r["verdict"] = {
            "CAMERA_CUT_TOOK_VIEW_TARGET": "UNDETERMINED -- 0 samples collected",
            "why_this_is_not_false": "A false here would be indistinguishable from a "
                                     "measured negative. See the module docstring.",
            "samples": 0,
            "errors": _r["errors"],
        }
        say("VERDICT %s" % json.dumps(_r["verdict"], default=str))
        dump()
        return

    _r["verdict"] = {
        "CAMERA_CUT_TOOK_VIEW_TARGET": len(cine_frames) > 0,
        "samples": len(samples),
        "cine_frames": len(cine_frames),
        "pawn_frames": len(pawn_frames),
        "distinct_view_targets": targets,
        "screenshots_requested": _r["screenshot"]["fires"],
        "errors": len(_r["errors"]),
        "map_all_three_agree": _r["map_assert"].get("all_three_agree"),
    }
    say("VERDICT %s" % json.dumps(_r["verdict"], default=str))
    say("CUT %s" % json.dumps(_r["cut"], default=str))
    dump()
    say("STATE %s" % json.dumps(state, default=str))


def run():
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    say("=== camcut PIE probe  map=%s cutscene=%s window=%.1fs ==="
        % (MAP_WANTED, EXPECT_CS, WINDOW_S))
    probe_api()

    # ⛔⛔ THE EDITOR QUITS THE MOMENT THIS SCRIPT RETURNS. Read on this machine:
    #   EditorPythonExecuter.cpp:71-78
    #       if (bIsRunning) { if (!GetKeepPythonScriptAlive()) { RequestExit(); return; } }
    #   EditorPythonExecuter.cpp:119-127  RequestExit() -> HandleDeferCommand("QUIT_EDITOR")
    #   EditorPythonScriptingLibrary.h, SetKeepPythonScriptAlive:
    #       "If this is false (default), it will close the editor during the next tick
    #        (when executing a Python script in the editor-environment using the
    #        UnrealEditor-Cmd commandline tool). If this is true, it will not close the
    #        editor by itself, and you will have to close it manually."
    # MEASURED, not read: the first two runs each died at ~30 s with
    # `LogExit: Exiting.` and `Log file closed` immediately after the first field sample,
    # and ZERO `[W7CAM] t=` lines ever reached the log. Every probe script in this repo
    # finishes inside a second, so the trap has never fired for any of them -- which is
    # exactly why it is invisible until something needs to keep ticking.
    # So: hold the editor open, and release it explicitly in finish().
    try:
        unreal.EditorPythonScriptingLibrary.set_keep_python_script_alive(True)
        _r["keep_alive_set"] = True
        say("EditorPythonScriptingLibrary.set_keep_python_script_alive(True) -- "
            "without this the editor quits on this script's return (EditorPythonExecuter.cpp:71)")
    except Exception as exc:
        _r["keep_alive_set"] = "EXC %s" % exc
        _r["errors"].append("keep_python_script_alive: %s: %s" % (type(exc).__name__, exc))
        say("COULD NOT SET keep-alive (%s: %s) -- the editor will quit when this script "
            "returns and no capture burst can survive" % (type(exc).__name__, exc))

    world = game_world()
    if world is None:
        # Assert the EDITOR world now, while it is still readable. See assert_map().
        assert_map(None, "pre-pie")

    # ==================================================================================
    # THIS SCRIPT DOES NOT START PIE. The PowerShell harness starts it over MCP with
    # playMode=PlayMode_InViewPort, for two reasons both of which cost a run to learn:
    #
    # 1. `LevelEditorSubsystem` in 5.8 has NO `editor_play_in_viewport` -- its members with
    #    "play" are editor_play_simulate, editor_request_begin_play, editor_request_end_play,
    #    is_in_play_in_editor (probe2). So from Python the only route is SIMULATE, and
    #    SIMULATE HAS NO LOCAL PLAYER. Measured on the Simulate run: the view target was
    #    `SpectatorPawn` for all 75 samples, `get_player_character` returned None, and
    #    MovieSceneCameraCutGameHandler.cpp:406-409 could not do its job:
    #        if (ensureMsgf(PC, TEXT("Can't set view target when there is no player
    #        controller!"))) { PC->SetViewTarget(CameraActor, TransitionParams); }
    #    That is why the cut never took the view target -- not because the cut is broken.
    #    The CineCameraActor `CS_01_Gate_Cam_0` WAS spawned in that same run, so the
    #    sequence's camera-cut track evaluated and instantiated its camera.
    #
    # 2. InViewport is also what makes a screenshot possible: SLevelViewport.cpp:4991 swaps
    #    ActiveViewport to the PIE viewport, and
    #    AutomationBlueprintFunctionLibrary.cpp:1266 screenshots
    #    `LevelViewport->GetActiveViewport()`. On Simulate there is no such swap and no
    #    rendering local player, and 75 fires produced 0 files.
    #
    # So: wait for the harness to start PIE, with a long enough timeout to cover an editor
    # that has to load the level first (this is also the only route for L_FactoryNight and
    # L_HomeDawn, because EditorStartupMap is the park -- Config/DefaultEngine.ini:3).

    state = {"t0": None, "last_sample": 0.0, "stage": "waiting-for-pie",
             "autoplay_at": None, "last_pawn_sample": 0.0, "wait_logged": False}

    def on_tick(_dt):
        # A slate post-tick callback is the only thing that runs while PIE owns the tick.
        # NOTHING here swaps worlds (AGENTS.md 3 trap 7 records
        # EditorServer.cpp:1951 "World Memory Leaks" caused by exactly that).
        try:
            if state["stage"] == "done":
                # The HANDLE, not the function. See finish()'s docstring.
                try:
                    unreal.unregister_slate_post_tick_callback(_tick_handle[0])
                except Exception as exc:
                    say("unregister failed (%s: %s) -- the callback stays armed and will "
                        "keep returning here" % (type(exc).__name__, exc))
                return

            now = time.time()
            if state["t0"] is None:
                state["t0"] = now
                return
            elapsed = now - state["t0"]

            w = game_world()
            if w is None:
                pre_spawn_cams()
                if not state["wait_logged"] and elapsed > 15.0:
                    say("still no PIE world at %.0fs -- the harness starts it over MCP"
                        % elapsed)
                    state["wait_logged"] = True
                if elapsed > WAIT_PIE_S:
                    say("NO PIE WORLD after %.0fs" % elapsed)
                    _r["errors"].append("no PIE world after %.0fs" % WAIT_PIE_S)
                    state["stage"] = "done"
                    finish(state)
                    quit_editor()
                return

            if state["stage"] == "waiting-for-pie":
                if not assert_map(w, "pie"):
                    _r["errors"].append("map assertion failed; measuring anyway but the "
                                        "map is unproven")
                # The front end must come down or the night clock cannot advance, and the
                # cutscene refuses to cue behind the menu (GNCutsceneEndpoint.cpp:442-445).
                # Harmless if the -ExecCmds autoplay already armed: the product logs
                # "autoplay already armed, ignoring the repeat".
                unreal.SystemLibrary.execute_console_command(w, "gn.night.autoplay")
                _r["autoplay_issued"] = True
                state["autoplay_at"] = elapsed
                state["stage"] = "sampling"
                say("world=%s map ok; gn.night.autoplay issued at t=%.2f"
                    % (w.get_name(), elapsed))
                _r["pawn"]["at_start"] = sample_pawn(w)
                say("pawn at start = %s" % json.dumps(_r["pawn"]["at_start"], default=str))
                try:
                    lp = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
                    say("UnrealEditorSubsystem = %s" % type(lp).__name__)
                except Exception:
                    pass
                return

            # ---- one field sample of the pawn every 5 s, for the whole night --------
            if RUN_FULL_NIGHT and now - state["last_pawn_sample"] > 5.0:
                state["last_pawn_sample"] = now
                _r["pawn"].setdefault("samples", []).append(
                    {"t": round(elapsed, 1), **sample_pawn(w)})

            # ---- the capture burst, sized from the MEASURED cutscene length ---------
            if elapsed <= WINDOW_S:
                sweep_tick(elapsed, w)

            if elapsed > WINDOW_S and state["stage"] == "sampling":
                state["stage"] = "night"
                say("capture burst closed at %.1fs with %d samples"
                    % (elapsed, len(_r["samples"])))

            # The stop condition is unconditional. `RUN_FULL_NIGHT` only decides whether
            # we keep sampling pawns while we wait, not whether the run ever ends -- the
            # first Quick run had no terminal branch here and only stopped because the
            # editor quit underneath it.
            if elapsed > (NIGHT_S if RUN_FULL_NIGHT else WINDOW_S + 8.0):
                state["stage"] = "done"
                say("run window closed at %.1fs" % elapsed)
                finish(state)
                quit_editor()

        except Exception as exc:
            _r["errors"].append("tick: %s: %s" % (type(exc).__name__, exc))
            say("TICK ERROR %s: %s" % (type(exc).__name__, exc))
            say(traceback.format_exc())
            state["stage"] = "done"
            finish(state)
            quit_editor()

    # register returns a delegate handle; unregister needs THAT, not the function.
    _tick_handle[0] = unreal.register_slate_post_tick_callback(on_tick)
    say("slate post-tick handle = %s" % _tick_handle[0])
    say("armed. window=%.1fs night=%.0fs gap=%.2fs shot=%dx%d"
        % (WINDOW_S, NIGHT_S, SAMPLE_GAP_S, SHOT_W, SHOT_H))


try:
    run()
except Exception as exc:
    _r["errors"].append("run: %s: %s" % (type(exc).__name__, exc))
    say("RUN ERROR %s: %s" % (type(exc).__name__, exc))
    say(traceback.format_exc())
    finish({"stage": "run-error"})
    quit_editor()