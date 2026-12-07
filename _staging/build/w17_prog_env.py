import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

m = MCP(); m.connect()
r = m.call("editor_toolset.toolsets.programmatic.ProgrammaticToolset",
           "get_execution_environment", {})
for c in r.get("result", {}).get("content", []):
    print(c.get("text", "")[:6000])