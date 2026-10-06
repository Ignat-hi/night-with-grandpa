"""
homecol_truth.py -- the make-or-break measurement.

THE SUSPECT IN MY OWN TEST, stated plainly:
  trace_asset_in_place() spawned the actor at the probe point and traced at
  (x,y) = that same point. But these OBJ meshes are authored IN WORLD SPACE --
  their local vertices already sit at world coordinates (build_home_umap.py:32
  "all authored in WORLD space", spawn_sma at :522-523 uses an identity
  transform, scale 1). So placing the actor at x=0 put the geometry's own
  coordinates at x=0, and the trace ray at (0,0) landed on the mesh's EDGE or
  outside it, not its middle. A ray that grazes a slab's corner legitimately
  misses.
  Meanwhile add_simple_collisions() returned 29,30,31,32,33 ... 34,35,36,37,38
  -- a CLIMBING count, i.e. it really was adding shapes. Collision data was
  probably present the whole time and my ray missed it.

SO THIS RUN DOES TWO THINGS, in this order:

  P1 POSITIVE CONTROL. Load L_ParkNight, trace straight down at a point known to
     be walkable (AGENTS.md records 441/441 on-mesh with a baked navmesh there).
     If the trace does NOT hit there, the instrument is broken and every
     zero in this session is void. If it DOES hit, the instrument works and the
     Home zeros were real -- or were placement artefacts, which P2 separates.

  P2 CORRECTED PLACEMENT. For each candidate asset: spawn so that the MESH
     BOUNDS CENTRE lands exactly on the trace point, then trace. Reported for
     (a) the ORIGINAL meshes, (b) the probe meshes imported with
     auto_generate_collision=True, (c) the probe mesh after
     add_simple_collisions(). Same world, same frame, same channel each time.

If (a) hits, Home's original meshes DO collide, the reported
"tested=1681 histogram={no-floor:1681}" was a measurement artefact of tracing
away from the geometry, and the honest answer is that the diagnosis in the
brief is wrong -- not that the level is broken.

NOTHING is saved. Read-only apart from transient spawns, destroyed immediately.
"""

import unreal
import json

REAL_DIR = "/Game/Art/Home"
PROBE_DIR = "/Game/Art/Home/_COLPROBE"
HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/homecol_truth.json"

R = {"notes": []}


def L(m):
    unreal.log("[HCOLT] " + str(m))
    R["notes"].append(str(m))


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def trace(w, x, y, z0, z1):
    res = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1),
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
        unreal.DrawDebugTrace.NONE, True)
    hr = res[1] if isinstance(res, (tuple, list)) else res
    if not (hasattr(hr, "blocking_hit") and hr.blocking_hit):
        return None
    return {"z": round(hr.location.z, 2),
            "normal_z": round(hr.impact_normal.z, 4),
            "actor": str(hr.hitting_actor).split(".")[-1]}


