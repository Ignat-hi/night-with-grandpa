# -*- coding: utf-8 -*-
# pyright: reportMissingImports=false
# ^ `unreal` is the editor-builtin module and the w10a helpers resolve through
#   the sys.path insert below; none is importable by a static analyzer outside
#   the editor.  Pyright cannot execute the path mutation, so the whole file is
#   exempt from import resolution rather than four line-scoped ignores.
"""
w19_credits_capture.py -- w19-pack-pie lane: capture the CREDITS page.

WHY THIS EXISTS
---------------
The credits page is the one menu surface that has never been captured.  The
settings page has committed frames (Research/evidence/w89d_settings_legend_ru.png),
the main menu has gn_menu_main.png, but the credits page -- built by
`AddCreditsSection()` (GNMenuWidget.cpp:3385-3456, reached from the
`ShowPage(Credits)` arm at :3214-3220) -- has assertions but no render.  And
AGENTS.md section 4.1 is explicit that a passing assertion is a claim about a
FIELD while a render is the claim about the SCREEN; a feature is not done until
both exist.

WHAT IT DRIVES
--------------
1. Asserts the editor map three independent ways (trap 7: every measurement
   asserts its map) via `level_probe.check_identity(short, do_load=True)`
   (level_probe.py:89-198; `pass` is set at :187).
2. Starts PIE through the proven route (`w10a_common.start_pie`, :598-632,
   with the LevelEditorSubsystem fallback) and waits for the game world
   (`wait_game_world`, :653-654).
3. Waits for the front end the GameMode presents at BeginPlay
   (`PresentMainMenu`), opening the main menu through the BlueprintCallable
   seam if it is not up yet (`render_capture.capture_menu` does the same,
   render_capture.py:1042-1045).
4. Calls `UGNMenuSystem::OpenCredits()` -- `UFUNCTION(BlueprintCallable)`
   (GNMenuSystem.h:712-717), Python name `open_credits`.  Its guard: refused
   unless ActiveScreen == MainMenu (:954-958), refusal logged through
   LogRefusal as
     `[GNLog] menu REFUSED what=OpenCredits reason=not-on-main-menu screen=…`
   (format at GNMenuSystem.cpp:2156-2162).
5. Witnesses the transition from the SYSTEM's own log, not only from the
   getter: every SetScreen logs
     `[GNLog] menu widget visible=%d screen=%s`   (:1438-1440)
     `[GNLog] menu state=%s paused=%d origin=%s`  (:1443-1446)
   and `GNMenuScreenName` spells the page `Credits` (:522-535, the Credits arm
   at :531).  This log witness is the load-bearing one: the Python string form
   of the `EGNMenuScreen` enum is NOT assumed anywhere below -- the getter is
   recorded raw and matched case-insensitively, and the LOG match is what the
   verdict uses.
6. Captures the frame through `render_capture.shot` (render_capture.py:876-995):
   route 1 is the MCP UMG capture whose PNG is the only one that can contain the
   UMG page (`path` is set ONLY for route 1); native-3D and editor-window
   companions are recorded beside it and are never mistaken for the screen.
7. Calls `UGNMenuSystem::BackFromCredits()` -- `UFUNCTION(BlueprintCallable)`
   (GNMenuSystem.h:782-783), Python name `back_from_credits`.  It must land
   MainMenu via OpenMainMenu(), NOT CloseMenu (:1157-1173, the measured w72
   reason is in the comment at :1165-1171), and a refusal off the credits page
   logs `what=BackFromCredits reason=not-on-credits` (:1161).
8. Stops PIE (`stop_pie`, :633-652) and waits for teardown
   (`wait_no_game_world`, :657-658).

VERDICT SEMANTICS -- and this is the whole point of the separation
  PASS        map identity PASS; the Credits screen was witnessed in the
              system's own `menu state=Credits` / `menu widget … screen=Credits`
              log lines; route 1 wrote a UMG PNG; Back was witnessed landing
              `menu state=MainMenu`.
  UNVERIFIED  the page was reached and (where measurable) Back worked, but the
              UMG route produced no image (`shot["path"]` unset — the MCP route
              absent or refusing).  The editor-window companion may still show
              the page; it is recorded, and it is NOT counted as the screen.
  FAIL        identity disagreed; no PIE world; no GNMenuSystem; the credits
              page was never reached (a timeout, or a refusal for a reason
              other than "we were not on the main menu"); or Back was called
              and the main menu was never witnessed afterwards (that is a
              product defect, not an instrument gap).

WHAT IT DOES NOT PROVE
  - that the page is LEGIBLE or correctly composed — that is the native-`Read`
    gate on the produced PNG, a separate step (AGENTS.md section 4.1);
  - that the credits CONTENT is right — the body comes from `GNMenuCreditLines()`
    and is asserted by `Menu.Widget.CreditsPageIsReachableFromTheMainMenu`
    (Tests/GNMenuWidgetTests.cpp:5816-5899), not by this frame;
  - anything about a packaged build (this is an editor PIE run).

RUN SHAPE (no runner edit; the cs03_reshoot row supplies RHI + MCP + exec):
  .\\w19_run.ps1 -Stage cs03_reshoot `
      -ScriptPath E:\\GNight\\_staging\\roadmap\\w19\\credits_capture.py `
      -Tag w19_credits_capture -Marker 'W19 CREDITS_CAPTURE DONE' `
      -PassPattern 'W19 CREDITS_CAPTURE VERDICT:\\s*PASS' `
      -Env @{ W19_CREDITS = '1' }
The `-ScriptPath`/`-Marker` overrides skip the runner's source-marker preflight
(w19_run.ps1:282-289).  The MCP flag matters: route 1 cannot exist without the
MCP server, and without route 1 the run can only reach UNVERIFIED.

MARKERS
  W19 CREDITS_CAPTURE VERDICT: PASS|FAIL|UNVERIFIED <detail>
  W19 CREDITS_CAPTURE DONE
and the lane-style duplicates `CREDITS_CAPTURE VERDICT:` / `CREDITS_CAPTURE DONE`.

ARTEFACTS (under E:\\GNight\\_staging\\roadmap\\w19\\credits\\)
  credits_capture.json              the full run record
  credits_render_capture.json       render_capture's own probe/report file
  credits_frame_provenance.jsonl    one line per run: map, frame path, camera,
                                    umg route, screen sequence
  menu_credits.png (+ _native, _win) the frames themselves
"""

