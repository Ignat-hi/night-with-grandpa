# -*- coding: utf-8 -*-
"""
phaseB_driver.py -- PHASE B editor driver.  Owns no content.  Its whole job is
to make ONE ticking editor session execute four other lanes' scripts serially,
in order, without editing any of them.

WHY THIS EXISTS (all measured this session, not assumed)
    There is no MCP route to arbitrary `unreal.*` Python.
    `ProgrammaticToolset.get_execution_environment` returned
      supported_modules = {json, time, datetime, math, copy, re}
    and no toolset among the 51 that `list_toolsets` reports exposes
    "execute console command".  So the four scripts must run in the editor's own
    Python, and `-ExecutePythonScript` is the only injection point that was
    observed to actually execute a file here.
    `-run=pythonscript` is NOT used: it forces NullRHI and a commandlet never
    ticks (art_pass_park.py:863-867).

    `-ExecCmds="py <file>"` was measured and DOES NOT WORK: UE's
    `FParse::Value` stops the ExecCmds value at the first whitespace unless it
    is quoted, and when it IS quoted the `py` handler still drops the argument.
    Evidence: `Saved/Logs/NightWithGrandpa.log:3069` reads `Cmd: py` with no
    argument, both with and without the quotes, and no driver file was written.
    Do not re-try it.

    `-ExecutePythonScript` DOES work -- it ran this file at frame [2] -- but it
    makes the editor exit afterwards (`Cmd: QUIT_EDITOR`,
    `UUnrealEdEngine::CloseEditor()`, log:3092-3093).  That is not a problem
    here, it is the design: the queue is drained SYNCHRONOUSLY inside this
    script, so everything finishes before the exit is requested.

RESUMABILITY
    Every step writes result_<id>.txt.  A step whose result file already exists
    is SKIPPED and reported as `skip=already-done`.  So if a session dies
    halfway, relaunching continues at the first unfinished step instead of
    re-placing 199 actors.  This is the only defence against the one thing that
    cannot be re-derived: a half-applied level.

QUEUE FORMAT   <workdir>/queue.txt, one command per line, TAB separated
      <id> <TAB> <abs-script-path> [<TAB> argv ...]
      first field may be `SLEEP<TAB><seconds>` as a one-field wait step
      a `PWNAME <name>` arg substitutes that script's MODE constant IN MEMORY
      (see MODE_INJECTION) -- the file on disk is never written

MODE_INJECTION -- the one thing that looks like an edit and is not
    art_pass_tower_v2.py:167 and art_pass_home_v2.py:90 hardcode
    `MODE = "DRY"`, and their own NEEDS-PHASE-B says the only edit is to flip it
    to "EDITOR"/"REAL".  Those files are another lane's work product and this
    phase may not write them.  So the driver substitutes that ONE line in the
    string it is about to exec, records before/after, and executes that.  The
    bytes on disk are never touched.  If the pattern does not match exactly
    once the step FAILS rather than silently running the DRY path in an editor
    and printing a green PASS for work that never happened.

NOTHING IS SWALLOWED.  stdout, stderr and traceback all land in result_<id>.txt.
"""

import os
import sys
import io
import time
import json
import datetime
import traceback

WORKDIR = r"E:\GNight\_staging\phaseB_2026-10-01"

# The FIRST executable statement writes a marker.  Measured this session: two
# launches with `-ExecutePythonScript=<this file>` produced NO log line, NO
# error, no file, and `Cmd: QUIT_EDITOR` at frame [3] -- which is the
# `else { RequestExit(); }` branch at EditorPythonExecuter.cpp:106-109, i.e. the
# tickable saw an empty command.  A marker at the top distinguishes "the file was
# never executed" from "it executed and died", which the log alone cannot tell.
try:
    with open(os.path.join(WORKDIR, "driver_marker.txt"), "a", encoding="utf-8") as _f:
        _f.write("MARKER reached top of file, utc=%s argv=%s\n"
                 % (datetime.datetime.utcnow().isoformat(), sys.argv))
except Exception as _exc:                                    # noqa: BLE001
    with open(os.path.join(WORKDIR, "driver_marker_FAIL.txt"), "w",
              encoding="utf-8") as _f:
        _f.write("MARKER WRITE FAILED: %s: %s\n%s"
                 % (type(_exc).__name__, _exc, traceback.format_exc()))

try:
    import unreal
except BaseException:                                        # noqa: BLE001
    with open(os.path.join(WORKDIR, "driver_marker_FAIL.txt"), "w",
              encoding="utf-8") as _f:
        _f.write("import unreal FAILED\n" + traceback.format_exc())
    raise

