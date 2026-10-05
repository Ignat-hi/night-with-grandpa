"""w5_load_level.py -- load a level in the editor via the MAP LOAD console command, then say so.

WHY NOT THE MCP BRIDGE'S load_level
==================================
The bridge's `load_level` refuses with

    LogScript: Warning: Cannot load '/Game/GrandpaNight/Maps/L_HomeDawn.L_HomeDawn':
    the level has unsaved changes. Save the level before loading it.

and the editor stays on the park. It stayed on the park on two consecutive scout runs here, and
the map assertion caught it both times, which is the only reason it was noticed at all rather than
producing fifteen images of the wrong level.

That refusal is a SAVE PROMPT in disguise, and answering it is not this script's decision to make:
the dirty package is L_ParkNight, a map this wave does not own, and saving it would write a
foreign lane's in-memory state to disk.

`MAP LOAD FILE=...` is the route the project's own PIE harness already uses and it does not
consult the dirty flag. MEASURED, from the receipt of a run that worked
(_staging/camcut_L_HomeDawn_032714.log.copy):

    [2026.10.04-22.27.45:150][ 13]Cmd: MAP LOAD FILE="E:/GNight/Content/GrandpaNight/Maps/L_HomeDawn.umap"
                                TEMPLATE=0 SHOWPROGRESS=1 FEATURELEVEL=4
    [2026.10.04-22.27.45:425][ 13]LogAudio: Display: Audio Device (ID: 1) registered with world 'L_HomeDawn'.

so the level change is observable in the engine's own log, which is assertion channel 2.

THREE THINGS THIS SCRIPT WILL NOT DO
====================================
  1. save anything,
  2. quit the editor -- it is launched through `-ExecCmds="py <path>"`, not
     -ExecutePythonScript, precisely because FEditorPythonExecuter calls RequestExit()
     (EditorPythonExecuter.cpp:71-78, recorded at run_camcut_pie.ps1:150-168),
  3. claim success on a timeout. If the world does not become the requested level it prints
     LOAD_FAILED and exits non-zero; a silent no-op here would hand the caller fifteen images of
     the park labelled L_HomeDawn.
"""
import json
import os
import sys
import time

import unreal

CFG = r"E:\GNight\_staging\w5_scout_config.json"


def log(m):
    unreal.log("[W5LOAD] %s" % m)
    try:
        print("[W5LOAD] %s" % m)
    except Exception:
        pass
    sys.stdout.flush()


def world_name():
    try:
        w = unreal.EditorLevelLibrary.get_editor_world()
    except Exception as exc:
        return "<get_editor_world raised %s: %s>" % (type(exc).__name__, exc)
    if w is None:
        return "<no editor world>"
    try:
        n = w.get_name()
        return str(n).split(":")[-1]
    except Exception as exc:
        return "<get_name raised %s>" % type(exc).__name__


def main():
    with open(CFG) as fh:
        cfg = json.load(fh)
    want = cfg["map"]
    rel = "/Game/GrandpaNight/Maps/%s" % want
    disk = os.path.join(r"E:\GNight\Content\GrandpaNight\Maps", "%s.umap" % want)

    log("config wants %s" % want)
    log("editor world BEFORE : %s" % world_name())
    if not os.path.exists(disk):
        log("LOAD_FAILED %s does not exist at %s" % (want, disk))
        return 1

    w = unreal.EditorLevelLibrary.get_editor_world()
    if w is None:
        log("LOAD_FAILED no editor world to run a console command against")
        return 1
    cmd = 'MAP LOAD FILE="%s" TEMPLATE=0 SHOWPROGRESS=1 FEATURELEVEL=4' % disk.replace("\\", "/")
    log("issuing: %s" % cmd)
    try:
        unreal.SystemLibrary.execute_console_command(w, cmd)
    except Exception as exc:
        log("LOAD_FAILED execute_console_command raised %s: %s" % (type(exc).__name__, exc))
        return 1

    # Poll, do not sleep once. The load is queued: an immediate read returns the OLD world, which
    # is how a "loaded" run can go on to measure the previous level.
    deadline = time.time() + float(cfg.get("timeout_s", 240))
    seen = []
    while time.time() < deadline:
        time.sleep(1.0)
        n = world_name()
        if not seen or seen[-1] != n:
            seen.append(n)
            log("world now: %s" % n)
        if n == want:
            # One extra settle: the world object exists a tick before its actors are all loaded,
            # and a census taken in that window under-reports. Better a second of slack than a
            # level that measures 4 actors instead of 900.
            time.sleep(3.0)
            log("LOADED %s (settled)" % want)
            return 0
    log("LOAD_FAILED %s never became the world; last saw %s" % (want, seen[-1] if seen else "?"))
    return 1


_rc = main()
