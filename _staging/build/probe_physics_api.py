r"""probe_physics_api.py -- print the REAL 5.8 API surface for the physics path.

Found by hitting one: add_cloth_bodies.py called
    unreal.SkeletalMeshEditorSubsystem.get_num_bones(mesh)
and got `AttributeError: type object 'SkeletalMeshEditorSubsystem' has no attribute
'get_num_bones'`. That is the same species as the documented
`get_can_ever_affect_navigation` absence (AGENTS.md 2.5) -- so every name this lane uses is
PRINTED FIRST and then used, in the same session, instead of being carried in from a
document. A wrong-looking name that is never called reads exactly like a working one.

Writes nothing. Read-only by construction: it loads two assets and reads properties.
"""

import unreal


def dump(obj, title):
    names = [n for n in dir(obj) if not n.startswith("_")]
    unreal.log("[PROBE] %s: %d members" % (title, len(names)))
    for n in sorted(names):
        unreal.log("[PROBE]   %s" % n)


def main():
    unreal.log("[PROBE] world = %s" % unreal.EditorLevelLibrary.get_editor_world().get_name())

    dump(unreal.SkeletalMeshEditorSubsystem, "SkeletalMeshEditorSubsystem")

    # What does the skeletal mesh itself offer for bone counting / transforms?
    mesh = unreal.load_asset("/Game/GN_Character/GN_Grandpa")
    if mesh is None:
        unreal.log("[PROBE] GN_Grandpa did NOT load")
        return
    unreal.log("[PROBE] mesh loaded: %s" % mesh.get_name())
    interesting = [n for n in dir(mesh) if not n.startswith("_") and
                   ("bone" in n.lower() or "skel" in n.lower() or "phys" in n.lower())]
    unreal.log("[PROBE] mesh bone/skel/phys members: %s" % ", ".join(sorted(interesting)))

    phys = unreal.load_asset("/Game/GN_Character/GN_Grandpa_PhysicsAsset")
    if phys is None:
        unreal.log("[PROBE] GN_Grandpa_PhysicsAsset did NOT load")
        return
    unreal.log("[PROBE] phys loaded: %s" % phys.get_name())
    pnames = [n for n in dir(phys) if not n.startswith("_")]
    unreal.log("[PROBE] phys members (%d): %s" % (len(pnames), ", ".join(sorted(pnames))))

    bodies = phys.get_editor_property("skeletal_body_setups")
    unreal.log("[PROBE] body setups: %d" % len(bodies))
    for b in bodies:
        bn = b.get_editor_property("bone_name")
        unreal.log("[PROBE]   bone_name=%r" % (str(bn),))
        ag = b.get_editor_property("agg_geom")
        sp = ag.get_editor_property("sphyl_elems")
        unreal.log("[PROBE]     sphyl_elems=%d" % len(sp))
        for e in sp:
            c = e.get_editor_property("center")
            unreal.log("[PROBE]     R=%.3f L=%.3f center=(%.2f,%.2f,%.2f) name=%r" % (
                e.get_editor_property("radius"), e.get_editor_property("length"),
                c.x, c.y, c.z, str(e.get_editor_property("name"))))
        dm = b.get_editor_property("default_instance")
        unreal.log("[PROBE]     body_instance collision=%s response=%s" % (
            str(dm.get_editor_property("collision_enabled")),
            str(dm.get_editor_property("collision_profile_name"))))

    # Does the KAggregateGeom struct expose what reshape_bodies assumes?
    g = unreal.KAggregateGeom()
    unreal.log("[PROBE] KAggregateGeom members: %s" % ", ".join(
        sorted([n for n in dir(g) if not n.startswith("_")])))
    e = unreal.KSphylElem()
    unreal.log("[PROBE] KSphylElem members: %s" % ", ".join(
        sorted([n for n in dir(e) if not n.startswith("_")])))


if __name__ == "__main__":
    main()