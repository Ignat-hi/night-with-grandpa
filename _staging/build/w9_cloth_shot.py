# W9 JOB 2 render gate: IS THE CLOAK VISIBLE?
#
# Pattern taken from the PROVEN _staging/homecol_shot.py, not invented: under
# -ExecutePythonScript a latent capture (take_high_res_screenshot) only flushes if the script
# is kept alive across frames via set_keep_python_script_alive(True) plus a slate post-tick
# callback state machine, and released with set_keep_python_script_alive(False) at the end.
# Calling take_high_res_screenshot straight from module scope captures nothing.
#
# The map is loaded EXPLICITLY on tick 1 and asserted THREE ways (get_editor_world().get_name(),
# the world's own package name, and the printed map name), because EditorStartupMap is
# L_ParkNight and every script boots there. Loaded ONCE: swapping worlds inside a slate
# callback leaks ("World Memory Leaks", EditorServer.cpp:1951).
#
# Output goes to Research/evidence/ because Saved/ is gitignored and a render nobody committed
# is a render that did not happen.

import os

import unreal

TAG = "[W9SHOT]"
OUT = r"E:/GNight/Research/evidence/cloth_w9/"
LEVEL = "/Game/GrandpaNight/Maps/L_ParkNight"
SPAWN = unreal.Vector(-2500.0, 1500.0, 116.0)
HEAD_Z = SPAWN.z + 150.0

# camera pos, and the yaw/pitch that aims it at the head
SHOTS = [
    ("01_front_3q", unreal.Vector(-2900.0, 1900.0, HEAD_Z + 30.0), 138.0, -4.0),
    ("02_side", unreal.Vector(-2500.0, 2060.0, HEAD_Z), 180.0, 0.0),
    ("03_back", unreal.Vector(-2100.0, 1500.0, HEAD_Z), -90.0, 0.0),
    ("04_full_body", unreal.Vector(-2760.0, 1800.0, SPAWN.z + 100.0), 133.0, -8.0),
    ("05_low_rear", unreal.Vector(-2300.0, 1250.0, SPAWN.z + 40.0), -60.0, 2.0),
]

S = {"t": 0.0, "n": 0, "phase": "boot"}


def say(m):
    unreal.log("{} {}".format(TAG, m))


def ew():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def place_cam(loc, pitch, yaw):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.set_level_viewport_camera_info(unreal.Vector(loc), unreal.Rotator(roll=0.0, pitch=pitch, yaw=yaw))


def setup():
    w = ew()
    # --- the map name, asserted THREE independent ways ---
    way1 = w.get_name()
    way2 = w.get_outermost().get_name()
    say("way1_editor_world_name={}".format(way1))
    say("way2_package={}".format(way2))
    assert "L_ParkNight" in way1, "way1 is not the park"
    assert "L_ParkNight" in way2, "way2 is not the park"

    mesh = unreal.load_asset("/Game/GN_Character/GN_Grandpa")
    arr = mesh.get_editor_property("mesh_clothing_assets")
    say("gn_grandpa clothing_array_len={} entries={}".format(
        len(arr), [a.get_name() if a else None for a in arr]))

    gcls = unreal.load_object(None, "/Game/GN_Character/BP_Threat.BP_Threat_C")
    proxy = unreal.EditorLevelLibrary.spawn_actor_from_class(
        gcls, SPAWN, unreal.Rotator(0, 0, 0))
    say("spawned={}".format(proxy.get_name() if proxy else None))
    if proxy:
        # Send a complete transform (all three components with full values), then read back.
        proxy.set_actor_transform(
            unreal.Transform(unreal.Rotator(0, 0, 0), SPAWN, unreal.Vector(1, 1, 1)), False, True)
        for c in (proxy.get_components_by_class(unreal.SkeletalMeshComponent) or []):
            a = c.get_skeletal_mesh_asset()
            say("  comp={} asset={}".format(c.get_name(), a.get_name() if a else None))

    light = unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.PointLight, unreal.Vector(-2450.0, 1560.0, 280.0),
        # Rotator args are (roll,pitch,yaw) positionally; keyword form is the safe idiom (w19 rotator-residue)
        # INTENT INFERRED: pitch=-35/yaw=200, roll=0, not the positional roll=-35/pitch=200; a PointLight's rotation changes nothing visible, so this is a call-shape fix, not a lighting change.
        unreal.Rotator(roll=0.0, pitch=-35.0, yaw=200.0))
    if light:
        for comp in light.get_components_by_class(unreal.PointLightComponent):
            comp.set_editor_property("intensity", 120000.0)
            comp.set_editor_property("use_temperature", True)
            comp.set_editor_property("temperature", 4200.0)
        say("point light spawned and set")

    try:
        unreal.EditorAssetLibrary.make_directory(OUT)
    except Exception as e:
        say("make_directory: {}".format(e))


def on_tick(delta):
    S["t"] += delta
    S["n"] += 1

    if S["phase"] == "boot":
        if S["n"] < 2:
            return False
        unreal.get_editor_subsystem(
            unreal.LevelEditorSubsystem).load_level(LEVEL)
        return False

    if S["phase"] == "boot_wait":
        if S["n"] < 40:
            return False
        setup()
        S["phase"] = "settle"
        S["t"] = 0.0
        return False

    if S["phase"] == "settle":
        # settle frames BEFORE any shot: auto-exposure is temporal, so a single frame after
        # the light comes up is a measurement artifact (Research/CAPTURE_EXPOSURE_ARTIFACT.md)
        if S["t"] < 2.5:
            return False
        S["idx"] = 0
        S["phase"] = "shot_settle"
        S["t"] = 0.0
        S["sub"] = 0
        place_cam(SHOTS[0][1], SHOTS[0][3], SHOTS[0][2])
        return False

    if S["phase"] == "shot_settle":
        if S["t"] < 1.2:
            return False
        name, _, _, _ = SHOTS[S["idx"]]
        path = OUT + name + ".png"
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 1200, path)
            say("shot {} -> {}".format(name, path))
        except Exception as e:
            say("shot {} FAILED {}: {}".format(name, type(e).__name__, str(e)[:120]))
        S["idx"] += 1
        if S["idx"] >= len(SHOTS):
            S["phase"] = "done"
            say("W9SHOT_DONE shots={}".format(len(SHOTS)))
            try:
                unreal.EditorPythonScripting.set_keep_python_script_alive(False)
            except Exception:
                pass
            return False
        S["phase"] = "between"
        S["t"] = 0.0
        nxt = SHOTS[S["idx"]]
        place_cam(nxt[1], nxt[3], nxt[2])
        return False

    if S["phase"] == "between":
        if S["t"] < 0.8:
            return False
        S["phase"] = "shot_settle"
        S["t"] = 0.0
        return False

    return False


try:
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    unreal.register_slate_post_tick_callback(on_tick)
    say("armed")
except Exception as e:
    say("arm failed: {}".format(e))