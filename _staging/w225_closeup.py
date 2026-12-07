"""w225_closeup.py -- the same cloak, photographed close enough to judge, in two states.

WHY A NEW HARNESS. w222's frames are taken from 430 cm in an unlit park at night, and at that
distance a 190 cm character is a chrome smudge: the last three verdicts had to be argued from a
silhouette. The question on the table is narrower than "does the cloak look good" -- it is
"does the sheet's ANIMATION match the cape, or does the dynamic motion drag it away?" -- and that
is answered by two frames from the same camera:

  A. `cloth_blend_weight = 0` -> pure skinning. This is the cape the mesh itself draws, i.e. the
     ground truth the simulation has to agree with.
  B. `cloth_blend_weight = 1` -> pure simulation. The asset is currently pinned fully kinematic
     (MaxDistance 0..0, w224), so the sheet sits EXACTLY on its animated positions with no
     secondary motion at all.

If A and B agree, the sheet's skinning is right and everything that ever went wrong is the dynamic
part. If B is displaced from A, the sheet is bound to something other than the cape and no
constraint tuning can fix it -- the skinning is the defect.

Writes _staging/w225_closeup.json and Saved/shots/w225_<tag>.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w225_closeup.json"

DIST = 300.0
AIM_Z = 10.0
FOV = 60.0

# (tag, frames_since_pin, side, cloth_blend_weight)
CASES = [
    ("a_skinned_front", 20, "front", 0.0),
    ("a_skinned_34", 30, "34", 0.0),
    ("b_cloth_front", 40, "front", 1.0),
    ("b_cloth_34", 50, "34", 1.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "f0": 0, "pin": None, "blend": None}


def L(m):
    unreal.log("[w225] " + str(m))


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
    if _st["pin"] is None:
        return
    try:
        _st["threat"].set_actor_location(_st["pin"], False, True)
    except Exception as e:
        S["errors"].append("pin: " + str(e)[:100])


def set_blend(w):
    """The deform pass reads ClothBlendWeight per frame (SkeletalMeshComponentPhysics.cpp:2636)."""
    if _st["blend"] == w:
        return
    try:
        _st["comp"].set_editor_property("cloth_blend_weight", float(w))
        _st["blend"] = w
        S["blend_readback"] = float(_st["comp"].get_editor_property("cloth_blend_weight"))
        L("blend -> %.1f (read back %.1f)" % (w, S["blend_readback"]))
    except Exception as e:
        S["errors"].append("blend %s: %s" % (w, str(e)[:120]))


def frame(side):
    hold()
    o = _st["threat"].get_actor_location()
    yaw = float(_st["threat"].get_actor_rotation().yaw)
    t = math.radians(yaw)
    fx, fy = math.sin(t), -math.cos(t)
    ang = {"front": 0.0, "34": 34.0, "back": 180.0}[side]
    a = t + math.radians(ang)
    dx, dy = math.sin(a), -math.cos(a)
    loc = unreal.Vector(o.x + dx * DIST, o.y + dy * DIST, o.z + 20.0)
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
    png = "%s/w225_%s.png" % (OUT, tag)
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
            _st["comp"].set_editor_property("b_wait_for_parallel_cloth_task", True)
        except Exception as e:
            S["errors"].append("wait_cloth: " + str(e)[:120])
        try:
            _st["cam"].set_fov(FOV)
            S["fov"] = float(_st["cam"].get_fov())
        except Exception as e:
            S["errors"].append("fov: " + str(e)[:120])
        try:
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

        _st["pin"] = threat.get_actor_location()
        S["pin"] = v3(_st["pin"])
        S["yaw"] = float(threat.get_actor_rotation().yaw)
        S["cloth_max_distance_scale"] = float(_st["comp"].get_editor_property(
            "cloth_max_distance_scale"))
        L("pinned at %s yaw=%.1f fov=%s" % (S["pin"], S["yaw"], S.get("fov")))
        _st["phase"] = "settle"
        _st["n"] = 0
        _st["f0"] = S["frame"]
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 20:
            save()
            return
        _st["phase"] = "shoot"
        _st["idx"] = 0
        _st["f0"] = S["frame"]
        save()
        return

    if _st["phase"] == "shoot":
        if _st["idx"] >= len(CASES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, at, side, blend = CASES[_st["idx"]]
        if S["frame"] - _st["f0"] < at:
            return
        set_blend(blend)
        rec = {"tag": tag, "at_frames": S["frame"] - _st["f0"], "side": side,
               "blend": blend, "threat": v3(_st["threat"].get_actor_location())}
        rec["frame_info"] = frame(side)
        rec["span"] = measure(tag)
        rec["png"] = shot(tag, side)
        rec["cam_loc"] = v3(_st["cam"].get_camera_location())
        S["shots"].append(rec)
        L("SHOT %s cam=%s" % (tag, rec["cam_loc"]))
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
