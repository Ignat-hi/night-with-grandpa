"""camcut_api_probe.py -- measure the API surface this lane depends on, before a long run.

Every question here is one a 360 s night would cost 6 minutes to answer badly.
Nothing is inferred; each entry is either the truth from Python or an exception string.
"""

import json
import os
import traceback

import unreal

OUT = r"E:\GNight\_staging\camcut_api_probe.json"
R = {}


def say(m):
    unreal.log("[GNCAMPROBE] %s" % m)


def probe(label, fn):
    try:
        v = fn()
        R[label] = v
        say("%-46s = %r" % (label, v))
    except Exception as exc:
        R[label] = "EXC: %s: %s" % (type(exc).__name__, exc)
        say("%-46s = %s" % (label, R[label]))


def doc(fn):
    try:
        d = fn.__doc__ or ""
        return d.strip()[:400]
    except Exception as exc:
        return "EXC: %s" % exc


# ---- 1. AutomationLibrary screenshot surface --------------------------------
al = getattr(unreal, "AutomationLibrary", None)
R["AutomationLibrary"] = al is not None
say("AutomationLibrary present = %s" % (al is not None))

if al is not None:
    names = [n for n in dir(al) if "screenshot" in n.lower()]
    R["screenshot_methods"] = names
    say("screenshot methods = %s" % names)

    probe("doc.take_high_res_screenshot", lambda: doc(al.take_high_res_screenshot))

    def _thr():
        # The dangerous call: wrong arity raises immediately and cheaply.
        return repr(al.take_high_res_screenshot.__doc__ or "")[:200]

    # ---------------------------------------------------------------------------
    # THE CALL THAT MATTERS. Signature per AutomationBlueprintFunctionLibrary.h:143
    # is (int32 ResX, int32 ResY, FString Filename, ...). The previous helper in this
    # repo called fn(0.0, 0, 0, path), which is take_automation_screenshot's shape.
    # Under -nullrhi nothing renders, so a successful RETURN proves arity and
    # dispatch only -- the file appearing is the separate RHI-up question.
    # ---------------------------------------------------------------------------
    def _call_thr():
        task = al.take_high_res_screenshot(640, 360, r"E:\GNight\_staging\nullrhi_probe_thr.png")
        return "returned %s" % type(task).__name__

    probe("call.take_high_res_screenshot(640,360,path)", _call_thr)

    def _call_old_shape():
        task = al.take_high_res_screenshot(0.0, 0, 0, r"E:\GNight\_staging\nullrhi_probe_old.png")
        return "returned %s" % type(task).__name__

    probe("call.take_high_res_screenshot(0.0,0,0,path) [OLD SHAPE]", _call_old_shape)

# ---- 2. The view-target field the receipt actually rests on -----------------
probe("PlayerController.get_view_target exists",
      lambda: hasattr(unreal.PlayerController, "get_view_target"))
probe("CineCameraActor exists", lambda: hasattr(unreal, "CineCameraActor"))
probe("CameraComponent exists", lambda: hasattr(unreal, "CameraComponent"))
probe("Actor.get_actor_location", lambda: hasattr(unreal.Actor, "get_actor_location"))
probe("CameraComponent.get_field_of_view",
      lambda: hasattr(unreal.CameraComponent, "get_field_of_view"))

# ---- 3. World access under PIE (trap 2 / trap 7) -----------------------------
probe("EditorLevelLibrary.get_game_world", lambda: bool(unreal.EditorLevelLibrary.get_game_world()))
probe("UnrealEditorSubsystem.get_game_worlds",
      lambda: [w.get_name() for w in unreal.get_editor_subsystem(
          unreal.UnrealEditorSubsystem).get_game_worlds()])
probe("EditorLevelLibrary.get_editor_world",
      lambda: unreal.EditorLevelLibrary.get_editor_world().get_name())

# ---- 4. The three cutscene assets and their camera-cut tracks --------------
for name in ("CS_01_Gate", "CS_02_Factory", "CS_03_Dawn"):
    path = "/Game/GrandpaNight/Cutscenes/%s" % name

    def _load(p=path, n=name):
        a = unreal.load_asset(p)
        if a is None:
            return "LOAD FAILED"
        b = unreal.MovieSceneSequenceExtensions.get_binding_id(a, a.get_bindings()[0]) \
            if a.get_bindings() else None
        return {
            "asset": n,
            "class": a.get_class().get_name(),
            "tracks": len(a.get_tracks()),
            "track_classes": [t.get_class().get_name() for t in a.get_tracks()],
            "bindings": len(a.get_bindings()),
            "first_binding_id_ok": b is not None,
        }

    probe("asset.%s" % name, _load)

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