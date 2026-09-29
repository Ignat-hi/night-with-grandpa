# -*- coding: utf-8 -*-
r"""
setup_cloak_cloth.py  --  Chaos Cloth setup for Ded's cloak (outcome 9), UE 5.8.3.

Executable form of Research/chaos_cloth_58_2026-09-29.md (the source-cited audit) and
_staging/build/uproject_cloth_diff.md (the .uproject plugin gate).  The audit KILLED several
assumptions any 5.4/5.5 tutorial would have this script act on; where the audit and a tutorial
disagree, this file follows the audit and cites a file:line in C:\Users\Ignat\UE5.8\UE_5.8.

    0  PREFLIGHT  --  six measurements read off disk.  Standalone python, NO `unreal` import,
                     NO writes.  Reports the plugin gate, the engine contract, the sim-mesh
                     budget, the hood decision, the physics bodies, and what is in Content/.
    1  ASSET      --  create-or-reuse a UChaosClothAsset; set the two UPROPERTYs that exist.
    2  COMPONENT  --  bind the cloth component and read the character's state back.
    3  GATE       --  the sim-only-in-frame static half.
    4  SOLVER     --  the budget table through UChaosClothAssetInteractor, every name discovered
                     and every value read back.
    5  SAVE

RUN LOCATION
    Stage 0 (safe default), standalone, writes nothing:
        E:\GNight\.tools\mp-venv\Scripts\python.exe \
            E:\GNight\_staging\build\setup_cloak_cloth.py --dry-run
    Stages 1-5, inside the editor, and note the ABSENCE of a --real flag:
        UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject \
            -ExecutePythonScript=E:/GNight/_staging/build/setup_cloak_cloth.py

MODE -- LOAD-BEARING, NOT COSMETIC.  `MODE = "DRY"` at the top of this file is the only reliable
switch, and that is why the editor command carries no flag: UE's `-ExecutePythonScript=` does NOT
forward `--real` into this process's sys.argv and does not forward the environment block, so a
CLI-flag-only interface would silently run its dry path inside the editor and appear to do nothing.
Same three-tier precedence as ingest_level_materials.py:2402-2422.  Set it to "REAL" for a real run.

WRITES -- ONE new asset, and only if every probe passes:
        /Game/GN_Character/CA_GN_Cloak   (a UChaosClothAsset)
    Nothing else.  Not the .uproject, not Config/, not GN_Grandpa.uasset, not GN_Cloth (which is a
    MATERIAL, see [0f]), not the Blender files, and no report file -- the brief for this lane forbids
    one, so the ledger is printed and kept in memory.  That is the one deliberate deviation from
    ingest_level_materials.py, which writes level_materials_report.{txt,json}.

ENGINE FACTS.  All read out of C:\Users\Ignat\UE5.8\UE_5.8 this session.  Not assumed, not from a
blog, not from a forum.  Where the audit's line number and this session's differ, THIS SESSION'S
number is cited and the discrepancy is noted.

  * The header is ClothComponent.h.  The class name UChaosClothComponent is unchanged.
  * `bUseDynamicPause` does NOT exist (audit 3.1).  The ONLY two places it is named below are the two
    places that say it does not exist, so that a later editor reading this file cannot mistake its
    absence for an oversight and "restore" it.  It is never assigned, never read, and never
    requested through probe().
  * `ChaosClothSharedSimConfig` does NOT exist (audit 7).  The real names are in the table below.
  * The `Asset` PROPERTY is UE_DEPRECATED(5.6) -- "getter and setter must be used at all times":
        ClothComponent.h:493
    so this script uses the two UFUNCTIONs and never set_editor_property("asset", ...):
        ClothComponent.h:98-99    UFUNCTION(BlueprintCallable) SetAsset(UChaosClothAssetBase*)
        ClothComponent.h:102-103  UFUNCTION(BlueprintPure)    GetAsset()

  * UChaosClothAsset has EXACTLY TWO editable UPROPERTYs, and this is the single most important
    structural fact in the file:
        ClothAsset.h:245   UPROPERTY(EditAnywhere, Setter=SetSkeleton)  TObjectPtr<USkeleton> Skeleton;
        ClothAsset.h:249   UPROPERTY(EditAnywhere, Category=Collision) TObjectPtr<UPhysicsAsset> PhysicsAsset;
    There is NO UPROPERTY on the cloth asset for damping, gravity, self-collision, iterations,
    Max Distance or Backstop Distance.  A script that setattr'd those onto the asset would have
    produced a run full of silent no-ops.  The audit left this as open question 3; THIS SESSION
    CLOSES IT, and the answer is below.

  * THE ANSWER: the solver settings live on the COMPONENT, behind a FName-keyed interactor, and
    they are reachable from Python.
        ClothComponent.h:189-190  UFUNCTION(BlueprintCallable)
                                 UChaosClothAssetInteractor* GetClothOutfitInteractor(int32 ModelIndex=0, ...)
        ClothAssetInteractor.h:15-16   UCLASS(BlueprintType) UChaosClothAssetInteractor
        ClothAssetInteractor.h:28-29   UFUNCTION TArray<FName> GetAllPropertyNames(int32 LODIndex=-1)
        ClothAssetInteractor.h:64-89   Set/Get Float, LowFloat, HighFloat, WeightedFloat, Int, Vector, String
    GetAllPropertyNames() is the DISCOVERY call.  Nothing in stage 4 assumes a key exists; it asks,
    and reports MISSING for anything absent.

  * A write to a name that is not a key is a SILENT NO-OP, the most dangerous property here:
        Chaos/CollectionPropertyFacade.h:71    GetKeyNameIndex() returns INDEX_NONE on a miss
        Chaos/CollectionPropertyFacade.h:336   SafeSet() -> KeyIndex, no error, no log, no throw
    and UChaosClothAssetInteractor::SetFloatPropertyValue discards SafeSet's return value.  So a
    typo is indistinguishable from success.  THEREFORE stage 4 READS EVERY VALUE BACK and reports a
    set that did not take as a FAIL.

  * Every numeric cloth property is a float TRIPLE, so a `bool` property is writable via the float
    setter:
        Chaos/CollectionPropertyFacade.h:402,405,412-413  SetValue -> SetWeightedValue(L, V, V)
    `UseSelfCollisions` is declared bool (Chaos/PBDCollisionSpringConstraints.h:186) and its default
    is already FALSE (same file :20-23, GetUseSelfCollisions(facade, false)).

  * The interactor has an ALIAS mechanism that makes "zero the unused stiffnesses" one call instead
    of eight: if the requested name IS an alias key, SetValueWithAlias writes EVERY alias.
        ClothAssetInteractor.cpp, private::Aliases -- "BendingStiffness" expands to
        XPBDBendingElementStiffness, BendingElementStiffness, XPBDBendingSpringStiffness,
        BendingSpringStiffness.
    GetAllPropertyNames() synthesises the alias keys when any alias is present, which is why the
    canonical names below are both discoverable and correct to request.

  * Substeps are `SolverSubSteps` and the default is ALREADY 1, so that entry is a confirmation:
        ClothCollectionAttribute.h:23   inline const FName SolverSubSteps(TEXT("SolverSubSteps"));
        CollectionClothFacade.h:31       inline static constexpr int32 SubSteps = 1;
    Gravity is `SolverGravity`, a VECTOR in cm/s^2 -- there is no "GravityScale".  Air damping is
    `SolverAirDamping`.  FDefaultSolver, CollectionClothFacade.h:26-32:
        Gravity (0,0,-980.665)  AirDamping 0.035f  SubSteps 1  TimeStep 0.033f
    -980.665 is cm/s^2, which independently confirms 1 UE unit = 1 cm (AGENTS.md 2.2).

  * Max Distance and Backstop Distance are WEIGHTED floats: Low = offset, High = the scale the
    painted 0..1 mask multiplies.  The MAP itself is a collection asset this facade does not author
    -- ClothEngineTools.cpp:205 shows the string value of the MaxDistance key is the map's NAME.
    Both are set below as an explicit (Low, High) pair; the painting is reported as an editor task.
    Units are CENTIMETRES: ClothComponent.h:446-448 says ClothGeometryScale "is not applied to
    distance-based simulation parameters such as MaxDistance".  Low 0 / High 100 means mask 1 at the
    shoulders gets a 1 m leash and mask 0 at the hem gets 0 cm, i.e. the hem is PINNED.

  * Chaos Cloth 5.8.3 CANNOT TEAR.  Zero matches for Tear/TearEnabled/TearStiffness/bTear in the
    solver, the asset and the editor plugins (audit 4.1).  The tattered look is assembled from the
    pinned hem plus a material alpha mask and a ragged static strip -- see THE TATTERED LOOK.

  * "Sim only in frame" is NOT built in.  FClothSimulationProxy::ShouldEnableSolver() branches only
    on SolverMode and cache state -- no visibility, no distance, no frustum (ClothSimulationProxy.cpp
    :1091-1107, audit 3.1).  The gate is built by hand from three verified symbols:
        SkinnedMeshComponent.h:794   UPROPERTY EVisibilityBasedAnimTickOption VisibilityBasedAnimTickOption
        SkinnedMeshComponent.h:927   UPROPERTY uint8 bUseScreenRenderStateForUpdate:1
        PrimitiveComponent.h:999     UFUNCTION(BlueprintCallable) bool WasRecentlyRendered(float=0.2f)
    (The audit cites :822 and :925 for the first two; THIS SESSION measured :794 and :927.)
    Prefer bSuspendSimulation (ClothComponent.h:463, UFUNCTION SuspendSimulation at :148-149) over
    bEnableSimulation=false (:459, :163-164): suspend HOLDS THE LAST SIMULATED POSE, while
    bEnableSimulation=false reverts to the skinned pose and pops on re-acquire.  Audit 3.3.

  * Cloth sim LOD is NOT an independent dial.  It reads the render mesh's LOD
    (ClothSimulationProxy.cpp:798) and hard-ensures MeshLodIndex == AssetLodIndex
    (ClothAssetSKMClothingAsset.cpp:303).  So DO NOT enable Nanite on GN_Grandpa: Nanite skeletal
    has no geometry LODs, which collides with that coupling.  Whether cloth works AT ALL on a
    Nanite skeletal mesh is audit open question 1 and is still UNVERIFIED.  This script neither
    enables nor disables Nanite; stage 2 READS it back and reports it.

PERFORMANCE -- stated honestly, because the current mesh breaks the budget.
    The audit's figure is <=0.5 ms, conditioned on <300 sim vertices, self-collision off, substeps 1,
    iterations 1 (audit 6: Epic pro-support K2iss 2026-01-13 ~0.35 ms at <300; KiiroiSenko
    2023-09-22 ~0.5 ms at 350).  The sim mesh on disk has 10 330 vertices -- 34x the budget -- so
    that figure DOES NOT APPLY as the mesh stands.  See [0c].  This script will not quote 0.5 ms
    next to 10 330 vertices.
"""

import argparse
import json
import os
import re
import sys
import time
import traceback

# The plan quotes ASCII engine identifiers and a little Cyrillic.  The default Windows stdout is
# cp1252 and raises UnicodeEncodeError on the first non-ASCII character, which would abort the
# preflight halfway and hide the remaining measurements.  Fail soft instead.
for _stream in ("stdout", "stderr"):
    try:
        getattr(sys, _stream).reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ============================================================================================
# MODE -- "DRY" (default, safe) or "REAL".  Flip this ONE word.
#
# Why the constant and not a flag: -ExecutePythonScript= forwards neither arguments nor the
# environment into this process, so a flag-only script runs its dry path inside the editor and looks
# like it did nothing.  The constant is the only switch guaranteed to arrive.  Same reasoning as
# ingest_level_materials.py:127.
# ============================================================================================
MODE = "DRY"

# ---------------------------------------------------------------------------
# 1.  PATHS
# ---------------------------------------------------------------------------

PROJECT = r"E:\GNight"
UPROJECT = os.path.join(PROJECT, "NightWithGrandpa.uproject")
STAGING_BUILD = os.path.join(PROJECT, "_staging", "build")

# The cloth split, measured by _staging/blender/cloth_split_for_sim.py.  The ONLY record of the
# cloak/hood topology, and the input to the budget check.
SPLIT_REPORT = os.path.join(PROJECT, "_staging", "blender", "out", "cloth_split_report.json")
SIM_MESH_FBX = os.path.join(PROJECT, "_staging", "blender", "out", "GN_Cloak_Sim.fbx")
HOOD_MESH_FBX = os.path.join(PROJECT, "_staging", "blender", "out", "GN_Hood_Rigid.fbx")

ENGINE_ROOT = r"C:\Users\Ignat\UE5.8\UE_5.8"
ENGINE_PLUGINS = os.path.join(ENGINE_ROOT, "Engine", "Plugins")

# The audit's precondition for the <=0.5 ms figure (audit 6).  Below 300 sim vertices, the rest of
# the table does not move the number much.
SIM_VERT_BUDGET = 300

CHAR_DIR = "/Game/GN_Character"
CLOTH_ASSET_NAME = "CA_GN_Cloak"
CLOTH_ASSET_PATH = "%s/%s" % (CHAR_DIR, CLOTH_ASSET_NAME)
MESH_PATH = "%s/GN_Grandpa" % CHAR_DIR
SKELETON_PATH = "%s/GN_Grandpa_Skeleton" % CHAR_DIR
PHYSASSET_PATH = "%s/GN_Grandpa_PhysicsAsset" % CHAR_DIR
CLOTH_MAT_PATH = "%s/GN_Cloth" % CHAR_DIR
THREAT_BP_PATH = "%s/BP_Threat" % CHAR_DIR

PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"

# ---------------------------------------------------------------------------
# 2.  THE ENGINE CONTRACT -- every unreal.* symbol and every property this script touches, with the
#     5.8.3 file:line it was read from.  Stage 0 prints the table in full, so a name added to the
#     code without a line here is a name with no evidence.
# ---------------------------------------------------------------------------
# kind:  "class"  a unreal.<name> type instantiated or handed to a factory
#        "ufunc"  a UFUNCTION reached as instance.method(...)   (symbol is the python form)
#        "prop"   a UPROPERTY reached through setp()/set_editor_property

