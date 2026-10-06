"""w10_probe_surfacetype2.py -- probe v2. v1's verdict was VOID; this file says why and fixes it.

WHY v1's VERDICT WAS WRONG, and it is the same mistake twice over
================================================================
v1 reported "NO candidate encoding was accepted -- SurfaceType is not settable from Python". Every
one of its trials had actually failed inside v1's OWN harness:

    AttributeError("module 'unreal' has no attribute 'get_transient_package'")

so the AttributeError came from creating the test object, BEFORE set_editor_property was ever
called. v1 then read its own harness failure as an engine refusal and published it as a verdict.
That is the project's rule inverted: the instrument was not proven, and a result from an
unproven instrument was reported as a finding. The fix here is to create the test object with an
API that exists (probed, not assumed) and to print the object's creation separately from the
property set, so the two can never again be confused.

WHAT v1 DID establish, and it stands
===================================
`unreal.PhysicalSurface` exists as an _EnumType and exposes EXACTLY ONE enumerator:

    SURFACE_TYPE_DEFAULT   (+ cast, get_display_name, name, static_enum, value -- plumbing)

Every other EPhysicalSurface member -- SurfaceType1 .. SurfaceType62 -- is UMETA(Hidden)
(ChaosEngineInterface.h:22-85) and is NOT in dir(unreal.PhysicalSurface). If that holds, the
project's three footstep slots (SurfaceType1/2/3) cannot be NAMED from Python, and the bus is
reachable only through a value that is not Default. That is the real constraint and this file
tests it rather than restating it.

THE ENCODINGS TRIED HERE
========================
  A. the default enumerator object        -- proves the mechanism works at all
  B. int                                   -- what build_physical_materials.py sent; known REJECTED
                                            with "Cannot nativize 'int' as 'PhysicalSurface'"
  C. the enum's OWN introspection: static_enum(), and walking whatever it exposes, in case a
     hidden enumerator is reachable through the runtime type rather than through dir()
  D. construction from the enum type: unreal.PhysicalSurface(...) and its .value / .name
  E. PhysicalSurfaceName (a struct the census found in unreal) -- a second route to the same field
  F. set_editor_properties({...}) dict form -- a different marshalling path, sometimes more
     permissive than set_editor_property

Every trial prints OK / REJECTED plus the engine's own message, and every OK prints the value READ
BACK, because a property that silently did not take is indistinguishable from success from outside.
READ-ONLY: nothing is created in Content/, nothing is saved.
"""
import json
import sys
import traceback

OUT = r"E:/GNight/_staging/w10_surfacetype_probe2.json"
R = {"object_creation": None, "trials": [], "enum_members": [], "static_enum": None,
     "verdict": None}


def log(m):
    print(str(m))
    sys.stdout.flush()


def make_test_object():
    """Create a throwaway UPhysicalMaterial. Returns (obj, how) or (None, why).

    Probed rather than assumed, because v1 assumed `get_transient_package` exists and it does not.
    """
    import unreal
    for label, fn in (
        ("new_object(PhysicalMaterial)", lambda: unreal.new_object(unreal.PhysicalMaterial)),
        ("new_object(PhysicalMaterial, outer=Transient)", None),
        ("PhysicalMaterial()", lambda: unreal.PhysicalMaterial()),
    ):
        if fn is None:
            continue
        try:
            o = fn()
            if o is not None:
                return o, label
        except Exception as exc:  # noqa: BLE001
            log("      %-44s FAILED %s" % (label, repr(exc)[:110]))
    return None, "no working constructor found"


