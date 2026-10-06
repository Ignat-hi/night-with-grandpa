# Two questions, one editor round-trip.
#
# 1. TASK 4 PIVOT: every cutscene has a MovieSceneCameraCutTrack with 1 section
#    AND a sequence binding named CS_0N_*_Cam. If the binding is POSSESSABLE it
#    needs a real actor of that name in the level; if the level has none, the
#    binding resolves to null at runtime, SetCameraCut receives CameraObject ==
#    nullptr, and MovieSceneCameraCutGameHandler.cpp:288-299 takes the
#    UnlockIfCameraActor branch. So: does any level actually contain those actors?
#
# 2. TASK 3 READ-BACK: the ladder move was saved to L_TowerNight.umap. Re-open the
#    level FROM DISK and confirm StaticMeshActor_16 sits at y=-300 with its scale
#    and rotation intact. A write that was never persisted reads as a success in
#    the writing process and as nothing at all in the next one.
import json
import unreal

OUT = r"E:\GNight\_staging\cams_and_ladder_verify.json"
LEVELS = ["L_ParkNight", "L_FactoryNight", "L_TowerNight", "L_HomeDawn"]
report = {"cams": {}, "ladder": {}}
try:
    for name in LEVELS:
        unreal.EditorLevelLibrary.load_level("/Game/GrandpaNight/Maps/{}".format(name))
        w = unreal.EditorLevelLibrary.get_editor_world()
        actors = unreal.EditorLevelLibrary.get_all_level_actors()

        cams = []
        for a in actors:
            n = a.get_name()
            cls = a.get_class().get_name()
            if "Cam" in n or "Camera" in cls:
                t = a.get_actor_transform()
                cams.append({
                    "actor": n,
                    "class": cls,
                    "loc": [round(v, 2) for v in (t.translation.x, t.translation.y, t.translation.z)],
                })
        report["cams"][name] = {
            "world": w.get_path_name(),
            "actor_count": len(actors),
            "cams": cams,
        }
        unreal.log("[CAMS] {} actors={} cams={}".format(
            name, len(actors), [c["actor"] for c in cams]))

    # ---- TASK 3 read-back, from the saved package ----
    unreal.EditorLevelLibrary.load_level("/Game/GrandpaNight/Maps/L_TowerNight")
    ladder = None
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if a.get_name() == "StaticMeshActor_16":
            ladder = a
            break
    if ladder is None:
        report["ladder"]["error"] = "StaticMeshActor_16 absent"
    else:
        t = ladder.get_actor_transform()
        r = t.rotation.rotator()
        c = ladder.get_component_by_class(unreal.StaticMeshComponent)
        lb = c.static_mesh.get_bounds()
        wt = c.get_world_transform()
        xs, ys, zs = [], [], []
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    p = wt.transform_location(unreal.Vector(
                        lb.origin.x + sx * lb.box_extent.x,
                        lb.origin.y + sy * lb.box_extent.y,
                        lb.origin.z + sz * lb.box_extent.z))
                    xs.append(p.x); ys.append(p.y); zs.append(p.z)
        report["ladder"] = {
            "mesh": c.static_mesh.get_path_name(),
            "location": [round(t.translation.x, 4), round(t.translation.y, 4), round(t.translation.z, 4)],
            "rotation": {"pitch": round(r.pitch, 6),
                         "yaw": round(((r.yaw + 180) % 360) - 180, 6),
                         "roll": round(r.roll, 6)},
            "scale": [round(t.scale3d.x, 9), round(t.scale3d.y, 9), round(t.scale3d.z, 9)],
            "bmin": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
            "bmax": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
        }
        report["ladder"]["z_span"] = round(max(zs) - min(zs), 3)
        unreal.log("[LADDERRB] {}".format(report["ladder"]))

    report["verdict"] = "OK"
except Exception as exc:
    report["verdict"] = "FAIL"
    report["error"] = "{}: {}".format(type(exc).__name__, exc)
    unreal.log_error("[CAMS] FATAL {}".format(report["error"]))
    raise
finally:
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)