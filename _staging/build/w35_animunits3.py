"""W35 anim-units probe v3: METRE or CENTIMETRE locals in the 4 shipped AnimSequences?

Real API (measured in w35anim2, do not re-derive):
  * `unreal.AnimationLibrary` carries get_raw_track_position_data / get_bone_pose_for_frame /
    get_num_frames / is_root_motion_enabled.  `unreal.AnimationBlueprintLibrary` is ABSENT.
  * `unreal.AnimSequence.data_model` is a PROPERTY (not a method); `.get_data_model` does not exist.
  * `unreal.AnimationDataModel` carries get_bone_track_names / get_bone_track_by_name /
    get_number_of_keys.
  * `unreal.Skeleton.get_reference_pose` works.

Positive control runs first: the LIVE skeleton ref pose is KNOWN to carry bad_scales
[['GN_Endo', 100.0]] (measured in w35_apply_cm36).  If the instrument reads that here, the
instrument is proven in THIS process before any conclusion is drawn from it.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_animunits3.json"
FOLDER = "/Game/GN_Character"
SKEL = FOLDER + "/GN_Grandpa_Skeleton"
MESH = FOLDER + "/GN_Grandpa_v43"
ANIMS = ["GN_Grandpa_Anim_GN_Endo_GN_" + s for s in ("Idle", "Walk", "Charge", "Grab")]
BONES = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "spine_03", "neck", "head")
res = {"control": {}, "anims": {}, "errors": []}


def out(m):
    unreal.log("[W42] " + str(m))
    print("[W42] " + str(m), flush=True)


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


AL = unreal.AnimationLibrary

# ---- gate 0: positive control, proves the instrument reads a KNOWN value -------------------
skel = unreal.load_asset(SKEL)
ctl = {"skel_loaded": skel is not None}
try:
    rp = skel.get_reference_pose()
    rows = [(str(r[0]), rnd(r[1].translation), rnd(r[1].scale)) for r in rp]
    ctl["n_bones"] = len(rows)
    ctl["bad_scales"] = [[n, s[0]] for n, _t, s in rows if s and abs(s[0] - 1.0) > 1e-3]
    ctl["GN_Endo"] = [n for n, _t, _s in rows if n == "GN_Endo"]
    ctl["sample"] = rows[:3]
except Exception as exc:  # noqa: BLE001
    note("control.ref_pose", "%s: %s" % (type(exc).__name__, exc))
res["control"] = ctl
out("CONTROL skeleton=%s bones=%s bad_scales=%s" % (ctl.get("n_bones"), ctl.get("sample"),
                                                   ctl.get("bad_scales")))
CONTROL_OK = bool(ctl.get("bad_scales")) and abs(ctl["bad_scales"][0][1] - 100.0) < 1e-2
out("CONTROL_OK=%s (instrument proven: reads the KNOWN 100 scale)" % CONTROL_OK)

mesh = unreal.load_asset(MESH)
try:
    ctl["mesh_skeleton"] = str(mesh.get_editor_property("skeleton").get_path_name())
except Exception as exc:  # noqa: BLE001
    note("mesh.skeleton", "%s: %s" % (type(exc).__name__, exc))

for a in ANIMS:
    d = {"loaded": False}
    obj = unreal.load_asset(FOLDER + "/" + a)
    if obj is None:
        res["anims"][a] = d
        out("%s NOT LOADED" % a)
        continue
    d["loaded"] = True
    for fn, key in (("get_num_frames", "num_frames"), ("get_sequence_length", "length"),
                    ("is_root_motion_enabled", "root_motion")):
        try:
            d[key] = str(getattr(AL, fn)(obj))
        except Exception as exc:  # noqa: BLE001
            note(a + "." + fn, "%s: %s" % (type(exc).__name__, exc))
    try:
        d["skeleton"] = str(obj.get_skeleton().get_path_name())
    except Exception as exc:  # noqa: BLE001
        note(a + ".get_skeleton", "%s: %s" % (type(exc).__name__, exc))

    per = {}
    try:
        dm = obj.data_model
        d["dm_class"] = type(dm).__name__
        names = [str(x) for x in dm.get_bone_track_names()]
        d["bone_track_count"] = len(names)
        for b in BONES:
            e = {}
            if b in names:
                try:
                    e["keys"] = int(dm.get_bone_track_by_name(b).get_number_of_keys())
                except Exception as exc:  # noqa: BLE001
                    note("%s.%s.dm_keys" % (a, b), "%s: %s" % (type(exc).__name__, exc))
            else:
                e["dm_absent"] = True
            try:
                raw = AL.get_raw_track_position_data(obj, b)
                e["raw_class"] = type(raw).__name__
                e["raw_n"] = len(raw)
                if len(raw):
                    e["raw0"] = rnd(raw[0])
                    e["rawmid"] = rnd(raw[len(raw) // 2])
            except Exception as exc:  # noqa: BLE001
                e["raw_err"] = "%s: %s" % (type(exc).__name__, exc)
            try:
                bp = AL.get_bone_pose_for_frame(obj, b, 0, True, True, True)
                if isinstance(bp, tuple) and len(bp) == 3:
                    e["pose_t"] = rnd(bp[0])
                    e["pose_r"] = q4(bp[1])
                    e["pose_s"] = rnd(bp[2])
                else:
                    e["pose"] = str(bp)
            except Exception as exc:  # noqa: BLE001
                e["pose_err"] = "%s: %s" % (type(exc).__name__, exc)
            per[b] = e
    except Exception as exc:  # noqa: BLE001
        note(a, "%s: %s" % (type(exc).__name__, exc))
    d["bones"] = per
    res["anims"][a] = d
    out("%s -> %s" % (a, json.dumps(d, default=str)))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % (res["errors"],))
out("W35_ANIMUNITS3_DONE wrote %s" % OUT)
