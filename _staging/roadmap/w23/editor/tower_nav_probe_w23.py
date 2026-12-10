# -*- coding: utf-8 -*-
r"""tower_nav_probe.py -- W19 stage `nav_probe`: L_TowerNight navmesh coverage
and island probe, with an EXPLICIT query extent.

WHY THIS FILE EXISTS
--------------------
AGENTS.md section 2.4 still carries `L_TowerNight` coverage and island count as
UNVERIFIED / NEEDS-EDITOR: the recorded bake band (z 280..2210) disagrees with
the geometry floor.  The Stage A wave (2026-12-08) measured it once (441/441,
islands 1, plus an 11-plane sweep) and ROADMAP.md P0-2 records that.  W19
re-measures it as its own editor process so the receipt does not rest on an
inherited number.  That is the whole claim this stage makes.

REUSE, NOT REINVENTION
----------------------
The measurement is the w10a instrument that PRODUCED the Stage A numbers:

  * `_staging/roadmap/w10a/level_probe.py` -- `check_identity()` loads the map
    and asserts the name three ways (get_current_level -> ULevel path;
    GameplayStatics.get_current_level_name, the documented World->GetMapName()
    wrapper; the world object's own name), plus an actor census.
  * `_staging/roadmap/w10a/navmesh_probe.py` -- `measure()` does the coverage
    grid over the level's real static-mesh AABB, the geometric island flood
    fill at three z tolerances, the 11-plane tower sweep (C.PLANE_SWEEPS), and
    the live RecastNavMesh agent read.

Both are imported as LIBRARIES (`C.NO_AUTORUN = True` before the imports, the
pattern those two files document for themselves), so only this script's pump
runs.

THE TWO TRAPS THIS FILE HONOURS
-------------------------------
1. `project_point_to_navigation`'s `query_extent` DEFAULTS TO (0,0,0), and a
   zero extent matches nothing (`_staging/homecol_final2.json:5`; AGENTS.md
   section 3 trap 6).  The w10a module passes (300,300,300); the W19 brief
   specifies an explicit (200,200,400), and this file overrides `NP.EXT` with
   exactly that before measuring.  Every projection carries it.
2. A path-based island count is an ARTEFACT on this build:
   `find_path_to_location_synchronously` links 0/840 grid-adjacent pairs even
   on the healthy park mesh (`_staging/homecol_close.py:31-36`, AGENTS.md
   section 2.5).  `navmesh_probe.measure()` only attempts path adjacency when a
   PARK control measured > 0 links IN THE SAME PROCESS; this single-map probe
   never measures the park, so adjacency is SKIPPED BY CONSTRUCTION and the
   island number reported is the GEOMETRIC flood fill -- an UPPER BOUND over
   the sampled grid, not the navmesh graph.

THE THREE-WAY MAP ASSERT, AND THE "LogPlayLevel UEDPIE" WORDING
---------------------------------------------------------------
`LogPlayLevel: ... UEDPIE_0_<Name>` is printed when a PIE session starts; an
EDITOR-world load does not print it (`level_probe.py:5-7` states this and the
w10a pack measured it).  This stage is an editor probe, so the engine's own
load witness used here is the editor-mode line pair measured in the w18 E7 log
copy (`_staging/roadmap/w18/logs/w18_e7_probes_20261209-112931Z.log.copy`):

    :2789  Cmd: MAP LOAD FILE="../../../../../GNight/Content/GrandpaNight/Maps/L_TowerNight.umap" ...
    :2800  LogNavigationDataBuild: Display:    RebuildAll building NavData: ... agent radius 44.0.

`level_probe.check_identity()`'s own way3b pattern
(`Loading map|Bringing World|LoadMap|LogWorld`, `level_probe.py:154`) does NOT
match the `Cmd: MAP LOAD FILE=` line -- it is recorded here as LP's number and
a corrected scan (`scan_load_lines` below) is what this probe gates on.  The
UEDPIE form is recorded too, expected 0 in editor mode, so the absence is a
statement about the instrument and not a silent miss.

VERDICT
-------
One `NAV_PROBE VERDICT:` line is printed AFTER the JSON is written:
  PASS        map asserted three ways AND the engine's MAP LOAD FILE line is
              present for a reloaded map AND a navmesh surface was hit by at
              least one probed height.
  FAIL        the map identity assert disagreed, the load line was missing on a
              reload, or the nav measurement raised / could not build a grid.
  UNVERIFIED  the map is confirmed and the grid ran, but NO probed height hit
              a navmesh surface -- "the probe could not answer", which is not
              the same statement as "the map is broken".
Then `NAV_PROBE DONE` (the runner's marker is the VERDICT line itself).

WRITES
------
One JSON per run: `E:\GNight\_staging\roadmap\w19\tower_nav_probe_<utc>.json`
plus a copy at `tower_nav_probe.json` (stable receipt path).  It writes no
.uasset, no .umap, no Config entry; it loads one map into the editor world and
measures it.
"""

