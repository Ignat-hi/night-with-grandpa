"""w194_walk.py -- the walking capture, finally with a navmesh under it.

WHY w188/w190/w192/w193 ALL MEASURED 0.00 cm OF LOCOMOTION, and it was never the AI:

    w193 00:03:29.550  LogNavigationDataBuild: RebuildAll building NavData ... agent radius 44.0
    w193 00:03:33.024  [GNLog] threat nav projection FAILED (attempt 1/60) requested=(0,2600,123)
                       reason=no-polygon-within-max-ladder-extent - the Recast bake may still be
                       running
    w193 00:03:48.251  [w193] DONE samples=8          <- capture over
    w193 00:03:48.538  FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build time: 18.96s

The bake finishes 287 ms AFTER the last screenshot. Every frame w188..w193 produced was taken in a
world with no navigation mesh at all, so `AAIController::MoveToLocation` could not plan anything and
`UpdateMovement` issued nothing. "His AI does not move" was a property of the instrument's timing.

So this harness:
  * WAITS for the bake instead of sleeping a fixed number of frames. Readiness is measured with
    `project_point_to_navigation` at the threat's own location with an EXPLICIT query extent --
    the project's own trap 6 is that the default extent is (0,0,0) and a zero extent matches
    nothing, which is how 1681 "no floor" probes once came back empty on a level that bakes fine.
  * Probes the spawn point separately and REPAIRS it only if it is genuinely off-mesh, recording
    the offset that worked. (A capture harness may move the actor; the product may not.)
  * Drives locomotion through `AAIController::MoveToLocation` -- the exact function GNThreat.cpp
    calls at :1967/:1987/:2008/:2034 -- so the walk is produced by the real movement system and the
    C++ animation gate sees what it always sees: a non-idle path following component.
  * Measures the FEET. A walk moves foot.L/foot.R by tens of centimetres; Idle keeps them within
    ~2 cm. That is the instrument that distinguishes "a clip was requested" from "a clip is playing",
    which is the specific mistake w192 made.

Writes Saved/shots/w194_*.png and _staging/w194_walk.json.
"""

import unreal
import os
import json
import math
import time

if getattr(unreal, "_w194_owner", None) is not None:
    unreal.log("[w194] second execution ignored")
    raise SystemExit
unreal._w194_owner = "w194_walk"

OUT = r"E:/GNight/Saved/shots"
REPORT = r"E:/GNight/_staging/w194_walk.json"
PAWN_Z = 101.28
DIST = 320.0
SHOTS = 12
HOLD = 14
NAV_WAIT_MAX_S = 180.0

BONES = ["head", "neck", "spine_03", "spine_02", "spine_01", "pelvis",
         "hand.L", "hand.R", "foot.L", "foot.R", "shin.L", "shin.R",
         "upperarm.L", "upperarm.R", "clavicle.L", "clavicle.R"]

S = {"frame": 0, "phase": "boot", "errors": [], "samples": [], "notes": [],
     "nav": {}, "clock": [], "branch": None}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False, "world": None,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None,
       "t0": None, "nav_ready": False, "walk_dest": None, "last_move_at": 0}


def L(m):
    unreal.log("[w194] " + str(m))


def save():
    try:
        S["phase"] = _st["phase"]
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


def gw():
    try:
        return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    except Exception as e:
        S["errors"].append("get_game_world: " + str(e)[:150])
        return None


def v3(v):
    try:
        return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
    except Exception:
        return None


def clock(world):
    try:
        return round(float(unreal.GameplayStatics.get_time_seconds(world)), 3)
    except Exception:
        return None


