"""w164: put the garment's own outer skin into the cloth asset, in place.

WHAT CHANGES AND WHY IT IS THE WHOLE FIX
=======================================
CA_GN_Cloak has been simulating a parametric SUPERCELLIPSE TUBE all along
(gen_cloak_cloth_sim_2026.py): 4 586 verts, closed 360 degrees, x +/-46.8 cm,
z 3.22..144.02, no hood, no front opening. The cape on screen is a different
surface -- skirt 5 158 verts open at the front by ~118 degrees, plus a hood from
147.40 cm -- so the simulation and the garment share no geometry at all. The
artefacts follow from that: a cloth driven by the wrong surface is dragged to the
wrong place.

_staging/geo/gen_cloak_cloth_sim_from_cape.py now emits a sheet that IS the
garment's outer skin (5 158 verts / 9 202 tris, z 12.73..144.02, front opening
open, 1 114 boundary edges, 0 non-manifold, 1 369 pinned in the collar band).
This script decodes it and re-authors the asset from it.

WHY THE HOOD IS NOT IN THE SHEET
================================
The garment's cloth slot has two components; only the skirt is simulated. The
reasons are recorded in USE_COMPONENTS in the generator: the whole garment is
8 366 verts, outside the 4 000-6 000 budget at GNClothCollectionAuthor.cpp:142-143
and re-asserted at Tests/GNClothAssetTests.cpp:468-476; Tests/GNClothAssetTests.cpp
:198-201 bans `head`/`jaw` from this sheet's influence sets *permanently* on the
ground that the hood is separate geometry ABOVE the sheet; and the hood is already
outside today's proxy (which tops out at 144.015), so leaving it out changes
nothing about how it renders.

WHY NOTHING IS RE-BOUND
=======================
`bind_cloth_asset_to_section` ADDS a wrapper every call and nothing removes one
(w125_bind.py:4, w144_reimport.py:17) -- this mesh already carries THREE wrappers
for one asset, i.e. two of them are litter from exactly that. Authoring writes the
same asset at the same path, so the existing binding keeps pointing at it.
CensusClothBinding is called BEFORE and AFTER to prove the section still resolves
instead of assuming it.

Writes _staging/w209_author.json
"""
import json
import traceback

import unreal

OUT = r"E:\GNight\_staging\w209_author.json"
FBX = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.fbx"
PIN = r"E:\GNight\_staging\geo\GN_CloakCloth_sim.pin.json"
SKM = "/Game/GN_Character/GN_Grandpa_v43"
SKEL = "/Game/GN_Character/GN_Grandpa_Skeleton"
CLOTH = "/Game/GN_Character/CA_GN_Cloak"
MAT = "/Game/GN_Character/GN_Cloth.GN_Cloth"

LIB = unreal.GNClothAuthorLibrary
R = {"steps": {}, "errors": []}


def L(msg):
    unreal.log("W209 " + str(msg))


def dump(res):
    """FGNClothAuthorResult -> plain dict. Field names are read defensively: a missing
    property must read as MISSING here, not abort the run and lose the whole record."""
    out = {"raw": str(res)[:2000]}
    for field in ("bPassed", "assetPath"):
        try:
            out[field] = res.get_editor_property(field)
        except Exception as exc:
            out[field] = "ERR %s" % exc
    try:
        stages = []
        for st in res.get_editor_property("stages"):
            row = {}
            for field in ("name", "ok", "detail"):
                try:
                    row[field] = st.get_editor_property(field)
                except Exception:
                    pass
            stages.append(row)
        out["stages"] = stages
    except Exception as exc:
        out["stages"] = "ERR %s" % exc
    try:
        out["info"] = str(res.get_editor_property("info"))[:2500]
    except Exception:
        pass
    return out


def call(label, fn, *args):
    """Call a BlueprintCallable whose FString& out-param is not passed from Python.

    Returns the values as a list. `bind_cloth_asset_to_section` is already called with
    five positional arguments elsewhere in this project (w116_reimport.py:160) for a
    six-parameter C++ signature, so the out-param comes back appended to the result.
    A tuple and a bare value are both accepted rather than asserted, because the
    difference is a binding detail and this script's job is the cloth, not the ABI.
    """
    try:
        res = fn(*args)
    except Exception:
        R["errors"].append("%s: %s" % (label, traceback.format_exc()[-600:]))
        L("%s RAISED" % label)
        return None
    vals = list(res) if isinstance(res, tuple) else [res]
    R["steps"][label] = [str(v) if not isinstance(v, (bool, int, float)) else v for v in vals]
    L("%s -> %s" % (label, str(vals)[:1200]))
    return vals


# ---- before -------------------------------------------------------------------------
call("census_asset_before", LIB.census_cloth_asset, CLOTH)
call("census_binding_before", LIB.census_cloth_binding, SKM, 0, 2)

# ---- [1] decode the new sheet into GClothSimSheetCache ------------------------------
# Every gate in ImportClothSimSheet runs here: file sizes, the six array headers and
# their declared counts, the bare-decimal token rule, metres->cm, the colour block's
# interleaving and pin count, max G against hem_max_distance_cm, the bounds cross-check,
# and the edge-set combinatorics. A refusal names the failing gate, which is the entire
# reason to call it instead of writing the cache directly.
vals = call("import_sheet", LIB.import_cloth_sim_sheet, FBX, PIN)
# ⛔ THE RETURN SHAPE IS NOT (bool, Failures). Measured on this build: a BlueprintCallable
# whose out-param is `FString&` comes back as the out-param ALONE, so the whole result was
# `['']` and reading vals[0] as a bool turned a fully decoded sheet into a refusal. The
# contract that actually holds is the one the function documents: Failures is empty on
# success and carries named gates on refusal (`fbx.colours.interleave`, `edges.boundary`,
# ...). So the gate is "is Failures empty", not "is the first value truthy".
failures = ""
if vals:
    failures = " ; ".join(str(v) for v in vals).strip()
R["steps"]["import_result"] = vals
R["steps"]["import_failures"] = failures[:4000]
if failures and failures.lower() != "none":
    R["verdict"] = {"stage": "import", "ok": False, "failures": failures[:4000]}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=2)
    L("W209 import REFUSED: %s" % failures[:400])
    raise SystemExit(0)
R["steps"]["import_ok"] = True

# ---- [2] re-author the cloth asset from the cache, in place -----------------------
call("author", LIB.author_cloth_asset, SKM, CLOTH)

# ---- [3] the render material, which Build() re-derives from the pattern path -------
call("material", LIB.set_cloth_render_material, CLOTH, MAT)

# ---- [4] the 100x bind chain, re-applied so a re-author cannot have re-broken it ---
call("sync", LIB.sync_mesh_ref_skeleton_to_skeleton, SKM, SKEL)

# ---- [5] save, then measure ------------------------------------------------------
for path in (CLOTH, SKM):
    try:
        unreal.EditorAssetLibrary.save_asset(path, only_if_is_dirty=False)
        R["steps"].setdefault("saved", []).append(path)
    except Exception as exc:
        R["errors"].append("save %s: %s" % (path, exc))

call("census_asset_after", LIB.census_cloth_asset, CLOTH)
call("census_binding_after", LIB.census_cloth_binding, SKM, 0, 2)

R["verdict"] = {
    "import_ok": True,
    "errors": R["errors"],
}
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(R, fh, indent=2)
L("W209 DONE")

