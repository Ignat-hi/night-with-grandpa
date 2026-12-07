"""W22 helper: describe a toolset and call a tool over the in-editor MCP bridge.

    py _staging/w22_mcp.py desc <toolset> [grep]
    py _staging/w22_mcp.py call <toolset> <tool> <json-args>
"""
import sys, json, io, re
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, "E:/GNight/_staging/build")
from w17_mcp import MCP


def text(res):
    try:
        return res["result"]["content"][0]["text"]
    except Exception:
        return json.dumps(res, ensure_ascii=False)


def main():
    m = MCP()
    m.connect()
    if sys.argv[1] == "desc":
        r = m.describe(sys.argv[2])
        t = text(r)
        try:
            d = json.loads(t)
            tools = d.get("tools", d if isinstance(d, list) else [])
        except Exception:
            print(t[:4000])
            return
        pat = re.compile(sys.argv[3], re.I) if len(sys.argv) > 3 else None
        for x in tools:
            nm = x.get("name", "")
            if pat and not pat.search(nm):
                continue
            print("=" * 100)
            print(nm)
            print(x.get("description", "")[:1200])
            print("IN :", json.dumps(x.get("inputSchema", {}), ensure_ascii=False)[:2500])
            if x.get("outputSchema"):
                print("OUT:", json.dumps(x.get("outputSchema"), ensure_ascii=False)[:900])
    elif sys.argv[1] == "call":
        toolset, tool = sys.argv[2], sys.argv[3]
        args = json.loads(sys.argv[4]) if len(sys.argv) > 4 else {}
        r = m.call(toolset, tool, args)
        t = text(r)
        print(t[:20000])
        open("E:/GNight/_staging/w22_last_call.json", "w", encoding="utf-8").write(t)


if __name__ == "__main__":
    main()
