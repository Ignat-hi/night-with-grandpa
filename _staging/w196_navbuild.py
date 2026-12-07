"""w196_navbuild.py -- can the park produce a navmesh, and if so, walk on it.

WHAT IS MEASURED SO FAR, and each line is from a command this session:
  * `NavMeshBounds_Park` origin (0,0,100) extent (6000,6000,1000) -- the volume COVERS the threat
    spawn at (0,2600,114). "The bounds do not cover the spawn" is therefore not the explanation.
  * In the EDITOR world, `project_point_to_navigation(world, p, None, None, query_extent=...)`
    returns None for 81/81 grid points across +-4000 cm, at 600 cm extent. The park navmesh is empty
    or absent in the editor.
  * In PIE (w194), the GAME's own retry loop -- `GNProjectMoveDestination`, 60 attempts, 8 s apart,
    480 s total, rungs 200/600/1500 cm -- reported `no-polygon-within-max-ladder-extent` at
    `requested=(0,2600,114)` on EVERY attempt, then logged `GAVE UP ... This is a real level fault`.

So the question is no longer "why does the AI not move". It is "does this level bake a navmesh at
all". This script asks it in the only order that can answer it:

  1. EDITOR world: probe a grid (control), then call the nav system's own Build() if it exists,
     then poll the same grid until it changes or the budget runs out. This separates "no bake was
     ever requested" from "a bake ran and produced nothing".
  2. PIE: probe the same points with the same call. If the editor build worked, PIE must inherit it.
  3. Only if a polygon exists under him: issue `AAIController::MoveToLocation` (the exact call
     GNThreat.cpp makes at :1967) and capture. A walk produced any other way would not exercise the
     C++ animation gate, which is the whole reason the walk clip never plays.

Read-only apart from the navigation build. Writes _staging/w196_navbuild.json.
"""

import unreal
import json
import math
import time

REPORT = r"E:/GNight/_staging/w196_navbuild.json"
OUT = r"E:/GNight/Saved/shots"
PAWN_Z = 101.28
DIST = 320.0
GRID = range(-4000, 4001, 1000)
BUILD_BUDGET_S = 180.0
PIE_BUDGET_S = 120.0
SHOTS = 10
HOLD = 14

BONES = ["head", "pelvis", "foot.L", "foot.R", "shin.L", "shin.R",
         "hand.L", "hand.R", "spine_02", "neck"]

S = {"phase": "boot", "frame": 0, "errors": [], "samples": [], "editor": {},
     "pie": {}, "build": {}, "notes": []}
_st = {"phase": "boot", "n": 0, "i": 0, "wait": 0, "busy": False, "world": None,
       "edworld": None, "nav": None, "t0": None, "rebuild_calls": [], "build_started": False,
       "threat": None, "comp": None, "pawn": None, "pc": None, "light": None,
       "dest": None, "last_move": 0}


def L(m):
    unreal.log("[w196] " + str(m))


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


def proj(world, point, extent=600.0):
    """Measured signature: (world_context, point, nav_data, filter_class, query_extent=...)."""
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            world, point, None, None,
            query_extent=unreal.Vector(extent, extent, extent))
        return r
    except Exception as e:
        S["errors"].append("proj: " + str(e)[:140])
        return None


def sweep(world, extent=600.0):
    ok = 0
    tot = 0
    hits = []
    for x in GRID:
        for y in GRID:
            tot += 1
            r = proj(world, unreal.Vector(float(x), float(y), 114.0), extent)
            if r is not None:
                ok += 1
                hits.append([x, y, round(r.z, 1)])
    return {"ok": ok, "total": tot, "pct": round(100.0 * ok / max(1, tot), 1), "hits": hits[:40]}


def nav_system(world):
    try:
        return unreal.NavigationSystemV1.get_navigation_system(world)
    except Exception as e:
        S["errors"].append("nav system: " + str(e)[:140])
        return None


def try_build(nav):
    """Call whatever build entry point this build exposes, and record which one existed."""
    if nav is None:
        return
    names = [m for m in dir(nav) if ("build" in m.lower() or "rebuild" in m.lower())]
    S["build"]["methods_seen"] = names
    L("build methods on nav system: %s" % names)
    for cand in ("build", "rebuild_all", "rebuild_dirty_areas", "on_navigation_bounds_updated"):
        fn = getattr(nav, cand, None)
        if fn is None:
            continue
        try:
            if cand == "on_navigation_bounds_updated":
                b = unreal.Box()
                try:
                    b.min = unreal.Vector(-7000.0, -7000.0, -2000.0)
                    b.max = unreal.Vector(7000.0, 7000.0, 3000.0)
                except Exception:
                    pass
                fn(b)
            else:
                fn()
            _st["rebuild_calls"].append(cand)
            S["build"]["called"] = cand
            L("called %s()" % cand)
        except Exception as e:
            S["build"].setdefault("raised", {})[cand] = str(e)[:180]
            L("%s() raised: %s" % (cand, str(e)[:180]))


