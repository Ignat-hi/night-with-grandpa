# -*- coding: utf-8 -*-
"""
NAVDIAG -- decisive navmesh diagnosis for L_ParkNight.

The symptom under investigation: every MoveToLocation reports
cause=both-on-navmesh-but-no-path, both endpoints project with ~0 travel,
and Grandpa never leaves (53,-106,20).

Both endpoints projecting does NOT imply disconnection. A Recast query
finds the nearest polygon regardless of that polygon's NavArea, so a
surface whose polygons are all non-walkable for the query filter projects
fine and then refuses to path -- an AREA fault looks exactly like an
island fault from the outside. This script separates the two.

Three measurements, each run TWICE -- once with PathfindingContext=None and
once with PathfindingContext=BP_Threat -- because AAIController resolves
its agent properties from the pawn's NavMovementComponent rather than from
the baked SupportedAgents entry, and a None-context test cannot see that:

  1. MICRO-HOP HEALTH. From points known to be on the mesh, request 30 cm
     and 200 cm paths. A failed 30 cm hop means pathfinding is broken
     GLOBALLY (area / agent / filter), not that islands exist.
  2. RADIAL SWEEP from the exact position Grandpa is stuck at.
  3. ISLAND MAP: union-find over a grid of projected samples, unioning
     grid-adjacent on-mesh points that a path actually connects.

Editor lifetime: FEditorPythonExecuter calls RequestExit() on the next tick
unless the keep-alive flag is set (EditorPythonExecuter.cpp:75), and the
navmesh tile build needs real ticks to finish. So this sets
unreal.EditorPythonScripting.set_keep_python_script_alive(True) and does the
work from a slate post-tick callback once the bake reports complete.

Pure ASCII: this machine's log/console codepage raises UnicodeEncodeError on
the first non-ASCII character and aborts the run (fix_navmesh.py:652).
"""

import math
import traceback

import unreal

OUT_PATH = r"E:\GNight\_staging\nav_island_report.txt"

# Read out of NightWithGrandpa.log: the three failed Wander destinations, the
# init projection, and the player start. Z=20 is the park ground plane.
THREAT = (53.0, -106.0, 20.0)
FAILED_DESTS = [(-5.0, 1461.0, 20.0), (1814.0, 1215.0, 20.0), (810.0, 1502.0, 20.0)]
PLAYER_START = (2100.0, -2100.0, 101.0)

HALF = 6000.0        # NavMeshBoundsVolume_0 measured -6000..6000 on X and Y
GRID_STEP = 600.0
PROBE_EXTENT = 300.0
GROUND_Z = 20.0

_lines = []
_s = {"phase": 0, "t": 0.0}


def out(m):
    _lines.append(str(m))
    try:
        unreal.log("[NAVDIAG] " + str(m))
    except Exception:
        pass


def flush():
    try:
        with open(OUT_PATH, "w", encoding="ascii", errors="replace") as fh:
            fh.write("\n".join(_lines))
    except Exception:
        pass


def v(p):
    return unreal.Vector(p[0], p[1], p[2])


def d3(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)


def resolve_world():
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    if ues is not None:
        try:
            sub = unreal.get_editor_subsystem(ues)
            for m in ("get_editor_world", "get_game_world"):
                fn = getattr(sub, m, None)
                if fn is not None:
                    w = fn()
                    if w is not None:
                        return w, "UnrealEditorSubsystem.%s" % m
        except Exception as e:
            out("world route error: %s" % e)
    try:
        return unreal.EditorLevelLibrary.get_editor_world(), "EditorLevelLibrary"
    except Exception as e:
        out("EditorLevelLibrary error: %s" % e)
    return None, "none"


def make_project(world):
    """K2_ProjectPointToNavigation(WorldContextObject, Point, ProjectedLocation&,
    NavData, FilterClass, QueryExtent) -- NavigationSystem.h:506. The out
    parameter arrives in the return tuple, so the callable takes five args."""
    fn = getattr(unreal.NavigationSystemV1, "project_point_to_navigation", None)
    if fn is None:
        return None, "no project fn"

    def norm(r):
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

    ext = v((PROBE_EXTENT, PROBE_EXTENT, PROBE_EXTENT))
    probe = (0.0, 0.0, GROUND_Z)
    shapes = (
        ("w,pt,None,None,ext", lambda p: fn(world, v(p), None, None, ext)),
        ("w,pt,None,ext,None", lambda p: fn(world, v(p), None, ext, None)),
        ("w,pt,ext", lambda p: fn(world, v(p), ext)),
        ("w,pt", lambda p: fn(world, v(p))),
    )
    tried = []
    for nm, shp in shapes:
        try:
            got = norm(shp(probe))
        except Exception as e:
            tried.append("%s ERR %s" % (nm, type(e).__name__))
            continue
        if got is not None:
            def project(p, _s=shp):
                try:
                    return norm(_s(p))
                except Exception:
                    return None
            return project, "project OK %s -> %s" % (nm, got)
        tried.append("%s -> miss" % nm)
    return (lambda p: None), "project FAILED: %s" % "; ".join(tried)


