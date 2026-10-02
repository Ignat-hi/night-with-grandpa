# Capture outcome #6's missing evidence: a subtitle VISIBLE WHILE the voice line is playing.
#
# ALREADY PROVEN: 44 WAVs on disk and imported, manifest loads, lines play (logged `voice play`).
# NEVER CAPTURED: a frame with the subtitle on screen AT THE MOMENT the audio is running.
# The objective lists "subtitles-while-voice screenshot" as required evidence.
#
# FOUR SYMBOLS THAT COST RUNS, all now measured on THIS build rather than assumed:
#   unreal.EGNVoiceLineId                      -> actually unreal.GNVoiceLineId   (UE drops the E)
#   EditorPythonScripting.keep_python_script_alive -> actually .set_keep_python_script_alive
#   -ExecCmds=gn.night.autoplay + MCP StartPIE  -> reported "PIE started" and PIE never began
#   (and: `[System.IO.File]::WriteAllText` with a `.Replace()` that matches nothing writes the
#    ORIGINAL STRING BACK UNCHANGED and raises nothing - a silent no-op edit that looks applied)
#
# THE ASSERTION THAT MAKES THIS EVIDENCE RATHER THAN A PICTURE:
# the frame is accepted only if, at the instant of capture, the live voice subsystem reported
#     is_playing()          == True
#     get_active_subtitle() != ""
# and the subtitle text is non-trivial. A screenshot of a subtitle with the audio already
# finished would satisfy every visual check and prove nothing about synchronisation, which is
# the actual requirement.

import unreal
import os
import shutil
import json
import time

OUT_DIR = r"E:\GNight\Research\evidence"
SHOT_DIR = r"E:\GNight\Saved\Screenshots"
TAG = "subtitles_while_voice"
SETTLE_TICKS = 5
GRACE_TICKS_BEFORE_STARTING_PIE = 30

_s = {"phase": "boot", "pumps": 0, "wait": 0, "note": "", "frames": [],
      "line": None, "shoot_after": 0.0}


def out(m):
    unreal.log("[GNLog] %s" % m)


def pie_game_instance():
    """The PIE world's GameInstance - the only place a LIVE GNVoiceSubsystem exists."""
    try:
        es = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    except Exception as exc:
        return None, "editor subsystem: %s" % exc
    gw = None
    for getter in ("get_game_world",):
        try:
            gw = getattr(es, getter)()
        except Exception:
            gw = None
    if gw is None:
        return None, "no PIE world yet"
    # `World.get_game_instance()` DOES NOT EXIST on this build - it raises
    #   AttributeError: 'World' object has no attribute 'get_game_instance'.
    # GameplayStatics is the route that works; the direct property is a fallback.
    gi = None
    try:
        gi = unreal.GameplayStatics.get_game_instance(gw)
        out("  game instance via GameplayStatics")
    except Exception as exc:
        out("  GameplayStatics.get_game_instance failed: %s" % exc)
    if gi is None:
        for attr in ("owning_game_instance", "game_instance"):
            try:
                gi = getattr(gw, attr)
                if gi is not None:
                    out("  game instance via World.%s" % attr)
                    break
            except Exception:
                pass
    if gi is None:
        return None, "PIE world found but no GameInstance reachable"
    return gi, "ok"


def start_pie():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    cands = [m for m in dir(les) if "play" in m.lower()]
    out("  LevelEditorSubsystem play members: %s" % cands)
    for name in ("editor_play_simulate", "editor_play_in_viewport", "editor_request_begin_play"):
        fn = getattr(les, name, None)
        if fn is None:
            continue
        try:
            fn()
            out("  called %s()" % name)
            return name
        except Exception as exc:
            out("  %s() failed: %s" % (name, exc))
    return None


def new_pngs(after):
    found = []
    if not os.path.isdir(SHOT_DIR):
        return found
    for base, _d, files in os.walk(SHOT_DIR):
        for fn in files:
            if fn.lower().endswith(".png"):
                p = os.path.join(base, fn)
                try:
                    t = os.path.getmtime(p)
                except OSError:
                    continue
                if t > after:
                    found.append((p, t))
    found.sort(key=lambda x: x[1])
    return found


