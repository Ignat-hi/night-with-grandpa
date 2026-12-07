"""W94 materials: read current GN_Grandpa_v43 mesh material slots + skeleton path."""
import io
import json
import sys

import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

OUT = r"E:\GNight\_staging\w94_materials.json"

mesh = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa_v43")
print("mesh loaded:", mesh is not None)
if mesh:
    try:
        mats = mesh.get_editor_property("materials")
        print("materials count:", len(mats) if mats else 0)
        for i, m in enumerate(mats):
            print("slot %d: %s" % (i, m.get_name()))
    except Exception as exc:
        print("materials error:", exc)
    try:
        print("physics asset:", mesh.get_editor_property("physics_asset"))
    except Exception as exc:
        print("physics_asset attr error:", exc)
    try:
        print("skeleton:", mesh.get_editor_property("skeleton"))
    except Exception as exc:
        print("skeleton attr error:", exc)
    try:
        print("bone count (LOD0):", mesh.get_num_lods())
    except Exception:
        pass
    try:
        b = mesh.get_bounds()
        print("bounds half=[%.2f, %.2f, %.2f] sphere=%.2f" % (
            b.box_extent.x, b.box_extent.y, b.box_extent.z, b.sphere_radius))
    except Exception as exc:
        print("bounds err:", exc)
    data = {"materials": [m.get_path_name() for m in mesh.get_editor_property("materials")],
            "physics_asset": str(mesh.get_editor_property("physics_asset")),
            "skeleton": str(mesh.get_editor_property("skeleton"))}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    print("wrote", OUT)
