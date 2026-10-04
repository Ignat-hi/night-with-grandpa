"""camcut_api_probe2.py -- the remaining unknowns, still cheap.

Measured in probe 1 and therefore NOT re-asked here:
  * take_high_res_screenshot(res_x, res_y, filename, ...) is the correct shape.
    The old helper's fn(0.0, 0, 0, path) is a TypeError, not a silent no-op.
  * EditorLevelLibrary.get_game_world does NOT exist in 5.8 Python.
  * UnrealEditorSubsystem.get_game_worlds does NOT exist in 5.8 Python.
    -> cutscene_camcut_pie.py's game_world() returns None on BOTH branches, so that
       script could only ever have produced an empty samples list. This is a second
       reason the deliverable never existed, independent of captureTransform.
  * All three sequences: tracks=2 = [MovieSceneEventTrack, MovieSceneCameraCutTrack],
    bindings=1, get_binding_id succeeds.

Open questions this script answers:
  1. How do I reach the PIE world at all in 5.8 Python?
  2. How long is each cutscene (so the capture window is sized from data)?
  3. Does a CineCameraActor even exist to be found?
"""

import json
import os
import traceback

import unreal

OUT = r"E:\GNight\_staging\camcut_api_probe2.json"
R = {}


def say(m):
    unreal.log("[GNCAMPROBE2] %s" % m)


def probe(label, fn):
    try:
        v = fn()
        R[label] = v
        say("%-52s = %r" % (label, v))
    except Exception as exc:
        R[label] = "EXC: %s: %s" % (type(exc).__name__, exc)
        say("%-52s = %s" % (label, R[label]))


# ---- 1. WORLD ACCESS. Every accessor named on the class, so nothing is guessed. ---
probe("EditorLevelLibrary members with 'world'",
      lambda: sorted(n for n in dir(unreal.EditorLevelLibrary)
                     if "world" in n.lower() or "pie" in n.lower()
                     or "play" in n.lower()))

probe("UnrealEditorSubsystem members with 'world' or 'play'",
      lambda: sorted(n for n in dir(unreal.UnrealEditorSubsystem)
                     if "world" in n.lower() or "play" in n.lower()))

probe("LevelEditorSubsystem members with 'play'",
      lambda: sorted(n for n in dir(unreal.LevelEditorSubsystem)
                     if "play" in n.lower()))


def _ull_all_level_actors():
    return len(unreal.EditorLevelLibrary.get_all_level_actors(include_from_child_worlds=False))


probe("EditorLevelLibrary.get_all_level_actors (editor world count)", _ull_all_level_actors)

# The route with the best chance in 5.8: the singleton world-context helpers take no
# world and resolve "the world I am called from", which under a slate tick is the editor.
probe("GameplayStatics.get_player_controller(world=editor,0)",
      lambda: str(unreal.GameplayStatics.get_player_controller(
          unreal.EditorLevelLibrary.get_editor_world(), 0)))

# ---- 2. SEQUENCE LENGTH. The capture window must be sized from this, not a guess. ---
for name in ("CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"):
    def _len(n=name):
        a = unreal.load_asset("/Game/GrandpaNight/Cutscenes/%s" % n)
        if a is None:
            return "LOAD FAILED"
        try:
            rng = a.get_playback_range()
        except Exception as exc:
            return "playback_range EXC %s" % exc
        return {
            "asset": n,
            "range_type": type(rng).__name__,
            "playback_range": str(rng),
            "display_rate": str(a.get_display_rate()),
            "sections_on_cut_track": None,
        }

    probe("sequence.%s" % name, _len)

    def _cut_sections(n=name):
        a = unreal.load_asset("/Game/GrandpaNight/Cutscenes/%s" % n)
        tr = unreal.MovieSceneSequenceExtensions.get_tracks(a)
        out = []
        for t in tr:
            if t.get_class().get_name() == "MovieSceneCameraCutTrack":
                for s in t.get_sections():
                    out.append({
                        "range": str(s.get_range()),
                        "sub_type": str(s.get_sub_type()),
                        "object_binding_id": str(s.get_camera_binding_id())
                        if hasattr(s, "get_camera_binding_id") else "n/a",
                    })
        return out

    probe("cut_sections.%s" % name, _cut_sections)

    def _bindings(n=name):
        a = unreal.load_asset("/Game/GrandpaNight/Cutscenes/%s" % n)
        b = a.get_bindings()[0]
        return {
            "binding_name": str(b.get_name()),
            "binding_id": str(unreal.MovieSceneSequenceExtensions.get_binding_id(a, b)),
            "possessable_class": str(b.get_possessable_class()),
            "parent": str(unreal.MovieSceneSequenceExtensions.get_parent_binding(a, b)),
        }

    probe("binding0.%s" % name, _bindings)

# ---- 3. CineCameraActor surface, used later to name the bound camera. ----------
probe("CineCameraActor members (camera accessors)",
      lambda: sorted(n for n in dir(unreal.CineCameraActor)
                     if "camera" in n.lower() or "field" in n.lower()))

try:
    with open(OUT, "w") as fh:
        json.dump(R, fh, indent=2, default=str)
    say("wrote %s" % OUT)
except Exception as exc:
    say("COULD NOT WRITE: %s: %s" % (type(exc).__name__, exc))
    say(traceback.format_exc())

try:
    unreal.SystemLibrary.quit_editor()
except Exception:
    pass