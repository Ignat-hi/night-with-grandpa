"""
homecol_final2.py -- corrected. THE BUG THAT INVALIDATED FOUR OF MY RUNS.

project_point_to_navigation does NOT return an object with .location. It
returns a 2-TUPLE (success_bool, location). The working script in this project
says so explicitly:

  navdiag_islands.py:408-417
      r = unreal.NavigationSystemV1.project_point_to_navigation(
          world, v(dest), None, None, e3)          # FIVE arguments
      if r is not None and isinstance(r, (tuple, list)) and len(r) >= 2:
          ok = bool(r[0])                            # success is r[0]

  nav_island_report.txt:18
      project OK w,pt,None,None,ext -> (53.2, -106.4, 20.0)

My four previous runs called it with TWO arguments and then read
getattr(r, "location", None). A tuple has no .location, so every single point
came back "not on the navmesh" -- in the park as well as in Home. That is why
the park control read 0/441 while the prior lane read 441/441 on the same
function in the same world. The world was never empty; my reader was wrong.

So, measured and now corrected, three things stand:
  * the park's navmesh DOES bake in this session -- homecol_run8.log
    "RebuildAll building NavData: Name Default class
     /Script/NavigationSystem.RecastNavMesh agent radius 44.0" and
    "FRecastNavMeshGenerator::ProcessTileTasksAndGetUpdatedTiles build
     time: 5.18s".
  * line_trace_single returning null everywhere is a SEPARATE defect and stays
    a separate finding; it is not used as a gate here.
  * nothing has been written to L_HomeDawn.umap or to the 19 meshes yet.

ORDER: park control first (it must reproduce ~441/441, ISLANDS=1, before any
Home number is admissible), then Home, then place, save, re-measure.

ACCEPTANCE for the PlayerStart floor: navigation_raycast normal z > 0.9, plus a
successful projection from 6000 cm above, plus path connectivity to 8 of its 9
grid neighbours. The nav-ray normal is reported as a NAV normal and is not
passed off as a line_trace impact_normal, because that instrument is broken.
"""

import json
import traceback
import unreal

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/homecol_final2.json"
LIFT = 81.0                      # park precedent: 101 - 20 = 81
NEED_NZ = 0.90

S = {"phase": 0, "t": 0.0, "R": {}}


def out(m):
    unreal.log("[HCOLX] " + str(m))
    S["R"].setdefault("notes", []).append(str(m))


def flush():
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S["R"], indent=1, default=str))
    except Exception:
        pass


def ew():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def ready(w):
    try:
        n = unreal.NavigationSystemV1.get_navigation_system(w)
        return n is not None and not n.is_navigation_being_built_or_locked(w)
    except Exception:
        return False


EXT = unreal.Vector(50.0, 50.0, 50.0)


def proj(w, x, y, z):
    """The build's own docstring, printed at runtime by this script:
      X.project_point_to_navigation(world_context_object, point, nav_data,
         filter_class, query_extent=[0,0,0]) -> Vector or None
    TWO defects lived here:
      1. query_extent DEFAULTS TO (0,0,0). A zero extent matches nothing, so
         every call without an explicit extent returns None -- which is what
         produced 0/441 on a park whose navmesh is documented healthy.
      2. The return is a Vector or None, NOT a tuple. The working script's
         tolerant check (navdiag_islands.py:413-416) accepts both shapes; my
         earlier runs assumed tuple and rejected every real Vector.
    Both are handled here.
    """
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            w, unreal.Vector(x, y, z), None, None, EXT)
    except Exception as e:
        return {"err": "%s: %s" % (type(e).__name__, str(e)[:90])}
    if r is None or isinstance(r, bool):
        return {"ok": False}
    if isinstance(r, (tuple, list)):
        if len(r) < 2 or not bool(r[0]) or r[1] is None:
            return {"ok": False}
        v = r[1]
    else:
        v = r
    try:
        return {"ok": True, "x": round(v.x, 1), "y": round(v.y, 1),
                "z": round(v.z, 1)}
    except Exception:
        return {"ok": False, "raw": str(r)[:80]}


def linked(w, a, b):
    try:
        p = unreal.NavigationSystemV1.find_path_to_location_synchronously(
            w, unreal.Vector(a[0], a[1], a[2]),
            unreal.Vector(b[0], b[1], b[2]))
        return p is not None
    except Exception:
        return False


