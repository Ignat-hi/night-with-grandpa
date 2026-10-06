"""W8 JOB 2 step 1 -- PROBE ONLY. Decides WHICH section the cloak belongs on. Writes nothing.

WHY A PROBE BEFORE A BIND
=========================
The binder already exists and is correct -- UGNClothAuthorLibrary::BindClothAssetToSection
(GNClothCollectionAuthor.cpp:3752) performs Epic's own sequence: wrapper outered by the mesh,
added to MeshClothingAssets BEFORE the bind (ClothAssetSKMClothingAsset.cpp:36 verify()s the
lookup), BindToSkeletalMesh through a UClothingAssetBase* because the override is private, then
GetSectionClothingAsset to verify with the ENGINE'S OWN lookup, and saves only when Failures is
empty. It was never called: the prior lane's Python refused to choose a section, reporting
"every one of the 3 sections in LOD 0 carries geometry, so there is no section provably free of
the body".

That gate reads Epic's wording backwards. "Apply Clothing Asset - Select a clothing asset to
apply to the selected section" does NOT ask for a section free of the body; it asks for the
section that OCCUPIES the garment. A garment section normally carries the garment's own geometry.
So the question is not "which section is empty" but "which section IS the cloak" -- answerable by
measurement rather than by a guess.

THE DECISIVE MEASUREMENT: section i of LOD 0 carries material slot i (the C++ census prints
"[0 mat=0 ...] [1 mat=1 ...] [2 mat=2 ...]"), so the section whose slot holds the cloak's material
IS the cloak's section. GN_Cloth.uasset is a UMaterial (AGENTS.md section 4) and a byte scan
finds the string GN_Cloth 5 times inside GN_Grandpa.uasset, so the material IS referenced --
this probe establishes WHICH slot, and the section that follows from it.

Writes _staging/w8_cloth_probe.json
"""
import hashlib
import json
import os

import unreal

HERE = r"E:\GNight"
OUT = os.path.join(HERE, "_staging", "w8_cloth_probe.json")
MESH = "/Game/GN_Character/GN_Grandpa"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
BP = os.path.join(HERE, "Content", "GN_Character", "BP_Threat.uasset")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def prop(obj, *names):
    """Read a reflected property by trying the names it might actually have.

    UE Python strips the `b` prefix from boolean UPROPERTYs: the header declares `bool bPassed`
    (GNClothCollectionAuthor.h:214) and the bridge exposes it as `passed`, so asking for
    `b_passed` raises AttributeError. The first attempt at this script hard-coded `b_passed` and
    died on it -- so the plausible set is tried and a NAMED error lists what was tried.
    """
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:  # noqa: BLE001
            continue
    raise RuntimeError("none of %s could be read from %r" % (list(names), obj))


def summarise(result):
    out = []
    for s in result.get_editor_property("stages"):
        nums = {}
        n = s.get_editor_property("numbers")
        try:
            for k in n.keys():
                nums[str(k)] = float(n[k])
        except Exception as exc:  # noqa: BLE001
            nums["_unreadable"] = str(exc)
        out.append({"stage": str(prop(s, "stage", "Stage")),
                    "passed": bool(prop(s, "passed", "b_passed", "bPassed")),
                    "numbers": nums,
                    "notes": str(prop(s, "notes", "Notes"))})
    return {"b_passed": bool(prop(result, "passed", "b_passed", "bPassed")),
            "asset_path": str(prop(result, "asset_path", "assetPath")),
            "failures": str(prop(result, "failures", "Failures")),
            "stages": out}


