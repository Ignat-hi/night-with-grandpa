"""W22 J1 -- continue: set the rim light's properties on the COMPONENT (not the actor --
ActorTools.set_properties refuses the light fields on the actor because they live on
ULightComponent), then save the LEVEL.

Two corrections to the first attempt, both measured:
  1. set_properties on the ACTOR returned
       "the following properties could not be set: Intensity, LightColor, ..."
     because the light's properties are on the component. `get_components` gives
     'LightComponent0', and that is the path to set on.
  2. save_assets(["") -> "Asset does not exist", and save_actor -> "'Rim_CS03_Dawn' is
     not an external actor asset". The tool's own docstring says an EMPTY list saves all
     dirty assets, so `[]` is correct -- and it is also the safer call, because it saves
     the one dirty package (the level) and nothing else.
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
UMAP = "E:/GNight/Content/GrandpaNight/Maps/L_HomeDawn/../L_HomeDawn.umap"
UMAP = "E:/GNight/Content/GrandpaNight/Maps/L_HomeDawn.umap"
BP = "E:/GNight/Content/GN_Character/BP_Threat.uasset"
TAG = "W22_RimLight"
OUT = "E:/GNight/_staging/w22"
RP = ("/Game/GrandpaNight/Maps/L_HomeDawn.L_HomeDawn:"
      "PersistentLevel.SpotLight_0")
COMP = RP + ".LightComponent0"

RIM_PROPS = {
    "Intensity": 800.0,
    "LightColor": {"r": 1.0, "g": 0.88, "b": 0.72, "a": 1.0},
    "AttenuationRadius": 5000.0,
    "OuterConeAngle": 65.0,
    "InnerConeAngle": 30.0,
    "CastShadows": True,
    "Mobility": "Stationary",
    "IndirectLightingIntensity": 1.0,
    "VolumetricScatteringIntensity": 0.0,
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


def stamp(s):
    print("[W22 %s] %s" % (datetime.datetime.now().strftime("%H:%M:%S"), s))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest().lower()


m = MCP()
m.connect()
res = {}
h0 = sha(BP)
u0 = {"bytes": os.path.getsize(UMAP), "sha256": sha(UMAP)}
res["guards"] = {"bp_sha_start": h0, "umap_before": u0}
stamp("umap BEFORE %d B sha %s" % (u0["bytes"], u0["sha256"][:12]))

# re-assert the map before touching anything (the editor may have been relaunched)
call(SCENE, "load_level", {"level_path": LEVEL})
cur, _ = call(SCENE, "get_current_level", {})
stamp("map re-assert -> %s" % cur)
a = {"root": None, "name": "", "actor_type": None, "tag": "",
     "bounds": None, "collision_channels": None}
d, _ = call(SCENE, "find_actors", dict(a, tag=TAG))
found = [x.get("refPath") for x in (d or {}).get("returnValue", [])]
stamp("find_actors(tag) -> %s" % found)
res["found_before"] = found
if not found:
    stamp("ABORT: the rim light is not in the loaded level")
    json.dump(res, open(OUT + "_rimprops.json", "w", encoding="utf-8"), indent=1, default=str)
    sys.exit(1)

# ---------------------------------------------------------- properties on the component
d, raw = call(OBJ, "set_properties",
              {"instance": {"refPath": COMP}, "values": json.dumps(RIM_PROPS)})
stamp("set_properties(COMPONENT) -> %s" % (d if d is not None else raw[:300]))
res["set_properties_component"] = (d if d is not None else raw[:300])

d, raw = call(OBJ, "get_properties", {"instance": {"refPath": COMP},
                                      "properties": list(RIM_PROPS.keys())})
if d and isinstance(d.get("returnValue"), dict):
    res["readback"] = d["returnValue"]
    stamp("READBACK component props:")
    for k in RIM_PROPS:
        stamp("   %-32s %s" % (k, json.dumps(d["returnValue"].get(k), ensure_ascii=False)))

# ---------------------------------------------------------- save the LEVEL (empty list)
d, raw = call(ASSET, "save_assets", {"asset_paths": []})
stamp("save_assets([]) -> %s" % (d if d is not None else raw[:300]))
res["save_assets"] = (d if d is not None else raw[:300])

u1 = {"bytes": os.path.getsize(UMAP), "sha256": sha(UMAP),
      "mtime": datetime.datetime.fromtimestamp(os.path.getmtime(UMAP)).strftime("%H:%M:%S")}
res["guards"]["umap_after"] = u1
res["guards"]["umap_changed"] = (u1["sha256"] != u0["sha256"])
h1 = sha(BP)
res["guards"]["bp_sha_end"] = h1
res["guards"]["bp_unchanged"] = (h1 == h0)
stamp("umap AFTER  %d B sha %s CHANGED=%s" % (u1["bytes"], u1["sha256"][:12],
                                              res["guards"]["umap_changed"]))
stamp("BP_Threat END %s unchanged=%s" % (h1.upper()[:12], h1 == h0))

json.dump(res, open(OUT + "_rimprops.json", "w", encoding="utf-8"), indent=1, default=str)
stamp("wrote " + OUT + "_rimprops.json")
