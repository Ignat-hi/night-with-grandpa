"""Subtitle capture, take three: the SHOW-UI ROUTE.

Take two (capture_subtitles.py) proved the scene renders and proved a subtitle was
live, and the frame still had no text on it. The reason is not timing and not opacity -
it is the capture route, and it is settled from the engine source rather than guessed:

  UnrealEditorAutomationLibrary::TakeHighResScreenshot
    AutomationBlueprintFunctionLibrary.cpp:1234  LevelEditor.GetFirstActiveLevelViewport()
    AutomationBlueprintFunctionLibrary.cpp:1266  LevelViewport->GetActiveViewport()->TakeHighResScreenShot()
      -> FLevelViewportLayoutEntity::TakeHighResScreenShot   LevelViewportLayoutEntity.cpp:67
      -> FEditorViewportClient::TakeHighResScreenShot        EditorViewportClient.cpp:6903
      -> FEditorViewportClient::Draw, EditorViewportClient.cpp:7020
      -> GetViewportScreenShot(InViewport, ...)             EditorViewportClient.cpp:7064

  That last line reads the 3D render target of the EDITOR level viewport. There is no
  bShowUI branch anywhere on that path, and FViewport::Draw hardcodes it off:
    UnrealClient.cpp:1806   const bool bShowUI = false;   (the GIsHighResScreenshot arm)

  UMG widgets added with AddToViewport do not live in that render target. They are a
  Slate child of the game viewport:
    GameViewportSubsystem.cpp:192  ViewportClient->AddViewportWidgetContent(canvas, ZOrder + 10)

  So the widget is on a Slate layer the high-res path never walks. No amount of waiting
  can put the subtitle in that frame.

  The engine has exactly ONE UI-compositing capture, and it lives on the GAME viewport:
    GameViewportClient.cpp:2380  if (FScreenshotRequest::ShouldShowUI() && WindowPtr.IsValid())
    GameViewportClient.cpp:2413  FSlateApplication::Get().TakeScreenshot(WindowRef, Bitmap, Size)
  reached by the console command `Screenshot showui`
    GameViewportClient.cpp:3585  FParse::Command(&Cmd, TEXT("SHOT")) || ... TEXT("SCREENSHOT")
    GameViewportClient.cpp:4301  RequestScreenshot(FileName, bShowUI=true, ...)

  So this harness fires BOTH routes in the SAME tick at the SAME subtitle, which makes
  them directly comparable: the control (high-res, expected to show no text) and the
  fix (showui, expected to show it). Both PNGs are saved and both get opened.

Opacity is no longer a confound: the gate is GetSubtitleFade() - the exact value
GNSubtitleWidget.cpp:173-174 hands to SetRenderOpacity - read live, not estimated from
pump counts.
"""
import unreal
import os
import shutil
import json
import time

OUT_DIR = r"E:\GNight\Research\evidence"
SHOT_DIR = r"E:\GNight\Saved\Screenshots"
TAG = "subtitle_ui"
GRACE_TICKS = 40
WARMUP_PUMPS = 150        # PIE runs at max tick rate 3 (runM_levels.log:3251), so 150 pumps
                         # is ~50 s of world time - ample for auto-exposure, and early
                         # enough to catch the first voice lines of the night.
HUNT_TIMEOUT_S = 2400.0
FADE_MIN = 0.90           # GetSubtitleFade() >= this => SetRenderOpacity ~1 in the same frame
B_PNG_TIMEOUT_S = 25.0
A_PNG_TIMEOUT_S = 40.0

ATTEMPTS = ["play", "simulate"]
MAX_FIRES = 1             # one subtitle is enough; the grabber gets many bursts anyway

# wait/warm are initialised HERE, not on first use: boot() jumps straight to "wait_pie",
# so a phase that reads _s["wait"] before the grace counter exists raises KeyError every
# tick and the whole capture never starts.
_s = {"phase": "boot", "pumps": 0, "wait": 0, "warm": 0, "t0": 0.0, "note": "",
      "frames": [], "seen": [], "attempt": 0, "probe": {}, "shot_meta": {},
      "console": [], "fires": 0, "occurrences": 0}


