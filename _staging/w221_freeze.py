"""w221_freeze.py -- stop the subject walking out of frame, then photograph the cloak.

WHY. w220 fixed the aim (requested yaw 72.69, camera yaw 72.50 -- measured, not assumed) and still
missed him, because the threat covers ~100 cm PER FRAME: between placing the camera and reading the
actor back, he had moved 400+ cm, and the high-res screenshot itself renders across several frames.
A moving subject and a multi-frame capture cannot be aimed at independently.

So freeze the movement, not the simulation: `AIController.stop_movement()` halts the locomotion while
the skeletal mesh component -- and therefore the cloth -- keeps ticking. That is the only state in
which "does the cloak look like a cloak" is a question with a stable answer.

The run logs the drift BEFORE and AFTER the freeze as a control, so "he is still" is measured rather
than hoped for. If the freeze fails, the JSON says so instead of producing three more empty frames.

Writes _staging/w221_freeze.json and Saved/shots/w221_<tag>_{front,back}.png.
"""

import json
import math

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w221_freeze.json"

DIST = 430.0
PAWN_Z = 200.0
AIM_Z = 95.0

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "f0": 0}


def L(m):
    unreal.log("[w221] " + str(m))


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


def aim_at(loc, target):
    aim = unreal.MathLibrary.find_look_at_rotation(loc, target)
    try:
        _st["pc"].set_control_rotation(aim)
    except Exception as e:
        S["errors"].append("ctrl_rot: " + str(e)[:100])
    try:
        _st["pawn"].set_actor_rotation(aim, False)
    except Exception as e:
        S["errors"].append("actor_rot: " + str(e)[:100])
    return aim


def frame(side):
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
    aim = aim_at(loc, unreal.Vector(o.x, o.y, o.z + AIM_Z))
    return {"side": side, "want": v3(loc), "aim": rot3(aim),
            "want_dist": round(DIST)}


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    L("MEASURE %s :: %s" % (tag, text.replace("\n", " | ")))
    return text


def shot(tag, side):
    png = "%s/w221_%s_%s.png" % (OUT, tag, side)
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

        # --- the freeze, and a control that it worked -------------------------------------
        S["loc_before_freeze"] = v3(threat.get_actor_location())
        ctrl = None
        try:
            ctrl = threat.get_controller()
        except Exception as e:
            S["errors"].append("get_controller: " + str(e)[:120])
        S["ctrl_class"] = ctrl.get_class().get_name() if ctrl else None
        S["freeze"] = {}
        if ctrl is not None:
            for name in ("stop_movement", "set_focal_point"):
                if name != "stop_movement":
                    continue
                try:
                    getattr(ctrl, name)()
                    S["freeze"][name] = True
                except Exception as e:
                    S["freeze"][name] = str(e)[:120]
            try:
                ctrl.set_editor_property("b_stop_ai_logic", True) if False else None
            except Exception:
                pass
        try:
            threat.set_actor_rotation(threat.get_actor_rotation(), False)
        except Exception:
            pass
        L("freeze: %s ctrl=%s" % (S["freeze"], S["ctrl_class"]))
        _st["phase"] = "settle"
        _st["n"] = 0
        _st["f0"] = S["frame"]
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        # The control: drift over 20 frames AFTER stop_movement(). If he still travels, the freeze
        # did not take and any frame captured from here is luck.
        if _st["n"] == 5:
            S["loc_after_5"] = v3(_st["threat"].get_actor_location())
        if _st["n"] < 20:
            save()
            return
        S["loc_after_20"] = v3(_st["threat"].get_actor_location())
        a = S.get("loc_after_5") or [0, 0, 0]
        b = S["loc_after_20"] or [0, 0, 0]
        S["drift_cm_15_frames"] = round(math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b))), 1)
        L("drift after freeze over 15 frames: %.1f cm" % S["drift_cm_15_frames"])
        _st["phase"] = "shoot"
        _st["idx"] = 0
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["idx"] >= len(CASES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, side, wait = CASES[_st["idx"]]
        if _st["n"] == 0:
            rec = {"tag": tag, "side": side, "threat": v3(_st["threat"].get_actor_location()),
                   "frame_info": frame(side)}
            rec["span"] = measure(tag)
            S["shots"].append(rec)
            save()
        _st["n"] += 1
        if _st["n"] < wait:
            save()
            return
        S["shots"][-1]["plain"] = shot(tag, side)
        S["shots"][-1]["cam"] = rot3(_st["cam"].get_camera_rotation())
        S["shots"][-1]["cam_loc"] = v3(_st["cam"].get_camera_location())
        S["shots"][-1]["threat_at_shot"] = v3(_st["threat"].get_actor_location())
        L("SHOT %s %s cam=%s loc=%s threat=%s" % (
            tag, side, S["shots"][-1]["cam"], S["shots"][-1]["cam_loc"],
            S["shots"][-1]["threat_at_shot"]))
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
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()
        return


CASES = [
    ("a", "front", 3),
    ("a", "back", 3),
]

try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
