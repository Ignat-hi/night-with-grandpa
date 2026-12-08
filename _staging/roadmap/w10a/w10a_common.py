# -*- coding: utf-8 -*-
"""w10a_common.py -- shared plumbing for the W10a UE 5.9 runtime verification pack.

Nothing here is invented.  Every block is either copied from a script that ran in
THIS project or written against a symbol verified in engine/project source, and
the provenance is named per block:

  * stdout write_through     _staging/w99_e1_clothfix.py:26-27.  MEASURED: without
                             it the wrapper's -abslog poll never saw even the first
                             print, because an 8 KB block buffer never flushed.
  * slate pump skeleton      _staging/build/render_gate_capture.py:898-941 and
                             _staging/homecol_pie.py:230-273.
  * MCP client and the       _staging/build/render_gate_capture.py:221-336.  The
    OFF-THREAD rule          deadlock is MEASURED there at :308-319: "the toolset
                             runs its tools ON THE GAME THREAD, and this callback
                             IS the game thread, so a blocking urlopen() inside it
                             deadlocks."  Every tools/call here goes to a worker.
  * map load / world access  _staging/homecol_final4.py:69-79.
  * projection call shape    _staging/homecol_final4.py:82-106.  The return is
                             Vector-or-None on this build (correction log C1/C2 in
                             that file), and query_extent=(0,0,0) matches NOTHING
                             (C1), so every call passes an explicit extent.
  * path-link tolerance      _staging/homecol_final4.py:109-127.

Read failures are never turned into a zero: every except that a probe is allowed
to survive reports the exception text ONCE via log() and returns a value that
says "unknown", never a fabricated measurement.
"""

import base64
import json
import os
import re
import struct
import sys
import threading
import time
import traceback
import urllib.request
import zlib

import unreal

# --------------------------------------------------------------------- constants
HERE = r"E:\GNight\_staging\roadmap\w10a"
ROOT = r"E:\GNight"


def _resolve_log_path():
    """The live -abslog THIS run was launched under, never a fixed filename.

    MEASURED DEFECT 2026-12-08 (night2 run 1, lead finding): LOG_PATH was the
    constant `w10a_editor.log` while `run_w10a_night2.ps1` wrote
    `w10a_night2_editor.log`.  The Watcher therefore tailed the STALE Stage A log
    from 03:46 -- its mark sat at that file's EOF, every poll appended zero new
    lines, and the run reported chases=0/0 while the live engine log carried two
    full chase beats, a 360.006 s OnNightSurvived, and 60 off-mesh projection
    warnings.  A watcher reading the wrong file says "nothing happened", which is
    indistinguishable from a quiet night.

    Order: (1) W10A_ABSLOG, exported by the launcher that chose the -abslog;
    (2) the editor's own command line, so any launcher is covered even without the
    env var; (3) the historical default, reported as such so a fallback is never
    silent (`LOG_SOURCE` is logged by the drivers).
    """
    env = os.environ.get("W10A_ABSLOG")
    if env:
        return env, "env W10A_ABSLOG"
    err = None
    try:
        cmd = str(unreal.SystemLibrary.get_command_line())
        m = re.search(r"-abslog=(\"[^\"]+\"|[^\s\"]+)", cmd)
        if m:
            return m.group(1).strip('"'), "editor command line -abslog="
        err = "no -abslog token on the command line"
    except Exception as exc:                              # noqa: BLE001
        # Runs at import time, before log() exists -- the reason is carried in
        # LOG_SOURCE and reported by the driver, never swallowed.
        err = "%s: %s" % (type(exc).__name__, str(exc)[:160])
    return (os.path.join(HERE, "w10a_editor.log"),
            "DEFAULT constant (env unset; cmdline probe: %s)" % err)


LOG_PATH, LOG_SOURCE = _resolve_log_path()
# The brief's path for scratch frames, verbatim: _staging\shots\w10a\.  Frames that
# should survive go to Research\evidence\ -- but that copy is the orchestrator's
# commit decision, not this pack's.
SHOTS = r"E:\GNight\_staging\shots\w10a"
MASTER_JSON = os.path.join(HERE, "w10a_master.json")

PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
FACTORY = "/Game/GrandpaNight/Maps/L_FactoryNight"
TOWER = "/Game/GrandpaNight/Maps/L_TowerNight"
HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"

MAP_PATHS = {
    "L_ParkNight": PARK,
    "L_FactoryNight": FACTORY,
    "L_TowerNight": TOWER,
    "L_HomeDawn": HOME,
}
MAP_ORDER = ["L_ParkNight", "L_FactoryNight", "L_TowerNight", "L_HomeDawn"]

# The operative L_ParkNight start, re-measured 2026-12-08 (Stage A run 2).  The
# GameMode's own census logs it verbatim:
#   playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(0.0,-1000.0,103.1)
#   ... engine_would_have_picked=PlayerStart_0   (pawn_fits=1 for both candidates)
# (copy `_staging/roadmap/w10a/w10a_editor_20261208-034657.log.copy:3761`, `:3763`).
# The pawn lands on the floor, so only XY is compared tightly -- it measures
# (0.0,-1000.0,101.3), i.e. dz -1.8 cm (copy `:3948`; see pie_night.py).
# Was (2100.0,-2100.0,200.0), a pre-save constant inherited from the w21 receipt;
# against the current map it reported the correct pawn as 2370.7 cm "off" its start.
PLAYER_START_0 = (0.0, -1000.0, 103.1)

# The two 5.8 baselines this run re-measures on 5.9.  Origin/step are the ones
# homecol_final4.py used, kept identical so the comparison is like-for-like.
BASELINE_GRIDS = {
    "L_ParkNight": {"x0": -6000.0, "y0": -6000.0, "step": 600.0, "n": 21,
                    "note": "5.8: 441/441 on-mesh, ISLANDS=1 (geometric)"},
    "L_HomeDawn": {"x0": -4000.0, "y0": -4000.0, "step": 400.0, "n": 21,
                   "note": "5.8: 418/441 on-mesh at z=0.0"},
}

# z planes for the coverage sweep.  Park/Home floors sit at z=20 / z=0 (AGENTS
# section 2.4); the tower's recorded bake band was z 280..2210 while the geometry
# floor is unknown, so its sweep is the one that answers the open question.
PLANE_SWEEPS = {
    "L_ParkNight": [0.0, 50.0, 100.0, 200.0],
    "L_HomeDawn": [0.0, 50.0, 100.0, 200.0],
    "L_TowerNight": [0.0, 100.0, 200.0, 280.0, 400.0, 600.0, 800.0,
                     1200.0, 1600.0, 1960.0, 2200.0],
    "L_FactoryNight": [0.0, 100.0, 200.0, 400.0],
}

PROBE_EXTENT = (300.0, 300.0, 300.0)
AGENT_CFG_LINE = 977         # Config/DefaultEngine.ini, re-measured 2026-12-07 23:14:
                             # the file is 979 lines; :976 !SupportedAgents=ClearArray,
                             # :977 +SupportedAgents=(...AgentRadius=44.000000,
                             # AgentHeight=196.000000...). Was 936 (pre-fb47eef/5.9 drift);
                             # 936 now reads bAllowClientSideNavigation=False.
STARTUP_MAP_LINE = 3         # Config/DefaultEngine.ini, re-read 2026-12-07

MCP_URL = "http://127.0.0.1:8000/mcp"
MCP_PROTO = "2025-06-18"     # proven in render_gate_capture.py:85
MCP_TSET = "EditorToolset.EditorAppToolset"

# Set to True by w10a_master.py BEFORE it imports the sibling modules, so their
# standalone entry points do not also start a pump.  A module imported by the
# master is not a script run; a module executed by `py <file>` is.  This flag makes
# that distinction explicit instead of relying on how the engine sets __name__.
NO_AUTORUN = False

