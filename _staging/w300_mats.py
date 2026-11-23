"""w300_mats.py -- READ ONLY. Which material does the cloak actually render with?

WHY. The w300 capture (_staging/w300_after_11.png) shows large PALE panels where the cloak
should be, while GN_Cloth's BaseColor is a constant at linear 0.0409 (sRGB 57), which cannot
render pale. Two candidate explanations, and they lead to different edits:

  (a) the cloak geometry renders with a DIFFERENT material -- the Chaos Cloth asset carries
      its own `materials` array (measured: it has one), and an unset slot renders engine grey;
  (b) GN_Cloth is the material and the cooked pak did not take the change.

This prints the ClothAsset's material array ELEMENT BY ELEMENT, and every asset in the
project that REFERENCES GN_Cloth, because "the slot is named GN_Cloth" and "the renderer
samples GN_Cloth" are different claims and only the second one matters.

Writes nothing, saves nothing.
"""

import json

import unreal

OUT = r"E:/GNight/_staging/w300_mats.json"
R = {"errors": [], "mesh_slots": [], "cloth": {}, "referencers": [], "children": []}

CLOTH_MAT = "/Game/GN_Character/GN_Cloth.GN_Cloth"
CLOTH_ASSET = "/Game/GN_Character/CA_GN_Cloak.CA_GN_Cloak"
MESH = "/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"


def name_of(obj):
    if obj is None:
        return None
    try:
        return obj.get_path_name()
    except Exception:
        return repr(obj)


def main():
    # ---- 1. the mesh's slots, with the interface each one points at -------------
    mesh = unreal.load_asset(MESH)
    if mesh is None:
        R["errors"].append("could not load " + MESH)
    else:
        for m in mesh.get_editor_property("materials"):
            R["mesh_slots"].append({
                "material_interface": name_of(m.get_editor_property("material_interface")),
                "slot_name": str(m.get_editor_property("material_slot_name")),
            })

    # ---- 2. the cloth asset's own materials, element by element ------------------
    cloth = unreal.load_asset(CLOTH_ASSET)
    if cloth is None:
        R["errors"].append("could not load " + CLOTH_ASSET)
    else:
        R["cloth"]["class"] = cloth.get_class().get_name()
        try:
            arr = cloth.get_editor_property("materials")
            R["cloth"]["material_count"] = len(arr)
            R["cloth"]["material_elements"] = [name_of(x) for x in arr]
        except Exception as e:
            R["cloth"]["materials_error"] = repr(e)

        # Anything else on the asset whose name hints at a material or a render setup.
        hints = {}
        for attr in dir(cloth):
            if not attr.startswith("_") and ("materi" in attr or "render" in attr or "lod" in attr):
                try:
                    v = cloth.get_editor_property(attr)
                except Exception:
                    continue
                if isinstance(v, (list, tuple)):
                    hints[attr] = "seq[%d] %s" % (len(v), [name_of(x) for x in list(v)[:6]])
                elif isinstance(v, str):
                    hints[attr] = v[:120]
        R["cloth"]["hints"] = hints

    # ---- 3. who references GN_Cloth, and who is its child ----------------------
    try:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        dep = reg.get_referencers(unreal.Name(CLOTH_MAT),
                                  unreal.AssetRegistryDependencyOptions(
                                      include_soft_package_references=True,
                                      include_hard_package_references=True,
                                      include_searchable_names=False,
                                      include_soft_management_references=True,
                                      include_hard_management_references=True))
        R["referencers"] = sorted(str(d) for d in (dep or []))
    except Exception as e:
        R["errors"].append("get_referencers raised %r" % (e,))

    # ---- 4. every material instance in the project, and its parent -------------
    try:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        f = unreal.ARFilter(class_paths=[unreal.TopLevelAssetPath("/Script/Engine", "MaterialInstanceConstant")],
                            recursive_paths=True)
        for d in reg.get_assets(f):
            a = d.get_asset()
            if a is None:
                continue
            try:
                parent = name_of(a.get_editor_property("parent"))
            except Exception:
                parent = None
            if parent and "GN_Cloth" in parent:
                R["children"].append({"path": str(d.package_name), "parent": parent})
    except Exception as e:
        R["errors"].append("instance scan raised %r" % (e,))


try:
    main()
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-3000:])

with open(OUT, "w") as fh:
    fh.write(json.dumps(R, indent=1))

print("W300MATS " + json.dumps(R, indent=1))