def main():
    rep = {"mesh": MESH, "cloth": CLOTH,
           "bp_threat_sha": sha256(BP),
           "bp_threat_bytes": os.path.getsize(BP)}
    lib = unreal.GNClothAuthorLibrary

    # ---- the mesh's material slots: this is what maps slot index -> cloth ----
    # `materials` is a TArray<FSkeletalMaterial>, NOT an array of materials: each entry is a
    # struct with MaterialInterface and MaterialSlotName. The first attempt at this script
    # called get_name() on the STRUCT and got "'SkeletalMaterial' object has no attribute
    # 'get_name'" three times -- which, read naively, is indistinguishable from "no materials".
    # Both the slot's own name and its interface are recorded so either can key the decision.
    mesh = unreal.load_asset(MESH)
    rep["mesh_class"] = mesh.get_class().get_name()
    mats = mesh.get_editor_property("materials")
    slots = []
    for i, m in enumerate(mats):
        entry = {"index": i, "slot_name": None, "material": None, "path": None}
        for key in ("material_slot_name", "MaterialSlotName"):
            try:
                v = m.get_editor_property(key)
                if v is not None:
                    entry["slot_name"] = str(v)
                    break
            except Exception:  # noqa: BLE001
                continue
        iface = None
        for key in ("material_interface", "MaterialInterface"):
            try:
                iface = m.get_editor_property(key)
                break
            except Exception:  # noqa: BLE001
                continue
        if iface is not None:
            try:
                entry["material"] = iface.get_name()
            except Exception as exc:  # noqa: BLE001
                entry["material"] = "UNREADABLE: %s" % exc
            try:
                entry["path"] = iface.get_path_name()
            except Exception:  # noqa: BLE001
                entry["path"] = None
        else:
            entry["material"] = "NO_INTERFACE_ON_SLOT"
        slots.append(entry)
    rep["material_slots"] = slots
    rep["material_slot_count"] = len(slots)

    # ---- the cloth asset: is it a real, non-empty garment? ----
    cloth = unreal.load_asset(CLOTH)
    rep["cloth_class"] = cloth.get_class().get_name() if cloth else None
    rep["cloth_census"] = summarise(lib.census_cloth_asset(CLOTH))

    # ---- the section table, read from the C++ stage Numbers, never from its prose ----
    rep["binding_census"] = {}
    for sec in range(len(slots)):
        rep["binding_census"]["lod0_sec%d" % sec] = summarise(
            lib.census_cloth_binding(MESH, 0, sec))

    # ---- the DECISION, by a rule fixed before the data was read ----
    # Rule: the cloak section is the one whose material slot holds a material whose name
    # contains "GN_Cloth". If that is not exactly one slot, BIND NOTHING and say so.
    cloth_slots = [s["index"] for s in slots
                   if s["material"] and "GN_Cloth" in s["material"]]
    rep["gn_cloth_slots"] = cloth_slots
    if len(cloth_slots) == 1:
        rep["decision"] = ("BIND LOD 0 section %d -- its material slot holds %s"
                           % (cloth_slots[0], slots[cloth_slots[0]]["material"]))
    else:
        rep["decision"] = ("NO BIND -- %d material slots carry GN_Cloth (need exactly 1). "
                           "Picking without this would be a guess, and the prior lane already "
                           "showed what a guess here costs." % len(cloth_slots))

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rep, fh, indent=2)

    print("[W8CP] mesh class      : %s" % rep["mesh_class"])
    print("[W8CP] material slots  : %d" % rep["material_slot_count"])
    for s in slots:
        print("[W8CP]   slot %d -> %s" % (s["index"], s["material"]))
    print("[W8CP] cloth class     : %s" % rep["cloth_class"])
    for st in rep["cloth_census"]["stages"]:
        print("[W8CP]   cloth %-16s %s %s"
              % (st["stage"], "ok" if st["passed"] else "FAIL", st["notes"]))
    for k, c in rep["binding_census"].items():
        for st in c["stages"]:
            print("[W8CP]   %-14s %-16s %s"
                  % (k, st["stage"], st["notes"]))
    print("[W8CP] GN_Cloth slots  : %s" % cloth_slots)
    print("[W8CP] DECISION        : %s" % rep["decision"])
    print("[W8CP] BP_Threat sha   : %s" % rep["bp_threat_sha"])
    print("[W8CP] wrote %s" % OUT)


main()
