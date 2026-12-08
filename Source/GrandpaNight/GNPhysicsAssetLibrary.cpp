// GNPhysicsAssetLibrary.cpp -- authored 2026-12-08 (lane W17-PhysLib).
// Header, the 5.9 Python measurement, and every engine citation: GNPhysicsAssetLibrary.h
//
// ⛔ WHY THERE IS NO `#include "PhysicsAssetUtils.h"` IN THIS FILE, AND NEVER SHOULD BE.
//   `FPhysicsAssetUtils` is exported PHYSICSUTILITIES_API from the Developer module
//   Engine/Source/Developer/PhysicsUtilities (PhysicsAssetUtils.h:147-250). Adding that module
//   to GrandpaNight.Build.cs would put a non-Runtime module in the dependency graph, which
//   Tests/GNModuleBoundaryTests.cpp:368-371 refuses by construction (`IsForbiddenType` is
//   `Type != TEXT("Runtime")`). The two creation routines this file needs are ~20 lines each
//   and are mirrored below against public ENGINE_API surface; the engine's own versions are
//   quoted line-for-line so the mirror can be diffed against them.
//
// ⛔ AND WHY THE ENTIRE BODY IS `#if WITH_EDITOR`.
//   Two of the symbols the constraint recipe needs are editor-gated in the engine:
//     PhysicsConstraintTemplate.h:122-127   SetDefaultProfile is inside `#if WITH_EDITOR`
//     ConstraintInstance.cpp:304-330        SnapTransformsToDefault is inside WITH_EDITORONLY_DATA
//   Every other API used here is runtime, but authoring is an editor operation and this module
//   has already paid once for pulling editor surface into a runtime path (GrandpaNight.Build.cs
//   :177-210: the Shipping target died at module-rule instantiation with zero compiler output).
//   The `#else` stubs below are LINK requirements, not style: UHT emits an exec thunk for every
//   UFUNCTION into every configuration, and a thunk that references an undefined symbol is
//   LNK2001 in a non-editor build -- measured on the cloth library 2026-11-22 and documented at
//   GNClothCollectionAuthor.cpp's Shipping stub.

#include "GNPhysicsAssetLibrary.h"

// Engine-module (Runtime) class header, needed in BOTH configurations: the refusal stubs below
// format the asset path through UObject::GetPathName, which requires the complete type -- with
// only the header's forward declaration the Shipping branch does not compile. UPhysicsAsset is a
// runtime class and Engine is already a dependency; this adds nothing to either target's graph.
#include "PhysicsEngine/PhysicsAsset.h"

#if WITH_EDITOR

#include "Logging/LogMacros.h"
// PhysicsEngine/* below are all Engine-module headers (Runtime), and PhysicsCore is already a
// public dependency (GrandpaNight.Build.cs:90). BodySetup.h reaches PhysicsCore's
// BodySetupCore.h through Engine's own public include chain; nothing new enters the graph.
#include "Engine/SkeletalMesh.h" // GetRefSkeleton (SkeletalMesh.h:2119) for the empty-body frame
#include "PhysicsEngine/AggregateGeom.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "PhysicsEngine/PhysicsConstraintTemplate.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "PhysicsEngine/SphylElem.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h" // NewObject, RF_Transactional

DEFINE_LOG_CATEGORY_STATIC(LogGNPhysicsAsset, Log, All);

namespace GNPhysicsAssetPrivate
{
	// -----------------------------------------------------------------------
	// result plumbing -- the receipt never carries an unformatted failure
	// -----------------------------------------------------------------------
	static void Fail(FGNPhysicsAssetResult& R, const FString& Reason)
	{
		R.Failures = R.Failures.IsEmpty() ? Reason : R.Failures + TEXT(" | ") + Reason;
	}

	static void FailReport(FGNPhysicsBoneReport& B, const FString& Reason)
	{
		B.Failures = B.Failures.IsEmpty() ? Reason : B.Failures + TEXT(" | ") + Reason;
	}

	static void NoteReport(FGNPhysicsBoneReport& B, const FString& Text)
	{
		B.Notes = B.Notes.IsEmpty() ? Text : B.Notes + TEXT(" | ") + Text;
	}

	// -----------------------------------------------------------------------
	// read-only helpers
	// -----------------------------------------------------------------------
	static FString CollisionToString(ECollisionEnabled::Type Type)
	{
		switch (Type)
		{
		case ECollisionEnabled::NoCollision:     return TEXT("NoCollision");
		case ECollisionEnabled::QueryOnly:       return TEXT("QueryOnly");
		case ECollisionEnabled::PhysicsOnly:     return TEXT("PhysicsOnly");
		case ECollisionEnabled::QueryAndPhysics: return TEXT("QueryAndPhysics");
		case ECollisionEnabled::ProbeOnly:       return TEXT("ProbeOnly");
		case ECollisionEnabled::QueryAndProbe:   return TEXT("QueryAndProbe");
		default:                                 return TEXT("Unknown");
		}
	}

