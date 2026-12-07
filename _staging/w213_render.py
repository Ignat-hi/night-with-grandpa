"""w213_render.py -- is the cloak DIVERGING, or has it CONVERGED to a bad shape?

WHY THIS FRAME SERIES AND NOT ANOTHER KNOB. The asset is now measured clean from every angle
(w212): rest geometry 71.25 x 47.23 x 131.29 cm, render group identical, reference bone
`spine_02`, 0 empty skin weights, 16 distinct bones with weight sums of exactly 1.0,
2126 kinematic / 3027 dynamic, and every dynamic vertex tethered (3.25..103.52 cm). Nothing in
the asset is wrong, and every component-level lever around it is measured inert.

Two mechanisms remain and they are distinguished by TIME, not by another property:

    GROWING        velocities are being injected every frame -> solver divergence. The lever is
                   then the solver (sub-steps, damping, iterations, stiffness), not the data.
    STATIC/blades  the sheet reached a fixed wrong shape on the first frames and stays there
                   -> the animated reference or the bind mapping, not the integrator.

So: one sim-ON series at increasing delays after the first simulated frames (0.3 s, 1 s, 3 s,
8 s), plus the sim-OFF reference that has always been clean (w199/w210). Same actor, same
camera, same lighting as w210 so the frames are comparable.

Writes Saved/shots/w213_*.png and _staging/w213_render.json.
"""

import unreal
import json
import time

REPORT = r"E:/GNight/_staging/w213_render.json"
OUT = r"E:/GNight/Saved/shots"
PAWN_Z = 101.28
CAM_BACK = 620.0

S = {"phase": "boot", "frame": 0, "errors": [], "steps": [], "notes": []}
_st = {"phase": "boot", "n": 0, "wait": 0, "step": 0, "busy": False, "world": None,
       "threat": None, "comp": None, "pawn": None, "pc": None, "t0": None}


def L(m):
    unreal.log("[w213] " + str(m))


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


def actor_extent():
    try:
        origin, extent = _st["threat"].get_actor_bounds(False, False)
        return {"origin": v3(origin), "extent": v3(extent),
                "max_cm": round(max(extent.x, extent.y, extent.z), 1)}
    except Exception as e:
        S["errors"].append("actor_bounds: " + str(e)[:140])
        return None


def set_sim(disabled):
    for name in ("disable_cloth_simulation", "bDisableClothSimulation"):
        try:
            _st["comp"].set_editor_property(name, bool(disabled))
            return name
        except Exception:
            continue
    return None


def read_sim():
    try:
        return bool(_st["comp"].get_editor_property("disable_cloth_simulation"))
    except Exception:
        return None


def place_camera(origin):
    _st["pawn"].set_actor_location(
        unreal.Vector(origin[0] + CAM_BACK, origin[1], PAWN_Z), False, False)
    _st["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-7.0, yaw=180.0))


# (tag, sim_disabled, frames_to_wait_before_the_shot). The first four are ONE sim-ON run sampled
# four times; the fifth is the reference frame that has always been clean.
PLAN = [("on_030s", False, 18),
        ("on_100s", False, 42),
        ("on_300s", False, 120),
        ("on_800s", False, 300),
        ("off_ref", True, 30)]


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
        S["editor_world"] = w.get_name() if w else None
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        _st["t0"] = time.time()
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
        _st.update({"threat": threat, "comp": cs[0] if cs else None,
                    "pawn": unreal.GameplayStatics.get_player_pawn(world, 0),
                    "pc": unreal.GameplayStatics.get_player_controller(world, 0)})
        if None in (_st["comp"], _st["pawn"], _st["pc"]):
            S["errors"].append("missing components")
            _st["phase"] = "failed"
            save()
            return
        try:
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lights[0].set_mobility(unreal.ComponentMobility.MOVABLE)
                lights[0].set_visibility(True)
                lights[0].set_attenuation_radius(7000.0)
                lights[0].set_inner_cone_angle(40.0)
                lights[0].set_outer_cone_angle(62.0)
                lights[0].set_intensity(6000.0)
        except Exception:
            pass
        _st["phase"] = "settle"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 40:
            save()
            return
        S["sim_flag_read_initial"] = read_sim()
        L("sim flag initial = %s" % S["sim_flag_read_initial"])
        _st["phase"] = "run"
        _st["step"] = 0
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "run":
        if _st["step"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, disable, frames = PLAN[_st["step"]]
        place_camera(v3(_st["threat"].get_actor_location()))
        applied = set_sim(disable)
        _st["wait"] += 1
        if _st["wait"] < frames:
            save()
            return
        if _st["busy"]:
            return
        png = "%s/w213_%s.png" % (OUT, tag)
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            rec = {"tag": tag, "png": png, "sim_disabled_requested": disable,
                   "sim_flag_applied_via": applied, "sim_flag_read_back": read_sim(),
                   "frames_waited": frames, "elapsed_s": round(time.time() - _st["t0"], 2),
                   "bounds": actor_extent()}
            S["steps"].append(rec)
            L("STEP %-8s sim_off=%s read=%s waited=%d t=%.2fs bounds_max=%s"
              % (tag, disable, rec["sim_flag_read_back"], frames, rec["elapsed_s"],
                 (rec["bounds"] or {}).get("max_cm")))
        except Exception as e:
            S["errors"].append("step " + tag + ": " + str(e)[:140])
        _st["busy"] = False
        _st["step"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 20:
            save()
            return
        try:
            set_sim(False)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:140])
        _st["phase"] = "done"
        L("DONE steps=%d errors=%d" % (len(S["steps"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-300:])
    save()
