"""w160: census the cloth asset and its binding, using the module's own reporters.

Before a new sim sheet is worth building, one fact has to be settled: the bound cloth asset
is NOT what is drawn. The parametric proxy it simulates is a CLOSED tube (x +/-46.8 cm, no
hood, z 3.2..144) while the cape on screen is open at the front and carries a hood to
189.6 cm. So either the cloth has no render mesh (the SKM then draws its own section), or
the wrapper's Asset pointer is dead, or the section's clothing data is wrong.

UGNClothAuthorLibrary::CensusClothAsset / CensusClothBinding exist to report exactly this,
with numbers rather than adjectives, so this calls them instead of inferring from pixels.

Also dumps the raw state next to them -- the SKM's clothing asset array, each wrapper's
Asset pointer, the section count and the section materials -- because a census that agrees
with a broken binding is not evidence.

Writes _staging/w160_census.json
"""
import json

import unreal

OUT = r"E:\GNight\_staging\w160_census.json"
SKM = "/Game/GN_Character/GN_Grandpa_v43"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"

result = {"skm_path": SKM, "cloth_path": CLOTH}


def dump(res):
    """FGNClothAuthorResult -> plain dict, tolerant of a missing field."""
    out = {}
    try:
        out["passed"] = bool(res.get_editor_property("bPassed"))
    except Exception as exc:
        out["passed"] = "ERR %s" % exc
    try:
        out["asset_path"] = str(res.get_editor_property("assetPath"))
    except Exception as exc:
        out["asset_path"] = "ERR %s" % exc
    stages = []
    try:
        for st in res.get_editor_property("stages"):
            entry = {"stage": str(st.get_editor_property("stage")),
                     "passed": bool(st.get_editor_property("bPassed")),
                     "notes": str(st.get_editor_property("notes"))}
            nums = {}
            try:
                for k, v in st.get_editor_property("numbers").items():
                    nums[str(k)] = float(v)
            except Exception as exc:
                nums["_err"] = str(exc)
            entry["numbers"] = nums
            stages.append(entry)
    except Exception as exc:
        stages.append({"error": str(exc)})
    out["stages"] = stages
    return out


lib = unreal.GNClothAuthorLibrary

try:
    result["census_asset"] = dump(lib.census_cloth_asset(CLOTH))
except Exception as exc:
    result["census_asset"] = {"exception": str(exc)}
    unreal.log_error("w160 census_cloth_asset threw: %s" % exc)

for lod in (0,):
    try:
        result["census_binding_lod%d" % lod] = dump(lib.census_cloth_binding(SKM, lod, 2))
    except Exception as exc:
        result["census_binding_lod%d" % lod] = {"exception": str(exc)}
        unreal.log_error("w160 census_cloth_binding threw: %s" % exc)

# ---- raw state beside the census
sk = unreal.load_asset(SKM)
cloth = unreal.load_asset(CLOTH)
raw = {}
if sk:
    try:
        raw["num_lods"] = int(sk.get_editor_property("num_lods"))
    except Exception as exc:
        raw["num_lods"] = "ERR %s" % exc
    for lod in (0,):
        try:
            raw["num_sections_lod%d" % lod] = int(
                sk.get_editor_property("lod_info")[lod].get_editor_property("sections").__len__())
        except Exception as exc:
            raw["num_sections_lod%d" % lod] = "ERR %s" % exc
    try:
        wrappers = sk.get_editor_property("mesh_clothing_assets")
        raw["num_clothing_wrappers"] = len(wrappers)
        raw["wrappers"] = []
        for w in wrappers:
            wd = {"class": w.get_class().get_name() if w else None}
            try:
                a = w.get_editor_property("asset")
                wd["asset"] = a.get_path_name() if a else None
            except Exception as exc:
                wd["asset"] = "ERR %s" % exc
            try:
                wd["section"] = int(w.get_editor_property("section_index"))
            except Exception as exc:
                wd["section"] = "ERR %s" % exc
            try:
                wd["lod"] = int(w.get_editor_property("lod_index"))
            except Exception as exc:
                wd["lod"] = "ERR %s" % exc
            raw["wrappers"].append(wd)
    except Exception as exc:
        raw["num_clothing_wrappers"] = "ERR %s" % exc
    try:
        mats = []
        for i in range(3):
            m = sk.get_material(i)
            mats.append(m.get_path_name() if m else None)
        raw["materials"] = mats
    except Exception as exc:
        raw["materials"] = "ERR %s" % exc
if cloth:
    try:
        colls = cloth.get_editor_property("cloth_collections")
        raw["cloth_num_collections"] = len(colls)
        cl = []
        for c in colls:
            entry = {}
            try:
                entry["lds"] = len(c.get_lod_data())
            except Exception as exc:
                entry["lds"] = "ERR %s" % exc
            cl.append(entry)
        raw["cloth_collections"] = cl
    except Exception as exc:
        raw["cloth_collections"] = "ERR %s" % exc
    try:
        raw["cloth_materials"] = [m.get_path_name() if m else None
                                  for m in cloth.get_editor_property("materials")]
    except Exception as exc:
        raw["cloth_materials"] = "ERR %s" % exc

result["raw"] = raw

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(result, fh, indent=2)

unreal.log("w160 WROTE %s" % OUT)
for key in ("census_asset", "census_binding_lod0"):
    c = result.get(key) or {}
    unreal.log("w160 %s passed=%s stages=%d" % (key, c.get("passed"), len(c.get("stages", []))))
    for st in c.get("stages", []):
        unreal.log("w160   %-12s %-5s %s %s" % (st.get("stage"), st.get("passed"),
                                                st.get("numbers"), st.get("notes", "")))
unreal.log("w160 raw=%s" % json.dumps(raw)[:1500])