	static FString ShapeSummaryOf(const USkeletalBodySetup* Body)
	{
		TArray<FString> Parts;
		const FKAggregateGeom& G = Body->AggGeom;
		if (G.SphylElems.Num())            { Parts.Add(FString::Printf(TEXT("sphyl=%d"), G.SphylElems.Num())); }
		if (G.BoxElems.Num())              { Parts.Add(FString::Printf(TEXT("box=%d"), G.BoxElems.Num())); }
		if (G.SphereElems.Num())           { Parts.Add(FString::Printf(TEXT("sphere=%d"), G.SphereElems.Num())); }
		if (G.ConvexElems.Num())           { Parts.Add(FString::Printf(TEXT("convex=%d"), G.ConvexElems.Num())); }
		if (G.TaperedCapsuleElems.Num())   { Parts.Add(FString::Printf(TEXT("tapered=%d"), G.TaperedCapsuleElems.Num())); }
		if (G.LevelSetElems.Num())         { Parts.Add(FString::Printf(TEXT("levelset=%d"), G.LevelSetElems.Num())); }
		return Parts.Num() ? FString::Join(Parts, TEXT(",")) : FString();
	}

	/** Read-back report. Every number here is measured off the live object, never echoed from
	 *  the caller's request -- the project's 2026-09-28 cloth/radius failure was exactly a
	 *  write whose read-back disagreed and nobody looked. */
	static FGNPhysicsBoneReport MakeReport(const USkeletalBodySetup* Body, EGNPhysicsBodyRole Role)
	{
		FGNPhysicsBoneReport Rep;
		Rep.Role = Role;
		Rep.BoneName = Body->BoneName;
		Rep.ElementCount = Body->AggGeom.GetElementCount();
		Rep.ShapeSummary = ShapeSummaryOf(Body);
		if (Body->AggGeom.SphylElems.Num() > 0)
		{
			Rep.RadiusCm = Body->AggGeom.SphylElems[0].Radius;
			Rep.LengthCm = Body->AggGeom.SphylElems[0].Length;
		}
		// PRIVATE field BodyInstance.h:392 -> public getter :1275-1278 with bCheckOwner=false.
		Rep.CollisionEnabled = CollisionToString(Body->DefaultInstance.GetCollisionEnabled(/*bCheckOwner=*/false));
		return Rep;
	}

	static USkeletalBodySetup* FindBody(UPhysicsAsset* PhysAsset, FName BoneName)
	{
		// FindBodyIndex (PhysicsAsset.h:366) reads the cached BodySetupIndexMap, so the map must
		// be fresh. Every caller below rebuilds it first; a stale map is a silent INDEX_NONE.
		const int32 Index = PhysAsset->FindBodyIndex(BoneName);
		if (Index == INDEX_NONE || !PhysAsset->SkeletalBodySetups.IsValidIndex(Index))
		{
			return nullptr;
		}
		return PhysAsset->SkeletalBodySetups[Index];
	}

	// -----------------------------------------------------------------------
	// writes
	// -----------------------------------------------------------------------
	/**
	 * Frame for a body that has NO geometry yet -- one this library created, or one the engine
	 * created empty. The engine's own CreateNewBody leaves the body empty too
	 * (PhysicsAssetUtils.cpp:1660-1674: dedupe -> AddDefaulted -> CreateNewBodyAtIndexInternal,
	 * which writes no geometry); the generator fills geometry later from MESH VERTICES
	 * (CreateCollisionFromBone), which this library does not have. The only non-guessed frame
	 * available is the asset's own preview mesh: the child bone's rest translation in this bone's
	 * space is the bone segment, its midpoint is the capsule centre, and
	 * FindBetweenNormals(Up, Dir) maps the capsule's +Z axis onto that segment. That is rest data
	 * the mesh imported -- not a constant this file invents.
	 *
	 * Refuses (and says why) when there is no preview mesh, the bone is not in the reference
	 * skeleton, or the bone has no child with a non-zero rest translation.
	 */
	static bool SynthesizeFrameFromSkeleton(UPhysicsAsset* PhysAsset, FName BoneName,
		FVector& OutCenter, FRotator& OutRotation, FString& OutNote)
	{
		USkeletalMesh* Mesh = PhysAsset->GetPreviewMesh(); // PhysicsAsset.h:385
		if (Mesh == nullptr)
		{
			OutNote = TEXT("empty_body_and_no_preview_mesh_for_frame");
			return false;
		}
		const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton(); // SkeletalMesh.h:2119
		const int32 BoneIndex = Ref.FindBoneIndex(BoneName);    // ReferenceSkeleton.h:90
		if (BoneIndex == INDEX_NONE)
		{
			OutNote = FString::Printf(TEXT("empty_body_and_bone_not_in_reference_skeleton:%s"), *BoneName.ToString());
			return false;
		}

		const TArray<FMeshBoneInfo>& Infos = Ref.GetRefBoneInfo(); // ReferenceSkeleton.h:93
		const TArray<FTransform>& Poses = Ref.GetRefBonePose();    // ReferenceSkeleton.h:267
		FVector Dir = FVector::ZeroVector;
		FName ChildName = NAME_None;
		for (int32 Index = 0; Index < Infos.Num(); ++Index)
		{
			if (Infos[Index].ParentIndex == BoneIndex && Poses.IsValidIndex(Index))
			{
				const FVector Translation = Poses[Index].GetTranslation();
				if (!Translation.IsNearlyZero())
				{
					Dir = Translation;
					ChildName = Infos[Index].Name;
					break;
				}
			}
		}
		if (Dir.IsNearlyZero())
		{
			OutNote = FString::Printf(TEXT("empty_body_and_no_child_rest_translation:%s"), *BoneName.ToString());
			return false;
		}

		OutCenter = Dir * 0.5f;
		const FQuat Align = FQuat::FindBetweenNormals(FVector::UpVector, Dir.GetSafeNormal());
		OutRotation = Align.Rotator();
		OutNote = FString::Printf(TEXT("frame_from_reference_skeleton(child=%s)"), *ChildName.ToString());
		return true;
	}

