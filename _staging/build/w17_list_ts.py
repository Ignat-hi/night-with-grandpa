import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

m = MCP(); m.connect()
r = m.toolsets()
txt = r["result"]["content"][0]["text"] if "result" in r else json.dumps(r)
print(txt)