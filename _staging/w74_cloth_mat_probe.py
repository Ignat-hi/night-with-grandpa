"""w74_cloth_mat_probe.py -- call the setter again (idempotent) and find the field names."""

import unreal
import json

ASSET = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"
MATERIAL = "/Game/GN_Character/GN_Cloth.GN_Cloth"
REPORT = r"E:/GNight/_staging/w74_cloth_mat_probe.json"

S = {"errors": [], "fields": {}, "stages": [], "materials": []}


def try_get(obj, names):
    out = {}
    for n in names:
        try:
            out[n] = obj.get_editor_property(n)
        except Exception as e:
            out[n] = "<no: %s>" % str(e)[:80]
    return out


def dump_mats(ca):
    out = []
    for m in ca.get_editor_property("materials"):
        try:
            mi = m.get_editor_property("material_interface")
            out.append(mi.get_path_name() if mi else None)
        except Exception as e:
            out.append("err:" + str(e)[:80])
    return out


def main():
    ca = unreal.load_asset(ASSET)
    S["materials_before"] = dump_mats(ca)

    res = unreal.GNClothAuthorLibrary.set_cloth_render_material(ASSET, MATERIAL)
    S["fields"] = try_get(res, ["bPassed", "b_passed", "Passed", "passed",
                                "Failures", "failures", "AssetPath", "asset_path",
                                "Stages", "stages"])
    stages = None
    for k in ("Stages", "stages"):
        v = S["fields"].get(k)
        if isinstance(v, (list, tuple)):
            stages = v
            break
    for st in (stages or []):
        rec = try_get(st, ["Stage", "stage", "bPassed", "b_passed", "Passed",
                           "Notes", "notes", "Numbers", "numbers"])
        rec = {k: str(v)[:400] for k, v in rec.items()}
        S["stages"].append(rec)

    S["materials_after"] = dump_mats(ca)
    try:
        unreal.EditorAssetLibrary.unload_asset(ASSET)
        again = unreal.load_asset(ASSET)
        S["materials_from_disk"] = dump_mats(again)
    except Exception as e:
        S["errors"].append(str(e)[:200])


try:
    main()
except Exception:
    import traceback
    S["errors"].append(traceback.format_exc()[:1500])

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))
except Exception:
    pass
unreal.log("[W74PROBE] " + json.dumps(S, default=str)[:2000])
