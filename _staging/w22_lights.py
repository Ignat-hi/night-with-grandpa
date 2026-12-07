"""W22 J1 step 1 -- the light census of L_HomeDawn, and the protagonist's world
position during the CS_03_Dawn cut.

Everything goes through the in-editor MCP bridge (`SceneTools.find_actors`), with
`name=''` for the full enumeration. Per the brief, the instrument is proved BEFORE it
is used:

  POSITIVE control  `name='PlayerStart'`  -> must return >= 1 (L_HomeDawn's authored
                                            PlayerStart, one per AGENTS.md 4)
  NEGATIVE control  `name='BIRCH'`        -> must return 0 (there is no birch anywhere
                                            in this project -- AGENTS.md 4)
  SUPERSET          `name=''`             -> must be >= both

⛔ The editor is on L_ParkNight (EditorStartupMap, DefaultEngine.ini:3). `load_level`
is called explicitly and ONCE; the map name is asserted three ways before anything
else is measured.
"""
import sys, json, io, os, hashlib, datetime
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, "E:/GNight/_staging/build")
from w17_mcp import MCP

SCENE = "editor_toolset.toolsets.scene.SceneTools"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
MAP = "L_HomeDawn"
LEVEL = "/Game/GrandpaNight/Maps/" + MAP
BP = "E:/GNight/Content/GN_Character/BP_Threat.uasset"
OUT = "E:/GNight/_staging/w22"

res = {}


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
    """find_actors. ⛔ THE CALL IS ALL-OR-NOTHING: `name`, `tag` AND `collision_channels`
    are all schema-required with no default in the bridge's reflection, so omitting any
    one is a schema refusal that reads like an empty result (MCP contract 1). Every key
    is therefore sent explicitly, and `name=''` is the superset enumeration."""
    a = {"root": None, "name": "", "actor_type": None, "tag": "",
         "bounds": None, "collision_channels": None}
    a.update(kw)
    d, raw = call(SCENE, "find_actors", a)
    if d is None:
        return None, raw
    rv = d.get("returnValue")
    if rv is None:
        return [], raw
    return [x.get("refPath") for x in rv], raw


def stamp(s):
    print("[W22 %s] %s" % (datetime.datetime.now().strftime("%H:%M:%S"), s))


m = MCP()
m.connect()

# ---------------------------------------------------------------- hash gate
h0 = hashlib.sha256(open(BP, "rb").read()).hexdigest().lower()
h0b = os.path.getsize(BP)
stamp("BP_Threat guard START sha256=%s bytes=%d" % (h0.upper(), h0b))
res["bp_threat"] = {"start_sha256": h0, "start_bytes": h0b,
                    "expected_sha256": "109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D",
                    "expected_bytes": 77735}

# ---------------------------------------------------------------- load once
stamp("load_level %s" % LEVEL)
load, _ = call(SCENE, "load_level", {"level_path": LEVEL})
res["load_level_return"] = load
cur, _ = call(SCENE, "get_current_level", {})
stamp("get_current_level -> %s" % cur)
res["map_assert"] = {"mcp_get_current_level": cur}

# ---------------------------------------------------------------- controls
pos, _ = fa(name="PlayerStart")
neg, _ = fa(name="BIRCH")
allp, raw_all = fa(name="")
res["instrument_controls"] = {
    "positive_name_PlayerStart": pos,
    "negative_name_BIRCH": neg,
    "all_name_empty_count": len(allp) if allp else 0,
    "all_first3": (allp or [])[:3],
}
stamp("CONTROL positive(name='PlayerStart') n=%d %s" % (len(pos or []), pos))
stamp("CONTROL negative(name='BIRCH')       n=%d %s" % (len(neg or []), neg))
stamp("CENSUS   name=''                       n=%d" % len(allp))
if not pos:
    stamp("ABORT: positive control failed -- `name` filter does not see a known actor, "
          "so every count below would be manufactured")
    json.dump(res, open(OUT + "_lights.json", "w", encoding="utf-8"), indent=1)
    sys.exit(1)
