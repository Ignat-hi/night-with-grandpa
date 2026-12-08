# -*- coding: utf-8 -*-
"""level_probe.py -- W10a check A: every level loads, and the map is asserted
THREE independent ways.

THE BRIEF'S WAY 3 IS A PIE MARKER, NOT AN EDITOR-LOAD MARKER, and this file says
so instead of faking it.  `LogPlayLevel: ... UEDPIE_0_<Name>` is printed when a
PIE session starts; loading a map into the EDITOR world does not print it.  So the
three ways measured here are:

  way 1  LevelEditorSubsystem.get_current_level() -> ULevel -> GetPathName()
         (LevelEditorSubsystem.h:239-240 in UE 5.9)
  way 2  GameplayStatics.get_current_level_name(world, False) -- this IS the
         documented World->GetMapName() wrapper: GameplayStatics.cpp:1014-1026
         returns World->GetMapName().  The literal `world.get_map_name()` is
         PROBED as well and its absence is recorded: UWorld::GetMapName is
         `UE_API const FString GetMapName() const;` at World.h:3014 with no
         UFUNCTION macro, so it has no Python binding.  That is a fact about the
         brief's wording, not a failure of the level.
  way 3  the world object's own name (UWorld::GetName, the map's name for a
         loaded world) PLUS the engine's own editor-load log line scanned out of
         the live -abslog since the load call.

The UEDPIE_0_ line IS asserted where it belongs -- in pie_night.py, from the PIE
session's own log window.

LEVEL EDIT ONCE.  check_identity() does not reload a map that is already current;
the caller sequences the loads.  Nothing here saves a level, spawns an actor, or
touches Config/Content/Source.

Runtime: ~10-40 s per editor-world load on this machine (full RHI).  The pump
yields between loads so the editor never appears hung.
"""

import os
import re
import sys
import traceback

sys.path.insert(0, r"E:\GNight\_staging\roadmap\w10a")

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# Captured BEFORE anything can change it: True = this file is the entry point and
# must start a pump; False = it is a library imported by a master or by a sibling.
_ENTRY = not C.NO_AUTORUN
C.NO_AUTORUN = True

REPORT = os.path.join(C.HERE, "level_probe.json")

# A map-unique actor name, used only as corroboration.  AAA_Treeline_05 is the one
# AGENTS.md section 4 records as park-specific (it was moved off PlayerStart_0);
# TP_Stairwell is the L_HomeDawn destination from d220efd.  Neither is asserted --
# their counts are recorded so a reader can see whether the world really changed.
FINGERPRINTS = {
    "L_ParkNight": "AAA_Treeline",
    "L_HomeDawn": "TP_Stairwell",
}


def cfg_lines():
    """The two Config/DefaultEngine.ini lines this pack's claims rest on.

    Read from disk on every run so the receipt quotes a line measured in ITS OWN
    session, not one inherited from AGENTS.md (section 2.4 is explicit that the
    line numbers there have moved three times).
    """
    path = os.path.join(C.ROOT, "Config", "DefaultEngine.ini")
    out = {"path": path}
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
        out["total_lines"] = len(lines)
        out["editor_startup_map_%d" % C.STARTUP_MAP_LINE] = (
            lines[C.STARTUP_MAP_LINE - 1].rstrip() if len(lines) >= C.STARTUP_MAP_LINE else None)
        out["supported_agents_%d" % C.AGENT_CFG_LINE] = (
            lines[C.AGENT_CFG_LINE - 1].rstrip() if len(lines) >= C.AGENT_CFG_LINE else None)
        if len(lines) >= C.AGENT_CFG_LINE:
            m = re.search(r"AgentRadius=([0-9.]+),\s*AgentHeight=([0-9.]+)",
                          lines[C.AGENT_CFG_LINE - 1])
            out["authored_agent"] = ([float(m.group(1)), float(m.group(2))]
                                     if m else None)
    except OSError as exc:
        out["error"] = "%s: %s" % (type(exc).__name__, exc)
        C.log("CFG READ FAILED %s: %s" % (path, exc))
    return out


