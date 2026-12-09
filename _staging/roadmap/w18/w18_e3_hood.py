"""
w18_e3_hood.py -- editor wave 2, item E3: the HOOD clip and its one PIE frame.

TWO MODES, one file, selected by the environment variable W18_E3_MODE (argv may
not survive a `py` ExecCmd, so the env channel is the one the rebuild_physics_v3
driver established):

  author   create /Game/GN_Character/GN_TurnHeadBack (AnimSequence on
           GN_Grandpa_Skeleton), put 3 keys on the `head` bone, save, re-read.
           nullrhi, -ExecutePythonScript, no PIE.
  play     PIE on L_HomeDawn, start the night with `gn.night.autoplay` (the
           Play row's own call -- it closes the front end, which is what lets
           the endpoint auto-cue CS_03_Dawn), wait for the
           AGNThreat::IsStagedHold() the cutscene stages, play the clip on the
           live threat mesh, take ONE high-res frame, and record it.  RHI, py
           route.  Attempt 2 measured why the night start is REQUIRED: without
           it the world sat in the menu for 600 s and the hold never fired.

WHAT THE GATE IS (p1_3_cap_ruling_brief.md:250-330)
---------------------------------------------------
  one PIE frame at the CS_03 station with the head tilted, opened with native
  Read, showing the hood back and the brow clearly exposed with no visible
  shear; PLUS the AnimSequence exists and its `head` track has keys.  Two
  frames are written because the 720p sequence-camera view puts the head at
  ~60 px (attempt 3, measured): the 720p frame records the composition, and a
  3840x2160 render of the same camera is cropped orchestrator-side for the
  head verdict.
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
  * NO reflected `GetController()` is UFUNCTION-exposed, but the sequence's OWN
    controller is a plain readable property -- `Controller`, UPROPERTY(
    VisibleAnywhere, BlueprintReadOnly) (AnimSequenceBase.h:296-298), measured
    2026-12-09 as `<Object '/Engine/Transient.AnimSequencerController_3'
    Class 'AnimSequencerController'>` -- so no construction is needed at all.
    `unreal.new_object` (PythonScriptPlugin/Private/PyCore.cpp:2588) remains a
    fallback route only.

READBACK: VALUE-LEVEL VERIFICATION IS IMPOSSIBLE FROM PYTHON ON THIS BUILD
-------------------------------------------------------------------------
  Settled 2026-12-09 against engine source, after attempts 5-9 measured an
  empty readback on every run while set_bone_track_keys returned True:
  * The live data model of an AnimSequence here is a UAnimationSequencerDataModel
    whose FBoneAnimationTrack getters are STATIC EMPTY BY DESIGN:
    GetBoneAnimationTracks returns a `static TArray<FBoneAnimationTrack>` that
    is never filled, GetBoneTrackByIndex/ByName return a `static
    FBoneAnimationTrack`, GetBoneTrackIndex/ByName return INDEX_NONE,
    IsValidBoneTrackIndex returns false (AnimSequencerDataModel.cpp:347-378).
    GetNumBoneTracks and GetBoneTrackNames DO work -- they read the FK Control
    Rig section's transform parameter names.
  * EvaluateBoneTrackTransform is not a UFUNCTION (IAnimationDataModel.h:189);
    GetBoneTrackTransform exists on the model but is not script-visible
    (AnimSequencerDataModel.h:94); FAnimationPoseData's constructor is deleted
    (AnimationPoseData.h:22), so get_anim_pose_at_frame cannot be called.
  * UAnimSequencerController::SetBoneTrackKeys returns TRUE even when the inner
    SetBoneCurveKeys fails (AnimSequencerController.cpp:1644-1654 -- the error
    is ReportError'd and the outer call still returns true).  On disk the write
    lands as Euler float channels (:2790/:2866/:2897) or SetDefault constants
    for non-varying channels (:2930), so raw sin/cos quaternion floats are NOT
    expected in the .uasset.
  => the AUTHOR gate reads only what this build can see: asset on
     GN_Grandpa_Skeleton, `head` present in the live track-name list, the write
     call accepted (returned true, no author error), and saved.  The readback
     and the disk byte scan below are recorded evidence, not gates.  CONTENT is
     E3P's render gate -- a passing assertion is a claim about a field, a render
     is the only claim about the screen.

PROJECT-MEASURED API FACTS (w35_animunits3.py:1-9, w35_animunits4.py)
---------------------------------------------------------------------
  * `unreal.AnimationLibrary` exists; `unreal.AnimationBlueprintLibrary` ABSENT.
  * `AnimSequence.data_model` is a PROPERTY; `.get_data_model` does not exist.
  * `unreal.AnimationDataModel` carries get_bone_track_names /
    get_bone_track_by_name / get_number_of_keys.
  * The four shipped clips sit on /Game/GN_Character/GN_Grandpa_Skeleton.

VERDICT
-------
  W18 E3 AUTHOR VERDICT: PASS        asset on GN_Grandpa_Skeleton, `head` in
                                     the live track list, write call accepted,
                                     saved (content: E3P's render, not this)
  W18 E3 AUTHOR VERDICT: UNVERIFIED  any of those four missing
  W18 E3 AUTHOR VERDICT: FAIL        asset could not be created
  W18 E3 PLAY   VERDICT: PASS        hold seen, clip loaded and played on the
                                     live mesh, PNG on disk (look: native Read)
  W18 E3 PLAY   VERDICT: UNVERIFIED  hold not seen, or play refused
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
ASSET_DISK_PATH = os.path.join(r"E:\GNight\Content\GN_Character", ASSET_NAME + ".uasset")
OUT_JSON = os.path.join(W18_DIR, "w18_e3_hood.json")
SHOT_DIR = r"E:\GNight\_staging\shots\w18"
GATE_PNG = os.path.join(SHOT_DIR, "hood_gate_cs03_station.png")
GATE_PNG_HIRES = os.path.join(SHOT_DIR, "hood_gate_cs03_station_4k.png")
# Neutral-pose CONTROL pair (W18_E3_NEUTRAL=1): same flow, same frames, the
# clip NOT played.  The content verdict "brow exposed BY the tilt" is a
# comparison claim, and a single frame cannot settle it -- this is the A/B.
GATE_PNG_NEUTRAL = os.path.join(SHOT_DIR, "hood_gate_cs03_neutral.png")
GATE_PNG_NEUTRAL_4K = os.path.join(SHOT_DIR, "hood_gate_cs03_neutral_4k.png")

if "--dry" in sys.argv:
    print("w18_e3_hood.py --dry (plan only; no unreal import)")
    print("  modes   : W18_E3_MODE=author | play")
    print("  author  : create %s on %s, 3 keys on 'head'" % (ASSET_PATH, SKELETON_PATH))
    print("            route: seq.controller (the sequence's own transient")
    print("                   AnimSequencerController) + add_bone_curve + ")
    print("                   set_bone_track_keys, probed and printed call by call")
    print("  gate    : skeleton + 'head' in track names + write accepted + saved;")
    print("            value readback is impossible on 5.9 (stubbed model)")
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
    # UAnimSequenceFactory::FactoryCreateNew does AnimSequence->SetSkeleton(TargetSkeleton)
    # ONLY when the factory holds one (AnimSequenceFactory.cpp:69-77), and the
    # BlueprintCallable UAssetToolsImpl::CreateAsset goes STRAIGHT to FactoryCreateNew
    # (AssetTools.cpp:1806) -- ConfigureProperties (the modal skeleton picker,
    # AnimSequenceFactory.cpp:31-67) is the interactive-dialog path only.  So the
    # skeleton must be set on the FACTORY INSTANCE before the call.  Attempt 1
    # (2026-12-09 00:53Z) measured the failure without it: `AssetTools: <path> :
    # Unable to retrieve target USkeleton ...` (localized RU), raised from the data
    # model init at FactoryCreateNew:78 when TargetSkeleton was null.
    skel = C.attempt("load_skeleton_for_factory",
                     lambda: unreal.EditorAssetLibrary.load_asset(SKELETON_PATH))
    if skel is None:
        R["error"] = "skeleton missing at %s" % SKELETON_PATH
        return None, R
    R["factory_target_skeleton"] = C.attempt(
        "set_target_skeleton",
        lambda: factory.set_editor_property("target_skeleton", skel) or True)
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
    R: dict = {"route": None, "calls": []}
    # Route note, measured 2026-12-09 01:02Z: `seq.data_model` read None on the
    # freshly created asset because that Python attribute maps the DEPRECATED
    # member (AnimSequenceBase.h:285-287), which the modern path never populates;
    # GetDataModel() returns DataModelInterface.GetInterface()
    # (AnimSequenceBase.cpp:1393-1396).  The LIVE handles are two other
    # BlueprintReadOnly properties, both readable from Python:
    #   DataModelInterface  (AnimSequenceBase.h:289-291) -> `data_model_interface`
    #   Controller          (AnimSequenceBase.h:296-298) -> `controller`
    # The controller is the sequence's OWN transient controller; new_object is
    # only a fallback if the property read fails this build.
    dm = C.attempt("data_model_interface", lambda: seq.data_model_interface)
    R["interface_class"] = type(dm).__name__ if dm is not None else None
    if dm is None:
        dm = C.attempt("data_model", lambda: seq.data_model)
        R["data_model_fallback_class"] = type(dm).__name__ if dm is not None else None
    if dm is None:
        R["error"] = "neither data_model_interface nor data_model readable -- no model"
        return R
    names = C.attempt("track_names", lambda: [str(x) for x in dm.get_bone_track_names()], [])
    R["tracks_before"] = names

    ctrl = C.attempt("controller_prop", lambda: seq.controller)
    R["controller_class"] = type(ctrl).__name__ if ctrl is not None else None
    if ctrl is None:
        ctrl_cls = getattr(unreal, "AnimDataController", None)
        R["fallback_controller_class"] = getattr(ctrl_cls, "__name__", None)
        if ctrl_cls is None or not hasattr(unreal, "new_object"):
            R["error"] = "no controller property, no AnimDataController class; route ABSENT"
            return R
        ctrl = C.attempt("new_object", lambda: unreal.new_object(ctrl_cls))
        if ctrl is None:
            R["error"] = "unreal.new_object(AnimDataController) returned None"
            return R
        say("fallback new_object(AnimDataController) -> %r" % (ctrl,))
        C.attempt("set_model_fallback", lambda: ctrl.set_model(dm))
    else:
        say("seq.controller -> %r (the sequence's own transient controller)" % (ctrl,))

    def call(label, fn):
        v = C.attempt(label, fn)
        R["calls"].append({"call": label, "result": str(v)[:200]})
        say("CALL %-46s -> %r" % (label, v))
        return v

    # No set_model here: the sequence's own controller is already bound to its
    # model, and the fallback route above performed the bind itself.
    call("open_bracket('w18 hood', False)", lambda: ctrl.open_bracket("w18 hood", False))
    n_frames = call("set_number_of_frames(31)", lambda: ctrl.set_number_of_frames(unreal.FrameNumber(31)))
    if n_frames is None:
        call("set_play_length(1.0)", lambda: ctrl.set_play_length(1.0))
    added = call("add_bone_curve('head')", lambda: ctrl.add_bone_curve("head"))
    # Idempotent on rerun: the track already exists on the reused asset (attempt 3
    # saved it with add_bone_curve's identity keys), and AddBoneCurve refuses a
    # duplicate -- that is success for this script, not failure.
    have = C.attempt("track_names2",
                     lambda: [str(x) for x in dm.get_bone_track_names()], [])
    if added is False and "head" not in have:
        R["error"] = "add_bone_curve('head') returned False and the track is absent"
        return R

    # 3 keys at t=0, 0.5, 1.0 s of the 1.0 s clip (SetBoneTrackKeys replaces the
    # track arrays outright -- AnimDataController.cpp:1384-1392 -- and a bone
    # track's keys are spaced uniformly over the play length).  The tilt is a
    # NEGATIVE pitch on `head` (head pitches back), 28 degrees, enough to clear
    # the brow from under the hood; first and last keys are the neutral pose so
    # the clip blends in and out.
    # Quat construction: `unreal.MathLibrary.make_quat` does NOT exist (measured
    # 2026-12-09: `type object 'MathLibrary' has no attribute 'make_quat'`).
    # FQuat's Python constructor routes through the native make
    # (NoExportTypes.h:961 `HasNativeMake=/Script/Engine.KismetMathLibrary.MakeQuat`,
    # KismetMathLibrary.h:2761-2763 `MakeQuat(float X, float Y, float Z, float W)`),
    # so the keyword names are x/y/z/w.  UE pitch is a rotation about Y.
    import math
    q = C.attempt("quat_identity", lambda: unreal.Quat(x=0.0, y=0.0, z=0.0, w=1.0))
    half = math.radians(-28.0) / 2.0
    tilt = C.attempt("quat_tilt", lambda: unreal.Quat(
        x=0.0, y=math.sin(half), z=0.0, w=math.cos(half)))
    if q is None or tilt is None:
        R["error"] = "unreal.Quat constructor unavailable"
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


def byte_scan_asset(path):
    """Measured on-disk evidence for the saved asset -- RECORDED, never gates.

    Absence of raw tilt floats is the expected reading (see 'READBACK' in the
    module docstring): the write lands as MovieScene float channels holding
    Euler degrees, or as SetDefault constants.  The token counts prove the file
    really is the MovieScene/ControlRig shell this stage created; they do not
    prove the value.
    """
    out = {"path": path, "exists": False}
    try:
        with open(path, "rb") as fh:
            blob = fh.read()
    except OSError as exc:
        out["error"] = "%s: %s" % (type(exc).__name__, exc)
        return out
    out["exists"] = True
    out["bytes"] = len(blob)
    for tok in (b"head", b"MovieScene", b"ControlRig", b"Skeleton"):
        out["tok_" + tok.decode("ascii")] = blob.count(tok)
    # fp32 little-endian bit patterns for the authored values, as hex strings.
    # A hex-substring search can only OVER-match (odd nibble alignment), never
    # under-match, so a 0 here is a hard 0.
    hexs = blob.hex()
    for name, pat in (("f32_28", "0000e041"), ("f32_m28", "0000e0c1"),
                      ("f32_14", "00006041"), ("f32_m14", "000060c1"),
                      ("f32_sin14", "60ba77be"), ("f32_cos14", "4d65783f")):
        out["hex_" + name] = hexs.count(pat)
    return out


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
    dm = C.attempt("data_model_interface2", lambda: seq.data_model_interface)
    if dm is None:
        dm = C.attempt("data_model2", lambda: seq.data_model)
    keys = None          # the TRACK's rotational-key count, read from its own data
    tracks = []
    mid_q = None
    first_q = None
    if dm is not None:
        tracks = C.attempt("tracks", lambda: [str(x) for x in dm.get_bone_track_names()], [])
        # Kept ON PURPOSE: this readback records, every run, that the value
        # surface is EMPTY on this build.  The getters probed below are stubbed
        # by design (AnimSequencerDataModel.cpp:347-378) and the one evaluate
        # that would work is not a UFUNCTION -- full citations in the module
        # docstring under 'READBACK'.  GetBoneTrackNames is the only live
        # accessor, and it is what the gate reads.
        n_tracks = C.attempt("num_bone_tracks", lambda: int(dm.get_num_bone_tracks()))
        R["num_bone_tracks"] = n_tracks
        R["dm_class"] = C.attempt("dm_class2", lambda: dm.get_class().get_name())
        # TWO candidate sources for the track struct, because the interface's
        # by-value marshalling loses the payload on this build (measured
        # 2026-12-09: get_bone_track_by_index(0) returned name=None and 0 keys;
        # every deprecated name/index getter returns empty/-1 too).  Source 2 is
        # the UPROPERTY itself: BoneAnimationTracks is
        # UPROPERTY(VisibleAnywhere, BlueprintReadOnly) (AnimDataModel.h:117-118).
        cands = []
        t0 = (C.attempt("track0", lambda: dm.get_bone_track_by_index(0))
              if (n_tracks or 0) >= 1 else None)
        if t0 is not None:
            cands.append(("by_index", t0))
        arr = C.attempt("bone_tracks_prop",
                        lambda: dm.get_editor_property("bone_animation_tracks"))
        if arr:
            for i, e in enumerate(arr):
                cands.append(("prop[%d]" % i, e))
        # The bare UPROPERTY() fields of FRawAnimSequenceTrack are NOT exposed to
        # Python (measured: 'RawAnimSequenceTrack' object has no attribute
        # 'rot_keys'), but URawAnimSequenceTrackExtensions.GetRotationalKeys is
        # UFUNCTION(BlueprintPure, meta=(ScriptMethod)) (AnimTypes.h:954-967).
        for src, tr in cands:
            rot = C.attempt("rot_keys_" + src,
                            lambda tr=tr: tr.internal_track_data.get_rotational_keys())
            if rot:
                R["rot_source"] = src
                keys = len(rot)
                if len(rot) >= 2:
                    m = rot[len(rot) // 2]       # the t=0.5 s key
                    mid_q = dict(
                        (k, C.attempt("q_" + k, lambda k=k: float(getattr(m, k))))
                        for k in ("x", "y", "z", "w"))
                if len(rot) >= 1:
                    e = rot[0]                    # the neutral end key
                    first_q = dict(
                        (k, C.attempt("q0_" + k, lambda k=k: float(getattr(e, k))))
                        for k in ("x", "y", "z", "w"))
                break
    R["track_key_read"] = {"n_rot": keys, "mid": mid_q, "first": first_q}
    R["model_number_of_keys"] = C.attempt("num_keys", lambda: int(dm.get_number_of_keys())) if dm is not None else None
    R["tracks_after"] = tracks
    R["head_key_count"] = keys
    say("tracks_after=%s head_key_count=%s (None/0 is EXPECTED -- 'READBACK' "
        "in the module docstring says why)" % (tracks, keys))

    # On-disk evidence for the asset that was just saved: recorded, not gated.
    R["disk_scan"] = byte_scan_asset(ASSET_DISK_PATH)
    say("disk scan: %r" % ({k: R["disk_scan"].get(k) for k in (
        "exists", "bytes", "tok_head", "tok_MovieScene", "tok_ControlRig",
        "tok_Skeleton", "hex_f32_m28", "hex_f32_sin14")},))

    author = R.get("author") or {}
    ok_write = (author.get("set_keys_result") not in (None, False)
                and not author.get("error"))
    skel_ok = bool((R.get("skeleton") or {}).get("ok"))
    tracks_ok = "head" in tracks
    R["gate"] = {"skel_ok": skel_ok, "tracks_ok": tracks_ok,
                 "ok_write": ok_write, "saved": bool(R.get("saved"))}
    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)
    if skel_ok and tracks_ok and ok_write and R["gate"]["saved"]:
        C.log("W18 E3 AUTHOR VERDICT: PASS")
    else:
        # Naming what failed, because `keys > 0` was satisfiable WITHOUT the
        # write: attempt 3 measured 31 identity keys from add_bone_curve alone
        # while the tilt keys were never submitted, and the old gate called
        # that PASS.  This gate reads only surfaces this build really exposes.
        say("author gate NOT met: skel_ok=%r tracks_ok=%r set_keys_result=%r "
            "error=%r saved=%r" % (skel_ok, tracks_ok,
                                   author.get("set_keys_result"),
                                   author.get("error"), R.get("saved")))
        if author.get("error"):
            say("manual fallback: open %s in the editor, add an AnimSequence on "
                "GN_Grandpa_Skeleton, 3 keys on 'head', pitch -28 at t=0.5, save."
                % ASSET_PATH)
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
        # `clip.data_model` is the DEPRECATED member and reads None (see the
        # author-side note; AnimSequenceBase.h:285-289).  Live handle first.
        dm = C.attempt("dm", lambda: clip.data_model_interface)
        if dm is None:
            dm = C.attempt("dm_deprecated", lambda: clip.data_model)
        if dm is not None:
            tracks = C.attempt("tracks", lambda: [str(x) for x in dm.get_bone_track_names()], [])
            R["clip_tracks"] = tracks
            R["clip_has_head_track"] = "head" in tracks
            # Recorded, not a gate: the by-name key count is stubbed by design
            # on this build (AnimSequencerDataModel.cpp:347-378).
            if "head" in tracks:
                R["clip_head_keys"] = C.attempt(
                    "keys", lambda: int(dm.get_bone_track_by_name("head").get_number_of_keys()))
    say("clip loaded=%s tracks=%s head_keys=%s (keys readback EXPECTED empty)"
        % (R["clip_loaded"], R.get("clip_tracks"), R.get("clip_head_keys")))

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

    # ---- start the night: dismiss the front end, which is what lets the
    # endpoint auto-cue CS_03_Dawn (GNCutsceneEndpoint.cpp:560-594 waits for
    # UGNMenuSystem::IsMenuOpen() to go false, then PlayCutsceneByName), and
    # that cue is the ONLY staging path for the station hold
    # (GNCutsceneEndpoint.cpp:926 GM->StageThreatForCutscene ->
    # GrandpaNightGameMode.cpp:1127 Threat->BeginStagedHold(CS03StageMark,
    # CS03StageYaw)).
    #
    # Attempt 2 measured the cost of omitting this: the world sat in the MENU
    # for the whole 600 s window -- no night, no cue, no hold, UNVERIFIED.  The
    # command itself is documented as the Play row's own call
    # (GNMenuSystem.cpp:3256-3438 "the same call the menu's Play row makes").
    # Route proven in w18_e2_frames.py:263.
    cmd = C.attempt("autoplay", lambda: unreal.SystemLibrary.execute_console_command(
        world, "gn.night.autoplay"))
    R["autoplay_cmd"] = str(cmd)[:120]
    say("issued gn.night.autoplay -> %r" % (cmd,))
    yield from C.wait(2.0)

    def find_endpoint(w):
        actors = C.attempt(
            "endpoint_census",
            lambda: unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor), [])
        for a in actors:
            cn = C.attempt("ecn", lambda a=a: a.get_class().get_name()) or ""
            if "CutsceneEndpoint" in str(cn):
                return a
        return None

    # ---- wait for the CS_03 staged hold ----
    t0 = time.time()
    threat = None
    endpoint = None
    hold_seen = False
    explicit = None
    explicit_at = None
    while time.time() - t0 < 45.0:
        threat = find_threat(world) or threat
        if endpoint is None:
            endpoint = find_endpoint(world)
        if threat is not None:
            t_now = threat      # the lambda captures; getattr keeps it typed-free
            st = C.attempt("staged",
                           lambda: bool(getattr(t_now, "is_staged_hold")()), None)
            if st:
                hold_seen = True
                break
        # Fallback trigger, only after a 6 s grace: an explicit call restarts
        # playback even if the auto-cue already fired, and a restart
        # stop->play releases and re-stages the hold for no benefit.
        if (endpoint is not None and explicit is None
                and time.time() - t0 > 6.0):
            ep = endpoint       # the lambda captures; the loop reassigns the outer name
            explicit = C.attempt(
                "play_cutscene_by_name",
                lambda: bool(ep.play_cutscene_by_name(unreal.Name("CS_03_Dawn"))),
                None)
            explicit_at = round(time.time() - t0, 2)
        yield from C.wait(1.0)
    R["hold_seen"] = hold_seen
    R["hold_wait_s"] = round(time.time() - t0, 2)
    R["endpoint_found"] = endpoint is not None
    R["explicit_cue"] = explicit
    R["explicit_cue_at_s"] = explicit_at
    say("staged hold seen=%s after %.1fs (endpoint=%s explicit_cue=%r @%s)"
        % (hold_seen, R["hold_wait_s"], R["endpoint_found"], explicit, explicit_at))
    if not hold_seen or threat is None:
        R["error"] = "staged hold NOT observed; nothing to frame"
        C.write_json(OUT_JSON, R)
        C.log("W18 E3 PLAY VERDICT: UNVERIFIED")
        C.log("W18 E3 PLAY DONE")
        return R

    mesh = mesh_of(threat)
    R["threat"] = C.attempt("threat_name", lambda: threat.get_name())
    R["mesh"] = C.attempt("mesh_name", lambda: mesh.get_name()) if mesh else None
    neutral = os.environ.get("W18_E3_NEUTRAL") == "1"
    R["neutral_control"] = neutral
    png_a = GATE_PNG_NEUTRAL if neutral else GATE_PNG
    png_b = GATE_PNG_NEUTRAL_4K if neutral else GATE_PNG_HIRES

    def shoot(path, w, h, wait_s, tag):
        # FRESHNESS, not existence: a stale file from a previous run satisfies
        # a bare existence check instantly (measured on attempt 4, where the
        # 720p wait exited on attempt 3's file).  The mtime must ADVANCE.
        before = os.path.getmtime(path) if os.path.exists(path) else 0.0
        t = C.attempt("screenshot_" + tag,
                      lambda: unreal.AutomationLibrary.take_high_res_screenshot(
                          w, h, path))
        deadline = time.time() + wait_s
        while time.time() < deadline and not (
                os.path.exists(path) and os.path.getmtime(path) > before):
            yield from C.wait(0.5)
        fresh = os.path.exists(path) and os.path.getmtime(path) > before
        return t, fresh

    def play_clip(tag):
        if mesh is not None and clip is not None:
            return C.attempt(tag, lambda: mesh.play_animation(clip, False))
        return None

    played = True if neutral else None      # neutral: deliberately not played
    if not neutral:
        played = play_clip("play_animation")
    R["play_animation"] = played
    if neutral:
        say("neutral control: the clip is NOT played (played=%r by design)" % (played,))
    else:
        say("play_animation(%s) -> %r on mesh %s" % (ASSET_NAME, played, R["mesh"]))
    yield from C.wait(0.45)             # mid-clip: the tilt key sits at t=0.5 s
    # Recorded, not a gate: tells the reader WHOSE camera the next frame is.
    # True = the CS_03 sequence camera; False = the cutscene ended under us and
    # the frame is the player view of the station.
    if endpoint is not None:
        ep2 = endpoint
        R["cutscene_playing_at_shot"] = C.attempt(
            "is_playing", lambda: bool(ep2.is_playing()), None)
    say("cutscene playing at shot=%r" % (R.get("cutscene_playing_at_shot"),))

    # ---- ONE 720p frame: composition ----
    task, fresh_a = yield from shoot(png_a, 1280, 720, 20.0, "a")
    R["screenshot_task"] = str(task)[:120]
    R["png_exists"] = fresh_a
    R["png_path"] = png_a
    R["png_bytes"] = os.path.getsize(png_a) if os.path.exists(png_a) else 0
    say("png fresh=%s bytes=%s" % (fresh_a, R["png_bytes"]))

    # ---- SECOND frame at 3840x2160: the 720p head is ~60 px, which cannot
    # certify the content bar (hood back, brow exposed).  The clip is 1.0 s
    # with the 28-degree tilt at its SINGLE mid key (t=0.5 s), so the play
    # call is REPEATED to re-enter that phase -- the hi-res render takes long
    # enough that the first play would already have snapped back to neutral.
    fresh_b = False
    if fresh_a:
        if not neutral:
            R["play_animation_b"] = play_clip("play_animation_b")
            yield from C.wait(0.5)      # onto the t=0.5 s tilt key
        taskb, fresh_b = yield from shoot(png_b, 3840, 2160, 30.0, "b")
        R["screenshot_b_task"] = str(taskb)[:120]
    R["png_b_exists"] = fresh_b
    R["png_b_path"] = png_b
    R["png_b_bytes"] = os.path.getsize(png_b) if os.path.exists(png_b) else 0
    say("hi-res png fresh=%s bytes=%s" % (fresh_b, R["png_b_bytes"]))

    try:
        R["pie_stop"] = yield from C.stop_pie()
        yield from C.wait_no_game_world(180.0)
    except Exception as exc:                                    # noqa: BLE001
        R["pie_stop"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    R["finished"] = C.iso()
    C.write_json(OUT_JSON, R)
    # The gate is the renders + the play call, per 'READBACK' in the docstring:
    # the numeric key readback cannot be part of it on this build, and the
    # 720p frame alone cannot resolve the head, so BOTH frames are required.
    if R["png_exists"] and R.get("png_b_exists") and played is not False:
        C.log("W18 E3 PLAY VERDICT: PASS")
    else:
        say("play gate NOT met: png_exists=%r png_b_exists=%r play_animation=%r"
            % (R["png_exists"], R.get("png_b_exists"), played))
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
