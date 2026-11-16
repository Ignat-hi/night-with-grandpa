"""w271_cape_sep.py -- separate the THREE candidates that can tear the cloak, from one placement.

WHAT w270 ESTABLISHED, AND WHAT IT LEFT AMBIGUOUS. w270 shot the garment twice at one placement
with the pose pinned and the night made unable to end (AI controller destroyed, threat tick off):

  cloth disabled  ->  count=0 (sim buffer empty), smooth cone, straight hem, NO tears
  blend 1         ->  count=5153, buf_span=(56.2, 143.9, 80.7) cm, HORIZONTAL TEARS in the lower third

So the simulation reaches the render and the tears appear only with it. Two confounds remain, and
both are cheap to separate:

  (1) HARNESS TELEPORT. w270's hold() writes `set_actor_location(..., teleport=True)` on EVERY tick.
      A cloth solver reads its reference bone transforms after the actor moves; a per-frame teleport
      is exactly the input that turns a distance-constrained sheet into a torn one. If the tears
      vanish when nothing writes the transform, they were OUR instrument.
  (2) ANIMATION DRAG. The idle animation advances ~1 s between two shots (the project's own w245
      measurement), so a moving skeleton can drag the sheet. `global_anim_rate_scale = 0.0` freezes
      the animation clock while the clothing update keeps simulating -- the instrument of record from
      w247 (`SkeletalMeshComponent.h:676`, readback verified here).

THREE CASES, ONE PLACEMENT EACH, ALL UNDER THE GAME'S OWN LIGHTING (no invented key light: w270's
close spotlight added shadow acne to a thin two-sided sheet and its frames read as "shredded" when
the geometry underneath was intact).

  f_frozen_sim      anim 0.0, no transform writes   <- is the cloth clean when nothing perturbs it?
  f_anim_sim        anim 1.0, no transform writes   <- does a moving skeleton tear it?
  f_hold_sim        anim 0.0, transform written every tick  <- is the tear OUR teleport?

...plus the controls and the masks:

  f_frozen_rigid    blend 0   (skinning only)
  f_frozen_nocloth  bDisableClothSimulation (count=0, the empty-data path)
  f_frozen_mask + f_close_mask   actor hidden, SAME placement -> exact figure footprint
                                  (hold() must NOT unhide during a mask case: w270's force-unhide
                                   ran before the shot and made its masks contain the subject)

Every case records the sim buffer span, the anim-rate readback and the placement error, so a number
that came from a perturbed state is visible next to the number that came from a clean one.

Writes _staging/w271_cape_sep.json and Saved/shots/w271_f_*.png.
"""

import json
import math
import os

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w271_cape_sep.json"

GAP_FRAMES = 12
GATE_LO, GATE_HI = 0.06, 0.94
MAX_REPLACE = 2

SUB_Z = 116.0
YAW_OFF = 34.0