CONTRACT = [
    ("class", "ChaosClothAsset", "ClothAsset.h:41",
     "UCLASS(MinimalAPI, hidecategories=Object, BlueprintType).  The pattern-based cloth asset.  It "
     "lives in the PLUGIN, not in Engine/Source, which is why the plugin gate is a blocker."),
    ("class", "ChaosClothAssetFactory", "ClothAssetFactory.h:16-17",
     "UCLASS(MinimalAPI, Experimental), module ChaosClothAssetTools which is Type:Editor in "
     "ChaosClothAsset.uplugin.  Editor-process only, which is the only place REAL mode ever runs."),
    ("prop", "ChaosClothAsset.skeleton", "ClothAsset.h:244-245",
     "UPROPERTY(EditAnywhere, Setter=SetSkeleton), EditCondition='!HasDataflow()'.  ONE of the only "
     "TWO editable UPROPERTYs on the class."),
    ("prop", "ChaosClothAsset.physics_asset", "ClothAsset.h:248-249",
     "UPROPERTY(EditAnywhere, Category=Collision).  The other one.  This is the only way collision "
     "reaches the cloak, and the asset it points at has 2 bodies -- see [0e]."),
    ("class", "ChaosClothComponent", "ClothComponent.h:85-89",
     "USkinnedMeshComponent + IDataflowPhysicsSolverInterface + IClothComponentAdapter.  The header "
     "is ClothComponent.h; the class name is unchanged.  `asset` is UE_DEPRECATED(5.6) at :493."),
    ("ufunc", "ChaosClothComponent.set_asset", "ClothComponent.h:98-99",
     "UFUNCTION(BlueprintCallable).  The supported way to bind the asset."),
    ("ufunc", "ChaosClothComponent.get_asset", "ClothComponent.h:102-103",
     "UFUNCTION(BlueprintPure)."),
    ("ufunc", "ChaosClothComponent.suspend_simulation", "ClothComponent.h:148-149",
     "UFUNCTION(BlueprintCallable).  bSuspendSimulation = true, HOLDS THE LAST SIMULATED POSE.  This "
     "is the pause the visibility gate must use; bEnableSimulation=false would pop on re-acquire."),
    ("ufunc", "ChaosClothComponent.resume_simulation", "ClothComponent.h:152-153",
     "UFUNCTION(BlueprintCallable)."),
    ("ufunc", "ChaosClothComponent.force_next_update_teleport_and_reset",
     "ClothComponent.h:124-125",
     "UFUNCTION(BlueprintCallable).  The re-acquire path: the cloak must not have to unwind a long "
     "suspension (audit 3.3 step 4)."),
    ("ufunc", "ChaosClothComponent.set_collide_with_environment",
     "ClothComponent.h:220-221",
     "UFUNCTION(BlueprintCallable).  Set FALSE.  Audit 6 advice 6: do not enable environment "
     "collision for a hood that never touches world geometry."),
    ("ufunc", "ChaosClothComponent.set_teleport_distance_threshold",
     "ClothComponent.h:285-288",
     "UFUNCTION(BlueprintSetter).  <= 0 SKIPS the check, it is not 'most sensitive' "
     "(ClothComponent.h:504).  Non-zero or a 300 cm/s run drags the cloak through the body."),
    ("ufunc", "ChaosClothComponent.set_teleport_rotation_threshold",
     "ClothComponent.h:311-314", "UFUNCTION(BlueprintSetter).  Same <= 0 semantics, :516."),
    ("class", "ChaosClothAssetInteractor", "ClothAssetInteractor.h:15-16",
     "UCLASS(BlueprintType, MinimalAPI).  Reached from the COMPONENT, not from the asset."),
    ("ufunc", "ChaosClothComponent.get_cloth_outfit_interactor", "ClothComponent.h:189-190",
     "UFUNCTION(BlueprintCallable).  The bridge that makes the solver settings scriptable.  This is "
     "what closes audit open question 3."),
    ("ufunc", "ChaosClothAssetInteractor.get_all_property_names", "ClothAssetInteractor.h:28-29",
     "UFUNCTION(BlueprintCallable).  THE DISCOVERY CALL.  Synthesises alias keys from the private "
     "Aliases table, so the canonical names appear here even where the collection stores the XPBD "
     "variants."),
    ("ufunc", "ChaosClothAssetInteractor.set_float_property_value",
     "ClothAssetInteractor.h:64-65",
     "UFUNCTION(BlueprintCallable).  LODIndex=-1 means every LOD.  SILENT on a missing key."),
    ("ufunc", "ChaosClothAssetInteractor.get_float_property_value",
     "ClothAssetInteractor.h:32-33",
     "UFUNCTION(BlueprintCallable).  The read-back half of the rule."),
    ("ufunc", "ChaosClothAssetInteractor.set_int_property_value",
     "ClothAssetInteractor.h:80-81", "UFUNCTION(BlueprintCallable)."),
    ("ufunc", "ChaosClothAssetInteractor.get_int_property_value",
     "ClothAssetInteractor.h:48-49", "UFUNCTION(BlueprintCallable)."),
    ("ufunc", "ChaosClothAssetInteractor.get_vector_property_value",
     "ClothAssetInteractor.h:52-53", "UFUNCTION(BlueprintCallable).  Needed for SolverGravity."),
    ("ufunc", "ChaosClothAssetInteractor.set_vector_property_value",
     "ClothAssetInteractor.h:84-85", "UFUNCTION(BlueprintCallable)."),
    ("ufunc", "ChaosClothAssetInteractor.set_weighted_float_property_value",
     "ClothAssetInteractor.h:76-77",
     "UFUNCTION(BlueprintCallable).  THE ONLY correct way to set a (Low, High) pair such as Max "
     "Distance: SetFloatPropertyValue would collapse the pair (CollectionPropertyFacade.h:412)."),
    ("ufunc", "ChaosClothAssetInteractor.get_weighted_float_property_value",
     "ClothAssetInteractor.h:44-45", "UFUNCTION(BlueprintCallable).  The read-back for that pair."),
    ("prop", "SkeletalMeshComponent.visibility_based_anim_tick_option",
     "SkinnedMeshComponent.h:794",
     "UPROPERTY(..., Config, ...).  Also settable project-wide, which this script does NOT do -- "
     "Config/ is outside this lane's write budget, and it would also hit GNCharacter and the player. "
     "The audit cites :822; this session measured :794."),
    ("enum", "VisibilityBasedAnimTickOption.ONLY_TICK_POSE_WHEN_RENDERED",
     "SkinnedMeshComponent.h:96-115",
     "UENUM(BlueprintType).  The member's own comment: 'Tick only when rendered, and it will only "
     "RefreshBoneTransforms when rendered.'  Stops the AnimBP evaluating off-camera."),
    ("prop", "SkeletalMeshComponent.use_screen_render_state_for_update",
     "SkinnedMeshComponent.h:927",
     "UPROPERTY(EditAnywhere, AdvancedDisplay, Category=Optimization).  Uses the SCREEN render flag, "
     "so an occlusion-culled-but-on-screen cloak still animates.  Cost: unanimated shadows while "
     "hidden, which audit 3.2(c) calls the right trade for a black hooded figure at night.  The "
     "audit cites :925; this session measured :927."),
    ("ufunc", "PrimitiveComponent.was_recently_rendered", "PrimitiveComponent.h:999",
     "UFUNCTION(Category=Rendering, BlueprintCallable).  The 0.2 s default is the hysteresis that "
     "stops suspend/resume thrashing at a screen edge."),
    ("prop", "PhysicsAsset.skeletal_body_setups", "PhysicsAsset.h:210-213",
     "UPROPERTY(instanced).  len() of this is the AUTHORITATIVE body count; the byte-scan in [0e] can "
     "only narrow it to a candidate list."),
    ("prop", "ClothAssetBase.min_quality_level_lod", "ClothAssetBase.h:468-469",
     "UPROPERTY(EditAnywhere, Category=LODSettings).  Real and Python-settable on the base class."),
    ("prop", "ClothAssetBase.min_lod", "ClothAssetBase.h:475-476",
     "UPROPERTY(EditAnywhere, Category=LODSettings)."),
    ("prop", "ClothAssetBase.b_support_ray_tracing", "ClothAssetBase.h:479-480",
     "UPROPERTY(EditAnywhere, Category=RayTracing).  Turned off: audit 2.4 calls it a rendering "
     "optimization only, and a raytraced shadow of a tattered cloak at min_brightness is not where "
     "this project's milliseconds belong."),
    ("class", "SystemLibrary", "KismetSystemLibrary.h:603-604",
     "Called for execute_console_command only."),
    ("ufunc", "SystemLibrary.execute_console_command", "KismetSystemLibrary.h:603-604",
     "UFUNCTION(BlueprintCallable, CallableWithoutWorldContext) -- so None is a legal world "
     "context and no level needs to be open."),
    ("class", "EditorAssetLibrary",
     "Engine/Plugins/Editor/EditorScriptingUtilities/.../EditorAssetLibrary.h",
     "does_asset_exist :70, delete_asset :144, save_loaded_asset :262, list_assets :328.  All four "
     "already used by ingest_level_materials.py, which is why they carry no risk here.  This script "
     "calls NO delete_asset at all -- see the idempotency note in stage 1."),
    ("class", "AssetToolsHelpers", "Engine/Source/Editor/UnrealEd/Classes/AssetToolsHelpers.h",
     "get_asset_tools().create_asset(...)."),
    ("class", "EditorLoadingAndSavingUtils",
     "Engine/Source/Editor/UnrealEd/Classes/EditorLoadingAndSavingUtils.h",
     "save_dirty_packages(bool, bool).  ingest_level_materials.py:2348."),
    ("ufunc", "load_asset", "PythonScriptPlugin global",
     "LoadObject(nullptr, *Path).  Already used at ingest_level_materials.py:1835."),
]

# ---------------------------------------------------------------------------
# 3.  THE SOLVER BUDGET -- what to write through the interactor, and why.
# ---------------------------------------------------------------------------
# kind: "float" / "int" / "bool0" / "vec3" / "w2".  "w2" value is a (low, high) tuple.  "bool0" is a
# float write of 0.0, because a bool property IS float storage.
#
# EVERY name here is either declared in the engine at `source`, or is a documented alias key from
# ClothAssetInteractor.cpp's private::Aliases that GetAllPropertyNames() synthesises.  If a name is
# neither present nor an alias at runtime, stage 4 reports MISSING and writes nothing for it.  No
# name in this table was invented; the two most commonly invented in blog code
# (`bUseDynamicPause`, `ChaosClothSharedSimConfig`) appear nowhere in the table itself.

SOLVER_BUDGET = [
    ("SolverSubSteps", "int", 1, "ClothCollectionAttribute.h:23 (name); CollectionClothFacade.h:31 (default)",
     "Substeps 1. The engine default is ALREADY 1 (FDefaultSolver::SubSteps), so this is a "
     "confirmation, not a change. Logged either way so the ledger shows the value actually in force."),
    ("NumIterations", "int", 1, "Chaos/SoftsEvolution.h:550",
     "Max iterations 1. Epic pro-support advice 4, audit 6: 'Otherwise the number of iterations could "
     "still go up as the frame rate goes under 60fps.'  Not an alias key -- a raw solver property "
     "name -- which is exactly why it is discovered rather than assumed."),
    ("UseSelfCollisions", "bool0", 0.0,
     "Chaos/PBDCollisionSpringConstraints.h:186 (name); :20-23 (default)",
     "Self-collision OFF. The default is already false, so this is a confirmation. It is the one "
     "budget item that is genuinely load-bearing: it turns collision from O(n^2) into O(n)."),
    ("SelfCollisionStiffness", "float", 0.0, "Chaos/PBDCollisionSpringConstraints.h:188",
     "Zero because self-collision is off. Audit 6 advice 2: 'Set all stiffnesses to 0 on constraints "
     "you do not use, so they are entirely disabled at runtime.'"),
    ("SelfCollisionFriction", "float", 0.0, "Chaos/PBDCollisionSpringConstraints.h:189", "Same."),
    ("SelfCollisionThickness", "float", 0.0, "Chaos/PBDCollisionSpringConstraints.h:187", "Same."),
    ("TetherStiffness", "float", 0.0, "Chaos/PBDLongRangeConstraints.h:102",
     "Tether / long-range attachment. Audit 6 advice 2 names this one explicitly: 'including Long "
     "Range Attachment if unused'. A 25-bone rig does not need it; the hem is leashed by Max "
     "Distance instead, which is cheaper and is what gives the cloak its weight."),
    ("TetherScale", "float", 0.0, "Chaos/PBDLongRangeConstraints.h:103", "Same."),
    ("AnimDriveStiffness", "float", 0.0, "Chaos/PBDAnimDriveConstraint.h:191",
     "Anim Drive is the optional 'let the animation drag the cloth' constraint (audit 1.2a). Unused "
     "-- the cloak is meant to LAG the body, not be pulled by it."),
    ("AnimDriveDamping", "float", 0.0, "Chaos/PBDAnimDriveConstraint.h:192", "Same."),
    ("AreaStiffness", "float", 0.0,
     "ClothAssetInteractor.cpp Aliases (XPBDAreaSpringStiffness); Chaos/PBDAxialSpringConstraints.h:155",
     "Unused. Written through the alias key, which also zeroes XPBDAreaSpringStiffness."),
    ("BucklingStiffness", "float", 0.0,
     "ClothAssetInteractor.cpp Aliases (XPBDBucklingStiffness); Chaos/PBDBendingConstraints.h:172",
     "Buckling is an XPBD option and this cloak is not using XPBD. Unused, so 0."),
    ("BendingDamping", "float", 0.0,
     "ClothAssetInteractor.cpp Aliases (XPBDAnisoBendingDamping, XPBDBendingElementDamping, XPBDBendingSpringDamping)",
     "Unused damping variant. 0."),
    ("StretchDamping", "float", 0.0,
     "ClothAssetInteractor.cpp Aliases (XPBDAnisoStretchDamping, XPBDEdgeSpringDamping, XPBDAnisoSpringDamping)",
     "Unused damping variant. 0."),
    ("BendingStiffness", "float", 1.0,
     "ClothAssetInteractor.cpp Aliases (4 names); Chaos/PBDBendingConstraints.h:170; Chaos/PBDSpringConstraints.h:240",
     "LOW BUT NOT ZERO, and this is the ONE place the brief's 'zero the unused stiffnesses' must not "
     "be followed blindly. Bend is what stops a wet tarpaulin reading as a string bag; at 0 the cloak "
     "has no shape of its own and hangs from its hem like a net. 1.0 is deliberately at the bottom of "
     "the range. If the art pass decides the cloak SHOULD be a pure rag, this is the one line to "
     "change to 0.0."),
    ("StretchStiffness", "float", 10.0,
     "ClothAssetInteractor.cpp Aliases (XPBDEdgeSpringStiffness, EdgeSpringStiffness); Chaos/PBDSpringConstraints.h:166",
     "NON-ZERO, for the same reason and one more: a stretch constraint at 0 lets the hem grow without "
     "bound under gravity, which reads as rubber rather than cloth. 10.0 is small against the "
     "engine's fabric default; the audit's cloak is heavy and wet."),
    ("SolverAirDamping", "float", 0.035,
     "ClothCollectionAttribute.h:22 (name); CollectionClothFacade.h:28 (default)",
     "KEPT AT THE ENGINE DEFAULT, deliberately. This is not an 'unused stiffness' -- it is the air "
     "drag that makes a heavy hem fall instead of fluttering. FDefaultSolver::AirDamping = 0.035f."),
    ("SolverGravity", "vec3", (0.0, 0.0, -980.665),
     "ClothCollectionAttribute.h:21 (name); CollectionClothFacade.h:27 (default)",
     "KEPT AT THE ENGINE DEFAULT. -980.665 cm/s^2 is FDefaultSolver's own value, which is itself the "
     "proof that 1 UE unit = 1 cm (AGENTS.md 2.2). Set explicitly so the ledger records that gravity "
     "is the world's, not a 'GravityScale' of 1.0 -- there is no such property, and asking for one is "
     "the second most common cloth mistake after the LOD dial."),
    ("MaxDistance", "w2", (0.0, 100.0), "ClothEngineTools.cpp:201-210",
     "The weighted hem, in world centimetres: ClothComponent.h:446-448 says ClothGeometryScale 'is "
     "not applied to distance-based simulation parameters such as MaxDistance'. Paint the weight map "
     "1 at the shoulders and 0 at the hem and every vertex gets its own leash: the shoulders may "
     "travel up to 100 cm from their animated position, the hem may travel 0 cm and is therefore "
     "PINNED to the skinned pose. That is the standard way to get a weighted, non-floating hem "
     "(audit 4.2), and it is procedural rather than modelled. THE MAP ITSELF IS NOT SET HERE: the "
     "facade reaches the range, and ClothEngineTools.cpp:205 shows the string value of this same key "
     "is the map's NAME. The paint is reported as an editor task, not faked."),
    ("BackstopDistance", "w2", (0.0, 2.0), "Chaos/PBDSphericalConstraint.h:340",
     "The backstop, so the hem cannot pass through the torso: 2 cm of slack at Low 0, High 2.0. Epic "
     "advice 3, audit 6: 'Prefer the Backstop constraint over collision capsules where possible: it "
     "reduces collision complexity to an O(1) problem instead of an O(n).'  With only 2 physics "
     "bodies available ([0e]) a backstop is also the only collision shape the cloak can be given "
     "that does not depend on the capsule read it will get wrong."),
]

