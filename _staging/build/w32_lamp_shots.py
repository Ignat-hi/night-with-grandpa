"""W32 lamp eyes-gate captures. READ-ONLY (no transform/mesh writes, no save).
Views: wall-lamp close-up (AAA_Lamp_05), plaza lamp (AAA_Lamp_01), establishing
shot from the LIVE PlayerStart_1 location (not the plan's possibly-stale XYZ).
3x settle each for auto-exposure. PNGs to _staging/.
"""
import base64
import json
import math
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
APP = "EditorToolset.EditorAppToolset"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
ANNOT = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
         "maxLabelDistance": 0,
         "classFilter": {"refPath": "/Script/Engine.StaticMeshActor"},
         "maxLabels": 0}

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
              {"name": "PlayerStart", "tag": "", "collision_channels": []}))
if isinstance(h, str):
    h = json.loads(h)
print("PlayerStart-ish hits:", len(h), flush=True)
starts = {}
for hit in h:
    ref = hit["refPath"] if isinstance(hit, dict) else hit
    lab = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    t = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    if isinstance(t, str):
        t = json.loads(t)
    starts[lab] = (ref, (t["location"]["x"], t["location"]["y"], t["location"]["z"]))
    print("   label=%r loc=(%.0f,%.0f,%.0f)" % (
        lab, t["location"]["x"], t["location"]["y"], t["location"]["z"]), flush=True)


def shoot(tag, x, y, z, yaw, pitch, path):
    xf = {"location": {"x": x, "y": y, "z": z},
          "rotation": {"pitch": pitch, "yaw": yaw, "roll": 0.0},
          "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}
    b64 = ""
    for i in range(3):
        rv(m.call(APP, "SetCameraTransform", {"transform": xf}))
        v = rv(m.call(APP, "CaptureViewport",
                      {"captureTransform": xf, "annotations": ANNOT,
                       "bShowUI": False}))
        if isinstance(v, dict):
            b64 = (v.get("image") or {}).get("data") or ""
        print("%s settle %d: payload %d chars" % (tag, i, len(b64)), flush=True)
    if not b64:
        raise RuntimeError("%s: empty capture payload after settle" % tag)
    with open(path, "wb") as fh:
        fh.write(base64.b64decode(b64))
    print("wrote", path, len(b64), flush=True)


# 1. wall-lamp close-up from the plaza side
shoot("closeup05", -1200.0, 1300.0, 190.0, 90.0, -3.0,
      r"E:\GNight\_staging\w32_lamp05_closeup.png")
# 2. plaza lamp upright check
shoot("plaza01", 990.0, 830.0, 420.0, 90.0, -12.0,
      r"E:\GNight\_staging\w32_lamp01_plaza.png")
# 3. establishing from the LIVE PlayerStart_1 (fall back to plan XYZ if absent)
sx, sy, sz = -2500.0, 4400.0, 124.0
for lab, (ref, loc) in starts.items():
    if "PlayerStart_1" in lab or lab == "PlayerStart_1":
        sx, sy, sz = loc
        break
else:
    cands = [(lab, loc) for lab, (ref, loc) in starts.items()
             if abs(loc[0] + 2500.0) < 5.0 and abs(loc[1] - 4400.0) < 5.0]
    if cands:
        sx, sy, sz = cands[0][1]
        print("spawn matched by coords:", cands[0][0], flush=True)
    else:
        print("PlayerStart_1 NOT FOUND live; using plan XYZ", flush=True)
dx, dy, dz = 0.0 - sx, 0.0 - sy, 0.0 - sz
yaw = math.degrees(math.atan2(dy, dx))
pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
print("spawn cam (%.0f,%.0f,%.0f) yaw %.1f pitch %.1f" % (sx, sy, sz, yaw, pitch),
      flush=True)
shoot("spawn", sx, sy, sz, yaw, pitch,
      r"E:\GNight\_staging\w32_lamp_spawn.png")
print("CAPTURES DONE, NO SAVE", flush=True)
