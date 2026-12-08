"""
w18_e3_hood.py -- editor wave 2, item E3: the HOOD clip and its one PIE frame.

TWO MODES, one file, selected by the environment variable W18_E3_MODE (argv may
not survive a `py` ExecCmd, so the env channel is the one the rebuild_physics_v3
driver established):

  author   create /Game/GN_Character/GN_TurnHeadBack (AnimSequence on
           GN_Grandpa_Skeleton), put 3 keys on the `head` bone, save, re-read.
           nullrhi, -ExecutePythonScript, no PIE.
  play     PIE on L_HomeDawn, wait for AGNThreat::IsStagedHold() (the CS_03
           station hold), play the clip on the live threat mesh, take ONE
           high-res frame, and record it.  RHI, py route.

WHAT THE GATE IS (p1_3_cap_ruling_brief.md:250-330)
---------------------------------------------------
  one PIE frame at the CS_03 station with the head tilted, opened with native
  Read, showing the hood back and the brow clearly exposed with no visible
  shear; PLUS the AnimSequence exists and its `head` track has keys.
The render verdict is the orchestrator's native Read of the PNG.  This script
only produces the frame and the numbers; it never claims the look.

TRACK AUTHORING: THE API REALITY, MEASURED AGAINST ENGINE SOURCE
----------------------------------------------------------------
  * `USkeletalMeshComponent::PlayAnimation` IS exposed:
    UFUNCTION(BlueprintCallable) at SkeletalMeshComponent.h:1257-1258.
  * `UAnimationBlueprintLibrary` (5.9) has NO function that adds or sets bone
    track keys.  Its whole "Bones" section is Remove* (:486-508), and
    FinalizeBoneAnimation is deprecated with the message "use UAnimDataController
    instead" (AnimationBlueprintLibrary.h:506-508).  Its READ functions
    (GetNumFrames, GetRawTrackData, GetBonePoseForFrame) are BlueprintPure.
  * The write API is `IAnimationDataController` (UFUNCTIONs: SetModel :87,
    OpenBracket :108, CloseBracket :116, SetNumberOfFrames :126, AddBoneCurve
    :190, SetBoneTrackKeys :252-253 -- IAnimationDataController.h), and its
    concrete class `UAnimDataController` is UCLASS(MinimalAPI, BlueprintType)
    (Developer/AnimationDataController/Public/AnimDataController.h:18-19).
  * NO reflected accessor returns a controller instance:
    UAnimSequenceBase::GetController() (AnimSequenceBase.h:250) and
    IAnimationDataModel::GetController() (IAnimationDataModel.h:388) have no
    UFUNCTION macro.  The ONE remaining route is `unreal.new_object`, which
    EXISTS in 5.9 (PythonScriptPlugin/Private/PyCore.cpp:2588:
    "new_object(type, outer=None, name='', base_type=None) -> Any").
    UNVERIFIED: whether a transient UAnimDataController can actually drive the
    sequence's model.  This script probes it and PRINTS every call.

  If that route fails, the script records TRACK_AUTHORING_API: ABSENT, saves the
  empty AnimSequence with the right skeleton, prints the manual editor steps, and
  its verdict is UNVERIFIED.  It does not fake keys.

PROJECT-MEASURED API FACTS (w35_animunits3.py:1-9, w35_animunits4.py)
---------------------------------------------------------------------
  * `unreal.AnimationLibrary` exists; `unreal.AnimationBlueprintLibrary` ABSENT.
  * `AnimSequence.data_model` is a PROPERTY; `.get_data_model` does not exist.
  * `unreal.AnimationDataModel` carries get_bone_track_names /
    get_bone_track_by_name / get_number_of_keys.
  * The four shipped clips sit on /Game/GN_Character/GN_Grandpa_Skeleton.

VERDICT
-------
  W18 E3 AUTHOR VERDICT: PASS        asset exists, head track has >0 keys
  W18 E3 AUTHOR VERDICT: UNVERIFIED  asset exists, track authoring API absent
  W18 E3 AUTHOR VERDICT: FAIL        asset could not be created
  W18 E3 PLAY   VERDICT: PASS        hold seen, clip played, PNG on disk
  W18 E3 PLAY   VERDICT: UNVERIFIED  hold not seen, or the clip has 0 head keys
  W18 E3 PLAY   VERDICT: FAIL        PIE/identity failed, or no PNG
"""