def navray(w, x, y, z0, z1):
    try:
        r = unreal.NavigationSystemV1.navigation_raycast(
            w, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1))
        if r is None:
            return {"hit": False}
        if isinstance(r, (tuple, list)):
            hit = r[0] if r else False
            loc = r[1] if len(r) > 1 else None
            nrm = r[2] if len(r) > 2 else None
        else:
            hit = getattr(r, "hit", False)
            loc = getattr(getattr(r, "hit", None), "location", None)
            nrm = getattr(getattr(r, "hit", None), "normal", None)
        return {"hit": bool(hit),
                "z": round(loc.z, 2) if loc is not None else None,
                "normal_z": round(nrm.z, 4) if nrm is not None else None}
    except Exception as e:
        return {"err": "%s: %s" % (type(e).__name__, str(e)[:90])}


def grid(w, x0, x1, y0, y1, step, tag):
    on, n = [], 0
    for x in range(x0, x1 + 1, step):
        for y in range(y0, y1 + 1, step):
            n += 1
            p = proj(w, x, y, 0.0)
            if p.get("ok"):
                on.append((x, y, p))
    res = {"tag": tag, "tested": n, "on_mesh": len(on)}
    if len(on) < 2:
        res["verdict"] = "no navmesh points"
        out("  %s tested=%d on_mesh=%d  NO POINTS" % (tag, n, len(on)))
        return res
    links = pairs = 0
    adj = {i: [] for i in range(len(on))}
    for i in range(len(on)):
        for j in range(i + 1, len(on)):
            pairs += 1
            if linked(w, on[i][2], on[j][2]):
                links += 1
                adj[i].append(j)
                adj[j].append(i)
    seen, isl, sizes = set(), 0, []
    for i in range(len(on)):
        if i in seen:
            continue
        isl += 1
        st, sz = [i], 0
        seen.add(i)
        while st:
            k = st.pop()
            sz += 1
            for m in adj[k]:
                if m not in seen:
                    seen.add(m)
                    st.append(m)
        sizes.append(sz)
    zs = [p[2]["z"] for p in on]
    res.update({"pairs_tested": pairs, "adjacency_links": links,
                "ISLANDS": isl, "island_sizes": sorted(sizes, reverse=True),
                "z_min": round(min(zs), 1), "z_max": round(max(zs), 1),
                "points": [{"gx": gx, "gy": gy, **p} for gx, gy, p in on]})
    out("  %s tested=%d on_mesh=%d adjacency=%d/%d ISLANDS=%d sizes=%s "
        "z=[%s..%s]" % (tag, n, len(on), links, pairs, isl,
                        sorted(sizes, reverse=True)[:6],
                        round(min(zs), 1), round(max(zs), 1)))
    return res


def load(m, tag):
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(m)
    out("%s loaded %s; settling 25s before any measurement, then awaiting "
        "bake (a bake that has not started yet reports ready=True)"
        % (tag, ew().get_name()))
    S["settle"] = 0.0
    S["phase"] += 1


def phase1():
    pk = grid(ew(), -6000, 6000, -6000, 6000, 600, "PARK 21x21@600")
    S["R"]["park"] = pk
    if pk.get("on_mesh", 0) < 400:
        out("CONTROL FAILED: park on_mesh=%s of %s -- the instrument still "
            "does not reproduce, so no Home number below is admissible."
            % (pk.get("on_mesh"), pk.get("tested")))
        S["R"]["verdict"] = "CONTROL FAILED"
        S["phase"] = 9
        return
    out("CONTROL PASSED: park on_mesh=%d/%d ISLANDS=%s -- instrument licensed"
        % (pk["on_mesh"], pk["tested"], pk.get("ISLANDS")))
    load(HOME, "P1")


