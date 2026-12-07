"""Where is the apron row? Read every AAA_ApronTree_* so the moved tree matches its
own row instead of being dropped into an arbitrary gap."""
import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
m = MCP(); m.connect()
def txt(r): return r["result"]["content"][0]["text"]
def rv(r): return json.loads(txt(r)).get("returnValue")

box = {"min": {"x": -20000, "y": -20000, "z": -100},
       "max": {"x": 20000, "y": 20000, "z": 900}, "isValid": True}
r = m.call(SCENE, "find_actors", {"name": "AAA_ApronTree", "tag": "",
                                 "collision_channels": [], "bounds": box})
v = rv(r) or []
print("find_actors('AAA_ApronTree') ->", len(v), "hits  (substring match on LABEL)")
rows = []
for h in v:
    ref = h["refPath"]
    lab = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    x = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    rows.append((lab, x["location"]["x"], x["location"]["y"], x["location"]["z"],
                 round(x["rotation"]["yaw"], 1), round(x["scale"]["x"], 3),
                 round(b["min"]["x"], 1), round(b["max"]["x"], 1),
                 round(b["min"]["y"], 1), round(b["max"]["y"], 1)))
for t in sorted(rows, key=lambda r: r[2]):
    print("  %-18s loc=(%8.1f,%8.1f,%6.1f) yaw=%6.1f scale=%.3f  x[%8.1f..%8.1f] y[%8.1f..%8.1f]" % t)
json.dump(rows, open(r"E:\GNight\_staging\w17_apron_row.json", "w"), indent=1)