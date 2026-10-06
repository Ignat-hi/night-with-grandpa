"""
homecol_nav.py -- re-measure Home's floor with the instrument that WORKS.

THE PIVOT, stated with its evidence:
  * line_trace_single returned null at 5/5 points in L_ParkNight, whose floor is
    documented at z=20 with a baked navmesh (nav_island_report.txt:36
    "island 0 n=441 x=[-5928,5928] y=[-5928,5928] z=[20,20]").
    So line_trace_single cannot produce a hit in this session. It is broken.
  * nav_island_report.txt:32-34 measured the park with
    NavigationSystemV1.project_point_to_navigation + pathfinding adjacency,
    NOT with line_trace. That is the instrument with a healthy reading.
  => the inherited figure "tested=1681 histogram={no-floor:1681}" is a phantom
     of the broken instrument, in the same species as the already-retraced
     "both-on-navmesh-but-no-path" string. It does not establish that Home has
     no floor. It establishes that the ray found nothing, which was never a
     question.

WHAT THIS RUN DOES, park first as the control:
  N1 park  21x21 step 600 cm  -> expect ~441/441, adjacency, ISLANDS=1
     If the park does NOT reproduce, the instrument is unavailable too and I
     report UNVERIFIED rather than a verdict.
  N2 Home  21x21 step 400 cm over its own NavMeshBoundsVolume extent
     (measured this session: loc (400,0,250), extent 4300x4300x450, so
     x -3900..4700, y -4300..4300)
  N3 per-mesh: project each of the 19 Home meshes' own bounds centre
  N4 probe the inherited player coords (-94,-10) and the authored
     PlayerStart_0 (700,400,0)
  N5 print the NavigationSystemV1 surface so any force-build entry point is
     recorded rather than guessed

Read-only. Nothing saved.
"""

import unreal
import json

HOME = "/Game/GrandpaNight/Maps/L_HomeDawn"
PARK = "/Game/GrandpaNight/Maps/L_ParkNight"
REPORT = r"E:/GNight/_staging/homecol_nav.json"

R = {"notes": []}


def L(m):
    unreal.log("[HCOLNAV] " + str(m))
    R["notes"].append(str(m))


def world():
    return unreal.get_editor_subsystem(
        unreal.UnrealEditorSubsystem).get_editor_world()


def proj(w, x, y, z):
    """project_point_to_navigation -- the instrument nav_island_report.txt used.
    Returns a rounded location dict, or None."""
    try:
        r = unreal.NavigationSystemV1.project_point_to_navigation(
            w, unreal.Vector(x, y, z))
    except Exception as e:
        return {"err": "%s: %s" % (type(e).__name__, str(e)[:80])}
    v = getattr(r, "location", None)
    if v is None:
        return None
    return {"x": round(v.x, 1), "y": round(v.y, 1), "z": round(v.z, 1)}


def linked(w, a, b):
    try:
        p = unreal.NavigationSystemV1.find_path_to_location_synchronously(
            w, unreal.Vector(a[0], a[1], a[2]),
            unreal.Vector(b[0], b[1], b[2]))
        return p is not None
    except Exception:
        return False


def grid_measure(w, x0, x1, y0, y1, step, z=0.0):
    pts = []
    tested = 0
    on = []
    for x in range(x0, x1 + 1, step):
        for y in range(y0, y1 + 1, step):
            tested += 1
            p = proj(w, x, y, z)
            if p and "x" in p:
                on.append((x, y, p))
    out = {"tested": tested, "on_mesh": len(on)}
    if len(on) < 2:
        out["verdict"] = "navmesh empty here"
        out["sample"] = on[:5]
        return out
    # adjacency by pathfinding, park-style
    links, pairs = 0, 0
    adj = {i: [] for i in range(len(on))}
    for i in range(len(on)):
        for j in range(i + 1, len(on)):
            pairs += 1
            a, b = on[i][2], on[j][2]
            if linked(w, (a["x"], a["y"], a["z"]),
                      (b["x"], b["y"], b["z"])):
                links += 1
                adj[i].append(j)
                adj[j].append(i)
    seen, islands, sizes = set(), 0, []
    for i in range(len(on)):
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
    zs = [p[2]["z"] for p in on]
    xs = [p[0] for p in on]
    ys = [p[1] for p in on]
    out.update({"pairs_tested": pairs, "adjacency_links": links,
                "ISLANDS": islands, "island_sizes": sorted(sizes, reverse=True),
                "grid_x": [min(xs), max(xs)], "grid_y": [min(ys), max(ys)],
                "grid_z_min": round(min(zs), 1),
                "grid_z_max": round(max(zs), 1),
                "z_histogram": {str(round(v)): sum(
                    1 for q in zs if round(q) == round(v))
                    for v in sorted(set(round(q) for q in zs))[:12]}})
    return out


