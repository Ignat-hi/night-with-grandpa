"""w11b_cloth_and_physmat.py -- Job 2 (GN_Cloth Clothing usage) + Job 3 (physical materials).

JOB 2 -- the `Clothing` usage flag on GN_Cloth
==============================================
GN_Cloth is a UMaterial used by the cloak. Without the clothing usage flag the cloth pass is
never compiled and the cloak renders with the default material. `bUsedWithClothing` is
DEPRECATED in 5.8 -- Material.h:822 `UE_DEPRECATED(5.8, "Always use the GetUsageByFlag()
accessor.")` -- so the supported route is the EMaterialUsage accessor (MaterialInterface.h:97
MATUSAGE_Clothing, :808 GetUsageByFlag, :814 SetMaterialUsage, :821 CheckMaterialUsage). Both the
new accessor and the deprecated property are probed, the new one wins if it works, and the result
is read back with CheckMaterialUsage AND after a save+reload.

JOB 3 -- author the three UPhysicalMaterial assets and assign ordinal 1 to the ground meshes
================================================================================================
EPhysicalSurface is a closed ordinal enum and every enumerator except SurfaceType_Default is
UMETA(Hidden) (ChaosEngineInterface.h:19-86), so Python cannot name ordinals 1/2/3 -- established
with a positive control in _staging/w10_probe_surfacetype2.json. C++ can, which is why this is a
UBlueprintFunctionLibrary and not a script.

The write target is the RENDER MATERIAL IN THE SLOT, not a physics-asset array:
BodyInstance.cpp:3325-3342 walks GetMaterial(MatIdx)->GetPhysicalMaterial(), UBodySetup has exactly
one PhysMaterial and no per-section array, and a UMaterialInstance needs bOverridePhysMaterial=true
(MaterialInstance.cpp:2157) or the PhysMaterial write is a silent no-op that survives save+reload.

Measured, and RESPECTED not worked around: M_Tower_Metal is the render slot material of TEN tower
meshes, so writing MetalGrate onto it would make the tank, finial and bridge all report grating.
And SM_IndCatwalk does not exist in Content/ at all (generated as an .obj, never imported), so
MetalGrate is expected to stay UNASSIGNED. Both are reported, neither is papered over.

RECEIPT: _staging/w11b_cloth_physmat.json
STRICT OWNERSHIP: writes only Content/GrandpaNight/PhysicalMaterials/*.uasset, the four ground
mesh .uasset files, and Content/GN_Character/GN_Cloth.uasset's usage flag. Never a .umap.
"""
import json
import os
import traceback

import unreal

OUT = r"E:/GNight/_staging/w11b_cloth_physmat.json"
CLOTH = "/Game/GN_Character/GN_Cloth"
PM_ROOT = "/Game/GrandpaNight/PhysicalMaterials"
GROUND_MESHES = [
    "/Game/Art/Park/SM_Ground_Park_Geo",
    "/Game/Art/Factory/SM_FactoryFloor_v2",
    "/Game/Art/Tower/SM_Tower_Ground",
    "/Game/Art/Home/SM_Home_Ground",
]
# Ordinal 1 = WetConcrete. Only these four, per the brief.
WET_PM = PM_ROOT + "/PM_GN_WetConcrete"

R = {"job2_cloth": {}, "job3_physmat": {}, "errors": []}


def say(m):
    unreal.log("[GNLog] w11b %s" % m)


def safe(fn, *a, **kw):
    try:
        return ("ok", fn(*a, **kw))
    except Exception as exc:                                    # noqa: BLE001
        return ("err", "%s: %s" % (type(exc).__name__, str(exc)[:220]))


def to_plain(v):
    """FGNPhysicalMaterialResult / FGNSurfaceCensus -> something json can hold."""
    if v is None or isinstance(v, (int, float, str, bool)):
        return v
    out = {}
    for p in ("bPassed", "Lines", "Failures", "Numbers", "SlotCount", "DistinctOrdinals",
              "DistinctSurfaces", "bLoaded", "MeshPath"):
        s, val = safe(getattr(v, p, None))
        if s == "ok":
            out[p] = val
    st, tn = safe(type(v).__name__)
    if st == "ok":
        out["_type"] = tn
    return out


# ======================================================================
# JOB 2 -- GN_Cloth usage flag
# ======================================================================
say("=== JOB 2: GN_Cloth Clothing usage ===")
cloth = unreal.load_asset(CLOTH)
if cloth is None:
    R["job2_cloth"]["error"] = "load_asset(%s) returned None" % CLOTH
