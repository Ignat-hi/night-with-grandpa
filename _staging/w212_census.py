"""w212_census.py -- read the cloth asset's OWN rest numbers, in centimetres.

WHY. Every lever AROUND CA_GN_Cloak is now measured inert while the sheet tears into ribbons
the moment simulation is enabled:

    ClothMaxDistanceScale  1.0 / 0.5 / 0.2 / 0.0        -> identical exploded sheet  (w203)
    ClothGeometryScale     1 / 0.1 / 0.01 / 0.001 / 100   -> identical exploded sheet  (w205)
    collision bodies removed in memory                   -> identical exploded sheet  (w211)
    full re-author through the proven w164 sequence      -> identical exploded sheet  (w209)

The one input nobody has read is the asset's OWN stored geometry. `CensusClothAsset` now carries a
`measure` stage that prints, for every collection:

    sim    rest-position AABB in cm (the sheet is supposed to span ~131 cm in Z)
    render render-group AABB in cm  (a mismatch against sim = a mapping fault, not a solver fault)
    tethers how many sim vertices carry a non-zero reference length, and its range

The single number that separates the three remaining causes:

    131 cm    geometry right  -> the solver is at fault
    1.31 cm   the x100 unit gate is lying (metres baked as centimetres)
    13100 cm  the x100 was applied twice

Read-only. Writes _staging/w212_census.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w212_census.json"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
MESH = "/Game/GN_Character/GN_Grandpa_v43"

S = {"errors": [], "notes": []}


def L(m):
    unreal.log("[w212] " + str(m))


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
        if s.get("stage") == "measure":
            L("   MEASURE %s" % (s.get("notes"),))
            L("   NUMBERS %s" % (s.get("numbers"),))
        else:
            L("   [%s] %s %s" % (s.get("stage"), s.get("b_passed"), (s.get("numbers") or {})))
    return rec


lib = unreal.GNClothAuthorLibrary

try:
    dump_result("cloth_census", lib.census_cloth_asset(CLOTH))
except Exception as e:
    S["errors"].append("census_cloth_asset: " + str(e)[:400])

try:
    dump_result("binding_s2", lib.census_cloth_binding(MESH, 0, 2))
except Exception as e:
    S["errors"].append("census_cloth_binding(s2): " + str(e)[:400])

save()
L("DONE errors=%d" % len(S["errors"]))
