import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

m = MCP(); m.connect()

def show(tag, r):
    print("--", tag)
    if "result" in r and "content" in r["result"]:
        for c in r["result"]["content"]:
            t = c.get("text", "")
            print("   ", t[:1200].replace("\n", "\n    "))
    else:
        print("   RAW:", json.dumps(r)[:1200])

# convention test: full toolset path + SHORT tool name
show("full+short", m.call("editor_toolset.toolsets.scene.SceneTools", "get_current_level", {}))
show("full+full", m.call("editor_toolset.toolsets.scene.SceneTools",
                        "editor_toolset.toolsets.scene.SceneTools.get_current_level", {}))