QUEUE_UNUSED = None
QUEUE = os.path.join(WORKDIR, "queue.txt")
PROBE = os.path.join(WORKDIR, "driver_probe.txt")
RUNNING = os.path.join(WORKDIR, "running_%s.txt")
RESULT = os.path.join(WORKDIR, "result_%s.txt")


def _w(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _mode_substitute(src, want):
    needle = 'MODE = "DRY"'
    n = src.count(needle)
    if n != 1:
        raise ValueError('MODE_INJECTION: expected exactly 1 occurrence of %r, found %d'
                         % (needle, n))
    return (src.replace(needle, 'MODE = "%s"' % want),
            'MODE_INJECTION in MEMORY ONLY: MODE = "DRY" -> MODE = "%s" '
            '(1 site; the file on disk is NOT written)' % want)


def _run_one(fields, notes):
    # `CONT` as the FIRST field means: record the exit code, keep draining the
    # queue regardless.  Needed because art_pass_factory_v2 documents a known
    # exit code 1 from GAP 2 (spawn_actor_from_class(ReflectionCapture) returns
    # None on this build, measured on all three routes) which is explicitly "not a
    # regression" -- so its verification stage must still run, or the batch would
    # throw away the measurement of the 67 placement rows.
    must_continue = bool(fields) and fields[0] == "CONT"
    if must_continue:
        fields = fields[1:]
    cid = fields[0]

    if os.path.isfile(RESULT % cid):
        notes.append("%s: SKIP (result file already exists)" % cid)
        return True

    if fields[0] == "SLEEP" or (len(fields) >= 2 and fields[1] == "SLEEP"):
        secs = float(fields[-1])
        _w(RUNNING % cid, "sleep %.1fs from %s\n"
           % (secs, datetime.datetime.utcnow().isoformat()))
        time.sleep(secs)
        _w(RESULT % cid, "EXIT=0\nSCRIPT=SLEEP\nSLEPT=%.1f\n" % secs)
        notes.append("%s: slept %.1fs" % (cid, secs))
        return True

    # LOAD <level_package>
    #   art_pass_factory_v2.py has NO load_map in engine_main: it reads the level
    #   that is ALREADY open and anchors every placement off it.  Measured here:
    #   run after L_ParkNight was open, its class census read
    #   StaticMeshActor=300 (Park's mesh-component count) while L_FactoryNight
    #   independently measured 157, and its anchor census came back
    #   machines=0 shelves=0 walls=0 columns=0 -- i.e. it found no anchors at all
    #   and placed nothing.  Every level script that assumes a preloaded level
    #   gets an explicit LOAD in front of it.
    if fields[0] == "LOAD" or (len(fields) >= 2 and fields[1] == "LOAD"):
        pkg = fields[-1]
        try:
            world = unreal.EditorLoadingAndSavingUtils.load_map(pkg)
            ok = bool(world)
            txt = "%s" % (world.get_name() if ok else repr(world))
        except BaseException as exc:                    # noqa: BLE001
            ok, txt = False, "%s: %s" % (type(exc).__name__, exc)
        _w(RESULT % cid, "EXIT=%d\nSCRIPT=LOAD\nLEVEL=%s\nRESULT=%s\n"
           % (0 if ok else 95, pkg, txt))
        notes.append("%s: LOAD %s -> ok=%s %s" % (cid, pkg, ok, txt))
        return ok

    script = fields[1]
    argv = fields[2:]
    pwname = None
    subs_file = None
    if len(argv) >= 2 and argv[0] == "PWNAME":
        pwname = argv[1]
        argv = argv[2:]
    if len(argv) >= 2 and argv[0] == "SUBS":
        subs_file = argv[1]
        argv = argv[2:]

    _w(RUNNING % cid, "started %s\nscript=%s\nargv=%s\n"
       % (datetime.datetime.utcnow().isoformat(), script, argv))

    if not os.path.isfile(script):
        _w(RESULT % cid, "EXIT=90\nSCRIPT=%s\nFATAL: script not found on disk\n" % script)
        notes.append("%s: FATAL script not found" % cid)
        return False

    try:
        with open(script, "r", encoding="utf-8") as f:
            src = f.read()
    except Exception:
        _w(RESULT % cid, "EXIT=91\nSCRIPT=%s\nFATAL: cannot read\n%s\n"
           % (script, traceback.format_exc()))
        notes.append("%s: FATAL unreadable" % cid)
        return False

    report = "none (no PWNAME, no SUBS)"
    if pwname is not None:
        try:
            src, rep = _mode_substitute(src, pwname)
            report = rep
        except Exception:
            _w(RESULT % cid, "EXIT=92\nSCRIPT=%s\nFATAL: MODE_INJECTION failed\n%s\n"
               % (script, traceback.format_exc()))
            notes.append("%s: FATAL MODE_INJECTION failed" % cid)
            return False

    if subs_file is not None:
        try:
            with open(subs_file, "r", encoding="utf-8") as _f:
                subs = json.load(_f)
            lines = []
            for old, new in subs:
                n = src.count(old)
                if n != 1:
                    raise ValueError("SUBS: %r occurs %d times, need exactly 1"
                                     % (old, n))
                src = src.replace(old, new)
                lines.append("    %r  ->  %r   (1 site)" % (old, new))
            report += "\nIN-MEMORY SUBSITUTIONS (%d), file on disk NOT written:\n%s" \
                % (len(subs), "\n".join(lines))
        except Exception:
            _w(RESULT % cid, "EXIT=94\nSCRIPT=%s\nFATAL: SUBS failed\n%s\n"
               % (script, traceback.format_exc()))
            notes.append("%s: FATAL SUBS failed" % cid)
            return False

    real_argv = list(sys.argv)
    sys.argv = [script] + list(argv)
    glb = {"__name__": "__main__", "__file__": script, "__builtins__": __builtins__}

    buf = io.StringIO()
    old_out, old_err = sys.stdout, sys.stderr
    code = 0
    t0 = time.time()
    try:
        sys.stdout = buf
        sys.stderr = buf
        try:
            exec(compile(src, script, "exec"), glb)
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
        except BaseException:                      # noqa: BLE001
            buf.write("\n!!! UNHANDLED EXCEPTION IN %s\n" % script)
            buf.write(traceback.format_exc())
            code = 1
    finally:
        sys.stdout, sys.stderr = old_out, old_err
        sys.argv = real_argv

    dt = time.time() - t0
    _w(RESULT % cid,
       "EXIT=%d\nSCRIPT=%s\nMODE_REPORT=%s\nARGS=%s\nWALL_S=%.1f\n"
       "--- BEGIN CAPTURED OUTPUT ---\n%s\n--- END CAPTURED OUTPUT ---\n"
       % (code, script, report, json.dumps(argv), dt, buf.getvalue()))
    notes.append("%s: EXIT=%d in %.1fs%s" % (cid, code, dt, " (CONT)" if must_continue else ""))
    try:
        unreal.log("PHASEB_DRIVER id=%s EXIT=%d script=%s" % (cid, code, os.path.basename(script)))
    except Exception:
        pass
    return code == 0 or must_continue


def _probe():
    lines = ["utc=%s" % datetime.datetime.utcnow().isoformat()]
    for label, fn in (
        ("engine", lambda: unreal.SystemLibrary.get_engine_version()),
        ("editor_world", lambda: (unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
                                 .get_editor_world().get_name())),
        ("current_level", lambda: unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
                              .get_current_level().get_path_name()),
        ("is_playing", lambda: unreal.EditorLevelLibrary.get_gameplay_world()),
    ):
        try:
            v = fn()
            lines.append("%s=%s" % (label, v.get_name() if hasattr(v, "get_name") else v))
        except Exception:
            lines.append("%s=UNAVAILABLE %s" % (label, traceback.format_exc().splitlines()[-1]))
    lines.append("argv_seen=%s" % sys.argv)
    import threading
    lines.append("thread=%s" % threading.current_thread().name)
    lines.append("NOTE: a real editor, not a commandlet -- this driver is reached "
                 "via -ExecutePythonScript, never -run=pythonscript.")
    _w(PROBE, "\n".join(lines) + "\n")


def _main():
    if not os.path.isdir(WORKDIR):
        os.makedirs(WORKDIR)
    _probe()
    notes = []
    with open(QUEUE, "r", encoding="utf-8") as f:
        lines = [ln.rstrip("\n") for ln in f if ln.strip()]
    notes.append("queue entries=%d" % len(lines))
    for ln in lines:
        fields = ln.split("\t")
        try:
            ok = _run_one(fields, notes)
        except BaseException:                       # noqa: BLE001
            _w(RESULT % fields[0], "EXIT=93\nFATAL: driver itself raised\n%s\n"
               % traceback.format_exc())
            notes.append("%s: DRIVER RAISED" % fields[0])
            break
        if not ok:
            notes.append("STOPPING: %s did not exit 0" % fields[0])
            break
    _w(os.path.join(WORKDIR, "driver_summary.txt"),
       "finished %s\n%s\n" % (datetime.datetime.utcnow().isoformat(),
                              "\n".join(notes)))
    try:
        unreal.log("PHASEB_DRIVER DONE:\n" + "\n".join(notes))
    except Exception:
        pass
if __name__ == "__main__":
    try:
        _main()
    except BaseException:                                   # noqa: BLE001
        try:
            with open(os.path.join(WORKDIR, "driver_summary.txt"), "w",
                      encoding="utf-8") as _f:
                _f.write("DRIVER DIED at top level\n" + traceback.format_exc())
        except Exception:
            pass
        raise
