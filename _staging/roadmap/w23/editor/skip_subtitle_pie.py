# -*- coding: utf-8 -*-
r"""skip_subtitle_pie.py -- the one PIE stage of the w23 editor pack.

TWO DELIVERABLES, ONE BOUNDED EDITOR PROCESS, TWO PIE BOOTS
-----------------------------------------------------------
A. SUBTITLE FRAME.  Load L_ParkNight, let the endpoint auto-cue CS_01_Gate when
   `gn.night.autoplay` closes the menu, and capture a frame WHILE a subtitle line
   is bound.  The chain that makes a frame meaningful is in the log:
       [GNLog] voice play id=<id> ... subtitle_s=...
       [GNSubtitle] line bound: bound=1 chars=N text='...'
   The route is the UMG-inclusive one (MCP CaptureEditorImage, proved in w10a to
   show PIE UMG), because the native HighResShot path is 3D-only on 5.9
   (UnrealClient.cpp:1806).  A frame is a candidate; the VERDICT on contrast,
   size and position is the orchestrator's native `Read`, not this script's.

B. REAL SKIP.  A fresh PIE boot, then a REAL Enter key into the game window at
   ~0.9 s after the endpoint's PLAN line -- OS-level keybd_event after forcing
   foreground, i.e. the same class of input a player produces.  The receipt is
   the endpoint's own line:
       [GNLog] cutscene endpoint SKIPPED cutscene='CS_01_Gate' at=...s
              mirrored_events=N input_locked_after=0 stopped=1 key=Enter
   plus `cutscene input released` and a night that keeps running.

   WHAT THIS SCRIPT WILL NOT DO: it never calls SkipCutscene() and never fakes
   the key through the game's own API.  If no OS input route reaches the game
   viewport, the result is UNVERIFIED with every attempt recorded -- that is the
   honest outcome, and it is worth more than a fabricated pass.

MAP IDENTITY, THREE WAYS (AGENTS.md section 3 trap 7)
-----------------------------------------------------
The driver loads L_ParkNight EXPLICITLY and ONCE (EditorStartupMap is the park,
but relying on that is exactly trap 7), records the load return path, then
ASSERTS the park three independent ways before driving anything:
  1. UnrealEditorSubsystem.get_current_level() path,
  2. a literal print of the editor world's path name,
  3. the engine's own PIE load witness line `UEDPIE_<n>_L_ParkNight` after boot.
Any other map aborts the stage.

OUTPUT
  E:\GNight\_staging\roadmap\w23\editor\skip_subtitle_pie.json
  E:\GNight\_staging\roadmap\w23\editor\frames\*.png
  W23 SKIP_PIE VERDICT: PASS|UNVERIFIED|FAIL ...   (runner pass pattern)
  [w23] SKIP_PIE DONE                             (runner marker, literal)
"""

import ctypes
import json
import os
import re
import sys
import time
import traceback
from ctypes import wintypes

sys.path.insert(0, r"E:\GNight\_staging\roadmap\w10a")

import unreal                                                    # noqa: E402
import w10a_common as C                                          # noqa: E402

C.NO_AUTORUN = True

import pie_night as PN                                           # noqa: E402
import render_capture as RC                                      # noqa: E402

HERE = r"E:\GNight\_staging\roadmap\w23\editor"
FRAMES = os.path.join(HERE, "frames")
REPORT = os.path.join(HERE, "skip_subtitle_pie.json")
MAP_SHORT = "L_ParkNight"
SESSION_CAP_S = 240.0

PATTERNS = {
    "plan": re.compile(r"cutscene endpoint PLAN"),
    "begin": re.compile(r"cutscene endpoint BEGIN"),
    "finished": re.compile(r"cutscene endpoint FINISHED"),
    "skipped": re.compile(r"cutscene endpoint SKIPPED"),
    "refused": re.compile(r"cutscene endpoint REFUSED"),
    "lock": re.compile(r"cutscene input LOCKED"),
    "release": re.compile(r"cutscene input released"),
    "voice_play": re.compile(r"voice play id="),
    "line_bound": re.compile(r"\[GNSubtitle\] line bound"),
    "autoplay": re.compile(r"autoplay"),
    "map": re.compile(r"UEDPIE_\d+_L_"),
    "night": re.compile(r"night (survived|failed|ended) state="),
    "clock": re.compile(r"\[GNHud\] clock"),
    "chase": re.compile(r"chase (start|end)"),
    "threat_state": re.compile(r"threat state ->"),
}


