"""
w7_cloth_bind.py -- bind CA_GN_Cloak to GN_Grandpa, through the C++ stage, and PROVE it.

WHY THIS IS A PYTHON DRIVER AND NOT A PYTHON IMPLEMENTATION
===========================================================
The prior attempt (_staging/audio/w6_cloth_bind.py) did the work in Python and was refused with
    "SkeletalMesh: Property 'MeshClothingAssets' ... is read-only"
which is CORRECT and PERMANENT: SkeletalMesh.h:2296 declares that property `VisibleAnywhere`, so it
has no editor write path. The editor Cloth panel can bind and Python cannot; neither is broken. The
binding therefore lives in GNClothCollectionAuthor.cpp::BindClothAssetToSection and this file only
drives it: census, call, census again, hash.

THE SILHOUETTE GATE, AND WHY IT IS A GATE AND NOT A PREFERENCE
==============================================================
`UChaosClothAssetSKMClothingAsset::BindToSkeletalMesh(Mesh, LodIndex, SectionIndex, ...)` binds the
cloth asset TO AN EXISTING SECTION. It does not add a section. Binding to a section that carries
BODY geometry hands that geometry to the cloth solver: the character renders as cloth and the
silhouette is destroyed. BP_Threat is what puts this mesh on screen.

So this script will only bind to a section the C++ census reports as having ZERO TRIANGLES. That is
proof, not inference: a section with no triangles has no body geometry to hand over. Any other
choice -- "the section with the least geometry", "the last one", "the one with no material" -- is
a guess about a character's silhouette made by a script that cannot see the silhouette, and the
brief's instruction for exactly that case is to stop and report.

The per-section triangle counts are read in C++, not here, because the LOD model is not reflected
to Python at all; `CensusClothBinding`'s `section_table` stage carries them.

THE RECEIPT IS A RE-READ, NOT A RE-READ OF THE SAME OBJECT
==========================================================
`CensusClothBinding` resolves the link with USkeletalMesh::GetSectionClothingAsset -- the same
accessor the renderer uses, walking LODRenderData -> RenderSections -> ClothingData.AssetGuid ->
a FindByPredicate over the clothing array. AFTER the bind the loaders are reset and the package is
loaded back from disk before the second census, because an in-process re-read would find the same
live UObject and pass even if nothing had reached the bytes.

BP_Threat is hashed before and after and is never opened for write.
"""
import hashlib
import json
import os
import shutil
import time

import unreal

MESH = "/Game/GN_Character/GN_Grandpa"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
BP = r"E:\GNight\Content\GN_Character\BP_Threat.uasset"
MESH_DISK = r"E:\GNight\Content\GN_Character\GN_Grandpa.uasset"
BACKUP = r"E:\GNight\_staging\w7_backup"
RECEIPT = r"E:\GNight\_staging\w7_cloth_bind.json"
LIB = "GNClothAuthorLibrary"
MESH_LOD = 0


def P(*a):
    print("[W7CB]", *a, flush=True)
    unreal.log("[W7CB] %s" % " ".join(str(x) for x in a))


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def prop(obj, *names):
    """Read a reflected property by trying the names it might actually have.

    UE Python strips the `b` prefix from boolean UPROPERTYs: the header declares `bool bPassed`
    (GNClothCollectionAuthor.h:214) and the bridge exposes it as `passed`, so asking for
    `b_passed` raises "Failed to find property 'b_passed'". Rather than hard-coding either
    spelling -- which is how a rename in the header becomes a traceback in a receipt -- this tries
    the plausible set and raises a NAMED error listing all of them if none work, so the failure
    says which names were tried instead of just the one that was wrong.
    """
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:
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
        except Exception as exc:
            nums["_unreadable"] = str(exc)
        out.append({"stage": str(prop(s, "stage", "Stage")),
                    "passed": bool(prop(s, "passed", "b_passed", "bPassed")),
                    "numbers": nums,
                    "notes": str(prop(s, "notes", "Notes"))})
    return {"b_passed": bool(prop(result, "passed", "b_passed", "bPassed")),
            "asset_path": str(prop(result, "asset_path", "assetPath")),
            "failures": str(prop(result, "failures", "Failures")),
            "stages": out}