	/**
	 * Replace a body's geometry with ONE capsule from the table.
	 *
	 * Frame source depends on what the body already is:
	 *   * exactly one element, a sphyl (the generator's output): its Center and Rotation are
	 *     PRESERVED. Forcing Center=(0,0,L/2) would assume the bone frame equals the element
	 *     frame, which the measured bone matrix does not license
	 *     (`_staging/testrun_w99e1_nullrhi.log.copy:3925`). The 2026-09-28 Python failure
	 *     ("radius wrote 8.500 reads 3.000") was struct-copy semantics and cannot happen in C++,
	 *     but discarding the frame silently is the same class of mistake.
	 *   * no elements at all: the frame comes from SynthesizeFrameFromSkeleton, never from a
	 *     constant.
	 *   * anything else (several elements, or non-sphyl geometry): REFUSED -- reshaping an
	 *     unknown composition would delete authored geometry.
	 */
	static bool ShapeBodyAsCapsule(UPhysicsAsset* PhysAsset, USkeletalBodySetup* Body,
		float RadiusCm, float LengthCm, FString& OutNote)
	{
		if (RadiusCm <= 0.0f)
		{
			OutNote = FString::Printf(TEXT("bad_radius(%.3f)"), RadiusCm);
			return false;
		}
		if (LengthCm < 0.0f)
		{
			OutNote = FString::Printf(TEXT("bad_length(%.3f)"), LengthCm);
			return false;
		}
		const int32 ElementCount = Body->AggGeom.GetElementCount();
		FVector Center = FVector::ZeroVector;
		FRotator Rotation = FRotator::ZeroRotator;
		FName ElemName = Body->BoneName;

		if (ElementCount == 0)
		{
			FString FrameNote;
			if (!SynthesizeFrameFromSkeleton(PhysAsset, Body->BoneName, Center, Rotation, FrameNote))
			{
				OutNote = FrameNote;
				return false;
			}
			OutNote = FrameNote;
		}
		else if (Body->AggGeom.SphylElems.Num() == 1 && ElementCount == 1)
		{
			const FKSphylElem& Src = Body->AggGeom.SphylElems[0];
			Center = Src.Center;
			Rotation = Src.Rotation;
			if (!Src.GetName().IsNone())
			{
				ElemName = Src.GetName();
			}
			OutNote = TEXT("frame_preserved_from_generator");
		}
		else
		{
			OutNote = FString::Printf(
				TEXT("no_single_generated_sphyl(kinds=%s count=%d); the table is sphyl-only and ")
				TEXT("reshaping an unknown composition would delete authored geometry"),
				*ShapeSummaryOf(Body), ElementCount);
			return false;
		}

		Body->Modify();
		Body->AggGeom.EmptyElements();
		FKSphylElem Elem;
		Elem.SetName(ElemName);
		Elem.Center = Center;     // generator fit, or the reference-skeleton frame above
		Elem.Rotation = Rotation; // same source as Center
		Elem.Radius = RadiusCm;
		Elem.Length = LengthCm;
		Elem.SetContributeToMass(true);
		Body->AggGeom.SphylElems.Add(Elem);

		// The generator itself writes this on every body it creates
		// (PhysicsAssetUtils.cpp:113); re-asserting it is idempotent and makes the receipt say
		// what the body will trace as.
		Body->CollisionTraceFlag = CTF_UseSimpleAsComplex;
		// CollisionEnabled is PRIVATE on FBodyInstance (BodyInstance.h:392, block opened :374),
		// so the public setter is the only legal write (:1264). UpdatePhysicsFilterData early-outs
		// on a non-instanced template (:1004-1018), so `false` skips nothing that matters.
		Body->DefaultInstance.SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics, /*bUpdatePhysicsFilterData=*/false);
		return true;
	}

	/** The design's NC treatment: remove the geometry (removes the mass) AND disable collision
	 *  (removes the body from the simulation/trace set). One without the other is a half-fix. */
	static void EmptyBody(USkeletalBodySetup* Body)
	{
		Body->Modify();
		Body->AggGeom.EmptyElements(); // AggregateGeom.h:547-558
		Body->DefaultInstance.SetCollisionEnabled(ECollisionEnabled::NoCollision, /*bUpdatePhysicsFilterData=*/false);
	}

	/**
	 * Mirrors FPhysicsAssetUtils::CreateNewBodyAtIndexInternal (PhysicsAssetUtils.cpp:109-131)
	 * with public API only:
	 *   :111  NewObject<USkeletalBodySetup>(PhysAsset, NAME_None, RF_Transactional)
	 *   :113  CollisionTraceFlag = CTF_UseSimpleAsComplex
	 *   :115  PhysicsType       = PhysType_Default
	 *   :117  BoneName          = InBodyName
	 *   :119  SkeletalBodySetups[BodyIndex] = NewBodySetup
	 *   :121  UpdateBodySetupIndexMap()
	 *   :122  UpdateBoundsBodiesArray()
	 *   :124-130 DisableCollision(i, BodyIndex) for every i (self-pair guarded at
	 *            PhysicsAsset.cpp:199-203)
	 * and FPhysicsAssetUtils::CreateNewBody's own dedupe (:1664-1668): return the existing body.
	 */
	static USkeletalBodySetup* CreateBodyInternal(UPhysicsAsset* PhysAsset, FName BoneName, FString& OutNote)
	{
		if (USkeletalBodySetup* Existing = FindBody(PhysAsset, BoneName))
		{
			OutNote = TEXT("body_already_present");
			return Existing;
		}

		const int32 BodyIndex = PhysAsset->SkeletalBodySetups.AddDefaulted();
		USkeletalBodySetup* NewBody = NewObject<USkeletalBodySetup>(PhysAsset, NAME_None, RF_Transactional);
		NewBody->CollisionTraceFlag = CTF_UseSimpleAsComplex;
		NewBody->PhysicsType = PhysType_Default;
		NewBody->BoneName = BoneName;
		PhysAsset->SkeletalBodySetups[BodyIndex] = NewBody;
		PhysAsset->UpdateBodySetupIndexMap();
		PhysAsset->UpdateBoundsBodiesArray();
		for (int32 Other = 0; Other < PhysAsset->SkeletalBodySetups.Num(); ++Other)
		{
			PhysAsset->DisableCollision(Other, BodyIndex);
		}
		OutNote = TEXT("body_created");
		return NewBody;
	}

	/**
	 * Mirrors the generator's joint recipe (PhysicsAssetUtils.cpp:501-544) with public API only:
	 *   :528  CreateNewConstraint(PhysicsAsset, BoneName)
	 *         -> itself dedupes via FindConstraintIndex first (:1631-1635)
	 *         -> NewObject<UPhysicsConstraintTemplate> (:1642), ConstraintSetup.Add (:1648),
	 *            DefaultInstance.JointName = InConstraintName (:1649)
	 *   :532-534 ACM_Limited on swing1/swing2/twist
	 *   :537-538 ConstraintBone1 = child, ConstraintBone2 = parent
	 *   :539    SnapTransformsToDefault(All) -- joint at the child's origin
	 *   :541    SetDefaultProfile(DefaultInstance) (WITH_EDITOR: PhysicsConstraintTemplate.h:122-127)
	 *   :544    DisableCollision(childBody, parentBody)
	 *
	 * Idempotent by JOINT NAME, and additionally refuses a same-named joint that connects a
	 * different parent, because deduping by name alone would silently keep the wrong joint.
	 */
	static bool CreateConstraintInternal(UPhysicsAsset* PhysAsset, FName BoneName, FName ParentBoneName, FString& OutNote)
	{
		const int32 ExistingIndex = PhysAsset->FindConstraintIndex(BoneName);
		if (ExistingIndex != INDEX_NONE)
		{
			if (!PhysAsset->ConstraintSetup.IsValidIndex(ExistingIndex) || PhysAsset->ConstraintSetup[ExistingIndex] == nullptr)
			{
				OutNote = TEXT("existing_joint_unreadable");
				return false;
			}
			const FName ExistingParent = PhysAsset->ConstraintSetup[ExistingIndex]->DefaultInstance.ConstraintBone2;
			if (ExistingParent != ParentBoneName)
			{
				OutNote = FString::Printf(TEXT("joint_exists_with_other_parent(%s)"), *ExistingParent.ToString());
				return false;
			}
			OutNote = TEXT("joint_already_present");
			return true;
		}

		UPhysicsConstraintTemplate* NewTemplate = NewObject<UPhysicsConstraintTemplate>(PhysAsset, NAME_None, RF_Transactional);
		PhysAsset->ConstraintSetup.Add(NewTemplate);

		FConstraintInstance& CI = NewTemplate->DefaultInstance;
		CI.JointName = BoneName;
		CI.SetAngularSwing1Motion(ACM_Limited);  // ConstraintInstance.h:434
		CI.SetAngularSwing2Motion(ACM_Limited);  // :466
		CI.SetAngularTwistMotion(ACM_Limited);   // :498
		CI.ConstraintBone1 = BoneName;           // :269 (child)
		CI.ConstraintBone2 = ParentBoneName;     // :276 (parent)
		// With no preview mesh this resolves to Identity (ConstraintInstance.cpp:286-297), which
		// is the correct rest frame for a joint at the child bone's origin.
		CI.SnapTransformsToDefault(EConstraintTransformComponentFlags::All, PhysAsset); // :1126
		NewTemplate->SetDefaultProfile(CI);      // PhysicsConstraintTemplate.h:123-126

		const int32 ChildBody = PhysAsset->FindBodyIndex(BoneName);
		const int32 ParentBody = PhysAsset->FindBodyIndex(ParentBoneName);
		if (ChildBody != INDEX_NONE && ParentBody != INDEX_NONE)
		{
			PhysAsset->DisableCollision(ChildBody, ParentBody); // PhysicsAsset.h:338
		}
		OutNote = TEXT("joint_created");
		return true;
	}

	// -----------------------------------------------------------------------
	// one row -> one report, shared by ApplyBodyTable and ApplyOneBody
	// -----------------------------------------------------------------------
	static void ApplyOneRow(UPhysicsAsset* PhysAsset, const FGNPhysicsBoneSpec& Spec,
		FGNPhysicsBoneReport& Rep, int32& InOutMissingRequired)
	{
		const FString BoneStr = Spec.BoneName.ToString();
		Rep.BoneName = Spec.BoneName;
		Rep.Role = Spec.Role;

		if (Spec.BoneName.IsNone())
		{
			FailReport(Rep, TEXT("empty_bone_name"));
			return;
		}

		USkeletalBodySetup* Body = FindBody(PhysAsset, Spec.BoneName);
		Rep.bBodyExisted = (Body != nullptr);

		if (Body == nullptr)
		{
			if (Spec.Role == EGNPhysicsBodyRole::NoCollision)
			{
				// A never-generated NC bone (root/jaw/fingers) is the EXPECTED state; there is
				// nothing to empty. Creating a NoCollision body would add a shapeless body that
				// the design does not ask for, so it is skipped, not fabricated.
				NoteReport(Rep, FString::Printf(TEXT("absent_no_collision_expected:%s"), *BoneStr));
				return;
			}
			if (!Spec.bCreateIfMissing)
			{
				if (Spec.bRequired)
				{
					++InOutMissingRequired;
					FailReport(Rep, FString::Printf(TEXT("missing_required_body:%s"), *BoneStr));
				}
				else
				{
					NoteReport(Rep, FString::Printf(TEXT("absent_optional:%s"), *BoneStr));
				}
				return;
			}

			// Plan B creation. A joint needs a parent; an unjointed body silently breaks the
			// design's `constraints == bodies - 1` invariant, so refuse rather than create one.
			if (Spec.ParentBoneName.IsNone())
			{
				FailReport(Rep, FString::Printf(TEXT("create_without_parent:%s"), *BoneStr));
				if (Spec.bRequired) { ++InOutMissingRequired; }
				return;
			}

			FString CreateNote;
			Body = CreateBodyInternal(PhysAsset, Spec.BoneName, CreateNote);
			Rep.bCreated = (Body != nullptr);
			NoteReport(Rep, FString::Printf(TEXT("%s:%s"), *CreateNote, *BoneStr));
			if (Body == nullptr)
			{
				FailReport(Rep, FString::Printf(TEXT("create_failed:%s"), *BoneStr));
				if (Spec.bRequired) { ++InOutMissingRequired; }
				return;
			}

			const int32 ParentBodyIndex = PhysAsset->FindBodyIndex(Spec.ParentBoneName);
			if (ParentBodyIndex == INDEX_NONE)
			{
				FailReport(Rep, FString::Printf(
					TEXT("create_parent_missing:%s(parent=%s)"), *BoneStr, *Spec.ParentBoneName.ToString()));
				if (Spec.bRequired) { ++InOutMissingRequired; }
				return;
			}

			FString JointNote;
			if (!CreateConstraintInternal(PhysAsset, Spec.BoneName, Spec.ParentBoneName, JointNote))
			{
				FailReport(Rep, FString::Printf(TEXT("joint_failed:%s(%s)"), *BoneStr, *JointNote));
				if (Spec.bRequired) { ++InOutMissingRequired; }
				return;
			}
			NoteReport(Rep, FString::Printf(TEXT("%s:%s"), *JointNote, *BoneStr));
		}

		if (Spec.Role == EGNPhysicsBodyRole::NoCollision)
		{
			EmptyBody(Body);
			Rep.bEmptied = true;
		}
		else
		{
			FString ShapeNote;
			if (!ShapeBodyAsCapsule(PhysAsset, Body, Spec.RadiusCm, Spec.LengthCm, ShapeNote))
			{
				FailReport(Rep, FString::Printf(TEXT("shape_failed:%s(%s)"), *BoneStr, *ShapeNote));
			}
			else
			{
				Rep.bShaped = true;
				// Which frame the capsule got, and why -- "preserved" and "synthesized from the
				// reference skeleton" are different claims and the receipt must not blur them.
				NoteReport(Rep, ShapeNote);
			}
		}

		// Read the result back off the live object, replacing the request values in the report.
		const FGNPhysicsBoneReport Measured = MakeReport(Body, Spec.Role);
		Rep.ElementCount = Measured.ElementCount;
		Rep.ShapeSummary = Measured.ShapeSummary;
		Rep.RadiusCm = Measured.RadiusCm;
		Rep.LengthCm = Measured.LengthCm;
		Rep.CollisionEnabled = Measured.CollisionEnabled;
	}

	/** Fill the whole-asset fields and the summary line. `Untouched` is passed in because it is
	 *  computed by the caller's unexpected-body sweep. */
	static void FinishResult(FGNPhysicsAssetResult& R, UPhysicsAsset* PhysAsset, int32 Untouched)
	{
		R.AssetPath = PhysAsset ? PhysAsset->GetPathName() : FString();
		R.BodyCount = PhysAsset ? PhysAsset->SkeletalBodySetups.Num() : 0;
		R.ConstraintCount = PhysAsset ? PhysAsset->ConstraintSetup.Num() : 0;
		R.bPassed = R.Failures.IsEmpty();
		R.Summary = FString::Printf(
			TEXT("bodies=%d constraints=%d shaped=%d emptied=%d created=%d untouched=%d ")
			TEXT("missing_required=%d fails=%d"),
			R.BodyCount, R.ConstraintCount, R.ShapedCount, R.EmptiedCount, R.CreatedCount,
			Untouched, R.MissingRequiredCount, R.Failures.IsEmpty() ? 0 : 1);
	}
}

