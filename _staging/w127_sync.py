"""w127_sync.py -- repair the mesh's INLINE ref pose so its root bone is no longer 100x.

THE MEASUREMENT THIS ACTS ON (testrun_w126_grandpa_nullrhi_nullrhi.log.copy:3612-3614):

    rawall: GN_Endo:s100.0,100.0,100.0/t0      (all other 24 bones s1.0)
    refbone scale gate: max_abs_scale_minus_one=9.900e+01 bones_not_one=1 of 25
    pin seats: n=128 mean_err=2648.6cm max_err=2773.7cm

Two gates in `GrandpaNight.Cloth.SimStaysFiniteAndBounded` are red and both read the SAME number: the
root bone `GN_Endo` carries scale 100 while the other 24 are exactly 1.0, and the 128 infinite-mass
pins are then seated 26.5 m from where they belong (2648.6 cm ~= 100 x 26.5 cm). The pins are placed
through the ref bone's frame, so a 100x root scale is a 100x pin offset; the skinned RENDER is
unaffected because `BoneMatrix * InvBindMatrix` cancels when both sides carry the same 100x. That is
why this can be invisible on screen and still be a real defect.

WHERE IT CAME FROM. w116's in-place reimport fixed the geometry (325.107 -> 192.054 cm) but imported
with scene-unit conversion, which expresses the metre-space rig as a scale of 100 on the root instead
of baking centimetres into the ref pose. w113 ran this same repair BEFORE the reimport and correctly
found nothing to do -- its `before` stage read `root_scale_x = 1.000000` on the old 325 cm asset. The
repair is only meaningful against the asset as it is now.

WHY IT IS SAFE. `SyncMeshRefSkeletonToSkeleton` refuses on three conditions before writing anything:
bone count, per-bone name + parent, and a source skeleton whose own ref pose is not all scale 1.0.
The shared `GN_Grandpa_Skeleton` passed that last check in w113 (`skeleton_bones_with_scale_not_one=0`)
and the asset is byte-backed-up below, so the failure mode is "no change", not "broken rig".

WHAT IT PROVES. The op's own `before`/`after` stages report the scale counts off the asset, so the
verdict is a measurement either way, and the bounds are re-read after the save to catch a copy that
moved the geometry.

Read-only apart from the repair itself. Writes _staging/w127_sync.json.
"""

import unreal
import json
import os
import shutil

REPORT = r"E:/GNight/_staging/w127_sync.json"
BACKUP = r"E:/GNight/_staging/backup/GN_Grandpa_v43.uasset.w127bak"
MESH = "/Game/GN_Character/GN_Grandpa_v43"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"

R = {"phase": "start", "errors": [], "mesh": MESH, "skeleton": SKEL}


def bounds_of(sm):
    try:
        b = sm.get_bounds()
        o, e = b.origin, b.box_extent
        return {"origin": [round(o.x, 3), round(o.y, 3), round(o.z, 3)],
                "box_extent": [round(e.x, 3), round(e.y, 3), round(e.z, 3)],
                "height_cm": round(e.z * 2.0, 3),
                "bottom_z_cm": round(o.z - e.z, 3),
                "top_z_cm": round(o.z + e.z, 3)}
    except Exception as ex:
        return "err " + str(ex)[:150]


def clothing_of(sm):
    try:
        a = sm.get_editor_property("mesh_clothing_assets")
        return [c.get_name() for c in a] if a else []
    except Exception as ex:
        return "err " + str(ex)[:120]


def main():
    sm = unreal.load_asset(MESH)
    if sm is None:
        R["errors"].append("mesh load returned None")
        R["phase"] = "failed"
        return

    R["bounds_before"] = bounds_of(sm)
    R["clothing_before"] = clothing_of(sm)
    unreal.log("[W127] before bounds=%s clothing=%s"
               % (json.dumps(R["bounds_before"]), json.dumps(R["clothing_before"])))

    # ---- backup, from the on-disk package, before the asset is modified --------------------
    try:
        src = unreal.Paths.convert_relative_path_to_full(unreal.PackageName.get_short_name(MESH))
        disk = (unreal.Paths.project_content_dir().rstrip("/") + "/GN_Character/GN_Grandpa_v43.uasset")
        os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
        shutil.copy2(disk, BACKUP)
        R["backup"] = {"from": disk, "to": BACKUP, "bytes": os.path.getsize(BACKUP)}
    except Exception as ex:
        R["errors"].append("backup: " + str(ex)[:200])

    # ---- the repair -----------------------------------------------------------------------
    try:
        res = unreal.GNClothAuthorLibrary.sync_mesh_ref_skeleton_to_skeleton(MESH, SKEL)
        if isinstance(res, (list, tuple)):
            R["op_return"] = "tuple"
            R["op_result"] = str(res[0])
            R["op_failures"] = str(res[1]) if len(res) > 1 else ""
        else:
            R["op_return"] = type(res).__name__
            R["op_result"] = str(res)
    except Exception as ex:
        R["op_return"] = "raised"
        R["errors"].append("sync: " + str(ex)[:300])
    unreal.log("[W127] op=" + str(R.get("op_result"))[:2500])

    # ---- save + re-read -------------------------------------------------------------------
    try:
        ok = unreal.EditorAssetLibrary.save_asset(MESH, only_if_is_dirty=False)
        R["saved"] = str(ok)
    except Exception as ex:
        R["saved"] = "err " + str(ex)[:200]

    sm2 = unreal.load_asset(MESH)
    R["bounds_after"] = bounds_of(sm2) if sm2 else None
    R["clothing_after"] = clothing_of(sm2) if sm2 else None
    try:
        R["on_disk_bytes"] = os.path.getsize(
            unreal.Paths.project_content_dir().rstrip("/") + "/GN_Character/GN_Grandpa_v43.uasset")
    except Exception:
        pass
    unreal.log("[W127] after bounds=%s clothing=%s saved=%s"
               % (json.dumps(R["bounds_after"]), json.dumps(R["clothing_after"]), R.get("saved")))

    R["phase"] = "failed" if R["errors"] else "done"


try:
    main()
except Exception:
    import traceback
    R["errors"].append(traceback.format_exc()[-1500:])
    R["phase"] = "failed"
finally:
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(R, indent=1, default=str))
    unreal.log("[W127] wrote " + REPORT)
