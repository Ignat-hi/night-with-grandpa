"""W17 JOB 4: NAME the blockers at PlayerStart_0's capsule.

find_actors(bounds=capsule-containing AABB, collision_channels=[ObjectTypeQuery1])
returned StaticMeshActor_137 and StaticMeshActor_162. Both are named exactly
'StaticMeshActor_NNN' -- the internal name. Their LABELS are what a human needs,
and find_actors filters on label, so these are almost certainly unlabelled
non-AAA actors. Identify each: label, transform, bounds, components, mesh.
"""
import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
L = "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel."
m = MCP(); m.connect()


def t(r): return r["result"]["content"][0]["text"]
def rv(r): return json.loads(t(r)).get("returnValue")


def detail(ref):
    d = {"ref": ref, "name": ref.split(":")[-1]}
    d["label"] = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    d["tags"] = rv(m.call(ACTOR, "get_tags", {"actor": {"refPath": ref}}))
    x = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    d["loc"] = [round(x["location"][k], 1) for k in "xyz"]
    d["rot_rpy"] = [round(x["rotation"][k], 2) for k in ("roll", "pitch", "yaw")]
    d["scale"] = [round(x["scale"][k], 4) for k in "xyz"]
    b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    d["aabb_min"] = [round(b["min"][k], 1) for k in "xyz"]
    d["aabb_max"] = [round(b["max"][k], 1) for k in "xyz"]
    comps = rv(m.call(ACTOR, "get_components", {"actor": {"refPath": ref}}))
    d["components"] = comps
    return d


out = []
for nm in ("StaticMeshActor_137", "StaticMeshActor_150", "StaticMeshActor_162"):
    try:
        d = detail(L + nm)
    except Exception as e:
        d = {"ref": L + nm, "error": str(e)}
    out.append(d)
    print("=" * 70)
    print(d.get("ref", ""))
    for k in ("label", "loc", "rot_rpy", "scale", "aabb_min", "aabb_max", "tags"):
        print("   %-11s %s" % (k, d.get(k)))
    print("   components:", json.dumps(d.get("components"))[:900])

# what mesh is on 137 / 162?
for d in out:
    if "error" in d: continue
    comps = d.get("components")
    def walk(o, acc):
        if isinstance(o, dict):
            if "refPath" in o: acc.append(o["refPath"])
            for v in o.values(): walk(v, acc)
        elif isinstance(o, list):
            for v in o: walk(v, acc)
        return acc
    for c in walk(comps, []):
        if "StaticMeshComponent" in c:
            for prop in ("static_mesh",):
                try:
                    v = rv(m.call(OBJ, "get_properties",
                                  {"object": {"refPath": c}, "property_names": [prop]}))
                    print("   %s .%s = %s" % (d.get("label"), prop, json.dumps(v)[:300]))
                except Exception as e:
                    print("   prop read failed", e)

json.dump(out, open(r"E:\GNight\_staging\w17_blockers.json", "w"), indent=1, default=str)