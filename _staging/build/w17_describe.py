import json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

m = MCP(); m.connect()
for ts in sys.argv[1:]:
    r = m.describe(ts)
    print("=" * 70)
    print("TOOLSET:", ts)
    if "result" not in r:
        print(json.dumps(r)[:1500]); continue
    txt = r["result"]["content"][0]["text"]
    try:
        tools = json.loads(txt)
    except Exception:
        print(txt[:4000]); continue
    if isinstance(tools, dict):
        tools = tools.get("tools", tools)
    for t in tools:
        name = t.get("name") or t.get("tool_name")
        desc = (t.get("description") or "")[:150].replace("\n", " ")
        print("  %-34s %s" % (name, desc))
        props = (t.get("inputSchema") or t.get("parameters") or {}).get("properties")
        if props:
            req = (t.get("inputSchema") or t.get("parameters") or {}).get("required", [])
            for k, v in props.items():
                mark = "*" if k in req else " "
                print("      %s%-24s %s" % (mark, k, str(v.get("type", "?")) + "  " + str(v.get("description", ""))[:90]))