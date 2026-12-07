"""W17 JOB 2: apply the remaining SIX wall lamps + move the 7 lights.

The axis the plan marked UNVERIFIED is now RESOLVED, twice:
  measured -- at yaw 180 the wall lamp's AABB is y 1446.0..1460.0 against a wall whose
             interior face is y=1460, i.e. local-Y=0 sits ON the face and the body
             projects 14 cm into the plaza. The plan's "local +Y projects from the
             pivot" assumption holds and its yaw arithmetic is correct.
  by eye   -- _staging/w17_evidence/J2_D_face_on_shot.png shows the caged lamp upright,
             flush on the wall, lens facing the plaza, no clipping into the wall.

PRECONDITIONS asserted before anything is written, because the plan's light data came
from a probe 7 days stale:
  - each PointLight_4..10 XY must equal its lamp's ORIGINAL XY
  - each of those lights must be at z=700
Nothing is written if a precondition fails.
"""
import sys, json
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
ASSET = "editor_toolset.toolsets.asset.AssetTools"
MAP = "/Game/GrandpaNight/Maps/L_ParkNight"
WALL_LAMP = "/Game/Art/PH_Props/SM_industrial_wall_lamp.SM_industrial_wall_lamp"
BULB_Z = 590.4

# lamp, light, face plane, interior side, yaw, lamp loc, light loc
# local +Y -> world (-sin yaw, cos yaw). Interior is the side the plaza is on.
PLAN = [
    ("AAA_Lamp_06", "PointLight_5",  "N2", (-0.0,  1460.0, 170.0), 180.0, (0.0,    1436.0, 170.0)),
    ("AAA_Lamp_07", "PointLight_6",  "N4", (1200.0, 1460.0, 170.0), 180.0, (1200.0, 1436.0, 170.0)),
    ("AAA_Lamp_08", "PointLight_7",  "S0", (-1200.0, -1110.0, 170.0), 0.0, (-1200.0, -1086.0, 170.0)),
    ("AAA_Lamp_09", "PointLight_8",  "S3", (1200.0, -1110.0, 170.0), 0.0, (1200.0, -1086.0, 170.0)),
    ("AAA_Lamp_10", "PointLight_9",  "W2", (-1760.0, 400.0, 170.0), -90.0, (-1736.0, 400.0, 170.0)),
    ("AAA_Lamp_11", "PointLight_10", "E2", (1760.0, 400.0, 170.0), 90.0, (1736.0, 400.0, 170.0)),
]
PLAZA = [("AAA_Lamp_01", "PointLight_0"), ("AAA_Lamp_02", "PointLight_1"),
         ("AAA_Lamp_03", "PointLight_2"), ("AAA_Lamp_04", "PointLight_3")]

m = MCP(); m.connect()
def txt(r): return r["result"]["content"][0]["text"]
def rv(r): return json.loads(txt(r)).get("returnValue")

def find(l):
    h = rv(m.call(SCENE, "find_actors", {"name": l, "tag": "", "collision_channels": []}))
    if len(h) != 1:
        raise RuntimeError("label %r matched %d actors" % (l, len(h)))
    return h[0]["refPath"]

# find_actors filters on LABEL, and the lights are labelled PARKLAMP_NN (a render
# shows "PARKLAMP_00 @(-12,15.7)"), NOT PointLight_NN. So index every light by its
# ACTOR NAME, which is the last component of the refPath, and look them up by that.
# find_actors filters on LABEL and the lights are NOT uniformly labelled (a
# PARKLAMP* sweep returns only PointLight_4..10, so 0..3 carry other labels), and
# the refPath tail is "PersistentLevel.PointLight_5", not "PointLight_5".
# So: sweep every actor in the level with an empty name filter, then index by the
# ACTOR NAME parsed out of the refPath. No label guessing anywhere.
_LIGHTS = None
def light_ref(actor_name):
    global _LIGHTS
    if _LIGHTS is None:
        box = {"min": {"x": -20000, "y": -20000, "z": -500},
               "max": {"x": 20000, "y": 20000, "z": 2000}, "isValid": True}
        h = rv(m.call(SCENE, "find_actors", {"name": "", "tag": "",
                                             "collision_channels": [],
                                             "bounds": box})) or []
        _LIGHTS = {}
        for x in h:
            nm = x["refPath"].split(":")[-1].split(".")[-1]
            if nm.startswith("PointLight_"):
                _LIGHTS[nm] = x["refPath"]
    if actor_name not in _LIGHTS:
        raise RuntimeError("no light named %r; have %s" % (actor_name, sorted(_LIGHTS)))
    return _LIGHTS[actor_name]