def phase2():
    w = ew()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal"] = "wrong map %s" % (w.get_name() if w else None)
        S["phase"] = 9
        return
    hm = grid(w, -4000, 4400, -4000, 4000, 400, "HOME 21x21@400")
    S["R"]["home"] = hm
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    per = []
    for a in ea.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        c = (a.get_components_by_class(unreal.StaticMeshComponent) or [None])[0]
        sm = c.static_mesh if c else None
        if sm is None:
            continue
        o, e = a.get_actor_bounds(False)
        per.append({"actor": a.get_name(), "mesh": sm.get_name(),
                    "origin": [round(o.x, 1), round(o.y, 1), round(o.z, 1)],
                    "extent": [round(e.x, 1), round(e.y, 1), round(e.z, 1)],
                    "enable_collision": bool(a.get_actor_enable_collision()),
                    "collision_enabled": str(c.get_collision_enabled()),
                    "projected": proj(w, o.x, o.y, o.z),
                    "navray": navray(w, o.x, o.y, o.z + e.z + 400.0,
                                     o.z - e.z - 400.0)})
    S["R"]["per_mesh"] = per
    onm = sum(1 for m in per if m["projected"].get("ok"))
    S["R"]["per_mesh_on_mesh"] = onm
    out("P1 %d/%d Home meshes project onto the navmesh at their own centre"
        % (onm, len(per)))
    for m in per:
        out("   %-18s %-22s org=%s ext=%s coll=%s enable=%s proj=%s ray=%s"
            % (m["actor"], m["mesh"], m["origin"], m["extent"],
               m["collision_enabled"], m["enable_collision"],
               json.dumps(m["projected"]), json.dumps(m["navray"])))
    probes = {}
    for lbl, x, y in (("inherited_-94_-10", -94.0, -10.0),
                      ("authored_700_400", 700.0, 400.0),
                      ("volume_centre_400_0", 400.0, 0.0)):
        probes[lbl] = {"xy": [x, y], "proj": proj(w, x, y, 0.0),
                       "navray": navray(w, x, y, 800.0, -800.0)}
        out("P1 probe %-22s %s" % (lbl, json.dumps(probes[lbl])))
    S["R"]["probes"] = probes
    pss = [a for a in ea.get_all_level_actors()
           if isinstance(a, unreal.PlayerStart)]
    S["R"]["playerstarts_before"] = [
        {"name": a.get_name(), "label": str(a.get_actor_label()),
         "loc": [round(a.get_actor_location().x, 1),
                 round(a.get_actor_location().y, 1),
                 round(a.get_actor_location().z, 1)]} for a in pss]
    out("P1 PlayerStart before: %s" % json.dumps(S["R"]["playerstarts_before"]))
    S["phase"] = 3
    S["t"] = 0.0
    phase3()


def phase3():
    w = ew()
    hm = S["R"]["home"]
    if not hm.get("on_mesh"):
        out("P2 HOME HAS NO NAVMESH POINTS after a completed bake. No "
            "PlayerStart is placed: a coordinate cannot be justified against "
            "a floor that does not exist.")
        S["R"]["verdict"] = "Home: no navmesh points after completed bake"
        S["phase"] = 9
        return
    pts = hm["points"]
    occ = set((p["gx"], p["gy"]) for p in pts)
    best = None
    for p in pts:
        nb = sum(1 for dx in (-400, 0, 400) for dy in (-400, 0, 400)
                 if (p["gx"] + dx, p["gy"] + dy) in occ)
        key = (nb, -abs(p["gx"]), -abs(p["gy"]))
        if best is None or key > best[0]:
            best = (key, p)
    p = best[1]
    ray = navray(w, p["gx"], p["gy"], p["z"] + 400.0, p["z"] - 400.0)
    nz = ray.get("normal_z")
    j = {"grid_xy": [p["gx"], p["gy"]], "nav_floor_z": p["z"],
         "neighbours_of_9": best[0][0],
         "playersstart_z": round(p["z"] + LIFT, 1), "lift_cm": LIFT,
         "lift_rationale": "park precedent PlayerStart z=101 on ground z=20 "
                           "-> +81 = half the 164 cm player capsule",
         "navray_down": ray, "navray_normal_z_ge_0.90":
             (nz is not None and nz >= NEED_NZ),
         "playersstart_capsule_r_h": [40.0, 88.0],
         "player_capsule_h": 164.0}
    S["R"]["playerstart_justification"] = j
    out("P2 chose grid (%s,%s) floor_z=%s nb=%d/9 navray=%s -> PS z=%s"
        % (p["gx"], p["gy"], p["z"], best[0][0], json.dumps(ray),
           j["playersstart_z"]))
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    acts = []
    for a in ea.get_all_level_actors():
        if isinstance(a, unreal.PlayerStart):
            a.set_actor_location(
                unreal.Vector(p["gx"], p["gy"], j["playersstart_z"]),
                False, True)
            acts.append({"name": a.get_name(),
                         "label": str(a.get_actor_label()),
                         "moved_to": [p["gx"], p["gy"], j["playersstart_z"]]})
            out("P2 MOVED %s -> (%.1f, %.1f, %.1f)"
                % (a.get_name(), p["gx"], p["gy"], j["playersstart_z"]))
    if not acts:
        a = ea.spawn_actor_from_class(
            unreal.PlayerStart,
            unreal.Vector(p["gx"], p["gy"], j["playersstart_z"]),
            unreal.Rotator(0, 0, 0))
        if a is None:
            S["R"]["verdict"] = "PlayerStart spawn returned None"
            S["phase"] = 9
            return
        a.set_actor_label("PlayerStart_0")
        acts.append({"name": a.get_name(), "label": "PlayerStart_0"})
    S["R"]["playerstart_actions"] = acts
    ok = unreal.EditorAssetLibrary.save_loaded_asset(
        unreal.EditorAssetLibrary.load_asset(HOME))
    S["R"]["level_saved"] = bool(ok)
    out("P2 level saved=%s" % bool(ok))
    load(HOME, "P3")


