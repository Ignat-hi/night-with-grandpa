// GNPhysicsAssetLibrary.h -- authored 2026-12-08 (lane W17-PhysLib).
//
// WHAT THIS IS, AND THE ONE MEASURED FACT THAT FORCES IT
// ======================================================
// The project needs GN_Grandpa_v43's PhysicsAsset rebuilt from the 2-body legacy asset
// (pelvis + spine_03) into the 17-body Phase-1 design (`_staging/roadmap/design_physicsasset.md`
// §2.2). The engine can CREATE that asset from Python in 5.9:
//
//   unreal.SkeletalMeshEditorSubsystem.create_physics_asset(mesh, True, 0)
//     SkeletalMeshEditorSubsystem.h:317-325 (UFUNCTION, BlueprintCallable, static)
//     -> SkeletalMeshEditorSubsystem.cpp:1100-1153 -> FPhysicsAssetUtils::CreateFromSkeletalMesh
//
// but it CANNOT RESHAPE it afterwards, and that is a 5.9 binding regression rather than a
// limitation that was always there:
//   * `UPhysicsAsset::SkeletalBodySetups` is `UPROPERTY(instanced)` with NO specifier
//     (PhysicsAsset.h:212-213); `ConstraintSetup` is the same shape (:219-220).
//   * 5.9 Python gates property access on the editor/Blueprint flags
//     (PyGenUtil.h:1260-1278), so in 5.9 `pa.skeletal_body_setups` raises AttributeError and
//     `get_editor_property("skeletal_body_setups")` says "Failed to find property". In 5.8 the
//     attribute path still enumerated the bodies (`_staging/blender/physics_apply_ue_v2.py:398`
//     measured 19 bodies), which is why the v2 plan looked viable and is not.
//   * `FPhysicsAssetUtils` (CreateNewBody :250, CreateNewConstraint :233) is a Developer-module
//     namespace exported PHYSICSUTILITIES_API from Engine/Source/Developer/PhysicsUtilities,
//     and this project's `Tests/GNModuleBoundaryTests.cpp:368-371` refuses anything that is not
//     module type "Runtime". Adding that dependency would break the rule the Shipping target
//     was fixed by; it is not an option. See also the rejected alternatives in
//     `_staging/roadmap/research_physicsasset_api_2026-12-08.md` Q2/Q3.
//
// So the split is exactly this:
//   * Python (editor lane) calls create_physics_asset ONCE -- the engine's own generator, with
//     FBX-import-identical defaults (FPhysAssetCreateParams, PhysicsAssetUtils.h:44-63).
//   * THIS LIBRARY reads `SkeletalBodySetups` (public, accessible from runtime code today --
//     `Tests/GNNThreatCollisionTests.cpp:1357-1391` already walks it), matches by `BoneName`,
//     writes `AggGeom` / `DefaultInstance` / `CollisionTraceFlag`, and returns a receipt struct
//     with counts and failures. All engine APIs used are ENGINE_API/public and live in modules
//     this module already depends on (Engine, PhysicsCore). NO new module dependency, in
//     either target. That is the whole point of this file's shape.
//
// WHAT IT WRITES, IN ENGINE TERMS (all verified in E:\fortnite\UE_5.9 this session)
// ================================================================================
//   * per-bone capsule: `USkeletalBodySetup::AggGeom` (BodySetup.h:158-159) is emptied
//     (FKAggregateGeom::EmptyElements, AggregateGeom.h:547-558) and one `FKSphylElem`
//     (SphylElem.h:27-40: Center, Rotation, Radius, Length; Z axis is the capsule axis) is
//     added. For a body the generator already fitted, its Center and Rotation are PRESERVED --
//     Python's 2026-09-28 failure ("radius wrote 8.500 reads 3.000") was struct-copy semantics;
//     C++ has no such copy, but a forced Center=(0,0,L/2) would still discard the bone axis the
//     generator solved. For a body with NO geometry (one this library created -- the engine's
//     own CreateNewBody leaves bodies empty too, PhysicsAssetUtils.cpp:1660-1674), the frame is
//     derived from the preview mesh's reference skeleton (child rest translation -> midpoint +
//     FindBetweenNormals) and REFUSED when that data is absent. It is never guessed.
//   * per-bone collision: `FBodyInstance::CollisionEnabled` is PRIVATE (BodyInstance.h:392,
//     inside the private block opened at :374), so this file uses the public
//     `SetCollisionEnabled` (:1264) on `UBodySetup::DefaultInstance` (BodySetup.h:287-288),
//     with bUpdatePhysicsFilterData=false -- UpdatePhysicsFilterData (:1004-1018) early-outs
//     on a non-instanced body, so the flag write is all that happens on a template.
//   * body creation (Plan B for `neck`): a verbatim mirror of the engine's
//     `CreateNewBodyAtIndexInternal` (PhysicsAssetUtils.cpp:109-131) using only public
//     ENGINE_API pieces: NewObject<USkeletalBodySetup> -> CTF_UseSimpleAsComplex (:113) ->
//     PhysType_Default (:115) -> BoneName (:117) -> array assign (:119) ->
//     UpdateBodySetupIndexMap/UpdateBoundsBodiesArray (:121-122) -> DisableCollision against
//     every existing body (:124-130).
//   * constraint creation (only used when a body is created): a verbatim mirror of the
//     generator's joint recipe (PhysicsAssetUtils.cpp:501-544): dedupe by
//     FindConstraintIndex (that is what CreateNewConstraint itself does first, :1631-1635),
//     NewObject<UPhysicsConstraintTemplate>, add to ConstraintSetup (:1642-1649),
//     ACM_Limited angular motions (:532-534), ConstraintBone1/2 (:537-538),
//     SnapTransformsToDefault(All) (:539), SetDefaultProfile (:541), DisableCollision (:544).
//     `SetDefaultProfile` is `#if WITH_EDITOR` (PhysicsConstraintTemplate.h:122-127) and
//     SnapTransformsToDefault lives under WITH_EDITORONLY_DATA (ConstraintInstance.cpp:304-330),
//     which is why every function body in the .cpp is guarded WITH_EDITOR.
//
// THE SHIPPING TARGET
// ===================
// The functions are declared unconditionally because UHT emits an exec thunk into every
// configuration for a UFUNCTION, and the thunk references a symbol a non-editor build never
// defines -- the exact LNK2001 documented in GNClothCollectionAuthor.cpp's Shipping stub
// (measured 2026-11-22 there). The .cpp therefore compiles the real bodies only under
// `#if WITH_EDITOR` and provides refusal stubs under `#else`. The stubs name the operation and
// the reason; they never report success.
//
// WHAT THIS LIBRARY DELIBERATELY DOES NOT DO
// ==========================================
//   * It does not call create_physics_asset -- that is Python's single call, and it must not be
//     repeated over a populated asset.
//   * It does not save either asset. Saving stays with the caller (`EditorAssetLibrary.
//     save_loaded_asset`), so a failed verification can be abandoned without a save.
//   * It does not write per-element Scale, mass, or collision profiles. The capsule radius and
//     length in this API are AUTHORED MESH-SPACE values (design §2.2 `R_asset` / `L_asset`);
//     the world-space value is `R_asset x body Scale3D`, and authoring `R_world` here is the
//     measured mistake design risk 4 exists for.
//   * It does not touch the cloth asset, the skeletal mesh, or Config/.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNPhysicsAssetLibrary.generated.h"

