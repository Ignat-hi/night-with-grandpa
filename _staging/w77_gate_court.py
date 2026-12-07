# w77_gate_court.py -- open a court behind the only gate, and stand the player in it.
#
# THE DEFECT THIS ACTS ON (measured 2026-11-03, _staging/w77_art_probe.json):
#
#   The 2026-11-02 fix put the player INSIDE the park and reopened the gate, and the
#   packaged frames then showed the next layer of the same problem in the first frame
#   of the game:
#
#     * PS_Ignat at (-240,-1050) has ZERO clearance to AAA_Canopy_14's foliage AABB
#       (SM_ParkFir, AABB x[-316.9..761.9] y[-1104.8..-536] z[-760.6..243.5]) -- the
#       camera sits inside a conifer's outer branch volume, which is the flat teal
#       surface filling the lower-left of _staging/w76_c_spawn.png;
#     * the gate approach is screened by a spruce planted DEAD CENTRE 300 cm inside
#       the doorway: AAA_Spruce_02_Canopy + AAA_Spruce_02_Trunk at (0,-850),
#       canopy AABB x[-191.8..159.2] y[-1026.8..-649]. Walking north through the gate
#       put the camera inside it -- _staging/w76_j_inside_again.png, whole screen teal;
#     * an exhaustive clearance sweep of the band x[-160..160] y[-1080..-680] found
#       NO point with more than 0 cm to the nearest foliage AABB. The entrance has no
#       clear ground at all, by construction, so no spawn value can fix it.
#
# WHY THIS IS A LEVEL EDIT AND NOT A SPAWN NUDGE: a clearance search over the whole
# interior (_staging/w77_clearance.txt) puts the nearest foliage-free ground at
# (200,-50) -- 206 cm from the plaza centre, i.e. already at the far end of the park.
# The only honest fix is to open the court.
#
# WHAT IT CHANGES (4 actor transforms, nothing else):
#   1. AAA_Canopy_14  (SM_ParkFir)            ( 584,-810,0) -> ( 900,-1600,0)
#   2. AAA_Spruce_02_Canopy (SM_ParkSpruce_Canopy) (0,-850,0) -> (400,-1500,0)
#   3. AAA_Spruce_02_Trunk  (SM_ParkSpruce_Trunk)  (0,-850,0) -> (400,-1500,0)
#      -- the canopy and the trunk are two separate actors that must keep one
#      transform, or the tree comes apart. Both move by the same delta.
#      Both land on the apron OUTSIDE the wall as a pair of entrance trees, which
#      also frames the gate from the south.
#   4. PS_Ignat (-240,-1050,103.1) yaw 90 -> (0,-1000,103.1) yaw 90
#      -- dead centre of the 330 cm doorway (opening x[-165..165], centre +12),
#      110 cm inside the wall's inner face, facing the plaza.
#
# THE SAVE ORDER IS LOAD-BEARING. The 2026-11-02 save ran before the load-time Recast
# bake finished and stripped every nav tile from the package (669 675 -> 592 116 B),
# which a shipped build can only report, never repair. So: wait for the navmesh to
# answer (>= 3 of 6 standing points project), ONLY THEN edit, then request a rebuild
# and wait again, and save last. The launcher additionally refuses a smaller .umap.

import json
import time

import unreal

MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT = r"E:\GNight\_staging\w77_gate_court.json"

R = {"map_requested": MAP}
_lines = []


def L(msg):
    _lines.append(str(msg))
    unreal.log("[W77COURT] " + str(msg))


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
        unreal.log_error("[W77COURT] dump failed: %r" % (e,))


# Standing points. "corridor" at (0,-900) is the one the spruce used to occupy and is
# the closest thing this script has to a control: it must be on the navmesh both before
# and after, because the spruce under it has no collision and moving it may not change
# a single Recast tile. What must NOT happen is the count DROPPING.
TESTS = [("plaza", 0.0, 0.0), ("spawn_new", 0.0, -1000.0), ("threat", 300.0, 900.0),
         ("west", -1200.0, 600.0), ("east", 1200.0, 600.0), ("corridor", 0.0, -900.0)]

