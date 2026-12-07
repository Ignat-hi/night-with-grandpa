"""w269_cape_ab.py -- the cloak, from a camera the harness OWNS, with an exact figure mask.

WHY THIS EXISTS, AND WHAT IT REPLACES. w266 shot six frames and NONE of them contained the subject:
its own log ends the night 8.3 s after BeginPlay -- `night terminal state=Jumpscare
dist_to_threat=168.6cm`, then `night failed ... outcome=Caught`, then
`FinishNight()` (GrandpaNightGameMode.cpp:2569-2576) -> `SetThreatEnabled(false)`, which is
`GNThreat.cpp:1459`: `SetActorHiddenInGame(!bEnabled)` + `SetActorEnableCollision(false)` +
`SetActorTickEnabled(false)`. Every frame after that second shows a hidden actor, so w266's
"sim vs rigid = 0.27/255" compared an empty carousel against itself and is void.

w264 has the same shape and it is visible in its file times: its first two frames landed at
14:32:02 and 14:32:27, its death at 14:32:35, and the four after are empty. "Only two frames
contained the figure" was the death clock, not a framing bug.

THREE REPAIRS, ALL MEASURED RATHER THAN ASSUMED

1. THE HARNESS OWNS THE CAMERA. It spawns a CameraActor, sets it as the player controller's view
   target with zero blend, and places the subject relative to THAT transform. The subject then
   stands 700 cm from the player pawn (attack_distance is 220 cm), so the night cannot end, so
   nothing hides the actor. It also removes the last source of camera drift: the player camera
   belongs to a pawn the game is free to move.

2. THE FIGURE MASK IS MEASURED, NOT PREDICTED. Each visible case is paired with the SAME case shot
   with the actor hidden (`set_actor_hidden_in_game(True)`). The difference is the subject's exact
   pixel footprint -- no projection, no hand-aimed box, and if the difference is empty that is a
   hard measurement that he is not on screen.

3. THE POSE IS PINNED EVERY TICK. w266 called hold() only when `phase in ("settle","verify")`, and
   `verify` is a STEP, not a phase, so the pose was never pinned during the cases. Here hold() runs
   at the top of every tick, in every phase, and additionally forces the actor visible.

THE DECISIVE SIM TEST. `cloth_blend_weight` cannot answer "does the simulation reach the render":
`USkeletalMeshComponent::GetUpdateClothSimulationData_AnyThread` (SkeletalMeshComponentPhysics.cpp:
3849) sets `OutClothBlendWeight = ClothBlendWeight` and then FORCES it to 0 when the sim data map is
empty (:3870-3873). So "sim applied and identical" and "sim never applied" produce byte-identical
frames, which is exactly the ambiguity w266 walked into. `bDisableClothSimulation = True` is the
control that forces the empty-data path, so `sim on` vs `cloth disabled` is the real test, and
`blend 1` vs `blend 0` is kept beside it as the weaker skinning control.

Exposure: `lamp` is w74's calibration I = 0.044 * d^2 on a spotlight this script spawns, so the
frame does not depend on the pawn's flashlight (which is intensity 0.0 at BeginPlay). `game` is that
same light at intensity 0 -- the park's own lighting and nothing of ours.

Writes _staging/w269_cape_ab.json and Saved/shots/w269_c_*.png.
"""

import json
import math
import os

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w269_cape_ab.json"

LIGHT_K = 0.044
GAP_FRAMES = 12
GATE_LO, GATE_HI = 0.06, 0.94
MAX_REPLACE = 2

# The stage, all relative to the player pawn so it lands on open ground in front of the start.
STAGE_FWD_CM = 700.0     # subject distance ahead of the pawn: >> 220 cm attack range
CAM_BACK_CM = 370.0      # camera distance ahead of the pawn (subject - 330)
SUB_Z = 116.0            # his own spawn height; the park floor is z ~20 and his capsule half is 96

YAW_OFF = 34.0           # the only angle that framed the whole figure in w261/w264