// ===========================================================================
// ApplyBodyTable
// ===========================================================================
FGNPhysicsAssetResult UGNPhysicsAssetLibrary::ApplyBodyTable(
	UPhysicsAsset* PhysicsAsset, const TArray<FGNPhysicsBoneSpec>& Table)
{
	using namespace GNPhysicsAssetPrivate;

	FGNPhysicsAssetResult R;
	if (PhysicsAsset == nullptr)
	{
		Fail(R, TEXT("null_physics_asset"));
		FinishResult(R, nullptr, 0);
		return R;
	}
	PhysicsAsset->Modify();

	if (Table.Num() == 0)
	{
		Fail(R, TEXT("empty_table"));
		FinishResult(R, PhysicsAsset, 0);
		return R;
	}

	// Duplicate rows would apply twice in one pass and make the receipt ambiguous. Refuse.
	TSet<FName> TableBones;
	for (const FGNPhysicsBoneSpec& Spec : Table)
	{
		if (Spec.BoneName.IsNone())
		{
			Fail(R, TEXT("empty_bone_name_in_table"));
			continue;
		}
		if (TableBones.Contains(Spec.BoneName))
		{
			Fail(R, FString::Printf(TEXT("duplicate_table_row:%s"), *Spec.BoneName.ToString()));
			continue;
		}
		TableBones.Add(Spec.BoneName);
	}
	if (!R.Failures.IsEmpty())
	{
		FinishResult(R, PhysicsAsset, 0);
		return R;
	}

	// The index map caches BoneName -> index (PhysicsAsset.h:254-255, :362). Rebuild it before
	// the first lookup so a hand-assembled asset (tests) and a generated one behave the same.
	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();

	int32 MissingRequired = 0;
	for (const FGNPhysicsBoneSpec& Spec : Table)
	{
		FGNPhysicsBoneReport Rep;
		ApplyOneRow(PhysicsAsset, Spec, Rep, MissingRequired);
		if (Rep.bShaped)   { ++R.ShapedCount; }
		if (Rep.bEmptied)  { ++R.EmptiedCount; }
		if (Rep.bCreated)  { ++R.CreatedCount; }
		if (!Rep.Failures.IsEmpty())
		{
			Fail(R, Rep.Failures);
		}
		R.Bones.Add(Rep);
	}
	R.MissingRequiredCount = MissingRequired;

	// Unexpected-body sweep: any body the table does not name keeps whatever geometry it has.
	// Leaving it silently is how a generated `root` capsule becomes a phantom collider, so it
	// is reported AND failed.
	int32 Untouched = 0;
	for (const USkeletalBodySetup* Body : PhysicsAsset->SkeletalBodySetups)
	{
		if (Body == nullptr)
		{
			Fail(R, TEXT("null_body_entry"));
			continue;
		}
		if (!TableBones.Contains(Body->BoneName))
		{
			++Untouched;
			FGNPhysicsBoneReport Rep = MakeReport(Body, EGNPhysicsBodyRole::Capsule);
			NoteReport(Rep, TEXT("untouched_by_table"));
			FailReport(Rep, FString::Printf(TEXT("unexpected_body:%s"), *Body->BoneName.ToString()));
			Fail(R, Rep.Failures);
			R.Bones.Add(Rep);
		}
	}

	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();
	FinishResult(R, PhysicsAsset, Untouched);

	UE_LOG(LogGNPhysicsAsset, Display, TEXT("[GNPhysAsset] APPLY %s -> %s: %s"),
		*R.AssetPath, R.bPassed ? TEXT("PASS") : TEXT("FAIL"), *R.Summary);
	if (!R.bPassed)
	{
		UE_LOG(LogGNPhysicsAsset, Error, TEXT("[GNPhysAsset] APPLY failures: %s"), *R.Failures);
	}
	return R;
}