def run():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

    # ---- N5 API surface first (cheap, informative)
    R["nav_api"] = [n for n in dir(unreal.NavigationSystemV1)
                    if not n.startswith("_")]
    L("N5 NavigationSystemV1 surface: %s"
      % ", ".join(n for n in R["nav_api"]
                  if any(k in n.lower() for k in
                         ("build", "project", "path", "random", "nearest",
                          "test", "navigation"))))

    # ---- N1 PARK CONTROL
    les.load_level(PARK)
    w = world()
    R["park_world"] = w.get_name() if w else None
    L("N1 control world %s" % R["park_world"])
    pk = grid_measure(w, -6000, 6000, -6000, 6000, 600, 0.0)
    R["park"] = pk
    L("N1 PARK: tested=%s on_mesh=%s adjacency=%s/%s ISLANDS=%s z=[%s..%s]"
      % (pk.get("tested"), pk.get("on_mesh"), pk.get("adjacency_links"),
         pk.get("pairs_tested"), pk.get("ISLANDS"), pk.get("grid_z_min"),
         pk.get("grid_z_max")))
    if not pk.get("on_mesh"):
        L("N1 PARK CONTROL FAILED -- instrument unavailable, everything "
          "downstream is UNVERIFIED")
        R["verdict"] = "INSTRUMENT UNAVAILABLE: park also projects 0 points"
        return

    # ---- N2 HOME
    les.load_level(HOME)
    w = world()
    R["home_world"] = w.get_name() if w else None
    L("N2 home world %s" % R["home_world"])
    if not w or "HomeDawn" not in w.get_name():
        R["fatal"] = "wrong map"
        return
    hm = grid_measure(w, -4000, 4400, -4000, 4000, 400, 0.0)
    R["home"] = hm
    L("N2 HOME: tested=%s on_mesh=%s adjacency=%s/%s ISLANDS=%s"
      % (hm.get("tested"), hm.get("on_mesh"), hm.get("adjacency_links"),
         hm.get("pairs_tested"), hm.get("ISLANDS")))

    # ---- N3 per-mesh projection at each mesh's own bounds centre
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
        p = proj(w, o.x, o.y, o.z)
        per.append({"actor": a.get_name(), "mesh": sm.get_name(),
                    "bounds_origin": [round(o.x, 1), round(o.y, 1),
                                      round(o.z, 1)],
                    "bounds_extent": [round(e.x, 1), round(e.y, 1),
                                      round(e.z, 1)],
                    "projected": p,
                    "on_mesh": bool(p and "x" in p)})
    R["per_mesh"] = per
    onm = sum(1 for m in per if m["on_mesh"])
    R["per_mesh_on_mesh"] = onm
    L("N3 %d/%d Home meshes project onto the navmesh at their own centre"
      % (onm, len(per)))
    for m in per:
        L("   %-18s %-22s org=%s ext=%s on_mesh=%s proj=%s"
          % (m["actor"], m["mesh"], m["bounds_origin"], m["bounds_extent"],
             m["on_mesh"], json.dumps(m["projected"])))

    # ---- N4 the inherited and authored coordinates
    probes = [("inherited_player", -94.0, -10.0),
              ("authored_PlayerStart_0", 700.0, 400.0),
              ("origin", 0.0, 0.0),
              ("volume_centre", 400.0, 0.0)]
    p4 = {}
    for lbl, x, y in probes:
        zs = {}
        for z in (0.0, 20.0, 50.0, 100.0):
            zs[str(int(z))] = proj(w, x, y, z)
        p4[lbl] = {"xy": [x, y], "by_z": zs}
        L("N4 %-22s %s" % (lbl, json.dumps(zs)))
    R["probes"] = p4

    # ---- protected actors, read-only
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
    R["protected"] = prot
    L("protected: %s" % json.dumps(prot))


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