def xf(r): return rv(m.call(ACTOR, "get_actor_transform", {"actor": {"refPath": r}}))
def bn(r): return rv(m.call(ACTOR, "get_actor_bounds", {"actor": {"refPath": r}}))
def setloc(ref, x, y, z):
    return m.call(ACTOR, "set_actor_transform", {
        "actor": {"refPath": ref},
        "xform": {"location": {"x": x, "y": y, "z": z},
                  "rotation": xf(ref)["rotation"], "scale": xf(ref)["scale"]},
        "worldspace": True})

assert rv(m.call(SCENE, "get_current_level", {})) == MAP

# ---------------- PRECONDITIONS -------------------------------------------
pre = []
for lamp, light, face, _aloc, _yaw, _lloc in PLAN:
    lr, gr = find(lamp), light_ref(light)
    lx, gx = xf(lr), xf(gr)
    dx = abs(lx["location"]["x"] - gx["location"]["x"])
    dy = abs(lx["location"]["y"] - gx["location"]["y"])
    dz = abs(gx["location"]["z"] - 700.0)
    pre.append((lamp, light, round(dx, 2), round(dy, 2), round(dz, 2)))
    assert dx < 0.6 and dy < 0.6, "%s/%s XY drifted dx=%.2f dy=%.2f" % (lamp, light, dx, dy)
    assert dz < 0.6, "%s z=%.2f not 700" % (light, gx["location"]["z"])
print("PRECONDITIONS OK (lamp XY == light XY, light z == 700):")
for p in pre: print("   %-13s %-13s dx=%.2f dy=%.2f dz=%.2f" % p)

# ---------------- apply ----------------------------------------------------
out = {"preconditions": pre, "applied": {}}
for lamp, light, face, aloc, yaw, lloc in PLAN:
    ref = find(lamp)
    orig = xf(ref)
    out["applied"][lamp] = {"original_transform": orig, "wall": face}
    txt(m.call(SCENE, "remove_from_scene", {"actor": {"refPath": ref}}))
    xfrm = {"location": {"x": aloc[0], "y": aloc[1], "z": aloc[2]},
            "rotation": {"roll": 0.0, "pitch": 0.0, "yaw": yaw},
            "scale": {"x": 1.0, "y": 1.0, "z": 1.0}}
    txt(m.call(SCENE, "add_to_scene_from_asset",
               {"asset_path": WALL_LAMP, "name": lamp, "xform": xfrm}))
    nr = find(lamp)
    nb = bn(nr)
    setloc(light_ref(light), lloc[0], lloc[1], lloc[2])
    gx = xf(light_ref(light))
    out["applied"][lamp]["new_aabb"] = nb
    out["applied"][lamp]["light_new"] = gx["location"]
    print("%-13s wall %-3s yaw %+6.1f  aabb x[%.1f..%.1f] y[%.1f..%.1f] z[%.1f..%.1f]  "
          "light (%.1f,%.1f,%.1f)"
          % (lamp, face, yaw, nb["min"]["x"], nb["max"]["x"], nb["min"]["y"],
             nb["max"]["y"], nb["min"]["z"], nb["max"]["z"],
             gx["location"]["x"], gx["location"]["y"], gx["location"]["z"]))

# AAA_Lamp_05's light, which the probe deliberately left alone
setloc(light_ref("PointLight_4"), -1200.0, 1436.0, 170.0)
print("PointLight_4   ->  (%.1f,%.1f,%.1f)"
      % tuple(xf(light_ref("PointLight_4"))["location"][k] for k in "xyz"))

# ---------------- plaza lights 0..3 : z 700 -> 590.4 (bulb centre) --------
for lamp, light in PLAZA:
    lx = xf(light_ref(light))["location"]
    setloc(light_ref(light), lx["x"], lx["y"], BULB_Z)
    nx = xf(light_ref(light))["location"]
    print("%-13s %-13s z %.1f -> %.1f" % (lamp, light, lx["z"], nx["z"]))

r = m.call(ASSET, "save_assets", {"asset_paths": [MAP]})
print("\nsave:", txt(r)[:120])
json.dump(out, open(r"E:\GNight\_staging\w17_job2_apply.json", "w"), indent=1, default=str)