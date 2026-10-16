"""W33 factory spotlight re-aim. Runs under -ExecutePythonScript (full unreal API).

Fixes the live map counterpart of the Rotator sweep items #1/#2: ceiling task
SpotLights placed with tuple (-62,18,0) through positional Rotator(*rot), which
feeds roll=-62/pitch=+18 (aimed above horizontal) instead of the intended
pitch=-62/yaw=18 (62 deg down at the machine below).

Scope: L_FactoryNight ONLY. Actors whose rotation reads (roll ~-62, pitch ~+18)
get (roll 0, pitch -62, yaw 18); everything else is read-only. Positions,
scales, intensities untouched. Map saved at the end; result JSON proves
before/after per actor. No bare except/pass.
"""
import json
import sys

import unreal

MAP = "/Game/GrandpaNight/Maps/L_FactoryNight"
OUT = r"E:\GNight\_staging\w33_factory_spots.json"


def out(m):
    unreal.log("[W33] " + str(m))
    print("[W33] " + str(m), flush=True)


# ---- load ONCE, assert -------------------------------------------------------
ok = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
w = unreal.EditorLevelLibrary.get_editor_world()
wname = w.get_name()
out("load_map returned %s; editor world %s" % (ok, wname))
if wname != "L_FactoryNight":
    raise RuntimeError("editor world is %r, not the factory" % wname)

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = sub.get_all_level_actors()
out("actors enumerated: %d" % len(actors))

res = {"map": wname, "fixed": [], "left": [], "errors": []}
dirty = False
for a in actors:
    try:
        if a.get_class().get_name() != "SpotLight":
            continue
        lab = a.get_actor_label()
        r = a.get_actor_rotation()
        rec = {"label": lab,
               "before": (r.roll, r.pitch, r.yaw)}
        # bug signature: roll ~-62 AND pitch ~+18 (positional splat of (-62,18,0))
        if abs(r.roll + 62.0) < 2.0 and abs(r.pitch - 18.0) < 2.0:
            # modify() lowercase: the binding exposes modify, not Modify
            # (AttributeError measured w33 run 2). Marks actor+package dirty.
            a.modify()
            a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-62.0, yaw=18.0),
                                 False)
            r2 = a.get_actor_rotation()
            rec["after"] = (r2.roll, r2.pitch, r2.yaw)
            if abs(r2.pitch + 62.0) > 0.5 or abs(r2.yaw - 18.0) > 0.5:
                raise RuntimeError("%s read-back mismatch: %s" % (lab, rec["after"]))
            res["fixed"].append(rec)
            dirty = True
            out("FIXED %s %s -> %s" % (lab, rec["before"], rec["after"]))
        else:
            res["left"].append(rec)
    except Exception as exc:  # noqa: BLE001 -- recorded per actor, never swallowed
        res["errors"].append("%s: %s: %s" % (a.get_actor_label(), type(exc).__name__, exc))

out("fixed=%d left=%d errors=%d dirty=%s"
    % (len(res["fixed"]), len(res["left"]), len(res["errors"]), dirty))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)

if dirty:
    n = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    out("save_dirty_packages -> %s" % n)
    res["saved"] = bool(n)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, default=str)
out("DONE")
