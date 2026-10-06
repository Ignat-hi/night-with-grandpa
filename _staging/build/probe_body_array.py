r"""probe_body_array.py -- find how 5.8 Python exposes UPhysicsAsset's body setups.

Two names have now been REFUTED in this session rather than assumed:
  * SkeletalMeshEditorSubsystem.get_num_bones  -> AttributeError (60 members printed)
  * PhysicsAsset.get_editor_property('skeletal_body_setups') -> "Failed to find property"
The second one matters beyond this lane: _staging/build/run_cloth_collection_author.py:88
uses exactly that name inside its stage [1], so the staged Phase-B driver would throw there
before it ever reached AuthorClothAsset. Its try/except turns that into stage_fail, which
reads as "could not enumerate physics bodies" -- a message about the PHYSICS ASSET, issued
by a bug in the PROBE. Same species as the 0-from-a-null-array count.

So: try every plausible spelling, print which resolve, and print the resolved object's own
members. Nothing is written.
"""

import unreal

CANDIDATES = [
    "skeletal_body_setups", "SkeletalBodySetups", "body_setups", "BodySetups",
    "skeletal_body_setups_", "physics_body_setups",
]


def main():
    unreal.log("[PROBE] world = %s" % unreal.EditorLevelLibrary.get_editor_world().get_name())
    phys = unreal.load_asset("/Game/GN_Character/GN_Grandpa_PhysicsAsset")
    if phys is None:
        unreal.log("[PROBE] physics asset did NOT load")
        return

    resolved = None
    for name in CANDIDATES:
        try:
            v = phys.get_editor_property(name)
            unreal.log("[PROBE] OK  %-24s -> %s  len=%s" % (name, type(v).__name__,
                                                              (len(v) if hasattr(v, "__len__") else "n/a")))
            if hasattr(v, "__len__") and resolved is None:
                resolved = (name, v)
        except Exception as exc:
            unreal.log("[PROBE] NO  %-24s -> %s" % (name, str(exc)[:110]))

    if resolved is None:
        unreal.log("[PROBE] NO CANDIDATE RESOLVED. Stopping rather than guessing.")
        return

    name, arr = resolved
    unreal.log("[PROBE] using %s with %d entries" % (name, len(arr)))
    for b in arr:
        unreal.log("[PROBE]   type=%s" % type(b).__name__)
        bn = b.get_editor_property("bone_name")
        unreal.log("[PROBE]   bone_name=%r" % (str(bn),))
        ag = b.get_editor_property("agg_geom")
        sp = ag.get_editor_property("sphyl_elems")
        unreal.log("[PROBE]   sphyl_elems=%d" % len(sp))
        for e in sp:
            c = e.get_editor_property("center")
            r = e.get_editor_property("radius")
            ln = e.get_editor_property("length")
            unreal.log("[PROBE]     R=%s L=%s center=(%s,%s,%s)" % (r, ln, c.x, c.y, c.z))
        break

    # Constraint route as an independent cross-check on the count, so a 0 is never
    # mistaken for an empty asset.
    try:
        cons = phys.get_editor_property("constraints")
        unreal.log("[PROBE] constraints=%d (independent count cross-check)" % len(cons))
    except Exception as exc:
        unreal.log("[PROBE] constraints NO -> %s" % str(exc)[:110])

    # KSphylElem / KAggregateGeom surface, so the reshape uses real member names.
    e = unreal.KSphylElem()
    unreal.log("[PROBE] KSphylElem members: %s" % ", ".join(
        sorted([n for n in dir(e) if not n.startswith("_")])))
    g = unreal.KAggregateGeom()
    unreal.log("[PROBE] KAggregateGeom members: %s" % ", ".join(
        sorted([n for n in dir(g) if not n.startswith("_")])))


if __name__ == "__main__":
    main()