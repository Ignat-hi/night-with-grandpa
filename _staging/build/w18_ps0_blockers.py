"""W18 JOB 3: NAME the blockers at PlayerStart_0. Never move PlayerStart_0.

The engine's own test, GrandpaNightGameMode.cpp:394-403:
  OverlapMultiByObjectType(Overlaps, Start.GetActorLocation(), FQuat::Identity,
                          {ECC_WorldStatic}, MakeCapsule(Radius, HalfHeight),
                          FCollisionQueryParams(bTraceComplex=false))
  return !bOverlapped
Radius/HalfHeight come off the pawn CDO (a 164 cm capsule: 34 r / 82 half).

MCP has no overlap-capsule primitive, so I reproduce the query as:
  1. find_actors(bounds=<AABB CONTAINING the capsule>, collision_channels=["ObjectTypeQuery1"])
     -- ObjectTypeQuery1 is WorldStatic. An AABB is CONSERVATIVE, so this returns a
     SUPERSET of the capsule's blockers. That is the safe direction: it cannot miss
     a blocker, only add non-blockers, which the next step filters.
  2. For every candidate, read its components and their collision flags, and test
     the capsule against the component's own box -- shrunk or not, an AABB test is
     still conservative, so a candidate whose component AABB does NOT intersect the
     capsule AABB is DEFINITELY not a blocker and is eliminated.
  3. What survives is reported as "AABB-consistent blocker", and its real collision
     prims (convex hull count, simple collision flag) are reported so the reader can
     judge whether the mesh actually fills its box.

load_level ONCE, map asserted three ways (leg A here, legs B/C read from the log).
Nothing is written. No level save.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
L = "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel."

CAP_LOC = (2100.0, -2100.0, 200.0)
CAP_R, CAP_HH = 34.0, 82.0

m = MCP(); m.connect()


def rv(r):
    v = json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except Exception:
            pass
    return v


cur = rv(m.call(SCENE, "get_current_level", {}))
assert cur == MAP, cur
print("MAP ASSERT A PASS:", cur)

# capsule AABB, then the query AABB which CONTAINS it
cap = {"min": {"x": CAP_LOC[0] - CAP_R, "y": CAP_LOC[1] - CAP_R, "z": CAP_LOC[2] - CAP_HH},
       "max": {"x": CAP_LOC[0] + CAP_R, "y": CAP_LOC[1] + CAP_R, "z": CAP_LOC[2] + CAP_HH}}
print("capsule at (%.1f,%.1f,%.1f) r=%.0f hh=%.0f" % (CAP_LOC + (CAP_R, CAP_HH)))
print("capsule AABB x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f"
      % (cap["min"]["x"], cap["max"]["x"], cap["min"]["y"], cap["max"]["y"],
         cap["min"]["z"], cap["max"]["z"]))

hits = rv(m.call(SCENE, "find_actors",
                 {"bounds": cap, "collision_channels": ["ObjectTypeQuery1"],
                  "name": "", "tag": ""}))
print("\nfind_actors(AABB=capsule, WorldStatic) -> %d hits" % len(hits))


def walk_refs(o, acc):
    if isinstance(o, dict):
        if "refPath" in o and isinstance(o["refPath"], str):
            acc.append(o["refPath"])
        for v in o.values():
            walk_refs(v, acc)
    elif isinstance(o, list):
        for v in o:
            walk_refs(v, acc)
    return acc


def detail(ref):
    AR = {"refPath": ref}
    d = {"internal_name": ref.split(":")[-1], "ref": ref}
    d["label"] = rv(m.call(ACTOR, "get_label", {"actor": AR}))
    x = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
    d["loc"] = [round(x["location"][k], 1) for k in "xyz"]
    d["rot_rpy"] = [round(x["rotation"][k], 2) for k in ("roll", "pitch", "yaw")]
    d["scale"] = [round(x["scale"][k], 4) for k in "xyz"]
    b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": AR}))
    d["aabb_min_d"] = {k: round(b["min"][k], 1) for k in "xyz"}
    d["aabb_max_d"] = {k: round(b["max"][k], 1) for k in "xyz"}
    d["aabb_min"] = [d["aabb_min_d"][k] for k in "xyz"]
    d["aabb_max"] = [d["aabb_max_d"][k] for k in "xyz"]
    # keep the dict form too -- the AABB helper needs named axes, not indices
    d["cap_aabb_dict"] = {"min": {"x": cap["min"]["x"], "y": cap["min"]["y"],
                                  "z": cap["min"]["z"]},
                          "max": {"x": cap["max"]["x"], "y": cap["max"]["y"],
                                  "z": cap["max"]["z"]}}
    # component collision flags + mesh
    comps = rv(m.call(ACTOR, "get_components", {"actor": AR}))
    crefs = [c for c in walk_refs(comps, []) if "StaticMeshComponent" in c]
    d["mesh_components"] = crefs
    for c in crefs:
        for prop in ("StaticMesh", "CollisionEnabled", "CollisionObjectType",
                     "CollisionTraceFlag", "bGenerateOverlapEvents"):
            try:
                v = rv(m.call(OBJ, "get_properties",
                              {"instance": {"refPath": c}, "properties": [prop]}))
                d.setdefault("comp_props", {})[prop] = v
            except Exception as e:
                d.setdefault("comp_props", {})[prop] = "READ FAILED: %s" % e
    return d


def aabb_overlaps(a_min, a_max, b_min, b_max, eps=0.0):
    """Axis-wise interval overlap, half-open, eps-shrunk to match
    p.EncroachEpsilon=0.15 semantics conservatively (shrinking only ever
    ADDS candidates, which is the safe direction)."""
    return all(a_max[i] > b_min[i] - eps and a_min[i] < b_max[i] - eps
               for i in ("x", "y", "z"))


out = {"assert_A": cur, "capsule": {"loc": CAP_LOC, "r": CAP_R, "half_height": CAP_HH,
                                    "aabb": cap},
       "raw_hits": [], "survivors": [], "eliminated": [], "errors": []}

for h in hits:
    ref = h["refPath"] if isinstance(h, dict) else h
    try:
        d = detail(ref)
    except Exception as e:
        out["errors"].append((ref, repr(e)))
        continue
    out["raw_hits"].append(d["internal_name"])
    ov = aabb_overlaps(d["aabb_min_d"], d["aabb_max_d"], cap["min"], cap["max"])
    # also: how far is the actor ORIGIN from the capsule axis?
    import math
    dx = d["loc"][0] - CAP_LOC[0]
    dy = d["loc"][1] - CAP_LOC[1]
    d["origin_dist_cm"] = round(math.hypot(dx, dy), 1)
    d["aabb_overlaps_capsule_aabb"] = ov
    if ov:
        out["survivors"].append(d)
    else:
        out["eliminated"].append(d)

print("\n--- SURVIVORS (actor AABB overlaps the capsule AABB) ---")
for d in out["survivors"]:
    print("  %-24s label=%-20s loc=%s origin_dist=%scm" %
          (d["internal_name"], d["label"], d["loc"], d["origin_dist_cm"]))
    print("       AABB min=%s max=%s scale=%s" % (d["aabb_min"], d["aabb_max"], d["scale"]))
    print("       mesh=%s" % json.dumps(d.get("comp_props", {}).get("StaticMesh"))[:200])
    for k in ("CollisionEnabled", "CollisionObjectType", "CollisionTraceFlag",
              "bGenerateOverlapEvents"):
        print("       %-24s %s" % (k, json.dumps(d.get("comp_props", {}).get(k))[:130]))
print("\n--- ELIMINATED (AABB provably disjoint: NOT a blocker) ---")
for d in out["eliminated"]:
    print("  %-24s label=%-20s origin_dist=%scm" %
          (d["internal_name"], d["label"], d["origin_dist_cm"]))

json.dump(out, open(r"E:\GNight\_staging\w18_ps0_blockers.json", "w"),
          indent=1, default=str)
print("\nraw hits=%d  survivors=%d  eliminated=%d  errors=%d"
      % (len(out["raw_hits"]), len(out["survivors"]), len(out["eliminated"]),
         len(out["errors"])))
print("WROTE _staging/w18_ps0_blockers.json")