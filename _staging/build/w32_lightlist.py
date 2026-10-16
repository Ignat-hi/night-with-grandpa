import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP
m = MCP()
m.connect()


def rv(r):
    return json.loads(r["result"]["content"][0]["text"]).get("returnValue")


for q in ["", "Lamp", "AAA", "Point"]:
    h = rv(m.call("editor_toolset.toolsets.scene.SceneTools", "find_actors",
                  {"name": q, "tag": "", "collision_channels": []}))
    if isinstance(h, str):
        h = json.loads(h)
    print("query", repr(q), "->", len(h), "hits")
    for hit in h[:30]:
        ref = hit["refPath"] if isinstance(hit, dict) else hit
        try:
            lab = rv(m.call("editor_toolset.toolsets.actor.ActorTools", "get_label",
                            {"actor": {"refPath": ref}}))
        except Exception as exc:
            lab = "LABEL-READ-FAIL %s" % type(exc).__name__
        short = ref.split(".")[-1] if "." in ref else ref
        print("   ", short[:60], "| label:", lab)
