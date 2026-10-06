"""W6 JOB 2 - census + binding reachability probe for CA_GN_Cloak.

Target mesh, settled by byte-scan BEFORE touching anything:
    BP_Threat.uasset   -> 'GN_Grandpa' 8 hits, 'GN_Grandpa_v43' 0 hits   (it ships GN_Grandpa)
    CA_GN_Cloak.uasset -> 'GN_Grandpa' 6 hits, 'GN_Grandpa_Skeleton' 2  (authored FOR it)
    'Clothing' = 0 in every one of them                              (nothing is bound)
So the mesh that must wear it is GN_Grandpa, the shipped one.

This script is READ-ONLY. It answers one question: is the binding reachable from Python at
all? USkeletalMesh::Clothing is an FClothingSet, and FClothingSet is a plain struct that is
routinely NOT BlueprintType - in which case JOB 2 is blocked and that is the finding.
"""
import unreal


def P(*a):
    print("[W6]", *a, flush=True)


P("=== assets ===")
for p in ("/Game/GN_Character/CA_GN_Cloak",
          "/Game/GN_Character/GN_Grandpa",
          "/Game/GN_Character/GN_Grandpa_v43",
          "/Game/GN_Character/GN_Grandpa_Skeleton",
          "/Game/GN_Character/GN_Grandpa_PhysicsAsset"):
    ok = unreal.EditorAssetLibrary.does_asset_exist(p)
    a = unreal.EditorAssetLibrary.load_asset(p) if ok else None
    P("  %-42s exists=%-5s class=%s" % (p, ok, a.get_class().get_name() if a else "-"))

P("")
P("=== CA_GN_Cloak as a cloth asset ===")
cc = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/CA_GN_Cloak")
P("  is UChaosClothAsset: %s" % isinstance(cc, unreal.ChaosClothAsset))
for k in ("physics_asset", "cloth_data", "simulation_cache"):
    try:
        v = cc.get_editor_property(k)
        P("  %-16s = %s" % (k, type(v).__name__))
    except Exception as e:
        P("  %-16s -- %s" % (k, str(e)[:70]))

P("")
P("=== SkeletalMesh: is `clothing` reachable? ===")
gm = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa")
P("  GN_Grandpa class: %s" % gm.get_class().get_name())
names = sorted(n for n in dir(gm) if not n.startswith("__"))
P("  dir() has %d entries" % len(names))
P("  clothing-ish members: %s"
  % ", ".join(n for n in names if "cloth" in n.lower()) or "(NONE)")
for k in ("clothing", "clothing_set", "materials", "skeleton", "physics_asset"):
    try:
        v = gm.get_editor_property(k)
        P("  get %-14s OK  type=%s  value=%s" % (k, type(v).__name__, str(v)[:60]))
    except Exception as e:
        P("  get %-14s --  %s" % (k, str(e)[:70]))

P("")
P("=== is there a FClothingSet / ChaosClothAsset binding type at all? ===")
for n in sorted(dir(unreal)):
    if "clothing" in n.lower() or n.lower().startswith("chaosclothasset"):
        P("  unreal.%s" % n)

P("")
P("=== SkeletalMeshComponent: does the COMPONENT carry cloth assets? ===")
comp_names = [n for n in dir(unreal.SkeletalMeshComponent) if "cloth" in n.lower()]
P("  cloth-ish members: %s" % (", ".join(comp_names) or "(NONE)"))
for k in ("cloth_asset", "cloth_assets", "clothing"):
    try:
        v = unreal.SkeletalMeshComponent.get_default_object().get_editor_property(k)
        P("  CDO get %-14s OK type=%s" % (k, type(v).__name__))
    except Exception as e:
        P("  CDO get %-14s --  %s" % (k, str(e)[:70]))

P("")
P("=== skeleton bone count (a cloth can only bind to bones that exist) ===")
sk = unreal.EditorAssetLibrary.load_asset("/Game/GN_Character/GN_Grandpa_Skeleton")
P("  skeleton class: %s" % sk.get_class().get_name())
for k in ("bone_tree", "raw_ref_bone_info", "reference_skeleton"):
    try:
        v = sk.get_editor_property(k)
        P("  skeleton %-22s type=%s len=%s" % (k, type(v).__name__,
                                              len(v) if hasattr(v, "__len__") else "-"))
    except Exception as e:
        P("  skeleton %-22s -- %s" % (k, str(e)[:60]))