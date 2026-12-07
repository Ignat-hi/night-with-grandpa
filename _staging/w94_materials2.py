"""W94 materials v2: dump SkeletalMaterial slot names."""
import io
import sys
import unreal

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

mesh = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa_v43")
try:
    mats = mesh.get_editor_property("materials")
    for i, m in enumerate(mats):
        attrs = [a for a in dir(m) if not a.startswith("_")]
        mat_iface = None
        for cand in ("material_interface", "material", "mat_interface"):
            if cand in attrs:
                try:
                    mat_iface = m.get_editor_property(cand)
                    break
                except Exception as exc:
                    print("cand err", cand, exc)
        print("slot %d: type=%s attrs=%s" % (i, type(m).__name__, attrs))
        if mat_iface is not None:
            print("   material:", mat_iface.get_path_name() if hasattr(mat_iface, "get_path_name") else mat_iface)
except Exception as exc:
    print("error:", exc)
