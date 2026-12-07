"""w199_clothab.py -- is the shard spray the CLOTH SIMULATION, or static geometry?

w198 produced a walking capture that works: 12/12 samples `anim=..._GN_Walk`, `status=MOVING`,
~1 400 cm of travel, camera riding behind him so he never sights it and never escalates. And the
frames show a spray of large flat shards around the figure -- present while he WALKS and, in the
w193 idle frames, present while he STANDS STILL.

Two candidates, and they need different fixes:
  (a) the Chaos cloth simulation is diverging, so the garment's polygons are dragged metres away;
  (b) the shards are static mesh geometry (a bad import / a duplicated shell) that has nothing to do
      with cloth at all.
The control that separates them is the component's own `bDisableClothSimulation`. Same actor, same
camera, same frame budget, one flag apart. Whatever survives the flag is not cloth.

It also records the SKINNED BOUNDS box extent per shot, which turns "looks exploded" into a number:
a 189.6 cm figure should have a box extent of roughly 1 m by 1 m by 1 m, and any extent in the
several-metre range is the defect measured rather than described.

Writes Saved/shots/w199_*.png and _staging/w199_clothab.json.
"""

import unreal
import json
import math
import time

REPORT = r"E:/GNight/_staging/w199_clothab.json"
OUT = r"E:/GNight/Saved/shots"
WALK_CLIP = "/Game/GN_Character/GN_Grandpa_Anim_GN_Endo_GN_Walk.GN_Grandpa_Anim_GN_Endo_GN_Walk"
PAWN_Z = 101.28
LEG_CM = 900.0
CAM_BACK = 640.0

S = {"phase": "boot", "frame": 0, "errors": [], "shots": [], "nav": {}, "bounds": {}}
_st = {"phase": "boot", "n": 0, "world": None, "edworld": None, "threat": None, "comp": None,
       "pawn": None, "pc": None, "light": None, "t0": None, "dir": (1.0, 0.0),
       "step": 0, "wait": 0, "busy": False, "last_move": 0}


def L(m):
    unreal.log("[w199] " + str(m))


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


def proj_in(world, p, extent=600.0):
    try:
        return unreal.NavigationSystemV1.project_point_to_navigation(
            world, p, None, None, query_extent=unreal.Vector(extent, extent, extent))
    except Exception:
        return None


def editor_grid_ok(world):
    ok = 0
    for x in (-2000, 0, 2000):
        for y in (-1000, 1000, 2600):
            if proj_in(world, unreal.Vector(float(x), float(y), 114.0), 600.0) is not None:
                ok += 1
    return ok


def status():
    try:
        c = _st["threat"].get_controller()
        return str(c.get_move_status()) if c is not None else "no-controller"
    except Exception:
        return "?"


def box_extent():
    """Skinned bounds as a number. `looks exploded` becomes 2.7 m / 6.1 m / whatever."""
    try:
        b = _st["comp"].get_editor_property("bounds")
        e = b.box_extent
        return [round(e.x, 1), round(e.y, 1), round(e.z, 1)]
    except Exception as e:
        S["errors"].append("bounds: " + str(e)[:120])
        return None


def set_sim(disabled):
    """bDisableClothSimulation is the flag; python name first, then the reflected spelling."""
    for name in ("disable_cloth_simulation", "bDisableClothSimulation"):
        try:
            _st["comp"].set_editor_property(name, bool(disabled))
            return name
        except Exception:
            continue
    return None


def place_camera(origin):
    ux, uy = _st["dir"]
    _st["pawn"].set_actor_location(
        unreal.Vector(origin[0] - ux * CAM_BACK, origin[1] - uy * CAM_BACK, PAWN_Z), False, False)
    _st["pc"].set_control_rotation(
        unreal.Rotator(roll=0.0, pitch=-7.0, yaw=math.degrees(math.atan2(uy, ux))))


def try_move(dest):
    try:
        c = _st["threat"].get_controller()
        if c is None:
            return "no-controller"
        return str(c.move_to_location(dest, acceptance_radius=-1.0, stop_on_overlap=True,
                                      use_pathfinding=True,
                                      project_destination_to_navigation=True))
    except Exception as e:
        return "raised:" + str(e)[:120]


