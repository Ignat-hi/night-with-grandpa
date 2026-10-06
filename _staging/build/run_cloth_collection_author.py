r"""run_cloth_collection_author.py -- PHASE-B DRIVER for GNClothCollectionAuthor.

Staged. NOT executed by this lane (Phase A: no editor, no UBT).

WHAT IT IS
    The thin editor-side wrapper around UGNClothAuthorLibrary. It exists so the Phase-B lane
    types one command instead of remembering three UFUNCTION signatures, and so the result
    is written as a receipt file rather than only into the editor log.

RUN (inside the editor; this is NOT a standalone script)
    UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject \
        -ExecutePythonScript=E:/GNight/_staging/build/run_cloth_collection_author.py

    or, from any editor Python console:
        exec(open(r"E:/GNight/_staging/build/run_cloth_collection_author.py").read())

⛔ MODE IS LOAD-BEARING, NOT COSMETIC
    `MODE = "DRY"` at the top is the only reliable switch, and the editor command therefore
    carries NO flag. UE's `-ExecutePythonScript=` does not forward `--real` into this
    process's sys.argv, so a CLI-flag-only interface would silently run its dry path inside
    the editor and appear to do nothing. This is the same three-tier precedence
    _staging/build/setup_cloak_cloth.py:28-33 documents, and the reason its command also
    carries no flag.

PREREQUISITES, all measured, all blocking
    1. GrandpaNight.Build.cs gains "ChaosClothAsset", "ChaosClothAssetEngine", "UnrealEd" in
       PrivateDependencyModuleNames, and GNClothCollectionAuthor.{h,cpp} are pasted into
       Source/GrandpaNight/. Then the project builds. Without the Build.cs hunk this file's
       `unreal.GNClothAuthorLibrary` does not exist and stage [1] fails below.
    2. The editor has been restarted after that build (plugin/module load order).

WHAT IT NEVER DOES
    * touch BP_Threat.uasset, any .umap, Config/, GN_Grandpa.uasset, or GN_Cloth.uasset
    * run UBT
    * report success when a stage failed -- see the fail-loud tail, which is the point
"""

import json
import os
import sys

MODE = "DRY"   # "DRY" (default, writes nothing) | "REAL"

ROOT = r"E:/GNight"
CLOTH_ASSET = "/Game/GN_Character/CA_GN_Cloak"
SKELETAL_MESH = "/Game/GN_Character/GN_Grandpa"
PHYSICS_ASSET = "/Game/GN_Character/GN_Grandpa_PhysicsAsset"
REFERENCE_BONE = "spine_02"
RECEIPT = ROOT + "/_staging/build/cloth_collection_receipt.json"

# Measured from _staging/build/CLOTH_SETUP.md. If either holds, the run is a no-op and the
# script says so rather than authoring cloth onto a body-less skeleton.
PHYSICS_MIN_BODIES = 5


def say(msg):
    print("[GNCloth] %s" % msg, flush=True)


def stage_fail(why):
    say("FAIL: %s" % why)
    if MODE == "REAL":
        sys.exit(2)


