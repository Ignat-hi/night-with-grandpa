"""cutscene_camcut_pie.py -- prove the Sequencer CAMERA CUT takes the view target,
and photograph what it frames.

STATUS: WRITTEN, NOT RUN. No image and no field assertion exists yet for the camera
cuts. Everything below is design + provenance, and the receipt it writes is the only
thing it is allowed to claim.

WHY THE MCP BRIDGE CANNOT DO THIS
=================================

`Research/live_pie_verb_night_2026-10-04.md` section 8b records two independent
reasons, the first measured and both read from plugin source on this machine:

1. `EditorAppToolset.cpp:1076-1079` declares

       FViewportCapture UEditorAppToolset::CaptureViewport(
           TOptional<FTransform> CaptureTransform,
           TOptional<FViewportAnnotationConfig> Annotations,
           bool bShowUI)

   `TOptional` in C++, but the plugin's schema layer still demands a value.
   Measured verbatim, 3/3 calls:

       Function "CaptureViewport", input param "captureTransform" needs a default value.

   So "use the camera that is already there" cannot be expressed.

2. `EditorAppToolset.cpp:1089` reads

       FEditorViewportClient* ViewportClient = GCurrentLevelEditingViewportClient;

   It renders the LEVEL EDITING viewport. A Sequencer camera cut moves the GAME
   viewport's view target. Supplying a transform would therefore photograph a
   camera of my choosing and prove nothing about the cut.

So this script uses the two instruments that can:

  FIELD  -- `PlayerController.get_view_target()` during playback. If the cut fired
            this is a `CineCameraActor` spawned by the sequence player, not the
            pawn. This is the assertion the brief actually asked for, and it is a
            field, so it survives even on a night where the pixels are too dark to
            read.
  SCREEN -- `AutomationLibrary.take_high_res_screenshot`, which routes through
            `FScreenshotRequest` and therefore targets the game viewport under PIE.

Every sample records BOTH, so a reader can tell a cut that took the view target
from one that did not, and can match each PNG to the frame that produced it.

OUTPUTS (nothing under Content/ is read or written)
  E:\\GNight\\_staging\\cutscene_camcut_pie\\result.json   the receipt
  E:\\GNight\\_staging\\cutscene_camcut_pie\\shot_NN.png  the frames
  every [GNCAM] line in the editor log is this script talking

USAGE
  pwsh -File E:\\GNight\\_staging\\run_camcut_pie.ps1
"""

import json
import os
import time
import traceback

import unreal

OUT_DIR = r"E:\GNight\_staging\cutscene_camcut_pie"
RESULT = os.path.join(OUT_DIR, "result.json")
MAP_WANTED = "L_ParkNight"

# CS_01_Gate is 270 frames at 30 fps = 9.0 s. A 16 s window covers it with margin
# for however long PIE takes to bring the world up.
WINDOW_S = 16.0
SAMPLE_GAP_S = 0.35

_result = {
    "map": None,
    "map_assert": False,
    "api": {},
    "started_pie": False,
    "autoplay_issued": False,
    "samples": [],
    "distinct_view_targets": [],
    "cine_actor_names": [],
    "screenshots": [],
    "screenshot_method": None,
    "errors": [],
    "verdict": None,
}


def say(msg):
    unreal.log("[GNCAM] %s" % msg)


def dump():
    try:
        if not os.path.isdir(OUT_DIR):
            os.makedirs(OUT_DIR)
        with open(RESULT, "w") as fh:
            json.dump(_result, fh, indent=2, default=str)
        say("wrote %s" % RESULT)
    except Exception as exc:
        # Never swallow this: a receipt that cannot be written is the difference
        # between a measured run and a run that appears to have happened.
        say("COULD NOT WRITE RECEIPT: %s: %s" % (type(exc).__name__, exc))
        say(traceback.format_exc())


def quit_editor():
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception as exc:
        say("quit_editor failed: %s: %s" % (type(exc).__name__, exc))


def game_world():
    """The PIE world.

    NOT `EditorLevelLibrary.get_all_level_actors()`: AGENTS.md 3 trap 2 records it
    returning EMPTY in PIE while logging 'The Editor is currently in play mode.',
    which reads exactly like "the antagonist is absent".
    """
    world = None
    try:
        world = unreal.EditorLevelLibrary.get_game_world()
    except Exception:
        world = None
    if world is not None:
        return world
    # Fallback that does not depend on the deprecated LevelLibrary accessor.
    try:
        for ctx in unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_worlds():
            if ctx.get_name().startswith("UEDPIE_0_"):
                return ctx
    except Exception:
        pass
    return None