def finish():
    payload = {
        "line_id": _s.get("line"),
        "is_playing_at_capture": _s.get("assert_playing"),
        "subtitle_text_at_capture": _s.get("assert_text"),
        "subtitle_fade": _s.get("assert_fade"),
        "frames": _s.get("frames", []),
        "pumps": _s.get("pumps"),
        "pie_started_by": _s.get("pie_by"),
        "note": _s.get("note", ""),
    }
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(os.path.join(OUT_DIR, "%s.json" % TAG), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except Exception as exc:
        out("json write failed: %s" % exc)
    out("==== %s ====" % TAG)
    for k in ("line_id", "is_playing_at_capture", "subtitle_text_at_capture",
              "subtitle_fade", "pie_started_by", "note"):
        out("  %-26s %s" % (k, payload[k]))
    for fr in payload["frames"]:
        out("  frame                   %s (%d B)" % (fr["dst"], fr["bytes"]))
    out("SUBTITLE CAPTURE DONE")
    _s["phase"] = "finished"


def step():
    ph = _s["phase"]

    if ph == "boot":
        _s["phase"] = "wait_pie"
        return

    if ph == "wait_pie":
        gi, why = pie_game_instance()
        if gi is None:
            _s["note"] = why
            if _s["wait"] == GRACE_TICKS_BEFORE_STARTING_PIE:
                _s["pie_by"] = start_pie()
                out("  wait note at start: %s" % why)
            if _s["wait"] % 60 == 0:
                out("  waiting for PIE: %s (wait=%d)" % (why, _s["wait"]))
            _s["wait"] += 1
            if _s["wait"] > 600:
                _s["note"] = "PIE never produced a game world: %s" % why
                _s["phase"] = "finish"
            return
    # `GameInstance.get_subsystem()` is a C++ template and is NOT exposed to Python:
    #   AttributeError: 'GameInstance' object has no attribute 'get_subsystem'.
    # SubsystemBlueprintLibrary is the route that works.
    sub = None
    try:
        sub = unreal.SubsystemBlueprintLibrary.get_game_instance_subsystem(
            gi, unreal.GNVoiceSubsystem)
        out("  subsystem via SubsystemBlueprintLibrary")
    except Exception as exc:
        out("  SubsystemBlueprintLibrary failed: %s" % exc)
    if sub is None:
        try:
            sub = gi.get_editor_property("voice_subsystem")
            out("  subsystem via a voice_subsystem property")
        except Exception:
            pass
    if sub is None:
        _s["note"] = "no route to a GNVoiceSubsystem on the PIE GameInstance"
        _s["phase"] = "finish"
        return
        if sub is None:
            _s["note"] = "no GNVoiceSubsystem on the PIE GameInstance"
            _s["phase"] = "finish"
            return
        try:
            ok = sub.load_voice_manifest()
            out("  load_voice_manifest -> %s" % ok)
        except Exception as exc:
            out("  load_voice_manifest raised (may be lazy): %s" % exc)
        _s["sub"] = sub
        _s["line"] = "GRANDPA01"
        try:
            ok = sub.play_voice_line(getattr(unreal.GNVoiceLineId, _s["line"]))
            out("  play_voice_line(%s) -> %s" % (_s["line"], ok))
        except Exception as exc:
            _s["note"] = "play_voice_line: %s" % exc
            _s["phase"] = "finish"
            return
        _s["phase"] = "settle"
        _s["settle"] = 0
        _s["t0"] = time.time()
        return

    if ph == "settle":
        sub = _s["sub"]
        try:
            playing = sub.is_playing()
            text = sub.get_active_subtitle().to_string()
            fade = sub.get_subtitle_fade()
        except Exception as exc:
            _s["note"] = "query: %s" % exc
            _s["phase"] = "finish"
            return
        if _s["settle"] % 20 == 0:
            out("  settle: is_playing=%s fade=%.3f text=%r" % (playing, fade, text[:60]))
        if playing and text.strip():
            _s["settle"] += 1
            if _s["settle"] < SETTLE_TICKS:
                return
            _s["assert_playing"] = playing
            _s["assert_text"] = text
            _s["assert_fade"] = fade
            _s["phase"] = "shoot"
            _s["shoot_after"] = time.time() - 1.0
            try:
                unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, TAG)
                out("  take_high_res_screenshot issued")
            except Exception as exc:
                _s["note"] = "screenshot: %s" % exc
                _s["phase"] = "finish"
            return
        if time.time() - _s["t0"] > 20.0:
            _s["note"] = ("never reached playing + non-empty subtitle: "
                          "is_playing=%s text=%r" % (playing, text))
            _s["phase"] = "finish"
        return

    if ph == "shoot":
        shots = new_pngs(_s["shoot_after"])
        if not shots:
            if time.time() - _s["shoot_after"] > 20.0:
                _s["note"] = "no PNG appeared under %s" % SHOT_DIR
                _s["phase"] = "finish"
            return
        src, _t = shots[-1]
        try:
            os.makedirs(OUT_DIR, exist_ok=True)
            dst = os.path.join(OUT_DIR, "%s.png" % TAG)
            shutil.copy2(src, dst)
            _s["frames"].append({"src": src, "dst": dst, "bytes": os.path.getsize(dst)})
            out("  captured -> %s" % dst)
        except Exception as exc:
            _s["note"] = "copy: %s" % exc
        _s["phase"] = "finish"
        return

    if ph == "finish":
        finish()


def _pump(_dt):
    _s["pumps"] += 1
    if _s["pumps"] <= 3:
        out("  pump #%d fired dt=%.4f phase=%s" % (_s["pumps"], _dt, _s["phase"]))
    if _s["phase"] != "finished":
        step()


def boot():
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
        out("  keep-alive armed")
    except Exception as exc:
        out("  keep-alive FAILED: %s" % exc)
    out("=== subtitle capture boot ===")
    out("  register_slate_post_tick_callback exists: %s"
        % hasattr(unreal, "register_slate_post_tick_callback"))
    out("  take_high_res_screenshot exists: %s"
        % bool(getattr(unreal.AutomationLibrary, "take_high_res_screenshot", None)))
    try:
        unreal.load_asset("/Game/GrandpaNight/Maps/L_ParkNight")
        out("  level asset loaded")
    except Exception as exc:
        out("  level load: %s" % exc)
    names = [n for n in dir(unreal.GNVoiceLineId) if not n.startswith("_")]
    out("  enum has GRANDPA01: %s  (total %d)" % ("GRANDPA01" in names, len(names)))
    _s["phase"] = "wait_pie"
    try:
        _s["handle"] = unreal.register_slate_post_tick_callback(_pump)
        out("  registered handle=%r - the pump must now run each editor tick" % (_s["handle"],))
    except Exception as exc:
        out("  REGISTRATION FAILED: %s: %s" % (type(exc).__name__, exc))
        _s["phase"] = "finished"


boot()