def check_identity(short, do_load=True, load_timeout=150.0):
    """Generator.  Load (unless already current) and assert the map three ways."""
    path = C.MAP_PATHS[short]
    R = {"map": short, "path": path, "started": C.iso()}
    before = C.current_map_short()
    R["map_before"] = before
    R["reloaded"] = bool(before != short)

    if before == short:
        R["load"] = {"ok": True, "form": "already current -- NOT reloaded",
                     "note": "EditorStartupMap is the park (Config/DefaultEngine.ini:%d), "
                             "so the park check must not reload it."
                             % C.STARTUP_MAP_LINE}
        R["load_mark"] = C.LOG.mark()
    elif not do_load:
        R["error"] = ("map is %r, wanted %r, and do_load=False" % (before, short))
        R["pass"] = False
        C.log("LEVEL %-14s FAIL %s" % (short, R["error"]))
        return R
    else:
        ld = C.load_level(path)
        R["load"] = dict((k, v) for k, v in ld.items() if k != "mark")
        R["load_mark"] = ld.get("mark", C.LOG.mark())
        if not ld.get("ok"):
            R["pass"] = False
            C.log("LEVEL %-14s FAIL load_level returned False" % short)
            return R
        yield from C.wait_for(lambda: C.current_map_short() == short,
                              load_timeout, "map %s becomes current" % short)

    w = C.ew()
    les_ = C.les()

    # ---- way 1: the level object's own path
    lvl = C.attempt("way1.get_current_level", lambda: les_.get_current_level())
    lvl_path = (C.attempt("way1.get_path_name", lambda: lvl.get_path_name())
                if lvl is not None else None)
    R["way1_current_level"] = lvl_path
    R["way1_short"] = C.short_map(lvl_path)

    # ---- way 2: GameplayStatics.GetCurrentLevelName == World->GetMapName()
    lvl_name = C.attempt(
        "way2.get_current_level_name",
        lambda: unreal.GameplayStatics.get_current_level_name(w, False))
    R["way2_get_current_level_name"] = lvl_name
    R["way2_short"] = C.short_map(lvl_name)

    # ---- way 2b: the brief's literal World->GetMapName(), probed, not assumed
    if hasattr(w, "get_map_name"):
        R["world_has_get_map_name"] = True
        R["way2b_world_get_map_name"] = C.attempt(
            "way2b.get_map_name", lambda: w.get_map_name())
        R["way2b_note"] = "called directly -- this build DOES expose it"
    else:
        R["world_has_get_map_name"] = False
        R["way2b_world_get_map_name"] = None
        R["way2b_note"] = ("not exposed: UWorld::GetMapName is not a UFUNCTION in "
                           "UE 5.9 (World.h:3014); way 2 is the documented wrapper "
                           "(GameplayStatics.cpp:1014-1026)")

    # ---- way 3a: the world object's own name
    R["way3_world_name"] = C.attempt("way3.world.get_name", lambda: w.get_name())
    R["way3_short"] = C.short_map(R["way3_world_name"])

    # ---- way 3b: the engine's own load line, from the live log
    pat = re.compile(r"(Loading map|Bringing World|LoadMap|LogWorld).*%s"
                     % re.escape(short))
    g = C.LOG.grep(R["load_mark"], {"map_load": pat}, cap=6)
    R["way3_log_count"] = g["counts"]["map_load"]
    R["way3_log_lines"] = g["lines"]["map_load"]
    if not R["reloaded"]:
        R["way3_log_note"] = ("no load was performed (the map was already current), "
                              "so 0 load lines in the window is expected, not a miss")

    # ---- corroboration: actor census (never used to justify an edit, but a world
    # that did not change cannot differ from the previous level's census)
    acts = C.attempt("actor_census",
                     lambda: unreal.get_editor_subsystem(
                         unreal.EditorActorSubsystem).get_all_level_actors(), [])
    acts = acts or []
    R["actor_count"] = len(acts)
    classes = {}
    for a in acts:
        cn = C.attempt("actor.class", lambda a=a: a.get_class().get_name(), "?")
        classes[cn] = classes.get(cn, 0) + 1
    R["actor_classes_top"] = sorted(classes.items(), key=lambda kv: -kv[1])[:10]
    fp = FINGERPRINTS.get(short)
    if fp:
        n = 0
        for a in acts:
            nm = C.attempt("actor.get_name", lambda a=a: a.get_name(), "")
            if fp in str(nm):
                n += 1
        R["fingerprint_%s" % fp] = n

    R["way1_pass"] = (R["way1_short"] == short)
    R["way2_pass"] = (R["way2_short"] == short)
    R["way3_pass"] = (R["way3_short"] == short)
    R["pass"] = bool(R["way1_pass"] and R["way2_pass"] and R["way3_pass"])
    R["finished"] = C.iso()

    C.log("LEVEL %-14s %s way1=%s way2=%s way3=%s actors=%d log_lines=%d"
          % (short, "PASS" if R["pass"] else "FAIL",
             R["way1_short"], R["way2_short"], R["way3_short"],
             R["actor_count"], R["way3_log_count"]))
    if not R["pass"]:
        C.log("  way1 raw=%r" % (R["way1_current_level"],))
        C.log("  way2 raw=%r" % (R["way2_get_current_level_name"],))
        C.log("  way3 raw=%r" % (R["way3_world_name"],))
    return R


def run_all():
    """Generator.  All four levels, one load each, in MAP_ORDER."""
    R = {"started": C.iso(), "cfg": cfg_lines(), "levels": {}, "order": list(C.MAP_ORDER)}
    ok = 0
    for short in C.MAP_ORDER:
        try:
            one = yield from check_identity(short)
        except Exception as exc:                          # noqa: BLE001
            one = {"map": short, "pass": False,
                   "error": "%s: %s" % (type(exc).__name__, exc),
                   "traceback": traceback.format_exc()}
            C.log("LEVEL %-14s EXCEPTION %s: %s"
                  % (short, type(exc).__name__, str(exc)[:400]))
        R["levels"][short] = one
        if one.get("pass"):
            ok += 1
        C.write_json(REPORT, R)
    R["finished"] = C.iso()
    R["pass_count"] = ok
    R["pass"] = (ok == len(C.MAP_ORDER))
    C.write_json(REPORT, R)
    C.log("LEVELS %d/%d PASS json=%s" % (ok, len(C.MAP_ORDER), REPORT))
    return R


def run():
    R = yield from run_all()
    C.log("LEVEL_PROBE DONE ok=%d/%d json=%s"
          % (R.get("pass_count", 0), len(C.MAP_ORDER), REPORT))
    return R


if _ENTRY:
    C.setup_stdout()
    C.ensure_dirs()
    C.log("level_probe: start pid=%s" % os.getpid())
    C.Pump(run(), "level_probe").start()
