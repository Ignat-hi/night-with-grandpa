// GNPhysicalMaterialTests.cpp -- authored 2026-10-06, lane W11-1.
//
// ✅ STATUS, MEASURED 2026-12-06: the file COMPILES and all five tests PASS. Receipt
//   _staging/testrun_w99_nullrhi.log, one `Test Completed. Result={Success}` per test:
//   :4230 AuthoredOrdinalsMatchTheCommittedTable, :4239 CensusDistinguishesTwoMeshes,
//   :4246 MaterialInstanceNeedsTheOverrideFlag, :4259 MoreThanOneSurfaceIsResolvable,
//   :4271 SharedMaterialIsRefused.
//
//   The banner that used to sit here said "SYNTAX-REVIEWED ONLY AND WAS NOT COMPILED …
//   Nothing below has a green receipt", that the project had ZERO UPhysicalMaterial assets,
//   and that Test 3 "CANNOT pass today". All three are superseded by the tree: four assets
//   exist under Content/GrandpaNight/PhysicalMaterials/ (PM_GN_Default, PM_GN_WetConcrete,
//   PM_GN_Gravel, PM_GN_MetalGrate), the production path is
//   GNPhysicalMaterialAuthor.cpp:242 (ApplyPhysMaterialToInterface), and every floor mesh
//   censuses as ordinal 1.
//
// WHAT THIS FILE IS FOR
//   The footstep surface bus is real (EGNSurface: WetConcrete / Gravel / MetalGrate,
//   GNAudioDirector.h:241-249) and was completely UNDISCRIMINATING before those assets
//   existed: DetermineSurfaceType(nullptr) falls back to GEngineDefaultPhysMaterial, and
//   EPhysicalSurface's slot 0 IS SurfaceType_Default, so every step resolved to WetConcrete.
//   The committed table SurfaceTypeToFootstepSurface (GNAudioDirector.cpp:1484-1507) handles
//   1/2/3 and this lane may not edit it -- what was missing was the ASSETS and their
//   assignment.
//
// THE SHAPE OF THE FIX AND OF THESE TESTS
//   Authoring an asset is not an assertion a field-count can see, so the tests here read the
//   same thing the physics scene reads: FBodyInstance::GetComplexPhysicalMaterials
//   (BodyInstance.h:940, implemented BodyInstance.cpp:3332-3347) via a transient
//   UStaticMeshComponent, then UPhysicalMaterial::DetermineSurfaceType, then
//   UGNAudioDirector::SurfaceTypeToFootstepSurface. Every decision point is the engine's.
//
// ⛔ THESE ARE EDITION TESTS: they assert over ON-DISK assets, not over a fixture.
//   They went red while the assets were missing and they go red again if somebody re-saves a
//   floor mesh with its slot reset, or renumbers a surface asset. That is the regression worth
//   guarding, and it is why they are not unit tests over transient objects.
//   See AGENTS.md section 3 trap 8: read the comment above an assertion before changing code
//   to satisfy it.
//
// ⛔ WHY A TEST CANNOT PASS BY ACCIDENT HERE. The dangerous failure is a test that reports
//   "surface discrimination works" while measuring nothing -- e.g. a census that returns
//   "slots=0, distinct=0" and is compared with `>= 1`, which a mesh that failed to load would
//   satisfy. Test 3 therefore goes through RequireLoaded, which turns an unloaded mesh into an
//   ERROR rather than a zero, and Test 4 is the positive control that proves the instrument
//   can report a DIFFERENCE at all: mesh A is authored (WetConcrete) and mesh B is the
//   unassigned control (Default). Two AUTHORED surfaces on two meshes remain UNCOVERED --
//   Gravel and MetalGrate have no mesh (see the Targets comment above) -- and that limit is
//   written down rather than left to look covered.
//
// RUN
//   UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject -nullrhi -unattended -nopause \
//       -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
//
// ⛔ The `+` IS LOAD-BEARING AND THE QUOTING IS TOO. RunTests is a PREFIX filter, so
//   `Automation RunTests NightWithGrandpa` silently skips every GrandpaNight.* test and still
//   exits 0 (AGENTS.md section 3 trap 5). Passing the filter unquoted makes PowerShell split
//   it and Unreal runs a truncated command that matches nothing and hangs for an hour
//   (trap 5b). Use _staging\run_suite.ps1 -Tag <name>; never hand-roll this.

// ⛔ THIS GUARD IS MANDATORY AND ITS ABSENCE IS A BUILD BREAK, NOT A STYLE PREFERENCE.
//   Every sibling test file carries it (measured 2026-12-07: GNAudioDirectorTests.cpp:14,
//   GNChaseTests.cpp:232, GNClothAssetTests.cpp:124) and the reason is written out at
//   GNAudioDirectorTests.cpp:1-13:
//   without it this file is compiled into a SHIPPING binary, where
//   IMPLEMENT_SIMPLE_AUTOMATION_TEST does not exist, it ships test code to players, and the
//   first Shipping attempt died with `error C2039: 'GetCategoryName': is not a member of
//   'FNoLoggingCategory'`. A file that otherwise looks like the others and is missing the one
//   line they all have costs a build cycle, so it goes in here where a reader meets it before
//   the explanatory header rather than buried under it.
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"

