import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
m = MCP(); m.connect()
for lab in ["AAA_Lamp_05", "AAA_DeadTrunk_01"]:
    r = m.call(SCENE, "find_actors", {"name": lab})
    print("### find_actors", lab)
    print(json.dumps(r, indent=1)[:2500])
    print()