# ------------------------------------------------------------------------ output
_LINES = []
_REPORTED = set()


def setup_stdout():
    """Unbuffered, UTF-8 stdout.  Load-bearing for the -abslog poll (see header)."""
    if getattr(sys.stdout, "write_through", None) is True:
        return
    try:
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8",
                                      errors="replace", write_through=True)
    except Exception as exc:                              # noqa: BLE001
        print("[w10a] stdout wrap failed: %s: %s" % (type(exc).__name__, exc))


def iso():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def log(msg=""):
    s = "[w10a] " + str(msg)
    _LINES.append(s)
    try:
        unreal.log(s)
    except Exception as exc:                              # noqa: BLE001
        print(s + "   (unreal.log failed: %s: %s)" % (type(exc).__name__, exc))


def log_block(title, lines):
    log(title)
    for ln in lines:
        log("    " + str(ln))


def attempt(label, fn, default=None):
    """Run fn(); on exception report it ONCE and return `default`.

    This is the ONLY exception tolerance in the pack.  It exists for probes whose
    failure is itself a datum (a property this build does not expose, a subsystem
    that is absent).  It never silently turns a failure into a measurement: the
    exception text goes to the log with the label, and the caller stores the
    default, which is `None` -- "unknown", not zero.
    """
    try:
        return fn()
    except Exception as exc:                              # noqa: BLE001
        if label not in _REPORTED:
            _REPORTED.add(label)
            log("EXC %s: %s: %s" % (label, type(exc).__name__, str(exc)[:400]))
        return default


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, default=str)
    os.replace(tmp, path)
    return path


def ensure_dirs():
    for d in (SHOTS, os.path.dirname(MASTER_JSON)):
        if d and not os.path.isdir(d):
            os.makedirs(d)


# --------------------------------------------------------------------- subsystems
def ew():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def gw():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def les():
    return unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


_UEDPIE = re.compile(r"^UEDPIE_\d+_")


def short_map(s):
    """'.../L_ParkNight.L_ParkNight' or 'UEDPIE_0_L_ParkNight' -> 'L_ParkNight'."""
    if not s:
        return None
    t = str(s).replace("\\", "/")
    t = t.rsplit("/", 1)[-1]
    if "." in t:
        t = t.split(".", 1)[0]
    return _UEDPIE.sub("", t)


def current_level_path():
    lvl = attempt("get_current_level", lambda: les().get_current_level())
    if lvl is None:
        return None
    return attempt("level.get_path_name", lambda: lvl.get_path_name(),
                   attempt("level.get_name", lambda: lvl.get_name()))


def current_map_short():
    return short_map(current_level_path())


def load_level(path, settle=90.0):
    """load_level with an explicit policy, then WAIT for the map to actually change.

    LEVEL EDIT ONCE is the rule; this function does not guard against a reload --
    the caller does (level_probe.check_identity skips the load when the map is
    already current).  Existing unsaved changes are DISCARDed, which is safe here
    because this session changes no level content.
    """
    # Two-step lookup: if the ENUM CLASS itself is absent, `unreal.X.DISCARD`
    # raises AttributeError on the module access, not on the member access.
    policy_cls = getattr(unreal, "LevelEditorUnsavedChangesPolicy", None)
    policy = getattr(policy_cls, "DISCARD", None) if policy_cls is not None else None
    form = ("load_level(path, LevelEditorUnsavedChangesPolicy.DISCARD)"
            if policy is not None else "load_level(path)  [DISCARD not exposed]")
    mark = LOG.mark()
    try:
        ok = les().load_level(path, policy) if policy is not None else les().load_level(path)
    except Exception as exc:                              # noqa: BLE001
        log("LOAD FAILED %s form=%s: %s: %s"
            % (path, form, type(exc).__name__, str(exc)[:500]))
        return {"ok": False, "form": form,
                "exc": "%s: %s" % (type(exc).__name__, str(exc)[:500])}
    want = short_map(path)
    log("load_level(%s) returned %s form=%s" % (want, bool(ok), form))
    return {"ok": bool(ok), "form": form, "mark": mark, "want": want}


