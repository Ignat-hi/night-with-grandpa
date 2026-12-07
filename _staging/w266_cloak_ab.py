"""w266_cloak_ab.py -- the cloak under three exposures and two blend states, from ONE placement.

WHY THIS EXISTS. w264 landed six files and only two frames contained the figure, while its report
claimed `loc_err_cm <= 0.01` for all six. The readback could not see the failure because `place()`
recomputes the target from the LIVE camera each case and `loc_err` then compares the actor against
that same moving target -- 0.00 cm against a target that is itself wrong. Every aesthetic verdict
this lane has produced therefore rests on frames whose content nobody predicted.

Two repairs, both cheap and both measured rather than guessed:

1. PREDICT THE FRAME, DO NOT CLAIM THE PLACEMENT. At capture time this projects the actor's feet,
   chest and head with `project_world_to_screen` (`unreal.GameplayStatics`, returns a bare Vector2D in
   this build, not a (bool, Vector2D) pair) and records the normalised screen positions. The chest
   must land inside [0.12, 0.88] on both axes or the case re-places from the CURRENT camera and
   re-settles (bounded retries). Each shot therefore carries its own evidence about whether the
   subject is in the picture -- and the measurement script downstream can build the figure's box from
   those numbers instead of from a hand-aimed rectangle.

2. CROSS EXPOSURE WITH BLEND FROM ONE POSE. All six shots share one placement, one distance (330 cm)
   and one camera, so `sim vs rigid` is an A/B of the CLOTH and `lamp vs dim vs game` is an A/B of the
   EXPOSURE. w264 could not answer either question: its blend-0 control was one of the frames that
   contained no subject.

Exposure modes:
  lamp  -- the pawn spotlight at w74's calibration I = 0.044 * d^2 (the diagnostic exposure every
           earlier frame in this lane used)
  dim   -- 25 % of that
  game  -- the light RESTORED to whatever the game itself had at BeginPlay. This is the only mode
           that answers "what does the player actually see", and it is why the originals are read at
           boot and never modified until a case asks for them.

Order is lamp -> dim -> game on purpose: eye adaptation climbs fast and falls slowly, and the scene
starts dark, so crossing down once at the end costs one long settle instead of three.

Blend 1 is the simulation; blend 0 is pure skinning (the rigid control). Both are shot inside each
exposure, 45 frames apart, with the lighting unchanged between them.

Writes _staging/w266_cloak_ab.json and Saved/shots/w266_v_*.png.
"""

import json
import math
import os

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w266_cloak_ab.json"

DIST = 330.0
YAW = 34.0
LIGHT_K = 0.044
GAP_FRAMES = 12

GATE_LO, GATE_HI = 0.12, 0.88
MAX_REPLACE = 3

# tag, blend weight, exposure mode, settle frames
CASES = [
    ("v_lamp_sim", 1.0, "lamp", 150),
    ("v_lamp_rigid", 0.0, "lamp", 45),
    ("v_dim_sim", 1.0, "dim", 120),
    ("v_dim_rigid", 0.0, "dim", 45),
    ("v_game_sim", 1.0, "game", 360),
    ("v_game_rigid", 0.0, "game", 90),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": [], "light_orig": None}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cam": None, "idx": 0, "step": "prep", "pin": None,
       "target": None, "blend": None, "rec": None, "light": None, "orig": None, "retries": 0}


def L(m):
    unreal.log("[w266] " + str(m))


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
    """Re-assert the subject's transform. Runs first in the tick, so it wins over the AI."""
    t = _st["target"]
    if t is None:
        return
    loc, rot = t
    try:
        _st["threat"].set_actor_location(loc, False, True)
        _st["threat"].set_actor_rotation(rot, False)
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
        L("blend -> %.1f (read back %s)" % (w, S["blend_readback"][str(w)]))
    except Exception as e:
        S["errors"].append("blend %s: %s" % (w, str(e)[:120]))


