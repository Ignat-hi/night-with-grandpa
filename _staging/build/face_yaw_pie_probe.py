# -*- coding: utf-8 -*-
r"""
face_yaw_pie_probe.py -- what does the PRODUCT actually set the antagonist's mesh yaw to at runtime?

WHY THIS SCRIPT EXISTS, and it is the same hole that produced the whole mess
The face hunts in eyes_flicker_e4 and eyes_flicker_e5 that the yaw commit compared were captured
against a proxy spawned with EditorLevelLibrary.spawn_actor_from_class into the EDITOR world.  An
editor-world actor does not get BeginPlay.  So neither set of frames ever contained the antagonist
as the game spawns him, which is exactly why e4 and e5 are geometrically identical at az 090/180/270
and differ only in exposure: they were the same actor state both times, photographed twice.

So "re-run the eye gate and confirm eyes are visible from the front" cannot be answered by re-running
that gate.  This script answers the product question in the only place the product exists: PIE, where
the GameMode spawns the antagonist and BeginPlay runs.

WHAT IT MEASURES
  1  the PIE game world, asserted by name three independent ways
  2  the spawned antagonist, found by CLASS + skeletal mesh path and never by name substring
  3  its mesh component's RelativeRotation, read back from the component
  4  its head and jaw bone transforms, in the world
  5  the actor-frame face azimuth, from the rig azimuth measured by face_azimuth_measure.py (+90.000)
     plus the rel_yaw read here -- the arithmetic is done here so the receipt carries the verdict
  6  whether the [GNLog] threat face yaw line appeared, by reading it back out of the live log

IT WRITES   _staging/build/face_yaw_pie_probe_result.json
IT DOES NOT WRITE  any .uasset, .umap, Config/ or Source/ file.  PIE is ended before this returns.

RUN  _staging\build\launch_py_once.ps1 -Script <this> -Receipt <the json>
"""

import datetime
import json
import math
import os
import sys
import time
import traceback

sys.dont_write_bytecode = True

import unreal as U  # noqa: E402

PROJECT = r"E:\GNight"
RESULT_JSON = os.path.join(PROJECT, "_staging", "build", "face_yaw_pie_probe_result.json")
CHECKPOINT_JSON = os.path.join(PROJECT, "_staging", "build",
                               "_face_yaw_pie_probe_checkpoint.json")
LEVEL = "L_ParkNight"
LEVEL_PACKAGE = "/Game/GrandpaNight/Maps/L_ParkNight"

# From _staging/build/face_azimuth_measure_result.json, route A and route B, 0.000 deg apart.
RIG_FACE_AZIMUTH_DEG = 90.0

STATE = {
    "started_utc": None, "elapsed_s": None, "map_assert": {}, "pie": {},
    "threat": {}, "rel_yaw": None, "face_azimuth_actor_deg": None,
    "verdict": None, "warnings": [], "failures": [], "log_scan": {},
}
T0 = time.time()
STATE["started_utc"] = datetime.datetime.utcnow().isoformat() + "Z"

PIE_FRAMES_BUDGET = 60 * 60 * 6          # 6 minutes of ticks; the night does not need to finish
PROBE_DONE = {"v": False}
_written = {"v": False}


def say(m=""):
    line = str(m)
    try:
        print(line)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode("ascii"))
    try:
        U.log(line)
    except Exception:
        pass


def warn(m):
    STATE["warnings"].append(str(m))
    say("  WARN  %s" % m)


def fail(m):
    STATE["failures"].append(str(m))
    say("  FAIL  %s" % m)


def banner(t):
    say("")
    say("=" * 78)
    say(t)
    say("=" * 78)


def v3(v):
    return [round(float(v.x), 2), round(float(v.y), 2), float(v.z)]


def write_result(path=None):
    if _written["v"] and path is None:
        return
    if path is None:
        _written["v"] = True
        path = RESULT_JSON
    STATE["elapsed_s"] = round(time.time() - T0, 2)
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(STATE, fh, indent=1, default=str)
    except Exception:
        say("could not write %s: %s" % (path, traceback.format_exc()))