import json
import os
import re
import sys
import time
import traceback

HERE = r"E:\GNight\_staging\roadmap\w23\editor"
# The three helper modules live in the SIBLING w10a directory and are imported
# below as libraries.  The runtime path decision, stated once:
#
#   1. derive the candidate from __file__ (w19/tower_nav_probe.py ->
#      roadmap/w10a) when __file__ exists -- `-ExecutePythonScript` does not
#      guarantee it, which is why slot_dump.py:106-107 keeps a fallback too;
#   2. accept the candidate only if the directory really exists;
#   3. otherwise fall back to the absolute path that is true on this host.
#
# The insert happens BEFORE the imports, as it must: a bare import without it
# fails at editor run time.  A static analyzer (Pyright) cannot see a sys.path
# mutation and will still mark `w10a_common` / `level_probe` / `navmesh_probe`
# unresolved -- that warning is about static resolution, not about the run.
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
try:
    from pathlib import Path as _Path
    _w10a_candidate = _Path(__file__).resolve().parent.parent / "w10a"
    if _w10a_candidate.is_dir():
        W10A_DIR = str(_w10a_candidate)
except (NameError, OSError):
    pass
if W10A_DIR not in sys.path:
    sys.path.insert(0, W10A_DIR)

import unreal                                                        # noqa: E402  (editor-only; the one import no static checker can resolve)
# Pyright cannot see the sys.path.insert above; the imports resolve at RUN time
# (proven with importlib.util.find_spec: all three resolvable=True).  The
# suppression is line-scoped to that one rule, not a file-wide setting.
import w10a_common as C                                              # noqa: E402  # pyright: ignore[reportMissingImports]

# Captured BEFORE the siblings are imported as libraries (their own pattern).
_ENTRY = not C.NO_AUTORUN
C.NO_AUTORUN = True

import level_probe as LP                                             # noqa: E402  # pyright: ignore[reportMissingImports]
import navmesh_probe as NP                                           # noqa: E402  # pyright: ignore[reportMissingImports]

MAP_SHORT = "L_TowerNight"
GRID_N = 21                                  # navmesh_probe.measure() hardcodes 21
QUERY_EXTENT = (200.0, 200.0, 400.0)         # the W19 brief's explicit extent
STAMP = time.strftime("%Y%m%d-%H%M%SZ", time.gmtime())
OUT_JSON = os.path.join(HERE, "tower_nav_probe_%s.json" % STAMP)
OUT_LATEST = os.path.join(HERE, "tower_nav_probe.json")


def out(msg=""):
    C.log("NAV_PROBE | " + str(msg))


def ensure_out_dir():
    try:
        if not os.path.isdir(HERE):
            os.makedirs(HERE)
        return True
    except OSError as exc:                                          # noqa: BLE001
        # The log is the primary receipt; a missing JSON dir must not abort the
        # measurement, but it must be SAID, not swallowed.
        C.log("NAV_PROBE | cannot create %s: %s: %s"
              % (HERE, type(exc).__name__, exc))
        return False


