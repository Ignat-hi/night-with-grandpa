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


unreal.register_slate_post_tick_callback(_tick)
emit("REPL READY qdir=%s" % QDIR)
flush("boot")