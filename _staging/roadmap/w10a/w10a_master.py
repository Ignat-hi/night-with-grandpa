# -*- coding: utf-8 -*-
"""w10a_master.py -- the single sequencer the W10a editor lane launches once.

WHY A SEQUENCER AND NOT SIX -ExecCmds FLAGS
  Every Python file handed to the editor at launch runs at the SAME startup tick, so
  six `-ExecutePythonScript=` / `py ...` flags cannot order six phases; they race.
  One script that owns the order is the only shape that works.  The individual
  modules in this directory remain standalone-capable (run one alone and it starts
  its own pump); when the master imports them it sets C.NO_AUTORUN first, so only
  the master's pump runs.

PHASE ORDER, and why it is this order
  1  boot + park identity      the editor boots on EditorStartupMap = L_ParkNight
                               (Config/DefaultEngine.ini:3), so the park is measured
                               where it already is -- NO reload.
  2  park navmesh              baseline 21x21@600 (5.8 comparison) + AABB grid +
                               z-plane sweep + the path-adjacency CONTROL.
  3  PIE on the park           renders (menu, settings bottom, loading screen),
                               then one full 360 s night with a real pawn.
  4  factory identity          loaded once.
  5  tower identity + navmesh  loaded once; the plane sweep answers the open
                               bake-band question.
  6  home identity + navmesh   loaded once; 418/441 baseline re-measured.
  Total world loads: park (boot, no load), factory, tower, home = 3 explicit
  loads.  Nothing is swapped back and forth -- the World Memory Leaks assertion in
  _staging/homecol_pie.py:8-14 was provoked by repeated swaps inside one callback.

FAILURE POLICY
  A phase that raises is RECORDED with its traceback and the master continues to
  the next phase, because a broken render route must not cost the navmesh
  measurements that follow it.  The one exception is boot: with no editor world
  nothing else can run, and the master stops.

OUTPUT
  E:\\GNight\\_staging\\roadmap\\w10a\\w10a_master.json   -- everything, one file
  [w10a] PHASE ... lines and a [w10a] SUMMARY block in the live -abslog
  [w10a] MASTER DONE ok=<0|1> json=<path>                 -- the wrapper's stop marker
"""

import os
import sys
import time
import traceback

sys.path.insert(0, r"E:\GNight\_staging\roadmap\w10a")

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# Must be set BEFORE the sibling modules are imported: their module bodies only
# start a pump when this is False.
C.NO_AUTORUN = True

import level_probe as LP                                        # noqa: E402
import navmesh_probe as NVP                                     # noqa: E402
import render_capture as RC                                     # noqa: E402
import pie_night as PN                                          # noqa: E402


def banner():
    b = {"time": C.iso(), "pid": os.getpid(),
         "log": C.LOG_PATH, "shots": C.SHOTS,
         "json": C.MASTER_JSON}
    b["engine_version"] = C.attempt(
        "banner.engine_version", lambda: unreal.SystemLibrary.get_engine_version())
    b["project_dir"] = C.attempt(
        "banner.project_dir", lambda: unreal.Paths.project_dir())
    b["unattended"] = C.attempt(
        "banner.unattended", lambda: unreal.SystemLibrary.is_unattended(),
        "<not exposed>")
    b["cfg"] = LP.cfg_lines()
    b["startup_map_current"] = C.current_map_short()
    return b


def phase(R, name, gen):
    """Run one phase generator; record ok/seconds/error; NEVER abort the master."""
    t0 = time.time()
    rec = {"phase": name, "started": C.iso()}
    val = None
    try:
        val = yield from gen
        rec["ok"] = True
    except Exception as exc:                              # noqa: BLE001
        rec["ok"] = False
        rec["error"] = "%s: %s" % (type(exc).__name__, exc)
        rec["traceback"] = traceback.format_exc()
        C.log("PHASE %-16s FAILED %s: %s"
              % (name, type(exc).__name__, str(exc)[:500]))
    rec["finished"] = C.iso()
    rec["seconds"] = round(time.time() - t0, 1)
    R["phases"].append(rec)
    C.log("PHASE %-16s %s  %.1fs"
          % (name, "ok" if rec.get("ok") else "FAIL", rec["seconds"]))
    return rec, val


