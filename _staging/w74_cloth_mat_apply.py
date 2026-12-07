"""w74_cloth_mat_apply.py -- call the new C++ setter on the shipped cloak asset.

Measured before this run (_staging/w74_cloth_mat_fix.json): the asset carries exactly one
material, /Engine/EditorMaterials/Cloth/CameraLitDoubleSided -- the engine's cloth EDITOR
preview material -- because GNClothCollectionAuthor.cpp:DefaultClothRenderMaterialPath()
chose it. The project's own GN_Cloth material (T_GNCloth_BaseColor_Dark + normal + ORM on
MSM_CLOTH) existed the whole time and is already the skeletal mesh's cloth slot.

The Python write of the reflected `materials` array is a silent no-op, so the fix runs
through C++ (UGNClothAuthorLibrary::SetClothRenderMaterial), which writes the render
pattern path and calls Build from an owned copy of the collections.
"""

import unreal
import json

ASSET = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"
MATERIAL = "/Game/GN_Character/GN_Cloth.GN_Cloth"
REPORT = r"E:/GNight/_staging/w74_cloth_mat_apply.json"

S = {"notes": [], "errors": [], "stages": [], "before": [], "after": [], "from_disk": []}


def dump(tag, ca):
    out = []
    try:
        for m in ca.get_editor_property("materials"):
            try:
                mi = m.get_editor_property("material_interface")
                out.append({"name": mi.get_name() if mi else None,
                            "path": mi.get_path_name() if mi else None})
            except Exception as e:
                out.append({"error": str(e)[:120]})
    except Exception as e:
        S["errors"].append("%s: %s" % (tag, str(e)[:160]))
    return out


def main():
    ca = unreal.load_asset(ASSET)
    if ca is None:
        S["errors"].append("asset did not load: " + ASSET)
        return
    S["before"] = dump("before", ca)

    res = unreal.GNClothAuthorLibrary.set_cloth_render_material(ASSET, MATERIAL)
    S["passed"] = bool(res.get_editor_property("b_passed"))
    S["failures"] = res.get_editor_property("failures")
    for st in res.get_editor_property("stages"):
        rec = {"stage": st.get_editor_property("stage"),
               "passed": bool(st.get_editor_property("b_passed")),
               "notes": st.get_editor_property("notes")}
        nums = {}
        try:
            for k, v in st.get_editor_property("numbers").items():
                nums[k] = v
        except Exception:
            pass
        rec["numbers"] = nums
        S["stages"].append(rec)

    S["after"] = dump("after", ca)

    # A fresh handle, to see what the SAVED file now says rather than the object we poked.
    try:
        unreal.EditorAssetLibrary.unload_asset(ASSET)
        again = unreal.load_asset(ASSET)
        S["from_disk"] = dump("from_disk", again)
    except Exception as e:
        S["errors"].append("reload: " + str(e)[:200])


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
unreal.log("[W74APPLY] " + json.dumps(S, default=str)[:1800])
