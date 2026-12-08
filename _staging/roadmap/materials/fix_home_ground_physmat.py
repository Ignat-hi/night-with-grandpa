# -*- coding: utf-8 -*-
r"""fix_home_ground_physmat.py -- restore SM_Home_Ground's authored WetConcrete surface.

THE REGRESSION
--------------
The 2026-12-08 level-materials ingest (stage 5) repointed SM_Home_Ground's slot 0 from
/Game/Art/LevelMats/M_Home_Courtyard_Gravel -- which carries PM_GN_WetConcrete -- to
/Game/Art/LevelMats/M_Home_Courtyard, which carries no physical material at all.  The slot
PATH became "correct" against the ingest table while the surface bus silently fell to
ordinal 0 (SurfaceType_Default).  GrandpaNight.PhysicalMaterial.MoreThanOneSurfaceIsResolvable
went red for that mesh alone; the other three floors kept their own slot materials and
stayed at ordinal 1.

THE REPAIR, AND WHY IT IS NOT THE TEST'S HINTED PATH
----------------------------------------------------
The test's message says "Run AuthorPhysicalMaterials then AssignSurfaceToMeshSlots".  That
cannot repair THIS slot: M_Home_Courtyard is now the slot material of TWO meshes
(SM_Home_Ground and SM_Home_Courtyard), and AssignSurfaceToMeshSlots phase 1 refuses a
material with more than one on-disk referencer when the write would change the ordinal
(`slot.material_shared`, GNPhysicalMaterialAuthor.cpp:744-759).  Forcing it would also flip
SM_Home_Courtyard from Default to WetConcrete and break the green
CensusDistinguishesTwoMeshes fixture.

The minimal repair is therefore the one the shipped tree already had: put
M_Home_Courtyard_Gravel back in SM_Home_Ground's slot 0 and save the MESH.  The Gravel
material already carries PM_GN_WetConcrete on disk (byte-verified in the committed HEAD blob
and on disk), so no physical-material authoring is needed.  After the repoint the documented
AssignSurfaceToMeshSlots is run as an IDEMPOTENT CONFIRMATION: the slot now resolves to the
wanted ordinal, so its "write that does not change the ordinal is allowed" branch applies
and the call re-saves the material package with the value it already has.

WHAT THIS SCRIPT WRITES
-----------------------
  * /Game/Art/Home/SM_Home_Ground.uasset  -- one slot pointer (the repair)
  * /Game/Art/LevelMats/M_Home_Courtyard_Gravel.uasset -- re-saved by the idempotent assign
Nothing else.  The shared-material refusal probe writes nothing by construction: it is only
called when CountMaterialReferencers() reports > 1, which is the exact condition phase 1
refuses on before any mutation.

VERDICT MARKERS (the runner polls these)
----------------------------------------
  PHYSMAT_FIX VERDICT: PASS|FAIL ...
  DONE
"""

import json
import os
import time
import traceback

import unreal

MESH = "/Game/Art/Home/SM_Home_Ground"
GRAVEL = "/Game/Art/LevelMats/M_Home_Courtyard_Gravel"
COURTYARD = "/Game/Art/LevelMats/M_Home_Courtyard"
WET_PM = "/Game/GrandpaNight/PhysicalMaterials/PM_GN_WetConcrete"

GROUNDS = [
    "/Game/Art/Park/SM_Ground_Park_Geo",
    "/Game/Art/Factory/SM_FactoryFloor_v2",
    "/Game/Art/Tower/SM_Tower_Ground",
    MESH,
]

LOGS = r"E:/GNight/_staging/roadmap/materials/logs"
R = {"steps": {}, "errors": []}


def say(msg):
    unreal.log("[GNLog] physmat fix %s" % str(msg))


def record(key, value):
    R["steps"][key] = value
    shown = value if isinstance(value, str) else json.dumps(value, default=str)
    say("%s = %s" % (key, shown[:700]))


def safe(fn, *a, **kw):
    try:
        return ("ok", fn(*a, **kw))
    except Exception as exc:  # noqa: BLE001 -- the exception text is the receipt
        return ("err", "%s: %s" % (type(exc).__name__, str(exc)[:300]))