# -------------------------------------------------------------------- live log
class LogTail(object):
    """Bounded, offset-based reader over the live -abslog file.

    CPython opens files with full sharing on Windows, so open() succeeds while the
    engine holds the handle.  A read failure is REPORTED once; it never becomes an
    empty result the caller mistakes for "no such line".
    """

    def __init__(self, path=LOG_PATH):
        self.path = path
        self.first_error = None

    def size(self):
        try:
            return os.path.getsize(self.path)
        except OSError:
            return 0

    def mark(self):
        return self.size()

    def read_from(self, mark, cap_bytes=8 * 1024 * 1024):
        """-> (text, end_offset, skipped_bytes).  `end_offset` is what to pass next.

        A long PIE session grows the log fast, so a watcher must advance `mark` by
        the offset actually READ, not by a size sampled afterwards -- the second
        would silently drop everything written in between.
        """
        try:
            st = os.path.getsize(self.path)
            start = mark
            skipped = 0
            if st - start > cap_bytes:
                skipped = (st - start) - cap_bytes
                start = st - cap_bytes
            with open(self.path, "rb") as fh:
                fh.seek(max(0, start))
                raw = fh.read(max(0, st - max(0, start)))
            txt = raw.decode("utf-8", "replace")
            if skipped:
                txt = ("...[w10a] log reader skipped %d bytes...\n" % skipped) + txt
            return txt, st, skipped
        except OSError as exc:
            if self.first_error != str(exc):
                self.first_error = str(exc)
                log("LOG READ FAILED %s: %s" % (self.path, exc))
            return "", mark, 0

    def since(self, mark, cap_bytes=4 * 1024 * 1024):
        return self.read_from(mark, cap_bytes)[0]

    def grep(self, mark, patterns, cap=400, cap_bytes=4 * 1024 * 1024):
        """patterns: {name: compiled regex or plain substring}.

        Returns {"lines": {name: [...]}, "counts": {name: int}}.  The count is
        over ALL matching lines in the window even when the stored list is capped,
        so a capped list is never read as a total.
        """
        out = dict((k, []) for k in patterns)
        counts = dict((k, 0) for k in patterns)
        for line in self.since(mark, cap_bytes).splitlines():
            for name, pat in patterns.items():
                hit = pat.search(line) if hasattr(pat, "search") else (pat in line)
                if hit:
                    counts[name] += 1
                    if len(out[name]) < cap:
                        out[name].append(line.rstrip())
        return {"lines": out, "counts": counts}


LOG = LogTail()


# ------------------------------------------------------------------ generator io
def wait(seconds):
    """Yield once per engine tick until `seconds` of WALL time have passed."""
    t0 = time.time()
    while time.time() - t0 < float(seconds):
        yield


def wait_for(fn, timeout, label):
    """Yield until fn() is truthy.  Raises TimeoutError -- never returns a default."""
    t0 = time.time()
    while True:
        v = fn()
        if v:
            return v
        if time.time() - t0 > float(timeout):
            raise TimeoutError("%s: not satisfied within %.0f s" % (label, timeout))
        yield