#include "Engine/StaticMesh.h"
#include "GNPhysicalMaterialAuthor.h"
#include "GNAudioDirector.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstance.h"
// UMaterialInstance is abstract; UMaterialInstanceConstant is the concrete fixture this file uses.
#include "Materials/MaterialInstanceConstant.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "UObject/Package.h" // complete UPackage for NewObject<T>(GetTransientPackage())
#include "UObject/UObjectGlobals.h"

namespace GNPhysMatTestPrivate
{
	/**
	 * The meshes the surface assignment targets, with the surface each one is supposed to be.
	 *
	 * ⛔ SM_IndCatwalk IS NOT IN THIS TABLE AND THAT IS NOT AN OMISSION. The brief's fourth
	 * surface, the metal grate, has no mesh: gen_factory_props.py:996 declares it as
	 * `G("SM_IndCatwalk")` and :1505/:1508 put it in an .obj export batch, and that batch was
	 * never imported. A full enumeration of Content (643 .uasset) returns ZERO files matching
	 * Catwalk. Importing it is an art task; substituting a different mesh is a DESIGN decision
	 * and this lane does not make one. The grate ordinal (3) is therefore AUTHORED but
	 * UNASSIGNED, which is a fact worth stating rather than a gap worth papering over.
	 */
	struct FTarget
	{
		const TCHAR* MeshPath;
		EGNSurfaceSlot ExpectedSlot;
		int32 ExpectedOrdinal;
	};

	// Existence is a MEASUREMENT on this lane, not an assumption. Read off disk 2026-10-06:
	//   Art\Park\SM_Ground_Park_Geo.uasset        188 317 B
	//   Art\Factory\SM_FactoryFloor_v2.uasset     78 696 B
	//   Art\Factory\SM_FactoryFloor.uasset         55 583 B
	//   Art\Tower\SM_Tower_Ground.uasset           78 779 B
	//   Art\Home\SM_Home_Ground.uasset             77 884 B
	// and NOT present: any *Catwalk* mesh, and any park-path mesh. The gravel surface has a
	// MATERIAL on disk (Art\LevelMats\M_Home_Courtyard_Gravel.uasset, 13 124 B, with
	// T_Gravel043_Color/NormalDX/Roughness) but no gravel SURFACE mesh, so Gravel is authored
	// and unassigned too, for the same reason as the grate and with the same rule: no
	// substitute is invented.
	static const FTarget Targets[] =
	{
		{ TEXT("/Game/Art/Park/SM_Ground_Park_Geo"),    EGNSurfaceSlot::WetConcrete, 1 },
		{ TEXT("/Game/Art/Factory/SM_FactoryFloor_v2"), EGNSurfaceSlot::WetConcrete, 1 },
		{ TEXT("/Game/Art/Tower/SM_Tower_Ground"),      EGNSurfaceSlot::WetConcrete, 1 },
		{ TEXT("/Game/Art/Home/SM_Home_Ground"),        EGNSurfaceSlot::WetConcrete, 1 },
	};

	/** The two meshes a DIFFERENT-surface pair is proven on. See Test 4 for why these two. */
	static const TCHAR* DiscriminatingPairA = TEXT("/Game/Art/Park/SM_Ground_Park_Geo");
	static const TCHAR* DiscriminatingPairB = TEXT("/Game/Art/Home/SM_Home_Courtyard");

	/** Every authored physical material asset, as the engine would report its ordinal. */
	static int32 OrdinalOf(const FString& AssetPath)
	{
		const UPhysicalMaterial* PhysMat = LoadObject<UPhysicalMaterial>(nullptr, *AssetPath);
		return PhysMat ? static_cast<int32>(PhysMat->SurfaceType) : INDEX_NONE;
	}

	/** A census that loaded, or a failure naming why it did not. Used so no test compares a zero. */
	static bool RequireLoaded(FAutomationTestBase& Test, const FString& MeshPath, FGNSurfaceCensus& Out)
	{
		Out = UGNPhysicalMaterialAuthorLibrary::CensusMeshSurfaces(MeshPath);
		if (!Out.bLoaded)
		{
Test.AddError(FString::Printf(
				TEXT("census failed to load %s: %s -- an unloaded mesh returns slot_count=0 and ")
				TEXT("distinct_ordinals=0, which would satisfy any '>= 1' check and prove nothing"),
				*MeshPath, *Out.Failures));
			return false;
		}
		return true;
	}
} // namespace GNPhysMatTestPrivate

// =========================================================================
// Test 1 -- the ordinal contract, as integers
// =========================================================================