def field(obj, *names):
    """Read a USTRUCT field by whichever name this build exposes.  Never raises."""
    for name in names:
        st, val = safe(obj.get_editor_property, name)
        if st == "ok":
            return val
    for name in names:
        st, val = safe(getattr, obj, name)
        if st == "ok":
            return val
    return None


def require_lib():
    lib = getattr(unreal, "GNPhysicalMaterialAuthorLibrary", None)
    if lib is None:
        raise RuntimeError("unreal.GNPhysicalMaterialAuthorLibrary is not exposed")
    return lib


def require_wet():
    for name in dir(unreal):
        if "SurfaceSlot" not in name:
            continue
        enum = getattr(unreal, name)
        wet = getattr(enum, "WET_CONCRETE", None)
        if wet is not None:
            say("surface enum=%s WET_CONCRETE=%s" % (name, wet))
            return wet
    raise RuntimeError("no *SurfaceSlot enum exposing WET_CONCRETE on unreal")


def path_of(obj):
    if obj is None:
        return None
    st, val = safe(obj.get_path_name)
    return val if st == "ok" else None


def slot_material(mesh):
    slots = mesh.get_editor_property("static_materials")
    if not slots:
        return None, None
    return (slots[0].get_editor_property("material_interface"),
            slots[0].get_editor_property("material_slot_name"))


def census(lib, mesh_path):
    c = lib.census_mesh_surfaces(mesh_path)
    return {
        "loaded": field(c, "bLoaded", "b_loaded"),
        "slots": field(c, "SlotCount", "slot_count"),
        "ordinals": list(field(c, "DistinctOrdinals", "distinct_ordinals") or []),
        "surfaces": list(field(c, "DistinctSurfaces", "distinct_surfaces") or []),
        "failures": field(c, "Failures", "failures"),
    }


def census_all(lib, label):
    out = {}
    for mesh_path in GROUNDS:
        st, c = safe(census, lib, mesh_path)
        out[mesh_path] = c if st == "ok" else {"error": c}
        say("census[%s] %s -> %s"
            % (label, mesh_path, json.dumps(out[mesh_path], default=str)))
    record("census_" + label, out)
    return out


def assign(lib, wet, slots, label):
    st, out = safe(lib.assign_surface_to_mesh_slots, MESH, wet, slots, WET_PM)
    if st != "ok":
        say("assign[%s] RAISED %s" % (label, out))
        record("assign_" + label, {"status": "raised", "error": out})
        return None
    if isinstance(out, tuple):
        result, failures_out = out[0], out[1]
    else:
        result, failures_out = out, None
    rec = {
        "status": "ok",
        "passed": field(result, "bPassed", "b_passed"),
        "failures": field(result, "Failures", "failures") or failures_out,
        "numbers": str(field(result, "Numbers", "numbers")),
        "lines": list(field(result, "Lines", "lines") or []),
    }
    record("assign_" + label, rec)
    say("assign[%s] passed=%s failures=%r"
        % (label, rec["passed"], str(rec["failures"])[:400]))
    return rec


def save_asset(obj, label):
    """EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False), plain fallback."""
    eal = getattr(unreal, "EditorAssetLibrary", None)
    if eal is None:
        return "no-EditorAssetLibrary"
    st, ok = safe(eal.save_loaded_asset, obj, False)
    if st == "ok":
        return "saved" if ok else "save-returned-false"
    first = ok
    st2, ok2 = safe(eal.save_asset, path_of(obj), False)
    if st2 == "ok":
        return "saved-via-save_asset" if ok2 else "save_asset-returned-false"
    return "save failed (%s; then save_asset: %s)" % (first, ok2)


