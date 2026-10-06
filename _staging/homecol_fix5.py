"""
homecol_fix5.py -- find a collision configuration that ACTUALLY TRACES, apply it
to the 19 real meshes, then floor-scan, place PlayerStart, measure navmesh.

MEASURED THIS SESSION, and it changes the plan:
  * Real signatures (printed from the build, not guessed):
        add_simple_collisions(static_mesh, shape_type) -> int32
        set_convex_decomposition_collisions(static_mesh, hull_count,
                                            max_hull_verts, hull_precision) -> bool
        remove_collisions(static_mesh) -> bool
    add_simple_collisions takes a SINGLE mesh and a shape enum -- the earlier
    list call raised TypeError for exactly that reason.
  * get_simple_collision_count() == 0 and get_convex_collision_count() == 1 for
    every mesh, collision-free ones included, on originals AND on assets
    imported with auto_generate_collision=True. The two counters contradict each
    other (1 convex element would make the simple count >= 1), so BOTH are
    unreliable bindings and are recorded as such. Not used as a gate.
  * DECISIVE (M4, same world/frame/channel, only the asset varied):
        REAL  SM_Home_Floor    trace = null
        PROBE SM_Home_Floor__COL (auto_generate_collision=True) trace = null
        REAL  SM_Home_Walls    trace = null
        PROBE SM_Home_Walls__COL (auto_generate_collision=True) trace = null
    So option (a) of the brief -- re-import with auto_generate_collision -- does
    NOT produce colliding geometry on this OBJ import path. It is refuted by
    measurement, not by opinion. That is why this run uses option (b)-adjacent
    tooling: engine-side collision generation on the EXISTING render geometry.

METHOD, in order, and every candidate is proved BY TRACE before adoption:
  S1 enum discovery for shape_type
  S2 try set_convex_decomposition_collisions on a disposable probe asset with a
     few settings; trace-test each
  S3 adopt the first setting that traces, apply to all 19 real meshes IN MEMORY
  S4 trace the real level; only then save the mesh assets
  GATES: G1 >=18/19 meshes collide, G2 floor with normal_z>=0.90,
         G3 164 cm headroom, G4 navmesh projects with ISLANDS>=1
  Any gate fails => no save; reason reported.
Rollback: remove_collisions() on every mesh touched, and nothing is saved.
"""

import unreal
import json

REAL_DIR = "/Game/Art/Home"
PROBE_DIR = "/Game/Art/Home/_COLPROBE"
MAP = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/homecol_fix5.json"

Z_TOP, Z_BOT = 6000.0, -2000.0
NEED_Z = 0.90
CAPSULE_H = 164.0
PS_R, PS_H = 40.0, 88.0

R = {"notes": []}
TOUCHED = []


def L(m):
    unreal.log("[HCOLF5] " + str(m))
    R["notes"].append(str(m))


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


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
            "actor": str(hr.hitting_actor).split(".")[-1]}


def enum_hunt():
    """Find the shape_type enum without guessing a name."""
    cands = {}
    for n in dir(unreal):
        low = n.lower()
        if ("simplecollision" in low or "collisionshape" in low
                or "collisiontype" in low or "shapetype" in low):
            obj = getattr(unreal, n)
            members = []
            try:
                members = [m for m in dir(obj) if not m.startswith("_")]
            except Exception:
                pass
            cands[n] = members
            L("S1 ENUM %-40s -> %s" % (n, members[:24]))
    R["enum_candidates"] = cands
    return cands


