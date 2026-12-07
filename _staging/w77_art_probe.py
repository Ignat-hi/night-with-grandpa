"""
w77_art_probe.py -- READ ONLY. What is physically in front of the player at the two
places the 2026-11-02 fix put him: the spawn, and the gate->plaza corridor.

Nothing here edits or saves. It exists because two packaged frames showed things the
tests cannot see (AGENTS.md 4.1, "a passing assertion is a claim about a field; a render
is the only claim about the screen"):

  * _staging/w76_c_spawn.png   -- a large flat TEAL surface covering the lower-left of
                                  the very first frame of the game;
  * _staging/w76_j_inside_again.png -- walking north through the open gate put the
                                  camera INSIDE a faceted teal mass, whole screen.

Both are at eye height and neither is an actor any test names, so the question "which
actor is that" has to be answered by measuring the level, not by guessing a mesh name.

Method: for every level actor, take its world-space AABB (get_actor_bounds) and test it
against the capsule the camera occupies. AABB intersection is deliberately
conservative -- it reports candidates, and the JSON carries the Z span and the mesh path
so the candidate can be identified rather than assumed.
"""

import unreal
import json

MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/w77_art_probe.json"

# The shipped spawn, from the 2026-11-02 level edit (_staging/w76_park_fix.json).
SPAWN = (-240.0, -1050.0)
PAWN_Z = 101.3          # latched floor datum, _staging/w76_run2.log:1896
# Camera occupies roughly pawn_z-40 .. pawn_z+60 for a 164 cm capsule.
CAM_Z0, CAM_Z1 = 40.0, 180.0

# The corridor the player walks once through the gate: from the opening north to the
# plaza edge. Sampled, not traced -- line_trace_single is broken in the park
# (AGENTS.md 2.5) and project_point_to_navigation needs an explicit extent (trap 6).
CORRIDOR_X = 0.0
CORRIDOR_Y0, CORRIDOR_Y1 = -1400.0, -200.0
CORRIDOR_SAMPLES = 13
CORRIDOR_R = 90.0

R = {}


def L(msg):
    unreal.log("[W77ART] " + str(msg))


def log_err(msg):
    unreal.log_error("[W77ART] " + str(msg))


def AABB(actor):
    try:
        origin, extent = actor.get_actor_bounds(False)
    except Exception as e:
        return None, "bounds raised %r" % (e,)
    return ([origin.x - extent.x, origin.y - extent.y, origin.z - extent.z],
            [origin.x + extent.x, origin.y + extent.y, origin.z + extent.z]), None


def mesh_path(actor):
    try:
        comp = actor.get_component_by_class(unreal.StaticMeshComponent)
        if comp is None:
            return None
        sm = comp.get_editor_property("static_mesh")
        return sm.get_path_name() if sm else None
    except Exception:
        return None


def material_names(actor):
    try:
        comp = actor.get_component_by_class(unreal.StaticMeshComponent)
        if comp is None:
            return []
        out = []
        for m in comp.get_editor_property("override_materials"):
            out.append(m.get_path_name() if m else None)
        if not any(out):
            sm = comp.get_editor_property("static_mesh")
            if sm:
                for m in sm.get_editor_property("static_materials"):
                    out.append(m.material_interface.get_path_name()
                               if m and m.material_interface else None)
        return [m for m in out if m]
    except Exception:
        return []


def planar_dist_to_box(px, py, mn, mx):
    """Distance in XY from a point to an AABB footprint; 0 when inside it."""
    dx = max(mn[0] - px, 0.0, px - mx[0])
    dy = max(mn[1] - py, 0.0, py - mx[1])
    return (dx * dx + dy * dy) ** 0.5


def describe(actor, dist):
    mn, mx = AABB(actor)[0]
    return {
        "label": actor.get_actor_label(),
        "name": actor.get_name(),
        "cls": actor.get_class().get_name(),
        "loc": [round(actor.get_actor_location().x, 1),
                round(actor.get_actor_location().y, 1),
                round(actor.get_actor_location().z, 1)],
        "scale": [round(actor.get_actor_scale3d().x, 3),
                  round(actor.get_actor_scale3d().y, 3),
                  round(actor.get_actor_scale3d().z, 3)],
        "aabb_min": [round(v, 1) for v in mn],
        "aabb_max": [round(v, 1) for v in mx],
        "xy_span": [round(mx[0] - mn[0], 1), round(mx[1] - mn[1], 1)],
        "z_span": round(mx[2] - mn[2], 1),
        "mesh": mesh_path(actor),
        "materials": material_names(actor),
        "dist_xy": round(dist, 1),
    }


