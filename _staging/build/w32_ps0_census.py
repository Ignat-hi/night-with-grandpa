"""W32 step-3 census: READ-ONLY. Why does PlayerStart_0 fail pawn-fits?

Enumerate every actor (label, class, location, bounds) into
_staging/w32_ps0_census.json. Offline math afterwards decides which AABB the
pawn capsule intersects. NO WRITES, NO SAVE.
"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT_JSON = r"E:\GNight\_staging\w32_ps0_census.json"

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
print("MAP ASSERT PASS:", cur, flush=True)

h = rv(m.call(SCENE, "find_actors",
              {"name": "", "tag": "", "collision_channels": []}))
if isinstance(h, str):
    h = json.loads(h)
print("actors enumerated:", len(h), flush=True)

out = {"map": cur, "actors": []}
for n, hit in enumerate(h):
    ref = hit["refPath"] if isinstance(hit, dict) else hit
    try:
        lab = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
        cls = rv(m.call(OBJ, "get_class", {"instance": {"refPath": ref}}))
        if isinstance(cls, dict):
            cls = cls.get("name", json.dumps(cls)[:80])
        t = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
        b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
        if isinstance(t, str):
            t = json.loads(t)
        if isinstance(b, str):
            b = json.loads(b)
        out["actors"].append({"label": lab, "class": cls, "ref": ref,
                              "loc": (t["location"]["x"], t["location"]["y"],
                                      t["location"]["z"]),
                              "min": (b["min"]["x"], b["min"]["y"], b["min"]["z"]),
                              "max": (b["max"]["x"], b["max"]["y"], b["max"]["z"])})
    except Exception as exc:
        out["actors"].append({"ref": ref, "error": "%s" % type(exc).__name__})
    if (n + 1) % 60 == 0:
        print("  ...%d/%d" % (n + 1, len(h)), flush=True)

with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=0, default=str)
print("wrote", OUT_JSON, len(out["actors"]), "records", flush=True)