def probe_api():
    """Record whether each API this script needs EXISTS in 5.8.3.

    A missing API is written into the receipt as `false` rather than skipped,
    because 'the script did not crash' and 'the assertion ran' are different claims
    and only one of them is worth anything."""
    automation = getattr(unreal, "AutomationLibrary", None)
    system = getattr(unreal, "SystemLibrary", None)
    stats = getattr(unreal, "GameplayStatics", None)
    library = getattr(unreal, "EditorLevelLibrary", None)
    editor = None
    try:
        editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    except Exception as exc:
        _result["api"]["LevelEditorSubsystem"] = "unavailable: %s" % exc

    _result["api"].update({
        "AutomationLibrary": automation is not None,
        "SystemLibrary": system is not None,
        "GameplayStatics": stats is not None,
        "EditorLevelLibrary": library is not None,
        "CineCameraActor": hasattr(unreal, "CineCameraActor"),
        "take_high_res_screenshot": bool(automation and hasattr(automation, "take_high_res_screenshot")),
        "take_automation_screenshot": bool(automation and hasattr(automation, "take_automation_screenshot")),
        "execute_console_command": bool(system and hasattr(system, "execute_console_command")),
        "quit_editor": bool(system and hasattr(system, "quit_editor")),
        "editor_play_in_viewport": bool(editor and hasattr(editor, "editor_play_in_viewport")),
        "editor_play_simulate": bool(library and hasattr(library, "editor_play_simulate")),
        "EditorLevelLibrary.get_game_world": bool(library and hasattr(library, "get_game_world")),
        "UnrealEditorSubsystem.get_game_worlds": hasattr(unreal, "UnrealEditorSubsystem", "get_game_worlds"),
    })
    for key in sorted(_result["api"]):
        say("api.%-38s = %s" % (key, _result["api"][key]))
    return automation


def sample(t):
    """One observation. Returns the record, or None when there is no world yet."""
    world = game_world()
    if world is None:
        return None

    controller = unreal.GameplayStatics.get_player_controller(world, 0)
    target = controller.get_view_target() if controller else None
    target_class = target.get_class().get_name() if target else None

    cine_actors = []
    if hasattr(unreal, "CineCameraActor"):
        cine_actors = sorted(a.get_name() for a in
                             unreal.GameplayStatics.get_all_actors_of_class(world, unreal.CineCameraActor))

    record = {
        "t": round(t, 2),
        "world": world.get_name(),
        "view_target": target_class,
        "view_target_is_cine": target_class == "CineCameraActor",
        "cine_actors": cine_actors,
        "shot": None,
    }

    index = len(_result["samples"])
    path = os.path.join(OUT_DIR, "shot_%02d.png" % index)
    for method in ("take_high_res_screenshot", "take_automation_screenshot"):
        fn = getattr(unreal.AutomationLibrary, method, None)
        if fn is None:
            continue
        try:
            # (rotation, start_x, start_y, filename). 0,0,0 means "the whole
            # viewport", which is what we want: the framing IS the measurement.
            fn(0.0, 0, 0, path)
            record["shot"] = path
            _result["screenshots"].append(path)
            _result["screenshot_method"] = method
            break
        except Exception as exc:
            _result["errors"].append("%s: %s: %s" % (method, type(exc).__name__, exc))

    say("t=%5.2f  view_target=%-18s cine=%d  shot=%s"
        % (t, target_class, len(cine_actors), os.path.basename(record["shot"] or "NONE")))
    return record