def out(msg):
    C.log("W23PIE " + str(msg))


def done():
    # Literal on purpose: the runner's fail-closed preflight requires the marker text
    # to appear in this file, and Wait-ForMarker matches the regex form '\[w23\] ...'.
    unreal.log("[w23] SKIP_PIE DONE")
    print("[w23] SKIP_PIE DONE")


def verdict(text):
    unreal.log("W23 SKIP_PIE VERDICT: " + text)
    print("W23 SKIP_PIE VERDICT: " + text)


def poll_until(w, name, timeout, label):
    """Generator. Polls the watcher until `name` has at least one hit."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        w.poll()
        if w.counts.get(name, 0) > 0:
            return True
        yield from C.wait(0.2)
    out("timeout waiting for %s (%.0fs); counts=%s"
        % (label, timeout, {k: v for k, v in w.counts.items() if v}))
    return False


def map_assert(tag, loaded=None):
    """Two pre-PIE identities (+ the explicit load's return path); raises on mismatch."""
    R = {"tag": tag}
    try:
        R["current_level"] = C.current_level_path()
    except Exception as exc:                                      # noqa: BLE001
        R["current_level"] = "ERROR %s" % exc
    w = C.ew()
    R["world_path_literal"] = str(w.get_path_name()) if w is not None else "NO EDITOR WORLD"
    R["map_short"] = C.current_map_short()
    R["load_return_path"] = (str(loaded.get_path_name()) if loaded is not None
                             else "NO LOAD PERFORMED")
    out("map assert %s: current_level=%s" % (tag, R["current_level"]))
    out("map assert %s: editor world path LITERAL = %s" % (tag, R["world_path_literal"]))
    out("map assert %s: load_map return path = %s" % (tag, R["load_return_path"]))
    ok = ((MAP_SHORT in (R["current_level"] or ""))
          and (MAP_SHORT in (R["world_path_literal"] or ""))
          and (loaded is None or MAP_SHORT in (R["load_return_path"] or "")))
    R["pre_pie_ok"] = bool(ok)
    if not ok:
        raise RuntimeError("editor is not on %s: %s / %s / %s"
                           % (MAP_SHORT, R["current_level"], R["world_path_literal"],
                              R["load_return_path"]))
    return R


def wait_map_witness(w, timeout, tag):
    """Generator. Third identity: the engine's own PIE load line."""
    ok = yield from poll_until(w, "map", timeout, "PIE map witness")
    line = w.first("map")
    out("map assert %s: engine PIE witness %s -> %s" % (tag, ok, line))
    return {"ok": bool(ok), "line": line}


def wait_pawn(timeout=120.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = PN.pawn_state()
        if st:
            return st
        yield from C.wait(0.5)
    return None


def arm_and_wait_autoplay(w):
    """Generator. Issue autoplay and require its log line (the proof it ran)."""
    R = {"arm": PN.arm_autoplay()}
    ok = yield from poll_until(w, "autoplay", 60.0, "autoplay line")
    R["line_seen"] = ok
    R["line"] = w.first("autoplay")
    if not ok:
        rv = C.attempt("autoplay.exec2",
                       lambda: unreal.SystemLibrary.execute_console_command(
                           C.gw() if C.gw() is not None else C.ew(), "gn.night.autoplay"))
        R["retry"] = str(rv)[:200]
        ok = yield from poll_until(w, "autoplay", 30.0, "autoplay line (retry)")
        R["line_seen_after_retry"] = ok
        R["line"] = w.first("autoplay")
    return R


# ------------------------------------------------------------------ win32 input
def _windows_of_pid():
    u32 = ctypes.windll.user32
    pid = os.getpid()
    found = []
    proto = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _lparam):
        p = wintypes.DWORD()
        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(hwnd):
            r = wintypes.RECT()
            u32.GetClientRect(hwnd, ctypes.byref(r))
            found.append((hwnd, (r.right - r.left) * (r.bottom - r.top),
                          r.right - r.left, r.bottom - r.top))
        return True

    u32.EnumWindows(proto(cb), 0)
    found.sort(key=lambda t: t[1], reverse=True)
    return found


def inject_enter(tag):
    """Generator. ONE OS-level Enter attempt. Returns a dict of everything tried.

    The down and the up are deliberately separated by real engine frames: the
    editor IS the process that must pump the key messages, and a sleep inside a
    slate callback would queue down+up before either is dispatched. Yielding lets
    the message pump run between them, which is what a human key press does.
    """
    R = {"tag": tag, "attempts": [], "ok": False}
    u32 = ctypes.windll.user32
    k32 = ctypes.windll.kernel32
    R["api"] = "user32.keybd_event + mouse_event + SetForegroundWindow/AttachThreadInput"

    wins = _windows_of_pid()
    R["windows"] = [{"hwnd": int(h[0]) if h[0] else 0, "area": h[1],
                     "w": h[2], "h": h[3]} for h in wins[:6]]
    if not wins:
        R["error"] = "no visible top-level window for this process"
        return R
    hwnd = wins[0][0]
    R["target_hwnd"] = int(hwnd)

    try:
        R["foreground_before"] = int(u32.GetForegroundWindow() or 0)
        # ALT tap: Windows only lets a process take the foreground if it has
        # received input recently; this is the w12_focus_probe.ps1 recipe.
        u32.keybd_event(0x12, 0, 0, 0)
        u32.keybd_event(0x12, 0, 2, 0)
        fg = u32.GetForegroundWindow()
        tid = u32.GetWindowThreadProcessId(fg, None)
        cur = k32.GetCurrentThreadId()
        attached = bool(u32.AttachThreadInput(cur, tid, True))
        u32.ShowWindow(hwnd, 9)                      # SW_RESTORE
        R["set_foreground_ret"] = int(u32.SetForegroundWindow(hwnd))
        u32.BringWindowToTop(hwnd)
        u32.SetFocus(hwnd)
        if attached:
            u32.AttachThreadInput(cur, tid, False)
        R["attached"] = attached
        R["foreground_after"] = int(u32.GetForegroundWindow() or 0)
        R["foreground_is_target"] = (R["foreground_after"] == int(hwnd))
    except Exception as exc:                                      # noqa: BLE001
        R["focus_error"] = "%s: %s" % (type(exc).__name__, exc)

    # Click the client centre so the viewport (not a panel) owns focus.
    try:
        r = wintypes.RECT()
        u32.GetClientRect(hwnd, ctypes.byref(r))
        pt = wintypes.POINT((r.right - r.left) // 2, (r.bottom - r.top) // 2)
        u32.ClientToScreen(hwnd, ctypes.byref(pt))
        R["click_at"] = [int(pt.x), int(pt.y)]
        u32.SetCursorPos(pt.x, pt.y)
        u32.mouse_event(0x0002, 0, 0, 0, 0)          # LEFTDOWN
        yield from C.wait(0.05)
        u32.mouse_event(0x0004, 0, 0, 0, 0)          # LEFTUP
        yield from C.wait(0.10)
    except Exception as exc:                                      # noqa: BLE001
        R["click_error"] = "%s: %s" % (type(exc).__name__, exc)

    # The key itself: down on one frame, up on a later one.
    try:
        u32.keybd_event(0x0D, 0, 0, 0)               # VK_RETURN down
        R["key_down_at"] = C.iso()
        yield from C.wait(0.15)
        u32.keybd_event(0x0D, 0, 2, 0)               # VK_RETURN up
        R["key_up_at"] = C.iso()
        R["ok"] = True
    except Exception as exc:                                      # noqa: BLE001
        R["key_error"] = "%s: %s" % (type(exc).__name__, exc)
    R["foreground_at_end"] = int(u32.GetForegroundWindow() or 0)
    return R


def grab_umg(route, tag):
    """Generator. The UMG-inclusive grab: CaptureEditorImage first, the probed route second.

    render_capture.grab_window (CaptureEditorImage) is the route w10a proved can show PIE
    UMG; the probed route (CaptureViewport / CaptureGameViewport) is the fallback when the
    window capture answers with no image payload -- the failure the w19 credits stage hit.
    """
    g = yield from RC.grab_window()
    g["route_used"] = "MCP CaptureEditorImage"
    if g.get("ok") and g.get("b64"):
        return g
    if route:
        try:
            cam = RC.camera_xf(C.gw())
            v = yield from RC.grab_via_route(route, cam, True)
            if v.get("b64"):
                return {"ok": True, "b64": v["b64"], "route_used": route.get("tool"),
                        "errors": list(g.get("errors") or [])}
            g["errors"] = list(g.get("errors") or []) + [
                "%s answered but returned no image payload" % route.get("tool")]
        except Exception as exc:                                  # noqa: BLE001
            g["errors"] = list(g.get("errors") or []) + [
                "%s: %s" % (type(exc).__name__, str(exc)[:300])]
    return g


# --------------------------------------------------------------------- session A
def session_subtitle(R):
    A = R["session_a"] = {}
    mark = C.LOG.mark()
    w = PN.Watcher(PATTERNS, mark)
    A["pie_route"] = yield from C.start_pie(warmup=3.0)
    yield from C.wait_game_world(240.0)
    A["map_witness"] = yield from wait_map_witness(w, 120.0, "session_a")
    if not A["map_witness"]["ok"]:
        raise RuntimeError("no UEDPIE_0_%s witness line after PIE start" % MAP_SHORT)
    A["pawn"] = yield from wait_pawn(120.0)
    A["autoplay"] = yield from arm_and_wait_autoplay(w)

    # Probe the UMG routes NOW, while the cutscene is opening: the probe is bounded
    # at 30 s and doing it inside a 2.2 s subtitle window would eat the window. Its
    # result is also the receipt for "which UMG-inclusive route exists at all".
    try:
        P = yield from RC.ensure_probe()
        A["umg_probe"] = RC.probe_summary(P)
        A["umg_route"] = P.get("umg_route")
    except Exception as exc:                                      # noqa: BLE001
        A["umg_probe_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:300])
        A["umg_route"] = None
    out("umg probe: route=%s" % (A.get("umg_route") or A.get("umg_probe_error")))

    if not (yield from poll_until(w, "plan", 120.0, "cutscene PLAN")):
        raise RuntimeError("the endpoint never logged PLAN -- no cutscene to capture")
    A["plan_line"] = w.first("plan")
    t_plan = time.time()
    out("PLAN seen: %s" % A["plan_line"])

    A["lock_line"] = (w.poll(), w.first("lock"))[1]
    A["voices"] = []
    A["captures"] = []
    # Capture on each voice line until one grab returns an image, bounded by the
    # cutscene's own FINISHED line.
    deadline = t_plan + 60.0
    while time.time() < deadline and w.counts["finished"] == 0:
        before = w.counts["voice_play"]
        w.poll()
        if w.counts["voice_play"] > before:
            A["voices"].append(w.last("voice_play"))
            cap = {"at_voice": w.last("voice_play"),
                   "t_since_plan": round(time.time() - t_plan, 2),
                   "line_bound_seen": w.counts["line_bound"],
                   "line_bound_last": w.last("line_bound")}
            g = yield from grab_umg(A.get("umg_route"), "subtitle")
            cap["grab_ok"] = bool(g.get("ok"))
            cap["route_used"] = g.get("route_used")
            cap["grab_errors"] = g.get("errors")
            cap["t_after_grab"] = round(time.time() - t_plan, 2)
            w.poll()
            cap["line_bound_after"] = w.counts["line_bound"]
            if g.get("ok") and g.get("b64"):
                saved = C.save_png("w23_subtitle_%d" % (len(A["captures"]) + 1),
                                   g["b64"], out_dir=FRAMES)
                cap["path"] = saved["path"]
                cap["bytes"] = saved["bytes"]
                cap["metrics"] = saved["metrics"]
                out("subtitle candidate %s %s" % (saved["path"], C.fmt_metrics(saved["metrics"])))
            A["captures"].append(cap)
            # Keep going for up to three candidates: the first grab can land after its
            # 0.87 s line has already cleared, and one late frame is not a subtitle frame.
            if len([c for c in A["captures"] if c.get("path")]) >= 3:
                break
        yield from C.wait(0.1)

    A["finished"] = yield from poll_until(w, "finished", 60.0, "cutscene FINISHED")
    A["finished_line"] = w.first("finished")
    A["line_bound_lines"] = list(w.lines["line_bound"])[:10]
    A["voice_lines"] = list(w.lines["voice_play"])[:10]
    A["skip_count"] = w.counts["skipped"]
    A["counts"] = dict(w.counts)
    A["pie_stop"] = yield from C.stop_pie()
    yield from C.wait_no_game_world(180.0)


# --------------------------------------------------------------------- session B
def session_skip(R):
    B = R["session_b"] = {}
    mark = C.LOG.mark()
    w = PN.Watcher(PATTERNS, mark)
    B["pie_route"] = yield from C.start_pie(warmup=3.0)
    yield from C.wait_game_world(240.0)
    B["map_witness"] = yield from wait_map_witness(w, 120.0, "session_b")
    if not B["map_witness"]["ok"]:
        raise RuntimeError("no UEDPIE_0_%s witness line after PIE start" % MAP_SHORT)
    B["pawn"] = yield from wait_pawn(120.0)
    B["autoplay"] = yield from arm_and_wait_autoplay(w)

    if not (yield from poll_until(w, "plan", 120.0, "cutscene PLAN")):
        raise RuntimeError("the endpoint never logged PLAN -- no cutscene to skip")
    B["plan_line"] = w.first("plan")
    t_plan = time.time()
    out("PLAN seen: %s" % B["plan_line"])

    # 0.9 s: past the endpoint's 0.5 s world-clock skip grace (Endpoint.h:249).
    yield from C.wait(0.9)
    B["inject_1"] = yield from inject_enter("first")
    out("inject 1: ok=%s foreground_is_target=%s"
        % (B["inject_1"].get("ok"), B["inject_1"].get("foreground_is_target")))
    got = yield from poll_until(w, "skipped", 6.0, "SKIPPED line (inject 1)")
    if not got:
        yield from C.wait(0.4)
        B["inject_2"] = yield from inject_enter("second")
        out("inject 2: ok=%s foreground_is_target=%s"
            % (B["inject_2"].get("ok"), B["inject_2"].get("foreground_is_target")))
        got = yield from poll_until(w, "skipped", 8.0, "SKIPPED line (inject 2)")

    B["skipped"] = bool(got)
    B["skip_line"] = w.first("skipped")
    B["skipped_at_s"] = round(time.time() - t_plan, 2)
    out("SKIPPED line: %s" % B["skip_line"])

    # The release and the aftermath. A skip must release the player's input and
    # must NOT also run the natural FINISHED path for the same playback.
    yield from C.wait(3.0)
    w.poll()
    B["release_lines"] = list(w.lines["release"])[:4]
    B["finished_lines"] = list(w.lines["finished"])[:4]
    B["finished_count"] = w.counts["finished"]
    B["night_lines"] = list(w.lines["night"])[:4]
    B["clock_lines"] = list(w.lines["clock"])[:4]
    B["chase_lines"] = list(w.lines["chase"])[:6]
    B["threat_lines"] = list(w.lines["threat_state"])[:6]
    B["counts"] = dict(w.counts)
    B["pie_stop"] = yield from C.stop_pie()
    yield from C.wait_no_game_world(180.0)


# ------------------------------------------------------------------------- main
def run():
    os.makedirs(FRAMES, exist_ok=True)
    R = {"stage": "skip_subtitle_pie", "started": C.iso(),
         "log_path": C.LOG_PATH, "log_source": C.LOG_SOURCE,
         "frames_dir": FRAMES}
    out("log source: %s -> %s" % (C.LOG_SOURCE, C.LOG_PATH))

    # Load ONCE, explicitly (AGENTS.md section 3 trap 7), then assert the map
    # three ways; a bare load that returns the wrong world aborts the stage.
    loaded = unreal.EditorLoadingAndSavingUtils.load_map(
        "/Game/GrandpaNight/Maps/L_ParkNight")
    out("load_map -> %r" % (loaded,))
    R["map_assert"] = map_assert("editor boot", loaded=loaded)
    try:
        yield from C.MCP.gconnect()
        R["mcp_connected"] = C.MCP.sid is not None
    except Exception as exc:                                      # noqa: BLE001
        R["mcp_connected"] = False
        R["mcp_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:300])
    out("MCP connected: %s (%s)" % (R["mcp_connected"], R.get("mcp_error", "")))

    errors = {}
    try:
        yield from session_subtitle(R)
    except Exception as exc:                                      # noqa: BLE001
        errors["session_a"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        out("SESSION A FAILED: %s" % errors["session_a"])
        unreal.log_error(traceback.format_exc())
        try:
            yield from C.stop_pie()
        except Exception:                                         # noqa: BLE001
            pass
        try:
            yield from C.wait_no_game_world(120.0)
        except Exception:                                         # noqa: BLE001
            pass

    try:
        yield from session_skip(R)
    except Exception as exc:                                      # noqa: BLE001
        errors["session_b"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        out("SESSION B FAILED: %s" % errors["session_b"])
        unreal.log_error(traceback.format_exc())
        try:
            yield from C.stop_pie()
        except Exception:                                         # noqa: BLE001
            pass

    R["errors"] = errors
    A = R.get("session_a") or {}
    B = R.get("session_b") or {}

    # -- subtitle candidate -----------------------------------------------------
    caps = [c for c in A.get("captures", []) if c.get("path")]
    R["subtitle"] = {
        "candidate_frames": [c["path"] for c in caps],
        "verdict": ("FRAME_CAPTURED_PENDING_NATIVE_READ" if caps
                    else "NO_FRAME_CAPTURED"),
        "line_bound_seen_during_capture": [c.get("line_bound_seen") for c in caps],
        "note": ("A frame is only a candidate. Contrast/size/position is judged by the "
                 "orchestrator's native Read of the PNG."),
    }

    # -- skip receipt -----------------------------------------------------------
    skip = B.get("skip_line") or ""
    R["skip"] = {
        "skipped_line": skip or None,
        "skipped": bool(B.get("skipped")),
        "stopped_1": ("stopped=1" in skip),
        "input_locked_after_0": ("input_locked_after=0" in skip),
        "key_enter": ("key=Enter" in skip),
        "release_seen": bool(B.get("release_lines")),
        "finished_after_skip": B.get("finished_count", 0),
        "attempts": [B.get("inject_1"), B.get("inject_2")],
    }

    skip_pass = bool(R["skip"]["skipped"] and R["skip"]["stopped_1"]
                     and R["skip"]["input_locked_after_0"] and R["skip"]["key_enter"])
    subs_ok = bool(caps)

    R["finished"] = C.iso()
    if skip_pass and subs_ok:
        tail = "PASS skip=receipt subtitle=frame(%d) errors=%d" % (len(caps), len(errors))
    elif skip_pass and not subs_ok:
        tail = ("UNVERIFIED skip=receipt subtitle=NO_FRAME (see session_a captures) errors=%d"
                % len(errors))
    elif subs_ok and not skip_pass:
        tail = ("UNVERIFIED subtitle=frame(%d) skip=NO_RECEIPT (every OS input attempt is "
                "recorded in the JSON) errors=%d" % (len(caps), len(errors)))
    else:
        tail = "UNVERIFIED neither delivered; errors=%d" % len(errors)

    with open(REPORT, "w") as fh:
        json.dump(R, fh, indent=2, sort_keys=True)
    out("wrote %s" % REPORT)
    verdict(tail)
    done()


def entry():
    """The generator the pump drives.  A failure still prints the runner markers.

    Module-level `yield` is a SyntaxError, so the driver is a generator function
    started by C.Pump -- the same entry shape w10a_night2.py uses.
    """
    try:
        yield from run()
    except Exception:
        unreal.log_error("[w23] SKIP_PIE FAILED\n" + traceback.format_exc())
        print("[w23] SKIP_PIE FAILED")
        try:
            with open(REPORT, "w") as fh:
                json.dump({"stage": "skip_subtitle_pie", "failed": True,
                           "traceback": traceback.format_exc()}, fh, indent=2)
        except Exception:                                         # noqa: BLE001
            pass
        verdict("FAIL exception; see log")
        done()


C.setup_stdout()
C.ensure_dirs()
C.log("w23 skip_subtitle_pie: start pid=%s" % os.getpid())
C.Pump(entry(), "w23_skip_pie").start()
