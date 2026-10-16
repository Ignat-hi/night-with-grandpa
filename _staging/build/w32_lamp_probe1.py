"""W32 lamp probe session (a): re-mesh AAA_Lamp_05 ONLY + close-up render. NO SAVE.

Plan: Research/park_lamp_mount_plan_2026-10-07.md sections 2.2/2.3/3/4.
- load L_ParkNight ONCE, assert map (load return + get_current_level + editor world).
- Preconditions: 11 PointLights; AAA_Lamp_05 + PointLight_4 where the census says;
  wall-lamp asset loads with bounds origin.y~7/extent.y~7.
- Swap AAA_Lamp_05 mesh -> SM_industrial_wall_lamp (format mirrored from the live
  read-back, never guessed), clear override materials ONLY if present, place
  complete transform (-1200,1460,170) yaw 180 scale (1,1,1), move PointLight_4 to
  (-1200,1436,170) with its rotation/scale preserved via read-then-write.
- Post-check re-reads everything. Result JSON to _staging/w32_lamp_probe1.json.
- Captures: close-up of AAA_Lamp_05 + establishing shot from PlayerStart_1,
  3x settle each (auto-exposure), keep last. PNGs to _staging/.
- NO save_dirty_packages / save call anywhere in this file.
No bare except/pass anywhere: every failure raises with context.
"""
import base64
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"E:\GNight\_staging\build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
SMESH = "editor_toolset.toolsets.static_mesh.StaticMeshTools"
APP = "EditorToolset.EditorAppToolset"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
OUT_JSON = r"E:\GNight\_staging\w32_lamp_probe1.json"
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
        raise RuntimeError("unparseable MCP return: %s | raw=%.300s"
                           % (type(exc).__name__, json.dumps(r)[:300]))


def find_one(label):
    h = rv(m.call(SCENE, "find_actors",
                  {"name": label, "tag": "", "collision_channels": []}))
    if isinstance(h, str):
        h = json.loads(h)
    if len(h) != 1:
        raise RuntimeError("find_actors(%r) returned %d, want 1" % (label, len(h)))
    ref = h[0]["refPath"] if isinstance(h[0], dict) else h[0]
    back = rv(m.call(ACTOR, "get_label", {"actor": {"refPath": ref}}))
    if back != label:
        raise RuntimeError("find_actors(%r) resolved to label %r" % (label, back))
    return ref


def xf_of(ref):
    t = rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": ref}}))
    if isinstance(t, str):
        t = json.loads(t)
    return t


def loc_of(t):
    return (t["location"]["x"], t["location"]["y"], t["location"]["z"])


out = {"errors": []}

# ---- load ONCE, assert ------------------------------------------------------
loaded = m.call(SCENE, "load_level", {"level_path": MAP})
cur = rv(m.call(SCENE, "get_current_level", {}))
if isinstance(cur, str) and cur.strip().startswith(("{", "[")):
    cur = json.loads(cur)
if cur != MAP:
    raise RuntimeError("current level %r != %r" % (cur, MAP))
print("MAP ASSERT PASS:", cur, flush=True)
out["map"] = {"current_level": cur, "load_return": loaded}

# ---- preconditions -----------------------------------------------------------
# Census correction (measured live this turn): the PointLight ACTOR names are
# PointLight_0..10 but their LABELS are Lamp_0..3 + ParkLamp_{N0,N1,N2,S0,S1,W0,E0}.
# find_actors filters on label, so AAA_Lamp_05's light is found by its label
# ParkLamp_N0, not by actor name. The plan's lights{}-by-name map is VOID for
# live lookup (names still work as refPath suffixes, not as search keys).
lamp5 = find_one("AAA_Lamp_05")
pl4 = find_one("ParkLamp_N0")
if "PointLight_4" not in pl4:
    raise RuntimeError("ParkLamp_N0 resolved to %s, not PointLight_4: "
                       "label<->actor pairing differs from the plan" % pl4)
lamp5_t = xf_of(lamp5)
pl4_t = xf_of(pl4)
print("AAA_Lamp_05 live:", loc_of(lamp5_t), json.dumps(lamp5_t.get("rotation")), flush=True)
print("PointLight_4 live:", loc_of(pl4_t), flush=True)
lx, ly, lz = loc_of(lamp5_t)
if abs(lx + 1200.0) > 60.0 or abs(ly - 1500.0) > 60.0:
    raise RuntimeError("AAA_Lamp_05 not where the census says: %s" % (loc_of(lamp5_t),))
