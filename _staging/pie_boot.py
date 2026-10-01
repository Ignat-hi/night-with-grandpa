"""
PIE boot driver - run via the `py` CONSOLE COMMAND, not -ExecutePythonScript.

WHY THIS ROUTE (each fact measured this session, not inherited):
  * -game boots L_ParkNight and the front end PAUSES the world:
        [GNLog] menu world paused=1
    With the world paused nothing ticks, so a full night is unreachable.
  * PIE presents the SAME front end and pauses too (runC_pie_park.log:3262).
    The 28.09 log has no menu lines only because GNMenuSystem did not exist yet.
  * -ExecutePythonScript is a one-shot: the editor started PIE and then
    terminated it and exited (runC_pie_park.log:3293, :3460 'LogExit: Exiting.').
  * `py` is a real console command - PythonScriptPlugin.cpp:1061
    `FParse::Command(&Cmd, TEXT("PY"))` - so `-ExecCmds="py ..."` runs this at
    startup and THE EDITOR STAYS ALIVE with PIE ticking.

HONESTY NOTE: the front end is dismissed by calling UGNMenuSystem::CloseMenu()
from Python, which is the same call the menu's own Play/Back row makes. A mouse
click was NOT synthesised. Everything after that point - perception, navigation,
animation selection, audio, the dawn timer, the win path - is the engine running
the real game. This script never touches a game actor to fake an outcome.
"""

import unreal
import os
import json

OUT_DIR = r"E:/GNight/Saved/shots"
HEART = r"E:/GNight/_staging/pie_heartbeat.json"
REPORT = r"E:/GNight/_staging/pie_report.json"

S = {
    "frame": 0,
    "phase": "waiting",
    "editor_world": None,
    "pie_started": False,
    "pie_api": None,
    "menu_screen_before": None,
    "menu_screen_after": None,
    "world_paused_before": None,
    "world_paused_after": None,
    "night_hours": None,
    "shots": [],
    "errors": [],
    "notes": [],
}

_next_shot = 0
_menu_done = False


def L(m):
    unreal.log("[PIEDRV] " + str(m))


def _dumpsafe(o):
    try:
        return json.dumps(o, indent=1, default=str)
    except Exception:
        return str(o)


def _save():
    try:
        with open(HEART, "w") as fh:
            fh.write(_dumpsafe(S))
    except Exception:
        pass


def _game_world():
    try:
        return unreal.get_editor_subsystem(
            unreal.UnrealEditorSubsystem).get_game_world()
    except Exception:
        return None


def _editor_world():
    try:
        return unreal.get_editor_subsystem(
            unreal.UnrealEditorSubsystem).get_editor_world()
    except Exception:
        return None


def _gn_menu(gw):
    """reach UGNMenuSystem on the PIE game instance, logging every failure."""
    S["notes"].append("_gn_menu: gw type=%s" % type(gw).__name__)

    # route 1: UFUNCTION statics that take a WorldContextObject
    for holder, attr in ((unreal.GameplayStatics, "get_game_instance"),
                         (unreal.SystemLibrary, "get_game_instance")):
        gi = None
        try:
            gi = getattr(holder, attr)(gw)
            S["notes"].append("%s.%s(gw) -> %s" % (holder.__name__, attr, gi))
        except Exception as e:
            S["notes"].append("%s.%s(gw) RAISED %s"
                              % (holder.__name__, attr, str(e)[:180]))
        if gi is not None:
            sub = _sub_from_gi(gi)
            if sub is not None:
                return sub
    return None


def _sub_from_gi(gi):
    # SubsystemBlueprintLibrary.h:27
    #   static UGameInstanceSubsystem* GetGameInstanceSubsystem(UObject* ContextObject,
    #                                                           TSubclassOf<UGameInstanceSubsystem>)
    # This is the accessor that WORKS from python: a UGameInstance wrapper exposes
    # no get_subsystem() of its own (measured: "gi has no get_subsystem"), so the
    # library function is the only route.
    lib = getattr(unreal, "SubsystemBlueprintLibrary", None)
    if lib is None:
        S["notes"].append("SubsystemBlueprintLibrary not reflected")
    else:
        for cname in ("GNMenuSystem", "MenuSystem"):
            cls = getattr(unreal, cname, None)
            if cls is None:
                S["notes"].append("class %s not reflected" % cname)
                continue
            for ctx in (gi, _game_world()):
                if ctx is None:
                    continue
                try:
                    sub = lib.get_game_instance_subsystem(ctx, cls)
                    S["notes"].append("lib.get_game_instance_subsystem(%s,%s) -> %s"
                                      % (type(ctx).__name__, cname, sub))
                    if sub is not None:
                        S["notes"].append("MENU FOUND")
                        return sub
                except Exception as e:
                    S["notes"].append("lib ctx=%s cls=%s RAISED %s"
                                      % (type(ctx).__name__, cname, str(e)[:160]))
    return None