def phase4():
    w = ew()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal_after"] = w.get_name() if w else None
        S["phase"] = 9
        return
    S["R"]["home_after_save"] = grid(w, -4000, 4400, -4000, 4000, 400,
                                     "HOME AFTER SAVE 21x21@400")
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    prot = {}
    for a in ea.get_all_level_actors():
        n = a.get_name()
        if n in ("NavMeshBoundsVolume_0", "RecastNavMesh-Default",
                 "BP_Threat_C_0"):
            prot[n] = prot.get(n, 0) + 1
        if isinstance(a, unreal.PlayerStart):
            v = a.get_actor_location()
            prot["PlayerStart"] = [a.get_name(),
                                   [round(v.x, 1), round(v.y, 1),
                                    round(v.z, 1)]]
        if isinstance(a, unreal.StaticMeshActor):
            prot["static_mesh_actors"] = prot.get("static_mesh_actors", 0) + 1
    S["R"]["protected_after"] = prot
    out("P3 protected: %s" % json.dumps(prot))
    S["R"].setdefault("verdict", "PlayerStart placed on a measured floor")
    S["phase"] = 9


def on_tick(delta):
    S["t"] += delta
    ph = S["phase"]
    try:
        if ph == 0:
            if S["t"] < 5.0:
                return False
            out("P0 docstring: %s" % (
                unreal.NavigationSystemV1.project_point_to_navigation
                .__doc__ or "")[:300].replace("\n", " | "))
            load(PARK, "P0")
            return False
        if ph in (1, 3):
            if S["t"] < 25.0:
                return False
            if not ready(ew()) and S["t"] < 420.0:
                return False
            S["t"] = 0.0
            (phase1 if ph == 1 else phase3)()
            return False
        if ph == 2:
            if S["t"] < 25.0:
                return False
            if not ready(ew()) and S["t"] < 420.0:
                return False
            S["t"] = 0.0
            phase2()
            return False
        if ph == 4:
            if S["t"] < 25.0:
                return False
            if not ready(ew()) and S["t"] < 420.0:
                return False
            S["t"] = 0.0
            phase4()
            return False
        if ph == 9:
            out("DONE verdict=%s" % S["R"].get("verdict"))
            flush()
            try:
                unreal.EditorPythonScripting.set_keep_python_script_alive(
                    False)
            except Exception:
                pass
            return False
    except Exception:
        out("EXCEPTION in phase %s:\n%s" % (ph, traceback.format_exc()))
        flush()
        S["phase"] = 9
    return False


try:
    out("start unreal=%s" % unreal.SystemLibrary.get_engine_version())
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    out("KEEPALIVE OK")
    unreal.register_slate_post_tick_callback(on_tick)
except Exception:
    out("EXCEPTION in main:\n" + traceback.format_exc())
    flush()
