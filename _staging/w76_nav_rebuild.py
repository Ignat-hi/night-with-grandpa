# w76_nav_rebuild.py -- bake L_ParkNight's navmesh IN THE EDITOR and SAVE it.
#
# WHY THIS RUN EXISTS (measured, in order)
# ----------------------------------------
# 1. `_staging/w76_park_fix.py` moved the spawn, the gate and the antagonist, then
#    saved the map. The packaged build answered with a red on-screen
#    "NAVMESH NEEDS TO BE REBUILT" and the .umap came back 77 559 B SMALLER
#    (669 675 -> 592 116): the save ran before the load-time bake finished, so no
#    Recast tiles were serialised. Recast is EDITOR-ONLY -- `SupportsNavigationGeneration()`
#    returns `bSupportRebuilding`, false in a game build, which is the exact branch
#    that raises that message (NavigationSystem.cpp:6238-6256). A packaged build can
#    only REPORT this, never repair it. Unbaked = the silent AI blocker.
# 2. First repair attempt called `RebuildNavigation` synchronously from a
#    `-ExecutePythonScript -unattended` run. The log answered:
#        LogNavigationDataBuild: UNavigationSystemV1::Build started...
#        LogNavigation: Warning: UNavigationSystemV1::Build Navigation NOT building
#                       because navigation build is locked (flags: 0x20).
#    `0x20` is `ENavigationBuildLock::AsyncLoadLock` (NavigationSystem.h:110) --
#    "used in editor worlds to prevent automatic update when loading a map using
#    async loading". The script runs before the map finishes async-loading, so the
#    rebuild is refused, and the release path is `ELockRemovalRebuildAction::NoRebuild`
#    (NavigationSystem.cpp:1453), i.e. nothing rebuilds it for you afterwards.
# 3. And `-unattended` closes the editor the moment the script returns -- the first
#    attempt logged its ticker registration and then `LogExit: Editor shut down` at
#    FRAME 4, with the ticker never having run. So: no `-unattended`, and the work
#    happens on a slate post-tick callback, RETRYING the build request until the
#    lock clears. The retry is the point: a single request on a locked system is
#    indistinguishable from a working rebuild until you look at the tiles.
#
# The completion instrument is the navmesh itself, not a clock: a point projected
# onto the navmesh returns None until tiles exist. 6 known-floor points are probed;
# 3 or more responding means the bake answered.

import json
import time

import unreal

MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT = r"E:\GNight\_staging\w76_nav_rebuild.json"

R = {"map_requested": MAP}
_lines = []


def L(msg):
    _lines.append(str(msg))
    unreal.log("[GNNAV] " + str(msg))


def v3(v):
    return [round(float(v.x), 1), round(float(v.y), 1), round(float(v.z), 1)]


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def dump():
    R["notes"] = list(_lines)
    try:
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(R, f, indent=1, default=str)
    except Exception as e:
        unreal.log_error("[GNNAV] dump failed: %r" % (e,))


# every one of these is standing on the park's ground plane
TESTS = [("plaza", 0.0, 0.0), ("spawn", -240.0, -1050.0), ("threat", 300.0, 900.0),
         ("west", -1200.0, 600.0), ("east", 1200.0, 600.0), ("corridor", 0.0, -900.0)]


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


