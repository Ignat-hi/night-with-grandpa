"""w198_walk.py -- the walking capture: his locomotion, the walk clip held on, the lens behind him.

WHAT THE PREVIOUS FOUR ATTEMPTS MEASURED, so this one does not repeat them:

  w193  captured a world with no navmesh. The Recast tile build finished 287 ms AFTER the last
        screenshot (`build time: 18.96s`), so every frame was of a world where MoveToLocation could
        not plan. "His AI does not move" was the instrument's timing.
  w194  my own probe raised on every call -- `project_point_to_navigation()` in 5.8 wants
        `nav_data` at position 3 -- so the probe read "off-mesh" forever and the harness fell
        through to a no-move capture.
  w196  HE WALKED: `RequestSuccessful`, `status=MOVING`, 9 450 cm of real translation, and the
        park navmesh is 81/81 grid points on-mesh in both worlds. But the camera WAS the player,
        parked 320 cm in front of him, so he escalated Wander -> Charge -> Attack mid-capture.
  w197  `begin_spawn_actor_from_class` does not exist on GameplayStatics, so the free camera was
        never created -- and because the player pawn had already been parked 24 km away, all 12
        frames were of empty park. The move also returned FAILED, because a 3 300 cm leg is longer
        than a reachable path from his spawn.

This one therefore:
  * keeps the player pawn as the camera (the only spawn path that exists) but places it BEHIND him
    along his heading, so he walks away from the lens and never sees it -- Wander is preserved
    instead of escalating;
  * issues SHORT legs (900 cm, the same order as his own wander hops of 744-1 088 cm logged in
    w196) and tries eight directions, taking the first REQUEST_SUCCESSFUL;
  * calls `PlayAnim(Walk)` ONCE, after the path following component is MOVING. That is the seam
    that holds: with the path non-idle the gate computes `bWasPatrolling == true` and
    `WanderIdleSeconds` stays 0, so `bShouldPatrol` stays true and it does not flip back to Idle;
  * measures `head` as the known-good animation liveness control and the feet as the stride signal,
    recording `does_socket_exist` for every probed bone so an unresolved name cannot pass as data.

Writes Saved/shots/w198_*.png and _staging/w198_walk.json.
"""

import unreal
import json
import math
import time

REPORT = r"E:/GNight/_staging/w198_walk.json"
OUT = r"E:/GNight/Saved/shots"
WALK_CLIP = "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"
PAWN_Z = 101.28
LEG_CM = 900.0
CAM_BACK = 640.0
CAM_UP = 110.0
SHOTS = 12
HOLD = 15
NAV_BUDGET_S = 150.0

PROBE_BONES = ["head", "pelvis", "foot.L", "foot.R", "shin.L", "shin.R",
               "hand.L", "hand.R", "spine_02"]

S = {"phase": "boot", "frame": 0, "errors": [], "samples": [], "notes": [],
     "nav": {}, "legs": []}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False, "world": None,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None,
       "t0": None, "dir": (1.0, 0.0), "anim_held": False, "last_move": 0}


def L(m):
    unreal.log("[w198] " + str(m))


def save():
    S["phase"] = _st["phase"]
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def proj(point, extent=600.0):
    try:
        return unreal.NavigationSystemV1.project_point_to_navigation(
            _st["world"], point, None, None,
            query_extent=unreal.Vector(extent, extent, extent))
    except Exception as e:
        S["errors"].append("proj: " + str(e)[:120])
        return None


def proj_in(world, point, extent=600.0):
    """Same call against an explicit world, so the EDITOR bake can be polled before PIE starts.

    w196 did this by accident -- it swept the editor world before begin_play -- and got 81/81 and
    a 9 450 cm walk. w198 went straight to PIE and found no navmesh at all in 150 s. Same call,
    same level; the only difference is whether the editor's own bake had finished. So wait for it
    on purpose instead of racing it.
    """
    try:
        return unreal.NavigationSystemV1.project_point_to_navigation(
            world, point, None, None,
            query_extent=unreal.Vector(extent, extent, extent))
    except Exception:
        return None


def editor_grid_ok(world):
    ok = 0
    for x in (-2000, 0, 2000):
        for y in (-1000, 1000, 2600):
            if proj_in(world, unreal.Vector(float(x), float(y), 114.0), 600.0) is not None:
                ok += 1
    return ok