# tag, blend, disable_cloth, hidden, exposure, settle, dist_cm
CASES = [
    ("c_lamp_sim", 1.0, False, False, "lamp", 180, 330.0),
    ("c_lamp_mask", 1.0, False, True, "lamp", 40, 330.0),
    ("c_lamp_rigid", 0.0, False, False, "lamp", 45, 330.0),
    ("c_lamp_nocloth", 1.0, True, False, "lamp", 45, 330.0),
    ("c_lamp_close", 1.0, False, False, "lamp", 45, 170.0),
    ("c_game_sim", 1.0, False, False, "game", 420, 330.0),
    ("c_game_mask", 1.0, False, True, "game", 40, 330.0),
    ("c_game_nocloth", 1.0, True, False, "game", 90, 330.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "camera": None, "light": None, "idx": 0, "step": "prep",
       "pin": None, "target": None, "sub_loc": None, "blend": None, "nocloth": None,
       "rec": None, "dist": None, "retries": 0}


def L(m):
    unreal.log("[w269] " + str(m))


def v3(v):
    try:
        return [round(float(v.x), 2), round(float(v.y), 2), round(float(v.z), 2)]
    except Exception:
        try:
            return [round(float(v[0]), 2), round(float(v[1]), 2), round(float(v[2]), 2)]
        except Exception:
            return None


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def try_get(obj, prop, default=None):
    try:
        return obj.get_editor_property(prop)
    except Exception:
        return default


def hold():
    """Every tick, every phase. Force-visible as well: FinishNight is the only thing that hides him
    and it must not be able to make a later frame silently empty."""
    t = _st["target"]
    if t is None:
        return
    loc, rot = t
    th = _st["threat"]
    try:
        th.set_actor_hidden_in_game(False)
    except Exception as e:
        S["errors"].append("unhide: " + str(e)[:100])
    try:
        _st["comp"].set_hidden_in_game(False)
        _st["comp"].set_visibility(True)
    except Exception:
        pass
    try:
        th.set_actor_location(loc, False, True)
        th.set_actor_rotation(rot, False)
    except Exception as e:
        S["errors"].append("hold: " + str(e)[:100])


def set_blend(w):
    if _st["blend"] == w:
        return
    try:
        _st["comp"].set_editor_property("cloth_blend_weight", float(w))
        _st["blend"] = w
        S.setdefault("blend_readback", {})[str(w)] = float(
            _st["comp"].get_editor_property("cloth_blend_weight"))
    except Exception as e:
        S["errors"].append("blend %s: %s" % (w, str(e)[:120]))


def set_nocloth(flag):
    flag = bool(flag)
    if _st["nocloth"] == flag:
        return
    ok = None
    for prop in ("disable_cloth_simulation", "b_disable_cloth_simulation"):
        try:
            _st["comp"].set_editor_property(prop, flag)
            ok = prop
            break
        except Exception as e:
            S["errors"].append("nocloth %s: %s" % (prop, str(e)[:110]))
    _st["nocloth"] = flag
    S.setdefault("nocloth_readback", {})[str(flag)] = {
        "api": ok,
        "value": try_get(_st["comp"], "disable_cloth_simulation", "unreadable")}


def apply_light(mode):
    lgt = _st.get("light")
    if lgt is None:
        S["errors"].append("no harness spotlight: exposure %s is unpriced" % mode)
        return None
    d = float(_st.get("dist") or 330.0)
    try:
        lgt.set_mobility(unreal.ComponentMobility.MOVABLE)
        lgt.set_visibility(True)
        if mode == "game":
            lgt.set_intensity(0.0)
            return {"mode": mode, "intensity": 0.0, "note": "park lighting only"}
        i = LIGHT_K * d * d
        lgt.set_attenuation_radius(8000.0)
        lgt.set_inner_cone_angle(48.0)
        lgt.set_outer_cone_angle(70.0)
        lgt.set_intensity(i)
        return {"mode": mode, "intensity": round(i, 1), "attenuation": 8000.0,
                "inner": 48.0, "outer": 70.0, "d_cm": d}
    except Exception as e:
        S["errors"].append("light %s: %s" % (mode, str(e)[:140]))
        return None


def _call_project(loc):
    """`ProjectWorldToScreen(APlayerController const*, FVector, FVector2D&, bool)` --
    GameplayStatics.h. Player is the FIRST parameter."""
    pc = _st["pc"]
    last = None
    for args in ((pc, loc, False), (pc, loc)):
        try:
            return unreal.GameplayStatics.project_world_to_screen(*args)
        except Exception as e:
            last = e
    raise last


def norm_of(pt):
    if isinstance(pt, dict):
        pt = pt.get("p")
    if pt is None:
        return None
    x, y = pt[0], pt[1]
    if x > 1.5 or y > 1.5:
        return [x / 1526.0, y / 862.0]
    return [x, y]


def project(zoff):
    loc = _st["threat"].get_actor_location()
    try:
        res = _call_project(unreal.Vector(loc.x, loc.y, loc.z + float(zoff)))
    except Exception as e:
        S["errors"].append("project z%.0f: %s" % (zoff, str(e)[:160]))
        _st["proj_fail"] = _st.get("proj_fail", 0) + 1
        return None
    ok, vec = True, res
    if isinstance(res, (tuple, list)) and len(res) >= 2:
        ok, vec = bool(res[0]), res[1]
    try:
        return {"ok": ok, "p": [round(float(vec.x), 4), round(float(vec.y), 4)]}
    except Exception as e:
        S["errors"].append("project unwrap: " + str(e)[:140])
        return None


def in_frame(pr):
    if not pr or not pr.get("ok"):
        return False
    n = norm_of(pr.get("p"))
    return n is not None and GATE_LO <= n[0] <= GATE_HI and GATE_LO <= n[1] <= GATE_HI


def place(dist):
    """Subject in front of the HARNESS camera, facing it (yaw 34 three-quarter, as in w264)."""
    cam = _st["camera"]
    cl = cam.get_actor_location()
    cr = cam.get_actor_rotation()
    fwd = unreal.MathLibrary.get_forward_vector(cr)
    n = math.hypot(fwd.x, fwd.y)
    hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
    o = unreal.Vector(cl.x + hx * float(dist), cl.y + hy * float(dist), SUB_Z)
    yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face + YAW_OFF)
    _st["target"] = (o, rot)
    _st["sub_loc"] = o
    hold()
    return {"want": v3(o), "want_yaw": round(rot.yaw, 2),
            "cam": v3(cl), "dist_cm": float(dist)}


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    keep = [ln for ln in text.split("\n") if "buf_" in ln or "count=" in ln]
    keep = [ln for ln in keep if "asset[2]" in ln] or keep[:2]
    return " | ".join(keep)[:1200]


