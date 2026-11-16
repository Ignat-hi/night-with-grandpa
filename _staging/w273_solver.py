"""w273_maxdistance.py -- is the comb-teeth tear the MaxDistance budget?

WHAT w271 ESTABLISHED, and why this run exists.

  f_frozen_sim      anim clock frozen at 0.0, NO per-tick transform write, game lighting
                    -> THREE ROWS OF UNIFORM COMB-TEETH SLITS at constant heights across the
                       lower garment (frame: _staging/w271_crop_f_frozen_sim.png)
  f_frozen_nocloth  identical placement, bDisableClothSimulation -> count=0, smooth sheet,
                    intact, only the AUTHORED hem tatters
  f_hold_sim        per-tick teleport        -> same tears, span 57.33 x 147.69 x 74.94 cm
  f_anim_sim        animation running        -> same tears, span 60.48 x 147.78 x 75.54 cm
  f_frozen_rigid    cloth_blend_weight = 0   -> same as nocloth

So neither the harness teleport nor animation drag causes it: the tear is the solver's own output,
and the sim buffer never explodes (147 cm in every case, never metres).

THE SUSPECT IS THE BUDGET, AND IT IS DOCUMENTED IN THIS REPO. `ApplyClothMaxDistance`'s own
contract (GNClothCollectionAuthor.h:376-397) says the authored range is 0..100 cm, "i.e. a hem
vertex could sit a metre from its animated position", that the measured sheet "spanned 144 cm in Y
against a 47 cm rest box", that section 2 is "55.7 % skinned (0xffff) and 44.3 % following the
sheet, SO THE SEAM BETWEEN THEM IS WHAT RENDERS AS METRE-SCALE PLATES", and that "a budget small
enough to hold the sheet on the body closes the seam while keeping the simulation live".

Today's buffer spans 147.17 cm. That is the pre-fix number, and AGENTS.md's w98 row records the
live asset as `maxdistance_high=100 maxdistance_hem_cm=60` -- i.e. the range the contract calls the
defect. The repair entry point exists and, as far as the record shows, was never applied.

WHAT THIS RUN DOES, in one editor session so the before/after share the same instrument:
  1. CensusClothAsset(CA_GN_Cloak)      -- the budget as it stands, in the asset's own words.
  2. ApplyClothMaxDistance(0, HIGH)     -- rebuild the model with a budget that holds the sheet.
  3. PIE and shoot the SAME three frames w271 shot: sim at 330, sim at 230, cloth-disabled control.
     Anim clock frozen, no per-tick transform writes, game lighting, mask-free.

HIGH = 12 cm on a 100 cm scale, with the authored hem weight 0.6, gives a ~7 cm hem budget: tight
enough that a hem vertex cannot separate from its neighbour by a hand's width, loose enough that the
sheet still moves. If the tears close, the number is tuneable; if they do not, the budget is not the
mechanism and the mapping/seam lane is next.

Writes _staging/w273_maxdistance.json and Saved/shots/w273_g_*.png.
"""

import json
import math
import os

import unreal

OUT = "E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w273_maxdistance.json"

ASSET = "/Game/GN_Character/CA_GN_Cloak"
LOW_CM = 0.0
HIGH_CM = 12.0

GAP_FRAMES = 12
GATE_LO, GATE_HI = 0.06, 0.94
MAX_REPLACE = 2
SUB_Z = 116.0
YAW_OFF = 34.0

# tag, blend, disable_cloth, anim_scale, settle, dist_cm
CASES = [
    ("g_sim_330", 1.0, False, 0.0, 200, 330.0),
    ("g_nocloth_330", 1.0, True, 0.0, 60, 330.0),
    ("g_sim_230", 1.0, False, 0.0, 90, 230.0),
]

S = {"phase": "boot", "frame": 0, "errors": [], "shots": [], "asset": {}}
_st = {"phase": "boot", "n": 0, "busy": False, "world": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "cm": None, "idx": 0, "step": "prep", "target": None,
       "blend": None, "nocloth": None, "anim": None, "rec": None, "dist": None, "retries": 0}


def L(m):
    unreal.log("[w273] " + str(m))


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


def flatten(ret):
    """UFUNCTIONs here return FGNClothAuthorResult, and the ones with an FString& out param come
    back as a tuple. Record both shapes verbatim rather than guessing which one this build uses."""
    parts = ret if isinstance(ret, (tuple, list)) else (ret,)
    out = []
    for p in parts:
        if isinstance(p, str):
            out.append(p)
            continue
        d = {}
        for f in ("passed", "b_passed", "failures", "notes", "stages", "numbers"):
            try:
                val = getattr(p, f)
            except Exception:
                continue
            d[f] = str(val)[:4000] if not isinstance(val, (int, float, bool, str)) else val
        out.append(d if d else str(p)[:2000])
    return out


def hold():
    t = _st["target"]
    if t is None:
        return
    th = _st["threat"]
    try:
        th.set_actor_hidden_in_game(False)
    except Exception:
        pass
    try:
        _st["comp"].set_hidden_in_game(False)
        _st["comp"].set_visibility(True)
    except Exception:
        pass


def cam_pov():
    cm = _st["cm"]
    return cm.get_camera_location(), cm.get_camera_rotation()


