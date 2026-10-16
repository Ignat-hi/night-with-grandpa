import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
m = MCP()
m.connect()
want = [
    ("editor_toolset.toolsets.actor.ActorTools", "set_actor_transform"),
    ("editor_toolset.toolsets.actor.ActorTools", "get_actor_transform"),
    ("editor_toolset.toolsets.actor.ActorTools", "get_actor_bounds"),
    ("editor_toolset.toolsets.actor.ActorTools", "get_root_component"),
    ("editor_toolset.toolsets.object.ObjectTools", "set_properties"),
    ("editor_toolset.toolsets.static_mesh.StaticMeshTools", "set_material"),
    ("EditorToolset.EditorAppToolset", "CaptureViewport"),
    ("EditorToolset.EditorAppToolset", "SetCameraTransform"),
]
for ts, tn in want:
    d = m.describe(ts)
    try:
        inner = json.loads(d["result"]["content"][0]["text"])
        tools = {t["name"].split(".")[-1]: t for t in inner["tools"]}
    except Exception as exc:
        print("###", tn, "PARSE-FAIL", type(exc).__name__)
        continue
    if tn not in tools:
        print("###", tn, "NOT-FOUND")
        continue
    print("###", tn)
    print(json.dumps(tools[tn].get("inputSchema", {}), indent=1)[:1800])
