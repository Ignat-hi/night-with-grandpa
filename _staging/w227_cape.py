"""w227_cape.py -- the cloak, close up, in a settled frame. Replaces w225's lagged harness.

WHY A NEW HARNESS AND NOT w225. w225 requested the camera placement and the screenshot in the
SAME tick, and `take_high_res_screenshot` renders across several frames, so every frame showed the
PREVIOUS placement: `a_skinned_front` came out as the editor default camera and each later tag was
one case behind. That is why the first pass had to be read with an offset applied by hand, which is
exactly the kind of instrument whose readings cannot be trusted twice.

WHAT THIS DOES DIFFERENTLY. Each case is a three-step sequence with the state HELD between steps:

    place  -> set cloth_blend_weight, place the camera, aim it
    wait   -> 10 frames with the pin re-applied every tick, cloth sim running
    shot   -> measure + take_high_res_screenshot, with NOTHING moved in this tick
    gap    -> 6 frames before the next placement

So the frame that is captured was rendered from a placement that had already been on screen for ten
frames. The recorded `cam_loc` is therefore the camera that took the picture, and `want`/`aim` are
kept so a reader can check it rather than trust it.

SIX FRAMES: front / 34 / side, at `cloth_blend_weight` 0 (pure skinning -- the ground truth the
simulation has to agree with) and 1 (pure simulation). The question is not "is the cloth pretty",
it is "does the simulated sheet produce the same cloak as the mesh, or does it add geometry that is
not on the body" -- and that question is answered by comparing the same three angles across the
pair.

Writes _staging/w227_cape.json and Saved/shots/w227_<tag>.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w227_cape.json"

DIST = 320.0
AIM_Z = 95.0     # centre of mass of a 189 cm figure, so the frame holds head AND hem
CAM_Z = 120.0

# (tag, side, cloth_blend_weight)
CASES = [
    ("a_front", "front", 0.0),
    ("a_34", "34", 0.0),
    ("a_side", "side", 0.0),
    ("b_front", "front", 1.0),
    ("b_34", "34", 1.0),
    ("b_side", "side", 1.0),
]

WAIT_FRAMES = 10
GAP_FRAMES = 6

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "step": "place", "pin": None,
       "blend": None, "gap": 0}


def L(m):
    unreal.log("[w227] " + str(m))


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


def hold():
    if _st["pin"] is None:
        return
    try:
        _st["threat"].set_actor_location(_st["pin"], False, True)
    except Exception as e:
        S["errors"].append("pin: " + str(e)[:100])


def set_blend(w):
    if _st["blend"] == w:
        return
    try:
        _st["comp"].set_editor_property("cloth_blend_weight", float(w))
        _st["blend"] = w
        S.setdefault("blend_readback", {})[str(w)] = float(
            _st["comp"].get_editor_property("cloth_blend_weight"))
        L("blend -> %.1f (read back %s)" % (w, S["blend_readback"][str(w)]))
    except Exception as e:
        S["errors"].append("blend %s: %s" % (w, str(e)[:120]))


def place(side):
    hold()
    o = _st["threat"].get_actor_location()
    yaw = float(_st["threat"].get_actor_rotation().yaw)
    t = math.radians(yaw)
    ang = {"front": 0.0, "34": 34.0, "side": 90.0, "back": 180.0}[side]
    a = t + math.radians(ang)
    dx, dy = math.sin(a), -math.cos(a)
    loc = unreal.Vector(o.x + dx * DIST, o.y + dy * DIST, o.z + CAM_Z)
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
    return {"side": side, "want": v3(loc), "aim": [round(aim.pitch, 2), round(aim.yaw, 2),
                                                   round(aim.roll, 2)]}


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    keep = [ln for ln in text.split("\n") if "buf_" in ln or "count=" in ln]
    keep = [ln for ln in keep if "asset[2]" in ln] or keep[:2]
    L("MEASURE %s :: %s" % (tag, " | ".join(keep)[:600]))
    return " | ".join(keep)[:1200]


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
        # Light: the park at night is unlit at this distance, and an unlit frame cannot be judged.
        try:
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(8000.0)
                lights[0].set_inner_cone_angle(48.0)
                lights[0].set_outer_cone_angle(70.0)
                lights[0].set_intensity(12000.0)
        except Exception as e:
            S["errors"].append("light: " + str(e)[:140])

        _st["pin"] = threat.get_actor_location()
        S["pin"] = v3(_st["pin"])
        S["yaw"] = float(threat.get_actor_rotation().yaw)
        _st["phase"] = "settle"
        _st["n"] = 0
        L("pinned at %s yaw=%.1f" % (S["pin"], S["yaw"]))
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 20:
            save()
            return
        _st["phase"] = "shoot"
        _st["idx"] = 0
        _st["step"] = "place"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["idx"] >= len(CASES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, side, blend = CASES[_st["idx"]]
        rec = None
        if S["shots"] and S["shots"][-1]["tag"] == tag:
            rec = S["shots"][-1]

        if _st["step"] == "gap":
            _st["n"] += 1
            if _st["n"] < GAP_FRAMES:
                return
            _st["step"] = "place"
            _st["n"] = 0
            _st["idx"] += 1
            save()
            return

        if _st["step"] == "place":
            set_blend(blend)
            _st["rec"] = {"tag": tag, "side": side, "blend": blend, "frame": S["frame"]}
            _st["rec"]["place"] = place(side)
            _st["step"] = "wait"
            _st["n"] = 0
            save()
            return

        if _st["step"] == "wait":
            _st["n"] += 1
            if _st["n"] < WAIT_FRAMES:
                save()
                return
            _st["step"] = "shot"
            save()
            return

        if _st["step"] == "shot":
            rec = _st["rec"]
            if not rec.get("png"):
                # Nothing moves in this tick: the frame about to be captured is the one that has
                # been on screen for WAIT_FRAMES frames with this placement and this blend.
                rec["cam_loc"] = v3(_st["cam"].get_camera_location())
                png = "%s/w227_%s.png" % (OUT, tag)
                try:
                    unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                    rec["png"] = png
                except Exception as e:
                    S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
                rec["span"] = measure(tag)
                S["shots"].append(rec)
                L("SHOT %s blend=%.0f cam=%s" % (tag, blend, rec["cam_loc"]))
            _st["step"] = "gap"
            _st["n"] = 0
            save()
            return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 12:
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
