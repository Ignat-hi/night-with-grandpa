"""w74_cloth_mat_fix.py -- point the cloak's render material at the game material.

MEASURED CAUSE (this session, from the asset, not inferred):
  CA_GN_Cloak carries exactly ONE material, and it is
  /Engine/EditorMaterials/Cloth/CameraLitDoubleSided -- the engine's cloth
  *editor preview* material. GNClothCollectionAuthor.cpp:1011-1015 hard-codes
  that path as DefaultClothRenderMaterialPath() because the project has no
  M_GNCloth. So the cloak renders with an editor-only, untextured material:
  that is the white sheet in the captures, and under the park's amber lamps it
  is the brown-orange mass in the playtest screenshot.

WHAT THIS DOES. Writes /Game/GN_Character/GN_Cloth (the project's own cloth
material: BaseColor T_GNCloth_BaseColor_Dark + normal + ORM, MSM_CLOTH) into the
cloth asset's material slot and saves the asset. Read back and print, so the
change is measured rather than assumed. Reversible: the original path is
recorded here and in the report.

Run with -ExecutePythonScript (synchronous; no rendering needed).
"""

import unreal
import json
import os

ASSET = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"
MATERIAL = "/Game/GN_Character/GN_Cloth.GN_Cloth"
REPORT = r"E:/GNight/_staging/w74_cloth_mat_fix.json"

S = {"notes": [], "errors": [], "before": [], "after": []}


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
        S["errors"].append("%s read: %s" % (tag, str(e)[:160]))
    return out


def main():
    ca = unreal.load_asset(ASSET)
    if ca is None:
        S["errors"].append("cloth asset did not load: " + ASSET)
        return
    S["notes"].append("cloth asset class: " + ca.get_class().get_name())
    S["before"] = dump("before", ca)

    mat = unreal.load_asset(MATERIAL)
    if mat is None:
        S["errors"].append("material did not load: " + MATERIAL)
        return
    S["notes"].append("target material: %s (%s)" % (mat.get_name(), mat.get_class().get_name()))

    # Method 1: mutate the reflected struct in place and write the array back.
    try:
        mats = ca.get_editor_property("materials")
        S["notes"].append("materials array type=%s len=%d" % (type(mats).__name__, len(mats)))
        for i in range(len(mats)):
            mats[i].set_editor_property("material_interface", mat)
        ca.set_editor_property("materials", mats)
        S["notes"].append("method 1 (in-place + write back) applied")
    except Exception as e:
        S["errors"].append("method 1: " + str(e)[:220])

    S["after"] = dump("after", ca)
    ok = any((e.get("path") or "").endswith("GN_Cloth.GN_Cloth") for e in S["after"])
    S["fixed"] = bool(ok)

    if ok:
        try:
            saved = unreal.EditorAssetLibrary.save_asset(ASSET, only_if_is_dirty=True)
            S["notes"].append("save_asset only_if_is_dirty -> %s" % saved)
            if not saved:
                saved = unreal.EditorAssetLibrary.save_asset(ASSET, only_if_is_dirty=False)
                S["notes"].append("save_asset forced -> %s" % saved)
            S["saved"] = bool(saved)
        except Exception as e:
            S["errors"].append("save: " + str(e)[:200])
        # Re-load from disk in a fresh handle to prove the save took effect,
        # not just that the in-memory object changed.
        try:
            unreal.EditorAssetLibrary.unload_asset(ASSET)
            again = unreal.load_asset(ASSET)
            S["reread"] = dump("reread", again)
            S["reread_ok"] = any((e.get("path") or "").endswith("GN_Cloth.GN_Cloth")
                                 for e in S["reread"])
        except Exception as e:
            S["errors"].append("reread: " + str(e)[:200])
    else:
        S["notes"].append("material write DID NOT take; a C++ setter is required")


try:
    main()
except Exception:
    import traceback
    S["errors"].append(traceback.format_exc()[:1200])

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))
except Exception:
    pass
unreal.log("[W74FIX] " + json.dumps(S, default=str)[:1500])