import json
import os
import re
import sys
import time

W18_DIR = r"E:\GNight\_staging\roadmap\w18"
W10A_DIR = r"E:\GNight\_staging\roadmap\w10a"
for p in (W18_DIR, W10A_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

MODE = (os.environ.get("W18_E3_MODE") or "").strip().lower()
ASSET_DIR = "/Game/GN_Character"
ASSET_NAME = "GN_TurnHeadBack"
ASSET_PATH = ASSET_DIR + "/" + ASSET_NAME
SKELETON_PATH = "/Game/GN_Character/GN_Grandpa_Skeleton"
OUT_JSON = os.path.join(W18_DIR, "w18_e3_hood.json")
SHOT_DIR = r"E:\GNight\_staging\shots\w18"
GATE_PNG = os.path.join(SHOT_DIR, "hood_gate_cs03_station.png")

if "--dry" in sys.argv:
    print("w18_e3_hood.py --dry (plan only; no unreal import)")
    print("  modes   : W18_E3_MODE=author | play")
    print("  author  : create %s on %s, 3 keys on 'head'" % (ASSET_PATH, SKELETON_PATH))
    print("            route: unreal.new_object(unreal.AnimDataController)")
    print("                   + set_model(seq.data_model) + add_bone_curve + ")
    print("                   set_bone_track_keys, probed and printed call by call")
    print("  play    : PIE L_HomeDawn -> IsStagedHold() -> play_animation -> ")
    print("            AutomationLibrary.take_high_res_screenshot -> %s" % GATE_PNG)
    raise SystemExit(0)

import unreal                                                   # noqa: E402
import w10a_common as C                                         # noqa: E402

C.NO_AUTORUN = True
import level_probe as LP                                        # noqa: E402


def say(msg=""):
    C.log("W18 E3[%s] | %s" % (MODE or "?", msg))


# --------------------------------------------------------------------- probing
def probe_api():
    """Print exactly which animation symbols this build exposes. Never assume."""
    P = {"has_new_object": hasattr(unreal, "new_object")}
    for name in ("AnimationBlueprintLibrary", "AnimationLibrary",
                 "AnimationDataModel", "AnimDataModel",
                 "AnimationDataController", "AnimDataController",
                 "AnimSequence", "AnimSequenceFactory", "Skeleton"):
        P["has_" + name] = hasattr(unreal, name)
    for cls_name in ("AnimSequence", "AnimationDataModel", "AnimDataModel",
                     "AnimDataController", "AnimationDataController"):
        cls = getattr(unreal, cls_name, None)
        if cls is None:
            continue
        attrs = [a for a in dir(cls) if ("bone" in a.lower() or "track" in a.lower()
                                         or "key" in a.lower() or "model" in a.lower()
                                         or "frame" in a.lower() or "length" in a.lower())]
        P["attrs_" + cls_name] = attrs[:40]
    for k in sorted(P):
        v = P[k]
        say("PROBE %-28s = %s" % (k, v if not isinstance(v, list) else " ".join(v)))
    return P


def anim_asset_tools():
    return unreal.AssetToolsHelpers.get_asset_tools()


def load_or_create_sequence():
    """Reuse when present (BuildToAsset-style discipline: never clobber)."""
    R = {"asset_path": ASSET_PATH}
    existing = C.attempt("load_existing", lambda: unreal.EditorAssetLibrary.load_asset(ASSET_PATH))
    if existing is not None:
        R["created"] = False
        R["reused"] = True
        say("asset already exists -- REUSED, not recreated: %s" % ASSET_PATH)
        return existing, R
    factory = C.attempt("factory", lambda: unreal.AnimSequenceFactory())
    if factory is None:
        R["error"] = "unreal.AnimSequenceFactory is not constructible"
        return None, R
    asset = C.attempt("create_asset", lambda: anim_asset_tools().create_asset(
        ASSET_NAME, ASSET_DIR, unreal.AnimSequence, factory))
    if asset is None:
        R["error"] = ("create_asset returned None -- the name may be taken by an "
                      "asset that would not load")
        return None, R
    R["created"] = True
    say("created %s" % ASSET_PATH)
    return asset, R


def set_skeleton(seq):
    skel = C.attempt("load_skeleton", lambda: unreal.EditorAssetLibrary.load_asset(SKELETON_PATH))
    if skel is None:
        say("SKELETON MISSING at %s" % SKELETON_PATH)
        return {"ok": False, "error": "skeleton not found"}
    ok = C.attempt("set_skeleton", lambda: seq.set_editor_property("skeleton", skel), False)
    back = C.attempt("get_skeleton", lambda: seq.get_editor_property("skeleton"))
    name = C.attempt("skel_name", lambda: back.get_name()) if back is not None else None
    say("set_editor_property('skeleton') -> %r, read back %r" % (ok, name))
    return {"ok": name == "GN_Grandpa_Skeleton", "read_back": name}


def author_head_track(seq):
    """3 keys on `head`: neutral -> tilted back -> neutral.  Every call printed."""
    R = {"route": None, "calls": []}
    dm = C.attempt("data_model", lambda: seq.data_model)
    R["data_model_class"] = type(dm).__name__ if dm is not None else None
    if dm is None:
        R["error"] = "seq.data_model is None -- no model to drive"
        return R
    names = C.attempt("track_names", lambda: [str(x) for x in dm.get_bone_track_names()], [])
    R["tracks_before"] = names

    ctrl_cls = getattr(unreal, "AnimDataController", None)
    R["controller_class"] = getattr(ctrl_cls, "__name__", None)
    if ctrl_cls is None or not hasattr(unreal, "new_object"):
        R["error"] = "no AnimDataController class or no new_object; route ABSENT"
        return R
    ctrl = C.attempt("new_object", lambda: unreal.new_object(ctrl_cls))
    if ctrl is None:
        R["error"] = "unreal.new_object(AnimDataController) returned None"
        return R
    R["controller_created"] = True
    say("new_object(AnimDataController) -> %r" % (ctrl,))

    def call(label, fn):
        v = C.attempt(label, fn)
        R["calls"].append({"call": label, "result": str(v)[:200]})
        say("CALL %-46s -> %r" % (label, v))
        return v

    call("set_model(data_model)", lambda: ctrl.set_model(dm))
    call("open_bracket('w18 hood', False)", lambda: ctrl.open_bracket("w18 hood", False))
    n_frames = call("set_number_of_frames(31)", lambda: ctrl.set_number_of_frames(unreal.FrameNumber(31)))
    if n_frames is None:
        call("set_play_length(1.0)", lambda: ctrl.set_play_length(1.0))
    added = call("add_bone_curve('head')", lambda: ctrl.add_bone_curve("head"))
    if added is False:
        R["error"] = "add_bone_curve('head') returned False"
        return R

    # 3 keys at t=0, 0.5, 1.0 s.  The tilt is a NEGATIVE pitch on `head`
    # (head bone pitches back), 28 degrees, enough to clear the brow from under
    # the hood without shear; the first and last keys are the neutral pose so
    # the clip blends in and out.
    # Quats built from first principles: make_quat is UFUNCTION(BlueprintPure,
    # NativeMakeFunc) (KismetMathLibrary.h:2761-2763), so no axis-angle helper
    # whose name is unverified is needed.
    import math
    q = C.attempt("make_quat_identity", lambda: unreal.MathLibrary.make_quat(0.0, 0.0, 0.0, 1.0))
    half = math.radians(-28.0) / 2.0
    tilt = C.attempt("make_quat_tilt", lambda: unreal.MathLibrary.make_quat(
        math.sin(half), 0.0, 0.0, math.cos(half)))
    if q is None or tilt is None:
        R["error"] = "unreal.MathLibrary.make_quat unavailable"
        return R
    zero = unreal.Vector(0.0, 0.0, 0.0)
    one = unreal.Vector(1.0, 1.0, 1.0)
    pos = [zero, zero, zero]
    rot = [q, tilt, q]
    scl = [one, one, one]
    ok = call("set_bone_track_keys('head', 3 keys)",
              lambda: ctrl.set_bone_track_keys("head", pos, rot, scl))
    call("close_bracket(False)", lambda: ctrl.close_bracket(False))
    R["set_keys_result"] = ok
    return R


def author_mode():
    C.setup_stdout()
    C.ensure_dirs()
    R = {"started": C.iso(), "mode": "author", "asset": ASSET_PATH}
    say("author mode: pid=%s" % os.getpid())
    R["probe"] = probe_api()

    seq, created = load_or_create_sequence()
    R["created"] = created
    if seq is None:
        R["error"] = created.get("error")
        C.write_json(OUT_JSON, R)
        say("FAIL: %s" % R["error"])
        C.log("W18 E3 AUTHOR VERDICT: FAIL")
        C.log("W18 E3 AUTHOR DONE")
        return R

    R["skeleton"] = set_skeleton(seq)
    R["author"] = author_head_track(seq)

    # ---- save + re-read ----
    saved = C.attempt("save", lambda: unreal.EditorAssetLibrary.save_loaded_asset(seq), False)
    R["saved"] = bool(saved)
    say("save_loaded_asset -> %r" % (saved,))
    dm = C.attempt("data_model2", lambda: seq.data_model)
    keys = None
    tracks = []
    if dm is not None:
        tracks = C.attempt("tracks", lambda: [str(x) for x in dm.get_bone_track_names()], [])
        if "head" in tracks:
            keys = C.attempt("keys", lambda: int(dm.get_bone_track_by_name("head").get_number_of_keys()))
    R["tracks_after"] = tracks
    R["head_key_count"] = keys
    say("tracks_after=%s head_key_count=%s" % (tracks, keys))

    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)
    if keys and keys > 0:
        C.log("W18 E3 AUTHOR VERDICT: PASS")
    elif "error" in (R.get("author") or {}):
        say("manual fallback: open %s in the editor, add an AnimSequence on "
            "GN_Grandpa_Skeleton, 3 keys on 'head', pitch -28 at t=0.5, save."
            % ASSET_PATH)
        C.log("W18 E3 AUTHOR VERDICT: UNVERIFIED")
    else:
        C.log("W18 E3 AUTHOR VERDICT: UNVERIFIED")
    C.log("W18 E3 AUTHOR DONE")
    return R