class UPhysicsAsset;

/** What the design wants done with one bone. */
UENUM(BlueprintType)
enum class EGNPhysicsBodyRole : uint8
{
	/**
	 * One fitted capsule (FKSphylElem), body left collision-enabled at QueryAndPhysics.
	 * The design's QAP set: pelvis, 3 spine segments, head, both clavicles/upper arms/
	 * forearms/hands, both thighs/shins (18 bones, `neck` optional).
	 */
	Capsule,

	/**
	 * Geometry emptied and CollisionEnabled=NoCollision. The design's NC set: feet are
	 * GENERATED by the engine and must be emptied; root/jaw/fingers are never generated at
	 * all (their vertex span is below FPhysAssetCreateParams::MinBoneSize=20,
	 * PhysicsAssetUtils.h:46) and are listed only so that a future generator change which
	 * DOES produce them is emptied rather than left as an accidental collider.
	 */
	NoCollision,
};

/**
 * One row of the body table. Units are CENTIMETRES IN MESH SPACE (design §2.2 R_asset /
 * L_asset), i.e. the number the body instance multiplies by its own Scale3D at
 * InitBody (BodyInstance.cpp:1520, :1370). Do not fill these with world-space values.
 */
USTRUCT(BlueprintType)
struct FGNPhysicsBoneSpec
{
	GENERATED_BODY()