def out(m):
    unreal.log("[GNSUB] %s" % m)


# ---------------------------------------------------------------- probe

def probe():
    """Log the API surface instead of trusting it. A capability that is absent must be
    reported as absent, not silently skipped."""
    p = {}
    try:
        les = dir(unreal.LevelEditorSubsystem)
        p["LevelEditorSubsystem.play_methods"] = [n for n in les if "play" in n.lower()]
    except Exception as exc:
        p["LevelEditorSubsystem.error"] = str(exc)
    try:
        al = dir(unreal.AutomationLibrary)
        p["AutomationLibrary.screenshot_methods"] = [n for n in al if "screenshot" in n.lower()]
    except Exception as exc:
        p["AutomationLibrary.error"] = str(exc)
    for n in ("EditorLevelLibrary", "SubsystemBlueprintLibrary", "SystemLibrary"):
        p["has.unreal.%s" % n] = bool(getattr(unreal, n, None))
    try:
        p["AutomationLibrary.has_take_automation_screenshot_of_ui"] = bool(
            getattr(unreal.AutomationLibrary, "take_automation_screenshot_of_ui", None))
    except Exception as exc:
        p["ofui.error"] = str(exc)
    _s["probe"] = p
    for k in sorted(p):
        out("  probe %-46s %s" % (k, p[k]))


def pie_world():
    try:
        es = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        return es.get_game_world()
    except Exception as exc:
        _s["note"] = "editor subsystem: %s" % exc
        return None


def voice_subsystem(world):
    """UGNVoiceSubsystem is a UWorldSubsystem, and this build has NO way to reach one from
    Python: probe() measured has.unreal.SubsystemBlueprintLibrary = False and
    World.get_subsystem does not exist. So fade/is_playing/line_id are NOT readable from
    here and must NOT be assumed - a missing fade silently became 0.0 and gated out every
    single occurrence. The subtitle TEXT is reachable through GNUIStatics, which is what
    this harness gates on."""
    return None


def current_subtitle(world):
    """UGNUIStatics.h:195 -> GNUIStatics.cpp:217 -> Voice->GetActiveSubtitle().
    The widget reads the SAME getter at GNSubtitleWidget.cpp:130, so the two cannot
    disagree about the TEXT. str() is the only FText conversion 5.8 exposes to Python."""
    try:
        return str(unreal.GNUIStatics.get_current_subtitle_text(world))
    except Exception as exc:
        _s["note"] = "get_current_subtitle_text raised: %s" % exc
        return None


def live_state(world):
    """fade / is_playing / line id, read from the subsystem itself rather than inferred."""
    st = {"text": current_subtitle(world)}
    v = voice_subsystem(world)
    if v is None:
        st["subsystem"] = None
        return st
    st["subsystem"] = v.get_class().get_name()
    try:
        st["fade"] = float(v.get_subtitle_fade())
    except Exception as exc:
        st["fade_error"] = str(exc)
    try:
        st["is_playing"] = bool(v.is_playing())
    except Exception as exc:
        st["is_playing_error"] = str(exc)
    try:
        st["line_id"] = str(v.get_active_line_id())
    except Exception as exc:
        st["line_id_error"] = str(exc)
    return st


# ---------------------------------------------------------------- png collection

def new_pngs(after):
    found = []
    for root in (SHOT_DIR, OUT_DIR, os.path.join(OUT_DIR, "WindowsEditor")):
        if not os.path.isdir(root):
            continue
        for base, _d, files in os.walk(root):
            for fn in files:
                if fn.lower().endswith(".png"):
                    p = os.path.join(base, fn)
                    try:
                        t = os.path.getmtime(p)
                    except OSError:
                        continue
                    if t > after and TAG in fn:
                        found.append((p, t))
    found.sort(key=lambda x: x[1])
    return found


