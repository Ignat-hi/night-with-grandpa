# -*- coding: utf-8 -*-
"""
NAVPROOF -- prove the nav fix live, in a running PIE session, without a build.

ROOT CAUSE (established by _staging/nav_island_report.txt plus engine source):
  AGNThreat::UpdateMovement hands AAIController::MoveToLocation a raw,
  unprojected random XY point. AAIController.h:187-189 shows
  bProjectDestinationToNavigation defaults to FALSE, so the engine never snaps
  that goal, and AIController.cpp:869-870 builds the query with
  SetRequireNavigableEndLocation(MoveRequest.IsNavigableEndLocationRequired()),
  whose data default is TRUE (NavigationSystemTypes.h:47). The park's walkable
  surface is eroded by the agent radius -- walkableRadius = ceil(44/38) = 2
  cells x 38 cm = 76 cm -- so a random point typically lands 74-113 cm outside
  it, which is exactly the goal_nav_travel range in the log. The end location is
  therefore not navigable, FindPath fails, and MoveTo returns Failed.

This script runs the three arms that separate the proposed fix from the two
things it must be distinguished from:

  A CONTROL    move_to(raw goal)                       -- expect Failed (repro)
  B ENGINE FLAG move_to(raw goal, bProjectDestination = true)
               -- the engine's own one-flag remedy. Uses INVALID_NAVEXTENT,
                  which NavigationSystem.cpp:2194 resolves to
                  FNavDataConfig::DefaultQueryExtent = (50,50,250) from
                  NavigationTypes.h:17-18. Predicted to STILL fail for the
                  105 cm and 113 cm goals, which is why the fix has to project
                  explicitly instead of flipping that flag.
  C TREATMENT  move_to(projected goal @ 200 cm)        -- expect RequestSuccessful

Then it reports whether the threat's position actually changed, because a
request that returns success but does not move the pawn is not a fix.

Pure ASCII, keep-alive so the editor survives (EditorPythonExecuter.cpp:75).
"""

import math
import traceback

import unreal

OUT = r"E:\GNight\_staging\nav_proof_report.txt"
GROUND_Z = 20.0
PROBE = 200.0
DESTS = [(-5.0, 1461.0, 20.0), (1814.0, 1215.0, 20.0),
         (810.0, 1502.0, 20.0), (605.0, -1076.0, 20.0)]

_l = []
_s = {"phase": 0, "t": 0.0, "pie_t": None, "pfc": None}


def out(m):
    _l.append(str(m))
    try:
        unreal.log("[NAVPROOF] " + str(m))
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


def project(world, p, ext):
    e3 = v((ext, ext, ext))
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            world, v(p), None, None, e3)
    except Exception as e:
        return None, "ERR %s" % e
    if r is None or isinstance(r, bool):
        return None, "None"
    if isinstance(r, (tuple, list)):
        if len(r) < 2 or not bool(r[0]):
            return None, "reject"
        loc = r[1]
    else:
        loc = r
    try:
        return (loc.x, loc.y, loc.z), "ok"
    except Exception:
        return None, "unreadable"


def enum_name(val):
    """The binding returns a PathFollowingRequestResult enum object, not an
    int, so compare by name."""
    s = str(val)
    c = getattr(unreal, "PathFollowingRequestResult", None)
    if c is not None:
        for m in ("FAILED", "ALREADY_AT_GOAL", "REQUEST_SUCCESSFUL", "UNKNOWN"):
            try:
                if str(getattr(c, m)) == s:
                    return m
            except Exception:
                pass
    return s


def game_world():
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    if ues is None:
        return None
    try:
        return unreal.get_editor_subsystem(ues).get_game_world()
    except Exception:
        return None


def editor_world():
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    try:
        return unreal.get_editor_subsystem(ues).get_editor_world()
    except Exception:
        return None


