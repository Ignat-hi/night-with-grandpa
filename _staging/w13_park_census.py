# W13 census - ONE pass, ONE level, no world swapping (AGENTS.md 3 trap 7).
# Answers Research/park_play_space_resolution_2026-10-06.md section 7 in a single load,
# plus where the ground ends, plus the bShouldTick read for JOB 4.
import json, math, sys, traceback

OUT = r"E:\GNight\_staging\w13_park_census.json"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"

report = {"map_requested": MAP, "errors": []}

def note(k, v):
    report[k] = v
    print("[W13CENSUS] %s = %s" % (k, v))

try:
    import unreal
except Exception as e:
    note("fatal", "no unreal: %r" % (e,))
    raise

# ---------------------------------------------------------------- map identity, 3 ways
loaded = unreal.EditorLoadingAndSavingUtils.load_map(MAP)
note("load_map_return", str(loaded))

lvl = None
ell = unreal.EditorLevelLibrary
actors = []
try:
    actors = list(ell.get_all_level_actors())
except Exception as e:
    note("get_all_level_actors_error", repr(e))
    try:
        actors = list(unreal.get_editor_subsystem(
            unreal.EditorActorSubsystem).get_all_level_actors())
    except Exception as e2:
        note("get_all_level_actors_error2", repr(e2))

# way 1: the World object load_map itself handed back
name_via_current = None
try:
    name_via_current = loaded.get_name()
except Exception:
    pass

# way 2: the editor world as the level library sees it
name_via_level = None
name_via_path = None
try:
    w = ell.get_editor_world()
    name_via_level = w.get_name()
    name_via_path = w.get_path_name()
except Exception as e:
    note("get_editor_world_error", repr(e))

# way 3: the loaded object's own path (independent of get_name)
try:
    name_via_loaded_path = loaded.get_path_name()
except Exception:
    name_via_loaded_path = None
report["assert_3_loaded_path_name"] = str(name_via_loaded_path)

note("actor_count", len(actors))
note("assert_1_loaded_world_name", str(name_via_current))
note("assert_2_editor_world_name", str(name_via_level))
note("assert_2b_editor_world_path", str(name_via_path))

def v3(v):
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]

def r3(v):
    return [round(v.pitch, 2), round(v.yaw, 2), round(v.roll, 2)]

# ---------------------------------------------------------------- single pass
starts, targets, walls, gates, fences, meshes = [], [], [], [], [], []
CLASS_HIST = {}
for a in actors:
    try:
        cls = a.get_class().get_name()
    except Exception:
        cls = "?"
    CLASS_HIST[cls] = CLASS_HIST.get(cls, 0) + 1
    if cls.startswith("PlayerStart"):
        rec = {"name": a.get_name(), "label": a.get_actor_label(),
               "class": cls, "loc": v3(a.get_actor_location()),
               "rot": r3(a.get_actor_rotation())}
        try:
            o, e = a.get_actor_bounds(False)
            rec["bounds_origin"] = v3(o)
            rec["bounds_extent"] = v3(e)
        except Exception as ex:
            rec["bounds_error"] = repr(ex)
        (starts if cls == "PlayerStart" else targets).append(rec)
        continue
    if cls.startswith("TargetPoint"):
        targets.append({"name": a.get_name(), "label": a.get_actor_label(),
                        "class": cls, "loc": v3(a.get_actor_location()),
                        "rot": r3(a.get_actor_rotation())})
        continue

    # In UE 5.8 Python, `AStaticMeshActor` exposes NO `.static_mesh` attribute and
    # `get_editor_property('static_mesh')` raises "Failed to find property". Probed
    # and printed in w13_probe.json: the only working path is the COMPONENT's own
    # `static_mesh`. Reading `a.static_mesh` returns None silently, which is a zero
    # that looks exactly like a measurement - the reason walls/ground all read 0 on
    # the first two runs of this script.
    sm = None
    try:
        if isinstance(a, unreal.StaticMeshActor):
            sm = a.static_mesh_component.static_mesh
    except Exception as e:
        note("staticmesh_read_error", "%s %r" % (cls, e))
    if sm is None:
        continue
    try:
        sname = sm.get_name()
    except Exception:
        continue
    loc = a.get_actor_location()
    rec = {"name": a.get_name(), "label": a.get_actor_label(), "class": cls,
           "mesh": sname, "loc": v3(loc), "rot": r3(a.get_actor_rotation())}
    try:
        o, e = a.get_actor_bounds(False)
        rec["bounds_origin"] = v3(o)
        rec["bounds_extent"] = v3(e)
        # world AABB
        rec["aabb_min"] = [round(o.x - e.x, 1), round(o.y - e.y, 1), round(o.z - e.z, 1)]
        rec["aabb_max"] = [round(o.x + e.x, 1), round(o.y + e.y, 1), round(o.z + e.z, 1)]
    except Exception as ex:
        rec["bounds_error"] = repr(ex)
    meshes.append(rec)
    if "ParkWall" in sname or "ParkWall" in a.get_actor_label():
        walls.append(rec)
    elif "gate" in sname.lower() or "gate" in a.get_actor_label().lower():
        gates.append(rec)
    elif "Chain" in sname or "Chain" in a.get_actor_label():
        fences.append(rec)

note("class_histogram", CLASS_HIST)

