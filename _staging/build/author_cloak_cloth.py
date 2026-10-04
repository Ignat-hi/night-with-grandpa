r"""author_cloak_cloth.py -- create CA_GN_Cloak by calling the C++ author DIRECTLY.

WHY THIS IS NOT run_cloth_collection_author.py
    That driver's stage [1] reads
        phys.get_editor_property("skeletal_body_setups")
    and in 5.8 that property is PROTECTED: the exact call returns
        "Property 'SkeletalBodySetups' ... is protected"
    (6 spellings tried; `unreal.get_objects_with_outer` does not exist in this build either).
    So its PHYSICS_MIN_BODIES gate is unreachable as staged -- not because the asset has too
    few bodies, but because the PROBE is closed. Its except branch reports that as
    "could not enumerate physics bodies", which reads as a statement about the asset.

    And the gate is not a product requirement: UGNClothAuthorLibrary::AuthorClothAsset's
    only physics test is the NULL check at GNClothCollectionAuthor.cpp:720
    (`if (!Mesh->GetPhysicsAsset() && !Phys)`). There is no body-count gate in C++ at all.
    So the two preconditions are (a) unreachable and (b) not required, and calling the
    UFUNCTION directly is honest rather than a shortcut.

    The cloth physics asset is still AUTHORED here; only the Python-side enumeration of the
    antagonist's bodies is skipped.

CALLING CONVENTION IS PROBED, NOT ASSUMED. Unreal's Python binding relocates a UFUNCTION's
out-parameters, and GNClothCollectionAuthor.h:266-278 documents that C++ itself was forced
to move FGNClothAuthorResult's `Failures` out-param up to third position. So the Python
argument order is printed from __doc__ and, if a call raises, the TypeError is reported and
the run stops -- never swallowed into a "stage failed" that hides a signature mismatch.

MODE IS LOAD-BEARING: -ExecutePythonScript= forwards no argv, so MODE is a constant.
"""

import json
import os
import sys
import traceback

import unreal

MODE = "REAL"   # "DRY" (writes nothing) | "REAL"

ROOT = r"E:/GNight"
CLOTH_ASSET = "/Game/GN_Character/CA_GN_Cloak"
SKELETAL_MESH = "/Game/GN_Character/GN_Grandpa"
PHYSICS_ASSET = "/Game/GN_Character/GN_Grandpa_PhysicsAsset"
REFERENCE_BONE = "spine_02"
FBX = ROOT + "/_staging/geo/GN_CloakCloth_sim.fbx"
PINJSON = ROOT + "/_staging/geo/GN_CloakCloth_sim.pin.json"
RECEIPT = ROOT + "/_staging/build/cloth_author_receipt.json"


def log(m=""):
    unreal.log("[GNCloth] %s" % m)


def ok_fail(raw):
    """Normalise Unreal's Python binding of (bool Return, FString& Failures) into
    (ok, failures).

    MEASURED, not assumed. The reflected docstrings in this build are:
        import_cloth_sim_sheet(fbx_path, json_path)                        -> str or None
        author_cloth_asset(mesh, out, reference_bone=..., physics=...)     -> (Result, failures=str)
        census_cloth_asset(asset_path)                                     -> Result
    so the binding is NOT uniform: one returns the failures string as the value, one returns
    a tuple, and one drops the out-param entirely. The staged driver assumed a THIRD shape --
    it passes `after_fail` as a trailing argument to all three -- and every one of those calls
    raises TypeError. C++ is unambiguous: ImportClothSimSheet(FbxPath, JsonPath, FString&
    Failures) -> bool with Failures.Reset() at :1491 and a bare `return true` at :2415, so
    success leaves Failures empty.

    ⛔ AND A `None` RETURN IS NOT TREATED AS SUCCESS ANYMORE. The first version of this
    function mapped None -> (True, ""), and on the run that found the VCN ordering bug the
    import had in fact returned FALSE (the engine logged
    "ImportClothSimSheet: json.field.vertex_colours: ..." from the :2390 refusal path) while
    this script cheerfully printed `ok=True`. An instrument that reports success for a failed
    call is worse than no instrument, so the raw value's type and repr are now printed at
    every call site, and a falsy-but-unrecognised shape fails LOUDLY instead of guessing.
    """
    if raw is None:
        return False, "<binding returned None: treated as FAILURE, not success>"
    if isinstance(raw, bool):
        return raw, ""
    if isinstance(raw, str):
        return (len(raw) == 0), raw
    if isinstance(raw, tuple):
        parts = list(raw)
        result = parts[0] if parts else None
        failures = parts[1] if len(parts) > 1 else ""
        if isinstance(result, bool):
            return result, (failures or "")
        # (Result, failures) -- the struct carries its own verdict and its own Failures.
        ok, own = StructVerdict(result)
        return ok, (own or (failures or ""))
    # A struct with no tuple wrapper.
    ok, own = StructVerdict(raw)
    return ok, (own or "")


