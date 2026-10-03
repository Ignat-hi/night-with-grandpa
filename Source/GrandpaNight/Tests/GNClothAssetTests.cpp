// GNClothAssetTests.cpp -- IN THE MODULE as of 2026-10-03.
//
// ⛔ AND ONE OF THESE SIX CANNOT PASS ON A CORRECT-LOOKING ASSET. D4 is unfixed and the
// engine repairs it silently: ManagedArrayCollection.h:36-37 forces every attribute in a
// group to the same length, so GetSimBoneIndices() comes back as one EMPTY entry per vertex,
// ClothAsset.cpp:43 HasValidSkinweights returns false, ClothAsset.cpp:552 fires
// ensureAlwaysMsgf, and ClothAsset.cpp:554 calls BindMeshToRootBone, whose sim branch is
// ClothGeometryTools.cpp:839-840 -- `BoneIndices[i] = {0}; BoneWeights[i] = {1.0f};`. The
// whole cloak binds to the SKELETON ROOT at weight 1.0 and drapes plausibly while ignoring
// the spine. HasValidSimulationData() is CollectionClothFacade.cpp:28-35 and checks FIVE
// COUNTS -- it never reads a bone index or a weight, so no test in this file can see it.
// Full chain: GNClothCollectionAuthor.h. A green run of all six is NOT "cloth authored".
//
// Report: E:\GNight\Research\chaos_cloth_2026-10-01.md
//
// WHY THIS FILE EXISTS AT ALL
// Measured this session: a sweep for "Cloth" across every .cpp/.h under
// Source/GrandpaNight returns only COMMENTS --
//     Tests/GNNThreatCollisionTests.cpp:50   "Chaos Cloth (todo #9). ..."
//     GNThreat.cpp:730-740                   UNVERIFIED (cloth, todo #9) ...
// Zero of the 19 test files instantiate UChaosClothAsset or UChaosClothComponent. So
// outcome #9 has no automated coverage at all, and every claim about it is a log line a
// human has to read.
//
// WHY THESE SIX AND NOT MORE
// Every test below is aimed at a failure mode that this project has ALREADY shipped, or at
// a documented engine no-op. A test that cannot fail on a real defect is a count, not a
// gate -- and the project has been counting wrong things all session (161/156/5, and a
// retracted "100 pass"). Each test names its target in the comment above it.
//
// RUN
//   UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject -nullrhi -unattended -nopause \
//       -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
//
// ⛔ The `+` IS LOAD-BEARING. RunTests is a PREFIX filter. `Automation RunTests
// NightWithGrandpa` alone silently skips every GrandpaNight.* test and still exits 0 --
// that is how 68/68 was carried for a session (WAVE_BRIEF section 7).
//
// ⛔ These are EDITION tests over on-disk assets, not latent tests. There is no cloth asset
// in Content/ today, so Test.AssetIsAClothAssetAndNotAMaterial and
// Test.AssetHasSimulationData WILL FAIL until Phase B runs. They are authored red on
// purpose, for the same reason the five existing red tests are (AGENTS.md section 4): a
// test that turns red when the level is fixed has to have its finding rewritten rather than
// being silently invalidated.
//
// ⛔ NEVER let Test.ClothCensusFailsLoudlyOnAMaterial pass by accident. That test is the
// one that stops the project's single worst cloth error: GN_Cloth.uasset is a UMaterial,
// and a "cloth asset" that is really a material saves, opens, and renders nothing.

#include "Misc/AutomationTest.h"