// ⛔ THE LOAD-BEARING CLAIM, and it is about COMPILE TIME rather than runtime.
//
//   Epic's own PhysicsSettingsDetails.cpp:142-146 records that surface names are PURE ALIASES
//   over an integer: renaming SurfaceType2 to SurfaceType7 silently re-points every asset
//   already assigned ordinal 2, with no warning and no migration. So the only thing standing
//   between a future rename and a project that quietly plays the wrong footsteps is that
//   somebody CHECKED.
//
//   This test is the check, and it is what makes it load-bearing rather than decorative:
//
//     * The three ordinals are read off the three real UPhysicalMaterial ASSETS. Before this
//       lane there are none, so OrdinalOf returns INDEX_NONE for all three and both assertions
//       fail -- the test cannot be green by accident because a default cannot satisfy them.
//     * After the engine lane runs, the values come off disk. If a rename re-points the
//       projects assets, OrdinalOf returns a different integer and BOTH assertions go red with
//       the actual value in the message. That is the failure this test exists to catch.
//
//   The second assertion is the one a reader should not skip: it pins the mapping to the
//   COMMITTED table in GNAudioDirector.cpp:1502-1505, which this lane may not edit. If those
//   arms are ever renumbered, this goes red rather than the audio silently reading a slot
//   nothing writes.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicalMaterialOrdinalsTest,
	"GrandpaNight.PhysicalMaterial.AuthoredOrdinalsMatchTheCommittedTable",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicalMaterialOrdinalsTest::RunTest(const FString& Parameters)
{
	using namespace GNPhysMatTestPrivate;

	const TArray<FGNPhysicalMaterialSpec> Specs = UGNPhysicalMaterialAuthorLibrary::GetPhysicalMaterialSpecs();
	TestEqual(TEXT("exactly three authored surfaces (WetConcrete, Gravel, MetalGrate)"),
		Specs.Num(), 3);

	if (Specs.Num() != 3)
	{
		return false;
	}

	// POSITIVE CONTROL, before the loop: the table itself is non-degenerate and its ordinals
	// are the engine's own integers. Without this a table that had collapsed to three copies
	// of ordinal 0 would still pass the per-entry checks below on a project with no assets.
	const TArray<int32> Ordinals = { 1, 2, 3 };
	for (int32 Index = 0; Index < Specs.Num(); ++Index)
	{
		TestEqual(FString::Printf(TEXT("spec %d surface ordinal"), Index),
			Specs[Index].SurfaceOrdinal, Ordinals[Index]);
		TestNotEqual(FString::Printf(TEXT("spec %d is not the engine's null fallback slot 0"), Index),
			Specs[Index].SurfaceOrdinal, static_cast<int32>(SurfaceType_Default));
		TestTrue(FString::Printf(TEXT("spec %d ordinal is below SurfaceType_Max (63)"), Index),
			Specs[Index].SurfaceOrdinal < static_cast<int32>(SurfaceType_Max));
	}

	// ---- now the assets -----------------------------------------------------------------
	for (const FGNPhysicalMaterialSpec& Spec : Specs)
	{
		const int32 OnDisk = OrdinalOf(Spec.AssetPath);
		TestEqual(FString::Printf(TEXT("%s (%s) carries its authored ordinal %d"),
			*Spec.DisplayName, *Spec.AssetPath, Spec.SurfaceOrdinal),
			OnDisk, Spec.SurfaceOrdinal);

		// The cross-module contract. This is the one line that ties the assets this lane writes
		// to the table this lane may not edit.
		TestEqual(FString::Printf(
			TEXT("committed table maps ordinal %d (%s) to the right EGNSurface"),
			Spec.SurfaceOrdinal, *Spec.DisplayName),
			UGNAudioDirector::SurfaceTypeToFootstepSurface(
				static_cast<EPhysicalSurface>(Spec.SurfaceOrdinal)),
			Spec.Slot == EGNSurfaceSlot::Gravel		? EGNSurface::Gravel :
			Spec.Slot == EGNSurfaceSlot::MetalGrate	? EGNSurface::MetalGrate :
													  EGNSurface::WetConcrete);
	}

	return true;
}

// =========================================================================
// Test 2 -- the shared-material refusal, proven rather than asserted in prose
// =========================================================================

