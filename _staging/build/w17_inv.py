import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
m = MCP(); m.connect()
for ts in ["editor_toolset.toolsets.scene.SceneTools",
           "EditorToolset.EditorAppToolset",
           "editor_toolset.toolsets.actor.ActorTools",
           "editor_toolset.toolsets.primitive.PrimitiveTools",
           "editor_toolset.toolsets.static_mesh.StaticMeshTools",
           "EditorToolset.LogsToolset"]:
    r = m.describe(ts)
    print("=" * 66); print(ts)
    try:
        tools = json.loads(r["result"]["content"][0]["text"])
        if isinstance(tools, dict): tools = tools.get("tools", tools)
        for t in tools:
            n = (t.get("name") or "").split(".")[-1]
            inp = (t.get("inputSchema") or {}).get("properties", {})
            req = (t.get("inputSchema") or {}).get("required", [])
            print("   %-32s req=%s" % (n, req))
    except Exception as e:
        print("   ERR", e, json.dumps(r)[:300])