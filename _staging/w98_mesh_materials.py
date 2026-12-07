"""w98_mesh_materials.py -- what materials/sections/clothing does the shipped Grandpa carry?

WHY: the PIE frames show the body as tan/bronze tapered strips and the cloak as a
BRIGHT WHITE tattered sheet. GN_Cloth is authored as a dark fabric material
(Content/GN_Character/GN_Cloth.uasset is a UMaterial). A white sheet therefore means
either the wrong material is assigned to the cloth section, or no material is
assigned at all and the default is used. Both are visible in one read of the asset.
"""

import unreal
import json

OUT = r"E:/GNight/_staging/w98_mesh_materials.json"
R = {}


def log(m):
    unreal.log("[W98MAT] " + str(m))


def nm(o):
    try:
        return o.get_path_name() if o else None
    except Exception:
        return None


MESHES = {
    "v43": "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43",
    "old": "/Game/GN_Character/GN_Grandpa.GN_Grandpa",
}

for tag, path in MESHES.items():
    skm = unreal.load_asset(path)
    d = {"materials": [], "clothing": [], "errors": []}
    try:
        for i, m in enumerate(skm.get_editor_property("materials")):
            d["materials"].append({
                "slot": i,
                "imported_name": str(m.get_editor_property("imported_material_slot_name")),
                "material": nm(m.get_editor_property("material_interface")),
            })
    except Exception as e:
        d["errors"].append("materials: " + str(e)[:160])
    for prop in ("mesh_clothing_assets", "clothing_assets"):
        try:
            v = skm.get_editor_property(prop)
            d["clothing"] = [nm(x) for x in v]
            d["clothing_prop"] = prop
            break
        except Exception as e:
            d["errors"].append(prop + ": " + str(e)[:100])
    try:
        d["lods"] = skm.get_editor_property("lod_settings").__len__()
    except Exception:
        pass
    R[tag] = d
    log("%s materials=%s" % (tag, json.dumps(d["materials"])))
    log("%s clothing=%s" % (tag, d.get("clothing")))

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(R, f, indent=1)
log("wrote " + OUT)
