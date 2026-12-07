import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
SCENE="editor_toolset.toolsets.scene.SceneTools"; ACTOR="editor_toolset.toolsets.actor.ActorTools"
OBJ="editor_toolset.toolsets.object.ObjectTools"; ASSET="editor_toolset.toolsets.asset.AssetTools"
m=MCP(); m.connect()
def raw(r):
    return r["result"]["content"][0]["text"] if isinstance(r,dict) and "result" in r else json.dumps(r)
def rv(r): return json.loads(raw(r)).get("returnValue")
hits=rv(m.call(SCENE,"find_actors",{"name":"AAA_Dead_02","tag":"","collision_channels":[]}))
print("HITS", hits)
ref=hits[0]["refPath"]
print("LABEL", rv(m.call(ACTOR,"get_label",{"actor":{"refPath":ref}})))
print("CLASS", rv(m.call(OBJ,"get_class",{"instance":{"refPath":ref}})))
comps=rv(m.call(ACTOR,"get_components",{"actor":{"refPath":ref}}))
print("COMPS", comps)
for c in comps:
    print("  comp", c)
    print("    raw ->", repr(raw(m.call(OBJ,"get_properties",{"instance":c,"properties":["static_mesh"]})))[:500])
    print("    list ->", repr(raw(m.call(OBJ,"list_properties",{"instance":c})))[:900])
p="/Game/Art/Park/SM_Park_DeadTrunk2"
for cand in ["/Game/Art/SM_Park_DeadTrunk2","/Game/Art/Park/SM_Park_DeadTrunk2","/Game/GrandpaNight/SM_Park_DeadTrunk2"]:
    print("exists",cand, rv(m.call(ASSET,"exists",{"path":cand})))
print("find_assets", rv(m.call(ASSET,"find_assets",{"folder_path":"/Game","name":"SM_Park_DeadTrunk2","recursive":True})))