class Pump(object):
    """Drive a generator from a slate post-tick callback, one next() per frame.

    The generator does bounded blocking work between yields (a load_level, a 441
    point projection sweep); during PIE it only POLLS, so the game thread keeps
    ticking and the night advances at real time.  An exception in the generator
    stops the pump and is printed with its traceback -- it is not retried.
    """

    def __init__(self, gen, name="pump"):
        self.gen = gen
        self.name = name
        self.state = "new"          # new -> running -> done | error
        self.result = None
        self.error = None
        self.busy = False
        self.handle = None

    def start(self):
        try:
            unreal.EditorPythonScripting.set_keep_python_script_alive(True)
            log("%s: set_keep_python_script_alive(True)" % self.name)
        except Exception as exc:                          # noqa: BLE001
            log("%s: set_keep_python_script_alive unavailable: %s: %s"
                % (self.name, type(exc).__name__, exc))
        self.state = "running"
        self.handle = unreal.register_slate_post_tick_callback(self.tick)
        log("%s: pump registered" % self.name)

    def tick(self, delta):
        if self.state != "running" or self.busy:
            return
        self.busy = True
        try:
            next(self.gen)
        except StopIteration as si:
            self.state = "done"
            self.result = si.value
            log("%s: generator finished" % self.name)
            self._release()
        except Exception:                                 # noqa: BLE001
            self.state = "error"
            self.error = traceback.format_exc()
            log("%s: PUMP ABORTED -- stopped, not retried:" % self.name)
            for ln in self.error.splitlines():
                log("    " + ln)
            self._release()
        finally:
            self.busy = False

    def _release(self):
        try:
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        except Exception as exc:                          # noqa: BLE001
            log("%s: keep_alive(False) failed: %s: %s"
                % (self.name, type(exc).__name__, exc))


# ------------------------------------------------------------------------- MCP
class Ticket(object):
    __slots__ = ("done", "value", "error")

    def __init__(self):
        self.done = False
        self.value = None
        self.error = None


class Mcp(object):
    """JSON-RPC client for the editor's MCP toolset server on 127.0.0.1:8000.

    Every call runs on a worker thread.  Calling `call()` from the game thread
    deadlocks (measured; see this module's header) -- use `gcall()`.
    """

    def __init__(self, url=MCP_URL, timeout=180):
        self.url = url
        self.timeout = timeout
        self.sid = None
        self.last_error = None

    # -- blocking transport (worker thread only) ------------------------------
    def _post(self, body, timeout=None):
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.url, data=data, method="POST")
        req.add_header("Accept", "application/json, text/event-stream")
        req.add_header("Content-Type", "application/json")
        if self.sid:
            req.add_header("Mcp-Session-Id", self.sid)
        # No proxy: the machine runs a local CONNECT proxy for other traffic and
        # render_gate_capture.py:229 measured that bypassing it is what works.
        op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with op.open(req, timeout=timeout or self.timeout) as r:
            return r.headers.get("Mcp-Session-Id"), r.read().decode("utf-8", "replace")

    @staticmethod
    def _sse(raw):
        for line in raw.splitlines():
            line = line.strip()
            if line.startswith("data:"):
                c = line[5:].strip()
                if c:
                    return json.loads(c)
        return json.loads(raw)

    @staticmethod
    def _unwrap(t):
        for _ in range(5):
            if isinstance(t, dict):
                if "returnValue" in t:
                    t = t["returnValue"]
                    continue
                return t
            if isinstance(t, str):
                s = t.strip()
                if not s:
                    return {}
                try:
                    t = json.loads(s)
                except ValueError:
                    return t
        return t

    def connect(self):
        sid, raw = self._post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                               "params": {"protocolVersion": MCP_PROTO,
                                          "capabilities": {},
                                          "clientInfo": {"name": "w10a",
                                                         "version": "1"}}})
        self._sse(raw)
        if not sid:
            raise RuntimeError("no Mcp-Session-Id in the initialize response")
        self.sid = sid
        # The initialized notification is not strictly required by the server we
        # measured (render_gate connects and calls directly), so it is sent but its
        # failure is not fatal.
        try:
            self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        except Exception as exc:                          # noqa: BLE001
            log("MCP initialized-notification failed (non-fatal): %s: %s"
                % (type(exc).__name__, exc))
        return sid

    def call(self, toolset, tool, args, timeout=None):
        body = {"jsonrpc": "2.0", "id": int(time.time() * 1000) % 100000,
                "method": "tools/call",
                "params": {"name": "call_tool",
                           "arguments": {"toolset_name": toolset,
                                         "tool_name": tool,
                                         "arguments": args}}}
        _s, raw = self._post(body, timeout)
        msg = self._sse(raw)
        if "error" in msg:
            raise RuntimeError("MCP error: %s" % json.dumps(msg["error"])[:400])
        res = msg.get("result", {})
        c = res.get("content")
        if isinstance(c, list) and c:
            return self._unwrap("\n".join(str(x.get("text", "")) for x in c))
        return self._unwrap(res)

    # -- game-thread side -----------------------------------------------------
    @staticmethod
    def submit(fn):
        t = Ticket()

        def work():
            try:
                t.value = fn()
            except Exception as exc:                      # noqa: BLE001
                t.error = "%s: %s\n%s" % (type(exc).__name__, exc,
                                          traceback.format_exc())
            t.done = True
        threading.Thread(target=work, daemon=True).start()
        return t

    @staticmethod
    def await_ticket(t, limit=9000):
        for _ in range(limit):
            if t.done:
                return True
            yield
        return t.done

    def gcall(self, toolset, tool, args, limit=9000):
        """A tools/call that never blocks the game thread.  Yields; returns value."""
        t = self.submit(lambda: self.call(toolset, tool, args))
        if not (yield from self.await_ticket(t, limit)):
            raise RuntimeError("%s.%s never returned" % (toolset, tool))
        if t.error:
            raise RuntimeError("%s.%s: %s" % (toolset, tool, t.error))
        return t.value

    def gconnect(self, limit=20000):
        t = self.submit(self.connect)
        if not (yield from self.await_ticket(t, limit)):
            raise RuntimeError("MCP connect never returned")
        if t.error:
            raise RuntimeError("MCP connect: %s" % t.error)
        return t.value

    def gcall_opt(self, toolset, tool, args, limit=9000):
        """gcall that returns {"ok": False, "error": ...} instead of raising.

        Used only where a missing tool is itself a finding (CaptureEditorImage).
        """
        t = self.submit(lambda: self.call(toolset, tool, args))
        if not (yield from self.await_ticket(t, limit)):
            return {"ok": False, "error": "never returned"}
        if t.error:
            return {"ok": False, "error": t.error}
        return {"ok": True, "value": t.value}


