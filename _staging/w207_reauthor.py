"""w207_reauthor.py -- rebuild CA_GN_Cloak from the sheet against the CURRENT mesh.

WHY THIS AND NOT ANOTHER KNOB. The diagnosis so far, all measured this session:

    blades are section 2, not the metal or the face                  w202 (only_s2 reproduces them)
    sim on -> blades, sim off -> clean                              w199 (one-flag A/B)
    100x bone scale NOT present on the live mesh (all 1.0128)       w201 (refutes the w30 cause)
    ClothMaxDistanceScale 1/0.5/0.2/0.0 all identical               w203 (the clamp is inert)
    ClothGeometryScale 1/0.1/0.01/0.001/100 all identical           w205 (that knob is inert too)
    asset census clean: 5153 sim verts, 5153 tethers, 3 weight maps, sim_data_valid=1,
      render_data_valid=1, section 2 resolves and 0/1 do not         w206 (project's own census)
    sheet is authored in METRES and the decoder applies the x100 explicitly, with its own gate
      that refuses when the readback lands at 1.44 instead of 144     GNClothCollectionAuthor.cpp:3713-3946

So no component property and no source-space error explains it, and the asset's *counts* are all
right. What has NOT been re-run since the mesh changed is the authoring itself. `AuthorClothAsset`
performs the D4 position-based skin-weight transfer (header :7-40): the sim sheet is a STANDALONE
5153-vertex mesh sharing no vertex order with GN_Grandpa, so its bone weights are transferred by
POSITION. w164 authored the asset, then w174 rebuilt the feet, lowered the hood hem and extruded the
face rim, then w185 reimported the mesh and re-synced the skeleton ref pose to 1.0. The weights that
decide which bone drives each simulated vertex were therefore computed against a mesh that no longer
exists in that form. That is the one input to the simulation which is provably stale.

`AuthorClothAsset` is idempotent over an existing asset path and refuses to save when its own gates
fail (empty sheet, zero fully-pinned verts, MaxDistance map missing or mis-sized, <8 tethers, Build
error, degenerate weights at stage [7.6]). It does NOT bind -- `BindClothAssetToSection` is what adds
a wrapper and the section already resolves -- so the three existing wrappers are left alone.

The uasset is backed up before this runs: `_staging/backup/CA_GN_Cloak.uasset.w207bak`.

Writes _staging/w207_reauthor.json.
"""

import unreal
import json

REPORT = r"E:/GNight/_staging/w207_reauthor.json"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
SKM = "/Game/GN_Character/GN_Grandpa_v43"

S = {"errors": [], "notes": []}


def L(m):
    unreal.log("[w207] " + str(m))


def save():
    S["phase"] = "done"
    with open(REPORT, "w") as fh:
        fh.write(json.dumps(S, indent=1, default=str))


def dump(label, res):
    """The result struct's field names are not `b_passed`/`stage` (measured: AttributeError), so
    read what exists instead of inventing it again."""
    rec = {}
    try:
        rec["attrs"] = sorted(n for n in dir(res) if not n.startswith("_"))
    except Exception:
        rec["attrs"] = []
    for attr in ("passed", "b_passed", "bPassed", "failures", "asset_path", "assetPath"):
        try:
            rec[attr] = str(getattr(res, attr))
        except Exception:
            pass
    stages = []
    try:
        raw = res.stages
    except Exception as e:
        raw = []
        S["errors"].append(label + ": " + str(e)[:120])
    for st in raw or []:
        s = {}
        try:
            s["attrs"] = sorted(n for n in dir(st) if not n.startswith("_"))
        except Exception:
            s["attrs"] = []
        for attr in ("stage", "stage_name", "passed", "b_passed", "notes"):
            try:
                s[attr] = str(getattr(st, attr))
            except Exception:
                pass
        try:
            s["numbers"] = {str(k): round(float(v), 4) for k, v in st.numbers.items()}
        except Exception as e:
            s["numbers"] = {"_err": str(e)[:90]}
        stages.append(s)
    rec["stages"] = stages
    S[label] = rec
    L("%s passed=%s failures=%s" % (label, rec.get("passed") or rec.get("b_passed"),
                                    (rec.get("failures") or "")[:400]))
    for s in stages:
        L("   [%s] pass=%s %s %s" % (s.get("stage") or s.get("stage_name"),
                                     s.get("b_passed") or s.get("passed"),
                                     s.get("numbers"), (s.get("notes") or "")[:200]))
    return rec


lib = unreal.GNClothAuthorLibrary
dump("census_before", lib.census_cloth_asset(CLOTH))

try:
    # Failures is an out-param (FString&). The binding takes it as an auto-created ref term, the
    # same way w164 called it with two arguments.
    dump("author", lib.author_cloth_asset(SKM, CLOTH))
except Exception as e:
    S["errors"].append("author_cloth_asset: " + str(e)[:400])

dump("census_after", lib.census_cloth_asset(CLOTH))
for sec in (0, 2):
    try:
        dump("binding_s%d" % sec, lib.census_cloth_binding(SKM, 0, sec))
    except Exception as e:
        S["errors"].append("binding s%d: " % sec + str(e)[:200])

save()
L("DONE errors=%d" % len(S["errors"]))