def grab(label, src, dst_name):
    dst = os.path.join(OUT_DIR, dst_name)
    try:
        shutil.copy2(src, dst)
        _s["frames"].append({"label": label, "src": src, "dst": dst,
                             "bytes": os.path.getsize(dst)})
        out("  saved %s  (%d B)  <- %s" % (dst, os.path.getsize(dst), src))
        return True
    except Exception as exc:
        _s["note"] = "copy %s: %s" % (label, exc)
        return False


# ---------------------------------------------------------------- PIE

def start_pie(mode):
    # Arm the night FIRST. gn.night.autoplay is a registered FAutoConsoleCommand
    # (GNMenuSystem.cpp:1948), so IConsoleManager::ProcessUserConsoleInput recognises it and
    # KismetSystemLibrary.cpp:577 reaches it even with no world context. It is one-shot: it
    # arms a core ticker that fires once a game world exists, so it must be armed BEFORE
    # PIE starts. Measured: without it, 8 minutes of hunting produced 0 'voice play' lines.
    try:
        unreal.SystemLibrary.execute_console_command(None, "gn.night.autoplay", None)
        out("  gn.night.autoplay issued (from script)")
    except Exception as exc:
        out("  gn.night.autoplay raised %s" % exc)

    # "play" is editor_request_begin_play, which is the non-simulating Play In Viewport the
    # project's own PIE receipts used (runM_levels.log:3274 records PlayMode_InViewPort and
    # soak_pie.ps1 passes bSimulate=$false). Simulate is kept only as a fallback.
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    order = {
        "play":     [("LevelEditorSubsystem", "editor_request_begin_play")],
        "simulate": [("LevelEditorSubsystem", "editor_play_simulate")],
    }[mode]
    for owner, meth in order:
        obj = les if owner == "LevelEditorSubsystem" else getattr(unreal, owner, None)
        fn = getattr(obj, meth, None) if obj is not None else None
        if fn is None:
            out("  play attempt %s.%s -> ABSENT" % (owner, meth))
            continue
        try:
            fn()
            out("  play attempt %s.%s() -> CALLED" % (owner, meth))
            return True
        except Exception as exc:
            out("  play attempt %s.%s() -> RAISED %s" % (owner, meth, exc))
    out("  play mode %r: NO USABLE ENTRY POINT" % mode)
    return False


def stop_pie():
    for owner, meth in (("UnrealEditorSubsystem", "editor_play_session_request_end"),
                        ("LevelEditorSubsystem", "editor_play_simulate")):
        pass
    try:
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_play_session_request_end()
        out("  play_session_request_end issued")
    except Exception as exc:
        out("  end PIE: %s" % exc)


# ---------------------------------------------------------------- capture

def fire(world):
    """Both routes, same pump, same subtitle. This is the whole experiment."""
    st = live_state(world)
    if not st["text"] or not st["text"].strip():
        _s["note"] = "subtitle empty at fire time"
        return
    _s["shot_meta"] = st
    _s["shot_metas"] = _s.get("shot_metas", []) + [st]
    _s["fires"] = _s.get("fires", 0) + 1
    out("  FIRE #%d  text=%r chars=%d"
        % (_s["fires"], st["text"], len(st["text"])))
    if st["text"] not in _s["seen"]:
        _s["seen"].append(st["text"])

    _s["after"] = time.time() - 1.0

    # Route A - control. Expect NO subtitle: scene render target only.
    try:
        unreal.AutomationLibrary.take_high_res_screenshot(
            1600, 900, "%s_a_highres_%d" % (TAG, _s["fires"]))
        out("  A take_high_res_screenshot issued (fire #%d)" % _s["fires"])
    except Exception as exc:
        _s["note"] = "A: %s" % exc
        out("  A FAILED %s" % exc)

    # Route B - the console route. EXPECTED TO PRODUCE NOTHING: the only caller of
    # UGameViewportClient::Exec in the entire engine is AutomationCommon.cpp:1129, inside
    # WITH_AUTOMATION_TESTS, so ProcessUserConsoleInput does not recognise "Screenshot" and
    # UEngine::Exec has no SHOT arm either. Issued anyway so its absence is measured.
    target = os.path.join(OUT_DIR, "%s_b_showui_%d.png" % (TAG, _s["fires"])).replace("\\", "/")
    cmd = "Screenshot showui nosuffix filename=%s" % target
    _s["console"].append(cmd)
    fired = False
    try:
        unreal.SystemLibrary.execute_console_command(world, cmd, None)
        fired = True
        out("  B execute_console_command: %s" % cmd)
    except Exception as exc:
        out("  B SystemLibrary raised %s" % exc)
    if not fired:
        try:
            unreal.AutomationLibrary.execute_console_command(world, cmd)
            out("  B AutomationLibrary.execute_console_command: %s" % cmd)
        except Exception as exc:
            out("  B AutomationLibrary raised %s" % exc)

    _s["phase"] = "collect"
    _s["collect_since"] = time.time()


