# -*- coding: utf-8 -*-
"""navmesh_probe.py -- W10a check B: navmesh coverage, adjacency and islands on
UE 5.9, measured with an EXPLICIT query extent.

WHY EVERY CALL PASSES query_extent
  _staging/homecol_final4.py's correction log C1 is a measurement on this project:
  project_point_to_navigation's `query_extent` DEFAULTS TO (0,0,0), and a zero
  extent matches NOTHING.  Four earlier runs reported "no floor" 1681 times from
  the default.  PROBE_EXTENT below is (300,300,300) and is never omitted.

THE RETURN SHAPE, also measured (C2 in that same file): Vector-or-None on this
build, not the (bool, Vector) tuple the docstring implies.  norm_proj() tolerates
both, and proj() records any exception text instead of counting it as "off mesh".

WHAT AN ISLAND COUNT HERE IS, AND IS NOT
  The 5.8 run measured find_path_to_location_synchronously linking 0 of 840
  grid-adjacent pairs in the PARK, where adjacency is documented 840/840 even with
  the threat as PathfindingContext.  So a path-based island count is an artefact
  of the instrument.  This file therefore reports TWO things, separately labelled:

    adjacency  path links, attempted on the park as the CONTROL, and on another
               level only when the park control came back healthy this session.
    islands    a GEOMETRIC flood fill over the projected samples: two samples are
               joined when they are 4-neighbours AND their projected z differs by
               at most z_tol.  This is an UPPER BOUND on the sampled grid, not the
               navmesh graph, and it is reported at three z tolerances so a
               reader can see how sensitive the number is.

THE TOWER PLANE SWEEP answers the open question from AGENTS.md section 2.4: the
recorded bake band was z 280..2210 while the geometry floor is unknown, so a
single z=0 grid cannot distinguish "no navmesh" from "navmesh above the floor".
"""

import os
import sys
import time
import traceback

sys.path.insert(0, r"E:\GNight\_staging\roadmap\w10a")

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# See level_probe.py: the flag is captured first, THEN the siblings are imported as
# libraries.  Without this, `py navmesh_probe.py` would also start level_probe's
# pump (measuring all four levels) at the same time as its own.
_ENTRY = not C.NO_AUTORUN
C.NO_AUTORUN = True

import level_probe as LP                                        # noqa: E402

REPORT = os.path.join(C.HERE, "navmesh_probe.json")
EXT = unreal.Vector(*C.PROBE_EXTENT)

# Set by the park run in THIS session.  None = no control measured; 0 = the
# instrument is known-broken on this build; >0 = usable, so other levels get it.
PARK_CONTROL = {"links": None, "tested": None}

_PROJ_ERRORS = {}
_LINK_ERRORS = {"count": 0, "first": None}
_LAST_CTX = {"actor": None}


def out(msg):
    C.log("NAV " + str(msg))


def ready(w):
    n = C.attempt("nav.get_system",
                  lambda: unreal.NavigationSystemV1.get_navigation_system(w))
    if n is None:
        return False
    busy = C.attempt("nav.is_building", lambda: n.is_navigation_being_built_or_locked(w),
                     True)
    return not bool(busy)


def norm_proj(r):
    """Vector-or-None per this build's docstring; tolerate the tuple shape too."""
    if r is None or isinstance(r, bool):
        return None
    if isinstance(r, (tuple, list)):
        if len(r) < 2 or not bool(r[0]) or r[1] is None:
            return None
        v = r[1]
    else:
        v = r
    try:
        return (round(v.x, 1), round(v.y, 1), round(v.z, 1))
    except Exception:                                     # noqa: BLE001
        return None


def proj(w, x, y, z):
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            w, unreal.Vector(x, y, z), None, None, EXT)
    except Exception as exc:                              # noqa: BLE001
        key = "%s: %s" % (type(exc).__name__, str(exc)[:120])
        _PROJ_ERRORS[key] = _PROJ_ERRORS.get(key, 0) + 1
        return {"ok": False, "err": key}
    p = norm_proj(r)
    return {"ok": False} if p is None else {"ok": True, "x": p[0], "y": p[1], "z": p[2]}