// ⛔ THE DEFECT THIS GUARDS IS A SILENT RE-POINT ACROSS EVERY MESH THAT SHARES A MATERIAL.
//
//   AssignSurfaceToMeshSlots refuses a slot whose material is SHARED, or already carries a
//   different non-default surface. The sharing roster is measured in
//   _staging/build/level_materials_report.txt:
//     :532-541   M_Tower_Metal is the render slot material of TEN tower meshes --
//               SM_TowerShaft, SM_Tower_ShaftShell, SM_TowerDecks, SM_Tower_Tank,
//               SM_TowerRoofDeck, SM_TowerFinial, SM_TowerBridge, SM_TowerWindow,
//               SM_TowerLadder, SM_TowerServiceSlot -- each with exactly ONE slot.
//     :546,:552  M_Home_Courtyard is the slot material of BOTH SM_Home_Ground and
//               SM_Home_Courtyard.
//   ⚠ THE REPORT'S SM_TowerDecks ROW IS STALE AGAINST THE TREE: :534 maps it to M_Tower_Metal,
//   but the live slot read below reports M_Tower_Concrete (and a binary scan of Content finds
//   13 assets naming M_Tower_Concrete). The test measures the slot at runtime and asserts on
//   THAT, rather than trusting either roster.
//
//   Writing MetalGrate onto M_Tower_Metal would make the tank, the finial, the shop-window
//   bridge, the ladder and the shaft all report grating: no error, no warning, and a footstep
//   system that is now confidently wrong on seven meshes instead of quietly wrong on all of
//   them. A single-surface project that is silently wrong everywhere is at least diagnosable.
//
//   ⛔ HOW THIS TEST IS KEPT FROM WRITING TO Content/. Two belts, both load-bearing:
//     1. It points at the REAL physmat path -- /Game/GrandpaNight/PhysicalMaterials/PM_GN_Gravel,
//        the value the product itself uses at GNPhysicalMaterialAuthor.cpp:266 -- not the
//        nonexistent /Game/Art/LevelMats/PM_GN_Gravel the first version used. That typo made
//        the call stop at `physmat.load_failed`, and the test called the earlier gate a pass.
//     2. It adds an OUT-OF-RANGE second slot index. Phase 1 validates every target before
//        writing anything and refuses the whole call if ANY target is refused, so the
//        `slot.index_out_of_range` refusal guarantees zero writes EVEN IF the sharing gate is
//        regressed away. The test asserts that belt by name, so deleting the range check turns
//        into a red test rather than a silent Content write.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicalMaterialSharedRefusalTest,
	"GrandpaNight.PhysicalMaterial.SharedMaterialIsRefused",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicalMaterialSharedRefusalTest::RunTest(const FString& Parameters)
{
	using namespace GNPhysMatTestPrivate;

	// POSITIVE CONTROL: the mesh this test relies on is real and the slot really is shared.
	// Without it the test below could pass because the mesh failed to LOAD, which is a
	// different bug wearing the same green.
	UStaticMesh* TowerMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Tower/SM_TowerDecks"));
	if (!TowerMesh)
	{
		AddError(TEXT("POSITIVE CONTROL FAILED: /Game/Art/Tower/SM_TowerDecks does not load. "
			"The refusal test below would pass vacuously, so this is an error, not a skip."));
		return false;
	}
	TestTrue(TEXT("SM_TowerDecks has at least one render slot"),
		TowerMesh->GetStaticMaterials().Num() >= 1);

	const TArray<FStaticMaterial>& Slots = TowerMesh->GetStaticMaterials();
	const UMaterialInterface* SlotMaterial = Slots[0].MaterialInterface.Get();
	if (!SlotMaterial)
	{
		AddError(TEXT("POSITIVE CONTROL FAILED: SM_TowerDecks slot 0 holds a null material, so "
			"the refusal test would be measuring the wrong branch."));
		return false;
	}
	// MEASURED PREMISE, not a literal in the message. Both numbers below are what the gate
	// reads: the material's resolved ordinal (through the ENGINE's getter, not the raw field)
	// and the Asset Registry's on-disk referencer count.
	const UPhysicalMaterial* Existing = SlotMaterial->GetPhysicalMaterial();
	const int32 ExistingOrdinal = Existing ? static_cast<int32>(Existing->SurfaceType) : INDEX_NONE;
	const int32 Referencers = UGNPhysicalMaterialAuthorLibrary::CountMaterialReferencers(
		SlotMaterial->GetPathName());
	AddInfo(FString::Printf(
		TEXT("SM_TowerDecks slot 0 material = %s, resolves to ordinal %d, referenced by %d ")
		TEXT("on-disk package(s); requesting Gravel (ordinal 2)"),
		*SlotMaterial->GetPathName(), ExistingOrdinal, Referencers));

	if (Referencers == INDEX_NONE)
	{
		AddError(TEXT("MEASUREMENT FAILED: the Asset Registry has no dependency node for the slot "
			"material, so its sharing premise cannot be measured. The product refuses that state as "
			"slot.material_sharing_unverified; this test cannot prove the sharing refusal either."));
		return false;
	}
	if (Referencers <= 1)
	{
		AddError(FString::Printf(TEXT("PREMISE FAILED: %s has %d on-disk referencer(s), so it is not "
			"shared and this is no longer the fixture the test's name claims. Pick a material that is "
			"still shared rather than weakening the assertion."),
			*SlotMaterial->GetPathName(), Referencers));
		return false;
	}

	// Drive the refusal on the REAL asset, with the SAFETY BELT: the index one past the last
	// valid slot can never exist, and phase 1 refuses the whole call when ANY target is refused.
	// So this call cannot write even if the sharing gate under test has been regressed away.
	FString Failures;
	const int32 OutOfRangeIndex = TowerMesh->GetStaticMaterials().Num();
	const TArray<int32> TargetsWithSafetyBelt = { 0, OutOfRangeIndex };

	// The product logs its refusal at Error severity (GNPhysicalMaterialAuthor.cpp:784), and UE
	// automation fails a test on undeclared Error output. Declare exactly the one line this call
	// emits. The pre-rewrite test never reached that log: its refusal came from physmat.load_failed,
	// which returns without one -- which is why the old version was green while testing nothing.
	AddExpectedError(TEXT("physmat assign REFUSED"), EAutomationExpectedErrorFlags::Contains, 1);

	const FGNPhysicalMaterialResult Result = UGNPhysicalMaterialAuthorLibrary::AssignSurfaceToMeshSlots(
		TEXT("/Game/Art/Tower/SM_TowerDecks"),
		EGNSurfaceSlot::Gravel,
		TargetsWithSafetyBelt,
		TEXT("/Game/GrandpaNight/PhysicalMaterials/PM_GN_Gravel"),
		Failures);

	TestFalse(TEXT("a shared material that owns a different surface must NOT be written"),
		Result.bPassed);
	TestFalse(TEXT("the refusal must name itself in Failures"), Failures.IsEmpty());

	// The specific tokens. A refusal for ANY OTHER reason must show up as a failure here rather
	// than passing on a refusal that was never about sharing: the earlier gates are printed in
	// the diagnostic (never accepted), and `sharing_unverified` is rejected by name because a
	// registry that cannot answer is not evidence that the sharing gate fired.
	const bool bOwnedByAnotherSurface = Failures.Contains(TEXT("slot.material_owned_by_another_surface"));
	const bool bShared = Failures.Contains(TEXT("slot.material_shared"));
	const bool bSharingUnverified = Failures.Contains(TEXT("slot.material_sharing_unverified"));
	const bool bRefusedEarlier = Failures.Contains(TEXT("mesh.load_failed"))
		|| Failures.Contains(TEXT("physmat.load_failed"))
		|| Failures.Contains(TEXT("physmat.ordinal_mismatch"))
		|| Failures.Contains(TEXT("slot.material_unsupported_class"));
	TestTrue(FString::Printf(
		TEXT("the refusal names SHARING, not an earlier gate -- owned_by_another_surface: %s, ")
		TEXT("material_shared: %s, sharing_unverified: %s, earlier-gate: %s, text: %s"),
		bOwnedByAnotherSurface ? TEXT("yes") : TEXT("no"),
		bShared ? TEXT("yes") : TEXT("no"),
		bSharingUnverified ? TEXT("yes") : TEXT("no"),
		bRefusedEarlier ? TEXT("yes") : TEXT("no"),
		*Failures),
		bOwnedByAnotherSurface || bShared);
	TestFalse(TEXT("the sharing answer came from the Asset Registry, not from its cannot-verify fallback"),
		bSharingUnverified);
	TestFalse(TEXT("the product's own physmat path loads -- no earlier gate fired"),
		bRefusedEarlier);

	// THE SAFETY BELT, asserted so it cannot rot silently. If this goes red, phase 1 stopped
	// refusing out-of-range indices, and the first assertion above is the only thing standing
	// between this test and a write to Content/.
	TestTrue(TEXT("SAFETY BELT: the out-of-range slot is refused by name (guarantees zero writes)"),
		Failures.Contains(TEXT("slot.index_out_of_range")));

	// And the receipt must EXIST before it is read: FindRef on an absent key returns 0.0f,
	// which is the default-valued-instrument trap in assertion form (AGENTS.md section 3 trap 6).
	TestTrue(TEXT("the refusal produced a receipt carrying `saved`"), Result.Numbers.Contains(TEXT("saved")));
	TestTrue(TEXT("the refusal produced a receipt carrying `slots_written`"),
		Result.Numbers.Contains(TEXT("slots_written")));
	TestEqual(TEXT("a refused assignment saves nothing"),
		Result.Numbers.FindRef(TEXT("saved")), 0.0f);
	TestEqual(TEXT("a refused assignment writes zero slots"),
		Result.Numbers.FindRef(TEXT("slots_written")), 0.0f);

	return true;
}

