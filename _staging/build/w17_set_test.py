import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
m = MCP(); m.connect()
ref = m.call(SCENE, "find_actors", {"name": "AAA_Lamp_01", "tag": "", "collision_channels": []})
ref = json.loads(ref["result"]["content"][0]["text"])["returnValue"][0]["refPath"]
pre = m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}})
print("PRE:", pre["result"]["content"][0]["text"][:600])
loc = json.loads(pre["result"]["content"][0]["text"])["returnValue"]["location"]
scl = json.loads(pre["result"]["content"][0]["text"])["returnValue"]["scale"]
r = m.call(ACTOR, "set_actor_transform", {
    "actor": {"refPath": ref},
    "xform": {"location": loc,
              "rotation": {"roll": 0.0, "pitch": 0.0, "yaw": 37.0},
              "scale": scl},
    "worldspace": True})
print("\nSET RAW:", r["result"]["content"][0]["text"][:2000])
post = m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}})
print("\nPOST:", post["result"]["content"][0]["text"][:600])