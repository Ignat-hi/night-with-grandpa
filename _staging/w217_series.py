"""w217_series.py -- WHERE IS THE SIMULATED SHEET, AND DOES THAT PLACE MOVE OVER TIME?

WHY THIS RUN EXISTS. w215 read the simulated particles for the first time and got an answer that
splits the problem in two:

    span  144.14 x 70.40 x 133.69 cm   -> the sheet is the size it was authored (71.25 x 47.23 x
                                           131.29 cm rest, w212). The solver is NOT diverging,
                                           which is why every solver lever w203..w214 was inert.
    local_min.x = 1795 cm              -> the sheet's COMPONENT-space box starts 18 metres from
                                           the component origin. Either that offset is real, or
                                           the buffer is already component-space and my inverse
                                           transform double-counts the actor location.

Two hypotheses, one number apart:

    REAL OFFSET     the sheet drifts away from the body. The render deformer drags the 7 403
                    MAPPED vertices of section 2 with it while the 9 301 `0xffff` (skinned,
                    SkeletalMeshTypes.h:107-110) vertices stay on the body -> the seam between
                    the two groups IS the metre-scale blades in w213.
    INSTRUMENT      the buffer is component-space and `dist_from_comp_cm` is ~0 at every sample,
                    which means the sheet is on the body and the defect is inside the mapping's
                    barycentric offsets instead.

`MeasureClothSimulation` now prints `comp_loc`, the raw world box, `world_center`,
`dist_from_comp_cm` and three raw particle positions, so ONE of these is decided by reading the
log rather than by reasoning about coordinate systems.

The samples are a TIME SERIES (0.3 / 1 / 3 / 8 / 15 s after settle) because a constant offset is a
space bug and a GROWING one is a drift -- the two have different fixes and the single w215 reading
could not tell them apart.

Also sets `bWaitForParallelClothTask = true` on the component: the engine warns
(SkeletalMeshComponentPhysics.cpp:3794-3818) that `GetCurrentClothingData_GameThread` requires it,
and an unsynchronised read is a measurement of the previous task, not of the simulation.

Writes _staging/w217_series.json and Saved/shots/w217_<tag>.png. Read-only w.r.t. assets.
"""

import json
import time

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w217_series.json"

CAM_BACK = -420.0
PAWN_Z = 200.0

# (tag, seconds_after_settle, expected)
SAMPLES = [
    ("t003", 0.30),
    ("t100", 1.00),
    ("t300", 3.00),
    ("t800", 8.00),
    ("t1500", 15.00),
]

S = {"phase": "boot", "frame": 0, "errors": [], "samples": [], "notes": []}
_st = {"phase": "boot", "wait_frames": 0, "idx": 0, "world": None, "threat": None,
       "comp": None, "pawn": None, "pc": None, "t0": None, "next_at": 0.0}


def L(m):
    unreal.log("[w217] " + str(m))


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


def measure(tag):
    try:
        text = unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000)
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    text = str(text)
    L("MEASURE %s :: %s" % (tag, text.replace("\n", " | ")))
    return text


def place_camera(origin):
    try:
        _st["pawn"].set_actor_location(
            unreal.Vector(origin[0] + CAM_BACK, origin[1], PAWN_Z), False, False)
        _st["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-7.0, yaw=180.0))
    except Exception as e:
        S["errors"].append("camera: " + str(e)[:140])


def shot(tag):
    png = "%s/w217_%s.png" % (OUT, tag)
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        return png
    except Exception as e:
        S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
        return None


def on_tick(delta):
    S["frame"] += 1

    if _st["phase"] == "boot":
        _st["wait_frames"] += 1
        if _st["wait_frames"] < 30:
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

        # The engine's own precondition for this read. Without it, the buffer returned is the
        # PREVIOUS completed task, so every sample would lag the frame it claims to describe.
        applied = None
        for name in ("b_wait_for_parallel_cloth_task", "bWaitForParallelClothTask"):
            try:
                _st["comp"].set_editor_property(name, True)
                applied = name
                break
            except Exception:
                continue
        S["wait_for_cloth_applied_via"] = applied
        try:
            S["wait_for_cloth_readback"] = bool(
                _st["comp"].get_editor_property(
                    applied or "b_wait_for_parallel_cloth_task"))
        except Exception:
            S["wait_for_cloth_readback"] = None
        L("wait_for_parallel_cloth_task via=%s readback=%s"
          % (applied, S["wait_for_cloth_readback"]))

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
        _st["wait_frames"] = 0
        save()
        return

    if _st["phase"] == "settle":
        _st["wait_frames"] += 1
        if _st["wait_frames"] < 40:
            save()
            return
        _st["t0"] = time.time()
        _st["next_at"] = SAMPLES[0][1]
        _st["phase"] = "sample"
        L("settle done; sampling at %s" % [s[0] for s in SAMPLES])
        save()
        return

    if _st["phase"] == "sample":
        if _st["idx"] >= len(SAMPLES):
            _st["phase"] = "flush"
            _st["wait_frames"] = 0
            save()
            return
        now = time.time() - _st["t0"]
        if now < _st["next_at"]:
            return
        tag = SAMPLES[_st["idx"]][0]
        origin = v3(_st["threat"].get_actor_location())
        place_camera(origin)
        rec = {"tag": tag, "at_s": round(now, 2), "threat_loc": origin}
        rec["span"] = measure(tag)
        rec["png"] = shot(tag)
        try:
            rec["actor_bounds"] = v3(_st["threat"].get_actor_bounds(False, False)[1])
        except Exception:
            rec["actor_bounds"] = None
        S["samples"].append(rec)
        _st["idx"] += 1
        if _st["idx"] < len(SAMPLES):
            _st["next_at"] = SAMPLES[_st["idx"]][1]
        save()
        L("SAMPLE %s at %.2fs -> %s" % (tag, now, rec["span"]))
        return

    if _st["phase"] == "flush":
        _st["wait_frames"] += 1
        if _st["wait_frames"] < 20:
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
