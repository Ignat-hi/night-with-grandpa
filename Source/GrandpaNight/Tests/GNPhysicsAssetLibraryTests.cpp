// GNPhysicsAssetLibraryTests.cpp -- authored 2026-12-08 (lane W17-PhysLib).
//
// Headless coverage for UGNPhysicsAssetLibrary, run from the editor-automation suite
// (`_staging\run_suite.ps1`, filter `GrandpaNight+NightWithGrandpa`).
//
// WHAT THESE TESTS DO AND DO NOT PROVE
// ====================================
// Every test builds a SYNTHETIC UPhysicsAsset in the transient package and drives the real
// library against it: the write path (AggGeom replacement, CollisionEnabled, CollisionTraceFlag,
// body creation, joint creation, read-back) is genuinely executed, not stubbed. What no headless
// test can prove is that `SkeletalMeshEditorSubsystem.create_physics_asset` on the REAL
// GN_Grandpa_v43 mesh produces the 19 bodies / 18 constraints this design assumes -- that needs
// the editor and is the first check `_staging/build/rebuild_physics_v3.py` performs. It is
// marked UNVERIFIED in the lane receipt, not implied by a green suite.
//
// The frame tests use a hand-built FReferenceSkeleton through FReferenceSkeletonModifier, which
// is the same path the engine itself uses (ReferenceSkeleton.cpp:10-18: the modifier's destructor
// calls RebuildRefSkeleton, and FindBoneIndex reads the FINAL map -- FReferenceSkeleton::Add on
// its own only touches the RAW arrays, ReferenceSkeleton.h:202-221 vs :315-328).
//
// Naming: GrandpaNight.PhysicsAsset.* -- selected by the suite filter above.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR

#include "GNPhysicsAssetLibrary.h"

#include "Animation/Skeleton.h"
#include "Engine/SkeletalMesh.h"
#include "PhysicsEngine/AggregateGeom.h"
#include "PhysicsEngine/BodySetup.h"
#include "PhysicsEngine/ConstraintInstance.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/PhysicsConstraintTemplate.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "PhysicsEngine/SphylElem.h"
#include "ReferenceSkeleton.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

namespace GNPhysicsAssetTest
{
	// -------------------------------------------------------------------
	// fixtures -- a synthetic asset, because the real one needs the editor
	// -------------------------------------------------------------------
	static UPhysicsAsset* MakeAsset()
	{
		return NewObject<UPhysicsAsset>(GetTransientPackage(), NAME_None, RF_Transient);
	}

