"""w224_allkin.py -- DIAGNOSTIC: pin every cloth particle to its animated position.

WHY THIS IS THE DECISIVE EXPERIMENT. Two very different defects produce the same picture:

  (a) the sheet's ANIMATED (skinned) positions do not coincide with the cape's skinned
      positions -- i.e. the sheet is bound to the wrong bones, or lives in the wrong space.
      Then the constraint family is doing its job and the cape is dragged to the wrong place.

  (b) the sheet's animated positions are right, but the DYNAMIC particles drift away from them
      (tethers with geodesic reference lengths up to 103.5 cm, w212) and drag the mapped cape
      vertices with them.

MaxDistance = Low + weight * (High - Low) centimetres, and a resolved distance below
KinematicDistanceThreshold (0.1 cm, ClothTetherData.h:32) pins that particle to the animation
(ClothGeometryTools.cpp:1820-1829). Setting Low = High = 0 therefore pins ALL 5153 particles.

  * needles GONE  -> (b): the animation is right and only the dynamic motion is wrong.
  * needles STAY  -> (a): the sheet's own animated positions are wrong, and no amount of
                     constraint tuning can fix it.

This is a DIAGNOSTIC, not the shipped state: a fully kinematic cape has no secondary motion.
The previous budget (0..12 cm) is restored by `w223_maxdistance.py`, and the pre-change asset is
`_staging/backup/CA_GN_Cloak.uasset.w223bak` (0..100 cm).
"""

import json
import os
import shutil

import unreal

ASSET = "/Game/GN_Character/CA_GN_Cloak"
DISK = r"E:/GNight/Content/GN_Character/CA_GN_Cloak.uasset"
BACKUP = r"E:/GNight/_staging/backup/CA_GN_Cloak.uasset.w224allkin.bak"
REPORT = r"E:/GNight/_staging/w224_allkin.json"

LOW_CM = 0.0
HIGH_CM = 0.0

S = {"errors": [], "low_cm": LOW_CM, "high_cm": HIGH_CM}


def L(m):
    unreal.log("[w224] " + str(m))


def save():
    try:
        with open(REPORT, "w") as fh:
            fh.write(json.dumps(S, indent=1, default=str))
    except Exception:
        pass


try:
    S["bytes_before"] = os.path.getsize(DISK) if os.path.exists(DISK) else None
    if S["bytes_before"] is not None and not os.path.exists(BACKUP):
        os.makedirs(os.path.dirname(BACKUP), exist_ok=True)
        shutil.copy2(DISK, BACKUP)
        S["backup"] = BACKUP
        S["backup_bytes"] = os.path.getsize(BACKUP)

    out = unreal.GNClothAuthorLibrary.apply_cloth_max_distance(ASSET, LOW_CM, HIGH_CM)
    if isinstance(out, tuple):
        result = out[0]
        S["out_arity"] = len(out)
        S["out_extra"] = [str(x)[:400] for x in out[1:]]
    else:
        result = out
    S["result"] = str(result)
    for name in ("failures", "stages", "passed", "asset_path"):
        try:
            S["result_" + name] = str(getattr(result, name))
        except Exception as e:
            S["result_" + name] = "ERR " + str(e)[:120]
    L("APPLY passed=%s failures=%s" % (S.get("result_passed"), S.get("result_failures")))
    for row in S.get("result_stages", "").split("}, {"):
        L("STAGE " + row.replace("\n", " | ")[:400])

    S["bytes_after"] = os.path.getsize(DISK) if os.path.exists(DISK) else None
    save()
except Exception:
    import traceback
    S["errors"].append(traceback.format_exc()[-1200:])
    L("FAILED " + S["errors"][-1].replace("\n", " | "))
    save()
