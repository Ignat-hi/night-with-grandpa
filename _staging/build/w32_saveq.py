import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
m = MCP()
m.connect()
d = m.describe("EditorToolset.EditorAppToolset")
inner = json.loads(d["result"]["content"][0]["text"])
for t in inner["tools"]:
    n = t["name"].split(".")[-1]
    if "ave" in n or "irty" in n or "ackage" in n or "evel" in n or "PIE" in n:
        print(n, "|", t.get("description", "")[:110].replace("\n", " "))
