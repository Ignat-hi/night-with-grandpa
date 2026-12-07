import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
SCENE="editor_toolset.toolsets.scene.SceneTools"; ACTOR="editor_toolset.toolsets.actor.ActorTools"
OBJ="editor_toolset.toolsets.object.ObjectTools"; ASSET="editor_toolset.toolsets.asset.AssetTools"
APP="EditorToolset.EditorAppToolset"
m=MCP(); m.connect()
def raw(r): return r["result"]["content"][0]["text"] if isinstance(r,dict) and "result" in r else json.dumps(r)
def rv(r): return json.loads(raw(r)).get("returnValue")
ref=rv(m.call(SCENE,"find_actors",{"name":"AAA_Dead_02","tag":"","collision_channels":[]}))[0]["refPath"]
print("actor.static_mesh ->", repr(raw(m.call(OBJ,"get_properties",{"instance":{"refPath":ref},"properties":["static_mesh"]})))[:300])
comp=rv(m.call(ACTOR,"get_components",{"actor":{"refPath":ref}}))[0]
print("comp.StaticMesh ->", repr(raw(m.call(OBJ,"get_properties",{"instance":comp,"properties":["StaticMesh"]})))[:300])
d=json.loads(raw(m.call(OBJ,"get_properties",{"instance":comp,"properties":["static_mesh_abstract"]})))
print("static_mesh_abstract ->", repr(d)[:300])
print("--- EditorAppToolset tools ---")
t=json.loads(raw(m.describe(APP)))
for tool in t["tools"]:
    print("   ", tool["name"].rsplit(".",1)[-1], list(tool["inputSchema"].get("properties",{}).keys()))