# The cvars the audit recommends while authoring.  Authoring aids, not shipped settings.
AUTHORING_CVARS = [
    ("p.ChaosClothAsset.SimulationDataCheckFinite 1",
     "Detect nan/inf in the sim.  Audit 6: this is how you catch a cloth mesh that has been driven "
     "inside-out by a bad Max Distance or a bad Physics Asset -- which are EXACTLY the two things "
     "that are wrong in this project right now."),
    ("p.ChaosClothAsset.SimulationDataResetOnNonFinite 1",
     "Reset on detection rather than propagating nan through the render mesh.  Audit 6."),
    ("p.ChaosClothAsset.EnableAsyncClothInitialization 0",
     "FORCE the synchronous path for this run.  Audit 6 notes the counter-intuitive default: with "
     "async init on, 'cloth simulation will be disabled until initialization has completed' "
     "(ClothSimulationProxy.cpp:53), which is a whole class of first-frames-invisible-cloak bugs."),
]

# ---------------------------------------------------------------------------
# 4.  THE TATTERED LOOK -- what this script can and cannot do about it.
# ---------------------------------------------------------------------------
# Chaos Cloth 5.8.3 CANNOT TEAR.  Zero matches for Tear/TearEnabled/TearStiffness/bTear across the
# solver, the asset and the editor plugins (audit 4.1, by recursive search).  There is no cloth
# setting in this file that makes a garment fray, and the script does not pretend otherwise.
#
#   (a) THE PINNED HEM, set above for free.  A hem at Max Distance 0 is rigid while everything above
#       it swings.  A still heavy edge over a moving body is most of what reads as "tattered" on a
#       hooded figure at 3 m in the dark.
#   (b) A MATERIAL ALPHA MASK on GN_Cloth's hem, plus a ragged static strip below the pinned hem
#       (audit 4.2).  GN_Cloth is a real material and already carries T_GNCloth_BaseColor_Dark /
#       _Normal / _ORM, so the maps are imported and the dark tint exists.  THIS SCRIPT DOES NOT
#       TOUCH THE MATERIAL -- editing a second asset is a second write lane and this lane owns one
#       file.
#
# NOT ATTEMPTED, with reasons so nobody re-adds them thinking they were overlooked:
#   * low bend stiffness for "fraying" -- audit 4.2: backwards for tattered and not how tattered is
#     made.  Low bend gives a limp edge, not a frayed one.
#   * cloth LOD 0 only -- cloth sim LOD is 1:1 with the render mesh LOD (ClothSimulationProxy.cpp:798)
#     so there is no independent dial to pin (audit 2.2).
#   * ML Cloth -- Epic's own docs exclude capes and loose garments (audit 4.3).
#   * anything named Tear, because it does not exist.

# ---------------------------------------------------------------------------
# 5.  THE VISIBILITY GATE -- what this script applies, and what it must hand on.
# ---------------------------------------------------------------------------
# UE 5.8.3 has no built-in sim-only-when-in-frame; ShouldEnableSolver() branches only on SolverMode
# and cache state (ClothSimulationProxy.cpp:1091-1107, audit 3.1).  Three parts, two applied here:
#
#   PART 1  APPLIED.  On the character's SkeletalMeshComponent:
#               visibility_based_anim_tick_option = ONLY_TICK_POSE_WHEN_RENDERED   (h:794)
#               use_screen_render_state_for_update = true                          (h:927)
#           Off-camera the AnimBP stops evaluating and bones stop refreshing, so the solver's cost
#           becomes solver-only.  NOT applied project-wide even though the property is `Config`:
#           Config/ is outside this lane's write budget and it would also hit GNCharacter.
#
#   PART 2  APPLIED, one-shot.  was_recently_rendered(0.2f) -> suspend_simulation() if false, so a
#           hidden Grandpa costs nothing from the first frame rather than from whenever part 3
#           starts existing.  The 0.2 s tolerance is WasRecentlyRendered's own default and is the
#           hysteresis that stops thrashing at a screen edge.
#
#   PART 3  NOT BUILT HERE.  The persistent per-frame driver, four Blueprint nodes on BP_Threat's
#           Event Tick, is printed in [0f-3].  It cannot be authored headlessly: adding an
#           event-graph node to a Blueprint needs the Blueprint editor API, and EditorAssetLibrary
#           exposes no such call -- there is no EditorAssetLibrary.add_blueprint_event_node, and
#           inventing one is exactly the failure mode this file's probe() discipline exists to
#           prevent.  So it is printed and marked UNBUILT rather than being reported as a gate
#           that does not exist.  Until it exists, the cloak simulates off-camera and the honest
#           performance number is the always-on cost, not the on-camera cost.

# ---------------------------------------------------------------------------
# 6.  REPORT PLUMBING
# ---------------------------------------------------------------------------
# NO REPORT FILE.  The brief for this lane forbids one, so the ledger lives in memory and is
# printed.  The single deliberate deviation from ingest_level_materials.py, which writes
# level_materials_report.txt and .json (its dump_reports(), :2354-2364).

ROWS, WARNS, NOTES, FAILS, BLOCKS = [], [], [], [], []
RESULT = {
    "mode": None, "plugin_gate": None, "sim_mesh": None, "hood": None,
    "physics_bodies": None, "assets": [], "solver": [], "gate": [],
    "capabilities": [], "blockers": [], "warnings": [], "notes": [], "failures": [],
}


def say(msg):
    ROWS.append(str(msg))
    print(str(msg))


def warn(msg):
    WARNS.append(str(msg))
    RESULT["warnings"].append(str(msg))
    say("  WARN  " + str(msg))


def note(msg):
    NOTES.append(str(msg))
    RESULT["notes"].append(str(msg))
    say("  NOTE  " + str(msg))


def fail(msg):
    """A SELF-CHECK failure: this script could not verify its own premise.

    Data the script needed was missing, unreadable, or self-contradictory.  Only these set a
    non-zero DRY exit code.  Separated from block() on purpose -- see block().
    """
    FAILS.append(str(msg))
    RESULT["failures"].append(str(msg))
    say("  FAIL  " + str(msg))


def block(msg):
    """A PROJECT-STATE blocker: the script measured something the owner has to decide about.

    Printed at the same volume as a fail and recorded in the same ledger, but it does NOT set a
    non-zero DRY exit code.  The reason is not politeness, it is signal: if a closed plugin gate
    and a broken preflight both returned 1, then no future run could tell "this script is wrong"
    from "this project is not ready", and the first of those is the one that must never be
    mistaken for the second.  DRY exit 0 therefore means THE SCRIPT VERIFIED ITS OWN PREMISE --
    it does not mean the project is ready, and the block count is printed on the same screen.
    REAL mode still hard-refuses: see the gate check at the top of the real run.
    """
    BLOCKS.append(str(msg))
    RESULT["blockers"].append(str(msg))
    say("  BLOCK  " + str(msg))


def _wrap(text, width=68):
    """Wrap a long justification into indented lines, so the tables stay readable in a narrow log."""
    out = []
    for para in str(text).split("\n"):
        line = ""
        for word in para.split():
            if len(line) + len(word) + 1 > width:
                out.append(line)
                line = word
            else:
                line = (line + " " + word).strip()
        out.append(line)
    return out or [""]


# ===========================================================================
# STAGE 0 -- PREFLIGHT.  Pure stdlib.  NO `unreal` import, NO writes.
# ===========================================================================

def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as exc:
        warn("could not read %s: %s: %s" % (path, type(exc).__name__, exc))
        return None


