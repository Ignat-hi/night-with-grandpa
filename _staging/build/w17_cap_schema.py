import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
m = MCP(); m.connect()
for ts in ["EditorToolset.EditorAppToolset"]:
    r = m.describe(ts)
    txt = r["result"]["content"][0]["text"]
    d = json.loads(txt)
    if isinstance(d, dict):
        d = d.get("tools", list(d.values())[0] if d else [])
    for x in d:
        if not isinstance(x, dict): continue
        n = x.get("name", "")
        if any(k in n for k in ("CaptureViewport", "SetCameraTransform", "GetVisibleActors", "FocusOnActors")):
            print("==" * 3, n)
            print(json.dumps(x.get("inputSchema"), indent=1)[:2000])
            print()