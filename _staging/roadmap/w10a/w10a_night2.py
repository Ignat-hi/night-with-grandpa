# -*- coding: utf-8 -*-
r"""w10a_night2.py -- the EVASIVE night, alone: boot, PIE on the park, one night.

WHY A SEPARATE DRIVER AND NOT w10a_master.py
  The master's Stage A run already produced the four map identities, the navmesh
  sweeps and the render frames the orchestrator judged.  Re-running it would
  overwrite those frames while the verdict on disk refers to the old captures.
  This driver does exactly one thing: one PIE night with
  `pie_night.play_night()`, which since 2026-12-08 drives the real pawn out of the
  antagonist's way (see `pie_night.Evasion`: `AddMovementInput` + `SetSprintHeld`,
  the same two BlueprintCallable calls the C++ verb driver makes).

WHY NO LEVEL LOAD
  The editor boots on EditorStartupMap = L_ParkNight (Config/DefaultEngine.ini:3),
  so a fresh launch is already on the park.  The driver ASSERTS the boot map two
  ways (`get_current_level` and the literal path) and refuses to start PIE on any
  other map -- a night on the wrong level would look identical in every other line.

OUTPUT
  E:\GNight\_staging\roadmap\w10a\w10a_night2.json
  [w10a] NIGHT2 DONE ok=<0|1> json=<path>   -- the launcher's stop marker
  ok=1 means an outcome line was reached (survived OR failed -- a loss under
  evasion is a finding, not a pack failure); ok=0 means the pack did not get that
  far and every claim in the JSON is partial.
"""

import os
import sys
import time
import traceback

sys.path.insert(0, r"E:\GNight\_staging\roadmap\w10a")

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# Must be set BEFORE the sibling module is imported: its module body only starts a
# pump when this is False (the same contract w10a_master.py uses).
C.NO_AUTORUN = True

import pie_night as PN                                          # noqa: E402

REPORT = os.path.join(C.HERE, "w10a_night2.json")

# ------------------------------------------------------------- navmesh readiness
# MEASURED DEFECT 2026-12-08 (night2 run 1, lead finding): PIE was started ~5 s
# after the map loaded.  The threat's own projection then failed 60/60 attempts
# over 8 min (`no-polygon-within-max-ladder-extent`, requested=(0,2600,116)), he
# stayed off-mesh at (0,2600,116) through both chase beats, and the night "won"
# 360.006 s against an antagonist who never moved a centimetre.  Stage A, which ran
# its A2 nav sweeps BEFORE PIE, projected the SAME request at rung 0
# (`threat nav projection ... requested=(0,2600,127) projected=(0,2600,20) ...
# rung=0`, `w10a_editor_20261208-034657.log.copy:3768`), so the spawn point is on
# the mesh and the only difference is readiness.  `RebuildAll ... load time: 0.04s`
# (`w10a_night2_20261208-045744.log.copy:3278`) is an ASSET load, not a built mesh.
# The gate below is the instrument that tells the two apart: a real
# project_point_to_navigation with an explicit extent (default (0,0,0) matches
# NOTHING -- AGENTS.md section 3 trap 6), polled until it answers.
NAV_GATE_EXTENT = (300.0, 300.0, 300.0)
NAV_GATE_EDITOR_TIMEOUT_S = 600.0
NAV_GATE_PIE_TIMEOUT_S = 300.0


def nav_projection(world):
    """One projection of the authored start.  -> {"ok": bool, ...}."""
    if world is None:
        return {"ok": False, "err": "no world"}
    p = C.PLAYER_START_0
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            world, unreal.Vector(p[0], p[1], p[2]), None, None,
            unreal.Vector(*NAV_GATE_EXTENT))
    except Exception as exc:                              # noqa: BLE001
        return {"ok": False,
                "err": "%s: %s" % (type(exc).__name__, str(exc)[:200])}
    if r is None:
        return {"ok": False, "err": "None (point is off the navmesh)"}
    if isinstance(r, (tuple, list)):
        r = r[1] if len(r) > 1 else (r[0] if r else None)
    if r is None:
        return {"ok": False, "err": "unreadable tuple return"}
    try:
        return {"ok": True,
                "point": [round(float(r.x), 1), round(float(r.y), 1),
                          round(float(r.z), 1)]}
    except Exception as exc:                              # noqa: BLE001
        return {"ok": False, "err": "return has no xyz: %s" % str(exc)[:120]}


def nav_gate(label, world_fn, timeout):
    """Generator.  Polls the REAL navmesh until the authored start projects.

    A miss past the deadline is a loud failure the caller refuses to run a night
    on -- never a warning followed by the same off-mesh night as before.
    """
    t0 = time.time()
    attempts = 0
    while True:
        attempts += 1
        r = nav_projection(world_fn())
        C.log("NIGHT2 nav gate %s attempt=%d t=%.1fs ok=%s %s"
              % (label, attempts, time.time() - t0, r.get("ok"),
                 r.get("point") if r.get("ok") else r.get("err")))
        if r.get("ok"):
            return {"ok": True, "label": label,
                    "seconds": round(time.time() - t0, 1), "attempts": attempts,
                    "point": r["point"],
                    "checked": ("project_point_to_navigation(player_start, "
                                "extent=300cm)")}
        if time.time() - t0 > float(timeout):
            return {"ok": False, "label": label,
                    "seconds": round(time.time() - t0, 1), "attempts": attempts,
                    "last": r}
        yield from C.wait(5.0)


