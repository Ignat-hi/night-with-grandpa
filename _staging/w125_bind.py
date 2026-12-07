"""w125_bind.py -- what the three ChaosClothAssetSKMClothingAsset_N entries actually are.

w122 read `mesh_clothing_assets` = 3 wrappers on GN_Grandpa_v43 (it was 2 before the w116 reimport).
Every `bind_cloth_asset_to_section` call adds a wrapper, and nothing in this project has ever removed
one, so three is a count that grew by accident. Before calling it a defect, read what each wrapper
points at and which section/LOD it is attached to: three wrappers around the SAME asset on the SAME
section is a duplicate bind, while three wrappers on three sections is a real (if odd) authoring
choice with very different consequences.

Read-only. Writes _staging/w125_bind.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w125_bind.json"
MESH = "/Game/GN_Character/GN_Grandpa_v43"
S = {"errors": [], "wrappers": [], "sections": [], "census": {}}


def name_of(o):
    for f in ("get_name", "get_path_name"):
        try:
            return getattr(o, f)()
        except Exception:
            continue
    return None


def main():
    sm = unreal.load_asset(MESH)
    if sm is None:
        S["errors"].append("mesh load None")
        return
    try:
        wrappers = sm.get_editor_property("mesh_clothing_assets")
    except Exception as e:
        S["errors"].append("wrappers: " + str(e)[:200])
        wrappers = []
    for i, w in enumerate(wrappers):
        entry = {"i": i, "class": w.get_class().get_name(), "name": name_of(w)}
        for p in ("clothing_asset", "asset", "cloth_asset", "source_asset",
                  "lod_index", "section_index", "section", "lod",
                  "bUseClothPainting", "bImportTransferSkinWeights"):
            try:
                v = w.get_editor_property(p)
                if hasattr(v, "get_name"):
                    v = name_of(v)
                entry[p] = str(v)
            except Exception:
                pass
        # whatever properties the wrapper does expose
        try:
            props = [p for p in dir(w) if not p.startswith("_")]
            entry["dir_sample"] = [p for p in props if "asset" in p.lower()
                                   or "section" in p.lower() or "lod" in p.lower()][:20]
        except Exception:
            pass
        S["wrappers"].append(entry)
        unreal.log("[W125] wrapper %d %s" % (i, json.dumps(entry)[:400]))

    # per-section clothing data
    try:
        lods = sm.get_editor_property("lod_info")
        for li, lod in enumerate(lods[:1]):
            secs = lod.get_editor_property("sections")
            for si, sec in enumerate(secs):
                e = {"lod": li, "section": si}
                for p in ("material_index", "num_triangles", "max_bone_influences",
                          "clothing_data", "correspond_clothsing_asset_lod_index",
                          "bRecomputeTangent", "base_index", "num_vertices"):
                    try:
                        v = sec.get_editor_property(p)
                        if isinstance(v, (list, tuple)) or hasattr(v, "__len__") and not isinstance(v, str):
                            try:
                                v = "len=%d %s" % (len(v), [name_of(x) if hasattr(x, "get_name") else str(x)[:60] for x in list(v)[:4]])
                            except Exception:
                                v = str(v)[:200]
                        e[p] = str(v)[:300]
                    except Exception:
                        pass
                S["sections"].append(e)
    except Exception as e:
        S["errors"].append("sections: " + str(e)[:250])

    try:
        S["census"] = str(unreal.GNClothAuthorLibrary.census_cloth_asset(
            "/Game/GN_Character/CA_GN_Cloak"))[:2500]
    except Exception as e:
        S["errors"].append("census: " + str(e)[:200])

    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))
    unreal.log("[W125] wrote " + REPORT)


main()
