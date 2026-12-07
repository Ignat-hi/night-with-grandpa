"""w270_cape_ab.py -- the cloak, from the PLAYER camera, with the night made unable to end.

WHAT THE FAILED ATTEMPT TAUGHT (w269). `unreal.GameplayStatics` exposes no
`begin_deferred_actor_spawn_from_class` in this build (`type object 'GameplayStatics' has no
attribute 'begin_deferred_actor_spawn_from_class'`), so a harness-owned camera cannot be spawned from
Python. That route is dropped rather than worked around with a proxy object -- and it is not needed.

The frames were empty because the NIGHT ENDED, not because the camera or the mesh was wrong:

  w266 log   night terminal state=Jumpscare ... dist_to_threat=168.6cm attack_distance=220.0cm
             night failed state=Lose trigger=jumpscare_handoff outcome=Caught
  source     GrandpaNightGameMode.cpp:2569-2576 FinishNight -> SetThreatEnabled(false)
             GNThreat.cpp:1459 SetActorHiddenInGame(!bEnabled) + SetActorEnableCollision(false)
                              + SetActorTickEnabled(false)

w264's own file times show the same clock: its two populated frames are the two shot before that
second, its four empty ones after it.

So the repair is to make the death impossible, and it needs no spawning:

  1. DESTROY THE AI CONTROLLER. He cannot receive a move request, so he cannot close on the player.
  2. DISABLE THE THREAT ACTOR'S TICK. The state machine cannot run, so it cannot enter Attack by
     proximity either -- which also makes a 230 cm close-up safe. Component ticks (skinning, the
     AnimBP, the cloth solver) are untouched: those live on the SkeletalMeshComponent, and the sim
     must keep running for a sim-vs-rigid comparison to mean anything.
  3. FORCE-VISIBLE EVERY TICK. `hold()` unhides the actor and the component, so even if something
     ends the night the next frame is not silently empty.
  4. PIN THE POSE EVERY TICK, in every phase. w266 gated hold() on
     `phase in ("settle","verify")` and `verify` is a STEP, so the pose was never pinned at all.

THE FIGURE MASK IS MEASURED. Each visible case is paired with the same case shot with the actor
hidden; the difference is the subject's exact pixel footprint. w266 measured inside a rectangle and
scored 0.27/255 on two frames that both contained no subject -- a rectangle cannot tell "identical"
from "absent", a hidden-frame difference can, and `w269_measure.py` REFUSES to score an empty mask.

THE DECISIVE SIM TEST IS `bDisableClothSimulation`, NOT `cloth_blend_weight`.
`USkeletalMeshComponent::GetUpdateClothSimulationData_AnyThread` (SkeletalMeshComponentPhysics.cpp:
3849) sets `OutClothBlendWeight = ClothBlendWeight` and then forces it to 0 when the sim data map is
empty (:3870-3873), so "sim applied and identical" and "sim never applied" render identically. The
disable flag forces the empty-data path, which is the control that can separate them. Blend 1 vs 0
is kept beside it as the weaker skinning control.

Exposure uses the pawn's own spotlight exactly as w74/w264/w266 calibrated it, I = 0.044 * d^2, and
`game` restores the values the game itself had at BeginPlay (measured: intensity 0.0, atten 2800,
cones 7.0/13.5) so "what the player sees" is unmodified.

Writes _staging/w270_cape_ab.json and Saved/shots/w270_c_*.png.
"""

import json
import math
import os

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w270_cape_ab.json"

LIGHT_K = 0.044
GAP_FRAMES = 12
GATE_LO, GATE_HI = 0.06, 0.94
MAX_REPLACE = 2

SUB_Z = 116.0    # his own spawn height; park floor ~20 and his capsule half is 96
YAW_OFF = 34.0   # the only angle that framed the whole figure in w261/w264

# tag, blend, disable_cloth, hidden, exposure, settle, dist_cm
CASES = [
    ("c_lamp_sim", 1.0, False, False, "lamp", 180, 330.0),
    ("c_lamp_mask", 1.0, False, True, "lamp", 40, 330.0),
    ("c_lamp_rigid", 0.0, False, False, "lamp", 45, 330.0),
    ("c_lamp_nocloth", 1.0, True, False, "lamp", 45, 330.0),
    ("c_lamp_close", 1.0, False, False, "lamp", 45, 230.0),
    ("c_game_sim", 1.0, False, False, "game", 420, 330.0),
    ("c_game_mask", 1.0, False, True, "game", 40, 330.0),
    ("c_game_nocloth", 1.0, True, False, "game", 90, 330.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cm": None, "light": None, "orig": None, "idx": 0,
       "step": "prep", "pin": None, "target": None, "blend": None, "nocloth": None,
       "rec": None, "dist": None, "retries": 0}


def L(m):
    unreal.log("[w270] " + str(m))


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


def cam_pov():
    """The camera manager's POV -- the thing the screenshot is rendered from."""
    cm = _st["cm"]
    return cm.get_camera_location(), cm.get_camera_rotation()


def hold():
    """Every tick, every phase: pin the pose AND force visibility."""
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
        "api": ok, "value": try_get(_st["comp"], "disable_cloth_simulation", "unreadable")}


