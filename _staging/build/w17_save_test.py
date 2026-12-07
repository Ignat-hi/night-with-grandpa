import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
m = MCP(); m.connect()
h = json.loads(m.call(SCENE, "find_actors",
        {"name": "AAA_DeadTrunk_01", "tag": "", "collision_channels": []})
        ["result"]["content"][0]["text"])["returnValue"]
ref = h[0]["refPath"]
r = m.call(SCENE, "save_actor", {"actor": {"refPath": ref}})
print("RAW:", r["result"]["content"][0]["text"][:1200])