def spawn_camera(world, loc, rot):
    xf = unreal.Transform(location=loc, rotation=rot, scale=[1.0, 1.0, 1.0])
    act = unreal.GameplayStatics.begin_deferred_actor_spawn_from_class(
        world, unreal.CameraActor, xf, unreal.SpawnCollisionHandlingOverride.ALWAYS_SPAWN)
    if act is None:
        raise RuntimeError("begin_deferred_actor_spawn_from_class returned None for CameraActor")
    act = unreal.GameplayStatics.finish_spawning_actor(act, xf)
    # 90 deg is what the player camera reported (w268: fov 90.0), so the frame geometry matches
    # every frame this lane has already taken.
    try:
        comp = act.get_component_by_class(unreal.CameraComponent)
        if comp is not None:
            comp.set_field_of_view(90.0)
    except Exception as e:
        S["errors"].append("camera fov: " + str(e)[:120])
    return act


def spawn_light(world, loc, rot):
    xf = unreal.Transform(location=loc, rotation=rot, scale=[1.0, 1.0, 1.0])
    act = unreal.GameplayStatics.begin_deferred_actor_spawn_from_class(
        world, unreal.SpotLight, xf, unreal.SpawnCollisionHandlingOverride.ALWAYS_SPAWN)
    if act is None:
        raise RuntimeError("begin_deferred_actor_spawn_from_class returned None for SpotLight")
    act = unreal.GameplayStatics.finish_spawning_actor(act, xf)
    comps = act.get_components_by_class(unreal.SpotLightComponent)
    if not comps:
        raise RuntimeError("spawned SpotLight has no SpotLightComponent")
    lgt = comps[0]
    lgt.set_mobility(unreal.ComponentMobility.MOVABLE)
    try:
        lgt.set_intensity_units(unreal.LightUnits.CANDELAS)
    except Exception as e:
        S["errors"].append("light units: " + str(e)[:120])
    return act, lgt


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
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
        if threat is None or pawn is None or pc is None:
            S["errors"].append("missing: threat=%s pawn=%s pc=%s" % (
                threat is not None, pawn is not None, pc is not None))
            _st["phase"] = "failed"
            save()
            return
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        if not cs:
            S["errors"].append("threat has no SkeletalMeshComponent")
            _st["phase"] = "failed"
            save()
            return
        _st.update({"threat": threat, "comp": cs[0], "pawn": pawn, "pc": pc})

        # STOP THE AI. He must not walk to the player: the night ending hides him (w266/w264) and
        # that is the defect this harness exists to remove.
        ai = None
        try:
            ai = threat.get_controller()
        except Exception as e:
            S["errors"].append("get_controller: " + str(e)[:120])
        ai_state = {}
        if ai is not None:
            for api in ("stop_movement", "set_actor_tick_enabled"):
                try:
                    getattr(ai, api)(False) if api == "set_actor_tick_enabled" else getattr(ai, api)()
                    ai_state[api] = "ok"
                except Exception as e:
                    ai_state[api] = str(e)[:90]
        else:
            S["errors"].append("threat has no controller: AI not stopped")

        # THE STAGE: camera ahead of the pawn on its forward, subject beyond it.
        pl = pawn.get_actor_location()
        pr = pawn.get_actor_rotation()
        fwd = unreal.MathLibrary.get_forward_vector(pr)
        n = math.hypot(fwd.x, fwd.y)
        hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
        cam_loc = unreal.Vector(pl.x + hx * CAM_BACK_CM, pl.y + hy * CAM_BACK_CM, 159.28)
        cam_rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=math.degrees(math.atan2(hy, hx)))
        try:
            camera = spawn_camera(world, cam_loc, cam_rot)
            pc.set_view_target_with_blend(camera, 0.0)
            _st["camera"] = camera
        except Exception as e:
            S["errors"].append("camera spawn/possession: " + str(e)[:200])
            _st["phase"] = "failed"
            save()
            return

        sub_loc = unreal.Vector(pl.x + hx * STAGE_FWD_CM, pl.y + hy * STAGE_FWD_CM, SUB_Z)
        try:
            light_rot = unreal.MathLibrary.find_look_at_rotation(
                unreal.Vector(cam_loc.x, cam_loc.y, cam_loc.z + 120.0), sub_loc)
            l_act, l_comp = spawn_light(
                world, unreal.Vector(cam_loc.x, cam_loc.y, cam_loc.z + 120.0), light_rot)
            _st["light"] = l_comp
            S["light_actor"] = str(l_act.get_name())
        except Exception as e:
            S["errors"].append("light spawn: " + str(e)[:200])

        _st["pin"] = threat.get_actor_location()
        # Prove the possession took: the camera manager's POV must now BE our camera.
        POV = None
        try:
            cm = unreal.GameplayStatics.get_player_camera_manager(world, 0)
            POV = v3(cm.get_camera_location())
        except Exception as e:
            S["errors"].append("pov read: " + str(e)[:120])
        vt = None
        try:
            v = pc.get_view_target()
            vt = str(v.get_actor_name()) if v is not None else None
        except Exception as e:
            S["errors"].append("view target: " + str(e)[:120])
        S["stage"] = {
            "pawn": v3(pl), "pawn_yaw": round(float(pr.yaw), 2),
            "cam_loc": v3(cam_loc), "cam_yaw": round(float(cam_rot.yaw), 2),
            "camera_actor": str(camera.get_name()) if hasattr(camera, "get_name") else None,
            "pc_view_target": vt, "pov_after_possess": POV,
            "subject_plan": v3(sub_loc),
            "dist_sub_to_player_cm": round(math.dist(
                (sub_loc.x, sub_loc.y, sub_loc.z), (pl.x, pl.y, pl.z)), 1),
            "ai": ai_state, "threat_spawn": v3(_st["pin"]),
        }
        _st["phase"] = "settle"
        _st["n"] = 0
        L("stage=%s" % json.dumps(S["stage"], default=str)[:700])
        save()
        return

    if _st["phase"] == "settle":
        _st["n"] += 1
        if _st["n"] < 20:
            save()
            return
        _st["phase"] = "shoot"
        _st["idx"] = 0
        _st["step"] = "prep"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "shoot":
        if _st["idx"] >= len(CASES):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return

        tag, blend, nocloth, hidden, mode, settle, dist = CASES[_st["idx"]]
        _st["dist"] = dist

        if _st["step"] == "gap":
            _st["n"] += 1
            if _st["n"] < GAP_FRAMES:
                return
            _st["step"] = "prep"
            _st["n"] = 0
            _st["idx"] += 1
            _st["retries"] = 0
            _st["rejects"] = []
            save()
            return

        if _st["step"] == "prep":
            set_blend(blend)
            set_nocloth(nocloth)
            pl = place(dist)
            light = apply_light(mode)
            _st["rec"] = {"tag": tag, "blend": blend, "nocloth": bool(nocloth),
                          "hidden": bool(hidden), "exposure": mode, "dist_cm": dist,
                          "frame": S["frame"], "place": pl, "light": light,
                          "replaces": _st["retries"]}
            if _st.get("rejects"):
                _st["rec"]["rejected_chest"] = list(_st["rejects"])
            _st["step"] = "settle"
            _st["n"] = 0
            save()
            return

        if _st["step"] == "settle":
            _st["n"] += 1
            if _st["n"] < settle:
                save()
                return
            _st["step"] = "verify"
            save()
            return

        if _st["step"] == "verify":
            chest = project(100.0)
            if chest is None and _st.get("proj_fail", 0) >= 2:
                S["errors"].append(
                    "PROJECTION IMPOSSIBLE: no frame's content can be predicted; aborted rather "
                    "than shooting blind")
                _st["phase"] = "failed"
                save()
                return
            if not hidden and not in_frame(chest) and _st["retries"] < MAX_REPLACE:
                _st["retries"] += 1
                _st.setdefault("rejects", []).append(chest)
                L("REPLACE %s: chest %s outside gate" % (tag, chest))
                _st["step"] = "prep"
                _st["n"] = 0
                save()
                return
            _st["step"] = "shot"
            save()
            return

        if _st["step"] == "shot":
            rec = _st["rec"]
            try:
                a_loc = _st["threat"].get_actor_location()
                a_rot = _st["threat"].get_actor_rotation()
                rec["actual"] = v3(a_loc)
                rec["actual_yaw"] = round(float(a_rot.yaw), 2)
                want = rec["place"]["want"]
                rec["loc_err_cm"] = round(math.dist(
                    (a_loc.x, a_loc.y, a_loc.z), (want[0], want[1], want[2])), 2)
                rec["yaw_err_deg"] = round(
                    (rec["actual_yaw"] - rec["place"]["want_yaw"] + 180.0) % 360.0 - 180.0, 2)
            except Exception as e:
                S["errors"].append("readback %s: %s" % (tag, str(e)[:140]))
            try:
                rec["hidden_flag"] = bool(_st["threat"].get_editor_property("hidden"))
            except Exception:
                rec["hidden_flag"] = None
            try:
                rec["comp_visible"] = bool(_st["comp"].get_editor_property("visible"))
            except Exception:
                rec["comp_visible"] = None
            try:
                rec["bounds"] = str(_st["threat"].get_actor_bounds(False))[:220]
            except Exception:
                rec["bounds"] = None
            raw_feet, raw_chest, raw_head = project(10.0), project(100.0), project(175.0)
            rec["proj_feet_raw"] = raw_feet
            rec["proj_chest_raw"] = raw_chest
            rec["proj_head_raw"] = raw_head
            rec["proj_chest"] = norm_of(raw_chest)
            rec["chest_in_frame"] = in_frame(raw_chest)
            try:
                cm = unreal.GameplayStatics.get_player_camera_manager(_st["world"], 0)
                rec["cam_at_shot"] = v3(cm.get_camera_location())
            except Exception:
                rec["cam_at_shot"] = None
            # The mask case is the same placement with the actor hidden; the pair is what makes an
            # exact figure footprint possible without trusting any projection.
            try:
                _st["threat"].set_actor_hidden_in_game(bool(hidden))
            except Exception as e:
                S["errors"].append("hide %s: %s" % (tag, str(e)[:120]))
            png = "%s/w269_%s.png" % (OUT, tag)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["png"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
            rec["span"] = measure(tag)
            S["shots"].append(rec)
            L("SHOT %s blend=%.0f nocloth=%s hidden=%s exp=%s chest=%s err=%.2fcm" % (
                tag, blend, nocloth, hidden, mode, rec["proj_chest"],
                rec.get("loc_err_cm", -1)))
            _st["step"] = "await"
            _st["n"] = 0
            save()
            return

        if _st["step"] == "await":
            _st["n"] += 1
            pend = _st["rec"].get("png")
            ok = False
            if pend and os.path.exists(pend):
                try:
                    ok = os.path.getsize(pend) > 10000
                except Exception:
                    ok = False
            if ok or _st["n"] > 900:
                _st["rec"]["await_frames"] = _st["n"]
                _st["rec"]["landed"] = bool(ok)
                if not ok:
                    S["errors"].append("shot %s never landed" % _st["rec"].get("tag"))
                _st["step"] = "gap"
                _st["n"] = 0
                save()
                return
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