	/** Add a body. Radius > 0 creates ONE generated-style sphyl; Radius == 0 leaves the body
	 *  shapeless, which is the state CreateBodyInternal produces. */
	static USkeletalBodySetup* AddBody(UPhysicsAsset* Asset, FName BoneName,
		float Radius = 0.0f, float Length = 0.0f,
		const FVector& Center = FVector(0.0, 0.0, 10.0),
		const FRotator& Rotation = FRotator::ZeroRotator)
	{
		USkeletalBodySetup* Body = NewObject<USkeletalBodySetup>(Asset, NAME_None, RF_Transient);
		Body->BoneName = BoneName;
		Body->CollisionTraceFlag = CTF_UseSimpleAsComplex;
		Body->PhysicsType = PhysType_Default;
		Body->DefaultInstance.SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics, /*bUpdatePhysicsFilterData=*/false);
		if (Radius > 0.0f)
		{
			FKSphylElem Elem;
			Elem.SetName(BoneName);
			Elem.Center = Center;
			Elem.Rotation = Rotation;
			Elem.Radius = Radius;
			Elem.Length = Length;
			Body->AggGeom.SphylElems.Add(Elem);
		}
		Asset->SkeletalBodySetups.Add(Body);
		Asset->UpdateBodySetupIndexMap();
		return Body;
	}

	static USkeletalBodySetup* FindBody(UPhysicsAsset* Asset, FName BoneName)
	{
		const int32 Index = Asset->FindBodyIndex(BoneName);
		return Asset->SkeletalBodySetups.IsValidIndex(Index) ? Asset->SkeletalBodySetups[Index].Get() : nullptr;
	}

	static FGNPhysicsBoneSpec CapsuleRow(FName BoneName, float Radius, float Length,
		bool bRequired = true, bool bCreateIfMissing = false, FName ParentBoneName = NAME_None)
	{
		FGNPhysicsBoneSpec Spec;
		Spec.BoneName = BoneName;
		Spec.Role = EGNPhysicsBodyRole::Capsule;
		Spec.RadiusCm = Radius;
		Spec.LengthCm = Length;
		Spec.bRequired = bRequired;
		Spec.bCreateIfMissing = bCreateIfMissing;
		Spec.ParentBoneName = ParentBoneName;
		return Spec;
	}

	static FGNPhysicsBoneSpec NoCollisionRow(FName BoneName, bool bRequired = true)
	{
		FGNPhysicsBoneSpec Spec;
		Spec.BoneName = BoneName;
		Spec.Role = EGNPhysicsBodyRole::NoCollision;
		Spec.bRequired = bRequired;
		return Spec;
	}

	/** pelvis -> neck -> head, each child 12 cm along local +Z. Returns the mesh and assigns it
	 *  as the asset's preview mesh (SetPreviewMesh only dialogs on a MISSING bone, so every body
	 *  bone the asset holds at this point must exist in this skeleton). */
	static USkeletalMesh* MakePreviewMeshWithChain(UPhysicsAsset* Asset)
	{
		USkeleton* Skeleton = NewObject<USkeleton>(GetTransientPackage(), NAME_None, RF_Transient);
		{
			FReferenceSkeletonModifier Modifier(Skeleton);
			FMeshBoneInfo Pelvis;
			Pelvis.Name = FName(TEXT("pelvis"));
			Pelvis.ParentIndex = INDEX_NONE;
			Modifier.Add(Pelvis, FTransform::Identity);
			FMeshBoneInfo Neck;
			Neck.Name = FName(TEXT("neck"));
			Neck.ParentIndex = 0;
			Modifier.Add(Neck, FTransform(FVector(0.0, 0.0, 12.0)));
			FMeshBoneInfo Head;
			Head.Name = FName(TEXT("head"));
			Head.ParentIndex = 1;
			Modifier.Add(Head, FTransform(FVector(0.0, 0.0, 12.0)));
		}

		USkeletalMesh* Mesh = NewObject<USkeletalMesh>(GetTransientPackage(), NAME_None, RF_Transient);
		Mesh->SetRefSkeleton(Skeleton->GetReferenceSkeleton());
		Asset->SetPreviewMesh(Mesh, /*bMarkAsDirty=*/false);
		return Mesh;
	}

	/**
	 * The Apply verbs log every refusal at Error on purpose (`GNPhysicsAssetLibrary.cpp:612-615`):
	 * a row the design required and did not get is a defect, and the line that proves it must not
	 * be filterable. UE automation fails a test on undeclared Error output -- and it also fails a
	 * test whose DECLARED message never arrives -- so declaring the line is strictly stronger
	 * than suppressing it: the test then proves the refusal was announced, exactly once, at
	 * Error. Same mechanism and reasoning as `GameplayParkTests.cpp:1714-1731`.
	 *
	 * Every test below that deliberately drives a refusal calls this once. Each such test makes
	 * exactly one failing Apply call, which emits exactly one `APPLY failures:` line.
	 */
	static void ExpectOneApplyRefusal(FAutomationTestBase& Test)
	{
		Test.AddExpectedErrorPlain(TEXT("APPLY failures"), EAutomationExpectedErrorFlags::Contains, 1);
	}
}