def linked(w, a, b, ctx):
    """find_path_to_location_synchronously, tolerant of the return shape.

    Every exception is COUNTED and its first text kept; the 5.8 run swallowed
    them, which is how a broken pathfinder became "315 islands".
    """
    extras = ((ctx,), ()) if ctx is not None else ((),)
    for extra in extras:
        try:
            p = unreal.NavigationSystemV1.find_path_to_location_synchronously(
                w, unreal.Vector(a[0], a[1], a[2]),
                unreal.Vector(b[0], b[1], b[2]), *extra)
        except Exception as exc:                          # noqa: BLE001
            _LINK_ERRORS["count"] += 1
            if _LINK_ERRORS["first"] is None:
                _LINK_ERRORS["first"] = "%s: %s" % (type(exc).__name__, str(exc)[:300])
            continue
        if p is True:
            return True
        if p is None or isinstance(p, bool):
            continue
        if isinstance(p, (tuple, list)):
            if len(p) >= 1 and bool(p[0]):
                return True
            continue
        return True
    return False


# ------------------------------------------------------------------- measurement
def scan_grid(w, x0, y0, step, n, z, tag, keep_pts=True):
    pts = {}
    tested = 0
    t0 = time.time()
    for i in range(n):
        for k in range(n):
            tested += 1
            p = proj(w, x0 + i * step, y0 + k * step, z)
            if p.get("ok"):
                pts[(i, k)] = (p["x"], p["y"], p["z"])
    zs = [v[2] for v in pts.values()]
    R = {"tag": tag, "tested": tested, "on_mesh": len(pts),
         "step_cm": step, "origin_xy": [x0, y0], "probe_z": z,
         "z_min": round(min(zs), 1) if zs else None,
         "z_max": round(max(zs), 1) if zs else None,
         "seconds": round(time.time() - t0, 2)}
    if keep_pts:
        R["pts"] = dict(("%d,%d" % k, v) for k, v in pts.items())
    R["ascii"] = ascii_map(pts, n)
    return R


def ascii_map(pts, n):
    """21 rows, '#' on mesh and '.' off.  A picture the receipt can paste."""
    rows = []
    for k in range(n):
        rows.append("".join("#" if (i, k) in pts else "." for i in range(n)))
    return rows


def islands(pts, z_tol):
    seen = set()
    comps = []
    for start in pts:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        comp = []
        while stack:
            c = stack.pop()
            comp.append(c)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nb = (c[0] + d[0], c[1] + d[1])
                if nb in pts and nb not in seen:
                    if abs(pts[nb][2] - pts[c][2]) <= z_tol:
                        seen.add(nb)
                        stack.append(nb)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return comps


def path_adjacency(w, pts, ctx, budget_s=240.0):
    pairs = []
    for (i, k) in pts:
        for d in ((1, 0), (0, 1)):
            nb = (i + d[0], k + d[1])
            if nb in pts:
                pairs.append(((i, k), nb))
    t0 = time.time()
    links = 0
    tested = 0
    truncated = False
    rate = None
    for a, b in pairs:
        if time.time() - t0 > budget_s:
            truncated = True
            break
        tested += 1
        if linked(w, pts[a], pts[b], ctx):
            links += 1
        if tested == 40 and rate is None:
            rate = round(tested / max(0.001, time.time() - t0), 1)
    return {"pairs": len(pairs), "tested": tested, "links": links,
            "truncated": truncated, "budget_s": budget_s,
            "links_per_s_at_40": rate,
            "link_errors": _LINK_ERRORS["count"],
            "first_link_error": _LINK_ERRORS["first"],
            "seconds": round(time.time() - t0, 2)}


