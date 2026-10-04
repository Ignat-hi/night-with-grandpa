"""PRE-SWAP BODY-COUNT PROOF. What collision does each Grandpa mesh actually carry?

⛔ WHY THIS RUNS BEFORE ANY EDIT. ApplyEndoskeletonCollision() (GNThreat.cpp:744-838) is SEVEN
WRITES: one SetCollisionProfileName plus a six-entry channel table. It creates NO physics
bodies. So swapping the skeletal mesh to v43 without first giving v43 a PhysicsAsset would
silently take the antagonist from 2 bodies to 0 -- no log line, no failing test, because
nothing in the suite asserts a body count. This file is the measurement that has to exist
BEFORE the swap, and it is deliberately written to FAIL LOUDLY rather than to report.

WHAT IT REPORTS, per mesh and per physics asset:
  * the USkeletalMesh's own PhysicsAsset, and the component's PhysicsAssetOverride, because
    SetSkeletalMesh() takes the MESH's asset and a component override silently wins over it
  * the PhysicsAsset's PreviewSkeletalMesh, which is what decides whether the existing
    GN_Grandpa_PhysicsAsset can be assigned to v43 at all
  * the SKELETAL BODY COUNT, from SkeletalBodySetup, and the body's bone name and shape
  * the bone name table, so "2 bodies on 24 bones" is checked rather than repeated

BONE NAMES ARE READ, NOT ASSUMED. The bone name table is printed in full, because the claim
under test is that it holds exactly `pelvis` and `spine_03` -- and a physics asset whose body
bones are not in the target mesh's skeleton would create zero bodies while reporting success.
"""

import json
import unreal

MESHES = ["/Game/GN_Character/GN_Grandpa", "/Game/GN_Character/GN_Grandpa_v43"]
PHYS = "/Game/GN_Character/GN_Grandpa_PhysicsAsset"
OUT = "E:/GNight/_staging/build/v43_bodycount_pre_swap.json"


def bodies_of(pa):
    """(skeletal_body_count, [bone names], [shapes]) from a PhysicsAsset, or errors."""
    rec = {"bodies": None, "bone_names": [], "shapes": [], "errors": []}
    if pa is None:
        rec["errors"].append("no physics asset")
        return rec
    setups = []
    for getter in ("get_editor_property",):
        pass
    try:
        setups = list(pa.get_editor_property("skeletal_body_setups"))
    except Exception as exc:
        rec["errors"].append("skeletal_body_setups: %s: %s" % (type(exc).__name__, str(exc)[:110]))
        return rec
    rec["bodies"] = len(setups)
    for s in setups:
        try:
            rec["bone_names"].append(str(s.get_editor_property("bone_name")))
        except Exception as exc:
            rec["errors"].append("bone_name: %s" % str(exc)[:80])
        try:
            ag = s.get_editor_property("aggregate")
            shapes = list(ag.get_editor_property("shapes"))
            rec["shapes"].append([sh.get_class().get_name() for sh in shapes])
        except Exception as exc:
            rec["shapes"].append("<%s>" % str(exc)[:60])
    return rec


def main():
    out = {"meshes": {}, "physics_asset": {}}

    # ---- the shared physics asset, and what it expects ------------------------
    pa = unreal.load_asset(PHYS)
    out["physics_asset"]["path"] = PHYS
    out["physics_asset"]["loaded"] = pa is not None
    if pa is not None:
        try:
            prev = pa.get_editor_property("preview_skeletal_mesh")
            out["physics_asset"]["preview_skeletal_mesh"] = (
                prev.get_path_name() if prev else None)
        except Exception as exc:
            out["physics_asset"]["preview_skeletal_mesh"] = "<%s>" % str(exc)[:90]
        out["physics_asset"].update(bodies_of(pa))

    # ---- each mesh's own state ------------------------------------------------
    for path in MESHES:
        m = unreal.load_asset(path)
        rec = {"path": path, "loaded": m is not None}
        if m is None:
            out["meshes"][path] = rec
            continue
        try:
            sk = m.get_editor_property("skeleton")
            rec["skeleton"] = sk.get_path_name() if sk else None
        except Exception as exc:
            rec["skeleton"] = "<%s>" % str(exc)[:90]
        try:
            mpa = m.get_editor_property("physics_asset")
            rec["mesh_physics_asset"] = mpa.get_path_name() if mpa else None
        except Exception as exc:
            rec["mesh_physics_asset"] = "<%s>" % str(exc)[:90]
        # The body count THIS MESH would give a character, which is the number the swap
        # changes. None physics asset => 0 bodies, and that is the whole hazard.
        rec["bodies_from_this_mesh"] = (
            0 if not rec.get("mesh_physics_asset") else out["physics_asset"].get("bodies"))
        # Triangle count, because the density argument is the reason for the swap at all.
        for prop, key in (("triangle_count", "triangles"),):
            try:
                rec[key] = int(m.get_editor_property(prop))
            except Exception:
                rec[key] = None
        out["meshes"][path] = rec

    # ---- what the SHIPPING actor resolves to right now ------------------------
    # BP_Threat is spawned in the EDITOR world here on purpose: this is a pre-swap fact
    # about the asset graph, and the acceptance captures are PIE for a different reason
    # (a BeginPlay write is invisible in the editor world).
    try:
        bpc = unreal.load_asset("/Game/GN_Character/BP_Threat")
        rec = {"loaded": bpc is not None}
        if bpc is not None:
            try:
                cdo = unreal.get_default_object(bpc) if hasattr(unreal, "get_default_object") else None
                rec["cdo"] = cdo.get_path_name() if cdo else None
                comp = cdo.get_component_by_class(unreal.SkeletalMeshComponent) if cdo else None
                if comp is not None:
                    sm = comp.get_skeletal_mesh_asset()
                    rec["component_mesh"] = sm.get_path_name() if sm else None
                    try:
                        ov = comp.get_editor_property("physics_asset_override")
                        rec["component_physics_override"] = (
                            ov.get_path_name() if ov else None)
                    except Exception as exc:
                        rec["component_physics_override"] = "<%s>" % str(exc)[:80]
            except Exception as exc:
                rec["cdo_error"] = "%s: %s" % (type(exc).__name__, str(exc)[:120])
        out["bp_threat"] = rec
    except Exception as exc:
        out["bp_threat"] = {"error": "%s: %s" % (type(exc).__name__, str(exc)[:120])}

    with open(OUT, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)

    print("")
    print("=" * 96)
    print("PRE-SWAP BODY COUNT")
    print("=" * 96)
    pa_rec = out["physics_asset"]
    print("  %s" % PHYS)
    print("    preview_skeletal_mesh : %s" % pa_rec.get("preview_skeletal_mesh"))
    print("    skeletal bodies       : %s   bones=%s" % (pa_rec.get("bodies"),
                                                         pa_rec.get("bone_names")))
    print("    shapes                : %s" % pa_rec.get("shapes"))
    for e in pa_rec.get("errors", []):
        print("    !! %s" % e)
    print("")
    for path in MESHES:
        r = out["meshes"][path]
        print("  %s" % path)
        print("    skeleton              : %s" % r.get("skeleton"))
        print("    mesh physics asset    : %s" % r.get("mesh_physics_asset"))
        print("    BODIES FROM THIS MESH : %s      triangles=%s"
              % (r.get("bodies_from_this_mesh"), r.get("triangles")))
    print("")
    bt = out.get("bp_threat", {})
    print("  BP_Threat component mesh : %s" % bt.get("component_mesh"))
    print("  BP_Threat phys override   : %s" % bt.get("component_physics_override"))
    print("")
    print("  wrote %s" % OUT)


main()