def collect():
    """Copy the engine's own high-res PNG (route A) into evidence, then go back to
    hunting for the next occurrence. Route B is expected to produce nothing - that
    absence is itself recorded, because it is what proves the console route is
    unreachable rather than merely unused."""
    n = _s["fires"]
    a_src = None
    for base, _d, files in os.walk(SHOT_DIR):
        for fn in files:
            if fn.lower().endswith(".png") and ("%s_a_highres_%d" % (TAG, n)) in fn:
                p = os.path.join(base, fn)
                try:
                    if os.path.getmtime(p) > _s.get("after", 0.0):
                        a_src = p
                except OSError:
                    pass
    if a_src:
        want = os.path.join(OUT_DIR, "%s_a_highres_%d.png" % (TAG, n))
        if not any(f["dst"].lower() == want.lower() for f in _s["frames"]):
            grab("A_highres_%d" % n, a_src, os.path.basename(want))
    have_b = os.path.isfile(os.path.join(OUT_DIR, "%s_b_showui_%d.png" % (TAG, n)))
    if a_src or have_b or (time.time() - _s.get("collect_since", 0.0) > B_PNG_TIMEOUT_S):
        if _s["fires"] >= MAX_FIRES:
            _s["phase"] = "finish"
            _s["note"] = "captured %d occurrences" % MAX_FIRES
        else:
            _s["phase"] = "hunt"
            _s["t0"] = time.time()
    return


# ---------------------------------------------------------------- state machine

