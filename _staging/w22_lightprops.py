"""W22 -- read the L_HomeDawn light properties with the EDITOR's OWN property names.

⛔ The MCP `get_properties` bridge takes C++ *display* names, not the Python snake_case
names: `light_color` fails, `LightColor` succeeds. Guessing snake_case silently returns
"the following properties could not be read", which reads exactly like a property that
does not exist. Every name below was probed and confirmed one at a time on this build.
"""
import sys, json, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, "E:/GNight/_staging/build")
from w17_mcp import MCP

OBJ = "editor_toolset.toolsets.object.ObjectTools"
m = MCP()
m.connect()

PROBES = [
    ["Intensity"], ["LightColor"], ["AttenuationRadius"], ["CastShadows"],
    ["bVisible"], ["IndirectLightingIntensity"], ["VolumetricScatteringIntensity"],
    ["SpecularScale"], ["Temperature"], ["bUseTemperature"], ["Mobility"],
    ["InnerConeAngle"], ["OuterConeAngle"], ["SourceRadius"], ["SourceLength"],
    ["bInverseAttenuationSquared"], ["IntensityUnits"], ["LightFunctionScale"],
    ["BounceLightIntensity"], ["Transmission"], ["ShadowBias"], ["ShadowSharpen"],
    ["AtmosphereSunLightIndex"], ["AtmosphereSunLight"], ["CloudShadowStrength"],
    ["bLowerHemisphereIsBlack"], ["OcclusionMaxDistance"], ["Contrast"],
    ["MinDistance"], ["MaxDistance"], ["StartDistance"], ["FogDensity"],
    ["FogHeightFalloff"], ["FogInscatteringLuminance"], ["DirectionalInscatteringColor"],
    ["FogCutoffDistance"], ["bEnableVolumetricFog"], ["VolumetricFogScatteringDistribution"],
    ["RayleighScatteringScale"], ["MieScatteringScale"], ["AerialPespectiveViewDistanceScale"],
    ["HeightFogDensity"], ["SecondFogDensity"], ["GroundOffset"], ["HeightFogFalloff"],
    ["bOverrideAutoExposureMethod"], ["AutoExposureMethod"], ["AutoExposureMinBrightness"],
    ["AutoExposureMaxBrightness"], ["AutoExposureBias"], ["AutoExposureSpeedUp"],
    ["AutoExposureSpeedDown"], ["bOverride_SourceRadius"], ["Slope"],
]

import os
base = json.load(open("E:/GNight/_staging/w22_lights.json", encoding="utf-8"))


def gp(path, names):
    r = m.call(OBJ, "get_properties",
               {"instance": {"refPath": path}, "properties": names})
    t = r["result"]["content"][0]["text"]
    try:
        d = json.loads(t)
        if isinstance(d.get("returnValue"), str):
            return json.loads(d["returnValue"])
        return d.get("returnValue") or {}
    except Exception:
        return {"_err": t[:180]}


out = {}
for L in base["lights"]:
    lab = L.get("label") or L["refPath"].split(":")[-1]
    comps = [c for c in (L.get("components") or [])]
    rec = {"class": L["class"], "label": lab, "transform": L.get("transform"),
           "components": {}}
    for c in comps:
        got = {}
        for names in PROBES:
            v = gp(c, names)
            if v and not v.get("_err"):
                got.update(v)
            elif v and v.get("_err"):
                got["_probe_failed"] = v["_err"]
                break
        rec["components"][c.split(".")[-1]] = got
    out[lab] = rec
    print("=" * 96)
    print("%-18s %s" % (L["class"].split(".")[-1], lab))
    for cn, props in rec["components"].items():
        print("  -- %s" % cn)
        for k in sorted(props):
            print("       %-32s %s" % (k, json.dumps(props[k], ensure_ascii=False)))

json.dump(out, open("E:/GNight/_staging/w22_light_props.json", "w", encoding="utf-8"),
          indent=1, ensure_ascii=False)
