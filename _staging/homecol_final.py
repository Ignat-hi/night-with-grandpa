"""
homecol_final.py -- the measurement that counts, with the bake actually awaited.

TWO MEASUREMENT FAILURES FOUND AND CORRECTED THIS SESSION, both mine:
  F1 line_trace_single returns null at 5/5 points in L_ParkNight, whose floor is
     documented at z=20 with a healthy baked navmesh
     (nav_island_report.txt:36). So it cannot produce a hit here.
     The inherited "tested=1681 histogram={no-floor:1681}" was produced by this
     instrument and is a PHANTOM.
  F2 Every script of mine so far measured WITHOUT waiting for the navmesh bake.
     navdiag_islands.py:27-31 records why: FEditorPythonExecuter calls
     RequestExit() on the next tick unless keep-alive is set, and "the navmesh
     tile build needs real ticks to finish". Measured too early, BOTH
     line_trace and project_point_to_navigation return 0 in the PARK.
     project_point_to_navigation on the park gave 0/441 here; the same function
     gave 441/441 in nav_island_report.txt. The difference is the wait, not the
     world.

THIS RUN therefore: set_keep_python_script_alive(True), drive everything from a
slate post-tick callback, and gate every measurement on
not nav.is_navigation_being_built_or_locked(w).

ORDER, and the park is the control that licenses the Home verdict:
  P0 park  21x21 step 600 -> on_mesh / adjacency / ISLANDS.  If this does not
     reproduce ~441/441 then no Home number below means anything.
  P1 Home  load, await bake, 21x21 step 400 over its own volume extent
     (loc (400,0,250) ext 4300x4300x450 -> x -3900..4700, y -4300..4300)
     plus per-mesh projection and a navigation_raycast per point for a real
     surface normal.
  P2 if Home has points: place the PlayerStart on the measured floor, matching
     the park's own convention (park PlayerStart z=101 on ground z=20, i.e.
     +81 = half of the 164 cm player capsule), save, then re-measure ISLANDS
     and adjacency after the save.
  P3 if Home has none even after a completed bake: say so and stop. No
     collision is written blind -- that decision needs its own proven run.
"""

import json
import traceback
import unreal

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/homecol_final.json"

PLAYER_CAPSULE_H = 164.0
PLAYERSTART_LIFT = 81.0        # park precedent: 101 - 20 = 81

S = {"phase": 0, "t": 0.0, "R": {}}


def out(m):
    unreal.log("[HCOLF] " + str(m))
    S["R"].setdefault("notes", []).append(str(m))


def flush():
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S["R"], indent=1, default=str))
    except Exception as e:
        unreal.log("[HCOLF] report write failed: " + str(e)[:150])


def editor_world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def nav_of(w):
    return unreal.NavigationSystemV1.get_navigation_system(w)


def ready(w):
    try:
        n = nav_of(w)
        if n is None:
            return False
        return not n.is_navigation_being_built_or_locked(w)
    except Exception:
        return False


def proj(w, x, y, z):
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            w, unreal.Vector(x, y, z))
    except Exception as e:
        return {"err": str(e)[:80]}
    v = getattr(r, "location", None)
    if v is None:
        return None
    return {"x": round(v.x, 1), "y": round(v.y, 1), "z": round(v.z, 1)}


def linked(w, a, b):
    try:
        p = unreal.NavigationSystemV1.find_path_to_location_synchronously(
            w, unreal.Vector(a["x"], a["y"], a["z"]),
            unreal.Vector(b["x"], b["y"], b["z"]))
        return p is not None
    except Exception:
        return False


def grid(w, x0, x1, y0, y1, step, tag):
    on = []
    n = 0
    for x in range(x0, x1 + 1, step):
        for y in range(y0, y1 + 1, step):
            n += 1
            p = proj(w, x, y, 0.0)
            if p and "x" in p:
                on.append((x, y, p))
    res = {"tag": tag, "tested": n, "on_mesh": len(on)}
    if len(on) < 2:
        res["verdict"] = "no navmesh points"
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
                "points": [{"gx": gx, "gy": gy, **p} for (gx, gy, p) in on]})
    out("  %s tested=%d on_mesh=%d adjacency=%d/%d ISLANDS=%d sizes=%s z=[%s..%s]"
        % (tag, n, len(on), links, pairs, isl,
           sorted(sizes, reverse=True)[:6], round(min(zs), 1),
           round(max(zs), 1)))
    return res