def project_on_mesh(world, point, extent_cm):
    """Project with an EXPLICIT extent. Trap 6: the default is (0,0,0) and matches nothing."""
    try:
        nav = unreal.NavigationSystemV1.get_navigation_system(world)
    except Exception:
        nav = None
    if nav is None:
        return None, "no-navigation-system"
    ext = unreal.Vector(float(extent_cm), float(extent_cm), float(extent_cm))
    try:
        p = unreal.NavigationSystemV1.project_point_to_navigation(
            world, point, query_extent=ext)
        if p is not None:
            return p, "ok"
    except Exception as e:
        return None, "raised:" + str(e)[:120]
    # retry with positional form in case the keyword name differs on this build
    try:
        p = unreal.NavigationSystemV1.project_point_to_navigation(world, point, ext)
        if p is not None:
            return p, "ok-positional"
    except Exception as e:
        return None, "raised-pos:" + str(e)[:120]
    return None, "none"


def stand(pawn, pc, target, dist):
    px = target[0] + dist
    py = target[1]
    pawn.set_actor_location(unreal.Vector(px, py, PAWN_Z), False, False)
    pc.set_control_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0))


def pose_local(comp, origin):
    out = {}
    for name in BONES:
        try:
            l = comp.get_socket_location(name)
        except Exception:
            continue
        if l is None:
            continue
        out[name] = [round(l.x - origin[0], 2), round(l.y - origin[1], 2),
                     round(l.z - origin[2], 2)]
    return out


def issue_move(threat, dest):
    """Call the same AAIController::MoveToLocation that GNThreat.cpp calls at :1967."""
    info = {"dest": v3(dest), "call": None, "result": None}
    ctrl = None
    try:
        ctrl = threat.get_controller()
    except Exception as e:
        info["call"] = "get_controller raised: " + str(e)[:140]
        return info
    if ctrl is None:
        info["call"] = "no controller (AAIControllerClass not applied, or pawn unpossessed)"
        return info
    info["controller"] = ctrl.get_class().get_name()
    for label, fn in (
        ("kw", lambda: ctrl.move_to_location(dest, acceptance_radius=-1.0,
                                            stop_on_overlap=True, use_pathfinding=True,
                                            project_destination_to_navigation=True)),
        ("pos2", lambda: ctrl.move_to_location(dest, -1.0)),
        ("pos1", lambda: ctrl.move_to_location(dest)),
    ):
        try:
            r = fn()
            info["call"] = label
            info["result"] = str(r)
            break
        except Exception as e:
            info["call"] = label + " raised: " + str(e)[:160]
    try:
        info["move_status"] = str(ctrl.get_move_status())
    except Exception:
        pass
    return info


def move_status(threat):
    try:
        ctrl = threat.get_controller()
        if ctrl is None:
            return "no-controller"
        return str(ctrl.get_move_status())
    except Exception as e:
        return "raised:" + str(e)[:80]


