r"""probe_reach_bodies.py -- reach USkeletalBodySetup objects WITHOUT the protected array.

The array is closed: `PhysicsAsset.get_editor_property('SkeletalBodySetups')` returns
"Property 'SkeletalBodySetups' ... is protected", and every lowercase spelling returns
"Failed to find property" (6 spellings tried, 0 resolved). Two consequences, both real:

  * _staging/build/run_cloth_collection_author.py:88 cannot enumerate bodies from Python,
    so its stage [1] PHYSICS_MIN_BODIES gate is unreachable as staged -- not because the
    asset has too few bodies, but because the PROBE is closed. Its except branch reports
    that as "could not enumerate physics bodies", which points the reader at the asset.
  * Any reshape of the capsules is likewise unreachable through the array.

But the array being protected does not make the OBJECTS unreachable, and the objects are
where the writable properties live: UBodySetup::AggGeom is UPROPERTY(EditAnywhere)
(BodySetup.h:158) with no CPF_EditConst, and FKSphylElem's Radius/Length/Center are all
EditAnywhere (SphylElem.h:27-40). Only BoneName is closed, and only C++ can write it --
which is fine, because create_physics_asset already did that part.

So: find the body objects by walking the package's outer chain, print each one's bone_name
and capsule, and report whether they are writable. Writes nothing.
"""

import unreal


def main():
    unreal.log("[PROBE] world = %s" % unreal.EditorLevelLibrary.get_editor_world().get_name())
    phys = unreal.load_asset("/Game/GN_Character/GN_Grandpa_PhysicsAsset")
    if phys is None:
        unreal.log("[PROBE] physics asset did NOT load")
        return

    # Route 1: the documented object-graph walk.
    found = []
    try:
        objs = unreal.get_objects_with_outer(phys, True)
        unreal.log("[PROBE] get_objects_with_outer -> %d objects" % len(objs))
        for o in objs:
            unreal.log("[PROBE]   %s" % o.get_class().get_name())
            found.append(o)
    except Exception as exc:
        unreal.log("[PROBE] get_objects_with_outer NO -> %s" % str(exc)[:140])

    setups = [o for o in found if o.get_class().get_name() == "SkeletalBodySetup"]
    unreal.log("[PROBE] SkeletalBodySetup objects: %d" % len(setups))

    for b in setups:
        try:
            bn = b.get_editor_property("bone_name")
        except Exception as exc:
            unreal.log("[PROBE]   bone_name NO -> %s" % str(exc)[:90])
            bn = "?"
        unreal.log("[PROBE]   bone_name=%r" % (str(bn),))
        try:
            ag = b.get_editor_property("agg_geom")
            sp = ag.get_editor_property("sphyl_elems")
            unreal.log("[PROBE]     sphyl=%d" % len(sp))
            for e in sp:
                c = e.get_editor_property("center")
                unreal.log("[PROBE]       R=%.3f L=%.3f c=(%.2f,%.2f,%.2f)" % (
                    e.get_editor_property("radius"), e.get_editor_property("length"),
                    c.x, c.y, c.z))
        except Exception as exc:
            unreal.log("[PROBE]     agg NO -> %s" % str(exc)[:90])

    # Route 2: constraints, as an INDEPENDENT count so a 0 is never read as "empty asset".
    try:
        cons = phys.get_editor_property("constraints")
        names = []
        for c in cons:
            for cand in ("bone1_name", "bone2_name"):
                try:
                    names.append(str(c.get_editor_property(cand)))
                except Exception:
                    pass
        unreal.log("[PROBE] constraints=%d names=%s" % (len(cons), ",".join(sorted(set(names)))))
    except Exception as exc:
        unreal.log("[PROBE] constraints NO -> %s" % str(exc)[:140])


if __name__ == "__main__":
    main()