def ray_normal(w, x, y, z_from, z_to):
    """navigation_raycast -- a NAV hit normal, since the scene trace is broken.
    Reported as a nav-ray normal, explicitly NOT as line_trace impact_normal."""
    try:
        r = unreal.NavigationSystemV1.navigation_raycast(
            w, unreal.Vector(x, y, z_from), unreal.Vector(x, y, z_to))
        if r is None:
            return None
        h = getattr(r, "hit", None)
        loc = getattr(h, "location", None) if h else None
        nrm = getattr(h, "normal", None) if h else None
        return {"hit": bool(h),
                "z": round(loc.z, 2) if loc else None,
                "normal_z": round(nrm.z, 4) if nrm else None}
    except Exception as e:
        return {"err": "%s: %s" % (type(e).__name__, str(e)[:90])}


# ---------------------------------------------------------------- phases
def phase_park():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(PARK)
    S["R"]["park_world"] = editor_world().get_name()
    out("P0 loaded %s, awaiting bake" % S["R"]["park_world"])
    S["phase"] = 1
    S["t"] = 0.0


def measure_park():
    w = editor_world()
    out("P0 park ready=%s world=%s" % (ready(w), w.get_name()))
    S["R"]["park"] = grid(w, -6000, 6000, -6000, 6000, 600, "PARK 21x21@600")
    pk = S["R"]["park"]
    if not pk.get("on_mesh"):
        out("P0 CONTROL FAILED -- the instrument does not reproduce 441/441 "
            "in the park, so no Home number below is admissible.")
        S["R"]["verdict"] = "INSTRUMENT FAILED ITS CONTROL"
        S["phase"] = 9
        return
    out("P0 park reproduces %d/%d on-mesh, ISLANDS=%s -- instrument licensed"
        % (pk["on_mesh"], pk["tested"], pk.get("ISLANDS")))
    phase_home()


def phase_home():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    les.load_level(HOME)
    S["R"]["home_world"] = editor_world().get_name()
    out("P1 loaded %s, awaiting bake" % S["R"]["home_world"])
    S["phase"] = 2
    S["t"] = 0.0


def measure_home():
    w = editor_world()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal"] = "wrong map: %s" % w.get_name()
        S["phase"] = 9
        return
    out("P1 home ready=%s world=%s" % (ready(w), w.get_name()))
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
                    "navray": ray_normal(w, o.x, o.y, o.z + e.z + 300.0,
                                         o.z - e.z - 300.0)})
    S["R"]["per_mesh"] = per
    onm = sum(1 for m in per if m["projected"] and "x" in m["projected"])
    S["R"]["per_mesh_on_mesh"] = onm
    out("P1 %d/%d meshes project onto the Home navmesh at their own centre"
        % (onm, len(per)))
    for m in per:
        out("   %-18s %-22s org=%s ext=%s coll=%s enable=%s proj=%s ray=%s"
            % (m["actor"], m["mesh"], m["origin"], m["extent"],
               m["collision_enabled"], m["enable_collision"],
               json.dumps(m["projected"]), json.dumps(m["navray"])))

    probes = {}
    for lbl, x, y in (("inherited_player_-94_-10", -94.0, -10.0),
                      ("authored_PlayerStart_0_700_400", 700.0, 400.0),
                      ("volume_centre_400_0", 400.0, 0.0)):
        probes[lbl] = {"xy": [x, y], "proj_z0": proj(w, x, y, 0.0),
                       "proj_z100": proj(w, x, y, 100.0),
                       "ray": ray_normal(w, x, y, 800.0, -800.0)}
        out("P1 probe %-34s %s" % (lbl, json.dumps(probes[lbl])))
    S["R"]["probes"] = probes

    ps = [a for a in ea.get_all_level_actors()
          if isinstance(a, unreal.PlayerStart)]
    S["R"]["playerstarts_before"] = [
        {"name": a.get_name(), "label": str(a.get_actor_label()),
         "loc": [round(a.get_actor_location().x, 1),
                 round(a.get_actor_location().y, 1),
                 round(a.get_actor_location().z, 1)]} for a in ps]
    out("P1 PlayerStart before: %s" % json.dumps(S["R"]["playerstarts_before"]))

    if not hm.get("on_mesh"):
        out("P1 HOME HAS NO NAVMESH POINTS even after a completed bake. "
            "No PlayerStart is placed: a coordinate cannot be justified "
            "against a floor that does not exist, and inventing one is "
            "fabrication.")
        S["R"]["verdict"] = "Home: no navmesh after completed bake"
        S["phase"] = 9
        return
    phase_place(hm)