# tag, blend, disable_cloth, hidden, anim_scale, write_loc, settle, dist_cm
CASES = [
    ("f_frozen_sim", 1.0, False, False, 0.0, False, 200, 330.0),
    ("f_frozen_mask", 1.0, False, True, 0.0, False, 45, 330.0),
    ("f_frozen_rigid", 0.0, False, False, 0.0, False, 60, 330.0),
    ("f_frozen_nocloth", 1.0, True, False, 0.0, False, 60, 330.0),
    ("f_hold_sim", 1.0, False, False, 0.0, True, 120, 330.0),
    ("f_anim_sim", 1.0, False, False, 1.0, False, 200, 330.0),
    ("f_close_sim", 1.0, False, False, 0.0, False, 80, 230.0),
    ("f_close_mask", 1.0, False, True, 0.0, False, 45, 230.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": []}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cm": None, "idx": 0, "step": "prep", "target": None,
       "blend": None, "nocloth": None, "anim": None, "write_loc": False, "force_vis": True,
       "rec": None, "dist": None, "retries": 0}


def L(m):
    unreal.log("[w271] " + str(m))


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
    cm = _st["cm"]
    return cm.get_camera_location(), cm.get_camera_rotation()


def hold():
    """Per tick. Visibility is unconditional EXCEPT during a mask case -- w270's bug was that this
    ran before the shot and undid `set_actor_hidden_in_game(True)`, so every mask contained him.
    The transform is written only when the case asks for it, because a per-frame teleport is itself
    a candidate cause of the tearing this run exists to measure."""
    t = _st["target"]
    if t is None:
        return
    th = _st["threat"]
    if _st["force_vis"]:
        try:
            th.set_actor_hidden_in_game(False)
        except Exception as e:
            S["errors"].append("unhide: " + str(e)[:100])
        try:
            _st["comp"].set_hidden_in_game(False)
            _st["comp"].set_visibility(True)
        except Exception:
            pass
    if not _st["write_loc"]:
        return
    loc, rot = t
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


def set_anim(scale):
    if _st["anim"] == scale:
        return
    try:
        _st["comp"].set_editor_property("global_anim_rate_scale", float(scale))
        _st["anim"] = scale
        S.setdefault("anim_readback", {})[str(scale)] = try_get(
            _st["comp"], "global_anim_rate_scale", "unreadable")
    except Exception as e:
        S["errors"].append("anim %s: %s" % (scale, str(e)[:130]))


def _call_project(loc):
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
    cl, cr = cam_pov()
    fwd = unreal.MathLibrary.get_forward_vector(cr)
    n = math.hypot(fwd.x, fwd.y)
    hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
    o = unreal.Vector(cl.x + hx * float(dist), cl.y + hy * float(dist), SUB_Z)
    yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face + YAW_OFF)
    _st["target"] = (o, rot)
    # Place ONCE, with teleport, so the sheet starts from a known position; then leave it alone
    # unless the case is the write-every-tick one.
    try:
        _st["threat"].set_actor_location(o, False, True)
        _st["threat"].set_actor_rotation(rot, False)
    except Exception as e:
        S["errors"].append("place: " + str(e)[:120])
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
            try:
                ai.stop_movement()
                ai_state["stop_movement"] = "ok"
            except Exception as e:
                ai_state["stop_movement"] = str(e)[:90]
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
        try:
            threat.set_actor_tick_enabled(False)
            ai_state["threat_tick"] = False
        except Exception as e:
            ai_state["threat_tick"] = str(e)[:110]

        # Leave the pawn's spotlight exactly as the game authored it: no invented key light.
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            S["light_as_authored"] = {
                "intensity": float(try_get(lights[0], "intensity", -1)) if lights else None,
                "attenuation": float(try_get(lights[0], "attenuation_radius", -1)) if lights else None,
                "inner": float(try_get(lights[0], "inner_cone_angle", -1)) if lights else None,
                "outer": float(try_get(lights[0], "outer_cone_angle", -1)) if lights else None,
            } if lights else None
        except Exception as e:
            S["errors"].append("light read: " + str(e)[:130])

        cl, cr = cam_pov()
        S["stage"] = {
            "pawn": v3(pawn.get_actor_location()), "cam_loc": v3(cl),
            "cam_rot": [round(float(cr.pitch), 2), round(float(cr.yaw), 2),
                        round(float(cr.roll), 2)],
            "threat_spawn": v3(threat.get_actor_location()),
            "ai": ai_state,
            "mesh": str(try_get(cs[0], "skeletal_mesh_asset", "?")),
            "cloth_blend_at_find": try_get(cs[0], "cloth_blend_weight", "unreadable"),
            "anim_rate_at_find": try_get(cs[0], "global_anim_rate_scale", "unreadable"),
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

        tag, blend, nocloth, hidden, anim, write_loc, settle, dist = CASES[_st["idx"]]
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
            set_anim(anim)
            _st["write_loc"] = bool(write_loc)
            _st["force_vis"] = not hidden
            pl = place(dist)
            _st["rec"] = {"tag": tag, "blend": blend, "nocloth": bool(nocloth),
                          "hidden": bool(hidden), "anim_rate": anim,
                          "write_loc": bool(write_loc), "dist_cm": dist,
                          "frame": S["frame"], "place": pl}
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
                S["errors"].append("PROJECTION IMPOSSIBLE: aborted rather than shooting blind")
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
            except Exception as e:
                S["errors"].append("readback %s: %s" % (tag, str(e)[:140]))
            rec["anim_readback"] = try_get(_st["comp"], "global_anim_rate_scale", "unreadable")
            rec["blend_readback"] = try_get(_st["comp"], "cloth_blend_weight", "unreadable")
            rec["nocloth_readback"] = try_get(_st["comp"], "disable_cloth_simulation", "unreadable")
            raw_chest = project(100.0)
            rec["proj_chest_raw"] = raw_chest
            rec["proj_chest"] = norm_of(raw_chest)
            rec["chest_in_frame"] = in_frame(raw_chest)
            try:
                cl, _cr = cam_pov()
                rec["cam_at_shot"] = v3(cl)
            except Exception:
                rec["cam_at_shot"] = None
            # Hide only for a mask case, and only now -- hold() will not undo it.
            try:
                _st["threat"].set_actor_hidden_in_game(bool(hidden))
                rec["hidden_applied"] = bool(hidden)
            except Exception as e:
                S["errors"].append("hide %s: %s" % (tag, str(e)[:120]))
            png = "%s/w271_%s.png" % (OUT, tag)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["png"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
            rec["span"] = measure(tag)
            S["shots"].append(rec)
            L("SHOT %s blend=%.0f nocloth=%s hidden=%s anim=%.1f write=%s err=%.2fcm" % (
                tag, blend, nocloth, hidden, anim, write_loc, rec.get("loc_err_cm", -1)))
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