// ===========================================================================
// ApplyOneBody -- the TArray-of-structs fallback for Python marshalling
// ===========================================================================
FGNPhysicsAssetResult UGNPhysicsAssetLibrary::ApplyOneBody(
	UPhysicsAsset* PhysicsAsset, const FGNPhysicsBoneSpec& Spec)
{
	using namespace GNPhysicsAssetPrivate;

	FGNPhysicsAssetResult R;
	if (PhysicsAsset == nullptr)
	{
		Fail(R, TEXT("null_physics_asset"));
		FinishResult(R, nullptr, 0);
		return R;
	}
	if (Spec.BoneName.IsNone())
	{
		Fail(R, TEXT("empty_bone_name"));
		FinishResult(R, PhysicsAsset, 0);
		return R;
	}

	PhysicsAsset->Modify();
	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();

	int32 MissingRequired = 0;
	FGNPhysicsBoneReport Rep;
	ApplyOneRow(PhysicsAsset, Spec, Rep, MissingRequired);
	R.MissingRequiredCount = MissingRequired;
	if (Rep.bShaped)  { ++R.ShapedCount; }
	if (Rep.bEmptied) { ++R.EmptiedCount; }
	if (Rep.bCreated) { ++R.CreatedCount; }
	if (!Rep.Failures.IsEmpty())
	{
		Fail(R, Rep.Failures);
	}
	R.Bones.Add(Rep);

	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();

	// ApplyOneBody deliberately does NOT run the unexpected-body gate: a caller applying rows
	// one at a time would fail on the bones it has not reached yet. Count them as untouched.
	int32 Untouched = 0;
	for (const USkeletalBodySetup* Body : PhysicsAsset->SkeletalBodySetups)
	{
		if (Body != nullptr && Body->BoneName != Spec.BoneName)
		{
			++Untouched;
		}
	}
	FinishResult(R, PhysicsAsset, Untouched);
	return R;
}

