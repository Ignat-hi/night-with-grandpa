import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
m = MCP(); m.connect()
d = json.loads(m.describe("editor_toolset.toolsets.asset.AssetTools")["result"]["content"][0]["text"])
if isinstance(d, dict): d = d.get("tools", [])
for x in d:
    if x.get("name", "").endswith("save_assets"):
        print("DESC:", (x.get("description") or "")[:900])
        print("SCHEMA:", json.dumps(x.get("inputSchema"), indent=1)[:900])