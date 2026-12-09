"""
w18_e2_frames.py -- editor wave 2, item E2: HUD + menu + loading render gates.

WHAT THIS IS
------------
The wave-2 brief's Item 3: the cheap render gates, run BEFORE any Content write
so the gate tree equals the certified tree.  It captures, with the project's
existing capture contract:

  menu_main            main menu, three rows
  menu_settings_top    settings page at scroll offset 0
  menu_settings_bottom settings scrolled to the end -- Back must be visible
  menu_controls        the w89 controls legend block (it sits directly above
                       Back, so the bottom frame is its frame; recorded as its
                       own entry pointing at the same PNG plus its own gate)
  loading_screen       synthetic GNLoadingScreen with the 0..100% tick strip
  hud_base             live night HUD, torch held (battery lit), no chase
  hud_crouch           live night HUD during the driver's crouch beat
  hud_chase            live night HUD during CHASE_1 (stamina bar visible)
  hud_listen           live night HUD during the listen beat (vignette)

WHY IT EXTENDS render_capture.py INSTEAD OF REIMPLEMENTING IT
-------------------------------------------------------------
_staging/roadmap/w10a/render_capture.py already implements the three capture
routes, the six-key annotations contract, the UMG_CAPTURE_UNVERIFIED marker,
the scroller-found/at-end proof, and the Back-destination assert -- all
measured on this 5.9 build on 2026-12-08.  Importing it (with C.NO_AUTORUN set
first, line 168 of that file) reuses the code that ran, instead of a copy that
did not.

STATE DRIVING: gn.night.verbdriver, NOT direct pawn calls
----------------------------------------------------------
AGNCharacter exposes the verbs' READS (IsFlashlightOn, IsListening, IsPeeking,
GetBatteryBand, GetStaminaNormalized -- GNCharacter.h:267-388) but its verb
WRITES are deliberately not UFUNCTIONs (GNCharacter.h:589).  The project's own
driver is the console command `gn.night.verbdriver` (GNVerbDriver.cpp:1765):
it spawns AGNVerbDriver, presses the real verbs on the real pawn, and logs one
`verbdriver beat=` line per press (GNVerbDriver.cpp:1146-1160).  Its default
script (GNVerbDriver.cpp:248-303) is timed against the shipped 80 s/hour night:
torch 10..115, crouch 12..20, peek 25..27, sprint 82..98 INSIDE CHASE_1
(80..100), listen 120..124.

So every HUD frame is captured ON ITS OWN LOG LINE, never at a remembered
timestamp:

  hud_base    after `verbdriver beat=... label=torch-drain`   (torch ON)
  hud_crouch  after `verbdriver beat=... label=crouch`
  hud_chase   after the GameMode's own `chase start` line
  hud_listen  after `verbdriver beat=... label=listen`

Each frame records the triggering log line AND the pawn's read-back state, so a
frame whose state did not take is visible in the JSON rather than assumed.

VERIFIED API (all from existing project scripts; no guessed names)
------------------------------------------------------------------
  execute_console_command(world, cmd)   render_capture.py:808
  GameplayStatics.get_player_pawn(world, 0)   w10a_common.start_pie path
  C.start_pie / stop_pie / wait_game_world / LOG.since   w10a_common.py
  LP.check_identity(short, do_load=True)   level_probe.py:89
  gn.night.autoplay                     GNMenuSystem.cpp:3433
  gn.night.verbdriver                   GNVerbDriver.cpp:1765

UNVERIFIED HERE
---------------
  * Whether `gn.night.autoplay` issued from PYTHON (not -ExecCmds) dismisses
    the front end the same way.  It is a console command object with a core
    ticker bootstrap, so it should; if the night does not start, every HUD
    frame records `no chase start line` and the verdict is UNVERIFIED.
  * Whether the UMG route answers on this build at all.  render_capture probes
    it once and records the exact error; this script never claims a HUD render
    from a native 3D frame.

VERDICT -- every claim the brief asks for, and nothing weaker
--------------------------------------------------------------
  W18 E2 VERDICT: PASS        all four front-end screens carry a UMG/window image
                              (menu_main, settings_top, settings_bottom, loading),
                              the settings bottom is PROVEN scrolled (scroller_found
                              AND at_end), AND >= 3 of the 4 HUD frames carry one.
                              `menu_controls` is NOT counted as a frame: it points at
                              the settings-bottom PNG, so counting it would let a
                              missing capture pass twice.
  W18 E2 VERDICT: UNVERIFIED  anything short of that, including a bottom frame with
                              no scroller proof
  W18 E2 VERDICT: FAIL        PIE never started, or the identity assert failed
"""