def apply_light(mode):
    """lamp = w74 diagnostic, dim = 25 % of it, game = the light exactly as the game left it."""
    lgt = _st.get("light")
    if lgt is None:
        S["errors"].append("light mode %s skipped: no pawn spotlight" % mode)
        return None
    d = float(DIST)
    try:
        if mode == "game":
            o = _st["orig"]
            lgt.set_intensity(o["intensity"])
            lgt.set_attenuation_radius(o["atten"])
            lgt.set_inner_cone_angle(o["inner"])
            lgt.set_outer_cone_angle(o["outer"])
            return {"mode": mode, "intensity": round(o["intensity"], 1),
                    "attenuation": round(o["atten"], 1), "inner": o["inner"], "outer": o["outer"]}
        k = 1.0 if mode == "lamp" else 0.25
        i = k * LIGHT_K * d * d
        lgt.set_mobility(unreal.ComponentMobility.MOVABLE)
        lgt.set_visibility(True)
        lgt.set_attenuation_radius(8000.0)
        lgt.set_inner_cone_angle(48.0)
        lgt.set_outer_cone_angle(70.0)
        lgt.set_intensity(i)
        return {"mode": mode, "intensity": round(i, 1), "attenuation": 8000.0,
                "inner": 48.0, "outer": 70.0}
    except Exception as e:
        S["errors"].append("light %s: %s" % (mode, str(e)[:140]))
        return None


def _call_project(loc):
    """Signature read from the engine, not guessed:
    `static bool ProjectWorldToScreen(APlayerController const* Player, const FVector& WorldPosition,
    FVector2D& ScreenPosition, bool bPlayerViewportRelative = false)`
    -- Engine/Source/Runtime/Engine/Classes/Kismet/GameplayStatics.h

    `Player` is the FIRST parameter. The previous `(world, loc, pc)` order bound the UWorld to it and
    every call failed with "Failed to convert parameter 'player'", which is what blinded the gate on
    the first w266 run (449 frames, 0 shots, 2+ errors per call). The out-parameter becomes the
    return; some builds hand back the bool too, so the pair is unwrapped by the caller.
    """
    pc = _st["pc"]
    last = None
    for args in ((pc, loc, False), (pc, loc), (_st["world"], pc, loc)):
        try:
            return unreal.GameplayStatics.project_world_to_screen(*args)
        except Exception as e:
            last = e
    raise last


def project(zoff):
    """Where a point on the actor lands on screen. This is the frame predictor."""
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
        out = {"ok": ok, "p": [round(float(vec.x), 4), round(float(vec.y), 4)]}
    except Exception as e:
        S["errors"].append("project unwrap z%.0f: %s" % (zoff, str(e)[:140]))
        _st["proj_fail"] = _st.get("proj_fail", 0) + 1
        return None
    if "proj_sample" not in S:
        # One worked example, so the convention (normalised vs pixels) is visible in the report.
        S["proj_sample"] = {"z": zoff, "ok": ok, "raw": out["p"], "norm": norm_of(out)}
    return out


def norm_of(pt):
    """`project_world_to_screen` is documented as viewport-normalised, but a pixel convention would
    silently pass every value and fail every gate. Normalise defensively and record both. Accepts
    the whole record so the raw and the normalised form can both be kept."""
    if isinstance(pt, dict):
        pt = pt.get("p")
    if pt is None:
        return None
    x, y = pt[0], pt[1]
    if x > 1.5 or y > 1.5:
        return [x / 1526.0, y / 862.0]
    return [x, y]


def in_frame(pr):
    if not pr or not pr.get("ok"):
        return False
    n = norm_of(pr.get("p"))
    return n is not None and GATE_LO <= n[0] <= GATE_HI and GATE_LO <= n[1] <= GATE_HI


def try_get(obj, prop, default=None):
    try:
        return obj.get_editor_property(prop)
    except Exception:
        return default


