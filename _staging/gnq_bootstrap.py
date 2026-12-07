"""File-driven command REPL for the Unreal editor, installed via -ExecutePythonScript.

WHY THIS EXISTS
---------------
This project has no console-command tool on the MCP bridge: EditorAppToolset has
SearchCVars but nothing that executes a command, and ProgrammaticToolset is a
sandbox over *other tools* (json/time/math/copy/re/datetime only - no `unreal`),
so it cannot reach UWorld/GetAuthGameMode/GetPlayerCharacter at all. The only
route to real editor Python is `-ExecutePythonScript`, which means ONE relaunch
per experiment at ~4 minutes each.

So: install a slate post-tick poll once, and drive the editor over the filesystem
from then on.

CONTRACT
--------
  E:\\GNight\\_staging\\gnq\\cmd_<id>.py    write this file  -> it gets executed
  E:\\GNight\\_staging\\gnq\\res_<id>.txt    written here when execution finishes

Scripts are exec'd with a globals dict containing `emit`, `unreal`, `os`, `time`.
`emit(...)` appends to the result buffer; the buffer is flushed to res_<id>.txt.

WHY A POST-TICK CALLBACK AND NOT A LOOP
---------------------------------------
PIE only advances if the game thread ticks. A `while True: sleep()` here would
deadlock the editor, and the 6-hour night is 360 s of game time that no amount of
blocking can simulate. The tick callback interleaves with PIE ticks, which is what
makes a state machine the only workable shape for "start PIE, wait N ticks, census,
stop PIE, next level".

The 0.20 s accumulator keeps the directory stat off every single frame.
"""

import unreal
import os
import time
import traceback

QDIR = r"E:\GNight\_staging\gnq"
os.makedirs(QDIR, exist_ok=True)

_OUT = []


def emit(s):
    _OUT.append(str(s))


def flush(name):
    p = os.path.join(QDIR, "res_%s.txt" % name)
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(_OUT))
    emit("__wrote__ " + p)


_seen = set()
_acc = 0.0


def _tick(delta_seconds):
    global _acc
    _acc += delta_seconds
    if _acc < 0.20:
        return
    _acc = 0.0
    try:
        names = sorted(n for n in os.listdir(QDIR)
                       if n.startswith("cmd_") and n.endswith(".py"))
    except Exception:
        return
    for n in names:
        path = os.path.join(QDIR, n)
        try:
            stamp = os.path.getmtime(path)
        except OSError:
            continue
        key = (n, stamp)
        if key in _seen:
            continue
        _seen.add(key)
        base = n[4:-3]
        _OUT.clear()
        try:
            with open(path, "r", encoding="utf-8") as f:
                code = f.read()
        except Exception:
            emit("EXCEPTION reading script:\n" + traceback.format_exc())
            flush(base)
            break
        g = {"emit": emit, "unreal": unreal, "os": os, "time": time}
        try:
            exec(compile(code, path, "exec"), g)
        except Exception:
            emit("EXCEPTION:\n" + traceback.format_exc())
        flush(base)
        break


# KEEP THE EDITOR ALIVE.
# -ExecutePythonScript runs this file and then calls RequestExit(), which defers
# `QUIT_EDITOR` onto the game thread, UNLESS KeepPythonScriptAlive is set. Without this
# the editor died ~25 s after launch -- right after UI init, the first tick after this
# script returned -- with a clean
#   Cmd: QUIT_EDITOR
#   LogCore: Engine exit requested (reason: UUnrealEdEngine::CloseEditor())
# and no crash bundle, which reads like an external kill and is not one.
# (EditorPythonExecuter.cpp:71-78; the same fix is applied in
#  _staging/build/capture_run5.py:2423 and _staging/build/w9_cloth_shot.py:162.)
_KEEPALIVE = None
for _name in ("EditorPythonScripting", "EditorPythonScriptingLibrary"):
    _cls = getattr(unreal, _name, None)
    if _cls is None:
        emit("KEEPALIVE: unreal.%s absent" % _name)
        continue
    try:
        _cls.set_keep_python_script_alive(True)
    except Exception as _e:
        emit("KEEPALIVE: unreal.%s.set_keep_python_script_alive(True) raised %s: %s"
             % (_name, type(_e).__name__, _e))
        continue
    _KEEPALIVE = _name
    break
emit("KEEPALIVE = %s" % _KEEPALIVE)

# KEEP THE POLL ALIVE.
# The delegate returned by register_slate_post_tick_callback MUST be kept. A handle that is
# dropped is collectable, and a collected poll is a REPL that silently stops answering: on
# 2026-10-17 cmd_005.py (written 22:46:05) never produced res_005.txt, while cmd_004's own
# callback was still firing at n=1000 phase=done precisely because IT stored its handle
# (unreal._W41LAMP4_HANDLES, cmd_004.py:287-297). The failure is silent in both directions --
# no exception, no log line, nothing to grep -- so the handle is pinned on the `unreal`
# module, which outlives this function's frame and every exec'd script's globals.
_prev = getattr(unreal, "_GNQ_TICK_HANDLE", None)
if _prev is not None:
    try:
        unreal.unregister_slate_post_tick_callback(_prev)
        emit("REPL: released previous poll handle")
    except Exception as _e:
        emit("REPL: previous handle release raised %s: %s" % (type(_e).__name__, _e))
_handle = unreal.register_slate_post_tick_callback(_tick)
unreal._GNQ_TICK_HANDLE = _handle
emit("REPL READY qdir=%s handle=%r" % (QDIR, _handle))
flush("boot")