// =========================================================================
// Test 3 -- every floor mesh resolves to its OWN authored surface
// =========================================================================
// ⚠ THE HEADING ABOVE USED TO READ "THE TEST THAT FAILS TODAY", and it has not failed since
//   the assets were authored: `Test Completed. Result={Success}` in _staging/testrun_w99_nullrhi.log
//   :4259. The history below is kept because the ORIGINAL assertion could never have gone
//   green at all, and that is the part worth remembering.

// ⛔ CORRECTED 2026-10-06. THE ORIGINAL ASSERTION WAS UNSATISFIABLE, NOT MERELY RED.
	//
	//   The original comment here said "AUTHORED RED, AND THAT IS THE POINT": with no PM_GN_*
	//   assets every slot resolved to ordinal 0, DistinctOrdinals had one entry, and the test
	//   asserted `DistinctOrdinals.Num() > 1`. That was supposed to go green once the assets were
	//   authored.
	//
	//   IT COULD NOT GO GREEN, for a reason the first author could not have known: every one of
	//   these four meshes has exactly ONE render slot. Measured, from the run that authored them:
	//
	//     SM_Ground_Park_Geo     slots=1 distinct_ordinals=1 [WetConcrete]
	//     SM_FactoryFloor_v2     slots=1 distinct_ordinals=1 [WetConcrete]
	//     SM_Tower_Ground        slots=1 distinct_ordinals=1 [WetConcrete]
	//     SM_Home_Ground         slots=1 distinct_ordinals=1 [WetConcrete]
	//
	//   `Num() > 1` is therefore false for a single-slot mesh no matter which surface is
	//   authored, so the test stayed red after the authoring and its own error text said so
	//   verbatim:
	//
	//     "SM_Ground_Park_Geo resolves EVERY render slot to ordinal 1 -- the surface bus cannot
	//      discriminate on this mesh. Expected ordinal 1 (EGNSurfaceSlot::WetConcrete)."
	//
	//   observed == expected, reported as a failure. This is AGENTS.md 3 trap 8 -- a test that
	//   asserts the opposite of its own stated design -- and it is the same species as the
	//   `340 > 400` case recorded there: an assertion that no input can satisfy.
	//
	//   WHAT THE ASSERTION SHOULD BE. Discrimination for a ONE-slot mesh does not mean "two
	//   ordinals on one mesh"; it means the slot resolves to the surface that was authored for
	//   it rather than to SurfaceType_Default. Cross-mesh discrimination is a different claim and
	//   it is already asserted separately, by the test that compares two meshes' ordinal sets.
	//   So the assertion below is "this slot resolves to ITS OWN expected ordinal", which is what
	//   the message always claimed to check and which the authoring actually delivered.
	//
	//   It stays an EDITION test over on-disk assets, so it goes RED AGAIN if somebody re-saves a
	//   floor mesh with its slot reset -- still the regression worth guarding.
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNMoreThanOneSurfaceIsResolvableTest,
	"GrandpaNight.PhysicalMaterial.MoreThanOneSurfaceIsResolvable",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNMoreThanOneSurfaceIsResolvableTest::RunTest(const FString& Parameters)
{
	using namespace GNPhysMatTestPrivate;

int32 MeshesChecked = 0;
	int32 MeshesWrongSurface = 0;

	for (const FTarget& Target : Targets)
	{
		FGNSurfaceCensus Census;
		if (!RequireLoaded(*this, Target.MeshPath, Census))
		{
			continue;
		}
		++MeshesChecked;

		AddInfo(FString::Printf(TEXT("%s: slots=%d distinct_ordinals=%d [%s]"),
			Target.MeshPath, Census.SlotCount, Census.DistinctOrdinals.Num(),
			*FString::Join(Census.DistinctSurfaces, TEXT(","))));

		// A single-slot mesh discriminates when its ONE slot resolves to the ordinal authored for
		// it, rather than to SurfaceType_Default. Asserted per-mesh against Target.ExpectedOrdinal
		// so the failure names which surface it got and which it wanted.
		const int32 ResolvedOrdinal = Census.DistinctOrdinals.Num() == 1
			? Census.DistinctOrdinals[0]
			: INDEX_NONE;
		if (ResolvedOrdinal != Target.ExpectedOrdinal)
		{
			++MeshesWrongSurface;
			AddError(FString::Printf(
				TEXT("%s resolves to ordinal %d, expected %d (%s) -- %d distinct ordinal(s) ")
				TEXT("across %d slot(s). Either the surface is not authored on this mesh's render ")
				TEXT("material slot, or it resolves to SurfaceType_Default. Run ")
				TEXT("AuthorPhysicalMaterials then AssignSurfaceToMeshSlots."),
				Target.MeshPath,
				static_cast<int32>(ResolvedOrdinal),
				static_cast<int32>(Target.ExpectedOrdinal),
				*UEnum::GetValueAsString(Target.ExpectedSlot),
				Census.DistinctOrdinals.Num(),
				Census.SlotCount));
		}
	}

	// The meshes that EXIST have to have been measured at all. Zero measured is a silent skip,
	// and a silent skip is the exact failure this project has shipped four times.
	TestTrue(TEXT("at least one floor mesh was actually censused"), MeshesChecked > 0);
	TestEqual(TEXT("every censused mesh resolves to its own authored ordinal"),
		MeshesWrongSurface, 0);

	return true;
}

