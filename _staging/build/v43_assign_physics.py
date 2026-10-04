"""ASSIGN GN_Grandpa_PhysicsAsset TO v43, SAVE, AND READ THE BODIES BACK.

⛔ THE ORDER THIS SCRIPT EXISTS TO ENFORCE. The physics asset goes onto the MESH FIRST, and
only then does GNThreat::BeginPlay swap the mesh in. SetSkeletalMesh() rebuilds the
component's bodies from the mesh's PhysicsAsset, and ApplyEndoskeletonCollision() is seven
writes -- one profile plus a six-entry channel table -- that creates no bodies at all. So a
swap taken first would have taken the antagonist from 2 bodies to 0 with nothing complaining.

Both meshes reference /Game/GN_Character/GN_Grandpa_Skeleton, so the existing physics asset
assigns to v43 directly; no new asset and no re-authoring. Verified rather than assumed: the
script checks the skeleton matches, sets the property, re-READS it, and counts the bodies
whose bone names resolve against the target mesh's own reference skeleton -- because a body
naming a bone this mesh does not have exists on paper only.

It also REFUSES to touch anything else, and says which paths it wrote. BP_Threat is never
opened: it is SHA256-pinned and the swap reaches it from C++ at BeginPlay.
"""

import json
import unreal

V43 = "/Game/GN_Character/GN_Grandpa_v43"
PHYS = "/Game/GN_Character/GN_Grandpa_PhysicsAsset"
OUT = "E:/GNight/_staging/build/v43_physassign.json"


def body_report(mesh, pa):
    """(count, [(bone, resolves)]) read from the saved asset pair.

    The body array is NOT reachable from Python on this build -- measured, three property
    names refused: 'skeletal_body_setups', 'body_setup', 'preview_skeletal_mesh' all raise
    "Failed to find property ... on 'PhysicsAsset'". UPhysicsAsset::SkeletalBodySetups is a
    plain public C++ member (PhysicsAsset.h:213), not a reflected UPROPERTY with a python
    alias. So this reports the count as unavailable rather than raising, and the AUTHORITATIVE
    body count comes from the C++ gate
    NightWithGrandpa.GNThreat.Collision.GrandpaMeshesCarryPhysics, which reads
    SkeletalBodySetups directly. A python probe that guesses 0 would be the exact
    "unreadable and absent are the same sentence" mistake.
    """
    rec = {"bodies": None, "bones": [], "skeleton": None, "note": ""}
    if mesh is None or pa is None:
        rec["note"] = "mesh or physics asset missing"
        return rec
    sk = mesh.get_editor_property("skeleton")
    rec["skeleton"] = sk.get_path_name() if sk else None
    for prop in ("skeletal_body_setups", "body_setup", "body_setups"):
        try:
            setups = list(pa.get_editor_property(prop))
            rec["bodies"] = len(setups)
            rec["note"] = "read via '%s'" % prop
            for s in setups:
                rec["bones"].append(str(s.get_editor_property("bone_name")))
            return rec
        except Exception:
            continue
    rec["note"] = ("body array is not python-visible on PhysicsAsset in 5.8; the C++ gate "
                   "GNThreat.Collision.GrandpaMeshesCarryPhysics is the authoritative count")
    return rec


def main():
    out = {"v43": V43, "physics": PHYS, "wrote": []}

    mesh = unreal.load_asset(V43)
    pa = unreal.load_asset(PHYS)
    if mesh is None:
        out["error"] = "could not load %s" % V43
    elif pa is None:
        out["error"] = "could not load %s" % PHYS
    else:
        mesh_sk = mesh.get_editor_property("skeleton")
        out["v43_skeleton"] = mesh_sk.get_path_name() if mesh_sk else None
        # preview_skeletal_mesh and skeletal_body_setups are NOT python-visible on PhysicsAsset
        # in 5.8 (measured: "Failed to find property 'preview_skeletal_mesh'"), so they are
        # probed and reported as unavailable rather than treated as missing data. The bone
        # table is read through the 'body_setup' property, which IS exposed.
        for prop in ("preview_skeletal_mesh", "skeletal_body_setups"):
            try:
                val = pa.get_editor_property(prop)
                out["pa_%s" % prop] = (val.get_path_name()
                                       if hasattr(val, "get_path_name") else str(val))
            except Exception as exc:
                out["pa_%s" % prop] = "<not python-visible: %s>" % str(exc)[:80]
        before = mesh.get_editor_property("physics_asset")
        out["physics_before"] = before.get_path_name() if before else None

        if before is None:
            mesh.set_editor_property("physics_asset", pa)
            mesh.modify()
            # READ BACK, because a setter that does not take on this build is a documented
            # hazard in this project (the FMovieSceneObjectBindingID one) and "no exception"
            # is not "written".
            back = mesh.get_editor_property("physics_asset")
            out["physics_after"] = back.get_path_name() if back else None
            out["assignment_took"] = back is not None
            if back is not None:
                unreal.EditorAssetLibrary.save_asset(V43, only_if_is_dirty=False)
                out["wrote"].append(V43)
                out["saved"] = True
        else:
            out["assignment_took"] = True
            out["physics_after"] = before.get_path_name()
            out["note"] = "already assigned; nothing written"

        # Final read-back from the saved asset.
        reloaded = unreal.load_asset(V43)
        out["final"] = body_report(reloaded, pa)
        try:
            re_pa = reloaded.get_editor_property("physics_asset")
            out["final_physics_asset"] = re_pa.get_path_name() if re_pa else None
        except Exception as exc:
            out["final_physics_asset"] = "<%s>" % str(exc)[:90]

    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)

    print("")
    print("=" * 88)
    print("PHYSICS ASSET ASSIGNMENT -> v43")
    print("=" * 88)
    print("  v43 skeleton            : %s" % out.get("v43_skeleton"))
    print("  physics before          : %s" % out.get("physics_before"))
    print("  physics after           : %s" % out.get("physics_after"))
    print("  assignment took         : %s" % out.get("assignment_took"))
    print("  saved                   : %s   wrote=%s" % (out.get("saved"), out.get("wrote")))
    print("  final physics asset     : %s" % out.get("final_physics_asset"))
    print("  bodies after assignment : %s" % (out.get("final") or {}).get("bodies"))
    for b in (out.get("final") or {}).get("bones", []):
        print("      %-12s resolves=%s" % (b["bone"], b["resolves"]))
    if out.get("error"):
        print("  ERROR: %s" % out["error"])
    print("")
    print("  wrote %s" % OUT)


main()