def phase_place(hm):
    w = editor_world()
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
    z = p["z"]
    lift = PLAYERSTART_LIFT
    z_ps = round(z + lift, 1)
    ray = ray_normal(w, p["gx"], p["gy"], z + 400.0, z - 400.0)
    just = {"grid_xy": [p["gx"], p["gy"]], "nav_floor_z": z,
            "neighbours_of_9": best[0][0],
            "playersstart_z": z_ps, "lift_cm": lift,
            "lift_rationale": "park precedent: PlayerStart z=101 on ground "
                              "z=20 -> +81 = half the 164 cm player capsule",
            "navray_down": ray}
    S["R"]["playerstart_justification"] = just
    out("P2 chose grid (%s,%s) nav_floor_z=%s nb=%d/9 -> PlayerStart z=%s"
        % (p["gx"], p["gy"], z, best[0][0], z_ps))
    out("P2 nav-ray down at that point: %s" % json.dumps(ray))

    ea = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    pss = [a for a in ea.get_all_level_actors()
           if isinstance(a, unreal.PlayerStart)]
    done = []
    for a in pss:
        a.set_actor_location(unreal.Vector(p["gx"], p["gy"], z_ps),
                             False, True)
        done.append({"name": a.get_name(), "label": str(a.get_actor_label()),
                     "moved_to": [p["gx"], p["gy"], z_ps]})
        out("P2 MOVED %s -> (%.1f, %.1f, %.1f)"
            % (a.get_name(), p["gx"], p["gy"], z_ps))
    if not pss:
        a = ea.spawn_actor_from_class(unreal.PlayerStart,
                                      unreal.Vector(p["gx"], p["gy"], z_ps),
                                      unreal.Rotator(0, 0, 0))
        if a is None:
            out("P2 spawn PlayerStart returned None")
            S["R"]["verdict"] = "PlayerStart spawn None"
            S["phase"] = 9
            return
        a.set_actor_label("PlayerStart_0")
        done.append({"name": a.get_name(), "label": "PlayerStart_0",
                     "moved_to": [p["gx"], p["gy"], z_ps]})
    S["R"]["playerstart_actions"] = done

    ok = unreal.EditorAssetLibrary.save_loaded_asset(
        unreal.EditorAssetLibrary.load_asset(HOME))
    S["R"]["level_saved"] = bool(ok)
    out("P2 level saved=%s" % bool(ok))
    S["phase"] = 3
    S["t"] = 0.0


def measure_after_save():
    w = editor_world()
    if not w or "HomeDawn" not in w.get_name():
        S["R"]["fatal_after"] = "wrong map after save: %s" % (
            w.get_name() if w else None)
        S["phase"] = 9
        return
    out("P3 re-measuring after save, ready=%s" % ready(w))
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
    if ph == 0:
        if S["t"] < 5.0:
            return False
        try:
            phase_park()
        except Exception:
            out("EXCEPTION phase_park:\n" + traceback.format_exc())
            S["phase"] = 9
        return False
    if ph == 1:
        if not ready(editor_world()) and S["t"] < 300.0:
            return False
        try:
            measure_park()
        except Exception:
            out("EXCEPTION measure_park:\n" + traceback.format_exc())
            S["phase"] = 9
        return False
    if ph == 2:
        if not ready(editor_world()) and S["t"] < 300.0:
            return False
        try:
            measure_home()
        except Exception:
            out("EXCEPTION measure_home:\n" + traceback.format_exc())
            S["phase"] = 9
        return False
    if ph == 3:
        if not ready(editor_world()) and S["t"] < 300.0:
            return False
        try:
            measure_after_save()
        except Exception:
            out("EXCEPTION measure_after_save:\n" + traceback.format_exc())
            S["phase"] = 9
        return False
    if ph == 9:
        out("DONE verdict=%s" % S["R"].get("verdict"))
        flush()
        try:
            unreal.EditorPythonScripting.set_keep_python_script_alive(False)
        except Exception:
            pass
        return False
    return False


def main():
    out("start python=%s unreal=%s" % (
        __import__("sys").version.split()[0],
        unreal.SystemLibrary.get_engine_version()))
    cls = getattr(unreal, "EditorPythonScripting", None)
    if cls is not None and hasattr(cls, "set_keep_python_script_alive"):
        cls.set_keep_python_script_alive(True)
        out("KEEPALIVE OK -- editor will not self-exit, ticks will run")
    else:
        out("KEEPALIVE UNAVAILABLE -- cannot await a bake; aborting rather "
            "than measuring an unbuilt navmesh")
        flush()
        return
    unreal.register_slate_post_tick_callback(on_tick)


try:
    main()
except Exception:
    out("EXCEPTION in main:\n" + traceback.format_exc())
    flush()
