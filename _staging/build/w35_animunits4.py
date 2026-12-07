"""W35 anim-units probe v4: METRE or CENTIMETRE locals in the 4 shipped AnimSequences?

v3 findings (real API, do not re-derive):
  * `unreal.AnimationBlueprintLibrary` ABSENT; the library is `unreal.AnimationLibrary`.
  * `AnimSequence.data_model` exists but reads None headless; `.get_data_model` does not exist.
  * `Skeleton.get_reference_pose()` returns an `AnimPose` (not iterable).
  * anims read fine: Idle 89f/2.967s, Walk 39f/1.300s, Charge 44f/1.467s, Grab 23f/0.767s;
    all root_motion=False; all bound to /Game/GN_Character/GN_Grandpa_Skeleton.
  * v3's empty `bones` dict was MY bug: one shared try around the dm read.

v4 puts every measurement in its OWN guard so one API miss cannot hide the others, and reads the
skeleton ref pose through the AnimPose accessors.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_animunits4.json"
FOLDER = "/Game/GN_Character"
SKEL = FOLDER + "/GN_Grandpa_Skeleton"
ANIMS = ["GN_Grandpa_Anim_GN_Endo_GN_" + s for s in ("Idle", "Walk", "Charge", "Grab")]
BONES = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")
res = {"api": {}, "control": {}, "anims": {}, "errors": []}


def out(m):
    unreal.log("[W43] " + str(m))
    print("[W43] " + str(m), flush=True)


def note(w, m):
    res["errors"].append("%s: %s" % (w, m))


def rnd(v):
    try:
        return [round(float(v.x), 4), round(float(v.y), 4), round(float(v.z), 4)]
    except Exception:  # noqa: BLE001
        return None


def q4(q):
    try:
        return [round(float(q.x), 4), round(float(q.y), 4), round(float(q.z), 4), round(float(q.w), 4)]
    except Exception:  # noqa: BLE001
        return None


def tr_entry(t):
    return {"t": rnd(t.translation), "r": q4(t.rotation), "s": rnd(t.scale)}


AL = unreal.AnimationLibrary
APX = getattr(unreal, "AnimPoseExtensions", None)
res["api"]["AnimPoseExtensions"] = ([x for x in dir(APX) if not x.startswith("_")]
                                    if APX is not None else None)
for e in ("AnimPoseSpaces",):
    o = getattr(unreal, e, None)
    res["api"][e] = [x for x in dir(o) if not x.startswith("_")] if o is not None else None
out("AnimPoseExtensions=%s" % (res["api"]["AnimPoseExtensions"],))
out("AnimPoseSpaces=%s" % (res["api"]["AnimPoseSpaces"],))

# ---- gate 0: positive control on the KNOWN value (live skeleton root scale 100) --------------
skel = unreal.load_asset(SKEL)
ctl = {"skel_loaded": skel is not None}
pose = None
try:
    pose = skel.get_reference_pose()
    ctl["pose_class"] = type(pose).__name__
    ctl["pose_members"] = [x for x in dir(pose) if not x.startswith("_")]
except Exception as exc:  # noqa: BLE001
    note("control.get_reference_pose", "%s: %s" % (type(exc).__name__, exc))
if pose is not None:
    names = []
    try:
        names = [str(x) for x in pose.get_bone_names()]
    except Exception as exc:  # noqa: BLE001
        note("pose.get_bone_names", "%s: %s" % (type(exc).__name__, exc))
    ctl["n_bones"] = len(names)
    ctl["names_head"] = names[:8]
    spaces = []
    for nm in ("LOCAL", "COMPONENT", "WORLD"):
        if hasattr(unreal.AnimPoseSpaces, nm):
            spaces.append(getattr(unreal.AnimPoseSpaces, nm))
    rows = {}
    for b in BONES:
        if b not in names:
            rows[b] = "absent"
            continue
        got = None
        for sp in spaces or [None]:
            for fn_owner, fn_nm in ((pose, "get_bone_transform"), (APX, "get_bone_transform")):
                if fn_owner is None or not hasattr(fn_owner, fn_nm):
                    continue
                try:
                    t = (getattr(fn_owner, fn_nm)(b, sp) if fn_owner is pose
                         else getattr(fn_owner, fn_nm)(pose, b, sp))
                    got = {"space": [x for x in ("LOCAL", "COMPONENT", "WORLD")
                                     if getattr(unreal.AnimPoseSpaces, x, None) is sp] or str(sp)}
                    got.update(tr_entry(t))
                    break
                except Exception:  # noqa: BLE001
                    continue
            if got:
                break
        rows[b] = got or "unreadable"
    ctl["bones"] = rows
    bad = [[b, r["s"][0]] for b, r in rows.items() if isinstance(r, dict) and r.get("s")
           and abs(r["s"][0] - 1.0) > 1e-3]
    ctl["bad_scales"] = bad
    control_ok = bool(bad) and abs(bad[0][1] - 100.0) < 1e-2
    ctl["control_ok"] = control_ok
    out("CONTROL bones=%s bad_scales=%s CONTROL_OK=%s" % (ctl["n_bones"], bad, control_ok))
res["control"] = ctl

# ---- per-anim raw tracks: the unit question ------------------------------------------------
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
        d["dmi_class"] = type(di).__name__ if di is not None else None
        if di is not None:
            try:
                d["dmi_bone_tracks"] = len(list(di.get_bone_track_names()))
            except Exception as exc:  # noqa: BLE001
                note(a + ".dmi.get_bone_track_names", "%s: %s" % (type(exc).__name__, exc))
    except Exception as exc:  # noqa: BLE001
        note(a + ".data_model_interface", "%s: %s" % (type(exc).__name__, exc))

    per = {}
    for b in BONES:
        e = {}
        for fn, tag in (("get_raw_track_position_data", "rawpos"),
                        ("get_raw_track_scale_data", "rawscale")):
            try:
                r = getattr(AL, fn)(obj, b)
                e[tag + "_n"] = len(r)
                if len(r):
                    e[tag + "_0"] = rnd(r[0])
                    e[tag + "_mid"] = rnd(r[len(r) // 2])
                    e[tag + "_last"] = rnd(r[-1])
            except Exception as exc:  # noqa: BLE001
                e[tag + "_err"] = "%s: %s" % (type(exc).__name__, exc)
        try:
            bp = AL.get_bone_pose_for_frame(obj, b, 0, True, True, True)
            if isinstance(bp, tuple) and len(bp) == 3:
                e["pose0"] = tr_entry(unreal.Transform(location=bp[0], rotation=bp[1], scale=bp[2]))
            else:
                e["pose0"] = str(bp)
        except Exception as exc:  # noqa: BLE001
            e["pose_err"] = "%s: %s" % (type(exc).__name__, exc)
        try:
            e["nframes_lib"] = str(AL.get_num_frames(obj))
        except Exception as exc:  # noqa: BLE001
            e["nframes_err"] = "%s: %s" % (type(exc).__name__, exc)
        per[b] = e
    d["bones"] = per
    res["anims"][a] = d
    out("%s -> %s" % (a, json.dumps(d, default=str)))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % (res["errors"],))
out("W35_ANIMUNITS4_DONE wrote %s" % OUT)