def apply_light(mode):
    lgt = _st.get("light")
    if lgt is None:
        S["errors"].append("no pawn spotlight: exposure %s unpriced" % mode)
        return None
    d = float(_st.get("dist") or 330.0)
    try:
        if mode == "game":
            o = _st["orig"]
            lgt.set_intensity(o["intensity"])
            lgt.set_attenuation_radius(o["atten"])
            lgt.set_inner_cone_angle(o["inner"])
            lgt.set_outer_cone_angle(o["outer"])
            return {"mode": mode, "intensity": round(o["intensity"], 1),
                    "attenuation": round(o["atten"], 1), "inner": o["inner"], "outer": o["outer"]}
        i = LIGHT_K * d * d
        lgt.set_mobility(unreal.ComponentMobility.MOVABLE)
        lgt.set_visibility(True)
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
    GameplayStatics.h: `Player` is the FIRST parameter."""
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
    """Subject in front of the LIVE camera, facing it at yaw 34 (the w264 framing)."""
    cl, cr = cam_pov()
    fwd = unreal.MathLibrary.get_forward_vector(cr)
    n = math.hypot(fwd.x, fwd.y)
    hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
    o = unreal.Vector(cl.x + hx * float(dist), cl.y + hy * float(dist), SUB_Z)
    yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face + YAW_OFF)
    _st["target"] = (o, rot)
    hold()
    return {"want": v3(o), "want_yaw": round(rot.yaw, 2), "cam": v3(cl), "dist_cm": float(dist)}


def measure(tag):
    try:
        text = str(unreal.GNClothAuthorLibrary.measure_cloth_simulation(_st["comp"], 40000))
    except Exception as e:
        S["errors"].append("measure %s: %s" % (tag, str(e)[:200]))
        return None
    keep = [ln for ln in text.split("\n") if "buf_" in ln or "count=" in ln]
    keep = [ln for ln in keep if "asset[2]" in ln] or keep[:2]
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
        cm = unreal.GameplayStatics.get_player_camera_manager(world, 0)
        if None in (threat, pawn, pc, cm):
            S["errors"].append("missing: threat=%s pawn=%s pc=%s cm=%s" % (
                threat is not None, pawn is not None, pc is not None, cm is not None))
            _st["phase"] = "failed"
            save()
            return
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        if not cs:
            S["errors"].append("threat has no SkeletalMeshComponent")
            _st["phase"] = "failed"
            save()
            return
        _st.update({"threat": threat, "comp": cs[0], "pawn": pawn, "pc": pc, "cm": cm})

        # 1 + 2: no controller, no tick -> he cannot move and cannot enter Attack.
        ai_state = {}
        ai = None
        try:
            ai = threat.get_controller()
        except Exception as e:
            ai_state["get_controller"] = str(e)[:110]
        if ai is None:
            ai_state["controller"] = "none"
        else:
            ai_state["class"] = str(ai.get_class().get_name())
            for api in ("stop_movement",):
                try:
                    getattr(ai, api)()
                    ai_state[api] = "ok"
                except Exception as e:
                    ai_state[api] = str(e)[:90]
            for api in ("destroy_actor", "k2_destroy_actor"):
                fn = getattr(ai, api, None)
                if fn is None:
                    continue
                try:
                    fn()
                    ai_state["destroyed_via"] = api
                    break
                except Exception as e:
                    ai_state["destroy_" + api] = str(e)[:90]
        threat_tick = {}
        for flag in (False,):
            try:
                threat.set_actor_tick_enabled(flag)
                threat_tick["set"] = flag
            except Exception as e:
                threat_tick["err"] = str(e)[:110]
        try:
            threat_tick["readback"] = bool(threat.get_editor_property("actor_tick_enabled"))
        except Exception:
            threat_tick["readback"] = "unreadable"

        # The pawn's own spotlight, read and not modified until a case asks.
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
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
        cl, cr = cam_pov()
        S["stage"] = {
            "pawn": v3(pawn.get_actor_location()),
            "cam_loc": v3(cl),
            "cam_rot": [round(float(cr.pitch), 2), round(float(cr.yaw), 2),
                        round(float(cr.roll), 2)],
            "threat_spawn": v3(_st["pin"]),
            "ai": ai_state, "threat_tick": threat_tick,
            "mesh": str(try_get(cs[0], "skeletal_mesh_asset", "?")),
        }
        _st["phase"] = "settle"
        _st["n"] = 0
        L("stage=%s" % json.dumps(S["stage"], default=str)[:800])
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
            rec["hidden_flag"] = try_get(_st["threat"], "hidden", None)
            rec["comp_visible"] = try_get(_st["comp"], "visible", None)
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
                cl, _cr = cam_pov()
                rec["cam_at_shot"] = v3(cl)
            except Exception:
                rec["cam_at_shot"] = None
            try:
                _st["threat"].set_actor_hidden_in_game(bool(hidden))
            except Exception as e:
                S["errors"].append("hide %s: %s" % (tag, str(e)[:120]))
            png = "%s/w270_%s.png" % (OUT, tag)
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
