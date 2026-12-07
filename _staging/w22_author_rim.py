"""W22 J1 -- author ONE change into L_HomeDawn: the CS_03_Dawn rim/back light.

THE ROOT CAUSE (W21, measured) IS THAT THE SUBJECT HAS NO LUMINANCE CONTRAST: subject box
max 81-110 against a sky of 74-108. So the change is a light, and per the brief it is the
LEAST INTRUSIVE OPTION FIRST -- a rim/back light behind him against the sky. Not a key
light (that would flatten the face and lose the eyes), not a bounce.

GEOMETRY, derived from the measured route rather than guessed:
  camera (LIVE, shipped) = (1550, 60, 415) aimed at (900, 700, 348.2), yaw 135.44
  subject route, 46 samples this session = x 625..913, y 750..1220, z 348.2
  "behind him" = continue the camera->subject bearing past him:
    camera->subject unit = (-0.7126, +0.7016)
  so the rim sits NORTH-WEST of the route and ABOVE him, aimed back down the bearing.
  Chosen: SpotLight at (400, 1400, 700) -> (702, 1074, 348.2), i.e. yaw -47.18,
  pitch -38.36. Every observed route point falls 5.4-21.3 deg off that axis, so a 65 deg
  outer cone holds the whole route with margin and nothing else.

⛔ IDEMPOTENT. Any pre-existing W22_RimLight actor is deleted before the new one is added,
so re-running this script cannot stack two rim lights and double-count a change.
⛔ BACKED UP. The level's size + SHA256 is recorded before the write so the receipt can
prove what changed and by how much.
⛔ BP_Threat is hashed at start and end and is never touched.
"""
import sys, json, io, os, hashlib, datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, "E:/GNight/_staging/build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
ASSET = "editor_toolset.toolsets.asset.AssetTools"
MAP = "L_HomeDawn"
LEVEL = "/Game/GrandpaNight/Maps/" + MAP
UMAP = "E:/GNight/Content/GrandpaNight/Maps/L_HomeDawn.umap"
BP = "E:/GNight/Content/GN_Character/BP_Threat.uasset"
TAG = "W22_RimLight"
OUT = "E:/GNight/_staging/w22"

# ---- the one change, in one place -------------------------------------------
RIM = {
    "label": "Rim_CS03_Dawn",
    "tag": TAG,
    "class": "/Script/Engine.SpotLight",
    "loc": (400.0, 1400.0, 700.0),
    "yaw": -47.18,
    "pitch": -38.36,
    "roll": 0.0,
    # properties are the EDITOR's display names; `intensity` snake_case fails silently
    "props": {
        "Intensity": 800.0,
        "LightColor": {"r": 1.0, "g": 0.88, "b": 0.72, "a": 1.0},
        "AttenuationRadius": 5000.0,
        "OuterConeAngle": 65.0,
        "InnerConeAngle": 30.0,
        "CastShadows": True,
        "Mobility": "Stationary",
        "IndirectLightingIntensity": 1.0,
        "VolumetricScatteringIntensity": 0.0,
    },
}


def txt(r):
    try:
        return r["result"]["content"][0]["text"]
    except Exception:
        return json.dumps(r, ensure_ascii=False)


def call(ts, tool, args):
    r = m.call(ts, tool, args)
    t = txt(r)
    try:
        return json.loads(t), t
    except Exception:
        return None, t


def fa(**kw):
    a = {"root": None, "name": "", "actor_type": None, "tag": "",
         "bounds": None, "collision_channels": None}
    a.update(kw)
    d, raw = call(SCENE, "find_actors", a)
    if d is None:
        return None, raw
    rv = d.get("returnValue")
    return ([x.get("refPath") for x in rv] if rv else []), raw


def stamp(s):
    print("[W22 %s] %s" % (datetime.datetime.now().strftime("%H:%M:%S"), s))


m = MCP()
m.connect()
res = {"intent": RIM}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest().lower()


