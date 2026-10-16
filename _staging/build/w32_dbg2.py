import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
m = MCP()
m.connect()
h = m.call(SCENE, "find_actors",
           {"name": "AAA_DeadTrunk_01", "tag": "", "collision_channels": []})
print("find RAW:", json.dumps(h)[:300])
hh = json.loads(h["result"]["content"][0]["text"]).get("returnValue")
ref = hh[0]["refPath"] if isinstance(hh[0], dict) else hh[0]
print("ref:", ref)
t = m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}})
print("transform RAW:", json.dumps(t)[:400])
b = m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}})
print("bounds RAW:", json.dumps(b)[:600])
