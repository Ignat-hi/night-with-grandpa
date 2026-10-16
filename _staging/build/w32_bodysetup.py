import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

OBJ = "editor_toolset.toolsets.object.ObjectTools"

m = MCP()
m.connect()


def rv(r):
    try:
        return json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    except Exception as exc:
        raise RuntimeError("unparseable MCP return: %s" % type(exc).__name__)


BS = "/Game/Art/Park/SM_ParkTree_Broad.SM_ParkTree_Broad:BodySetup_0"
out = {}
for pname in ["AggGeom", "CollisionTraceFlag", "DoubleSidedGeometry",
              "DefaultInstance", "CollisionReponse"]:
    try:
        one = rv(m.call(OBJ, "get_properties",
                        {"instance": {"refPath": BS}, "properties": [pname]}))
        if isinstance(one, str):
            one = json.loads(one)
        out[pname] = one
        print("###", pname, "OK len=", len(json.dumps(one)), flush=True)
    except Exception as exc:
        out[pname] = {"error": type(exc).__name__}
        print("###", pname, "FAIL", type(exc).__name__, flush=True)

with open(r"E:\GNight\_staging\w32_bodysetup.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, default=str)
print("wrote w32_bodysetup.json", flush=True)
