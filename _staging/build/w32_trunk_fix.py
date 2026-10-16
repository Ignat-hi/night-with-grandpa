"""W32 trunk repair: AAA_DeadTrunk_01..04 scale 100 -> 1.2 + rotation audit.
Prescribed by the Rotator sweep (map-state defect; v1 script fixed 2026-10-08,
map never repaired) and the v1 recipe (fallen log ~3.7m, yaw=37*i).
Keeps live locations; sets complete transforms (keywords only); saves each
actor; re-reads bounds to prove the 30km AABBs are gone.
"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT_JSON = r"E:\GNight\_staging\w32_trunk_fix.json"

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
              {"name": "AAA_DeadTrunk", "tag": "", "collision_channels": []}))
if isinstance(h, str):
    h = json.loads(h)
refs = [x["refPath"] if isinstance(x, dict) else x for x in h]
lmap = {}
for ref in refs:
    back = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    lmap.setdefault(back, []).append(ref)
print("trunk labels found:", sorted(lmap), flush=True)

out = {"map": cur, "trunks": {}}
for n in (1, 2, 3, 4):
    lab = "AAA_DeadTrunk_%02d" % n
    matches = lmap.get(lab, [])
    if len(matches) != 1:
        raise RuntimeError("label %r -> %d actors" % (lab, len(matches)))
    ref = matches[0]
    before_t = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    before_b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    if isinstance(before_t, str):
        before_t = json.loads(before_t)
    if isinstance(before_b, str):
        before_b = json.loads(before_b)
    loc = before_t["location"]
    yaw = round(37.0 * (n - 1), 1)
    new_xf = {"location": loc,
              "rotation": {"pitch": 0.0, "yaw": yaw, "roll": 0.0},
              "scale": {"x": 1.2, "y": 1.2, "z": 1.2}}
    rv(m.call(ACTOR, "set_actor_transform",
              {"actor": {"refPath": ref}, "xform": new_xf}))
    after_t = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    after_b = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": ref}}))
    if isinstance(after_t, str):
        after_t = json.loads(after_t)
    if isinstance(after_b, str):
        after_b = json.loads(after_b)
    span = (after_b["max"]["x"] - after_b["min"]["x"],
            after_b["max"]["y"] - after_b["min"]["y"],
            after_b["max"]["z"] - after_b["min"]["z"])
    if max(span) > 600.0:
        raise RuntimeError("%s still giant after fix: span %s" % (lab, span))
    saved = rv(m.call(SCENE, "save_actor", {"actor": {"refPath": ref}}))
    out["trunks"][lab] = {"before_loc": loc, "before_rot": before_t.get("rotation"),
                           "before_scale": before_t.get("scale"),
                           "yaw_applied": yaw, "after_span": span,
                           "save_actor": saved}
    print("%s loc=(%.0f,%.0f,%.0f) was rot=%s scl=%s -> yaw %.1f scl 1.2 span=(%.0f,%.0f,%.0f) saved=%s" % (
        lab, loc["x"], loc["y"], loc["z"],
        json.dumps(before_t.get("rotation")), json.dumps(before_t.get("scale")),
        yaw, span[0], span[1], span[2], saved), flush=True)

with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, default=str)
print("wrote", OUT_JSON, flush=True)
