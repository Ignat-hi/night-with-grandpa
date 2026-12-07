import sys
sys.path.insert(0, r"E:\GNight\_staging")
from aaa_tool import *

LOCAL = r"E:\GNight\Content\GN_Character\\"
paths = [LOCAL + n for n in ("GN_Face.uasset", "GN_Cloth.uasset", "GN_Metal.uasset")]
d = {p: report(p) for p in paths}
tags = ["MSM_DefaultLit", "MSM_Subsurface", "MSM_Unlit", "MSM_ShadingModelDefaultMaterial",
        "BLEND_Opaque", "BLEND_Masked", "BSM_Surface", "Normal", "BlendMode", "MaterialDomain",
        "ShadingModels", "GN_Face", "GN_Cloth", "GN_Metal", "Material", "Subsurface", "SubsurfaceColor",
        "OpacityMask", "None", "BaseColor", "Roughness", "Metallic", "Specular", "Emissive"]
for t in tags:
    row = []
    for p in paths:
        b, s, e, nt, strings = d[p]
        row.append("%14s nt=%-8s raw=%s" % (p.split("\\")[-1], strings.get(t, "-"), raw_count(b, t.encode())))
    print(t.ljust(18), " | ".join(row))