def find_threat_context(w):
    cls = getattr(unreal, "GNThreat", None)
    if cls is None:
        out("GNThreat is not exposed to Python in this build")
        return None
    acts = C.attempt("threat_census",
                     lambda: unreal.GameplayStatics.get_all_actors_of_class(w, cls),
                     []) or []
    return acts[0] if acts else None


def agent_measure(w):
    """Read the LIVE navmesh actor's agent values -- the 44/196 authoring, measured."""
    R = {"values": {}}
    actors = C.attempt(
        "recast_census",
        lambda: unreal.GameplayStatics.get_all_actors_of_class(w, unreal.RecastNavMesh),
        None) if hasattr(unreal, "RecastNavMesh") else None
    if actors is not None:
        R["source"] = "GameplayStatics.get_all_actors_of_class(unreal.RecastNavMesh)"
        actors = list(actors)
    else:
        all_acts = C.attempt(
            "actor_census",
            lambda: unreal.get_editor_subsystem(
                unreal.EditorActorSubsystem).get_all_level_actors(), []) or []
        actors = []
        for a in all_acts:
            cn = C.attempt("actor.class", lambda a=a: a.get_class().get_name(), "")
            if "RecastNavMesh" in str(cn):
                actors.append(a)
        R["source"] = "get_all_level_actors filtered by class name (RecastNavMesh)"
    R["actor_count"] = len(actors)
    R["actors"] = []
    props = ("agent_radius", "agent_height", "agent_step_height", "agent_max_slope",
             "cell_size", "cell_height", "tile_size_uu",
             "bforce_rebuild_on_load", "bdraw_failed_agent")
    for a in actors[:4]:
        one = {"name": C.attempt("navdata.get_name", lambda a=a: a.get_name())}
        for p in props:
            one[p] = C.attempt("navdata.%s" % p,
                               lambda a=a, p=p: a.get_editor_property(p),
                               "<absent>")
        R["actors"].append(one)
    first = R["actors"][0] if R["actors"] else {}
    R["agent_radius"] = first.get("agent_radius")
    R["agent_height"] = first.get("agent_height")
    return R


def static_mesh_aabb(w):
    acts = C.attempt(
        "actor_census",
        lambda: unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors(), []) or []
    mn = [1e18, 1e18, 1e18]
    mx = [-1e18, -1e18, -1e18]
    n = 0
    errs = {}
    for a in acts:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        try:
            r = a.get_actor_bounds(False)
        except Exception as exc:                          # noqa: BLE001
            key = "%s: %s" % (type(exc).__name__, str(exc)[:120])
            errs[key] = errs.get(key, 0) + 1
            continue
        if isinstance(r, (tuple, list)) and len(r) >= 2:
            o, e = r[0], r[1]
        else:
            o, e = getattr(r, "origin", None), getattr(r, "box_extent", None)
        if o is None or e is None:
            errs["unparsed get_actor_bounds"] = errs.get("unparsed get_actor_bounds", 0) + 1
            continue
        n += 1
        for ax in range(3):
            lo = getattr(o, ("x", "y", "z")[ax]) - getattr(e, ("x", "y", "z")[ax])
            hi = getattr(o, ("x", "y", "z")[ax]) + getattr(e, ("x", "y", "z")[ax])
            mn[ax] = min(mn[ax], lo)
            mx[ax] = max(mx[ax], hi)
    if not n:
        return {"count": 0, "errors": errs}
    return {"count": n, "min": [round(v, 1) for v in mn],
            "max": [round(v, 1) for v in mx],
            "span": [round(mx[i] - mn[i], 1) for i in range(3)],
            "errors": errs}


