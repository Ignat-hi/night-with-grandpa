# -*- coding: utf-8 -*-
"""
NAVDIAG2 -- why does Grandpa move once and then stop, now that the request
succeeds?

Two questions, both answered with counts rather than with a guess:

  1. Is GNNavProbeExtentCm (200 cm) actually big enough for a Wander goal?
     GNThreat.cpp picks SpawnAnchor + (rand(-1800,1800), rand(-1800,1800), 0)
     and hands it to GNProjectMoveDestination. If the projection fails, the
     fix issues NO request and nothing is logged -- which is exactly the
     "zero threat move request lines at Verbose" symptom. So: sample the goal
     distribution and report, for each candidate extent, how many project,
     plus a histogram of the smallest extent that works for each goal.

  2. What is the path following component actually doing? Zero Warning lines
     means no Failed request, and zero Verbose lines means no request at all.
     Those two facts together point at the PFC being permanently non-Idle
     (UpdateMovement only requests when bMoveIdle), so read its status
     directly, plus the pawn's velocity and the movement component's
     MaxWalkSpeed / bCanWalkOffLedges.

Keep-alive so the editor survives the script (EditorPythonExecuter.cpp:75).
Pure ASCII (fix_navmesh.py:652).
"""

import math
import random
import traceback

import unreal

OUT = r"E:\GNight\_staging\navdiag2_report.txt"
WANDER_RADIUS = 1800.0
CANDIDATE_EXTENTS = (100.0, 200.0, 300.0, 400.0, 600.0, 900.0)
SAMPLES = 400

_l = []
_s = {"phase": 0, "t": 0.0, "pie_t": None}


def out(m):
    _l.append(str(m))
    try:
        unreal.log("[NAVDIAG2] " + str(m))
    except Exception:
        pass


def flush():
    try:
        with open(OUT, "w", encoding="ascii", errors="replace") as fh:
            fh.write("\n".join(_l))
    except Exception:
        pass


def v(p):
    return unreal.Vector(p[0], p[1], p[2])


def game_world():
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    if ues is None:
        return None
    try:
        return unreal.get_editor_subsystem(ues).get_game_world()
    except Exception:
        return None


def project(world, p, ext):
    e3 = v((ext, ext, ext))
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            world, v(p), None, None, e3)
    except Exception:
        return None
    if r is None or isinstance(r, bool):
        return None
    if isinstance(r, (tuple, list)):
        if len(r) < 2 or not bool(r[0]):
            return None
        loc = r[1]
    else:
        loc = r
    try:
        return (loc.x, loc.y, loc.z)
    except Exception:
        return None