#include "Dom/JsonObject.h"
#include "GeometryCollection/ManagedArrayCollection.h"
#include "ChaosClothAsset/ClothAsset.h"
#include "ChaosClothAsset/ClothComponent.h"
#include "ChaosClothAsset/CollectionClothFacade.h"
#include "Engine/SkeletalMesh.h"
#include "GNClothCollectionAuthor.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNClothTestPrivate
{
	static const TCHAR* kClothAssetPath = TEXT("/Game/GN_Character/CA_GN_Cloak");
	static const TCHAR* kMaterialPath = TEXT("/Game/GN_Character/GN_Cloth");
	static const TCHAR* kSkeletonMeshPath = TEXT("/Game/GN_Character/GN_Grandpa");

	/** Load, or fail the test by name. Never returns a null you then forget to check. */
	template <typename T>
	T* LoadChecked(FAutomationTestBase& Test, const TCHAR* What, const TCHAR* Path)
	{
		T* Obj = LoadObject<T>(nullptr, Path);
		if (!Obj)
		{
			Test.AddError(FString::Printf(TEXT("%s: %s did not load from %s"),
			                              What, *T::StaticClass()->GetName(), Path));
		}
		return Obj;
	}

	/** The CONST GetClothCollections() overload, ClothAsset.h:90-96. See the two call sites
	 *  below; the non-const overload is UE_DEPRECATED(5.7) at ClothAsset.h:83-87. */
	static const TArray<TSharedRef<const FManagedArrayCollection>>& ConstColls(
		const UChaosClothAsset* Asset)
	{
		return Asset->GetClothCollections();
	}
}  // namespace GNClothTestPrivate

// =====================================================================================
// 1. THE ASSET IS A CLOTH ASSET, NOT A MATERIAL
//    Target: GN_Cloth.uasset being a UMaterial while the docs call it "the project's cloth".
//    Failure caught: a Phase-B lane that opens the existing GN_Cloth.uasset, adds a
//    Skeleton to it, and reports "the cloth asset is configured".
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothAssetIsNotAMaterialTest,
	"GrandpaNight.Cloth.AssetIsAClothAssetNotAMaterial",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothAssetIsNotAMaterialTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	UObject* Cloth = LoadObject<UObject>(nullptr, kClothAssetPath);
	if (!Cloth)
	{
		AddError(FString::Printf(TEXT("%s does not exist. Outcome #9 has no cloth asset. "
		                              "Run GNClothCollectionAuthor first."),
		                        kClothAssetPath));
		return false;
	}

	// The positive assertion.
	if (!Cloth->IsA<UChaosClothAsset>())
	{
		AddError(FString::Printf(TEXT("%s is a %s, not a UChaosClothAsset."),
		                        kClothAssetPath, *Cloth->GetClass()->GetName()));
		return false;
	}

	// The negative assertion, which is the one that actually matters: the asset that DOES
	// exist under a cloth-sounding name must be a material, and the test must say so out loud
	// rather than let "cloth" pass unchallenged anywhere.
	UObject* Existing = LoadObject<UObject>(nullptr, kMaterialPath);
	if (Existing && Existing->IsA<UMaterialInterface>())
	{
		AddInfo(FString::Printf(
			TEXT("CONFIRMED: %s is a %s. This is the project's 'cloth'. It has no simulation "
			     "behind it and must never be counted as cloth."),
			// NO `*` on kMaterialPath, and that is load-bearing rather than sloppy.
			// UE 5.8's format checker deduces argument types BY VALUE and then decays
			// them: `template <typename CharType, typename... Ts> constexpr
			// TCheckFormatString<CharType, std::decay_t<Ts>...> GetFmtArgCheckerType(const
			// CharType*, Ts...)` (Core/Public/String/FormatStringSan.h:84). So `*kMaterialPath`
			// on a `const TCHAR*` is a `const TCHAR&`, and by-value deduction strips it to a
			// bare `wchar_t` - which the checker rejects as SNeedsPtrButGotChar, "'%s' expects
			// character pointer but got character. (Is there an extra '*' somewhere?)".
			// `*SomeFString` is fine by contrast, because FString::operator* returns
			// `const TCHAR*` BY VALUE. Same operator, opposite result.
			kMaterialPath, *Existing->GetClass()->GetName()));
	}
	else if (Existing)
	{
		AddError(FString::Printf(TEXT("%s is now a %s. If that is deliberate, the docs that "
		                              "call it a material are stale; if not, something "
		                              "overwrote a material with an asset of the same name."),
		                        kMaterialPath, *Existing->GetClass()->GetName()));
	}

	// ClothAsset.h:245 Skeleton and :249 PhysicsAsset are the ONLY two editable UPROPERTYs
	// on the whole asset. If either is empty the asset cannot collide.
	UChaosClothAsset* Asset = Cast<UChaosClothAsset>(Cloth);
	if (!Asset->GetSkeleton())
	{
		AddError(TEXT("ClothAsset.h:245 Skeleton is null. The asset cannot be bound to Grandpa."));
	}
	if (!Asset->GetPhysicsAsset())
	{
		AddError(TEXT("ClothAsset.h:249 PhysicsAsset is null. The cloak will fall through "
		              "the character. GN_Grandpa_PhysicsAsset has only TWO bodies (pelvis, "
		              "spine_03) per _staging/build/CLOTH_SETUP.md:23-26 -- that is a known "
		              "incompleteness, not a pass."));
	}
	return true;
}

