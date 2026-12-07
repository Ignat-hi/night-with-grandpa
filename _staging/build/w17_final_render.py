"""W17 JOB 2/3 final: is each wall lamp LIT, and does anything clip?
Plus the JOB 2 question the brief asked me to answer: does the lamp glass cast
shadows and block its own light?

UE convention measured this session: forward = (cos yaw, sin yaw, 0), so yaw 0 = +X.
To face the N wall (+Y) use yaw 90; the S wall (-Y) yaw 270; E wall (-X) yaw 180.
"""
import sys, os, json, base64
sys.path.insert(0, r"E:\GNight\_staging\build")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from w17_mcp import MCP
SCENE = "editor_toolset.toolsets.scene.SceneTools"
ACTOR = "editor_toolset.toolsets.actor.ActorTools"
APP = "EditorToolset.EditorAppToolset"
OBJ = "editor_toolset.toolsets.object.ObjectTools"
OUT = r"E:\GNight\_staging\w17_evidence"
m = MCP(); m.connect()
def txt(r): return r["result"]["content"][0]["text"]
def rv(r): return json.loads(txt(r)).get("returnValue")
ANN = {"gridSpacing": 0, "gridExtent": 0, "gridHeight": 0,
       "maxLabelDistance": 0, "maxLabels": 0}

# ---- does the wall-lamp MESH cast shadows? read the component flags --------
box = {"min": {"x": -20000, "y": -20000, "z": -500},
       "max": {"x": 20000, "y": 20000, "z": 2000}, "isValid": True}
hits = rv(m.call(SCENE, "find_actors", {"name": "", "tag": "",
                                       "collision_channels": [], "bounds": box})) or []
L = "/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:PersistentLevel."
found = {}
for h in hits:
    nm = h["refPath"].split(":")[-1].split(".")[-1]
    if nm.startswith("PointLight_") or nm.startswith("AAA_Lamp_") or nm.startswith("PlayerStart"):
        found[nm] = h["refPath"]

shadow = {}
for nm in sorted(k for k in found if k.startswith("PointLight_")):
    comps = rv(m.call(ACTOR, "get_components", {"actor": {"refPath": found[nm]}})) or []
    def walk(o, acc):
        if isinstance(o, dict):
            if "refPath" in o: acc.append(o["refPath"])
            for v in o.values(): walk(v, acc)
        elif isinstance(o, list):
            for v in o: walk(v, acc)
        return acc
    for c in walk(comps, []):
        if "LightComponent" in c or "PointLightComponent" in c:
            for prop in ("cast_shadows", "CastShadows", "bCastShadows",
                         "intensity", "attenuation_radius"):
                try:
                    v = rv(m.call(OBJ, "get_properties",
                                  {"object": {"refPath": c}, "property_names": [prop]}))
                    shadow.setdefault(nm, {})[prop] = v
                except Exception:
                    pass
print("=== light component flags ===")
for k, v in shadow.items():
    print("  %-14s %s" % (k, json.dumps(v, default=str)[:260]))

# for the wall-lamp MESH components
meshflags = {}
for nm in sorted(k for k in found if k.startswith("AAA_Lamp_")):
    comps = rv(m.call(ACTOR, "get_components", {"actor": {"refPath": found[nm]}})) or []
    def walk2(o, acc):
        if isinstance(o, dict):
            if "refPath" in o: acc.append(o["refPath"])
            for v in o.values(): walk2(v, acc)
        elif isinstance(o, list):
            for v in o: walk2(v, acc)
        return acc
    for c in walk2(comps, []):
        if "StaticMeshComponent" in c:
            for prop in ("cast_shadow", "CastShadow", "bCastDynamicShadow",
                         "collision_trace_flag", "static_mesh"):
                try:
                    v = rv(m.call(OBJ, "get_properties",
                                  {"object": {"refPath": c}, "property_names": [prop]}))
                    meshflags.setdefault(nm, {})[prop] = v
                except Exception:
                    pass
print("\n=== wall-lamp mesh component flags ===")
for k, v in meshflags.items():
    print("  %-13s %s" % (k, json.dumps(v, default=str)[:300]))

SHOTS = [
    ("H_Nwall_lit",    (-1200.0, 1330.0, 175.0), 90.0, 0.0),    # sconce 05 + 06 lit
    ("I_Nwall_wide",   (-600.0, 1200.0, 190.0), 90.0, -4.0),
    ("J_Swall_lit",    (0.0, -1400.0, 175.0), 270.0, 0.0),      # sconce 08 + 09 lit
    ("K_Ewall_lit",    (1500.0, 400.0, 175.0), 180.0, 0.0),     # sconce 11
    ("L_plaza_bulb",   (989.95, 1500.0, 260.0), 270.0, 22.0),  # plaza lamp 01, light now at 590.4
    ("M_spawn_final",  (-2500.0, 4400.0, 124.0),
     __import__("math").degrees(__import__("math").atan2(0 - 4400, 0 + 2500)), -4.0),
]
print("\n=== captures ===")
for tag, loc, yaw, pitch in SHOTS:
    for attempt in ("warmup", "shot"):
        tf = {"location": {"x": loc[0], "y": loc[1], "z": loc[2]},
              "rotation": {"roll": 0.0, "pitch": pitch, "yaw": yaw}}
        rr = m.call(APP, "CaptureViewport",
                    {"captureTransform": tf, "annotations": ANN, "bShowUI": False})
        try:
            img = json.loads(txt(rr))["returnValue"]["image"]
            raw = base64.b64decode(img["data"])
            open(os.path.join(OUT, "J3_%s_%s.png" % (tag, attempt)), "wb").write(raw)
            print("  %-14s %-7s -> %d B" % (tag, attempt, len(raw)))
        except Exception as e:
            print("  %-14s %s FAILED %s" % (tag, attempt, e))
json.dump({"light_flags": shadow, "mesh_flags": meshflags},
          open(r"E:\GNight\_staging\w17_lightflags.json", "w"), indent=1, default=str)