def run():
    world = game_world()
    if world is None:
        out("no PIE world")
        return
    threat = None
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Character):
        if "Threat" in a.get_name():
            threat = a
            break
    if threat is None:
        out("no threat")
        return
    loc = threat.get_actor_location()
    anchor = (loc.x, loc.y, loc.z)
    out("threat=%s loc=(%.1f,%.1f,%.1f)  (WanderRadius=%.0f)"
        % (threat.get_name(), loc.x, loc.y, loc.z, WANDER_RADIUS))
    flush()

    # ---- 1. goal distribution -------------------------------------------
    out("")
    out("--- Q1: projection success rate for real Wander goals ---")
    out("    anchor = %s  (Wander goals are anchor + uniform +-%.0f in X and Y)"
        % (tuple(round(x) for x in anchor), WANDER_RADIUS))
    rng = random.Random(20260929)
    goals = [(anchor[0] + rng.uniform(-WANDER_RADIUS, WANDER_RADIUS),
              anchor[1] + rng.uniform(-WANDER_RADIUS, WANDER_RADIUS),
              anchor[2]) for _ in range(SAMPLES)]

    for ext in CANDIDATE_EXTENTS:
        ok = 0
        for g in goals:
            if project(world, g, ext) is not None:
                ok += 1
        out("    extent %6.0fcm -> %4d/%4d projected (%.1f%%)"
            % (ext, ok, len(goals), 100.0 * ok / len(goals)))
        flush()

    hist = {}
    never = 0
    for g in goals:
        smallest = None
        for ext in CANDIDATE_EXTENTS:
            if project(world, g, ext) is not None:
                smallest = ext
                break
        if smallest is None:
            never += 1
        else:
            hist[smallest] = hist.get(smallest, 0) + 1
    out("    smallest working extent histogram: %s" % (sorted(hist.items()),))
    out("    goals unreachable even at %.0fcm: %d" % (max(CANDIDATE_EXTENTS), never))
    out("    => 200 cm covers %d/%d; the rest are 'no request issued'"
        % (hist.get(200.0, 0) + sum(c for e, c in hist.items() if e < 200.0), len(goals)))
    flush()

    # ---- 2. path following component ------------------------------------
    out("")
    out("--- Q2: path following state ---")
    aics = list(unreal.GameplayStatics.get_all_actors_of_class(
        world, unreal.AIController))
    if not aics:
        out("    no AIController")
    else:
        aic = aics[0]
        out("    aicontroller=%s" % aic.get_name())
        pfc = None
        try:
            pfc = aic.get_editor_property("path_following_component")
        except Exception as e:
            out("    pfc property ERR %s" % e)
        if pfc is not None:
            out("    pfc=%s" % pfc.get_class().get_name())
            names = [n for n in dir(pfc) if not n.startswith("_")
                     and any(k in n.lower() for k in
                             ("status", "path", "move", "request"))]
            out("    pfc candidate members: %s" % sorted(names))
            for m in ("get_status", "get_path_status", "get_status_name",
                      "get_move_id", "get_path"):
                fn = getattr(pfc, m, None)
                if fn is None:
                    continue
                try:
                    out("    pfc.%s() = %s" % (m, fn()))
                except Exception as e:
                    out("    pfc.%s() ERR %s" % (m, e))
        else:
            out("    pfc is NULL -- MoveTo would return Failed at the "
                "PathFollowingComponent==nullptr gate")
    flush()

    # ---- 3. locomotion state -------------------------------------------
    out("")
    out("--- Q3: locomotion state ---")
    try:
        vel = threat.get_velocity()
        out("    velocity = (%.1f,%.1f,%.1f) speed=%.1fcm/s"
            % (vel.x, vel.y, vel.z,
               math.sqrt(vel.x ** 2 + vel.y ** 2 + vel.z ** 2)))
    except Exception as e:
        out("    velocity ERR %s" % e)
    for prop in ("max_walk_speed", "can_walk_off_ledges", "nav_agent_props",
                 "use_rvo_avoidance", "gravity_scale", "max_step_height"):
        try:
            out("    CharMoveComp.%s = %s" % (prop, threat.get_component_by_class(
                unreal.CharacterMovementComponent).get_editor_property(prop)))
        except Exception as e:
            out("    CharMoveComp.%s ERR %s" % (e, prop))
    try:
        out("    actor tick enabled = %s" % threat.is_actor_tick_enabled())
    except Exception as e:
        out("    tick-enabled ERR %s" % e)
    out("")
    out("DONE")
    flush()
    _s["phase"] = 2


def on_tick(delta):
    if _s["phase"] == 0:
        _s["t"] += delta
        if _s["t"] < 10.0:
            return False
        w = game_world()
        if w is None:
            if _s["t"] > 900.0:
                out("TIMEOUT: no PIE world")
                out("DONE")
                flush()
                _s["phase"] = 2
            return False
        if _s["pie_t"] is None:
            _s["pie_t"] = _s["t"]
            out("PIE world=%s" % w.get_name())
            return False
        held = _s["t"] - _s["pie_t"]
        ready = True
        try:
            nav = unreal.NavigationSystemV1.get_navigation_system(w)
            if nav is not None:
                ready = not nav.is_navigation_being_built_or_locked(w)
        except Exception:
            pass
        if (not ready or held < 20.0) and held < 180.0:
            return False
        _s["phase"] = 1
        try:
            run()
        except Exception:
            out("EXCEPTION:")
            out(traceback.format_exc())
            out("DONE")
            flush()
            _s["phase"] = 2
        return False
    return False


def main():
    out("NAVDIAG2 start")
    c = getattr(unreal, "EditorPythonScripting", None)
    if c is not None and hasattr(c, "set_keep_python_script_alive"):
        try:
            c.set_keep_python_script_alive(True)
            out("keepalive set")
        except Exception as e:
            out("keepalive FAILED %s" % e)
            c = None
    if c is not None:
        unreal.register_slate_post_tick_callback(on_tick)
    else:
        out("no keepalive; aborting")
        flush()


try:
    main()
except Exception:
    out("EXCEPTION in main:")
    out(traceback.format_exc())
    flush()
