"""w206_census.py -- ask the PROJECT's own cloth instruments, instead of guessing from Python.

WHY. Three runtime levers are now measured dead on this defect:

    `ClothMaxDistanceScale`  1.0/0.5/0.2/0.0  -> identical exploded sheet (w203)
    `ClothGeometryScale`     1/0.1/0.01/0.001/100 -> identical exploded sheet (w205)
    `bDisableClothSimulation`                 -> clean (w199)

A clamp at 0.0 that changes nothing is not a clamp. So those properties belong to the legacy
clothing-simulation path and the ChaosClothAsset SKM wrapper never reads them; there is nothing at
the component left to tune, and Python cannot see into `UChaosClothAsset` or
`UChaosClothAssetSKMClothingAsset` at all (w204: no LOD count, no collection, no bounds, no
per-section accessor).

What Python CAN call is this module's own BlueprintCallable instruments
(`Source/GrandpaNight/GNClothCollectionAuthor.h:289-413`), which were written precisely because these
facts are otherwise unmeasurable:

    CensusClothAsset(AssetPath)                  -> stages with exact Numbers + Notes
    CensusClothBinding(Mesh, LOD, Section)       -> does the engine's own GetSectionClothingAsset
                                                    resolve the section, or is this an UNBOUND mesh

The census reports the numbers that decide the next lever: whether the MaxDistance weight map is
present AND correctly sized (the engine silently disables the whole long-range constraint when it is
not -- ClothConstraints.cpp:998-1002, quoted in the header at :251-253), whether the tether and
tether-scale solver properties are enabled, and whether the sim model actually built.

Read-only: neither call mutates or saves. Writes _staging/w206_census.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w206_census.json"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
MESH = "/Game/GN_Character/GN_Grandpa_v43"

S = {"errors": [], "notes": []}


def L(m):
    unreal.log("[w206] " + str(m))


def save():
    S["phase"] = "done"
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))


def dump_result(label, res):
    rec = {"b_passed": None, "failures": None, "asset_path": None, "stages": []}
    for attr in ("b_passed", "failures", "asset_path"):
        try:
            rec[attr] = str(getattr(res, attr))
        except Exception as e:
            rec[attr] = "ERR " + str(e)[:80]
    try:
        stages = res.stages
    except Exception as e:
        stages = []
        S["errors"].append(label + " stages: " + str(e)[:120])
    for st in stages or []:
        s = {}
        for attr in ("stage", "b_passed", "notes"):
            try:
                s[attr] = str(getattr(st, attr))
            except Exception:
                s[attr] = None
        try:
            s["numbers"] = {str(k): float(v) for k, v in st.numbers.items()}
        except Exception as e:
            s["numbers"] = {"_err": str(e)[:100]}
        rec["stages"].append(s)
    S[label] = rec
    L("%s passed=%s failures=%s stages=%d"
      % (label, rec["b_passed"], (rec["failures"] or "")[:300], len(rec["stages"])))
    for s in rec["stages"]:
        L("   [%s] %s %s" % (s.get("stage"), s.get("b_passed"),
                             (s.get("numbers") or {})))
    return rec


lib = unreal.GNClothAuthorLibrary
S["library"] = str(lib)
for meth in ("census_cloth_asset", "census_cloth_binding", "repair_cloth_sim_constraints",
             "author_cloth_asset", "bind_cloth_asset_to_section"):
    S.setdefault("has", {})[meth] = hasattr(lib, meth)

try:
    dump_result("cloth_census", lib.census_cloth_asset(CLOTH))
except Exception as e:
    S["errors"].append("census_cloth_asset: " + str(e)[:300])

for sec in (0, 1, 2):
    try:
        dump_result("binding_s%d" % sec, lib.census_cloth_binding(MESH, 0, sec))
    except Exception as e:
        S["errors"].append("census_cloth_binding(s%d): " % sec + str(e)[:300])

save()
L("DONE errors=%d" % len(S["errors"]))