// ===========================================================================
// guards
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetRefusesNullOrEmpty,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.RefusesNullOrEmpty",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetRefusesNullOrEmpty::RunTest(const FString& Parameters)
{
	const FGNPhysicsAssetResult NullAsset =
		UGNPhysicsAssetLibrary::ApplyBodyTable(nullptr, TArray<FGNPhysicsBoneSpec>());
	TestFalse(TEXT("a null asset is refused"), NullAsset.bPassed);
	TestTrue(TEXT("the failure names the null asset"), NullAsset.Failures.Contains(TEXT("null_physics_asset")));

	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	const FGNPhysicsAssetResult EmptyTable =
		UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, TArray<FGNPhysicsBoneSpec>());
	TestFalse(TEXT("an empty table is refused"), EmptyTable.bPassed);
	TestTrue(TEXT("the failure names the empty table"), EmptyTable.Failures.Contains(TEXT("empty_table")));

	const FGNPhysicsAssetResult NullCensus = UGNPhysicsAssetLibrary::CensusBodySet(nullptr);
	TestFalse(TEXT("a null asset census is refused"), NullCensus.bPassed);
	TestTrue(TEXT("the census failure names the null asset"), NullCensus.Failures.Contains(TEXT("null_physics_asset")));

	FGNPhysicsBoneSpec Nameless = GNPhysicsAssetTest::CapsuleRow(NAME_None, 1.0f, 1.0f);
	TArray<FGNPhysicsBoneSpec> NamelessTable;
	NamelessTable.Add(Nameless);
	const FGNPhysicsAssetResult NamelessResult = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, NamelessTable);
	TestFalse(TEXT("a row without a bone name is refused"), NamelessResult.bPassed);
	TestTrue(TEXT("the failure names the empty bone"),
		NamelessResult.Failures.Contains(TEXT("empty_bone_name_in_table")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetRefusesDuplicateRows,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.RefusesDuplicateRows",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetRefusesDuplicateRows::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));

	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestFalse(TEXT("duplicate rows are refused"), Result.bPassed);
	TestTrue(TEXT("the failure names the duplicated bone"),
		Result.Failures.Contains(TEXT("duplicate_table_row:pelvis")));
	return true;
}

// ===========================================================================
// the core write: shape capsules, empty NoCollision bodies, read back
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetShapesAndEmpties,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.ShapesAndEmpties",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetShapesAndEmpties::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f,
		FVector(1.0, 2.0, 3.0), FRotator(5.0, 0.0, 0.0));
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("foot_l")), 4.0f, 8.0f);

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	Table.Add(GNPhysicsAssetTest::NoCollisionRow(FName(TEXT("foot_l"))));

	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestTrue(TEXT("the table applies cleanly"), Result.bPassed);
	TestEqual(TEXT("body count"), Result.BodyCount, 2);
	TestEqual(TEXT("constraint count is untouched"), Result.ConstraintCount, 0);
	TestEqual(TEXT("one capsule was shaped"), Result.ShapedCount, 1);
	TestEqual(TEXT("one body was emptied"), Result.EmptiedCount, 1);

	USkeletalBodySetup* Pelvis = GNPhysicsAssetTest::FindBody(Asset, FName(TEXT("pelvis")));
	TestNotNull(TEXT("the pelvis body exists"), Pelvis);
	if (Pelvis)
	{
		TestEqual(TEXT("the pelvis holds exactly one element"), Pelvis->AggGeom.GetElementCount(), 1);
		TestEqual(TEXT("the pelvis holds exactly one sphyl"), Pelvis->AggGeom.SphylElems.Num(), 1);
		if (Pelvis->AggGeom.SphylElems.Num() == 1)
		{
			TestEqual(TEXT("radius is the authored one"), Pelvis->AggGeom.SphylElems[0].Radius, 9.0f);
			TestEqual(TEXT("length is the authored one"), Pelvis->AggGeom.SphylElems[0].Length, 30.0f);
			TestTrue(TEXT("centre is the generator's, preserved"),
				Pelvis->AggGeom.SphylElems[0].Center == FVector(1.0, 2.0, 3.0));
			TestTrue(TEXT("rotation is the generator's, preserved"),
				Pelvis->AggGeom.SphylElems[0].Rotation == FRotator(5.0, 0.0, 0.0));
		}
		TestTrue(TEXT("a capsule body is collision-enabled"),
			Pelvis->DefaultInstance.GetCollisionEnabled(/*bCheckOwner=*/false) == ECollisionEnabled::QueryAndPhysics);
		TestTrue(TEXT("trace flag is UseSimpleAsComplex"),
			Pelvis->CollisionTraceFlag == CTF_UseSimpleAsComplex);
	}

	USkeletalBodySetup* Foot = GNPhysicsAssetTest::FindBody(Asset, FName(TEXT("foot_l")));
	TestNotNull(TEXT("the foot body exists"), Foot);
	if (Foot)
	{
		TestEqual(TEXT("the foot keeps no geometry"), Foot->AggGeom.GetElementCount(), 0);
		TestTrue(TEXT("the foot is NoCollision"),
			Foot->DefaultInstance.GetCollisionEnabled(/*bCheckOwner=*/false) == ECollisionEnabled::NoCollision);
	}

	// The per-bone report must carry the MEASURED values, not the request's.
	const FGNPhysicsBoneReport* PelvisReport = Result.Bones.FindByPredicate(
		[](const FGNPhysicsBoneReport& Bone) { return Bone.BoneName == FName(TEXT("pelvis")); });
	TestNotNull(TEXT("the pelvis has a report row"), PelvisReport);
	if (PelvisReport)
	{
		TestEqual(TEXT("report radius is the read-back one"), PelvisReport->RadiusCm, 9.0f);
		TestEqual(TEXT("report length is the read-back one"), PelvisReport->LengthCm, 30.0f);
		TestEqual(TEXT("report element count is the read-back one"), PelvisReport->ElementCount, 1);
		TestTrue(TEXT("report says the frame was preserved"),
			PelvisReport->Notes.Contains(TEXT("frame_preserved_from_generator")));
		TestEqual(TEXT("report names the collision mode it read"),
			PelvisReport->CollisionEnabled, FString(TEXT("QueryAndPhysics")));
		TestTrue(TEXT("the report row has no failure"), PelvisReport->Failures.IsEmpty());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetMissingRequiredBody,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.MissingRequiredBodyFails",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetMissingRequiredBody::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));

	GNPhysicsAssetTest::ExpectOneApplyRefusal(*this);
	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestFalse(TEXT("a missing required body fails the run"), Result.bPassed);
	TestEqual(TEXT("the missing count is one"), Result.MissingRequiredCount, 1);
	TestTrue(TEXT("the failure names the bone"),
		Result.Failures.Contains(TEXT("missing_required_body:pelvis")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetAbsentOptionalBody,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.AbsentOptionalBodyIsNotAFailure",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetAbsentOptionalBody::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("neck")), 3.0f, 12.0f, /*bRequired=*/false));

	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestTrue(TEXT("an absent optional body does not fail the run"), Result.bPassed);
	TestEqual(TEXT("nothing is counted missing"), Result.MissingRequiredCount, 0);
	TestEqual(TEXT("both rows are reported"), Result.Bones.Num(), 2);

	const FGNPhysicsBoneReport* NeckReport = Result.Bones.FindByPredicate(
		[](const FGNPhysicsBoneReport& Bone) { return Bone.BoneName == FName(TEXT("neck")); });
	TestNotNull(TEXT("the neck row is reported"), NeckReport);
	if (NeckReport)
	{
		TestFalse(TEXT("no body was created"), NeckReport->bCreated);
		TestTrue(TEXT("the note says the absence is optional"),
			NeckReport->Notes.Contains(TEXT("absent_optional")));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetUnexpectedBody,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.UnexpectedBodyFails",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetUnexpectedBody::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("jaw")), 2.0f, 4.0f);

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));

	GNPhysicsAssetTest::ExpectOneApplyRefusal(*this);
	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestFalse(TEXT("a body the table does not name fails the run"), Result.bPassed);
	TestTrue(TEXT("the failure names the unexpected body"),
		Result.Failures.Contains(TEXT("unexpected_body:jaw")));
	TestEqual(TEXT("one row per table bone plus the sweep row"), Result.Bones.Num(), 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetAbsentNoCollisionBody,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.AbsentNoCollisionBodyIsSkipped",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetAbsentNoCollisionBody::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);

	// root/jaw/fingers are never generated by the engine at MinBoneSize=20 -- the design lists
	// them as NoCollision so a generator change that DOES produce them empties rather than
	// leaves an accidental collider. Today that means "skip, do not fabricate a body".
	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	Table.Add(GNPhysicsAssetTest::NoCollisionRow(FName(TEXT("root"))));

	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestTrue(TEXT("an absent NoCollision bone is not a failure"), Result.bPassed);
	TestEqual(TEXT("no body was fabricated for it"), Result.BodyCount, 1);
	TestEqual(TEXT("nothing was emptied"), Result.EmptiedCount, 0);

	const FGNPhysicsBoneReport* RootReport = Result.Bones.FindByPredicate(
		[](const FGNPhysicsBoneReport& Bone) { return Bone.BoneName == FName(TEXT("root")); });
	TestNotNull(TEXT("the root row is reported"), RootReport);
	if (RootReport)
	{
		TestTrue(TEXT("the note says the absence is the expected state"),
			RootReport->Notes.Contains(TEXT("absent_no_collision_expected")));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetRefusesUnknownComposition,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.RefusesUnknownGeometryComposition",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetRefusesUnknownComposition::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	USkeletalBodySetup* Pelvis = GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);
	// A second element makes the composition unreadable as "one generated capsule".
	FKSphylElem Second;
	Second.Radius = 2.0f;
	Second.Length = 2.0f;
	Pelvis->AggGeom.SphylElems.Add(Second);

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));

	GNPhysicsAssetTest::ExpectOneApplyRefusal(*this);
	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestFalse(TEXT("an unknown composition is refused, not guessed"), Result.bPassed);
	TestTrue(TEXT("the failure says why"),
		Result.Failures.Contains(TEXT("no_single_generated_sphyl")));
	TestEqual(TEXT("the two elements were not deleted"), Pelvis->AggGeom.GetElementCount(), 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetApplyTwiceIdempotent,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.ApplyTwiceIsIdempotent",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetApplyTwiceIdempotent::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f,
		FVector(0.0, 0.0, 11.0), FRotator::ZeroRotator);
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("foot_l")), 4.0f, 8.0f);

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	Table.Add(GNPhysicsAssetTest::NoCollisionRow(FName(TEXT("foot_l"))));

	const FGNPhysicsAssetResult First = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	const FGNPhysicsAssetResult Second = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestTrue(TEXT("the first pass passes"), First.bPassed);
	TestTrue(TEXT("the second pass passes"), Second.bPassed);
	TestEqual(TEXT("the body count did not grow"), Second.BodyCount, 2);
	TestEqual(TEXT("the constraint count did not grow"), Second.ConstraintCount, 0);

	USkeletalBodySetup* Pelvis = GNPhysicsAssetTest::FindBody(Asset, FName(TEXT("pelvis")));
	TestNotNull(TEXT("the pelvis body still exists"), Pelvis);
	if (Pelvis && Pelvis->AggGeom.SphylElems.Num() == 1)
	{
		TestEqual(TEXT("the radius is still the authored one"), Pelvis->AggGeom.SphylElems[0].Radius, 9.0f);
		TestEqual(TEXT("the length is still the authored one"), Pelvis->AggGeom.SphylElems[0].Length, 30.0f);
		TestTrue(TEXT("the centre survived both passes"),
			Pelvis->AggGeom.SphylElems[0].Center == FVector(0.0, 0.0, 11.0));
	}
	else
	{
		AddError(TEXT("the pelvis did not keep exactly one sphyl across two applications"));
	}
	return true;
}

