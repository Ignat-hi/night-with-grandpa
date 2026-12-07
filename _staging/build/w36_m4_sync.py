"""W36 -- M4: make GN_Grandpa_v43's INLINE reference skeleton equal GN_Grandpa_Skeleton's ref pose.

WHY THE MESH AND NOT THE SKELETON
---------------------------------
The runtime composes the bind chain from the MESH's OWN inline FReferenceSkeleton
(BoneContainer.cpp:150 `RefSkeleton = &AssetSkeletalMeshObj->GetRefSkeleton();`), and the only
thing load time copies from the USkeleton is virtual bones (SkeletalMesh.cpp:4185-4199 ->
FReferenceSkeleton::RebuildRefSkeleton, ReferenceSkeleton.cpp:484-495 copies RAW -> FINAL). So
the 2026-10-16 repair of the USkeleton ref pose could not reach the runtime, and Test 9 stayed
red byte-for-byte.

WHAT THIS CALLS
---------------
UGNClothAuthorLibrary::SyncMeshRefSkeletonToSkeleton(SkeletalMeshPath, Failures, SkeletonPath)
  -> Mesh->Modify(); Mesh->SetRefSkeleton(Skel->GetReferenceSkeleton());
     Mesh->CalculateInvRefMatrices(); MarkPackageDirty(); SavePackage(...)
It REFUSES, without saving, unless the two bone lists match 1:1 on name and parent, and unless
the source skeleton is itself all scale 1.0.

The Python signature is TWO arguments: `FString& Failures` is an out parameter, the bridge drops
it and returns a TUPLE (w8_cloth_bind.py:6-10 measured the same thing for the sibling bind call).
as_result() reads the struct back out of that tuple.

GUARDS
------
* BP_Threat.uasset is hashed BEFORE and AFTER; the run reports loudly if it changes.
* The mesh's expected SHA is asserted BEFORE the write, so a write against the wrong asset
  cannot happen silently.
* The cloth census at LOD0 section 2 is taken BEFORE and AFTER: the write must not disturb the
  inline garment binding.
* The mesh's on-disk SHA is compared before/after, which is what proves the save actually wrote
  rather than only mutating memory. Fresh-process verification is a separate, later step.

Writes _staging/w36_m4_sync.json
"""
import hashlib
import json
import os

import unreal

HERE = r"E:\GNight"
OUT = os.path.join(HERE, "_staging", "w36_m4_sync.json")

MESH = "/Game/GN_Character/GN_Grandpa_v43"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"

BP = os.path.join(HERE, "Content", "GN_Character", "BP_Threat.uasset")
MESH_FILE = os.path.join(HERE, "Content", "GN_Character", "GN_Grandpa_v43.uasset")
SKEL_FILE = os.path.join(HERE, "Content", "GN_Character", "GN_Grandpa_Skeleton.uasset")

# Measured 2026-10-16 by the orchestrator, immediately before this run (and again in
# _staging/backup/w35_pre_m4/PRE_M4.json).
MESH_SHA_EXPECTED = "6F4F4982E498D2B10CC79F430456790579947D652BB8CB1E5BBDF4CA89BD5442"
BP_SHA_EXPECTED = "109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D"

SECTION = 2


def log(m):
    print("[W36M4] %s" % m)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def prop(obj, *names):
    for n in names:
        try:
            return obj.get_editor_property(n)
        except Exception:  # noqa: BLE001
            continue
    raise RuntimeError("none of %s could be read from %r" % (list(names), obj))


def as_result(value):
    """Normalise what the bridge hands back to a struct with get_editor_property.

    SyncMeshRefSkeletonToSkeleton declares `FString& Failures` as an out parameter, so the bridge
    drops it from the call and hands back a TUPLE holding the FGNClothAuthorResult. Feeding that
    tuple straight to summarise() raises "'tuple' object has no attribute
    'get_editor_property'" -- and it raises AFTER the C++ has already run, which is the exact
    failure that made an earlier bind run look like it had done nothing (measured, documented at
    w8_cloth_bind.py:63-82).
    """
    if hasattr(value, "get_editor_property"):
        return value
    if isinstance(value, (tuple, list)):
        for item in value:
            if hasattr(item, "get_editor_property"):
                return item
    raise RuntimeError(
        "call returned %r, which is neither a struct nor a tuple holding one" % (value,))


def summarise(value):
    result = as_result(value)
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


def binding_line(c):
    for st in c["stages"]:
        if st["stage"] == "binding":
            return st["notes"], st["numbers"]
    return "?", {}


