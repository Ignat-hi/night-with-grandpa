# Full census of all four levels, because a name in the package NAME TABLE is not
# an actor in the level. AGENTS.md 4 (cutscenes): "a package's NAME TABLE keeps
# every name ever referenced" - a byte scan finds the STRING, the census finds the
# ACTOR, and only one of them can move.
import json
import unreal

OUT = r"E:\GNight\_staging\ladder_census_all_levels.json"
LEVELS = [
    "L_TowerNight",
    "L_ParkNight",
    "L_FactoryNight",
    "L_HomeDawn",
]
NEEDLES = ["adder", "Tower_Ladder", "hatch", "Hatch", "Tank", "Deck", "roof", "Roof"]

report = {}
try:
    for name in LEVELS:
        path = "/Game/GrandpaNight/Maps/{}".format(name)
        unreal.EditorLevelLibrary.load_level(path)
        w = unreal.EditorLevelLibrary.get_editor_world()
        actors = unreal.EditorLevelLibrary.get_all_level_actors()
        names = sorted(set(a.get_name() for a in actors))
        report[name] = {
            "world": w.get_path_name(),
            "count": len(actors),
            "unique_names": len(names),
            "matches": [n for n in names if any(k in n for k in NEEDLES)],
            "all_names": names,
        }
        unreal.log("[LADDERCEN] {} count={} matches={}".format(
            name, len(actors), report[name]["matches"]))
    report["verdict"] = "OK"
except Exception as exc:
    report["verdict"] = "FAIL"
    report["error"] = "{}: {}".format(type(exc).__name__, exc)
    unreal.log_error("[LADDERCEN] FATAL {}".format(report["error"]))
    raise
finally:
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)