// ===========================================================================
// read path
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetCensusReadsBack,
	"GrandpaNight.PhysicsAsset.CensusBodySet.ReadsBackEveryBody",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetCensusReadsBack::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 8.5f, 22.0f);
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("foot_l"))); // shapeless on purpose

	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::CensusBodySet(Asset);
	TestTrue(TEXT("the census passes"), Result.bPassed);
	TestEqual(TEXT("both bodies are reported"), Result.Bones.Num(), 2);
	TestEqual(TEXT("the body count is measured"), Result.BodyCount, 2);

	const FGNPhysicsBoneReport* Pelvis = Result.Bones.FindByPredicate(
		[](const FGNPhysicsBoneReport& Bone) { return Bone.BoneName == FName(TEXT("pelvis")); });
	TestNotNull(TEXT("the pelvis is reported"), Pelvis);
	if (Pelvis)
	{
		TestEqual(TEXT("the radius is measured"), Pelvis->RadiusCm, 8.5f);
		TestEqual(TEXT("the length is measured"), Pelvis->LengthCm, 22.0f);
		TestEqual(TEXT("the element count is measured"), Pelvis->ElementCount, 1);
		TestTrue(TEXT("the shape summary names a sphyl"), Pelvis->ShapeSummary.Contains(TEXT("sphyl=1")));
	}

	const FGNPhysicsBoneReport* Foot = Result.Bones.FindByPredicate(
		[](const FGNPhysicsBoneReport& Bone) { return Bone.BoneName == FName(TEXT("foot_l")); });
	TestNotNull(TEXT("the shapeless foot is reported"), Foot);
	if (Foot)
	{
		TestEqual(TEXT("a shapeless body reports zero elements"), Foot->ElementCount, 0);
		TestTrue(TEXT("a shapeless body reports the NoCollision role"),
			Foot->Role == EGNPhysicsBodyRole::NoCollision);
	}
	return true;
}

