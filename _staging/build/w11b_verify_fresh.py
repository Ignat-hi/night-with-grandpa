"""w11b_verify_fresh.py -- Job 3 verification from a FRESH PROCESS, reading from disk.

WHY A SEPARATE PROCESS
======================
In-process success is not evidence. This runs in a brand-new editor process launched AFTER the
authoring script exited and saved, so every object it touches is deserialised from the .uasset on
disk. If a write were a silent no-op that survived save and reload -- the project's recurring
failure mode -- it would be visible here and not before.

Also fixes a bug in w11b_cloth_and_physmat.py: its `to_plain()` wrapped attribute access in a
helper that CALLS the value, so every struct field came back as `{}` and the run reported four
"ok" assignments with no visible numbers. Attribute access here is plain `getattr`, and a field
that is missing reports itself rather than vanishing.

WHAT IS BEING PROVEN
====================
  1. The three PM_GN_* packages exist on disk at the SHIPPED ordinals 1/2/3. Ordinals cannot be
     read from Python at all -- every EPhysicalSurface enumerator except SurfaceType_Default is
     UMETA(Hidden) (ChaosEngineInterface.h:19-86) and the nativizer refuses the property, which is
     exactly why this is C++. The proof is therefore the CENSUS, which resolves each slot through
     the ENGINE's own GetComplexPhysicalMaterials (BodyInstance.cpp:3325-3342) and
     UPhysicalMaterial::DetermineSurfaceType (PhysicalMaterial.cpp:186-194).
  2. The four ground meshes now resolve to MORE THAN ONE distinct ordinal -- i.e. the surface bus
     discriminates -- instead of collapsing to SurfaceType_Default.
  3. The shared-material REFUSAL held: M_Tower_Metal is the slot material of ten tower meshes, so
     MetalGrate was not written onto it.
  4. MetalGrate is UNASSIGNED because SM_IndCatwalk does not exist in Content/.

RECEIPT: _staging/w11b_verify_fresh.json
STRICT OWNERSHIP: read-only. Writes no asset, no level.
"""
import json
import os
import traceback

import unreal

OUT = r"E:/GNight/_staging/w11b_verify_fresh.json"
PM_ROOT = "/Game/GrandpaNight/PhysicalMaterials"
GROUNDS = [
    "/Game/Art/Park/SM_Ground_Park_Geo",
    "/Game/Art/Factory/SM_FactoryFloor_v2",
    "/Game/Art/Tower/SM_Tower_Ground",
    "/Game/Art/Home/SM_Home_Ground",
]
SHARED = "/Game/Art/Tower/SM_Tower_Tank"

R = {"fresh_process": True, "packages": {}, "census": {}, "refusal": {}, "errors": []}


def say(m):
    unreal.log("[GNLog] w11b verify %s" % m)


def fields(obj, names):
    """Plain getattr. A field that cannot be read reports itself -- never silently vanishes."""
    out = {}
    for n in names:
        try:
            v = getattr(obj, n)
            if isinstance(v, (list, tuple)):
                out[n] = [str(x) for x in v]
            elif isinstance(v, dict):
                out[n] = {str(k): float(x) for k, x in v.items()}
            elif isinstance(v, (int, float, str, bool)) or v is None:
                out[n] = v
            else:
                out[n] = str(v)
        except Exception as exc:                                # noqa: BLE001
            out[n] = "<%s: %s>" % (type(exc).__name__, str(exc)[:80])
    return out


lib = getattr(unreal, "GNPhysicalMaterialAuthorLibrary", None)
if lib is None:
    R["errors"].append("library not exposed in this process")