	/** Bone this row addresses. Matched against USkeletalBodySetup::BoneName (BodySetupCore.h:26-27). */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = "GN|PhysicsAsset")
	FName BoneName;

	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = "GN|PhysicsAsset")
	EGNPhysicsBodyRole Role = EGNPhysicsBodyRole::Capsule;

	/** Authored capsule radius, mesh space, cm (design R_asset). */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = "GN|PhysicsAsset")
	float RadiusCm = 0.0f;

	/** Authored capsule CYLINDER length, mesh space, cm (design L_asset). Total height = Length + 2*Radius. */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = "GN|PhysicsAsset")
	float LengthCm = 0.0f;

	/**
	 * False for bones whose absence is the expected state (design: `neck`, welded into its
	 * parent by the generator when its merged span is below MinBoneSize). A missing required
	 * body fails the run; a missing optional body is reported and does not.
	 */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = "GN|PhysicsAsset")
	bool bRequired = true;

	/**
	 * Create the body if it does not exist (design §2.3 Plan B). Only meaningful for
	 * Role=Capsule; a NoCollision row never creates anything.
	 */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = "GN|PhysicsAsset")
	bool bCreateIfMissing = false;

	/**
	 * Parent bone for the created body's joint. REQUIRED when bCreateIfMissing is used on a
	 * required row: an unjointed body breaks the design's `constraints == bodies - 1`
	 * invariant, and this library creates the joint with the generator's own recipe rather
	 * than leaving a free body behind.
	 */
	UPROPERTY(BlueprintReadWrite, EditAnywhere, Category = "GN|PhysicsAsset")
	FName ParentBoneName;
};

/** Per-bone read-back. Values are measured off the asset AFTER the write, never echoed. */
USTRUCT(BlueprintType)
struct FGNPhysicsBoneReport
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	FName BoneName;

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	EGNPhysicsBodyRole Role = EGNPhysicsBodyRole::Capsule;

	/** True when the asset already had a body for this bone before this call. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	bool bBodyExisted = false;

	/** True when this call created the body (Plan B). */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	bool bCreated = false;

	/** True when this call wrote a capsule into the body. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	bool bShaped = false;

	/** True when this call emptied the body. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	bool bEmptied = false;

	/** GetElementCount() after the call -- every shape type, not just sphyls. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	int32 ElementCount = 0;

	/** First sphyl's read-back Radius (0 when the body has no sphyl). */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	float RadiusCm = 0.0f;

	/** First sphyl's read-back Length (0 when the body has no sphyl). */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	float LengthCm = 0.0f;

	/** Read-back FBodyInstance::GetCollisionEnabled(false): "QueryAndPhysics", "NoCollision", ... */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	FString CollisionEnabled;

	/** Element kinds present, e.g. "sphyl=1". Empty when the body has no shapes. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	FString ShapeSummary;

	/** Non-fatal observations for this bone ("absent_optional:neck", "created_without_joint:..."). */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	FString Notes;

	/** Non-empty iff this bone's row failed. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	FString Failures;
};

/** Whole-asset receipt. `Summary` is the machine-greppable line; `Failures` is empty iff bPassed. */
USTRUCT(BlueprintType)
struct FGNPhysicsAssetResult
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	bool bPassed = false;

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	FString AssetPath;

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	int32 BodyCount = 0;

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	int32 ConstraintCount = 0;

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	int32 ShapedCount = 0;

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	int32 EmptiedCount = 0;

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	int32 CreatedCount = 0;

	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	int32 MissingRequiredCount = 0;

	/** One row per bone in the TABLE, plus one per body in the asset that the table does not name. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	TArray<FGNPhysicsBoneReport> Bones;

	/** "bodies=N constraints=M shaped=S emptied=E created=C untouched=U missing_required=R fails=F" */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	FString Summary;

	/** Every hard stop, joined with " | ". Empty iff bPassed. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|PhysicsAsset")
	FString Failures;
};

/**
 * Editor-side authoring seam for UPhysicsAsset body sets, consumed by
 * `_staging/build/rebuild_physics_v3.py` and by Tests/GNPhysicsAssetLibraryTests.cpp.
 *
 * Every function is a no-write census or an idempotent mutation:
 *   * ApplyBodyTable twice produces the same asset (capsules are replaced, not accumulated;
 *     created bodies are deduped by FindBodyIndex and joints by FindConstraintIndex).
 *   * Nothing is saved. The caller saves after `bPassed`.
 */