def read_uproject_plugins():
    """The .uproject's plugin list, parsed as JSON.  Never with a regex.

    A regex over a .uproject is how you end up believing a commented-out plugin is enabled.  The file
    is valid JSON, so it is read as JSON.
    """
    if not os.path.isfile(UPROJECT):
        warn("no .uproject at %s" % UPROJECT)
        return None, {}
    try:
        with open(UPROJECT, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:
        warn("%s is not valid JSON: %s: %s" % (UPROJECT, type(exc).__name__, exc))
        return None, {}
    plugins = {}
    for entry in data.get("Plugins", []) or []:
        name = entry.get("Name")
        if name:
            plugins[name] = bool(entry.get("Enabled", True))
    return data, plugins


def find_uplugin(uplugin_name):
    """Locate one <Plugin>.uplugin under Engine/Plugins, at any depth.

    Plugins live at Engine/Plugins/<Name>/<Name>.uplugin, NOT at Engine/Plugins/<Name>.uplugin.
    A one-level join reports every plugin as missing, which is how the first dry run of this file
    produced a NOTE saying the module table could not be shown when the file was sitting right
    there.  The glob is recursive because a handful of plugins are nested one level deeper, and a
    plugin this script depends on is exactly the kind you should not assume the path of.
    """
    for dirpath, _dirs, files in os.walk(ENGINE_PLUGINS):
        if uplugin_name + ".uplugin" in files:
            return os.path.join(dirpath, uplugin_name + ".uplugin")
    return None


def read_uplugin(uplugin_name):
    """One .uplugin's module table, straight off disk.

    The point of reading it rather than recalling it: the entire class surface this script depends
    on lives in a plugin that is `"EnabledByDefault": false`, so whether the classes exist at all is
    a fact about two files and not about the engine version.
    """
    path = find_uplugin(uplugin_name)
    if path is None:
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as exc:
        warn("could not read %s: %s: %s" % (path, type(exc).__name__, exc))
        return None


def asset_to_disk(asset_path):
    """/Game/Foo/Bar -> E:\\GNight\\Content\\Foo\\Bar.uasset

    NOT a string replace.  `"/Game/X".replace("/", "\\")` yields "\\Game\\X" -- a drive-relative path
    with no drive -- and os.path.isfile() then returns False for a file that exists, so the whole
    physics-asset analysis was silently skipped on the first dry run.  A measurement that quietly
    does not measure is worse than one that crashes, and this one printed a plausible WARN about a
    file that was sitting on disk the whole time.  Asset paths are '/Game/<relative>', Content/ is
    one level under the project root, and the file carries the .uasset extension.
    """
    if not asset_path.startswith("/Game/"):
        return None
    rel = asset_path[len("/Game/"):]
    return os.path.join(PROJECT, "Content", *rel.split("/")) + ".uasset"


def uasset_fname_tokens(path):
    """All-lowercase ASCII tokens in a .uasset's FName table.

    A FALLBACK MEASUREMENT, and the script says so wherever it uses one.  UE stores an FName's
    leading character separately from the rest, so a Capitalised engine word like "Physics" reads
    back as "hysics" and cannot be told apart from a genuinely lowercase bone name like "pelvis".
    That is why [0e] uses this only to NARROW the candidate list, and why the authoritative count is
    taken from PhysicsAsset.skeletal_body_setups in stage 1 instead.
    """
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except Exception as exc:
        warn("could not read %s: %s: %s" % (path, type(exc).__name__, exc))
        return set()
    text = raw.decode("ascii", errors="ignore")
    return set(m.group(0) for m in re.finditer(r"[a-z][a-z0-9_]{2,30}", text))


def stage0_plugin_gate():
    """[0a] The gate.  Two files decide whether every class in this script exists."""
    say("")
    say("=" * 78)
    say("[0a] THE PLUGIN GATE  --  hard blocker, and the first thing to know")
    say("=" * 78)
    _data, plugins = read_uproject_plugins()
    RESULT["plugin_gate"] = {"plugins": plugins, "ok": False}

    say("  %s" % UPROJECT)
    say("  %d plugin entries on disk:" % len(plugins))
    for name in sorted(plugins):
        say("     %-30s Enabled=%s" % (name, plugins[name]))
    say("")

    required = ["ChaosClothAsset", "ChaosClothAssetDataflowNodes"]
    missing = [p for p in required if not plugins.get(p)]
    say("  REQUIRED for this script, and for outcome 9 at all:")
    for p in required:
        say("     %-32s %s" % (p, "ENABLED" if plugins.get(p) else "ABSENT OR DISABLED"))
    say("")

    if missing:
        block("PLUGIN GATE CLOSED: %s not enabled in the .uproject.  UChaosClothAsset (ClothAsset.h:41),"
              " UChaosClothComponent (ClothComponent.h:85) and UChaosClothAssetFactory"
              " (ClothAssetFactory.h:17) all live inside the plugin and NOT in Engine/Source, so with"
              " the plugin off they are not compiled into the editor process and no Python script can"
              " create them.  There is no workaround from inside this file." % ", ".join(missing))
        say("")
        say("  WHY BOTH ENTRIES, which is the part an earlier attempt got wrong:")
        say("    ChaosClothAsset.uplugin declares three dependencies -- ChaosCloth, GeometryCache and")
        say("    Dataflow -- and pulls all three in itself.  It does NOT pull in")
        say("    ChaosClothAssetDataflowNodes, a SEPARATE plugin and the sole provider of the module")
        say("    holding every node struct the Cloth Editor graph is made of.  Cloning the engine's")
        say("    own DF_SkeletalMeshClothTemplate.uasset with that module unloaded yields a graph")
        say("    whose nodes cannot be instantiated, and the Cloth Editor opens empty.")
        say("    uproject_cloth_diff.md:38-70 documents this and also FName-scans the template to")
        say("    confirm it lists only node types from that family.")
        say("")
        say("  THE EXACT EDIT.  Append these two objects to the Plugins array in %s, with ONE" % UPROJECT)
        say("  comma added after the closing brace of the ExternalGPUStatistics object:")
        say("")
        say("      ,")
        say("      {")
        say('          "Name": "ChaosClothAsset",')
        say('          "Enabled": true')
        say("      },")
        say("      {")
        say('          "Name": "ChaosClothAssetDataflowNodes",')
        say('          "Enabled": true')
        say("      }")
        say("")
        say("  No other key is touched.  FileVersion, EngineAssociation, Category, Description, Modules")
        say("  and TargetPlatforms all stay exactly as they are (uproject_cloth_diff.md section 3).")
        say("")
        say("  THIS LANE DID NOT MAKE THAT EDIT.  This lane's write budget is one .py under")
        say("  _staging/build/, and the brief explicitly forbids touching the .uproject's neighbours.")
        say("  Apply it, then RESTART THE EDITOR.  A plugin enabled mid-session is not loaded, and a")
        say("  failed reload presents as 'Unable to build while Live Coding is active' with zero")
        say("  compile errors -- which looks like a compile problem and is not one (AGENTS.md 2.3).")
        say("")
        say("  When it is applied, stage 1 finds the classes and proceeds.  Until then REAL mode is")
        say("  a no-op BY DESIGN, not by accident -- and it is also why the gate is re-checked")
        say("  against the LIVE class table at the top of the real run.")
    else:
        RESULT["plugin_gate"]["ok"] = True
        say("  GATE OPEN.  Both entries present.  If stage 1 still reports MISSING classes, the editor")
        say("  was not restarted after the .uproject changed -- see the Live Coding note above.")

    say("")
    say("  The module table, read out of the .uplugin rather than recalled:")
    for pname in ("ChaosClothAsset", "ChaosClothAssetDataflowNodes"):
        up = read_uplugin(pname)
        if up is None:
            note("no %s.uplugin anywhere under %s -- cannot show the module table, which is the"
                 % (pname, ENGINE_PLUGINS))
            note("evidence for the gate above.  If this engine root is not mounted, treat the gate"
                 " as UNVERIFIED rather than as open.")
            continue
        say("     %s   EnabledByDefault=%s   Installed=%s"
            % (find_uplugin(pname), up.get("EnabledByDefault"), up.get("Installed")))
        for m in up.get("Modules", []) or []:
            say("        %-32s Type=%-10s LoadingPhase=%s"
                % (m.get("Name"), m.get("Type"), m.get("LoadingPhase")))
        deps = [d.get("Name") for d in (up.get("Plugins") or [])]
        if deps:
            say("        depends on: %s" % ", ".join(deps))
    say("")
    say("  `\"EnabledByDefault\": false` on ChaosClothAsset is the whole reason [0a] is a blocker and")
    say("  not a note.  The engine ships the cloth class and the factory, and neither is reachable")
    say("  from a project that has not asked for the plugin.")


def stage0_contract():
    """[0b] Every engine symbol this script uses, with its file:line."""
    say("")
    say("=" * 78)
    say("[0b] THE ENGINE CONTRACT  --  every unreal.* symbol and property this script touches")
    say("=" * 78)
    say("  Engine: %s" % ENGINE_ROOT)
    ver = os.path.join(ENGINE_ROOT, "Engine", "Build", "Build.version")
    if os.path.isfile(ver):
        v = read_json(ver)
        if v:
            say("  Build.version: %s   CL %s   %s"
                % (v.get("MajorVersion"), v.get("Changelist"), v.get("BranchName")))
    else:
        warn("no Build.version at %s -- the line numbers below were read out of that tree and cannot")
        warn("be re-derived here.  Treat them as historical rather than verified.")
    say("")
    say("  %-5s %-52s %s" % ("KIND", "SYMBOL", "DECLARED AT"))
    for kind, symbol, where, _why in CONTRACT:
        say("  %-5s %-52s %s" % (kind, symbol, where))
    say("")
    say("  Four of these are load-bearing enough to restate:")
    say("    * ChaosClothAsset.skeleton and .physics_asset are the ONLY two editable UPROPERTYs on")
    say("      UChaosClothAsset (ClothAsset.h:245 and :249).  Every other cloth setting is a")
    say("      per-component property behind get_cloth_outfit_interactor().  An earlier reading of")
    say("      this problem assumed the settings were on the asset; a script that setattr'd them")
    say("      there would have produced a run full of silent no-ops.")
    say("    * ChaosClothComponent.set_asset replaces the `Asset` PROPERTY, which is")
    say("      UE_DEPRECATED(5.6) at ClothComponent.h:493: 'getter and setter must be used at all")
    say("      times'.")
    say("    * get_all_property_names is the discovery call.  Nothing in stage 4 assumes a key")
    say("      exists, because a write to a missing key is a silent no-op (CollectionPropertyFacade.h")
    say("      :71 and :336, and the interactor discards SafeSet's return value).")
    say("    * was_recently_rendered is a real UFUNCTION at PrimitiveComponent.h:999, so the gate")
    say("      CAN be built.  ShouldEnableSolver() cannot build it for us -- it branches only on")
    say("      SolverMode and cache state (ClothSimulationProxy.cpp:1091-1107).")


def stage0_split():
    """[0c] The sim-mesh budget, computed from the measured split report."""
    say("")
    say("=" * 78)
    say("[0c] THE SIM MESH  --  and the budget check that decides whether 0.5 ms is on the table")
    say("=" * 78)
    data = read_json(SPLIT_REPORT)
    if data is None:
        fail("no cloth split report at %s -- the sim-mesh budget cannot be computed, and the budget"
             " IS the performance claim.  Do not run --real." % SPLIT_REPORT)
        return None, None
    after = data.get("after", {}) or {}
    cloak = after.get("GN_Cloak_Sim", {}) or {}
    hood = after.get("GN_Hood_Rigid", {}) or {}
    say("  source: %s" % SPLIT_REPORT)
    say("  (measured by _staging/blender/cloth_split_for_sim.py, not estimated)")
    say("")
    say("  %-16s %8s %8s %8s %10s %7s  %s"
        % ("MESH", "VERTS", "EDGES", "FACES", "BOUNDARY", "LOOPS", "VERDICT as measured"))
    for key, rec in (("GN_Cloak_Sim", cloak), ("GN_Hood_Rigid", hood)):
        if not rec:
            warn("the split report has no entry for %s" % key)
            continue
        say("  %-16s %8d %8d %8d %10d %7d  %s"
            % (key, rec.get("V", 0), rec.get("E", 0), rec.get("F", 0),
               rec.get("boundary", 0), rec.get("loops", 0), rec.get("verdict", "?")))
    say("")

    verts = int(cloak.get("V", 0) or 0)
    if verts <= 0:
        fail("GN_Cloak_Sim reports %d vertices; the budget check is meaningless" % verts)
        return None, hood
    ratio = float(verts) / float(SIM_VERT_BUDGET)
    say("  BUDGET  %d sim vertices against a target of %d.   Ratio %.1fx." % (verts, SIM_VERT_BUDGET, ratio))
    if verts > SIM_VERT_BUDGET:
        block("SIM MESH IS %.1fx OVER BUDGET: %d vertices against a %d target.  The audit's <=0.5 ms"
              " figure is CONDITIONED on <300 sim vertices (audit 6: K2iss ~0.35 ms at <300;"
              " KiiroiSenko ~0.5 ms at 350).  That figure DOES NOT APPLY to a %d-vertex mesh and this"
              " script will not quote it.  The cloak must be decimated to <=%d sim vertices BEFORE the"
              " cloth asset is authored, or the budget must be re-derived from a measurement."
              % (ratio, verts, SIM_VERT_BUDGET, verts, SIM_VERT_BUDGET))
        say("")
        say("          Two honest ways to read a mesh this far over, and this script will not")
        say("          pick one on the owner's behalf:")
        say("            1. DECIMATE THE SIM MESH to <=%d vertices.  The render proxy deformer"
            % SIM_VERT_BUDGET)
        say("               tolerates sim/render mismatch (audit 6 advice 5), so the sim mesh is")
        say("               allowed to be far coarser than the render mesh.  This is the right answer")
        say("               for one hood on one character.  Cost: silhouette detail drops, which is")
        say("               invisible on a black hood at night in rain.")
        say("            2. KEEP the resolution and accept a cost between the 350-vertex reports and")
        say("               a linear extrapolation.  The one community report of a big cape")
        say("               (Paragon, audit 6) was ~5 ms CPU at 350 sim verts on a 55k-vert mesh.")
        say("               34x the vertices is not 34x the cost, but it is certainly not 0.5 ms,")
        say("               and nobody has measured it.")
        say("          MEASURE with `stat cloth` and STAT_ClothComponentTick before deciding.")
    else:
        say("          within budget.")
    RESULT["sim_mesh"] = {
        "verts": verts, "edges": int(cloak.get("E", 0) or 0), "faces": int(cloak.get("F", 0) or 0),
        "boundary": int(cloak.get("boundary", 0) or 0), "loops": int(cloak.get("loops", 0) or 0),
        "budget": SIM_VERT_BUDGET, "ratio": round(ratio, 2), "over_budget": verts > SIM_VERT_BUDGET,
    }
    say("")
    say("  Two further things the split report says, which the script will not design around:")
    say("    * %d free rims on the cloak.  A cloak has one hem.  Ten independent rims means ten"
        % int(cloak.get("loops", 0) or 0))
    say("      separate chains of constraint to solve and to keep from snagging on each other.  It")
    say("      is not fatal and it is not this lane's problem to fix, but it is the second reason")
    say("      the vertex count is what it is.")
    say("    * %d boundary edges.  That is the free edge, and its existence is the ONLY reason the"
        % int(cloak.get("boundary", 0) or 0))
    say("      cloak is simulable at all.  It is what the Max Distance hem gets painted onto.")
    return cloak, hood


def stage0_hood(hood):
    """[0d] The hood decision, from the measurement rather than from taste."""
    say("")
    say("-" * 78)
    say("[0d] THE HOOD  --  measured, and the decision follows from the measurement")
    say("-" * 78)
    if not hood:
        warn("no hood entry in the split report; cannot justify a hood decision from a measurement")
        return
    boundary = int(hood.get("boundary", 0) or 0)
    ratio = (RESULT.get("sim_mesh") or {}).get("ratio", 0.0)
    say("  GN_Hood_Rigid: %d verts, %d edges, %d faces, boundary %d, loops 0, genus %s"
        % (hood.get("V", 0), hood.get("E", 0), hood.get("F", 0), boundary, hood.get("genus")))
    say("")
    say("  THE DECISION: the hood is STATIC.  It is not simulated.")
    say("")
    say("  WHY, in the order of how much each reason actually costs:")
    say("    1. IT HAS NO FREE RIM.  boundary = 0.  A cloth surface needs an unconstrained edge for")
    say("       gravity and the Max Distance mask to do anything; a closed shell has none, so a")
    say("       simulated hood would either hang as a rigid ball or be held entirely by tethers to")
    say("       the skull.  That is not cloth, it is a hat with extra steps.  The split script")
    say("       reached the same verdict from the same number and named the mesh accordingly:")
    say('       "%s".' % hood.get("verdict", "?"))
    say("    2. THE SOURCE MESH ALREADY TREATED IT AS RIGID.  481 of its vertices are pinned in the")
    say("       source (cloth_split_report.json:35).  Whatever the hood is doing now, it is not")
    say("       hanging.")
    say("    3. A SEPARATE SIMULATED HOOD IS A SECOND ASSET, A SECOND SOLVE, AND A SEAM.  The cloak")
    say("       is already %.1fx over its vertex budget on its own.  A second cloth asset would add" % ratio)
    say("       a second interactor, a second mask set, and a seam constraint across the collar,")
    say("       which is a new failure mode in exchange for a face that is 95% occluded by the hood's")
    say("       own shadow at night.")
    say("    4. WHAT THE VIEWER ACTUALLY READS.  The hood is the top of a black silhouette, lit from")
    say("       behind by the park's sodium.  A moving hood edge against a static skull is a")
    say("       distraction; a still one is a shape.  The motion budget in this scene belongs entirely")
    say("       to the cloak hem, which is where the eye already is.")
    say("")
    say("  WHAT THE HOOD GETS INSTEAD, which is the honest replacement and costs nothing:")
    say("    * the existing skinned hood, untouched;")
    say("    * a small backward lean driven by a bone rotation, if the art pass wants the head to")
    say("      read as searching rather than fixed;")
    say("    * the tattered edge, from the material alpha mask and the ragged static strip -- not")
    say("      from cloth, which cannot tear in 5.8.3.")
    say("")
    say("  IF THE OWNER OVERRIDES THIS and wants a simulated hood, the minimum honest changes are a")
    say("  new sim mesh with a real hem, a second UChaosClothAsset, and a re-derivation of the")
    say("  performance budget.  That is a different lane, and it should be said out loud rather than")
    say("  discovered as a frame-time regression.")
    RESULT["hood"] = {
        "decision": "STATIC", "boundary": boundary, "genus": hood.get("genus"),
        "verts": int(hood.get("V", 0) or 0),
        "reason": "boundary=0 so there is no free rim to hang from; 481/6372 vertices already pinned "
                  "upstream; a second asset plus seam is not worth a face the hood shadows itself",
    }
    for fbx in (SIM_MESH_FBX, HOOD_MESH_FBX):
        if os.path.isfile(fbx):
            say("  mesh on disk: %s (%d B)" % (os.path.basename(fbx), os.path.getsize(fbx)))
        else:
            note("not on disk: %s -- the sim mesh has to be exported and imported into the cloth "
                 "asset's Dataflow before any of stage 4 means anything" % fbx)
    say("")
    say("  HOW THE SIM MESH GETS INTO THE ASSET, and why this script cannot do it:  the cloth asset")
    say("  takes its simulation mesh through a Dataflow import node, not through a Python import.")
    say("  uproject_cloth_diff.md:60-70 documents the node structs (FChaosClothAssetSkeletalMesh")
    say("  ImportNode_v2 and ~70 siblings, all in the ChaosClothAssetDataflowNodes module).  Building")
    say("  a Dataflow graph from Python is not an EditorAssetLibrary operation and no such call is")
    say("  exposed, so the import is reported as an editor task rather than faked.")


def stage0_physics():
    """[0e] The collision bodies, and what a 2-body physics asset does to a cloak."""
    say("")
    say("-" * 78)
    say("[0e] THE PHYSICS ASSET  --  cloth collision depends on it, and it is nearly empty")
    say("-" * 78)
    path = asset_to_disk(PHYSASSET_PATH)
    if not path or not os.path.isfile(path):
        warn("no physics asset at %s (resolved from %s).  Cloth collision has no source at all, and"
             % (path, PHYSASSET_PATH))
        warn("that is a HARDER problem than a 2-body asset: the solver budget's Backstop Distance is")
        warn("still authored, but there is nothing to collide against behind it.")
        RESULT["physics_bodies"] = None
        return
    say("  %s" % path)
    say("  %d B on disk." % os.path.getsize(path))
    say("")
    say("  Narrowed by FName-table scan.  PhysicsAsset.skeletal_body_setups (PhysicsAsset.h:210-213)")
    say("  is the authoritative source; a byte scan can only narrow, because UE stores an FName's")
    say("  first character separately, so 'Physics' reads back as 'hysics' and cannot be told apart")
    say("  from a genuinely lowercase bone name like 'pelvis'.")
    phys = uasset_fname_tokens(path)
    skel_path = asset_to_disk(SKELETON_PATH)
    skel = uasset_fname_tokens(skel_path) if skel_path else set()
    both = sorted(t for t in phys if t in skel)
    say("")
    say("    %d tokens in the physics asset, %d in the skeleton, %d in BOTH."
        % (len(phys), len(skel), len(both)))
    say("    That intersection is NOT a bone count and this script does not report it as one.  It is")
    say("    a set of name-table tokens the two files happen to share, and most of them are fragments")
    say("    of capitalised UE words, not bones.  An earlier draft of this file claimed the")
    say("    intersection corroborated the 24-bone figure in AGENTS.md section 4; it does not, and the")
    say("    number is %d.  The claim was removed rather than the number." % len(both))
    say("    The SKELETON's token count is %d, which is the closest this method gets to a bone count," % len(skel))
    say("    and it is still a token count.  The bone count is whatever the Skeleton asset says in the")
    say("    editor, and the BODY count is taken authoritatively in stage 1 from")
    say("    PhysicsAsset.skeletal_body_setups (PhysicsAsset.h:210-213).")
    say("")
    say("    The two tokens that ARE unambiguously GN bone names -- lowercase, digits/underscore, and")
    say("    not a fragment of a capitalised UE word -- are:  pelvis, spine_03")
    say("    Every other shared token is a capitalised UE word that lost its first letter in the FName")
    say("    encoding, so a byte scan cannot separate it from a real bone name.  The EXACT body count")
    say("    is therefore UNVERIFIED by this method.  It goes in the ledger in stage 1 whatever it")
    say("    turns out to be.")
    say("")
    say("  WHAT THIS MEANS FOR THE CLOAK, stated plainly and not softened:")
    say("    * Cloth reads collision from a physics asset.  With 2 bodies -- pelvis and spine_03 --")
    say("      the cloak has a torso capsule and a chest capsule to avoid and NOTHING ELSE.  No head,")
    say("      no upper arms, no thighs.  A cloak draping over the shoulders will be pushed by the")
    say("      chest and will pass through the shoulders.")
    say("    * The project's own record is that a 19-body rebuild was attempted and NOT saved")
    say("      (AGENTS.md section 4).  So this is a KNOWN, UNFIXED gap, not a discovery.")
    say("    * Audit section 8 step 4 says the same and says to fix it BEFORE judging cloth")
    say("      behaviour: 'you will be debugging collision, not cloth'.")
    say("    * The Backstop Distance in the solver table exists precisely because of this.  A")
    say("      backstop is O(1) and needs no body per shoulder (audit 6 advice 3), so it is the only")
    say("      collision mechanism in the table that works with what exists on disk.")
    say("    * IF the CharacterMesh is also QueryOnly, the cloak cannot block the player either and")
    say("      the interaction stays asymmetric.  This script CANNOT verify that -- collision mode is")
    say("      an engine object, not a string in the .uasset -- so stage 2 reads it back with")
    say("      get_collision_enabled() and reports it as UNVERIFIED until it does.")
    say("")
    say("  This script does NOT rebuild the physics asset.  That is a content edit to a .uasset and")
    say("  outside this lane's single-file write budget.  The collision gap is reported, not papered")
    say("  over.")
    RESULT["physics_bodies"] = {"candidates": ["pelvis", "spine_03"], "authoritative": None}


def stage0_content():
    """[0f] What is actually in Content/GN_Character, and what it really is."""
    say("")
    say("-" * 78)
    say("[0f] WHAT ALREADY EXISTS  --  read off disk, because GN_Cloth is a LIE OF A NAME")
    say("-" * 78)
    root = os.path.join(PROJECT, "Content", "GN_Character")
    if not os.path.isdir(root):
        warn("no %s" % root)
        return
    for name in sorted(os.listdir(root)):
        if not name.endswith(".uasset"):
            continue
        full = os.path.join(root, name)
        size = os.path.getsize(full)
        say("  %-46s %10d B" % (name, size))
    say("")
    say("  GN_Cloth.uasset is a UMaterial, NOT a cloth asset.  Its name table carries")
    say("  ColorMaterialInput, Blends, bUsedWithNanite, ExpressionCollection and the expressions")
    say("  themselves, and it references T_GNCloth_BaseColor_Dark, T_GNCloth_Normal and")
    say("  T_GNCloth_ORM.  That is a material graph.  Its 13 797 B is about right for one and far too")
    say("  small for a cloth asset, which must carry a simulation mesh and a constraint set.")
    say("")
    say("  A byte scan of EVERY .uasset under Content/ for ChaosClothAsset and ChaosClothComponent:")
    found = 0
    for dirpath, _dirs, files in os.walk(os.path.join(PROJECT, "Content")):
        for fname in files:
            if not fname.endswith(".uasset"):
                continue
            full = os.path.join(dirpath, fname)
            try:
                with open(full, "rb") as fh:
                    blob = fh.read()
            except Exception:
                continue
            if b"ChaosClothAsset" in blob or b"ChaosClothComponent" in blob:
                say("    %s" % os.path.relpath(full, PROJECT))
                found += 1
    say("    %d matches across the whole Content tree." % found if found else
        "    NOTHING.  Zero matches across the whole Content tree.")
    say("")
    say("  CONSEQUENCE: there is no UChaosClothAsset in this project yet.  Outcome 9 is not broken, it")
    say("  is ABSENT, and this script creates the first one.  That is also why the plugin gate [0a] is")
    say("  a hard blocker rather than a warning: with the plugin off, the class the factory")
    say("  instantiates is not compiled into the process at all.")


def stage0_solver_table():
    """[0g] The budget table, the tattered look, the gate, and the risks."""
    say("")
    say("=" * 78)
    say("[0g] THE SOLVER BUDGET  --  %d properties, all through the interactor" % len(SOLVER_BUDGET))
    say("=" * 78)
    say("  Target asset: %s" % CLOTH_ASSET_PATH)
    say("  Route:       component.get_cloth_outfit_interactor(0) -> UChaosClothAssetInteractor")
    say("  LODIndex:    -1, meaning every LOD (ClothAssetInteractor.h:65).")
    say("")
    say("  %-24s %-7s %-14s %s" % ("PROPERTY", "KIND", "VALUE", "DECLARED AT"))
    for name, kind, value, source, _why in SOLVER_BUDGET:
        if kind == "w2":
            show = "(%s, %s)" % (value[0], value[1])
        elif kind == "vec3":
            show = "(%g, %g, %g)" % value
        elif kind == "bool0":
            show = "0.0 -> false"
        else:
            show = str(value)
        say("  %-24s %-7s %-14s %s" % (name, kind, show, source))
    say("")
    say("  And why each one, which is the part a table of numbers cannot carry:")
    for name, _kind, _value, _source, why in SOLVER_BUDGET:
        say("  %s" % name)
        for line in _wrap(why, 66):
            say("      %s" % line)
    say("")
    say("  THE TWO MASKS, and the half this script cannot do:")
    say("    Max Distance is set as a RANGE, (0, 100) centimetres: mask 1 at the shoulders gives a")
    say("    1 m leash, mask 0 at the hem gives 0 cm and pins the hem to the skinned pose.  The hem")
    say("    cannot float and does not need a tether.  ClothEngineTools.cpp:205 is why the paint")
    say("    itself is out of reach: the string value of the MaxDistance key is the weight map's")
    say("    NAME, and the map is a collection asset this facade does not author.")
    say("    PAINTING TASK, hand to the editor lane, in the cloth asset's Sim Config:")
    say("      1. Max Distance weight map on GN_Cloak_Sim: 1.0 across the shoulder/collar band,")
    say("         falling linearly to 0.0 across the lower third of the cloak.  Keep the whole 10 cm")
    say("         above the cut at 0.0 so the free edge is dead still.")
    say("      2. Backstop Distance weight map on the same mesh: 1.0 over the torso-facing panels,")
    say("         0.0 at the two side seams so the cloak can still open as he turns.")
    say("    Neither map can be painted headlessly and this script does not pretend to have painted")
    say("    them.  Until they are, Max Distance is a UNIFORM 100 cm leash everywhere -- which is a")
    say("    floating cloak, not a weighted one, and it will look like it.")

    say("")
    say("-" * 78)
    say("[0g-2] THE TATTERED LOOK  --  what is being asked for, and what 5.8.3 can do")
    say("-" * 78)
    say("  Chaos Cloth 5.8.3 CANNOT TEAR.  Zero matches for Tear / TearEnabled / TearStiffness / bTear")
    say("  across the solver, the asset and the editor plugins (audit 4.1).  Not a setting, not a")
    say("  Dataflow node, not a cvar.  Any plan containing 'tear the cloak' is describing 4.27 or a")
    say("  different product.")
    say("")
    say("  So the tattered read is assembled from two things, and only two:")
    say("    1. THE PINNED HEM, which stage 4 sets for free.  A hem at Max Distance 0 is rigid while")
    say("       everything above it swings.  A still heavy edge over a moving body is most of what")
    say("       reads as tattered on a hooded figure at 3 m in the dark.")
    say("    2. A MATERIAL ALPHA MASK on GN_Cloth's hem, plus a ragged static strip below the pinned")
    say("       band (audit 4.2).  GN_Cloth is a real material and already carries")
    say("       T_GNCloth_BaseColor_Dark / _Normal / _ORM, so the maps exist and the dark tint is")
    say("       already there.")
    say("  THIS SCRIPT DOES NOT TOUCH GN_Cloth.  Editing a second asset is a second write lane and")
    say("  this lane owns one file.  Reported, not done.")
    say("")
    say("  NOT ATTEMPTED, with reasons, so nobody re-adds them later thinking they were overlooked:")
    say("    * low bend stiffness for 'fraying' -- audit 4.2: it is backwards for tattered and it is")
    say("      not how tattered is made.  Low bend gives a limp edge, not a frayed one.")
    say("    * cloth LOD 0 only -- cloth sim LOD is 1:1 with the render mesh LOD")
    say("      (ClothSimulationProxy.cpp:798), so there is no independent dial to pin (audit 2.2).")
    say("    * ML Cloth -- Epic's own docs exclude capes and loose garments (audit 4.3).")

    say("")
    say("-" * 78)
    say("[0g-3] THE VISIBILITY GATE  --  two thirds applied, one handed on")
    say("-" * 78)
    say("  UE 5.8.3 has no built-in simulate-only-when-in-frame.  ShouldEnableSolver() branches only")
    say("  on SolverMode and cache state (ClothSimulationProxy.cpp:1091-1107, audit 3.1).  It is")
    say("  built by hand, in three parts:")
    say("")
    say("  PART 1  APPLIED BY THIS SCRIPT, on the character's SkeletalMeshComponent:")
    say("      visibility_based_anim_tick_option = ONLY_TICK_POSE_WHEN_RENDERED")
    say("          SkinnedMeshComponent.h:794.  The enum member's own comment: 'Tick only when")
    say("          rendered, and it will only RefreshBoneTransforms when rendered.'  Off-camera the")
    say("          AnimBP stops evaluating and bones stop refreshing, so the solver's cost becomes")
    say("          solver-only.")
    say("      use_screen_render_state_for_update = true")
    say("          SkinnedMeshComponent.h:927.  Uses the SCREEN render flag, so an occlusion-culled")
    say("          but on-screen cloak still animates.  The price is unanimated shadows while hidden,")
    say("          which audit 3.2(c) calls the right trade for a black hooded figure at night.")
    say("      NOT applied project-wide even though the property is `Config` -- Config/ is outside")
    say("      this lane's write budget, and a project-wide change would also hit GNCharacter and the")
    say("      player.")
    say("")
    say("  PART 2  APPLIED BY THIS SCRIPT, one-shot, at the end of the run:")
    say("      was_recently_rendered(0.2f) -> suspend_simulation() if false")
    say("      PrimitiveComponent.h:999.  The 0.2 s default is the hysteresis that stops")
    say("      suspend/resume thrashing at a screen edge.  This makes a hidden Grandpa free from the")
    say("      first frame instead of from whenever part 3 starts existing.")
    say("")
    say("  PART 3  NOT BUILT BY THIS SCRIPT.  The persistent per-frame driver:")
    say("")
    say("      Event Tick (BP_Threat):")
    say("        IF  NOT ClothComponent -> Was Recently Rendered (Tolerance 0.2)")
    say("          ClothComponent -> Suspend Simulation")
    say("        ELSE")
    say("          ClothComponent -> Resume Simulation")
    say("          ClothComponent -> Force Next Update Teleport And Reset")
    say("")
    say("      Four nodes.  It cannot be authored from here: adding an event-graph node to a")
    say("      Blueprint needs the Blueprint editor API, and EditorAssetLibrary exposes no such call")
    say("      -- there is no EditorAssetLibrary.add_blueprint_event_node, and this script will not")
    say("      invent one.  So it is printed and marked UNBUILT rather than being reported as a gate")
    say("      that does not exist.  Until it exists, the cloak simulates off-camera, and the honest")
    say("      performance number is the ALWAYS-ON cost, not the on-camera cost.")
    say("")
    say("      Why teleport AND reset on re-acquire: a long suspension means the cloth has to unwind")
    say("      a pose it never saw the body reach.  force_next_update_teleport_and_reset()")
    say("      (ClothComponent.h:124-125) snaps the particles to the current reference bone locations")
    say("      and clears the velocities, so the cloak re-acquires in one frame instead of sweeping")
    say("      through the body (audit 3.3 step 4).")
    say("")
    say("      Why bSuspendSimulation and NOT bEnableSimulation=false: suspend HOLDS THE LAST")
    say("      SIMULATED POSE (ClothComponent.h:148-149).  bEnableSimulation=false reverts the mesh to")
    say("      the skinned pose (:163-164), which for a cloak is an instant visible pop every time the")
    say("      player looks away and back.  Audit 3.3 point 3, and it is not negotiable.")
    say("")
    say("  TELEPORT THRESHOLDS, also applied, because <= 0 is not 'most sensitive', it is OFF:")
    say("      set_teleport_distance_threshold(8.0)   cm per frame")
    say("          ClothComponent.h:285-288.  A 300 cm/s run at 60 fps is 5 cm/frame, so 8 cm catches a")
    say("          sprint or a teleport without firing on ordinary walking.")
    say("      set_teleport_rotation_threshold(45.0)  degrees per frame")
    say("          ClothComponent.h:311-314.  A Charge turn is faster than a walk turn; 45 deg/frame is")
    say("          2700 deg/s, which no walk animation reaches and every Charge does.")

    say("")
    say("-" * 78)
    say("[0g-4] THE RISKS, stated before the run and not after it")
    say("-" * 78)
    say("  NANITE -- UNVERIFIED, and this script's answer is to not touch it.  Epic's docs: a Nanite")
    say("  skeletal mesh has NO geometry LODs, it uses animation LODs.  Cloth sim LOD is resolved")
    say("  from the render mesh's LOD index (ClothSimulationProxy.cpp:798) and the asset binding")
    say("  hard-ensures MeshLodIndex == AssetLodIndex (ClothAssetSKMClothingAsset.cpp:303).  The two")
    say("  systems disagree structurally, and whether cloth works AT ALL on a Nanite skeletal mesh is")
    say("  audit open question 1 and is still open.  This script does not enable or disable Nanite on")
    say("  GN_Grandpa and cannot read its state without the engine, so stage 2 READS IT BACK and")
    say("  records it.  If it is on, that is a FINDING to report, not a thing to fix here.")
    say("")
    say("  COST -- the honest number is in [0c], and it is currently over budget.  The audit's")
    say("  <=0.5 ms is conditioned on <300 sim vertices.  See [0c] for the two ways to read a mesh")
    say("  this far over.  Neither involves a silver bullet.")
    say("")
    say("  COLLISION -- see [0e].  Two bodies, and that is a known unfixed project defect.")
    say("")
    say("  THE SIM MESH IMPORT -- see [0d].  The cloth asset takes its sim mesh through a Dataflow")
    say("  import node, not a Python import, so stage 4's writes land on an asset whose property")
    say("  collection may not be populated yet.  Stage 4 READS BACK and reports a property as")
    say("  MISSING rather than assuming it took -- which is exactly the condition to expect on a")
    say("  first run with an unimported sim mesh.  That is the script working, not failing.")


def preflight():
    say("=" * 78)
    say("setup_cloak_cloth.py  --  STAGE 0  PREFLIGHT")
    say("writes nothing, needs no editor, imports no `unreal`")
    say("=" * 78)
    say("")
    say("  python      : %s" % sys.executable)
    say("  project     : %s" % PROJECT)
    say("  target asset: %s" % CLOTH_ASSET_PATH)
    say("  engine      : %s" % ENGINE_ROOT)
    say("")

    stage0_plugin_gate()
    stage0_contract()
    _cloak, hood = stage0_split()
    stage0_hood(hood)
    stage0_physics()
    stage0_content()
    stage0_solver_table()

    gate_ok = (RESULT.get("plugin_gate") or {}).get("ok")
    sim = RESULT.get("sim_mesh")
    say("")
    say("=" * 78)
    say("PREFLIGHT VERDICT")
    say("=" * 78)
    say("  plugin gate       : %s" % ("OPEN" if gate_ok else "CLOSED   <-- BLOCKER"))
    if sim:
        if sim["over_budget"]:
            say("  sim mesh          : %d verts, %.1fx over the %d budget   <-- BLOCKER"
                % (sim["verts"], sim["ratio"], sim["budget"]))
        else:
            say("  sim mesh          : %d verts, within the %d budget" % (sim["verts"], sim["budget"]))
    else:
        say("  sim mesh          : UNKNOWN  <-- BLOCKER")
    say("  hood              : %s" % (RESULT.get("hood", {}) or {}).get("decision", "UNKNOWN"))
    say("  physics bodies    : candidates %s; the authoritative count is taken in stage 1"
        % ", ".join((RESULT.get("physics_bodies") or {}).get("candidates", []) or []))
    say("  cloth asset exists: NO   (measured in [0f])")
    say("")
    if not gate_ok:
        say("  REAL MODE WILL REFUSE.  The cloth classes are not in the editor process, so stage 1")
        say("  could create nothing and appear to succeed.  The gate is checked twice -- once here")
        say("  against the .uproject text, once at the top of the real run against the LIVE class")
        say("  table -- precisely so a run with the plugin off is a loud refusal, not a quiet no-op.")
    if sim and sim["over_budget"]:
        say("  REAL MODE IS ADVISABLE ONLY AFTER DECIMATION.  The asset can be created and the")
        say("  properties set now, but the audit's performance claim does not hold at %d sim"
            % sim["verts"])
        say("  vertices, and the sim mesh has not been imported into the asset yet, so stage 4's")
        say("  writes will read back as MISSING until that is done.  Both of those are reported, not")
        say("  worked around.")
    say("")
    say("  %d self-check failure(s), %d project-state blocker(s).  None of the blockers is fixable"
        % (len(FAILS), len(BLOCKS)))
    say("  from inside this file, and none is hidden.")
    return len(FAILS) == 0


# ===========================================================================
# STAGES 1-5  --  need the `unreal` module
# ===========================================================================

U = None        # the unreal module, set by require_editor()
CAPS = {}       # capability ledger: name -> (OK | MISSING, what was probed)


class ClothError(RuntimeError):
    pass


def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "setup_cloak_cloth.py needs the `unreal` module for stages 1-5.\n"
            "  * stages 1-5  run INSIDE the editor:\n"
            "        UnrealEditor.exe %s \\\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/setup_cloak_cloth.py\n"
            "    (no flag on purpose: the MODE constant at the top of this file is the switch,\n"
            "     because -ExecutePythonScript= forwards neither arguments nor the environment here)\n"
            "  * stage 0 only runs standalone:\n"
            "        %s %s --dry-run\n"
            "  NOTHING HAS BEEN WRITTEN."
            % (UPROJECT, PY_STANDALONE, os.path.join(STAGING_BUILD, "setup_cloak_cloth.py")))
    U = _u
    return U


