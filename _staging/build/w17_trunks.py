import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
m = MCP(); m.connect()

def rv(r): return json.loads(r["result"]["content"][0]["text"]).get("returnValue")
def find_exact(l):
    h = rv(m.call(SCENE, "find_actors", {"name": l, "tag": "", "collision_channels": []}))
    assert len(h) == 1, (l, h); return h[0]["refPath"]
def xf(r): return rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": r}}))
def bn(r): return rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": r}}))

census = json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))
cby = {m["label"]: m for m in census["meshes"]}
out = []
for i in range(1, 5):
    lab = "AAA_DeadTrunk_%02d" % i
    r = find_exact(lab); x = xf(r); b = bn(r)
    sz = [round(b["max"][k] - b["min"][k], 1) for k in "xyz"]
    c = cby.get(lab)
    csz = [round(c["aabb_max"][k] - c["aabb_min"][k], 1) for k in range(3)] if c else None
    rec = {"label": lab, "live_scale": [round(x["scale"][k], 4) for k in "xyz"],
           "live_rot": [round(x["rotation"][k], 2) for k in ("roll", "pitch", "yaw")],
           "live_loc": [round(x["location"][k], 1) for k in "xyz"],
           "live_size_cm": sz, "census_size_cm": csz}
    print("%-18s scale %-22s rot(roll,pitch,yaw) %-20s live size %s" % (lab, rec["live_scale"], rec["live_rot"], sz))
    print("%-18s census size %s" % ("", csz))
    out.append(rec)

giants = [r for r in out if max(r["live_size_cm"]) > 1000]
print("\nLIVE giants (>1000 cm in any axis): %d of 4" % len(giants))
for g in giants:
    print("   GIANT:", g["label"], g["live_size_cm"], "scale", g["live_scale"])

# how many mesh actors are genuinely giant live? use GetVisibleActors + bounds on a
# targeted subset: the census named 5 giants (4 trunks + the ground slab).
print("\nground slab (expected legitimately large):")
r = find_exact("SM_Ground_Park"); b = bn(r)
print("   SM_Ground_Park size", [round(b["max"][k] - b["min"][k], 1) for k in "xyz"])
json.dump(out, open(r"E:\GNight\_staging\w17_trunk_truth.json", "w"), indent=1)