def centred_spawn(w, ea, sm, px, py, pz):
    """Spawn so the mesh's BOUNDS CENTRE sits exactly on (px,py,pz)."""
    a = ea.spawn_actor_from_class(unreal.StaticMeshActor,
                                  unreal.Vector(px, py, pz),
                                  unreal.Rotator(0, 0, 0))
    if a is None:
        return None, None
    c = a.static_mesh_component
    c.set_static_mesh(sm)
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    c.set_collision_profile_name("BlockAll")
    c.set_collision_object_type(unreal.CollisionChannel.ECC_WORLD_STATIC)
    a.set_actor_enable_collision(True)
    b = sm.get_bounds()
    a.set_actor_location(unreal.Vector(px - b.origin.x, py - b.origin.y,
                                       pz - b.origin.z), False, True)
    h = trace(w, px, py, pz + 400.0, pz - 400.0)
    return h, b


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    # ---------------- P1 POSITIVE CONTROL in the park
    les.load_level(PARK)
    w = world()
    R["p1_world"] = w.get_name() if w else None
    L("P1 control world %s (park)" % R["p1_world"])
    ctl = []
    for (x, y) in ((0, 0), (500, 500), (-500, -500), (1000, 0), (0, 1000)):
        h = trace(w, x, y, 6000.0, -2000.0)
        ctl.append({"x": x, "y": y, "hit": h})
        L("P1 CONTROL park trace (%s,%s) -> %s" % (x, y, json.dumps(h)))
    hits = sum(1 for c in ctl if c["hit"])
    R["p1_control"] = ctl
    R["p1_control_hits"] = hits
    L("P1 CONTROL: %d/%d hits in the park, whose navmesh is documented "
      "baked and healthy" % (hits, len(ctl)))
    if hits == 0:
        R["verdict"] = ("INSTRUMENT BROKEN: the trace finds nothing even in "
                        "the park, whose navmesh is measured healthy. Every "
                        "no-floor reading in this session is void.")
        L("P1 CONTROL FAILED -- instrument broken, stopping here")
        return

    # ---------------- P2 corrected placement in Home
    les.load_level(HOME)
    w = world()
    R["p2_world"] = w.get_name() if w else None
    L("P2 world %s" % R["p2_world"])
    if not w or "HomeDawn" not in w.get_name():
        R["fatal"] = "wrong map"
        return
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    cases = []
    for n in ("Floor", "Walls", "Ground", "Courtyard"):
        cases.append(("REAL %s" % n, "%s/SM_Home_%s.SM_Home_%s"
                      % (REAL_DIR, n, n)))
    for n in ("Floor", "Walls"):
        cases.append(("PROBE %s (autocollide ON)" % n,
                      "%s/SM_Home_%s__COL.SM_Home_%s__COL"
                      % (PROBE_DIR, n, n)))

    p2 = {}
    y = 0.0
    for label, path in cases:
        sm = unreal.EditorAssetLibrary.load_asset(path)
        if sm is None:
            p2[label] = "asset load failed"
            L("P2 %-32s LOAD FAILED" % label)
            continue
        b = sm.get_bounds()
        h, _ = centred_spawn(w, ea, sm, 0.0, y, 3000.0)
        p2[label] = {"bounds_origin": [round(b.origin.x, 1), round(b.origin.y, 1),
                                       round(b.origin.z, 1)],
                     "bounds_full_size": [round(b.box_extent.x * 2, 1),
                                          round(b.box_extent.y * 2, 1),
                                          round(b.box_extent.z * 2, 1)],
                     "simple_count": str(sub.get_simple_collision_count(sm)),
                     "convex_count": str(sub.get_convex_collision_count(sm)),
                     "trace_centred": h}
        L("P2 %-32s size=%s simple=%s convex=%s trace=%s"
          % (label, p2[label]["bounds_full_size"],
             p2[label]["simple_count"], p2[label]["convex_count"],
             json.dumps(h)))
        y += 1200.0

    # now add collision to the probe and re-trace, same slot, corrected placement
    probe = unreal.EditorAssetLibrary.load_asset(
        "%s/SM_Home_Floor__COL.SM_Home_Floor__COL" % PROBE_DIR)
    if probe is not None:
        n_before = int(sub.get_simple_collision_count(probe))
        n_after = None
        for st in ("BOX", "SPHERE", "CAPSULE"):
            try:
                n_after = int(sub.add_simple_collisions(
                    probe, getattr(unreal.ScriptCollisionShapeType, st)))
            except Exception as e:
                L("P2 add_simple_collisions(%s) ERR %s" % (st, e))
                continue
            L("P2 add_simple_collisions(%s) -> count=%s" % (st, n_after))
            break
        h, b = centred_spawn(w, ea, probe, 0.0, y, 3000.0)
        p2["PROBE Floor AFTER add_simple_collisions"] = {
            "simple_before": n_before, "simple_after": n_after,
            "trace_centred": h,
            "bounds_full_size": [round(b.box_extent.x * 2, 1),
                                 round(b.box_extent.y * 2, 1),
                                 round(b.box_extent.z * 2, 1)]}
        L("P2 PROBE Floor AFTER add_simple_collisions: %s -> %s ; trace=%s"
          % (n_before, n_after, json.dumps(h)))
    R["p2"] = p2

    # ---------------- P3: does the ORIGINAL Home level trace anywhere, with a
    # full grid AND at the known player coordinates?
    grid = 0
    samples = []
    for x in range(-2000, 2001, 100):
        for yy in range(-2000, 2001, 100):
            h = trace(w, x, yy, 6000.0, -2000.0)
            if h is not None:
                grid += 1
                if len(samples) < 15:
                    samples.append({"x": x, "y": yy, **h})
    R["p3_home_grid"] = {"tested": 1681, "hits": grid, "sample": samples}
    L("P3 Home grid 41x41 @100cm: %d hits %s" % (grid, json.dumps(samples[:6])))

    # actor-derived locations: where does each Home mesh actually sit?
    meshes = []
    for a in ea.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c = (a.get_components_by_class(unreal.StaticMeshComponent) or [None])[0]
        sm = c.static_mesh if c else None
        if sm is None:
            continue
        o, e = a.get_actor_bounds(False)
        meshes.append({"actor": a.get_name(), "mesh": sm.get_name(),
                       "bounds_origin": [round(o.x, 1), round(o.y, 1),
                                         round(o.z, 1)],
                       "bounds_extent": [round(e.x, 1), round(e.y, 1),
                                         round(e.z, 1)],
                       "enable_collision": bool(a.get_actor_enable_collision()),
                       "collision_enabled": str(c.get_collision_enabled()),
                       "trace_down_centre": trace(w, o.x, o.y,
                                                  o.z + e.z + 200.0,
                                                  o.z - e.z - 200.0)})
    R["p3_meshes"] = meshes
    for m in meshes:
        L("P3 %-18s %-22s org=%s ext=%s coll=%s enable=%s trace=%s"
          % (m["actor"], m["mesh"], m["bounds_origin"], m["bounds_extent"],
             m["collision_enabled"], m["enable_collision"],
             json.dumps(m["trace_down_centre"])))

    hits = sum(1 for m in meshes if m["trace_down_centre"])
    R["p3_meshes_traced"] = hits
    L("P3 %d/%d Home meshes trace at their own bounds centre"
      % (hits, len(meshes)))

    for a in ea.get_all_level_actors():
        if isinstance(a, unreal.StaticMeshActor) and a.get_actor_location().z > 2500:
            ea.destroy_actor(a)
    L("destroyed transient test actors; NOTHING saved")


try:
    run()
except Exception:
    import traceback
    L("EXCEPTION:\n" + traceback.format_exc())
finally:
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(R, indent=1, default=str))
        L("report -> " + REPORT)
    except Exception as e:
        L("report write failed: " + str(e)[:200])