def run():
    C.ensure_dirs()
    R = {"started": C.iso(), "pack": "w10a_night2"}

    try:
        yield from C.wait_for(
            lambda: C.ew() is not None and C.current_level_path() is not None,
            900.0, "editor world ready")
    except Exception as exc:                              # noqa: BLE001
        R["fatal"] = "no editor world: %s: %s" % (type(exc).__name__, exc)
        C.log("NIGHT2 FATAL %s" % R["fatal"])
        C.write_json(REPORT, R)
        C.log("NIGHT2 DONE ok=0 json=%s" % REPORT)
        return R

    R["editor_map_short"] = C.current_map_short()
    R["editor_map_path"] = C.current_level_path()
    C.log("NIGHT2 boot map=%s path=%s"
          % (R["editor_map_short"], R["editor_map_path"]))
    if R["editor_map_short"] != "L_ParkNight":
        R["fatal"] = ("startup map is %r, not L_ParkNight -- refusing to start PIE"
                      % (R["editor_map_short"],))
        C.log("NIGHT2 FATAL %s" % R["fatal"])
        C.write_json(REPORT, R)
        C.log("NIGHT2 DONE ok=0 json=%s" % REPORT)
        return R

    # Which file the Watcher will read, and WHY that file (lead finding: run 1
    # tailed a stale Stage A log because the path was a fixed constant).
    C.log("NIGHT2 log tail=%s source=%s size=%d"
          % (C.LOG_PATH, C.LOG_SOURCE, C.LOG.size()))

    # Gate 1: the EDITOR navmesh, before PIE is even started.  Stage A's A2 sweeps
    # ran here and the same threat projection landed at rung 0; night2 run 1
    # started PIE five seconds after map load and the threat never left (0,2600).
    R["nav_gate_editor"] = yield from nav_gate(
        "editor-pre-PIE", C.ew, NAV_GATE_EDITOR_TIMEOUT_S)
    if not R["nav_gate_editor"].get("ok"):
        R["fatal"] = ("the editor navmesh never answered within %.0f s (%d attempts)"
                      " -- refusing to start a night with an off-mesh threat"
                      % (NAV_GATE_EDITOR_TIMEOUT_S,
                         R["nav_gate_editor"]["attempts"]))
        C.log("NIGHT2 FATAL %s" % R["fatal"])
        C.write_json(REPORT, R)
        C.log("NIGHT2 DONE ok=0 json=%s" % REPORT)
        return R

    mark = C.LOG.mark()
    watcher = None
    try:
        R["pie_route"] = yield from C.start_pie()
        yield from C.wait_game_world(300.0)
        yield from C.wait(3.0)
        # Gate 2: the PIE world's own navmesh.  The PIE world is a fresh copy and
        # bForceRebuildOnLoad=True rebuilds there (Config/DefaultEngine.ini:929);
        # run 1 showed the copy can lag the world by minutes.
        R["nav_gate_pie"] = yield from nav_gate(
            "PIE-world", C.gw, NAV_GATE_PIE_TIMEOUT_S)
        if not R["nav_gate_pie"].get("ok"):
            raise RuntimeError(
                "PIE navmesh never answered within %.0f s (%d attempts) -- no "
                "night run; last=%r"
                % (NAV_GATE_PIE_TIMEOUT_S, R["nav_gate_pie"]["attempts"],
                   R["nav_gate_pie"].get("last")))
        watcher = PN.Watcher(PN.PATTERNS, mark)
        watcher.poll()
        R["pie_map_load_lines"] = watcher.lines["map_load"][:4]
        R["night"] = yield from PN.play_night(
            watcher, identity={"driver": "w10a_night2"})
    except Exception as exc:                              # noqa: BLE001
        R["error"] = "%s: %s" % (type(exc).__name__, exc)
        R["traceback"] = traceback.format_exc()
        C.log("NIGHT2 ERROR %s" % R["error"])
    finally:
        try:
            R["pie_stop"] = yield from C.stop_pie()
            yield from C.wait_no_game_world(180.0)
        except Exception as exc:                          # noqa: BLE001
            R["pie_stop_error"] = "%s: %s" % (type(exc).__name__, exc)

    night = R.get("night") if isinstance(R.get("night"), dict) else {}
    if watcher is not None and night:
        R["checks"] = PN.summarise(night, watcher)
        R["lines"] = watcher.lines
        R["counts"] = watcher.counts
        R["watcher"] = {"polls": watcher.polls,
                        "skipped_bytes": watcher.skipped}
    ch = R.get("checks") or {}
    ev = night.get("evasion") or {}
    R["finished"] = C.iso()
    C.write_json(REPORT, R)

    C.log("NIGHT2 summary survived=%s elapsed_s=%s chases=%s/%s states=%s"
          % (ch.get("night_survived"), ch.get("night_elapsed_s"),
             ch.get("chase_starts"), ch.get("chase_ends"),
             ch.get("threat_states_seen")))
    C.log("NIGHT2 evasion move_ticks=%s sprint_ticks=%s idle_ticks=%s "
          "threat_ticks=%s errors=%s first_dist_cm=%s min_dist_cm=%s"
          % (ev.get("move_ticks"), ev.get("sprint_ticks"), ev.get("idle_ticks"),
             ev.get("threat_ticks"), ev.get("errors"),
             ev.get("first_dist_cm"), ev.get("min_dist_cm")))
    if night.get("outcome_line"):
        C.log("NIGHT2 outcome %s" % str(night.get("outcome_line"))[:300])
    ok = 1 if night.get("outcome_line") else 0
    C.log("NIGHT2 DONE ok=%d json=%s" % (ok, REPORT))
    return R


C.setup_stdout()
C.ensure_dirs()
C.log("w10a_night2: start pid=%s" % os.getpid())
C.Pump(run(), "w10a_night2").start()
