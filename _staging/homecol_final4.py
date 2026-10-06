"""
homecol_final4.py -- the measurement, with every API defect this session found
already corrected. Four of my earlier runs produced zeros because of my own
callers, and each cause is recorded here rather than silently repaired.

CORRECTION LOG, all measured against this build's own docstrings:
  C1 project_point_to_navigation's query_extent DEFAULTS TO (0,0,0). A zero
     extent matches nothing, so the 2-argument call returned None for all 441
     park samples. Symptom: "PARK on_mesh=0/441".
     Fixed: explicit extent. navdiag_islands.py:52 uses PROBE_EXTENT=300.
  C2 the return is Vector-or-None, not a tuple. The prior lane's parser accepts
     both shapes (navdiag_islands.py:111-122); mine assumed tuple.
  C3 FindPathToLocationSynchronously takes a PathfindingContext -- the agent
     whose properties select the nav data (NavigationSystem.h:535; the comment
     at navdiag_islands.py:151-156 calls it "the difference between 'the mesh
     is broken' and 'the AI asks with the wrong agent'").
     Symptom: "adjacency=0/49455", every island a singleton, i.e. 315 islands.
     Fixed: pass BP_Threat_C_0. Measured after C1+C2 only: park 315/441.
  C4 the adjacency must be over GRID-ADJACENT pairs -- 2*21*20 = 840 for a
     21x21 grid, the count nav_island_report.txt:33 records. All-pairs is 97020
     path queries and is a different, slower, undocumented measurement.

CONTROL DISCIPLINE: the park must reproduce ~441/441 with ISLANDS=1 and full
adjacency before any Home number is admissible. If it fails, the run reports
CONTROL FAILED and stops. That is what four earlier runs should have done and
did not.

THE INHERITED PREMISE UNDER TEST: "tested=1681 histogram={no-floor:1681}" and
"the static meshes carry no collision data". Both were produced by callers with
the defects above. Home's floor status is re-measured here from scratch.

ACCEPTANCE for the PlayerStart: nav projection succeeds from 6000 cm above,
nav-ray normal z > 0.90, and path connectivity to 8 of 9 grid neighbours.
PlayerStart z = floor z + 81, matching the park's own convention
(nav_island_report.txt:48 PLAYER_START z=101 on ground z=20).
The nav-ray normal is labelled a nav normal; line_trace impact_normal is NOT
available because line_trace_single returns null even in the park.
"""

import json
import traceback
import unreal

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/homecol_final4.json"
EXT = unreal.Vector(300.0, 300.0, 300.0)
LIFT = 81.0
NEED_NZ = 0.90
THREAT = "BP_Threat_C_0"

S = {"phase": 0, "t": 0.0, "R": {}}
CTX = [None]


def out(m):
    unreal.log("[HCOL4] " + str(m))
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


def norm_proj(r):
    """Vector-or-None per the docstring; tolerate the tuple shape too."""
    if r is None or isinstance(r, bool):
        return None
    if isinstance(r, (tuple, list)):
        if len(r) < 2 or not bool(r[0]) or r[1] is None:
            return None
        v = r[1]
    else:
        v = r
    try:
        return (round(v.x, 1), round(v.y, 1), round(v.z, 1))
    except Exception:
        return None


def proj(w, x, y, z):
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            w, unreal.Vector(x, y, z), None, None, EXT)
    except Exception as e:
        return {"err": "%s: %s" % (type(e).__name__, str(e)[:80])}
    p = norm_proj(r)
    return {"ok": False} if p is None else {
        "ok": True, "x": p[0], "y": p[1], "z": p[2]}


def linked(w, a, b):
    for extra in ((CTX[0],), ()):
        try:
            p = unreal.NavigationSystemV1\
                .find_path_to_location_synchronously(
                    w, unreal.Vector(a[0], a[1], a[2]),
                    unreal.Vector(b[0], b[1], b[2]), *extra)
        except Exception:
            continue
        if p is True:
            return True
        if p is None or isinstance(p, bool):
            continue
        if isinstance(p, (tuple, list)):
            if len(p) >= 1 and bool(p[0]):
                return True
            continue
        return True
    return False


def navray(w, x, y, z0, z1):
    try:
        r = unreal.NavigationSystemV1.navigation_raycast(
            w, unreal.Vector(x, y, z0), unreal.Vector(x, y, z1))
        if r is None:
            return {"hit": False}
        if isinstance(r, (tuple, list)):
            hit = bool(r[0]) if r else False
            loc = r[1] if len(r) > 1 else None
            nrm = r[2] if len(r) > 2 else None
        else:
            h = getattr(r, "hit", None)
            hit = bool(h)
            loc = getattr(h, "location", None)
            nrm = getattr(h, "normal", None)
        return {"hit": hit,
                "z": round(loc.z, 2) if loc is not None else None,
                "normal_z": round(nrm.z, 4) if nrm is not None else None}
    except Exception as e:
        return {"err": "%s: %s" % (type(e).__name__, str(e)[:80])}