def stand(pawn, pc, target, dist):
    pawn.set_actor_location(unreal.Vector(target[0] + dist, target[1], PAWN_Z), False, False)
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
        out[name] = [round(l.x - origin[0], 2), round(l.y - origin[1], 2), round(l.z - origin[2], 2)]
    return out


def move_status(threat):
    try:
        c = threat.get_controller()
        return str(c.get_move_status()) if c is not None else "no-controller"
    except Exception as e:
        return "raised:" + str(e)[:70]


def issue_move(threat, dest):
    info = {"dest": v3(dest)}
    try:
        ctrl = threat.get_controller()
    except Exception as e:
        info["call"] = "get_controller raised: " + str(e)[:140]
        return info
    if ctrl is None:
        info["call"] = "no controller"
        return info
    info["controller"] = ctrl.get_class().get_name()
    for label, fn in (("kw", lambda: ctrl.move_to_location(
                          dest, acceptance_radius=-1.0, stop_on_overlap=True,
                          use_pathfinding=True, project_destination_to_navigation=True)),
                      ("pos2", lambda: ctrl.move_to_location(dest, -1.0)),
                      ("pos1", lambda: ctrl.move_to_location(dest))):
        try:
            r = fn()
            info["call"] = label
            info["result"] = str(r)
            break
        except Exception as e:
            info["call"] = label + " raised: " + str(e)[:170]
    info["status_after"] = move_status(threat)
    return info


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    # ---------------------------------------------------------------- editor world: can it bake?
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
            _st["nav"] = nav_system(w)
            S["editor"]["before"] = sweep(w)
            L("EDITOR before: %d/%d on-mesh" % (S["editor"]["before"]["ok"],
                                                S["editor"]["before"]["total"]))
            try_build(_st["nav"])
            _st["t0"] = time.time()
            _st["build_started"] = True
            _st["phase"] = "editorbuild"
        except Exception:
            import traceback
            S["errors"].append("boot: " + traceback.format_exc()[-300:])
            _st["phase"] = "failed"
        save()
        return

    if _st["phase"] == "editorbuild":
        _st["n"] += 1
        if _st["n"] % 300:
            save()
            return
        el = time.time() - (_st["t0"] or time.time())
        sw = sweep(_st["edworld"])
        S["editor"]["t%d" % int(el)] = {"ok": sw["ok"], "pct": sw["pct"]}
        L("EDITOR BUILD t=%.0fs on_mesh=%d/%d (%.1f%%)" % (el, sw["ok"], sw["total"], sw["pct"]))
        if sw["ok"] > 0 or el > BUILD_BUDGET_S:
            S["editor"]["after"] = sw
            S["editor"]["baked"] = sw["ok"] > 0
            _st["phase"] = "begin"
        save()
        return

    if _st["phase"] == "begin":
        try:
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            _st["t0"] = time.time()
            _st["phase"] = "find"
            L("PIE requested (editor bake=%s)" % S["editor"].get("baked"))
        except Exception as e:
            S["errors"].append("begin_play: " + str(e)[:200])
            _st["phase"] = "failed"
        save()
        return

    # ---------------------------------------------------------------- PIE
    if _st["phase"] == "find":
        world = None
        try:
            world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        except Exception as e:
            S["errors"].append("game world: " + str(e)[:150])
        if world is None:
            save()
            return
        _st["world"] = world
        S["pie"]["world"] = world.get_name()
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
            S["paused_after"] = bool(unreal.GameplayStatics.is_game_paused(world))
        except Exception as e:
            S["errors"].append("pause: " + str(e)[:150])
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
            cs = threat.get_components_by_class(unreal.SkeletalMeshComponent)
            comp = cs[0] if cs else None
        try:
            pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
            pc = unreal.GameplayStatics.get_player_controller(world, 0)
        except Exception as e:
            S["errors"].append("player: " + str(e)[:150])
        if None in (threat, comp, pawn, pc):
            S["errors"].append("missing actors")
            save()
            return
        _st.update({"threat": threat, "comp": comp, "pawn": pawn, "pc": pc})
        try:
            lights = pawn.get_components_by_class(unreal.SpotLightComponent)
            _st["light"] = lights[0] if lights else None
        except Exception:
            pass
        _st["t0"] = time.time()
        _st["phase"] = "piewait"
        _st["n"] = 0
        L("FOUND pie world=%s paused_before=%s" % (S["pie"]["world"], S.get("paused_before")))
        save()
        return

    if _st["phase"] == "piewait":
        _st["n"] += 1
        try:
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        if _st["n"] % 120:
            save()
            return
        el = time.time() - (_st["t0"] or time.time())
        sw = sweep(_st["world"])
        loc = v3(_st["threat"].get_actor_location())
        S["pie"].setdefault("polls", []).append({"t": round(el, 1), "ok": sw["ok"],
                                                 "pct": sw["pct"], "threat_loc": loc,
                                                 "status": move_status(_st["threat"])})
        L("PIE t=%.0fs on_mesh=%d/%d (%.1f%%) status=%s"
          % (el, sw["ok"], sw["total"], sw["pct"], move_status(_st["threat"])))
        S["pie"]["last_hits"] = sw["hits"]
        if sw["ok"] > 0:
            S["pie"]["baked"] = True
            S["pie"]["grid_pct"] = sw["pct"]
            _st["phase"] = "stage"
            _st["n"] = 0
        elif el > PIE_BUDGET_S:
            S["pie"]["baked"] = False
            S["errors"].append("PIE navmesh empty after %.0fs: %d/%d points project"
                               % (el, sw["ok"], sw["total"]))
            _st["phase"] = "done"
        save()
        return

    if _st["phase"] == "stage":
        _st["n"] += 1
        if _st["n"] < 6:
            save()
            return
        origin = v3(_st["threat"].get_actor_location())
        p = proj(_st["world"], unreal.Vector(*origin), 400.0)
        S["pie"]["threat_on_mesh"] = p is not None
        if p is None:
            # move him toward the level's centre, where the grid found polygons
            hits = (S["editor"].get("after") or {}).get("hits") or []
            if not hits:
                hits = S["pie"].get("last_hits") or []
            if hits:
                tgt = hits[0]
                origin = [float(tgt[0]), float(tgt[1]), float(tgt[2])]
                _st["threat"].set_actor_location(unreal.Vector(*origin), False, False)
                S["pie"]["threat_moved_to"] = origin
                L("MOVED threat onto mesh at %s" % origin)
        dest = unreal.Vector(origin[0] - 1800.0, origin[1] - 1800.0, origin[2])
        dp = proj(_st["world"], dest, 800.0)
        if dp is not None:
            dest = dp
        _st["dest"] = dest
        S["pie"]["move"] = issue_move(_st["threat"], dest)
        L("MOVE " + json.dumps(S["pie"]["move"], default=str)[:420])
        try:
            for s in range(4):
                _st["comp"].show_material_section(s, s, True, 0)
            _st["comp"].set_cast_shadow(False)
        except Exception as e:
            S["errors"].append("sections: " + str(e)[:120])
        try:
            c = _st["light"]
            if c is not None:
                c.set_mobility(unreal.ComponentMobility.MOVABLE)
                c.set_visibility(True)
                c.set_attenuation_radius(6000.0)
                c.set_inner_cone_angle(45.0)
                c.set_outer_cone_angle(70.0)
                c.set_intensity(3000.0)
        except Exception:
            pass
        _st["phase"] = "shoot"
        _st["i"] = 0
        _st["wait"] = 0
        _st["last_move"] = f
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
        if _st["i"] > 0 and f - _st["last_move"] > 70:
            st = move_status(_st["threat"])
            if "Moving" not in st and _st["dest"] is not None:
                d = _st["dest"]
                nd = proj(_st["world"], unreal.Vector(d.x - 1600.0, d.y - 1600.0, d.z), 800.0)
                if nd is not None:
                    _st["dest"] = nd
                S.setdefault("reissues", []).append(issue_move(_st["threat"], _st["dest"]))
                L("REISSUE status=%s" % st)
            _st["last_move"] = f
        _st["wait"] += 1
        if _st["wait"] < HOLD:
            save()
            return
        if _st["busy"]:
            return
        try:
            stand(_st["pawn"], _st["pc"], origin, DIST)
            _st["pc"].set_view_target_with_blend(_st["pawn"], 0.0)
        except Exception:
            pass
        png = "%s/w196_%02d.png" % (OUT, _st["i"])
        _st["busy"] = True
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
            S["samples"].append({"label": "w196_%02d" % _st["i"], "png": png,
                                 "threat_loc": origin, "pose_local": pose_local(_st["comp"], origin),
                                 "status": move_status(_st["threat"])})
            L("SHOT %02d loc=%s status=%s" % (_st["i"], origin, move_status(_st["threat"])))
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
