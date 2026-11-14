"""w232_rebind.py -- regenerate the sim->render mapping that the CLOTH renderer actually walks.

WHY. Measured this session, and it is the whole finding:

  * the solver is NOT exploding. `MeasureClothSimulation` reads `buf_span=(61.26,136.63,86.36)`
    against an authored rest box of 71.25 x 47.23 x 131.29, and those numbers are byte-identical
    at `cloth_blend_weight` 0 and 1 (the blend only changes what the renderer uses).
  * the weights are NOT the defect. w226 restricted the sheet to the garment's own six bones
    (pelvis / clavicles / spine_01..03, zero limb bones) and the blades survived.
  * the bone chain is NOT the defect. w230 reads scale (1.000, 1.000, 1.000) in RTS_COMPONENT and
    (1.013, 1.013, 1.013) in RTS_WORLD on all thirteen bones -- the 100x bake w98 found is gone.
  * and the decisive one: with `MaxDistance` 0..0 -- the whole sheet pinned kinematic, every
    vertex following the animation exactly -- `blend=1` STILL renders metre-scale blades.

Physics that cannot move cannot tear geometry. So the tear is in `ClothMappingDataLODs[0]`: one
`FMeshToMeshVertData` per render vertex, naming three sim vertices plus the static/cloth flag that
`ComputeVertexContributions` (ClothingMeshUtils.cpp:1150-1201) baked from the `MaxDistance` map at
BIND time. `USkeletalMesh::Build()` does not rebind -- every `BindToSkeletalMesh` call site in the
engine is editor tooling -- so that array is frozen at whatever the section's geometry and the
budget were when it was last bound, and no budget change since can reach the renderer.

This driver calls the new `RebindClothSectionMapping`, which re-runs the ENGINE'S binder on the
EXISTING wrapper (no new wrapper, no reimport, no geometry change) and reports the mapping's own
statistics before and after. `mapping.before` is the evidence for why it was broken; the gates
refuse to save unless the entry count matches the section's vertex count, no source index falls
outside the sim model, and no barycentric is non-finite.

Run it AFTER the budget is final: the bind bakes the budget it sees.

Writes _staging/w232_rebind.json.
"""

import json

import unreal

MESH = "/Game/GN_Character/GN_Grandpa_v43"
LOD = 0
SECTION = 2
SAVE = True

REPORT = r"E:/GNight/_staging/w232_rebind.json"
S = {"errors": []}


def L(m):
    unreal.log("[w232] " + str(m))


def dump(label, res):
    rec = {"passed": None, "failures": None, "asset_path": None, "stages": []}
    for attr in ("passed", "failures", "asset_path"):
        try:
            rec[attr] = str(getattr(res, attr))
        except Exception as exc:
            rec[attr] = "ERR " + str(exc)[:160]
    try:
        stages = res.stages
    except Exception as exc:
        stages = []
        S["errors"].append(label + " stages: " + str(exc)[:200])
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
            row["numbers"] = {"_err": str(exc)[:120]}
        rec["stages"].append(row)
    S[label] = rec
    L("%s passed=%s failures=%s stages=%d"
      % (label, rec["passed"], (rec["failures"] or "")[:600], len(rec["stages"])))
    for row in rec["stages"]:
        L("   [%s] %s" % (row.get("stage"), row.get("notes")))
        if row.get("numbers"):
            L("      %s" % (row.get("numbers"),))
    return rec


lib = unreal.GNClothAuthorLibrary

# BEFORE: the binding census, so the receipt says which asset was bound to which section and that
# the wrapper count did not grow (this function must never add one).
try:
    dump("binding_before", lib.census_cloth_binding(MESH, LOD, SECTION))
except Exception as exc:
    S["errors"].append("census_cloth_binding(before): " + str(exc)[:400])

try:
    dump("rebind", lib.rebind_cloth_section_mapping(MESH, LOD, SECTION, SAVE))
except Exception as exc:
    S["errors"].append("rebind_cloth_section_mapping: " + str(exc)[:800])

# AFTER: the same census again. `wrappers` must be unchanged -- a rebind is not a bind.
try:
    dump("binding_after", lib.census_cloth_binding(MESH, LOD, SECTION))
except Exception as exc:
    S["errors"].append("census_cloth_binding(after): " + str(exc)[:400])

with open(REPORT, "w") as fh:
    fh.write(json.dumps(S, indent=1, default=str))
L("DONE errors=%d" % len(S["errors"]))
for e in S["errors"]:
    L("  ERROR " + e)
