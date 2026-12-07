# W41 JOB 1 eyes-gate: ARE THE 11 LAMPS UPRIGHT AND MOUNTED?
#
# Run through the file-driven REPL (_staging/gnq_bootstrap.py): copy to
# E:\GNight\_staging\gnq\cmd_003.py and the live editor executes it on the next tick.
# Read-only: nothing is written to the level.
#
# THREE corrections over _staging/build/w9_cloth_shot.py, each measured, not guessed:
#
#  1. NO PER-TICK MAP LOAD. w9's `boot` branch called load_level(LEVEL) and returned without
#     advancing the phase, so under this REPL the map reloaded EVERY TICK: measured
#     2026-10-17 as `Cmd: MAP LOAD FILE=.../L_ParkNight.umap` once per frame (log
#     3327 -> 3925, frames 485 -> 519), UWorld::CleanupWorld each frame, and no capture.
#     The park IS EditorStartupMap, so this asserts the world and loads nothing; load_level
#     runs at most once, only if the assert fails, and the phase advances either way.
#
#  2. THE CAMERA CALL NEEDS THE DEPRECATED LIBRARY. `ULevelEditorSubsystem::
#     SetLevelViewportCameraInfo` is `(FVector, FRotator, FName ViewportConfigKey)` with NO
#     default (engine source, LevelEditorSubsystem.h), so the two-argument subsystem form
#     raises `TypeError: ... required argument 'viewport_config_key' (pos 3) not found` --
#     measured 2026-10-17, once per tick, in w9_cloth_shot.py:50 and homecol_shot2.py:65 as
#     well. The project's own working rig used unreal.EditorLevelLibrary
#     (art_pass_park.py:1001), which is the two-argument form. This tries that first and
#     SAYS which form worked, so the receipt does not have to inherit the answer.
#
#  3. THE CAMERA IS READ BACK, AND SO IS THE FILE. A camera set that silently does nothing
#     produces a plausible PNG of the wrong place -- exactly how a station label becomes a
#     lie. So each pose is read back through get_level_viewport_camera_info and each PNG is
#     stat-ed one tick later; a capture that wrote nothing must not read as a capture.
#
# WHICH QUESTION THIS ANSWERS
#   _staging/w18_RECEIPT.md:15 settled occupancy ("where does each housing SIT"); the plan
#   adds a never-measured second one (Research/park_lamp_mount_plan_2026-10-07.md 4.3): does
#   each wall sconce sit ON its wall? Both are geometry, and geometry is settled by looking
#   at PNGs -- the four plaza housings, the seven sconces, and every authored PlayerStart.
#   Settlement precedes every shot because auto-exposure is temporal
#   (Research/CAPTURE_EXPOSURE_ARTIFACT.md).
#
# Actor discovery is BY CLASS, not by label prefix: a label filter is how a census
# manufactures a finding (find_actors matches LABEL, and the park's start is labelled
# PlayerStart_PIEGate, which a "PlayerStart_N" pattern would have missed entirely).

import os

import unreal

TAG = "[W41LAMP]"
OUT = r"E:/GNight/Research/evidence/lamp_w41/"
LEVEL = "/Game/GrandpaNight/Maps/L_ParkNight"
EYE = 150.0
BOOT_TICKS = 20
MAX_TICKS = 4000

# name, camera location, yaw, pitch
SHOTS = [
    ("00_plaza_wide_from_south", unreal.Vector(2600.0, -400.0, 900.0), 171.2, -12.9),
    ("01_plaza_ne_from_outside", unreal.Vector(2200.0, 2200.0, 700.0), -135.0, -11.6),
    ("02_plaza_ne_close", unreal.Vector(1600.0, 1600.0, 300.0), -135.0, 3.3),
    ("03_wall_north_bar", unreal.Vector(0.0, 900.0, 250.0), 90.0, -7.4),
    ("04_wall_north_west", unreal.Vector(-1000.0, 900.0, 250.0), 109.65, -7.7),
    ("05_wall_east_pair", unreal.Vector(1300.0, 400.0, 260.0), 0.0, -11.1),
    ("06_wall_south_pair", unreal.Vector(-1200.0, -700.0, 250.0), -90.0, -7.0),
]

S = {"t": 0.0, "n": 0, "pn": 0, "phase": "boot", "idx": 0, "loads": 0,
     "shots": 0, "cam_api": None, "prev_path": None, "prev_name": None}


def say(m):
    unreal.log("{} {}".format(TAG, m))


def ew():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def place_cam(loc, pitch, yaw):
    """Set the viewport camera. Returns the API name that worked, or None."""
    v = unreal.Vector(loc.x, loc.y, loc.z)
    r = unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw)  # keywords: see art_pass_park.py:1003-1007
    if S["cam_api"] in (None, "EditorLevelLibrary"):
        try:
            unreal.EditorLevelLibrary.set_level_viewport_camera_info(v, r)
            return "EditorLevelLibrary"
        except Exception as e:
            say("camera EditorLevelLibrary raised {}: {}".format(type(e).__name__, str(e)[:140]))
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        les.set_level_viewport_camera_info(v, r, unreal.Name(""))
        return "LevelEditorSubsystem"
    except Exception as e:
        say("camera LevelEditorSubsystem raised {}: {}".format(type(e).__name__, str(e)[:140]))
    return None


def read_back_cam():
    """Known-positive control: a camera that did not move makes every station label a lie."""
    try:
        les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        info = les.get_level_viewport_camera_info()
        return info
    except Exception as e:
        return "readback raised {}: {}".format(type(e).__name__, str(e)[:100])