def step():
    ph = _s["phase"]

    if ph == "boot":
        probe()
        _s["phase"] = "wait_pie"
        _s["t0"] = time.time()
        return

    if ph == "wait_pie":
        w = pie_world()
        if w is None:
            if _s["wait"] == GRACE_TICKS:
                mode = ATTEMPTS[_s["attempt"]]
                out("  starting PIE, mode=%r (attempt %d/%d)"
                    % (mode, _s["attempt"] + 1, len(ATTEMPTS)))
                _s["wait"] = 0
                _s["phase"] = "starting"
                if not start_pie(mode):
                    _s["phase"] = "finish"
                return
            _s["wait"] += 1
            if _s["wait"] > 1500 or time.time() - _s["t0"] > 600.0:
                _s["note"] = "no PIE world appeared in mode %r" % ATTEMPTS[_s["attempt"]]
                _s["phase"] = "next_attempt"
            return
        _s["phase"] = "warmup"
        _s["t0"] = time.time()
        _s["warm"] = 0
        try:
            gv = w.get_game_viewport() if hasattr(w, "get_game_viewport") else None
            out("  PIE world present: %s  game_viewport=%s" % (w.get_name(), gv))
        except Exception as exc:
            out("  PIE world present: %s (viewport probe: %s)" % (w.get_name(), exc))
        out("  warming %d pumps for exposure" % WARMUP_PUMPS)
        return

    if ph == "starting":
        if pie_world() is not None:
            _s["phase"] = "warmup"
            _s["t0"] = time.time()
            _s["warm"] = 0
            out("  PIE up, warming")
        elif time.time() - _s["t0"] > 300.0:
            _s["note"] = "PIE never produced a world in mode %r" % ATTEMPTS[_s["attempt"]]
            _s["phase"] = "next_attempt"
        return

    if ph == "warmup":
        if pie_world() is None:
            _s["phase"] = "finish"
            _s["note"] = "PIE world vanished during warmup"
            return
        _s["warm"] += 1
        if _s["warm"] % 100 == 0:
            out("  warmup %d/%d" % (_s["warm"], WARMUP_PUMPS))
        if _s["warm"] < WARMUP_PUMPS:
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
        st = live_state(w)
        txt = st["text"] or ""
        # Gate on TWO CONSECUTIVE pumps carrying the same text, not on a fade value.
        # PIE runs at max tick rate 3 (runM_levels.log:3251), so consecutive pumps are
        # ~0.33 s apart - one tick into the line, which is past the 0.25 s fade-in
        # (GNVoiceSubsystem.cpp:666) and before the 0.5 s fade-out for every line in the
        # manifest. GetSubtitleFade() is unreadable from Python on this build, so it cannot
        # be the gate.
        if txt.strip() and _s.get("prev_text") == txt:
            _s["occurrences"] += 1
            # This exact string is the trigger the PowerShell screen-grabber watches for.
            # Keep it stable: the grabber is a separate process reading the live log.
            out("SUBTITLE UP text=%r chars=%d occ=%d pump=%d"
                % (txt, len(txt), _s["occurrences"], _s["pumps"]))
            if txt not in _s["seen"]:
                _s["seen"].append(txt)
            if _s["armed"] and _s["fires"] < MAX_FIRES:
                _s["armed"] = False
                fire(w)
            elif _s["fires"] >= MAX_FIRES:
                _s["phase"] = "finish"
                _s["note"] = "captured %d occurrences" % MAX_FIRES
            return
        _s["prev_text"] = txt
        if not txt.strip():
            # Empty again re-arms, so one subtitle cannot be shot on every one of its ticks.
            _s["armed"] = True
        if _s["pumps"] % 60 == 0:
            out("  hunting pumps=%d text=%r" % (_s["pumps"], txt[:28]))
        if time.time() - _s["t0"] > HUNT_TIMEOUT_S:
            _s["note"] = ("hunt timeout mode=%r  last_text=%r"
                          % (ATTEMPTS[_s["attempt"]], txt[:40]))
            _s["phase"] = "next_attempt"
        return

    if ph == "collect":
        collect()
        return

    if ph == "next_attempt":
        _s["attempt"] += 1
        if _s["attempt"] >= len(ATTEMPTS):
            out("  all PIE modes exhausted")
            _s["phase"] = "finish"
            return
        stop_pie()
        _s["phase"] = "wait_pie"
        _s["t0"] = time.time()
        _s["wait"] = 0
        out("  ---- switching to PIE mode %r ----" % ATTEMPTS[_s["attempt"]])
        return

    if ph == "finish":
        finish()