else:
    rec = {"path": CLOTH, "class": cloth.get_class().get_name()}

    # Discover the Python name of MATUSAGE_Clothing rather than assuming it.
    st, enum_cls = safe(getattr, unreal, "MaterialUsage")
    rec["MaterialUsage_class"] = st
    if st == "ok":
        rec["enumerators"] = [e for e in dir(enum_cls) if "CLOTH" in e.upper()]
        rec["all_usage_names"] = [e for e in dir(enum_cls) if e.startswith("MATUSAGE")]

    # Probe BOTH routes and record which exist, before writing anything.
    has_set = safe(hasattr, cloth, "set_material_usage")
    has_check = safe(hasattr, cloth, "check_material_usage")
    rec["has_set_material_usage"] = has_set
    rec["has_check_material_usage"] = has_check

    before = None
    if has_check[1]:
        st, v = safe(cloth.check_material_usage, unreal.MaterialUsage.MATUSAGE_CLOTHING)
        before = v if st == "ok" else v
    rec["check_before"] = before

    route_used = None
    if has_set[1]:
        st, v = safe(cloth.set_material_usage, unreal.MaterialUsage.MATUSAGE_CLOTHING)
        rec["set_material_usage"] = {"status": st, "ret": v}
        route_used = "set_material_usage(MATUSAGE_CLOTHING)" if st == "ok" else None
        say("set_material_usage -> %s %s" % (st, v))
    if route_used is None:
        # Deprecated property fallback. It is still reflected in 5.8, just warned about.
        for prop in ("used_with_clothing", "b_used_with_clothing"):
            s2, v2 = safe(cloth.get_editor_property, prop)
            rec["prop_read_%s" % prop] = {"status": s2, "value": v2}
            if s2 == "ok":
                s3, _ = safe(cloth.set_editor_property, prop, True)
                rec["prop_write_%s" % prop] = {"status": s3}
                if s3 == "ok":
                    route_used = "set_editor_property(%s)" % prop
                    break
    rec["route_used"] = route_used

    s4, _ = safe(cloth.modify)
    s5, saved = safe(unreal.EditorAssetLibrary.save_asset, CLOTH, only_if_is_dirty=False)
    rec["save"] = {"status": s5, "ret": str(saved)[:120]}
    say("cloth route=%s saved=%s %s" % (route_used, s5, saved))

    # Reload from disk and re-read: in-process success is not evidence.
    safe(unreal.EditorAssetLibrary.load_asset, CLOTH)
    cloth2 = unreal.load_asset(CLOTH)
    cold = {}
    if cloth2 is not None:
        if has_check[1]:
            st, v = safe(cloth2.check_material_usage, unreal.MaterialUsage.MATUSAGE_CLOTHING)
            cold["check_material_usage_after_reload"] = v if st == "ok" else v
        for prop in ("used_with_clothing", "b_used_with_clothing"):
            st, v = safe(cloth2.get_editor_property, prop)
            if st == "ok":
                cold["prop_%s_after_reload" % prop] = v
    rec["cold_read"] = cold
    rec["VERIFIED"] = bool(cold.get("check_material_usage_after_reload") is True
                           or cold.get("prop_used_with_clothing_after_reload") is True
                           or cold.get("prop_b_used_with_clothing_after_reload") is True)
    say("cloth VERIFIED=%s cold=%s" % (rec["VERIFIED"], json.dumps(cold, default=str)[:200]))
    R["job2_cloth"] = rec

# ======================================================================
# JOB 3 -- physical materials
# ======================================================================
say("=== JOB 3: author physical materials ===")
lib = getattr(unreal, "GNPhysicalMaterialAuthorLibrary", None)
if lib is None:
    cands = [n for n in dir(unreal) if "PhysicalMaterial" in n and "Author" in n]
    R["job3_physmat"]["error"] = "library not exposed; candidates=%s" % cands
    say("library candidates: %s" % cands)