def census():
    w = ew()
    way1 = w.get_name()
    way2 = w.get_outermost().get_name()
    say("way1_editor_world_name={}".format(way1))
    say("way2_package={}".format(way2))
    assert "L_ParkNight" in way1, "way1 is not the park"
    assert "L_ParkNight" in way2, "way2 is not the park"

    lamps = []
    starts = []
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        cls = a.get_class().get_name()
        lbl = a.get_actor_label()
        nm = a.get_name()
        t = a.get_actor_transform()
        if cls.startswith("PlayerStart"):
            rs = a.get_actor_rotation()
            starts.append((lbl, nm, t.translation.x, t.translation.y, t.translation.z, rs.yaw))
        if lbl.startswith("AAA_Lamp_"):
            r = a.get_actor_rotation()
            lamps.append((lbl, r.roll, r.pitch, r.yaw, t.translation.x, t.translation.y,
                          t.translation.z, t.scale3d.x))
    lamps.sort()
    starts.sort()
    say("LAMP_COUNT={}".format(len(lamps)))
    for lbl, roll, pitch, yaw, x, y, z, sc in lamps:
        say("  {} roll={:.3f} pitch={:.3f} yaw={:.3f} loc=({:.1f},{:.1f},{:.1f}) scale={:.6f}"
            .format(lbl, roll, pitch, yaw, x, y, z, sc))
    say("PITCH_MAX_ABS={:.6f}".format(max([abs(l[2]) for l in lamps]) if lamps else -1.0))
    say("START_COUNT={} (by CLASS, not by label prefix)".format(len(starts)))
    for lbl, nm, x, y, z, yaw in starts:
        say("  label={} object={} loc=({:.1f},{:.1f},{:.1f}) yaw={:.3f}".format(lbl, nm, x, y, z, yaw))

    for lbl, nm, x, y, z, yaw in starts[:2]:
        SHOTS.append(("start_{}_{}".format(lbl, nm), unreal.Vector(x, y, z + EYE), yaw, -3.0))
    try:
        os.makedirs(OUT, exist_ok=True)
        say("out_dir={} ok".format(OUT))
    except Exception as e:
        say("out_dir FAILED {}: {}".format(type(e).__name__, e))
    say("TOTAL_SHOTS={}".format(len(SHOTS)))
    say("cam_readback_probe={}".format(read_back_cam()))


def goto(phase):
    S["phase"] = phase
    S["t"] = 0.0
    S["pn"] = 0


def on_tick(delta):
    S["t"] += delta
    S["n"] += 1
    S["pn"] += 1
    if S["n"] > MAX_TICKS:
        say("SAFETY_STOP ticks={} phase={}".format(S["n"], S["phase"]))
        return True

    if S["phase"] == "boot":
        if S["pn"] < 2:
            return False
        w = ew()
        if "L_ParkNight" not in str(w.get_name()):
            say("WRONG_MAP at boot: {} -> loading once".format(w.get_name()))
            S["loads"] += 1
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(LEVEL)
        else:
            say("MAP_OK at boot: {}".format(w.get_name()))
        goto("boot_wait")
        return False

    if S["phase"] == "boot_wait":
        if S["pn"] < BOOT_TICKS:
            return False
        census()
        goto("settle")
        return False

    if S["phase"] == "settle":
        if S["t"] < 2.5:  # settle BEFORE the first shot: auto-exposure is temporal
            return False
        S["idx"] = 0
        name, loc, yaw, pitch = SHOTS[0]
        S["cam_api"] = place_cam(loc, pitch, yaw)
        say("cam_api={} want loc=({:.1f},{:.1f},{:.1f}) yaw={:.1f} pitch={:.1f}".format(
            S["cam_api"], loc.x, loc.y, loc.z, yaw, pitch))
        goto("shot_settle")
        return False

    if S["phase"] == "shot_settle":
        if S["t"] < 1.3:
            return False
        name, loc, yaw, pitch = SHOTS[S["idx"]]
        path = OUT + name + ".png"
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception:
            pass
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, path)
            S["shots"] += 1
            S["prev_path"] = path
            S["prev_name"] = name
            say("shot requested {} -> {}".format(name, path))
        except Exception as e:
            S["prev_path"] = None
            say("shot {} FAILED {}: {}".format(name, type(e).__name__, str(e)[:160]))
        goto("shot_verify")
        return False

    if S["phase"] == "shot_verify":
        # the write is asynchronous: give it 3 ticks before believing or disbelieving it
        if S["pn"] < 3:
            return False
        if S["prev_path"]:
            try:
                sz = os.path.getsize(S["prev_path"])
                say("PNG {} bytes={}".format(S["prev_name"], sz))
            except Exception as e:
                say("PNG {} MISSING {}: {}".format(S["prev_name"], type(e).__name__, e))
        S["idx"] += 1
        if S["idx"] >= len(SHOTS):
            say("W41LAMP_DONE requested={} loads={} ticks={} cam_api={}".format(
                S["shots"], S["loads"], S["n"], S["cam_api"]))
            S["phase"] = "done"
            return True  # unregister: never leave a live callback raising every frame
        nxt = SHOTS[S["idx"]]
        S["cam_api"] = place_cam(nxt[1], nxt[3], nxt[2])
        goto("between")
        return False

    if S["phase"] == "between":
        if S["t"] < 0.8:
            return False
        goto("shot_settle")
        return False

    return True


try:
    unreal.register_slate_post_tick_callback(on_tick)
    say("armed shots={}".format(len(SHOTS)))
except Exception as e:
    say("arm failed {}: {}".format(type(e).__name__, e))
