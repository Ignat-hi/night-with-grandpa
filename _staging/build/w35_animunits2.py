"""W35 anim-units probe v2: METRE or CENTIMETRE locals in the 4 shipped AnimSequences?

v1 died on `AnimSequence.get_data_model` (not exposed in 5.8).  v2 introspects the real API
first, then measures through it.  Decides whether the cm36 rig fix (mesh+skeleton -> cm locals,
root scale 1) is compatible with the shipped animations or requires re-exporting them.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_animunits2.json"
FOLDER = "/Game/GN_Character"
ANIMS = ["GN_Grandpa_Anim_GN_Endo_GN_" + s for s in ("Idle", "Walk", "Charge", "Grab")]
BONES = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")
res = {"api": {}, "anims": {}, "errors": []}


def out(m):
    unreal.log("[W41] " + str(m))
    print("[W41] " + str(m), flush=True)


def note(w, m):
    res["errors"].append("%s: %s" % (w, m))


def rnd(v):
    try:
        return [round(float(v.x), 4), round(float(v.y), 4), round(float(v.z), 4)]
    except Exception:  # noqa: BLE001
        return str(v)


out("--- API introspection ---")
for name in ("AnimationBlueprintLibrary", "AnimationLibrary", "AnimationDataController",
             "AnimationDataModel", "Skeleton", "AnimSequence"):
    obj = getattr(unreal, name, None)
    if obj is None:
        res["api"][name] = None
        out("%s: ABSENT" % name)
        continue
    members = [x for x in dir(obj) if not x.startswith("_")]
    res["api"][name] = members
    out("%s: %s" % (name, members))

bl = getattr(unreal, "AnimationBlueprintLibrary", None)


def call(fn, *a, **k):
    return getattr(bl, fn)(*a, **k)


for a in ANIMS:
    d = {"loaded": False}
    obj = unreal.load_asset(FOLDER + "/" + a)
    if obj is None:
        res["anims"][a] = d
        out("%s NOT LOADED" % a)
        continue
    d["loaded"] = True
    per = {}
    if bl is not None:
        for fn in ("get_num_frames", "get_frame_rate"):
            if hasattr(bl, fn):
                try:
                    d[fn.replace("get_", "")] = str(call(fn, obj))
                except Exception as exc:  # noqa: BLE001
                    note(a + "." + fn, "%s: %s" % (type(exc).__name__, exc))
        if hasattr(bl, "get_bone_names"):
            try:
                names = [str(x) for x in call("get_bone_names", obj)]
                d["bone_count"] = len(names)
                d["bones_seen"] = names[:6]
            except Exception as exc:  # noqa: BLE001
                note(a + ".get_bone_names", "%s: %s" % (type(exc).__name__, exc))
        if hasattr(bl, "get_bone_pose_for_frame"):
            for b in BONES:
                try:
                    r = call("get_bone_pose_for_frame", obj, b, 0, True, True, True)
                    entry = {"raw_type": type(r).__name__}
                    if isinstance(r, tuple) and len(r) == 3:
                        entry["t_frame0"] = rnd(r[0])
                        q = r[1]
                        entry["r_frame0"] = [round(float(q.x), 4), round(float(q.y), 4),
                                             round(float(q.z), 4), round(float(q.w), 4)]
                        entry["s_frame0"] = rnd(r[2])
                    else:
                        entry["value"] = str(r)
                    per[b] = entry
                except Exception as exc:  # noqa: BLE001
                    per[b] = "ERR %s: %s" % (type(exc).__name__, exc)
        else:
            note(a, "AnimationBlueprintLibrary.get_bone_pose_for_frame ABSENT")
    else:
        note(a, "AnimationBlueprintLibrary ABSENT")
    d["bones"] = per
    res["anims"][a] = d
    out("%s -> %s" % (a, json.dumps(d, default=str)))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % (res["errors"],))
out("W35_ANIMUNITS2_DONE wrote %s" % OUT)