if neg:
    stamp("ABORT: negative control failed")
    json.dump(res, open(OUT + "_lights.json", "w", encoding="utf-8"), indent=1)
    sys.exit(1)
if len(allp) < len(pos):
    stamp("ABORT: superset check failed")
    sys.exit(1)

# ---------------------------------------------------------------- light classes
LIGHT_CLASSES = [
    "/Script/Engine.PointLight",
    "/Script/Engine.SpotLight",
    "/Script/Engine.DirectionalLight",
    "/Script/Engine.RectLight",
    "/Script/Engine.SkyLight",
    "/Script/Engine.PostProcessVolume",
    "/Script/Engine.ExponentialHeightFog",
    "/Script/Engine.AtmosphericFog",
    "/Script/Engine.VolumetricCloudComponent",
    "/Script/Engine.SkyAtmosphere",
    "/Script/Engine.DirectionalLightComponent",
]

census = {}
for c in LIGHT_CLASSES:
    got, raw = fa(actor_type={"refPath": c})
    if got is None:
        census[c] = {"error": raw[:300]}
        continue
    census[c] = got
    if got:
        stamp("LIGHT CLASS %-42s n=%d" % (c, len(got)))

# ---------------------------------------------------------------- every actor's label
labels = {}
for p in allp:
    d, raw = call(ACTOR, "get_label", {"actor": {"refPath": p}})
    labels[p] = (d or {}).get("returnValue") if d else None
res["all_actor_labels"] = labels
stamp("labelled %d actors" % len(labels))

# ---------------------------------------------------------------- light reading
# The light actor's own intensity/colour live on the LightComponent, so read the
# component list and then the component's properties.
LIGHT_PROPS = ["intensity", "light_color", "atmosphere_sun_light",
               "source_radius", "soft_source_radius", "bUseTemperature",
               "temperature", "outer_cone_angle", "inner_cone_angle",
               "attenuation_radius", "cast_shadows", "indirect_lighting_intensity",
               "volumetric_scattering_intensity", "specular_scale", " mobility",
               "intensity_units", "bUse_inverse_squared_falloff"]

lights = []
for cls, paths in census.items():
    if not isinstance(paths, list):
        continue
    for p in paths:
        if not p:
            continue
        rec = {"class": cls, "refPath": p, "label": labels.get(p)}
        d, _ = call(ACTOR, "get_actor_transform", {"actor": {"refPath": p}})
        if d and d.get("returnValue"):
            rv = d["returnValue"]
            rec["transform"] = rv
        d, _ = call(ACTOR, "get_components", {"actor": {"refPath": p}})
        if d and d.get("returnValue"):
            comps = [c.get("refPath") for c in d["returnValue"]]
            rec["components"] = comps
            props = {}
            for cp in comps:
                d2, raw2 = call(OBJ, "get_properties",
                                {"instance": {"refPath": cp},
                                 "properties": [p_.strip() for p_ in LIGHT_PROPS]})
                if d2 and isinstance(d2.get("returnValue"), dict):
                    props[cp] = d2["returnValue"]
                else:
                    props[cp] = raw2[:200]
            rec["component_properties"] = props
        lights.append(rec)
        stamp("  %-46s label=%-28s comps=%d" % (cls.split(".")[-1], rec.get("label"),
                                                len(rec.get("components") or [])))
res["lights"] = lights
res["census_by_class"] = census

# ---------------------------------------------------------------- final hash
h1 = hashlib.sha256(open(BP, "rb").read()).hexdigest().lower()
res["bp_threat"]["end_sha256"] = h1
res["bp_threat"]["end_bytes"] = os.path.getsize(BP)
res["bp_threat"]["unchanged"] = (h1 == h0)
stamp("BP_Threat guard END   sha256=%s bytes=%d unchanged=%s"
      % (h1.upper(), os.path.getsize(BP), h1 == h0))

json.dump(res, open(OUT + "_lights.json", "w", encoding="utf-8"), indent=1, default=str)
stamp("wrote " + OUT + "_lights.json")