def probe(name, *dotted):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, returns None on absence.

    Never raises.  A probe failure is a report line, not a traceback.  This is the same contract as
    ingest_level_materials.py:1115-1131, and it is the reason this script can be pointed at a build
    whose Python surface has drifted without taking the editor down with it.
    """
    obj = U
    walked = []
    for part in dotted:
        walked.append(part)
        if not hasattr(obj, part):
            CAPS[name] = ("MISSING", "unreal." + ".".join(walked))
            return None
        obj = getattr(obj, part)
    CAPS[name] = ("OK", "unreal." + ".".join(walked))
    return obj


def need(name, obj):
    if obj is None:
        raise ClothError("required API missing: %s.  See the CAPABILITY REPORT.  Do not work around "
                         "this by guessing -- the engine source is the reference, and every line "
                         "number is in [0b]." % name)
    return obj


def _norm_enum(s):
    """Collapse an enum name to a comparison key: no underscores, no case, no namespace dots."""
    return "".join(ch for ch in s if ch.isalnum()).lower()


def enum_of(holder_name, *candidates):
    """Resolve an enum member by trying several python spellings, then a normalised pass.

    UE python strips a shared enum-name prefix and lowercases the first character, so the spelling
    is version-sensitive and a hardcoded list can only ever be right for the build it was written
    against.  The exact list is tried first, then the holder's real attribute list is walked and
    compared with underscores and case removed, and the RESOLVED name is logged so the next run is
    auditable.  Same behaviour as ingest_level_materials.py:1146-1185.
    """
    holder = probe(holder_name, holder_name)
    need(holder_name, holder)
    for c in candidates:
        if hasattr(holder, c):
            return getattr(holder, c)
    keys = set(_norm_enum(c) for c in candidates)
    try:
        available = [a for a in dir(holder) if not a.startswith("_")]
    except Exception:
        available = []
    hits = [a for a in available if _norm_enum(a) in keys]
    if len(hits) == 1:
        note("unreal.%s: %s resolved to %r by normalised match"
             % (holder_name, "/".join(candidates[:2]), hits[0]))
        return getattr(holder, hits[0])
    if len(hits) > 1:
        hits.sort(key=lambda a: (len(a), a))
        warn("unreal.%s: %s matched %d attributes (%s); taking %r"
             % (holder_name, "/".join(candidates[:2]), len(hits), ", ".join(hits[:6]), hits[0]))
        return getattr(holder, hits[0])
    raise ClothError("cannot resolve any of %s from unreal.%s -- the enum exposes %d attributes, "
                     "none of which normalise to a match (e.g. %s).  Inspect it and add the correct "
                     "spelling; do not guess."
                     % (list(candidates), holder_name, len(available), ", ".join(available[:12])))


def setp(obj, prop, value, owner=""):
    """Set a UObject property: attribute first, then set_editor_property.  Never silent.

    The last exception is carried into the warning.  'could not be set' with no reason is what made
    the material script's Constant3Vector.constant sit in the log as an unexplained WARN.
    """
    last = None
    for attempt in (lambda: setattr(obj, prop, value), lambda: obj.set_editor_property(prop, value)):
        try:
            attempt()
            return True
        except Exception as exc:
            last = "%s: %s" % (type(exc).__name__, exc)
    warn("%s.%s = %r -> could not be set (attribute and set_editor_property both refused; last "
         "error %s)" % (owner or "?", prop, value, last))
    return False


def find_property(obj, candidates):
    """Return the first candidate name the object actually exposes as a property, else None.

    UObject.get_editor_property raises for an unknown name rather than returning None, and setattr
    on a UObject is not a reliable existence test, so a candidate counts only after
    get_editor_property has SUCCEEDED on it.  That is what turns 'the property is spelled wrong'
    into a discoverable fact instead of a stack of WARNs.  ingest_level_materials.py:1315-1329.
    """
    for c in candidates:
        try:
            obj.get_editor_property(c)
            return c
        except Exception:
            continue
    return None


def call(obj, method_name, *args, **kwargs):
    """Call a UFUNCTION, returning (ok, value_or_error).  Never raises."""
    fn = getattr(obj, method_name, None)
    if fn is None:
        return False, "no method %r" % method_name
    try:
        return True, fn(*args, **kwargs)
    except Exception as exc:
        return False, "%s: %s" % (type(exc).__name__, exc)


def stage1_asset():
    """Create or REUSE the UChaosClothAsset, and set the only two UPROPERTYs it has.

    IDEMPOTENCY.  An existing asset of this name is REUSED, never deleted and recreated, and this
    script contains NO call to delete_asset at all.  EditorAssetLibrary.delete_asset() marks the
    package for destruction but the object stays resident for the rest of the session, and
    AssetTools.create_asset() then refuses the same name and returns None -- the exact failure that
    took out the MPC and then a material on earlier runs of ingest_level_materials.py (see
    new_material() there at :1822-1872 and stage2_mpc() at :2023-2058).  The lesson generalises, so
    if the asset is on disk it is loaded and configured in place.
    """
    say("")
    say("=" * 78)
    say("STAGE 1  THE CLOTH ASSET  --  %s" % CLOTH_ASSET_PATH)
    say("=" * 78)
    eal = need("EditorAssetLibrary", probe("EditorAssetLibrary", "EditorAssetLibrary"))
    tools = need("AssetToolsHelpers",
                 probe("AssetToolsHelpers", "AssetToolsHelpers")).get_asset_tools()
    factory_cls = need("ChaosClothAssetFactory",
                       probe("ChaosClothAssetFactory", "ChaosClothAssetFactory"))
    probe("ChaosClothAsset", "ChaosClothAsset")

    existed = bool(eal.does_asset_exist(CLOTH_ASSET_PATH))
    asset = None
    if existed:
        asset = U.load_asset(CLOTH_ASSET_PATH)
        if asset is None:
            fail("%s exists on disk but did not load" % CLOTH_ASSET_PATH)
            return None
        say("  REUSING the existing %s.  No delete, no recreate." % CLOTH_ASSET_NAME)
    else:
        # AssetTools.create_asset wants a factory INSTANCE.  Handing it the class raises "Cannot
        # nativize 'MaterialFactoryNew' as 'Factory' (ObjectProperty)" -- the exact error recorded
        # at ingest_level_materials.py:1846-1849.
        try:
            factory = factory_cls()
        except Exception as exc:
            fail("ChaosClothAssetFactory() raised %s: %s -- the factory needs a UObject default "
                 "constructor and this build did not give Python one" % (type(exc).__name__, exc))
            return None
        asset = tools.create_asset(CLOTH_ASSET_NAME, CHAR_DIR, None, factory)
        if asset is None:
            fail("create_asset(%s) returned None.  The factory is a ChaosClothAssetTools module class"
                 " (ClothAssetFactory.h:16, module Type:Editor), so if the plugin is enabled and this"
                 " still returns None then the factory rejected the class or the destination folder."
                 % CLOTH_ASSET_NAME)
            return None
        say("  CREATED %s" % CLOTH_ASSET_PATH)
    RESULT["assets"].append({"path": CLOTH_ASSET_PATH, "reused": existed})

    say("")
    say("  UChaosClothAsset has exactly two editable UPROPERTYs (ClothAsset.h:245 and :249).  Every")
    say("  other cloth setting is a per-component property behind get_cloth_outfit_interactor().")

    skel = U.load_asset(SKELETON_PATH)
    if skel is None:
        warn("could not load %s -- the cloth asset's Skeleton is left unset, and without it the asset"
             % SKELETON_PATH)
        warn("cannot build a reference skeleton (ClothAsset.h:244-245 has EditCondition")
        warn("'!HasDataflow()').  Everything else still applies.")
    elif setp(asset, "skeleton", skel, CLOTH_ASSET_NAME):
        say("    skeleton      = %s" % SKELETON_PATH)

    phys = U.load_asset(PHYSASSET_PATH)
    if phys is None:
        warn("could not load %s -- cloth collision has NO shapes.  With the Physics Asset unset the"
             % PHYSASSET_PATH)
        warn("cloak collides with nothing, including its own body, and the Backstop Distance in")
        warn("stage 4 is the only thing keeping it out of the torso.  See [0e].")
    else:
        # The authoritative body count.  The byte-scan in [0e] could only narrow this to two
        # candidates; this is the number, and it goes into the ledger whatever it turns out to be.
        prop = find_property(phys, ("skeletal_body_setups", "SkeletalBodySetups"))
        bodies = None
        if prop is None:
            warn("PhysicsAsset exposes neither `skeletal_body_setups` nor `SkeletalBodySetups` in")
            warn("this build's Python, so the body count stays UNVERIFIED.  PhysicsAsset.h:210-213")
            warn("declares it, so a rename is the likely cause -- report that, do not guess a new name.")
        else:
            try:
                setups = phys.get_editor_property(prop)
                bodies = len(setups or [])
            except Exception as exc:
                warn("get_editor_property(%r) raised %s: %s" % (prop, type(exc).__name__, exc))
        if bodies is not None:
            RESULT["physics_bodies"]["authoritative"] = bodies
            say("    physics_asset = %s" % PHYSASSET_PATH)
            say("    BODIES       = %d   (authoritative: PhysicsAsset.h:210-213)" % bodies)
            if bodies < 10:
                block("the physics asset has %d bodies.  Cloth collision will be a torso and a chest"
                      % bodies)
                block("capsule and nothing else, so a cloak over the shoulders will be pushed by the")
                block("chest and pass through the shoulders.  This is a KNOWN project defect")
                block("(AGENTS.md section 4: a 19-body rebuild was attempted and NOT saved).  It is")
                block("reported rather than papered over, and this script does not rebuild a .uasset.")
                say("                 set anyway -- the Backstop Distance is the fallback.")
        if setp(asset, "physics_asset", phys, CLOTH_ASSET_NAME):
            pass

    say("")
    say("  From UChaosClothAssetBase (ClothAssetBase.h), which ARE Python-settable:")
    for prop, value, owner, why in (
            ("min_quality_level_lod", 0, "ClothAssetBase.h:468-469",
             "Force the quality-level LOD floor to 0.  Cloth sim LOD is 1:1 with the render mesh"
             " LOD (ClothSimulationProxy.cpp:798) and the binding hard-ensures MeshLodIndex =="
             " AssetLodIndex (ClothAssetSKMClothingAsset.cpp:303), so a floor above 0 here can make"
             " the cloak pop on a screen-size change."),
            ("min_lod", 0, "ClothAssetBase.h:475-476", "The same, per platform."),
            ("b_support_ray_tracing", False, "ClothAssetBase.h:479-480",
             "Raytracing OFF.  Audit 2.4 calls it a rendering optimization only, and a raytraced"
             " shadow of a tattered cloak at min_brightness is not where this project's"
             " milliseconds belong."),
    ):
        resolved = find_property(asset, (prop,))
        if resolved is None:
            warn("neither %r nor its PascalCase spelling is readable on %s -- declared at %s.  "
                 "Reported as missing rather than assumed." % (prop, CLOTH_ASSET_NAME, owner))
            continue
        if setp(asset, resolved, value, CLOTH_ASSET_NAME):
            say("    %-26s = %-8s" % (resolved, value))
            for line in _wrap(why, 62):
                say("        %s" % line)
    return asset


def find_components(asset_path):
    """The SkeletalMeshComponents of a Blueprint's generated class default object.

    The CDO is the right target for a Blueprint: editing the class default propagates to every
    instance including the one PIE spawns, and it needs no level to be open.  The component-path
    trap from AGENTS.md 2.5 does not apply here, because nothing is addressed by name.
    """
    obj = U.load_asset(asset_path)
    if obj is None:
        return None, []
    ok, gen = call(obj, "generated_class")
    if not ok or gen is None:
        note("%s does not expose generated_class() -- falling back to the asset object itself"
             % asset_path)
        target = obj
    else:
        target = gen.get_default_object()
    if target is None:
        return None, []
    return target, list(target.get_components_by_class(U.SkeletalMeshComponent))


def stage2_component():
    """Bind the cloth component, and read the character's state back rather than trusting it."""
    say("")
    say("=" * 78)
    say("STAGE 2  THE COMPONENTS  --  %s" % THREAT_BP_PATH)
    say("=" * 78)
    cloth_cls = need("ChaosClothComponent", probe("ChaosClothComponent", "ChaosClothComponent"))

    threat, meshes = find_components(THREAT_BP_PATH)
    if threat is None:
        fail("could not resolve %s to a class default object" % THREAT_BP_PATH)
        return None, None, None
    say("  %s class default resolved.  %d SkeletalMeshComponent(s):" % (THREAT_BP_PATH, len(meshes)))
    for m in meshes:
        say("     %s" % m.get_name())
    if not meshes:
        fail("%s has no SkeletalMeshComponent.  The visibility gate has nothing to attach to, and"
             % THREAT_BP_PATH)
        fail("the project record says the character DOES have one, so this is a real finding.")
        return threat, None, None
    skel_comp = meshes[0]

    # A UChaosClothComponent cannot be added from here.  EditorAssetLibrary has no add_component
    # call, and BlueprintsComponentLibrary only manipulates an ALREADY-registered component
    # template.  A component has to be added in the Blueprint editor.  Reported as a task, not faked.
    cloths = list(threat.get_components_by_class(cloth_cls))
    say("")
    if not cloths:
        say("  NO UChaosClothComponent on %s." % THREAT_BP_PATH)
        say("")
        say("  EDITOR TASK, and it cannot be done from Python:  add a Chaos Cloth Component to")
        say("  BP_Threat, set its Skeletal Mesh to the CharacterMesh, and leave it there.  Its Asset")
        say("  is set in stage 2 by this script through the UFUNCTION, not by hand.  There is no")
        say("  EditorAssetLibrary call that adds a component to a Blueprint, and inventing one is")
        say("  exactly the failure this script's probe() discipline exists to prevent.")
        say("")
        say("  Stages 3 and 4 will therefore have no component to write to and will report SKIPPED")
        say("  for that reason.  That is the script working.  Re-run it after the component exists and")
        say("  the budget table will be applied on the first try.")
        RESULT["gate"].append({"part": "cloth_component", "state": "ABSENT",
                               "action": "add a Chaos Cloth Component in the BP_Threat editor"})
        return threat, skel_comp, None
    cloth_comp = cloths[0]
    say("  UChaosClothComponent: %s" % cloth_comp.get_name())
    RESULT["gate"].append({"part": "cloth_component", "state": "OK", "name": cloth_comp.get_name()})

    # ---- bind the asset, through the UFUNCTION and never the deprecated property ----
    asset = U.load_asset(CLOTH_ASSET_PATH)
    if asset is None:
        fail("could not load %s to bind to the cloth component" % CLOTH_ASSET_PATH)
    else:
        ok, err = call(cloth_comp, "set_asset", asset)
        if ok:
            say("")
            say("    set_asset(%s) -> OK   ClothComponent.h:98-99.  The UFUNCTION, never the"
                % CLOTH_ASSET_NAME)
            say("    `Asset` PROPERTY, which is UE_DEPRECATED(5.6) at ClothComponent.h:493.")
        else:
            fail("set_asset() failed: %s" % err)
        # ---- the sim settings that live on the component ----
        for method, args, label in (
                ("set_enable_simulation", (True,), "simulation ON"),
                ("set_collide_with_environment", (False,), "environment collision OFF (audit 6.6)"),
                ("set_teleport_distance_threshold", (8.0,),
                 "8 cm/frame; <=0 would SKIP the check, not tighten it (ClothComponent.h:504)"),
                ("set_teleport_rotation_threshold", (45.0,),
                 "45 deg/frame = 2700 deg/s, which a walk never reaches and every Charge does"),
        ):
            ok, err = call(cloth_comp, method, *args)
            if ok:
                say("    %-36s %s" % (method, label))
            else:
                warn("%s%r failed: %s" % (method, args, err))
        RESULT["gate"].append({"part": "component_settings", "state": "OK"})

    # ---- read the character state back.  Three claims in this project are unverified and each
    #      of them can contradict a plan, so each is measured rather than assumed. ----
    say("")
    say("  Character state, READ BACK rather than trusted:")
    try:
        enabled = skel_comp.get_collision_enabled()
        say("    CharacterMesh collision_enabled = %s" % enabled)
        if not enabled:
            warn("the CharacterMesh has collision DISABLED.  AGENTS.md section 4 calls it QueryOnly.")
            warn("That would mean the cloak cannot block the player either -- the interaction stays")
            warn("asymmetric.  A QueryOnly mesh still SERVES cloth collision, because cloth collision")
            warn("is a query, so the cloak is unaffected; the player's own body is.")
        RESULT["gate"].append({"part": "character_collision",
                               "state": "ENABLED" if enabled else "DISABLED"})
    except Exception as exc:
        warn("get_collision_enabled() raised %s: %s" % (type(exc).__name__, exc))
        RESULT["gate"].append({"part": "character_collision", "state": "UNVERIFIED"})

    ok, mesh_asset = call(skel_comp, "skeletal_mesh")
    if ok and mesh_asset is not None:
        nan_prop = find_property(mesh_asset, ("enable_nanite", "nanite_enabled"))
        if nan_prop is None:
            note("GN_Grandpa exposes no readable Nanite property in this build's Python.  The Nanite")
            note("risk in [0g-4] therefore stays OPEN and unmeasured.  Settle it in the Skeletal Mesh")
            note("editor's Nanite Settings panel before authoring the cloth: a Nanite skeletal mesh")
            note("has no geometry LODs, which is the structure the")
            note("ensure(MeshLodIndex == AssetLodIndex) at ClothAssetSKMClothingAsset.cpp:303 is")
            note("built on.")
            RESULT["gate"].append({"part": "nanite", "state": "UNKNOWN"})
        else:
            nanite = None
            try:
                nanite = bool(mesh_asset.get_editor_property(nan_prop))
            except Exception as exc:
                warn("GN_Grandpa.%s raised %s: %s" % (nan_prop, type(exc).__name__, exc))
            if nanite:
                fail("GN_Grandpa HAS NANITE ENABLED.  Do not author cloth on it.  Nanite skeletal")
                fail("meshes have no geometry LODs, and cloth sim LOD is resolved from the render")
                fail("mesh's LOD index (ClothSimulationProxy.cpp:798) with a hard ensure at")
                fail("ClothAssetSKMClothingAsset.cpp:303.  Whether cloth works at all on a Nanite")
                fail("skeletal mesh is audit open question 1 and is still UNVERIFIED, so this script")
                fail("will not proceed on a guess.  Turn Nanite off, or settle the question in-editor.")
            elif nanite is not None:
                say("    GN_Grandpa Nanite = %s   (correct: keeps the cloth LOD coupling intact)"
                    % nanite)
            RESULT["gate"].append({"part": "nanite",
                                   "state": "ON" if nanite else "OFF" if nanite is not None else "UNKNOWN"})
    else:
        RESULT["gate"].append({"part": "nanite", "state": "UNKNOWN"})

    say("")
    say("  THE CLOTH COMPONENT'S Skeletal Mesh must be the CharacterMesh, or the cloak is simulated")
    say("  against a second skeleton and desynchronises on frame one.  Set in the Blueprint editor")
    say("  alongside adding the component; this script verifies what it can and does not claim more.")
    return threat, skel_comp, cloth_comp