// ===========================================================================
// Plan B: creation
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetCreatesBodyWithSkeletonFrame,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.CreatesBodyAndJointWithSkeletonFrame",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetCreatesBodyWithSkeletonFrame::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);
	GNPhysicsAssetTest::MakePreviewMeshWithChain(Asset);

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("neck")), 3.0f, 14.0f,
		/*bRequired=*/true, /*bCreateIfMissing=*/true, FName(TEXT("pelvis"))));

	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestTrue(TEXT("the create row applies cleanly"), Result.bPassed);
	TestEqual(TEXT("one body was created"), Result.CreatedCount, 1);
	TestEqual(TEXT("the body count grew by one"), Result.BodyCount, 2);
	TestEqual(TEXT("one joint was created"), Result.ConstraintCount, 1);

	USkeletalBodySetup* Neck = GNPhysicsAssetTest::FindBody(Asset, FName(TEXT("neck")));
	TestNotNull(TEXT("the neck body exists"), Neck);
	if (Neck && Neck->AggGeom.SphylElems.Num() == 1)
	{
		TestEqual(TEXT("the neck radius is the authored one"), Neck->AggGeom.SphylElems[0].Radius, 3.0f);
		TestEqual(TEXT("the neck length is the authored one"), Neck->AggGeom.SphylElems[0].Length, 14.0f);
		// The head bone sits 12 cm along neck-local +Z, so the synthesised frame is the segment
		// midpoint with an identity rotation -- measured from the skeleton, not from a constant.
		TestTrue(TEXT("the capsule centre is the bone-segment midpoint"),
			Neck->AggGeom.SphylElems[0].Center == FVector(0.0, 0.0, 6.0));
		TestTrue(TEXT("the capsule axis maps onto the bone segment"),
			Neck->AggGeom.SphylElems[0].Rotation.Equals(FRotator::ZeroRotator, 0.01f));
	}
	else
	{
		AddError(TEXT("the created neck body was not shaped with exactly one sphyl"));
	}

	const FGNPhysicsBoneReport* NeckRow = Result.Bones.FindByPredicate(
		[](const FGNPhysicsBoneReport& Bone) { return Bone.BoneName == FName(TEXT("neck")); });
	TestNotNull(TEXT("the neck has a report row"), NeckRow);
	if (NeckRow)
	{
		TestTrue(TEXT("the report says the body was created"), NeckRow->bCreated);
		TestTrue(TEXT("the report names the frame source"),
			NeckRow->Notes.Contains(TEXT("frame_from_reference_skeleton")));
	}

	const int32 JointIndex = Asset->FindConstraintIndex(FName(TEXT("neck")));
	TestTrue(TEXT("the joint is findable by the child bone name"), JointIndex != INDEX_NONE);
	if (Asset->ConstraintSetup.IsValidIndex(JointIndex))
	{
		const FConstraintInstance& Joint = Asset->ConstraintSetup[JointIndex]->DefaultInstance;
		TestEqual(TEXT("the joint is named after the child"), Joint.JointName, FName(TEXT("neck")));
		TestEqual(TEXT("the child bone is the created one"), Joint.ConstraintBone1, FName(TEXT("neck")));
		TestEqual(TEXT("the parent bone is the requested one"), Joint.ConstraintBone2, FName(TEXT("pelvis")));
		TestTrue(TEXT("swing1 is limited"), Joint.GetAngularSwing1Motion() == ACM_Limited);
		TestTrue(TEXT("swing2 is limited"), Joint.GetAngularSwing2Motion() == ACM_Limited);
		TestTrue(TEXT("twist is limited"), Joint.GetAngularTwistMotion() == ACM_Limited);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetCreateWithoutPreviewMeshFails,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.CreateWithoutPreviewMeshFailsLoudly",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetCreateWithoutPreviewMeshFails::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);
	// No preview mesh is assigned on purpose: a created body has no geometry and no skeleton
	// frame, and the library must refuse rather than invent one.

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("neck")), 3.0f, 14.0f,
		/*bRequired=*/true, /*bCreateIfMissing=*/true, FName(TEXT("pelvis"))));

	GNPhysicsAssetTest::ExpectOneApplyRefusal(*this);
	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestFalse(TEXT("the run fails rather than guessing a frame"), Result.bPassed);
	TestTrue(TEXT("the failure names the missing preview mesh"),
		Result.Failures.Contains(TEXT("empty_body_and_no_preview_mesh_for_frame")));
	// Creation and the joint happen BEFORE the shape step, so the failure is loud but the
	// asset is mutated -- the caller must not save on a failed result.
	TestEqual(TEXT("the body was still created"), Result.CreatedCount, 1);
	TestEqual(TEXT("the joint was still created"), Result.ConstraintCount, 1);
	TestEqual(TEXT("the body count reflects the creation"), Result.BodyCount, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetCreateWithoutParentRefused,
	"GrandpaNight.PhysicsAsset.ApplyBodyTable.CreateWithoutParentIsRefused",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetCreateWithoutParentRefused::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);
	GNPhysicsAssetTest::MakePreviewMeshWithChain(Asset);

	TArray<FGNPhysicsBoneSpec> Table;
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	Table.Add(GNPhysicsAssetTest::CapsuleRow(FName(TEXT("neck")), 3.0f, 14.0f,
		/*bRequired=*/true, /*bCreateIfMissing=*/true, /*ParentBoneName=*/NAME_None));

	GNPhysicsAssetTest::ExpectOneApplyRefusal(*this);
	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyBodyTable(Asset, Table);
	TestFalse(TEXT("creation without a parent is refused"), Result.bPassed);
	TestTrue(TEXT("the failure names the reason"),
		Result.Failures.Contains(TEXT("create_without_parent:neck")));
	TestEqual(TEXT("no body was created"), Result.BodyCount, 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetEnsureBodyDedupes,
	"GrandpaNight.PhysicsAsset.EnsureBodyForBone.Dedupes",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetEnsureBodyDedupes::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);

	const FGNPhysicsAssetResult First =
		UGNPhysicsAssetLibrary::EnsureBodyForBone(Asset, FName(TEXT("neck")));
	TestTrue(TEXT("the first call passes"), First.bPassed);
	TestEqual(TEXT("the first call creates the body"), First.CreatedCount, 1);
	TestEqual(TEXT("the body count grew to two"), First.BodyCount, 2);
	TestTrue(TEXT("the report says no joint was created"),
		First.Bones.Num() == 1 && First.Bones[0].Notes.Contains(TEXT("no_joint_created")));

	const FGNPhysicsAssetResult Second =
		UGNPhysicsAssetLibrary::EnsureBodyForBone(Asset, FName(TEXT("neck")));
	TestTrue(TEXT("the second call passes"), Second.bPassed);
	TestEqual(TEXT("the second call creates nothing"), Second.CreatedCount, 0);
	TestEqual(TEXT("the body count did not grow"), Second.BodyCount, 2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetEnsureConstraintRejectsOtherParent,
	"GrandpaNight.PhysicsAsset.EnsureConstraintForBone.RejectsADifferentParent",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetEnsureConstraintRejectsOtherParent::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("spine_01")), 5.0f, 18.0f);
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("neck")), 3.0f, 12.0f);

	const FGNPhysicsAssetResult First = UGNPhysicsAssetLibrary::EnsureConstraintForBone(
		Asset, FName(TEXT("neck")), FName(TEXT("pelvis")));
	TestTrue(TEXT("the first joint passes"), First.bPassed);
	TestEqual(TEXT("one joint exists"), First.ConstraintCount, 1);

	const FGNPhysicsAssetResult Conflict = UGNPhysicsAssetLibrary::EnsureConstraintForBone(
		Asset, FName(TEXT("neck")), FName(TEXT("spine_01")));
	TestFalse(TEXT("a same-named joint with another parent is refused"), Conflict.bPassed);
	TestTrue(TEXT("the failure says which parent is already jointed"),
		Conflict.Failures.Contains(TEXT("joint_exists_with_other_parent(pelvis)")));
	TestEqual(TEXT("the joint count did not grow"), Conflict.ConstraintCount, 1);

	const FGNPhysicsAssetResult Repeat = UGNPhysicsAssetLibrary::EnsureConstraintForBone(
		Asset, FName(TEXT("neck")), FName(TEXT("pelvis")));
	TestTrue(TEXT("repeating the same joint passes"), Repeat.bPassed);
	TestEqual(TEXT("repeating the same joint adds nothing"), Repeat.ConstraintCount, 1);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetEnsureConstraintNeedsBodies,
	"GrandpaNight.PhysicsAsset.EnsureConstraintForBone.RequiresBothBodies",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetEnsureConstraintNeedsBodies::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);

	const FGNPhysicsAssetResult MissingChild = UGNPhysicsAssetLibrary::EnsureConstraintForBone(
		Asset, FName(TEXT("neck")), FName(TEXT("pelvis")));
	TestFalse(TEXT("a missing child body is refused"), MissingChild.bPassed);
	TestTrue(TEXT("the failure names the child"),
		MissingChild.Failures.Contains(TEXT("child_body_missing:neck")));

	const FGNPhysicsAssetResult MissingParent = UGNPhysicsAssetLibrary::EnsureConstraintForBone(
		Asset, FName(TEXT("pelvis")), FName(TEXT("root")));
	TestFalse(TEXT("a missing parent body is refused"), MissingParent.bPassed);
	TestTrue(TEXT("the failure names the parent"),
		MissingParent.Failures.Contains(TEXT("parent_body_missing:root")));

	const FGNPhysicsAssetResult SameBone = UGNPhysicsAssetLibrary::EnsureConstraintForBone(
		Asset, FName(TEXT("pelvis")), FName(TEXT("pelvis")));
	TestFalse(TEXT("a self-joint is refused"), SameBone.bPassed);
	TestTrue(TEXT("the failure names the self-pair"),
		SameBone.Failures.Contains(TEXT("child_equals_parent")));

	TestEqual(TEXT("no joint was created by any refused call"), Asset->ConstraintSetup.Num(), 0);
	return true;
}