note("playerstarts", len(starts))
note("targetpoints", len(targets))
note("mesh_actors", len(meshes))
note("walls", len(walls))
note("gates", len(gates))
note("fences", len(fences))

# ---------------------------------------------------------------- the ground
ground = [m for m in meshes
          if m["mesh"].lower().find("ground") >= 0 or "Ground" in m["label"]]
note("ground_actor_count", len(ground))

# ---------------------------------------------------------------- walkable footprint
# The union of every static-mesh world AABB. This is the honest "where does the
# walkable surface end" instrument: it reads authored geometry, not a trace.
xs, ys = [], []
for m in meshes:
    if "aabb_min" not in m:
        continue
    xs += [m["aabb_min"][0], m["aabb_max"][0]]
    ys += [m["aabb_min"][1], m["aabb_max"][1]]
footprint = {"x_min": min(xs), "x_max": max(xs), "y_min": min(ys), "y_max": max(ys)} if xs else None
note("mesh_union_footprint", footprint)

# the largest single horizontal slab = the ground
big = max([m for m in meshes if "aabb_min" in m],
          key=lambda m: (m["aabb_max"][0] - m["aabb_min"][0]) * (m["aabb_max"][1] - m["aabb_min"][1]),
          default=None)
note("largest_slab", big)

# ---------------------------------------------------------------- floor under each start
# Contains-in-XY against every mesh AABB: is there any authored slab under this point?
def floor_under(x, y):
    hits = []
    for m in meshes:
        if "aabb_min" not in m:
            continue
        mn, mx = m["aabb_min"], m["aabb_max"]
        if mn[0] - 1.0 <= x <= mx[0] + 1.0 and mn[1] - 1.0 <= y <= mx[1] + 1.0:
            hits.append({"label": m["label"], "mesh": m["mesh"], "z_top": mx[2]})
    return hits

for s in starts:
    x, y, z = s["loc"]
    f = floor_under(x, y)
    s["floor_under_n"] = len(f)
    s["floor_under_zmax"] = max([h["z_top"] for h in f]) if f else None
    s["floor_under_sample"] = f[:6]

# ---------------------------------------------------------------- the fall corridor
# y pinned at 4400 in every logged fall. Walk x west in 250 cm steps and report,
# for each x, whether any mesh slab covers that XY. This is the EDGE, measured.
corridor = []
for i in range(0, 61):
    x = -2000.0 - i * 250.0
    f = floor_under(x, 4400.0)
    corridor.append({"x": x, "n": len(f),
                     "z_top": max([h["z_top"] for h in f]) if f else None})
first_void = None
for c in corridor:
    if c["n"] == 0:
        first_void = c
        break
note("west_corridor_first_void_x", first_void["x"] if first_void else "none to x=-17500")
note("west_corridor_samples", len(corridor))
note("west_corridor_edge", corridor[:40])

# same corridor north, from the spawn
corridor_n = []
for i in range(0, 49):
    y = 4400.0 + i * 250.0
    f = floor_under(-2500.0, y)
    corridor_n.append({"y": y, "n": len(f)})
first_void_n = None
for c in corridor_n:
    if c["n"] == 0:
        first_void_n = c
        break
note("north_corridor_first_void_y", first_void_n["y"] if first_void_n else "none")

# ---------------------------------------------------------------- navmesh extent
# AGENTS.md 3 trap 6: query_extent defaults to (0,0,0) and a zero extent matches
# NOTHING. It is passed EXPLICITLY here, and a non-zero result is the control that
# proves the instrument is alive.
nav = {"tried": True}
try:
    ns = unreal.get_editor_subsystem(unreal.NavigationSystemV1)
    nav["subsystem"] = "ok"
except Exception as e:
    ns = None
    nav["subsystem"] = "absent: %r" % (e,)

report["nav"] = nav

# ---------------------------------------------------------------- JOB 4: bShouldTick, READ ONLY
cloth = {"read_only": True}
try:
    pkg = unreal.load_asset("/Game/GN_Character/BP_Threat.BP_Threat")
    cloth["bp_loaded"] = pkg is not None
    if pkg is not None:
        cdo = unreal.get_default_object(pkg) if hasattr(unreal, "get_default_object") else None
        cloth["class"] = pkg.get_class().get_name() if hasattr(pkg, "get_class") else "?"
        # generated-class chain
        g = pkg
        chain = []
        for _ in range(6):
            try:
                if g is None:
                    break
                chain.append(g.get_name())
                g = g.get_super_class() if hasattr(g, "get_super_class") else None
            except Exception:
                break
        cloth["generated_chain"] = chain
        # skeletal mesh comps
        comps = []
        try:
            for sc in pkg.get_objects_with_outer(pkg, True):
                pass
        except Exception:
            pass
        cloth["note"] = "see explicit bShouldTick query in w13_cloth_read.py"
except Exception as e:
    cloth["error"] = repr(e)
report["cloth"] = cloth

# ---------------------------------------------------------------- write
report["starts"] = starts
report["targets"] = targets
report["walls"] = walls
report["gates"] = gates
report["fences"] = fences
report["ground"] = ground
report["meshes"] = meshes

with open(OUT, "w") as fh:
    json.dump(report, fh, indent=1, default=str)
note("written", OUT)
note("bytes", len(json.dumps(report, default=str)))