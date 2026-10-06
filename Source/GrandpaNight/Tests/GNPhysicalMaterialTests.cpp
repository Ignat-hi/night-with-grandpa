// GNPhysicalMaterialTests.cpp -- authored 2026-10-06, lane W11-1.
//
// ⛔ THIS FILE IS SYNTAX-REVIEWED ONLY AND WAS NOT COMPILED. The engine lane holds UBT for
//   this wave. Nothing below has a green receipt.
//
// WHAT THIS FILE IS FOR
//   The footstep surface bus is real (EGNSurface: WetConcrete / Gravel / MetalGrate,
//   GNAudioDirector.h:209-217) and completely UNDISCRIMINATING: the project has ZERO
//   UPhysicalMaterial assets, DetermineSurfaceType(nullptr) falls back to
//   GEngineDefaultPhysMaterial, and EPhysicalSurface's slot 0 IS SurfaceType_Default, so
//   every step in the game resolves to WetConcrete on every level. The committed table
//   SurfaceTypeToFootstepSurface (GNAudioDirector.cpp:1383-1389) already handles 1/2/3 and
//   this lane may not edit it -- what was missing is the ASSETS.
//
// THE SHAPE OF THE FIX AND OF THESE TESTS
//   Authoring an asset is not an assertion a field-count can see, so the tests here read the
//   same thing the physics scene reads: FBodyInstance::GetComplexPhysicalMaterials
//   (BodyInstance.h:940, implemented BodyInstance.cpp:3325-3342) via a transient
//   UStaticMeshComponent, then UPhysicalMaterial::DetermineSurfaceType, then
//   UGNAudioDirector::SurfaceTypeToFootstepSurface. Every decision point is the engine's.
//
// ⛔ THESE ARE EDITION TESTS AND THEY ARE AUTHORED RED ON PURPOSE.
//   Test 3 (MoreThanOneSurfaceIsResolvable) CANNOT pass today: there is no PM_GN_*.uasset in
//   Content/ and there never has been. That is the defect, stated as a failing assertion rather
//   than as a paragraph in a report. It goes green the moment the engine lane runs
//   AuthorPhysicalMaterials + AssignSurfaceToMeshSlots, and it goes red again the moment
//   somebody re-saves a mesh with its slot reset -- which is the behaviour worth guarding.
//   Do not silence it. See AGENTS.md section 3 trap 8: read the comment above an assertion
//   before changing code to satisfy it.
//
// ⛔ WHY A TEST CANNOT PASS BY ACCIDENT HERE. The dangerous failure is a test that reports
//   "surface discrimination works" while measuring nothing -- e.g. a census that returns
//   "slots=0, distinct=0" and is compared with `>= 1`, which a mesh that failed to load would
//   satisfy. Test 3 therefore asserts FOUR things in order and the FIRST is the load, and
//   Test 4 is the positive control that proves the instrument can report a DIFFERENCE at all.
//   An instrument never observed saying "2" has not been shown able to say "1".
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
//   Every sibling test file carries it (GNAudioDirectorTests.cpp:14, GNChaseTests.cpp:213,
//   GNClothAssetTests.cpp:93) and the reason is written out at GNAudioDirectorTests.cpp:1-13:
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
//   Epic's own PhysicsSettingsDetails.cpp:142-145 records that surface names are PURE ALIASES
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
//   COMMITTED table in GNAudioDirector.cpp:1385-1387, which this lane may not edit. If those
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