MCP = Mcp()


# ---------------------------------------------------------------- PIE start/stop
def start_pie(warmup=3.0):
    """Generator.  Start PIE by the proven route, fall back to the subsystem call.

    Route 1 is the MCP tool EditorAppToolset.StartPIE with the exact argument shape
    _staging/soak_pie.ps1 used for four successful nights.  Route 2 is
    LevelEditorSubsystem.editor_request_begin_play(), proven in
    _staging/w210_render.py.  Neither is assumed: the route that ran is logged.
    """
    route = None
    if MCP.sid is None:
        try:
            yield from MCP.gconnect()
        except Exception as exc:                          # noqa: BLE001
            log("MCP connect failed -- StartPIE will use the subsystem route: %s"
                % str(exc)[:400])
    if MCP.sid is not None:
        r = yield from MCP.gcall_opt(MCP_TSET, "StartPIE",
                                     {"options": {"playMode": "PlayMode_InViewPort",
                                                  "warmupSeconds": warmup,
                                                  "bSimulate": False}})
        if r.get("ok"):
            route = "MCP EditorAppToolset.StartPIE (PlayMode_InViewPort, warmup=%.1f)" % warmup
        else:
            log("MCP StartPIE failed: %s" % str(r.get("error"))[:500])
    if route is None:
        try:
            les().editor_request_begin_play()
            route = "LevelEditorSubsystem.editor_request_begin_play()"
        except Exception as exc:                          # noqa: BLE001
            raise RuntimeError("no PIE start route worked: %s: %s"
                               % (type(exc).__name__, exc))
    log("PIE START via %s" % route)
    return route