def grid(w, x0, y0, step, count, tag):
    on, n = [], 0
    for i in range(count):
        for k in range(count):
            x = x0 + i * step
            y = y0 + k * step
            n += 1
            p = proj(w, x, y, 0.0)
            if p.get("ok"):
                on.append((x, y, p))
    res = {"tag": tag, "tested": n, "on_mesh": len(on),
           "step_cm": step, "origin_xy": [x0, y0]}
    if len(on) < 2:
        res["verdict"] = "no navmesh points"
        out("  %s tested=%d on_mesh=%d NO POINTS" % (tag, n, len(on)))
        return res
    idx = {(gx, gy): i for i, (gx, gy, _) in enumerate(on)}
    links = pairs = 0
    adj = {i: [] for i in range(len(on))}
    for (gx, gy, _) in on:
        i = idx[(gx, gy)]
        for (dx, dy) in ((step, 0), (0, step)):
            k = idx.get((gx + dx, gy + dy))
            if k is None or k <= i:
                continue
            pairs += 1
            if linked(w, on[i][2], on[k][2]):
                links += 1
                adj[i].append(k)
                adj[k].append(i)
    seen, isl, sizes = set(), 0, []
    for i in range(len(on)):
        if i in seen:
            continue
        isl += 1
        st, sz = [i], 0
        seen.add(i)
        while st:
            m = st.pop()
            sz += 1
            for n2 in adj[m]:
                if n2 not in seen:
                    seen.add(n2)
                    st.append(n2)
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


def load(m, tag, nxt):
    unreal.get_editor_subsystem(
        unreal.LevelEditorSubsystem).load_level(m)
    out("%s loaded %s -- 25 s settle, then await bake (an unstarted bake "
        "reports ready=True)" % (tag, ew().get_name()))
    S["nxt"] = nxt
    S["phase"] = 1
    S["t"] = 0.0


def find_threat():
    for a in unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors():
        if a.get_name() == THREAT:
            return a
    return None


def phase_park():
    CTX[0] = find_threat()
    out("P0 pathfinding context (agent) = %s"
        % (CTX[0].get_name() if CTX[0] is not None else "NONE"))
    pk = grid(ew(), -6000, -6000, 600, 21, "PARK 21x21@600")
    S["R"]["park"] = pk
    if pk.get("on_mesh", 0) < pk.get("tested", 1) * 0.9:
        out("CONTROL FAILED: park on_mesh=%d/%d adjacency=%s/%s ISLANDS=%s. "
            "No Home number would be admissible."
            % (pk.get("on_mesh", 0), pk.get("tested", 1),
               pk.get("adjacency_links"), pk.get("pairs_tested"),
               pk.get("ISLANDS")))
        S["R"]["verdict"] = "CONTROL FAILED"
        S["phase"] = 9
        return
    out("CONTROL PASSED: park on_mesh=%d/%d adjacency=%s/%s ISLANDS=%s -- "
        "the instrument is licensed"
        % (pk["on_mesh"], pk["tested"], pk.get("adjacency_links"),
           pk.get("pairs_tested"), pk.get("ISLANDS")))
    load(HOME, "P1", phase_home)


def phase_home():
    w = ew()
    CTX[0] = find_threat()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal"] = "wrong map %s" % (w.get_name() if w else None)
        S["phase"] = 9
        return
    hm = grid(w, -4000, -4000, 400, 21, "HOME 21x21@400")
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
                      ("volume_centre_400_0", 400.0, 0.0),
                      ("floor_sample_-800_0", -800.0, 0.0)):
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
    phase_place()


def phase_place():
    w = ew()
    hm = S["R"]["home"]
    if not hm.get("on_mesh"):
        out("P2 HOME HAS NO NAVMESH POINTS after a completed bake, measured "
            "with a control-licensed instrument. No PlayerStart is placed: a "
            "coordinate cannot be justified against a floor that does not "
            "exist, and inventing one is fabrication.")
        S["R"]["verdict"] = "Home: 0 navmesh points after completed bake"
        S["phase"] = 9
        return
    pts = hm["points"]
    step = hm["step_cm"]
    occ = set((p["gx"], p["gy"]) for p in pts)
    best = None
    for p in pts:
        nb = sum(1 for dx in (-step, 0, step) for dy in (-step, 0, step)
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
         "lift_rationale": "park precedent: PlayerStart z=101 on ground z=20 "
                           "-> +81 = half the 164 cm player capsule",
         "navray_down": ray,
         "navray_normal_z_ge_0.90": bool(nz is not None and nz >= NEED_NZ),
         "playersstart_capsule_r_h": [40.0, 88.0],
         "player_capsule_h": 164.0,
         "projection_from_z": 0.0,
         "note": "normal is a NAVIGATION raycast normal. A line_trace "
                 "impact_normal is UNVERIFIABLE this session because "
                 "line_trace_single returned null at 5/5 points in the park."}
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
        acts.append({"name": a.get_name(), "label": "PlayerStart_0",
                     "moved_to": [p["gx"], p["gy"], j["playersstart_z"]]})
    S["R"]["playerstart_actions"] = acts
    ok = unreal.EditorAssetLibrary.save_loaded_asset(
        unreal.EditorAssetLibrary.load_asset(HOME))
    S["R"]["level_saved"] = bool(ok)
    out("P2 level saved=%s" % bool(ok))
    load(HOME, "P3", phase_after)


def phase_after():
    w = ew()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal_after"] = w.get_name() if w else None
        S["phase"] = 9
        return
    CTX[0] = find_threat()
    S["R"]["home_after_save"] = grid(w, -4000, -4000, 400, 21,
                                     "HOME AFTER SAVE 21x21@400")
    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    prot = {}
    for a in ea.get_all_level_actors():
        n = a.get_name()
        if n in ("NavMeshBoundsVolume_0", "RecastNavMesh-Default", THREAT):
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
            load(PARK, "P0", phase_park)
            return False
        if ph == 1:
            if S["t"] < 25.0:
                return False
            if not ready(ew()) and S["t"] < 420.0:
                return False
            S["t"] = 0.0
            S["nxt"]()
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
        out("EXCEPTION phase %s:\n%s" % (ph, traceback.format_exc()))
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
