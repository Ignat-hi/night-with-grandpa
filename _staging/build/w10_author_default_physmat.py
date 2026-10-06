"""w10_author_default_physmat.py -- author the ONE UPhysicalMaterial that Python can actually set,
and record precisely why the other five cannot be.

THE FINDING THAT GATES THIS JOB
===============================
build_physical_materials.py authored all six planned materials LIVE and all six failed:

    TypeError: PhysicalMaterial: Failed to convert type 'int' to property 'SurfaceType'
      (ByteProperty) ... NativizeEnumEntry: Cannot nativize 'int' as 'PhysicalSurface'

w10_probe_surfacetype2.py established, WITH a positive control, that this is not a mistake in the
plan:

    POSITIVE CONTROL   unreal.PhysicalSurface.SURFACE_TYPE_DEFAULT  -> SET OK, reads back 0
    REJECTED           int 1, int 2, str 'SurfaceType1',
                       set_editor_properties({'surface_type': 1})
    dir(unreal.PhysicalSurface) exposes EXACTLY ONE enumerator: SURFACE_TYPE_DEFAULT
    static_enum() returns the real /Script/PhysicsCore.EPhysicalSurface UEnum object but offers
      no get_value_by_name / get_name_by_value / get_value_by_string -- the three accessors that
      could reach an enumerator by its string name.

So the mechanism works and the ORDINALS are unreachable. The cause is declared in the engine
header: every EPhysicalSurface enumerator except SurfaceType_Default is UMETA(Hidden)
(ChaosEngineInterface.h:22-85), hidden enumerators are not emitted into the generated Python
stub, and the binding's nativizer refuses both int and str. The project's three footstep slots --
SurfaceType1 -> WetConcrete, SurfaceType2 -> Gravel, SurfaceType3 -> MetalGrate
(GNAudioDirector.cpp:1383-1389) -- cannot be NAMED from a script on this build.

Note what this is NOT. It is not "the fix is a string name": that was ruled out before the probe,
and the probe confirms it from the other side -- a string is rejected too. And it is not "the
ordinals 4..62 are the problem": SurfaceType1 is just as unreachable as SurfaceType4. It is a
name-visibility wall, and no encoding gets through it.

WHAT THIS SCRIPT THEREFORE DOES, and why it is worth running at all
==================================================================
One of the six IS reachable: PM_GN_Default, whose whole purpose is to be the project's own
deliberate answer for a surface with no material. Today that answer comes from the engine's
transient NewObject (UnrealEngine.cpp:3681), whose SurfaceType is zero-initialised by accident.
The footstep bus resolves to the same value either way -- the game sounds the same -- but after
this change the fallback is a committed asset with a declared ordinal rather than an accident of
construction order. That is a small, real improvement and it is the only part of JOB 3 that
Python can deliver.

The five unreachable ones are NOT authored as near-misses. Writing five assets that all carry
SurfaceType_Default would produce six files of which five lie: each would read back as
WetConcrete, each would look like a distinct surface in the Content Browser, and a footstep bus
with five identical decoys is harder to reason about than one asset and a written-down blocker.

RECEIPT: _staging/w10_physmat_default.json
STRICT OWNERSHIP: writes exactly one asset, /Game/GrandpaNight/PhysicalMaterials/PM_GN_Default.
Never touches Config/, never touches a .umap, never touches Source/.
"""
import json
import os
import sys
import traceback

import unreal

PKG_PATH = "/Game/GrandpaNight/PhysicalMaterials"
NAME = "PM_GN_Default"
ORDINAL = 0          # SurfaceType_Default, the only enumerator Python can name
SURFACE_TYPE_NAME = "SurfaceType_Default"
EXPECT = "WetConcrete"  # via the `default:` arm, GNAudioDirector.cpp:1388

OUT = r"E:/GNight/_staging/w10_physmat_default.json"
R = {"asset": None, "ordinal": ORDINAL, "surface_type_name": SURFACE_TYPE_NAME,
     "expect": EXPECT, "set": None, "read_back": None, "saved": False,
     "unreachable": ["PM_GN_WetConcrete (SurfaceType1)",
                     "PM_GN_Gravel (SurfaceType2)",
                     "PM_GN_MetalGrate (SurfaceType3)",
                     "PM_GN_NegCtrl_NoSurface (SurfaceType_Default)",
                     "PM_GN_NegCtrl_UnmappedSlot (SurfaceType4)"],
     "blocker": "EPhysicalSurface enumerators other than SurfaceType_Default are UMETA(Hidden) "
                "(ChaosEngineInterface.h:22-85) and are not emitted into the Python stub; the "
                "binding's nativizer rejects int and str alike. Measured, with a positive control.",
     "errors": []}


