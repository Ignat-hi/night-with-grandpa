"""w218_baseline.py -- a CORRECT camera on the cloak, plus the sheet's position over time.

WHY. The w217 harness aimed the player pawn along a hardcoded yaw and the frame it produced is
empty ground: the pawn stood at the threat's X-420 looking yaw=180 while the threat sat at Z=3662,
so the shot proves nothing. A render that does not contain the subject is not a render gate.

Also records the simulated sheet's box at three times, in the space the engine actually returns it
(component space, named `buf_` since w217), so the receipt can say whether the sheet is already
displaced at t~0.2 s or drifts.

Camera geometry, derived rather than guessed: the mesh's front is -Y in its LOCAL frame, so with
actor yaw `t` the world front is (sin t, -cos t). Front shot = the actor's location plus that vector
times CAM_DIST; back shot = minus it. Both aim with `find_look_at_rotation`, so a wrong yaw cannot
silently point the lens at the horizon again.

Writes _staging/w218_baseline.json and Saved/shots/w218_<tag>_{front,back}.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w218_baseline.json"

CAM_DIST = 430.0
PAWN_Z = 200.0
AIM_Z = 95.0

# (tag, frames_after_settle)
SAMPLES = [("t002", 6), ("t100", 30), ("t300", 90)]

S = {"phase": "boot", "frame": 0, "errors": [], "samples": []}
_st = {"phase": "boot", "n": 0, "idx": 0, "busy": False, "world": None, "threat": None,
       "comp": None, "pawn": None, "pc": None, "t0": None, "f0": 0}


def L(m):
    unreal.log("[w218] " + str(m))


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def front_vector():
    """(sin yaw, -cos yaw): the mesh's -Y front rotated into world space."""
    try:
        yaw = _st["threat"].get_actor_rotation().yaw
    except Exception:
        yaw = 0.0
    t = math.radians(yaw)
    return (math.sin(t), -math.cos(t))


def aim(from_loc, target, pitch_bias=0.0):
    rot = unreal.MathLibrary.find_look_at_rotation(from_loc, target)
    _st["pc"].set_control_rotation(
        unreal.Rotator(roll=0.0, pitch=rot.pitch + pitch_bias, yaw=rot.yaw))


def view(kind):
    """Place the pawn CAM_DIST in front of / behind him and aim at his sternum."""
    origin = _st["threat"].get_actor_location()
    fx, fy = front_vector()
    sign = 1.0 if kind == "front" else -1.0
    loc = unreal.Vector(origin.x + fx * CAM_DIST * sign,
                        origin.y + fy * CAM_DIST * sign, PAWN_Z)
    _st["pawn"].set_actor_location(loc, False, False)
    aim(loc, unreal.Vector(origin.x, origin.y, origin.z + AIM_Z))


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    L("MEASURE %s :: %s" % (tag, text.replace("\n", " | ")))
    return text


def shot(tag, kind):
    png = "%s/w218_%s_%s.png" % (OUT, tag, kind)
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        return png
    except Exception as e:
        S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
        return None


def on_tick(delta):
    # A screenshot pumps the message loop, so this callback re-enters. Without the guard the
    # sampler appends the same sample repeatedly (w217 recorded nine identical "t003" entries).
    if _st["busy"]:
        return
    _st["busy"] = True
    try:
        _tick()
    finally:
        _st["busy"] = False


def _tick():
    S["frame"] += 1

    if _st["phase"] == "boot":
        _st["n"] += 1
        if _st["n"] < 30:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        S["editor_world"] = w.get_name() if w else None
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
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
        except Exception as e:
            S["errors"].append("pause: " + str(e)[:120])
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
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        _st["threat"] = threat
        _st["comp"] = cs[0] if cs else None
        _st["pawn"] = unreal.GameplayStatics.get_player_pawn(world, 0)
        _st["pc"] = unreal.GameplayStatics.get_player_controller(world, 0)
        if None in (_st["comp"], _st["pawn"], _st["pc"]):
            S["errors"].append("missing components")
            _st["phase"] = "failed"
            save()
            return
        for name in ("b_wait_for_parallel_cloth_task", "bWaitForParallelClothTask"):
            try:
                _st["comp"].set_editor_property(name, True)
                break
            except Exception:
                continue
        try:
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(6000.0)
                lights[0].set_inner_cone_angle(42.0)
                lights[0].set_outer_cone_angle(64.0)
                lights[0].set_intensity(9000.0)
        except Exception:
            pass
        S["threat_loc"] = v3(threat.get_actor_location())
        S["threat_yaw"] = float(threat.get_actor_rotation().yaw)
        S["front"] = [round(x, 3) for x in front_vector()]
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 40:
            save()
            return
        _st["phase"] = "sample"
        _st["f0"] = S["frame"]
        save()
        return

    if _st["phase"] == "sample":
        if _st["idx"] >= len(SAMPLES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, frames = SAMPLES[_st["idx"]]
        if S["frame"] - _st["f0"] < frames:
            return
        rec = {"tag": tag, "frames": S["frame"] - _st["f0"],
               "threat_loc": v3(_st["threat"].get_actor_location())}
        rec["span"] = measure(tag)
        view("front")
        rec["front"] = shot(tag, "front")
        view("back")
        rec["back"] = shot(tag, "back")
        S["samples"].append(rec)
        _st["idx"] += 1
        save()
        L("SAMPLE %s at frame +%d" % (tag, rec["frames"]))
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 10:
            save()
            return
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:140])
        _st["phase"] = "done"
        L("DONE samples=%d errors=%d" % (len(S["samples"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