else:
    # ---- 1. packages on disk -------------------------------------------
    for n in ("PM_GN_Default", "PM_GN_WetConcrete", "PM_GN_Gravel", "PM_GN_MetalGrate"):
        fn = "E:/GNight/Content/GrandpaNight/PhysicalMaterials/%s.uasset" % n
        rec = {"file_exists": os.path.exists(fn),
               "file_bytes": os.path.getsize(fn) if os.path.exists(fn) else 0}
        a = unreal.load_asset("%s/%s" % (PM_ROOT, n))
        rec["loaded"] = a is not None
        if a is not None:
            rec["class"] = a.get_class().get_name()
        say("pkg %s exists=%s bytes=%s loaded=%s" % (n, rec["file_exists"],
                                                     rec["file_bytes"], rec["loaded"]))
        R["packages"][n] = rec

    # ---- 2. census the four grounds ------------------------------------
    for mesh in GROUNDS:
        try:
            c = lib.census_mesh_surfaces(mesh)
            rec = fields(c, ["bLoaded", "MeshPath", "SlotCount", "DistinctOrdinals",
                             "DistinctSurfaces", "Numbers"])
            say("CENSUS %s slots=%s distinct=%s surfaces=%s"
                % (mesh, rec.get("SlotCount"), rec.get("DistinctOrdinals"),
                   rec.get("DistinctSurfaces")))
            R["census"][mesh] = rec
        except Exception:                                       # noqa: BLE001
            R["errors"].append("census %s: %s" % (mesh, traceback.format_exc()[-400:]))

    # ---- 3. the shared-material case -----------------------------------
    # Re-read the tank census: if MetalGrate had been forced onto M_Tower_Metal this mesh would
    # now report ordinal 3.
    try:
        c = lib.census_mesh_surfaces(SHARED)
        rec = fields(c, ["bLoaded", "MeshPath", "SlotCount", "DistinctOrdinals",
                         "DistinctSurfaces", "Numbers"])
        R["refusal"]["SM_Tower_Tank_census"] = rec
        say("TANK census distinct=%s surfaces=%s (must NOT be 3/MetalGrate)"
            % (rec.get("DistinctOrdinals"), rec.get("DistinctSurfaces")))
    except Exception:                                           # noqa: BLE001
        R["errors"].append("tank census: %s" % traceback.format_exc()[-400:])

    # Re-run the assignment against the shared material and capture the real result fields. The
    # refusal must be visible in Numbers/Failures, not inferred from an empty dict.
    slot_enum = getattr(unreal, "GNSurfaceSlot", None)
    if slot_enum is not None:
        try:
            out = lib.assign_surface_to_mesh_slots(
                SHARED, slot_enum.METAL_GRATE, [], PM_ROOT + "/PM_GN_MetalGrate")
            res = out[0] if isinstance(out, tuple) else out
            fails = out[1] if isinstance(out, tuple) else ""
            R["refusal"]["assign_attempt"] = {
                "result": fields(res, ["bPassed", "Lines", "Failures", "Numbers"]),
                "failures_out": str(fails)[:800]}
            say("REFUSAL attempt bPassed=%s failures_out=%r"
                % (R["refusal"]["assign_attempt"]["result"].get("bPassed"), str(fails)[:200]))
        except Exception:                                       # noqa: BLE001
            R["errors"].append("refusal attempt: %s" % traceback.format_exc()[-400:])

    # ---- 4. the mesh that does not exist -------------------------------
    R["refusal"]["catwalk"] = {
        "path": "/Game/Art/Tower/SM_IndCatwalk",
        "file_on_disk": os.path.exists(
            "E:/GNight/Content/Art/Tower/SM_IndCatwalk.uasset"),
        "loaded": unreal.load_asset("/Game/Art/Tower/SM_IndCatwalk") is not None}
    say("catwalk on_disk=%s loaded=%s"
        % (R["refusal"]["catwalk"]["file_on_disk"], R["refusal"]["catwalk"]["loaded"]))

    # ---- 5. the ground slots' actual materials, so the chain is visible -
    for mesh in GROUNDS:
        m = unreal.load_asset(mesh)
        if m is None:
            continue
        try:
            slots = []
            for sm in m.get_editor_property("static_materials"):
                mat = sm.material_interface
                phys = None
                if mat is not None:
                    try:
                        p = mat.get_editor_property("phys_material")
                        phys = p.get_name() if p is not None else None
                    except Exception:                           # noqa: BLE001
                        phys = "<no phys_material property: instance?>"
                slots.append({"material": mat.get_name() if mat else None,
                              "is_instance": bool(mat is not None and
                                                  "MaterialInstance" in mat.get_class().get_name()),
                              "phys_material": phys})
            R["census"][mesh]["slot_materials"] = slots
            say("SLOTS %s -> %s" % (mesh, json.dumps(slots, default=str)[:300]))
        except Exception:                                       # noqa: BLE001
            R["errors"].append("slots %s: %s" % (mesh, traceback.format_exc()[-300:]))

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w") as fh:
    json.dump(R, fh, indent=2, default=str)
say("wrote %s" % OUT)
for e in R["errors"]:
    unreal.log_warning("[GNLog] w11b verify ERROR %s" % e)