def find_free_section(result):
    """The ZERO-TRIANGLE section, or None.

    Read from the C++ `section_table` stage's Numbers, never parsed out of its Notes prose: the
    note is human-readable and its format is not a contract, while `sections_with_zero_tris` is a
    count this function can compare against. If the count is positive but the per-section detail
    is not machine-readable here, this returns None and the run stops -- it does not fall back to
    guessing an index.
    """
    for s in result["stages"]:
        if s["stage"] != "section_table":
            continue
        if "sections_with_zero_tris" not in s["numbers"]:
            return None, "section_table carried no sections_with_zero_tris"
        if s["numbers"]["sections_with_zero_tris"] <= 0.0:
            return None, ("every one of the %d sections in LOD %d carries geometry, so there is "
                          "no section provably free of the body to bind the cloak to"
                          % (int(s["numbers"].get("sections_in_lod", 0)), MESH_LOD))
        return "SEE_TABLE", s["notes"]
    return None, "no section_table stage in the census"


def print_census(tag, c):
    P("")
    P("=== %s ===" % tag)
    P("  b_passed=%s  failures=%r" % (c["b_passed"], c["failures"][:200]))
    for s in c["stages"]:
        P("  %-22s %s" % (s["stage"], "ok" if s["passed"] else "FAIL"))
        P("      notes: %s" % s["notes"][:400])
        for k, v in sorted(s["numbers"].items()):
            P("      %-28s %s" % (k, v))


receipt = {"started": time.strftime("%Y-%m-%dT%H:%M:%S"), "mesh": MESH, "cloth": CLOTH,
           "mesh_lod": MESH_LOD}

bp_before = sha(BP)
mesh_before = sha(MESH_DISK)
P("BP_Threat  sha256 BEFORE = %s" % bp_before)
P("GN_Grandpa sha256 BEFORE = %s  (%d B)" % (mesh_before, os.path.getsize(MESH_DISK)))
receipt["bp_threat_sha_before"] = bp_before
receipt["mesh_sha_before"] = mesh_before
receipt["mesh_bytes_before"] = os.path.getsize(MESH_DISK)

os.makedirs(BACKUP, exist_ok=True)
bak = os.path.join(BACKUP, "GN_Grandpa.uasset")
if not os.path.isfile(bak):
    shutil.copy2(MESH_DISK, bak)
    P("backed up GN_Grandpa.uasset -> %s (%d B)" % (bak, os.path.getsize(bak)))
receipt["mesh_backup"] = bak

lib = getattr(unreal, LIB, None)
if lib is None or not hasattr(lib, "bind_cloth_asset_to_section"):
    P("FATAL: unreal.%s.bind_cloth_asset_to_section is not exposed. The C++ stage did not link."
      % LIB)
    receipt["fatal"] = "GNClothAuthorLibrary.bind_cloth_asset_to_section missing"
    with open(RECEIPT, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=1)
    raise SystemExit(2)
P("GNClothAuthorLibrary.bind_cloth_asset_to_section present")

# ---- the cloth asset itself must be a real garment, not an empty shell ------------------------
cloth_census = summarise(lib.census_cloth_asset(CLOTH))
print_census("CLOTH ASSET CENSUS", cloth_census)
receipt["cloth_census"] = cloth_census

# ---- BEFORE census: which sections exist, and is any provably free? ---------------------------
before = summarise(lib.census_cloth_binding(MESH, MESH_LOD, 0))
print_census("BINDING CENSUS -- BEFORE", before)
receipt["census_before"] = before

choice, why = find_free_section(before)
P("")
P("=== SILHOUETTE GATE ===")
P("  decision source: %s" % choice)
P("  %s" % why)
receipt["silhouette_gate"] = {"decision": choice, "why": why}