def main():
    rec = {
        "mesh": MESH, "skeleton": SKEL, "cloth": CLOTH, "section": SECTION,
        "mesh_sha_expected": MESH_SHA_EXPECTED,
        "bp_sha_expected": BP_SHA_EXPECTED,
    }
    lib = unreal.GNClothAuthorLibrary

    # ---- 0. INSTRUMENTS + the guard. Prove the instrument on the expected-positive control
    #         first: if the mesh is not the asset this run means to write, stop before writing.
    rec["bp_sha_before"] = sha256(BP)
    rec["mesh_sha_before"] = sha256(MESH_FILE)
    rec["mesh_bytes_before"] = os.path.getsize(MESH_FILE)
    rec["skel_sha_before"] = sha256(SKEL_FILE)
    log("BEFORE mesh sha=%s bytes=%d" % (rec["mesh_sha_before"], rec["mesh_bytes_before"]))
    log("BEFORE skel sha=%s" % rec["skel_sha_before"])
    log("BEFORE bp   sha=%s" % rec["bp_sha_before"])

    if rec["mesh_sha_before"] != MESH_SHA_EXPECTED:
        rec["aborted"] = ("mesh SHA %s != expected %s -- refusing to write the wrong asset"
                          % (rec["mesh_sha_before"], MESH_SHA_EXPECTED))
        log("ABORT: " + rec["aborted"])
        _write(rec)
        return
    if rec["bp_sha_before"] != BP_SHA_EXPECTED:
        rec["aborted"] = ("BP_Threat SHA %s != expected %s -- the protected asset is not in the "
                          "state this run was planned against"
                          % (rec["bp_sha_before"], BP_SHA_EXPECTED))
        log("ABORT: " + rec["aborted"])
        _write(rec)
        return

    # ---- 1. BEFORE: the cloth binding, so "the write did not disturb the garment" is measured
    #         on both sides rather than assumed.
    c = summarise(lib.census_cloth_binding(MESH, 0, SECTION))
    rec["census_before"] = c
    note, nums = binding_line(c)
    log("BEFORE lod0_sec%d  %s  %s" % (SECTION, note, nums))

    # ---- 2. THE CALL. Two args: Failures is an out param the bridge drops.
    try:
        raw = lib.sync_mesh_ref_skeleton_to_skeleton(MESH, SKEL)
        rec["m4_shape"] = type(raw).__name__
        rec["m4"] = summarise(raw)
        for st in rec["m4"]["stages"]:
            log("M4 %-16s %-4s %s" % (st["stage"], "ok" if st["passed"] else "FAIL",
                                      st["numbers"]))
            if st["notes"]:
                log("M4 note %-16s %s" % (st["stage"], st["notes"]))
        log("M4 b_passed=%s failures=%r" % (rec["m4"]["b_passed"], rec["m4"]["failures"][:800]))
    except Exception as exc:  # noqa: BLE001
        rec["m4"] = {"raised": str(exc)}
        log("THE M4 CALL RAISED: %s" % exc)
        _write(rec)
        return

    # ---- 3. The disk is the only place a save is real. If the file did not change, the C++
    #         refused (by design) or the save failed -- either way, say so.
    rec["mesh_sha_after"] = sha256(MESH_FILE)
    rec["mesh_bytes_after"] = os.path.getsize(MESH_FILE)
    rec["bp_sha_after"] = sha256(BP)
    rec["mesh_rewritten"] = (rec["mesh_sha_after"] != rec["mesh_sha_before"])
    rec["bp_unchanged"] = (rec["bp_sha_after"] == BP_SHA_EXPECTED)
    log("AFTER  mesh sha=%s bytes=%d  rewritten=%s"
        % (rec["mesh_sha_after"], rec["mesh_bytes_after"], rec["mesh_rewritten"]))
    log("AFTER  bp   sha=%s  unchanged=%s" % (rec["bp_sha_after"], rec["bp_unchanged"]))

    # ---- 4. AFTER: the garment must still resolve to the same wrapper/asset.
    c = summarise(lib.census_cloth_binding(MESH, 0, SECTION))
    rec["census_after"] = c
    note, nums = binding_line(c)
    log("AFTER  lod0_sec%d  %s  %s" % (SECTION, note, nums))

    # ---- 5. VERDICT. Every clause has to hold, and each is a different failure mode.
    # Read the `after` stage BY NAME, not by position: `stages[-1]` is `save`, whose Numbers are
    # {'saved','file_bytes'} and carry no scale key at all. A position-based read returned -1 there
    # and reported after_stage_all_scale_one=False on a run whose `after` stage said 0.0 -- a
    # derived flag that contradicted its own raw evidence.
    after = next((st for st in rec["m4"].get("stages", []) if st["stage"] == "after"), None)
    verdict = {
        "m4_reported_pass": bool(rec["m4"].get("b_passed")),
        "after_stage_all_scale_one": bool(
            after and after["numbers"].get("bones_with_scale_not_one") == 0.0),
        "mesh_rewritten_on_disk": bool(rec["mesh_rewritten"]),
        "bp_untouched": bool(rec["bp_unchanged"]),
        "cloth_still_bound": (nums.get("section_resolves", 0.0) == 1.0
                              and nums.get("has_active_clothing", 0.0) == 1.0),
    }
    rec["verdict"] = verdict
    rec["ok"] = all(verdict.values())
    log("VERDICT ok=%s %s" % (rec["ok"], verdict))
    _write(rec)


def _write(rec):
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2, ensure_ascii=False)
    log("wrote %s" % OUT)


main()
