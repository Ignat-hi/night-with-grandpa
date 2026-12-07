import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
m = MCP(); m.connect()
d = json.loads(m.describe("EditorToolset.EditorAppToolset")["result"]["content"][0]["text"])
if isinstance(d, dict): d = d.get("tools", [])
for x in d:
    n = x.get("name", "")
    if n.endswith(("CaptureViewport", "SetCameraTransform")):
        print("=" * 20, n)
        s = x.get("inputSchema", {})
        print("required:", s.get("required"))
        for k, v in s.get("properties", {}).items():
            print("  %-22s type=%-8s %s" % (k, v.get("type"), (v.get("description") or "")[:70]))