def run():
    C.ensure_dirs()
    R = {"started": C.iso(), "phases": [],
         "data": {"levels": {}, "nav": {}, "renders": {}, "night": None},
         "checks": {}}

    # ---- boot -------------------------------------------------------------
    try:
        yield from C.wait_for(
            lambda: C.ew() is not None and C.current_level_path() is not None,
            900.0, "editor world ready")
    except Exception as exc:                              # noqa: BLE001
        R["fatal"] = "no editor world: %s: %s" % (type(exc).__name__, exc)
        C.log("MASTER FATAL %s" % R["fatal"])
        C.write_json(C.MASTER_JSON, R)
        C.log("MASTER DONE ok=0 json=%s" % C.MASTER_JSON)
        return R
    R["banner"] = banner()
    C.log("BOOT engine=%s project=%s current_map=%s"
          % (R["banner"].get("engine_version"), R["banner"].get("project_dir"),
             R["banner"].get("startup_map_current")))

    # ---- 1/6  park identity (no reload; it is the startup map) -------------
    rec, ident = yield from phase(R, "identity_park",
                                  LP.check_identity("L_ParkNight", do_load=True))
    R["data"]["levels"]["L_ParkNight"] = ident
    C.write_json(C.MASTER_JSON, R)

    # ---- 2/6  park navmesh -------------------------------------------------
    rec, nav = yield from phase(R, "nav_park",
                                NVP.measure("L_ParkNight", identity=ident))
    R["data"]["nav"]["L_ParkNight"] = nav
    C.write_json(C.MASTER_JSON, R)

    # ---- 3/6  PIE: renders then the night ---------------------------------
    mark = C.LOG.mark()
    pie_up = False
    rec, route = yield from phase(R, "pie_start", C.start_pie())
    R["data"]["pie_start_route"] = route
    rec, _world = yield from phase(R, "pie_world", C.wait_game_world(300.0))
    pie_up = bool(rec.get("ok")) and _world is not None
    if pie_up:
        yield from C.wait(3.0)
        watcher = PN.Watcher(PN.PATTERNS, mark)
        watcher.poll()
        R["data"]["pie_map_load_lines"] = watcher.lines["map_load"][:4]
        for name, fn in (("menu_main", RC.capture_menu),
                         ("menu_settings", RC.capture_settings),
                         ("loading_screen", RC.capture_loading)):
            rec, one = yield from phase(R, name, fn())
            R["data"]["renders"][name] = one
            watcher.poll()
            C.write_json(C.MASTER_JSON, R)
        rec, night = yield from phase(R, "night", PN.play_night(watcher, identity=ident))
        R["data"]["night"] = night
        R["data"]["night_lines"] = watcher.lines
        R["data"]["night_counts"] = watcher.counts
        R["data"]["night_watcher"] = {"polls": watcher.polls,
                                      "skipped_bytes": watcher.skipped}
        if isinstance(night, dict):
            R["checks"] = PN.summarise(night, watcher)
        C.write_json(C.MASTER_JSON, R)
        yield from phase(R, "pie_stop", C.stop_pie())
        yield from phase(R, "pie_teardown", C.wait_no_game_world(180.0))
    else:
        R["data"]["renders"]["_skipped"] = "PIE never came up; see the pie_world phase"
        C.log("PIE never came up -- renders and the night are UNVERIFIED this run")

    # ---- 4/6  factory identity --------------------------------------------
    rec, ident = yield from phase(R, "identity_factory",
                                  LP.check_identity("L_FactoryNight", do_load=True))
    R["data"]["levels"]["L_FactoryNight"] = ident
    C.write_json(C.MASTER_JSON, R)

    # ---- 5/6  tower identity + navmesh ------------------------------------
    rec, ident = yield from phase(R, "identity_tower",
                                  LP.check_identity("L_TowerNight", do_load=True))
    R["data"]["levels"]["L_TowerNight"] = ident
    rec, nav = yield from phase(R, "nav_tower",
                                NVP.measure("L_TowerNight", identity=ident))
    R["data"]["nav"]["L_TowerNight"] = nav
    C.write_json(C.MASTER_JSON, R)

    # ---- 6/6  home identity + navmesh -------------------------------------
    rec, ident = yield from phase(R, "identity_home",
                                  LP.check_identity("L_HomeDawn", do_load=True))
    R["data"]["levels"]["L_HomeDawn"] = ident
    rec, nav = yield from phase(R, "nav_home",
                                NVP.measure("L_HomeDawn", identity=ident))
    R["data"]["nav"]["L_HomeDawn"] = nav
    C.write_json(C.MASTER_JSON, R)

    # ---- summary -----------------------------------------------------------
    levels = R["data"]["levels"]
    R["data"]["levels_pass"] = sum(1 for v in levels.values()
                                   if isinstance(v, dict) and v.get("pass"))
    levels_ok = (R["data"]["levels_pass"] == len(C.MAP_ORDER))

    def nav_line(short):
        n = R["data"]["nav"].get(short) or {}
        s = n.get("summary") or {}
        if not s:
            return "%-14s UNVERIFIED (%s)" % (short, n.get("error", "no measurement"))
        isl = (n.get("islands_geometric") or {}).get("one_step") or {}
        adj = s.get("adjacency")
        return ("%-14s %-8s on_mesh=%d/%d islands=%s adjacency=%s agent=%s"
                % (short, s.get("primary_grid"), s.get("on_mesh", -1),
                   s.get("tested", -1), isl.get("count"),
                   "n/a" if adj is None else adj, s.get("agent")))

    ch = R["checks"] or {}
    C.log("SUMMARY ------------------------------------------------------------")
    C.log("SUMMARY engine=%s levels_pass=%d/%d"
          % (R["banner"].get("engine_version"), R["data"]["levels_pass"],
             len(C.MAP_ORDER)))
    for short in ("L_ParkNight", "L_TowerNight", "L_HomeDawn"):
        C.log("SUMMARY " + nav_line(short))
    C.log("SUMMARY night survived=%s elapsed_s=%s pawn=%s at_start=%s"
          % (ch.get("night_survived"), ch.get("night_elapsed_s"),
             ch.get("pawn_not_at_origin"), ch.get("pawn_at_playerstart_xy")))
    C.log("SUMMARY chases start/end=%s/%s both=%s stalk=%s states=%s"
          % (ch.get("chase_starts"), ch.get("chase_ends"),
             ch.get("both_chases_resolved"), ch.get("stalk_seen"),
             ch.get("threat_states_seen")))
    C.log("SUMMARY cutscene mirrored=%s voice_play=%s music_bed=%s"
          % (ch.get("cutscene_mirrored_events"), ch.get("voice_play_lines"),
             ch.get("music_bed_lines")))
    C.log("SUMMARY audio verdict: %s" % ch.get("audio_verdict", "no night ran"))
    C.log("SUMMARY UNVERIFIED unless measured above: UMG in CaptureViewport, "
          "CaptureEditorImage schema, path adjacency on non-park levels, "
          "human listen of the audio")
    R["finished"] = C.iso()
    C.write_json(C.MASTER_JSON, R)
    C.log("MASTER DONE ok=%d json=%s" % (1 if levels_ok else 0, C.MASTER_JSON))
    return R


# The master is ALWAYS the entry point (it is what the launch command names), so it
# starts its pump unconditionally.  The C.NO_AUTORUN flag it sets above exists only
# to keep the four sibling modules from starting pumps of their own when imported.
C.setup_stdout()
C.ensure_dirs()
C.log("w10a_master: start pid=%s" % os.getpid())
C.Pump(run(), "w10a_master").start()