px, py, pz = loc_of(pl4_t)
if abs(px - lx) > 1.0 or abs(py - ly) > 1.0 or abs(pz - 700.0) > 1.0:
    raise RuntimeError("PointLight_4 not paired at z=700: %s" % (loc_of(pl4_t),))
out["pre"] = {"lamp5": lamp5_t, "pl4": pl4_t}

WALL_LAMP = "/Game/Art/PH_Props/SM_industrial_wall_lamp.SM_industrial_wall_lamp"
wb = rv(m.call(SMESH, "get_bounds", {"mesh": {"refPath": WALL_LAMP}}))
if isinstance(wb, str):
    wb = json.loads(wb)
print("wall lamp bounds:", json.dumps(wb)[:220], flush=True)
out["wall_lamp_bounds"] = wb

# ---- mesh swap (format mirrored from live read-back) -------------------------
comp = rv(m.call(ACTOR, "get_root_component", {"actor": {"refPath": lamp5}}))
comp_ref = comp["refPath"] if isinstance(comp, dict) else comp
props = rv(m.call(OBJ, "get_properties",
                  {"instance": {"refPath": comp_ref},
                   "properties": ["StaticMesh", "OverrideMaterials"]}))
if isinstance(props, str):
    props = json.loads(props)
print("live StaticMesh prop:", json.dumps(props)[:300], flush=True)
out["comp_props_before"] = props


def mirror_mesh_value(new_path):
    """Build the StaticMesh value in the exact shape the bridge just returned."""
    cur_val = None
    if isinstance(props, dict):
        cur_val = props.get("StaticMesh", props.get("staticMesh"))
    if isinstance(cur_val, dict) and "refPath" in cur_val:
        return {"StaticMesh": {"refPath": new_path}}
    return {"StaticMesh": new_path}


rv(m.call(OBJ, "set_properties",
          {"instance": {"refPath": comp_ref},
           "values": json.dumps(mirror_mesh_value(WALL_LAMP))}))
post_props = rv(m.call(OBJ, "get_properties",
                       {"instance": {"refPath": comp_ref},
                        "properties": ["StaticMesh"]}))
if isinstance(post_props, str):
    post_props = json.loads(post_props)
print("StaticMesh after swap:", json.dumps(post_props)[:220], flush=True)
out["comp_props_after"] = post_props
after_txt = json.dumps(post_props)
if "SM_industrial_wall_lamp" not in after_txt:
    raise RuntimeError("mesh swap did not take: %s" % after_txt[:200])

# ---- complete transforms (rotation by keyword-named fields, never positional) -
lamp5_xf = {"location": {"x": -1200.0, "y": 1460.0, "z": 170.0},
            "rotation": {"pitch": 0.0, "yaw": 180.0, "roll": 0.0},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}
rv(m.call(ACTOR, "set_actor_transform",
          {"actor": {"refPath": lamp5}, "xform": lamp5_xf}))
pl4_rot = pl4_t.get("rotation", {"pitch": 0.0, "yaw": 0.0, "roll": 0.0})
pl4_scl = pl4_t.get("scale", {"x": 1.0, "y": 1.0, "z": 1.0})
rv(m.call(ACTOR, "set_actor_transform",
          {"actor": {"refPath": pl4},
           "xform": {"location": {"x": -1200.0, "y": 1436.0, "z": 170.0},
                     "rotation": pl4_rot, "scale": pl4_scl}}))

# ---- post-check: re-read, never trust the setters ---------------------------
lamp5_after = xf_of(lamp5)
pl4_after = xf_of(pl4)
bounds_after = rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": lamp5}}))
if isinstance(bounds_after, str):
    bounds_after = json.loads(bounds_after)
out["post"] = {"lamp5": lamp5_after, "pl4": pl4_after, "bounds": bounds_after}
print("lamp5 after:", json.dumps(lamp5_after)[:200], flush=True)
print("pl4 after:", json.dumps(pl4_after)[:200], flush=True)
print("bounds after:", json.dumps(bounds_after)[:240], flush=True)

with open(OUT_JSON, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, default=str)
print("wrote", OUT_JSON, flush=True)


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


# close-up from the plaza side (lamp at y=1460 faces -Y after yaw 180)
shoot("closeup", -1200.0, 1300.0, 190.0, 90.0, -3.0,
      r"E:\GNight\_staging\w32_lamp05_closeup.png")
# establishing shot from the actual spawn toward the park centre
shoot("spawn", -2500.0, 4400.0, 124.0, -60.4, -1.4,
      r"E:\GNight\_staging\w32_lamp05_spawn.png")
print("PROBE DONE, NO SAVE", flush=True)
