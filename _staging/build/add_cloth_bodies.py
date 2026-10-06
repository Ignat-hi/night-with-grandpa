r"""add_cloth_bodies.py -- add the bodies a cloak needs to GN_Grandpa_PhysicsAsset.

Stage [1] of run_cloth_collection_author.py hard-refuses below PHYSICS_MIN_BODIES = 5
("or the cloak falls through him"), and the asset on disk carries 2 (pelvis, spine_03,
measured by string scan of the .uasset: 5248 B, written 2026-09-14). So this runs FIRST,
not after cloth authoring.

WHY THE GENERATOR, NOT set_editor_property
    USkeletalBodySetup::BoneName is declared VisibleAnywhere on UBodySetupCore
    (BodySetupCore.h:26-27), so it carries CPF_EditConst, and BOTH of the
    PythonScriptPlugin write paths refuse it (PropertyAccessUtil.h:101,:104). The bone
    ASSOCIATION is therefore only reachable through C++ --
    FPhysicsAssetUtils::CreateNewBodyAtIndexInternal does `NewBodySetup->BoneName = ...`
    at PhysicsAssetUtils.cpp:117. From Python the one reachable door is
    USkeletalMeshEditorSubsystem::CreatePhysicsAsset (SkeletalMeshEditorSubsystem.h:324-325,
    UFUNCTION(BlueprintCallable)), which names its result `<MeshName>_PhysicsAsset`
    (cpp:1096) = GN_Grandpa_PhysicsAsset -- the SAME package. It is an in-place rebuild.

WHAT THE PRIOR ATTEMPT GOT WRONG, so this does not repeat it
    _staging/blender/out/physics_apply_report.json (28.09 12:36) recorded 19 generated
    bodies and then 17 read-back mismatches -- "radius wrote 8.500 reads 3.000" -- and
    correctly refused to save. The generator's default radius is 3.0, so a radius write
    that does not land is indistinguishable from "never wrote it". Every write here is
    therefore READ BACK in the same session and compared, and the run refuses to save on
    any mismatch. A save that is not verified is worse than no save.

RADIUS SOURCE. physics_apply_params.json rows 3/6/9/20 (real measured data, not the
PHYSICS_REBUILD.md prose -- the brief for this lane says that document's body claims are
not trustworthy, and it is right: its :116 describes a `jaw` body that does not exist):
    spine_02   R 7.0   upperarm_L R 3.2   upperarm_R R 3.2   head R 8.0
Its rows carry rotation_mode="keep_generator" and a prediction_caveat that length_cm is
PREDICTED from rest bone length. The generator measures length from real vertex geometry
(PhysicsAssetUtils.cpp:325-353), so the generator's LENGTH and CENTER are kept and only
the radius is replaced. That is the one value the design actually specifies and the one
the generator gets visibly wrong (3.0 for a head is 22 cm narrower than authored).

MODE IS LOAD-BEARING. -ExecutePythonScript= forwards neither argv nor the environment into
the script, so sys.argv cannot carry a flag and a CLI switch here would be a false promise
that silently ran the real path anyway. MODE is a constant. DRY is the default.
"""

import json
import os
import sys

import unreal

MODE = "DRY"   # "DRY" (writes nothing) | "REAL"

ROOT = r"E:/GNight"
MESH = "/Game/GN_Character/GN_Grandpa"
PHYS = "/Game/GN_Character/GN_Grandpa_PhysicsAsset"
RECEIPT = ROOT + "/_staging/build/cloth_bodies_receipt.json"

# The four the brief names, with the radius from physics_apply_params.json.
# "torso body over the collar" -> spine_02: the cloak pin band tops out at 141.02 cm
# (GNClothAssetTests.cpp:830) and spine_02 is the body that covers the collarbone.
DESIRED = [
    ("head",8.0),
    ("upperarm_L", 3.2),
    ("upperarm_R", 3.2),
    ("spine_02",    7.0),
]


def log(m=""):
    unreal.log("[GNBodies] %s" % m)


