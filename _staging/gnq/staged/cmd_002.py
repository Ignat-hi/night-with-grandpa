# W41 JOB 1 eyes-gate: ARE THE 11 LAMPS UPRIGHT AND MOUNTED?
#
# Run through the file-driven REPL (_staging/gnq_bootstrap.py): copy this file to
# E:\GNight\_staging\gnq\cmd_002.py and the live editor executes it on the next tick.
# No relaunch, and nothing is written to the level -- the capture path is read-only.
#
# Pattern from _staging/build/w9_cloth_shot.py, with ONE correction that matters:
# its `boot` branch called load_level(LEVEL) and returned WITHOUT advancing the phase, so
# under this REPL it reloaded the map on EVERY TICK. Measured 2026-10-17: that produced
# `Cmd: MAP LOAD FILE=.../L_ParkNight.umap` once per frame (log lines 3327 -> 3925,
# frames 485 -> 519, ~0.33 s apart), UWorld::CleanupWorld every frame, and no capture --
# the camera could never settle. The park is EditorStartupMap, so the correct move is to
# ASSERT the loaded world and load nothing; load_level runs at most ONCE, only if the
# assert fails, and the phase counter advances either way. Every phase uses its own
# counter (`pn`) instead of a shared total, so no phase can silently re-fire.
#
# WHICH QUESTION THIS ANSWERS
#   _staging/w18_RECEIPT.md:15 settled occupancy ("where does each housing SIT"), and the
#   plan adds a second, never-measured one (Research/park_lamp_mount_plan_2026-10-07.md 4.3):
#   does each wall sconce sit ON its wall? Both are geometry, so both are settled by looking
#   at PNGs. The four plaza housings, the seven sconces and the two authored PlayerStarts are
#   captured, and settlement precedes every shot because auto-exposure is temporal
#   (Research/CAPTURE_EXPOSURE_ARTIFACT.md).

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

S = {"t": 0.0, "n": 0, "pn": 0, "phase": "boot", "idx": 0, "loads": 0, "shots": 0}


def say(m):
    unreal.log("{} {}".format(TAG, m))


def ew():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def place_cam(loc, pitch, yaw):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.set_level_viewport_camera_info(
        unreal.Vector(loc.x, loc.y, loc.z),
        unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def census():
    w = ew()
    # --- the map name, asserted THREE independent ways ---
    way1 = w.get_name()
    way2 = w.get_outermost().get_name()
    say("way1_editor_world_name={}".format(way1))
    say("way2_package={}".format(way2))
    assert "L_ParkNight" in way1, "way1 is not the park"
    assert "L_ParkNight" in way2, "way2 is not the park"

    lamps = []
    starts = []
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        lbl = a.get_actor_label()
        if lbl.startswith("AAA_Lamp_"):
            r = a.get_actor_rotation()
            t = a.get_actor_transform()
            lamps.append((lbl, r.roll, r.pitch, r.yaw, t.translation.x, t.translation.y,
                          t.translation.z, t.scale3d.x))
        elif lbl.startswith("PlayerStart"):
            t = a.get_actor_transform()
            rs = a.get_actor_rotation()
            starts.append((lbl, t.translation.x, t.translation.y, t.translation.z, rs.yaw))
    lamps.sort()
    starts.sort()
    say("LAMP_COUNT={}".format(len(lamps)))
    for lbl, roll, pitch, yaw, x, y, z, sc in lamps:
        say("  {} roll={:.3f} pitch={:.3f} yaw={:.3f} loc=({:.1f},{:.1f},{:.1f}) scale={:.6f}"
            .format(lbl, roll, pitch, yaw, x, y, z, sc))
    say("PITCH_MAX_ABS={:.6f}".format(max([abs(l[2]) for l in lamps]) if lamps else -1.0))
    say("START_COUNT={}".format(len(starts)))
    for lbl, x, y, z, yaw in starts:
        say("  {} loc=({:.1f},{:.1f},{:.1f}) yaw={:.3f}".format(lbl, x, y, z, yaw))

    # the two authored starts, from eye height: backlog item 1 asks for a verdict "from
    # PlayerStart_1", and the operative pick measured in W18/W21 is PlayerStart_0
    for lbl, x, y, z, yaw in starts[:2]:
        SHOTS.append(("start_{}".format(lbl), unreal.Vector(x, y, z + EYE), yaw, -3.0))
    try:
        os.makedirs(OUT, exist_ok=True)
        say("out_dir={} ok".format(OUT))
    except Exception as e:
        say("out_dir FAILED {}: {}".format(type(e).__name__, e))
    say("TOTAL_SHOTS={}".format(len(SHOTS)))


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
        name = w.get_name()
        if "L_ParkNight" not in str(name) or "L_ParkNight" not in str(w.get_outermost().get_name()):
            say("WRONG_MAP at boot: {} -> loading once".format(name))
            S["loads"] += 1
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(LEVEL)
        else:
            say("MAP_OK at boot: {}".format(name))
        # advance EITHER WAY -- this is the correction over w9_cloth_shot.py:99-104
        goto("boot_wait")
        return False

    if S["phase"] == "boot_wait":
        if S["pn"] < BOOT_TICKS:
            return False
        census()
        goto("settle")
        return False

    if S["phase"] == "settle":
        # settle BEFORE the first shot: auto-exposure is temporal
        if S["t"] < 2.5:
            return False
        S["idx"] = 0
        place_cam(SHOTS[0][1], SHOTS[0][3], SHOTS[0][2])
        goto("shot_settle")
        return False

    if S["phase"] == "shot_settle":
        if S["t"] < 1.3:
            return False
        name, _, _, _ = SHOTS[S["idx"]]
        path = OUT + name + ".png"
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, path)
            S["shots"] += 1
            say("shot {} -> {}".format(name, path))
        except Exception as e:
            say("shot {} FAILED {}: {}".format(name, type(e).__name__, str(e)[:160]))
        S["idx"] += 1
        if S["idx"] >= len(SHOTS):
            say("W41LAMP_DONE shots={} loads={} ticks={}".format(
                S["shots"], S["loads"], S["n"]))
            S["phase"] = "done"
            return True  # unregister: never leave a live callback behind
        nxt = SHOTS[S["idx"]]
        place_cam(nxt[1], nxt[3], nxt[2])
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