# ------------------------------------------------------------------ play mode
def find_threat(world):
    """Copied from w22_sweep_probe.py:389-408 (measured: one BP_Threat_C_0)."""
    actors = C.attempt("threat_census",
                       lambda: unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Character),
                       [])
    for a in actors:
        cn = C.attempt("cn", lambda: a.get_class().get_name()) or ""
        if "Threat" in cn or "Grandpa" in (C.attempt("an", lambda: a.get_name()) or ""):
            return a
    return actors[0] if len(actors) == 1 else None


def mesh_of(actor):
    smc = C.attempt("mesh_prop", lambda: actor.get_editor_property("mesh"))
    if smc is not None:
        return smc
    return C.attempt("mesh_comp", lambda: actor.get_component_by_class(unreal.SkeletalMeshComponent))


def play_mode():
    C.setup_stdout()
    C.ensure_dirs()
    try:
        os.makedirs(SHOT_DIR, exist_ok=True)
    except OSError:
        pass
    R = {"started": C.iso(), "mode": "play", "clip": ASSET_PATH}
    say("play mode: pid=%s" % os.getpid())

    clip = C.attempt("load_clip", lambda: unreal.EditorAssetLibrary.load_asset(ASSET_PATH))
    R["clip_loaded"] = clip is not None
    if clip is not None:
        dm = C.attempt("dm", lambda: clip.data_model)
        if dm is not None:
            tracks = C.attempt("tracks", lambda: [str(x) for x in dm.get_bone_track_names()], [])
            R["clip_tracks"] = tracks
            if "head" in tracks:
                R["clip_head_keys"] = C.attempt(
                    "keys", lambda: int(dm.get_bone_track_by_name("head").get_number_of_keys()))
    say("clip loaded=%s head_keys=%s" % (R["clip_loaded"], R.get("clip_head_keys")))

    ident = yield from LP.check_identity("L_HomeDawn", do_load=True)
    R["identity"] = ident
    if not ident.get("pass"):
        R["error"] = "HomeDawn identity failed"
        C.write_json(OUT_JSON, R)
        C.log("W18 E3 PLAY VERDICT: FAIL")
        C.log("W18 E3 PLAY DONE")
        return R
    R["pie_route"] = yield from C.start_pie()
    yield from C.wait_game_world(300.0)
    yield from C.wait(3.0)

    world = C.gw()
    if world is None:
        R["error"] = "no game world"
        C.write_json(OUT_JSON, R)
        C.log("W18 E3 PLAY VERDICT: FAIL")
        C.log("W18 E3 PLAY DONE")
        return R

    # ---- wait for the CS_03 staged hold (the finale; may be minutes in) ----
    t0 = time.time()
    threat = None
    hold_seen = False
    while time.time() - t0 < 600.0:
        threat = find_threat(world) or threat
        if threat is not None:
            st = C.attempt("staged", lambda: bool(threat.is_staged_hold()), None)
            if st:
                hold_seen = True
                break
        yield from C.wait(1.0)
    R["hold_seen"] = hold_seen
    R["hold_wait_s"] = round(time.time() - t0, 2)
    say("staged hold seen=%s after %.1fs" % (hold_seen, R["hold_wait_s"]))
    if not hold_seen or threat is None:
        R["error"] = "staged hold NOT observed; nothing to frame"
        C.write_json(OUT_JSON, R)
        C.log("W18 E3 PLAY VERDICT: UNVERIFIED")
        C.log("W18 E3 PLAY DONE")
        return R

    mesh = mesh_of(threat)
    R["threat"] = C.attempt("threat_name", lambda: threat.get_name())
    R["mesh"] = C.attempt("mesh_name", lambda: mesh.get_name()) if mesh else None
    played = None
    if mesh is not None and clip is not None:
        played = C.attempt("play_animation", lambda: mesh.play_animation(clip, False))
    R["play_animation"] = played
    say("play_animation(%s) -> %r on mesh %s" % (ASSET_NAME, played, R["mesh"]))
    yield from C.wait(0.45)             # mid-clip: the tilt key sits at t=0.5 s

    # ---- ONE high-res frame, native read is the gate ----
    task = C.attempt("screenshot", lambda: unreal.AutomationLibrary.take_high_res_screenshot(
        1280, 720, GATE_PNG))
    R["screenshot_task"] = str(task)[:120]
    deadline = time.time() + 20.0
    while time.time() < deadline and not os.path.exists(GATE_PNG):
        yield from C.wait(0.5)
    R["png_exists"] = os.path.exists(GATE_PNG)
    R["png_path"] = GATE_PNG
    R["png_bytes"] = os.path.getsize(GATE_PNG) if R["png_exists"] else 0
    say("png exists=%s bytes=%s" % (R["png_exists"], R["png_bytes"]))

    try:
        R["pie_stop"] = yield from C.stop_pie()
        yield from C.wait_no_game_world(180.0)
    except Exception as exc:                                    # noqa: BLE001
        R["pie_stop"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)
    if R["png_exists"] and played is not False and (R.get("clip_head_keys") or 0) > 0:
        C.log("W18 E3 PLAY VERDICT: PASS")
    else:
        C.log("W18 E3 PLAY VERDICT: UNVERIFIED")
    C.log("W18 E3 PLAY DONE")
    return R


if __name__ == "__main__":
    if MODE == "author":
        author_mode()
    elif MODE == "play":
        C.Pump(play_mode(), "w18_e3_play").start()
    else:
        C.setup_stdout()
        C.log("W18 E3 | W18_E3_MODE must be 'author' or 'play'; got %r" % MODE)
        C.log("W18 E3 AUTHOR VERDICT: FAIL")
        C.log("W18 E3 AUTHOR DONE")
