"""Subtitle capture, take two: BURST + SETTLE.

Take one shot the instant the subtitle appeared and got a black frame - the exposure artefact
documented in Research/CAPTURE_EXPOSURE_ARTIFACT.md, where a capture renders roughly one frame and
auto-exposure is TEMPORAL, so the first frames carry the PREVIOUS adaptation state. The project's
own capture scripts already encode the cure: SETTLE_FRAMES captures, keep the LAST.

So: on SUBTITLE UP, shoot a BURST every few ticks, re-asserting the subtitle is still non-empty
before each one, and save every frame. The eye then picks the settled one, and the log records the
subtitle text that was live for each shot so a frame can never be read without its caption.
"""
import unreal
import os
import shutil
import json
import time

OUT_DIR = r"E:\GNight\Research\evidence"
SHOT_DIR = r"E:\GNight\Saved\Screenshots"
TAG = "subtitles_while_voice"
GRACE_TICKS = 30
WARMUP_TICKS = 300      # ~40 s of pumping BEFORE hunting: exposure must converge first
TIMEOUT_S = 900.0
BURST = 4            # frames in the burst
BURST_EVERY = 4      # ticks between frames, with _s["settle"] reset each shot

_s = {"phase": "boot", "pumps": 0, "wait": 0, "note": "", "frames": [], "seen": []}


def out(m):
    unreal.log("[GNLog] %s" % m)


def pie_world():
    try:
        es = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        return es.get_game_world()
    except Exception as exc:
        _s["note"] = "editor subsystem: %s" % exc
        return None


