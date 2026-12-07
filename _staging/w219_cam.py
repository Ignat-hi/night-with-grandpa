"""w219_cam.py -- WHERE IS THE CAMERA, REALLY? A diagnostics run, not a render gate.

WHY. Two environments in a row produced frames of empty park ground (w217 az 0 looking away;
w218 front/back both empty). The scene is provably there -- `MeasureClothSimulation` finds the
component at the actor's own location -- so the defect is in the camera placement, and the only way
to stop guessing is to read back every stage of it:

    pawn.get_actor_location()      did the teleport STICK, or did the CharacterMovementComponent
                                   snap the capsule back on the next move tick?
    pc.get_control_rotation()      did the rotation stick, or is it input-driven and reverted?
    camera_manager.get_camera_location()/rotation()   where the render actually looks from.
    distance(pawn, threat) + the threat's screen position: the number that says whether he can be
                                   in frame at all.

Placement uses sweep=False, teleport=True this time. w198/w199 passed teleport=False, which leaves
the movement component's own copy of the transform stale -- a known way to have the pawn reverted.

Writes _staging/w219_cam.json and Saved/shots/w219_<tag>.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w219_cam.json"

S = {"phase": "boot", "frame": 0, "errors": [], "steps": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0}


def L(m):
    unreal.log("[w219] " + str(m))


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


def where():
    out = {}
    try:
        out["pawn"] = v3(_st["pawn"].get_actor_location())
    except Exception as e:
        out["pawn_err"] = str(e)[:120]
    try:
        out["rotate"] = v3(_st["pc"].get_control_rotation())
    except Exception as e:
        out["rotate_err"] = str(e)[:120]
    try:
        out["cam_loc"] = v3(_st["cam"].get_camera_location())
        out["cam_rot"] = v3(_st["cam"].get_camera_rotation())
    except Exception as e:
        out["cam_err"] = str(e)[:160]
    try:
        t = _st["threat"].get_actor_location()
        d = _st["pawn"].get_actor_location()
        out["dist_pawn_to_threat"] = [round(d.x - t.x, 1), round(d.y - t.y, 1), round(d.z - t.z, 1)]
    except Exception:
        pass
    try:
        out["threat"] = v3(_st["threat"].get_actor_location())
        out["view_target"] = _st["pc"].get_view_target() and \
            _st["pc"].get_view_target().get_name()
    except Exception:
        pass
    return out


def place(yaw_deg, dist, z=200.0):
    """Place the pawn `dist` in front of the actor along the mesh's -Y front, then aim back."""
    o = _st["threat"].get_actor_location()
    t = math.radians(yaw_deg)
    fx, fy = math.sin(t), -math.cos(t)
    loc = unreal.Vector(o.x + fx * dist, o.y + fy * dist, z)
    moved = None
    for kwargs in ({"sweep": False, "teleport": True},):
        try:
            _st["pawn"].set_actor_location(loc, **kwargs)
            moved = "set_actor_location teleport=True"
        except Exception as e:
            moved = "err:" + str(e)[:100]
    aim = unreal.MathLibrary.find_look_at_rotation(loc, unreal.Vector(o.x, o.y, o.z + 95.0))
    try:
        _st["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=aim.pitch, yaw=aim.yaw))
    except Exception as e:
        S["errors"].append("set_control_rotation: " + str(e)[:140])
    return {"moved": moved, "wanted": v3(loc), "aim": v3(aim)}


def shot(tag):
    png = "%s/w219_%s.png" % (OUT, tag)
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
        S["pawn_class"] = _st["pawn"].get_class().get_name() if _st["pawn"] else None
        S["pc_class"] = _st["pc"].get_class().get_name() if _st["pc"] else None
        S["cam_class"] = _st["cam"].get_class().get_name() if _st["cam"] else None
        if None in (_st["pawn"], _st["pc"], _st["cam"]):
            S["errors"].append("missing player objects")
            _st["phase"] = "failed"
            save()
            return
        try:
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
            S["errors"].append("lights: " + str(e)[:140])
        S["before_place"] = where()
        S["threat_yaw"] = float(threat.get_actor_rotation().yaw)
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 25:
            save()
            return
        _st["phase"] = "steps"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "steps":
        if _st["idx"] >= len(CASES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, frames = CASES[_st["idx"]]
        if _st["n"] == 0:
            S["steps"].append({"tag": tag, "place": place(S["threat_yaw"], DIST[tag]),
                               "after_place": where()})
            save()
        _st["n"] += 1
        if _st["n"] < frames:
            save()
            return
        S["steps"][-1]["after_wait"] = where()
        S["steps"][-1]["png"] = shot(tag)
        L("CASE %s :: %s" % (tag, json.dumps(S["steps"][-1]["after_wait"], default=str)))
        _st["idx"] += 1
        _st["n"] = 0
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
        L("DONE errors=%d" % len(S["errors"]))
        save()
        return


CASES = [("front", 6), ("back", 20)]
DIST = {"front": 430.0, "back": -430.0}

try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