def make_haspath(world, ctx):
    """FindPathToLocationSynchronously(WorldContextObject, PathStart, PathEnd,
    PathfindingContext, FilterClass) -- NavigationSystem.h:535.
    PathfindingContext is the actor whose agent properties pick the nav data,
    so it is the difference between 'the mesh is broken' and 'the AI asks
    with the wrong agent'."""
    fn = getattr(unreal.NavigationSystemV1, "find_path_to_location_synchronously", None)
    if fn is None:
        return None, "no path fn"
    label = "pathfinding_context=%s" % (ctx.get_name() if ctx is not None else "None")

    def haspath(a, b):
        try:
            r = fn(world, v(a), v(b), ctx, None)
        except Exception:
            return False
        if r is None:
            return False
        try:
            if hasattr(r, "is_valid") and not r.is_valid():
                return False
        except Exception:
            pass
        return True

    return haspath, label


class UF(object):
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def run_pass(world, tag, ctx, project, tp):
    haspath, hnote = make_haspath(world, ctx)
    out("  %s" % hnote)
    if haspath is None:
        return

    # 1. micro-hop health: the global-vs-island discriminator
    seeds = [(0.0, 0.0), (1200.0, 1200.0), (-1200.0, 1200.0),
             (1200.0, -1200.0), (-1200.0, -1200.0), (3000.0, 0.0),
             (0.0, 3000.0), (-3000.0, 0.0), (0.0, -3000.0), (3000.0, 3000.0)]
    h30 = h200 = onmesh = 0
    for s in seeds:
        ps = project((s[0], s[1], GROUND_Z))
        if ps is None:
            continue
        onmesh += 1
        if haspath(ps, (ps[0] + 30.0, ps[1], ps[2])):
            h30 += 1
        if haspath(ps, (ps[0] + 200.0, ps[1], ps[2])):
            h200 += 1
    out("MICROHOP seeds on-mesh=%d  30cm-path=%d  200cm-path=%d" % (onmesh, h30, h200))

    # 2. radial sweep from the stuck position
    if tp is not None:
        for dist in (50, 100, 200, 400, 800, 1600, 3200, 6000):
            row = []
            for (dx, dy, nm) in ((1, 0, "+X"), (0, 1, "+Y"), (-1, -1, "-X-Y")):
                tgt = (tp[0] + dx * dist, tp[1] + dy * dist, GROUND_Z)
                pr = project(tgt)
                row.append("%s:on=%s,path=%s" % (nm, "Y" if pr else "N",
                                                "Y" if (pr and haspath(tp, pr)) else "N"))
            out("RADIAL %5dcm %s" % (dist, "  ".join(row)))

    # 3. the destinations that actually failed in PIE
    origin = tp if tp is not None else THREAT
    for d in FAILED_DESTS:
        pr = project(d)
        out("FAILED_DEST %s proj=%s path=%s" % (
            d, pr, "Y" if (pr and haspath(origin, pr)) else "N"))
    pp = project(PLAYER_START)
    out("PLAYER_START proj=%s path_from_threat=%s" % (
        pp, "Y" if (pp and haspath(origin, pp)) else "N"))

    # 4. island map
    n = int((2 * HALF) / GRID_STEP) + 1
    idx, pts = {}, {}
    for gy in range(n):
        for gx in range(n):
            raw = (-HALF + gx * GRID_STEP, -HALF + gy * GRID_STEP, GROUND_Z)
            pr = project(raw)
            if pr is not None:
                k = len(pts)
                idx[(gx, gy)] = k
                pts[k] = (pr, raw)
    off = len(pts)
    out("GRID %dx%d step=%dcm on-mesh=%d/%d (%.0f%%)"
        % (n, n, GRID_STEP, off, n * n, 100.0 * off / (n * n)))
    if off == 0:
        out("  no on-mesh grid points; island map skipped")
        return

    uf = UF()
    tests = linked = 0
    for gy in range(n):
        for gx in range(n):
            a = idx.get((gx, gy))
            if a is None:
                continue
            for (dx, dy) in ((1, 0), (0, 1)):
                b = idx.get((gx + dx, gy + dy))
                if b is None:
                    continue
                tests += 1
                if haspath(pts[a][0], pts[b][0]):
                    linked += 1
                    uf.union(a, b)
    out("GRID adjacency: %d tried, %d linked (%.0f%%)"
        % (tests, linked, 100.0 * linked / max(1, tests)))
    comps = {}
    for a in idx.values():
        comps.setdefault(uf.find(a), []).append(a)
    sizes = sorted((len(c) for c in comps.values()), reverse=True)
    out("ISLANDS=%d sizes=%s" % (len(comps), sizes[:20]))
    tcomp = None
    if tp is not None:
        best, bd = None, 1e18
        for a, (pr, raw) in pts.items():
            dd = d3(pr, tp)
            if dd < bd:
                best, bd = a, dd
        if best is not None:
            tcomp = uf.find(best)
            out("threat %.0fcm from grid sample; its island holds %d samples"
                % (bd, len(comps[tcomp])))
    for ci, (root, mem) in enumerate(
            sorted(comps.items(), key=lambda kv: -len(kv[1]))[:8]):
        xs = [pts[m][0][0] for m in mem]
        ys = [pts[m][0][1] for m in mem]
        zs = [pts[m][0][2] for m in mem]
        out("  island %d n=%d x=[%.0f,%.0f] y=[%.0f,%.0f] z=[%.0f,%.0f]%s"
            % (ci, len(mem), min(xs), max(xs), min(ys), max(ys), min(zs), max(zs),
               "  <== CONTAINS THREAT" if tcomp is not None and root == tcomp else ""))