def current_subtitle(world):
    """UGNUIStatics.h:194. NOT gated on IsPlaying(); see that header at :172-182.

    UE 5.8 exposes no string method on FText to Python. Calling one raised an
    AttributeError which the surrounding except turned into a bare 'no subtitle', so
    three runs reported a timeout while the engine was playing voice lines in every
    one of them. str() is the correct conversion on this build.
    """
    try:
        raw = unreal.GNUIStatics.get_current_subtitle_text(world)
    except Exception as exc:
        _s["note"] = "get_current_subtitle_text raised: %s" % exc
        return None
    try:
        return str(raw)
    except Exception as exc:
        _s["note"] = "FText conversion failed: %s" % exc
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
        "gate": "GNUIStatics.GetCurrentSubtitleText non-empty BEFORE each shot",
        "gate_note": ("IsPlaying() is deliberately NOT the gate; UGNUIStatics.h:172-182 says it is "
                      "false exactly when a subtitle matters, because a cutscene plays the sound "
                      "on a different component. The audio side of the claim is the engine's own "
                      "`voice play ... played=1` line in the same log."),
        "exposure_rule": ("BURST of %d frames every %d ticks, keep the LAST: a single frame carries "
                          "the previous adaptation state (Research/CAPTURE_EXPOSURE_ARTIFACT.md)."
                          % (BURST, BURST_EVERY)),
        "distinct_subtitles_seen": _s.get("seen", [])[:12],
        "frames": _s.get("frames", []),
        "pumps": _s.get("pumps"),
        "note": _s.get("note", ""),
    }
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(os.path.join(OUT_DIR, "%s.json" % TAG), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except Exception as exc:
        out("json write failed: %s" % exc)
    out("==== %s ====" % TAG)
    out("  distinct_subtitles_seen  %s" % payload["distinct_subtitles_seen"])
    out("  frames                    %s" % len(payload["frames"]))
    for fr in payload["frames"]:
        out("    frame %-2d %9d B  subtitle=%r" % (fr["i"], fr["bytes"], fr["subtitle"]))
    out("  note                      %s" % payload["note"])
    out("SUBTITLE CAPTURE DONE")
    _s["phase"] = "finished"


def step():
    ph = _s["phase"]

    if ph == "boot":
        _s["phase"] = "wait_pie"
        _s["t0"] = time.time()
        return

    if ph == "wait_pie":
        w = pie_world()
        if w is None:
            if _s["wait"] == GRACE_TICKS:
                try:
                    unreal.get_editor_subsystem(
                        unreal.LevelEditorSubsystem).editor_play_simulate()
                    out("  editor_play_simulate() issued")
                except Exception as exc:
                    out("  editor_play_simulate failed: %s" % exc)
            _s["wait"] += 1
            if _s["wait"] > 1200 or time.time() - _s["t0"] > TIMEOUT_S:
                _s["note"] = "no PIE world appeared"
                _s["phase"] = "finish"
            return
        _s["phase"] = "warmup"
        _s["t0"] = time.time()
        _s["warm"] = 0
        out("  PIE world present; warming %d ticks for exposure" % WARMUP_TICKS)
        return

    if ph == "warmup":
        if pie_world() is None:
            _s["phase"] = "finish"
            _s["note"] = "PIE world vanished during warmup"
            return
        _s["warm"] += 1
        if _s["warm"] % 600 == 0:
            out("  warmup %d/%d ticks" % (_s["warm"], WARMUP_TICKS))
        if _s["warm"] < WARMUP_TICKS:
            return
        out("  warmup done, hunting")
        _s["phase"] = "hunt"
        _s["t0"] = time.time()
        return

    if ph == "hunt":
        w = pie_world()
        if w is None:
            _s["phase"] = "finish"
            _s["note"] = "PIE world vanished"
            return
        txt = current_subtitle(w)
        if txt and txt.strip():
            if txt not in _s["seen"]:
                _s["seen"].append(txt)
                out("  SUBTITLE UP: %r" % txt)
            _s["phase"] = "burst"
            _s["shot"] = 0
            _s["sub"] = txt
            # Shoot the FIRST frame on this very tick. A voice line can be 0.87 s long and the
            # pump runs at ~59 ticks/s, so waiting BURST_EVERY ticks before frame 1 loses the
            # window entirely. Frames 2..N are the settle ramp that cures the exposure artefact.
            _s["settle"] = BURST_EVERY
            return
        if _s["pumps"] % 240 == 0:
            out("  no subtitle yet (pumps=%d)" % _s["pumps"])
        if time.time() - _s["t0"] > TIMEOUT_S:
            _s["note"] = "timeout with no subtitle"
            _s["phase"] = "finish"
        return

    if ph == "burst":
        w = pie_world()
        if w is None:
            _s["phase"] = "finish"
            _s["note"] = "PIE world vanished mid-burst"
            return
        _s["settle"] += 1
        if _s["settle"] < BURST_EVERY:
            return
        # RE-ASSERT before every shot: a frame with no subtitle proves nothing
        txt = current_subtitle(w)
        if not txt or not txt.strip():
            _s["note"] = "subtitle went empty at burst frame %d" % _s["shot"]
            _s["phase"] = "finish"
            return
        _s["shot"] += 1
        _s["settle"] = 0          # RESET, or every subsequent shot fires on the next tick
        _s["after"] = time.time() - 1.0
        try:
            unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, "%s_b%d" % (TAG, _s["shot"]))
            _s["phase"] = "collect"
            _s["waiting_for"] = _s["shot"]
            out("  burst shot %d/%d (subtitle=%r)" % (_s["shot"], BURST, txt))
        except Exception as exc:
            _s["note"] = "screenshot: %s" % exc
            _s["phase"] = "finish"
        return

    if ph == "collect":
        shots = new_pngs(_s.get("after", 0.0))
        if shots:
            src, _t = shots[-1]
            i = _s.get("waiting_for", len(_s["frames"]) + 1)
            try:
                os.makedirs(OUT_DIR, exist_ok=True)
                dst = os.path.join(OUT_DIR, "%s_b%d.png" % (TAG, i))
                shutil.copy2(src, dst)
                _s["frames"].append({"i": i, "src": src, "dst": dst,
                                     "bytes": os.path.getsize(dst),
                                     "subtitle": _s.get("sub")})
                out("  saved %s (%d B)" % (dst, os.path.getsize(dst)))
            except Exception as exc:
                _s["note"] = "copy: %s" % exc
            if i >= BURST:
                _s["phase"] = "finish"
            else:
                _s["phase"] = "burst"
            return
        if time.time() - _s.get("after", 0.0) > 20.0:
            _s["note"] = "no PNG for burst frame %s" % _s.get("waiting_for")
            _s["phase"] = "finish"
        return

    if ph == "finish":
        finish()


def _pump(_dt):
    _s["pumps"] += 1
    if _s["phase"] != "finished":
        step()


def boot():
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:
        out("  keep-alive FAILED: %s" % exc)
    out("=== subtitle capture v2: burst + settle ===")
    out("  get_current_subtitle_text: %s"
        % bool(getattr(unreal.GNUIStatics, "get_current_subtitle_text", None)))
    _s["phase"] = "wait_pie"
    try:
        _s["handle"] = unreal.register_slate_post_tick_callback(_pump)
        out("  pump registered")
    except Exception as exc:
        out("  REGISTRATION FAILED: %s" % exc)
        _s["phase"] = "finished"


boot()