def shoot(label, origin):
    stand(_st["pawn"], _st["pc"], origin, DIST)
    try:
        _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
    except Exception:
        pass
    png = os.path.join(OUT, "w194_%s.png" % label)
    pose = pose_local(_st["comp"], origin)
    _st["busy"] = True
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        S["samples"].append({"label": "w194_" + label, "png": png, "frame": S["frame"],
                             "threat_loc": origin, "clock_s": clock(_st["world"]),
                             "pose_local": pose, "move_status": move_status(_st["threat"])})
        L("SHOT %s loc=%s clock=%s status=%s"
          % (label, origin, clock(_st["world"]), move_status(_st["threat"])))
    except Exception as e:
        S["errors"].append("shot %s: %s" % (label, str(e)[:160]))
    _st["busy"] = False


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
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            _st["phase"] = "find"
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "find":
        world = gw()
        if world is None:
            save()
            return
        _st["world"] = world
        _st["t0"] = time.time()
        S["game_world"] = world.get_name()
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
            S["paused_after"] = bool(unreal.GameplayStatics.is_game_paused(world))
        except Exception as e:
            S["errors"].append("pause probe: " + str(e)[:200])
        threat = comp = pawn = pc = None
        try:
            for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor):
                try:
                    if "Threat" in a.get_class().get_name():
                        threat = a
                        break
                except Exception:
                    continue
        except Exception as e:
            S["errors"].append("actors: " + str(e)[:150])
        if threat is not None:
            comps = threat.get_components_by_class(unreal.SkeletalMeshComponent)
            comp = comps[0] if comps else None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        if threat is None or comp is None or pawn is None or pc is None:
            S["errors"].append("missing threat=%s comp=%s pawn=%s pc=%s"
                               % (threat is not None, comp is not None,
                                  pawn is not None, pc is not None))
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        S["threat_class"] = threat.get_class().get_name()
        try:
            S["has_controller"] = threat.get_controller() is not None
            if S["has_controller"]:
                S["controller_class"] = threat.get_controller().get_class().get_name()
        except Exception as e:
            S["errors"].append("controller probe: " + str(e)[:140])
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            _st["light"] = lights[0] if lights else None
        except Exception as e:
            S["errors"].append("light: " + str(e)[:120])
        S["threat_start_loc"] = v3(threat.get_actor_location())
        L("FOUND world=%s paused_before=%s controller=%s"
          % (S["game_world"], S.get("paused_before"), S.get("controller_class")))
        _st["phase"] = "navwait"
        _st["n"] = 0
        save()
        return

    # ---------------------------------------------------------------- wait for the Recast bake
    if _st["phase"] == "navwait":
        _st["n"] += 1
        try:
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        elapsed = time.time() - (_st["t0"] or time.time())
        origin = v3(_st["threat"].get_actor_location())
        if _st["n"] % 60 == 0 or _st["n"] == 1:
            p, why = project_on_mesh(_st["world"], unreal.Vector(*origin), 200.0)
            S["nav"]["probe_%d" % _st["n"]] = {"loc": origin, "ok": p is not None,
                                               "why": why, "at_s": round(elapsed, 2)}
            L("NAVWAIT n=%d t=%.1fs on_mesh=%s why=%s" % (_st["n"], elapsed, p is not None, why))
            if p is not None:
                _st["nav_ready"] = True
                S["nav_ready_after_s"] = round(elapsed, 2)
                S["nav_ready_at_frame"] = f
                _st["phase"] = "stage"
                _st["n"] = 0
                save()
                return
        if elapsed > NAV_WAIT_MAX_S:
            S["nav_timeout_s"] = round(elapsed, 2)
            S["errors"].append("navmesh never came up at the threat's location within %.0fs"
                               % NAV_WAIT_MAX_S)
            _st["phase"] = "stage"
            _st["n"] = 0
        save()
        return

    # ---------------------------------------------------------------- place him, then walk
    if _st["phase"] == "stage":
        _st["n"] += 1
        if _st["n"] < 5:
            save()
            return
        origin = v3(_st["threat"].get_actor_location())
        p, why = project_on_mesh(_st["world"], unreal.Vector(*origin), 200.0)
        S["nav"]["spawn_probe"] = {"loc": origin, "ok": p is not None, "why": why}
        if p is not None:
            S["spawn_on_mesh"] = True
            S["spawn_repaired"] = False
        else:
            # A capture harness may relocate the actor; the product may not. Try a ring of offsets
            # so the walk starts on a real polygon, and record the one that worked.
            S["spawn_on_mesh"] = False
            cand = None
            for r in (100.0, 250.0, 500.0, 900.0, 1400.0):
                for k in range(8):
                    a = k * math.pi / 4.0
                    q = unreal.Vector(origin[0] + r * math.cos(a),
                                      origin[1] + r * math.sin(a), origin[2])
                    pp, _ = project_on_mesh(_st["world"], q, 200.0)
                    if pp is not None:
                        cand = [round(pp.x, 2), round(pp.y, 2), round(pp.z, 2)]
                        S["spawn_repair_offset_cm"] = round(r, 1)
                        break
                if cand is not None:
                    break
            if cand is None:
                S["errors"].append("no on-mesh point within 1400 cm of the spawn")
                _st["phase"] = "shoot"
                _st["i"] = 0
                _st["wait"] = 0
                save()
                return
            _st["threat"].set_actor_location(unreal.Vector(*cand), False, False)
            S["spawn_repaired"] = True
            S["spawn_repaired_to"] = cand
            L("SPAWN REPAIRED -> %s (offset %.0f cm)" % (cand, S["spawn_repair_offset_cm"]))
            origin = cand
        # destination: a long straight leg, so the walk lasts the whole capture instead of being
        # one wander hop of a few metres.
        dest = unreal.Vector(origin[0] - 1800.0, origin[1] - 1800.0, origin[2])
        dp, dwhy = project_on_mesh(_st["world"], dest, 400.0)
        if dp is not None:
            dest = dp
            S["dest_projected"] = True
        else:
            S["dest_projected"] = False
            S["dest_project_why"] = dwhy
        _st["walk_dest"] = dest
        S["walk_dest"] = v3(dest)
        S["walk_start_loc"] = origin
        S["move"] = issue_move(_st["threat"], dest)
        L("MOVE " + json.dumps(S["move"], default=str)[:500])
        try:
            for s in range(4):
                _st["comp"].show_material_section(s, s, True, 0)
            _st["comp"].set_cast_shadow(False)
        except Exception as e:
            S["errors"].append("section setup: " + str(e)[:140])
        try:
            c = _st["light"]
            if c is not None:
                c.set_mobility(unreal.ComponentMobility.MOVABLE)
                c.set_visibility(True)
                c.set_attenuation_radius(6000.0)
                c.set_inner_cone_angle(45.0)
                c.set_outer_cone_angle(70.0)
                c.set_intensity(3000.0)
        except Exception as e:
            S["errors"].append("light setup: " + str(e)[:140])
        _st["phase"] = "shoot"
        _st["i"] = 0
        _st["wait"] = 0
        _st["last_move_at"] = f
        save()
        return

    if _st["phase"] == "shoot":
        if _st["i"] >= SHOTS:
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        origin = v3(_st["threat"].get_actor_location())
        try:
            stand(_st["pawn"], _st["pc"], origin, DIST)
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        # keep one long uninterrupted leg: if the path completes mid-capture, re-issue a fresh leg
        # in the same direction rather than letting Wander pick a 3 m hop.
        if _st["i"] > 0 and f - _st["last_move_at"] > 60:
            st = move_status(_st["threat"])
            if "Moving" not in st:
                d = _st["walk_dest"]
                nd, _ = project_on_mesh(_st["world"],
                                        unreal.Vector(d.x - 1500.0, d.y - 1500.0, d.z), 400.0)
                if nd is not None:
                    _st["walk_dest"] = nd
                mid = issue_move(_st["threat"], _st["walk_dest"])
                S.setdefault("reissues", []).append(mid)
                L("REISSUE status=%s %s" % (st, json.dumps(mid, default=str)[:300]))
            _st["last_move_at"] = f
        _st["wait"] += 1
        if _st["wait"] < HOLD:
            save()
            return
        if _st["busy"]:
            return
        shoot("%02d" % _st["i"], origin)
        _st["i"] += 1
        _st["wait"] = 0
        save()
        return

    if _st["phase"] == "flush":
        _st["n"] += 1
        if _st["n"] < 30:
            save()
            return
        try:
            for s in range(4):
                try:
                    _st["comp"].show_material_section(s, s, True, 0)
                except Exception:
                    pass
            _st["comp"].set_cast_shadow(True)
            if _st["light"] is not None:
                _st["light"].set_intensity(0.0)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:150])
        _st["phase"] = "done"
        L("DONE samples=%d errors=%d" % (len(S["samples"]), len(S["errors"])))
        save()
        return


try:
    unreal.register_slate_post_tick_callback(on_tick)
    S["notes"].append("tick callback registered")
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-500:])
    save()