// ===========================================================================
// CensusBodySet -- the read path 5.9 Python no longer has
// ===========================================================================
FGNPhysicsAssetResult UGNPhysicsAssetLibrary::CensusBodySet(UPhysicsAsset* PhysicsAsset)
{
	using namespace GNPhysicsAssetPrivate;

	FGNPhysicsAssetResult R;
	if (PhysicsAsset == nullptr)
	{
		Fail(R, TEXT("null_physics_asset"));
		FinishResult(R, nullptr, 0);
		return R;
	}

	// No Modify(), no map rebuild, no write: this is the instrument the readback gate runs
	// against a freshly loaded asset, so it must not be able to change what it measures.
	for (const USkeletalBodySetup* Body : PhysicsAsset->SkeletalBodySetups)
	{
		if (Body == nullptr)
		{
			Fail(R, TEXT("null_body_entry"));
			continue;
		}
		// Census role is "what the body looks like", not a spec: a body with shapes is
		// reported as Capsule, one without as NoCollision. It is a report, not a request.
		const EGNPhysicsBodyRole Role = Body->AggGeom.GetElementCount() > 0
			? EGNPhysicsBodyRole::Capsule
			: EGNPhysicsBodyRole::NoCollision;
		FGNPhysicsBoneReport Rep = MakeReport(Body, Role);
		Rep.bBodyExisted = true;
		R.Bones.Add(Rep);
	}

	FinishResult(R, PhysicsAsset, 0);
	return R;
}