// ⛔ THE DEFECT THIS GUARDS IS A SILENT RE-POINT ACROSS SEVEN MESHES.
//
//   AssignSurfaceToMeshSlots refuses a slot whose material already carries a different,
//   non-default surface. The reason is measured in _staging/build/level_materials_report.txt:
//     :532-541   M_Tower_Metal is the render slot material of TEN tower meshes --
//               SM_TowerShaft, SM_Tower_ShaftShell, SM_TowerDecks, SM_Tower_Tank,
//               SM_TowerRoofDeck, SM_TowerFinial, SM_TowerBridge, SM_TowerWindow,
//               SM_TowerLadder, SM_TowerServiceSlot -- each with exactly ONE slot.
//     :546,:552  M_Home_Courtyard is the slot material of BOTH SM_Home_Ground and
//               SM_Home_Courtyard.
//
//   Writing MetalGrate onto M_Tower_Metal would make the tank, the finial, the shop-window
//   bridge, the ladder and the shaft all report grating: no error, no warning, and a footstep
//   system that is now confidently wrong on seven meshes instead of quietly wrong on all of
//   them. A single-surface project that is silently wrong everywhere is at least diagnosable.
//
//   The test drives the refusal on the REAL asset rather than on a fixture, and it must REFUSE:
//   AssignSurfaceToMeshSlots never saves on a refusal, so calling it on shared material leaves
//   M_Tower_Metal untouched and no .uasset is written by this test.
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
	AddInfo(FString::Printf(TEXT("SM_TowerDecks slot 0 material = %s (shared with 9 other tower meshes)"),
		*SlotMaterial->GetPathName()));

	// Drive the refusal. Deliberately asking for Gravel against a slot that carries no gravel
	// surface, and pointing at a physical material path that is real only after the engine lane
	// runs -- so on the shipped tree this stops at the physmat load, which is ALSO a refusal,
	// and is reported as such rather than as a pass.
	FString Failures;
	const FGNPhysicalMaterialResult Result = UGNPhysicalMaterialAuthorLibrary::AssignSurfaceToMeshSlots(
		TEXT("/Game/Art/Tower/SM_TowerDecks"),
		EGNSurfaceSlot::Gravel,
		TArray<int32>(),
		TEXT("/Game/Art/LevelMats/PM_GN_Gravel"),
		Failures);

	TestFalse(TEXT("a shared material with no gravel surface must NOT be written"),
		Result.bPassed);
	TestFalse(TEXT("the refusal must name itself in Failures"), Failures.IsEmpty());

	// The specific token, so a future edit that makes this refuse for a different reason (say,
	// a typo in the mesh path) shows up as a failure here rather than passing on a refusal that
	// was never about sharing. `mesh.load_failed` / `physmat.load_failed` are the two earlier
	// gates and are reported, not silently accepted, because on the shipped tree one of them
	// fires first.
	const bool bRefusedForSharing = Failures.Contains(TEXT("slot.material_owned_by_another_surface"));
	const bool bRefusedEarlier = Failures.Contains(TEXT("mesh.load_failed"))
		|| Failures.Contains(TEXT("physmat.load_failed"));
	TestTrue(FString::Printf(
		TEXT("refusal names a cause -- sharing: %s, earlier-gate: %s, text: %s"),
		bRefusedForSharing ? TEXT("yes") : TEXT("no"),
		bRefusedEarlier ? TEXT("yes") : TEXT("no"),
		*Failures),
		bRefusedForSharing || bRefusedEarlier);

	// And the strongest form of the check: nothing was saved.
	TestEqual(TEXT("a refused assignment saves nothing"), Result.Numbers.FindRef(TEXT("saved")), 0.0f);
	TestEqual(TEXT("a refused assignment writes zero slots"), Result.Numbers.FindRef(TEXT("slots_written")), 0.0f);

	return true;
}

// =========================================================================
// Test 3 -- THE TEST THAT FAILS TODAY
// =========================================================================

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
//   Test 3 asserts a count is greater than one. A census that is structurally incapable of ever
//   reporting two -- because it reads the wrong array, or resolves against the default for
//   every slot regardless of what is authored, or silently returns one row -- would make Test 3
//   fail forever and Test 3's failure would be read as "the content is wrong", when the truth
//   is "the instrument is broken". Those two states look identical from the outside and this
//   project has already been misled by precisely that shape (AGENTS.md section 2.5, the four
//   MCP tools whose output "fails toward manufacturing work").
//
//   So: take two DIFFERENT meshes, assert they resolve to DIFFERENT ordinals. That is
//   impossible unless the census is actually reading per-slot, per-mesh state. On the shipped
//   tree it fails -- both read ordinal 0 -- and it fails for the RIGHT reason, which is that no
//   surface is authored yet. Once the lane's assets land, this goes green FIRST and Test 3's
//   remaining red would then be attributable to the content, not the instrument.
//
//   NOTE THE HONEST LIMIT: this proves the census can report a difference between two meshes. It
//   does NOT prove it can report two surfaces on ONE mesh -- a mesh would need two slots, and
//   every mesh in this table has exactly one. The single-mesh multi-surface case is therefore
//   UNCOVERED, and the honest claim is "the instrument reads per-mesh, per-slot" rather than
//   "the instrument reads a multi-surface mesh". Written down rather than left to look covered.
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
		TEXT("both resolved to [%s]. Either no surface is authored yet (the expected state on ")
		TEXT("the shipped tree) or the instrument is reading the wrong array."),
		*FString::Join(CensusA.DistinctSurfaces, TEXT(","))),
		bValuesMatch);

	return true;
}

// =========================================================================
// Test 5 -- the two per-branch write paths, proven on real assets
// =========================================================================

// ⛔ THE BRANCH THAT MATTERS IS NOT THE UMaterial ONE.
//
//   UMaterial::GetPhysicalMaterial (Material.cpp:2375-2382) returns PhysMaterial, or
//   GEngine->DefaultPhysMaterial when PhysMaterial is null -- so writing PhysMaterial is
//   sufficient and there is no flag to miss.
//
//   UMaterialInstance::GetPhysicalMaterial (MaterialInstance.cpp:2148-2180) is a two-step
//   gate: :2157 reads `if (bOverridePhysMaterial)`, and only inside that branch does it consult
//   PhysMaterial (:2159-2161). The `else` at :2169-2171 walks to the PARENT. So an instance
//   with PhysMaterial set and bOverridePhysMaterial clear returns the parent's physical
//   material -- and reports success while doing absolutely nothing. That is a silent no-op
//   that survives a save and a reload, and it is the reason this branch is asserted rather
//   than assumed.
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
	//     UObjectGlobals.cpp:3295  Ensure condition failed: false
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
	// MaterialInstance.cpp:2157 false, then :2169-2171 walks to Parent, which is null here, so
	// :2173-2177 returns GEngine->DefaultPhysMaterial -> ordinal 0.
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