// =====================================================================================
// 2. THE ASSET HAS SIMULATION DATA -- THE EMPTY-SHELL GATE
//    Target: a cloth asset that saves, opens, and renders nothing.
//    ClothAsset.h:169-172: GetNumClothSimulationModels() returns
//    ClothSimulationModel.IsValid() ? 1 : 0. A freshly created asset is ALWAYS 0.
//    Failure caught: a Phase-B lane that reports "asset created" without ever building it.
//    This is the same failure shape as the settings page that shipped as one row with no
//    Back button -- and, like that one, invisible to every other kind of assertion.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothAssetHasSimulationDataTest,
	"GrandpaNight.Cloth.AssetHasSimulationData",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothAssetHasSimulationDataTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	UChaosClothAsset* Asset = LoadChecked<UChaosClothAsset>(*this, TEXT("cloth asset"), kClothAssetPath);
	if (!Asset)
	{
		return false;
	}

	const int32 NumModels = Asset->GetNumClothSimulationModels();
	if (NumModels == 0)
	{
		AddError(TEXT("GetNumClothSimulationModels() == 0 (ClothAsset.h:169-172). This asset "
		              "is an EMPTY SHELL: it saves, it opens, and it simulates nothing. Do not "
		              "record outcome #9 as started on the strength of this file existing."));
		return false;
	}

	// The CONST overload, ClothAsset.h:90-96. The non-const one at :83-87 is
	// UE_DEPRECATED(5.7) and `Asset` is non-const, so it was binding to the deprecated
	// overload and emitting C4996. A test file that emits deprecation warnings trains
	// everyone to ignore the warning list, which is the same mistake as a test that fails
	// for a reason the author did not mean.
	const TArray<TSharedRef<const FManagedArrayCollection>>& Colls =
		GNClothTestPrivate::ConstColls(Asset);
	if (Colls.Num() == 0)
	{
		AddError(TEXT("GetClothCollections() is empty while GetNumClothSimulationModels()==1. "
		              "The model was built from data the asset no longer holds."));
		return false;
	}

	bool bSimValid = true;
	bool bRenderValid = true;
	int32 TotalSimVerts = 0;
	int32 TotalFaces = 0;
	int32 TotalTethers = 0;
	TArray<FString> Maps;

	for (const TSharedRef<const FManagedArrayCollection>& C : Colls)
	{
		UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		// CollectionClothFacade.h:58 / :61
		bSimValid &= F.HasValidSimulationData();
		bRenderValid &= F.HasValidRenderData();
		TotalSimVerts += F.GetNumSimVertices3D();
		TotalFaces += F.GetNumSimFaces();
		// CollectionClothFacade.h:120
		TotalTethers += F.GetTetherReferenceLength().Num();
		for (const FName& W : F.GetWeightMapNames())
		{
			Maps.AddUnique(W.ToString());
		}
	}

	AddInfo(FString::Printf(TEXT("sim verts=%d faces=%d tethers=%d weight maps=[%s]"),
	                        TotalSimVerts, TotalFaces, TotalTethers, *FString::Join(Maps, TEXT(","))));

	if (!bSimValid)
	{
		AddError(TEXT("HasValidSimulationData() is false (CollectionClothFacade.h:58)."));
	}
	if (!bRenderValid)
	{
		AddError(TEXT("HasValidRenderData() is false (CollectionClothFacade.h:61). The cloak "
		              "simulates and then renders nothing."));
	}
	// Budget. _staging/build/CLOTH_SETUP.md:4.14 sets the band at 4,000-6,000.
	if (TotalSimVerts < 4000 || TotalSimVerts > 6000)
	{
		AddError(FString::Printf(TEXT("sim mesh has %d verts, outside the 4,000-6,000 budget "
		                              "(CLOTH_SETUP.md 4.14)."), TotalSimVerts));
	}
	if (TotalTethers < 8)
	{
		AddError(FString::Printf(TEXT("only %d tethers. The cloak is unpinned and will collapse "
		                              "and diverge."), TotalTethers));
	}
	return true;
}

