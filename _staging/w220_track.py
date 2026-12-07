"""w220_track.py -- keep the lens ON him while the cloth moves, and read the aim back.

WHY. w219 proved the teleport sticks (pawn read back at exactly the requested location, camera one
frame behind it) and simultaneously explained the empty frames: the threat walks ~17 cm per frame,
so a camera placed once per sample is metres off-axis by the time the shutter opens. It also showed
my own instrument was blind -- `v3()` formats a Vector and silently returns None for a Rotator, so
both `pc.get_control_rotation()` and `find_look_at_rotation()` came back "null" in w219 and neither
the aim nor its absence was measurable.

This harness therefore:

  * re-places and re-aims the pawn EVERY TICK while sampling (the subject moves, so the camera must);
  * sets BOTH `set_control_rotation` and the actor's own rotation, because a first-person pawn's view
    is only guaranteed to follow the controller if `bUseControllerRotationYaw` holds, and one of the
    two always wins;
  * reports `rot3()` (pitch/yaw/roll) for the requested aim, the controller's rotation and the
    camera manager's own rotation, so "aimed at him" is a printed number, not an assumption;
  * samples the simulated sheet's box in the same tick as the shot.

Front/back are both captured per sample: front = +430 cm along the mesh's -Y front, back = -430.
Writes _staging/w220_track.json and Saved/shots/w220_<tag>_{front,back}.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w220_track.json"

DIST = 430.0
PAWN_Z = 200.0
AIM_Z = 95.0
SAMPLES = [("t002", 6), ("t100", 40), ("t300", 120)]

S = {"phase": "boot", "frame": 0, "errors": [], "samples": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "f0": 0, "side": "front"}


def L(m):
    unreal.log("[w220] " + str(m))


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


def front_vector():
    yaw = float(_st["threat"].get_actor_rotation().yaw)
    t = math.radians(yaw)
    return (math.sin(t), -math.cos(t)), yaw


def track(side):
    """Put the pawn `DIST` in front of (or behind) him and aim at his chest. Every tick."""
    o = _st["threat"].get_actor_location()
    (fx, fy), _yaw = front_vector()
    sign = 1.0 if side == "front" else -1.0
    loc = unreal.Vector(o.x + fx * DIST * sign, o.y + fy * DIST * sign, PAWN_Z)
    out = {"wanted": v3(loc), "side": side}
    try:
        _st["pawn"].set_actor_location(loc, False, True)
    except Exception as e:
        out["place_err"] = str(e)[:120]
    target = unreal.Vector(o.x, o.y, o.z + AIM_Z)
    try:
        aim = unreal.MathLibrary.find_look_at_rotation(loc, target)
        out["aim"] = rot3(aim)
        # Both, on purpose: the controller rotation is what a first-person camera normally
        # follows, and the actor rotation is what it falls back to. Setting one and assuming the
        # other is exactly how w218 ended up photographing the horizon.
        try:
            _st["pc"].set_control_rotation(aim)
        except Exception as e:
            out["ctrl_err"] = str(e)[:100]
        try:
            _st["pawn"].set_actor_rotation(aim, False)
        except Exception as e:
            out["actor_err"] = str(e)[:100]
    except Exception as e:
        out["aim_err"] = str(e)[:140]
    return out


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    L("MEASURE %s :: %s" % (tag, text.replace("\n", " | ")))
    return text


def shot(tag, side):
    png = "%s/w220_%s_%s.png" % (OUT, tag, side)
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        return png
    except Exception as e:
        S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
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
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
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
            S["pawn_lights"] = len(lights)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(6000.0)
                lights[0].set_inner_cone_angle(42.0)
                lights[0].set_outer_cone_angle(64.0)
                lights[0].set_intensity(9000.0)
        except Exception as e:
            S["errors"].append("setup: " + str(e)[:140])
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 25:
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
            track("front")          # keep the camera on him while we wait
            return
        rec = {"tag": tag, "frames": S["frame"] - _st["f0"],
               "threat_loc": v3(_st["threat"].get_actor_location())}
        rec["span"] = measure(tag)
        rec["front"] = track("front")
        rec["front"]["png"] = shot(tag, "front")
        rec["front"]["cam"] = rot3(_st["cam"].get_camera_rotation())
        rec["back"] = track("back")
        rec["back"]["png"] = shot(tag, "back")
        rec["back"]["cam"] = rot3(_st["cam"].get_camera_rotation())
        try:
            rec["threat_now"] = v3(_st["threat"].get_actor_location())
            rec["pawn_now"] = v3(_st["pawn"].get_actor_location())
            rec["cam_now"] = v3(_st["cam"].get_camera_location())
        except Exception:
            pass
        S["samples"].append(rec)
        _st["idx"] += 1
        save()
        L("SAMPLE %s frames=%d front_aim=%s cam=%s" % (tag, rec["frames"],
                                                      rec["front"]["aim"], rec["front"]["cam"]))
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