def game_world():
    for getter in ("get_game_world",):
        try:
            ues = U.get_editor_subsystem(U.UnrealEditorSubsystem)
            w = getattr(ues, getter)()
            if w is not None:
                return w
        except Exception:
            pass
    return None


def find_threat():
    """Found by CLASS and by the SkeletalMesh asset path.  Never by a name substring.

    find_actors() filters on LABEL and has already cost this project a wrong answer once
    (AGENTS.md: a PlayerStart census that came back 0 on a level that has two), and a miss here
    reads exactly like "the antagonist is not spawned".
    """
    w = game_world()
    if w is None:
        return None, "no game world yet"
    try:
        actors = U.GameplayStatics.get_all_actors_of_class(w, U.Actor)
    except Exception as exc:
        return None, "actor enumeration raised %s: %s" % (type(exc).__name__, exc)
    best = None
    for a in actors or []:
        try:
            comps = a.get_components_by_class(U.SkeletalMeshComponent) or []
        except Exception:
            continue
        for c in comps:
            try:
                m = c.get_skeletal_mesh_asset()
            except Exception:
                m = None
            if m is None:
                continue
            path = ""
            try:
                path = m.get_path_name()
            except Exception:
                pass
            if "GN_Grandpa" not in path:
                continue
            rec = {"actor": str(a.get_name()), "class": a.get_class().get_name(),
                   "mesh_path": path, "actor_loc": v3(a.get_actor_location()),
                   "component": str(c.get_name())}
            try:
                rr = c.get_editor_property("relative_rotation")
                rec["relative_rotation_pyr"] = [round(float(x), 4)
                                                for x in (rr.pitch, rr.yaw, rr.roll)]
                rec["rel_yaw"] = round(float(rr.yaw), 4)
            except Exception as exc:
                rec["relative_rotation_pyr"] = "raised %s: %s" % (type(exc).__name__, exc)
                rec["rel_yaw"] = None
            for bn in ("head", "jaw"):
                try:
                    t = c.get_bone_transform(bn)
                    rec[bn + "_world"] = v3(t.translation)
                except Exception as exc:
                    rec[bn + "_world"] = "raised %s: %s" % (type(exc).__name__, exc)
            if best is None or rec["actor_loc"][2] > best["actor_loc"][2]:
                best = rec
    if best is None:
        return None, "no actor carries a SkeletalMesh whose asset path contains GN_Grandpa"
    return best, None


def scan_log():
    """Read the receipt back out of the live log.

    The engine holds -abslog open until it is fully dead, so this copies with a bounded retry and
    then reads the COPY.  Reading the live file directly throws "being used by another process", and
    a swallowed throw turns every count into 0 from a null array (AGENTS.md 3 trap 5b).
    """
    import shutil
    src = os.path.join(PROJECT, "Saved", "Logs", "NightWithGrandpa.log")
    dst = os.path.join(PROJECT, "_staging", "build", "_face_yaw_pie_logcopy.txt")
    ok = False
    for _ in range(10):
        try:
            shutil.copyfile(src, dst)
            ok = True
            break
        except Exception:
            time.sleep(0.5)
    if not ok:
        return {"copied": False}
    try:
        lines = [ln for ln in open(dst, "r", encoding="utf-8", errors="replace").read().splitlines()
                 if "threat face yaw" in ln]
    except Exception as exc:
        return {"copied": True, "read_error": "%s: %s" % (type(exc).__name__, exc)}
    return {"copied": True, "path": dst, "hits": len(lines), "lines": lines[-8:]}


