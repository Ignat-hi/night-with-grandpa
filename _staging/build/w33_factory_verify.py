"""W33 factory spots verify: fresh-process read-back. READ-ONLY, no save."""
import json
import sys

import unreal

MAP = "/Game/GrandpaNight/Maps/L_FactoryNight"
OUT = r"E:\GNight\_staging\w33_factory_verify.json"


def out(m):
    unreal.log("[W33V] " + str(m))
    print("[W33V] " + str(m), flush=True)


unreal.EditorLoadingAndSavingUtils.load_map(MAP)
w = unreal.EditorLevelLibrary.get_editor_world()
if w.get_name() != "L_FactoryNight":
    raise RuntimeError("wrong world %r" % w.get_name())
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
res = {"spots": []}
for a in sub.get_all_level_actors():
    try:
        if a.get_class().get_name() != "SpotLight":
            continue
        lab = a.get_actor_label()
        if "Task" not in lab:
            continue
        r = a.get_actor_rotation()
        ok = abs(r.roll) < 0.5 and abs(r.pitch + 62.0) < 0.5 and abs(r.yaw - 18.0) < 0.5
        res["spots"].append({"label": lab, "rot": (r.roll, r.pitch, r.yaw),
                             "ok": bool(ok)})
        out("%s rot=%s ok=%s" % (lab, (round(r.roll, 2), round(r.pitch, 2), round(r.yaw, 2)), ok))
    except Exception as exc:  # noqa: BLE001
        res["spots"].append({"label": lab, "error": type(exc).__name__})
res["all_ok"] = all(s.get("ok") for s in res["spots"]) and len(res["spots"]) == 6
out("ALL_OK=%s n=%d" % (res["all_ok"], len(res["spots"])))
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, default=str)
if not res["all_ok"]:
    raise RuntimeError("verification failed")
out("VERIFY DONE")