def main():
    say("MODE=%s  cloth=%s" % (MODE, CLOTH_ASSET))
    say("root=%s" % ROOT)

    # ---- [0] plugin gate, re-checked against the LIVE class table, not the .uproject text
    #         _staging/build/CLOTH_SETUP.md:643-646 makes the decisive test hasattr() == True
    import unreal
    have_lib = hasattr(unreal, "GNClothAuthorLibrary")
    have_asset_cls = hasattr(unreal, "ChaosClothAsset")
    have_comp_cls = hasattr(unreal, "ChaosClothComponent")
    say("GNClothAuthorLibrary=%s  ChaosClothAsset=%s  ChaosClothComponent=%s"
        % (have_lib, have_asset_cls, have_comp_cls))
    if not (have_lib and have_asset_cls and have_comp_cls):
        stage_fail("classes not reflected. Apply the GrandpaNight.Build.cs hunk in "
                   "GNClothCollectionAuthor.h, rebuild, RESTART the editor. Do not proceed.")
        return

    # ---- [1] physics bodies. Cloth needs something to drape over.
    phys = unreal.load_asset(PHYSICS_ASSET)
    if phys is None:
        stage_fail("%s did not load" % PHYSICS_ASSET)
        return
    bodies = []
    try:
        for b in phys.get_editor_property("skeletal_body_setups"):
            bodies.append(str(b.get_editor_property("bone_name")))
    except Exception as exc:                      # noqa: BLE001 - reported, never swallowed
        stage_fail("could not enumerate physics bodies: %r. UPhysicsAsset exposes no bone "
                   "name in 5.8, so this count IS the gate (CLOTH_SETUP.md:23-26)."
                   % (exc,))
        return
    say("physics bodies: %d  %s" % (len(bodies), bodies))
    if len(bodies) < PHYSICS_MIN_BODIES:
        stage_fail("%d bodies, %d required. GN_Grandpa_PhysicsAsset carries only pelvis and "
                   "spine_03. Add head, upperarm_L/R and a torso body BEFORE authoring "
                   "cloth, or the cloak falls through him. Reported by "
                   "CLOTH_SETUP.md:23-26; counted here, not inherited."
                   % (len(bodies), PHYSICS_MIN_BODIES))
        return

    # ---- [2] census the existing state FIRST, so "nothing changed" is a visible fact
    lib = unreal.GNClothAuthorLibrary
    before_fail = ""
    before = lib.census_cloth_asset(CLOTH_ASSET)
    say("census BEFORE: bPassed=%s failures=%s" % (before.is_passed, before.failures))
    if before.is_passed:
        say("a cloth asset is already configured; re-running will rebuild it. That is a real "
            "edit -- stop here unless you mean it.")
        if MODE == "DRY":
            return

    # ---- [3] author
    if MODE == "DRY":
        say("DRY: would call AuthorClothAsset(%s, %s, refbone=%s)"
            % (SKELETAL_MESH, CLOTH_ASSET, REFERENCE_BONE))
        return

    after_fail = ""
    res = lib.author_cloth_asset(SKELETAL_MESH, CLOTH_ASSET,
                                 REFERENCE_BONE, PHYSICS_ASSET, after_fail)
    for st in res.stages:
        nums = ", ".join("%s=%.6g" % (k, v) for k, v in sorted(st.numbers.items()))
        say("  stage %-11s passed=%-5s %s %s"
            % (st.stage, st.is_passed, nums, st.notes))

    # ---- [4] census AFTER, independently. A successful Build() is not the claim; a
    #         successful census of the saved asset is.
    post_fail = ""
    post = lib.census_cloth_asset(CLOTH_ASSET)
    say("census AFTER: bPassed=%s failures=%s" % (post.is_passed, post.failures))

    # ---- [5] receipt
    receipt = {
        "mode": MODE,
        "cloth_asset": CLOTH_ASSET,
        "skeletal_mesh": SKELETAL_MESH,
        "physics_asset": PHYSICS_ASSET,
        "physics_bodies": bodies,
        "reference_bone": REFERENCE_BONE,
        "census_before_passed": bool(before.is_passed),
        "census_before_failures": before.failures,
        "author_passed": bool(res.is_passed),
        "author_failures": res.failures,
        "stages": [{"stage": s.stage, "passed": bool(s.is_passed),
                    "numbers": {k: float(v) for k, v in s.numbers.items()},
                    "notes": s.notes} for s in res.stages],
        "census_after_passed": bool(post.is_passed),
        "census_after_failures": post.failures,
    }
    with open(RECEIPT, "w") as f:
        json.dump(receipt, f, indent=1)
    say("wrote %s (%d B)" % (RECEIPT, os.path.getsize(RECEIPT)))

    # ---- [6] fail loud. Exit non-zero when the author's own verdict or the census disagrees.
    if not res.is_passed:
        say("FAIL: AuthorClothAsset reported failure: %s" % res.failures)
        sys.exit(1)
    if not post.is_passed:
        say("FAIL: AuthorClothAsset SUCCEEDED but the saved asset does not census clean: %s"
            % post.failures)
        sys.exit(1)
    if not post.stages or all(not s.is_passed for s in post.stages):
        say("FAIL: the census produced no passing stage. An empty result is not a pass.")
        sys.exit(1)
    say("OK: %s is a cloth asset with simulation data." % CLOTH_ASSET)


if __name__ == "__main__":
    main()