# ---------------------------------------------------------------- guards
h0 = sha(BP)
u0 = {"bytes": os.path.getsize(UMAP), "sha256": sha(UMAP), "mtime": os.path.getmtime(UMAP)}
res["guards"] = {"bp_sha_start": h0, "umap_before": u0}
stamp("BP_Threat %s %dB (unchanged expected)" % (h0.upper()[:12], u0["bytes"] and os.path.getsize(BP)))
stamp("L_HomeDawn umap BEFORE: %d B  sha %s" % (u0["bytes"], u0["sha256"][:12]))

# ---------------------------------------------------------------- load ONCE
call(SCENE, "load_level", {"level_path": LEVEL})
cur, _ = call(SCENE, "get_current_level", {})
stamp("map assert 1/3 get_current_level -> %s" % cur)
res["map_assert_1"] = cur
pos, _ = fa(name="PlayerStart")
neg, _ = fa(name="BIRCH")
allp, _ = fa(name="")
res["map_assert_controls"] = {"PlayerStart": pos, "BIRCH": neg, "all_n": len(allp or [])}
stamp("map assert controls: PlayerStart n=%d  BIRCH n=%d  name='' n=%d"
      % (len(pos or []), len(neg or []), len(allp or [])))
assert len(pos or []) == 1 and len(neg or []) == 0, "instrument controls failed -- no map claim"

# ---------------------------------------------------------------- remove old
old, _ = fa(tag=TAG)
stamp("pre-existing %s actors: %s" % (TAG, old))
for p in old or []:
    d, raw = call(SCENE, "remove_from_scene", {"actor": {"refPath": p}})
    stamp("removed %s -> %s" % (p.split(":")[-1], (d or {}).get("returnValue", raw[:120])))
res["removed_before"] = old

# ---------------------------------------------------------------- add
stamp("add_to_scene_from_class %s at %s" % (RIM["class"], RIM["loc"]))
new, raw = call(SCENE, "add_to_scene_from_class", {
    "actor_type": {"refPath": RIM["class"]},
    "name": RIM["label"],
    "xform": {"location": {"x": RIM["loc"][0], "y": RIM["loc"][1], "z": RIM["loc"][2]},
              "rotation": {"pitch": RIM["pitch"], "yaw": RIM["yaw"], "roll": RIM["roll"]},
              "scale": {"x": 1.0, "y": 1.0, "z": 1.0}},
    "parent": None, "snap_to_ground": False,
})
rp = None
if isinstance(new, dict) and isinstance(new.get("returnValue"), dict):
    rp = new["returnValue"].get("refPath")
elif isinstance(new, dict) and new.get("returnValue"):
    rp = new["returnValue"]
stamp("created -> %s" % rp)
res["created_refPath"] = rp
if not rp:
    stamp("ABORT: add_to_scene_from_class returned no actor. raw=%s" % raw[:400])
    json.dump(res, open(OUT + "_author_rim.json", "w", encoding="utf-8"), indent=1, default=str)
    sys.exit(1)

# ---------------------------------------------------------------- tag + label
call(ACTOR, "add_tag", {"actor": {"refPath": rp}, "tag": TAG})
call(ACTOR, "set_label", {"actor": {"refPath": rp}, "label": RIM["label"]})

# ---------------------------------------------------------------- transform
# ⛔ The standing rule: send the COMPLETE transform. An omitted field is "identity" on
# creation and "no change" on update, so a partial transform is how actors get zeroed.
d, raw = call(ACTOR, "set_actor_transform", {
    "actor": {"refPath": rp},
    "xform": {"location": {"x": RIM["loc"][0], "y": RIM["loc"][1], "z": RIM["loc"][2]},
              "rotation": {"pitch": RIM["pitch"], "yaw": RIM["yaw"], "roll": RIM["roll"]},
              "scale": {"x": 1.0, "y": 1.0, "z": 1.0}},
    "worldspace": True})
stamp("set_actor_transform -> %s" % (d or {}).get("returnValue", raw[:150]))

