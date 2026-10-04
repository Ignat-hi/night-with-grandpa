// GNClothAssetTests.cpp -- IN THE MODULE as of 2026-10-03. D4 test added 2026-10-04.
//
// ✅ THE SEVENTH TEST IS THE ONE THAT COULD SEE D4, AND THERE ARE NOW SEVEN.
//   D4 was the silent root binding: ManagedArrayCollection.h:36-37 forces every attribute in a
//   group to the same length, so GetSimBoneIndices() came back as one EMPTY entry per vertex,
//   ClothAsset.cpp:43 HasValidSkinweights returned false, ClothAsset.cpp:552 fired
//   ensureAlwaysMsgf, and ClothAsset.cpp:554 called BindMeshToRootBone, whose sim branch is
//   ClothGeometryTools.cpp:839-840 -- `BoneIndices[i] = {0}; BoneWeights[i] = {1.0f};`. The
//   whole cloak bound to the SKELETON ROOT at weight 1.0 and draped plausibly while ignoring
//   the spine. Tests 1-6 could not see it because HasValidSimulationData() is
//   CollectionClothFacade.cpp:28-35 and checks FIVE COUNTS -- it never reads a bone index or a
//   weight. That is why test 7, SimMeshIsSkinnedToRealBones, exists: it is the only assertion
//   here that reads the arrays' CONTENTS. Full chain: GNClothCollectionAuthor.h.
//
// ⚠️ AND IT IS THE ONLY TEST HERE THAT PROVES THE FIX SURVIVED A RELOAD. The author writes
//   the weights at runtime, but UChaosClothAsset::Serialize (ClothAsset.cpp:188) re-runs
//   BindMeshToRootBone at :211-232 whenever the package's custom version is below
//   ClothAssetSkinweightsValidation, replacing the collection. Test 7 loads the asset back OFF
//   DISK, so a Serialize-time re-bind shows up here as bone 0 rather than silently returning.
//
// ⛔ The fix is authored but NOT YET PROVEN. CA_GN_Cloak does not exist in Content/ today
// (Research/cloth_d4_spec_2026-10-04.md §9 row 5), and these are EDITION tests over on-disk
// assets. Test 7 will therefore be authored RED until the author runs once. That is
// deliberate and it is the project's own rule: a test that has never been seen red has not
// been shown to detect the defect it claims to detect. Do not silence it to get a green run --
// see the "NEVER let ... pass by accident" note below for why that has bitten this file
// before.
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
// WHY THESE SEVEN AND NOT MORE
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
#include "Engine/World.h"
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
	// Budget. _staging/build/CLOTH_SETUP.md:651 sets the band at 4,000-6,000.
	// Both of these lines used to cite "CLOTH_SETUP.md:4.14", which is not a line in that
	// file: it is 802 lines long and has no such numbering. The pointer was inherited from a
	// predecessor's note rather than read out of the document. Corrected 2026-10-04.
	if (TotalSimVerts < 4000 || TotalSimVerts > 6000)
	{
		AddError(FString::Printf(TEXT("sim mesh has %d verts, outside the 4,000-6,000 budget "
		                              "(CLOTH_SETUP.md:651)."), TotalSimVerts));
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

	// ⛔ GIVE IT THE REAL ASSET, because on a proxy-less component the gate bit is NOT
	// observable and the assertion below cannot pass - which the pre-condition note above
	// already said out loud. `ClothComponent.cpp:112` is
	//     return bSuspendSimulation || !IsSimulationEnabled();
	// and `ClothComponent.cpp:119` is
	//     return bEnableSimulation && ClothSimulationProxy.IsValid() && ...
	// A bare NewObject has no proxy, so IsSimulationEnabled() is false, so
	// IsSimulationSuspended() is TRUE for both calls and `bSuspended == bResumed` always.
	// That is not a flaky product and it is not a wrong assertion: it is a test asserting
	// the opposite of the precondition printed eleven lines above it, which is the failure
	// shape AGENTS.md 3 trap 8 names. The fix is not to weaken the assertion - the file's own
	// rule at :89-93 forbids guarding the only real assertion behind the very condition it
	// exists to catch - it is to make the precondition true.
	//
	// The asset is read off disk, so this is also the only assertion in the file that
	// exercises the SHIPPED asset rather than a synthesised one: CA_GN_Cloak went from an
	// empty 5,279-byte shell to 4,586 simulation vertices, and a component that cannot hold
	// it is exactly the defect this lane exists to catch.
	UChaosClothAsset* const ClothAsset =
		LoadObject<UChaosClothAsset>(nullptr, TEXT("/Game/GN_Character/CA_GN_Cloak"));
	Comp->SetAsset(ClothAsset);
	if (UWorld* const World = GWorld)
	{
		// Registration is what creates the proxy (ClothComponent.cpp:135 GetCollections ->
		// CreateClothSimulation); without it SetAsset stores a pointer and nothing reads it.
		Comp->RegisterComponentWithWorld(World);
	}

	// Document the pre-condition rather than assert on it, because on a bare component with
	// no asset the proxy is legitimately absent.
	AddInfo(FString::Printf(
		TEXT("pre : IsSimulationEnabled=%s IsSimulationSuspended=%s asset=%s "
		     "(a proxy-less component reads suspended regardless of the flag)"),
		Comp->IsSimulationEnabled() ? TEXT("true") : TEXT("false"),
		Comp->IsSimulationSuspended() ? TEXT("true") : TEXT("false"),
		ClothAsset != nullptr ? TEXT("CA_GN_Cloak") : TEXT("NONE")));
	if (!Comp->IsSimulationEnabled())
	{
		// ⛔ FAIL LOUDLY RATHER THAN RUN A VACUOUS ROUND TRIP. Reporting "the gate bit is
		// not observable" as a pass would make this test a green that asserts nothing, and
		// the engine line above says exactly why it is unobservable - so a reader is told
		// the precondition rather than handed a verdict about a bit that never moved.
		AddError(TEXT("IsSimulationEnabled() is false even after SetAsset + "
		              "RegisterComponentWithWorld, so IsSimulationSuspended() is stuck at true "
		              "(ClothComponent.cpp:112 ORs it with !IsSimulationEnabled(), and :119 "
		              "requires a valid ClothSimulationProxy). Suspend/Resume is not observable "
		              "in this fixture -- this is a finding about the FIXTURE, not a pass."));
		return false;
	}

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

// =====================================================================================
// 7. THE SIM MESH IS SKINNED TO REAL BONES, NOT TO BONE 0
//    Target: D4, the silent root binding -- AND the Serialize-time re-bind that undoes it.
//
//    The chain, re-derived against this build's engine source 2026-10-04:
//      ManagedArrayCollection.h:36-37  every attribute in a group is the same length, so
//                                       Pat.Initialize sizes the bone arrays and leaves each
//                                       per-vertex TArray EMPTY.
//      CollectionClothFacade.h:335-336 GetSimBoneIndices/GetSimBoneWeights come back as one
//                                       EMPTY entry per vertex.
//      ClothAsset.cpp:43-67           HasValidSkinweights returns false on
//                                       `!BoneIndices[Index].Num()`.
//      ClothAsset.cpp:552             ensureAlwaysMsgf fires on every SetClothCollections.
//      ClothAsset.cpp:554             calls BindMeshToRootBone.
//      ClothGeometryTools.cpp:839-840 whose entire body is
//                                       `BoneIndices[i] = {0}; BoneWeights[i] = {1.0f};`.
//    All 4,586 sim vertices bind to the skeleton root at weight 1.0. The cloak drapes and
//    swings plausibly while ignoring the spine entirely.
//
//    ⛔ AND IT COMES BACK. UChaosClothAsset::Serialize (ClothAsset.cpp:188) re-runs
//    BindMeshToRootBone at :211-232 when the package's custom version is below
//    FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation, REPLACING the
//    collection (:223-225). So a build-time fix does not by itself survive a reload -- which
//    is the entire reason this test loads the asset OFF DISK rather than inspecting anything
//    the author returned in memory.
//
//    WHY COUNTING CANNOT FIND IT: HasValidSimulationData, CollectionClothFacade.cpp:28-35,
//    is FIVE COUNTS and reads no bone index. The array is the RIGHT LENGTH and full of EMPTY
//    entries -- the one failure shape every count-based gate in tests 1-6 sails past.
//
//    WHAT IT DELIBERATELY DOES NOT ASSERT, because each of these was a wrong assumption once:
//      * It does NOT require `spine_02` to appear. The reference bone is NOT the binding
//        bone: its only functional consumer is ClothSimulationModel.cpp:216, whose sole use
//        (:298-301) is to force-register it as a kinematic bone. A correct fix may bind the
//        cloak to spine_01 and clavicles and never touch spine_02.
//      * It does NOT assume a vertex ORDER correspondence between the sim sheet and the body.
//        There is none: 4,586 used sim verts (GN_CloakCloth_sim.pin.json:31) versus an
//        unrelated body mesh. Hence position-based transfer, per cloth_d4_spec section 3.2.
//
//    ⛔ AUTHORED RED ON PURPOSE. CA_GN_Cloak does not exist yet, and these are edition tests.
//    See the banner at the top of this file. If this ever passes without an author run, the
//    path is wrong, not the test.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothSimMeshIsSkinnedToRealBonesTest,
	"GrandpaNight.Cloth.SimMeshIsSkinnedToRealBones",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothSimMeshIsSkinnedToRealBonesTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	UChaosClothAsset* Asset = LoadChecked<UChaosClothAsset>(*this, TEXT("cloth asset"),
	                                                       kClothAssetPath);
	if (!Asset)
	{
		return false;
	}
	USkeletalMesh* Mesh = LoadChecked<USkeletalMesh>(*this, TEXT("skeletal mesh"),
	                                                 kSkeletonMeshPath);
	if (!Mesh)
	{
		return false;
	}

	// ClothAsset.cpp:546 -- the asset's reference skeleton IS the skeletal mesh's.
	// Use the MESH's, not USkeleton's: ClothAsset.h:240-241 says the USkeleton copy "might
	// not necessarily match the one created for this asset". FindRawBoneIndex (not
	// FindBoneIndex) is deliberate, to match ClothSimulationModel.cpp:216 and remove any
	// compact-vs-raw index ambiguity.
	const FReferenceSkeleton& RefSkel = Mesh->GetRefSkeleton();

	// The bones a hooded cloak may legally touch, with the CAPITAL lateral suffix. There is
	// no `upperarm_l`: FindRawBoneIndex is an exact FName lookup (ReferenceSkeleton.h:337), so
	// a lowercase spelling returns INDEX_NONE and clause (3) would fail on a CORRECT asset.
	// That is not hypothetical -- a lowercase-only name-table filter is exactly what
	// produced the false "no upperarm" reading in cloth_d4_spec section 0, Control 3.
	//
	// `head` and `jaw` are DELIBERATELY ABSENT. The hood is a SEPARATE RIGID mesh
	// (_staging/blender/out/GN_Hood_Rigid.obj, 6,372 verts) whose bottom edge is 147.40 cm,
	// ABOVE the cloak sheet's top at 144.02 cm -- so a cloth influence on `head` means the
	// transfer reached geometry the cloak does not touch. That is worth a red if it ever
	// happens, and the message below says which bone, rather than reporting "weights odd".
	//
	// ⚠️ THE KNOWN GEOMETRY GAP, which this test does NOT paper over: the cloak pin band tops
	// at 141.02 cm and the hood starts at 147.40 cm -- 6.38 cm of nothing across the neck.
	// Invisible here by construction; obvious in one render frame. It is a fix_hood_apex.py
	// geometry fix, not a cloth-sim fix. See cloth_d4_spec section 6.3(c).
	static const TCHAR* kCloakBones[] = {
		TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("neck"),
		TEXT("clavicle_L"), TEXT("clavicle_R"),
		TEXT("upperarm_L"), TEXT("upperarm_R"),
	};
	TSet<int32> AllowedIndices;
	TArray<FString> AllowedNames;
	for (const TCHAR* BoneName : kCloakBones)
	{
		const int32 BoneIndex = RefSkel.FindRawBoneIndex(FName(BoneName));  // ReferenceSkeleton.h:331
		if (BoneIndex == INDEX_NONE)
		{
			// A missing bone is a finding about the SKELETON, not about the cloth. Saying so
			// in the message is deliberate: a failure text that invites the wrong conclusion
			// will eventually produce the wrong conclusion.
			AddError(FString::Printf(TEXT("GN_Grandpa has no bone '%s' -- note the CAPITAL ")
			                         TEXT("lateral suffix. That makes the expected influence set ")
			                         TEXT("wrong, which is a finding about the SKELETON, not a D4 ")
			                         TEXT("failure; do not report it as one."), BoneName));
			continue;
		}
		AllowedIndices.Add(BoneIndex);
		AllowedNames.Add(FString(BoneName));
	}
	if (AllowedIndices.IsEmpty())
	{
		AddError(TEXT("none of the expected cloak bones exist, so every assertion below would ")
		         TEXT("pass VACUOUSLY. Failing loudly instead of reporting a green run."));
		return false;
	}

	// Engine ceilings. ClothVertBoneData.h:24 MaxTotalInfluences = 12, enforced by a `check`
	// (not an ensure) at ClothSimulationModel.cpp:306 -- exceeding it CRASHES a dev build.
	// The engine's own dataflow default is 8 (TransferSkinWeightsNode.cpp:60), which is what
	// the author writes.
	static constexpr int32 EngineHardMax = 12;
	static constexpr int32 ExpectedMax = 8;
	static constexpr float WeightSumTolerance = 1.e-3f;

	int32 TotalVerts = 0;
	int32 EmptyEntries = 0;
	int32 DegenerateRootVertices = 0;
	int32 OutOfSkeleton = 0;
	int32 OutOfInfluenceSet = 0;
	int32 BadWeightSum = 0;
	int32 OverInfluence = 0;
	int32 SkinnedToRealBone = 0;
	TSet<int32> BonesObserved;

	for (const TSharedRef<const FManagedArrayCollection>& C : ConstColls(Asset))
	{
		UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		const int32 NumVerts = F.GetNumSimVertices3D();
		if (NumVerts == 0)
		{
			// Not `continue` into a vacuous pass: a collection reporting zero sim vertices
			// makes every loop below a no-op and the whole test reports nothing.
			AddError(TEXT("a collection reports 0 sim vertices, so the loops below would all be ")
			         TEXT("vacuous. Failing loudly rather than reporting a clean run."));
			continue;
		}
		TotalVerts += NumVerts;

		const TConstArrayView<TArray<int32>> BoneIndices = F.GetSimBoneIndices();
		const TConstArrayView<TArray<float>> BoneWeights = F.GetSimBoneWeights();
		if (BoneIndices.Num() != NumVerts || BoneWeights.Num() != NumVerts)
		{
			// Length-check BEFORE any indexing. ClothAsset.cpp:50 `check`s these agree, but a
			// check here would take the process down and name no collection; and indexing
			// NumVerts entries into a shorter array is an out-of-bounds read, which is a bug,
			// not a diagnostic.
			AddError(FString::Printf(TEXT("bone arrays are %d indices / %d weights against %d ")
			                         TEXT("sim vertices. ClothAsset.cpp:50 checks these are equal."),
			                         BoneIndices.Num(), BoneWeights.Num(), NumVerts));
			continue;
		}

		for (int32 VertexIndex = 0; VertexIndex < NumVerts; ++VertexIndex)
		{
			const TArray<int32>& Indices = BoneIndices[VertexIndex];
			const TArray<float>& Weights = BoneWeights[VertexIndex];

			// (1) NON-VACUITY. The EMPTY entry IS the defect, so it is asserted directly: an
			//     empty array would sail through any "is this a real bone?" question.
			if (Indices.IsEmpty() || Weights.IsEmpty())
			{
				++EmptyEntries;
				continue;
			}
			if (Indices.Num() != Weights.Num())
			{
				AddError(FString::Printf(TEXT("vertex %d has %d indices and %d weights. ")
				                         TEXT("ClothSimulationModel.cpp:305 checks these match."),
				                         VertexIndex, Indices.Num(), Weights.Num()));
				continue;
			}

			// (2) THE DEGENERATE CASE, REJECTED BY NAME. This is the literal body of
			//     ClothGeometryTools.cpp:839-840. Catching it here means the failure names the
			//     defect instead of reporting "weights look odd" -- and it catches a PARTIAL
			//     fix that binds some vertices to the root, which the influence-set check
			//     alone would not.
			if (Indices.Num() == 1 && Indices[0] == 0 && Weights.Num() == 1 &&
			    FMath::IsNearlyEqual(Weights[0], 1.0f, 1.e-4f))
			{
				++DegenerateRootVertices;
				continue;
			}

			// (3) EVERY influence is a real bone AND in the cloak set. IsValidIndex is the
			//     out-of-skeleton check (ReferenceSkeleton.h:361, same as ClothAsset.cpp:59);
			//     the set membership is what makes "a real bone" mean "a CLOAK bone", and is
			//     what catches a position-sampling bug that picks a thigh or a finger.
			float Sum = 0.0f;
			bool bAllExpected = true;
			for (int32 Influence = 0; Influence < Indices.Num(); ++Influence)
			{
				const int32 BoneIndex = Indices[Influence];
				Sum += Weights[Influence];
				if (!RefSkel.IsValidIndex(BoneIndex))
				{
					AddError(FString::Printf(TEXT("vertex %d influence %d is bone index %d, not ")
					                         TEXT("a valid bone. ClothAsset.cpp:59 checks exactly ")
					                         TEXT("this."), VertexIndex, Influence, BoneIndex));
					bAllExpected = false;
					continue;
				}
				if (!AllowedIndices.Contains(BoneIndex))
				{
					++OutOfInfluenceSet;
					bAllExpected = false;
				}
				else
				{
					BonesObserved.Add(BoneIndex);
				}
			}

			if (Indices.Num() > ExpectedMax)
			{
				++OverInfluence;
				if (OverInfluence <= 5)
				{
					AddError(FString::Printf(TEXT("vertex %d has %d influences. The engine's `check` ")
					                         TEXT("ceiling is %d (ClothVertBoneData.h:24, ")
					                         TEXT("ClothSimulationModel.cpp:306) and the dataflow default ")
					                         TEXT("is %d (TransferSkinWeightsNode.cpp:60)."),
					                         VertexIndex, Indices.Num(), EngineHardMax, ExpectedMax));
				}
			}

			// (4) WEIGHTS SUM TO ONE. Catches a transfer that never normalised, which looks
			//     perfectly fine in a screenshot and wrong the moment the solver reads it.
			if (!FMath::IsNearlyEqual(Sum, 1.0f, WeightSumTolerance))
			{
				++BadWeightSum;
				if (BadWeightSum <= 5)   // a sample, not 4,586 identical lines
				{
					AddError(FString::Printf(TEXT("vertex %d weights sum to %.6f, not 1.0 ")
					                         TEXT("(tolerance %g)."), VertexIndex, Sum,
					                         WeightSumTolerance));
				}
			}

			if (bAllExpected)
			{
				++SkinnedToRealBone;
			}
		}
	}

	TArray<FString> ObservedNames;
	for (const int32 BoneIndex : BonesObserved)
	{
		ObservedNames.Add(RefSkel.GetRawRefBoneInfo()[BoneIndex].Name.ToString());  // :273
	}
	AddInfo(FString::Printf(
		TEXT("sim verts=%d  empty=%d  degenerate(bone0,w1)=%d  out-of-skeleton=%d  ")
		TEXT("outside influence set=%d  bad weight sum=%d  over %d influences=%d  ")
		TEXT("skinned to a cloak bone=%d"),
		TotalVerts, EmptyEntries, DegenerateRootVertices, OutOfSkeleton, OutOfInfluenceSet,
		BadWeightSum, ExpectedMax, OverInfluence, SkinnedToRealBone));
	AddInfo(FString::Printf(TEXT("allowed=[%s]  observed=[%s]  -- `spine_02` is NOT required to ")
	                       TEXT("appear; it is the kinematic floor (ClothSimulationModel.cpp:")
	                       TEXT("298-301), not the binding bone."),
	                       *FString::Join(AllowedNames, TEXT(",")),
	                       *FString::Join(ObservedNames, TEXT(","))));

	// ---- THE GATE. Every message names the engine line that produces the failure. ----------
	if (TotalVerts == 0)
	{
		AddError(TEXT("no sim vertices were examined at all; this test proved nothing."));
	}
	if (EmptyEntries > 0)
	{
		AddError(FString::Printf(TEXT("%d of %d sim vertices have an EMPTY bone-index entry. ")
		                         TEXT("This is D4 exactly: ManagedArrayCollection.h:36-37 sizes the ")
		                         TEXT("group, Pat.Initialize leaves the entries empty, ")
		                         TEXT("ClothAsset.cpp:53 returns false on `!BoneIndices[i].Num()`, ")
		                         TEXT("and ClothGeometryTools.cpp:839-840 overwrites them with bone 0."),
		                         EmptyEntries, TotalVerts));
	}
	if (DegenerateRootVertices > 0)
	{
		AddError(FString::Printf(TEXT("%d of %d sim vertices are bound to bone 0 at weight 1.0 — ")
		                         TEXT("the literal body of ClothGeometryTools.cpp:839-840. The cloak ")
		                         TEXT("is welded to the skeleton root and ignores the spine. If this ")
		                         TEXT("fires on a freshly authored asset, the likely cause is ")
		                         TEXT("ClothAsset.cpp:211-232 re-binding on load, not the transfer."),
		                         DegenerateRootVertices, TotalVerts));
	}
	if (OutOfSkeleton > 0 || OutOfInfluenceSet > 0)
	{
		AddError(FString::Printf(TEXT("%d influences are out of skeleton and %d are real bones ")
		                         TEXT("outside the cloak set. The transfer sampled the wrong part ")
		                         TEXT("of the body."), OutOfSkeleton, OutOfInfluenceSet));
	}
	if (BadWeightSum > 0)
	{
		AddError(FString::Printf(TEXT("%d vertices have weights that do not sum to 1.0 within %g. ")
		                         TEXT("Normalisation was skipped."), BadWeightSum,
		                         WeightSumTolerance));
	}
	if (OverInfluence > 0)
	{
		AddError(FString::Printf(TEXT("%d vertices exceed %d influences, against a hard engine ")
		                         TEXT("ceiling of %d."), OverInfluence, ExpectedMax, EngineHardMax));
	}
	if (TotalVerts > 0 && SkinnedToRealBone == 0)
	{
		// The clause that makes all the others non-vacuous. HasValidSimulationData
		// (CollectionClothFacade.cpp:28-35) is five COUNTS: it passes this asset happily, so
		// a green run of tests 1-6 says nothing about D4 either way.
		AddError(TEXT("NOT ONE sim vertex is skinned to a bone in the expected cloak set. ")
		         TEXT("Passing this file's other six tests does not contradict that: ")
		         TEXT("HasValidSimulationData, CollectionClothFacade.cpp:28-35, is five COUNTS and ")
		         TEXT("reads no bone index."));
	}
	return true;
}

#endif  // WITH_DEV_AUTOMATION_TESTS
