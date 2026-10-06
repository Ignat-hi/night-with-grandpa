"""
homecol_probe3.py -- settle the collision question with a real TRACE, and find
the real signature of add_simple_collisions.

WHY THIS RUN IS NEEDED, measured:
  * get_simple_collision_count()  == 0 for all 19 originals AND for all 19 probe
    assets that were imported WITH auto_generate_collision=True.
  * get_convex_collision_count()  == 1 for ALL of them, collision-free ones
    included -> the value is uninformative and must NOT be cited as evidence.
  * add_simple_collisions([mesh]) raised TypeError on all 19 -> wrong arg shape.
  * the floor trace reports surfaces=0. THAT is the only instrument in this
    project that has never lied about collision, so the decision is made by
    trace, not by a counter.

THIS RUN, four measurements:
  M1 docstrings of the StaticMeshEditorSubsystem collision methods
  M2 BodySetup.agg_geom element arrays, read directly, real vs probe
  M3 add_simple_collisions called with four different argument shapes on ONE
     disposable probe asset (SM_Home_Floor__COL is mine, it gets deleted later)
  M4 DECISIVE: spawn the REAL mesh and the PROBE mesh in the same empty volume
     high above the level, trace straight down through each, and report hits.
     Same world, same frame, same channel -- the only variable is the asset.

NOTHING is saved to L_HomeDawn.umap. The two spawns are transient actors in the
current editor session only.
"""

import unreal
import json

REAL_DIR = "/Game/Art/Home"
PROBE_DIR = "/Game/Art/Home/_COLPROBE"
MAP = "/Game/GrandpaNight/Maps/L_HomeDawn"
REPORT = r"E:/GNight/_staging/homecol_probe3.json"

R = {"notes": []}


def L(m):
    unreal.log("[HCOLP3] " + str(m))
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


