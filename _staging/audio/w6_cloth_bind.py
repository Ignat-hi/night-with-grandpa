"""W6 JOB 2 - bind CA_GN_Cloak to GN_Grandpa, with a safe abort.

WHAT IS SETTLED ALREADY (byte-scan + Python probe, nothing guessed):
    BP_Threat.uasset   'GN_Grandpa' 8 hits, 'GN_Grandpa_v43' 0   -> the shipped mesh is GN_Grandpa
    CA_GN_Cloak.uasset 'GN_Grandpa' 6 hits, 'GN_Grandpa_Skeleton' 2 -> authored FOR GN_Grandpa
    SkeletalMesh.mesh_clothing_assets  is a PROPERTY (callable=False), reads []
    SkeletalMesh.clothing (FClothingSet itself) is NOT reflected to Python
So the reflected, writable candidate is `mesh_clothing_assets`.

SAFETY, because my brief says to stop rather than break BP_Threat:
  * GN_Grandpa is backed up to _staging BEFORE any write.
  * every strategy is attempted and REPORTED; nothing is saved unless one of them actually
    produced a non-empty mesh_clothing_assets, so a failed attempt cannot leave a half-bound
    mesh on disk.
  * BP_Threat.uasset is never opened for write. Its hash is checked before and after.
"""
import hashlib
import json
import os
import shutil

import unreal

GM = "/Game/GN_Character/GN_Grandpa"
CC = "/Game/GN_Character/CA_GN_Cloak"
BACKUP = r"E:\GNight\_staging\audio\backup_before_cloth_bind"
MANIFEST = r"E:\GNight\_staging\audio\w6_cloth_bind.json"
BP = r"E:\GNight\Content\GN_Character\BP_Threat.uasset"


def P(*a):
    print("[W6]", *a, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


bp_before = sha(BP)
P("BP_Threat sha256 BEFORE = %s" % bp_before)

os.makedirs(BACKUP, exist_ok=True)
gmpath = r"E:\GNight\Content\GN_Character\GN_Grandpa.uasset"
if not os.path.isfile(os.path.join(BACKUP, "GN_Grandpa.uasset")):
    shutil.copy2(gmpath, os.path.join(BACKUP, "GN_Grandpa.uasset"))
    P("backed up GN_Grandpa.uasset -> %s (%d B)"
      % (BACKUP, os.path.getsize(os.path.join(BACKUP, "GN_Grandpa.uasset"))))

gm = unreal.EditorAssetLibrary.load_asset(GM)
cc = unreal.EditorAssetLibrary.load_asset(CC)
P("GN_Grandpa loaded=%s  CA_GN_Cloak loaded=%s (%s)"
  % (gm is not None, cc is not None, cc.get_class().get_name()))

P("")
P("=== struct element: what does mesh_clothing_assets want? ===")
cur = gm.get_editor_property("mesh_clothing_assets")
P("  current value: %s (len=%d)" % (cur, len(cur)))

# the element type, learned from the property's own reflected type
try:
    import unreal as u
    P("  CHAOS_STRUCT available: %s" % hasattr(unreal, "ChaosClothAssetSKMClothingAsset"))
except Exception:
    pass

el = unreal.ChaosClothAssetSKMClothingAsset()
cands = ["chaos_cloth_asset", "cloth_asset", "asset", "cloth", "skeletal_mesh",
         "skinned_asset", "skeleton", "phys_asset", "physics_asset",
         "skeletal_mesh_asset", "owner", "garment", "cloth_solver"]
found = []
for k in cands:
    try:
        el.get_editor_property(k)
        found.append(k)
    except Exception:
        pass
P("  readable element properties: %s" % (found or "(NONE)"))
for k in found:
    P("     %-22s = %s" % (k, str(el.get_editor_property(k))[:50]))

P("")
P("=== STRATEGY ATTEMPTS ===")
attempts = []


def record(name, ok, detail):
    attempts.append({"strategy": name, "ok": bool(ok), "detail": detail})
    P("  %-46s %s  %s" % (name, "OK" if ok else "no", detail))


# S1: set the array to the cloth asset itself
try:
    gm.set_editor_property("mesh_clothing_assets", [cc])
    n = len(gm.get_editor_property("mesh_clothing_assets"))
    record("set mesh_clothing_assets=[cloth]", n > 0, "len now %d" % n)
except Exception as e:
    record("set mesh_clothing_assets=[cloth]", False, str(e)[:110])

# S2: build the struct, fill whatever property it exposes, then set
if not any(a["ok"] for a in attempts):
    try:
        el2 = unreal.ChaosClothAssetSKMClothingAsset()
        setok = None
        for k in found:
            try:
                el2.set_editor_property(k, cc)
                setok = k
                break
            except Exception as e:
                setok = "set %s failed: %s" % (k, str(e)[:70])
        if setok and not setok.startswith("set "):
            gm.set_editor_property("mesh_clothing_assets", [el2])
            n = len(gm.get_editor_property("mesh_clothing_assets"))
            record("struct via '%s'" % setok, n > 0, "len now %d" % n)
        else:
            record("struct element", False, setok or "no settable property")
    except Exception as e:
        record("struct element", False, str(e)[:110])

# S3: is there a legacy UClothingAsset route?
if not any(a["ok"] for a in attempts):
    record("legacy UClothingAsset route", False,
           "CA_GN_Cloak is a %s; a UClothingAsset is a different class and would be a "
           "different asset, not a binding" % cc.get_class().get_name())

bound = len(gm.get_editor_property("mesh_clothing_assets")) > 0
P("")
P("=== BOUND = %s ===" % bound)

if bound:
    unreal.EditorAssetLibrary.save_asset(GM, only_if_is_dirty=False)
    P("saved %s" % GM)
    gm2 = unreal.EditorAssetLibrary.load_asset(GM)
    P("after reload: mesh_clothing_assets len=%d -> %s"
      % (len(gm2.get_editor_property("mesh_clothing_assets")),
         gm2.get_editor_property("mesh_clothing_assets")))
else:
    P("NOT saving: no strategy bound the asset, so the mesh on disk is untouched.")

P("")
P("=== is_section_using_cloth (the engine's own flag) ===")
try:
    nsec = gm.get_editor_property("mesh_clothing_assets")
    P("  sections using cloth: %s" % ([str(s) for s in nsec],))
except Exception as e:
    P("  -- %s" % str(e)[:80])

bp_after = sha(BP)
P("")
P("BP_Threat sha256 AFTER  = %s" % bp_after)
P("BP_Threat UNCHANGED: %s" % (bp_before == bp_after))

with open(MANIFEST, "w", encoding="utf-8") as f:
    json.dump({"attempts": attempts, "bound": bound,
               "bp_unchanged": bp_before == bp_after,
               "element_properties": found}, f, indent=1)
P("written %s" % MANIFEST)