UCLASS()
class UGNPhysicsAssetLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Apply the whole table to an existing PhysicsAsset.
	 *
	 * For every row: find the body by bone name; create it if the row asks to and it is
	 * missing; write the capsule or empty it; then read every body back and report.
	 *
	 * Fails (bPassed=false), naming the bone, when:
	 *   - the asset pointer is null, the table is empty, or two rows name the same bone;
	 *   - a REQUIRED row's body is missing and was not created;
	 *   - a body in the asset is not named by any row (an unexpected body is left with
	 *     whatever geometry it has, and silently ignoring it is how a generated `root`
	 *     capsule would become a phantom collider);
	 *   - a capsule row's body holds no sphyl to take Center/Rotation from (a hand-guessed
	 *     frame would silently discard the generator's fit);
	 *   - a created required body has no ParentBoneName to joint to.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|PhysicsAsset",
		meta = (DisplayName = "Apply GN Physics Body Table"))
	static FGNPhysicsAssetResult ApplyBodyTable(
		UPARAM(DisplayName = "Physics Asset") UPhysicsAsset* PhysicsAsset,
		UPARAM(DisplayName = "Body Table") const TArray<FGNPhysicsBoneSpec>& Table);

	/**
	 * Apply ONE row and report the whole asset's counts. The fallback entry point for a
	 * caller that cannot marshal a TArray of structs across the Python boundary; it does not
	 * require the other bones to be listed, so it does not run the unexpected-body gate.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|PhysicsAsset",
		meta = (DisplayName = "Apply One GN Physics Body"))
	static FGNPhysicsAssetResult ApplyOneBody(
		UPARAM(DisplayName = "Physics Asset") UPhysicsAsset* PhysicsAsset,
		UPARAM(DisplayName = "Body") const FGNPhysicsBoneSpec& Spec);

	/**
	 * Read-only census: every body's bone name, shape counts, first-sphyl radius/length and
	 * collision-enabled flag, plus the constraint count. No Modify(), no write, no save.
	 * This is the read path 5.9 Python no longer has (see the file header).
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|PhysicsAsset",
		meta = (DisplayName = "Census GN Physics Body Set"))
	static FGNPhysicsAssetResult CensusBodySet(
		UPARAM(DisplayName = "Physics Asset") UPhysicsAsset* PhysicsAsset);

	/**
	 * Plan B: create the body for one bone, mirroring the engine's own
	 * CreateNewBodyAtIndexInternal (PhysicsAssetUtils.cpp:109-131) with public API only.
	 *
	 * Returns the whole-asset census after the call (CreatedCount tells you whether it
	 * created anything; a second call on the same bone creates nothing). Does NOT create a
	 * joint -- call EnsureConstraintForBone for that, and note that a body without a joint
	 * breaks the design's constraints == bodies - 1 contract.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|PhysicsAsset",
		meta = (DisplayName = "Ensure GN Physics Body"))
	static FGNPhysicsAssetResult EnsureBodyForBone(
		UPARAM(DisplayName = "Physics Asset") UPhysicsAsset* PhysicsAsset,
		UPARAM(DisplayName = "Bone") FName BoneName);

	/**
	 * Plan B partner: create the joint for an existing body pair with the generator's own
	 * recipe (PhysicsAssetUtils.cpp:501-544) -- ACM_Limited swing/twist, joint at the child's
	 * origin via SnapTransformsToDefault, default profile copied, body pair collision
	 * disabled. Idempotent: an existing joint named after the child bone is reused.
	 *
	 * Fails when either body is missing, when the child bone == the parent bone, or when the
	 * constraint array already holds a joint for the child that names a DIFFERENT parent.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|PhysicsAsset",
		meta = (DisplayName = "Ensure GN Physics Joint"))
	static FGNPhysicsAssetResult EnsureConstraintForBone(
		UPARAM(DisplayName = "Physics Asset") UPhysicsAsset* PhysicsAsset,
		UPARAM(DisplayName = "Bone") FName BoneName,
		UPARAM(DisplayName = "Parent Bone") FName ParentBoneName);
};
