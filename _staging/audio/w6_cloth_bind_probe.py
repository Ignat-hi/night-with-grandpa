"""W6 JOB 2 - last attempt at the binding, plus the validity question that matters either way.

Two questions:
  A. Can FClothingSet.ClothingAssets be written from Python at all? `get_editor_property("clothing")`
     already failed, but dir() exposes `mesh_clothing_assets` - if that is a reflected PROPERTY
     rather than a function, it may be settable.
  B. Are the cloak's bones actually present in GN_Grandpa's skeleton? The skeleton has 25 bones
     and the cloth was authored against 12. If they do not line up then no binding would render,
     and that is worth knowing before anyone tries.

READ-ONLY. Nothing is written in this script.
"""
import unreal


def P(*a):
    print("[W6]", *a, flush=True)


gm = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa")
cc = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/CA_GN_Cloak")

P("=== A. mesh_clothing_assets: function or property? ===")
for n in ("mesh_clothing_assets", "is_section_using_cloth"):
    o = getattr(gm, n, None)
    P("  %-26s callable=%s" % (n, callable(o)))
    try:
        v = gm.get_editor_property(n)
        P("     get_editor_property OK  type=%s value=%s" % (type(v).__name__, str(v)[:80]))
    except Exception as e:
        P("     get_editor_property --  %s" % str(e)[:80])

P("")
P("=== A2. can we construct the element struct? ===")
try:
    el = unreal.ChaosClothAssetSKMClothingAsset()
    P("  ChaosClothAssetSKMClothingAsset() OK  dir=%s"
      % ", ".join(n for n in dir(el) if not n.startswith("_")))
    for k in ("chaos_cloth_asset", "skeletal_mesh", "cloth_asset"):
        try:
            P("     set %-18s ->" % k, el.set_editor_property(k, cc))
        except Exception as e:
            P("     set %-18s -- %s" % (k, str(e)[:70]))
except Exception as e:
    P("  construct FAILED: %s" % str(e)[:100])

P("")
P("=== A3. every reflected name on SkeletalMesh containing cloth ===")
for n in sorted(dir(unreal.SkeletalMesh)):
    if "cloth" in n.lower():
        P("  unreal.SkeletalMesh.%s" % n)

P("")
P("=== B. skeleton bones vs the cloth's bones ===")
sk = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa_Skeleton")
tree = sk.get_editor_property("bone_tree")
P("  skeleton bone_tree entries: %d" % len(tree))
names = []
for i, b in enumerate(tree):
    bn = None
    for attr in ("name", "bone_name"):
        try:
            bn = b.get_editor_property(attr)
            break
        except Exception:
            continue
    names.append(str(bn))
P("  bones: %s" % ", ".join(names))

# the cloth asset's own bone references
P("")
P("  cloth asset bone-ish properties:")
for k in ("cloth_bones", "physics_asset", "usable_bones", "collision_data",
          "vertex_position_offsets", "rest_positions"):
    try:
        v = cc.get_editor_property(k)
        P("     %-26s OK len=%s" % (k, len(v) if hasattr(v, "__len__") else "-"))
        if hasattr(v, "__len__") and 0 < len(v) <= 30:
            P("        %s" % ", ".join(str(x)[:24] for x in v))
    except Exception as e:
        P("     %-26s -- %s" % (k, str(e)[:64]))

P("")
P("=== B2. physics asset bones (the cloth follows the physics asset) ===")
pa = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa_PhysicsAsset")
for k in ("skeleton_aware_bones", "bones", "body_setup"):
    try:
        v = pa.get_editor_property(k)
        P("  %-22s OK len=%s" % (k, len(v) if hasattr(v, "__len__") else "-"))
    except Exception as e:
        P("  %-22s -- %s" % (k, str(e)[:64]))