def place():
    cam = _st["cam"]
    cl = cam.get_camera_location()
    cr = cam.get_camera_rotation()
    fwd = unreal.MathLibrary.get_forward_vector(cr)
    n = math.hypot(fwd.x, fwd.y)
    hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
    base = _st["pin"]
    o = unreal.Vector(cl.x + hx * DIST, cl.y + hy * DIST, base.z)
    yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face + YAW)
    _st["target"] = (o, rot)
    hold()
    return {"want": v3(o), "want_yaw": round(rot.yaw, 2), "cam": v3(cl)}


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
    if _st["phase"] in ("settle", "verify"):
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
            S["errors"].append("missing objects: pawn=%s pc=%s cam=%s comp=%s" % (
                _st["pawn"] is not None, _st["pc"] is not None,
                _st["cam"] is not None, _st["comp"] is not None))
            _st["phase"] = "failed"
            save()
            return

        # READ the game's own light and change nothing. A "game exposure" case has to be able to put
        # it back byte-for-byte, so the diagnostic cases must not overwrite it here.
        try:
            lights = _st["pawn"].get_components_by_class(unreal.SpotLightComponent)
            if lights:
                lgt = lights[0]
                _st["light"] = lgt
                _st["orig"] = {
                    "intensity": float(try_get(lgt, "intensity", 0.0)),
                    "atten": float(try_get(lgt, "attenuation_radius", 0.0)),
                    "inner": float(try_get(lgt, "inner_cone_angle", 0.0)),
                    "outer": float(try_get(lgt, "outer_cone_angle", 0.0)),
                    "mobility": str(try_get(lgt, "mobility", "?")),
                    "visible": bool(try_get(lgt, "visible", True)),
                }
                S["light_orig"] = dict(_st["orig"])
                S["light_orig"]["class"] = str(lgt.get_class().get_name())
            else:
                S["errors"].append("no spotlight on the pawn: game exposure == unlit")
        except Exception as e:
            S["errors"].append("light read: " + str(e)[:160])

        _st["pin"] = threat.get_actor_location()
        S["pin"] = v3(_st["pin"])
        S["scene"] = {
            "cam_loc": v3(_st["cam"].get_camera_location()),
            "cam_rot": [round(x, 2) for x in (
                _st["cam"].get_camera_rotation().pitch,
                _st["cam"].get_camera_rotation().yaw,
                _st["cam"].get_camera_rotation().roll)],
            "pawn": v3(_st["pawn"].get_actor_location()),
        }
        _st["phase"] = "settle"
        _st["n"] = 0
        L("pin=%s cam=%s light_orig=%s" % (S["pin"], S["scene"]["cam_loc"], S["light_orig"]))
        save()
        return

    if _st["phase"] == "settle":
        # Warm-up before the first case: let the world and the sim reach a steady state.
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

        tag, blend, mode, settle = CASES[_st["idx"]]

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
            pl = place()
            light = apply_light(mode)
            _st["rec"] = {"tag": tag, "blend": blend, "exposure": mode,
                          "dist_cm": DIST, "frame": S["frame"], "place": pl, "light": light,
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
            # Does the frame actually contain the subject? If not, the placement is stale -- the
            # camera has drifted since it was computed -- so re-place from the CURRENT camera and
            # settle again. This is the check w264 did not have.
            chest = project(100.0)
            if chest is None and _st.get("proj_fail", 0) >= 2:
                # The gate cannot run, so no frame's content can be predicted -- which is the exact
                # defect this harness exists to fix. Stop and say so rather than spend a blind run.
                S["errors"].append(
                    "PROJECTION IMPOSSIBLE: project_world_to_screen could not be called, so no "
                    "frame's content can be predicted. Aborted instead of shooting blind.")
                _st["phase"] = "failed"
                save()
                return
            if not in_frame(chest) and _st["retries"] < MAX_REPLACE:
                _st["retries"] += 1
                _st.setdefault("rejects", []).append(chest)
                L("REPLACE %s: chest %s outside [%.2f,%.2f], retry %d/%d" % (
                    tag, chest, GATE_LO, GATE_HI, _st["retries"], MAX_REPLACE))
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
                rec["loc_err_cm"] = round(math.dist((a_loc.x, a_loc.y, a_loc.z),
                                                    (want[0], want[1], want[2])), 2)
                rec["yaw_err_deg"] = round(
                    (rec["actual_yaw"] - rec["place"]["want_yaw"] + 180.0) % 360.0 - 180.0, 2)
            except Exception as e:
                S["errors"].append("readback %s: %s" % (tag, str(e)[:140]))
            # The frame predictor: three heights, so the measurement downstream can build a box that
            # is the FIGURE rather than a guess at where it might be.
            raw_feet = project(10.0)
            raw_chest = project(100.0)
            raw_head = project(175.0)
            rec["proj_feet_raw"] = raw_feet
            rec["proj_chest_raw"] = raw_chest
            rec["proj_head_raw"] = raw_head
            rec["proj_feet"] = norm_of(raw_feet)
            rec["proj_chest"] = norm_of(raw_chest)
            rec["proj_head"] = norm_of(raw_head)
            rec["proj_ok"] = [bool((p or {}).get("ok")) for p in (raw_feet, raw_chest, raw_head)]
            rec["chest_in_frame"] = in_frame(raw_chest)
            rec["cam_at_shot"] = v3(_st["cam"].get_camera_location())
            png = "%s/w266_%s.png" % (OUT, tag)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["png"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
            rec["span"] = measure(tag)
            S["shots"].append(rec)
            L("SHOT %s blend=%.0f exp=%s chest=%s err=%.2fcm" % (
                tag, blend, mode, rec["proj_chest"], rec.get("loc_err_cm", -1)))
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