def run():
    keep = False
    try:
        keep = unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    except Exception as e:
        log_err("keep-alive unavailable: %r" % (e,))
    R["keep_alive"] = keep

    ok = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
    R["load_map_return"] = bool(ok)
    world = unreal.EditorLevelLibrary.get_editor_world()
    R["assert_1_world_name"] = world.get_name() if world else None
    # `unreal.SystemLibrary.get_map_name` does NOT exist in 5.8 -- measured this run:
    # AttributeError: type object 'SystemLibrary' has no attribute 'get_map_name'.
    # GameplayStatics.get_current_level_name is the exposed equivalent (AGENTS.md 2.5,
    # "assert the map three independent ways").
    try:
        R["assert_2_map_name"] = unreal.GameplayStatics.get_current_level_name(world)
    except Exception as e:
        R["assert_2_map_name"] = "raised %r" % (e,)
    R["assert_3_full_path"] = world.get_path_name() if world else None
    L("map assert: %s | %s | %s" % (R["assert_1_world_name"], R["assert_2_map_name"],
                                    R["assert_3_full_path"]))
    if "L_ParkNight" not in (R["assert_2_map_name"] or ""):
        log_err("WRONG MAP -- refusing to report")
        R["verdict"] = "WRONG MAP"
        return

    # `EditorActorSubsystem.get_all_level_actors()` is an instance method: called on the
    # class it raises "descriptor ... needs an argument" (measured this run), so the
    # subsystem has to be fetched first.
    actor_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(actor_sub.get_all_level_actors())
    R["actor_count"] = len(actors)
    L("actors: %d" % len(actors))

    # ---- 1. what is in the camera capsule at the spawn -----------------------
    near_spawn = []
    at_spawn = []
    for a in actors:
        box, err = AABB(a)
        if box is None:
            continue
        mn, mx = box
        d = planar_dist_to_box(SPAWN[0], SPAWN[1], mn, mx)
        if d <= 700.0 and mx[2] >= CAM_Z0 and mn[2] <= CAM_Z1:
            near_spawn.append(describe(a, d))
        if d <= 70.0 and mx[2] >= CAM_Z0 and mn[2] <= CAM_Z1:
            at_spawn.append(describe(a, d))
    near_spawn.sort(key=lambda e: e["dist_xy"])
    at_spawn.sort(key=lambda e: e["dist_xy"])
    R["at_spawn_capsule"] = at_spawn
    R["near_spawn_700"] = near_spawn
    L("at spawn capsule: %d  near(700cm): %d" % (len(at_spawn), len(near_spawn)))
    for e in at_spawn:
        L("  AT SPAWN %-28s %-42s d=%.0f z=%.0f..%.0f mesh=%s"
          % (e["label"][:28], e["cls"], e["dist_xy"], e["aabb_min"][2],
             e["aabb_max"][2], e["mesh"]))

    # ---- 2. what blocks the gate -> plaza corridor --------------------------
    hits = {}
    for i in range(CORRIDOR_SAMPLES):
        y = CORRIDOR_Y0 + (CORRIDOR_Y1 - CORRIDOR_Y0) * i / float(CORRIDOR_SAMPLES - 1)
        for a in actors:
            box, err = AABB(a)
            if box is None:
                continue
            mn, mx = box
            if mx[2] < 30.0 or mn[2] > 260.0:
                continue                      # not at body/eye height
            d = planar_dist_to_box(CORRIDOR_X, y, mn, mx)
            if d <= CORRIDOR_R:
                key = a.get_name()
                rec = hits.get(key)
                if rec is None:
                    rec = describe(a, d)
                    rec["samples_hit"] = 0
                    rec["first_sample_y"] = round(y, 1)
                    hits[key] = rec
                rec["samples_hit"] += 1
                rec["dist_xy"] = min(rec["dist_xy"], round(d, 1))
    corridor = sorted(hits.values(), key=lambda e: (-e["samples_hit"], e["dist_xy"]))
    R["corridor_blockers"] = corridor
    L("corridor blockers: %d" % len(corridor))
    for e in corridor[:24]:
        L("  CORRIDOR %-30s hits=%d/%d y0=%.0f span=%.0fx%.0f z=%.0f..%.0f mesh=%s"
          % (e["label"][:30], e["samples_hit"], CORRIDOR_SAMPLES, e["first_sample_y"],
             e["xy_span"][0], e["xy_span"][1], e["aabb_min"][2], e["aabb_max"][2],
             e["mesh"]))

    # ---- 3. every static-mesh actor, for an offline clearance search --------
    # The spawn choice has to be made against the WHOLE level, not against the
    # handful of actors that happened to be within 700 cm of the old one.
    every = []
    for a in actors:
        try:
            if not isinstance(a, unreal.StaticMeshActor):
                continue
        except Exception:
            continue
        box, err = AABB(a)
        if box is None:
            continue
        mn, mx = box
        every.append({
            "label": a.get_actor_label(),
            "mesh": mesh_path(a),
            "aabb_min": [round(v, 1) for v in mn],
            "aabb_max": [round(v, 1) for v in mx],
        })
    R["all_mesh_actors"] = every
    L("all static-mesh actors dumped: %d" % len(every))

    # ---- 4. every distinct static mesh in play near either place -----------
    seen = {}
    for e in near_spawn + corridor:
        m = e["mesh"] or "(none)"
        seen[m] = seen.get(m, 0) + 1
    R["mesh_histogram"] = seen
    L("mesh histogram: %s" % json.dumps(seen))

    R["verdict"] = ("read-only probe complete: %d actors, %d in the spawn capsule, "
                    "%d near the spawn, %d corridor blockers"
                    % (len(actors), len(at_spawn), len(near_spawn), len(corridor)))


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
    R["verdict"] = "EXCEPTION"
finally:
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as e:
        log_err("report write failed: %r" % (e,))

try:
    unreal.SystemLibrary.quit_editor()
except Exception as e:
    log_err("quit_editor failed: %r" % (e,))
