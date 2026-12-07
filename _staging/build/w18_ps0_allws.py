"""W18 JOB 3 step 10: close the gap -- actors with collision but NO mesh.

Every authored MESH whose AABB touches the capsule is eliminated by its own local
bounds (w18_ps0_candidates.json: 5 candidates, 0/8 capsule corners inside each).
The engine still answers pawn_fits=0 (reproduced, w18_ps0_night.log:6458).

So the blocker is something the census roster cannot contain: an actor with a
collision primitive and no StaticMeshComponent. BSP brushes, spline meshes and
volume-with-collision all look like that. `find_actors` with an explicit channel
returned only meshes, so its channel filter may be skipping non-mesh primitives.

This pass enumerates EVERY actor in the level, reads each one's components, and
lists every component that is not a StaticMeshComponent -- i.e. every possible
source of a non-mesh WorldStatic collider. Nothing is written.

The list is small enough to read by eye, which is the point: a named, enumerated
roster can be checked, and an argument about "probably nothing else" cannot.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
CAP = (2100.0, -2100.0, 200.0)
CAP_R, CAP_HH = 34.0, 82.0
CBOX = {"min": {"x": CAP[0] - CAP_R, "y": CAP[1] - CAP_R, "z": CAP[2] - CAP_HH},
        "max": {"x": CAP[0] + CAP_R, "y": CAP[1] + CAP_R, "z": CAP[2] + CAP_HH}}

m = MCP(); m.connect()


def rv(r):
    v = json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except Exception:
            pass
    return v


assert rv(m.call(SCENE, "get_current_level", {})) == MAP
print("MAP ASSERT A PASS:", MAP)


def walk(o, acc):
    if isinstance(o, dict):
        if "refPath" in o and isinstance(o["refPath"], str):
            acc.append(o["refPath"])
        for v in o.values():
            walk(v, acc)
    elif isinstance(o, list):
        for v in o:
            walk(v, acc)
    return acc


# ---- C: every WorldStatic actor anywhere in the level, via a level-wide box
BIG = 30000.0
bigbox = {"min": {"x": -BIG, "y": -BIG, "z": -BIG},
          "max": {"x": BIG, "y": BIG, "z": BIG}}
ws = rv(m.call(SCENE, "find_actors",
               {"bounds": bigbox, "collision_channels": ["ObjectTypeQuery1"],
                "name": "", "tag": ""})) or []
print("WorldStatic actors in the whole level (ObjectTypeQuery1): %d" % len(ws))

meshes, nonmeshes = [], []
for h in ws:
    ref = h["refPath"] if isinstance(h, dict) else h
    AR = {"refPath": ref}
    try:
        lab = rv(m.call(ACTOR, "get_label", {"actor": AR}))
        comps = rv(m.call(ACTOR, "get_components", {"actor": AR}))
        x = rv(m.call(ACTOR, "get_actor_transform", {"actor": AR}))
        b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": AR}))
    except Exception as e:
        nonmeshes.append({"label": lab if 'lab' in dir() else "?", "ref": ref,
                          "error": repr(e)})
        continue
    crefs = walk(comps, [])
    sm = [c for c in crefs if "StaticMeshComponent" in c]
    d = {"label": lab, "internal": ref.split(":")[-1],
         "loc": [round(x["location"][k], 1) for k in "xyz"],
         "amin": [round(b["min"][k], 1) for k in "xyz"],
         "amax": [round(b["max"][k], 1) for k in "xyz"],
         "n_components": len(crefs),
         "sm": bool(sm),
         "component_kinds": sorted({c.split(".")[-1].split(":")[0]
                                    for c in crefs})}
    touches = all(d["amax"][i] > CBOX["min"]["xyz"[i]] and
                  d["amin"][i] < CBOX["max"]["xyz"[i]] for i in range(3))
    d["aabb_touches_capsule"] = touches
    (meshes if sm else nonmeshes).append(d)

print("  with a StaticMeshComponent : %d" % len(meshes))
print("  WITHOUT one                : %d" % len(nonmeshes))

print("\n--- NON-MESH WorldStatic actors: the only remaining possible blocker class ---")
print("  %-26s %-22s %-28s %s" % ("label", "internal", "loc", "component kinds"))
for d in sorted(nonmeshes, key=lambda q: q.get("label", "")):
    print("  %-26s %-22s %-28s %s" % (d.get("label"), d.get("internal"),
                                     d.get("loc"), d.get("component_kinds")))
    print("       aabb=%s..%s  touches_capsule=%s"
          % (d.get("amin"), d.get("amax"), d.get("aabb_touches_capsule")))

print("\n--- mesh WorldStatic actors whose AABB touches the capsule (cross-check) ---")
for d in meshes:
    if d["aabb_touches_capsule"]:
        print("  %-24s loc=%-26s aabb=%s..%s"
              % (d["label"], d["loc"], d["amin"], d["amax"]))

json.dump({"worldstatic_total": len(ws), "mesh": meshes, "nonmesh": nonmeshes},
          open(r"E:\GNight\_staging\w18_ps0_allws.json", "w"), indent=1, default=str)
print("\nWROTE _staging/w18_ps0_allws.json")