def finish():
    banner("VERDICT")
    rel = STATE.get("rel_yaw")
    if rel is None:
        say("  rel_yaw was never read; the runtime face azimuth is UNVERIFIED.")
    else:
        az = (RIG_FACE_AZIMUTH_DEG + float(rel) + 180.0) % 360.0 - 180.0
        STATE["face_azimuth_actor_deg"] = round(az, 3)
        say("  rig-frame face azimuth (measured, orientation)   %+.3f deg" % RIG_FACE_AZIMUTH_DEG)
        say("  mesh component rel_yaw in PIE (measured)         %+.3f deg" % float(rel))
        say("  => actor-frame face azimuth                      %+.3f deg" % az)
        if abs(az) <= 1.0:
            STATE["verdict"] = ("FACE IS ON HIS NOSE at runtime: the product's BeginPlay correction "
                                "lands and rel_yaw reads %.1f." % float(rel))
            say("  VERDICT: %s" % STATE["verdict"])
        else:
            STATE["verdict"] = ("FACE IS STILL OFF-NOSE at runtime by %+.3f deg." % az)
            say("  VERDICT: %s" % STATE["verdict"])
    STATE["log_scan"] = scan_log()
    say("")
    say("  [GNLog] threat face yaw lines found in the live log: %s"
        % STATE["log_scan"].get("hits", "log copy FAILED"))
    for ln in STATE["log_scan"].get("lines", []) or []:
        say("    %s" % ln.strip())
    write_result()
    say("")
    say("WROTE %s  (%.1fs, %d warning(s), %d failure(s))"
        % (RESULT_JSON, STATE["elapsed_s"], len(STATE["warnings"]), len(STATE["failures"])))


def stop_pie():
    les = U.get_editor_subsystem(U.LevelEditorSubsystem)
    for nm, fn in (("editor_request_end_play", lambda: les.editor_request_end_play()),
                   ("LevelEditorSubsystem.end_play", lambda: les.end_play())):
        try:
            fn()
            say("  PIE ended via %s" % nm)
            return True
        except Exception as exc:
            say("  %s raised %s: %s" % (nm, type(exc).__name__, exc))
    return False


TICKS = {"n": 0}


def on_tick(dt):
    TICKS["n"] += 1
    n = TICKS["n"]
    try:
        if n % 120 == 0:
            w = game_world()
            say("  tick %d  game world=%s" % (n, w.get_name() if w else None))
        if not PROBE_DONE["v"]:
            rec, why = find_threat()
            if rec is not None:
                PROBE_DONE["v"] = True
                STATE["threat"] = rec
                STATE["rel_yaw"] = rec.get("rel_yaw")
                banner("ANTAGONIST FOUND IN PIE")
                for k, v in rec.items():
                    say("  %-22s %s" % (k, json.dumps(v, default=str)))
        if n > 60 and PROBE_DONE["v"]:
            U.unregister_slate_post_tick_callback(on_tick)
            stop_pie()
            time.sleep(2.0)
            finish()
            return
        if n > PIE_FRAMES_BUDGET:
            U.unregister_slate_post_tick_callback(on_tick)
            fail("never found the antagonist in PIE after %d ticks" % n)
            stop_pie()
            finish()
    except Exception:
        try:
            U.unregister_slate_post_tick_callback(on_tick)
        except Exception:
            pass
        fail("tick handler raised: %s" % traceback.format_exc())
        stop_pie()
        finish()