# ---------------------------------------------------------------------- per level
def measure(short, identity=None):
    """Generator.  Full navmesh measurement for one level."""
    R = {"map": short, "started": C.iso()}
    if identity is None:
        identity = yield from LP.check_identity(short, do_load=True)
    R["identity_pass"] = bool(identity.get("pass"))
    if not R["identity_pass"]:
        R["error"] = ("map identity did not pass -- refusing to measure a world I "
                      "cannot name (this is the trap-7 guard, not a formality)")
        out("%-14s SKIPPED: %s" % (short, R["error"]))
        return R

    w = C.ew()
    yield from C.wait_for(lambda: ready(w), 180.0, "navmesh idle on %s" % short)
    R["agent"] = agent_measure(w)
    out("%-14s live agent radius=%s height=%s (authored 44/196, cfg line %d)"
        % (short, R["agent"].get("agent_radius"), R["agent"].get("agent_height"),
           C.AGENT_CFG_LINE))

    grids = {}
    base = C.BASELINE_GRIDS.get(short)
    if base:
        grids["baseline"] = scan_grid(w, base["x0"], base["y0"], base["step"],
                                      base["n"], 0.0,
                                      "baseline 21x21@%g z=0" % base["step"])
        grids["baseline"]["baseline_note"] = base["note"]

    aabb = static_mesh_aabb(w)
    R["static_mesh_aabb"] = aabb
    if aabb.get("count"):
        span_x, span_y = aabb["span"][0], aabb["span"][1]
        step = round(max(span_x, span_y, 100.0) / 20.0, 1)
        z = round(aabb["min"][2] + 5.0, 1)
        grids["bounds"] = scan_grid(w, aabb["min"][0], aabb["min"][1], step, 21, z,
                                    "bounds 21x21@%g z=%.1f (static-mesh AABB)" % (step, z))
        grids["bounds"]["aabb_note"] = ("step = max(span_x, span_y) / 20 so the grid "
                                        "covers the level's real static geometry; "
                                        "z = aabb_min_z + 5 cm")
    R["grids"] = grids

    prim_name = "baseline" if "baseline" in grids else ("bounds" if "bounds" in grids else None)
    R["primary"] = prim_name
    if prim_name is None:
        R["error"] = "no grid could be built"
        out("%-14s FAIL no grid" % short)
        return R
    prim = grids[prim_name]
    pts = dict()
    for key, v in prim.get("pts", {}).items():
        i, k = key.split(",")
        pts[(int(i), int(k))] = tuple(v)
    step = prim["step_cm"]

    # ---- geometric islands (upper bound; see module docstring)
    isl = {}
    for tag, tol in (("half_step", step * 0.5), ("one_step", step),
                     ("two_step", step * 2.0)):
        comps = islands(pts, tol)
        isl[tag] = {"z_tol": round(tol, 1), "count": len(comps),
                    "total_pts": sum(len(c) for c in comps),
                    "largest": [len(c) for c in comps[:12]]}
    R["islands_geometric"] = isl
    R["islands_note"] = ("GEOMETRIC UPPER BOUND over the sampled grid, NOT the navmesh "
                         "graph: 4-neighbours are joined when |dz| <= z_tol.  The "
                         "path-based count is R['adjacency'], valid only when the park "
                         "control returned links > 0.")

    # ---- plane sweep (coverage vs height; tower's open question)
    planes = C.PLANE_SWEEPS.get(short) or []
    R["planes"] = {}
    # Same XY as the primary grid on purpose: a plane sweep compares heights, so
    # varying the XY footprint between planes would confound the two axes.
    for z in planes:
        g = scan_grid(w, prim["origin_xy"][0], prim["origin_xy"][1],
                      step, 21, z, "plane z=%.0f" % z, keep_pts=False)
        R["planes"]["%.0f" % z] = {"on_mesh": g["on_mesh"], "tested": g["tested"],
                                   "z_min": g["z_min"], "z_max": g["z_max"]}
    if planes:
        hit = [(float(k), v["on_mesh"]) for k, v in R["planes"].items() if v["on_mesh"]]
        R["plane_band"] = {"planes": planes,
                           "planes_with_hits": len(hit),
                           "best": max(hit, key=lambda kv: kv[1]) if hit else None}

    # ---- path adjacency: park is the control
    ctx = find_threat_context(w)
    _LAST_CTX["actor"] = ctx
    R["pathfinding_context"] = C.attempt("ctx.get_name", lambda: ctx.get_name()) \
        if ctx is not None else None
    if short == "L_ParkNight":
        adj = path_adjacency(w, pts, ctx)
        PARK_CONTROL["links"] = adj["links"]
        PARK_CONTROL["tested"] = adj["tested"]
        R["adjacency"] = adj
        out("%-14s ADJACENCY %d/%d links%s ctx=%s"
            % (short, adj["links"], adj["tested"],
               " TRUNCATED" if adj["truncated"] else "", R["pathfinding_context"]))
    elif PARK_CONTROL["links"] is None:
        R["adjacency"] = {"skipped": "no park control was measured in this session"}
    elif PARK_CONTROL["links"] == 0:
        R["adjacency"] = {"skipped": ("park control returned 0/%d links, so path-based "
                                      "adjacency is not a usable instrument on this "
                                      "build" % (PARK_CONTROL["tested"] or 0))}
    else:
        R["adjacency"] = path_adjacency(w, pts, ctx)

    R["summary"] = {"map": short, "primary_grid": prim_name,
                    "tested": prim["tested"], "on_mesh": prim["on_mesh"],
                    "islands_one_step": isl["one_step"]["count"],
                    "adjacency": (R["adjacency"].get("links") if "links" in R["adjacency"] else None),
                    "agent": [R["agent"].get("agent_radius"), R["agent"].get("agent_height")]}
    R["finished"] = C.iso()
    out("%-14s %-8s on_mesh=%d/%d islands(one_step)=%d->%d z=[%s..%s]"
        % (short, prim_name, prim["on_mesh"], prim["tested"],
           isl["one_step"]["count"], isl["one_step"]["largest"][0] if isl["one_step"]["largest"] else 0,
           prim["z_min"], prim["z_max"]))
    return R


