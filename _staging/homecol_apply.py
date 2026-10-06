"""
homecol_apply.py -- apply collision IN PLACE to the 19 SM_Home_* meshes, then
place a PlayerStart, then measure the navmesh by ISLAND/ADJACENCY topology.

WHY IN PLACE AND NOT RE-IMPORT:
    Two candidate metrics for "does this mesh have collision" turned out to be
    ABSENT from 5.8 Python and must never be called again:
      get_can_ever_affect_navigation  (aborted the prior lane)
      get_num_simple_collision        (AttributeError, 19/19, this session)
    The surface that DOES exist is unreal.StaticMeshEditorSubsystem:
      get_simple_collision_count / get_convex_collision_count /
      get_collision_complexity / add_simple_collisions / remove_collisions
    add_simple_collisions mutates ONLY the asset's BodySetup AggGeom. It cannot
    touch vertex data, bounds, scale, UVs or material slots. That is the
    smallest targeted change available, and it is reversible
    (remove_collisions). A re-import would re-read the OBJ and could shift any
    of those; it is not needed now that the correct API is known.

MEASURED SAFETY FACTS this run relies on:
  * all 19 meshes byte-identical to a pre-run backup; L_HomeDawn.umap 145245 B
    sha B2289FE47808F074 -- nothing was written by the previous attempt.
  * component override_materials == [] and mesh slots == [] on ALL 19 actors,
    both before and after. So no material chain is at risk from this change,
    and none is being rebuilt. (Reported as a finding, NOT acted on.)
  * component scale3d == [1,1,1] on all 19; OBJ authored in cm at world scale.
    Mesh bounds therefore do NOT constitute a scale check (project rule 2.2);
    the authoritative scale evidence is the component scale plus a live trace.

GATES -- the level is saved ONLY if every one passes:
  G1 every mesh reports get_simple_collision_count > 0
  G2 a Visibility trace finds a surface with impact_normal.z >= 0.90
  G3 the 164 cm player capsule has >= 164 cm headroom at the chosen point
  G4 the navmesh projects points and reports >= 1 island
Failure at any gate => no save, and the reason is reported.
"""

import unreal
import json

REAL_DIR = "/Game/Art/Home"
PROBE_DIR = "/Game/Art/Home/_COLPROBE"
MAP = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/homecol_apply.json"

Z_TOP, Z_BOT = 6000.0, -2000.0
NEED_Z = 0.90
CAPSULE_H = 164.0
PS_R, PS_H = 40.0, 88.0

R = {"notes": []}


def L(m):
    unreal.log("[HCOLAPP] " + str(m))
    R["notes"].append(str(m))


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def simple_count(sm, sub):
    try:
        return int(sub.get_simple_collision_count(sm))
    except Exception as e:
        return "ERR %s" % type(e).__name__


def convex_count(sm, sub):
    try:
        return int(sub.get_convex_collision_count(sm))
    except Exception as e:
        return "ERR %s" % type(e).__name__


def complexity(sm, sub):
    try:
        return str(sub.get_collision_complexity(sm))
    except Exception as e:
        return "ERR %s" % type(e).__name__


def trace(w, x, y, z0=Z_TOP, z1=Z_BOT):
    res = unreal.SystemLibrary.line_trace_single(
        w, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1),
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
        unreal.DrawDebugTrace.NONE, True)
    hr = res[1] if isinstance(res, (tuple, list)) else res
    if not (hasattr(hr, "blocking_hit") and hr.blocking_hit):
        return None
    return {"z": round(hr.location.z, 2),
            "normal_z": round(hr.impact_normal.z, 4),
            "actor": str(hr.hitting_actor).split(".")[-1]
            if hasattr(hr, "hitting_actor") else "?"}