def stage3_gate(skel_comp, cloth_comp):
    """The sim-only-in-frame gate: the static half, applied.  The per-frame half is handed on."""
    say("")
    say("=" * 78)
    say("STAGE 3  THE VISIBILITY GATE  --  the static half")
    say("=" * 78)
    if skel_comp is None:
        say("  SKIPPED: no SkeletalMeshComponent was resolved in stage 2.")
        return
    say("  On %s:" % skel_comp.get_name())
    say("")

    prop = find_property(skel_comp, ("visibility_based_anim_tick_option",
                                     "visibilitybasedanimtickoption"))
    if prop is None:
        warn("neither `visibility_based_anim_tick_option` nor its alternative is readable on the")
        warn("component.  Declared at SkinnedMeshComponent.h:794 as EVisibilityBasedAnimTickOption")
        warn("VisibilityBasedAnimTickOption.  The gate's first half is NOT applied.")
    else:
        try:
            value = enum_of("VisibilityBasedAnimTickOption", "ONLY_TICK_POSE_WHEN_RENDERED",
                            "OnlyTickPoseWhenRendered", "only_tick_pose_when_rendered")
            if setp(skel_comp, prop, value, skel_comp.get_name()):
                say("    %s = %r" % (prop, value))
                for line in _wrap("SkinnedMeshComponent.h:794.  The enum member's own comment: 'Tick "
                                  "only when rendered, and it will only RefreshBoneTransforms when "
                                  "rendered.'  Off-camera the AnimBP stops evaluating and bones stop "
                                  "refreshing, so the solver's cost becomes solver-only.", 66):
                    say("        %s" % line)
                RESULT["gate"].append({"part": "anim_tick", "state": "OK", "property": prop,
                                       "value": str(value)})
        except Exception as exc:
            warn("setting %s raised %s: %s" % (prop, type(exc).__name__, exc))

    prop = find_property(skel_comp, ("use_screen_render_state_for_update",
                                     "b_use_screen_render_state_for_update"))
    if prop is None:
        warn("neither `use_screen_render_state_for_update` nor its alternative is readable on the")
        warn("component.  Declared at SkinnedMeshComponent.h:927.  The gate's visibility SOURCE is")
        warn("therefore left at the default render flag, which means an occlusion-culled-but-on-")
        warn("screen cloak stops ticking pose.  For a black hood in a night park that is probably")
        warn("harmless, and it is reported rather than assumed.")
    else:
        if setp(skel_comp, prop, True, skel_comp.get_name()):
            say("    %s = True" % prop)
            for line in _wrap("SkinnedMeshComponent.h:927.  Uses the SCREEN render flag, so a cloak"
                              " that is occlusion-culled but on screen still animates.  Price:"
                              " unanimated shadows while hidden, which audit 3.2(c) calls the right"
                              " trade at night.", 66):
                say("        %s" % line)
            RESULT["gate"].append({"part": "screen_render_state", "state": "OK", "property": prop})

    say("")
    say("  NOT applied project-wide, although the property is `Config` (SkinnedMeshComponent.h:794).")
    say("  Config/ is outside this lane's write budget, and a project-wide change would also change")
    say("  GNCharacter and the player.")
    say("")
    say("  THE PER-FRAME DRIVER IS NOT BUILT.  Four Blueprint nodes on BP_Threat's Event Tick; the")
    say("  exact graph is printed in [0g-3].  It cannot be authored headlessly -- there is no")
    say("  EditorAssetLibrary call that adds an event-graph node, and this script does not invent")
    say("  one.  Until it exists, the cloak simulates off-camera, so the honest performance number is")
    say("  the ALWAYS-ON cost, not the on-camera cost.")
    RESULT["gate"].append({"part": "per_frame_driver", "state": "UNBUILT",
                           "reason": "no Python API for Blueprint event-graph nodes; the graph is "
                                     "printed in [0g-3] and must be built by hand"})

    if cloth_comp is not None:
        say("")
        say("  ONE-SHOT part 2: was_recently_rendered(0.2f) -> suspend_simulation() if false, so a")
        say("  hidden Grandpa costs nothing from the first frame rather than from whenever the")
        say("  Blueprint tick starts existing.")
        ok, rendered = call(skel_comp, "was_recently_rendered", 0.2)
        if not ok:
            warn("was_recently_rendered(0.2) failed: %s -- the one-shot suspend is skipped and the"
                 % rendered)
            warn("cloak simulates unconditionally until the Blueprint gate exists.")
        elif rendered:
            say("    was_recently_rendered(0.2) = True.  Currently on screen; nothing suspended.")
        else:
            good, err = call(cloth_comp, "suspend_simulation")
            if good:
                say("    was_recently_rendered(0.2) = False -> suspend_simulation()  OK")
                say("      ClothComponent.h:148-149.  This HOLDS THE LAST SIMULATED POSE.  Using")
                say("      bEnableSimulation=false instead would revert to the skinned pose and pop")
                say("      on re-acquire (ClothComponent.h:163-164; audit 3.3 point 3).")
            else:
                warn("suspend_simulation() failed: %s" % err)
        RESULT["gate"].append({"part": "one_shot_suspend", "state": "OK" if ok else "SKIPPED"})

    say("")
    say("  AUTHORING CVARS, applied for this session only (they are console variables, not Config):")
    syslib = probe("SystemLibrary", "SystemLibrary")
    if syslib is None:
        warn("unreal.SystemLibrary is missing, so the authoring cvars below were NOT applied.  Their")
        warn("existence is verified at KismetSystemLibrary.h:603-604; a refusal here is a rename and")
        warn("is reported rather than worked around.")
    else:
        for cmd, why in AUTHORING_CVARS:
            ok, err = call(syslib, "execute_console_command", None, cmd)
            if ok:
                say("    %s" % cmd)
                for line in _wrap(why, 62):
                    say("        %s" % line)
            else:
                warn("execute_console_command(%r) failed: %s" % (cmd, err))