def agg_direct(sm):
    rec = {}
    try:
        bs = sm.get_body_setup()
        rec["body_setup"] = bs.get_class().get_name() if bs else "None"
    except Exception as e:
        rec["body_setup"] = "ERR %s" % type(e).__name__
        return rec
    if bs is None:
        return rec
    try:
        ag = bs.get_editor_property("agg_geom")
        rec["agg_geom_class"] = ag.get_class().get_name() if ag else "None"
    except Exception as e:
        rec["agg_geom"] = "ERR %s" % type(e).__name__
        return rec
    for el in ("box_elems", "convex_elems", "sphere_elems",
               "tapered_capsule_elems", "level_set_elems"):
        try:
            v = ag.get_editor_property(el)
            rec[el] = (len(v) if v is not None else 0)
        except Exception as e:
            rec[el] = "ERR %s" % type(e).__name__
    try:
        rec["agg_properties"] = [n for n in dir(ag) if not n.startswith("_")]
    except Exception:
        pass
    try:
        rec["body_setup_props"] = [n for n in dir(bs)
                                   if not n.startswith("_")]
    except Exception:
        pass
    for p in ("collision_trace_flag", "double_sided_geometry",
              "generate_mirrored_collision", "remove_degenerate"):
        try:
            rec[p] = str(bs.get_editor_property(p))
        except Exception as e:
            rec[p] = "ERR %s" % type(e).__name__
    return rec


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(MAP)
    w = world()
    R["world"] = w.get_name() if w else None
    L("WORLD %s" % R["world"])
    if not w or "HomeDawn" not in w.get_name():
        R["fatal"] = "WRONG MAP"
        return
    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

    # ---- M1 docstrings
    docs = {}
    for m in ("add_simple_collisions", "set_convex_decomposition_collisions",
              "get_simple_collision_count", "get_convex_collision_count",
              "get_collision_complexity", "remove_collisions"):
        fn = getattr(unreal.StaticMeshEditorSubsystem, m, None)
        docs[m] = (fn.__doc__ or "<no doc>") if fn else "<absent>"
        L("M1 %s: %s" % (m, (docs[m] or "")[:400].replace("\n", " | ")))
    R["docstrings"] = docs

    # ---- M2 agg_geom direct
    m2 = {}
    for n in ("Floor", "Walls", "Ground"):
        r = unreal.EditorAssetLibrary.load_asset(
            "%s/SM_Home_%s.SM_Home_%s" % (REAL_DIR, n, n))
        p = unreal.EditorAssetLibrary.load_asset(
            "%s/SM_Home_%s__COL.SM_Home_%s__COL" % (PROBE_DIR, n, n))
        m2["SM_Home_" + n] = {"REAL": agg_direct(r) if r else "no asset",
                              "PROBE_autocollide_ON": agg_direct(p) if p
                              else "no asset"}
        for k in ("REAL", "PROBE_autocollide_ON"):
            d = m2["SM_Home_" + n][k]
            if isinstance(d, dict):
                L("M2 %-16s %-22s box=%s convex=%s sphere=%s trace_flag=%s"
                  % ("SM_Home_" + n, k, d.get("box_elems"),
                     d.get("convex_elems"), d.get("sphere_elems"),
                     d.get("collision_trace_flag")))
            else:
                L("M2 SM_Home_%-16s %-22s %s" % (n, k, d))
    R["m2_agg_geom"] = m2

    # ---- M3 arg-shape hunt on a disposable probe asset
    target = unreal.EditorAssetLibrary.load_asset(
        "%s/SM_Home_Floor__COL.SM_Home_Floor__COL" % PROBE_DIR)
    tries = {}
    if target is not None:
        L("M3 target simple before = %s"
          % sub.get_simple_collision_count(target))
        shapes = {
            "list_of_one": lambda: sub.add_simple_collisions([target]),
            "bare": lambda: sub.add_simple_collisions(target),
            "no_args": lambda: sub.add_simple_collisions(),
            "kw_meshes": lambda: sub.add_simple_collisions(meshes=[target]),
            "kw_from_python": lambda: sub.add_simple_collisions(
                [target], True),
        }
        for name, fn in shapes.items():
            try:
                res = fn()
                tries[name] = {"ok": True, "ret": str(res)}
            except Exception as e:
                tries[name] = {"ok": False,
                               "err": "%s: %s" % (type(e).__name__, str(e)[:200])}
            L("M3 shape %-16s -> %s" % (name, json.dumps(tries[name])[:260]))
        try:
            L("M3 target simple after  = %s"
              % sub.get_simple_collision_count(target))
        except Exception as e:
            L("M3 count after raised %s" % e)
        tries["simple_after"] = str(
            agg_direct(target).get("convex_elems"))
    R["m3_shapes"] = tries

    # ---- M4 DECISIVE TRACE TEST
    # Same empty volume, high above any geometry. Two actors, one mesh each.
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    spawned = []
    m4 = {}
    cases = [("REAL_no_collision", "SM_Home_Floor",
              "%s/SM_Home_Floor.SM_Home_Floor" % REAL_DIR, (-300.0, 0.0, 3000.0)),
             ("PROBE_autocollide_ON", "SM_Home_Floor__COL",
              "%s/SM_Home_Floor__COL.SM_Home_Floor__COL" % PROBE_DIR,
              (300.0, 0.0, 3000.0)),
             ("REAL_Walls", "SM_Home_Walls",
              "%s/SM_Home_Walls.SM_Home_Walls" % REAL_DIR,
              (-300.0, 600.0, 3000.0)),
             ("PROBE_Walls_autocollide_ON", "SM_Home_Walls__COL",
              "%s/SM_Home_Walls__COL.SM_Home_Walls__COL" % PROBE_DIR,
              (300.0, 600.0, 3000.0))]
    for label, meshname, path, loc in cases:
        sm = unreal.EditorAssetLibrary.load_asset(path)
        if sm is None:
            m4[label] = "asset load failed"
            L("M4 %-28s asset load FAILED" % label)
            continue
        a = ea.spawn_actor_from_class(unreal.StaticMeshActor,
                                      unreal.Vector(*loc),
                                      unreal.Rotator(0, 0, 0))
        if a is None:
            m4[label] = "spawn returned None"
            L("M4 %-28s spawn None" % label)
            continue
        c = a.static_mesh_component
        c.set_static_mesh(sm)
        c.set_collision_enabled(
            unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        c.set_collision_profile_name("BlockAll")
        c.set_collision_object_type(
            unreal.CollisionChannel.ECC_WORLD_STATIC)
        a.set_actor_enable_collision(True)
        spawned.append(a)
        # the mesh is authored in world space, so centre it on the spawn point
        b = sm.get_bounds()
        cz = b.origin.z
        a.set_actor_location(unreal.Vector(loc[0], loc[1], 3000.0 - cz),
                             False, True)
        h = trace(w, loc[0], loc[1], 4000.0, 2000.0)
        m4[label] = {"mesh": meshname,
                     "simple": str(sub.get_simple_collision_count(sm)),
                     "convex": str(sub.get_convex_collision_count(sm)),
                     "complexity": str(sub.get_collision_complexity(sm)),
                     "bounds_z": [round(b.origin.z, 2),
                                  round(b.box_extent.z * 2, 2)],
                     "trace_through": h}
        L("M4 %-28s simple=%-4s convex=%-4s complexity=%-40s trace=%s"
          % (label, m4[label]["simple"], m4[label]["convex"],
             m4[label]["complexity"], json.dumps(h)))
    R["m4_trace_test"] = m4

    # ---- M5 floor re-confirm: does anything collide in Home at all now?
    floor = 0
    for x in range(-1000, 1001, 250):
        for y in range(-1000, 1001, 250):
            if trace(w, x, y, 4000.0, -2000.0) is not None:
                floor += 1
    R["m5_home_floor_hits_9x9"] = floor
    L("M5 Home floor hits on a 9x9 grid @250cm = %d (excluding the 4 test "
      "actors above z=2000)" % floor)

    for a in spawned:
        ea.destroy_actor(a)
    L("destroyed %d transient test actors; level NOT saved" % len(spawned))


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