def world_type(world):
    for m in ("get_world_type", "get_type"):
        fn = getattr(world, m, None)
        if fn is not None:
            try:
                return fn()
            except Exception:
                pass
    return "?"


def ai_level_test(world, threat, project):
    """Call the AI's OWN MoveToLocation with the same arguments GNThreat.cpp:1087
    uses, and bisect what makes it fail.

    AAIController::MoveTo (AIController.cpp:672-784) leaves
    ResultData.Code = Failed and only upgrades it, so Failed means one of:
      675 MoveRequest.IsValid() == false
      681 PathFollowingComponent == nullptr
      692 goal location NaN / invalid
      699-717 IsProjectingGoal() and ProjectPointToNavigation FAILED  <-- suspect
      751 BuildPathfindingQuery returned false (no NavData for the agent)
      763 FindPathForMoveRequest produced an invalid path
    The navmesh is already proven healthy, so the live question is which gate
    trips -- and the goal-projection gate is the one whose extent differs from
    the 200 cm probe GNThreat.cpp:194 uses for its own diagnostic."""
    out("")
    out("-------- AI-LEVEL TEST (AAIController::MoveTo) --------")
    if threat is None:
        out("no threat actor; cannot test")
        return
    # Enumerate UNCONDITIONALLY first. A previous run reported "no
    # AIController" because the pawn property read failed and the name
    # comparison silently matched nothing -- an absent AIC is a finding, a
    # failed property read is not, so the two must be distinguishable.
    aics = []
    aic = None
    try:
        aics = list(unreal.GameplayStatics.get_all_actors_of_class(
            world, unreal.AIController))
    except Exception as e:
        out("  AIController enumeration ERR %s" % e)
    out("  AIController actors found: %d" % len(aics))
    for c in aics:
        try:
            cn = c.get_name()
        except Exception:
            cn = "?"
        pawn_name = None
        via = None
        for how, get in (("get_pawn", lambda: c.get_pawn()),
                         ("prop:pawn", lambda: c.get_editor_property("pawn"))):
            try:
                p = get()
                if p is not None:
                    pawn_name = p.get_name()
                    via = how
                    break
            except Exception:
                continue
        out("    aic=%s pawn=%s via=%s" % (cn, pawn_name, via))
        if pawn_name and threat is not None and pawn_name == threat.get_name():
            aic = c
    if aic is None and len(aics) == 1:
        aic = aics[0]
        out("  falling back to the only AIController present")
    if aic is None:
        out("  no AIController could be matched to %s; the gate cannot be "
            "reproduced from Python"
            % (threat.get_name() if threat else "the threat"))
        return
    out("  using aicontroller=%s" % aic.get_name())

    pfc = None
    try:
        pfc = aic.get_editor_property("path_following_component")
    except Exception as e:
        out("  pfc read ERR %s" % e)
    if pfc is not None:
        for prop in ("status", "move_id"):
            try:
                out("  pfc.%s = %s" % (prop, pfc.get_editor_property(prop)))
            except Exception as e:
                out("  pfc.%s ERR %s" % (prop, e))

    def enum_name(val):
        for cn in ("PathFollowingRequestResult",):
            c = getattr(unreal, cn, None)
            if c is None:
                continue
            for m in ("FAILED", "ALREADY_AT_GOAL", "REQUEST_SUCCESSFUL", "UNKNOWN"):
                try:
                    if int(getattr(c, m)) == int(val):
                        return m
                except Exception:
                    pass
        return "?"

    # GNThreat.cpp:1087 -- MoveToLocation(RandPoint, -1.0f), all else default.
    # Default args in C++: bStopOnOverlap=true bUsePathfinding=true
    # bCanStrafe=false FilterClass=nullptr bAllowPartialPath=true
    for dest in FAILED_DESTS + [(605.0, -1076.0, 20.0)]:
        line = ["AI_MOVE dest=%s" % (dest,)]
        # how far is the goal from the mesh at successively tighter extents?
        sweep = []
        for ext in (10.0, 25.0, 50.0, 75.0, 100.0, 200.0):
            e3 = v((ext, ext, ext))
            try:
                r = unreal.NavigationSystemV1.project_point_to_navigation(
                    world, v(dest), None, None, e3)
            except Exception:
                r = None
            ok = None
            if r is not None and isinstance(r, (tuple, list)) and len(r) >= 2:
                ok = bool(r[0])
            elif r is not None and not isinstance(r, bool):
                ok = True
            sweep.append("%d:%s" % (int(ext), "Y" if ok else "N"))
        line.append("goalproj_extent=" + ",".join(sweep))
        try:
            r = aic.move_to_location(v(dest), -1.0, True, True, False, None, True)
            line.append("move_to_location(radius=-1) -> %s (%s)" % (int(r), enum_name(r)))
        except Exception as e:
            line.append("move_to_location(radius=-1) ERR %s" % e)
        try:
            r2 = aic.move_to_location(v(dest), 50.0, True, True, False, None, True)
            line.append("move_to_location(radius=50) -> %s (%s)" % (int(r2), enum_name(r2)))
        except Exception as e:
            line.append("move_to_location(radius=50) ERR %s" % e)
        out("  " + "  ".join(line))
    flush()


