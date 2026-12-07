import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

m = MCP(); m.connect()
t = m.describe("editor_toolset.toolsets.scene.SceneTools")["result"]["content"][0]["text"]
d = json.loads(t)
for tool in d["tools"]:
    req = tool["inputSchema"].get("required", [])
    props = list(tool["inputSchema"].get("properties", {}).keys())
    print("%-42s req=%-40s props=%s" % (tool["name"].rsplit(".", 1)[-1], req, props))