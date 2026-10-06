"""w10_probe_surfacetype.py -- find how to set UPhysicalMaterial.SurfaceType from Python.

WHY THIS EXISTS
===============
build_physical_materials.py authored all six materials LIVE and every one failed with the SAME
error, which is not a per-asset problem:

    TypeError: PhysicalMaterial: Failed to convert type 'int' to property 'SurfaceType'
      (ByteProperty) for attribute 'surface_type' on 'PhysicalMaterial'
      TypeError: NativizeEnumEntry: Cannot nativize 'int' as 'PhysicalSurface'

`Cannot nativize 'int' as 'PhysicalSurface'` is the engine refusing an ORDINAL where it wants the
ENUM. So the script's whole premise -- "the value IS an ordinal" -- is right about the ENGINE and
wrong about the PYTHON BOUNDARY. UPhysicalMaterial::SurfaceType is declared
`TEnumAsByte<EPhysicalSurface>`, and the Python bridge converts a ByteProperty carrying an enum by
nativizing the enum ENTRY, not the integer. An int is simply not a value this binding accepts.

That makes the encoding a discoverable fact rather than a guess, which is what this probe is for.
The risk it has to overcome is real and specific: every EPhysicalSurface enumerator except
SurfaceType_Default is declared UMETA(Hidden) (ChaosEngineInterface.h:22-85), and hidden
enumerators are frequently NOT exposed to Python at all. If they are not exposed, the only
reachable value is SurfaceType_Default and the whole bus is unreachable from a script -- which is
a finding, and a completely different one from "the asset failed to save".

WHAT IS PROBED, in order, and every attempt is recorded rather than just the winner:
  1. which unreal attributes mention Surface / Physical at all
  2. the property's declared enum type, via the class's property metadata
  3. a list of candidate encodings, each tried, each reported as OK / TypeError-with-message
  4. for any encoding that WORKS, the value READ BACK -- because a property that silently did not
     take looks identical to success from outside, and this file exists because that failure mode
     has already cost this project a lane.

READ-ONLY. Creates nothing, saves nothing, writes no asset.
"""
import json
import os
import sys
import traceback

OUT = r"E:/GNight/_staging/w10_surfacetype_probe.json"


def log(m):
    print(str(m))
    sys.stdout.flush()