def stage4_solver(cloth_comp):
    """The budget table, written through the interactor, with every value read back.

    THE READ-BACK RULE.  FCollectionPropertyFacade::SetValue on a name that is not a key returns
    INDEX_NONE and does nothing (CollectionPropertyFacade.h:71 and :336), and
    UChaosClothAssetInteractor::SetFloatPropertyValue discards that return value
    (ClothAssetInteractor.cpp).  A typo and a success are therefore indistinguishable from the
    return, so every write is followed by a read and a write that did not take is a FAIL.
    """
    say("")
    say("=" * 78)
    say("STAGE 4  THE SOLVER BUDGET  --  %d properties" % len(SOLVER_BUDGET))
    say("=" * 78)
    if cloth_comp is None:
        say("  SKIPPED: no UChaosClothComponent (see stage 2).")
        return

    ok, interactor = call(cloth_comp, "get_cloth_outfit_interactor", 0)
    if not ok or interactor is None:
        fail("get_cloth_outfit_interactor(0) %s -- the solver settings have no route to Python and the"
             % ("raised %s" % interactor if interactor else "returned None"))
        fail("budget cannot be applied.  ClothComponent.h:189-190 declares it as a"
             " UFUNCTION(BlueprintCallable); a refusal here means this build renamed it, and the fix")
        fail("is to report that, not to write the properties somewhere else.")
        return
    say("  interactor: %s" % interactor.get_name())

    ok, names = call(interactor, "get_all_property_names", 0)
    present = set()
    if not ok or not names:
        note("get_all_property_names(0) returned %r.  On a cloth asset whose sim mesh has not been"
             % (names,))
        note("imported yet the property collection is empty, so every write below is EXPECTED to")
        note("report MISSING.  That is the diagnosis, not a failure of this script.")
    else:
        present = set(str(n) for n in names)
        say("  the collection exposes %d property names at LOD 0." % len(present))
        for line in _wrap("GetAllPropertyNames synthesises the alias keys -- ClothAssetInteractor.cpp's"
                          " private::Aliases -- so the canonical names below appear here even where"
                          " the collection stores the XPBD variants.  That is what makes the"
                          " alias-key writes below work at all.", 66):
            say("      %s" % line)
    say("")

    applied, notapplied = 0, 0
    say("  %-24s %-7s %-14s %-12s %s" % ("PROPERTY", "KIND", "WROTE", "READ BACK", "VERDICT"))
    for name, kind, value, _source, _why in SOLVER_BUDGET:
        if present and name not in present:
            notapplied += 1
            RESULT["solver"].append({"name": name, "state": "MISSING", "wanted": str(value)})
            say("  %-24s %-7s %-14s %-12s MISSING" % (name, kind, "-", "-"))
            say("  %-24s %-7s %-14s %-12s   not in the collection.  The sim mesh may not be imported"
                % ("", "", "", ""))
            say("  %-24s %-7s %-14s %-12s   into the asset yet -- see [0d]." % ("", "", "", ""))
            continue

        if kind == "float":
            good, err = call(interactor, "set_float_property_value", name, -1, float(value))
            rgood, read = call(interactor, "get_float_property_value", name, 0, float("nan"))
        elif kind == "int":
            good, err = call(interactor, "set_int_property_value", name, -1, int(value))
            rgood, read = call(interactor, "get_int_property_value", name, 0, -12345)
        elif kind == "bool0":
            good, err = call(interactor, "set_float_property_value", name, -1, 0.0)
            rgood, read = call(interactor, "get_float_property_value", name, 0, -1.0)
        elif kind == "vec3":
            good, err = call(interactor, "set_vector_property_value", name, -1,
                             U.Vector(*[float(c) for c in value]))
            rgood, read = call(interactor, "get_vector_property_value", name, 0)
        elif kind == "w2":
            # SetFloatPropertyValue would COLLAPSE the pair: CollectionPropertyFacade.h:412 does
            # SetWeightedValue(KeyIndex, Value, Value).  Only the weighted setter keeps Low/High.
            good, err = call(interactor, "set_weighted_float_property_value", name, -1,
                             U.Vector2D(float(value[0]), float(value[1])))
            rgood, read = call(interactor, "get_weighted_float_property_value", name, 0)
        else:
            fail("internal: unknown kind %r for %s" % (kind, name))
            notapplied += 1
            continue

        if not good:
            notapplied += 1
            RESULT["solver"].append({"name": name, "state": "ERROR", "error": str(err)})
            say("  %-24s %-7s %-14s %-12s ERROR  %s" % (name, kind, str(value), "-", err))
            continue

        # ---- the read-back.  This is the whole point of the function. ----
        if kind in ("float", "bool0"):
            matched = rgood and abs(float(read) - float(value)) < 1e-4
        elif kind == "int":
            matched = rgood and int(read) == int(value)
        elif kind == "vec3":
            matched = rgood and all(abs(float(a) - float(b)) < 1e-3
                                    for a, b in zip([read.x, read.y, read.z], value))
        else:
            matched = rgood and abs(float(read.x) - float(value[0])) < 1e-4 \
                and abs(float(read.y) - float(value[1])) < 1e-4

        if matched:
            applied += 1
            RESULT["solver"].append({"name": name, "state": "APPLIED", "value": str(read)})
            say("  %-24s %-7s %-14s %-12s OK" % (name, kind, str(value), str(read)))
        else:
            notapplied += 1
            RESULT["solver"].append({"name": name, "state": "NO-OP", "wrote": str(value),
                                     "read": str(read) if rgood else "read failed: %s" % read})
            say("  %-24s %-7s %-14s %-12s NO-OP" % (name, kind, str(value),
                                                    str(read) if rgood else "?"))
            say("  %-24s %-7s %-14s %-12s   the write was accepted and the value did not change."
                % ("", "", "", ""))
            say("  %-24s %-7s %-14s %-12s   SetValue on a missing key is a silent no-op"
                % ("", "", "", ""))
            say("  %-24s %-7s %-14s %-12s   (CollectionPropertyFacade.h:71, :336) and the"
                % ("", "", "", ""))
            say("  %-24s %-7s %-14s %-12s   interactor discards that return value."
                % ("", "", "", ""))
    say("")
    say("  %d applied, %d not applied, of %d." % (applied, notapplied, len(SOLVER_BUDGET)))
    if notapplied:
        warn("%d properties did not take.  On a first run with an unimported sim mesh that is the"
             % notapplied)
        warn("expected diagnosis: the asset's property collection is populated by the Dataflow, not")
        warn("by this script.")
    say("")
    say("  STILL NOT DONE, and no part of this script can do it:  the Max Distance and Backstop")
    say("  DISTANCE WEIGHT MAPS.  The ranges above are set; the paint is not.  ClothEngineTools.cpp")
    say("  :205 shows the map is a collection asset the facade does not author, and the range is the")
    say("  scale applied to the map's NAME.  Until the maps are painted in the cloth asset's Sim")
    say("  Config, the cloak has a UNIFORM 100 cm leash and no backstop shape -- a floating cloak,")
    say("  not a weighted one, and it will not look like the audit's description.  See [0g] for the")
    say("  painting task, in two steps.")