def status(threat):
    try:
        c = threat.get_controller()
        return str(c.get_move_status()) if c is not None else "no-controller"
    except Exception as e:
        return "raised:" + str(e)[:60]


def cur_anim(threat):
    try:
        a = threat.get_current_anim_sequence()
        return a.get_name() if a is not None else None
    except Exception:
        return None


def try_move(dest):
    try:
        ctrl = _st["threat"].get_controller()
        if ctrl is None:
            return "no-controller"
        return str(ctrl.move_to_location(dest, acceptance_radius=-1.0, stop_on_overlap=True,
                                         use_pathfinding=True,
                                         project_destination_to_navigation=True))
    except Exception as e:
        return "raised:" + str(e)[:130]


def best_leg(origin):
    """Eight headings, SHORT legs, first success wins. Long legs fail: w197's 3 300 cm leg did."""
    best = None
    for k in range(8):
        a = k * math.pi / 4.0
        ux, uy = math.cos(a), math.sin(a)
        raw = unreal.Vector(origin[0] + ux * LEG_CM, origin[1] + uy * LEG_CM, origin[2])
        d = proj(raw, 400.0)
        if d is None:
            continue
        r = try_move(d)
        rec = {"dir_deg": round(math.degrees(a), 1), "dest": v3(d), "result": r}
        S["legs"].append(rec)
        if "SUCCESSFUL" in r:
            best = (ux, uy, d)
            break
    if best is None and S["legs"]:
        # nothing planned: fall back to whatever direction his own Wander picks
        S["notes"].append("no headed leg planned; leaning on his own Wander")
    return best


def place_camera(origin):
    ux, uy = _st["dir"]
    px = origin[0] - ux * CAM_BACK
    py = origin[1] - uy * CAM_BACK
    _st["pawn"].set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    yaw = math.degrees(math.atan2(uy, ux))
    _st["pc"].set_control_rotation(unreal.Rotator(roll=0.0, pitch=-7.0, yaw=yaw))