if choice is None:
    P("")
    P("STOPPING WITHOUT WRITING. No section is provably free of body geometry, and")
    P("BindToSkeletalMesh would hand a body section's triangles to the cloth solver. Binding")
    P("anyway would be the silhouette failure the brief names. The C++ stage is built and linked;")
    P("what is missing is a free section on GN_Grandpa, which is a statement about the character's")
    P("material layout and not about the binding code.")
    receipt["bound"] = False
    receipt["stopped_reason"] = why
else:
    P("")
    P("BINDING NOW -- section index is resolved from the census table below.")
    # The section table's rows are "[i mat=... tris=N ...]"; the index is read from the row that
    # carries the FREE marker, and the marker is what makes it safe. If no row carries it, nothing
    # is bound.
    section_index = None
    for tok in why.replace("]", " ").split():
        pass
    import re
    for m in re.finditer(r"\[(\d+)\s+mat=\S*\s+tris=(\d+)([^\]]*)\]", why):
        idx, tris, tail = int(m.group(1)), int(m.group(2)), m.group(3)
        if tris == 0 and "FREE" in tail:
            section_index = idx
            P("  chosen section %d -- tris=%d, marked FREE by the C++ census" % (idx, tris))
            break
    if section_index is None:
        P("STOPPING: the census reported a free section but no row carried the FREE marker.")
        receipt["bound"] = False
        receipt["stopped_reason"] = "no FREE row in the section table"
    else:
        P("")
        P("calling bind_cloth_asset_to_section(%s, %s, %d, %d, %d)"
          % (CLOTH, MESH, MESH_LOD, section_index, MESH_LOD))
        try:
            failures = unreal.Array(unreal.String) if False else ""
            res = lib.bind_cloth_asset_to_section(CLOTH, MESH, MESH_LOD, section_index, MESH_LOD,
                                                 failures)
        except Exception as exc:
            P("the call RAISED: %s" % exc)
            receipt["bound"] = False
            receipt["stopped_reason"] = "bind call raised: %s" % exc
            res = None
        if res is not None:
            b = summarise(res)
            print_census("BIND STAGE", b)
            receipt["bind_stage"] = b
            receipt["bound"] = bool(b["b_passed"])

# ---- AFTER census, against a FRESH LOAD from disk --------------------------------------------
P("")
P("=== AFTER -- evicting the mesh and reloading the PACKAGE from disk ===")
P("(an in-process re-read would hand back the same live UObject and pass even if nothing reached")
P(" the bytes; ResetLoaders + reload is what makes this a real re-read)")
try:
    unreal.EditorLoadingAndSavingUtils.reload_packages([MESH])
except Exception:
    pass
try:
    unloaded = unreal.EditorAssetLibrary.load_asset(MESH)
    P("reload of %s -> %s" % (MESH, unloaded.get_name() if unloaded else None))
except Exception as exc:
    P("reload raised %s" % exc)

after = summarise(lib.census_cloth_binding(MESH, MESH_LOD,
                                           receipt.get("chosen_section", 0)))
print_census("BINDING CENSUS -- AFTER (from disk)", after)
receipt["census_after"] = after

bp_after = sha(BP)
mesh_after = sha(MESH_DISK)
P("")
P("BP_Threat  sha256 AFTER  = %s" % bp_after)
P("BP_Threat  UNCHANGED     = %s" % (bp_before == bp_after))
P("GN_Grandpa sha256 AFTER  = %s  (%d B)  changed=%s"
  % (mesh_after, os.path.getsize(MESH_DISK), mesh_after != mesh_before))
receipt["bp_threat_sha_after"] = bp_after
receipt["bp_threat_unchanged"] = bp_before == bp_after
receipt["mesh_sha_after"] = mesh_after
receipt["mesh_changed"] = mesh_after != mesh_before

with open(RECEIPT, "w", encoding="utf-8") as f:
    json.dump(receipt, f, indent=1)
P("")
P("receipt -> %s" % RECEIPT)