def run():
    # ---- 0. STOP THE AUTO-QUIT ------------------------------------------
    # `-ExecutePythonScript` closes the editor on the very next tick after the
    # script returns unless this flag is set:
    #     EditorPythonExecuter.cpp:74
    #     if (!UEditorPythonScriptingLibrary::GetKeepPythonScriptAlive()) { RequestExit(); return; }
    # and RequestExit() defers `QUIT_EDITOR` (:128). That -- not `-unattended` --
    # is why the two earlier attempts logged `LogExit: Editor shut down` at FRAME 4
    # and their tick callbacks never got a second frame. The bake needs frames, so
    # the editor must survive this script.
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
        L("keep-alive set: %s (without this the editor quits on the next tick)"
          % unreal.EditorPythonScripting.get_keep_python_script_alive())
    except Exception as e:
        L("set_keep_python_script_alive FAILED: %r -- the ticker below cannot work" % (e,))

    w = world()

    cur = unreal.EditorLevelLibrary.get_editor_world().get_name()
    wpath = w.get_path_name()
    R["map_assert"] = {"requested": MAP, "editor_world": cur, "world_name": w.get_name(),
                       "full_path": wpath}
    L("map assert: %s | %s | %s" % (cur, w.get_name(), wpath))
    if "L_ParkNight" not in (cur + w.get_name() + wpath):
        R["verdict"] = "MAP ASSERT FAILED"
        L(R["verdict"])
        dump()
        return

    navdata = [a for a in unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem).get_all_level_actors()
        if a.get_class().get_name() == "RecastNavMesh"]
    R["recast_actors_before"] = [{"name": a.get_name(), "label": a.get_actor_label()}
                                 for a in navdata]
    L("RecastNavMesh actors before: %s" % json.dumps(R["recast_actors_before"]))

    before, err = projections()
    R["projections_before"] = before
    R["projections_before_error"] = err
    L("projections before any bake: %s" % json.dumps(before))

    state = {"ticks": 0, "requests": 0, "hits": 0, "phase": "waiting"}
    start = time.time()
    handle = [None]

    def finish(reason):
        state["phase"] = "saving"
        hits, e2 = projections()
        R["projections_after"] = hits
        R["projections_after_error"] = e2
        R["hits_after"] = sum(1 for h in (hits or []) if h["hit"])
        R["finished_because"] = reason
        R["elapsed_s"] = round(time.time() - start, 1)
        R["build_requests"] = state["requests"]
        R["ticks"] = state["ticks"]
        L("finishing (%s) at tick %d after %d build request(s); %d of %d points on the navmesh"
          % (reason, state["ticks"], state["requests"], R["hits_after"], len(TESTS)))
        routes = save_all()
        R["save_routes"] = routes
        L("save routes: %s" % json.dumps(routes))
        R["verdict"] = ("navmesh hits_after=%d of %d after %d build request(s) in %.1fs; "
                        "save reported %s -- the LAUNCHER checks the .umap on disk"
                        % (R["hits_after"], len(TESTS), state["requests"],
                           R["elapsed_s"], any(v is True for v in routes.values())))
        L(R["verdict"])
        dump()
        try:
            unreal.unregister_slate_post_tick_callback(handle[0])
        except Exception:
            pass
        try:
            unreal.SystemLibrary.quit_editor()
        except Exception as e:
            L("quit_editor raised %r" % (e,))

    def tick(dt):
        try:
            if state["phase"] != "waiting":
                return
            state["ticks"] += 1
            # Ask for the build every ~15 frames. While AsyncLoadLock (0x20) is
            # held the request is REFUSED (NavigationSystem.cpp:3150 in our own
            # log), so retrying is the only way to catch the release; a single
            # request would leave the park unbaked and still report success.
            if state["ticks"] % 15 == 1:
                state["requests"] += 1
                unreal.SystemLibrary.execute_console_command(world(), "RebuildNavigation")
                hits, e = projections()
                if hits is not None:
                    state["hits"] = sum(1 for h in hits if h["hit"])
                    R["projections_live"] = hits
                    dump()
                    L("tick %d request %d: %d of %d on the navmesh"
                      % (state["ticks"], state["requests"], state["hits"], len(TESTS)))
            if state["hits"] >= 3:
                finish("bake answered")
            elif time.time() - start > 240.0:
                finish("240 s ceiling")
        except Exception as e:
            L("tick raised %r" % (e,))
            R["verdict"] = "tick raised %r" % (e,)
            dump()
            state["phase"] = "done"

    handle[0] = unreal.register_slate_post_tick_callback(tick)
    L("post-tick poller registered; waiting for AsyncLoadLock (0x20) to clear")


try:
    run()
    dump()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
    R["verdict"] = "EXCEPTION"
    dump()