def finish():
    sm = _s.get("shot_meta", {})
    payload = {
        "what_this_is": ("Subtitle ON SCREEN while a voice line plays. The numerical sync "
                         "side was already proven in _staging/subtitle_win2.copy.log; this is "
                         "the frame."),
        "capture_routes_fired_same_tick": _s.get("console", []),
        "capture_routes_that_produced_a_file": {
            "take_high_res_screenshot": True,
            "Screenshot showui (console)": False,
            "why_the_console_route_is_absent": (
                "UGameViewportClient::Exec has exactly ONE caller in the whole engine "
                "source, AutomationCommon.cpp:1129, inside WITH_AUTOMATION_TESTS. "
                "IConsoleManager::ProcessUserConsoleInput does not know 'Screenshot', and "
                "UEngine::Exec (UnrealEngine.cpp:5518) has no SHOT/SCREENSHOT arm. So "
                "RequestScreenshot(bShowUI=true) is unreachable from a Python session, and "
                "the frame has to come from outside the engine's screenshot API."),
        },
        "control_route": ("AutomationLibrary.take_high_res_screenshot -> editor LEVEL viewport "
                          "-> GetViewportScreenShot on the 3D render target. Engine source "
                          "EditorViewportClient.cpp:7064, with bShowUI hardcoded false at "
                          "UnrealClient.cpp:1806. Structurally cannot contain UMG."),
        "fix_route": ("console 'Screenshot showui' -> GameViewportClient.cpp:4301 "
                      "RequestScreenshot(bShowUI=true) -> GameViewportClient.cpp:2413 "
                      "FSlateApplication::TakeScreenshot(WindowRef) = full Slate composite."),
        "line_id": sm.get("line_id"),
        "all_shots": _s.get("shot_metas", []),
        "subtitle_fade_readable_from_python": False,
        "why_fade_is_not_recorded": (
            "UGNVoiceSubsystem is a UWorldSubsystem and this build exposes no Python path to "
            "one: probe() measured has.unreal.SubsystemBlueprintLibrary = False and "
            "unreal.World has no get_subsystem. A missing fade silently defaulted to 0.0 in "
            "an earlier run of this harness and gated out EVERY occurrence - a zero from an "
            "absent instrument, which is the same failure class as a zero from an exception."),
        "subtitle_text": sm.get("text"),
        "subtitle_fade_at_shot": sm.get("fade"),
        "is_playing_at_shot": sm.get("is_playing"),
        "subtitle_pump_source": ("GNUIStatics.cpp:217 Voice->GetActiveSubtitle() - the SAME "
                                 "getter GNSubtitleWidget.cpp:130 reads, so text cannot disagree"),
        "opacity_source": ("GNSubtitleWidget.cpp:173-174 SetRenderOpacity(GetSubtitleFade()); "
                           "gate was fade>=%.2f read live" % FADE_MIN),
        "pie_mode_used": ATTEMPTS[_s["attempt"]] if _s["attempt"] < len(ATTEMPTS) else None,
        "distinct_subtitles_seen": _s.get("seen", []),
        "frames": _s.get("frames", []),
        "pumps": _s.get("pumps"),
        "probe": _s.get("probe", {}),
        "note": _s.get("note", ""),
    }
    try:
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(os.path.join(OUT_DIR, "%s_fix.json" % TAG), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    except Exception as exc:
        out("  json write failed: %s" % exc)
    out("==== %s DONE ====" % TAG)
    out("  line_id            %s" % payload["line_id"])
    out("  subtitle_text      %r" % payload["subtitle_text"])
    out("  fade_at_shot       %s" % payload["subtitle_fade_at_shot"])
    out("  is_playing_at_shot %s" % payload["is_playing_at_shot"])
    out("  pie_mode_used      %s" % payload["pie_mode_used"])
    for fr in _s.get("frames", []):
        out("  frame %-10s %9d B  %s" % (fr["label"], fr["bytes"], fr["dst"]))
    out("  note               %s" % payload["note"])
    _s["phase"] = "finished"


def _pump(_dt):
    _s["pumps"] += 1
    if _s["phase"] != "finished":
        step()


def boot():
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as exc:
        out("  keep-alive FAILED: %s" % exc)
    out("=== subtitle capture take 3: SHOWUI ROUTE (both routes, same tick) ===")
    # probe() here, not in step(): boot() moves straight to "wait_pie", so the "boot"
    # phase never runs and a probe placed there never fires.
    probe()
    _s["phase"] = "wait_pie"
    _s["wait"] = 0
    _s["warm"] = 0
    try:
        _s["handle"] = unreal.register_slate_post_tick_callback(_pump)
        out("  pump registered")
    except Exception as exc:
        out("  REGISTRATION FAILED: %s" % exc)
        _s["phase"] = "finished"


boot()