// =========================================================================
// Test 4 -- the instrument's positive control
// =========================================================================

// ⛔ WITHOUT THIS, TEST 3 IS NOT EVIDENCE.
//
//   A census that is structurally incapable of reporting a DIFFERENCE -- because it reads the
//   wrong array, or resolves against the default for every slot regardless of what is
//   authored, or silently returns one row -- would make Test 3's result meaningless, and its
//   failure would be read as "the content is wrong" when the truth is "the instrument is
//   broken". Those two states look identical from the outside and this project has already
//   been misled by precisely that shape (AGENTS.md section 2.5, the four MCP tools whose
//   output "fails toward manufacturing work").
//
//   So: take two DIFFERENT meshes and assert they resolve to DIFFERENT ordinal sets. That is
//   impossible unless the census is reading per-slot, per-mesh state. Measured 2026-12-06:
//   A (/Game/Art/Park/SM_Ground_Park_Geo) -> [WetConcrete], B
//   (/Game/Art/Home/SM_Home_Courtyard) -> [Default], so the test passes (log :4239).
//
//   NOTE THE HONEST LIMITS, because this test proves less than "the surface system works":
//     * It proves the census distinguishes an AUTHORED surface from the DEFAULT. Two AUTHORED
//       surfaces on two different meshes remain UNCOVERED: Gravel and MetalGrate are authored
//       as assets but have no mesh (see the Targets comment above).
//     * It does NOT prove the census can report two surfaces on ONE mesh -- that needs a mesh
//       with two render slots, and every mesh in this table has exactly one. The single-mesh
//       multi-surface case is therefore UNCOVERED, and the honest claim is "the instrument
//       reads per-mesh, per-slot" rather than "the instrument reads a multi-surface mesh".
//   Written down rather than left to look covered.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNSurfaceCensusIsInstrumentedTest,
	"GrandpaNight.PhysicalMaterial.CensusDistinguishesTwoMeshes",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNSurfaceCensusIsInstrumentedTest::RunTest(const FString& Parameters)
{
	using namespace GNPhysMatTestPrivate;

	FGNSurfaceCensus CensusA;
	FGNSurfaceCensus CensusB;

	// POSITIVE CONTROLS, in order, and each one aborts on failure. Loading is the first.
	if (!RequireLoaded(*this, DiscriminatingPairA, CensusA))
	{
		return false;
	}
	if (!RequireLoaded(*this, DiscriminatingPairB, CensusB))
	{
		return false;
	}

	// Second positive control: the census reported real slots, not a zero-length array that
	// happens to compare unequal.
	TestTrue(TEXT("mesh A reports at least one render slot"), CensusA.SlotCount >= 1);
	TestTrue(TEXT("mesh B reports at least one render slot"), CensusB.SlotCount >= 1);
	TestEqual(TEXT("each slot of A yields exactly one ordinal"),
		CensusA.Slots.Num(), CensusA.SlotCount);

	const bool bSame = CensusA.DistinctOrdinals.Num() == CensusB.DistinctOrdinals.Num();
	const bool bValuesMatch = bSame &&
		FMemory::Memcmp(CensusA.DistinctOrdinals.GetData(),
			CensusB.DistinctOrdinals.GetData(),
			CensusA.DistinctOrdinals.Num() * sizeof(int32)) == 0;

	AddInfo(FString::Printf(TEXT("A %s -> [%s] | B %s -> [%s]"),
		DiscriminatingPairA, *FString::Join(CensusA.DistinctSurfaces, TEXT(",")),
		DiscriminatingPairB, *FString::Join(CensusB.DistinctSurfaces, TEXT(","))));

	TestFalse(FString::Printf(
		TEXT("the census must be able to report TWO DIFFERENT ordinal sets across two meshes; ")
		TEXT("both resolved to [%s]. Either the control mesh was assigned a surface since ")
		TEXT("2026-12-06 (pick a new unassigned control) or the instrument is reading the ")
		TEXT("wrong array."),
		*FString::Join(CensusA.DistinctSurfaces, TEXT(","))),
		bValuesMatch);

	return true;
}

