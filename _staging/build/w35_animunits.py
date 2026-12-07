"""W35 anim-units probe: do the 4 shipped AnimSequences carry METRE or CENTIMETRE locals?

Decides the scope of the rig fix.  The mesh+skeleton must move to cm locals with root scale 1
(cm36, measured: fresh import = 25 bones, all scales 1.0, tmax 95.0 cm).  If the anim tracks are
metre-valued (pelvis ~0.95) they only work against the current root-100 skeleton and must be
re-exported; if they are cm (pelvis ~95) or carry no translation keys at all, they survive as-is.
"""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w35_animunits.json"
FOLDER = "/Game/GN_Character"
ANIMS = ["GN_Grandpa_Anim_GN_Endo_GN_" + s for s in ("Idle", "Walk", "Charge", "Grab")]
BONES = ("GN_Endo", "root", "pelvis", "spine_01", "spine_02", "neck", "head")
res = {"anims": {}, "errors": []}


def out(m):
    unreal.log("[W40] " + str(m))
    print("[W40] " + str(m), flush=True)


def note(w, m):
    res["errors"].append("%s: %s" % (w, m))


def tri(v):
    return [round(v.x, 5), round(v.y, 5), round(v.z, 5)]


for a in ANIMS:
    d = {}
    obj = unreal.load_asset(FOLDER + "/" + a)
    if obj is None:
        d["loaded"] = False
        res["anims"][a] = d
        out("%s NOT LOADED" % a)
        continue
    d["loaded"] = True
    try:
        dm = obj.get_data_model()
        d["num_frames"] = dm.get_number_of_frames()
        d["frame_rate"] = round(dm.get_frame_rate().as_decimal(), 4)
        names = [str(x) for x in dm.get_bone_track_names()]
        d["bone_track_count"] = len(names)
        per = {}
        for b in BONES:
            if b not in names:
                per[b] = "absent"
                continue
            try:
                tr = dm.get_bone_track(b)
            except Exception as exc:  # noqa: BLE001
                note(a + "." + b, "%s: %s" % (type(exc).__name__, exc))
                continue
            e = {}
            try:
                e["num_keys"] = tr.get_num_keys()
            except Exception as exc:  # noqa: BLE001
                note(a + "." + b + ".num_keys", "%s: %s" % (type(exc).__name__, exc))
            for kind in ("translation", "rotation", "scale"):
                try:
                    keys = getattr(tr, "get_" + kind + "_keys")()
                    e[kind + "_keys"] = len(keys)
                    if keys:
                        if kind == "translation":
                            e["t_first"] = tri(keys[0].value)
                            e["t_mid"] = tri(keys[len(keys) // 2].value)
                        elif kind == "rotation":
                            q = keys[0].value
                            e["r_first"] = [round(q.x, 4), round(q.y, 4), round(q.z, 4), round(q.w, 4)]
                        else:
                            e["s_first"] = tri(keys[0].value)
                except Exception as exc:  # noqa: BLE001
                    note("%s.%s.%s" % (a, b, kind), "%s: %s" % (type(exc).__name__, exc))
            per[b] = e
        d["bones"] = per
    except Exception as exc:  # noqa: BLE001
        note(a, "%s: %s" % (type(exc).__name__, exc))
    res["anims"][a] = d
    out("%s -> %s" % (a, json.dumps(d, default=str)))

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
out("errors=%s" % (res["errors"],))
out("W35_ANIMUNITS_DONE wrote %s" % OUT)
