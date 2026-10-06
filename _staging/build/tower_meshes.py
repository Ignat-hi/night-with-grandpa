# The tower level has 76 anonymous StaticMeshActor_N and 8 TargetPoint_N, so the
# actor name is not the only question - WHAT IS THE LADDER, AS GEOMETRY?
# This resolves every mesh asset and every transform so the climb route can be
# checked against real data instead of a name that only exists in the name table.
import json
import unreal

OUT = r"E:\GNight\_staging\tower_meshes_and_points.json"

report = {"meshes": [], "points": []}
try:
    unreal.EditorLevelLibrary.load_level("/Game/GrandpaNight/Maps/L_TowerNight")
    w = unreal.EditorLevelLibrary.get_editor_world()
    report["world"] = w.get_path_name()

    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        n = a.get_name()
        t = a.get_actor_transform()
        loc = [round(v, 2) for v in (t.translation.x, t.translation.y, t.translation.z)]

        if n.startswith("StaticMeshActor"):
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            mesh = None
            if comp:
                m = comp.static_mesh
                mesh = m.get_path_name() if m else None
            report["meshes"].append({
                "actor": n,
                "mesh": mesh,
                "loc": loc,
                "scale": [round(v, 4) for v in (t.scale3d.x, t.scale3d.y, t.scale3d.z)],
            })
        elif n.startswith("TargetPoint"):
            report["points"].append({"actor": n, "loc": loc})

    report["verdict"] = "OK"
    # One summary line per distinct mesh asset, so the shape of the level is
    # readable without paging 76 rows.
    seen = {}
    for m in report["meshes"]:
        key = m["mesh"] or "(none)"
        seen.setdefault(key, []).append(m["actor"])
    report["mesh_summary"] = {k: len(v) for k, v in sorted(seen.items())}
    unreal.log("[TOWERMESH] {} meshes, {} distinct assets".format(
        len(report["meshes"]), len(report["mesh_summary"])))
    for k in sorted(report["mesh_summary"]):
        unreal.log("[TOWERMESH]   {:>3} x {}".format(report["mesh_summary"][k], k))
    unreal.log("[TOWERMESH] TargetPoints: {}".format(report["points"]))
except Exception as exc:
    report["verdict"] = "FAIL"
    report["error"] = "{}: {}".format(type(exc).__name__, exc)
    unreal.log_error("[TOWERMESH] FATAL {}".format(report["error"]))
    raise
finally:
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)