// ===========================================================================
// ApplyOneBody -- the marshalling fallback
// ===========================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicsAssetApplyOneBodyLeavesOthers,
	"GrandpaNight.PhysicsAsset.ApplyOneBody.LeavesOtherBodiesUntouched",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicsAssetApplyOneBodyLeavesOthers::RunTest(const FString& Parameters)
{
	UPhysicsAsset* Asset = GNPhysicsAssetTest::MakeAsset();
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("pelvis")), 5.0f, 20.0f);
	GNPhysicsAssetTest::AddBody(Asset, FName(TEXT("jaw")), 2.0f, 4.0f);

	const FGNPhysicsAssetResult Result = UGNPhysicsAssetLibrary::ApplyOneBody(
		Asset, GNPhysicsAssetTest::CapsuleRow(FName(TEXT("pelvis")), 9.0f, 30.0f));
	TestTrue(TEXT("one row applies without the rest of the table"), Result.bPassed);
	TestEqual(TEXT("only the applied row is reported"), Result.Bones.Num(), 1);
	TestTrue(TEXT("the untouched body is counted, not failed"),
		Result.Summary.Contains(TEXT("untouched=1")));

	USkeletalBodySetup* Jaw = GNPhysicsAssetTest::FindBody(Asset, FName(TEXT("jaw")));
	TestNotNull(TEXT("the jaw body survives"), Jaw);
	if (Jaw)
	{
		TestEqual(TEXT("the jaw keeps its geometry untouched"), Jaw->AggGeom.SphylElems.Num(), 1);
		TestEqual(TEXT("the jaw keeps its original radius"), Jaw->AggGeom.SphylElems[0].Radius, 2.0f);
	}
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR
