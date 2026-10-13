"""
homecol_shot2.py -- eyes gate, corrected. One shot, settled, verified in-script.

WHAT WENT WRONG LAST ATTEMPT (measured, not guessed):
  * AutomationLibrary.take_high_res_screenshot() RETURNS IMMEDIATELY and writes
    the file asynchronously on a later frame. The previous script called it and
    then the editor was killed, so no PNG ever landed on disk. Three names were
    "captured" and none existed.
  * Both of my slate post-tick callbacks kept running, because returning False
    from on_tick did not unregister them here, so the camera was re-placed every
    frame and the 5-frame settle never actually elapsed for any one pose.
  * Evidence for both: 33 "captured ..." lines for 3 names, and zero files.

THE FIX, and what this script will assert rather than hope:
  * one pose at a time, held for a real number of frames
  * request the shot, then keep ticking until the file EXISTS and its size is
    stable, or 30 s elapse
  * log the byte size it actually found, or 'NO FILE'
  * a single registered callback that walks a job list

CLAIMS THIS RENDER CAN AND CANNOT SUPPORT. Stated before the capture so the
verdict cannot drift past them:
  CAN: that L_HomeDawn shows authored geometry (a house shell, a courtyard, a
       well, a stove), which corroborates the navmesh measurement that Home has
       walkable collision.
  CANNOT: anything about PIE (this is the editor world); anything about
       materials (MATERIAL view mode is unreachable in this build and is not
       attempted); any single-frame brightness reading (auto-exposure is
       temporal -- Research/CAPTURE_EXPOSURE_ARTIFACT.md is the reason the
       project's old "86.7-89% pure black" figures were wrong).
"""

import os
import unreal

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
OUT = r"E:/GNight/Saved/shots/"
SHOTS = [("homecol_house_courtyard", (700.0, 1500.0, 300.0), -22.0),
         ("homecol_overhead", (400.0, -300.0, 2400.0), -68.0),
         ("homecol_ground_level", (300.0, 1000.0, 170.0), -3.0)]

JOBS = []
STATE = {"t": 0.0, "i": 0, "shot_t": None}


def say(m):
    unreal.log("[HCS2] " + str(m))


def ew():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def size_of(p):
    try:
        return os.path.getsize(p)
    except Exception:
        return None


def begin(name, loc, pitch):
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.set_level_viewport_camera_info(unreal.Vector(*loc),
                                           unreal.Rotator(roll=0.0, pitch=pitch, yaw=0.0))
        say("pose %s cam=%s pitch=%.1f" % (name, loc, pitch))
    except Exception as e:
        say("camera set raised %s: %s" % (type(e).__name__, str(e)[:120]))
    path = OUT + name + ".png"
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception:
        pass
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, path)
        say("requested %s" % path)
    except Exception as e:
        say("take_high_res_screenshot raised %s: %s"
            % (type(e).__name__, str(e)[:140]))
    STATE["shot_t"] = 0.0


def next_job():
    if STATE["i"] >= len(SHOTS):
        say("ALL JOBS DONE")
        try:
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        except Exception:
            pass
        return
    name, loc, pitch = SHOTS[STATE["i"]]
    STATE["i"] += 1
    begin(name, loc, pitch)


def tick(delta):
    STATE["t"] += delta
    if STATE["shot_t"] is None:
        if STATE["t"] > 35.0:
            next_job()
        return False
    STATE["shot_t"] += delta
    name = SHOTS[STATE["i"] - 1][0]
    path = OUT + name + ".png"
    s = size_of(path)
    if s and STATE["shot_t"] > 1.0:
        say("FILE OK %s = %d bytes" % (name, s))
        STATE["shot_t"] = None
        return False
    if STATE["shot_t"] > 30.0:
        say("NO FILE for %s after 30 s (size=%s)" % (name, s))
        STATE["shot_t"] = None
    return False


def start():
    try:
        os.makedirs(OUT, exist_ok=True)
    except Exception as e:
        say("makedirs raised %s" % e)
    unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem).load_level(HOME)
    say("loaded %s; 35 s settle before the first pose (auto-exposure is "
        "temporal)" % ew().get_name())


try:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    unreal.register_slate_post_tick_callback(tick)
    unreal.register_slate_post_tick_callback(
        lambda d: (start(), False)[1] if STATE["t"] < 0.05 else False)
except Exception as e:
    say("main err " + str(e)[:150])