def finish():
    """The verdict, computed from the samples rather than asserted in prose."""
    samples = _result["samples"]
    targets = sorted(set(s["view_target"] for s in samples if s["view_target"]))
    cine_frames = [s for s in samples if s["view_target_is_cine"]]
    pawn_frames = [s for s in samples if s["view_target"] == "GNCharacter"]
    cine_names = sorted(set(name for s in samples for name in s["cine_actors"]))
    _result["distinct_view_targets"] = targets
    _result["cine_actor_names"] = cine_names
    _result["verdict"] = {
        "samples": len(samples),
        "distinct_view_targets": targets,
        "frames_with_cine_view_target": len(cine_frames),
        "frames_with_pawn_view_target": len(pawn_frames),
        "cine_actor_names": cine_names,
        "screenshots": len(_result["screenshots"]),
        "screenshot_method": _result["screenshot_method"],
        # The claim the brief asked for, reduced to one boolean with its own
        # evidence attached. False is a legitimate, publishable answer.
        "CAMERA_CUT_TOOK_VIEW_TARGET": len(cine_frames) > 0,
    }
    say("VERDICT %s" % json.dumps(_result["verdict"], default=str))
    dump()


def run():
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    say("=== cutscene camera-cut PIE probe (WRITTEN, FIRST RUN) ===")

    editor_world = unreal.EditorLevelLibrary.get_editor_world()
    _result["map"] = editor_world.get_name() if editor_world else None
    _result["map_assert"] = MAP_WANTED in (_result["map"] or "")
    say("editor world = %r  assert=%s" % (_result["map"], _result["map_assert"]))
    if not _result["map_assert"]:
        # EditorStartupMap is the park whatever this script believes
        # (Config/DefaultEngine.ini:3), so assert rather than assume -- but if the
        # park is somehow not what booted, measuring is still correct here. Record
        # it and carry on instead of refusing, because refusing would leave the
        # open question exactly where it started.
        _result["errors"].append(
            "editor world is not %s (got %r); measurements continue but the map is unproven"
            % (MAP_WANTED, _result["map"]))

    probe_api()

    level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if hasattr(level_editor, "editor_play_in_viewport"):
        level_editor.editor_play_in_viewport()
        _result["started_pie"] = True
        say("StartPIE via LevelEditorSubsystem.editor_play_in_viewport()")
    elif hasattr(unreal.EditorLevelLibrary, "editor_play_simulate"):
        unreal.EditorLevelLibrary.editor_play_simulate()
        _result["started_pie"] = True
        say("StartPIE via EditorLevelLibrary.editor_play_simulate() (viewport mode unavailable)")
    else:
        _result["errors"].append("no way to start PIE from Python in this build")
        finish()
        quit_editor()
        return

    state = {"t0": None, "last": 0.0, "done": False}

    def on_tick(_dt):
        # A slate post-tick callback is the only thing that runs while PIE owns the
        # tick. NOTHING here swaps worlds inside the callback: AGENTS.md 3 trap 7
        # records `EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects and
        # packages"` caused by exactly that.
        try:
            if state["done"]:
                unreal.unregister_slate_post_tick_callback(on_tick)
                return

            now = time.time()
            if state["t0"] is None:
                state["t0"] = now
                return
            elapsed = now - state["t0"]
            if elapsed > WINDOW_S + 8.0:
                state["done"] = True
                say("window closed at %.1fs" % elapsed)
                finish()
                quit_editor()
                return

            world = game_world()
            if world is None:
                return

            if not _result["autoplay_issued"]:
                # The same console command the -ExecCmds route uses, so the front end
                # comes down and the endpoint's auto-cue fires
                # (GNCutsceneEndpoint.cpp:427-448). Executed against the PIE world,
                # because a paused world is the whole reason autoplay exists.
                unreal.SystemLibrary.execute_console_command(world, "gn.night.autoplay")
                _result["autoplay_issued"] = True
                say("gn.night.autoplay issued against %s" % world.get_name())
                return

            if elapsed < 0.25 or now - state["last"] < SAMPLE_GAP_S:
                return
            state["last"] = now

            record = sample(elapsed)
            if record is not None:
                _result["samples"].append(record)
        except Exception as exc:
            _result["errors"].append("tick: %s: %s" % (type(exc).__name__, exc))
            say("TICK ERROR %s: %s" % (type(exc).__name__, exc))
            say(traceback.format_exc())
            state["done"] = True
            finish()
            quit_editor()

    unreal.register_slate_post_tick_callback(on_tick)
    say("armed. window=%.1fs gap=%.2fs" % (WINDOW_S, SAMPLE_GAP_S))


try:
    run()
except Exception as exc:
    _result["errors"].append("run: %s: %s" % (type(exc).__name__, exc))
    say("RUN ERROR %s: %s" % (type(exc).__name__, exc))
    say(traceback.format_exc())
    finish()
    quit_editor()