MOVES = [
    # (label, new_xy) -- z is preserved from the actor's current location
    ("AAA_Canopy_14", (900.0, -1600.0)),
    ("AAA_Spruce_02_Canopy", (400.0, -1500.0)),
    ("AAA_Spruce_02_Trunk", (400.0, -1500.0)),
]

SPAWN_LABEL = "PS_Ignat"
SPAWN_XY = (0.0, -1000.0)
SPAWN_Z = 103.1
SPAWN_YAW = 90.0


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


def find_actor(label):
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None


def apply_edits():
    did = []
    for label, (x, y) in MOVES:
        a = find_actor(label)
        if a is None:
            did.append({"label": label, "error": "NOT FOUND"})
            L("MOVE %s: NOT FOUND" % label)
            continue
        before = v3(a.get_actor_location())
        # `set_actor_location` returns a HitResult struct here, NOT a bool -- measured
        # 2026-11-03: the first attempt logged
        #   ok=<Struct 'HitResult' (0x...)> {}
        # so the readback below is the only trustworthy success signal.
        a.set_actor_location(unreal.Vector(x, y, before[2]), False, False)
        after = v3(a.get_actor_location())
        did.append({"label": label, "before": before, "after": after,
                    "moved": abs(after[0] - x) < 1.0 and abs(after[1] - y) < 1.0})
        L("MOVE %-24s %s -> %s  moved=%s"
          % (label, before, after, abs(after[0] - x) < 1.0 and abs(after[1] - y) < 1.0))

    ps = find_actor(SPAWN_LABEL)
    if ps is None:
        did.append({"label": SPAWN_LABEL, "error": "NOT FOUND"})
        L("SPAWN: %s NOT FOUND" % SPAWN_LABEL)
    else:
        before_loc = v3(ps.get_actor_location())
        before_rot = ps.get_actor_rotation()
        ps.set_actor_location(unreal.Vector(SPAWN_XY[0], SPAWN_XY[1], SPAWN_Z), False, False)
        ps.set_actor_rotation(
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=SPAWN_YAW), False)
        after_loc = v3(ps.get_actor_location())
        after_rot = ps.get_actor_rotation()
        did.append({"label": SPAWN_LABEL, "before": before_loc,
                    "before_yaw": round(float(before_rot.yaw), 1),
                    "after": after_loc, "after_yaw": round(float(after_rot.yaw), 1)})
        L("SPAWN %-24s %s yaw %.1f -> %s yaw %.1f" %
          (SPAWN_LABEL, before_loc, before_rot.yaw, after_loc, after_rot.yaw))
    R["edits"] = did