import os
import re
import sys
import time
import traceback

W18_DIR = r"E:\GNight\_staging\roadmap\w18"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"

if "--dry" in sys.argv:
    print("w18_e2_frames.py --dry (plan only; no unreal import)")
    print("  imports   : w10a_common + render_capture from %s" % W10A_DIR)
    print("  frames    : menu_main, menu_settings_top/bottom, menu_controls,")
    print("              loading_screen, hud_base, hud_crouch, hud_chase, hud_listen")
    print("  driver    : console 'gn.night.autoplay' then 'gn.night.verbdriver'")
    print("  triggers  : the log lines named in the module docstring")
    print("  outputs   : %s\\w18_e2_frames.json + E:\\GNight\\_staging\\shots\\w18\\*.png"
          % W18_DIR)
    raise SystemExit(0)

for p in (W18_DIR, W10A_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

C.NO_AUTORUN = True                 # render_capture.py:168 -- must precede the import
import render_capture as RC                                     # noqa: E402
import level_probe as LP                                        # noqa: E402

OUT_JSON = os.path.join(W18_DIR, "w18_e2_frames.json")
SHOT_DIR = r"E:\GNight\_staging\shots\w18"
C.SHOTS = SHOT_DIR
RC.REPORT = os.path.join(W18_DIR, "w18_e2_render_capture.json")


def say(msg=""):
    C.log("W18 E2 | " + str(msg))


def umg_path(shot):
    """The first image path a frame carries, and which route produced it."""
    if not isinstance(shot, dict):
        return None, None
    for key, label in (("path", "umg"), ("window", "window")):
        v = shot.get(key)
        if isinstance(v, dict):
            p = v.get("path")
            if isinstance(p, str) and p.lower().endswith(".png"):
                return p, label
        elif isinstance(v, str) and v.lower().endswith(".png"):
            return v, label
    return None, None


def pawn_state():
    w = C.gw()
    if w is None:
        return {"ok": False, "error": "no PIE game world"}
    pawn = C.attempt("pawn", lambda: unreal.GameplayStatics.get_player_pawn(w, 0))
    if pawn is None:
        return {"ok": False, "error": "no player pawn"}
    st = {"ok": True,
          "flashlight_on": C.attempt("flashlight", lambda: pawn.is_flashlight_on()),
          "battery": C.attempt("battery", lambda: pawn.get_flashlight_battery_normalized()),
          "battery_band": str(C.attempt("band", lambda: pawn.get_battery_band())),
          "listening": C.attempt("listening", lambda: pawn.is_listening()),
          "peeking": C.attempt("peeking", lambda: pawn.is_peeking()),
          "stamina": C.attempt("stamina", lambda: pawn.get_stamina_normalized()),
          "chase_active": C.attempt("chase", lambda: pawn.is_chase_active())}
    crouch = C.attempt("crouch1", lambda: pawn.is_crouched, "absent")
    if crouch == "absent":
        crouch = C.attempt("crouch2", lambda: pawn.get_editor_property("is_crouched"), None)
    st["crouched"] = crouch
    return st


def wait_line(pattern, timeout, label, mark_holder):
    """Generator. Wait for a regex in the live log; returns (line, mark)."""
    rx = re.compile(pattern)
    t0 = time.time()
    mark = mark_holder[0]
    while time.time() - t0 < timeout:
        text, end, _skip = C.LOG.read_from(mark)
        mark = end
        mark_holder[0] = mark
        if text:
            m = rx.search(text)
            if m:
                line = m.group(0).strip()
                say("saw %s: %s" % (label, line[:200]))
                return line, mark
        yield from C.wait(0.5)
    say("TIMEOUT waiting for %s (%s) after %ss" % (label, pattern, int(timeout)))
    return None, mark


def capture(tag, note, trigger=None):
    """Generator. One HUD frame + its read-back state + the line that triggered it."""
    R = {"tag": tag, "note": note, "trigger_line": trigger, "state": pawn_state()}
    try:
        shot = yield from RC.capture_hud(tag)
        R["shot"] = shot.get("shot")
        R["hires"] = shot.get("hires")
    except Exception as exc:                                    # noqa: BLE001
        R["error"] = "%s: %s" % (type(exc).__name__, exc)
        R["traceback"] = traceback.format_exc()
    p, route = umg_path(R.get("shot"))
    R["umg_path"] = p
    R["umg_route"] = route
    say("frame %-12s umg=%s state=%s" % (tag, p, R.get("state")))
    return R


def run():
    C.setup_stdout()
    C.ensure_dirs()
    try:
        os.makedirs(SHOT_DIR, exist_ok=True)
    except OSError:
        pass
    R = {"started": C.iso(), "frames": {}, "order": [
        "menu_main", "menu_settings", "menu_controls", "loading_screen",
        "hud_base", "hud_crouch", "hud_chase", "hud_listen"]}

    # ---- map identity: the park, three ways ----
    ident = yield from LP.check_identity("L_ParkNight", do_load=True)
    R["identity"] = ident
    if not ident.get("pass"):
        R["error"] = "park identity did not pass; refusing to start PIE"
        C.write_json(OUT_JSON, R)
        say(R["error"])
        C.log("W18 E2 VERDICT: FAIL")
        C.log("W18 E2 DONE")
        return R

    # ---- PIE ----
    R["pie_route"] = yield from C.start_pie()
    yield from C.wait_game_world(300.0)
    yield from C.wait(3.0)
    if C.gw() is None:
        R["error"] = "no game world after start_pie"
        C.write_json(OUT_JSON, R)
        say(R["error"])
        C.log("W18 E2 VERDICT: FAIL")
        C.log("W18 E2 DONE")
        return R

    # ---- the three front-end screens (render_capture's own functions) ----
    for name, fn in (("menu_main", RC.capture_menu),
                     ("menu_settings", RC.capture_settings),
                     ("loading_screen", RC.capture_loading)):
        try:
            R["frames"][name] = yield from fn()
        except Exception as exc:                                # noqa: BLE001
            R["frames"][name] = {"error": "%s: %s" % (type(exc).__name__, exc),
                                 "traceback": traceback.format_exc()}
            say("%s EXCEPTION %s: %s" % (name, type(exc).__name__, str(exc)[:300]))

    # The controls legend is a SECTION of the settings page, directly above
    # Back (w89 receipt): the bottom frame is its frame.  Recorded separately so
    # the legend gets its own gate entry instead of riding on settings_bottom.
    bot = ((R["frames"].get("menu_settings") or {}).get("shot_bottom") or {})
    bp, broute = umg_path(bot)
    R["frames"]["menu_controls"] = {
        "tag": "menu_controls", "same_frame_as": "menu_settings_bottom",
        "umg_path": bp, "umg_route": broute,
        "scroller_found": (R["frames"].get("menu_settings") or {}).get("scroller_found"),
        "at_end": (R["frames"].get("menu_settings") or {}).get("at_end"),
        "note": "controls legend block + Back row; proof requires scroller_found "
                "and at_end from the settings capture",
    }

    # ---- start the night and arm the verb driver ----
    world = C.gw()
    C.attempt("autoplay", lambda: unreal.SystemLibrary.execute_console_command(world, "gn.night.autoplay"))
    say("issued gn.night.autoplay")
    yield from C.wait(2.0)
    C.attempt("verbdriver", lambda: unreal.SystemLibrary.execute_console_command(world, "gn.night.verbdriver"))
    say("issued gn.night.verbdriver")
    R["driver_issued_at"] = C.iso()
    mark_holder = [C.LOG.mark()]

    # ---- hud_base: the torch hold (t=10..115 of the driver's script) ----
    # `verb=[\w-]+`, NOT `verb=\w+`: the torch beat logs `verb=hold-flashlight`,
    # and `\w` stops at the hyphen.  The 2026-12-09 run timed out on this line
    # while it was already in the log, and every later wait inherited the hole.
    line, _ = yield from wait_line(r"verbdriver beat=\d+ verb=[\w-]+ label=torch-drain[^\n]*",
                                   180.0, "torch-drain beat", mark_holder)
    yield from C.wait(1.0)
    R["frames"]["hud_base"] = yield from capture(
        "hud_base", "night HUD, torch held (battery lit), no chase", line)

    # ---- hud_crouch: the crouch beat (t=12..20; an 8 s window, no extra sleep) ----
    line, _ = yield from wait_line(r"verbdriver beat=\d+ verb=[\w-]+ label=crouch[^\n]*",
                                   120.0, "crouch beat", mark_holder)
    R["frames"]["hud_crouch"] = yield from capture(
        "hud_crouch", "night HUD during the crouch beat (crouch indicator)", line)

    # ---- hud_chase: the GameMode's own chase start, then the sprint beat ----
    line, _ = yield from wait_line(r"chase start[^\n]*", 300.0, "chase start", mark_holder)
    if line is None:
        # A missed chase line is a datum, not a reason to invent a timestamp.
        line, _ = yield from wait_line(r"verbdriver beat=\d+ verb=[\w-]+ label=chase1-sprint[^\n]*",
                                       60.0, "chase1-sprint beat", mark_holder)
    yield from C.wait(1.0)
    R["frames"]["hud_chase"] = yield from capture(
        "hud_chase", "night HUD during CHASE_1 (stamina bar visible)", line)

    # ---- hud_listen: the listen beat (t=120..124; it forces the torch off) ----
    # The hold is 4 s, so the capture starts on the line with no added sleep.
    line, _ = yield from wait_line(r"verbdriver beat=\d+ verb=[\w-]+ label=listen[^\n]*",
                                   240.0, "listen beat", mark_holder)
    R["frames"]["hud_listen"] = yield from capture(
        "hud_listen", "night HUD during the listen beat (vignette)", line)

    # ---- close the night ----
    try:
        R["pie_stop"] = yield from C.stop_pie()
        yield from C.wait_no_game_world(180.0)
    except Exception as exc:                                    # noqa: BLE001
        R["pie_stop"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    R["probe"] = RC.probe_summary()
    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)

    # ---- verdict: the exact claims the brief asks for ----
    # menu_controls is excluded on purpose: it is the settings-bottom PNG under a
    # second name, so counting it would make one capture satisfy two gates.
    frames = R["frames"]
    st = frames.get("menu_settings") or {}
    front = [
        ("menu_main", umg_path((frames.get("menu_main") or {}).get("shot"))[0]),
        ("menu_settings_top", umg_path(st.get("shot_top"))[0]),
        ("menu_settings_bottom", umg_path(st.get("shot_bottom"))[0]),
        ("loading_screen", umg_path((frames.get("loading_screen") or {}).get("shot"))[0]),
    ]
    hud = [(n, (frames.get(n) or {}).get("umg_path"))
           for n in ("hud_base", "hud_crouch", "hud_chase", "hud_listen")]
    scroller_ok = bool(st.get("scroller_found")) and bool(st.get("at_end"))
    R["umg_frame_check"] = dict((n, bool(p)) for n, p in front + hud)
    R["settings_scroll_proven"] = scroller_ok
    front_ok = sum(1 for _n, p in front if p)
    hud_ok = sum(1 for _n, p in hud if p)
    C.write_json(OUT_JSON, R)
    say("UMG front-end=%d/4 (scroll_proof=%s) hud=%d/4"
        % (front_ok, scroller_ok, hud_ok))
    for name, path in front + hud:
        say("  frame %-22s %s" % (name, path))
    verdict = "PASS" if (front_ok == 4 and scroller_ok and hud_ok >= 3) else "UNVERIFIED"
    C.log("W18 E2 VERDICT: %s" % verdict)
    C.log("W18 E2 DONE")
    return R


if __name__ == "__main__" or os.environ.get("W18_E2"):
    C.Pump(run(), "w18_e2").start()
