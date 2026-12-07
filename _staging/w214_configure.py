"""w214_configure.py -- write the solver configuration into CA_GN_Cloak and read it back.

THE MEASUREMENT THIS FIXES (w212, and it is the first one in this whole hunt that was a defect
rather than a dead end). The saved asset's own solver group read back as

    dt       = 0.03300     engine default (FDefaultSolver::TimeStep, ClothCollectionFacade.h:31)
    substeps = 1           engine default (FDefaultSolver::SubSteps, :30)
    gravity  = -980.7      default
    air      = 0.0350      default

while the author writes gravity -980.665, air damping 0.035, dt 1/60 and 4 sub-steps. Three of the
four authored values ARE the engine defaults, which is exactly why the loss was invisible for five
receipts: `SetSolverTimeStep` writes `(*GetSolverTimeStep())[0]` with no element guard
(CollectionClothFacade.cpp:1061-1074), so writing before the collection owns a Solvers element goes
nowhere, and the const getters answer with FDefaultSolver for an element that does not exist
(:221-240).

A stiff sheet (stretch 100, bending 100) integrated at 33 ms with one sub-step is the textbook
position-based-dynamics under-resolution failure, and it matches the w213 time series exactly: the
cloak does not run away to infinity, it writhes and throws metre-scale spikes and comes back.

`configure_cloth_solver` writes the four values where the element exists, re-Builds from an owned
copy of the collection array, reads back off the ASSET, and saves only if both halves agree.

Writes _staging/w214_configure.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w214_configure.json"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"

S = {"errors": [], "phase": "boot"}


def L(m):
    unreal.log("[w214] " + str(m))


def save():
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))


def dump(label, res):
    rec = {"failures": None, "stages": []}
    for attr in ("failures", "asset_path"):
        try:
            rec[attr] = str(getattr(res, attr))
        except Exception:
            rec[attr] = None
    try:
        stages = res.stages
    except Exception as e:
        stages = []
        S["errors"].append(label + " stages: " + str(e)[:150])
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
            s["numbers"] = {"_err": str(e)[:120]}
        rec["stages"].append(s)
    S[label] = rec
    L("%s failures=%s" % (label, (rec["failures"] or "")[:400]))
    for s in rec["stages"]:
        L("   [%s] %s | %s | %s" % (s.get("stage"), s.get("b_passed"),
                                    (s.get("notes") or "")[:220], s.get("numbers")))
    return rec


lib = unreal.GNClothAuthorLibrary
S["has_configure"] = hasattr(lib, "configure_cloth_solver")
try:
    dump("configure", lib.configure_cloth_solver(CLOTH))
except Exception as e:
    S["errors"].append("configure_cloth_solver: " + str(e)[:400])

# Re-census so the receipt carries the post-fix read-back from the ordinary instrument too.
try:
    dump("census_after", lib.census_cloth_asset(CLOTH))
except Exception as e:
    S["errors"].append("census_cloth_asset: " + str(e)[:400])

S["phase"] = "done"
save()
L("DONE errors=%d" % len(S["errors"]))
