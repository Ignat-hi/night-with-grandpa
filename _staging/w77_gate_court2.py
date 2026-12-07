# w77_gate_court2.py -- retune the two entrance trees so the WALK does not pass
# through either of them, from OUTSIDE the gate as well as inside.
#
# WHY A SECOND PASS IS NEEDED, and it is the same lesson as the first one:
# w77_gate_court.py moved the fir (AAA_Canopy_14) to (900,-1600) and the spruce
# (AAA_Spruce_02_*) to (400,-1500) to open the court behind the gate. It fixed the
# inside and broke the outside, because the fir's canopy is NOT centred on its
# pivot: its AABB is offset 901 cm WEST of the actor location.
#
#   fir pivot (584,-810)   AABB X[-316.9..761.9] Y[-1104.8..-536]
#                          -> offset -900.9 .. +177.9 in X, -294.8 .. +274.0 in Y
#   fir pivot (900,-1600)  AABB X[  -0.9..1077.9] Y[-1894.8..-1326]
#                          -> its west edge lands ON the x=0 walk axis, so the
#                             player approaching the gate from the south walks
#                             into exactly what he walked into before, one gate
#                             length further out.
#
# MEASURED, not guessed (clearance from the walk axis to the nearest foliage AABB,
# moved transforms applied to _staging/w77_art_probe.json's 289 mesh AABBs):
#   x=0, y=-1400..-1800 : 0 cm  (AAA_Canopy_14)
#   x=40..60, same band : 0 cm
# There is no spawn value that fixes that, exactly as there was none inside.
#
# THE RETUNE, chosen by the same clearance search:
#   AAA_Canopy_14            (900,-1600,0) -> (1200,-1700,0)   west edge 299 cm
#   AAA_Spruce_02_Canopy     (400,-1500,0) -> (-450,-1450,0)   east edge -291 cm
#   AAA_Spruce_02_Trunk      (400,-1500,0) -> (-450,-1450,0)   (must stay with it)
#   PS_Ignat                 (0,-1000,103.1) -> unchanged, re-asserted below
#
# Resulting minimum clearance to the walk axis, x in [-100,+100]:
#   outside (y -2200..-1100) : fir 299, spruce 191       -> >= 191 cm
#   inside  (y -1100..-200)  : AAA_Canopy_12 151 cm      -> >= 151 cm
#
# The two conifers end up flanking the entrance from the apron, one each side.
# The fir overlaps AAA_ApronTree_06's footprint, which is acceptable: it is a
# treeline outside a park fence, not a walk path.
#
# SAVE ORDER IS THE SAME AS w77_gate_court.py AND IS LOAD-BEARING: wait for the
# load-time Recast bake to answer, mutate + RebuildNavigation + verify + save in ONE
# tick (a slate post-tick callback that mutates actors never runs again -- measured
# 2026-11-03), and let the launcher refuse a smaller .umap.

import json
import time

import unreal

MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT = r"E:\GNight\_staging\w77_gate_court2.json"

R = {"map_requested": MAP}
_lines = []


def L(msg):
    _lines.append(str(msg))
    unreal.log("[W77COURT2] " + str(msg))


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
        unreal.log_error("[W77COURT2] dump failed: %r" % (e,))


TESTS = [("plaza", 0.0, 0.0), ("spawn", 0.0, -1000.0), ("outside_approach", 0.0, -1700.0),
         ("threat", 300.0, 900.0), ("west", -1200.0, 600.0), ("east", 1200.0, 600.0)]