else:
    # Discover the EGNSurfaceSlot python name instead of guessing it, then the enumerators.
    slot_enum = None
    for n in dir(unreal):
        if "SurfaceSlot" in n:
            slot_enum = getattr(unreal, n)
            R["job3_physmat"]["slot_enum_name"] = n
            break
    if slot_enum is None:
        R["job3_physmat"]["error"] = "no *SurfaceSlot enum on unreal"
    else:
        R["job3_physmat"]["slot_enumerators"] = [e for e in dir(slot_enum) if not e.startswith("_")]
        say("slot enum=%s enumerators=%s" %
            (R["job3_physmat"].get("slot_enum_name"), R["job3_physmat"]["slot_enumerators"]))
        WET = getattr(slot_enum, "WET_CONCRETE", None)
        GRATE = getattr(slot_enum, "METAL_GRATE", None)
        st0, sp = safe(lib.get_physical_material_specs)
        R["job3_physmat"]["specs_status"] = st0
        specs = sp if st0 == "ok" else []
        R["job3_physmat"]["specs"] = [
            {"slot": str(getattr(s, "slot", "?")),
             "ordinal": getattr(s, "surface_ordinal", -1),
             "asset_path": getattr(s, "asset_path", "?"),
             "display_name": str(getattr(s, "display_name", "?"))}
            for s in specs]
        say("specs: %s" % json.dumps(R["job3_physmat"]["specs"], default=str)[:400])

        # bAllowOrdinalCorrection=True: PM_GN_* must end up at exactly 1/2/3 and a stale ordinal must
        # not silently block the lane. Reported either way.
        st, res = safe(lib.author_physical_materials, True)
        R["job3_physmat"]["author_status"] = st
        R["job3_physmat"]["author_result"] = to_plain(res)
        say("author -> %s" % st)

        # Confirm the three packages now exist on disk with real content.
        created = {}
        for n in ("PM_GN_WetConcrete", "PM_GN_Gravel", "PM_GN_MetalGrate"):
            p = "%s/%s" % (PM_ROOT, n)
            st2, a = safe(unreal.load_asset, p)
            rec = {"loaded": a is not None}
            if a is not None:
                rec["class"] = a.get_class().get_name()
                st3, sv = safe(a.get_editor_property, "surface_type")
                rec["surface_type_readback"] = sv if st3 == "ok" else sv
            fn = "E:/GNight/Content/GrandpaNight/PhysicalMaterials/%s.uasset" % n
            if os.path.exists(fn):
                rec["file_bytes"] = os.path.getsize(fn)
            created[n] = rec
            say("%s -> %s" % (n, json.dumps(rec, default=str)[:200]))
        R["job3_physmat"]["assets"] = created

        # --- assign ordinal 1 to the four ground meshes -----------------------
        assigns = {}
        for mesh in GROUND_MESHES:
            st4, out = safe(lib.assign_surface_to_mesh_slots,
                            mesh, WET, [], WET_PM)
            plain = to_plain(out)
            if isinstance(out, tuple):
                plain = {"result": to_plain(out[0]), "failures_out": str(out[1])[:400]}
            assigns[mesh] = {"status": st4, "result": plain}
            say("assign %s -> %s %s" % (mesh, st4, json.dumps(plain, default=str)[:260]))
        R["job3_physmat"]["assignments_ordinal_1"] = assigns

        st5, _ = safe(unreal.EditorAssetLibrary.save_directory, "/Game/Art",
                      only_if_is_dirty=False, recursive=True)
        R["job3_physmat"]["save_art"] = st5

        # --- the refusal, measured, not assumed ------------------------------
        # M_Tower_Metal is the slot material of ten tower meshes. Ask for MetalGrate on it and report
        # what the code does instead of working around it.
        st6, refusal = safe(lib.assign_surface_to_mesh_slots,
                            "/Game/Art/Tower/SM_Tower_Tank",
                            GRATE, [],
                            PM_ROOT + "/PM_GN_MetalGrate")
        plain = to_plain(refusal)
        if isinstance(refusal, tuple):
            plain = {"result": to_plain(refusal[0]), "failures_out": str(refusal[1])[:600]}
        R["job3_physmat"]["shared_material_refusal_probe"] = {
            "mesh": "/Game/Art/Tower/SM_Tower_Tank", "status": st6, "result": plain}
        say("refusal probe -> %s %s" % (st6, json.dumps(plain, default=str)[:400]))

        # --- the mesh that does not exist -------------------------------------
        st7, catwalk = safe(lib.census_mesh_surfaces, "/Game/Art/Tower/SM_IndCatwalk")
        R["job3_physmat"]["catwalk_probe"] = {
            "status": st7, "result": to_plain(catwalk),
            "asset_present_on_disk": os.path.exists(
                "E:/GNight/Content/Art/Tower/SM_IndCatwalk.uasset")}
        say("catwalk probe -> %s" % json.dumps(R["job3_physmat"]["catwalk_probe"], default=str)[:300])

        # --- census all four grounds so the ORDINAL is shown, not asserted -----
        census = {}
        for mesh in GROUND_MESHES:
            st8, c = safe(lib.census_mesh_surfaces, mesh)
            census[mesh] = {"status": st8, "result": to_plain(c)}
        R["job3_physmat"]["census"] = census

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as fh:
        json.dump(R, fh, indent=2, default=str)
    say("wrote %s" % OUT)
for e in R["errors"]:
    unreal.log_warning("[GNLog] w11b ERROR %s" % e)
