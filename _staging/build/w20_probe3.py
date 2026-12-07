import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
OBJ="editor_toolset.toolsets.object.ObjectTools"; ASSET="editor_toolset.toolsets.asset.AssetTools"
m=MCP(); m.connect()
def raw(r): return r["result"]["content"][0]["text"] if isinstance(r,dict) and "result" in r else json.dumps(r)
def rv(r): return json.loads(raw(r)).get("returnValue")
for name in ("SM_Park_DeadTrunk2","SM_Park_DeadLog","PH_dead_tree_trunk"):
    paths=rv(m.call(ASSET,"find_assets",{"folder_path":"/Game","name":name,"recursive":True}))
    exact=[p for p in paths if p.rsplit("/",1)[-1]==name]
    print("==",name,"candidates:",exact)
    for p in exact:
        inst=rv(m.call(ASSET,"load_asset",{"asset_path":p}))
        for props in (["bounds"],["imported_bounds"],["get_bounds"]):
            b=rv(m.call(OBJ,"get_properties",{"instance":inst,"properties":props}))
            print("   ",props,"->",str(b)[:300])
