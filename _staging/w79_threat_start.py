# w79_threat_start.py -- move the antagonist's AUTHORED start deeper into the park, so the
# first thing a player meets after the gate is the park and not a jumpscare.
#
# WHY. Measured in the packaged Development build at the new gate-court spawn, twice:
#
#   2026-11-03 13:18  player=(0,-1000,101.3) latched at :1898, threat standing (300,900,116)
#                     at :1751, `night beat jumpscare ... dist_to_threat=219.7cm
#                     attack_distance=220.0cm ... elapsed_s=11.255` at :1935
#   the run before   the same shape, elapsed_s=11.436
#
# 1915 cm between the two actors, covered in 11.2 s, is 171.0 cm/s against a WanderSpeed of
# 170 (GNThreat.h:145). The whole pre-beat night is therefore one straight approach: the
# player is dead 2.2 s after the intro cutscene ends and 49 s before CHASE_1 is due.
#
# This is NOT a regression from the gate-court pass. The old spawn (-240,-1050) was 2023 cm
# from the same anchor - 108 cm further, i.e. less than one second of walking. It is a
# placement defect that no previous receipt measured, because no previous receipt timed a
# catch: w76 proved the pawn spawns and dies; it never asked how long he lasts.
#
# THE CHANGE. One actor, one transform:
#   BP_Threat  (300, 900)  ->  (0, 2600)
# distance to the spawn 1915 cm -> 3600 cm, both inside the park, both on the navmesh
# (verified below by projection, not assumed).
#
# SAVE RECIPE IS THE PROVEN ONE (w77_gate_court.py, 2026-11-03): wait for the load-time
# Recast bake, unregister the post-tick callback FIRST (mutating actors inside it retires
# it), then apply + RebuildNavigation + verify + save in ONE tick. The launcher judges the
# .umap on disk, because a save that beats the bake strips every nav tile.

import json
import time

import unreal

MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT = r"E:\GNight\_staging\w79_threat_start.json"

TARGET_NEW = (0.0, 2600.0)

TESTS = [("plaza", 0.0, 0.0), ("spawn", 0.0, -1000.0), ("threat_old", 300.0, 900.0),
         ("threat_new", TARGET_NEW[0], TARGET_NEW[1]), ("north", 0.0, 4000.0),
         ("west", -1200.0, 600.0), ("east", 1200.0, 600.0)]

R = {}
_lines = []


def L(msg):
    _lines.append(str(msg))
    unreal.log("[W79THREAT] " + str(msg))


def dump():
    R["notes"] = list(_lines)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(R, f, indent=1, default=str)


def v3(v):
    return [round(float(v.x), 1), round(float(v.y), 1), round(float(v.z), 1)]


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def projections():
    w = world()
    extent = unreal.Vector(150.0, 150.0, 300.0)
    hits = []
    for name, x, y in TESTS:
        try:
            got = unreal.NavigationSystemV1.project_point_to_navigation(
                w, unreal.Vector(x, y, 107.0), None, None, extent)
        except Exception as e:
            return None, "raised %r" % (e,)
        hits.append({"name": name, "query": [x, y], "hit": got is not None,
                     "at": v3(got) if got is not None else None})
    return hits, None


def count_hits(hits):
    return sum(1 for h in (hits or []) if h["hit"])


def find_threat():
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        try:
            if "BP_Threat" in a.get_class().get_name():
                return a
        except Exception:
            continue
    return None


def save_all():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    routes = {}
    for label, fn in (
        ("level_editor_subsystem.save_current_level", lambda: les.save_current_level()),
        ("level_editor_subsystem.save_all_dirty_levels", lambda: les.save_all_dirty_levels()),
        ("EditorLoadingAndSavingUtils.save_map",
         lambda: unreal.EditorLoadingAndSavingUtils.save_map(world(), MAP)),
        ("EditorAssetLibrary.save_asset",
         lambda: unreal.EditorAssetLibrary.save_asset(MAP, False)),
    ):
        try:
            routes[label] = bool(fn())
        except Exception as e:
            routes[label] = "raised %r" % (e,)
    return routes