def clearance_at(x, y, z_lo=40.0, z_hi=240.0):
    """Nearest vegetation AABB to (x,y), in the eye band. The same metric the offline
    sweep used, so the before/after numbers are comparable."""
    import re
    pat = re.compile(r"Canopy|Tree|Fir|Spruce|Shrub|Decid|Broad|Pine")
    best = None
    who = ""
    for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        try:
            comp = a.get_component_by_class(unreal.StaticMeshComponent)
            sm = comp.get_editor_property("static_mesh") if comp else None
            nm = sm.get_path_name() if sm else ""
        except Exception:
            nm = ""
        if not nm or not pat.search(nm):
            continue
        try:
            o, e = a.get_actor_bounds(False)
        except Exception:
            continue
        if (o.z + e.z) < z_lo or (o.z - e.z) > z_hi:
            continue
        dx = max(o.x - e.x - x, 0.0, x - (o.x + e.x))
        dy = max(o.y - e.y - y, 0.0, y - (o.y + e.y))
        d = (dx * dx + dy * dy) ** 0.5
        if best is None or d < best:
            best, who = d, a.get_actor_label()
    return (round(best, 0) if best is not None else None), who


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
    try:
        unreal.EditorPythonScripting.set_keep_python_script_alive(True)
        L("keep-alive set: %s (the poller needs frames)"
          % unreal.EditorPythonScripting.get_keep_python_script_alive())
    except Exception as e:
        L("set_keep_python_script_alive FAILED: %r" % (e,))

    w = world()
    cur = unreal.EditorLevelLibrary.get_editor_world().get_name()
    R["map_assert"] = {"requested": MAP, "editor_world": cur, "world_name": w.get_name(),
                       "full_path": w.get_path_name()}
    L("map assert: %s | %s | %s" % (cur, w.get_name(), w.get_path_name()))
    if "L_ParkNight" not in (cur + w.get_name() + w.get_path_name()):
        R["verdict"] = "MAP ASSERT FAILED"
        L(R["verdict"])
        dump()
        return

    before, err = projections()
    R["projections_before"] = before
    R["hits_before"] = count_hits(before)
    L("projections before: %s (hits=%d) err=%s" % (json.dumps(before), R["hits_before"], err))
    R["clearance_before"] = clearance_at(*SPAWN_XY)
    L("clearance at the NEW spawn before the move: %s cm (nearest %s)"
      % R["clearance_before"])

    state = {"ticks": 0, "requests": 0, "hits": R["hits_before"], "phase": "waiting"}
    start = time.time()
    handle = [None]

    def do_the_work(reason):
        """Everything that touches the world happens here, in ONE tick.

        MEASURED 2026-11-03, first attempt at this script: the edits were applied inside
        the tick callback and the callback NEVER RAN AGAIN -- the frame counter went
        152 -> 796 with not one further [W77COURT] line, so the rebake/save phases were
        never reached and the level was never saved. Mutating actors from inside a slate
        post-tick apparently retires the callback. So there is no second tick to depend
        on: apply, re-bake (RebuildNavigation executes synchronously in the editor --
        its own log says "total execution time: 0.03s"), verify, and save, all here.
        The callback is unregistered BEFORE the first mutation so a raise cannot leave a
        silently dead ticker behind.
        """
        state["phase"] = "working"
        try:
            unreal.unregister_slate_post_tick_callback(handle[0])
        except Exception as e:
            L("unregister before the edits raised %r" % (e,))

        apply_edits()
        dump()

        state["requests"] += 1
        unreal.SystemLibrary.execute_console_command(world(), "RebuildNavigation")
        hits2, e2 = projections()
        R["projections_after"] = hits2
        R["hits_after"] = count_hits(hits2)
        R["clearance_after"] = clearance_at(*SPAWN_XY)
        R["finished_because"] = reason
        R["elapsed_s"] = round(time.time() - start, 1)
        R["build_requests"] = state["requests"]
        R["ticks"] = state["ticks"]
        L("post-edit rebake: hits %d -> %d; clearance at the new spawn %s -> %s cm"
          % (R["hits_before"], R["hits_after"], R["clearance_before"],
             R["clearance_after"]))

        routes = save_all()
        R["save_routes"] = routes
        L("save routes: %s" % json.dumps(routes))
        R["verdict"] = ("court opened: %d edits, spawn at %s yaw %.0f, nav hits %d -> %d, "
                        "clearance %s -> %s cm; save reported %s -- the LAUNCHER checks "
                        "the .umap on disk"
                        % (len(R.get("edits", [])), SPAWN_XY, SPAWN_YAW,
                           R["hits_before"], R["hits_after"],
                           R["clearance_before"], R["clearance_after"],
                           any(v is True for v in routes.values())))
        L(R["verdict"])
        dump()
        try:
            unreal.SystemLibrary.quit_editor()
        except Exception as e:
            L("quit_editor raised %r" % (e,))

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
                # Tiles are in memory. ONLY NOW is a save safe.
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