def measure(world, label):
    out("")
    out("################ WORLD=%s (%s) ################" % (label, world.get_name()))
    out("world type=%s" % world_type(world))
    nav = unreal.NavigationSystemV1.get_navigation_system(world)
    out("nav=%s" % (nav.get_class().get_name() if nav else None))
    if nav is None:
        out("VERDICT %s: no-nav-system" % label)
        return
    for m in ("is_navigation_being_built", "is_navigation_being_built_or_locked"):
        fn = getattr(nav, m, None)
        if fn is not None:
            try:
                out("nav.%s(world) = %s" % (m, fn(world)))
            except Exception as e:
                out("nav.%s ERR %s" % (m, e))

    threat = None
    try:
        for a in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Character):
            if "Threat" in a.get_name():
                threat = a
                break
    except Exception as e:
        out("threat lookup ERR %s" % e)
    if threat is not None:
        out("threat actor=%s loc=%s" % (threat.get_name(), threat.get_actor_location()))
        try:
            mv = threat.get_component_by_class(unreal.CharacterMovementComponent)
            if mv is not None:
                nap = mv.get_editor_property("nav_agent_props")
                got = []
                for f in ("agent_radius", "agent_height", "agent_max_step_height"):
                    try:
                        got.append("%s=%s" % (f, getattr(nap, f)))
                    except Exception:
                        pass
                out("  CharMoveComp.nav_agent_props %s" % "; ".join(got))
        except Exception as e:
            out("  CharMoveComp.nav_agent_props ERR %s" % e)

    project, pnote = make_project(world)
    out(pnote)
    if project((0.0, 0.0, GROUND_Z)) is None:
        out("VERDICT %s: projection-unusable; an island map would be meaningless" % label)
        flush()
        return

    tp = project(THREAT)
    out("threat project %s -> %s" % (THREAT, tp))

    for ctx, tag in ((threat, "THREAT"), (None, "NONE")):
        out("")
        out("======== [%s] PASS pathfinding_context=%s ========" % (label, tag))
        try:
            run_pass(world, tag, ctx, project, tp)
        except Exception:
            out("PASS %s/%s raised:" % (label, tag))
            out(traceback.format_exc())
        flush()
    out("DONE-WORLD %s" % label)
    flush()
    if label == "PIE":
        try:
            ai_level_test(world, threat, project)
        except Exception:
            out("EXCEPTION in ai_level_test:")
            out(traceback.format_exc())
            flush()