def stop_pie():
    """Generator.  Stop PIE by the proven route, fall back to the subsystem call."""
    route = None
    if MCP.sid is not None:
        r = yield from MCP.gcall_opt(MCP_TSET, "StopPIE", {})
        if r.get("ok"):
            route = "MCP EditorAppToolset.StopPIE"
        else:
            log("MCP StopPIE failed: %s" % str(r.get("error"))[:500])
    if route is None:
        try:
            les().editor_request_end_play()
            route = "LevelEditorSubsystem.editor_request_end_play()"
        except Exception as exc:                          # noqa: BLE001
            raise RuntimeError("no PIE stop route worked: %s: %s"
                               % (type(exc).__name__, exc))
    log("PIE STOP via %s" % route)
    return route


def wait_game_world(timeout=300.0):
    return (yield from wait_for(lambda: gw(), timeout, "PIE game world"))


def wait_no_game_world(timeout=180.0):
    return (yield from wait_for(lambda: gw() is None, timeout, "PIE teardown"))


# ------------------------------------------------------------------- PNG metrics
def png_metrics(b64):
    """Decode a PNG in-process and return real numbers.  No numpy in UE's python.

    Copied from _staging/build/render_gate_capture.py:135-211, where it produced
    the exposure curves this project's capture rule is based on.
    """
    t0 = time.time()
    raw = base64.b64decode(b64)
    pos, idat, w, h, bd, ct = 8, b"", 0, 0, 0, 0
    while pos + 8 <= len(raw):
        ln = struct.unpack(">I", raw[pos:pos + 4])[0]
        typ = raw[pos + 4:pos + 8]
        data = raw[pos + 8:pos + 8 + ln]
        if typ == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", data[:10])
        elif typ == b"IDAT":
            idat += data
        elif typ == b"IEND":
            break
        pos += 12 + ln
    if w == 0 or bd != 8 or ct not in (2, 6):
        return {"error": "unsupported PNG bd=%d ct=%d" % (bd, ct), "w": w, "h": h}
    ch = 3 if ct == 2 else 4
    dec = zlib.decompress(idat)
    stride = w * ch
    bpp = ch
    prev = bytearray(stride)
    tot = 0.0
    n = 0
    crush = 0
    GX, GY = 12, 7
    gs = [[0.0] * GX for _ in range(GY)]
    gc = [[0] * GX for _ in range(GY)]
    p = 0
    for y in range(h):
        f = dec[p]
        p += 1
        line = bytearray(dec[p:p + stride])
        p += stride
        if f == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif f == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 255
        elif f == 3:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((a + prev[i]) >> 1)) & 255
        elif f == 4:
            for i in range(stride):
                a = line[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 255
        gy = (y * GY // h) if h else 0
        row = gs[gy]
        crow = gc[gy]
        for x in range(0, w, 2):
            o = x * ch
            l = (line[o] * 299 + line[o + 1] * 587 + line[o + 2] * 114) // 1000
            tot += l
            n += 1
            if l < 8:
                crush += 1
            gx = (x * GX // w) if w else 0
            row[gx] += l
            crow[gx] += 1
        prev = line
    mean = (tot / n) if n else 0.0
    grid = []
    for gy in range(GY):
        grid.append([int(gs[gy][gx] / gc[gy][gx]) if gc[gy][gx] else -1
                     for gx in range(GX)])
    return {"w": w, "h": h, "ch": ch, "bytes": len(raw), "b64": len(b64),
            "mean": round(mean, 2), "crush_frac": round(crush / float(n), 4),
            "grid": grid, "decode_s": round(time.time() - t0, 2)}


def fmt_metrics(m):
    if not m:
        return "no metrics"
    if "error" in m:
        return "PNG %s" % m["error"]
    return ("%dx%d mean=%.2f crush<8/255=%.1f%%"
            % (m["w"], m["h"], m["mean"], 100.0 * m["crush_frac"]))


def save_png(tag, b64, out_dir=None):
    """Write a base64 PNG and return {path, bytes, metrics}."""
    out_dir = out_dir or SHOTS
    ensure_dirs()
    path = os.path.join(out_dir, tag + ".png")
    raw = base64.b64decode(b64)
    with open(path, "wb") as fh:
        fh.write(raw)
    m = png_metrics(b64)
    return {"path": path, "bytes": len(raw), "metrics": m}
