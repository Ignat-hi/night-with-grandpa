"""w113_sync.py -- is the mesh's bind chain disagreeing with its own skeleton?

THE MEASUREMENT THIS ACTS ON. w112 photographed the threat at component scale 1.0 from 500 cm with a
known camera pitch, so the drawn height is computable rather than guessed:

    camera      z = 159.28 cm, 500 cm from the actor, pitch +5.35 deg
    frame top   y = 75  ->  elevation 24.9 deg above axis  ->  z = 450.9 cm
    frame floor y = 545 ->  elevation  8.5 deg below axis  ->  z = 131.8 cm
    => the DRAWN figure spans 319 cm, with its feet 112 cm above the ground.

    the SAME frame's bones (get_socket_location) report:
    root z = 20.00, head z = 175.05  =>  the RIG spans 155 cm, standing on the ground.

So the renderer draws a 319 cm mesh around a 155 cm skeleton. 319 / 155 = 2.06, and 319 cm is the same
number w98 read from the asset's bounds and "fixed" by scaling the COMPONENT to 192/325.1 = 0.5906 --
which shrinks the rig to 91.6 cm and leaves the 2.06 ratio untouched. That is why the shipped build
looks wrong in a way no single number explained: the body is drawn half again as large as the bones
that drive it, so anything bone-driven (the Chaos cloak, the capsule, attack distance) sits inside a
mesh it does not match.

WHY THIS IS THE RIGHT SUSPECT AND NOT A GUESS. A skinned vertex is
    Sum_i w_i * (BoneMatrix_i * InvBindMatrix_i) * Vertex
and at the BIND pose BoneMatrix_i == BindMatrix_i, so the mesh must draw at exactly its imported size.
It draws 2.06x larger, which can only mean the inverse bind matrices disagree with the ref pose. The
mesh carries its OWN inline FReferenceSkeleton (BoneContainer.cpp:150 reads the MESH's, not the
USkeleton's), and `SetRefSkeleton` does not refresh the inverse bind matrices -- so a ref-pose repair
applied on the skeleton side leaves the mesh composing from a stale chain. That is precisely what
`SyncMeshRefSkeletonToSkeleton` exists for, and this project already wrote it for the cloth defect.

WHAT IT RECORDS, so the verdict is a measurement either way:
  * the asset's own bounds before and after (SkeletalMesh.get_bounds() -- the one bounds API Python
    does expose; the component-side `bounds*` properties do not exist, measured in w112);
  * the op's own stages and failures, verbatim;
  * whether the asset was actually re-saved.

If the bounds come back ~192 cm tall, the mesh and the rig now agree and w98's 0.5906 must go. If they
stay ~325 cm, the disagreement is not in the ref skeleton and the next step is a reimport, not another
offset.

Writes _staging/w113_sync.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w113_sync.json"
MESH = "/Game/GN_Character/GN_Grandpa_v43"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"

R = {"phase": "run", "errors": [], "mesh": MESH, "skeleton": SKEL}


def L(m):
    unreal.log("[W113] " + str(m))


def bounds_of(mesh):
    """The imported bounds, as the asset itself reports them. Extent is a half-size."""
    out = {}
    try:
        b = mesh.get_bounds()
        out["origin"] = [round(b.origin.x, 3), round(b.origin.y, 3), round(b.origin.z, 3)]
        out["box_extent"] = [round(b.box_extent.x, 3), round(b.box_extent.y, 3),
                             round(b.box_extent.z, 3)]
        out["sphere_radius"] = round(b.sphere_radius, 3)
        out["height_cm"] = round(b.box_extent.z * 2.0, 3)
        out["width_cm"] = round(b.box_extent.x * 2.0, 3)
        out["bottom_z_cm"] = round(b.origin.z - b.box_extent.z, 3)
        out["top_z_cm"] = round(b.origin.z + b.box_extent.z, 3)
    except Exception:
        import traceback
        out["error"] = traceback.format_exc()[-300:]
    return out


try:
    mesh = unreal.EditorAssetLibrary.load_asset(MESH)
    R["mesh_loaded"] = mesh is not None
    if mesh is not None:
        R["class"] = mesh.get_class().get_name()
        R["bounds_before"] = bounds_of(mesh)
        try:
            sk = mesh.get_editor_property("skeleton")
            R["mesh_skeleton"] = sk.get_path_name() if sk else None
        except Exception as e:
            R["mesh_skeleton"] = "err " + str(e)[:120]
        try:
            arr = mesh.get_editor_property("mesh_clothing_assets")
            R["clothing_before"] = [c.get_path_name() for c in arr] if arr else []
        except Exception as e:
            R["clothing_before"] = "err " + str(e)[:120]
        try:
            for i in range(3):
                m = mesh.get_material(i)
                R.setdefault("materials", {})[i] = m.get_path_name() if m else None
        except Exception as e:
            R["materials"] = "err " + str(e)[:120]
        L("BEFORE " + json.dumps(R["bounds_before"], default=str))
except Exception:
    import traceback
    R["errors"].append("load: " + traceback.format_exc()[-400:])

# ------------------------------------------------------------------ the ref-skeleton sync
if R.get("mesh_loaded"):
    failures = ""
    try:
        res = unreal.GNClothAuthorLibrary.sync_mesh_ref_skeleton_to_skeleton(MESH, SKEL)
        # A BlueprintCallable with an out-param can come back as the struct alone or as a tuple
        # (struct, failures). Handle both rather than assuming, because a silent misread here would
        # report "pass" for a call that refused.
        if isinstance(res, (list, tuple)):
            R["op_return"] = "tuple"
            R["op_result"] = str(res[0])
            R["op_failures"] = str(res[1]) if len(res) > 1 else ""
        else:
            R["op_return"] = type(res).__name__
            R["op_result"] = str(res)
    except Exception as e:
        R["op_error"] = str(e)[:600]
        L("SYNC RAISED " + str(e)[:400])
    L("SYNC " + json.dumps({k: v for k, v in R.items()
                            if k.startswith("op_")}, default=str)[:1200])

# ------------------------------------------------------------------ read it back off disk
try:
    unreal.EditorAssetLibrary.unload_asset(MESH)
except Exception:
    pass
try:
    mesh2 = unreal.EditorAssetLibrary.load_asset(MESH)
    if mesh2 is not None:
        R["bounds_after"] = bounds_of(mesh2)
        try:
            arr = mesh2.get_editor_property("mesh_clothing_assets")
            R["clothing_after"] = [c.get_path_name() for c in arr] if arr else []
        except Exception as e:
            R["clothing_after"] = "err " + str(e)[:120]
        L("AFTER " + json.dumps(R["bounds_after"], default=str))
except Exception:
    import traceback
    R["errors"].append("reload: " + traceback.format_exc()[-400:])

b0 = (R.get("bounds_before") or {}).get("height_cm")
b1 = (R.get("bounds_after") or {}).get("height_cm")
R["verdict"] = {"height_before_cm": b0, "height_after_cm": b1,
                "changed": (b0 is not None and b1 is not None and abs(b0 - b1) > 0.5),
                "still_taller_than_rig": (b1 is not None and b1 > 200.0)}

R["phase"] = "done"
L("VERDICT " + json.dumps(R["verdict"], default=str))

try:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
except Exception:
    import traceback
    unreal.log("[W113] write failed " + traceback.format_exc()[-300:])
