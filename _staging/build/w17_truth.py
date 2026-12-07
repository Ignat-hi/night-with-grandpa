"""Which is true: the census file or the live level? Measure all 11 + 4 live.

w13_park_census.py:70-71  ->  r3(v) = [pitch, yaw, roll]
park_lamp_mount_plan finding 4 / HEAD a284cc8 read that field as (roll, pitch, yaw).
That is a straight SWAP of the first two elements, so it cannot be waved through --
the two readers disagree about the same bytes and only a live read settles it.
"""
import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
m = MCP(); m.connect()

def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")

def find_exact(label):
    hits = rv(m.call(SCENE, "find_actors", {"name": label, "tag": "", "collision_channels": []}))
    assert len(hits) == 1, (label, hits)
    return hits[0]["refPath"]

census = json.load(open(r"E:\GNight\_staging\w13_park_census.json", encoding="utf-8"))
cby = {m["label"]: m for m in census["meshes"]}

print("%-18s | %-26s | %-26s | agree?" % ("actor", "LIVE (roll,pitch,yaw)", "census [pitch,yaw,roll]"))
print("-" * 96)
rows = []
for i in list(range(1, 12)) + [("DeadTrunk", i) for i in range(1, 5)]:
    lab = "AAA_Lamp_%02d" % i if isinstance(i, int) else "AAA_DeadTrunk_%02d" % i
    x = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": find_exact(lab)}}))
    r = x["rotation"]; s = x["scale"]; l = x["location"]
    live = (round(r["roll"], 2), round(r["pitch"], 2), round(r["yaw"], 2))
    c = cby.get(lab)
    cen = tuple(round(v, 2) for v in c["rot"]) if c else None
    # census is (pitch, yaw, roll); re-express as (roll, pitch, yaw) for comparison
    cen_rpy = (cen[2], cen[0], cen[1]) if cen else None
    agree = (cen_rpy == live) if cen else None
    b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": find_exact(lab)}}))
    rows.append({"label": lab, "live_rpy": live, "live_scale": [s["x"], s["y"], s["z"]],
                 "loc": [l["x"], l["y"], l["z"]], "census_pyr": cen,
                 "census_as_rpy": cen_rpy, "agree": agree, "bounds": b})
    print("%-18s | %-26s | %-26s | %s" % (lab, live, cen_rpy, agree))

print()
up = [r for r in rows if r["label"].startswith("AAA_Lamp")]
toppled = [r for r in up if abs(r["live_rpy"][0]) > 0.01 or abs(r["live_rpy"][1]) > 0.01]
print("LAMPS toppled live (roll!=0 or pitch!=0): %d of %d" % (len(toppled), len(up)))
for r in toppled:
    print("   TOPPLED:", r["label"], r["live_rpy"], "scale", [round(v, 2) for v in r["live_scale"]])
print()
print("bounds of the 4 trunks (live):")
for r in rows:
    if r["label"].startswith("AAA_DeadTrunk"):
        print("  ", r["label"], "scale", [round(v, 2) for v in r["live_scale"]], "bounds", json.dumps(r["bounds"])[:170])
json.dump(rows, open(r"E:\GNight\_staging\w17_live_truth.json", "w"), indent=1, default=str)