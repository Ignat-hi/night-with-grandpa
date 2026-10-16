import io, sys, json
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
SMESH = "editor_toolset.toolsets.static_mesh.StaticMeshTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"

m = MCP()
m.connect()


def rv(r):
    try:
        return json.loads(r["result"]["content"][0]["text"]).get("returnValue")
    except Exception as exc:
        raise RuntimeError("unparseable MCP return: %s" % type(exc).__name__)


loaded = m.call(SCENE, "load_level", {"level_path": MAP})
cur = rv(m.call(SCENE, "get_current_level", {}))
if isinstance(cur, str) and cur.strip().startswith(("{", "[")):
    cur = json.loads(cur)
if cur != MAP:
    raise RuntimeError("current level %r != %r" % (cur, MAP))

h = rv(m.call(SCENE, "find_actors",
              {"name": "Treeline", "tag": "", "collision_channels": []}))
if isinstance(h, str):
    h = json.loads(h)
print("treeline hits:", len(h), flush=True)
out = {}
for hit in h:
    ref = hit["refPath"] if isinstance(hit, dict) else hit
    try:
        lab = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
        t = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
        if isinstance(t, str):
            t = json.loads(t)
        comp = rv(m.call(ACTOR, "get_root_component", {"actor": {"refPath": ref}}))
        comp_ref = comp["refPath"] if isinstance(comp, dict) else comp
        # One property per call: set_properties/get_properties are
        # all-or-nothing, so a single bad name voids the batch (empty text).
        # Bisect by asking separately; record each answer independently.
        props = {}
        for pname in ["StaticMesh", "CollisionEnabled", "CollisionProfileName",
                      "BodyInstance", "ComponentClass"]:
            try:
                one = rv(m.call(OBJ, "get_properties",
                                {"instance": {"refPath": comp_ref},
                                 "properties": [pname]}))
                if isinstance(one, str):
                    one = json.loads(one)
                props[pname] = one
            except Exception as exc2:
                props[pname] = {"error": "%s" % type(exc2).__name__}
        print(lab, "| loc=(%.0f,%.0f,%.0f) scl=(%.2f,%.2f,%.2f)" % (
            t["location"]["x"], t["location"]["y"], t["location"]["z"],
            t["scale"]["x"], t["scale"]["y"], t["scale"]["z"]), flush=True)
        print("   comp:", json.dumps(props)[:300], flush=True)
        out[lab] = {"transform": t, "comp": props}
    except Exception as exc:
        out[str(ref)[-40:]] = {"error": "%s: %s" % (type(exc).__name__, str(exc)[:160])}
        print("   ERROR recorded:", type(exc).__name__, flush=True)

with open(r"E:\GNight\_staging\w32_treeline.json", "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, default=str)
print("wrote w32_treeline.json", flush=True)