def log(m):
    print(str(m))
    sys.stdout.flush()


def main():
    log("=" * 74)
    log("authoring the ONE reachable UPhysicalMaterial: %s" % NAME)
    log("=" * 74)

    value = getattr(unreal.PhysicalSurface, "SURFACE_TYPE_DEFAULT", None)
    if value is None:
        log("UNVERIFIED - unreal.PhysicalSurface.SURFACE_TYPE_DEFAULT is absent. Wrote nothing.")
        R["errors"].append("no SURFACE_TYPE_DEFAULT enumerator")
        with open(OUT, "w") as fh:
            json.dump(R, fh, indent=1)
        return 2
    log("  encoding: unreal.PhysicalSurface.SURFACE_TYPE_DEFAULT (the only one that exists here)")
    log("  the plan's ordinal for it: %d -> %s" % (ORDINAL, EXPECT))

    path = "%s/%s" % (PKG_PATH, NAME)
    R["asset"] = path
    try:
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            asset = unreal.EditorAssetLibrary.load_asset(path)
            log("  exists, updating in place")
        else:
            tools = unreal.AssetToolsHelpers.get_asset_tools()
            asset = tools.create_asset(NAME, PKG_PATH, unreal.PhysicalMaterial,
                                       unreal.PhysicalMaterialFactoryNew())
        if asset is None:
            raise RuntimeError("create_asset returned None")

        asset.set_editor_property("surface_type", value)
        back = asset.get_editor_property("surface_type")
        R["read_back"] = str(back)
        log("  read back: %r" % back)
        # A property that silently did not take is exactly the failure this whole exercise exists
        # to prevent, and from outside it looks identical to success.
        #
        # THE ORDINAL IS NOT int(enum). `int()` on the wrapper does NOT yield the ordinal -- the
        # first run of this script raised "readback <PhysicalSurface.SURFACE_TYPE_DEFAULT: 0> !=
        # intended 0", which is the script disagreeing with itself about a value it had just
        # printed correctly. The enum type exposes `.value` (measured in
        # w10_probe_surfacetype2.py: dir(unreal.PhysicalSurface) contains `value`), so that is
        # read first and int() is only the fallback. Both are recorded.
        back_i = None
        how = ""
        try:
            back_i = int(back.value)
            how = "back.value"
        except Exception:  # noqa: BLE001
            try:
                back_i = int(back)
                how = "int(back)"
            except Exception:  # noqa: BLE001
                how = "UNREADABLE"
        log("  ordinal via %s -> %r" % (how, back_i))
        R["read_back_via"] = how
        if back_i != ORDINAL:
            raise RuntimeError("readback %r (via %s) != intended %d - the property did not take"
                               % (back, how, ORDINAL))
        R["set"] = True
        log("  surface_type set and read back = %d  OK" % back_i)

        # Record the declared intent on the asset so the ordinal is legible in the Content Browser
        # instead of only in this script. Best-effort: an absent field must not fail the author.
        try:
            asset.set_editor_property("debug_color", unreal.LinearColor(0.0, 0.35, 0.0, 1.0))
            log("  debug_color set (visual marker, best effort)")
        except Exception as exc:  # noqa: BLE001
            log("  debug_color NOT set (%s) -- cosmetic, not load-bearing" % repr(exc)[:90])

        unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
        R["saved"] = True
        log("  saved %s" % path)
    except Exception as exc:  # noqa: BLE001
        R["errors"].append(repr(exc))
        log("  FAILED: %r" % exc)

    log("")
    log("NOT authored, and why -- these are the surfaces the footstep bus actually needs:")
    for u in R["unreachable"]:
        log("   %s" % u)
    log("")
    log("   %s" % R["blocker"])
    log("")
    log("   CONSEQUENCE FOR JOB 3: the number of DISTINCT surfaces a footstep can resolve to is")
    log("   still 1 (WetConcrete, via the `default:` arm). Authoring this asset makes the fallback")
    log("   deliberate; it does not add a surface. Adding Gravel or MetalGrate needs either C++ or")
    log("   a human in the editor's Physics asset picker. Reported, not worked around.")

    with open(OUT, "w") as fh:
        json.dump(R, fh, indent=1)
    log("")
    log("wrote %s" % OUT)
    return 0 if R["saved"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        log("RAISED")
        log(traceback.format_exc())
        sys.exit(1)