// =====================================================================================
// 3. THE PIN MASK ROUND-TRIPS, AND MaxDistance IS THE RIGHT SIZE
//    Target: ChaosClothConstraints.cpp:998-1002, an engine SILENT NO-OP.
//        if (MaxDistances.Num() != NumParticles) { return; }
//    A missing or mis-sized MaxDistance weight map disables the entire long-range
//    constraint with no log, no assert, no warning. The cloth behaves as if it had no
//    tether, and every screenshot still looks plausible.
//    Also targets AddWeightMap being a no-op on an existing name (AddWeightMapNode.cpp:281).
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothPinMaskRoundTripsTest,
	"GrandpaNight.Cloth.PinMaskRoundTrips",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothPinMaskRoundTripsTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	UChaosClothAsset* Asset = LoadChecked<UChaosClothAsset>(*this, TEXT("cloth asset"), kClothAssetPath);
	if (!Asset)
	{
		return false;
	}
	if (Asset->GetNumClothSimulationModels() == 0)
	{
		AddError(TEXT("no simulation models; the pin mask cannot exist. See "
		              "AssetHasSimulationData."));
		return false;
	}

	const FName MapPin(TEXT("PinWeights"));
	const FName MapMaxDistance(TEXT("MaxDistance"));

	int32 FullyPinned = 0;
	int32 WithTethers = 0;
	int32 HardPins = 0;

	for (const TSharedRef<const FManagedArrayCollection>& C : GNClothTestPrivate::ConstColls(Asset))
	{
		UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		const int32 NumVerts = F.GetNumSimVertices3D();
		if (NumVerts == 0)
		{
			AddError(TEXT("a collection reports 0 sim vertices; every length check below would "
			              "pass vacuously. Fail loudly instead."));
			continue;
		}

		// THE GATE. Read the exact array the solver reads, at the exact place it bails.
		const TConstArrayView<float> MaxDist = F.GetWeightMap(MapMaxDistance);
		if (MaxDist.Num() == 0)
		{
			AddError(TEXT("no 'MaxDistance' weight map. ChaosClothConstraints.cpp:998-1002 "
			              "returns early and DISABLES the long-range constraint with no log "
			              "when this map is absent."));
		}
		else if (MaxDist.Num() != NumVerts)
		{
			AddError(FString::Printf(
				TEXT("'MaxDistance' has %d entries, NumSimVertices3D is %d. Same silent-disable, "
				     "this time on size (ChaosClothConstraints.cpp:999)."),
				MaxDist.Num(), NumVerts));
		}

		const TConstArrayView<float> Pin = F.GetWeightMap(MapPin);
		if (Pin.Num() != NumVerts)
		{
			AddError(FString::Printf(TEXT("'PinWeights' has %d entries, expected %d."),
			                          Pin.Num(), NumVerts));
			continue;
		}

		// CollectionClothFacade.h:120 -- tethers, i.e. what the pin actually became.
		const TConstArrayView<TArray<float>> TetherLen = F.GetTetherReferenceLength();

		for (int32 i = 0; i < NumVerts; ++i)
		{
			if (Pin[i] >= 1.0f - KINDA_SMALL_NUMBER)
			{
				++FullyPinned;
				// A fully pinned vertex must have a ZERO-length tether: that is what "pinned"
				// means to the solver. Anything else is a soft pin wearing a hard pin's name.
				if (TetherLen.IsValidIndex(i) && !TetherLen[i].IsEmpty() &&
				    TetherLen[i][0] <= 0.0f)
				{
					++HardPins;
				}
			}
			if (Pin[i] > 0.0f && TetherLen.IsValidIndex(i) && !TetherLen[i].IsEmpty())
			{
				++WithTethers;
			}
		}
	}

	AddInfo(FString::Printf(TEXT("fully pinned=%d  with tethers=%d  hard pins (len 0)=%d"),
	                        FullyPinned, WithTethers, HardPins));

	if (FullyPinned == 0)
	{
		AddError(TEXT("the pin mask round-tripped to ZERO fully-pinned vertices. The FBX "
		              "LayerElementColor did not survive the import, or the pin band (z "
		              "1.295..1.410 m) does not touch the sim mesh."));
	}
	if (HardPins == 0)
	{
		AddError(TEXT("no vertex has a zero-length tether. Pin weight 1.0 without a 0.0 "
		              "MaxDistance is a soft pin; the collar will still move."));
	}
	if (WithTethers == 0)
	{
		AddError(TEXT("TetherReferenceLength is empty everywhere: the pin weights were never "
		              "converted into tethers."));
	}
	return true;
}

