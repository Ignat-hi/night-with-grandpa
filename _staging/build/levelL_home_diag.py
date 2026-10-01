"""
levelL_home_diag.py - WHY does L_HomeDawn report no floor?

THE PUZZLE
  runT_home.log:2667 probed L_HomeDawn with a Visibility line trace from
  z=+6000 to z=-800 across x,y in [-4000,4000] step 200:
      tested=1681 histogram={"no-floor": 1681} accepted=0 surfaces=0
  i.e. ZERO Visibility-collision hits anywhere in an 80 m square.

  BUT the pawn demonstrably exists and does not fall:
      runS_home.log:6558  chase start beat=CHASE_1_YardSprint elapsed=60.0s
        player=(-94,-10,80) threat=(85,247,348) contact=413cm
  60 s of free fall cannot end at z=80. So something holds the pawn up that a
  Visibility trace does not see.

  Two candidate explanations, and they imply OPPOSITE verdicts:
    (a) no collision at all -> the pawn is frozen/unphysically held, Home is
        not walkable, and no PlayerStart can be justified;
    (b) collision exists but on channels other than Visibility -> Home HAS
        floor, a PlayerStart at (-94,-10,80) IS justifiable, and Home can be
        made playable.

So this pass measures, per trace channel and per mesh, which of the two it is.
No placement, no save - diagnosis only.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/levelL_home_diag.json"
MAP = "/Game/GrandpaNight/Maps/L_HomeDawn"
PAWN = (-94.0, -10.0)
Z_START = 6000.0
Z_END = -800.0

R = {"notes": [], "package": MAP, "pawn_xy": list(PAWN)}


def L(m):
    unreal.log("[HDIAG] " + str(m))
    R["notes"].append(str(m))


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def chan_name(i):
    n = "TRACE_TYPE_QUERY%d" % (i + 1)
    return getattr(unreal.TraceTypeQuery, n, None)


def trace(w, x, y, tq, complex_=True):
    res = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, Z_START), unreal.Vector(x, y, Z_END),
        tq, complex_, [], unreal.DrawDebugTrace.NONE, True)
    hr = res[1] if isinstance(res, (tuple, list)) else res
    hit = bool(hr.blocking_hit) if hasattr(hr, "blocking_hit") else False
    if not hit:
        return None
    try:
        return {"z": round(hr.location.z, 1),
                "normal_z": round(hr.impact_normal.z, 4),
                "distance": round(hr.distance, 1)}
    except Exception:
        return {"raw": str(hr)[:120]}


def mesh_inventory():
    out = []
    subs = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for a in subs.get_all_level_actors():
        try:
            if not isinstance(a, unreal.StaticMeshActor):
                continue
        except Exception:
            continue
        rec = {"actor": a.get_name(),
               "loc": [round(a.get_actor_location().x, 1),
                       round(a.get_actor_location().y, 1),
                       round(a.get_actor_location().z, 1)]}
        try:
            comps = a.get_components_by_class(unreal.StaticMeshComponent)
            c = comps[0] if comps else None
            if c is not None:
                rec["collision_enabled"] = str(c.get_collision_enabled())
                rec["collision_profile"] = str(c.get_collision_profile_name())
                rec["object_type"] = str(c.get_collision_object_type())
                rec["can_ever_affect_navigation"] = \
                    bool(c.get_can_ever_affect_navigation())
                sm = c.static_mesh
                if sm is not None:
                    bb = sm.get_bounds()
                    rec["mesh"] = sm.get_name()
                    rec["mesh_origin"] = [round(bb.origin.x, 1),
                                          round(bb.origin.y, 1),
                                          round(bb.origin.z, 1)]
                    rec["mesh_box_extent"] = [round(bb.box_extent.x, 1),
                                              round(bb.box_extent.y, 1),
                                              round(bb.box_extent.z, 1)]
        except Exception as e:
            rec["error"] = str(e)[:150]
        out.append(rec)
    return out


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(MAP)
    w = world()
    R["editor_world_name"] = w.get_name() if w else None
    R["map_name_assert"] = unreal.GameplayStatics.get_current_level_name(w, True)
    L("editor_world=%s map=%s" % (R["editor_world_name"], R["map_name_assert"]))
    if not R["editor_world_name"] or "HomeDawn" not in R["editor_world_name"]:
        R["error"] = "WRONG MAP"
        return

    R["meshes"] = mesh_inventory()
    L("static mesh actors: %d" % len(R["meshes"]))

    # --- per trace channel at the pawn's real location and a small ring ---
    per_chan = {}
    probes = [(PAWN[0], PAWN[1])]
    for dx, dy in ((0, 200), (0, -200), (200, 0), (-200, 0)):
        probes.append((PAWN[0] + dx, PAWN[1] + dy))
    for i in range(1, 7):
        tq = chan_name(i - 1)
        if tq is None:
            continue
        hits = []
        for (x, y) in probes:
            h = trace(w, x, y, tq)
            if h is not None:
                hits.append({"x": x, "y": y, **h})
        per_chan["TRACE_TYPE_QUERY%d" % i] = hits
        L("QUERY%d: %d/%d probes hit %s"
          % (i, len(hits), len(probes), json.dumps(hits[:3])))
    R["per_trace_channel"] = per_chan

    # --- object channels, which is what a pawn actually collides against ---
    obj_hits = {}
    for i in range(1, 7):
        try:
            otq = getattr(unreal.ObjectTypeQuery, "OBJECT_TYPE_QUERY%d" % i)
            res = unreal.SystemLibrary.line_trace_single_for_objects(
                w, unreal.Vector(PAWN[0], PAWN[1], Z_START),
                unreal.Vector(PAWN[0], PAWN[1], Z_END),
                [otq], True, [], unreal.DrawDebugTrace.NONE, True)
            hr = res[1] if isinstance(res, (tuple, list)) else res
            hit = bool(hr.blocking_hit) if hasattr(hr, "blocking_hit") else False
            if hit:
                obj_hits["OBJECT_TYPE_QUERY%d" % i] = {
                    "z": round(hr.location.z, 1),
                    "normal_z": round(hr.impact_normal.z, 4)}
        except Exception as e:
            obj_hits["OBJECT_TYPE_QUERY%d" % i] = "ERR " + str(e)[:90]
    R["per_object_channel_at_pawn"] = obj_hits
    L("object channels at pawn: " + json.dumps(obj_hits, default=str)[:500])

    # --- sweep a grid on the BEST channel found, else on Visibility ---
    best = None
    for k, v in per_chan.items():
        if v:
            best = k
            break
    R["best_channel"] = best
    if best:
        tq = chan_name(int(best.replace("TRACE_TYPE_QUERY", "")) - 1)
        grid = []
        for x in range(-1600, 1601, 200):
            for y in range(-1600, 1601, 200):
                h = trace(w, x, y, tq)
                if h is not None:
                    grid.append({"x": x, "y": y, **h})
        R["grid_on_best_channel_count"] = len(grid)
        R["grid_on_best_channel_sample"] = grid[:20]
        L("grid on %s: %d surfaces found" % (best, len(grid)))

    les.load_level("/Game/GrandpaNight/Maps/L_ParkNight")
    L("restored park (NOT saved)")
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as e:
        L("report write failed: " + str(e)[:150])


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
    except Exception:
        pass