def StructVerdict(result):
    """Read a GNClothAuthorResult's verdict off the struct, by the field name this build
    ACTUALLY reflects.

    ⛔ THE FIELD IS `passed`, NOT `is_passed`. Measured from the reflected repr in this
    build's own session log:
        <Struct 'GNClothAuthorResult' (0x...) {passed: True, asset_path: "/Game/...",
         stages: ((Stage="load",bPassed=True,Numbers=(...),Notes=...), ...)}>
    So the C++ `bool bPassed` arrives in Python as `passed` (F strips the `b` prefix off
    the `b`-prefixed bool). The previous version of this function asked only for
    `is_passed`, so `getattr` returned the default False for EVERY call and the script
    called `die("AuthorClothAsset reported failure: %s" % "")` - a FAILURE WITH AN EMPTY
    REASON, printed after a run in which all eleven stages reported `passed=True` and the
    asset was written at 691,408 bytes. A verdict that is wrong on every input is worse
    than no verdict: it makes a green run look red and a reader has to re-derive the truth
    from the stage list to find that out.

    Every spelling is probed rather than assumed, and a struct with none of them FAILS
    LOUDLY - because a silent default is precisely how this function was wrong for a day.
    """
    for candidate in ("passed", "is_passed", "b_passed", "bPassed", "success"):
        if hasattr(result, candidate):
            value = getattr(result, candidate)
            if not isinstance(value, bool):
                return False, "verdict field '%s' is a %s, not a bool: %r" % (
                    candidate, type(value).__name__, value)
            return value, (getattr(result, "failures", "") or "")
    return False, ("<struct %s exposes no verdict field: probed passed / is_passed / "
                   "b_passed / bPassed / success. Treated as FAILURE, not success.>"
                   % type(result).__name__)


def shape(label, raw):
    """Print the raw binding result. Type + repr, because 'ok' alone cannot distinguish
    None from False from '' and all three mean something different here."""
    t = type(raw).__name__
    r = repr(raw)
    if len(r) > 400:
        r = r[:400] + "...<truncated>"
    log("  raw[%s] type=%s value=%s" % (label, t, r))


def stage_fields(st):
    """The stage struct's verdict field, probed. `bPassed` arrives as `passed` (F strips
    the `b` prefix), which is the same spelling `StructVerdict` found on the parent."""
    for cand in ("passed", "is_passed", "b_passed", "success", "ok"):
        if hasattr(st, cand):
            return "%s=%s" % (cand, getattr(st, cand))
    return "fields=%s" % ",".join([n for n in dir(st) if not n.startswith("_")])


def st_fields(st):
    return stage_fields(st)


def st_notes(st):
    for cand in ("notes", "note", "message", "detail"):
        if hasattr(st, cand):
            return str(getattr(st, cand))
    return ""


def stage_numbers(st):
    nums = getattr(st, "numbers", None)
    if nums is None:
        return ""
    return ", ".join("%s=%.6g" % (k, v) for k, v in sorted(nums.items()))


def die(m):
    log("FAIL: %s" % m)
    if MODE == "REAL":
        sys.exit(2)