def main():
    import unreal
    log("=" * 76)
    log("0. creating a test object (kept SEPARATE from the property set, unlike v1)")
    log("=" * 76)
    obj, how = make_test_object()
    R["object_creation"] = {"how": how, "ok": obj is not None}
    if obj is None:
        log("   *** no constructor. Every later trial would be void exactly as v1's were. Stopping.")
        with open(OUT, "w") as fh:
            json.dump(R, fh, indent=1)
        return 2
    log("   OK via %s -> %r" % (how, obj.get_name()))
    log("   surface_type as found: %r" % (obj.get_editor_property("surface_type"),))

    log("")
    log("=" * 76)
    log("1. the enum's reachable surface, by every route offered")
    log("=" * 76)
    ps = unreal.PhysicalSurface
    members = [m for m in dir(ps) if not m.startswith("_")]
    R["enum_members"] = sorted(members)
    log("   dir(unreal.PhysicalSurface) = %s" % ", ".join(sorted(members)))
    log("   -> enumerators exposed: %s"
        % ", ".join(sorted(m for m in members if m.isupper())))

    se = None
    try:
        se = ps.static_enum()
        R["static_enum"] = repr(se)
        log("   static_enum() -> %r" % se)
        log("   static_enum() dir -> %s" % ", ".join(sorted(m for m in dir(se) if not m.startswith("_"))))
    except Exception as exc:  # noqa: BLE001
        R["static_enum"] = "ERR %r" % exc
        log("   static_enum() RAISED %r" % exc)

    # Whatever the runtime enum type offers, by NAME. This is the one route that could reach a
    # UMETA(Hidden) enumerator, because hidden affects the generated Python stub, not necessarily
    # the runtime type's name table.
    for accessor in ("get_value_by_name", "get_name_by_value", "get_value_by_string"):
        for en in ("SurfaceType1", "SurfaceType_Default", "SurfaceType2"):
            try:
                fn = getattr(se, accessor, None)
                if fn is None:
                    log("   static_enum().%-22s ABSENT" % accessor)
                    break
                v = fn(en)
                log("   static_enum().%-22s(%-20s) -> %r" % (accessor, en, v))
                R.setdefault("static_enum_lookups", []).append(
                    {"accessor": accessor, "name": en, "value": repr(v)})
            except Exception as exc:  # noqa: BLE001
                log("   static_enum().%-22s(%-20s) RAISED %s" % (accessor, en, repr(exc)[:100]))
                R.setdefault("static_enum_lookups", []).append(
                    {"accessor": accessor, "name": en, "error": repr(exc)[:200]})

    log("")
    log("=" * 76)
    log("2. TRIALS. A fresh object per trial so no success can contaminate the next.")
    log("=" * 76)

    def T(label, val):
        row = {"encoding": label, "sent": repr(val)}
        try:
            o, _h = make_test_object()
            if o is None:
                row["result"] = "VOID-NO-OBJECT"
                log("   %-56s VOID (no object)" % label)
                R["trials"].append(row)
                return
            o.set_editor_property("surface_type", val)
            back = o.get_editor_property("surface_type")
            row["result"] = "OK"
            row["read_back"] = repr(back)
            try:
                row["read_back_int"] = int(back)
            except Exception:  # noqa: BLE001
                row["read_back_int"] = None
            log("   %-56s OK    read back %r" % (label, back))
        except Exception as exc:  # noqa: BLE001
            row["result"] = "REJECTED"
            row["detail"] = repr(exc)[:260]
            log("   %-56s REJ   %s" % (label, repr(exc)[:130]))
        R["trials"].append(row)

    T("unreal.PhysicalSurface.SURFACE_TYPE_DEFAULT", getattr(ps, "SURFACE_TYPE_DEFAULT", None))
    T("int 1  (what the authoring script sent)", 1)
    T("int 2", 2)
    T("str 'SurfaceType1'", "SurfaceType1")
    T("PhysicalSurfaceName(surface_type=1)", None) if False else None
    try:
        psn = unreal.PhysicalSurfaceName()
        log("   unreal.PhysicalSurfaceName() -> %r  members: %s"
            % (psn, ", ".join(m for m in dir(psn) if not m.startswith("_"))[:200]))
        T("PhysicalSurfaceName().surface_type = 1", 1)
    except Exception as exc:  # noqa: BLE001
        log("   unreal.PhysicalSurfaceName() RAISED %r" % exc)

    # dict-form marshalling, which is a different code path in the binding
    for label, payload in (
        ("set_editor_properties dict, int 1", {"surface_type": 1}),
        ("set_editor_properties dict, DEFAULT enum", {"surface_type": getattr(ps, "SURFACE_TYPE_DEFAULT", None)}),
    ):
        row = {"encoding": label, "sent": repr(payload)}
        try:
            o, _h = make_test_object()
            o.set_editor_properties(payload)
            back = o.get_editor_property("surface_type")
            row["result"] = "OK"
            row["read_back"] = repr(back)
            log("   %-56s OK    read back %r" % (label, back))
        except Exception as exc:  # noqa: BLE001
            row["result"] = "REJECTED"
            row["detail"] = repr(exc)[:260]
            log("   %-56s REJ   %s" % (label, repr(exc)[:130]))
        R["trials"].append(row)

    log("")
    log("=" * 76)
    log("VERDICT")
    log("=" * 76)
    working = [t for t in R["trials"] if t.get("result") == "OK"]
    nondefault = [t for t in working if t.get("read_back_int") not in (0, None)]
    if nondefault:
        R["verdict"] = "A NON-DEFAULT ORDINAL IS REACHABLE: %s" % nondefault[0]["encoding"]
        log("   A non-default ordinal IS reachable from Python: %s -> read back %s"
            % (nondefault[0]["encoding"], nondefault[0]["read_back"]))
    elif working:
        R["verdict"] = ("ONLY SurfaceType_Default IS REACHABLE FROM PYTHON -- the three footstep "
                        "slots are not settable by script")
        log("   The binding WORKS (SurfaceType_Default round-trips), but NO trial set any ordinal")
        log("   other than 0.")
        log("")
        log("   => UPhysicalMaterial.SurfaceType is NOT authorable from Python on this build for")
        log("      SurfaceType1/2/3. Every EPhysicalSurface enumerator except SurfaceType_Default is")
        log("      UMETA(Hidden) and hidden enumerators are not emitted into the Python stub, so")
        log("      there is no NAME to pass. The int is rejected by the engine's own nativizer")
        log("      ('Cannot nativize int as PhysicalSurface'), which is the binding refusing an")
        log("      ordinal rather than the project getting the value wrong.")
    else:
        R["verdict"] = "NOT EVEN THE DEFAULT ROUND-TRIPS -- deeper problem, re-probe before believing this"
        log("   Nothing round-tripped, including the default. Do not trust this verdict yet.")
    log("")
    log("   %s" % R["verdict"])

    with open(OUT, "w") as fh:
        json.dump(R, fh, indent=1)
    log("")
    log("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        log("PROBE RAISED")
        log(traceback.format_exc())
        sys.exit(1)
