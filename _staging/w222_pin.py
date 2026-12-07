"""w222_pin.py -- hold the subject still by force, then photograph the cloak at two times.

WHY. w221 placed the camera exactly (want == cam_loc, aim yaw applied and read back) and STILL
photographed the wrong spot: `AIController.stop_movement()` is undone on the next tick, because
GNThreat's wander state issues a fresh move every tick -- measured as 846.8 cm of drift over 15
frames while "frozen".

So pin the actor itself, every tick, with `set_actor_location(..., teleport=True)`, and also set the
movement component's MaxWalkSpeed to 0. The AI can keep issuing whatever it likes; the transform it
is fighting over is rewritten before the frame is drawn. Cloth keeps ticking because it lives on the
skeletal mesh component, not on the locomotion.

Two times are captured (about 1 s and 4 s after the pin) because the sheet's first question is
whether the state is settled or still evolving: w220 measured a Z span of 83 cm at t~0.2 s, 108 at
1.3 s and 66 at 4 s, i.e. it swings, and a single frame cannot say which state is the steady one.

Writes _staging/w222_pin.json and Saved/shots/w222_<tag>_{front,back}.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w222_pin.json"

DIST = 430.0
PAWN_Z = 200.0
AIM_Z = 95.0

# (tag, frames_since_pin, side)
CASES = [
    ("s1_front", 30, "front"),
    ("s1_back", 30, "back"),
    ("s4_front", 120, "front"),
    ("s4_back", 120, "back"),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "f0": 0, "pin": None}


def L(m):
    unreal.log("[w222] " + str(m))


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def rot3(r):
    try:
        return [round(r.pitch, 2), round(r.yaw, 2), round(r.roll, 2)]
    except Exception:
        return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def hold():
    """Rewrite the actor's transform every tick. The AI's move requests cannot win."""
    if _st["pin"] is None:
        return
    try:
        _st["threat"].set_actor_location(_st["pin"], False, True)
    except Exception as e:
        S["errors"].append("pin: " + str(e)[:100])


def frame(side):
    hold()
    o = _st["threat"].get_actor_location()
    yaw = float(_st["threat"].get_actor_rotation().yaw)
    t = math.radians(yaw)
    fx, fy = math.sin(t), -math.cos(t)
    sign = 1.0 if side == "front" else -1.0
    loc = unreal.Vector(o.x + fx * DIST * sign, o.y + fy * DIST * sign, PAWN_Z)
    try:
        _st["pawn"].set_actor_location(loc, False, True)
    except Exception as e:
        S["errors"].append("place: " + str(e)[:120])
    aim = unreal.MathLibrary.find_look_at_rotation(loc, unreal.Vector(o.x, o.y, o.z + AIM_Z))
    try:
        _st["pc"].set_control_rotation(aim)
        _st["pawn"].set_actor_rotation(aim, False)
    except Exception as e:
        S["errors"].append("aim: " + str(e)[:120])
    return {"side": side, "want": v3(loc), "aim": rot3(aim)}


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    L("MEASURE %s :: %s" % (tag, text.replace("\n", " | ")))
    return text


def shot(tag, side):
    png = "%s/w222_%s_%s.png" % (OUT, tag, side)
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        return png
    except Exception as e:
        S["errors"].append("shot %s %s: %s" % (tag, side, str(e)[:140]))
        return None


def on_tick(delta):
    if _st["busy"]:
        return
    _st["busy"] = True
    try:
        _tick()
    finally:
        _st["busy"] = False


def _tick():
    S["frame"] += 1
    if _st["phase"] in ("settle", "shoot"):
        hold()

    if _st["phase"] == "boot":
        _st["n"] += 1
        if _st["n"] < 30:
            return
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        _st["phase"] = "find"
        save()
        return

    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception:
            pass
        if world is None:
            save()
            return
        _st["world"] = world
        try:
            unreal.GameplayStatics.set_game_paused(world, False)
        except Exception:
            pass
        threat = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is None:
            S["errors"].append("no threat")
            _st["phase"] = "failed"
            save()
            return
        _st["threat"] = threat
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        _st["comp"] = cs[0] if cs else None
        _st["pawn"] = unreal.GameplayStatics.get_player_pawn(world, 0)
        _st["pc"] = unreal.GameplayStatics.get_player_controller(world, 0)
        _st["cam"] = unreal.GameplayStatics.get_player_camera_manager(world, 0)
        if None in (_st["pawn"], _st["pc"], _st["cam"], _st["comp"]):
            S["errors"].append("missing objects")
            _st["phase"] = "failed"
            save()
            return
        try:
            for name in ("b_wait_for_parallel_cloth_task", "bWaitForParallelClothTask"):
                try:
                    _st["comp"].set_editor_property(name, True)
                    break
                except Exception:
                    continue
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(6000.0)
                lights[0].set_inner_cone_angle(42.0)
                lights[0].set_outer_cone_angle(64.0)
                lights[0].set_intensity(9000.0)
        except Exception as e:
            S["errors"].append("setup: " + str(e)[:140])

        # MaxWalkSpeed 0 is the polite version; the per-tick pin is the one that cannot be argued
        # with. Both, because w221 proved the polite version is undone every tick.
        try:
            cmc = threat.get_character_movement()
            cmc.set_editor_property("max_walk_speed", 0.0)
            S["max_walk_speed"] = float(cmc.get_editor_property("max_walk_speed"))
        except Exception as e:
            S["errors"].append("max_walk_speed: " + str(e)[:140])

        # ---- the two numbers that decide whether a MaxDistance lever can work at all ----------
        # `ClothMaxDistanceScale` is the component-side multiplier that scales every max-distance
        # constraint (ChaosClothingSimulation.cpp:610 -> Cloth->SetMaxDistancesMultiplier), and it
        # defaults to 1.0 (SkeletalMeshComponent.cpp:470). A 0 there makes the whole constraint
        # family inert, which would look exactly like "retuning the budget changed nothing".
        for prop, key in (("cloth_max_distance_scale", "cloth_max_distance_scale"),
                          ("cloth_blend_weight", "cloth_blend_weight"),
                          ("cloth_geometry_scale", "cloth_geometry_scale"),
                          ("b_disable_cloth_simulation", "disable_cloth_sim")):
            try:
                S[key] = _st["comp"].get_editor_property(prop)
            except Exception as e:
                S["errors"].append("%s: %s" % (prop, str(e)[:110]))
        # The cloth sheet's reference bone frame, in COMPONENT space. If the simulated buffer is
        # reference-bone space (not component space), this transform is the only thing that can
        # reconcile its box with the asset's authored 71.25 x 47.23 x 131.29 cm rest box.
        for bone in ("spine_02", "spine_01", "pelvis", "root"):
            try:
                tr = _st["comp"].get_socket_transform(
                    bone, unreal.RelativeTransformSpace.RTS_COMPONENT)
                S["bone_" + bone] = {"loc": v3(tr.translation), "rot": rot3(tr.rotation)}
            except Exception as e:
                S["errors"].append("bone %s: %s" % (bone, str(e)[:110]))

        _st["pin"] = threat.get_actor_location()
        S["pin"] = v3(_st["pin"])
        S["yaw"] = float(threat.get_actor_rotation().yaw)
        L("pinned at %s yaw=%.1f" % (S["pin"], S["yaw"]))
        _st["phase"] = "settle"
        _st["n"] = 0
        _st["f0"] = S["frame"]
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] == 10:
            S["loc_after_10"] = v3(_st["threat"].get_actor_location())
        if _st["n"] < 20:
            save()
            return
        S["loc_after_20"] = v3(_st["threat"].get_actor_location())
        a = S.get("loc_after_10") or [0, 0, 0]
        b = S["loc_after_20"] or [0, 0, 0]
        S["drift_cm_10_frames"] = round(math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))), 1)
        L("drift under pin over 10 frames: %.1f cm" % S["drift_cm_10_frames"])
        _st["phase"] = "shoot"
        _st["idx"] = 0
        _st["n"] = 0
        _st["f0"] = S["frame"]
        save()
        return

    if _st["phase"] == "shoot":
        if _st["idx"] >= len(CASES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, at, side = CASES[_st["idx"]]
        if S["frame"] - _st["f0"] < at:
            return
        rec = {"tag": tag, "at_frames": S["frame"] - _st["f0"], "side": side,
               "threat": v3(_st["threat"].get_actor_location())}
        rec["frame_info"] = frame(side)
        rec["span"] = measure(tag)
        rec["png"] = shot(tag, side)
        rec["cam"] = rot3(_st["cam"].get_camera_rotation())
        rec["cam_loc"] = v3(_st["cam"].get_camera_location())
        S["shots"].append(rec)
        L("SHOT %s cam=%s loc=%s" % (tag, rec["cam"], rec["cam_loc"]))
        _st["idx"] += 1
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 10:
            save()
            return
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception:
            pass
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
