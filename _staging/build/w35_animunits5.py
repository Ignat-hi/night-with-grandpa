"""W35 anim-units probe v5: METRE or CENTIMETRE locals in the shipped anims + the skeleton ref pose.

API settled by w35anim3/4 (do not re-derive):
  * library is `unreal.AnimationLibrary` (AnimationBlueprintLibrary is ABSENT).
  * `AnimPose` / `unreal.AnimPoseExtensions` carry the pose accessors:
    get_bone_names, get_bone_pose, get_anim_pose_at_frame, get_anim_pose_at_time, to_dict,
    export_text.  Spaces enum: AnimPoseSpaces.LOCAL / .WORLD.
  * `Skeleton.get_reference_pose()` -> AnimPose.
  * `AnimSequence.data_model` reads None headless; `data_model_interface` reads a real
    AnimationDataModel with 25 bone tracks.
  * `AnimationLibrary.get_bone_pose_for_frame` takes at most 4 arguments (NOT the 6 tried in v4).
  * `get_raw_track_position_data(anim, bone)` returns an EMPTY list (0 keys) for every bone.

v5 reads the pose through `to_dict()` (one call, whole bone table) with `get_bone_pose` as a
cross-check, and evaluates the CONTROL first: the live skeleton ref pose is known to carry the
100 scale, so a successful read of 100 there proves the instrument in this process.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_animunits5.json"
FOLDER = "/Game/GN_Character"
SKEL = FOLDER + "/GN_Grandpa_Skeleton"
ANIMS = ["GN_Grandpa_Anim_GN_Endo_GN_" + s for s in ("Idle", "Walk", "Charge", "Grab")]
BONES = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")
res = {"api": {}, "control": {}, "anims": {}, "errors": []}
APX = unreal.AnimPoseExtensions
LIBS = unreal.AnimationLibrary


def out(m):
    unreal.log("[W44] " + str(m))
    print("[W44] " + str(m), flush=True)


def note(w, m):
    res["errors"].append("%s: %s" % (w, m))


def rnd(v):
    try:
        return [round(float(v.x), 5), round(float(v.y), 5), round(float(v.z), 5)]
    except Exception:  # noqa: BLE001
        return str(v)


def t_summary(t):
    try:
        return {"t": rnd(t.translation), "r": rnd(t.rotation.euler_degrees), "s": rnd(t.scale)}
    except Exception:  # noqa: BLE001
        return str(t)


def probe_pose(label, pose, bones):
    """Read a pose twice: whole-table to_dict, then per-bone get_bone_pose(LOCAL)."""
    d = {}
    if pose is None:
        return {"pose": None}
    try:
        d["valid"] = bool(pose.is_valid())
    except Exception as exc:  # noqa: BLE001
        note(label + ".is_valid", "%s: %s" % (type(exc).__name__, exc))
    try:
        d["names_n"] = len(list(pose.get_bone_names()))
    except Exception as exc:  # noqa: BLE001
        note(label + ".get_bone_names", "%s: %s" % (type(exc).__name__, exc))
    try:
        dd = pose.to_dict()
        d["to_dict_keys"] = sorted(str(k) for k in dd.keys())[:12] if hasattr(dd, "keys") else str(type(dd))
        d["to_dict"] = dd if isinstance(dd, (dict, list)) else str(dd)
    except Exception as exc:  # noqa: BLE001
        note(label + ".to_dict", "%s: %s" % (type(exc).__name__, exc))
    try:
        d["export_text"] = str(pose.export_text())[:1200]
    except Exception as exc:  # noqa: BLE001
        note(label + ".export_text", "%s: %s" % (type(exc).__name__, exc))
    rows = {}
    for sp_name in ("LOCAL", "WORLD"):
        sp = getattr(unreal.AnimPoseSpaces, sp_name, None)
        if sp is None:
            continue
        per = {}
        for b in bones:
            got = None
            for owner, nm, args in ((APX, "get_bone_pose", (pose, b, sp)),
                                    (pose, "get_bone_pose", (b, sp)),
                                    (APX, "get_bone_pose", (pose, b))):
                if owner is None or not hasattr(owner, nm):
                    continue
                try:
                    got = t_summary(getattr(owner, nm)(*args))
                    break
                except Exception:  # noqa: BLE001
                    continue
            per[b] = got if got is not None else "unreadable"
        rows[sp_name] = per
    d["by_space"] = rows
    return d


# ---- control ---------------------------------------------------------------------------------
skel = unreal.load_asset(SKEL)
ctl = {}
try:
    ctl = probe_pose("control.ref_pose", skel.get_reference_pose(), BONES)
except Exception as exc:  # noqa: BLE001
    note("control.get_reference_pose", "%s: %s" % (type(exc).__name__, exc))
res["control"] = ctl
loc = ctl.get("by_space", {}).get("LOCAL", {})
bad = []
for b, r in loc.items():
    if isinstance(r, dict) and isinstance(r.get("s"), list):
        if abs(r["s"][0] - 1.0) > 1e-3:
            bad.append([b, r["s"]])
ctl["bad_scales_local"] = bad
control_ok = any(b == "GN_Endo" and abs(s[0] - 100.0) < 1e-2 for b, s in bad)
ctl["control_ok"] = control_ok
out("CONTROL names=%s LOCAL bad=%s CONTROL_OK=%s" % (ctl.get("names_n"), bad, control_ok))
out("CONTROL to_dict=%s" % (json.dumps(ctl.get("to_dict"), default=str)[:600],))

# ---- anims -----------------------------------------------------------------------------------
for a in ANIMS:
    d = {}
    obj = unreal.load_asset(FOLDER + "/" + a)
    if obj is None:
        res["anims"][a] = {"loaded": False}
        out("%s NOT LOADED" % a)
        continue
    d["loaded"] = True
    try:
        di = obj.data_model_interface
        names = [str(x) for x in di.get_bone_track_names()]
        d["tracks"] = len(names)
        d["tracks_head"] = names[:8]
        e = {}
        for b in BONES:
            try:
                tr = di.get_bone_track_by_name(b)
                e[b] = {"keys": int(tr.get_number_of_keys())}
            except Exception as exc:  # noqa: BLE001
                e[b] = "ERR %s" % type(exc).__name__
        d["track_keys"] = e
    except Exception as exc:  # noqa: BLE001
        note(a + ".data_model_interface", "%s: %s" % (type(exc).__name__, exc))
    for frame in (0, None):
        tag = "f0" if frame == 0 else "fmid"
        try:
            n = int(LIBS.get_num_frames(obj))
            fr = 0 if frame == 0 else max(0, n // 2)
            pose = APX.get_anim_pose_at_frame(obj, fr)
            d[tag] = {"frame": fr, "n": n}
            d[tag].update(probe_pose("%s.%s" % (a, tag), pose, BONES))
        except Exception as exc:  # noqa: BLE001
            note("%s.%s.get_anim_pose_at_frame" % (a, tag), "%s: %s" % (type(exc).__name__, exc))
    try:
        bp = LIBS.get_bone_pose_for_frame(obj, "pelvis", 0, True)
        d["lib_pose4_pelvis"] = t_summary(bp) if bp is not None else str(bp)
    except Exception as exc:  # noqa: BLE001
        note(a + ".get_bone_pose_for_frame4", "%s: %s" % (type(exc).__name__, exc))
    res["anims"][a] = d
    lp = d.get("f0", {}).get("by_space", {}).get("LOCAL", {})
    out("%s f0 LOCAL: %s" % (a, json.dumps({k: lp.get(k) for k in BONES}, default=str)))
    out("%s f0 export_text=%s" % (a, str(d.get("f0", {}).get("export_text"))[:400]))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % (res["errors"],))
out("W35_ANIMUNITS5_DONE wrote %s" % OUT)
