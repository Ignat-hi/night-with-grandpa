import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
APP = "EditorToolset.EditorAppToolset"
m = MCP(); m.connect()

def t(tag, r, n=1400):
    print("###", tag)
    print(r["result"]["content"][0]["text"][:n] if "result" in r else json.dumps(r)[:n])
    print()

t("find_actors tag='' chan=[]", m.call(SCENE, "find_actors",
    {"name": "AAA_Lamp_05", "tag": "", "collision_channels": []}))
t("CaptureViewport schema", m.call("__describe__", "") if False else
  json.loads(m.describe(APP)["result"]["content"][0]["text"][:1] or "{}") if False else {"result":{"content":[{"text":""}]}})
# dump the two schemas I need verbatim
tools = json.loads(m.describe(APP)["result"]["content"][0]["text"])
for x in tools:
    if x.get("name","").endswith(("CaptureViewport","SetCameraTransform","GetVisibleActors")):
        print("==", x["name"].split(".")[-1])
        print(json.dumps(x.get("inputSchema"), indent=1)[:1800])