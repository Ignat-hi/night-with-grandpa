"""w226_reskin.py -- reskin the cloak against the GARMENT surface, and gate on the hem.

WHY. The cloth sheet's skin weights were transferred from the WHOLE body, so a floor-length hem
vertex's nearest body triangle is an ankle. Measured on the shipped asset by the new per-bone
histogram (w212 census -> `simbone_hist`, 5 153 sim vertices):

    pelvis:2294 clavicle_L:676 clavicle_R:670 spine_01:500 spine_02:485 spine_03:231
    thigh_R:193 thigh_L:173 foot_L:130@1.00 foot_R:125@1.00 shin_R:101 shin_L:86
    upperarm_R:64 forearm_L:20 upperarm_L:19 forearm_R:14

442 hem vertices rigidly bound at weight 1.00 to feet and shins. The cloth A/B (w225) proves the
consequence with no solver in the loop: skinned is clean, and with MaxDistance at 0..0 (fully
kinematic, i.e. the solver cannot drift at all) the same sheet renders metre-scale chrome blades.
The blades are the WEIGHTS.

The garment's own weights are clean -- `_staging/w226_cape_weights.json` reads them from the
authored FBX slot 2 (16 693 verts): pelvis / head / clavicle.L,R / spine_01..03 / neck, and ZERO
vertices on feet, shins, thighs or arms. So the right weights already existed; the transfer was
sampling the boot beside the cape.

`ReskinClothAssetToGarment` re-runs the transfer with the source restricted to the garment material
slot, rebuilds the simulation model, re-audits the ASSET and refuses to save if any sim vertex still
rides a limb. Read-only w.r.t. everything except the cloth asset, which is backed up first.

Writes _staging/w226_reskin.json.
"""

import json
import shutil

import unreal

CLOTH = "/Game/GN_Character/CA_GN_Cloak"
MESH = "/Game/GN_Character/GN_Grandpa_v43"
DISK = r"E:/GNight/Content/GN_Character/CA_GN_Cloak.uasset"
BACKUP = r"E:/GNight/_staging/backup/CA_GN_Cloak.uasset.w226prereskin.bak"
REPORT = r"E:/GNight/_staging/w226_reskin.json"

S = {"errors": [], "notes": []}


def L(m):
    unreal.log("[w226] " + str(m))


def save():
    S["phase"] = "done"
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))


def dump(label, res):
    rec = {"b_passed": None, "failures": None, "asset_path": None, "stages": []}
    for attr in ("b_passed", "failures", "asset_path"):
        try:
            rec[attr] = str(getattr(res, attr))
        except Exception as exc:
            rec[attr] = "ERR " + str(exc)[:120]
    try:
        stages = res.stages
    except Exception as exc:
        stages = []
        S["errors"].append(label + " stages: " + str(exc)[:160])
    for st in stages or []:
        row = {}
        for attr in ("stage", "b_passed", "notes"):
            try:
                row[attr] = str(getattr(st, attr))
            except Exception:
                row[attr] = None
        try:
            row["numbers"] = {str(k): float(v) for k, v in st.numbers.items()}
        except Exception as exc:
            row["numbers"] = {"_err": str(exc)[:100]}
        rec["stages"].append(row)
    S[label] = rec
    L("%s passed=%s failures=%s stages=%d"
      % (label, rec["b_passed"], (rec["failures"] or "")[:400], len(rec["stages"])))
    for row in rec["stages"]:
        L("   [%s] %s" % (row.get("stage"), row.get("notes")))
        if row.get("numbers"):
            L("      %s" % (row.get("numbers"),))
    return rec


try:
    shutil.copyfile(DISK, BACKUP)
    S["backup_bytes"] = int(len(open(BACKUP, "rb").read()))
    L("backed up %d bytes to %s" % (S["backup_bytes"], BACKUP))
except Exception as exc:
    S["errors"].append("backup: " + str(exc)[:200])

lib = unreal.GNClothAuthorLibrary

try:
    res = lib.reskin_cloth_asset_to_garment(CLOTH, MESH)
    dump("reskin", res)
except Exception as exc:
    S["errors"].append("reskin_cloth_asset_to_garment: " + str(exc)[:600])

try:
    row = dump("census_after", lib.census_cloth_asset(CLOTH))
except Exception as exc:
    S["errors"].append("census_cloth_asset: " + str(exc)[:400])

save()
L("DONE errors=%d" % len(S["errors"]))
for e in S["errors"]:
    L("  ERROR " + e)
