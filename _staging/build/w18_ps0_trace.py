"""W18 JOB 3 step 2: does AAA_Treeline_05's COLLISION actually reach the capsule?

Its AABB overlaps the capsule AABB but its origin is 939 cm away, so the AABB
overlap is not evidence of a blocker -- the mesh may be a trunk-only collider
inside a wide visual canopy.

trace_world is documented in this project as returning null 0/5 in the park
(AGENTS.md 2.5), so EVERY trace here is paired with a POSITIVE CONTROL that must
hit. A trace result is only reported next to its control's result, and a null is
never read as "clear" unless the same-shape control hit.

Three probes:
  P0 CONTROL  vertical 2000 -> 0 at the capsule XY   (must hit: the park floor)
  P1          horizontal through the capsule, z=200, x 1500 -> 2700 at y=-2100
  P2          horizontal at the capsule, y axis,   z=200, y -1500 -> -2700
  P3          the four capsule corners, cast straight DOWN from z=600 to z=100,
              i.e. does the tree's collision exist directly above the footprint?
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
SMESH = "editor_toolset.toolsets.static_mesh.StaticMeshTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
CAP = (2100.0, -2100.0, 200.0)
TREE = "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel.AAA_Treeline_05"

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

hits = rv(m.call(SCENE, "find_actors", {"name": "AAA_Treeline_05", "tag": "",
                                        "collision_channels": []}))
ref = hits[0]["refPath"] if isinstance(hits[0], dict) else hits[0]
print("AAA_Treeline_05 ->", ref)
AR = {"refPath": ref}


def trace(sx, sy, sz, ex, ey, ez):
    r = m.call(SCENE, "trace_world",
               {"start": {"x": sx, "y": sy, "z": sz}, "end": {"x": ex, "y": ey, "z": ez}})
    return rv(r)


print("\n--- P0 POSITIVE CONTROL: straight down onto the park floor ---")
c0 = trace(2100.0, -2100.0, 2000.0, 2100.0, -2100.0, 0.0)
print("  vertical 2000->0 at capsule XY: %r   (floor is at z~0, so a hit distance "
      "~2000 means the instrument works)" % c0)
instrument_live = c0 is not None
print("  INSTRUMENT LIVE: %s" % instrument_live)

print("\n--- P1/P2: horizontal sweeps THROUGH the capsule at z=200 ---")
p1 = trace(1500.0, -2100.0, 200.0, 2700.0, -2100.0, 200.0)
p2 = trace(2100.0, -1500.0, 200.0, 2100.0, -2700.0, 200.0)
print("  x-sweep 1500->2700 at y=-2100 z=200: %r" % p1)
print("  y-sweep -1500->-2700 at x=2100 z=200: %r" % p2)

print("\n--- P3: is there collision directly ABOVE the capsule footprint? ---")
for dx in (-34, 0, 34):
    for dy in (-34, 0, 34):
        px, py = CAP[0] + dx, CAP[1] + dy
        d = trace(px, py, 600.0, px, py, 100.0)
        if instrument_live:
            print("  (%7.1f,%8.1f) z600->100: %r" % (px, py, d))

print("\n--- the tree's OWN mesh: local bounds and collision prims ---")
comps = rv(m.call(ACTOR, "get_components", {"actor": AR}))
print("  components: %s" % json.dumps(comps)[:400])
crefs = []
acc = []


def walk(o):
    if isinstance(o, dict):
        if "refPath" in o and isinstance(o["refPath"], str):
            acc.append(o["refPath"])
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


walk(comps)
crefs = [c for c in acc if "StaticMeshComponent" in c]
for c in crefs:
    for prop in ("StaticMesh", "CollisionEnabled", "CollisionTraceFlag",
                 "CollisionObjectType", "GenerateOverlapEvents",
                 "bUseComplexAsSimple", "CollisionComplexity"):
        try:
            v = rv(m.call(OBJ, "get_properties",
                          {"instance": {"refPath": c}, "properties": [prop]}))
            print("  comp %-28s %s" % (prop, json.dumps(v)[:160]))
        except Exception as e:
            print("  comp %-28s READ FAILED: %s" % (prop, str(e)[:90]))
mesh = rv(m.call(OBJ, "get_properties",
                 {"instance": {"refPath": crefs[0]}, "properties": ["StaticMesh"]}))
print("  mesh prop raw: %s" % json.dumps(mesh)[:300])
mp = None
try:
    mp = json.loads(json.dumps(mesh))["StaticMesh"]["refPath"]
except Exception:
    pass
if mp:
    print("  mesh asset bounds: %s" % json.dumps(rv(m.call(SMESH, "get_bounds", {"mesh": mp})))[:300])
    print("  tri count: %s" % json.dumps(rv(m.call(SMESH, "get_triangle_count",
                                                    {"mesh": mp, "lod_index": 0})))[:120])

json.dump({"P0_control": c0, "instrument_live": instrument_live,
           "P1_x_sweep": p1, "P2_y_sweep": p2,
           "mesh": mp, "components": crefs},
          open(r"E:\GNight\_staging\w18_ps0_trace.json", "w"), indent=1, default=str)
print("\nWROTE _staging/w18_ps0_trace.json")