def run():
    world = game_world()
    if world is None:
        out("no PIE world")
        return
    out("PIE world=%s" % world.get_name())

    threat = None
    for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Character):
        if "Threat" in a.get_name():
            threat = a
            break
    if threat is None:
        out("no threat actor")
        return
    p0 = threat.get_actor_location()
    out("threat=%s start loc=(%.1f,%.1f,%.1f)"
        % (threat.get_name(), p0.x, p0.y, p0.z))

    aics = list(unreal.GameplayStatics.get_all_actors_of_class(
        world, unreal.AIController))
    out("AIControllers: %s" % [c.get_name() for c in aics])
    if not aics:
        out("no AIController")
        return
    aic = aics[0]

    # AAIController.h:187-189 parameter order:
    #   Dest, AcceptanceRadius, bStopOnOverlap, bUsePathfinding,
    #   bProjectDestinationToNavigation, bCanStrafe, FilterClass,
    #   bAllowPartialPath
    def move(dest, project_flag):
        return aic.move_to_location(v(dest), -1.0, True, True,
                                    project_flag, True, None, True)

    out("")
    out("--- extent sweep: how far is each goal from the walkable surface ---")
    for d in DESTS:
        row = []
        for ext in (10.0, 25.0, 50.0, 75.0, 100.0, 150.0, 200.0, 300.0):
            pr, _ = project(world, d, ext)
            row.append("%d:%s" % (int(ext), "Y" if pr else "N"))
        travel = ""
        pr200, _ = project(world, d, PROBE)
        if pr200:
            travel = "%.0fcm" % math.sqrt(
                (d[0] - pr200[0]) ** 2 + (d[1] - pr200[1]) ** 2 + (d[2] - pr200[2]) ** 2)
        out("  dest=%s  %s   travel@200=%s" % (d, ",".join(row), travel))

    out("")
    out("--- A CONTROL: move_to(raw goal), bProjectDestinationToNavigation=False ---")
    for d in DESTS:
        try:
            r = move(d, False)
            out("  dest=%s -> %s" % (d, enum_name(r)))
        except Exception as e:
            out("  dest=%s -> ERR %s" % (d, e))
    flush()

    out("")
    out("--- B ENGINE FLAG: move_to(raw goal), bProjectDestinationToNavigation=True ---")
    for d in DESTS:
        try:
            r = move(d, True)
            out("  dest=%s -> %s" % (d, enum_name(r)))
        except Exception as e:
            out("  dest=%s -> ERR %s" % (d, e))
    flush()

    out("")
    out("--- C TREATMENT: move_to(projected goal @200cm) ---")
    treated = None
    for d in DESTS:
        pr, note = project(world, d, PROBE)
        if pr is None:
            out("  dest=%s -> projection failed at 200cm (%s); no request issued" % (d, note))
            continue
        try:
            r = move(pr, False)
            out("  dest=%s projected=%s -> %s" % (d, tuple(round(x) for x in pr), enum_name(r)))
            if enum_name(r) == "REQUEST_SUCCESSFUL" and treated is None:
                treated = pr
        except Exception as e:
            out("  dest=%s -> ERR %s" % (d, e))
    flush()

    out("")
    out("--- D TREATMENT + STANDING OFFSET (capsule centre, not feet) ---")
    # GrandpaNightGameMode.cpp:418 does SetActorLocation(Projected), but
    # ACharacter's actor location is the capsule CENTRE. Projected.Z is the
    # polygon surface, so that buries him half a capsule in the floor, and
    # bCanWalkOffLedges=false (GNThreat.cpp:356) then forbids moving off a
    # floor he does not have. Lift by the capsule half-height and retry.
    lifted = None
    if treated is not None:
        half = 96.0
        try:
            half = threat.get_editor_property("capsule_component").get_editor_property(
                "capsule_half_height")
        except Exception:
            pass
        out("  capsule half-height used = %s" % half)
        newloc = (treated[0], treated[1], treated[2] + half)
        try:
            # K2_SetActorLocation(Location, bSweep, bTeleport) -- the third
            # parameter is a bool, not a TeleportType enum.
            threat.set_actor_location(v(newloc), False, True)
            out("  set_actor_location -> %s" % (tuple(newloc),))
        except Exception as e:
            out("  set_actor_location FAILED %s" % e)
        try:
            r = move(treated, False)
            out("  move_to(projected) after lift -> %s" % enum_name(r))
        except Exception as e:
            out("  move_to ERR %s" % e)
        lifted = newloc
    flush()

    out("")
    out("--- POSITION DELTA (the part that decides whether it is a fix) ---")
    out("  treated target = %s" % (treated,))
    out("  lifted  target = %s" % (lifted,))
    _s["phase"] = 2
    _s["pfc"] = (threat, threat.get_actor_location(), treated)
    flush()


def poll(delta):
    threat, p0, treated = _s["pfc"]
    p1 = threat.get_actor_location()
    moved = math.sqrt((p1.x - p0.x) ** 2 + (p1.y - p0.y) ** 2 + (p1.z - p0.z) ** 2)
    # sample about once a second: per-frame deltas add 130 lines and no
    # information, and the question is only "did he ever leave"
    if _s["t"] - _s.get("last_log", -9.0) >= 1.0:
        _s["last_log"] = _s["t"]
        out("  t=+%.1fs loc=(%.1f,%.1f,%.1f) moved_from_start=%.0fcm"
            % (_s["t"], p1.x, p1.y, p1.z, moved))
    if _s["t"] > 12.0:
        out("  final loc=(%.1f,%.1f,%.1f) total_moved=%.0fcm"
            % (p1.x, p1.y, p1.z, moved))
        out("  VERDICT positional_change=%s" % ("YES" if moved > 50.0 else "NO"))
        out("DONE")
        flush()
        _s["phase"] = 3
        return False
    return False


def on_tick(delta):
    if _s["phase"] == 0:
        _s["t"] += delta
        if _s["t"] < 10.0:
            return False
        w = game_world()
        if w is None:
            if _s["t"] > 900.0:
                out("TIMEOUT: no PIE world appeared")
                out("DONE")
                flush()
                _s["phase"] = 3
            return False
        if _s["pie_t"] is None:
            _s["pie_t"] = _s["t"]
            out("PIE world appeared: %s" % w.get_name())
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
        _s["t"] = 0.0
        try:
            run()
        except Exception:
            out("EXCEPTION in run:")
            out(traceback.format_exc())
            out("DONE")
            flush()
            _s["phase"] = 3
        return False
    if _s["phase"] == 2:
        _s["t"] += delta
        return poll(delta)
    return False


def main():
    out("NAVPROOF start")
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
        out("no keepalive; aborting rather than measuring a PIE world that is not there")
        flush()


try:
    main()
except Exception:
    out("EXCEPTION in main:")
    out(traceback.format_exc())
    flush()