def game_world():
    """The PIE world, when one exists. UnrealEditorSubsystem::GetGameWorld."""
    ues = getattr(unreal, "UnrealEditorSubsystem", None)
    if ues is None:
        return None
    try:
        return unreal.get_editor_subsystem(ues).get_game_world()
    except Exception as e:
        out("get_game_world ERR %s" % e)
        return None


def on_tick(delta):
    # phase 0: editor world, once the bake reports complete
    if _s["phase"] == 0:
        _s["t"] += delta
        if _s["t"] < 8.0:
            return False
        ready = False
        try:
            w, _ = resolve_world()
            if w is not None:
                nav = unreal.NavigationSystemV1.get_navigation_system(w)
                if nav is not None:
                    ready = not nav.is_navigation_being_built_or_locked(w)
        except Exception:
            pass
        if not ready and _s["t"] < 240.0:
            return False
        _s["phase"] = 1
        _s["t"] = 0.0
        out("bake wait done at t=%.1fs ready=%s" % (_s["t"], ready))
        w, wroute = resolve_world()
        out("editor world=%s via %s" % (w.get_name() if w else None, wroute))
        if w is not None:
            try:
                measure(w, "EDITOR")
            except Exception:
                out("EXCEPTION measuring editor world:")
                out(traceback.format_exc())
                flush()
        flush()
        return False

    # phase 1: the PIE world. The failure only reproduces there, and the
    # editor world's mesh is already proven healthy, so the editor/PIE delta
    # is the only measurement left that can change the diagnosis.
    if _s["phase"] == 1:
        _s["t"] += delta
        gw = game_world()
        if gw is None:
            if _s["t"] > 900.0:
                out("TIMEOUT: no PIE world appeared after 900 s; "
                    "PIE-world measurement never ran")
                out("DONE-WORLD NONE")
                flush()
                _s["phase"] = 2
            return False
        # let PIE's own async nav build finish before judging it
        if _s.get("pie_t0") is None:
            _s["pie_t0"] = _s["t"]
            out("PIE world appeared: %s (type=%s); waiting for its nav build"
                % (gw.get_name(), gw.get_type()))
            return False
        ready = False
        try:
            nav = unreal.NavigationSystemV1.get_navigation_system(gw)
            if nav is not None:
                ready = not nav.is_navigation_being_built_or_locked(gw)
        except Exception:
            pass
        # Minimum settle: PIE reports "not building" for a tick or two before
        # its own nav system kicks off, and judging the mesh in that window
        # would repeat the "measure before the bake" error.
        held = _s["t"] - _s["pie_t0"]
        if (not ready or held < 20.0) and held < 180.0:
            return False
        out("PIE nav build wait done after %.1fs ready=%s" % (held, ready))
        _s["phase"] = 2
        try:
            measure(gw, "PIE")
        except Exception:
            out("EXCEPTION measuring PIE world:")
            out(traceback.format_exc())
            flush()
        return False
    return False


def main():
    out("NAVDIAG start")
    cls = getattr(unreal, "EditorPythonScripting", None)
    if cls is not None and hasattr(cls, "set_keep_python_script_alive"):
        try:
            cls.set_keep_python_script_alive(True)
            out("KEEPALIVE OK via unreal.EditorPythonScripting -- editor will NOT self-exit")
        except Exception as e:
            out("KEEPALIVE call FAILED: %s" % e)
            cls = None
    else:
        out("KEEPALIVE UNAVAILABLE")
    try:
        import sys
        out("python=%s unreal=%s" % (sys.version.split()[0],
                                     unreal.SystemLibrary.get_engine_version()))
    except Exception:
        pass
    if cls is not None:
        unreal.register_slate_post_tick_callback(on_tick)
    else:
        out("SKIP measurement: without keep-alive there is no tick after the bake, "
            "and measuring now would describe a navmesh that is not built yet.")
        flush()


try:
    main()
except Exception:
    out("EXCEPTION in main:")
    out(traceback.format_exc())
    flush()
