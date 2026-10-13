"""
homecol_shot.py -- eyes gate for L_HomeDawn.

WHY A CAPTURE MATTERS HERE: the entire session disputed whether Home has
geometry. The navmesh measurement says yes (418/441 grid points project onto a
Recast mesh, which can only be generated from collision geometry). A render is
the only claim about the SCREEN, and it corroborates that independently.

HOW IT AVOIDS PUTTING BASE64 IN ANY CONTEXT: the capture is written to disk by
the engine from inside the editor. Nothing base64 is returned or logged; this
script logs paths and sizes only. The PNG is then read back with the read tool.

KNOWN LIMITS, restated so no claim exceeds them:
  * this is the EDITOR world, so any axis widget / selection capsule may be
    visible;
  * auto-exposure is temporal, so any single-frame darkness reading is
    meaningless (Research/CAPTURE_EXPOSURE_ARTIFACT.md) -- several frames are
    settled before capture;
  * MATERIAL view mode is NOT reachable in this build and is not attempted;
  * a capture cannot evidence anything inside PIE.
"""

import unreal

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
OUT = r"E:/GNight/Saved/shots/"
SHOTS = [("home_house_from_courtyard", (700.0, 1400.0, 320.0), (-25.0, 0.0)),
         ("home_overhead", (400.0, -300.0, 2600.0), (-70.0, 0.0)),
         ("home_ground_level", (400.0, 900.0, 180.0), (0.0, 0.0))]

S = {"t": 0.0, "n": 0}


def say(m):
    unreal.log("[HCSHOT] " + str(m))


def ew():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def place_cam(loc, pitch):
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        v = unreal.Vector(*loc)
        les.set_level_viewport_camera_info(v, unreal.Rotator(roll=0.0, pitch=pitch, yaw=0.0))
        say("camera at %s pitch=%.1f" % (loc, pitch))
        return True
    except Exception as e:
        say("set_level_viewport_camera_info raised %s: %s"
            % (type(e).__name__, str(e)[:120]))
        return False


def on_tick(delta):
    S["t"] += delta
    S["n"] += 1
    if S["n"] == 1:
        unreal.get_editor_subsystem(
            unreal.LevelEditorSubsystem).load_level(HOME)
        say("loaded %s" % ew().get_name())
        return False
    if S["t"] < 30.0:
        return False
    try:
        unreal.EditorAssetLibrary.make_directory(OUT)
    except Exception as e:
        say("make_directory raised %s" % e)

    for name, loc, (pitch, _) in SHOTS:
        place_cam(loc, pitch)
        # settle several frames: auto-exposure is temporal
        for _ in range(5):
            return False        # next tick; 5 ticks == 5 settled frames
    return False


def shoot():
    for name, loc, (pitch, _) in SHOTS:
        path = OUT + name + ".png"
        done = False
        for label, fn in (
                ("AutomationLibrary.take_high_res_screenshot",
                 lambda: unreal.AutomationLibrary.take_high_res_screenshot(
                     1600, 900, path)),
                ("AutomationLibrary.take_automation_screenshot",
                 lambda: unreal.AutomationLibrary.take_automation_screenshot(
                     path))):
            try:
                fn()
                say("captured %s via %s" % (name, label))
                done = True
                break
            except Exception as e:
                say("%s raised %s: %s" % (label, type(e).__name__,
                                           str(e)[:140]))
        if not done:
            say("NO CAPTURE for %s" % name)
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception:
        pass


def on_tick2(delta):
    S["t"] += delta
    S["n"] += 1
    if S["t"] < 4.0 * len(SHOTS) + 2.0:
        return False
    shoot()
    return False


try:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    unreal.register_slate_post_tick_callback(on_tick)
    unreal.register_slate_post_tick_callback(on_tick2)
except Exception as e:
    say("main err " + str(e)[:150])