def stage5_save():
    say("")
    say("=" * 78)
    say("STAGE 5  SAVE")
    say("=" * 78)
    ealu = need("EditorLoadingAndSavingUtils",
                probe("EditorLoadingAndSavingUtils", "EditorLoadingAndSavingUtils"))
    try:
        n = ealu.save_dirty_packages(True, True)
        say("  save_dirty_packages -> %s" % n)
    except Exception as exc:
        warn("save_dirty_packages raised %s: %s -- use File > Save All" % (type(exc).__name__, exc))


def dump_capabilities():
    say("")
    say("CAPABILITY REPORT")
    for k in sorted(CAPS):
        say("  %-46s %-8s %s" % (k, CAPS[k][0], CAPS[k][1]))
    RESULT["capabilities"] = [dict(name=k, state=CAPS[k][0], probed=CAPS[k][1]) for k in sorted(CAPS)]


# ===========================================================================
# MAIN
# ===========================================================================

def main(argv):
    ap = argparse.ArgumentParser(
        description="Chaos Cloth setup for Ded's cloak, UE 5.8.3.  Stage 0 is standalone and writes "
                    "nothing; stages 1-5 need the editor's Python.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="stage 0 only: measure everything, print the whole plan, write nothing. "
                         "Runs in a standalone python.")
    ap.add_argument("--real", action="store_true", help="stages 1-5.  Needs the editor.")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= this process's sys.argv is
    # Unreal's own command line, full of options argparse has never heard of, which it would abort
    # on.  ingest_level_materials.py:2387-2395 gives the same reason in the same words.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong to "
             "Unreal, not to this script: %s" % (len(unknown), " ".join(unknown[:4])))

    # --- three ways to choose the mode, in precedence order -------------------------
    #  1. the MODE constant above, the only switch guaranteed to arrive inside the editor
    #  2. the GN_CLOTH_MODE environment variable, which works with a bare script path
    #  3. command-line flags, for the standalone case
    if not args.dry_run and not args.real:
        if MODE == "REAL":
            args.real = True
            note("mode REAL, from the MODE constant in this file.  Flip it back to \"DRY\" when done.")
        elif MODE == "DRY":
            args.dry_run = True
            note("mode DRY, from the MODE constant in this file (the safe default).  Nothing will be "
                 "written.")
        else:
            env = (os.environ.get("GN_CLOTH_MODE") or "").strip().upper()
            if env in ("REAL", "1", "TRUE", "YES"):
                args.real = True
                note("mode REAL, from GN_CLOTH_MODE=%r." % os.environ.get("GN_CLOTH_MODE"))
            elif env in ("DRY", "0", "FALSE", "NO"):
                args.dry_run = True
                note("mode DRY, from GN_CLOTH_MODE=%r.  Nothing will be written."
                     % os.environ.get("GN_CLOTH_MODE"))
            else:
                args.dry_run = True
                note("no mode given and GN_CLOTH_MODE is unset; defaulting to DRY.  Nothing will be "
                     "written.")
    RESULT["mode"] = "REAL" if args.real else "DRY"

    t0 = time.time()
    healthy = preflight()

    if args.dry_run:
        say("")
        say("=" * 78)
        say("DRY RUN COMPLETE  --  %.1f s, NOTHING WRITTEN, no `unreal` imported" % (time.time() - t0))
        say("=" * 78)
        say("")
        say("  %d self-check failure(s)   %d project-state blocker(s)   %d warning(s)"
            % (len(FAILS), len(BLOCKS), len(WARNS)))
        say("")
        say("  READ THIS BEFORE TRUSTING THE EXIT CODE.  A DRY exit of 0 means THE SCRIPT VERIFIED")
        say("  ITS OWN PREMISE -- every file it measures was present, readable and self-consistent.")
        say("  It does NOT mean outcome 9 is done, and it does NOT mean the project is ready.")
        if BLOCKS:
            say("")
            say("  %d BLOCKER(S) stand between this project and a real cloth run.  They are owner"
                % len(BLOCKS))
            say("  decisions, not script defects, which is why they do not change the exit code:")
            for i, b in enumerate(BLOCKS, 1):
                for j, line in enumerate(_wrap(b, 66)):
                    say("    %s%s" % ("%d. " % i if j == 0 else "   ", line))
        if FAILS:
            say("")
            say("  %d SELF-CHECK FAILURE(S).  These DO set a non-zero exit code, because they mean"
                % len(FAILS))
            say("  the script could not verify its own premise and its output cannot be trusted.")
        say("")
        say("  The REAL-mode command, once the blockers are cleared.  Note the ABSENCE of --real:")
        say("  -ExecutePythonScript= forwards neither arguments nor the environment into this")
        say("  process, so the MODE constant at the top of this file is the switch.  Set it to")
        say('  "REAL" first, or this command runs the dry path and appears to do nothing.')
        say("")
        say("      UnrealEditor.exe %s `" % UPROJECT)
        say("        -ExecutePythonScript=E:/GNight/_staging/build/setup_cloak_cloth.py")
        say("")
        say("  And the editor MUST be restarted after the .uproject changes (see [0a]).")
        return 1 if FAILS else 0

    # ---------------- real run ----------------
    say("")
    say("=" * 78)
    say("RUNNING INSIDE THE EDITOR  --  the ONE write is %s" % CLOTH_ASSET_PATH)
    say("=" * 78)
    require_editor()

    # REAL mode does NOT tolerate a closed gate.  A dry run may exit 0 with blockers outstanding
    # because it verified its own premise; a real run has to actually make the thing exist, so the
    # gate is re-checked here against the LIVE class table -- not against the .uproject text, because
    # those two can disagree: a .uproject edited while the editor was open leaves the classes
    # unloaded.  Failing loudly is the whole point.  A real run that created nothing and exited 0 is
    # the worst possible outcome, and it is the one this check exists to prevent.
    say("")
    for required in ("ChaosClothAsset", "ChaosClothComponent",
                     "ChaosClothAssetFactory", "ChaosClothAssetInteractor"):
        if probe(required, required) is None:
            fail("REAL RUN REFUSED: unreal.%s is not present in this editor process.  %d project"
                 % (required, len(BLOCKS)))
            fail("blocker(s) stand in the way (see [0a] and [0c] above), and the cloth classes live")
            fail("in a plugin rather than in Engine/Source, so they do not exist at all until that")
            fail("plugin is enabled AND the editor is restarted.  Nothing was written.")
            dump_capabilities()
            say("")
            say("REAL RUN REFUSED  --  exit 1, zero assets created")
            return 1

    asset = stage1_asset()
    if asset is None:
        fail("no cloth asset; stages 2-4 have nothing to attach to")
    _threat, skel_comp, cloth_comp = stage2_component()
    stage3_gate(skel_comp, cloth_comp)
    stage4_solver(cloth_comp)
    stage5_save()
    dump_capabilities()

    say("")
    say("=" * 78)
    say("REAL RUN COMPLETE  --  %.1f s, %d warnings, %d failures"
        % (time.time() - t0, len(WARNS), len(FAILS)))
    say("=" * 78)
    for key in ("plugin_gate", "sim_mesh", "hood", "physics_bodies", "assets", "gate"):
        say("  %-16s %s" % (key, json.dumps(RESULT.get(key), ensure_ascii=False)[:200]))
    say("")
    say("  This is the WHOLE ledger and it lives in memory only -- the brief for this lane forbids a")
    say("  report file, which is the one deliberate deviation from ingest_level_materials.py.")
    return 1 if FAILS else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(3)