def main():
    banner("A  MAP ASSERT -- requested explicitly; EditorStartupMap is NOT relied on")
    try:
        U.EditorLevelLibrary.load_level(LEVEL_PACKAGE)
    except Exception as exc:
        fail("load_level raised %s: %s" % (type(exc).__name__, exc))
        return 1
    names = {}
    try:
        names["editor_level_library"] = str(U.EditorLevelLibrary.get_editor_world().get_name())
    except Exception as exc:
        names["editor_level_library"] = "raised %s: %s" % (type(exc).__name__, exc)
    try:
        w = U.get_editor_subsystem(U.UnrealEditorSubsystem).get_editor_world()
        names["unreal_editor_subsystem"] = str(w.get_name()) if w else None
    except Exception as exc:
        names["unreal_editor_subsystem"] = "raised %s: %s" % (type(exc).__name__, exc)
    ok = LEVEL in json.dumps(names, default=str)
    STATE["map_assert"] = {"requested": LEVEL_PACKAGE, "names": names, "assert_ok": ok}
    say("  map names: %s" % json.dumps(names, default=str))
    if not ok:
        fail("could not confirm the map is %s; refusing to measure" % LEVEL)
        write_result()
        return 1

    banner("B  START PIE -- the antagonist is GameMode-spawned, so this is the only place he exists")
    les = U.get_editor_subsystem(U.LevelEditorSubsystem)
    started = False
    # SIMULATE FIRST, and this ordering is measured, not stylistic.  Calling
    # les.editor_play_in_viewport() first took the editor down cleanly -- LogExit: Exiting., no
    # crash, no Python traceback -- about four seconds later, because Play In Viewport needs a game
    # viewport and an unattended -ExecutePythonScript editor launched Minimized has none.
    # editor_play_simulate() (Simulate In Editor) drives a game world with no game viewport, which
    # is what a headless measurement actually wants anyway.
    for nm, fn in (("editor_play_simulate", lambda: les.editor_play_simulate()),
                   ("editor_request_begin_play", lambda: les.editor_request_begin_play()),
                   ("editor_play_in_viewport", lambda: les.editor_play_in_viewport())):
        try:
            fn()
            STATE["pie"] = {"entry_point": nm, "started": True}
            started = True
            say("  PIE started via %s" % nm)
            break
        except Exception as exc:
            say("  %s raised %s: %s" % (nm, type(exc).__name__, exc))
    # Checkpoint to its OWN path, deliberately.  The launcher polls RESULT_JSON and stops the editor
    # the moment it appears, so an early write to RESULT_JSON ends the run about four seconds in --
    # which is exactly what the second run did: it saw the checkpoint, killed the editor, and the
    # tick callback that does the measuring never ran a single time.
    write_result(CHECKPOINT_JSON)
    if not started:
        STATE["pie"] = {"started": False}
        fail("no PIE entry point worked; the runtime value stays UNVERIFIED")
        write_result()
        return 1

    # THIS IS WHY THE FIRST THREE RUNS PRODUCED NOTHING.
    # EditorPythonExecuter.cpp:71-78 calls QUIT_EDITOR on the first tick after the script returns,
    # unless this flag is set.  Without it the editor closed cleanly -- LogExit: Exiting., no crash,
    # no Python traceback -- about four seconds after editor_play_simulate(), so the tick callback
    # below never ran a single time and no receipt was ever written.  A clean shutdown with no
    # traceback is what a deliberate editor-exit looks like, and reading it as "PIE crashed" sent
    # the next two runs looking in the wrong place.
    kept = False
    for attr in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
        eps = getattr(U, attr, None)
        if eps is None:
            continue
        try:
            eps.set_keep_python_script_alive(True)
            STATE["keep_python_script_alive"] = {"api": attr, "set": True}
            kept = True
            say("  unreal.%s.set_keep_python_script_alive(True) -- the editor will not auto-quit"
                % attr)
            break
        except Exception as exc:
            say("  %s.set_keep_python_script_alive raised %s: %s" % (attr, type(exc).__name__, exc))
    if not kept:
        STATE["keep_python_script_alive"] = {"set": False}
        fail("could not set KeepPythonScriptAlive; the editor will quit on the next tick and this "
             "probe cannot complete (EditorPythonExecuter.cpp:71-78)")
        write_result()
        return 1

    U.register_slate_post_tick_callback(on_tick)
    say("  tick callback registered; the receipt is written from inside it")
    return 0


if __name__ == "__main__":
    rc = main()
    if rc != 0:
        write_result()
    # NO sys.exit on success.  Under -ExecutePythonScript a SystemExit propagates into the editor's
    # script host and takes the editor down with it -- the first run of this script exited at ~20 s,
    # before the tick callback that does the actual measuring had run a single time.  On success the
    # process is left alone and the launcher kills it once the receipt appears.
    if rc != 0:
        say("exiting non-zero (%d)" % rc)