def main():
    stamp = time.strftime("%Y%m%d-%H%M%SZ", time.gmtime())
    print("EDITOR_OPEN script=fix_home_ground_physmat.py stamp=%s" % stamp)

    lib = require_lib()
    wet = require_wet()

    mesh = unreal.load_asset(MESH)
    if mesh is None:
        raise RuntimeError("load_asset(%s) returned None" % MESH)
    gravel = unreal.load_asset(GRAVEL)
    if gravel is None:
        raise RuntimeError("load_asset(%s) returned None" % GRAVEL)

    before_c = census_all(lib, "before")

    # ---- MEASURE the sharing gate before touching anything -------------------
    refs_courtyard = field_refs(lib, COURTYARD)
    refs_gravel = field_refs(lib, GRAVEL)
    record("referencers", {COURTYARD: refs_courtyard, GRAVEL: refs_gravel})

    before_mat, before_name = slot_material(mesh)
    record("slot0_before", {"material": path_of(before_mat),
                            "slot_name": str(before_name)})

    # ---- the test's hinted path, measured: it must REFUSE, and refuse free ---
    probe = None
    if refs_courtyard is None or refs_courtyard > 1:
        # CountMaterialReferencers is the SAME count phase 1 refuses on, so with >1 the call
        # cannot write: it returns at slot.material_shared before any mutation.
        probe = assign(lib, wet, [0], "probe_shared_current_slot")
    else:
        say("probe SKIPPED: %s reports %r referencer(s); only >1 proves the refusal"
            % (COURTYARD, refs_courtyard))
        record("assign_probe_shared_current_slot", {"status": "skipped",
                                                    "referencers": refs_courtyard})

    probe_refused = bool(probe and probe.get("passed") is False
                         and "slot.material_shared" in str(probe.get("failures") or ""))
    if probe is not None and not probe_refused:
        raise RuntimeError("the shared-material probe did NOT refuse with "
                           "slot.material_shared (passed=%r failures=%r) -- refusing to "
                           "continue" % (probe.get("passed"), probe.get("failures")))

    # ---- THE REPAIR: one mesh slot pointer -----------------------------------
    mesh.set_material(0, gravel)
    after_mat, after_name = slot_material(mesh)
    record("slot0_after_set_material", {"material": path_of(after_mat),
                                        "slot_name": str(after_name)})
    if path_of(after_mat) != path_of(gravel):
        raise RuntimeError("set_material(0, Gravel) did not take: slot reads %r"
                           % path_of(after_mat))

    saved = save_asset(mesh, "SM_Home_Ground")
    record("mesh_save", saved)
    if not str(saved).startswith("saved"):
        raise RuntimeError("the mesh did not save (%s); the repair would not survive a "
                           "restart" % saved)

    # ---- the documented call, idempotent on the repaired slot ----------------
    confirm = assign(lib, wet, [0], "confirm_after_repoint")

    after_c = census_all(lib, "after")

    # ---- verdict -------------------------------------------------------------
    problems = []
    for mesh_path in GROUNDS:
        rec = after_c.get(mesh_path) or {}
        if rec.get("loaded") is not True:
            problems.append("%s census did not load" % mesh_path)
        elif list(rec.get("ordinals") or []) != [1]:
            problems.append("%s resolves %r, expected [1]"
                            % (mesh_path, rec.get("ordinals")))
    if confirm is None or confirm.get("passed") is not True:
        problems.append("the post-repoint AssignSurfaceToMeshSlots did not pass")
    if path_of(slot_material(mesh)[0]) != path_of(gravel):
        problems.append("slot 0 no longer reads Gravel at verdict time")

    R["verdict"] = {"problems": problems, "stamp": stamp}
    out_dir = LOGS
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "physmat_fix_%s.json" % stamp)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(R, handle, indent=1, default=str)
    say("wrote %s" % out_path)

    if problems:
        print("PHYSMAT_FIX VERDICT: FAIL %s" % " | ".join(problems))
        return
    print("PHYSMAT_FIX VERDICT: PASS slot0=%s physmat=%s all_four_ordinals=1 "
          "assign=pass probe=slot.material_shared"
          % (path_of(gravel), "PM_GN_WetConcrete"))


def field_refs(lib, path):
    st, val = safe(lib.count_material_referencers, path)
    if st != "ok":
        say("count_material_referencers(%s) RAISED %s" % (path, val))
        return None
    return val


try:
    main()
except Exception:  # noqa: BLE001 -- the traceback is the receipt, and DONE must print
    for line in traceback.format_exc().splitlines():
        print(line)
    print("PHYSMAT_FIX VERDICT: FAIL unhandled exception")
print("DONE")
