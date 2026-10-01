"""
PIE driver for NightWithGrandpa - v2, self-diagnosing.

v1 died on EditorLevelLibrary.get_all_level_names (removed in 5.8). Rather than
guess a second time, this version DUMPS the real API surface into the log before
touching anything, and every call goes through a fallback chain.

No game actor is ever touched: it opens a level, asserts the world, presses Play.
Perception / navigation / audio / dawn / win are the engine's own work.
"""

import unreal
import os
import json

OUT_DIR = r"E:/GNight/Saved/shots"
HEARTBEAT = r"E:/GNight/_staging/pie_heartbeat.json"
STATE = {"frames": 0, "started": False, "map": None, "shots": [], "errors": [], "api": {}}


def _log(m):
    unreal.log("[PIEDRV] " + str(m))


def _ensure_dir():
    for d in (OUT_DIR, os.path.dirname(HEARTBEAT)):
        if not os.path.isdir(d):
            os.makedirs(d, exist_ok=True)


def _probe():
    """Record what actually exists, so a failure is diagnosable from the log."""
    for obj_name in ("EditorLevelLibrary", "EditorLoadingAndSavingUtils",
                     "LevelEditorSubsystem", "AutomationLibrary", "EditorAssetLibrary"):
        obj = getattr(unreal, obj_name, None)
        if obj is None:
            STATE["api"][obj_name] = "MISSING"
            continue
        names = [n for n in dir(obj)
                 if any(k in n for k in ("level", "play", "screenshot", "save", "load"))]
        STATE["api"][obj_name] = sorted(names)
        _log("API %s -> %s" % (obj_name, ", ".join(sorted(names))))


def _first_call(candidates):
    """candidates = [(label, callable), ...] -> first that does not raise."""
    for label, fn in candidates:
        try:
            r = fn()
            _log("CALL OK: " + label)
            return True, r, label
        except Exception as e:
            _log("CALL FAIL: " + label + " -> " + str(e)[:200])
    return False, None, None


def start_pie():
    _ensure_dir()
    _probe()

    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

    # 1. list levels
    ok, names, how = _first_call([
        ("EditorLoadingAndSavingUtils.get_all_level_names",
         lambda: unreal.EditorLoadingAndSavingUtils.get_all_level_names()),
        ("EditorLevelLibrary.get_all_level_names",
         lambda: unreal.EditorLevelLibrary.get_all_level_names()),
        ("AssetRegistry scan",
         lambda: unreal.AssetRegistryHelpers.get_asset_registry()
                    .get_asset_by_object_path.__self__ and None),
    ])
    if ok and names:
        _log("levels: " + ", ".join(str(n) for n in names))
    else:
        _log("could not enumerate levels; proceeding with EditorStartupMap")
        names = []

    # 2. assert the world we are actually in
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    w = ues.get_editor_world()
    STATE["map"] = w.get_name() if w else None
    _log("ASSERT editor world = " + str(STATE["map"]))
    if w is None:
        STATE["errors"].append("no editor world")
        return
    if "L_ParkNight" not in STATE["map"]:
        STATE["errors"].append("WRONG MAP: " + str(STATE["map"]))
        _log("FATAL: editor is not on L_ParkNight; refusing to start PIE")
        return

    # 3. play
    ok, _, how = _first_call([
        ("les.editor_play_in_viewport", lambda: les.editor_play_in_viewport()),
        ("les.editor_play_simulate", lambda: les.editor_play_simulate()),
        ("unreal.EditorLevelLibrary.editor_play_in_viewport",
         lambda: unreal.EditorLevelLibrary.editor_play_in_viewport()),
    ])
    if not ok:
        STATE["errors"].append("no PIE entry point worked")
        _log("FATAL: could not start PIE")
        return

    STATE["started"] = True
    unreal.register_slate_post_tick_callback(_on_tick)
    _log("PIE STARTED, tick callback registered")


SHOT_PLAN = [
    ("pie_a_boot", 10 * 60),
    ("pie_b_wander", 45 * 60),
    ("pie_c_hour2", 120 * 60),
    ("pie_d_hour3", 200 * 60),
    ("pie_e_hour4", 280 * 60),
]
SETTLE_FRAMES = 5
_next_shot = 0


def _on_tick(dt):
    global _next_shot
    STATE["frames"] += 1
    f = STATE["frames"]

    if f % 60 == 0:
        try:
            gw = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception:
            gw = None
        STATE["heartbeat_frame"] = f
        STATE["heartbeat_gameworld"] = gw.get_name() if gw else None
        STATE["heartbeat_mapname"] = gw.get_map_name() if gw else None
        try:
            with open(HEARTBEAT, "w") as fh:
                json.dump(STATE, fh, indent=1)
        except Exception:
            pass

    if _next_shot >= len(SHOT_PLAN):
        return
    label, first_frame = SHOT_PLAN[_next_shot]
    if f < first_frame:
        return
    if f >= first_frame + SETTLE_FRAMES:
        _next_shot += 1
        return

    png = os.path.join(OUT_DIR, "%s_f%d.png" % (label, f))
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        STATE["shots"].append(png)
        _log("SHOT " + png)
    except Exception as e:
        STATE["errors"].append("shot %s: %s" % (label, e))
        _log("SHOT FAILED " + label + ": " + str(e))


try:
    start_pie()
except Exception:
    import traceback
    STATE["errors"].append("driver: " + traceback.format_exc()[-500:])
    _log("DRIVER EXCEPTION:\n" + traceback.format_exc())