def do_the_work(reason):
    state["phase"] = "working"
    try:
        unreal.unregister_slate_post_tick_callback(handle[0])
    except Exception as e:
        L("unregister raised %r" % (e,))

    t = find_threat()
    if t is None:
        R["verdict"] = "BP_Threat NOT FOUND -- nothing edited"
        L(R["verdict"])
        dump()
        return
    before = v3(t.get_actor_location())
    label = t.get_actor_label()
    t.set_actor_location(unreal.Vector(TARGET_NEW[0], TARGET_NEW[1], before[2]), False, False)
    after = v3(t.get_actor_location())
    R["edit"] = {"label": label, "before": before, "after": after,
                 "moved": abs(after[0] - TARGET_NEW[0]) < 1.0 and abs(after[1] - TARGET_NEW[1]) < 1.0,
                 "distance_to_spawn_before_cm": round(((before[0]) ** 2 + (before[1] + 1000.0) ** 2) ** 0.5, 0),
                 "distance_to_spawn_after_cm": round(((after[0]) ** 2 + (after[1] + 1000.0) ** 2) ** 0.5, 0)}
    L("MOVE %s %s -> %s moved=%s  dist_to_spawn %s -> %s cm"
      % (label, before, after, R["edit"]["moved"],
         R["edit"]["distance_to_spawn_before_cm"], R["edit"]["distance_to_spawn_after_cm"]))
    dump()

    state["requests"] += 1
    unreal.SystemLibrary.execute_console_command(world(), "RebuildNavigation")
    hits2, e2 = projections()
    R["projections_after"] = hits2
    R["hits_after"] = count_hits(hits2)
    R["finished_because"] = reason
    R["elapsed_s"] = round(time.time() - start, 1)
    R["build_requests"] = state["requests"]
    R["ticks"] = state["ticks"]
    L("post-edit rebake: hits %d -> %d err=%s" % (R["hits_before"], R["hits_after"], e2))
    new_hit = [h for h in (hits2 or []) if h["name"] == "threat_new"]
    if not (new_hit and new_hit[0]["hit"]):
        L("WARNING: the new threat anchor does not project onto the navmesh")

    routes = save_all()
    R["save_routes"] = routes
    L("save routes: %s" % json.dumps(routes))
    R["verdict"] = ("threat start moved: %s -> %s, distance to spawn %s -> %s cm, "
                    "threat_new on navmesh=%s, nav hits %d -> %d"
                    % (before, after, R["edit"]["distance_to_spawn_before_cm"],
                       R["edit"]["distance_to_spawn_after_cm"],
                       bool(new_hit and new_hit[0]["hit"]), R["hits_before"], R["hits_after"]))
    L(R["verdict"])
    dump()
    try:
        unreal.SystemLibrary.quit_editor()
    except Exception as e:
        L("quit_editor raised %r" % (e,))


state = {"ticks": 0, "requests": 0, "hits": 0, "phase": "waiting"}
start = time.time()
handle = [None]


def tick(dt):
    try:
        if state["phase"] != "waiting":
            return
        state["ticks"] += 1
        if state["ticks"] % 15 == 1:
            state["requests"] += 1
            unreal.SystemLibrary.execute_console_command(world(), "RebuildNavigation")
            hits, e = projections()
            if hits is not None:
                state["hits"] = count_hits(hits)
                R["projections_live"] = hits
                dump()
                L("tick %d request %d: %d of %d on the navmesh"
                  % (state["ticks"], state["requests"], state["hits"], len(TESTS)))
        if state["hits"] >= 3:
            L("navmesh answered (%d hits) -- doing the work" % state["hits"])
            do_the_work("navmesh answered")
        elif time.time() - start > 240.0:
            state["phase"] = "done"
            R["verdict"] = "TIMEOUT: the navmesh never answered -- nothing was edited"
            L(R["verdict"])
            dump()
            try:
                unreal.unregister_slate_post_tick_callback(handle[0])
            except Exception:
                pass
            try:
                unreal.SystemLibrary.quit_editor()
            except Exception:
                pass
    except Exception as e:
        L("tick raised %r" % (e,))
        R["verdict"] = "tick raised %r" % (e,)
        dump()
        state["phase"] = "done"


def run():
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
        L("keep-alive set: %s" % unreal.EditorPythonScripting.get_keep_python_script_alive())
    except Exception as e:
        L("set_keep_python_script_alive FAILED: %r" % (e,))

    w = world()
    full = w.get_path_name()
    cur = unreal.GameplayStatics.get_current_level_name(w)
    R["map_assert"] = {"requested": MAP, "level_name": cur, "full_path": full}
    L("map assert: %s | %s" % (cur, full))
    if "L_ParkNight" not in (cur + full):
        R["verdict"] = "MAP ASSERT FAILED"
        L(R["verdict"])
        dump()
        return

    before, err = projections()
    R["projections_before"] = before
    R["hits_before"] = count_hits(before)
    L("projections before: hits=%d err=%s" % (R["hits_before"], err))

    handle[0] = unreal.register_slate_post_tick_callback(tick)
    L("post-tick poller registered; waiting for the navmesh to answer")


try:
    run()
    dump()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
    R["verdict"] = "EXCEPTION"
    dump()