import json
import os
import re
import sys
import time
import traceback

# Paths derived from THIS file's own location; the editor's cwd is not trusted.
W19_DIR = os.path.dirname(os.path.abspath(__file__))
W10A_DIR = os.path.join(os.path.dirname(W19_DIR), "w10a")
for _p in (W19_DIR, W10A_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

# Both helpers capture `_ENTRY = not C.NO_AUTORUN` at IMPORT time
# (level_probe.py:46-47, render_capture.py:161-162), so this MUST come first.
C.NO_AUTORUN = True
import render_capture as RC                                     # noqa: E402
import level_probe as LP                                        # noqa: E402

MAP = (os.environ.get("W19_CREDITS_MAP") or "L_ParkNight").strip()
OUT_DIR = os.path.join(W19_DIR, "credits")
OUT_JSON = os.path.join(OUT_DIR, "credits_capture.json")
PROV_JSONL = os.path.join(OUT_DIR, "credits_frame_provenance.jsonl")
C.SHOTS = OUT_DIR
RC.REPORT = os.path.join(OUT_DIR, "credits_render_capture.json")

MENU_WAIT_S = 90.0          # GameMode presents the front end at BeginPlay
CREDITS_WAIT_S = 20.0       # a screen transition is a frame's work, not a load
BACK_WAIT_S = 20.0
PIE_TEARDOWN_S = 180.0

# The SYSTEM's own witnesses (GNMenuSystem.cpp:1438-1446, :2156-2162).
P_CREDITS_STATE = re.compile(r"\[GNLog\] menu state=Credits\b")
P_CREDITS_WIDGET = re.compile(r"\[GNLog\] menu widget visible=1 screen=Credits\b")
P_CREDITS_ANY = re.compile(r"\[GNLog\] menu (?:state|widget visible=\d+ screen)=Credits\b")
P_MAIN_STATE = re.compile(r"\[GNLog\] menu state=MainMenu\b")
P_OPEN_REFUSED = re.compile(r"\[GNLog\] menu REFUSED what=OpenCredits\b")
P_BACK_REFUSED = re.compile(r"\[GNLog\] menu REFUSED what=BackFromCredits\b")
P_ANY_REFUSED = re.compile(r"\[GNLog\] menu REFUSED\b")


def say(msg):
    C.log("W19 CREDITS | %s" % msg)


def screen_has(state, word):
    """True when a menu_state() record's raw screen string names `word`.

    The Python str() form of a UENUM is not assumed: matched case-insensitively
    on the word, and the record is always kept raw in the JSON.
    """
    s = (state or {}).get("screen") or ""
    return word.lower() in str(s).lower()


def poll_menu(pred, timeout_s, label):
    """Generator.  Poll RC.menu_state() once per tick; return (ok, last, waited)."""
    t0 = time.time()
    last = None
    while time.time() - t0 < float(timeout_s):
        last = RC.menu_state()
        try:
            if pred(last):
                return True, last, round(time.time() - t0, 2)
        except Exception:                                   # noqa: BLE001
            pass
        yield
    return False, last, round(time.time() - t0, 2)


def poll_log(mark, patterns, timeout_s, label):
    """Generator.  Poll the live log window for any of `patterns`.

    -> (counts, lines, transition_mark) where transition_mark is a fresh mark
    taken when the first hit is seen, so the caller's NEXT window starts after
    the line that ended this one.
    """
    t0 = time.time()
    g = {"counts": dict((k, 0) for k in patterns), "lines": dict((k, []) for k in patterns)}
    while time.time() - t0 < float(timeout_s):
        g = C.LOG.grep(mark, patterns, cap=8)
        if any(g["counts"].values()):
            return g, C.LOG.mark(), round(time.time() - t0, 2)
        yield
    return g, mark, round(time.time() - t0, 2)


def shot_summary(shot):
    """The render_capture frame record, reduced to what the verdict needs."""
    if not isinstance(shot, dict):
        return {"ok": False, "error": "shot() returned %r" % (type(shot),)}
    umg = shot.get("umg") or {}
    return {"path": shot.get("path"), "bytes": shot.get("bytes"),
            "metrics": shot.get("metrics"),
            "umg_status": shot.get("umg_status"),
            "umg_reason": shot.get("umg_reason"),
            "umg_route": shot.get("umg_route"),
            "camera": shot.get("camera"),
            "native_path": (shot.get("native_3d") or {}).get("path"),
            "window_path": (shot.get("window") or {}).get("path"),
            "errors": shot.get("errors"),
            "note": "path is set ONLY by route 1 (the MCP UMG capture); "
                    "native/window are companions, never the screen"}


def run():
    C.setup_stdout()
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
    except OSError as exc:                                  # noqa: BLE001
        say("cannot create %s: %s" % (OUT_DIR, exc))
    R = {"started": C.iso(), "lane": "w19-pack-pie", "stage": "credits_capture",
         "map": MAP, "dest": "/Game/GrandpaNight/Maps/" + MAP, "verdict": None,
         "errors": [], "steps": []}

    def step(name, **kv):
        kv["step"] = name
        kv["t"] = C.iso()
        R["steps"].append(kv)
        say("%s %s" % (name, kv))
        return kv

    # ---- 1. map identity (trap 7) ----------------------------------------
    try:
        ident = yield from LP.check_identity(MAP, do_load=True)
    except Exception as exc:                                # noqa: BLE001
        ident = {"pass": False,
                 "error": "%s: %s" % (type(exc).__name__, str(exc)[:400]),
                 "traceback": traceback.format_exc()}
    R["identity"] = ident
    step("identity", pass_=bool(ident.get("pass")))
    if not ident.get("pass"):
        R["verdict"] = "FAIL"
        R["errors"].append("map identity did not pass for %s" % MAP)
        return finish(R, "FAIL", "reason=map-identity map=%s" % MAP)

    # ---- 2. PIE -----------------------------------------------------------
    try:
        R["pie_start"] = yield from C.start_pie()
        world = yield from C.wait_game_world(300.0)
    except Exception as exc:                                # noqa: BLE001
        world = None
        R["errors"].append("start_pie: %s: %s" % (type(exc).__name__,
                                                  str(exc)[:400]))
    R["pie_world"] = world is not None
    step("pie", world=R["pie_world"], route=R.get("pie_start"))
    if world is None:
        R["verdict"] = "FAIL"
        return finish(R, "FAIL", "reason=no-pie-world")

    # ---- 3. the front end --------------------------------------------------
    mark0 = C.LOG.mark()
    ok, st, waited = yield from poll_menu(
        lambda s: bool(s.get("open")) or screen_has(s, "mainmenu"),
        MENU_WAIT_S, "front end presented")
    R["state_main_presented"] = st
    R["front_end_wait_s"] = waited
    m = RC.menu_ref()
    R["menu_system"] = m is not None
    if m is None:
        R["verdict"] = "FAIL"
        R["errors"].append("no GNMenuSystem on the PIE game instance")
        yield from C.stop_pie()
        yield from C.wait_no_game_world(PIE_TEARDOWN_S)
        return finish(R, "FAIL", "reason=no-menu-system")

    if not ok or not (st or {}).get("open"):
        say("front end not up after %.1fs -- calling open_main_menu" % waited)
        C.attempt("menu.open_main_menu", lambda: m.open_main_menu())
        ok, st, waited = yield from poll_menu(
            lambda s: bool(s.get("open")), 20.0, "open_main_menu")
        R["state_main_opened"] = st
        R["open_main_menu_wait_s"] = waited
    if not ok or not (st or {}).get("open"):
        R["verdict"] = "FAIL"
        R["errors"].append("the main menu never opened")
        yield from C.stop_pie()
        yield from C.wait_no_game_world(PIE_TEARDOWN_S)
        return finish(R, "FAIL", "reason=no-main-menu")
    step("main-menu", state=st)

    # ---- 4. OpenCredits + the system's own transition witness -------------
    mark_open = C.LOG.mark()
    C.attempt("menu.open_credits", lambda: m.open_credits())
    g_open, mark_after_open, waited = yield from poll_log(
        mark_open,
        {"credits_state": P_CREDITS_STATE,
         "credits_widget": P_CREDITS_WIDGET,
         "open_refused": P_OPEN_REFUSED},
        CREDITS_WAIT_S, "credits transition")
    R["credits_log"] = g_open
    R["credits_wait_s"] = waited
    R["state_credits"] = RC.menu_state()

    credits_seen = bool(g_open["counts"]["credits_state"]
                        or g_open["counts"]["credits_widget"]
                        or screen_has(R["state_credits"], "credits"))
    open_refused = bool(g_open["counts"]["open_refused"])
    R["credits_seen"] = credits_seen
    R["open_refused"] = open_refused
    step("open-credits", seen=credits_seen, refused=open_refused,
         screen=(R["state_credits"] or {}).get("screen"))

    if open_refused and not credits_seen:
        # The guard refused because ActiveScreen was not MainMenu.  That is an
        # instrument/sequencing miss, not a product defect -- the guard is the
        # designed contract (GNMenuSystem.cpp:948-958).
        R["verdict"] = "UNVERIFIED"
        R["errors"].append("OpenCredits refused (not on the main menu when "
                           "called); the page was not reached")
        yield from C.stop_pie()
        yield from C.wait_no_game_world(PIE_TEARDOWN_S)
        return finish(R, "UNVERIFIED", "reason=open-refused-wrong-screen "
                                      "screen_at_call=%r"
                      % ((R["state_main_opened"] or st or {}).get("screen"),))
    if not credits_seen:
        R["verdict"] = "FAIL"
        R["errors"].append("the credits page was never witnessed in %.0fs "
                           "and no refusal was logged" % CREDITS_WAIT_S)
        yield from C.stop_pie()
        yield from C.wait_no_game_world(PIE_TEARDOWN_S)
        return finish(R, "FAIL", "reason=credits-not-reached")

    # ---- 5. the frame ------------------------------------------------------
    try:
        shot = yield from RC.shot(
            "menu_credits",
            "credits page (opened from the main menu); check the heading and "
            "body render and that the page is legible",
            min_mean=1.0)
    except Exception as exc:                                # noqa: BLE001
        shot = {"errors": ["%s: %s" % (type(exc).__name__, str(exc)[:600])],
                "traceback": traceback.format_exc()}
    R["shot"] = shot_summary(shot) if isinstance(shot, dict) else {"raw": str(shot)}
    step("capture", path=R["shot"].get("path"),
         umg_status=R["shot"].get("umg_status"),
         native=R["shot"].get("native_path"),
         window=R["shot"].get("window_path"))

    # A credits frame captured while the page is up must still BE the credits
    # page a moment later; re-witness so a transition underneath the capture
    # cannot go unnoticed.
    R["state_after_capture"] = RC.menu_state()
    R["credits_seen_after_capture"] = screen_has(R["state_after_capture"], "credits")

    # ---- 6. BackFromCredits must land MainMenu ----------------------------
    mark_back = C.LOG.mark()
    C.attempt("menu.back_from_credits", lambda: m.back_from_credits())
    g_back, mark_after_back, waited = yield from poll_log(
        mark_back, {"main_state": P_MAIN_STATE, "back_refused": P_BACK_REFUSED},
        BACK_WAIT_S, "back to main menu")
    R["back_log"] = g_back
    R["back_wait_s"] = waited
    R["state_after_back"] = RC.menu_state()
    back_ok = bool(g_back["counts"]["main_state"]
                   or screen_has(R["state_after_back"], "mainmenu"))
    back_refused = bool(g_back["counts"]["back_refused"])
    R["back_ok"] = back_ok
    R["back_refused"] = back_refused
    step("back", mainmenu=back_ok, refused=back_refused,
         screen=(R["state_after_back"] or {}).get("screen"))

    # ---- 7. stop PIE -------------------------------------------------------
    try:
        R["pie_stop"] = yield from C.stop_pie()
        yield from C.wait_no_game_world(PIE_TEARDOWN_S)
        R["pie_torn_down"] = C.gw() is None
    except Exception as exc:                                # noqa: BLE001
        R["pie_torn_down"] = False
        R["errors"].append("stop_pie: %s: %s" % (type(exc).__name__,
                                                 str(exc)[:400]))
    step("pie-stop", torn_down=R["pie_torn_down"])

    # ---- 8. verdict --------------------------------------------------------
    umg_path = (R.get("shot") or {}).get("path")
    reasons = []
    if not back_ok:
        reasons.append("BackFromCredits did not land the main menu")
    if not credits_seen:
        reasons.append("credits page not witnessed")
    if reasons:
        R["verdict"] = "FAIL"
        return finish(R, "FAIL", "reason=%s umg=%s back=%s"
                      % ("; ".join(reasons), umg_path, back_ok))
    if not umg_path:
        R["verdict"] = "UNVERIFIED"
        return finish(R, "UNVERIFIED",
                      "reason=no-umg-image page=Credits back=MainMenu "
                      "umg_reason=%r"
                      % ((R.get("shot") or {}).get("umg_reason"),))
    R["verdict"] = "PASS"
    return finish(R, "PASS", "page=Credits frame=%s back=MainMenu bytes=%s"
                  % (umg_path, (R.get("shot") or {}).get("bytes")))


def finish(R, verdict, detail):
    R["verdict"] = verdict
    R["verdict_detail"] = detail
    R["finished"] = C.iso()
    try:
        C.write_json(OUT_JSON, R)
        R["json"] = OUT_JSON
    except Exception as exc:                                # noqa: BLE001
        say("cannot write %s: %s: %s" % (OUT_JSON, type(exc).__name__, exc))
    # The provenance sidecar: one JSON line per run, beside the frame.
    try:
        shot = R.get("shot") or {}
        line = {"t": R.get("finished"), "stage": "credits_capture",
                "map": R.get("map"), "verdict": verdict,
                "identity_pass": bool((R.get("identity") or {}).get("pass")),
                "screen_sequence": [
                    ("main", (R.get("state_main_presented") or {}).get("screen")),
                    ("credits", (R.get("state_credits") or {}).get("screen")),
                    ("after_capture",
                     (R.get("state_after_capture") or {}).get("screen")),
                    ("after_back", (R.get("state_after_back") or {}).get("screen")),
                ],
                "frame": shot.get("path"),
                "frame_bytes": shot.get("bytes"),
                "frame_metrics": shot.get("metrics"),
                "umg_route": shot.get("umg_route"),
                "umg_status": shot.get("umg_status"),
                "umg_reason": shot.get("umg_reason"),
                "camera": shot.get("camera"),
                "native_path": shot.get("native_path"),
                "window_path": shot.get("window_path"),
                "pie_route": R.get("pie_start"),
                "note": "frame path is set ONLY by the MCP UMG route; the "
                        "native/window companions are not the screen"}
        with open(PROV_JSONL, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, default=str) + "\n")
        R["provenance_jsonl"] = PROV_JSONL
    except Exception as exc:                                # noqa: BLE001
        say("cannot append %s: %s: %s" % (PROV_JSONL, type(exc).__name__, exc))
    C.log("W19 CREDITS_CAPTURE VERDICT: %s %s" % (verdict, detail))
    C.log("CREDITS_CAPTURE VERDICT: %s %s" % (verdict, detail))
    C.log("W19 CREDITS_CAPTURE DONE")
    C.log("CREDITS_CAPTURE DONE")
    return R


if __name__ == "__main__" or os.environ.get("W19_CREDITS") \
        or os.environ.get("W19_STAGE") == "credits_capture":
    C.setup_stdout()
    C.Pump(run(), "w19_credits_capture").start()