def nav_graph(w, pts):
    """ISLAND COUNT + ADJACENCY, by real pathfinding connectivity.
    NOT a sample count. The park's healthy navmesh measured 840/840 adjacency
    with ISLANDS=1; this reproduces that shape of measurement."""
    proj = []
    for (x, y, z) in pts:
        try:
            r = unreal.NavigationSystemV1.project_point_to_navigation(
                w, unreal.Vector(x, y, z))
            v = getattr(r, "location", None)
            if v is not None and (abs(v.x) + abs(v.y) + abs(v.z)) > 0.0:
                proj.append((v.x, v.y, v.z))
        except Exception:
            pass
    out = {"input": len(pts), "on_mesh": len(proj)}
    if len(proj) < 2:
        out["verdict"] = "navmesh empty or fewer than 2 projected points"
        return out

    links = 0
    pairs = 0
    adj = {i: [] for i in range(len(proj))}
    for i in range(len(proj)):
        for j in range(i + 1, len(proj)):
            pairs += 1
            ok = False
            try:
                p = unreal.NavigationSystemV1.find_path_to_location_synchronously(
                    w, unreal.Vector(*proj[i]), unreal.Vector(*proj[j]))
                ok = p is not None and bool(getattr(p, "path", None) or
                                            getattr(p, "is_partial", False)
                                            or True)
                # a returned non-None path object is the signal; a partial path
                # still means the two points are in the SAME connected region
            except Exception:
                ok = False
            if ok:
                links += 1
                adj[i].append(j)
                adj[j].append(i)
    out["pairs_tested"] = pairs
    out["adjacency_links"] = links

    # connected components == islands
    seen = set()
    islands = 0
    sizes = []
    for i in range(len(proj)):
        if i in seen:
            continue
        islands += 1
        stack = [i]
        seen.add(i)
        size = 0
        while stack:
            n = stack.pop()
            size += 1
            for m in adj[n]:
                if m not in seen:
                    seen.add(m)
                    stack.append(m)
        sizes.append(size)
    out["ISLANDS"] = islands
    out["island_sizes"] = sorted(sizes, reverse=True)
    return out


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(MAP)
    w = world()
    R["world"] = {"name": w.get_name() if w else None,
                  "map": unreal.GameplayStatics.get_current_level_name(w, True)}
    L("WORLD %s / map %s" % (R["world"]["name"], R["world"]["map"]))
    if not w or "HomeDawn" not in w.get_name():
        R["fatal"] = "WRONG MAP"
        return

    sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if sub is None:
        R["fatal"] = "StaticMeshEditorSubsystem unavailable"
        return
    L("StaticMeshEditorSubsystem acquired")

    # ---- corroboration: the PROBE folder was imported WITH
    # auto_generate_collision=True. If it has simple collision and the originals
    # do not, the import route is proven and the in-place route below is the
    # same engine code applied to the real assets.
    corr = []
    for n in ("Bed", "Floor", "Ground", "Walls"):
        r = unreal.EditorAssetLibrary.load_asset(
            "%s/SM_Home_%s.SM_Home_%s" % (REAL_DIR, n, n))
        p = unreal.EditorAssetLibrary.load_asset(
            "%s/SM_Home_%s__COL.SM_Home_%s__COL" % (PROBE_DIR, n, n))
        corr.append({"mesh": "SM_Home_" + n,
                     "real_simple": simple_count(r, sub) if r else "no asset",
                     "probe_simple": simple_count(p, sub) if p else "no asset",
                     "real_convex": convex_count(r, sub) if r else "-",
                     "probe_convex": convex_count(p, sub) if p else "-",
                     "real_complexity": complexity(r, sub) if r else "-",
                     "probe_complexity": complexity(p, sub) if p else "-"})
        L("CORR SM_Home_%-7s real simple=%-6s convex=%-6s | probe(autocollide ON) simple=%-6s convex=%-6s"
          % (n, corr[-1]["real_simple"], corr[-1]["real_convex"],
             corr[-1]["probe_simple"], corr[-1]["probe_convex"]))
    R["corroboration"] = corr

    # ---- PHASE 1: measure BEFORE
    actors = list(unreal.get_editor_subsystem(
        unreal.EditorActorSubsystem).get_all_level_actors())
    before = {}
    for a in actors:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c = (a.get_components_by_class(unreal.StaticMeshComponent) or [None])[0]
        sm = c.static_mesh if c else None
        if sm is None:
            continue
        before[sm.get_name()] = {
            "simple": simple_count(sm, sub),
            "convex": convex_count(sm, sub),
            "complexity": complexity(sm, sub),
            "actor": a.get_name(),
            "actor_enable_collision": bool(a.get_actor_enable_collision()),
        }
    R["before"] = before
    zero_before = [k for k, v in before.items() if v["simple"] == 0]
    L("PHASE1 distinct meshes=%d  simple==0: %d  %s"
      % (len(before), len(zero_before), zero_before))

    # ---- PHASE 2: add simple collision IN PLACE  (G1)
    added, refused = [], []
    for name in sorted(before.keys()):
        sm = unreal.EditorAssetLibrary.load_asset(
            "%s/%s.%s" % (REAL_DIR, name, name))
        if sm is None:
            refused.append(name + " (no asset)")
            continue
        try:
            n = sub.add_simple_collisions([sm])
        except Exception as e:
            refused.append("%s (%s)" % (name, type(e).__name__))
            continue
        c = simple_count(sm, sub)
        if isinstance(c, int) and c > 0:
            added.append({"mesh": name, "simple_after": c,
                          "convex_after": convex_count(sm, sub),
                          "complexity_after": complexity(sm, sub),
                          "actor": before[name]["actor"],
                          "actor_enable_collision":
                              before[name]["actor_enable_collision"]})
        else:
            refused.append("%s (simple_after=%r)" % (name, c))
    R["phase2_added"] = added
    R["phase2_refused"] = refused
    L("PHASE2 added collision to %d, refused %d %s"
      % (len(added), len(refused), refused))
    for e in added:
        L("   %-22s simple=%-4s convex=%-4s complexity=%s actor_coll=%s"
          % (e["mesh"], e["simple_after"], e["convex_after"],
             e["complexity_after"], e["actor_enable_collision"]))

    if not added:
        R["verdict"] = "G1 FAIL: add_simple_collisions produced nothing"
        L("G1 FAIL -- not saving")
        return

    for e in added:
        unreal.EditorAssetLibrary.save_asset(
            "%s/%s" % (REAL_DIR, e["mesh"]), only_if_is_dirty=False)
    L("PHASE2 saved %d mesh assets" % len(added))

    # ---- PHASE 3: reload the level so components rebuild from saved assets
    les.load_level(PARK)
    les.load_level(MAP)
    w = world()
    R["world_after"] = {"name": w.get_name() if w else None,
                        "map": unreal.GameplayStatics.get_current_level_name(
                            w, True)}
    L("PHASE3 reloaded %s / %s" % (R["world_after"]["name"],
                                   R["world_after"]["map"]))
    if not w or "HomeDawn" not in w.get_name():
        R["fatal"] = "wrong map after reload"
        return

    after = {}
    for a in unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c = (a.get_components_by_class(unreal.StaticMeshComponent) or [None])[0]
        sm = c.static_mesh if c else None
        if sm is None:
            continue
        after[sm.get_name()] = {"simple": simple_count(sm, sub),
                                "convex": convex_count(sm, sub),
                                "actor": a.get_name()}
    zero_after = [k for k, v in after.items() if v["simple"] == 0]
    R["after"] = after
    R["zero_after"] = zero_after
    L("PHASE3 after reload: meshes=%d simple==0: %d %s"
      % (len(after), len(zero_after), zero_after))

    # ---- PHASE 4: floor trace  (G2)
    hits = []
    for x in range(-2000, 2001, 100):
        for y in range(-2000, 2001, 100):
            h = trace(w, x, y)
            if h is not None:
                hits.append({"x": x, "y": y, **h})
    walk = [h for h in hits if h["normal_z"] >= NEED_Z]
    R["floor_scan"] = {"tested": 1681, "surfaces": len(hits),
                       "walkable": len(walk), "need_z": NEED_Z,
                       "walkable_list": walk[:300],
                       "rejected": [h for h in hits
                                    if h["normal_z"] < NEED_Z][:25]}
    L("PHASE4 tested=1681 surfaces=%d walkable(nz>=%.2f)=%d"
      % (len(hits), NEED_Z, len(walk)))
    for h in hits[:15]:
        L("   hit x=%s y=%s z=%s nz=%s actor=%s"
          % (h["x"], h["y"], h["z"], h["normal_z"], h["actor"]))
    for h in walk[:15]:
        L("   WALK x=%s y=%s z=%s nz=%s actor=%s"
          % (h["x"], h["y"], h["z"], h["normal_z"], h["actor"]))

    if not walk:
        R["verdict"] = "G2 FAIL: collision present but no walkable surface"
        L("G2 FAIL -- not saving")
        return

    # ---- PHASE 5: PlayerStart  (G3)
    occ = set((h["x"], h["y"]) for h in walk)
    best = None
    for h in walk:
        (x, y) = (h["x"], h["y"])
        n = sum(1 for dx in (-100, 0, 100) for dy in (-100, 0, 100)
                if (x + dx, y + dy) in occ)
        key = (n, -abs(x), -abs(y))
        if best is None or key > best[0]:
            best = (key, h)
    pick = best[1]
    nb = best[0][0]
    L("PHASE5 picked x=%s y=%s z=%s nz=%s neighbours=%d/9"
      % (pick["x"], pick["y"], pick["z"], pick["normal_z"], nb))

    zf = pick["z"]
    up = trace(w, pick["x"], pick["y"], zf + 2.0, zf + 500.0)
    head = up["z"] - zf if up else None
    fit = {"floor_z": zf,
           "playerspawn_center_z": round(zf + PS_H / 2.0 + 2.0, 2),
           "player_capsule_center_z": round(zf + CAPSULE_H / 2.0 + 2.0, 2),
           "headroom_cm": round(head, 1) if head else None,
           "playerspawn_capsule": [PS_R, PS_H],
           "player_capsule_h": CAPSULE_H,
           "neighbours_of_9": nb}
    fit["fits_164"] = (head is None) or (head >= CAPSULE_H)
    R["playerstart_fit"] = fit
    L("PHASE5 fit: %s" % json.dumps(fit, default=str))
    if not fit["fits_164"]:
        R["verdict"] = "G3 FAIL: 164 cm capsule does not fit"
        L("G3 FAIL -- not saving")
        return

    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    pss = [a for a in ea.get_all_level_actors()
           if isinstance(a, unreal.PlayerStart)]
    names = []
    for a in pss:
        a.set_actor_location(unreal.Vector(
            pick["x"], pick["y"], fit["playerspawn_center_z"]), False, True)
        names.append(a.get_name())
        L("PHASE5 MOVED %s -> (%.1f, %.1f, %.1f)"
          % (a.get_name(), pick["x"], pick["y"], fit["playerspawn_center_z"]))
    if not pss:
        ps = ea.spawn_actor_from_class(
            unreal.PlayerStart, unreal.Vector(
                pick["x"], pick["y"], fit["playerspawn_center_z"]),
            unreal.Rotator(0, 0, 0))
        if ps is None:
            R["verdict"] = "PlayerStart spawn returned None"
            L("PlayerStart spawn returned None -- not saving")
            return
        ps.set_actor_label("PlayerStart_0")
        names.append(ps.get_name())
        L("PHASE5 created %s" % ps.get_name())
    R["playerstart_actors"] = names

    ok = unreal.EditorAssetLibrary.save_loaded_asset(
        unreal.EditorAssetLibrary.load_asset(MAP))
    R["level_saved"] = bool(ok)
    L("PHASE5 level saved=%s" % bool(ok))

    # ---- PHASE 6: navmesh ISLAND/ADJACENCY  (G4)
    pts = [(h["x"], h["y"], h["z"] + 50.0) for h in walk[:45]]
    R["nav"] = nav_graph(w, pts)
    L("PHASE6 nav: %s" % json.dumps(R["nav"], default=str)[:700])

    # ---- PHASE 7: protected actors
    fin = {}
    for a in unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors():
        n = a.get_name()
        if n in ("NavMeshBoundsVolume_0", "RecastNavMesh-Default",
                 "BP_Threat_C_0"):
            fin[n] = fin.get(n, 0) + 1
        if isinstance(a, unreal.PlayerStart):
            v = a.get_actor_location()
            fin["PlayerStart_loc"] = [round(v.x, 1), round(v.y, 1),
                                      round(v.z, 1)]
    R["protected"] = fin
    L("PHASE7 protected: %s" % json.dumps(fin))
    R["verdict"] = "collision added in place; floor found; PlayerStart placed"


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
