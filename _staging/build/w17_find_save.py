import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
m = MCP(); m.connect()
txt = m.toolsets()["result"]["content"][0]["text"]
# toolset ids look like "ns.ToolsetName: description"
ids = []
for line in txt.splitlines():
    line = line.strip()
    if line.startswith("- ") and ":" in line:
        ids.append(line[2:].split(":")[0].strip())
print("toolsets:", len(ids))
hits = []
for ts in ids:
    try:
        d = json.loads(m.describe(ts)["result"]["content"][0]["text"])
    except Exception:
        continue
    if isinstance(d, dict):
        d = d.get("tools", [])
    if not isinstance(d, list):
        continue
    for x in d:
        if not isinstance(x, dict):
            continue
        n = x.get("name", "")
        ln = n.split(".")[-1].lower()
        if "save" in ln or "console" in ln or "command" in ln:
            hits.append((ts, n, (x.get("description") or "")[:110].replace("\n", " ")))
print("\n=== save / console / command tools ===")
for ts, n, d in hits:
    print("  %-52s %s" % (n.split(".")[-1], d))
    print("        from %s" % ts)