def run_all():
    R = {"started": C.iso(), "cfg_agent": None, "levels": {},
         "proj_errors": _PROJ_ERRORS}
    for short in C.MAP_ORDER:
        try:
            one = yield from measure(short)
        except Exception as exc:                          # noqa: BLE001
            one = {"map": short, "error": "%s: %s" % (type(exc).__name__, exc),
                   "traceback": traceback.format_exc()}
            out("%-14s EXCEPTION %s: %s" % (short, type(exc).__name__, str(exc)[:400]))
        R["levels"][short] = one
        C.write_json(REPORT, R)
    R["proj_errors"] = _PROJ_ERRORS
    R["park_control"] = dict(PARK_CONTROL)
    C.write_json(REPORT, R)
    return R


def run(levels=None):
    """Generator.  `levels` None = every map; used by the master with its own order."""
    R = {"started": C.iso(), "levels": {}, "park_control": None}
    for short in (levels or C.MAP_ORDER):
        try:
            one = yield from measure(short)
        except Exception as exc:                          # noqa: BLE001
            one = {"map": short, "error": "%s: %s" % (type(exc).__name__, exc),
                   "traceback": traceback.format_exc()}
            out("%-14s EXCEPTION %s: %s" % (short, type(exc).__name__, str(exc)[:400]))
        R["levels"][short] = one
        C.write_json(REPORT, R)
    R["proj_errors"] = dict(_PROJ_ERRORS)
    R["park_control"] = dict(PARK_CONTROL)
    R["finished"] = C.iso()
    C.write_json(REPORT, R)
    return R


if _ENTRY:
    C.setup_stdout()
    C.ensure_dirs()
    C.log("navmesh_probe: start pid=%s" % os.getpid())
    C.Pump(run(), "navmesh_probe").start()