def pose(comp, origin):
    out = {}
    for name in PROBE_BONES:
        rec = {"e": None, "l": None}
        try:
            rec["e"] = bool(comp.does_socket_exist(name, False))
        except Exception:
            pass
        try:
            l = comp.get_socket_location(name)
            if l is not None:
                rec["l"] = [round(l.x - origin[0], 2), round(l.y - origin[1], 2),
                            round(l.z - origin[2], 2)]
        except Exception:
            pass
        out[name] = rec
    return out


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
        try:
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
            S["editor_world"] = w.get_name() if w else None
            if not S["editor_world"] or "L_ParkNight" not in S["editor_world"]:
                S["errors"].append("WRONG MAP: " + str(S["editor_world"]))
                _st["phase"] = "failed"
                save()
                return
            _st["edworld"] = w
            _st["t0"] = time.time()
            _st["phase"] = "edwait"
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "edwait":
        _st["n"] += 1
        if _st["n"] % 45:
            save()
            return
        el = time.time() - (_st["t0"] or time.time())
        ok = editor_grid_ok(_st["edworld"])
        S.setdefault("edwait", []).append({"t": round(el, 1), "ok": ok})
        L("EDWAIT t=%.0fs editor_grid=%d/9" % (el, ok))
        if ok >= 5 or el > 200.0:
            S["editor_nav_ok"] = ok
            S["editor_nav_wait_s"] = round(el, 1)
            try:
                unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
                _st["t0"] = time.time()
                _st["phase"] = "find"
                L("PIE requested with editor nav %d/9" % ok)
            except Exception as e:
                S["errors"].append("begin_play: " + str(e)[:200])
                _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception as e:
            S["errors"].append("world: " + str(e)[:150])
        if world is None:
            save()
            return
        _st["world"] = world
        S["world"] = world.get_name()
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
            S["paused_after"] = bool(unreal.GameplayStatics.is_game_paused(world))
        except Exception as e:
            S["errors"].append("pause: " + str(e)[:150])
        threat = comp = pawn = pc = None
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
            try:
                if "Threat" in a.get_class().get_name():
                    threat = a
                    break
            except Exception:
                continue
        if threat is not None:
            cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
            comp = cs[0] if cs else None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:120])
        if None in (threat, comp, pawn, pc):
            S["errors"].append("missing actors")
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            _st["light"] = lights[0] if lights else None
            if _st["light"] is not None:
                _st["light"].set_mobility(unreal.ComponentMobility.MOVABLE)
                _st["light"].set_visibility(True)
                _st["light"].set_attenuation_radius(7000.0)
                _st["light"].set_inner_cone_angle(40.0)
                _st["light"].set_outer_cone_angle(62.0)
                _st["light"].set_intensity(6000.0)
        except Exception as e:
            S["errors"].append("light: " + str(e)[:140])
        try:
            SCOPE = unreal.SkeletalMeshComponent
            for s in range(4):
                comp.show_material_section(s, s, True, 0)
            comp.set_cast_shadow(False)
        except Exception as e:
            S["errors"].append("sections: " + str(e)[:120])
        L("FOUND threat=%s paused_before=%s" % (v3(threat.get_actor_location()),
                                                S.get("paused_before")))
        _st["phase"] = "navwait"
        _st["n"] = 0
        save()
        return

    if _st["phase"] == "navwait":
        _st["n"] += 1
        if _st["n"] % 45:
            save()
            return
        el = time.time() - (_st["t0"] or time.time())
        p = proj(_st["threat"].get_actor_location(), 400.0)
        S["nav"].setdefault("polls", []).append({"t": round(el, 1), "ok": p is not None})
        L("NAV t=%.0fs on_mesh=%s" % (el, p is not None))
        if p is not None:
            S["nav"]["ready_after_s"] = round(el, 1)
            leg = best_leg(v3(_st["threat"].get_actor_location()))
            if leg is not None:
                _st["dir"] = (leg[0], leg[1])
            S["first_leg"] = v3(leg[2]) if leg else None
            _st["phase"] = "shoot"
            _st["i"] = 0
            _st["wait"] = 0
            _st["last_move"] = f
        elif el > NAV_BUDGET_S:
            S["errors"].append("navmesh never ready in %.0fs" % el)
            _st["phase"] = "done"
        save()
        return

    if _st["phase"] == "shoot":
        if _st["i"] >= SHOTS:
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        o = _st["threat"].get_actor_location()
        place_camera(v3(o))
        # hold the walk clip: only once the path following component is actually moving, which is
        # the state in which the gate keeps it (WanderIdleSeconds stays 0 while moving).
        if not _st["anim_held"] and "Moving" in status(_st["threat"]):
            seq = unreal.load_asset(WALK_CLIP)
            if seq is not None:
                try:
                    _st["threat"].play_anim(seq, True)
                    _st["anim_held"] = True
                    S["anim_held_when"] = cur_anim(_st["threat"])
                    L("HELD walk clip at status=%s live=%s"
                      % (status(_st["threat"]), cur_anim(_st["threat"])))
                except Exception as e:
                    S["errors"].append("play_anim: " + str(e)[:150])
        # re-issue when he stops
        if f - _st["last_move"] > 60:
            if "Moving" not in status(_st["threat"]):
                leg = best_leg(v3(o))
                if leg is not None:
                    _st["dir"] = (leg[0], leg[1])
                S.setdefault("reissues", []).append({"frame": f, "leg": bool(leg)})
                L("REISSUE leg=%s" % (leg is not None))
            _st["last_move"] = f
        _st["wait"] += 1
        if _st["wait"] < HOLD:
            save()
            return
        if _st["busy"]:
            return
        png = "%s/w198_%02d.png" % (OUT, _st["i"])
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["samples"].append({"label": "w198_%02d" % _st["i"], "png": png,
                                 "loc": v3(o), "status": status(_st["threat"]),
                                 "anim": cur_anim(_st["threat"]),
                                 "dir": [round(_st["dir"][0], 3), round(_st["dir"][1], 3)],
                                 "pose": pose(_st["comp"], v3(o))})
            L("SHOT %02d loc=%s anim=%s status=%s"
              % (_st["i"], v3(o), cur_anim(_st["threat"]), status(_st["threat"])))
        except Exception as e:
            S["errors"].append("shot: " + str(e)[:150])
        _st["busy"] = False
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 25:
            save()
            return
        try:
            for s in range(4):
                try:
                    _st["comp"].show_material_section(s, s, True, 0)
                except Exception:
                    pass
            _st["comp"].set_cast_shadow(True)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:150])
        _st["phase"] = "done"
        L("DONE samples=%d errors=%d" % (len(S["samples"]), len(S["errors"])))
        save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"].append("tick registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-400:])
    save()