// =====================================================================================
// 4. THE SUSPENSION FLAG ROUND-TRIPS  -- AND WHY IT MUST NOT USE IsSimulationSuspended()
//    Target: three ways the "sim only in frame" gate gets silently wrong.
//      (a) ClothComponent.cpp:112  IsSimulationSuspended() returns
//          bSuspendSimulation || !IsSimulationEnabled(), and IsSimulationEnabled()
//          (:115-120) is false when ClothSimulationProxy is invalid OR p.ClothPhysics is 0.
//          So a naive TestFalse(IsSimulationSuspended()) right after ResumeSimulation()
//          FAILS on any component whose proxy is not built yet -- and a test that fails for
//          that reason trains everyone to ignore it.
//      (b) G2 (SetEnableSimulation(false), ClothComponent.h:164) snaps to the skinned pose.
//      (c) A gate placed after AGNThreat::Tick's bEnabled early-out
//          (GNThreat.cpp:1340-1343) stops gating exactly when it matters.
//    This test constructs the component in isolation, so it needs no PIE.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothSuspensionFlagRoundTripsTest,
	"GrandpaNight.Cloth.SuspensionFlagRoundTrips",
	EAutomationTestFlags::EditorContext |
	EAutomationTestFlags::ProductFilter)

bool FGNClothSuspensionFlagRoundTripsTest::RunTest(const FString& Parameters)
{
	UChaosClothComponent* Comp = NewObject<UChaosClothComponent>(GetTransientPackage());
	if (!Comp)
	{
		AddError(TEXT("NewObject<UChaosClothComponent> returned null."));
		return false;
	}

	// Document the pre-condition rather than assert on it, because on a bare component with
	// no asset the proxy is legitimately absent.
	AddInfo(FString::Printf(
		TEXT("pre : IsSimulationEnabled=%s IsSimulationSuspended=%s "
		     "(a proxy-less component reads suspended regardless of the flag)"),
		Comp->IsSimulationEnabled() ? TEXT("true") : TEXT("false"),
		Comp->IsSimulationSuspended() ? TEXT("true") : TEXT("false")));

	// The round trip that is safe to assert: the two setters are one-bit writes
	// (ClothComponent.h:149 and :153) and must be observable as a change in the predicate,
	// whatever else the predicate ORs in.
	const bool bBefore = Comp->IsSimulationSuspended();
	Comp->SuspendSimulation();                                   // ClothComponent.h:149
	const bool bSuspended = Comp->IsSimulationSuspended();
	if (bSuspended != true)
	{
		AddError(TEXT("SuspendSimulation() did not make IsSimulationSuspended() true "
		              "(ClothComponent.h:149 vs ClothComponent.cpp:112)."));
	}
	Comp->ResumeSimulation();                                    // ClothComponent.h:153
	const bool bResumed = Comp->IsSimulationSuspended();
	if (bSuspended == bResumed)
	{
		AddError(TEXT("SuspendSimulation()/ResumeSimulation() did not change "
		              "IsSimulationSuspended(): the gate bit is not observable."));
	}

	AddInfo(FString::Printf(TEXT("post: before=%s suspended=%s resumed=%s"),
	                        bBefore ? TEXT("true") : TEXT("false"),
	                        bSuspended ? TEXT("true") : TEXT("false"),
	                        bResumed ? TEXT("true") : TEXT("false")));

	// And the counter-test: with p.ClothPhysics 0 the predicate reads suspended even after a
	// successful Resume. That is (a), demonstrated rather than described.
	if (IConsoleManager::Get().FindConsoleVariable(TEXT("p.ClothPhysics")))
	{
		AddInfo(TEXT("p.ClothPhysics exists, so (a) is demonstrable here: set it to 0 and this "
		             "predicate reports suspended regardless of the flag."));
	}
	else
	{
		AddInfo(TEXT("p.ClothPhysics is absent in this context; ClothComponent.cpp:119 then "
		             "treats it as enabled and (a) cannot fire here."));
	}
	return true;
}