// ===========================================================================
// EnsureBodyForBone -- Plan B body creation
// ===========================================================================
FGNPhysicsAssetResult UGNPhysicsAssetLibrary::EnsureBodyForBone(
	UPhysicsAsset* PhysicsAsset, FName BoneName)
{
	using namespace GNPhysicsAssetPrivate;

	FGNPhysicsAssetResult R;
	if (PhysicsAsset == nullptr)
	{
		Fail(R, TEXT("null_physics_asset"));
		FinishResult(R, nullptr, 0);
		return R;
	}
	if (BoneName.IsNone())
	{
		Fail(R, TEXT("empty_bone_name"));
		FinishResult(R, PhysicsAsset, 0);
		return R;
	}

	PhysicsAsset->Modify();
	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();

	FGNPhysicsBoneReport Rep;
	Rep.BoneName = BoneName;
	Rep.Role = EGNPhysicsBodyRole::Capsule;
	Rep.bBodyExisted = (FindBody(PhysicsAsset, BoneName) != nullptr);

	FString CreateNote;
	USkeletalBodySetup* Body = CreateBodyInternal(PhysicsAsset, BoneName, CreateNote);
	Rep.bCreated = Rep.bBodyExisted ? false : (Body != nullptr);
	NoteReport(Rep, FString::Printf(TEXT("%s:%s"), *CreateNote, *BoneName.ToString()));
	if (Body == nullptr)
	{
		FailReport(Rep, FString::Printf(TEXT("create_failed:%s"), *BoneName.ToString()));
	}
	else
	{
		// No joint is created here -- say so, because a body without a joint breaks the
		// design's constraints == bodies - 1 contract and the caller must run
		// EnsureConstraintForBone.
		NoteReport(Rep, TEXT("no_joint_created:call_EnsureConstraintForBone"));
		const FGNPhysicsBoneReport Measured = MakeReport(Body, EGNPhysicsBodyRole::Capsule);
		Rep.ElementCount = Measured.ElementCount;
		Rep.ShapeSummary = Measured.ShapeSummary;
		Rep.RadiusCm = Measured.RadiusCm;
		Rep.LengthCm = Measured.LengthCm;
		Rep.CollisionEnabled = Measured.CollisionEnabled;
	}
	if (!Rep.Failures.IsEmpty())
	{
		Fail(R, Rep.Failures);
	}
	R.Bones.Add(Rep);
	// The single-row verbs fill the aggregates themselves -- FinishResult only FORMATS them,
	// and ApplyBodyTable's per-row accumulation (bShaped/bEmptied/bCreated) has no counterpart
	// in this function. Without this line a successful creation reports created=0, which the
	// Dedupes test caught on the 2026-12-08 merged suite (w17_nullrhi :4935).
	R.CreatedCount = Rep.bCreated ? 1 : 0;

	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();
	FinishResult(R, PhysicsAsset, 0);
	return R;
}