// =========================================================================
// Test 5 -- the two per-branch write paths, proven on real assets
// =========================================================================

// ⛔ THE BRANCH THAT MATTERS IS NOT THE UMaterial ONE.
//
//   UMaterial::GetPhysicalMaterial (Material.cpp:2404-2411) returns PhysMaterial, or
//   GEngine->DefaultPhysMaterial when PhysMaterial is null -- so writing PhysMaterial is
//   sufficient and there is no flag to miss.
//
//   UMaterialInstance::GetPhysicalMaterial (MaterialInstance.cpp:2195-2225) is a two-step
//   gate: :2204 reads `if (bOverridePhysMaterial)`, and only inside that branch does it consult
//   PhysMaterial (:2213). `else if (Parent)` at :2216-2219 returns
//   Parent->GetPhysicalMaterial(), and the final `else` at :2221-2226 falls back to
//   GEngine->DefaultPhysMaterial. So an instance with PhysMaterial set and
//   bOverridePhysMaterial clear returns the parent's physical material -- and reports success
//   while doing absolutely nothing. That is a silent no-op
//   that survives a save and a reload, and it is the reason this branch is asserted rather
//   than assumed. (All four line numbers re-read against UE 5.9 on 2026-12-07; the 5.8
//   numbers this comment shipped with were 35-45 lines low.)
//
//   MEASURED, NOT ASSERTED: Art\Home\SM_Home_Bed.uasset's slot is reported as
//   MI_Home_Bed_Metal in _staging/build/level_materials_report.txt:557, so a real
//   UMaterialInstance exists in this project and the branch is reachable -- the test is not
//   exercising a type nothing here uses.
//
//   The test writes to a TRANSIENT object, never to a Content/ package, and never saves.
//   AssignSurfaceToMeshSlots is deliberately NOT called here: it saves, and a test must not
//   write to Content/.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNPhysicalMaterialInstanceOverrideGateTest,
	"GrandpaNight.PhysicalMaterial.MaterialInstanceNeedsTheOverrideFlag",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNPhysicalMaterialInstanceOverrideGateTest::RunTest(const FString& Parameters)
{
	UPhysicalMaterial* Wet = NewObject<UPhysicalMaterial>(GetTransientPackage());
	if (!Wet)
	{
		AddError(TEXT("could not create a transient UPhysicalMaterial -- the instrument itself is broken"));
		return false;
	}
	Wet->SurfaceType = SurfaceType1;	// ordinal 1, WetConcrete

	// ⛔ THE FIXTURE, NOT THE PRODUCT: the first version of this test did
	//   `NewObject<UMaterialInstance>(GetTransientPackage())` and failed red with
	//     UObjectGlobals.cpp:3299  ensureMsgf(false, ...) -- the message it prints is built at
	//     :3296, and re-read against UE 5.9 on 2026-12-07 (the 5.8 ensure sat ~4 lines higher)
	//     "Class which was marked abstract was trying to be loaded in Outer /Engine/Transient.
	//      None MaterialInstance"
	//   called from THIS line. UMaterialInstance is `UCLASS(abstract, BlueprintType, MinimalAPI)`
	//   (MaterialInstance.h), so it cannot be instantiated directly at all. A handled ensure
	//   counts as a test failure, which made an invalid fixture look like a product defect --
	//   the same shape as the fall-death contract fixed in 3771bca.
	//   UMaterialInstanceConstant is concrete (MaterialInstanceConstant.h: no `abstract`) and
	//   overrides nothing that matters here: bOverridePhysMaterial and PhysMaterial are both
	//   declared on UMaterialInstance, so the gate under test is the same gate.
	UMaterialInstanceConstant* Instance = NewObject<UMaterialInstanceConstant>(GetTransientPackage());
	if (!Instance)
	{
		AddError(TEXT("could not create a transient UMaterialInstance"));
		return false;
	}

	// ---- POSITIVE CONTROL: the gate is what makes the difference ------------------------
	// PhysMaterial set, flag NOT set -> the parent answer, i.e. still SurfaceType_Default.
	// MaterialInstance.cpp:2204 skips the override branch, :2216 `else if (Parent)` is null
	// here, so the final `else` at :2221-2226 returns GEngine->DefaultPhysMaterial (:2225)
	// -> ordinal 0.
	Instance->PhysMaterial = Wet;
	Instance->bOverridePhysMaterial = 0;
	const int32 WithoutFlag = Instance->GetPhysicalMaterial()
		? static_cast<int32>(Instance->GetPhysicalMaterial()->SurfaceType)
		: INDEX_NONE;
	AddInfo(FString::Printf(TEXT("instance with PhysMaterial set and bOverridePhysMaterial=0 reads ordinal %d"),
		WithoutFlag));

	// ---- THE BRANCH UNDER TEST ---------------------------------------------------------
	Instance->bOverridePhysMaterial = 1;
	const int32 WithFlag = Instance->GetPhysicalMaterial()
		? static_cast<int32>(Instance->GetPhysicalMaterial()->SurfaceType)
		: INDEX_NONE;
	AddInfo(FString::Printf(TEXT("instance with PhysMaterial set and bOverridePhysMaterial=1 reads ordinal %d"),
		WithFlag));

	TestEqual(TEXT("with the override flag set the instance reports ordinal 1 (WetConcrete)"),
		WithFlag, static_cast<int32>(SurfaceType1));
	TestNotEqual(TEXT("the two states must DIFFER, or the gate test proves nothing"),
		WithFlag, WithoutFlag);

	return true;
}
#endif // WITH_DEV_AUTOMATION_TESTS