// =====================================================================================
// 5. A STAGE THAT BUILDS NOTHING FAILS LOUDLY
//    This is the meta-test, and it is the one that stops the family of defects rather than
//    one instance of it.
//
//    Every one of these has happened in this project, and each looked like success:
//      * GN_Cloth.uasset -- a MATERIAL, accepted as "the project's cloth" for weeks.
//      * The settings page -- a single row labelled "Display Mode", no Back button.
//        AGENTS.md section 4.1: all 63 tests green while it shipped.
//      * The "100 tests, 100 pass" line -- superseded by 161 found / 156 pass / 5 fail.
//      * The 360 s OnNightSurvived receipt carried for two days that was a night with NO
//        player, because the win resolves on the clock.
//      * SetMaterial(0, m) through the component WORKS; the struct-write version returns
//        True and does nothing.
//      * connect_material_expressions returns a bare False on a pin-name miss, no
//        diagnostic -- and it read exactly like "the build did not apply".
//
//    So: feed the census a MATERIAL and require a hard failure. If this test ever passes
//    while the census shrugs, the census has learned to be quiet and the whole receipt
//    structure is worthless.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothCensusFailsLoudlyOnAMaterialTest,
	"GrandpaNight.Cloth.CensusFailsLoudlyOnAMaterial",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothCensusFailsLoudlyOnAMaterialTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	FString Failures;
	const FGNClothAuthorResult OnMaterial =
		UGNClothAuthorLibrary::CensusClothAsset(kMaterialPath);

	AddInfo(FString::Printf(TEXT("census(%s): bPassed=%s  failures=%s"),
	                        kMaterialPath,
	                        OnMaterial.bPassed ? TEXT("true") : TEXT("false"),
	                        *OnMaterial.Failures));

	// THE assertion: a material must NOT pass a cloth census.
	if (OnMaterial.bPassed)
	{
		AddError(TEXT("CensusClothAsset() returned success for GN_Cloth.uasset, which is a "
		              "UMaterial. A census that passes a material cannot distinguish a "
		              "configured cloth asset from a file whose name starts with GN_Cloth -- "
		              "which is the exact error this project's cloth work has made."));
	}

	// And it must SAY WHY, not just return false. A silent false is the bare-False defect
	// wearing a different hat.
	if (OnMaterial.Failures.IsEmpty())
	{
		AddError(TEXT("the census failed without recording a reason. A quiet failure is "
		              "indistinguishable from a crash, and this project has lost a phase to "
		              "each."));
	}

	// Every stage must carry a verdict. An empty stage list is how a run that did nothing
	// reports the same shape as a run that did everything.
	if (OnMaterial.Stages.Num() == 0)
	{
		AddError(TEXT("the census returned no stages at all."));
	}
	for (const FGNClothAuthorStage& S : OnMaterial.Stages)
	{
		if (S.Stage.IsEmpty())
		{
			AddError(TEXT("a stage exists with an empty name; the receipt is unreadable."));
		}
		if (!S.bPassed && S.Notes.IsEmpty())
		{
			AddError(FString::Printf(TEXT("stage '%s' failed with no note"), *S.Stage));
		}
	}

	// A path that does not exist must also fail loudly, not return an empty success.
	FString MissingFailures;
	const FGNClothAuthorResult OnNothing =
		UGNClothAuthorLibrary::CensusClothAsset(TEXT("/Game/GN_Character/CA_DoesNotExist"));
	if (OnNothing.bPassed || OnNothing.Failures.IsEmpty())
	{
		AddError(TEXT("the census did not fail loudly on a nonexistent path. A missing asset "
		              "that reads as success is how a phase writes 'done' with nothing on disk."));
	}
	return true;
}