def best_leg(origin):
    for k in range(8):
        a = k * math.pi / 4.0
        ux, uy = math.cos(a), math.sin(a)
        d = proj_in(_st["world"],
                    unreal.Vector(origin[0] + ux * LEG_CM, origin[1] + uy * LEG_CM, origin[2]),
                    400.0)
        if d is None:
            continue
        r = try_move(d)
        S.setdefault("legs", []).append({"dir": round(math.degrees(a), 1), "result": r})
        if "SUCCESSFUL" in r:
            return (ux, uy)
    return None


def shoot(tag):
    o = _st["threat"].get_actor_location()
    place_camera(v3(o))
    png = "%s/w199_%s.png" % (OUT, tag)
    _st["busy"] = True
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(0, 0, png)
        S["shots"].append({"tag": tag, "png": png, "loc": v3(o), "status": status(),
                           "bounds_extent": box_extent()})
        L("SHOT %-18s loc=%s status=%s bounds=%s"
          % (tag, v3(o), status(), box_extent()))
    except Exception as e:
        S["errors"].append("shot " + tag + ": " + str(e)[:150])
    _st["busy"] = False


# the four poses this capture needs, in order: sim on/off while still, sim on/off while walking
PLAN = [("idle_simon", False), ("idle_simoff", True),
        ("walk_simon", False), ("walk_simoff", True)]


def on_tick(delta):
    S["frame"] += 1
    f = S["frame"]

    if _st["phase"] == "boot":
        if f < 30:
            return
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
        save()
        return

    if _st["phase"] == "edwait":
        _st["n"] += 1
        if _st["n"] % 45:
            save()
            return
        el = time.time() - (_st["t0"] or time.time())
        ok = editor_grid_ok(_st["edworld"])
        L("EDWAIT t=%.0fs editor_grid=%d/9" % (el, ok))
        if ok >= 5 or el > 200.0:
            S["editor_nav_ok"] = ok
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
            _st["t0"] = time.time()
            _st["phase"] = "find"
        save()
        return

    if _st["phase"] == "find":
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if world is None:
            save()
            return
        _st["world"] = world
        try:
            S["paused_before"] = bool(unreal.GameplayStatics.is_game_paused(world))
            unreal.GameplayStatics.set_game_paused(world, False)
            S["paused_after"] = bool(unreal.GameplayStatics.is_game_paused(world))
        except Exception as e:
            S["errors"].append("pause: " + str(e)[:120])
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
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        pc = unreal.GameplayStatics.get_player_controller(world, 0)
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
        except Exception:
            pass
        S["sim_flag_name"] = set_sim(False)
        S["errors"] = [e for e in S["errors"]]
        S["nav"]["ready"] = proj_in(world, threat.get_actor_location(), 400.0) is not None
        _st["phase"] = "run"
        _st["step"] = 0
        _st["wait"] = 0
        L("FOUND nav=%s sim_flag=%s" % (S["nav"]["ready"], S["sim_flag_name"]))
        save()
        return

    if _st["phase"] == "run":
        if _st["step"] >= len(PLAN):
            _st["phase"] = "flush"
            _st["n"] = 0
            save()
            return
        tag, disable = PLAN[_st["step"]]
        o = threat_loc = _st["threat"].get_actor_location()
        place_camera(v3(threat_loc))
        # the two walking poses share one leg: start it once, then shoot sim-on, then sim-off
        if tag == "walk_simon" or tag == "walk_simoff":
            if "Moving" not in status() and _st["wait"] < 30:
                if not _st.get("walk_started"):
                    d = best_leg(v3(threat_loc))
                    if d:
                        _st["dir"] = d
                        _st["walk_started"] = True
            else:
                _st["walk_started"] = True
            seq = unreal.load_asset(WALK_CLIP)
            if seq is not None:
                try:
                    _st["threat"].play_anim(seq, True)
                except Exception:
                    pass
        name = set_sim(disable)
        S.setdefault("flag_applied", {})[tag] = name
        _st["wait"] += 1
        if _st["wait"] < 20:
            save()
            return
        if _st["busy"]:
            return
        shoot(tag)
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
            for s in range(4):
                try:
                    _st["comp"].show_material_section(s, s, True, 0)
                except Exception:
                    pass
            _st["comp"].set_cast_shadow(True)
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_end_play()
        except Exception as e:
            S["errors"].append("end: " + str(e)[:140])
        _st["phase"] = "done"
        L("DONE shots=%d errors=%d" % (len(S["shots"]), len(S["errors"])))
        save()


try:
    unreal.register_slate_post_tick_callback(on_tick)
    save()
except Exception:
    import traceback
    S["errors"].append("driver: " + traceback.format_exc()[-300:])
    save()