def _close_menu(gw):
    """dismiss the front end: same call the Play row makes."""
    sub = _gn_menu(gw)
    if sub is None:
        S["errors"].append("UGNMenuSystem unreachable from python")
        return False
    for fn in ("close_menu", "CloseMenu"):
        f = getattr(sub, fn, None)
        if f is None:
            continue
        try:
            f()
            S["notes"].append("called " + fn + "()")
            return True
        except Exception as e:
            S["errors"].append("%s: %s" % (fn, str(e)[:150]))
    # last resort: the raw name, in case python mangling differs
    try:
        sub.close_menu()
        S["notes"].append("called close_menu() (late)")
        return True
    except Exception as e:
        S["errors"].append("late close_menu: " + str(e)[:150])
    return False


SHOT_PLAN = [
    ("shot1_boot", 20 * 60),
    ("shot2_unpaused", 90 * 60),
    ("shot3_midnight", 150 * 60),
    ("shot4_hour2", 210 * 60),
    ("shot5_hour3", 270 * 60),
    ("shot6_hour4", 330 * 60),
    ("shot7_hour5", 390 * 60),
    ("shot8_dawn", 440 * 60),
]
SETTLE = 5


def _on_tick(dt):
    global _next_shot, _menu_done
    S["frame"] += 1
    f = S["frame"]

    # ---- phase 1: assert the editor world, then press Play ----
    if S["phase"] == "waiting" and f >= 20:
        ew = _editor_world()
        S["editor_world"] = ew.get_name() if ew else None
        L("ASSERT editor world = " + str(S["editor_world"]))
        if ew is None or "L_ParkNight" not in S["editor_world"]:
            S["errors"].append("WRONG MAP: " + str(S["editor_world"]))
            S["phase"] = "failed"
            _save()
            return
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        try:
            les.editor_play_simulate()
            S["pie_api"] = "LevelEditorSubsystem.editor_play_simulate"
            S["pie_started"] = True
            S["phase"] = "pie_running"
            L("PIE STARTED via editor_play_simulate()")
        except Exception as e:
            S["errors"].append("editor_play_simulate: " + str(e)[:200])
            S["phase"] = "failed"
        _save()
        return

    if S["phase"] != "pie_running":
        _save()
        return

    gw = _game_world()
    if gw is None:
        if f % 60 == 0:
            S["notes"].append("no game world yet at frame %d" % f)
            _save()
        return

    # ---- phase 2: dismiss the front end ----
    if not _menu_done and f >= 90:
        try:
            S["world_paused_before"] = bool(gw.is_paused())
        except Exception:
            S["world_paused_before"] = "unknown"
        sub = _gn_menu(gw)
        if sub is not None:
            try:
                S["menu_screen_before"] = str(sub.get_active_screen())
            except Exception:
                pass
        ok = _close_menu(gw)
        L("close_menu ok=%s paused_before=%s" % (ok, S["world_paused_before"]))
        _menu_done = True
        if ok:
            S["phase"] = "night_running"
            L("NIGHT RUNNING")
        else:
            S["errors"].append("menu not dismissed")
            S["phase"] = "menu_stuck"
        _save()
        return

    # ---- phase 3: measure ----
    if _menu_done and f % 120 == 0:
        try:
            S["world_paused_after"] = bool(gw.is_paused())
        except Exception:
            pass
        sub = _gn_menu(gw)
        if sub is not None:
            try:
                S["menu_screen_after"] = str(sub.get_active_screen())
            except Exception:
                pass
        gm = unreal.GameplayStatics.get_game_mode(gw)
        if gm is not None:
            for cand in ("get_current_game_hour", "GetCurrentGameHour"):
                f2 = getattr(gm, cand, None)
                if f2 is not None:
                    try:
                        S["night_hours"] = float(f2())
                    except Exception:
                        pass
                    break
        _save()

    # ---- phase 4: screenshots ----
    if _next_shot < len(SHOT_PLAN):
        label, first = SHOT_PLAN[_next_shot]
        if f >= first:
            if f < first + SETTLE:
                png = os.path.join(OUT_DIR, "%s_f%d.png" % (label, f))
                try:
                    unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                    S["shots"].append(png)
                    L("SHOT " + png)
                except Exception as e:
                    S["errors"].append("shot %s: %s" % (label, str(e)[:150]))
                    L("SHOT FAILED " + label + ": " + str(e)[:150])
            if f >= first + SETTLE:
                _next_shot += 1
    _save()


try:
    unreal.register_slate_post_tick_callback(_on_tick)
    L("tick callback registered; waiting for editor then pressing Play")
except Exception:
    import traceback
    L("REGISTER FAILED:\n" + traceback.format_exc())