// ===========================================================================
// EnsureConstraintForBone -- Plan B joint creation
// ===========================================================================
FGNPhysicsAssetResult UGNPhysicsAssetLibrary::EnsureConstraintForBone(
	UPhysicsAsset* PhysicsAsset, FName BoneName, FName ParentBoneName)
{
	using namespace GNPhysicsAssetPrivate;

	FGNPhysicsAssetResult R;
	if (PhysicsAsset == nullptr)
	{
		Fail(R, TEXT("null_physics_asset"));
		FinishResult(R, nullptr, 0);
		return R;
	}
	if (BoneName.IsNone() || ParentBoneName.IsNone())
	{
		Fail(R, TEXT("empty_bone_name"));
		FinishResult(R, PhysicsAsset, 0);
		return R;
	}
	if (BoneName == ParentBoneName)
	{
		Fail(R, FString::Printf(TEXT("child_equals_parent:%s"), *BoneName.ToString()));
		FinishResult(R, PhysicsAsset, 0);
		return R;
	}

	PhysicsAsset->Modify();
	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();

	FGNPhysicsBoneReport Rep;
	Rep.BoneName = BoneName;
	Rep.Role = EGNPhysicsBodyRole::Capsule;

	USkeletalBodySetup* ChildBody = FindBody(PhysicsAsset, BoneName);
	USkeletalBodySetup* ParentBody = FindBody(PhysicsAsset, ParentBoneName);
	if (ChildBody == nullptr)
	{
		FailReport(Rep, FString::Printf(TEXT("child_body_missing:%s"), *BoneName.ToString()));
	}
	if (ParentBody == nullptr)
	{
		FailReport(Rep, FString::Printf(TEXT("parent_body_missing:%s"), *ParentBoneName.ToString()));
	}
	if (ChildBody != nullptr && ParentBody != nullptr)
	{
		FString JointNote;
		if (CreateConstraintInternal(PhysicsAsset, BoneName, ParentBoneName, JointNote))
		{
			NoteReport(Rep, FString::Printf(TEXT("%s:%s(parent=%s)"),
				*JointNote, *BoneName.ToString(), *ParentBoneName.ToString()));
		}
		else
		{
			FailReport(Rep, FString::Printf(TEXT("joint_failed:%s(%s)"), *BoneName.ToString(), *JointNote));
		}
		const FGNPhysicsBoneReport Measured = MakeReport(ChildBody, EGNPhysicsBodyRole::Capsule);
		Rep.bBodyExisted = true;
		Rep.ElementCount = Measured.ElementCount;
		Rep.ShapeSummary = Measured.ShapeSummary;
		Rep.RadiusCm = Measured.RadiusCm;
		Rep.LengthCm = Measured.LengthCm;
		Rep.CollisionEnabled = Measured.CollisionEnabled;
	}
	if (!Rep.Failures.IsEmpty())
	{
		Fail(R, Rep.Failures);
	}
	R.Bones.Add(Rep);

	PhysicsAsset->UpdateBodySetupIndexMap();
	PhysicsAsset->UpdateBoundsBodiesArray();
	FinishResult(R, PhysicsAsset, 0);
	return R;
}

#else // !WITH_EDITOR -- the SHIPPING stubs

namespace GNPhysicsAssetShipping
{
	static FGNPhysicsAssetResult Refuse(const TCHAR* Function, const TCHAR* Detail)
	{
		FGNPhysicsAssetResult R;
		R.bPassed = false;
		R.Failures = FString::Printf(
			TEXT("%s is an AUTHORING operation and is compiled out of a non-editor build: %s. ")
			TEXT("It writes USkeletalBodySetup arrays and constraint templates, which are saved ")
			TEXT("INTO the asset and need no editor at runtime. Every body of this library is ")
			TEXT("gated WITH_EDITOR so the SHIPPING target never grows an editor dependency ")
			TEXT("again (GrandpaNight.Build.cs:177-210 documents the build that broke). Run it ")
			TEXT("in the editor."),
			Function, Detail);
		R.Summary = TEXT("bodies=0 constraints=0 shaped=0 emptied=0 created=0 untouched=0 ")
			TEXT("missing_required=0 fails=1");
		return R;
	}
}

FGNPhysicsAssetResult UGNPhysicsAssetLibrary::ApplyBodyTable(
	UPhysicsAsset* PhysicsAsset, const TArray<FGNPhysicsBoneSpec>& Table)
{
	return GNPhysicsAssetShipping::Refuse(TEXT("ApplyBodyTable"),
		*FString::Printf(TEXT("%d table rows, asset=%s"), Table.Num(),
			PhysicsAsset ? *PhysicsAsset->GetPathName() : TEXT("null")));
}

FGNPhysicsAssetResult UGNPhysicsAssetLibrary::ApplyOneBody(
	UPhysicsAsset* PhysicsAsset, const FGNPhysicsBoneSpec& Spec)
{
	return GNPhysicsAssetShipping::Refuse(TEXT("ApplyOneBody"),
		*FString::Printf(TEXT("bone=%s, asset=%s"), *Spec.BoneName.ToString(),
			PhysicsAsset ? *PhysicsAsset->GetPathName() : TEXT("null")));
}

FGNPhysicsAssetResult UGNPhysicsAssetLibrary::CensusBodySet(UPhysicsAsset* PhysicsAsset)
{
	return GNPhysicsAssetShipping::Refuse(TEXT("CensusBodySet"),
		PhysicsAsset ? *PhysicsAsset->GetPathName() : TEXT("null"));
}

FGNPhysicsAssetResult UGNPhysicsAssetLibrary::EnsureBodyForBone(
	UPhysicsAsset* PhysicsAsset, FName BoneName)
{
	return GNPhysicsAssetShipping::Refuse(TEXT("EnsureBodyForBone"),
		*FString::Printf(TEXT("bone=%s, asset=%s"), *BoneName.ToString(),
			PhysicsAsset ? *PhysicsAsset->GetPathName() : TEXT("null")));
}

FGNPhysicsAssetResult UGNPhysicsAssetLibrary::EnsureConstraintForBone(
	UPhysicsAsset* PhysicsAsset, FName BoneName, FName ParentBoneName)
{
	return GNPhysicsAssetShipping::Refuse(TEXT("EnsureConstraintForBone"),
		*FString::Printf(TEXT("bone=%s parent=%s, asset=%s"),
			*BoneName.ToString(), *ParentBoneName.ToString(),
			PhysicsAsset ? *PhysicsAsset->GetPathName() : TEXT("null")));
}

#endif // WITH_EDITOR