def scan_load_lines(short, mark):
    """The engine's own editor-load witnesses, scanned from a pre-load offset.

    Patterns measured in the w18 E7 log copy (line numbers in the module
    docstring): `Cmd: MAP LOAD FILE=...<short>.umap`, the audio-device
    registration naming the world, the Chaos debug-draw scene line, and the
    navigation bake line that carries the live agent radius.  The UEDPIE form
    is recorded too and is expected 0 on an editor load.
    """
    pats = {
        "map_load_file": re.compile(
            r"Cmd: MAP LOAD FILE=.*%s\.umap" % re.escape(short)),
        "world_registered": re.compile(
            r"registered with world '%s'" % re.escape(short)),
        "chaos_world": re.compile(
            r"Creating Chaos Debug Draw Scene for world %s" % re.escape(short)),
        "nav_rebuild": re.compile(
            r"RebuildAll building NavData.*agent radius ([0-9.]+)"),
        "uedpie_load": re.compile(
            r"LogPlayLevel:.*UEDPIE_\d+_%s" % re.escape(short)),
    }
    got = C.LOG.grep(mark, pats, cap=6)
    return {"counts": got["counts"], "lines": got["lines"],
            "mark": mark, "log": C.LOG_PATH, "log_source": C.LOG_SOURCE}


def print_map_assert(identity, load_lines):
    out("map_assert way1(get_current_level)=%r way2(get_current_level_name)=%r "
        "way2b(world.get_map_name)=%r present=%s way3(world.get_name)=%r"
        % (identity.get("way1_current_level"),
           identity.get("way2_get_current_level_name"),
           identity.get("way2b_world_get_map_name"),
           identity.get("world_has_get_map_name"),
           identity.get("way3_world_name")))
    out("map_assert pass=%s reloaded=%s actor_census=%s lp_way3_log_count=%s"
        % (identity.get("pass"), identity.get("reloaded"),
           identity.get("actor_count"), identity.get("way3_log_count")))
    counts = load_lines.get("counts") or {}
    out("load_lines map_load_file=%s world_registered=%s chaos_world=%s "
        "nav_rebuild=%s uedpie_load=%s (UEDPIE is PIE-only; editor load uses "
        "Cmd: MAP LOAD FILE)"
        % (counts.get("map_load_file"), counts.get("world_registered"),
           counts.get("chaos_world"), counts.get("nav_rebuild"),
           counts.get("uedpie_load")))
    for name, lines in (load_lines.get("lines") or {}).items():
        for line in (lines or [])[:2]:
            out("  [%s] %s" % (name, line.strip()[:220]))


def print_nav(nav):
    agent = nav.get("agent") or {}
    out("agent radius=%s height=%s source=%s actors=%s"
        % (agent.get("agent_radius"), agent.get("agent_height"),
           agent.get("source"), agent.get("actor_count")))
    grids = nav.get("grids") or {}
    for name, g in grids.items():
        out("grid %s tested=%s on_mesh=%s z=[%s..%s] step=%s origin_xy=%s"
            % (name, g.get("tested"), g.get("on_mesh"), g.get("z_min"),
               g.get("z_max"), g.get("step_cm"), g.get("origin_xy")))
    isl = nav.get("islands_geometric") or {}
    for tag in ("half_step", "one_step", "two_step"):
        one = isl.get(tag) or {}
        out("islands %s count=%s z_tol=%s largest=%s"
            % (tag, one.get("count"), one.get("z_tol"),
               (one.get("largest") or [])[:6]))
    planes = nav.get("planes") or {}
    if planes:
        out("planes %s" % " ".join(
            "z=%s:%s/%s" % (k, v.get("on_mesh"), v.get("tested"))
            for k, v in sorted(planes.items(), key=lambda kv: float(kv[0]))))
        band = nav.get("plane_band") or {}
        out("plane_band planes_with_hits=%s best=%s"
            % (band.get("planes_with_hits"), band.get("best")))
    adj = nav.get("adjacency") or {}
    out("adjacency %s" % (adj.get("skipped") or
                          "links=%s/%s" % (adj.get("links"), adj.get("tested"))))
    prim_name = (nav.get("summary") or {}).get("primary_grid")
    prim = grids.get(prim_name) if prim_name else None
    if prim and prim.get("ascii"):
        out("ascii primary=%s (# on mesh, . off)" % prim_name)
        for row in prim["ascii"]:
            out("  " + row)