def main():
    log("MODE=%s" % MODE)
    log("editor world = %s" % unreal.EditorLevelLibrary.get_editor_world().get_name())

    lib = unreal.GNClothAuthorLibrary
    log("GNClothAuthorLibrary reflected: %s" % hasattr(unreal, "GNClothAuthorLibrary"))
    for fn in ("import_cloth_sim_sheet", "author_cloth_asset", "census_cloth_asset"):
        f = getattr(lib, fn, None)
        if f is None:
            die("unreal.GNClothAuthorLibrary has no %s. The module did not load -- restart "
                "the editor after a build." % fn)
            return
        log("signature %s: %s" % (fn, (f.__doc__ or "").strip().replace("\n", " ")[:300]))

    log("")
    log("FBX      : %s  exists=%s" % (FBX, os.path.exists(FBX)))
    log("PIN JSON : %s  exists=%s" % (PINJSON, os.path.exists(PINJSON)))
    if not os.path.exists(FBX) or not os.path.exists(PINJSON):
        die("sim sheet missing; nothing to author from")
        return

    receipt = {"mode": MODE, "cloth_asset": CLOTH_ASSET}

    # ---- census BEFORE, so "nothing was there" is a measured fact, not an assumption.
    try:
        pre = lib.census_cloth_asset(CLOTH_ASSET)
        shape("census_before", pre)
        pre_ok, pre_msg = ok_fail(pre)
        log("")
        log("census BEFORE: ok=%s failures=%r" % (pre_ok, pre_msg))
        receipt["census_before"] = {"is_passed": pre_ok, "failures": pre_msg}
    except Exception:
        log("census BEFORE raised -- the asset does not exist yet, which is expected:")
        log(traceback.format_exc().strip().splitlines()[-1])
        receipt["census_before"] = "raised (asset absent)"

    if MODE == "DRY":
        log("")
        log("DRY: would import the sheet then call author_cloth_asset. Writes nothing.")
        return

    # ---- [1] decode the sheet. This is the stage the stub used to refuse.
    log("")
    log("--- [1] import_cloth_sim_sheet ---")
    try:
        raw = lib.import_cloth_sim_sheet(FBX, PINJSON)
    except Exception:
        log("import_cloth_sim_sheet RAISED:")
        log(traceback.format_exc())
        die("import_cloth_sim_sheet raised; stopping before any write")
        return
    shape("import", raw)
    sheet_ok, sheet_msg = ok_fail(raw)
    log("ok=%s" % sheet_ok)
    log("failures=%r" % sheet_msg)
    receipt["import"] = {"is_passed": sheet_ok, "failures": sheet_msg}
    if not sheet_ok:
        die("the sheet did not decode; refusing to author from a partial sheet. "
            "Failures: %s" % sheet_msg)
        return

    # ---- [2] author. The heavy stage: parse, transfer weights, set collections, re-read.
    log("")
    log("--- [2] author_cloth_asset ---")
    try:
        raw = lib.author_cloth_asset(SKELETAL_MESH, CLOTH_ASSET, REFERENCE_BONE,
                                     PHYSICS_ASSET)
    except Exception:
        log("author_cloth_asset RAISED:")
        log(traceback.format_exc())
        die("author_cloth_asset raised; stopping")
        return
    res = raw[0] if isinstance(raw, tuple) else raw
    shape("author", raw)
    auth_ok, auth_msg = ok_fail(raw)
    log("ok=%s" % auth_ok)
    log("failures=%r" % auth_msg)
    for st in res.stages:
        nums = ", ".join("%s=%.6g" % (k, v) for k, v in sorted(st.numbers.items()))
        log("  stage %-12s %-18s %s %s" % (getattr(st, "stage", "?"), st_fields(st), stage_numbers(st), st_notes(st)))
    receipt["author"] = {"is_passed": auth_ok, "failures": auth_msg,
                         "stages": [{"stage": getattr(s, "stage", "?"),
                                     "verdict": st_fields(s),
                                     "numbers": {k: float(v) for k, v in getattr(s, "numbers", {}).items()},
                                     "notes": st_notes(s)} for s in res.stages]}

    # ---- [3] census AFTER, independently. A successful Build() is not the claim; a
    #      successful census of the SAVED asset is.
    log("")
    log("--- [3] census AFTER ---")
    post = lib.census_cloth_asset(CLOTH_ASSET)
    shape("census_after", post)
    post_ok, post_msg = ok_fail(post)
    log("ok=%s" % post_ok)
    log("failures=%r" % post_msg)
    for st in post.stages:
        nums = ", ".join("%s=%.6g" % (k, v) for k, v in sorted(st.numbers.items()))
        log("  stage %-12s %-18s %s %s" % (getattr(st, "stage", "?"), st_fields(st), stage_numbers(st), st_notes(st)))
    receipt["census_after"] = {"is_passed": post_ok, "failures": post_msg,
                               "stages": [{"stage": getattr(s, "stage", "?"),
                                           "verdict": st_fields(s),
                                           "numbers": {k: float(v) for k, v in getattr(s, "numbers", {}).items()},
                                           "notes": st_notes(s)} for s in post.stages]}

    with open(RECEIPT, "w") as f:
        json.dump(receipt, f, indent=1)
    log("")
    log("wrote %s (%d B)" % (RECEIPT, os.path.getsize(RECEIPT)))

    if not auth_ok:
        die("AuthorClothAsset reported failure: %s" % auth_msg)
    if not post_ok:
        die("author reported success but the saved asset does not census clean: %s"
            % post_msg)
    if not post.stages or all("=True" not in st_fields(s) for s in post.stages):
        die("the census produced no passing stage. An empty result is not a pass.")
    log("OK: %s is a cloth asset with simulation data." % CLOTH_ASSET)


if __name__ == "__main__":
    main()