MOVES = [
    ("AAA_Canopy_14", (1200.0, -1700.0)),
    ("AAA_Spruce_02_Canopy", (-450.0, -1450.0)),
    ("AAA_Spruce_02_Trunk", (-450.0, -1450.0)),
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
        a.set_actor_location(unreal.Vector(x, y, before[2]), False, False)
        after = v3(a.get_actor_location())
        ok = abs(after[0] - x) < 1.0 and abs(after[1] - y) < 1.0
        did.append({"label": label, "before": before, "after": after, "moved": ok})
        L("MOVE %-24s %s -> %s  moved=%s" % (label, before, after, ok))

    ps = find_actor(SPAWN_LABEL)
    if ps is None:
        did.append({"label": SPAWN_LABEL, "error": "NOT FOUND"})
        L("SPAWN: %s NOT FOUND" % SPAWN_LABEL)
    else:
        before_loc = v3(ps.get_actor_location())
        before_rot = ps.get_actor_rotation()
        ps.set_actor_location(unreal.Vector(SPAWN_XY[0], SPAWN_XY[1], SPAWN_Z), False, False)
        ps.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=SPAWN_YAW), False)
        after_loc = v3(ps.get_actor_location())
        after_rot = ps.get_actor_rotation()
        did.append({"label": SPAWN_LABEL, "before": before_loc,
                    "before_yaw": round(float(before_rot.yaw), 1),
                    "after": after_loc, "after_yaw": round(float(after_rot.yaw), 1)})
        L("SPAWN %-24s %s yaw %.1f -> %s yaw %.1f"
          % (SPAWN_LABEL, before_loc, before_rot.yaw, after_loc, after_rot.yaw))
    R["edits"] = did


def vegetation_aabbs():
    import re
    pat = re.compile(r"Canopy|Tree|Fir|Spruce|Shrub|Decid|Broad|Pine")
    out = []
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
        out.append([o.x - e.x, o.y - e.y, o.x + e.x, o.y + e.y])
    return out


def axis_clearance(boxes, z_lo=40.0, z_hi=240.0):
    """Worst clearance from the walk axis x[-100,100], y -2200..-200, computed from
    the level's OWN live AABBs -- the same metric as the offline sweep, re-measured
    after the move instead of trusted."""
    worst_out, who_out = None, ""
    worst_in, who_in = None, ""
    for i in range(41):
        y = -2200.0 + (2000.0 * i / 40.0)
        for x in (-100.0, -50.0, 0.0, 50.0, 100.0):
            best, who = None, ""
            for b in boxes:
                dx = max(b[0] - x, 0.0, x - b[2])
                dy = max(b[1] - y, 0.0, y - b[3])
                d = (dx * dx + dy * dy) ** 0.5
                if best is None or d < best:
                    best, who = d, b
            if y < -1100.0:
                if worst_out is None or best < worst_out:
                    worst_out, who_out = best, who
            else:
                if worst_in is None or best < worst_in:
                    worst_in, who_in = best, who
    return (round(worst_out, 0) if worst_out is not None else None,
            round(worst_in, 0) if worst_in is not None else None)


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
        L("keep-alive set: %s" % unreal.EditorPythonScripting.get_keep_python_script_alive())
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
    L("projections before: hits=%d err=%s" % (R["hits_before"], err))

    state = {"ticks": 0, "requests": 0, "hits": R["hits_before"], "phase": "waiting"}
    start = time.time()
    handle = [None]

    def do_the_work(reason):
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
        R["axis_clearance_outside_inside_cm"] = axis_clearance(vegetation_aabbs())
        R["finished_because"] = reason
        R["elapsed_s"] = round(time.time() - start, 1)
        R["build_requests"] = state["requests"]
        R["ticks"] = state["ticks"]
        L("post-edit rebake: hits %d -> %d; walk-axis clearance outside/inside = %s cm"
          % (R["hits_before"], R["hits_after"],
             R["axis_clearance_outside_inside_cm"]))

        routes = save_all()
        R["save_routes"] = routes
        L("save routes: %s" % json.dumps(routes))
        R["verdict"] = ("retuned: %d edits, walk-axis clearance outside=%s inside=%s cm, "
                        "nav hits %d -> %d; save reported %s -- the LAUNCHER checks the .umap"
                        % (len(R.get("edits", [])),
                           R["axis_clearance_outside_inside_cm"][0],
                           R["axis_clearance_outside_inside_cm"][1],
                           R["hits_before"], R["hits_after"],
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