// =====================================================================================
// 6. THE SOURCE SHEET IS WHAT THE ASSET WAS BUILT FROM
//    Target: the FBX round trip. get_bounds / get_triangle_count return STALE values on a
//    reused asset path, and import scale is 1.0 not 100 -- so a re-import that silently
//    kept the old bounds would produce a cloak 100x wrong, or one whose vertex colours
//    came from the previous file.
//    Reads the generator's receipt off disk. If the sidecar is gone, the asset cannot be
//    re-derived and this test says so.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothSimSheetProvenanceTest,
	"GrandpaNight.Cloth.SimSheetProvenance",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothSimSheetProvenanceTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	// The sidecar written by _staging/geo/gen_cloak_cloth_sim_2026.py. Same 4,586-vertex
	// sheet the asset was built from.
	//
	// D6 -- THE OLD PATH RESOLVED TO A DIRECTORY THAT DOES NOT EXIST. It was
	//   FString::Printf(TEXT("%s/../geo/GN_CloakCloth_sim.pin.json"), FPaths::ProjectContentDir())
	// and ProjectContentDir() is E:\GNight\Content\, so the product was E:\GNight\geo\...
	// MEASURED: `Test-Path E:\GNight\geo\GN_CloakCloth_sim.pin.json` -> False. The file is at
	// E:\GNight\_staging\geo\GN_CloakCloth_sim.pin.json, 606737 bytes. Because the load below
	// returned false and this function then returned false FIRST, the five content
	// assertions that follow were UNREACHABLE -- they were dead code that had never run and
	// could not have failed.
	//
	// ProjectDir() (not ProjectContentDir()) is the root the sidecar hangs off: one level up
	// from Content/, confirmed E:\GNight on this machine.
	//
	// FPaths::Combine, NOT the `FString operator/` that older UE code used: measured on this
	// build, UnrealString.h declares no operator/ at all (searched, zero hits), so a
	// `ProjectDir() / TEXT("_staging")` chain is a hard compile error here.
	const FString Sidecar = FPaths::Combine(FPaths::ProjectDir(), TEXT("_staging"),
	                                        TEXT("geo"),
	                                        TEXT("GN_CloakCloth_sim.pin.json"));
	FString Raw;
	if (!FFileHelper::LoadFileToString(Raw, *Sidecar))
	{
		AddError(FString::Printf(
			TEXT("cannot read %s. Without the sidecar the authored pin mask is lost and the "
			     "asset cannot be re-derived or checked."), *Sidecar));
		return false;
	}

	// ---- D7: parse the bounds, do not grep for them -------------------------------------
	// The old loop built a compact Needle and called AddInfo with it. TWO reasons that can
	// never have worked, both of which make a substring fix the wrong answer:
	//
	//   (a) The sidecar is PRETTY-PRINTED. Measured, the actual text is
	//        "bounds_cm_predicted": {
	//          "x": [
	//           -46.800000000000004,
	//           46.800000000000004
	//          ],
	// so a compact `"x": [-46.68, 46.8]` needle is absent from a 606,737-byte file no matter
	//   what the numbers are. Grepping for a layout the writer never emits is how a test
	//   passes by asserting nothing.
	//   (b) The literals are 3-SIG-FIG ROUNDINGS of the file. -46.68 is not what the file
	//   says (-46.800000000000004); 144.02 is not what the file says (144.0151). So even a
	//   compact form built from the right numbers would need the full double expansion, which
	//   is exactly what %g hides.
	//
	// So: a real JSON read. FJsonSerializer is in the Json module, which GrandpaNight.Build.cs
	// already names, and the comparison is a NUMERIC one against a tolerance, because the
	// generator's own numbers are float round-trips through a 4-decimal emit.
	TSharedPtr<FJsonObject> Root;
	const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Raw);
	if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
	{
		AddError(FString::Printf(
			TEXT("the sidecar at %s is not parseable JSON (%d chars). A sidecar that cannot be "
			     "parsed cannot be verified, and the bounds gate below is skipped -- say so "
			     "rather than pass quietly."), *Sidecar, Raw.Len()));
	}
	else
	{
		const TSharedPtr<FJsonObject>* Predicted = nullptr;
		if (!Root->TryGetObjectField(TEXT("bounds_cm_predicted"), Predicted) || !Predicted ||
		    !Predicted->IsValid())
		{
			AddError(TEXT("the sidecar has no bounds_cm_predicted object. Without it the "
			              "metres-to-centimetres conversion cannot be checked, and a cloak 100x "
			              "wrong is the failure that produces."));
		}
		else
		{
			// The predicted centimetre bounds, +/- 0.5 cm. Import scale is 1.0 (the
			// Interchange importer already converts m->cm); if the imported mesh measures
			// outside this band the UnitScaleFactor was not honoured.
			struct { const TCHAR* Axis; double Lo; double Hi; } Expected[] = {
				{ TEXT("x"), -46.68, 46.80 },
				{ TEXT("y"), -38.88, 38.88 },
				{ TEXT("z"),   3.22, 144.02 },
			};
			static constexpr double ToleranceCm = 0.5;

			for (const auto& E : Expected)
			{
				const TArray<TSharedPtr<FJsonValue>>* Pair = nullptr;
				if (!(*Predicted)->TryGetArrayField(E.Axis, Pair) || !Pair || Pair->Num() != 2)
				{
					AddError(FString::Printf(
						TEXT("bounds_cm_predicted.%s is missing or is not a 2-element array."),
						E.Axis));
					continue;
				}
				const double Got[2] = {
					(*Pair)[0]->AsNumber(), (*Pair)[1]->AsNumber()
				};
				const double Want[2] = { E.Lo, E.Hi };
				for (int32 End = 0; End < 2; ++End)
				{
					const double Delta = FMath::Abs(Got[End] - Want[End]);
					AddInfo(FString::Printf(
						TEXT("bounds_cm %s[%d] measured %.6f, expected %.6f, delta %.6f cm "
						     "(tolerance %.2f)"),
						E.Axis, End, Got[End], Want[End], Delta, ToleranceCm));
					if (Delta > ToleranceCm)
					{
						AddError(FString::Printf(
							TEXT("bounds_cm_predicted.%s[%d] is %.6f, expected %.6f -- off by "
							     "%.4f cm, past the %.2f cm tolerance. Import scale is 1.0 "
							     "because Interchange already converts m->cm; a bounds "
							     "readback outside this band means the FBX's UnitScaleFactor "
							     "was not honoured, and the cloak is the wrong size."),
							E.Axis, End, Got[End], Want[End], Delta, ToleranceCm));
					}
				}
			}

			// The negative half, and the reason this is a test rather than a comment: assert
			// that the compact form the old code searched for is ABSENT. If someone
			// re-minifies the generator, the compact form starts matching and this fires --
			// at which point the grep above would be asserting against the file's layout
			// again, and this assertion is the tripwire for that.
			for (const auto& E : Expected)
			{
				const FString Compact = FString::Printf(TEXT("\"%s\": [%.6g, %.6g]"),
				                                        E.Axis, E.Lo, E.Hi);
				if (Raw.Contains(Compact))
				{
					AddError(FString::Printf(
						TEXT("the sidecar now contains the COMPACT form \"%s\". This test reads "
						     "the JSON, not the layout, so this is harmless -- but it means "
						     "the generator's formatting changed, and any other check that "
						     "greps for compact JSON has just gone quietly false."),
						*Compact));
				}
			}
		}
	}

	if (Raw.Contains(TEXT("\"is_chaos_cloth_asset\"")))
	{
		AddError(TEXT("the sidecar contains a cloth-asset flag; it is supposed to describe "
		              "geometry only."));
	}
	if (!Raw.Contains(TEXT("\"fully_pinned\"")))
	{
		AddError(TEXT("the sidecar has no fully_pinned count; the pin mask cannot be verified."));
	}
	if (!Raw.Contains(TEXT("AUTHORED IN-PROJECT")))
	{
		// Provenance is a hard requirement in this project (WAVE_BRIEF section 5): a free
		// giveaway under a marketplace EULA is still a licence, and the licence is read
		// BEFORE insertion, not after.
		AddError(TEXT("the sidecar carries no licence line. If this sheet ever stops being "
		              "authored in-project, the licence must be recorded here before the asset "
		              "is rebuilt, not after."));
	}
	if (!Raw.Contains(TEXT("\"nonmanifold_edges\": 0")))
	{
		AddError(TEXT("the sheet reports non-manifold edges. A cloth sheet with a non-manifold "
		              "edge has no consistent interior and the solver will not converge."));
	}
	return true;
}

#endif  // WITH_DEV_AUTOMATION_TESTS