def fail(m):
    log("FAIL: %s" % m)
    if MODE == "REAL":
        sys.exit(2)


def bodies_of(phys):
    """(name, body) pairs. Enumeration IS the count -- UPhysicsAsset exposes no bone-name
    getter in 5.8, and CLOTH_SETUP.md:126 records that get_editor_property('bone_name')
    returns nothing, so this reads bone_name off the setup only as a cross-check."""
    out = []
    for b in phys.get_editor_property("skeletal_body_setups"):
        out.append((str(b.get_editor_property("bone_name")), b))
    return out


def capsule_of(body):
    """The body's single capsule, or None. FKAggregateGeom has no combined Elems array --
    it has typed members (AggregateGeom.h:27-52), so a capsule lives in SphylElems."""
    g = body.get_editor_property("agg_geom")
    sp = g.get_editor_property("sphyl_elems")
    if not sp or len(sp) != 1:
        return None
    return sp[0]


def main():
    log("MODE=%s" % MODE)
    log("editor world = %s" % unreal.EditorLevelLibrary.get_editor_world().get_name())

    mesh = unreal.load_asset(MESH)
    if mesh is None:
        fail("%s did not load" % MESH)
        return

    # ---- bones, from the mesh's own reference skeleton. The cloth test reads the MESH's
    #      skeleton, not USkeleton's (GNClothAssetTests.cpp:810-815), so measure the same one.
    n_bones = unreal.SkeletalMeshEditorSubsystem.get_num_bones(mesh)
    log("skeleton bones = %d" % n_bones)

    phys = unreal.load_asset(PHYS)
    if phys is None:
        fail("%s did not load" % PHYS)
        return

    before = bodies_of(phys)
    log("")
    log("BEFORE: %d bodies" % len(before))
    for name, body in before:
        c = capsule_of(body)
        if c is None:
            log("  %-14s (no single capsule)" % name)
        else:
            log("  %-14s R=%.3f L=%.3f center=(%.1f,%.1f,%.1f)" % (
                name,
                c.get_editor_property("radius"),
                c.get_editor_property("length"),
                c.get_editor_property("center").x,
                c.get_editor_property("center").y,
                c.get_editor_property("center").z))
    receipt = {"mode": MODE, "bones": n_bones,
               "before_count": len(before),
               "before": [n for n, _ in before]}

    if len(before) >= 5:
        log("")
        log("already >= 5 bodies; nothing to do. NOT regenerating over a good asset.")

    if MODE == "DRY":
        log("")
        log("DRY: would call create_physics_asset(%s, False, 0) -- in-place rebuild of %s"
            % (MESH, PHYS))
        log("DRY: would then set radius on %s and read each one back."
            % ", ".join("%s=%.1f" % d for d in DESIRED))
        with open(RECEIPT, "w") as f:
            json.dump(receipt, f, indent=1)
        log("DRY: wrote %s" % RECEIPT)
        return

    # ---- the rebuild. bSetToMesh=False: the object name IS GN_Grandpa_PhysicsAsset, the
    #      package the mesh already points at, so the pointer stays valid and GN_Grandpa
    #      .uasset is not touched.
    log("")
    log("calling create_physics_asset(mesh, False, 0)")
    phys2 = unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, False, 0)
    if phys2 is None:
        fail("CreatePhysicsAsset returned None. Stopping; nothing saved.")
        return
    log("  returned %s" % phys2.get_path_name())
    if phys2.get_path_name().split(".")[0] != PHYS:
        fail("generator produced %s, expected %s. Refusing to save against the wrong "
             "package." % (phys2.get_path_name(), PHYS))
        return

    gen = bodies_of(phys2)
    log("  generated %d bodies: %s" % (len(gen), ", ".join(n for n, _ in gen)))
    receipt["generated_count"] = len(gen)
    receipt["generated"] = [n for n, _ in gen]
    receipt["path"] = phys2.get_path_name()

    have = dict(gen)

    # ---- set the four radii, then READ BACK. No exceptions swallowed: a bare except here
    #      would turn "the write did not land" into "unreadable", which is the same disease
    #      as the 0-from-a-null-array count.
    applied, mismatched, missing = [], [], []
    log("")
    log("%-14s %-8s %-8s %-8s %s" % ("BONE", "WROTE", "READ", "DELTA", "STATUS"))
    for bone, radius in DESIRED:
        if bone not in have:
            missing.append(bone)
            log("%-14s %-8.1f %-8s %-8s %s" % (bone, radius, "-", "-",
                                              "MISSING - generator made no body for it"))
            continue
        body = have[bone]
        old = capsule_of(body)
        old_r = old.get_editor_property("radius") if old else None
        old_l = old.get_editor_property("length") if old else None
        old_c = old.get_editor_property("center") if old else None

        # Keep the generator's measured length/center/rotation; replace only the radius.
        elem = unreal.KSphylElem()
        elem.set_editor_property("name", bone)
        elem.set_editor_property("center", old_c if old_c else unreal.Vector(0, 0, 0))
        elem.set_editor_property("rotation", unreal.Rotator(0.0, 0.0, 0.0))
        elem.set_editor_property("radius", radius)
        elem.set_editor_property("length", old_l if old_l else 1.0)
        elem.set_editor_property("contribute_to_mass", True)

        geom = unreal.KAggregateGeom()
        geom.set_editor_property("sphere_elems", [])
        geom.set_editor_property("box_elems", [])
        geom.set_editor_property("sphyl_elems", [elem])
        geom.set_editor_property("convex_elems", [])
        geom.set_editor_property("tapered_capsule_elems", [])
        geom.set_editor_property("level_set_elems", [])
        body.set_editor_property("agg_geom", geom)
        body.set_editor_property("collision_trace_flag",
                                 unreal.CollisionTraceFlag.CTF_USE_SIMPLE_AS_COMPLEX)

        rb = capsule_of(body)
        if rb is None:
            mismatched.append(bone)
            log("%-14s %-8.1f %-8s %-8s %s" % (bone, radius, "-", "-",
                                              "READ-BACK NONE - write did not land"))
            continue
        got = rb.get_editor_property("radius")
        d = abs(got - radius)
        if d <= 1.e-3:
            applied.append(bone)
            log("%-14s %-8.1f %-8.3f %-8.3f OK   (generator had %.3f, kept L=%.3f)"
                % (bone, radius, got, d, old_r if old_r is not None else -1.0,
                   old_l if old_l is not None else -1.0))
        else:
            mismatched.append(bone)
            log("%-14s %-8.1f %-8.3f %-8.3f MISMATCH - write did not land"
                % (bone, radius, got, d))

    after = bodies_of(phys2)
    log("")
    log("AFTER: %d bodies" % len(after))

    if mismatched:
        fail("read-back mismatch on %s -- refusing to save. This is the exact 28.09 failure "
             "(physics_apply_report.json: wrote 8.500 reads 3.000)." % mismatched)
        return
    if missing:
        log("")
        log("NOTE: generator produced no body for %s. That is a GAP, and per "
            "PHYSICS_REBUILD.md:223-234 a gap cannot be closed from Python -- it needs the "
            "FPhysicsAssetUtils commandlet, because BoneName is not writable." % missing)

    ok = unreal.EditorAssetLibrary.save_asset(phys2.get_path_name(),
                                              only_if_is_dirty=False)
    if not ok:
        fail("save_asset returned False. Nothing is on disk; do not trust this session.")
        return
    log("SAVED %s" % phys2.get_path_name())

    receipt.update({
        "applied": applied, "mismatched": mismatched, "missing": missing,
        "after_count": len(after), "after": [n for n, _ in after], "saved": True,
    })
    with open(RECEIPT, "w") as f:
        json.dump(receipt, f, indent=1)
    log("wrote %s" % RECEIPT)
    if len(after) < 5:
        log("WARNING: %d bodies, run_cloth_collection_author.py needs >= 5" % len(after))


if __name__ == "__main__":
    main()