def run():
    R = {
        "script": "tower_nav_probe.py",
        "stage": "nav_probe",
        "started": C.iso(),
        "map": MAP_SHORT,
        "grid_n": GRID_N,
        "query_extent_cm": list(QUERY_EXTENT),
        "w10a_extent_cm": list(C.PROBE_EXTENT),
        "abslog": C.LOG_PATH,
        "log_source": C.LOG_SOURCE,
        "read_only": True,
        "writes": "one JSON under _staging/roadmap/w23/editor; no .uasset/.umap/Config",
    }
    # Hardcoded, not __file__: -ExecutePythonScript does not guarantee it, and
    # slot_dump.py's start line uses the same form for the same reason.
    out("start pid=%s script=%s" % (os.getpid(),
                                    os.path.join(HERE, "tower_nav_probe_w23.py")))
    out("abslog=%s source=%s" % (C.LOG_PATH, C.LOG_SOURCE))
    ensure_out_dir()

    # W23: the brief's one addition -- z=1050 is the only unsampled height in
    # the AGENTS.md section 6.4 register (the w19 sweep went 0..2200 with a gap
    # between 800 and 1200).  C.PLANE_SWEEPS is the shared w10a_common list that
    # navmesh_probe.measure() reads; mutating it here (same module object) adds
    # the plane WITHOUT editing the shared file or changing any other level.
    base = list(C.PLANE_SWEEPS.get(MAP_SHORT) or [])
    merged = sorted(set(base + [1050.0]))
    C.PLANE_SWEEPS[MAP_SHORT] = merged
    R["plane_sweeps_cm"] = merged
    R["plane_added_w23"] = [z for z in merged if z not in base]
    out("plane sweep z=%s (w23 added %s)"
        % (",".join("%.0f" % z for z in merged),
           ",".join("%.0f" % z for z in R["plane_added_w23"]) or "<none>"))

    # The explicit extent must be in place before ANY projection runs.
    NP.EXT = unreal.Vector(*QUERY_EXTENT)
    out("projection extent set to (%.0f,%.0f,%.0f) cm -- never the (0,0,0) default"
        % QUERY_EXTENT)

    identity = None
    try:
        identity = yield from LP.check_identity(MAP_SHORT, do_load=True)
    except Exception as exc:                                        # noqa: BLE001
        R["identity_exception"] = "%s: %s" % (type(exc).__name__, exc)
        out("identity EXCEPTION %s: %s" % (type(exc).__name__, str(exc)[:300]))
    R["identity"] = identity or {}

    load_lines = {"counts": {}, "lines": {}, "error": "no identity result"}
    if identity is not None:
        try:
            load_lines = scan_load_lines(MAP_SHORT, identity.get("load_mark"))
        except Exception as exc:                                    # noqa: BLE001
            load_lines["error"] = "%s: %s" % (type(exc).__name__, exc)
            out("load-line scan EXCEPTION %s: %s"
                % (type(exc).__name__, str(exc)[:300]))
    R["load_lines"] = load_lines
    if identity is not None:
        print_map_assert(identity, load_lines)

    nav = None
    if identity is not None and identity.get("pass"):
        try:
            nav = yield from NP.measure(MAP_SHORT, identity=identity)
        except Exception as exc:                                    # noqa: BLE001
            R["nav_exception"] = "%s: %s" % (type(exc).__name__, exc)
            R["nav_traceback"] = traceback.format_exc()
            out("nav measurement EXCEPTION %s: %s"
                % (type(exc).__name__, str(exc)[:400]))
    R["nav"] = nav
    if nav:
        print_nav(nav)

    # ------------------------------------------------------------- verdict
    verdict = "FAIL"
    reason = ""
    counts = load_lines.get("counts") or {}
    load_line = int(counts.get("map_load_file") or 0)
    nav_rebuild = int(counts.get("nav_rebuild") or 0)
    summary = (nav or {}).get("summary") or {}
    grids = (nav or {}).get("grids") or {}
    prim_name = summary.get("primary_grid")
    prim = grids.get(prim_name) if prim_name else {}
    prim = prim or {}
    on_mesh = int(summary.get("on_mesh") or 0)
    tested = int(summary.get("tested") or 0)
    islands = ((nav or {}).get("islands_geometric") or {}).get("one_step") or {}
    island_count = islands.get("count")
    largest = (islands.get("largest") or [0])[0]
    planes = (nav or {}).get("planes") or {}
    planes_hit = [k for k, v in planes.items() if int(v.get("on_mesh") or 0) > 0]
    planes_any = any(int(v.get("on_mesh") or 0) > 0 for v in planes.values())
    agent = (nav or {}).get("agent") or {}
    proj_error_text = (nav or {}).get("proj_errors") or dict(NP._PROJ_ERRORS)
    R["proj_errors"] = proj_error_text
    proj_errors = len(proj_error_text)

    if identity is None or not identity.get("pass"):
        reason = "map identity assert did not pass"
    elif identity.get("reloaded") and load_line == 0:
        reason = "reloaded map but no engine 'Cmd: MAP LOAD FILE=' line in the window"
    elif nav is None:
        reason = (("nav measurement raised: %s" % R.get("nav_exception"))
                  if R.get("nav_exception") else "nav measurement did not run")
    elif "error" in nav and not summary:
        reason = "nav measurement could not build a grid: %s" % nav.get("error")
    elif on_mesh == 0 and not planes_any:
        verdict = "UNVERIFIED"
        reason = "map confirmed, grid ran, no probed height hit a navmesh surface"
    else:
        verdict = "PASS"
        reason = ""

    R["verdict"] = {"verdict": verdict, "reason": reason,
                    "map_assert": bool(identity and identity.get("pass")),
                    "map_load_file_lines": load_line,
                    "nav_rebuild_lines": nav_rebuild,
                    "primary_grid": prim_name, "on_mesh": on_mesh,
                    "tested": tested, "islands_one_step": island_count,
                    "largest_island": largest,
                    "planes_with_hits": len(planes_hit),
                    "planes_total": len(planes),
                    "agent": [agent.get("agent_radius"),
                              agent.get("agent_height")],
                    "proj_errors": proj_errors}
    R["finished"] = C.iso()

    try:
        with open(OUT_JSON, "w", encoding="utf-8") as fh:
            json.dump(R, fh, indent=1, default=str)
        with open(OUT_LATEST, "w", encoding="utf-8") as fh:
            json.dump(R, fh, indent=1, default=str)
        out("JSON -> %s" % OUT_JSON)
        out("JSON -> %s" % OUT_LATEST)
    except OSError as exc:                                          # noqa: BLE001
        out("JSON WRITE FAILED %s: %s: %s" % (OUT_JSON, type(exc).__name__, exc))
        verdict = "FAIL"
        reason = (reason + "; " if reason else "") + "JSON write failed"

    # The ONE marker line.  Written last, after the JSON, so the runner's
    # post-marker kill cannot land before the data is on disk.
    C.log("NAV_PROBE VERDICT: %s map=%s map_assert=%s load_line=%d nav_rebuild=%d "
          "primary=%s on_mesh=%d/%d islands_geometric=%s largest=%s "
          "planes_with_hits=%d/%d agent=%s/%s proj_errors=%d%s"
          % (verdict, MAP_SHORT,
             "PASS" if (identity and identity.get("pass")) else "FAIL",
             load_line, nav_rebuild, prim_name, on_mesh, tested,
             island_count, largest, len(planes_hit), len(planes),
             agent.get("agent_radius"), agent.get("agent_height"), proj_errors,
             (" reason=%s" % reason) if reason else ""))
    C.log("NAV_PROBE DONE")
    return R


if _ENTRY:
    # C.ensure_dirs() is deliberately NOT called: it creates w10a's SHOTS /
    # MASTER_JSON directories, and this lane writes only under w19/.
    C.setup_stdout()
    C.log("tower_nav_probe: start pid=%s" % os.getpid())
    C.Pump(run(), "tower_nav_probe").start()