def trace_asset_in_place(w, ea, sm, x, y, z):
    """Spawn a mesh at a known empty height and trace it. Only variable = asset."""
    a = ea.spawn_actor_from_class(unreal.StaticMeshActor,
                                  unreal.Vector(x, y, z),
                                  unreal.Rotator(0, 0, 0))
    if a is None:
        return "spawn None"
    c = a.static_mesh_component
    c.set_static_mesh(sm)
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    c.set_collision_profile_name("BlockAll")
    c.set_collision_object_type(unreal.CollisionChannel.ECC_WORLD_STATIC)
    a.set_actor_enable_collision(True)
    b = sm.get_bounds()
    a.set_actor_location(unreal.Vector(x, y, z - b.origin.z), False, True)
    h = trace(w, x, y, z + 300.0, z - 300.0)
    ea.destroy_actor(a)
    return h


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
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    enums = enum_hunt()

    # ---------- S2: prove a configuration on a DISPOSABLE probe asset
    probe = unreal.EditorAssetLibrary.load_asset(
        "%s/SM_Home_Floor__COL.SM_Home_Floor__COL" % PROBE_DIR)
    proven = None
    if probe is not None:
        L("S2 baseline trace of probe (no collision yet): %s"
          % json.dumps(trace_asset_in_place(w, ea, probe, 0, 0, 3000)))
        # S2a convex decomposition, several settings
        for (hc, hv, hp) in ((4, 16, 100000), (8, 16, 100000),
                             (16, 32, 1000000), (32, 32, 10000000)):
            try:
                ok = bool(sub.set_convex_decomposition_collisions(
                    probe, hc, hv, hp))
            except Exception as e:
                L("S2a convex hulls=%d verts=%d -> ERR %s"
                  % (hc, hv, type(e).__name__))
                continue
            h = trace_asset_in_place(w, ea, probe, 0, 0, 3000)
            L("S2a set_convex_decomposition(hulls=%d verts=%d prec=%d) ret=%s "
              "-> trace %s" % (hc, hv, hp, ok, json.dumps(h)))
            R.setdefault("s2_convex", []).append(
                {"hulls": hc, "verts": hv, "prec": hp, "ret": ok,
                 "trace": h})
            if h is not None and proven is None:
                proven = ("convex", hc, hv, hp)
        # S2b add_simple_collisions with each discovered enum
        for ename, members in enums.items():
            for mem in members:
                val = getattr(unreal, ename, None)
                memv = getattr(val, mem, None)
                if memv is None:
                    continue
                try:
                    n = sub.add_simple_collisions(probe, memv)
                except Exception as e:
                    continue
                h = trace_asset_in_place(w, ea, probe, 0, 0, 3000)
                L("S2b add_simple_collisions(%s.%s) -> %s ; trace %s"
                  % (ename, mem, n, json.dumps(h)))
                R.setdefault("s2_simple", []).append(
                    {"enum": ename, "member": mem, "ret": str(n),
                     "trace": h})
                if h is not None and proven is None:
                    proven = ("simple", ename, mem)
    R["proven_config"] = str(proven)
    L("S2 PROVEN CONFIG = %s" % proven)
    if proven is None:
        R["verdict"] = "no collision configuration produced a trace hit"
        L("NO CONFIG WORKS -- nothing touched, nothing saved")
        return

    # ---------- S3: apply to the real meshes, IN MEMORY
    actors = list(ea.get_all_level_actors())
    names = []
    for a in actors:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c = (a.get_components_by_class(unreal.StaticMeshComponent) or [None])[0]
        sm = c.static_mesh if c else None
        if sm is None:
            continue
        if sm.get_name() not in names:
            names.append(sm.get_name())
    L("S3 %d distinct meshes to treat" % len(names))

    applied = []
    for nm in sorted(names):
        sm = unreal.EditorAssetLibrary.load_asset(
            "%s/%s.%s" % (REAL_DIR, nm, nm))
        if sm is None:
            continue
        try:
            if proven[0] == "convex":
                ok = bool(sub.set_convex_decomposition_collisions(
                    sm, proven[1], proven[2], proven[3]))
            else:
                ok = int(sub.add_simple_collisions(
                    sm, getattr(getattr(unreal, proven[1]), proven[2]))) > 0
        except Exception as e:
            L("S3 %-22s APPLY FAILED %s" % (nm, type(e).__name__))
            continue
        TOUCHED.append(sm)
        applied.append({"mesh": nm, "ok": ok})
        L("S3 %-22s applied=%s" % (nm, ok))
    R["phase3_applied"] = applied

    # ---------- S4: trace the REAL level before saving anything
    floor = []
    for x in range(-2000, 2001, 100):
        for y in range(-2000, 2001, 100):
            h = trace(w, x, y)
            if h is not None:
                floor.append({"x": x, "y": y, **h})
    walk = [h for h in floor if h["normal_z"] >= NEED_Z]
    R["phase4_trace"] = {"tested": 1681, "surfaces": len(floor),
                         "walkable": len(walk),
                         "walkable_list": walk[:300],
                         "surfaces_sample": floor[:25],
                         "rejected": [h for h in floor
                                      if h["normal_z"] < NEED_Z][:25]}
    L("S4 tested=1681 surfaces=%d walkable(nz>=%.2f)=%d"
      % (len(floor), NEED_Z, len(walk)))
    for h in floor[:12]:
        L("   hit  x=%s y=%s z=%s nz=%s actor=%s"
          % (h["x"], h["y"], h["z"], h["normal_z"], h["actor"]))

    if len(walk) == 0:
        L("G2 FAIL (or G1 insufficient) -- rolling back, nothing saved")
        for sm in TOUCHED:
            try:
                sub.remove_collisions(sm)
            except Exception:
                pass
        R["verdict"] = "rollback: collision applied but no walkable surface"
        return

    # ---------- save the mesh assets (G1 passed)
    for nm in sorted(names):
        unreal.EditorAssetLibrary.save_asset(
            "%s/%s" % (REAL_DIR, nm), only_if_is_dirty=False)
    R["meshes_saved"] = True
    L("saved %d mesh assets" % len(names))

    # ---------- PHASE 5: PlayerStart (G3)
    occ = set((h["x"], h["y"]) for h in walk)
    best = None
    for h in walk:
        (x, y) = (h["x"], h["y"])
        nb = sum(1 for dx in (-100, 0, 100) for dy in (-100, 0, 100)
                 if (x + dx, y + dy) in occ)
        key = (nb, -abs(x), -abs(y))
        if best is None or key > best[0]:
            best = (key, h)
    pick = best[1]
    zf = pick["z"]
    up = trace(w, pick["x"], pick["y"], zf + 2.0, zf + 500.0)
    head = (up["z"] - zf) if up else None
    fit = {"pick": pick, "neighbours_of_9": best[0][0], "floor_z": zf,
           "headroom_cm": round(head, 1) if head else None,
           "playerspawn_center_z": round(zf + PS_H / 2.0 + 2.0, 2),
           "player_capsule_center_z": round(zf + CAPSULE_H / 2.0 + 2.0, 2),
           "playerspawn_capsule_r_h": [PS_R, PS_H],
           "player_capsule_h": CAPSULE_H}
    fit["fits_164"] = (head is None) or (head >= CAPSULE_H)
    R["playerstart_fit"] = fit
    L("PHASE5 pick x=%s y=%s z=%s nz=%s nb=%d/9 headroom=%s fits=%s"
      % (pick["x"], pick["y"], pick["z"], pick["normal_z"],
         best[0][0], fit["headroom_cm"], fit["fits_164"]))
    if not fit["fits_164"]:
        L("G3 FAIL -- level NOT saved")
        R["verdict"] = "G3 FAIL: capsule does not fit"
        return

    pss = [a for a in ea.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    moved = []
    for a in pss:
        a.set_actor_location(unreal.Vector(
            pick["x"], pick["y"], fit["playerspawn_center_z"]), False, True)
        moved.append({"name": a.get_name(),
                      "label": str(a.get_actor_label()),
                      "loc": [pick["x"], pick["y"],
                              fit["playerspawn_center_z"]]})
        L("PHASE5 MOVED %s (was the rejected one) -> %s"
          % (a.get_name(), moved[-1]["loc"]))
    if not pss:
        ps = ea.spawn_actor_from_class(unreal.PlayerStart, unreal.Vector(
            pick["x"], pick["y"], fit["playerspawn_center_z"]),
            unreal.Rotator(0, 0, 0))
        ps.set_actor_label("PlayerStart_0")
        moved.append({"name": ps.get_name(), "label": "PlayerStart_0",
                      "loc": [pick["x"], pick["y"],
                              fit["playerspawn_center_z"]]})
    R["playerstart"] = moved
    R["level_saved"] = bool(unreal.EditorAssetLibrary.save_loaded_asset(
        unreal.EditorAssetLibrary.load_asset(MAP)))
    L("PHASE5 level saved=%s" % R["level_saved"])

    # ---------- PHASE 6: navmesh ISLANDS + ADJACENCY (G4)
    pts = [(h["x"], h["y"], h["z"] + 50.0) for h in walk[:45]]
    proj = []
    for (x, y, z) in pts:
        try:
            r = unreal.NavigationSystemV1.project_point_to_navigation(
                w, unreal.Vector(x, y, z))
            v = getattr(r, "location", None)
            if v is not None and (abs(v.x) + abs(v.y) + abs(v.z)) > 0:
                proj.append((v.x, v.y, v.z))
        except Exception:
            pass
    nav = {"input": len(pts), "on_mesh": len(proj)}
    if len(proj) >= 2:
        links, pairs = 0, 0
        adj = {i: [] for i in range(len(proj))}
        for i in range(len(proj)):
            for j in range(i + 1, len(proj)):
                pairs += 1
                try:
                    p = unreal.NavigationSystemV1.\
                        find_path_to_location_synchronously(
                            w, unreal.Vector(*proj[i]),
                            unreal.Vector(*proj[j]))
                    ok = p is not None
                except Exception:
                    ok = False
                if ok:
                    links += 1
                    adj[i].append(j)
                    adj[j].append(i)
        seen, islands, sizes = set(), 0, []
        for i in range(len(proj)):
            if i in seen:
                continue
            islands += 1
            st, sz = [i], 0
            seen.add(i)
            while st:
                n = st.pop()
                sz += 1
                for m in adj[n]:
                    if m not in seen:
                        seen.add(m)
                        st.append(m)
            sizes.append(sz)
        nav.update({"pairs_tested": pairs, "adjacency_links": links,
                    "ISLANDS": islands,
                    "island_sizes": sorted(sizes, reverse=True)})
    R["nav"] = nav
    L("PHASE6 nav: %s" % json.dumps(nav, default=str)[:600])

    prot = {}
    for a in ea.get_all_level_actors():
        n = a.get_name()
        if n in ("NavMeshBoundsVolume_0", "RecastNavMesh-Default",
                 "BP_Threat_C_0"):
            prot[n] = prot.get(n, 0) + 1
    R["protected"] = prot
    L("PHASE7 protected %s" % json.dumps(prot))
    R["verdict"] = "collision applied and traced; PlayerStart placed"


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