# ---------------------------------------------------------------- components + props
d, _ = call(ACTOR, "get_components", {"actor": {"refPath": rp}})
comps = [c.get("refPath") for c in (d or {}).get("returnValue", [])] if d else []
stamp("components: %s" % [c.split(".")[-1] for c in comps])
res["components"] = comps
# set_properties values is a JSON STRING, and the call is all-or-nothing
d, raw = call(OBJ, "set_properties", {"instance": {"refPath": rp},
                                      "values": json.dumps(RIM["props"])})
stamp("set_properties(actor, rim props) -> %s" % (d if d is not None else raw[:250]))

# ---------------------------------------------------------------- verify
d, _ = call(ACTOR, "get_actor_transform", {"actor": {"refPath": rp}})
vf = {}
if d and d.get("returnValue"):
    loc = d["returnValue"]["location"]
    rot = d["returnValue"]["rotation"]
    stamp("READBACK loc=(%.1f, %.1f, %.1f) rot=(pitch=%.2f, yaw=%.2f, roll=%.2f)"
          % (loc["x"], loc["y"], loc["z"], rot["pitch"], rot["yaw"], rot["roll"]))
    vf["transform"] = d["returnValue"]
d, _ = call(ACTOR, "get_label", {"actor": {"refPath": rp}})
if d:
    vf["label"] = d["returnValue"]
    stamp("READBACK label=%s" % d["returnValue"])
d, _ = call(ACTOR, "get_tags", {"actor": {"refPath": rp}})
if d:
    vf["tags"] = d["returnValue"]
    stamp("READBACK tags=%s" % d["returnValue"])
props_now = {}
for cp in comps:
    d, raw = call(OBJ, "get_properties", {"instance": {"refPath": cp},
                                          "properties": list(RIM["props"].keys())})
    if d and isinstance(d.get("returnValue"), dict):
        props_now[cp.split(".")[-1]] = d["returnValue"]
        stamp("READBACK %s: %s" % (cp.split(".")[-1],
                                    json.dumps(d["returnValue"], ensure_ascii=False)))
vf["properties"] = props_now
res["verified"] = vf

# ---------------------------------------------------------------- save
stamp("saving level")
d, raw = call(ASSET, "save_assets", {"asset_paths": [""]})
stamp("save_assets(%s) -> %s" % ("['']", raw[:200]))
d, raw = call(SCENE, "save_actor", {"actor": {"refPath": rp}})
stamp("save_actor -> %s" % (d if d is not None else raw[:200]))

u1 = {"bytes": os.path.getsize(UMAP), "sha256": sha(UMAP), "mtime": os.path.getmtime(UMAP)}
res["guards"]["umap_after"] = u1
res["guards"]["umap_changed"] = (u1["sha256"] != u0["sha256"])
h1 = sha(BP)
res["guards"]["bp_sha_end"] = h1
res["guards"]["bp_unchanged"] = (h1 == h0)
stamp("L_HomeDawn umap AFTER : %d B  sha %s  CHANGED=%s"
      % (u1["bytes"], u1["sha256"][:12], res["guards"]["umap_changed"]))
stamp("BP_Threat END %s unchanged=%s" % (h1.upper()[:12], h1 == h0))

# the census must now show the rim light, which is the instrument proving the write
rims, _ = fa(tag=TAG)
res["rim_light_after_save"] = rims
stamp("find_actors(tag=%s) after save -> n=%d %s" % (TAG, len(rims or []), rims))
res["all_light_classes_after"] = {}
for c in ["/Script/Engine.SpotLight", "/Script/Engine.PointLight",
          "/Script/Engine.DirectionalLight", "/Script/Engine.SkyLight"]:
    g, _ = fa(actor_type={"refPath": c})
    res["all_light_classes_after"][c] = g
    stamp("light class %-38s n=%d" % (c.split(".")[-1], len(g or [])))

json.dump(res, open(OUT + "_author_rim.json", "w", encoding="utf-8"), indent=1, default=str)
stamp("wrote " + OUT + "_author_rim.json")