def main():
    import unreal

    R = {"attributes": [], "candidates": [], "enum_type": None, "verdict": None}

    log("=" * 74)
    log("1. unreal attributes mentioning Surface / Physical")
    log("=" * 74)
    names = [n for n in dir(unreal)
             if ("surface" in n.lower() or "physical" in n.lower())]
    for n in sorted(names):
        R["attributes"].append(n)
        try:
            v = getattr(unreal, n)
            kind = type(v).__name__
        except Exception as exc:  # noqa: BLE001
            kind = "ERR %r" % exc
        log("   %-42s %s" % (n, kind))

    log("")
    log("=" * 74)
    log("2. the enum TYPE behind PhysicalMaterial.surface_type")
    log("=" * 74)
    pm = unreal.PhysicalMaterial
    log("   unreal.PhysicalMaterial -> %r" % pm)
    # The per-class enum accessors UE generates are named <Class>.<Property>, and the enum itself
    # usually appears as unreal.<EnumName>. Try the obvious shapes and print what exists.
    for holder_name in ("PhysicalMaterial", "PhysicalSurface", "EPhysicalSurface"):
        holder = getattr(unreal, holder_name, None)
        log("   unreal.%s -> %s" % (holder_name, "present" if holder else "ABSENT"))
        if holder is None:
            continue
        members = [m for m in dir(holder) if not m.startswith("_")]
        R["attributes"].append("%s.*" % holder_name)
        log("      members (%d): %s" % (len(members), ", ".join(sorted(members)[:60])))
        if holder_name == "PhysicalMaterial":
            R["enum_type"] = "unreal.%s has %d members" % (holder_name, len(members))
    for attr in ("PhysicalSurface", "EPhysicalSurface", "SurfaceType", "PhysicalMaterial"):
        if hasattr(unreal, attr):
            try:
                members = [m for m in dir(getattr(unreal, attr)) if not m.startswith("_")]
                log("   unreal.%s members (%d): %s" % (attr, len(members), ", ".join(sorted(members)[:80])))
                R.setdefault("enum_members", {})[attr] = sorted(members)
            except Exception as exc:  # noqa: BLE001
                log("   unreal.%s dir() failed: %r" % (attr, exc))

    log("")
    log("=" * 74)
    log("3. candidate ENCODINGS for surface_type. Every one tried, every one reported.")
    log("=" * 74)

    def enum_entry(holder_name, member):
        h = getattr(unreal, holder_name, None)
        return getattr(h, member, None) if h is not None else None

    candidates = []
    # (label, value-getter) -- built lazily so a missing holder cannot crash the whole probe.
    def add(label, fn):
        candidates.append((label, fn))

    add("int 1 (what the script sent)", lambda: 1)
    add("unreal.PhysicalMaterial.SurfaceType.SURFACE_TYPE1",
        lambda: enum_entry("PhysicalMaterial", "SurfaceType") and
                enum_entry("PhysicalMaterial", "SurfaceType").SURFACE_TYPE1)
    add("unreal.PhysicalMaterial.SurfaceType.SURFACE_TYPE_1",
        lambda: enum_entry("PhysicalMaterial", "SurfaceType") and
                enum_entry("PhysicalMaterial", "SurfaceType").SURFACE_TYPE_1)
    add("unreal.PhysicalSurface.SURFACE_TYPE1", lambda: enum_entry("PhysicalSurface", "SURFACE_TYPE1"))
    add("unreal.PhysicalSurface.SURFACE1", lambda: enum_entry("PhysicalSurface", "SURFACE1"))
    add("unreal.SurfaceType1", lambda: getattr(unreal, "SurfaceType1", None))
    add("str 'SurfaceType1'", lambda: "SurfaceType1")
    add("str 'SurfaceType_Default'", lambda: "SurfaceType_Default")

    log("")
    log("   a FRESH transient object each time -- setting a property on the class default or on a")
    log("   shared object would let one success contaminate the next trial.")
    for label, fn in candidates:
        row = {"encoding": label}
        try:
            val = fn()
            row["value_repr"] = repr(val)
        except Exception as exc:  # noqa: BLE001
            row["result"] = "GETTER-RAISED"
            row["detail"] = repr(exc)
            log("   %-58s GETTER RAISED %r" % (label, exc))
            R["candidates"].append(row)
            continue
        if val is None:
            row["result"] = "NOT-AVAILABLE"
            log("   %-58s NOT AVAILABLE (holder or member absent)" % label)
            R["candidates"].append(row)
            continue
        try:
            o = unreal.new_object(unreal.PhysicalMaterial, outer=unreal.get_transient_package())
            o.set_editor_property("surface_type", val)
            back = o.get_editor_property("surface_type")
            row["result"] = "OK"
            row["read_back_repr"] = repr(back)
            try:
                row["read_back_int"] = int(back)
            except Exception:  # noqa: BLE001
                row["read_back_int"] = None
            log("   %-58s OK   read back %r" % (label, back))
        except Exception as exc:  # noqa: BLE001
            row["result"] = "REJECTED"
            row["detail"] = repr(exc)[:300]
            log("   %-58s REJECTED %s" % (label, repr(exc)[:160]))
        R["candidates"].append(row)

    log("")
    log("=" * 74)
    log("VERDICT")
    log("=" * 74)
    ok = [c for c in R["candidates"] if c.get("result") == "OK" and c.get("read_back_int") == 1]
    if ok:
        R["verdict"] = "ENCODING FOUND: %s" % ok[0]["encoding"]
        log("   An encoding exists that sets SurfaceType1 AND reads back as 1:")
        log("      %s" % ok[0]["encoding"])
    else:
        set_ok = [c for c in R["candidates"] if c.get("result") == "OK"]
        if set_ok:
            R["verdict"] = ("ACCEPTS A VALUE BUT NOT ORDINAL 1 -- only %s"
                            % ", ".join(c["encoding"] for c in set_ok))
            log("   The binding accepted %s but it does NOT read back as ordinal 1."
                % ", ".join(c["encoding"] for c in set_ok))
            log("   So the reachable surface set from Python is smaller than the engine's, and the")
            log("   footstep bus may be unreachable by script. That is a FINDING, not a failure.")
        else:
            R["verdict"] = "NO ENCODING ACCEPTED -- UPhysicalMaterial.SurfaceType is not settable from Python"
            log("   NO candidate encoding was accepted. UPhysicalMaterial.SurfaceType cannot be set")
            log("   from Python on this build.")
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
