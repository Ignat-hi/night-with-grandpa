"""w223_maxdistance.py -- retune the cloak's distance budget and prove the write landed.

WHY. Every solver-side lever (w203..w214) was inert because the simulation never diverged. What it
does instead is what its budget allows: the authored MaxDistance range is 0..100 cm, so a hem vertex
may sit a metre from its animated position. Measured (w217/w218/w220/w222): the simulated sheet
starts 45 cm below the character's feet and spans 144 cm in Y against a 47 cm rest box, and the mesh
section bound to it -- 55.7 % skinned, 44.3 % sheet-driven -- renders the seam between those groups
as metre-scale plates.

This run writes a tight budget in place, rebuilds the simulation model and saves. It is a DATA fix on
an existing asset: no re-author, no re-bind, no new cloth wrapper. The read-back comes off the ASSET
after the rebuild, so "the file says 12" and "the model that simulates was rebuilt with 12" are the
same claim.

Low 0 keeps the top of the sheet kinematic (distance 0 < 0.1 cm pins it), and High 12 cm lets the
hem move by 12 cm x its weight-map value (~0.6 -> ~7 cm). That is a cape that follows the animation
with secondary motion, which is the requirement; 60 cm of slack is what produced the plates.

Read-only w.r.t. everything except the cloth asset, which is backed up first.
"""

import json
import os
import shutil

import unreal

ASSET = "/Game/GN_Character/CA_GN_Cloak"
DISK = r"E:/GNight/Content/GN_Character/CA_GN_Cloak.uasset"
BACKUP = r"E:/GNight/_staging/backup/CA_GN_Cloak.uasset.w223bak"
REPORT = r"E:/GNight/_staging/w223_maxdistance.json"

LOW_CM = 0.0
HIGH_CM = 12.0

S = {"errors": [], "low_cm": LOW_CM, "high_cm": HIGH_CM}


def L(m):
    unreal.log("[w223] " + str(m))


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

    # The FString& out-parameter is not part of the Python signature (measured: passing it raises
    # "takes at most 3 arguments"). The failures text is still in the result's steps.
    out = unreal.GNClothAuthorLibrary.apply_cloth_max_distance(ASSET, LOW_CM, HIGH_CM)
    failures = ""
    if isinstance(out, tuple):
        result, failures = out[0], (out[1] if len(out) > 1 else "")
    else:
        result = out
    S["result"] = str(result)
    S["failures"] = str(failures)
    try:
        S["result_attrs"] = [a for a in dir(result) if not a.startswith("_")]
        for name in ("failures", "stages", "passed", "asset_path"):
            try:
                S["result_" + name] = str(getattr(result, name))
            except Exception as e:
                S["result_" + name] = "ERR " + str(e)[:120]
    except Exception as e:
        S["attrs_err"] = str(e)[:200]
    S["passed"] = bool(getattr(result, "b_passed", getattr(result, "bPassed", False)))
    steps = getattr(result, "steps", None)
    if steps is not None:
        S["steps"] = [str(x) for x in steps]
    L("APPLY passed=%s failures=%s" % (S["passed"], S["failures"][:400]))
    for row in S.get("steps", []):
        L("STEP " + row.replace("\n", " | ")[:500])

    S["bytes_after"] = os.path.getsize(DISK) if os.path.exists(DISK) else None
    save()
except Exception:
    import traceback
    S["errors"].append(traceback.format_exc()[-1200:])
    L("FAILED " + S["errors"][-1].replace("\n", " | "))
    save()