def place(dist):
    cl, cr = cam_pov()
    fwd = unreal.MathLibrary.get_forward_vector(cr)
    n = math.hypot(fwd.x, fwd.y)
    hx, hy = (fwd.x / n, fwd.y / n) if n > 1e-4 else (1.0, 0.0)
    o = unreal.Vector(cl.x + hx * float(dist), cl.y + hy * float(dist), SUB_Z)
    yaw_face = math.degrees(math.atan2(cl.x - o.x, -(cl.y - o.y)))
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw_face + YAW_OFF)
    _st["target"] = (o, rot)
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
    pc = _st["pc"]
    last = None
    res = None
    for args in ((pc, unreal.Vector(loc.x, loc.y, loc.z + float(zoff)), False),
                 (pc, unreal.Vector(loc.x, loc.y, loc.z + float(zoff)))):
        try:
            res = unreal.GameplayStatics.project_world_to_screen(*args)
            last = None
            break
        except Exception as e:
            last = e
    if last is not None:
        S["errors"].append("project z%.0f: %s" % (zoff, str(last)[:160]))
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


def do_asset():
    """Census, then write the SOLVER group (dt 0.01667 / 4 substeps), then census again.
    w272 proved the MaxDistance budget is a real lever (0..100 -> 0..12 closed the three big
    comb rows); the census it printed also showed solver_time_step=0.033 / substeps=1, i.e. the
    engine defaults, while ConfigureClothSolver's own contract says the authored pair is
    0.01667/4 and that a Build which does not carry a valid solver element silently reverts it.
    A 33 ms single-substep solve is the coarsest possible integration for a distance-constrained
    sheet, so the residual notches are tested against it next."""
    try:
        S["asset"]["census"] = flatten(unreal.GNClothAuthorLibrary.census_cloth_asset(ASSET))
    except Exception as e:
        S["asset"]["census"] = ["FAILED: " + str(e)[:400]]
    try:
        ret = unreal.GNClothAuthorLibrary.configure_cloth_solver(ASSET)
    except Exception as e:
        S["asset"]["apply"] = ["FAILED: " + str(e)[:400]]
        save()
        return
    S["asset"]["apply"] = flatten(ret)
    try:
        S["asset"]["census_after"] = flatten(
            unreal.GNClothAuthorLibrary.census_cloth_asset(ASSET))
    except Exception as e:
        S["asset"]["census_after"] = ["FAILED: " + str(e)[:400]]
    save()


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
        if _st["n"] == 8:
            do_asset()
        if _st["n"] < 25:
            save()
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
            S["errors"].append("missing actors")
            _st["phase"] = "failed"
            save()
            return
        cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
        if not cs:
            S["errors"].append("no SkeletalMeshComponent")
            _st["phase"] = "failed"
            save()
            return
        _st.update({"threat": threat, "comp": cs[0], "pawn": pawn, "pc": pc, "cm": cm})
        ai_state = {}
        try:
            ai = threat.get_controller()
        except Exception as e:
            ai = None
            ai_state["get_controller"] = str(e)[:110]
        if ai is not None:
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
        cl, cr = cam_pov()
        S["stage"] = {"pawn": v3(pawn.get_actor_location()), "cam_loc": v3(cl),
                      "cam_rot": [round(float(cr.pitch), 2), round(float(cr.yaw), 2),
                                  round(float(cr.roll), 2)],
                      "threat_spawn": v3(threat.get_actor_location()), "ai": ai_state,
                      "mesh": str(try_get(cs[0], "skeletal_mesh_asset", "?")),
                      "blend_at_find": try_get(cs[0], "cloth_blend_weight", "unreadable")}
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

        tag, blend, nocloth, anim, settle, dist = CASES[_st["idx"]]

        if _st["step"] == "gap":
            _st["n"] += 1
            if _st["n"] < GAP_FRAMES:
                save()
                return
            _st["step"] = "prep"
            _st["n"] = 0
            _st["idx"] += 1
            _st["retries"] = 0
            save()
            return

        if _st["step"] == "prep":
            try:
                _st["comp"].set_editor_property("cloth_blend_weight", float(blend))
            except Exception as e:
                S["errors"].append("blend: " + str(e)[:110])
            try:
                _st["comp"].set_editor_property("disable_cloth_simulation", bool(nocloth))
            except Exception as e:
                S["errors"].append("nocloth: " + str(e)[:110])
            try:
                _st["comp"].set_editor_property("global_anim_rate_scale", float(anim))
            except Exception as e:
                S["errors"].append("anim: " + str(e)[:110])
            pl = place(dist)
            _st["rec"] = {"tag": tag, "blend": blend, "nocloth": bool(nocloth), "anim_rate": anim,
                          "dist_cm": dist, "frame": S["frame"], "place": pl}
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
            if not in_frame(chest) and _st["retries"] < MAX_REPLACE:
                _st["retries"] += 1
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
                rec["actual"] = v3(a_loc)
                want = rec["place"]["want"]
                rec["loc_err_cm"] = round(math.dist(
                    (a_loc.x, a_loc.y, a_loc.z), (want[0], want[1], want[2])), 2)
            except Exception as e:
                S["errors"].append("readback: " + str(e)[:120])
            rec["anim_readback"] = try_get(_st["comp"], "global_anim_rate_scale", "unreadable")
            rec["blend_readback"] = try_get(_st["comp"], "cloth_blend_weight", "unreadable")
            rec["nocloth_readback"] = try_get(_st["comp"], "disable_cloth_simulation", "unreadable")
            chest = project(100.0)
            rec["proj_chest"] = norm_of(chest)
            rec["chest_in_frame"] = in_frame(chest)
            png = "%s/w273_%s.png" % (OUT, tag)
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
                rec["png"] = png
            except Exception as e:
                S["errors"].append("shot %s: %s" % (tag, str(e)[:140]))
            rec["span"] = measure(tag)
            S["shots"].append(rec)
            L("SHOT %s blend=%.0f nocloth=%s anim=%.1f err=%.2fcm" % (
                tag, blend, nocloth, anim, rec.get("loc_err_cm", -1)))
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
