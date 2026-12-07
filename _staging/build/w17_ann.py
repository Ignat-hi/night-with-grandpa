import sys, json
sys.path.insert(0, r"E:\GNight__staging\\build".replace("\\", "\\"))
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
m = MCP(); m.connect()
d = json.loads(m.describe("EditorToolset.EditorAppToolset")["result"]["content"][0]["text"])
if isinstance(d, dict): d = d.get("tools", [])
for x in d:
    if x.get("name", "").endswith("CaptureViewport"):
        print(json.dumps(x.get("inputSchema"), indent=1))