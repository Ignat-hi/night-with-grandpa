import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

m = MCP(); m.connect()


def txt(r):
    if isinstance(r, dict) and "result" in r:
        return r["result"]["content"][0]["text"]
    return json.dumps(r)


for want in ("editor_toolset.toolsets.actor.ActorTools",
             "editor_toolset.toolsets.object.ObjectTools",
             "editor_toolset.toolsets.asset.AssetTools"):
    print("=== %s ===" % want)
    print(txt(m.describe(want)))
    print("")