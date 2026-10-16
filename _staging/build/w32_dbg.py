import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
m = MCP()
m.connect()
r = m.call("editor_toolset.toolsets.scene.SceneTools", "find_actors",
           {"name": "Treeline", "tag": "", "collision_channels": []})
raw = json.dumps(r)[:600]
print("find RAW:", raw)
h = json.loads(r["result"]["content"][0]["text"]).get("returnValue")
if isinstance(h, str):
    h = json.loads(h)
print("nhits:", len(h), "first:", json.dumps(h[0])[:200])
ref = h[0]["refPath"] if isinstance(h[0], dict) else h[0]
r2 = m.call("editor_toolset.toolsets.actor.ActorTools", "get_label",
            {"actor": {"refPath": ref}})
print("label RAW:", json.dumps(r2)[:600])
