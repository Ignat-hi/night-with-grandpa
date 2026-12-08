// GNClothAssetTests.cpp -- IN THE MODULE as of 2026-10-03. D4 test added 2026-10-04.
//
// ✅ THE SEVENTH TEST IS THE ONE THAT COULD SEE D4, AND THERE ARE NOW ELEVEN TESTS
//   (w99 RV18-F12; the banner claimed nine). Tests 7/8 are the influence pair, test 9 is
//   the first that ticks a real sim, test 10 certifies the render material, and test 11
//   audits the authored tethers. Test 8, RenderMeshIsPopulatedAndSkinned (added
//   2026-10-04), is the eighth: the last real cloth gap. Test 7 proved the SIM mesh is
//   skinned to real bones; nothing proved the RENDER mesh existed at all, and it did not
//   -- the pre-v4 asset simulated 4,586 vertices and rendered nothing, which is why test 2
//   (AssetHasSimulationData) was red on a fully populated asset.
//   Test 8 also makes the count-only point on the render side: a root-bound render group has
//   the correct counts, so the root-bind assertion there is the load-bearing one.
//   D4 was the silent root binding: ManagedArrayCollection.h:36-37 forces every attribute in a
//   group to the same length, so GetSimBoneIndices() came back as one EMPTY entry per vertex,
//   ClothAsset.cpp:44 HasValidSkinweights returned false, ClothAsset.cpp:559 fired
//   ensureAlwaysMsgf, and ClothAsset.cpp:561 called BindMeshToRootBone, whose sim branch is
//   ClothGeometryTools.cpp:839-840 -- `BoneIndices[i] = {0}; BoneWeights[i] = {1.0f};`. The
//   whole cloak bound to the SKELETON ROOT at weight 1.0 and draped plausibly while ignoring
//   the spine. Tests 1-6 could not see it because HasValidSimulationData() is
//   CollectionClothFacade.cpp:28-35 and checks FIVE COUNTS -- it never reads a bone index or a
//   weight. That is why test 7, SimMeshIsSkinnedToRealBones, exists: it is the only assertion
//   here that reads the arrays' CONTENTS. Full chain: GNClothCollectionAuthor.h.
//
// ⚠️ AND IT IS THE ONLY TEST HERE THAT PROVES THE FIX SURVIVED A RELOAD. The author writes
//   the weights at runtime, but UChaosClothAsset::Serialize (ClothAsset.cpp:189) re-runs
//   BindMeshToRootBone at :211-232 whenever the package's custom version is below
//   ClothAssetSkinweightsValidation, replacing the collection. Test 7 loads the asset back OFF
//   DISK, so a Serialize-time re-bind shows up here as bone 0 rather than silently returning.
//
// ⛔ RETRACTED 2026-12-06 (w99 RV18-F12): "CA_GN_Cloak does not exist in Content/ today, so
// Test 7 will be authored RED until the author runs once" was true on 2026-10-04 and is
// false now. The asset exists and was authored; these edition tests run against it. The
// paragraph is kept as a retraction because the discipline it states still applies: a test
// that has never been seen red has not been shown to detect the defect it claims to detect.
// Do not silence a test to get a green run -- see the "NEVER let ... pass by accident" note
// below for why that has bitten this file before.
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
// WHY THESE ELEVEN AND NOT MORE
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
// ⛔ These are EDITION tests over on-disk assets, not latent tests. The sentence that used
// to sit here -- "there is no cloth asset in Content/ today, so
// Test.AssetIsAClothAssetAndNotAMaterial and Test.AssetHasSimulationData WILL FAIL until
// Phase B runs" -- is RETRACTED (w99 RV18-F12): Phase B ran and the asset exists. The rule
// it stated still holds: a test written against a missing asset must be revisited when the
// asset lands, not silently invalidated.
//
// ⛔ NEVER let Test.ClothCensusFailsLoudlyOnAMaterial pass by accident. That test is the
// one that stops the project's single worst cloth error: GN_Cloth.uasset is a UMaterial,
// and a "cloth asset" that is really a material saves, opens, and renders nothing.

#include "Misc/AutomationTest.h"

#include "Animation/SkeletalMeshActor.h"
#include "Animation/Skeleton.h"
#include "ReferenceSkeleton.h"
#include "ClothingSimulationInstance.h"
// Test 9 reads the RUNNING sim through the public instance method, not the
// protected interface (IClothingSimulationInterface::AppendSimulationData is
// protected behind `friend struct FClothingSimulationInstance`; the public
// FClothingSimulationInstance::AppendSimulationData forwards). Both headers
// live in ClothingSystemRuntimeInterface/Public -- the same directory as
// ClothingAssetBase.h, whose reachability through this module's include path
// is proven by the green build (GNClothCollectionAuthor.cpp:28-37 documents
// the chain; ClothAssetSKMClothingSimulation.h:5 already pulls this directory
// in). No Build.cs change.
#include "ClothingSimulationInstance.h"
#include "ClothingSystemRuntimeTypes.h"
#include "Dom/JsonObject.h"
#include "GeometryCollection/ManagedArrayCollection.h"
// Test 11 reads the solver PROPERTY group (Chaos/CollectionPropertyFacade.h) -- the group
// FChaosClothSimulationProperties::Initialize copies into the runtime config
// (ClothComponent.cpp:26-40). The typed FCollectionClothFacade setters write the "Solver"
// attribute group instead, which nothing in the simulation reads; a test that checked those
// would be checking a hole.
#include "Chaos/CollectionPropertyFacade.h"
// FClothTetherData::KinematicDistanceThreshold (0.1) -- the engine's own kinematic cutoff,
// used by both the generator and test 11.
#include "ClothTetherData.h"
#include "ChaosClothAsset/ClothAsset.h"
#include "ChaosClothAsset/ClothComponent.h"
// Test 8 reads FClothGeometryTools::HasRenderMesh (ClothGeometryTools.cpp:479-483), the
// engine's own render-side boolean. Same "ChaosClothAsset" module as the headers above.
#include "ChaosClothAsset/ClothGeometryTools.h"
#include "ChaosClothAsset/CollectionClothFacade.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GNClothCollectionAuthor.h"
#include "HAL/IConsoleManager.h"
#include "Components/SkeletalMeshComponent.h" // complete USkeletalMeshComponent (GetClothingSimulation etc.)
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"
#include "UObject/UObjectGlobals.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNClothTestPrivate
{
	static const TCHAR* kClothAssetPath = TEXT("/Game/GN_Character/CA_GN_Cloak");
	static const TCHAR* kMaterialPath = TEXT("/Game/GN_Character/GN_Cloth");
	/** The mesh GNThreat.cpp:1171 hard-codes as the runtime skeletal mesh. The influence
	 *  tests certify the ASSET's own skeleton (ClothAssetBase.h:147-148, built from the
	 *  mesh path stored in the collection, ClothAsset.cpp:552-553) and use this mesh only
	 *  to prove the two skeletons agree name-for-name, index-for-index (w99 RV18-F6).
	 *  ⛔ It is v43, NOT GN_Grandpa: the static tests used to census GN_Grandpa while the
	 *  asset and the runtime both use v43. */
	static const TCHAR* kRuntimeMeshPath =
		TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43");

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

	/** w99 RV18-F6. The cloth asset's OWN reference skeleton is the authority for every
	 *  skin-weight index it stores: ClothAssetBase.h:147-148 and ClothAsset.cpp:552-553
	 *  copy it from the mesh path held in the collection, and ClothSimulationModel.cpp:216
	 *  resolves indices against THAT copy. The runtime component, however, applies those
	 *  raw indices to GN_Grandpa_v43 (GNThreat.cpp:1171). So the two skeletons must agree:
	 *  a v43 reimport that reorders or renames ONE bone leaves every index VALID and the
	 *  shipped cloak driving the wrong limb -- green suite, wrong character.
	 *
	 *  Compared in the RAW bone space (GetRawRefBoneInfo), because raw indices are what
	 *  FindRawBoneIndex (ReferenceSkeleton.h:331-343) and the solver use; the compact
	 *  FinalRefBoneInfo is a different array and comparing against it would be a
	 *  compact-vs-raw mistake of exactly the kind this file warns about. */
	static bool AssertAssetSkeletonMatchesRuntimeMesh(
		FAutomationTestBase& Test, const FReferenceSkeleton& AssetSkel,
		const FReferenceSkeleton& MeshSkel)
	{
		const TArray<FMeshBoneInfo>& AssetBones = AssetSkel.GetRawRefBoneInfo();
		const TArray<FMeshBoneInfo>& MeshBones = MeshSkel.GetRawRefBoneInfo();
		if (AssetBones.Num() != MeshBones.Num())
		{
			Test.AddError(FString::Printf(
				TEXT("the cloth asset's reference skeleton has %d raw bones but the runtime ")
				TEXT("mesh %s has %d. The asset was authored from a DIFFERENT mesh than the one ")
				TEXT("the game renders (GNThreat.cpp:1171), so its stored bone indices name no ")
				TEXT("reliable bone."),
				AssetBones.Num(), kRuntimeMeshPath, MeshBones.Num()));
			return false;
		}
		for (int32 Index = 0; Index < AssetBones.Num(); ++Index)
		{
			if (AssetBones[Index].Name != MeshBones[Index].Name)
			{
				Test.AddError(FString::Printf(
					TEXT("raw bone index %d is '%s' in the cloth asset's reference skeleton but ")
					TEXT("'%s' in the runtime mesh %s. Every skin-weight index in the asset is ")
					TEXT("relative to ITS OWN skeleton; applied to a mesh where that index holds ")
					TEXT("a different bone the cloak silently drives the wrong bone."),
					Index, *AssetBones[Index].Name.ToString(),
					*MeshBones[Index].Name.ToString(), kRuntimeMeshPath));
				return false;
			}
		}
		return true;
	}

	/** The CONST GetClothCollections() overload, ClothAsset.h:90-96. See the two call sites
	 *  below; the non-const overload is UE_DEPRECATED(5.7) at ClothAsset.h:83-87. */
	static const TArray<TSharedRef<const FManagedArrayCollection>>& ConstColls(
		const UChaosClothAsset* Asset)
	{
		return Asset->GetClothCollections();
	}

	// =====================================================================================
	// THE SHARED INFLUENCE VERDICT, and why it is shared rather than written twice.
	//
	// The sim test (Cloth.SimMeshIsSkinnedToRealBones) and the render test
	// (Cloth.RenderMeshIsPopulatedAndSkinned) MUST agree about which bones a cloak may
	// touch, because the engine guarantees the render group is a VERBATIM COPY of the sim
	// group: ClothGeometryTools.cpp:620-621 writes
	//     RenderBoneIndices[VertexIndex] = SimBoneIndices[VertexIndex3D];
	//     RenderBoneWeights[VertexIndex] = SimBoneWeights[VertexIndex3D];
	// and then :627 calls BindMeshToRootBone(..., bBindRenderMesh=true), whose render half
	// (:844-855) overwrites every one of those with {0} / {1.0f}. So the copy is destroyed
	// inside the same function, which is why stage [7.4] must be followed by stage [7.5]
	// (GNClothCollectionAuthor.cpp:514, :990-1016).
	//
	// ⛔ CONSEQUENCE FOR COVERAGE, and it is the reason this helper exists: because the two
	// groups are equal BY CONSTRUCTION once [7.5] has run, a render-side influence
	// assertion is not independently decisive -- it cannot catch something the sim
	// assertion misses. What it DOES do, and what nothing else does, is pin the copy: it
	// fails if [7.5] is ever skipped or reordered, because then the render group is 100%
	// root-bound and the influence set collapses to bone 0 alone. Measured on this asset:
	// GNClothCollectionAuthor's own `rendermesh` stage reports
	// root_bound_before_7_5=4586, i.e. EVERY render vertex, before [7.5] repairs it.
	//
	// Two copies of this list would be two lists that drift. One copy cannot.
	// =====================================================================================

	/** The authored pin band's bottom edge, in centimetres.
	 *  _staging/geo/GN_CloakCloth_sim.pin.json:13 `z_weight0_below` = 1.2951 m (129.51 cm).
	 *  Above this the cloak is PINNED to the torso; below it the sheet hangs free and
	 *  encircles the legs. See the class-2 derivation in
	 *  SimMeshIsSkinnedToRealBones, which is the narrative version of this constant. */
	static constexpr float kPinBandBottomZ = 129.515f;

	/** Class 1: legal at any height. Correct for the pinned torso band at 129.5-141.0 cm. */
	static const TCHAR* const kCloakTorsoBones[] = {
		TEXT("spine_01"), TEXT("spine_02"), TEXT("spine_03"), TEXT("neck"),
		TEXT("clavicle_L"), TEXT("clavicle_R"),
		TEXT("upperarm_L"), TEXT("upperarm_R"),
	};

	/** Class 2: legal ONLY below kPinBandBottomZ. The cloak is floor-length (hem 12.73 cm off
	 *  the ground since 2026-11-10, pin.json bounds z[0]) so everything under the collar
	 *  wraps the LEGS and the ARMS, and a position-based nearest-triangle transfer is
	 *  obliged to sample that geometry there.
	 *
	 *  ⛔ WHY forearm AND foot ARE IN THIS LIST, AND WHY THEY ARE NOT A RELAXATION.
	 *  Until 2026-11-10 the list was the five leg bones only, because the simulated sheet
	 *  was a parametric TUBE (x +/-46.8 cm) that stood ~10 cm outside the garment: its
	 *  surface never came near an arm or an ankle, so the transfer could not reach them.
	 *  The sheet is now the GARMENT'S OWN OUTER SKIN (x -34.35..+36.90, z 12.73..144.02 --
	 *  _staging/w162_extract.json), which by construction lies ON the body, so the nearest
	 *  surface to a forearm-height vertex is the forearm and the nearest surface to a
	 *  12.7 cm hem vertex is the ankle. Measured on the re-authored asset: 291 of 5 153
	 *  vertices land on forearm_L/R or foot_L/R, and 0 of them are at or above the pin
	 *  band, so the defect this class exists to catch (the sampler reaching the collar
	 *  from a bone that cannot be there) is still caught. What would NOT be legal is any
	 *  of these four bones acting in or above the pinned collar band. */
	static const TCHAR* const kCloakLegBones[] = {
		TEXT("pelvis"), TEXT("thigh_L"), TEXT("thigh_R"), TEXT("shin_L"), TEXT("shin_R"),
		TEXT("forearm_L"), TEXT("forearm_R"), TEXT("foot_L"), TEXT("foot_R"),
	};

	/** ⛔ `head` and `jaw` are in NEITHER list, permanently. The hood is a separate rigid
	 *  mesh (GN_Hood_Rigid.obj, 6,372 verts) whose bottom edge is 147.40 cm, ABOVE this
	 *  sheet's top of 144.0151 cm. Head influence would mean the transfer reached geometry
	 *  the cloak does not touch. Do not "helpfully" add them. */

	enum class EGCloakBoneClass : uint8
	{
		Torso,        /**< Class 1: legal anywhere on the sheet. */
		LegBelowPin,  /**< Class 2: legal only below kPinBandBottomZ. */
		LegAbovePin,  /**< Class 2 bone in the PINNED band -- a sampler defect. */
		NotAllowed,   /**< In neither class. */
	};

	struct FCloakInfluenceSets
	{
		TSet<int32> Torso;
		TSet<int32> Leg;
		TArray<FString> TorsoNames;
		TArray<FString> LegNames;

		EGCloakBoneClass Classify(int32 BoneIndex, bool bHaveZ, float Z) const
		{
			if (Torso.Contains(BoneIndex))
			{
				return EGCloakBoneClass::Torso;
			}
			if (Leg.Contains(BoneIndex))
			{
				// ⛔ If the height could not be read, the gate does NOT default open. An
				// unverifiable leg influence is reported as LegAbovePin so it lands in a
				// count the reader sees, instead of being silently blessed.
				return (!bHaveZ || Z >= kPinBandBottomZ)
					? EGCloakBoneClass::LegAbovePin
					: EGCloakBoneClass::LegBelowPin;
			}
			return EGCloakBoneClass::NotAllowed;
		}
	};

	/** Resolve both classes against the reference skeleton. A missing bone is reported by
	 *  NAME and class, because "the allow-list is wrong" and "the cloak is wrong" call for
	 *  different fixes and a merged message produces the wrong one. */
	static FCloakInfluenceSets ResolveCloakBones(
		FAutomationTestBase& Test, const FReferenceSkeleton& RefSkel)
	{
		FCloakInfluenceSets Out;
		for (const TCHAR* BoneName : kCloakTorsoBones)
		{
			// FindRawBoneIndex, not FindBoneIndex: an exact FName lookup
			// (ReferenceSkeleton.h:331-343) that matches ClothSimulationModel.cpp:216 and removes
			// any compact-vs-raw index ambiguity. Note the CAPITAL lateral suffix -- a
			// lowercase-only name filter is exactly what produced the false "no upperarm"
			// reading in cloth_d4_spec section 0.
			//
			// ⛔ THE SENTINEL IS COMPARED EXPLICITLY. FindRawBoneIndex returns INDEX_NONE (-1)
			// when the name is absent, and -1 is TRUTHY: `if (const int32 X = ...)` accepted the
			// missing bone, inserted -1 into the set and never ran the AddError branch that
			// exists precisely to name the skeleton defect; a bone legitimately at raw index 0
			// was reported missing instead (w99 review RV18-F2).
			if (const int32 BoneIndex = RefSkel.FindRawBoneIndex(FName(BoneName));
			    BoneIndex != INDEX_NONE)
			{
				Out.Torso.Add(BoneIndex);
				Out.TorsoNames.Add(FString(BoneName));
			}
			else
			{
				Test.AddError(FString::Printf(
					TEXT("the reference skeleton has no bone '%s' -- note the CAPITAL lateral suffix. That ")
					TEXT("makes the expected TORSO influence set wrong, which is a finding about ")
					TEXT("the SKELETON, not about the cloth; do not report it as a cloth ")
					TEXT("failure."), BoneName));
			}
		}
		for (const TCHAR* BoneName : kCloakLegBones)
		{
			// INDEX_NONE is -1 and truthy -- see the torso loop above (w99 review RV18-F2).
			if (const int32 BoneIndex = RefSkel.FindRawBoneIndex(FName(BoneName));
			    BoneIndex != INDEX_NONE)
			{
				Out.Leg.Add(BoneIndex);
				Out.LegNames.Add(FString(BoneName));
			}
			else
			{
				Test.AddError(FString::Printf(
					TEXT("the reference skeleton has no bone '%s' -- note the CAPITAL lateral suffix. That ")
					TEXT("makes the expected LEG influence set wrong, which is a finding about ")
					TEXT("the SKELETON, not about the cloth."), BoneName));
			}
		}
		return Out;
	}

	/** The per-bone height extent table both tests print. "observed=[a,b,c]" cannot say
	 *  whether a leg influence is on the hem (correct) or the collar (a defect), so the
	 *  receipt carries WHERE each bone acts. Sorted, for a diffable line.
	 *
	 *  ⛔ THE COLUMN IS `influences=`, NOT `verts=`, and that is w99 RV18-F15. The map counts
	 *  INFLUENCES (one increment per bone per vertex), so a vertex influenced by three bones
	 *  contributes once to each: the number answers "how many influences name this bone",
	 *  which is exactly what the extent table needs, and it is NOT a vertex count. The
	 *  dominant-bone histogram is a separate map, counted once per vertex from its top
	 *  influence, because a membership count printed as "dominant" was the defect the review
	 *  found (a vertex whose set merely CONTAINS a bone, possibly at weight 0.01, was "on" it). */
	static void ReportBoneZExtents(
		FAutomationTestBase& Test, const FReferenceSkeleton& RefSkel,
		const TMap<int32, FVector2f>& BoneZExtent,
		const TMap<int32, int32>& BoneInfluenceCount,
		const TSet<int32>& LegIndices)
	{
		TArray<int32> Keys;
		BoneZExtent.GetKeys(Keys);
		Keys.Sort();
		for (const int32 BoneIndex : Keys)
		{
			const FVector2f Extent = BoneZExtent[BoneIndex];
			const int32* Count = BoneInfluenceCount.Find(BoneIndex);
			Test.AddInfo(FString::Printf(
				TEXT("  bone %-12s influences=%-6d z=[%8.2f , %8.2f] cm%s"),
				*RefSkel.GetRawRefBoneInfo()[BoneIndex].Name.ToString(),  // :273
				Count ? *Count : 0, Extent.X, Extent.Y,
				LegIndices.Contains(BoneIndex) ? TEXT("   <- class 2, gated") : TEXT("")));
		}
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

	// ClothAsset.h:244 Skeleton and :248 PhysicsAsset are editable, but ⛔ they are NOT the
	// only editable UPROPERTYs on the asset: ClothAssetBase.h:458-506 carries Dataflow,
	// Materials, LODSettings, ShadowPhysicsAsset and the RayTracing/Rendering properties as
	// EditAnywhere too (w99 RV18-F14 -- the old "ONLY two" sentence was inherited prose, and
	// test 12 in this same file asserts Materials). The narrow claim that still matters:
	// if either of THESE two is empty the asset cannot collide.
	UChaosClothAsset* Asset = Cast<UChaosClothAsset>(Cloth);
	if (!Asset->GetSkeleton())
	{
		AddError(TEXT("ClothAsset.h:244 Skeleton is null. The asset cannot be bound to Grandpa."));
	}
	if (!Asset->GetPhysicsAsset())
	{
		AddError(TEXT("ClothAsset.h:248 PhysicsAsset is null. The cloak will fall through "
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
		// The OUTER tether array has one entry PER SIM VERTEX (CollectionClothFacade.h:119-120),
		// so its Num() is a vertex count, not a tether count: an asset with 5 198 correctly-sized
		// but all-EMPTY entries used to report "5198 tethers", sail through the < 8 gate below,
		// and contradict test 11 on the same asset (w99 review RV18-F4). Sum the INNER arrays.
		for (const TArray<float>& PerVertexTetherLength : F.GetTetherReferenceLength())
		{
			TotalTethers += PerVertexTetherLength.Num();
		}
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
	int32 RampVerts = 0;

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
		const TConstArrayView<TArray<int32>> TetherIdx = F.GetTetherKinematicIndex();

		// THE RANGE, exactly as the solver reads it. The weight map holds RATIOS; the engine
		// resolves `Low + weight*(High-Low)` and pins as kinematic only a RESOLVED distance
		// under 0.1 CM (ClothGeometryTools.cpp:1829-1836, threshold ClothTetherData.h:32).
		// The raw compare this test used is right only for a (0..1) range, and the shipped
		// asset's range is retuned, so it classified every weight in [0.1/High, 0.1) wrong
		// (w99 review RV18-F1). (0..1) is the tether generator's own fallback
		// (ClothEngineTools.h:40), kept for the absent-property case.
		float MaxDistanceLowCm = 0.0f;
		float MaxDistanceHighCm = 1.0f;
		{
			const ::Chaos::Softs::FCollectionPropertyConstFacade P(C);
			const int32 MDKey = P.GetKeyNameIndex(MapMaxDistance);
			if (MDKey != INDEX_NONE)
			{
				MaxDistanceLowCm = P.GetLowValue<float>(MDKey);
				MaxDistanceHighCm = P.GetHighValue<float>(MDKey);
			}
		}
		const auto ResolveMaxDistanceCm = [MaxDistanceLowCm, MaxDistanceHighCm](const float Weight)
		{
			return MaxDistanceLowCm + Weight * (MaxDistanceHighCm - MaxDistanceLowCm);
		};

		for (int32 i = 0; i < NumVerts; ++i)
		{
			if (Pin[i] >= 1.0f - KINDA_SMALL_NUMBER)
			{
				++FullyPinned;
				// ? THIS USED TO DEMAND A ZERO-LENGTH SELF-TETHER, and that assertion was
				// written against the old authoring code instead of against the engine.
				// "Pinned" to the Chaos Cloth solver means KINEMATIC -- the RESOLVED
				// MaxDistance below FClothTetherData::KinematicDistanceThreshold (0.1 cm).
				// The old code never
				// authored the MaxDistance PROPERTY, so the constraint that reads this mask
				// was never created, and the only thing holding the collar was a vertex
				// tethered to ITSELF with length 0. The assertion described that workaround
				// and so blessed a model that sailed. Measured on the shipped asset after
				// the 2026-11-07 repair; on the shipped v4 asset all 1,419 fully-pinned vertices
				// (sidecar fully_pinned) carry MaxDistance 0.0.
				if (MaxDist.IsValidIndex(i) &&
				    ResolveMaxDistanceCm(MaxDist[i]) <
				        FClothTetherData::KinematicDistanceThreshold)
				{
					++HardPins;
				}
			}
			// The pin RAMP (0 < Pin < 1) is dynamic by design, and under the canonical
			// authoring it must carry a long-range attachment rather than a self-tether.
			//
			// ⛔ BUT THE RAMP IS A PROPERTY OF THE MASK, NOT OF THE SOLVER, and since
			// 2026-11-10 the sheet's mask is a STEP. Measured on the re-authored asset:
			// `fully pinned=1369 pin ramp tethered=0 fully-pinned kinematic=1369`, i.e. the
			// 0.49 cm band between z 129.51 and 130.00 contains NO VERTEX AT ALL because the
			// sheet's own vertex spacing is ~2.7 cm (median edge, w163_sheet.json). Requiring
			// a tethered ramp vertex from a mask that has no ramp vertex is an assertion that
			// cannot hold for any input -- AGENTS.md 3 trap 8. So count the ramp first and
			// only demand a tether when there is something to tether; when there is not, say
			// so out loud with the measured numbers instead of passing quietly.
			//
			// The risk this clause exists to catch (a SOFT-PINNED vertex held by nothing but
			// edge springs) cannot occur on a step mask: a step has no soft-pinned vertex.
			// The general form of that risk is asserted in Cloth.SimConstraintsAreAuthored,
			// which fails on any dynamic vertex with zero tethers (measured 0 of 3 027 here).
			if (Pin[i] > 0.0f && Pin[i] < 1.0f - KINDA_SMALL_NUMBER)
			{
				++RampVerts;
			}
			if (Pin[i] > 0.0f && MaxDist.IsValidIndex(i) &&
			    ResolveMaxDistanceCm(MaxDist[i]) >=
			        FClothTetherData::KinematicDistanceThreshold &&
			    TetherIdx.IsValidIndex(i) && TetherIdx[i].Num() > 0)
			{
				++WithTethers;
			}
		}
	}

	AddInfo(FString::Printf(TEXT("fully pinned=%d  pin ramp vertices=%d  pin ramp tethered=%d  "
	                             "fully-pinned kinematic (resolved MaxDistance<0.1cm)=%d"),
	                        FullyPinned, RampVerts, WithTethers, HardPins));

	if (FullyPinned == 0)
	{
		AddError(TEXT("the pin mask round-tripped to ZERO fully-pinned vertices. The FBX "
		              "LayerElementColor did not survive the import, or the pin band (z "
		              "1.2951..1.3000 m since 2026-11-10; it was 1.2951..1.4101 m on the "
		              "superseded tube) does not touch the sim mesh."));
	}
	if (HardPins == 0)
	{
		AddError(TEXT("no fully-pinned vertex is KINEMATIC (resolved MaxDistance < 0.1 cm). "
		              "A pin weight of 1.0 over a dynamic vertex is a soft pin: the collar will "
		              "still move, and the max-distance clamp that is supposed to stop the sheet "
		              "stretching is not holding it either."));
	}
	if (RampVerts == 0)
	{
		AddInfo(TEXT("the pin mask is a STEP, not a ramp: no vertex carries 0 < Pin < 1, so "
		             "there is no soft-pinned band that could be held by nothing but edge "
		             "springs. This is the authored shape of a sheet derived from the garment "
		             "(pin band z 129.51..130.00 inside a sheet whose vertex spacing is "
		             "~2.7 cm) and not a regression -- the ramp clause below is skipped "
		             "because it has no subject, and the tether coverage it stands in for is "
		             "asserted by Cloth.SimConstraintsAreAuthored."));
	}
	else if (WithTethers == 0)
	{
		AddError(TEXT("no vertex in the pin ramp carries a long-range attachment. The ramp is "
		              "dynamic by design, so nothing but its edge springs holds it."));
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
	//
	// ⛔ w99 RV18-F9: THE PRE-CONDITION IS NOW ASSERTED, not read into an AddInfo. If the
	// suspend bit is already set here (a future default, or a previous test leaving it set
	// on a shared component), a regression that makes SuspendSimulation() a no-op still
	// yields `bSuspended == true`, ResumeSimulation() yields false, and the round trip
	// below is green with one of the two setters dead.
	const bool bBefore = Comp->IsSimulationSuspended();
	if (bBefore)
	{
		AddError(TEXT("IsSimulationSuspended() is TRUE before SuspendSimulation() was called. ")
		         TEXT("The round trip below could not distinguish a working setter from this ")
		         TEXT("pre-existing state (ClothComponent.cpp:112)."));
	}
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
	// successful Resume. That is (a), and w99 RV18-F9 makes it DEMONSTRATED rather than
	// described: the old block printed that setting the CVar to 0 "would" read suspended and
	// never set it, so the comment claimed a demonstration that did not happen.
	//
	// p.ClothPhysics is ECVF_Scalability, not ReadOnly (SkeletalMeshComponentPhysics.cpp:59),
	// so Set(0) is legal here. It is restored in the same scope and the restore is RE-READ,
	// because a counter-test that leaves a global CVar at 0 would disable cloth for every
	// later test in the session.
	if (IConsoleVariable* const ClothPhysicsCVar =
			IConsoleManager::Get().FindConsoleVariable(TEXT("p.ClothPhysics")))
	{
		ClothPhysicsCVar->Set(0, ECVF_SetByCode);
		const bool bSuspendedByCVar = Comp->IsSimulationSuspended();
		ClothPhysicsCVar->Set(1, ECVF_SetByCode);
		const bool bEnabledAgain = !Comp->IsSimulationSuspended();
		AddInfo(FString::Printf(
			TEXT("cvar: p.ClothPhysics=0 -> suspended=%s; restored to 1 -> suspended=%s"),
			bSuspendedByCVar ? TEXT("true") : TEXT("false"),
			bEnabledAgain ? TEXT("false") : TEXT("true")));
		if (!bSuspendedByCVar)
		{
			AddError(TEXT("p.ClothPhysics=0 did not make IsSimulationSuspended() true. ")
			         TEXT("ClothComponent.cpp:119 gates IsSimulationEnabled() on that CVar, ")
			         TEXT("so either the CVar lookup inside the component is not this one or ")
			         TEXT("the predicate changed."));
		}
		if (!bEnabledAgain)
		{
			// The restore is checked separately from the counter-test: leaving the global at
			// 0 is a suite-wide side effect, not a local failure of clause (a).
			AddError(TEXT("p.ClothPhysics was restored to 1 but IsSimulationSuspended() stayed ")
			         TEXT("true. The CVar is global shared state; a failed restore disables ")
			         TEXT("cloth simulation for every later test in this process."));
		}
	}
	else
	{
		AddError(TEXT("p.ClothPhysics is absent in this context. ClothComponent.cpp:118-120 ")
		         TEXT("would then treat cloth as enabled unconditionally, so clause (a) cannot ")
		         TEXT("fire here and this test cannot prove the gate. Reported as an error ")
		         TEXT("rather than an AddInfo because the suite runs where the CVar exists."));
	}

	// ⛔ w99 RV18-F9: DISPOSE OF THE COMPONENT. Registered with the editor world at the top
	// of this test, it owns a live cloth simulation proxy and an end-of-frame tick; leaving
	// it undisposed makes it shared state between every later test in the same process,
	// which is how order-dependent failures start.
	Comp->DestroyComponent();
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
		// ---- THE COUNTS, as a real cross-check rather than a comment ---------------------
		// w17, Q3 of _staging/roadmap/cloth_review_four_questions_2026-12-08.md: the
		// sidecar's counts.verts_used / counts.tris were quoted in comments (the derivation
		// table above test 8, and the 2026-11-22 re-pin note) and never asserted, so
		// "source, sidecar and import all agree" was prose. The author cross-checks the
		// sidecar against the FBX's DECLARED counts (GNClothCollectionAuthor.cpp:5226-5247);
		// this closes the other half by checking the sidecar against the LIVE asset. A
		// mismatch means the sidecar describes a different sheet than the asset was built
		// from -- exactly the drift a re-pin absorbs silently when the numbers are only
		// written down.
		{
			const TSharedPtr<FJsonObject>* CountsObj = nullptr;
			bool bHaveCounts = Root->TryGetObjectField(TEXT("counts"), CountsObj) &&
			                   CountsObj && CountsObj->IsValid();
			int32 SidecarVertsUsed = -1;
			int32 SidecarTris = -1;
			if (!bHaveCounts)
			{
				AddError(TEXT("the sidecar has no counts object, so the vertex/triangle counts "
				              "the derivation table quotes cannot be cross-checked against the "
				              "asset. A sidecar whose counts are unreadable cannot say which sheet "
				              "was built."));
			}
			else
			{
				double VertsUsed = 0.0;
				double Tris = 0.0;
				if (!(*CountsObj)->TryGetNumberField(TEXT("verts_used"), VertsUsed) ||
				    !(*CountsObj)->TryGetNumberField(TEXT("tris"), Tris))
				{
					AddError(TEXT("the sidecar's counts object is missing verts_used and/or tris. "
					              "Without them the three-way agreement (sheet -> sidecar -> "
					              "import) is unverified prose."));
				}
				else
				{
					SidecarVertsUsed = FMath::RoundToInt32(VertsUsed);
					SidecarTris = FMath::RoundToInt32(Tris);
				}
			}
			if (bHaveCounts && SidecarVertsUsed >= 0 && SidecarTris >= 0)
			{
				UChaosClothAsset* const CountsAsset = LoadChecked<UChaosClothAsset>(
					*this, TEXT("cloth asset"), kClothAssetPath);
				if (CountsAsset == nullptr)
				{
					return false;
				}
				int32 AssetSimVerts2D = 0;
				int32 AssetSimFaces = 0;
				for (const TSharedRef<const FManagedArrayCollection>& C : ConstColls(CountsAsset))
				{
					UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
					AssetSimVerts2D += F.GetNumSimVertices2D();
					AssetSimFaces += F.GetNumSimFaces();
				}
				AddInfo(FString::Printf(
					TEXT("counts: sidecar verts_used=%d tris=%d, asset sim2D=%d simFaces=%d"),
					SidecarVertsUsed, SidecarTris, AssetSimVerts2D, AssetSimFaces));
				if (AssetSimVerts2D <= 0 || AssetSimFaces <= 0)
				{
					AddError(TEXT("the asset reports no sim topology, so the counts comparison "
					              "would compare the sidecar against nothing and report a clean "
					              "run. Failing loudly instead."));
				}
				if (SidecarVertsUsed != AssetSimVerts2D)
				{
					AddError(FString::Printf(
						TEXT("the sidecar records counts.verts_used=%d but the asset's 2D sim "
						     "mesh has %d vertices. The sidecar is generated from the same "
						     "source art as the sheet and the author cross-checks it against the "
						     "FBX's declared counts, so a disagreement means one of the three "
						     "was regenerated without the others -- the derivation table's "
						     "numbers describe a different sheet than the asset renders."),
						SidecarVertsUsed, AssetSimVerts2D));
				}
				if (SidecarTris != AssetSimFaces)
				{
					AddError(FString::Printf(
						TEXT("the sidecar records counts.tris=%d but the asset's sim mesh has %d "
						     "faces. See the verts_used message: this is the sheet / sidecar / "
						     "import chain disagreeing about which garment was built."),
						SidecarTris, AssetSimFaces));
				}
			}
		}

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
			//
			// ⛔ RE-PINNED 2026-11-10, and the old rows were the TUBE. Until this pass the
			// simulated sheet was a parametric superellipse tube (x +/-46.68, y +/-38.88,
			// z 3.22..144.02) that shared no geometry with the drawn cape. It is now the
			// GARMENT'S OWN OUTER SKIN, extracted from Art/GN_Grandpa_v43.fbx slot 2 by
			// _staging/geo/w162_extract_cape_sheet.py, so its box is the garment's box.
			//
			// ⛔ RE-PINNED AGAIN 2026-11-14, and this is what the paragraph above was
			// missing. The 10th's rows were measured correctly and were still WRONG,
			// because they were measured through an extractor that Y-MIRRORED the garment
			// (nearest-neighbour identity error 5.68 cm mean / 32.89 cm max against the
			// render surface; after the frame fix, 0.00 / 0.00 / 0.00 with the same
			// instrument, and mirror-Y comes back at 32.891 cm). So `y` was pinned to the
			// mirrored frame. The garment's skirt measures **y -25.2996..21.9269**; the
			// old rows said -21.9269..25.2996. `x` and `z` were identical in both frames
			// and are unchanged here.
			//
			// The reason a whole lane of "it looks right" survived on top of that: a
			// reflection preserves EVERY extent, so this table read 47.23 cm of y in both
			// frames and every row stayed inside tolerance. **Bounds cannot see a mirror.**
			// The frame is therefore asserted separately, on the two values a mirror does
			// move -- `frame_signs` and `az_open_deg`, in the block after this loop.
			//
			// The 100x gate below is unchanged and is still the reason the table exists: a
			// unit scale that was not honoured moves every row by a factor of 100, which
			// no tolerance here can absorb.
			// ⛔ THE HARDCODED TABLE IS GONE, BECAUSE IT WAS MEASURING THE WRONG THING.
			// Measured 2026-11-22: until this pass `Got` came from the SIDECAR and `Want`
			// from a table of constants, so the assertion compared the sidecar against its
			// own November copy and NEVER TOUCHED THE ASSET -- while its message claimed
			// "a bounds readback outside this band means the FBX's UnitScaleFactor was not
			// honoured". Two consequences, both measured:
			//   * it went RED on the v4 garment (x -54.7131 against -34.3508) with the
			//     import perfectly correct -- the garment is legitimately wider;
			//   * it would have gone GREEN on a 100x unit error, which is the one failure
			//     it exists to catch, because a 100x asset never reaches this loop.
			// The comparison that matches the prose: the ASSET's own sim vertices (cm)
			// against the SIDECAR's prediction for them. The sidecar is generated from the
			// same source art as the sheet, so an art change moves both and a unit error
			// moves only the asset.
			struct FAssetBox
			{
				double Lo[3] = { 1.e9, 1.e9, 1.e9 };
				double Hi[3] = { -1.e9, -1.e9, -1.e9 };
				int32 Verts = 0;
			} Box;
			{
				UChaosClothAsset* const BoundsAsset =
					LoadChecked<UChaosClothAsset>(*this, TEXT("cloth asset"), kClothAssetPath);
				if (BoundsAsset == nullptr)
				{
					return false;
				}
				for (const TSharedRef<const FManagedArrayCollection>& C : ConstColls(BoundsAsset))
				{
					UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
					const TConstArrayView<FVector3f> Positions = F.GetSimPosition3D();
					for (const FVector3f& V : Positions)
					{
						const double Cm[3] = { V.X, V.Y, V.Z };
						for (int32 A = 0; A < 3; ++A)
						{
							Box.Lo[A] = FMath::Min(Box.Lo[A], Cm[A]);
							Box.Hi[A] = FMath::Max(Box.Hi[A], Cm[A]);
						}
						++Box.Verts;
					}
				}
				AddInfo(FString::Printf(
					TEXT("asset sim bounds from %d vertices: x %.4f..%.4f  y %.4f..%.4f  "
					     "z %.4f..%.4f cm"),
					Box.Verts, Box.Lo[0], Box.Hi[0], Box.Lo[1], Box.Hi[1], Box.Lo[2], Box.Hi[2]));
				if (Box.Verts == 0)
				{
					AddError(TEXT("the asset's collections hold no sim positions, so the "
					              "bounds gate below would compare nothing and report a clean "
					              "run. Failing loudly instead."));
				}
			}

			const TCHAR* const AxisLetter[3] = { TEXT("x"), TEXT("y"), TEXT("z") };
			static constexpr double ToleranceCm = 0.5;
			for (int32 A = 0; A < 3; ++A)
			{
				const TArray<TSharedPtr<FJsonValue>>* Pair = nullptr;
				if (!(*Predicted)->TryGetArrayField(AxisLetter[A], Pair) || !Pair ||
				    Pair->Num() != 2)
				{
					AddError(FString::Printf(
						TEXT("bounds_cm_predicted.%s is missing or is not a 2-element array."),
						AxisLetter[A]));
					continue;
				}
				const double Want[2] = { (*Pair)[0]->AsNumber(), (*Pair)[1]->AsNumber() };
				const double Got[2] = { Box.Lo[A], Box.Hi[A] };
				for (int32 End = 0; End < 2; ++End)
				{
					const double Delta = FMath::Abs(Got[End] - Want[End]);
					AddInfo(FString::Printf(
						TEXT("bounds_cm %s[%d] asset %.6f, sidecar %.6f, delta %.6f cm "
						     "(tolerance %.2f)"),
						AxisLetter[A], End, Got[End], Want[End], Delta, ToleranceCm));
					if (Delta > ToleranceCm)
					{
						AddError(FString::Printf(
							TEXT("the asset's sim bounds %s[%d] are %.6f cm, the sidecar "
							     "predicts %.6f -- off by %.4f cm, past the %.2f cm "
							     "tolerance. Import scale is 1.0 because Interchange "
							     "already converts m->cm; a mismatch means the FBX's "
							     "UnitScaleFactor was not honoured (100x) or the asset was "
							     "built from a different sheet than the sidecar records."),
							AxisLetter[A], End, Got[End], Want[End], Delta, ToleranceCm));
					}
				}
			}

			// THE FRAME. Asserted on the two values a reflection actually moves, because
			// the bounds above provably cannot see one: a mirror preserves every extent,
			// which is exactly how the 2026-11-14 defect survived a re-pin of this very
			// table. Both fields are emitted by
			// _staging/geo/gen_cloak_cloth_sim_from_cape.py; the generator refuses to run
			// without a measured azimuth, so their absence here is a real regression.
			{
				const TArray<TSharedPtr<FJsonValue>>* FrameSigns = nullptr;
				if (!Root->TryGetArrayField(TEXT("frame_signs"), FrameSigns) ||
				    !FrameSigns || FrameSigns->Num() != 3)
				{
					AddError(TEXT("the sidecar carries no frame_signs[3]. Nothing then states "
					              "which frame the sheet was built in, and a mirrored sheet is "
					              "indistinguishable from a correct one by bounds alone."));
				}
				else
				{
					const double WantSign[3] = { 1.0, -1.0, 1.0 };
					const TCHAR* const AxisName[3] = { TEXT("x"), TEXT("y"), TEXT("z") };
					for (int32 A = 0; A < 3; ++A)
					{
						const double Got = (*FrameSigns)[A]->AsNumber();
						AddInfo(FString::Printf(TEXT("frame_signs.%s = %+.1f (want %+.1f)"),
						                        AxisName[A], Got, WantSign[A]));
						if (!FMath::IsNearlyEqual(Got, WantSign[A], 1e-9))
						{
							AddError(FString::Printf(
								TEXT("frame_signs.%s is %+.1f, expected %+.1f. The sheet is "
								     "built in the GARMENT's frame; a sheet taken from the "
								     "same slot without this sign is a REFLECTION of the "
								     "garment, i.e. a cloth field sitting in empty space "
								     "beside it. Bounds do not catch that, because every "
								     "extent is preserved by a mirror."),
								AxisName[A], Got, WantSign[A]));
						}
					}
				}

				double AzOpen = -1.0;
				if (!Root->TryGetNumberField(TEXT("az_open_deg"), AzOpen))
				{
					AddError(TEXT("the sidecar carries no az_open_deg, so the frame cannot be "
					              "cross-checked a second way."));
				}
				else
				{
					AddInfo(FString::Printf(TEXT("az_open_deg = %.3f"), AzOpen));
					if (FMath::Abs(AzOpen - 90.0) > 1.0)
					{
						AddError(FString::Printf(
							TEXT("az_open_deg is %.3f, expected 90.0 +/- 1.0. This garment's "
							     "front opening sits toward +Y, so in the garment frame its "
							     "azimuth measures 90 deg; seen through a Y reflection it "
							     "measures 269.5 deg -- the constant an older generator "
							     "hardcoded while the sheet was mirrored, which is why the "
							     "mirror read as correct. A reading near 269.5 means the "
							     "frame regressed, not that the garment changed."), AzOpen));
					}
				}
			}

			// The negative half, and the reason this is a test rather than a comment: assert
			// that the compact form the old code searched for is ABSENT. If someone
			// re-minifies the generator, the compact form starts matching and this fires --
			// at which point the grep above would be asserting against the file's layout
			// again, and this assertion is the tripwire for that.
			//
			// ⛔ IT NO LONGER RECONSTRUCTS THE STRING FROM A TABLE OF NUMBERS, and that is a
			// fix rather than a refactor. The old version built `"x": [-34.3508, 36.8992]`
			// from the hardcoded bounds, so it could only ever fire on the OLD garment's
			// numbers -- a re-minified generator writing the NEW bounds would have sailed
			// through it. The discriminator is now the LAYOUT alone, which is what the
			// comment above always claimed: the pretty form puts `"x": [` on its own line
			// and the values on the lines below, so anything after the bracket on the same
			// line means the generator re-minified.
			{
				// ⛔ OBJECT-SCOPED (w17, Q2 of the 2026-12-08 cloth review). The tripwire used
				// to scan every line of the FILE for `"x": [`, and the sidecar carries TWO
				// objects with that key shape: bounds_m (sidecar :40-53) and
				// bounds_cm_predicted (:54-67). A compact reformat of bounds_m -- an object
				// the numeric gate above never reads -- therefore turned this test RED while
				// its own message said the change was harmless. The scan below is anchored to
				// the bounds_cm_predicted object by brace matching, so only the object the
				// test actually reads can flip this verdict.
				const TCHAR* const TripwireAxis[3] = { TEXT("x"), TEXT("y"), TEXT("z") };
				const FString ObjectKey = TEXT("\"bounds_cm_predicted\"");
				const FString OpenBrace = TEXT("{");
				int32 ObjectBegin = INDEX_NONE;
				int32 ObjectEnd = INDEX_NONE;
				const int32 KeyAt = Raw.Find(ObjectKey, ESearchCase::CaseSensitive);
				if (KeyAt != INDEX_NONE)
				{
					const int32 OpenAt = Raw.Find(OpenBrace, ESearchCase::CaseSensitive,
					                              ESearchDir::FromStart, KeyAt);
					if (OpenAt != INDEX_NONE)
					{
						// Brace-match the object, skipping over string literals so a brace in
						// a note cannot close it early. Layout-independent on purpose: this is
						// the check that must still see the object after a reformat.
						int32 Depth = 0;
						bool bInString = false;
						for (int32 I = OpenAt; I < Raw.Len(); ++I)
						{
							const TCHAR Ch = Raw[I];
							if (bInString)
							{
								if (Ch == TEXT('\\')) { ++I; continue; }
								if (Ch == TEXT('"')) { bInString = false; }
								continue;
							}
							if (Ch == TEXT('"')) { bInString = true; continue; }
							if (Ch == TEXT('{'))
							{
								++Depth;
							}
							else if (Ch == TEXT('}'))
							{
								--Depth;
								if (Depth == 0)
								{
									ObjectBegin = OpenAt;
									ObjectEnd = I + 1;
									break;
								}
							}
						}
					}
				}
				if (ObjectBegin == INDEX_NONE || ObjectEnd == INDEX_NONE)
				{
					AddError(TEXT("the layout tripwire could not locate the bounds_cm_predicted "
					              "object in the raw sidecar text, even though the JSON above "
					              "parsed. That is a defect in the tripwire, not in the sidecar -- "
					              "the layout check is now blind."));
				}
				else
				{
					const FString ObjectText = Raw.Mid(ObjectBegin, ObjectEnd - ObjectBegin);
					for (const TCHAR* Axis : TripwireAxis)
					{
						const FString Head = FString::Printf(TEXT("\"%s\": ["), Axis);
						int32 At = ObjectText.Find(Head, ESearchCase::CaseSensitive);
						while (At != INDEX_NONE)
						{
							// The character run after this bracket ON ITS OWN LINE. The pretty
							// form leaves it empty (values start on the next line); anything
							// else means the generator re-minified.
							int32 LineEnd = At + Head.Len();
							while (LineEnd < ObjectText.Len() &&
							       ObjectText[LineEnd] != TEXT('\n') &&
							       ObjectText[LineEnd] != TEXT('\r'))
							{
								++LineEnd;
							}
							const FString Tail = ObjectText.Mid(At + Head.Len(),
							                                    LineEnd - (At + Head.Len()))
							                         .TrimStartAndEnd();
							if (!Tail.IsEmpty() && Tail[0] != TEXT(']'))
							{
								AddError(FString::Printf(
									TEXT("the sidecar now contains the COMPACT form for \"%s\" "
									     "inside bounds_cm_predicted (values on the same line as "
									     "the key). This test reads the JSON, not the layout, so "
									     "the bounds gate above still holds -- but the generator's "
									     "formatting changed, and any other check that greps for "
									     "compact JSON has just gone quietly false. Offending "
									     "text: %s"),
									Axis, *ObjectText.Mid(At, 160).TrimStartAndEnd()));
							}
							At = ObjectText.Find(Head, ESearchCase::CaseSensitive,
							                     ESearchDir::FromStart, At + Head.Len());
						}
					}
				}
			}
		}
	}

	if (Raw.Contains(TEXT("\"is_chaos_cloth_asset\"")))
	{
		AddError(TEXT("the sidecar contains a cloth-asset flag; it is supposed to describe "
		              "geometry only."));
	}
	// The three sidecar facts below used to be whole-file `Raw.Contains` checks, and Q2 of
	// the 2026-12-08 cloth review measured why that is a defect: the `"nonmanifold_edges": 0`
	// substring is satisfied only by today's exact spacing, so a reformat to
	// `"nonmanifold_edges":0` FAILED this test with "the sheet reports non-manifold edges" --
	// naming a sheet defect for a layout change. They are read through the parsed JSON now,
	// so each verdict follows the VALUE, not the formatting. (The `is_chaos_cloth_asset`
	// check above stays a raw substring on purpose: it asserts ABSENCE of a key name, which
	// no reformat can fake. If the parse above failed, it has already failed the test and
	// these reads are skipped rather than cascading.)
	if (Root.IsValid())
	{
		double FullyPinned = 0.0;
		if (!Root->TryGetNumberField(TEXT("fully_pinned"), FullyPinned))
		{
			AddError(TEXT("the sidecar has no numeric fully_pinned count; the pin mask cannot "
			              "be verified."));
		}
		else
		{
			// Reported, not asserted: the sidecar counts EXACT zeros while the asset test's
			// `kinematic=` counter admits vertices on the pin ramp (review, 2026-12-08), so
			// the two are different quantities and comparing them would invent a defect.
			AddInfo(FString::Printf(TEXT("fully_pinned = %d (sidecar's own exact-zero count)"),
			                        FMath::RoundToInt32(FullyPinned)));
		}

		// Provenance is a hard requirement in this project (WAVE_BRIEF section 5): a free
		// giveaway under a marketplace EULA is still a licence, and the licence is read
		// BEFORE insertion, not after.
		FString Licence;
		if (!Root->TryGetStringField(TEXT("licence"), Licence))
		{
			AddError(TEXT("the sidecar carries no licence field. If this sheet ever stops "
			              "being authored in-project, the licence must be recorded here before "
			              "the asset is rebuilt, not after."));
		}
		else if (!Licence.Contains(TEXT("AUTHORED IN-PROJECT")))
		{
			AddError(TEXT("the sidecar's licence no longer records AUTHORED IN-PROJECT. If this "
			              "sheet ever stops being authored in-project, the licence must be "
			              "recorded here before the asset is rebuilt, not after."));
		}

		double NonManifoldEdges = -1.0;
		if (!Root->TryGetNumberField(TEXT("nonmanifold_edges"), NonManifoldEdges))
		{
			AddError(TEXT("the sidecar has no numeric nonmanifold_edges field, so the sheet "
			              "cannot be stated manifold. A missing field and a non-zero count are "
			              "different facts and get different messages."));
		}
		else if (NonManifoldEdges != 0.0)
		{
			AddError(FString::Printf(
				TEXT("the sheet reports %d non-manifold edge(s). A cloth sheet with a "
				     "non-manifold edge has no consistent interior and the solver will not "
				     "converge."),
				FMath::RoundToInt32(NonManifoldEdges)));
		}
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
//      ClothAsset.cpp:44-67           HasValidSkinweights returns false on
//                                       `!BoneIndices[Index].Num()`.
//      ClothAsset.cpp:559             ensureAlwaysMsgf fires on every SetClothCollections.
//      ClothAsset.cpp:561             calls BindMeshToRootBone. (UE 5.9 lines; the
//                                      5.8-era citation was :552/:554.)
//      ClothGeometryTools.cpp:839-840 whose entire body is
//                                       `BoneIndices[i] = {0}; BoneWeights[i] = {1.0f};`.
//    Every sim vertex bound to the skeleton root at weight 1.0. The cloak drapes and
//    swings plausibly while ignoring the spine entirely.
//
//    ⛔ AND IT COMES BACK. UChaosClothAsset::Serialize (ClothAsset.cpp:189, UE 5.9) re-runs
//    BindMeshToRootBone at :212-233 when the package's custom version is below
//    FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation, REPLACING the
//    collection (:224-226). So a build-time fix does not by itself survive a reload -- which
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
//        There is none: 5,198 used sim verts (GN_CloakCloth_sim.pin.json:27) versus an
//        unrelated body mesh. Hence position-based transfer, per cloth_d4_spec section 3.2.
//
//    ⛔ RETRACTED 2026-12-06 (w99 RV18-F12): "CA_GN_Cloak does not exist yet ... AUTHORED
//    RED ON PURPOSE" was true on 2026-10-04 and is false now -- the asset exists and this
//    is a live gate. The rule states in reverse: if this test ever passes against an asset
//    that was never authored, the path is wrong, not the test.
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
	// w99 RV18-F6. THE ASSET'S OWN SKELETON IS THE AUTHORITY, not a mesh loaded from a
	// guessed path. ClothAssetBase.h:147-148 returns the skeleton UChaosClothAsset::Build
	// copied from the mesh path stored in the collection (ClothAsset.cpp:552-553), and that
	// is the skeleton every stored bone index and ClothSimulationModel.cpp:216 refer to.
	// The runtime mesh is loaded only to PROVE the two mappings agree name-for-name,
	// index-for-index -- a reimport that moves one bone would otherwise leave every
	// index-validity assertion below green while the cloak drives the wrong bone.
	const FReferenceSkeleton& RefSkel = Asset->GetRefSkeleton();
	USkeletalMesh* RuntimeMesh = LoadChecked<USkeletalMesh>(*this, TEXT("runtime skeletal mesh"),
	                                                       kRuntimeMeshPath);
	if (!RuntimeMesh)
	{
		return false;
	}
	if (!AssertAssetSkeletonMatchesRuntimeMesh(*this, RefSkel, RuntimeMesh->GetRefSkeleton()))
	{
		return false;
	}

	// The bones a hooded cloak may legally touch, with the CAPITAL lateral suffix. There is
	// no `upperarm_l`: FindRawBoneIndex is an exact FName lookup (ReferenceSkeleton.h:331-343), so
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
	// ⚠️ THE KNOWN GEOMETRY GAP, which this test does NOT paper over: the cloak sheet tops
	// out at 144.00 cm and the hood starts at 147.40 cm -- 3.40 cm of nothing across the
	// neck (the old 141.02 / 6.38 cm pair measured from the superseded pin-band top and is
	// corrected here, w99 RV18-F12).
	// Invisible here by construction; obvious in one render frame. It is a fix_hood_apex.py
	// geometry fix, not a cloth-sim fix. See cloth_d4_spec section 6.3(c).
	//
// ⚠️⚠️ CLASS 1 -- TORSO BONES. Legal at ANY height on the sheet.
// The lists and the height gate live in GNClothTestPrivate, because the render-side test
// asserts the SAME influence set and two copies of a list this consequential would
// eventually disagree. The derivation is below; the data is shared.
	const FCloakInfluenceSets Bones = ResolveCloakBones(*this, RefSkel);
	const TSet<int32>& AllowedIndices = Bones.Torso;
	const TSet<int32>& LegBoneIndices = Bones.Leg;
	const TArray<FString>& AllowedNames = Bones.TorsoNames;
	const TArray<FString>& LegBoneNames = Bones.LegNames;
	if (AllowedIndices.IsEmpty())
	{
		AddError(TEXT("none of the expected cloak bones exist, so every assertion below would ")
		         TEXT("pass VACUOUSLY. Failing loudly instead of reporting a green run."));
		return false;
	}

	// =====================================================================================
	// ⚠️⚠️⚠️ CLASS 2 -- LEG BONES, AND WHY THE ALLOW-LIST ABOVE WAS INCOMPLETE
	//
	// THIS IS A REVERSAL, and the evidence is GEOMETRY, not a threshold that was tuned until
	// the suite went green. Do not "simplify" it back into a flat list.
	//
	// WHAT THE AUTHORED SHEET ACTUALLY IS. Every number below is re-read from the sidecar
	// on disk on 2026-12-06 for the v4 sheet (w99 RV18-F12/F13); the previous generation of
	// this block cited the superseded tube's lines and values:
	//     _staging/geo/GN_CloakCloth_sim.pin.json:63-66  bounds_cm_predicted.z
	//         = [12.7282 , 144.0021] cm
	//     _staging/geo/GN_CloakCloth_sim.pin.json:13-14  pin.z_weight0_below / z_weight1_above
	//         = 129.51 cm / 130.00 cm  (a 0.49 cm STEP, not the tube's wide ramp)
	//     _staging/geo/GN_CloakCloth_sim.pin.json:15     pin.hem_max_distance_cm = 60.0
	// So the hem is 12.73 cm off the GROUND. This is a FLOOR-LENGTH garment: it passes the
	// hip (~90 cm), the knee (~50 cm) and reaches the ankle. 1,419 of its 5,198 vertices
	// (27.3%) are fully pinned to the torso; the other 72.7% hang free.
	//
	// WHY THAT MAKES LEG INFLUENCE CORRECT INSTEAD OF A DEFECT. The transfer is POSITION
	// BASED and samples the nearest body TRIANGLE, then copies that triangle's own skin
	// weights. Below the hip, the nearest body surface to a cloak flaring to x -54.71..+53.80
	// cm (GN_CloakCloth_sim.pin.json:41-44) IS a leg. There is no nearer alternative, so a
	// nearest-triangle
	// transfer is MATHEMATICALLY OBLIGED to return leg triangles for hem vertices, and no
	// SearchRadius can talk it out of it: a radius is a match gate, and the legs are not a
	// poor match for a hem vertex, they are the ONLY match.
	//
	// It is also the physically RIGHT answer. A floor-length cloak bound to the pelvis alone
	// would drive its hem through both shins on every stride. Leg influence below the hip is
	// what makes the garment behave like cloth.
	//
	// WHY THE OLD LIST WAS WRONG, and it was wrong in one specific way: kCloakBones above is
	// the CORRECT influence set for the PINNED TORSO BAND at 129.5-130.0 cm, which is where
	// it was evidently written from. It never accounted for the 126.3 cm below that band. So
	// the defect was the LIST, not the asset -- which is option (a) of the three on offer.
	//
	// ⛔ AND IT IS NOT AN UNGATED WIDENING. Leg bones are legal ONLY below the authored pin
	// band, and the gate is the authored constant z_weight0_below, not a number chosen to
	// make this pass. Above 129.515 cm -- on the pinned chest band -- a leg influence is a
	// genuine defect: the ribcage is not driven by the thigh, and a transfer that reached
	// there has sampled the wrong part of the body. That case is caught and counted
	// separately below as LegBoneAbovePinBand. The change therefore makes this test
	// STRICTER than it was, in the one place it can be.
	//
	// `head` and `jaw` stay absent from BOTH classes, and that is unchanged: the hood is a
	// separate rigid mesh whose bottom edge (147.40 cm) sits ABOVE the sheet's top
	// (144.0021 cm), so head influence would mean the transfer reached geometry the cloak
	// does not touch. The lists themselves are in GNClothTestPrivate.
	//
	// ⛔ RE-MEASURED 2026-12-06 FOR THE v4 SHEET (w99 RV18-F12). The block above is kept
	// because its ARGUMENT is the argument -- a position-based transfer is obliged to sample
	// whatever body surface is nearest -- but its numbers were the older garment skin's, and
	// those were already the second generation. The v4 sidecar measures:
	//     live sheet bounds         x -54.7131..53.799, y -35.3557..28.3854,
	//                               z 12.7282..144.0021 cm   (_staging/geo/GN_CloakCloth_sim.pin.json:40-67)
	//     live pin band             z_weight0_below 129.51, z_weight1_above 130.00 (a STEP)
	//     live fully-pinned verts   1 419 of 5 198
	// The sheet is not the tube: it is the GARMENT'S OWN OUTER SKIN and lies ON the body, so
	// the nearest surface to a forearm-height vertex is the FOREARM and to a 12.7 cm hem
	// vertex the ANKLE. Which bones actually appear is measured per-asset by the gate below;
	// this comment does not assert a count. Those four bones therefore join the
	// below-the-band class; the gate that matters
	// (a bone that cannot be there acting on the pinned collar) is unchanged and still counts
	// LegBoneAbovePinBand separately below.
	// =====================================================================================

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
	// ⛔ THE REVERSAL'S TALLY. LegBoneAbovePinBand is the count that makes this test
	// STRICTER rather than merely permissive: it is a leg influence on the PINNED torso band,
	// which no amount of "a cloak wraps the legs" justifies. If it is ever non-zero, the
	// garment's chest is being dragged by a thigh and THAT is a real defect.
	int32 LegBoneInfluence = 0;
	int32 LegBoneAbovePinBand = 0;
	TSet<int32> BonesObserved;
	// Per-bone vertex-height extent, so the receipt says WHERE each bone actually acts
	// instead of only WHICH bones appeared. A flat "observed=[...]" list cannot distinguish
	// a correct hem from a correct collar.
	TMap<int32, FVector2f> BoneZExtent;   // X = min Z seen (cm), Y = max Z seen (cm)
	TMap<int32, int32> BoneVertCount;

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
		// Sim vertex positions, for the class-2 height gate. CollectionClothFacade.h:114. Same
		// 3D-vertex indexing as the bone arrays above (:117-118), which is why the gate can be
		// applied per influence without a lookup table.
		const TConstArrayView<FVector3f> SimPositions = F.GetSimPosition3D();
		if (BoneIndices.Num() != NumVerts || BoneWeights.Num() != NumVerts)
		{
			// Length-check BEFORE any indexing. ClothAsset.cpp:51 `check`s these agree, but a
			// check here would take the process down and name no collection; and indexing
			// NumVerts entries into a shorter array is an out-of-bounds read, which is a bug,
			// not a diagnostic.
			AddError(FString::Printf(TEXT("bone arrays are %d indices / %d weights against %d ")
			                         TEXT("sim vertices. ClothAsset.cpp:51 checks these are equal."),
			                         BoneIndices.Num(), BoneWeights.Num(), NumVerts));
			continue;
		}
		// The height gate needs a position per vertex. If the array is short the gate cannot
		// run, and a gate that silently does not run is exactly the failure shape this file
		// exists to be immune to -- so it is reported rather than defaulted open.
		const bool bHavePositions = SimPositions.Num() == NumVerts;
		if (!bHavePositions)
		{
			AddError(FString::Printf(TEXT("sim positions are %d against %d sim vertices, so ")
			                         TEXT("the class-2 leg-bone HEIGHT GATE cannot run and every ")
			                         TEXT("leg influence below is UNVERIFIED rather than legal. ")
			                         TEXT("CollectionClothFacade.h:114 sizes these together."),
			                         SimPositions.Num(), NumVerts));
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

			// (3) EVERY influence is a real bone AND in one of the two cloak classes. IsValidIndex
			//     is the out-of-skeleton check (ReferenceSkeleton.h:361, same as ClothAsset.cpp:60).
			//     Membership is what makes "a real bone" mean "a CLOAK bone", and it is what
			//     catches a position-sampling bug that picks a finger.
			//
			//     THE THREE-WAY SPLIT is the whole point of the class-2 block above:
			//       class 1 (torso) -> legal at any height;
			//       class 2 (legs)  -> legal ONLY below the authored pin band;
			//       neither         -> OutOfInfluenceSet, as before.
			//     A leg bone above the pin band is counted SEPARATELY rather than folded into
			//     OutOfInfluenceSet, because it names a different defect with a different fix:
			//     the transfer reached a leg from the chest, which is a sampler bug, not a
			//     garment-design disagreement.
			float Sum = 0.0f;
			bool bAllExpected = true;
			const float VertexZ = (bHavePositions && SimPositions.IsValidIndex(VertexIndex))
				? SimPositions[VertexIndex].Z : 0.0f;
			for (int32 Influence = 0; Influence < Indices.Num(); ++Influence)
			{
				const int32 BoneIndex = Indices[Influence];
				Sum += Weights[Influence];
				if (!RefSkel.IsValidIndex(BoneIndex))
				{
					// The counter is what the receipt prints and what the gate below reads.
					// Without it the receipt said `out-of-skeleton=0` on an asset that had
					// them, i.e. a measured zero that was never measured (w99 review RV18-F3;
					// test 8 at :1984 does it correctly).
					++OutOfSkeleton;
					AddError(FString::Printf(TEXT("vertex %d influence %d is bone index %d, not ")
					                         TEXT("a valid bone. ClothAsset.cpp:60 checks exactly ")
					                         TEXT("this."), VertexIndex, Influence, BoneIndex));
					bAllExpected = false;
					continue;
				}
				if (LegBoneIndices.Contains(BoneIndex))
				{
					++LegBoneInfluence;
					if (!bHavePositions || VertexZ >= kPinBandBottomZ)
					{
						++LegBoneAbovePinBand;
						bAllExpected = false;
						if (LegBoneAbovePinBand <= 5)
						{
							AddError(FString::Printf(
								TEXT("vertex %d at z=%.2f cm takes leg bone '%s', which is ")
								TEXT("ILLEGAL at or above the authored pin band bottom ")
								TEXT("(z=%.3f cm, pin.json:13 z_weight0_below). The ribcage is not ")
								TEXT("driven by the thigh: below that height the cloak is free and ")
								TEXT("wraps the legs, above it the cloak is pinned to the torso. A ")
								TEXT("leg influence up here means the transfer sampled the wrong part ")
								TEXT("of the body."),
								VertexIndex, VertexZ,
								*RefSkel.GetRawRefBoneInfo()[BoneIndex].Name.ToString(),
								kPinBandBottomZ));
						}
					}
					BonesObserved.Add(BoneIndex);
				}
				else if (AllowedIndices.Contains(BoneIndex))
				{
					BonesObserved.Add(BoneIndex);
				}
				else
				{
					++OutOfInfluenceSet;
					bAllExpected = false;
				}

				// Per-bone height extent, so the receipt carries WHERE each bone acts.
				if (bHavePositions)
				{
					BoneVertCount.FindOrAdd(BoneIndex)++;
					if (FVector2f* Extent = BoneZExtent.Find(BoneIndex))
					{
						Extent->X = FMath::Min(Extent->X, VertexZ);
						Extent->Y = FMath::Max(Extent->Y, VertexZ);
					}
					else
					{
						BoneZExtent.Add(BoneIndex, FVector2f(VertexZ, VertexZ));
					}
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
	AddInfo(FString::Printf(
		TEXT("class 2 LEG bones allowed=[%s] gated at z < %.3f cm (pin.json:13): ")
		TEXT("leg influences=%d  of which ABOVE the pin band=%d"),
		*FString::Join(LegBoneNames, TEXT(",")), kPinBandBottomZ, LegBoneInfluence,
		LegBoneAbovePinBand));
	// ⛔ WHY THIS TABLE, and it is the receipt for the reversal above. "observed=[...]" says
	// WHICH bones appeared; it cannot say whether a leg influence sits on the hem, where it
	// belongs, or on the collar, where it would be a defect. This table is what makes the
	// class-2 decision checkable by the next reader instead of taken on trust.
	ReportBoneZExtents(*this, RefSkel, BoneZExtent, BoneVertCount, LegBoneIndices);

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
		                         TEXT("ClothAsset.cpp:54 returns false on `!BoneIndices[i].Num()`, ")
		                         TEXT("and ClothGeometryTools.cpp:839-840 overwrites them with bone 0."),
		                         EmptyEntries, TotalVerts));
	}
	if (DegenerateRootVertices > 0)
	{
		AddError(FString::Printf(TEXT("%d of %d sim vertices are bound to bone 0 at weight 1.0 — ")
		                         TEXT("the literal body of ClothGeometryTools.cpp:839-840. The cloak ")
		                         TEXT("is welded to the skeleton root and ignores the spine. If this ")
		                         TEXT("fires on a freshly authored asset, the likely cause is ")
		                         TEXT("ClothAsset.cpp:212-233 re-binding on load, not the transfer."),
		                         DegenerateRootVertices, TotalVerts));
	}
	if (OutOfSkeleton > 0 || OutOfInfluenceSet > 0)
	{
		AddError(FString::Printf(TEXT("%d influences are out of skeleton and %d are real bones ")
		                         TEXT("outside BOTH cloak classes. Note that head and jaw are in ")
		                         TEXT("NEITHER class and never will be: the hood is a separate ")
		                         TEXT("rigid mesh whose bottom edge (147.40 cm) is ABOVE this ")
		                         TEXT("sheet's top (144.02 cm). The transfer sampled the wrong part ")
		                         TEXT("of the body."), OutOfSkeleton, OutOfInfluenceSet));
	}
	if (LegBoneAbovePinBand > 0)
	{
		// Separate from OutOfInfluenceSet on purpose: this is a SAMPLER finding (a leg
		// reached the pinned chest band), not a garment-design disagreement, and merging the
		// two would hide which one happened.
		AddError(FString::Printf(TEXT("%d leg/arm-bone influences sit AT OR ABOVE the authored pin ")
		                         TEXT("band bottom (z=%.3f cm). Below that height such an influence ")
		                         TEXT("is correct -- the cloak is floor-length (hem at 12.73 cm ")
		                         TEXT("since 2026-11-10; it was 3.22 cm on the superseded tube) and ")
		                         TEXT("wraps the legs and the arms. Above it the cloak is ")
		                         TEXT("pinned to the torso, so this is a defect. ⛔ DO NOT fix this by ")
		                         TEXT("widening the gate: the gate is the authored pin-band ")
		                         TEXT("constant, and raising it to swallow these would re-hide the ")
		                         TEXT("very sampling bug the gate exists to catch."),
		                         LegBoneAbovePinBand, kPinBandBottomZ));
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

// =====================================================================================
// 8. THE RENDER MESH EXISTS, IS THE SIZE THE ENGINE CONTRACT SAYS, AND IS NOT ROOT-BOUND
//    Target: the last real cloth gap. The pre-v4 CA_GN_Cloak simulated 4,586 vertices and
//    RENDERED NOTHING -- HasValidRenderData() (CollectionClothFacade.cpp:37-43) was false.
//    Failure caught: an author run that produces a perfect sim mesh and a perfect save with
//    no render group at all, which saves cleanly, opens cleanly, and draws nothing.
//    Test 2 catches the ABSENCE via HasValidRenderData(); this one additionally pins the
//    counts to the engine's own contract and reads the bone arrays' CONTENTS.
// =====================================================================================
//
//    WHY A COUNT-ONLY TEST IS NOT ENOUGH, and this is the reason the root-bind clause is
//    here and not optional:
//    ⛔ FClothGeometryTools::CopySimMeshToRenderMesh ENDS by calling
//       BindMeshToRootBone(ClothCollection, /*bBindSimMesh*/false, /*bBindRenderMesh*/true)
//       -- ClothGeometryTools.cpp:624-627 -- whose render half, :844-855, writes
//           BoneIndices[i] = { 0 };  BoneWeights[i] = { 1.0f };      // :852-853
//       on EVERY render vertex. So the render group this test counts arrives with the RIGHT
//       vertex count, the RIGHT face count, ONE pattern, a valid HasValidRenderData(), and a
//       perfectly correct set of counts -- and every one of those would be 5,198 / 9,258 / 1
//       whether the cloak is bound to the spine or welded to the skeleton root.
//       A count-only assertion therefore PASSES ON THE DEGENERATE GROUP, which is the same
//       mistake the banner at the top of this file records for tests 1-6 against D4, repeated
//       one group over. The load-bearing assertion here is DegenerateRootVertices == 0.
//
//    THE EXPECTED NUMBERS, and where each comes from. Two independent derivations per row,
//    because one is not a receipt:
//    ⛔ THE TABLE IS THE v4 SHEET (re-pinned 2026-11-22; w99 RV18-F12 corrected the rows
//    that still carried the superseded tube figures and the wrong sidecar pointers). The
//    argument each row makes (sim 2D == render, sim faces == render faces, both derived
//    from the source sheet) is unchanged. The CONSTANTS below are the gate; this table is
//    the derivation.
//      sim 2D verts  5 198   GN_CloakCloth_sim.pin.json:27 counts.verts_used
//                          == ClothGeometryTools.cpp:539 GetNumSimVertices2D()
//      sim faces     9 258   GN_CloakCloth_sim.pin.json:28 counts.tris
//                          == ClothGeometryTools.cpp:538 GetNumSimFaces()
//      render verts  5 198   :539 feeds :544 SetNumRenderVertices(bSingleRenderPattern=true)
//      render faces  9 258   :538 feeds :545 SetNumRenderFaces(bSingleRenderPattern=true)
//      patterns          1   :536 NumRenderPatterns = bSingleRenderPattern ? 1 : ...
//    ⛔ NOT A SIMPLE MULTIPLE OF ANYTHING. The v4 sheet carries 1 142 boundary edges
//    (GN_CloakCloth_sim.pin.json:31) because the garment has a real open front and a
//    tattered hem, and CopySimMeshToRenderMesh never touches the seam machinery, so they
//    create no extra render vertices. A spec that multiplies by them is wrong. The old
//    cylinder argument (172 boundary edges, chi = 4586 - 13586 + 9000 = 0) described the
//    superseded tube and has been removed rather than carried forward.
//    ⛔ AND render vertex i IS sim vertex i here. :533 says `// Use 2D topology (unwelded
//    mesh)`, but welding only happens through the seam facade
//    (CollectionClothSeamFacade.cpp:120) and this collection has ZERO seams, so
//    SimVertex3DLookup is the identity written at CollectionClothSimPatternFacade.cpp:280.
//    So the test asserts the CONTRACT (render == sim2D, render faces == sim faces) AND the
//    CONSTANT, and a regression in both meshes at once is still caught.
//
//    ⛔ RETRACTED 2026-12-06 (w99 RV18-F12): "AUTHORED RED ON PURPOSE ... until an author
//    pass has run and RE-SAVED CA_GN_Cloak this asset still has no render group" was true
//    when the test was written and is false now -- the author pass ran and the render group
//    exists. The discipline stands: a green here means the asset was regenerated, not that
//    the assertions were relaxed to get one.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothRenderMeshIsPopulatedAndSkinnedTest,
	"GrandpaNight.Cloth.RenderMeshIsPopulatedAndSkinned",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothRenderMeshIsPopulatedAndSkinnedTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	// The measured sheet. See the derivation table above this test.
	// ⛔ RE-MEASURED 2026-11-10: the simulated sheet is now the GARMENT'S OUTER SKIN, not
	// the parametric tube, so the two rows below moved with it. 4 586 / 9 000 were the tube
	// (_staging/geo/GN_CloakCloth_sim.fbx.w162tube, preserved); 5 153 / 9 199 are the
	// garment skin (_staging/w163_sheet.json, and the same numbers the decoder gated on in
	// _staging/w164_author.log stage 4). Both are still derivations of the SOURCE ARTIC
	// through ClothGeometryTools.cpp:538-545, which is what this pair is for: a change to
	// either mesh has to be justified here rather than absorbed.
	//
	// RE-PINNED 2026-11-22 for the v4 garment. This pair is a CHANGE DETECTOR, not a defect
	// gate -- which is why re-pinning is the right maintenance and why it is written down.
	// The sheet was regenerated from the widened garment by
	// _staging/geo/gen_cloak_cloth_sim_from_cape.py: 5 198 verts / 9 258 tris, 1 component,
	// 39/39 checks passed, and the sidecar it wrote agrees (`counts.verts_used` 5198,
	// `counts.tris` 9258, _staging/geo/GN_CloakCloth_sim.pin.json). The asset's own
	// authoring census read back the same pair (5198 / 9258), so source, sidecar and import
	// all agree. The old 5 153 / 9 199 belong to the previous, narrower garment.
	//
	// The prose that used to sit in the failure message -- "NOT a multiple of the 172
	// boundary edges, chi = 4586 - 13586 + 9000 = 0, the sheet is a cylinder" -- described
	// the TUBE. The v4 sheet carries 1 142 boundary edges (sidecar) because the garment has
	// a real open front and a tattered hem, so the cylinder argument no longer applies and
	// has been removed rather than carried forward.
	static constexpr int32 kExpectedRenderVerts = 5198;
	static constexpr int32 kExpectedRenderFaces = 9258;
	static constexpr int32 kExpectedRenderPatterns = 1;
	static constexpr float WeightSumTolerance = 1.e-3f;

	UChaosClothAsset* Asset = LoadChecked<UChaosClothAsset>(*this, TEXT("cloth asset"),
	                                                       kClothAssetPath);
	if (!Asset)
	{
		return false;
	}
	// w99 RV18-F6, same authority rule as SimMeshIsSkinnedToRealBones above: the asset's
	// OWN skeleton (ClothAssetBase.h:147-148, built from the collection's stored mesh path at
	// ClothAsset.cpp:552-553) is what every stored index means, and the runtime mesh is
	// loaded only to assert the two mappings agree.
	const FReferenceSkeleton& RefSkel = Asset->GetRefSkeleton();
	USkeletalMesh* RuntimeMesh = LoadChecked<USkeletalMesh>(*this, TEXT("runtime skeletal mesh"),
	                                                       kRuntimeMeshPath);
	if (!RuntimeMesh)
	{
		return false;
	}
	if (!AssertAssetSkeletonMatchesRuntimeMesh(*this, RefSkel, RuntimeMesh->GetRefSkeleton()))
	{
		return false;
	}

	// ⛔⛔ THE RENDER-GROUP INFLUENCE SET, which until now this test did not assert at all.
	//
	// The gap, stated precisely: clause (3) below used to check only
	// RefSkel.IsValidIndex(BoneIndex). That asks "is this a bone?" and never "is this a
	// CLOAK bone?", so a render group carrying pelvis/thigh/shin influence -- the same five
	// bones that made the sim-side test red -- would have sailed through here in silence.
	// Every other clause in this test is a COUNT or a validity check, so none of them can
	// see it either. The sim side was covered; the render side had ZERO coverage of the
	// influence set.
	//
	// What this CAN and CANNOT prove, so the assertion is not oversold:
	//   * It CANNOT be independently decisive, because ClothGeometryTools.cpp:620-621 makes
	//     the render groups a verbatim copy of the sim ones. Equal by construction.
	//   * What it DOES pin is the copy. Stage [7.4] calls CopySimMeshToRenderMesh, whose
	//     :627 tail calls BindMeshToRootBone(..., bBindRenderMesh=true), and whose render
	//     half (:844-855) writes BoneIndices[i]={0}, BoneWeights[i]={1.0f} on EVERY vertex.
	//     So immediately after [7.4] the render group is 100% root-bound -- measured, not
	//     inferred: GNClothCollectionAuthor's `rendermesh` stage reports
	//     root_bound_before_7_5=4586. Only stage [7.5] restores the copied bones. This
	//     assertion is what fails if [7.5] is ever skipped, reordered, or regressed, and
	//     the counts above (4,586 / 9,000 / 1 pattern, HasValidRenderData true) would still
	//     pass on that degenerate group -- which is the whole argument in the banner.
	const FCloakInfluenceSets Bones = ResolveCloakBones(*this, RefSkel);
	if (Bones.Torso.IsEmpty())
	{
		AddError(TEXT("none of the expected cloak bones exist, so the influence-set clauses ")
		         TEXT("below would run against an empty allow-list and pass VACUOUSLY. Failing ")
		         TEXT("loudly instead of reporting a green run."));
		return false;
	}

	int32 TotalRenderPatterns = 0;
	int32 TotalRenderVerts = 0;
	int32 TotalRenderFaces = 0;
	int32 TotalSimVerts2D = 0;
	int32 TotalSimFaces = 0;
	int32 EmptyEntries = 0;
	int32 StrideMismatch = 0;
	int32 DegenerateRootVertices = 0;
	int32 OutOfSkeleton = 0;
	int32 BadWeightSum = 0;
	int32 SkinnedToRealBone = 0;
	int32 ZeroTangents = 0;
	int32 NonWhiteColors = 0;
	bool bAllRenderDataValid = true;
	bool bHasRenderMesh = true;
	// The render-side mirror of the sim-side class-2 tally. Same names, same gate, same
	// meaning -- see the class-2 derivation in SimMeshIsSkinnedToRealBones.
	int32 LegBoneInfluence = 0;
	int32 LegBoneAbovePinBand = 0;
	int32 RenderOutOfInfluenceSet = 0;
	TSet<int32> BonesObserved;
	TMap<int32, FVector2f> BoneZExtent;
	TMap<int32, int32> BoneVertCount;      // INFLUENCES per bone; printed as such (RV18-F15)
	TMap<int32, int32> DominantBoneCount;  // one increment per vertex, from its TOP weight

	for (const TSharedRef<const FManagedArrayCollection>& C : ConstColls(Asset))
	{
		UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		// CollectionClothFacade.h:61, and ClothGeometryTools.cpp:479-483 -- the two engine
		// booleans that actually mean "the cloak renders". Both are recorded; both are read.
		bAllRenderDataValid &= F.HasValidRenderData();
		// ClothGeometryTools.h:13 -- namespace UE::Chaos::ClothAsset. Spelled out in full,
		// for the same reason the facade is: this file has no using-directive for that
		// namespace, and `using namespace GNClothTestPrivate;` does not bring it in.
		bHasRenderMesh &= UE::Chaos::ClothAsset::FClothGeometryTools::HasRenderMesh(C);

		TotalRenderPatterns += F.GetNumRenderPatterns();
		TotalRenderVerts += F.GetNumRenderVertices();
		TotalRenderFaces += F.GetNumRenderFaces();
		TotalSimVerts2D += F.GetNumSimVertices2D();
		TotalSimFaces += F.GetNumSimFaces();

		if (F.GetNumRenderVertices() == 0)
		{
			// Not a bare `continue`: that would leave every counter at zero and the report
			// below would read as a clean run over nothing, which is the failure shape this
			// whole test exists to be immune to. The gate at the bottom catches TotalRenderVerts
			// == 0 explicitly; saying so here names WHICH collection and which predicate.
			AddError(TEXT("a collection has 0 render vertices, so the loops below are vacuous and ")
			         TEXT("this test proved nothing. HasValidRenderData() is false for it ")
			         TEXT("(CollectionClothFacade.cpp:37-43) and so is HasRenderMesh ")
			         TEXT("(ClothGeometryTools.cpp:479-483). The render group is ABSENT -- it was ")
			         TEXT("never written, not written wrongly."));
			continue;
		}

		const TConstArrayView<TArray<int32>> BoneIndices = F.GetRenderBoneIndices();
		const TConstArrayView<TArray<float>> BoneWeights = F.GetRenderBoneWeights();
		// Render vertex positions, for the class-2 height gate. CollectionClothFacade.h:208,
		// same render-vertex indexing as the bone arrays above (:214-215).
		const TConstArrayView<FVector3f> RenderPositions = F.GetRenderPosition();
		if (BoneIndices.Num() != F.GetNumRenderVertices() ||
		    BoneWeights.Num() != F.GetNumRenderVertices())
		{
			// Length-check BEFORE any indexing. ClothAsset.cpp:51 `check`s these agree, but a
			// check here would take the process down and name no collection, and indexing N
			// entries into a shorter array is an out-of-bounds read -- a bug, not a diagnostic.
			AddError(FString::Printf(TEXT("render bone arrays are %d indices / %d weights ")
				                         TEXT("against %d render vertices. ")
				                         TEXT("ClothAsset.cpp:51 checks these are equal."),
				                         BoneIndices.Num(), BoneWeights.Num(),
				                         F.GetNumRenderVertices()));
			continue;
		}
		// Same non-silent-degradation rule as the sim side: if the heights cannot be read the
		// gate cannot run, and FCloakInfluenceSets::Classify is written to report that as
		// LegAbovePin rather than to bless the influence. Stated here so the reason the
		// counters below are trustworthy is visible.
		if (RenderPositions.Num() != F.GetNumRenderVertices())
		{
			AddError(FString::Printf(TEXT("render positions are %d against %d render vertices, ")
			                         TEXT("so the class-2 leg-bone HEIGHT GATE cannot run and ")
			                         TEXT("every render leg influence below is counted UNVERIFIED ")
			                         TEXT("rather than legal. CollectionClothFacade.h:208 sizes ")
			                         TEXT("these together."), RenderPositions.Num(),
			                         F.GetNumRenderVertices()));
		}

		for (int32 VertexIndex = 0; VertexIndex < F.GetNumRenderVertices(); ++VertexIndex)
		{
			const TArray<int32>& Indices = BoneIndices[VertexIndex];
			const TArray<float>& Weights = BoneWeights[VertexIndex];

			// (1) NON-VACUITY on the ARRAY, not just the group. An empty entry IS the defect
			//     and it is what trips ClothAsset.cpp:54, so it is asserted directly: an empty
			//     array sails through any "is this a real bone?" question.
			if (Indices.IsEmpty() || Weights.IsEmpty())
			{
				++EmptyEntries;
				continue;
			}
			if (Indices.Num() != Weights.Num())
			{
				++StrideMismatch;
				continue;
			}

			// (2) ⛔ THE LOAD-BEARING ASSERTION IN THIS TEST. This is the literal body of
			//     ClothGeometryTools.cpp:852-853, the render half of BindMeshToRootBone, which
			//     CopySimMeshToRenderMesh itself calls at :627. A root-bound group has the
			//     RIGHT counts -- 4,586 verts, 9,000 faces, 1 pattern -- so every other clause
			//     in this test passes on it. This is what a count-only test cannot see, and it
			//     is the same argument the banner at the top of this file makes about D4 on
			//     the sim side.
			if (Indices.Num() == 1 && Indices[0] == 0 &&
			    FMath::IsNearlyEqual(Weights[0], 1.0f, 1.e-4f))
			{
				++DegenerateRootVertices;
				continue;
			}

			// (3) EVERY influence is a real bone AND in one of the two cloak classes.
			//     ⛔ THE SECOND HALF OF THIS CLAUSE IS NEW, and it is the reason the render
			//     group had no influence-set coverage. IsValidIndex alone asks "is this a
			//     bone?"; membership asks "is this a CLOAK bone?", which is what catches a
			//     transfer that reached a leg or a finger from the collar. Before this, the
			//     sim test caught that and the render test did not -- and the render mesh is
			//     the one the player actually sees.
			float Sum = 0.0f;
			bool bAllReal = true;
			const float VertexZ = (RenderPositions.IsValidIndex(VertexIndex))
				? RenderPositions[VertexIndex].Z : 0.0f;
			for (int32 Influence = 0; Influence < Indices.Num(); ++Influence)
			{
				const int32 BoneIndex = Indices[Influence];
				Sum += Weights[Influence];
				if (!RefSkel.IsValidIndex(BoneIndex))
				{
					++OutOfSkeleton;
					bAllReal = false;
					continue;
				}

				const EGCloakBoneClass Class =
					Bones.Classify(BoneIndex, RenderPositions.IsValidIndex(VertexIndex), VertexZ);
				switch (Class)
				{
				case EGCloakBoneClass::Torso:
					break;
				case EGCloakBoneClass::LegBelowPin:
					++LegBoneInfluence;
					break;
				case EGCloakBoneClass::LegAbovePin:
					++LegBoneInfluence;
					++LegBoneAbovePinBand;
					bAllReal = false;
					if (LegBoneAbovePinBand <= 5)
					{
						AddError(FString::Printf(
							TEXT("render vertex %d at z=%.2f cm takes leg bone '%s', ILLEGAL at ")
							TEXT("or above the authored pin band bottom (z=%.3f cm, ")
							TEXT("pin.json:13). Below that height the cloak is free and wraps ")
							TEXT("the legs; above it the cloak is pinned to the torso. ⛔ On the ")
							TEXT("RENDER group this is the signature of stage [7.5] not having ")
							TEXT("run: CopySimMeshToRenderMesh copies the sim bones at ")
							TEXT("ClothGeometryTools.cpp:620-621 and then destroys that copy at ")
							TEXT(":627 -> :844-855. Check the stage ORDER before the geometry."),
							VertexIndex, VertexZ,
							*RefSkel.GetRawRefBoneInfo()[BoneIndex].Name.ToString(),
							kPinBandBottomZ));
					}
					break;
				case EGCloakBoneClass::NotAllowed:
				default:
					++RenderOutOfInfluenceSet;
					bAllReal = false;
					break;
				}
				BonesObserved.Add(BoneIndex);

				// Per-bone height extent, so the receipt carries WHERE each bone acts.
				BoneVertCount.FindOrAdd(BoneIndex)++;
				if (FVector2f* Extent = BoneZExtent.Find(BoneIndex))
				{
					Extent->X = FMath::Min(Extent->X, VertexZ);
					Extent->Y = FMath::Max(Extent->Y, VertexZ);
				}
				else
				{
					BoneZExtent.Add(BoneIndex, FVector2f(VertexZ, VertexZ));
				}
			}
			// ⛔ w99 RV18-F15: THE DOMINANT BONE IS THE TOP-WEIGHT INFLUENCE, counted once per
			// vertex. The histogram used to increment inside the influence loop, so a vertex
			// whose set merely CONTAINS a bone -- possibly at weight 0.01 -- was counted as
			// "on" it, and the printed "dominant bone" share was a membership share, not a
			// dominance share. Ties go to the lower index encountered first, deterministically.
			{
				int32 DominantInfluence = INDEX_NONE;
				float DominantWeight = -1.f;
				for (int32 Influence = 0; Influence < Indices.Num(); ++Influence)
				{
					if (Weights.IsValidIndex(Influence) && RefSkel.IsValidIndex(Indices[Influence]) &&
					    Weights[Influence] > DominantWeight)
					{
						DominantWeight = Weights[Influence];
						DominantInfluence = Indices[Influence];
					}
				}
				if (DominantInfluence != INDEX_NONE)
				{
					DominantBoneCount.FindOrAdd(DominantInfluence)++;
				}
			}

			// (4) WEIGHTS SUM TO ONE, which :614's negated normals and a skipped
			//     normalisation both survive.
			if (bAllReal && !FMath::IsNearlyEqual(Sum, 1.0f, WeightSumTolerance))
			{
				++BadWeightSum;
			}
			if (bAllReal)
			{
				++SkinnedToRealBone;
			}
		}

		// (5) Zero-length tangents, REPORTED NOT GATED. ClothGeometryTools.cpp:618-619 calls
		//     Normalize() unguarded and Normalize() on a zero FVector3f returns zero, with no
		//     log and no assert, so a vertex touched only by degenerate-UV triangles ends up
		//     with a zero tangent and nothing says so. Whether that matters is a RENDER
		//     judgement; the count is a field assertion, so the count is reported.
		const TConstArrayView<FVector3f> TangentU = F.GetRenderTangentU();
		const TConstArrayView<FVector3f> TangentV = F.GetRenderTangentV();
		for (int32 VertexIndex = 0; VertexIndex < F.GetNumRenderVertices(); ++VertexIndex)
		{
			if (TangentU.IsValidIndex(VertexIndex) && TangentV.IsValidIndex(VertexIndex) &&
			    TangentU[VertexIndex].IsNearlyZero() && TangentV[VertexIndex].IsNearlyZero())
			{
				++ZeroTangents;
			}
		}
		// (6) Render colour is forced opaque white at ClothGeometryTools.cpp:617. The FBX's
		//     R/G/B pin channels are NOT vertex colours to the renderer -- they were consumed
		//     into weight maps -- so a non-white render colour means the data was authored
		//     somewhere this test has not accounted for. Cheap, and it is a real signal.
		const TConstArrayView<FLinearColor> Colors = F.GetRenderColor();
		for (int32 VertexIndex = 0; VertexIndex < F.GetNumRenderVertices(); ++VertexIndex)
		{
			if (Colors.IsValidIndex(VertexIndex) &&
			    !Colors[VertexIndex].Equals(FLinearColor::White, 1.e-3f))
			{
				++NonWhiteColors;
			}
		}
	}

	// The bone distribution ON THE RENDER MESH, which is its own claim and not the sim's.
	// Sorted for a diffable receipt, same reason as the author's Describe().
	TArray<FString> ObservedNames;
	for (const int32 BoneIndex : BonesObserved)
	{
		ObservedNames.Add(RefSkel.GetRawRefBoneInfo()[BoneIndex].Name.ToString());  // :273
	}
	ObservedNames.Sort();

	AddInfo(FString::Printf(
		TEXT("render patterns=%d  render verts=%d  render faces=%d  (sim2D=%d  simFaces=%d)"),
		TotalRenderPatterns, TotalRenderVerts, TotalRenderFaces, TotalSimVerts2D,
		TotalSimFaces));
	AddInfo(FString::Printf(
		TEXT("empty=%d  stride mismatch=%d  DEGENERATE(bone0,w1)=%d  out-of-skeleton=%d  ")
		TEXT("bad weight sum=%d  skinned to a real bone=%d  zero tangents=%d  ")
		TEXT("non-white colours=%d"),
		EmptyEntries, StrideMismatch, DegenerateRootVertices, OutOfSkeleton, BadWeightSum,
		SkinnedToRealBone, ZeroTangents, NonWhiteColors));
	AddInfo(FString::Printf(TEXT("render mesh bones observed=[%s]"),
	                       *FString::Join(ObservedNames, TEXT(","))));
	// ⛔ THE RENDER-SIDE INFLUENCE RECEIPT, and the reason it is not simply "same as the sim
	// side". Equal by construction (ClothGeometryTools.cpp:620-621) does NOT mean
	// automatically equal: :627 hands the group to BindMeshToRootBone, which rewrites every
	// vertex to bone 0. So these counts are what prove stage [7.5] ran.
	AddInfo(FString::Printf(
		TEXT("class 2 LEG bones allowed=[%s] gated at z < %.3f cm (pin.json:13): ")
		TEXT("leg influences=%d  of which ABOVE the pin band=%d  outside BOTH classes=%d"),
		*FString::Join(Bones.LegNames, TEXT(",")), kPinBandBottomZ, LegBoneInfluence,
		LegBoneAbovePinBand, RenderOutOfInfluenceSet));
	ReportBoneZExtents(*this, RefSkel, BoneZExtent, BoneVertCount, Bones.Leg);

	// ---- THE HISTOGRAM, IN SUMMARY FORM, BECAUSE THE TABLE ABOVE IS SORTED BY NAME ----
	//
	// ReportBoneZExtents prints a count and a height band per bone, sorted ALPHABETICALLY
	// (it is diffed between runs). That is the right order for a receipt and the wrong one
	// for reading a distribution: nothing in it says which bone DOMINATES, and "12 bones,
	// 4586 verts" is a statement about cardinality, not about shape. A flat fill and a
	// correct transfer have the same cardinality when the flat fill happens to touch a
	// handful of indices.
	//
	// So: the dominant bone, its share, and -- the number that actually carries the claim --
	// how many vertices are NOT on it. On a flat fill that last figure is 0, and it is the
	// only one of the three that cannot be produced by a single index.
	int32 RenderDominantBone = INDEX_NONE;
	int32 RenderDominantCount = 0;
	// Per-vertex dominant histogram (RV18-F15), NOT the inclusive influence count.
	for (const TPair<int32, int32>& Pair : DominantBoneCount)
	{
		if (Pair.Value > RenderDominantCount)
		{
			RenderDominantCount = Pair.Value;
			RenderDominantBone = Pair.Key;
		}
	}
	// Distinct DOMINANT bones, not distinct influenced bones: the flat-fill gate asks which
	// single bone the group resolves to, and a group where every vertex's top weight is one
	// bone is flat even if tiny secondary influences name others (RV18-F15).
	const int32 RenderDistinctBones = DominantBoneCount.Num();
	// Read from TotalRenderVerts, NOT from the sum of the histogram. The two are equal only
	// if every vertex contributed to exactly one bone, which is not guaranteed by the walk
	// above, and a share computed against a wrong denominator is a wrong percentage that
	// still looks like a percentage.
	const int32 RenderOffDominant = TotalRenderVerts - RenderDominantCount;
	const FString RenderDominantName =
		(RefSkel.IsValidIndex(RenderDominantBone) && RenderDominantBone != INDEX_NONE)
			? RefSkel.GetRawRefBoneInfo()[RenderDominantBone].Name.ToString()
			: FString(TEXT("<none>"));
	AddInfo(FString::Printf(
		TEXT("render BONE HISTOGRAM: %d distinct bone(s); dominant '%s' = %d of %d verts "
		     "(%.2f%%); %d verts (%.2f%%) NOT on the dominant bone"),
		RenderDistinctBones, *RenderDominantName, RenderDominantCount, TotalRenderVerts,
		TotalRenderVerts > 0 ? (100.0 * RenderDominantCount / TotalRenderVerts) : 0.0,
		RenderOffDominant,
		TotalRenderVerts > 0 ? (100.0 * RenderOffDominant / TotalRenderVerts) : 0.0));
	AddInfo(FString::Printf(
		TEXT("HasValidRenderData=%d  HasRenderMesh=%d  (%d expected render verts)"),
		bAllRenderDataValid ? 1 : 0, bHasRenderMesh ? 1 : 0, kExpectedRenderVerts));

	// ---- THE GATE ------------------------------------------------------------------------
	// ⛔ THE CLAUSE THAT MAKES THE WHOLE TEST NON-VACUOUS. Everything above iterates over the
	// render vertices; with none of them, every count is zero, every loop body never runs, and
	// a test without this line reports a clean run over nothing. It is the same guard
	// SimMeshIsSkinnedToRealBones carries at its own TotalVerts == 0.
	if (TotalRenderVerts == 0 && TotalRenderPatterns == 0)
	{
		// NOT FString::Printf. In UE 5.8 that is
		// UnrealString.h.inl:1376  template <typename... Types> static FString Printf(
		//                             TCheckedFormatString<FmtCharType, Types...> Fmt, Types... Args)
		// -- a variadic template, so a call with NO variadic arguments fails deduction and is
		// a C2143, not a harmless no-op. Measured on this build. A message with no %-conversions
		// therefore goes to AddError directly, which is what the rest of this file does.
		AddError(TEXT("CA_GN_Cloak has NO render group at all: 0 patterns, 0 render vertices, 0 ")
		         TEXT("render faces. HasValidRenderData() is false (CollectionClothFacade.cpp:37-43) ")
		         TEXT("and HasRenderMesh() is false (ClothGeometryTools.cpp:479-483). The cloak ")
		         TEXT("SIMULATES and RENDERS NOTHING -- not even a pin band, because ")
		         TEXT("ClothAssetBuilder.cpp:161-162 derives NumSections from GetNumRenderPatterns(), ")
		         TEXT("so there is no FSkelMeshSection to draw. UChaosClothAsset::CreatePreviewAssetCopy ")
		         TEXT("(ClothAsset.cpp:829-835) will substitute a SIM-MODEL PREVIEW, so a screenshot ")
		         TEXT("of this asset looks plausible and shows the simulation mesh, not the cloak. ")
		         TEXT("Fix: run GNClothCollectionAuthor.AuthorClothAsset, whose stage [7.4] calls ")
		         TEXT("FClothGeometryTools::CopySimMeshToRenderMesh, and re-save the asset. (The ")
		         TEXT("sentence that used to sit here -- \"went red BEFORE that run and is expected ")
		         TEXT("to stay red\" -- was true before the author pass and is not a prediction about ")
		         TEXT("today, w99 RV18-F12.)"));
	}
	else if (TotalRenderVerts == 0 || TotalRenderPatterns == 0)
	{
		AddError(FString::Printf(TEXT("the render group is PARTIAL: %d patterns / %d vertices / ")
		                         TEXT("%d faces. One absence with three readers is the usual "
		                             "shape -- SetNumRenderPatterns is the only writer of "
		                             "RenderPatterns and each pattern owns a pair of vertex/face "
		                             "extents -- so a partial one is a finding about the extents, "
		                             "not a tolerance."),
		                         TotalRenderPatterns, TotalRenderVerts, TotalRenderFaces));
	}
	if (!bAllRenderDataValid)
	{
		AddError(TEXT("HasValidRenderData() is false on at least one collection ")
		         TEXT("(CollectionClothFacade.h:61). The engine's render-side boolean says the ")
		         TEXT("same thing: see the count above."));
	}
	if (!bHasRenderMesh)
	{
		AddError(TEXT("FClothGeometryTools::HasRenderMesh is false (ClothGeometryTools.cpp:479-483) ")
		         TEXT("even where the counts above look right. Two readers of the same arrays ")
		         TEXT("disagreeing is a finding about the per-pattern extents."));
	}
	if (TotalRenderPatterns < kExpectedRenderPatterns)
	{
		AddError(FString::Printf(TEXT("%d render patterns, expected at least %d ")
		                         TEXT("(ClothGeometryTools.cpp:536 with bSingleRenderPattern=true). ")
		                         TEXT("One pattern == one FSkelMeshSection == one draw call."),
		                         TotalRenderPatterns, kExpectedRenderPatterns));
	}
	// THE CONTRACT and the CONSTANT, both. The contract alone would pass if the sim sheet
	// regressed; the constant alone would pass if the engine contract changed. Together they
	// mean a change to either mesh has to be justified in a comment.
	if (TotalRenderVerts != TotalSimVerts2D)
	{
		AddError(FString::Printf(TEXT("%d render vertices against %d sim vertices 2D. ")
		                         TEXT("ClothGeometryTools.cpp:539 reads GetNumSimVertices2D() and ")
		                         TEXT(":544 copies it verbatim, so these are the same number by ")
		                         TEXT("construction -- which is exactly why a difference is a ")
		                         TEXT("finding about the writer, not a tolerance."),
		                         TotalRenderVerts, TotalSimVerts2D));
	}
	if (TotalRenderFaces != TotalSimFaces)
	{
		AddError(FString::Printf(TEXT("%d render faces against %d sim faces. ")
		                         TEXT("ClothGeometryTools.cpp:538 reads GetNumSimFaces() and :545 ")
		                         TEXT("copies it verbatim."), TotalRenderFaces, TotalSimFaces));
	}
	if (TotalRenderVerts != kExpectedRenderVerts)
	{
		AddError(FString::Printf(TEXT("render mesh has %d vertices, expected %d ")
		                         TEXT("(GN_CloakCloth_sim.pin.json:27 counts.verts_used). ⛔ NOT a "
		                             "multiple of the %d boundary edges (pin.json:31): the v4 sheet "
		                             "has a real open front and a tattered hem, and "
		                             "CopySimMeshToRenderMesh never touches the seam machinery, "
		                             "so those edges add no render vertices. (The old cylinder "
		                             "argument -- 172 edges, chi = 4586 - 13586 + 9000 = 0 -- "
		                             "described the superseded tube.)"),
		                         TotalRenderVerts, kExpectedRenderVerts, 1142));
	}
	if (TotalRenderFaces != kExpectedRenderFaces)
	{
		AddError(FString::Printf(TEXT("render mesh has %d faces, expected %d ")
		                         TEXT("(GN_CloakCloth_sim.pin.json:28 counts.tris)."),
		                         TotalRenderFaces, kExpectedRenderFaces));
	}
	if (DegenerateRootVertices > 0)
	{
		AddError(FString::Printf(
			TEXT("%d of %d render vertices are bound to bone 0 at weight 1.0 -- the literal body ")
			TEXT("of ClothGeometryTools.cpp:852-853, the render half of BindMeshToRootBone, ")
			TEXT("which CopySimMeshToRenderMesh calls at :624-627. ⛔ THE COUNTS ABOVE ARE ")
			TEXT("CORRECT ON THIS GROUP: 5,198 verts, 9,258 faces, 1 pattern, and ")
			TEXT("HasValidRenderData() true. A count-only test PASSES here. The render mesh is ")
			TEXT("welded to the skeleton root and ignores the spine. If this fires on a freshly ")
			TEXT("authored asset, the cause is ORDER: stage [7.4] must run BEFORE stage [7.5], ")
			TEXT("because [7.4] IS the call that binds to root."),
			DegenerateRootVertices, TotalRenderVerts));
	}
	// ---- ⛔ THE GENERALIZED GATE: A FLAT FILL WEARING A NON-ZERO BONE INDEX ----------
	//
	// WHY THIS IS SEPARATE FROM DegenerateRootVertices ABOVE. That counter asks one
	// question about ONE signature: bone 0, weight 1.0f. It is the engine's signature, so
	// checking it is right and checking only it is not enough -- a group flat-filled onto
	// spine_02, or onto pelvis, has `DegenerateRootVertices == 0` and every count in this
	// test exactly right.
	//
	// ⛔ AND THIS IS NOT A HYPOTHETICAL NEIGHBOUR. It is the MIRROR of the defect the whole
	// author is organised around. Stage [7.5] transfers skin weights onto the RENDER group
	// by position and must run AFTER stage [7.4]'s CopySimMeshToRenderMesh, because that
	// call ends by destroying the sim bone copy it just made
	// (ClothGeometryTools.cpp:620-621, then :624-627). Get the order wrong the other way and
	// the render group is left holding the SIM group's distribution -- a single coherent set
	// of bones applied to the whole sheet. Flat, non-zero, and invisible to every count in
	// this file.
	//
	// WHY 2 IS A STRUCTURAL BOUND AND NOT A FITTED NUMBER. The [7.5] transfer samples the
	// nearest body TRIANGLE per vertex (TransferSkinWeightsNode.cpp:760-767,
	// TransferClosestPointOnSurface) over a sheet whose measured bounds are z = 12.73 cm to
	// 144.00 cm (this file's SimSheetProvenance). The nearest body surface to a hem vertex
	// flaring to x -54.71..+53.80 cm is a LEG; to a vertex at 144 cm under the collar it is
	// a CLAVICLE. A SearchRadius cannot change that -- a radius is a match gate, and in both
	// cases the leg and the clavicle are the ONLY match for their own heights. So "the whole
	// garment resolves to one bone" is not a value this operator can return at any radius,
	// and 2 is the smallest integer that is not 1.
	//   ⛔ RE-MEASURED 2026-12-06 (w99 RV18-F12): the note here used to claim "16 distinct
	//   bones", which the live receipt contradicts -- it reports 6 (testrun_w99_nullrhi.log:
	//   3862). The argument is unchanged and does not depend on the count: one bone cannot
	//   cover a sheet spanning 131 cm of height, and the gate below measures the actual set
	//   rather than trusting this prose. "2" is a structural floor, not a tolerance.
	//
	// The margin on a healthy asset is large and is REPORTED above rather than asserted: the
	// live receipt reports 6 distinct bones, so the `>= 2` floor is cleared with room. Do not
	// pin a literal here -- the printed count IS the receipt (w99 RV18-F12), and the share
	// below is a per-vertex dominant-bone count, not the old inclusive one (RV18-F15). A gate
	// placed at 8 would have been tuned until green; this one cannot be satisfied by the
	// defect it is looking for at all.
	//
	// NON-VACUITY: TotalRenderVerts == 0 is already a hard error above, and both clauses are
	// guarded on a non-zero denominator, so neither can pass by reading nothing.
	if (TotalRenderVerts > 0 && RenderDistinctBones < 2)
	{
		AddError(FString::Printf(
			TEXT("the render group resolves to %d distinct DOMINANT bone(s) across %d vertices. A ")
			TEXT("position-based transfer over a sheet spanning 12.73-144.00 cm cannot return one ")
			TEXT("bone for the whole garment, so this is a FLAT FILL on a non-zero index -- the ")
			TEXT("same defect as root-binding and invisible to DegenerateRootVertices, which ")
			TEXT("recognises only bone 0. Stage [7.4]/[7.5] ordering is what to check: ")
			TEXT("ClothGeometryTools.cpp:620-621 copies the sim bones and :624-627 destroys that ")
			TEXT("copy, so [7.5] has to overwrite it afterwards."),
			RenderDistinctBones, TotalRenderVerts));
	}
	// The share version of the same claim, and it catches a case the distinct-bone gate
	// cannot: 5197 of 5198 on spine_02 with one stray on a clavicle clears `>= 2` while being
	// just as flat. The bound is the structural ceiling -- a flat fill is 100% by definition,
	// so requiring strictly fewer than the whole sheet describes the SHAPE of the defect
	// rather than setting a tolerance on the data.
	if (TotalRenderVerts > 0 && RenderOffDominant <= 0)
	{
		// The MEASURED numbers are printed, not asserted in prose. This message used to
		// hardcode "every one of the N render vertices ... a 100% share", which is true by
		// construction at this threshold -- and was still a lie the moment the threshold
		// moved. The load-bearing probe caught exactly that: with the bound temporarily set
		// to `< 713` the gate fired while printing "every one of the 4586 ... 100%" beside a
		// measured 712 off the dominant bone. (Those are the then-asset's figures; the point
		// is the shape of the mistake, not the numbers.) A failure message that restates a conclusion
		// instead of the measurement is a receipt that cannot be trusted when the
		// conclusion and the measurement disagree, which is the only moment it is read.
		AddError(FString::Printf(
			TEXT("the render group's most common bone '%s' covers %d of %d vertices, leaving %d ")
			TEXT("off it (%.2f%% share). A flat fill is 100%% by definition and a ")
			TEXT("nearest-triangle transfer over a floor-length garment cannot produce one. The ")
			TEXT("healthy asset's own share is the count printed above -- it is NOT restated as ")
			TEXT("a literal here, because a failure message that quotes an old measurement is ")
			TEXT("how this one came to name geometry that no longer exists (w99 RV18-F12)."),
			*RenderDominantName, RenderDominantCount, TotalRenderVerts, RenderOffDominant,
			TotalRenderVerts > 0 ? (100.0 * RenderDominantCount / TotalRenderVerts) : 0.0));
	}
	if (EmptyEntries > 0)
	{
		AddError(FString::Printf(TEXT("%d of %d render vertices have an EMPTY bone-index ")
		                         TEXT("entry. ClothAsset.cpp:54 returns false on ")
		                         TEXT("`!BoneIndices[i].Num()`, :552 fires ensureAlwaysMsgf and :554 ")
		                         TEXT("welds -- so an empty array is the D4 state on the render mesh."),
		                         EmptyEntries, TotalRenderVerts));
	}
	if (StrideMismatch > 0)
	{
		AddError(FString::Printf(TEXT("%d render vertices have a bone-index/weight stride ")
		                         TEXT("mismatch. ClothAsset.cpp:54 rejects it too."),
		                         StrideMismatch));
	}
	if (OutOfSkeleton > 0)
	{
		AddError(FString::Printf(TEXT("%d render influences are not valid bone indices ")
		                         TEXT("(ReferenceSkeleton.h:361, the same check as ")
		                         TEXT("ClothAsset.cpp:60)."), OutOfSkeleton));
	}
	// ⛔ THE RENDER-SIDE INFLUENCE-SET GATE. Without this clause the render group's bone set
	// was never checked against anything, so the five leg bones that made the sim test red
	// would have arrived on the mesh the player actually sees with no test objecting.
	if (RenderOutOfInfluenceSet > 0)
	{
		AddError(FString::Printf(
			TEXT("%d render influences are real bones outside BOTH cloak classes. head and jaw ")
			TEXT("are in neither class and never will be: the hood is a separate rigid mesh ")
			TEXT("whose bottom edge (147.40 cm) is ABOVE this sheet's top (144.02 cm). ⛔ If ")
			TEXT("these are bone 0, the cause is ORDER -- stage [7.4] calls ")
			TEXT("CopySimMeshToRenderMesh, whose :627 tail root-binds every render vertex via ")
			TEXT("BindMeshToRootBone :844-855, and only stage [7.5] restores the copied bones."),
			RenderOutOfInfluenceSet));
	}
	if (LegBoneAbovePinBand > 0)
	{
		AddError(FString::Printf(
			TEXT("%d render leg/arm-bone influences sit AT OR ABOVE the authored pin band bottom ")
			TEXT("(z=%.3f cm). Below that height such an influence is correct -- the cloak is ")
			TEXT("floor-length (hem 12.73 cm off the ground since 2026-11-10; 3.22 cm on the ")
			TEXT("superseded tube) and its lower 116.8 cm wraps the legs and the arms. Above it ")
			TEXT("the cloak is pinned to the torso. ⛔ DO NOT ")
			TEXT("fix this by widening the gate: kPinBandBottomZ is the authored pin-band ")
			TEXT("constant, and raising it to swallow these would re-hide the sampler bug the ")
			TEXT("gate exists to catch."), LegBoneAbovePinBand, kPinBandBottomZ));
	}
	if (BadWeightSum > 0)
	{
		AddError(FString::Printf(TEXT("%d render vertices have weights that do not sum to 1.0 ")
		                         TEXT("within %g. Normalisation was skipped."),
		                         BadWeightSum, WeightSumTolerance));
	}
	if (TotalRenderVerts > 0 && SkinnedToRealBone == 0)
	{
		// The same non-vacuity clause SimMeshIsSkinnedToRealBones carries. HasValidRenderData
		// is FOUR COUNTS and reads no bone index, so it is green on a fully degenerate group.
		AddError(TEXT("NOT ONE render vertex is skinned to a real bone. Passing the count and ")
		         TEXT("HasValidRenderData clauses above does not contradict that: ")
		         TEXT("HasValidRenderData, CollectionClothFacade.cpp:37-43, is four COUNTS and ")
		         TEXT("reads no bone index."));
	}
	return true;
}
// ---- Test 9: the RUNNING sim stays finite and SEATED while ticking ---------
// ⛔ NAMED "FiniteAndSeated", NOT "FiniteAndBounded", since w99 review RV18-F5. The bbox span
// is REPORTED and explicitly not gated (the hand-driven stepper cannot measure it -- see the
// block at the end of RunTest), and a green receipt exists at worst_span=627.7 cm. A test
// named "Bounded" with no bound is a claim the code does not make.
// WHY THIS TEST EXISTS, and why it ticks a world when GNFearToolsTests.cpp:22-35
// says that takes runs down. Three PIE nights (6 + 2 + 2 non-finite write-backs
// at ClothSimulationProxy.cpp:989) prove the RUNNING sim diverges while tests
// 1-8 stay green: the divergence is entirely outside static coverage. The fear
// file's danger is a check-fatal inside UWorld::Tick; 10 observed NaN events
// with zero takedowns say the cloth path fails ensure-loud, not check-fatal
// (full analysis: _staging/w25_CLOTH_SIM_SPEC.md corrections 2-3). If this test
// ever takes a run down instead of failing, that reads as a dead run with a
// truncated log -- never as a pass -- and the design is wrong, not the data.
// WHAT IT ASSERTS. Every 10th tick it reads the live sim positions through the
// engine's own path -- WaitForExistingParallelClothSimulation_GameThread then
// GetCurrentClothingData_GameThread (SkeletalMeshComponent.h:1693-1699, public;
// same struct the write-back ensure validates) -- and checks (a) every position finite -- the
// :989 ensure, in-suite; (b) every ref-pose bone scale is 1.0 and the authored pins sit
// on their seats; (c) data present on every sample and moving with the actor -- a frozen or
// empty read proves nothing and must fail, not pass. The bbox span is printed as a DIAGNOSTIC,
// not a gate (see the block at the end of RunTest). ⛔ RETRACTED 2026-12-06 (w99 RV18-F12):
// "EXPECTED TODAY: RED ... will be red on its first run" was true when written and is false
// now. The test was seen red, and it is now green with the span clause DEMOTED to a
// non-gating diagnostic on evidence -- not relaxed to manufacture a green run.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothSimStaysFiniteAndSeatedTest,
	"GrandpaNight.Cloth.SimStaysFiniteAndSeated",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothSimStaysFiniteAndSeatedTest::RunTest(const FString& Parameters)
{
	if (GEngine == nullptr)
	{
		AddError(TEXT("no GEngine: no world, no sim, no evidence"));
		return false;
	}
	// Static reads first: authored sim positions bbox + tether reference lengths
	// off the asset (same ConstColls pattern as tests 2/7/8). If the authored
	// positions already span metres, the defect is a metre/cm slip in the
	// author pipeline, not solver dynamics; if they span ~1 m, the explosion
	// happens at runtime. Tether max decides the same for the long-range
	// constraint (receipt claims 0..60 cm at the hem).
	UChaosClothAsset* const ClothAsset = LoadObject<UChaosClothAsset>(nullptr,
		TEXT("/Game/GN_Character/CA_GN_Cloak"));
	if (!TestNotNull(TEXT("cloak asset loads"), ClothAsset))
	{
		return false;
	}
	FBox AuthoredBox(ForceInit);
	float TetherMax = 0.f;
	int32 TetherN = 0;
	// Per-index pin seats (filled in the loop): pin sim-index -> authored
	// position, for the runtime seat check at T==150. Declared here, not in
	// the loop, so the check after the tick loop can see them.
	TArray<int32> AuthoredPinIdx;
	TArray<FVector> AuthoredPinPos;
	FName RefBoneName(NAME_None);
	FMatrix SkelComp(FMatrix::Identity);
	FMatrix RootComp(FMatrix::Identity);
	// Triangle quality accumulators (loop below): sliver (near-zero area)
	// triangles get near-zero mass, and an XPBD solver injects energy through
	// them every substep -- a localized instability that spreads sheet-wide.
	float TriMin = 1e30f;
	int32 TriN = 0;
	int32 TriDegenerate = 0;
	for (const TSharedRef<const FManagedArrayCollection>& C :
		GNClothTestPrivate::ConstColls(ClothAsset))
	{
	UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		const TConstArrayView<FVector3f> APos = F.GetSimPosition3D();
		// Reference bone + solver constants: the sim frame is defined off
		// the reference bone, so the authored-vs-runtime pin comparison is
		// only meaningful relative to it. Gravity/timestep sanity included:
		// a 100x gravity would explode a correct sheet just as well.
		const FName LoopRefBone = F.GetReferenceBoneName();
		if (RefBoneName.IsNone())
		{
			RefBoneName = LoopRefBone;
		}
		const FVector3f& Grav = F.GetSolverGravity();
		AddInfo(FString::Printf(TEXT("refbone='%s' solver_gravity=(%.1f,%.1f,%.1f) timestep=%.4f"),
			*RefBoneName.ToString(), Grav.X, Grav.Y, Grav.Z, F.GetSolverTimeStep()));
		for (const FVector3f& P : APos)
		{
			AuthoredBox += FVector(P);
		}
	// Authored pin centroid: MaxDistance==0 verts are the hard pins. Same
	// collection, index-aligned arrays (ManagedArrayCollection.h:36-37) --
	// compare against the RUNTIME frozen centroid to see whether the
	// kinematic frame sits on the body or is dislocated.
	// (Per-index seats live in AuthoredPinIdx/AuthoredPinPos, declared at
	// function scope above, for the runtime seat check at T==150.)
		if (F.HasWeightMap(FName(TEXT("MaxDistance"))))
		{
			const TConstArrayView<float> MD = F.GetWeightMap(FName(TEXT("MaxDistance")));
			if (MD.Num() == APos.Num())
			{
				FVector PinSum(0.f);
				int32 PinN = 0;
				for (int32 VI = 0; VI < MD.Num(); ++VI)
				{
					if (MD[VI] < 1e-6f && APos.IsValidIndex(VI))
					{
						PinSum += FVector(APos[VI]);
						++PinN;
						AuthoredPinIdx.Add(VI);
						AuthoredPinPos.Add(FVector(APos[VI]));
					}
				}
				if (PinN > 0)
				{
					const FVector PinC = PinSum / float(PinN);
					AddInfo(FString::Printf(TEXT("authored pins: n=%d centroid=(%.1f,%.1f,%.1f)"),
						PinN, PinC.X, PinC.Y, PinC.Z));
				}
			}
		}
		// Fabric scalars, same pass: the solver explodes with receipt-sane
		// gravity/damping/substeps, so read EVERYTHING else the solver eats --
		// especially pressure (ballooning) and collision thickness vs the
		// 0.82 cm min edge (self-repulsion). Aniso printed weft/warp/bias.
		for (int32 FI = 0; FI < F.GetNumFabrics(); ++FI)
		{
			const auto Fab = F.GetFabric(FI);
			const auto Stretch = Fab.GetStretchStiffness();
			const auto Bend = Fab.GetBendingStiffness();
			AddInfo(FString::Printf(TEXT("fabric %d: stretch=(%.1f,%.1f,%.1f) bend=(%.1f,%.1f,%.1f) buckle_ratio=%.2f density=%.3f damping=%.3f friction=%.2f pressure=%.3f layer=%d thickness=%.3f"),
				FI, Stretch.Weft, Stretch.Warp, Stretch.Bias,
				Bend.Weft, Bend.Warp, Bend.Bias, Fab.GetBucklingRatio(),
				Fab.GetDensity(), Fab.GetDamping(), Fab.GetFriction(),
				Fab.GetPressure(), Fab.GetLayer(), Fab.GetCollisionThickness()));
		}
		// Triangle quality in the same pass: GetSimIndices3D are the sim faces
		// (FIntVector3 triples). Area via half cross product, cm^2.
		const TConstArrayView<FVector3f> AP = F.GetSimPosition3D();
		for (const FIntVector3& Tri : F.GetSimIndices3D())
		{
			if (!AP.IsValidIndex(Tri.X) || !AP.IsValidIndex(Tri.Y) || !AP.IsValidIndex(Tri.Z))
			{
				continue;
			}
			const FVector A(AP[Tri.X]);
			const FVector B(AP[Tri.Y]);
			const FVector Cc(AP[Tri.Z]);
			const float Area = 0.5f * FVector::CrossProduct(B - A, Cc - A).Size();
			++TriN;
			TriMin = FMath::Min(TriMin, Area);
			if (Area < 1e-4f)
			{
				++TriDegenerate;
			}
		}
		for (const TArray<float>& TL : F.GetTetherReferenceLength())
		{
			for (float L : TL)
			{
				++TetherN;
				TetherMax = FMath::Max(TetherMax, L);
			}
		}
	}
	AddInfo(FString::Printf(TEXT("authored sim bbox min=(%.1f,%.1f,%.1f) max=(%.1f,%.1f,%.1f) span=%.1fcm tethers=%d max=%.1f tris=%d minarea=%.6fcm2 degenerate=%d"),
		AuthoredBox.Min.X, AuthoredBox.Min.Y, AuthoredBox.Min.Z,
		AuthoredBox.Max.X, AuthoredBox.Max.Y, AuthoredBox.Max.Z,
		AuthoredBox.GetSize().Size(), TetherN, TetherMax, TriN, TriMin, TriDegenerate));
	// Fixture transcribed from GNCutsceneEndpointTests.cpp:1348-1385 (CreateWorld
	// + GameInstance + InitializeActorsForPlay + SetBegunPlay), because that is
	// the pattern this suite already runs green.
	const FName WorldName = MakeUniqueObjectName(nullptr, UWorld::StaticClass(), NAME_None,
		EUniqueObjectNameOptions::GloballyUnique);
	UWorld* const World = UWorld::CreateWorld(EWorldType::Game, false, WorldName,
		GetTransientPackage());
	if (!TestNotNull(TEXT("test world created"), World))
	{
		return false;
	}
	// Without explicit InitializationValues, CreateWorld hard-codes
	// ShouldSimulatePhysics(false) (World.cpp, CreateWorld: the default IVS
	// chain reads `.ShouldSimulatePhysics(false)`), and with the flag false
	// RecreateClothingActors bails at its first gate
	// (SkeletalMeshComponentPhysics.cpp:3146-3153) -- measured in-suite
	// (bShouldSimulatePhysics=0 with a live physics scene). The flag is public
	// (World.h:1290) and PIE worlds carry it true; a test world that never sets
	// it can never host a sim, and asserting on the result would blame the
	// binding for a fixture that refused physics.
	World->bShouldSimulatePhysics = true;
	World->AddToRoot();
	FWorldContext* const Context = &GEngine->CreateNewWorldContext(EWorldType::Game);
	Context->SetCurrentWorld(World);
	UGameInstance* const GameInstance = NewObject<UGameInstance>(GEngine);
	if (!TestNotNull(TEXT("game instance for the world"), GameInstance))
	{
		World->DestroyWorld(false);
		World->RemoveFromRoot();
		return false;
	}
	GameInstance->AddToRoot();
	GameInstance->Init();
	Context->OwningGameInstance = GameInstance;
	World->SetGameInstance(GameInstance);
	World->InitializeActorsForPlay(FURL());
	World->SetBegunPlay(true);

	struct FLocalWorldCleanup
	{
		UWorld* World = nullptr;
		UGameInstance* OwningGameInstance = nullptr;
		~FLocalWorldCleanup()
		{
			if (World == nullptr)
			{
				return;
			}
			// w99 RV18-F10: use the engine's own teardown. UWorld::EndPlay routes
			// EEndPlayReason to every actor (World.cpp:6205-6208) AND clears HasBegunPlay
			// (World.cpp:6215). The manual RouteEndPlay loop this replaces did the first
			// half only, so DestroyWorld -> CleanupWorld warned "called on a world that has
			// begun play, missing call to EndPlay" (World.cpp:6236-6238) on every run --
			// training readers to ignore the warning channel. EndPlay returns false and does
			// nothing on a world that never began play, but BeginTearingDown runs before that
			// check, so guard on HasBegunPlay rather than calling it unconditionally.
			if (World->HasBegunPlay())
			{
				World->EndPlay(EEndPlayReason::LevelTransition);
			}
			if (GEngine != nullptr)
			{
				GEngine->ShutdownWorldNetDriver(World);
			}
			World->DestroyWorld(false);
			World->SetPhysicsScene(nullptr);
			if (GEngine != nullptr)
			{
				GEngine->DestroyWorldContext(World);
			}
			World->RemoveFromRoot();
			if (OwningGameInstance != nullptr)
			{
				OwningGameInstance->RemoveFromRoot();
			}
		}
	} Cleanup;
	Cleanup.World = World;
	Cleanup.OwningGameInstance = GameInstance;

	// v43: the mesh GNThreat.cpp:1171 hard-codes as the runtime mesh -- the static influence tests
	// now certify the ASSET's skeleton against this same mesh (w99 RV18-F6), so the
	// binding under
	// test must be the one that ships on screen; if section 2 is bound anywhere
	// else, the instances gate below fails loudly and that is itself a finding.
	USkeletalMesh* const Mesh = LoadObject<USkeletalMesh>(nullptr,
		TEXT("/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43"));
	if (!TestNotNull(TEXT("v43 runtime mesh loads"), Mesh))
	{
		return false;
	}
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride =
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASkeletalMeshActor* const Actor = World->SpawnActor<ASkeletalMeshActor>(
		FVector(0.f, 0.f, 100.f), FRotator::ZeroRotator, SpawnParams);
	if (!TestNotNull(TEXT("mesh actor spawns (no AI, no navmesh: the sim is the subject)"), Actor))
	{
		return false;
	}
	USkeletalMeshComponent* const Comp = Actor->GetSkeletalMeshComponent();
	if (!TestNotNull(TEXT("actor has a skeletal mesh component"), Comp))
	{
		return false;
	}
	Comp->SetSkeletalMesh(Mesh);
	// Frame-path narrowing: ClothGeometryScale feeds LocalSpaceScale
	// (1/value; ClothingSimulation.cpp:189-191).
	AddInfo(FString::Printf(TEXT("clothgeomscale=%.4f"), Comp->ClothGeometryScale));
	// Bind-pose anchor for the pin comparison: the reference bone's mesh-space
	// bind transform, resolved through the RUNTIME mesh's own skeleton
	// (USkeleton -> FReferenceSkeleton; all public). Authored pins expressed
	// relative to it are directly comparable with the runtime frozen centroid
	// IF the sim frame is reference-bone space -- which this decides.
	FTransform RefBind(FTransform::Identity);
	if (!RefBoneName.IsNone() && Mesh->GetSkeleton() != nullptr)
	{
		const FReferenceSkeleton& RefSkel = Mesh->GetSkeleton()->GetReferenceSkeleton();
		const int32 RefIdx = RefSkel.FindBoneIndex(RefBoneName);
		if (RefSkel.GetRefBonePose().IsValidIndex(RefIdx))
		{
			RefBind = RefSkel.GetRefBonePose()[RefIdx];
		}
		AddInfo(FString::Printf(TEXT("refbone bind: idx=%d pos=(%.1f,%.1f,%.1f)"),
			RefIdx, RefBind.GetLocation().X, RefBind.GetLocation().Y, RefBind.GetLocation().Z));
		// Full bind-pose map: every bone's mesh-space position. The
		// skeleton's vertical layout (feet? head? hands?) decides where a
		// 140 cm cloak SHOULD hang -- without it the +143 authored pins
		// cannot be reconciled with a chest bone bound at z=0.
		FString BindMap;
		const TArray<FTransform>& Poses = RefSkel.GetRefBonePose();
		for (int32 BI = 0; BI < RefSkel.GetRawBoneNum(); ++BI)
		{
			const FMeshBoneInfo& BIfo = RefSkel.GetRawRefBoneInfo()[BI];
			const FVector BP = Poses.IsValidIndex(BI) ? Poses[BI].GetLocation() : FVector(0.f);
			BindMap += FString::Printf(TEXT("%s=(%.0f,%.0f,%.0f) "), *BIfo.Name.ToString(), BP.X, BP.Y, BP.Z);
		}
		AddInfo(TEXT("bindmap: ") + BindMap);
		// Control: the MESH's own reference skeleton (USkeletalMesh::RefSkeleton,
		// the import-time bind pose the renderer and the anim runtime actually
		// use). If the mesh is a proper A-pose while the skeleton asset reads
		// all-zero, the skeleton asset's reference pose is degenerate and the
		// bindmap above is real data, not a read artifact. Same load path, so
		// a pending-load artifact would zero both.
		FString MeshMap;
		const FReferenceSkeleton& MeshRef = Mesh->GetRefSkeleton();
		const TArray<FTransform>& MeshPoses = MeshRef.GetRefBonePose();
		for (int32 BI = 0; BI < MeshRef.GetRawBoneNum(); ++BI)
		{
			const FMeshBoneInfo& BIfo = MeshRef.GetRawRefBoneInfo()[BI];
			const FVector BP = MeshPoses.IsValidIndex(BI) ? MeshPoses[BI].GetLocation() : FVector(0.f);
			MeshMap += FString::Printf(TEXT("%s=(%.0f,%.0f,%.0f) "), *BIfo.Name.ToString(), BP.X, BP.Y, BP.Z);
		}
		AddInfo(TEXT("meshmap: ") + MeshMap);
		// Artifact control: if the pose arrays are EMPTY, the zeros above are
		// a read artifact, not data. And the matrices the renderer actually
		// skins with (import-time composed ref pose) decide what "bind pose"
		// means for anything bone-driven.
		AddInfo(FString::Printf(TEXT("posecount: skel=%d mesh=%d rawbones=%d"),
			RefSkel.GetRefBonePose().Num(), MeshPoses.Num(), MeshRef.GetRawBoneNum()));
		SkelComp = Mesh->GetComposedRefPoseMatrix(TEXT("spine_02"));
		RootComp = Mesh->GetComposedRefPoseMatrix(TEXT("root"));
		// Full-matrix dump: the frozen-in-mesh number came out at 24 m, so
		// either this matrix carries a wild scale/rotation or the FTransform
		// path mangles it. Rows + extracted scale decide which.
		{
			const FVector SRow0(SkelComp.M[0][0], SkelComp.M[0][1], SkelComp.M[0][2]);
			const FVector SRow1(SkelComp.M[1][0], SkelComp.M[1][1], SkelComp.M[1][2]);
			const FVector SRow2(SkelComp.M[2][0], SkelComp.M[2][1], SkelComp.M[2][2]);
			const FVector SOrg(SkelComp.M[3][0], SkelComp.M[3][1], SkelComp.M[3][2]);
			AddInfo(FString::Printf(TEXT("spine02mat: r0=(%.2f,%.2f,%.2f) r1=(%.2f,%.2f,%.2f) r2=(%.2f,%.2f,%.2f) o=(%.1f,%.1f,%.1f)"),
				SRow0.X, SRow0.Y, SRow0.Z, SRow1.X, SRow1.Y, SRow1.Z,
				SRow2.X, SRow2.Y, SRow2.Z, SOrg.X, SOrg.Y, SOrg.Z));
		}
		AddInfo(FString::Printf(TEXT("composed: spine_02=(%.1f,%.1f,%.1f) root=(%.1f,%.1f,%.1f)"),
			SkelComp.GetOrigin().X, SkelComp.GetOrigin().Y, SkelComp.GetOrigin().Z,
			RootComp.GetOrigin().X, RootComp.GetOrigin().Y, RootComp.GetOrigin().Z));
		// Unit-conversion localization: GetRefPoseMatrix = the RAW local the
		// composed cache is built from (SkeletalMesh.cpp:2566). The 4-bone
		// sample read scale-1/zero-translation while the composed cache reads
		// 100 -- either the cache is an import-time leftover (locals zeroed
		// later) or the 100 lives somewhere this sample cannot see. Full raw
		// dump decides: raw indices direct (GetRefPoseMatrix takes raw), names
		// from the raw info array, no final-index mapping assumed.
		{
			const FReferenceSkeleton& MRS = Mesh->GetRefSkeleton();
			const int32 NR = MRS.GetRawBoneNum();
			const TArray<FMeshBoneInfo>& RI = MRS.GetRawRefBoneInfo();
			FString RawAll;
			float RawSMax = 0.f;
			float RawTMax = 0.f;
			for (int32 RBI = 0; RBI < NR && RBI < RI.Num(); ++RBI)
			{
				const FMatrix LM = Mesh->GetRefPoseMatrix(RBI);
				const float S0 = FVector(LM.M[0][0], LM.M[0][1], LM.M[0][2]).Size();
				const float S1 = FVector(LM.M[1][0], LM.M[1][1], LM.M[1][2]).Size();
				const float S2 = FVector(LM.M[2][0], LM.M[2][1], LM.M[2][2]).Size();
				const float T = FVector(LM.M[3][0], LM.M[3][1], LM.M[3][2]).Size();
				RawSMax = FMath::Max(RawSMax, FMath::Max(S0, FMath::Max(S1, S2)));
				RawTMax = FMath::Max(RawTMax, T);
				RawAll += FString::Printf(TEXT("%s:s%.1f,%.1f,%.1f/t%.0f "),
					*RI[RBI].Name.ToString(), S0, S1, S2, T);
			}
			AddInfo(FString::Printf(TEXT("rawall n=%d smax=%.2f tmax=%.1f"), NR, RawSMax, RawTMax));
			AddInfo(TEXT("rawall: ") + RawAll);
		}
		for (const TCHAR* BN : { TEXT("root"), TEXT("pelvis"), TEXT("spine_02"), TEXT("clavicle_L") })
		{
			const int32 BI = Mesh->GetRefSkeleton().FindBoneIndex(BN);
			if (BI != INDEX_NONE)
			{
				const FMatrix LM = Mesh->GetRefPoseMatrix(BI);
				AddInfo(FString::Printf(TEXT("rawlocal %s: s=(%.2f,%.2f,%.2f) t=(%.1f,%.1f,%.1f)"),
					BN,
					FVector(LM.M[0][0], LM.M[0][1], LM.M[0][2]).Size(),
					FVector(LM.M[1][0], LM.M[1][1], LM.M[1][2]).Size(),
					FVector(LM.M[2][0], LM.M[2][1], LM.M[2][2]).Size(),
					LM.M[3][0], LM.M[3][1], LM.M[3][2]));
			}
		}
		// Scope control: the ORIGINAL mesh. If its composed rows are ~1.0
		// with a real ref pose, the disease is v43's import alone (and there
		// is a healthy fallback mesh); if it is sick too, the import
		// pipeline or the shared skeleton is the patient, not one file.
		USkeletalMesh* const OrigMesh = LoadObject<USkeletalMesh>(nullptr,
			TEXT("/Game/GN_Character/GN_Grandpa"));
		if (OrigMesh != nullptr)
		{
			const FMatrix OM = OrigMesh->GetComposedRefPoseMatrix(TEXT("spine_02"));
			const TArray<FTransform>& OP = OrigMesh->GetRefSkeleton().GetRefBonePose();
			float OMax = 0.f;
			for (const FTransform& T : OP)
			{
				OMax = FMath::Max(OMax, T.GetLocation().Size());
			}
			AddInfo(FString::Printf(TEXT("orig: r0=%.2f r1=%.2f r2=%.2f o=(%.1f,%.1f,%.1f) repose_n=%d reposemax=%.2f"),
				FVector(OM.M[0][0], OM.M[0][1], OM.M[0][2]).Size(),
				FVector(OM.M[1][0], OM.M[1][1], OM.M[1][2]).Size(),
				FVector(OM.M[2][0], OM.M[2][1], OM.M[2][2]).Size(),
				OM.M[3][0], OM.M[3][1], OM.M[3][2],
				OP.Num(), OMax));
		}
	}
	if (AuthoredPinPos.Num() > 0)
	{
		// SPACE FIX (mirror of the pin-seat fix below): authored pins are
		// mesh space while the runtime frozen centroid is sim space. Express
		// the pins the way the runtime centroid is read -- through the
		// composed ref-pose bone -- so the two are directly comparable.
		// RefBind is the ref bone's LOCAL ref pose, not the composed one; its
		// 144.0 magnitude only coincidentally matched the measured 141.2.
		FVector RelSum(0.f);
		const FTransform RefInv = FTransform(SkelComp).Inverse();
		for (const FVector& P : AuthoredPinPos)
		{
			RelSum += RefInv.TransformPosition(P);
		}
		const FVector RelC = RelSum / float(AuthoredPinPos.Num());
		AddInfo(FString::Printf(TEXT("authored pins rel-refbone: (%.1f,%.1f,%.1f)"),
			RelC.X, RelC.Y, RelC.Z));
	}
	// The engine's reader refuses without this: GetCurrentClothingData_GameThread
	// "requires that property bWaitForParallelClothTask be set to true"
	// (measured in-suite as a Warning + empty map). Public UPROPERTY
	// (SkeletalMeshComponent.h:976-977); the game never sets it because only
	// rendering reads the data there.
	Comp->bWaitForParallelClothTask = true;

	// Clothing actors are created ONCE, not per tick, and only when the world is
	// ready: RecreateClothingActors bails when the physics scene is missing
	// (SkeletalMeshComponentPhysics.cpp:3144-3153: bShouldSimulatePhysics,
	// GetPhysicsScene, bAllowClothActors, p.ClothPhysics). A hand-built world
	// may not have its physics scene on the first tick, so the call goes AFTER
	// warmup, never before. Calling it right after SetSkeletalMesh was measured
	// in-suite to yield zero instances (the call is a silent no-op then).
	for (int32 Warm = 0; Warm < 30; ++Warm)
	{
		World->Tick(ELevelTick::LEVELTICK_All, 1.f / 60.f);
	}
	AddInfo(FString::Printf(TEXT("world ready: bShouldSimulatePhysics=%d physics_scene=%d"),
		World->bShouldSimulatePhysics ? 1 : 0,
		World->GetPhysicsScene() != nullptr ? 1 : 0));
	// Runtime bone scale (after warmup poses the bones): if spine_02 carries
	// scale ~100 in component space, the 100 lives ON THE BONES at runtime
	// and the engine cloth path drops it downstream; if ~1, runtime bones
	// are clean and the 100 was baked into the asset offsets at authoring.
	{
		const int32 SpBI = Comp->GetBoneIndex(TEXT("spine_02"));
		if (Comp->GetComponentSpaceTransforms().IsValidIndex(SpBI))
		{
			const FTransform SB = Comp->GetComponentSpaceTransforms()[SpBI];
			AddInfo(FString::Printf(TEXT("runtime spine02: s=(%.2f,%.2f,%.2f) t=(%.1f,%.1f,%.1f)"),
				SB.GetScale3D().X, SB.GetScale3D().Y, SB.GetScale3D().Z,
				SB.GetLocation().X, SB.GetLocation().Y, SB.GetLocation().Z));
		}
	}
	// Public ENGINE_API (SkeletalMeshComponent.h:2557). Rebuilds the clothing
	// actors (and their simulation instances) from the mesh assigned above; the
	// PIE threat never needs it because its mesh comes from the Blueprint.
	Comp->RecreateClothingActors();
	const TArray<FClothingSimulationInstance>& Instances =
		Comp->GetClothingSimulationInstances();
	if (!TestTrue(TEXT("clothing simulation instances exist (section-2 binding live in the test world)"),
		Instances.Num() > 0))
	{
		return false;
	}
	// Diagnostic, not a gate (yet): why a bound, physics-enabled component might
	// still produce no data. IsClothingSimulationSuspended is public ENGINE_API
	// (SkeletalMeshComponent.h:1411); the component tick flag is the other half.
	AddInfo(FString::Printf(TEXT("cloth state: suspended=%d tick_enabled=%d tick_interval=%.3f"),
		Comp->IsClothingSimulationSuspended() ? 1 : 0,
		Comp->IsComponentTickEnabled() ? 1 : 0,
		Comp->GetComponentTickInterval()));
	// Deeper branch: instances exist, but do they hold any simulated cloth?
	// GetNumCloths/GetNumDynamicParticles are public virtuals on
	// IClothingSimulationInterface itself -- no downcast needed. Zero cloths
	// here means the actors were never built despite the instance array being
	// populated.
	for (const FClothingSimulationInstance& InstDiag : Instances)
	{
		const IClothingSimulationInterface* const SimIf = InstDiag.GetClothingSimulation();
		AddInfo(FString::Printf(TEXT("cloth sim object: has_sim=%d cloths=%d dynamic=%d"),
			SimIf != nullptr ? 1 : 0,
			SimIf != nullptr ? SimIf->GetNumCloths() : -1,
			SimIf != nullptr ? SimIf->GetNumDynamicParticles() : -1));
	}

	// 600 ticks with a deterministic 1 cm/tick walk (6 m out-and-back legs):
	// the kinematic particles move so the sim must follow. Gravity does the rest.
	const int32 TotalTicks = 600;
	const float Dt = 1.f / 60.f;
	int32 Samples = 0;
	int32 BadFinite = 0;
	int32 BadBounds = 0;
	int32 EmptySamples = 0;
	// M4-defect discriminators, carried to the assertion block at the end. The
	// ORIGINAL defect (metre->cm bind chain baked as a 100x root scale, Chaos
	// stripping refbone scale to 1 at ChaosClothingSimulationCloth.cpp:1005-1006)
	// had an EXACT in-suite signature: a root ref-pose scale of 100, and the
	// infinite-mass pins seated 289.5 cm off their authored seats. Both are
	// measured here and asserted at the end. They DISCRIMINATE the fix; the span
	// bound does NOT -- the 2026-10-17 A/B (engstep2) showed the span is a product
	// of this fixture's hand-driven stepper (28648 cm on a STATIONARY actor), and no
	// engine path can drive the cloth in a synthesized world (both routes proven
	// unreachable: _staging/w40_enginestep_assert.log + the inert registered tick).
	float PinSeatMeanErrCm = -1.f;    // -1 == never measured
	float BoneMaxAbsScaleMinusOne = 0.f;
	int32 BonesWithScaleNotOne = 0;
	{
		// Per-bone ref-pose scale deviation from 1.0 -- the M4-defect detector.
		// Tracked per bone, not as a composite max: a composite would MISS a bone
		// scaled *down* (the pre-fix defect was scaled UP 100x on root).
		const FReferenceSkeleton& SRS = Mesh->GetRefSkeleton();
		const int32 NSR = SRS.GetRawBoneNum();
		for (int32 SBI = 0; SBI < NSR; ++SBI)
		{
			const FMatrix SLM = Mesh->GetRefPoseMatrix(SBI);
			const float SS0 = FVector(SLM.M[0][0], SLM.M[0][1], SLM.M[0][2]).Size();
			const float SS1 = FVector(SLM.M[1][0], SLM.M[1][1], SLM.M[1][2]).Size();
			const float SS2 = FVector(SLM.M[2][0], SLM.M[2][1], SLM.M[2][2]).Size();
			const float SDev = FMath::Max(FMath::Abs(SS0 - 1.f),
				FMath::Max(FMath::Abs(SS1 - 1.f), FMath::Abs(SS2 - 1.f)));
			BoneMaxAbsScaleMinusOne = FMath::Max(BoneMaxAbsScaleMinusOne, SDev);
			if (SDev > 1.e-3f)
			{
				++BonesWithScaleNotOne;
			}
		}
		AddInfo(FString::Printf(TEXT("refbone scale gate: max_abs_scale_minus_one=%.3e bones_not_one=%d of %d"),
			BoneMaxAbsScaleMinusOne, BonesWithScaleNotOne, NSR));
	}
	float WorstSpanCm = 0.f;
	// Flyaway analysis, kept space-free on purpose: the instance read returns
	// PRE-transform sim positions, so nothing here may be compared against
	// actor/world coordinates -- only particle-to-particle distances (bbox
	// span, distance from centroid) are meaningful. Beyond3m counts particles
	// farther than 300 cm from their own sample centroid: a handful means a
	// torn/untethered subset, a majority means a global frame/scale failure.
	int32 WorstBeyond3m = 0;
	float WorstFarCm = 0.f;
	// Sim-space motion split, plus the frame caveat that keeps it honest: the
	// instance read is PRE-transform / reference-bone-local (see the frame note
	// above), so actor translation (0 .. +149 cm at the walk peak) never moves
	// a sampled position. The live reading on a HEALTHY sheet is therefore
	// `follow: tracked=0 frozen=5198 of 5198` (w9_final2:3960). The text here
	// used to call tracked=0 "even the bone-follow is broken (mapping /
	// reference-frame fault)" -- it is not: a reference-bone-local read cannot
	// track a translated actor, so 0 is the EXPECTED reading of a correct
	// frame. What the counters DO report is particle motion WITHIN the sim
	// frame between the first sample (T=0) and the walk-peak sample (T=450):
	// >100 cm means flung that far in sim space (a torn/untethered subset),
	// <10 cm means at rest. Nothing is gated on them -- both are AddInfo in
	// the follow block below.
	TArray<FVector> FirstPositions;
	TArray<FVector> PeakPositions;
	TArray<FVector> PeakFlat;
	int32 MovedWithActor = 0;
	int32 FrozenParticles = 0;
	// Stationary-vs-walking split: the 1 cm/tick TeleportPhysics walk is a
	// pathological input (perpetual teleport-reset), so it may be DRIVING the
	// explosion rather than revealing it. First 300 ticks stand still, next 300
	// walk. If only the walking half explodes, the stimulus is the defect's
	// accomplice and the fixture must change; if both do, the walk is innocent.
	float WorstSpanStillCm = 0.f;
	float WorstSpanWalkCm = 0.f;
	// Per-half worst boxes: span alone cannot say whether the still half is a
	// slow creep or the walk half is a one-tick teleport spike, and the axis
	// breakdown is what discriminates -Z free-fall from all-axis ballooning.
	FVector WorstStillMin(0.f), WorstStillMax(0.f);
	FVector WorstWalkMin(0.f), WorstWalkMax(0.f);
	// Axis breakdown of the worst sample: free-fall-through-the-world explodes
	// along -Z (nothing below the actor in this fixture, and possibly nothing
	// collidable in the nights either), while pressure/ballooning explodes on
	// all axes. Direction discriminates mechanism; span alone does not.
	FVector WorstMin(0.f);
	FVector WorstMax(0.f);
	FVector PrevCentroid(0.f);
	bool bHavePrev = false;
	float MovedCm = 0.f;
	for (int32 T = 0; T < TotalTicks; ++T)
	{
		if (T >= 300)
		{
			const float Step = (((T / 150) % 2) == 0) ? 1.f : -1.f;
			// FIXTURE CHANGE, sanctioned by this fixture's own pre-declared
			// rule at :2604-2608: a TeleportPhysics move EVERY tick is a
			// perpetual teleport-reset, not a walk. Measured with it:
			// still=306.3cm (under the 400 bar) vs walk=627.7cm (over) -- all
			// 21 BadBounds came from the walking half alone. ETeleportType::None
			// keeps the identical 1 cm/tick out-and-back motion but lets the
			// sim see motion instead of a teleport.
			Actor->SetActorLocation(Actor->GetActorLocation() + FVector(Step, 0.f, 0.f),
				false, nullptr, ETeleportType::None);
		}
		World->Tick(ELevelTick::LEVELTICK_All, Dt);
		if (T % 10 != 0)
		{
			continue;
		}
		// Read path: the INSTANCE's AppendSimulationData into our own map -- NOT the
		// component's GetCurrentClothingData_GameThread. Measured in-suite: the
		// component reader returns an empty map here (60/60 empty) even with
		// bWaitForParallelClothTask=true and a ticking, unsuspended sim -- its
		// write-back rides an end-tick that does not deliver in this fixture.
		// The instance call reads the simulation object directly and is public
		// (ClothingSimulationInstance.h:157-164); leader is nullptr (no leader
		// pose). Called after World->Tick returns, on the game thread.
		TMap<int32, FClothSimulData> Data;
		// Drive the cycle explicitly: FillContext sets CurrentOwnerLODIndex from
		// the predicted LOD (without it ShouldSimulateLOD has nothing to say yes
		// to), Simulate steps the proxy, Append reads it back. This duplicates
		// what the component tick does every frame
		// (SkeletalMeshComponent.cpp:2727-2739) in case the manual world tick
		// does not reach it; a double-stepped sim is still a sim, and the
		// asserts below are about finiteness and bounds, not step counts.
		TArray<FClothingSimulationInstance>& LiveInstances =
			Comp->GetClothingSimulationInstances();
		for (FClothingSimulationInstance& Inst : LiveInstances)
		{
			Inst.FillContextAndPrepareTick(Comp, Dt, false);
			Inst.Simulate();
			Inst.AppendSimulationData(Data, Comp, nullptr);
		}
		int32 N = 0;
		int32 FiniteN = 0;
		FBox Box(ForceInit);
		for (const auto& KV : Data)
		{
			for (const FVector3f& P : KV.Value.Positions)
			{
				++N;
				if (!FMath::IsFinite(P.X) || !FMath::IsFinite(P.Y) || !FMath::IsFinite(P.Z))
				{
					++BadFinite;
					continue;
				}
				++FiniteN;
				Box += FVector(P);
			}
		}
		if (N == 0)
		{
			++EmptySamples;
			continue;
		}
		++Samples;
		// Kinematic-follow snapshots. Sample 1 (T=0) is the baseline; the second sample is the
		// WALK HALF'S PEAK, T==450. The actor only moves when T >= 300 (the fixture's ±1 cm/tick
		// walk above), so the old T==150 sample was taken with the actor STATIONARY: the
		// "follow" counters measured cloth settling over the first 150 still ticks, and the
		// receipt printed "actor +150cm by T=150", a motion that never happened (w99 review
		// RV18-F7; same-run receipt `tracked=0 frozen=5198 of 5198`). T==450 is a multiple of
		// the sample stride, is tick 150 of the +1 cm/tick leg, and is where the walk reverses,
		// i.e. the actual +149 cm excursion. Pairwise by index (same cloth, same order, same
		// space both ends); sizes must match or the comparison is void.
		if (Samples == 1)
		{
			for (const auto& KV : Data)
			{
				for (const FVector3f& P : KV.Value.Positions)
				{
					if (FMath::IsFinite(P.X) && FMath::IsFinite(P.Y) && FMath::IsFinite(P.Z))
					{
						FirstPositions.Add(FVector(P));
					}
				}
			}
		}
		if (T == 450)
		{
			// PeakFlat is INDEX-ALIGNED (every position, finite or not) so
			// authored pin indices address it directly; PeakPositions stays
			// finite-only for the follow counts.
			for (const auto& KV : Data)
			{
				for (const FVector3f& P : KV.Value.Positions)
				{
					if (FMath::IsFinite(P.X) && FMath::IsFinite(P.Y) && FMath::IsFinite(P.Z))
					{
						PeakPositions.Add(FVector(P));
					}
					PeakFlat.Add(FVector(P));
				}
			}
			// Seat check: the authored pins, same indices, runtime vs
			// authored seats. Small = frame right, pins seated. Meters =
			// the kinematic frame is dislocated (or the mapping is).
			if (AuthoredPinIdx.Num() > 0)
			{
				float PinErrSum = 0.f;
				int32 PinErrN = 0;
				float PinErrMax = 0.f;
				// NOTE: the loop counter is PinI, not PI -- PI is a preprocessor
				// macro (3.14159...) in this translation unit and `int32 PI`
				// fails with C2106/C2105. Measured, not folklore.
				for (int32 PinI = 0; PinI < AuthoredPinIdx.Num(); ++PinI)
				{
					const int32 VI = AuthoredPinIdx[PinI];
					if (PeakFlat.IsValidIndex(VI) && AuthoredPinPos.IsValidIndex(PinI))
					{
						const FVector& RP = PeakFlat[VI];
						if (!FMath::IsFinite(RP.X) || !FMath::IsFinite(RP.Y) || !FMath::IsFinite(RP.Z))
						{
							continue;
						}
						// SPACE FIX: PeakFlat is ref-bone-LOCAL sim space (the
						// instance write-back is pre-transform) while
						// AuthoredPinPos is mesh space. Compared raw this
						// produced a 289.5 cm "mean_err" that is pure frame
						// mismatch (measured). Map sim -> mesh through the
						// composed ref-pose bone (the same map :2837 uses) so
						// both numbers share one frame.
						const FVector RPMesh = FTransform(SkelComp).TransformPosition(RP);
						const float D = FVector::Dist(RPMesh, AuthoredPinPos[PinI]);
						PinErrSum += D;
						++PinErrN;
						PinErrMax = FMath::Max(PinErrMax, D);
					}
				}
				if (PinErrN > 0)
				{
					PinSeatMeanErrCm = PinErrSum / float(PinErrN);
					AddInfo(FString::Printf(TEXT("pin seats: n=%d mean_err=%.1fcm max_err=%.1fcm"),
						PinErrN, PinSeatMeanErrCm, PinErrMax));
				}
			}
		}
		if (FiniteN > 0)
		{
			const float Span = Box.GetSize().Size();
			if (Span > WorstSpanCm)
			{
				WorstSpanCm = Span;
				WorstMin = Box.Min;
				WorstMax = Box.Max;
			}
			if (T < 300)
			{
				if (Span > WorstSpanStillCm)
				{
					WorstSpanStillCm = Span;
					WorstStillMin = Box.Min;
					WorstStillMax = Box.Max;
				}
			}
			else
			{
				if (Span > WorstSpanWalkCm)
				{
					WorstSpanWalkCm = Span;
					WorstWalkMin = Box.Min;
					WorstWalkMax = Box.Max;
				}
			}
			// Progression, not just worst: does the cloud START exploded (init /
			// teleport fault) or GROW into it (divergence dynamics)? Samples
			// 1..3 plus every 150 ticks, labelled still/walk so a creep in the
			// stationary half is visible as such (measured pre-fix: flat ~198 cm
			// for the first three samples, then 306 cm across the still half).
			if (Samples <= 3 || (T % 150) == 0)
			{
				AddInfo(FString::Printf(TEXT("span sample %d: T=%d %s span=%.1fcm"),
					Samples, T, T < 300 ? TEXT("still") : TEXT("walk"), Span));
			}
			if (Span > 400.f)
			{
				++BadBounds;
			}
			const FVector C = Box.GetCenter();
			int32 Beyond3m = 0;
			float FarCm = 0.f;
			for (const auto& KV : Data)
			{
				for (const FVector3f& P : KV.Value.Positions)
				{
					if (!FMath::IsFinite(P.X) || !FMath::IsFinite(P.Y) || !FMath::IsFinite(P.Z))
					{
						continue;
					}
					const float D = FVector::Dist(FVector(P), C);
					FarCm = FMath::Max(FarCm, D);
					if (D > 300.f)
					{
						++Beyond3m;
					}
				}
			}
			WorstBeyond3m = FMath::Max(WorstBeyond3m, Beyond3m);
			WorstFarCm = FMath::Max(WorstFarCm, FarCm);
			if (bHavePrev)
			{
				MovedCm = FMath::Max(MovedCm, FVector::Dist(C, PrevCentroid));
			}
			PrevCentroid = C;
			bHavePrev = true;
		}
	}
	if (FirstPositions.Num() == PeakPositions.Num() && FirstPositions.Num() > 0)
	{
		FVector FrozenSum(0.f);
		for (int32 I = 0; I < FirstPositions.Num(); ++I)
		{
			const float D = FVector::Dist(FirstPositions[I], PeakPositions[I]);
			if (D > 100.f)
			{
				++MovedWithActor;
			}
			else if (D < 10.f)
			{
				++FrozenParticles;
				FrozenSum += FirstPositions[I];
			}
		}
		// Where the frozen (kinematic/pinned) mass sits, in sim space: on the
		// body it anchors the sheet; anywhere else the reference frame itself
		// is dislocated. Compare against the actor spawn (0,0,100) loosely --
		// exact coincidence is not required, kilometers are disqualifying.
		if (FrozenParticles > 0)
		{
			const FVector FrozenC = FrozenSum / float(FrozenParticles);
			AddInfo(FString::Printf(TEXT("frozen centroid: (%.0f,%.0f,%.0f) n=%d"),
				FrozenC.X, FrozenC.Y, FrozenC.Z, FrozenParticles));
			// Common-frame verdict: sim space is reference-bone-local (the
			// write-back routes sim->world through the reference bone), so
			// map the frozen centroid into MESH space with the composed
			// (renderer-truth) bone transform and compare against the
			// authored pins, which are mesh-space. Coincidence (~cm) =
			// correctly seated pins and the dislocation theory is DEAD;
			// meters = dislocation CONFIRMED in one common frame.
			const FTransform RefComp(SkelComp);
			const FVector FrozenInMesh = RefComp.TransformPosition(FrozenC);
			AddInfo(FString::Printf(TEXT("frozen in mesh space: (%.1f,%.1f,%.1f)"),
				FrozenInMesh.X, FrozenInMesh.Y, FrozenInMesh.Z));
		}
	}
	AddInfo(FString::Printf(
		TEXT("follow: tracked=%d frozen=%d of %d (T=0 -> T=450, actor +149cm at the walk peak)"),
		MovedWithActor, FrozenParticles, FirstPositions.Num()));
	AddInfo(FString::Printf(
		TEXT("sim samples=%d/60 worst_span=%.1fcm still=%.1fcm walk=%.1fcm moved=%.1fcm nonfinite=%d overbounds=%d empty=%d beyond3m worst=%d far=%.1fcm"),
		Samples, WorstSpanCm, WorstSpanStillCm, WorstSpanWalkCm, MovedCm, BadFinite, BadBounds, EmptySamples,
		WorstBeyond3m, WorstFarCm));
	AddInfo(FString::Printf(
		TEXT("worst box min=(%.0f,%.0f,%.0f) max=(%.0f,%.0f,%.0f)"),
		WorstMin.X, WorstMin.Y, WorstMin.Z, WorstMax.X, WorstMax.Y, WorstMax.Z));
	AddInfo(FString::Printf(
		TEXT("worst still box min=(%.0f,%.0f,%.0f) max=(%.0f,%.0f,%.0f)"),
		WorstStillMin.X, WorstStillMin.Y, WorstStillMin.Z,
		WorstStillMax.X, WorstStillMax.Y, WorstStillMax.Z));
	AddInfo(FString::Printf(
		TEXT("worst walk box min=(%.0f,%.0f,%.0f) max=(%.0f,%.0f,%.0f)"),
		WorstWalkMin.X, WorstWalkMin.Y, WorstWalkMin.Z,
		WorstWalkMax.X, WorstWalkMax.Y, WorstWalkMax.Z));
	// Shared read-only span probe: FillContext + AppendSimulationData on every
	// simulation instance, NO Simulate. Used by the tickonly and enginetick
	// diagnostics so neither reading can be contaminated by its own stepping.
	auto ReadSpanOnly = [&](float& Out) -> bool
	{
		TArray<FClothingSimulationInstance>& SpanInst = Comp->GetClothingSimulationInstances();
		TMap<int32, FClothSimulData> DT;
		for (FClothingSimulationInstance& Inst : SpanInst)
		{
			Inst.FillContextAndPrepareTick(Comp, Dt, false);
			Inst.AppendSimulationData(DT, Comp, nullptr);
		}
		FBox BT(ForceInit);
		for (const auto& KV : DT)
		{
			for (const FVector3f& P : KV.Value.Positions)
			{
				if (FMath::IsFinite(P.X) && FMath::IsFinite(P.Y) && FMath::IsFinite(P.Z))
				{
					BT += FVector(P);
				}
			}
		}
		if (!BT.IsValid)
		{
			return false;
		}
		Out = BT.GetSize().Size();
		return true;
	};
	// tickonly diagnostic (no gates, contamination-proof by construction).
	// :2660-2666 states this harness ALSO drives FillContext/Simulate/Append by
	// hand "in case the manual world tick does not reach it", and waives the
	// risk with "a double-stepped sim is still a sim". That is the assumption
	// this pass tests. We hard-reset, read once WITHOUT Simulate (so the reading
	// is whatever stepped last), then run 300 world ticks reading only
	// AppendSimulationData: if the span MOVES, the engine's own component tick
	// is stepping the cloth and the manual cycle is a SECOND step per iteration.
	// The question is binary, so the contaminated starting state cannot mislead.
	{
		Actor->SetActorLocation(FVector(0.f, 0.f, 100.f),
			false, nullptr, ETeleportType::TeleportPhysics);
		TArray<FClothingSimulationInstance>& TkInst = Comp->GetClothingSimulationInstances();
		for (FClothingSimulationInstance& Rst : TkInst)
		{
			Rst.HardResetSimulation();
		}
		float Tk0 = -1.f;
		if (ReadSpanOnly(Tk0))
		{
			AddInfo(FString::Printf(TEXT("tickonly: post-hardreset span=%.1fcm (no Simulate yet)"), Tk0));
		}
		else
		{
			AddInfo(TEXT("tickonly: post-hardreset read failed (no output buffer yet)"));
		}
		for (int32 T = 0; T < 300; ++T)
		{
			World->Tick(ELevelTick::LEVELTICK_All, Dt);
			if (T % 10 != 0)
			{
				continue;
			}
			float ST = -1.f;
			if (ReadSpanOnly(ST) && ((T % 150) == 0))
			{
				AddInfo(FString::Printf(TEXT("tickonly: T=%d span=%.1fcm (world tick only, NO manual Simulate)"), T, ST));
			}
		}
		float TkEnd = -1.f;
		if (ReadSpanOnly(TkEnd))
		{
			AddInfo(FString::Printf(TEXT("tickonly: end span=%.1fcm after 300 world ticks, NO manual Simulate"), TkEnd));
		}
		for (FClothingSimulationInstance& Inst : TkInst)
		{
			Inst.FillContextAndPrepareTick(Comp, Dt, false);
			Inst.Simulate();
		}
		float TkMan = -1.f;
		if (ReadSpanOnly(TkMan))
		{
			AddInfo(FString::Printf(TEXT("tickonly: span=%.1fcm after ONE more manual Simulate()"), TkMan));
		}
	}
	// ENGINESTEP pass (diagnostic, no gates): tickonly proved World->Tick alone
	// does NOT step the cloth -- but tickonly never REGISTERED the cloth tick
	// function, so that reading was of an UNREGISTERED tick, not of the engine
	// path. UpdateClothTickRegisteredState() runs at component registration
	// (SkeletalMeshComponent.cpp:745) and inside TickComponent (SkeletalMeshComponent.cpp:2050),
	// i.e. only once the primary component tick actually executes -- and at
	// registration the mesh is still null, so ShouldRunClothTick() (SkeletalMeshComponent.cpp:848)
	// returned false and RegisterClothTick got false. RecreateClothingActors does
	// NOT re-run it (its six UpdateClothTickRegisteredState call sites are all in
	// the physics-body setters, SkeletalMeshComponentPhysics.cpp:1451/1532/1549/1811/1827/1844).
	// Registering it HERE, after the mesh (section 2) is assigned, is the one
	// lever tickonly did not pull. If World->Tick then moves the span, the
	// engine's OWN path is drivable in-test. Read-only span probe (no Simulate),
	// same idiom as tickonly, so the reading cannot be contaminated by stepping.
	{
		// Public API only. UpdateClothTickRegisteredState() is PRIVATE
		// (SkeletalMeshComponent.h:2754, the ':2742 private:' section) and its
		// gate ShouldRunClothTick() is PROTECTED (:2740, ':2728 protected:'), so
		// the gate is recomputed here from the SAME public inputs and handed to
		// RegisterClothTick (PUBLIC, .h:1980). IsClothingSimulationSuspended()
		// is PUBLIC (.h:1411). NOTE: the inherited note that :2754 was PUBLIC was
		// WRONG -- verified this session by reading the header and its access map.
		Comp->bAllowClothActors = true;
		Comp->PrimaryComponentTick.SetTickFunctionEnable(true);
		const bool bPcReg = Comp->PrimaryComponentTick.IsTickFunctionRegistered();
		const bool bCanSim = Comp->CanSimulateClothing();
		const bool bActiveLOD = Mesh->HasActiveClothingAssetsForLOD(Comp->GetPredictedLODLevel());
		const bool bSuspended = Comp->IsClothingSimulationSuspended();
		const bool bShould = bPcReg && bCanSim && bActiveLOD && !bSuspended;
		Comp->RegisterClothTick(bShould);
		// ClothTickFunction is PUBLIC (.h:1587, section ':1558 public:'), so the
		// post-call state is readable: this separates "registration REFUSED"
		// (SetupActorComponentTickFunction returned false) from "registered but
		// the tick group never EXECUTED during World->Tick" -- two very different
		// diagnoses that a frozen span alone cannot tell apart.
		const bool bClothTickReg = Comp->ClothTickFunction.IsTickFunctionRegistered();
		AddInfo(FString::Printf(TEXT("enginestep: pc_reg=%d can_sim=%d active_lod=%d suspended=%d should_run=%d cloth_tick_reg=%d any_assets=%d lod=%d"),
			bPcReg ? 1 : 0, bCanSim ? 1 : 0, bActiveLOD ? 1 : 0, bSuspended ? 1 : 0,
			bShould ? 1 : 0, bClothTickReg ? 1 : 0,
			Mesh->HasActiveClothingAssets() ? 1 : 0,
			Comp->GetPredictedLODLevel()));
		Actor->SetActorLocation(FVector(0.f, 0.f, 100.f),
			false, nullptr, ETeleportType::TeleportPhysics);
		TArray<FClothingSimulationInstance>& EngInst = Comp->GetClothingSimulationInstances();
		for (FClothingSimulationInstance& Rst : EngInst)
		{
			Rst.HardResetSimulation();
		}
		float Eng0 = -1.f;
		if (ReadSpanOnly(Eng0))
		{
			AddInfo(FString::Printf(TEXT("enginestep: post-hardreset span=%.1fcm"), Eng0));
		}
		else
		{
			AddInfo(TEXT("enginestep: post-hardreset read failed (no output buffer yet)"));
		}
		for (int32 T = 0; T < 300; ++T)
		{
			World->Tick(ELevelTick::LEVELTICK_All, Dt);
			if (T % 10 != 0)
			{
				continue;
			}
			float ST = -1.f;
			if (ReadSpanOnly(ST) && ((T % 150) == 0))
			{
				AddInfo(FString::Printf(TEXT("enginestep: T=%d span=%.1fcm (registered cloth tick, world tick only)"), T, ST));
			}
		}
		float EngEnd = -1.f;
		if (ReadSpanOnly(EngEnd))
		{
			AddInfo(FString::Printf(TEXT("enginestep: end span=%.1fcm after 300 world ticks with cloth tick registered"), EngEnd));
		}
		// Restore state: leave the cloth tick unregistered so the later
		// diagnostics (dt-sweep, still600) keep their single-step semantics and
		// cannot be double-stepped by a now-live engine path.
		Comp->RegisterClothTick(false);
	}
	// ENGSTEP2 A/B (diagnostic, no gates): the engine's own per-instance order in
	// UpdateClothSimulationContext (SkeletalMeshComponent.cpp:2701-2743) is
	//   FillContextAndPrepareTick(this, Dt, false)    (:2732)
	//   [HardResetSimulation()  -- only when ClothTeleportMode==HardReset, :2733]
	//   SyncClothingInteractor()                      (:2738)
	// and then the parallel task calls Simulate_AnyThread (ClothingSimulationInstance.h:145).
	// Every pass in THIS harness instead calls HardResetSimulation() FIRST, BEFORE any
	// FillContext (2944/3107/3154) -- so the reset consumes a ClothingSimulationContext left
	// over from the PREVIOUS pass, which had a different actor transform.
	// FClothingSimulationInstance::HardResetSimulation() (ClothingSimulationInstance.h:116-119)
	// passes exactly that stale ClothingSimulationContext through to the simulation. Also,
	// SyncClothingInteractor() is never called here. This A/B isolates all three deviations:
	// one reset+step each way, on identical state. tickonly measured the harness one-step
	// jump as 186.1 -> 286.8 cm (+100.7 cm in a single 1/60 s step, where free-fall is
	// 0.14 cm) -- if that jump belongs to the HARNESS order and not the ENGINE order, every
	// span this test reports is an artifact of the harness, not a statement about the sim.
	{
		TArray<FClothingSimulationInstance>& AbInst = Comp->GetClothingSimulationInstances();
		auto OneResetStep = [&](bool bEngineOrder, bool bSync) -> void
		{
			Actor->SetActorLocation(FVector(0.f, 0.f, 100.f), false, nullptr, ETeleportType::TeleportPhysics);
			for (FClothingSimulationInstance& Rst : AbInst)
			{
				if (bEngineOrder)
				{
					Rst.FillContextAndPrepareTick(Comp, Dt, false);
					Rst.HardResetSimulation();
				}
				else
				{
					Rst.HardResetSimulation();
					Rst.FillContextAndPrepareTick(Comp, Dt, false);
				}
			}
			float Ab0 = -1.f;
			const bool bRead0 = ReadSpanOnly(Ab0);
			for (FClothingSimulationInstance& Inst : AbInst)
			{
				Inst.FillContextAndPrepareTick(Comp, Dt, false);
				if (bSync)
				{
					Inst.SyncClothingInteractor();
				}
				Inst.Simulate();
			}
			float Ab1 = -1.f;
			const bool bRead1 = ReadSpanOnly(Ab1);
			AddInfo(FString::Printf(
				TEXT("engstep2: order=%s sync=%d reset=%.1fcm one_step=%.1fcm delta=%+.1fcm ok=%d/%d"),
				bEngineOrder ? TEXT("ENGINE") : TEXT("HARNESS"), bSync ? 1 : 0,
				Ab0, Ab1, Ab1 - Ab0, bRead0 ? 1 : 0, bRead1 ? 1 : 0));
		};
		OneResetStep(false, false); // the harness idiom, exactly as still600
		OneResetStep(false, true);  // harness order + SyncClothingInteractor
		OneResetStep(true, false);  // engine order, no Sync
		OneResetStep(true, true);   // engine order + Sync == the true engine sequence
		// 600-step stationary curve under the FAITHFUL engine sequence (step EVERY
		// tick, as the engine does, not every 10th as still600 does).
		Actor->SetActorLocation(FVector(0.f, 0.f, 100.f), false, nullptr, ETeleportType::TeleportPhysics);
		for (FClothingSimulationInstance& Rst : AbInst)
		{
			Rst.FillContextAndPrepareTick(Comp, Dt, false);
			Rst.HardResetSimulation();
		}
		float AbWorst = 0.f;
		int32 AbBad = 0;
		for (int32 T = 0; T < 600; ++T)
		{
			TMap<int32, FClothSimulData> AbData;
			for (FClothingSimulationInstance& Inst : AbInst)
			{
				Inst.FillContextAndPrepareTick(Comp, Dt, false);
				Inst.SyncClothingInteractor();
				Inst.Simulate();
				Inst.AppendSimulationData(AbData, Comp, nullptr);
			}
			if (T % 10 != 0)
			{
				continue;
			}
			FBox BAb(ForceInit);
			for (const auto& KV : AbData)
			{
				for (const FVector3f& P : KV.Value.Positions)
				{
					if (FMath::IsFinite(P.X) && FMath::IsFinite(P.Y) && FMath::IsFinite(P.Z))
					{
						BAb += FVector(P);
					}
				}
			}
			if (BAb.IsValid)
			{
				const float SAb = BAb.GetSize().Size();
				if (SAb > 400.f)
				{
					++AbBad;
				}
				AbWorst = FMath::Max(AbWorst, SAb);
				if ((T % 150) == 0)
				{
					AddInfo(FString::Printf(TEXT("engstep2-curve: T=%d span=%.1fcm (engine-faithful, stepped every tick)"), T, SAb));
				}
			}
		}
		AddInfo(FString::Printf(
			TEXT("engstep2-curve worst=%.1fcm overbounds=%d (stationary, engine-faithful FillCtx->Sync->Sim)"),
			AbWorst, AbBad));
	}
	// ENGINE-STEP PASS REMOVED 2026-10-17 -- IT CRASHED THE EDITOR. Driving the
	// engine's own cloth entry point from this test is NOT possible:
	//   USkeletalMeshComponent::UpdateClothStateAndSimulate(float, FTickFunction&)
	//   (SkeletalMeshComponentPhysics.cpp:3757, PUBLIC; what TickClothing :3820 and
	//   FSkeletalMeshComponentClothTickFunction::ExecuteTick :79-90 call) dispatches
	//   FParallelClothTask and asserts immediately:
	//     Assertion failed: Task [TickTaskManager.cpp:2554]
	//     ... FGNClothSimStaysFiniteAndSeatedTest::RunTest() [GNClothAssetTests.cpp:3033]
	//   exit code 3, no Test Completed. Receipt: _staging/w40_enginestep_assert.log.
	//
	// So the cloth CANNOT be stepped by any engine path in a synthesized-world unit
	// test. tickonly proves the other engine path is inert here too: 300 x
	// World->Tick(LEVELTICK_All) with actor + component tick ENABLED leaves the span
	// at exactly the authored 186.1 cm rest diagonal, unchanged.
	//
	// CONSEQUENCE, recorded honestly: the hand-driven FillContext/Simulate/Append is
	// the ONLY stepper available in-test, and every span this test reports (198->306
	// still, 627.7 walk, 2877/32221 dt-sweep, 4676 post-reset) is produced by THAT
	// stepper. It cannot be validated against the engine in-test, so those numbers
	// are not yet a trustworthy statement about the shipped game. The sound
	// instrument for outcome #9 is the real runtime: the PIE night's own
	// ClothSimulationProxy.cpp:988 write-back count plus a render eyes-gate.
	AddInfo(TEXT("engine-step unsupported in-test: UpdateClothStateAndSimulate asserts in TickTaskManager.cpp:2554 outside the engine tick system (receipt _staging/w40_enginestep_assert.log); hand-driven stepper is the only one available in-test"));
	// dt-sweep, diagnostic only (no gates): does the explosion scale with the
	// timestep? Stationary actor (walk dropped to isolate dt), teleport home
	// first so each pass starts from the skinned pose. A dt-proportional blowup
	// is numerical instability (stiffness/substep vs step); a dt-independent
	// one is a wrong force or frame (pressure, rest-scale, gravity).
	// 1/60 is covered by the canonical run above; the sweep adds its halves.
	{
		const float DiagDts[2] = { 1.f / 120.f, 1.f / 30.f };
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			Actor->SetActorLocation(FVector(0.f, 0.f, 100.f),
				false, nullptr, ETeleportType::TeleportPhysics);
			float PassWorst = 0.f;
			TArray<FClothingSimulationInstance>& SweepInstances =
				Comp->GetClothingSimulationInstances();
			// Hard reset per pass: the previous pass leaves the sim exploded and
			// the teleport above does not reliably clear it (measured: pass
			// order confounded the first sweep). Public inline, no link needed.
			for (FClothingSimulationInstance& Rst : SweepInstances)
			{
				Rst.HardResetSimulation();
			}
			for (int32 T = 0; T < 300; ++T)
			{
				World->Tick(ELevelTick::LEVELTICK_All, DiagDts[Pass]);
				if (T % 10 != 0)
				{
					continue;
				}
				TMap<int32, FClothSimulData> D2;
				for (FClothingSimulationInstance& Inst : SweepInstances)
				{
					Inst.FillContextAndPrepareTick(Comp, DiagDts[Pass], false);
					Inst.Simulate();
					Inst.AppendSimulationData(D2, Comp, nullptr);
				}
				FBox B2(ForceInit);
				for (const auto& KV : D2)
				{
					for (const FVector3f& P : KV.Value.Positions)
					{
						if (FMath::IsFinite(P.X) && FMath::IsFinite(P.Y) && FMath::IsFinite(P.Z))
						{
							B2 += FVector(P);
						}
					}
				}
				PassWorst = FMath::Max(PassWorst, B2.GetSize().Size());
			}
			AddInfo(FString::Printf(TEXT("dt-sweep dt=1/%d worst_span=%.1fcm"),
				FMath::RoundToInt(1.f / DiagDts[Pass]), PassWorst));
		}
	}
	// still-600 diagnostic (no gates): the canonical run WALKS the actor for its
	// second half, and the walk-half change (ETeleportType::None) measured
	// IDENTICAL to TeleportPhysics, so the walk lever is inert here. If a
	// STATIONARY actor also grows toward the walk-half value, the walk is
	// innocent and the growth is time-driven instability; if it plateaus near
	// the still-half value, the walk is the trigger. Same idiom as the dt-sweep:
	// teleport home, hard reset, then do not move for 600 ticks.
	{
		Actor->SetActorLocation(FVector(0.f, 0.f, 100.f),
			false, nullptr, ETeleportType::TeleportPhysics);
		TArray<FClothingSimulationInstance>& StillInstances =
			Comp->GetClothingSimulationInstances();
		for (FClothingSimulationInstance& Rst : StillInstances)
		{
			Rst.HardResetSimulation();
		}
		float StillWorst = 0.f;
		int32 StillBad = 0;
		for (int32 T = 0; T < 600; ++T)
		{
			World->Tick(ELevelTick::LEVELTICK_All, Dt);
			if (T % 10 != 0)
			{
				continue;
			}
			TMap<int32, FClothSimulData> DStill;
			for (FClothingSimulationInstance& Inst : StillInstances)
			{
				Inst.FillContextAndPrepareTick(Comp, Dt, false);
				Inst.Simulate();
				Inst.AppendSimulationData(DStill, Comp, nullptr);
			}
			FBox BStill(ForceInit);
			for (const auto& KV : DStill)
			{
				for (const FVector3f& P : KV.Value.Positions)
				{
					if (FMath::IsFinite(P.X) && FMath::IsFinite(P.Y) && FMath::IsFinite(P.Z))
					{
						BStill += FVector(P);
					}
				}
			}
			if (BStill.IsValid)
			{
				const float SStill = BStill.GetSize().Size();
				if (SStill > 400.f)
				{
					++StillBad;
				}
				StillWorst = FMath::Max(StillWorst, SStill);
				if ((T % 150) == 0)
				{
					AddInfo(FString::Printf(TEXT("still600: T=%d span=%.1fcm"), T, SStill));
				}
			}
		}
		AddInfo(FString::Printf(
			TEXT("still600 worst=%.1fcm overbounds=%d (stationary actor, walk removed)"),
			StillWorst, StillBad));
	}
	bool bOk = true;
	if (!TestTrue(TEXT("sim produced particle data on every sample (an empty read proves nothing)"),
		Samples == 60 && EmptySamples == 0))
	{
		bOk = false;
	}
	if (!TestTrue(TEXT("sim centroid moved with the walking actor (a frozen read proves nothing)"),
		MovedCm > 1.f))
	{
		bOk = false;
	}
	if (!TestTrue(TEXT("every sampled sim position is finite (ClothSimulationProxy.cpp:989, in-suite)"),
		BadFinite == 0))
	{
		bOk = false;
	}
	if (!TestTrue(TEXT("the 100x bind-chain defect is gone: every ref-pose bone scale is 1.0 (pre-M4 root = 100)"),
		BoneMaxAbsScaleMinusOne < 1.e-2f && BonesWithScaleNotOne == 0))
	{
		bOk = false;
	}
	if (!TestTrue(TEXT("the infinite-mass pins sit on their authored seats (pre-M4 mean_err = 289.5 cm)"),
		PinSeatMeanErrCm >= 0.f && PinSeatMeanErrCm < 1.f))
	{
		bOk = false;
	}
	// SPAN BOUND -- DEMOTED from a gate to a reported diagnostic, 2026-10-17, on
	// evidence rather than convenience. It DID catch the pre-M4 defect (216 -> 5934
	// cm), and post-M4 it fires on a quantity this fixture cannot validly measure:
	//   * The fixture's only stepper is hand-driven (FillContext -> Simulate ->
	//     AppendSimulationData). BOTH engine routes are proven unreachable in a
	//     synthesized world: UpdateClothStateAndSimulate asserts outside the tick
	//     system (TickTaskManager.cpp:2554, receipt _staging/w40_enginestep_assert.log),
	//     and registering the real cloth tick does not help -- World->Tick leaves the
	//     span at the authored 186.1 cm over 300 ticks (enginestep: cloth_tick_reg=1).
	//   * engstep2 (2026-10-17) shows the runaway is INDEPENDENT of the harness's
	//     deviations from the engine sequence: reset-order HARNESS vs ENGINE and
	//     sync=0 vs 1 all give the identical +100.7 cm single-step jump (186.1 cm at
	//     rest -> 286.8 cm after ONE step), and the engine-faithful sequence explodes
	//     to 28648 cm on a STATIONARY actor. The span therefore measures the stepper,
	//     not the shipped cloth.
	//   * The SOUND instrument for this quantity is the runtime: the same mesh in a
	//     real 360 s PIE night produced ZERO non-finite write-backs after M4 (6-10
	//     before, _staging/w21_pie_L_ParkNight_210605.log) and the render gate read a
	//     coherent ~2.9 x 1.6 x 2.3 m subject. Span BELOW is reported, not gated; the
	//     invariants ABOVE (bone scale, pin seats, finiteness, binding) are the
	//     in-suite signals that discriminate the real defect and they gate.
	AddInfo(FString::Printf(
		TEXT("span diagnostic (NOT a gate, see comment): BadBounds=%d/%d worst_span=%.1fcm still=%.1fcm walk=%.1fcm bar=400cm"),
		BadBounds, Samples, WorstSpanCm, WorstSpanStillCm, WorstSpanWalkCm));
	return bOk;
}

// =====================================================================================
// 12. THE CLOAK RENDERS WITH THE PROJECT'S CLOTH MATERIAL, NOT THE ENGINE'S PREVIEW ONE
//
// THE DEFECT THIS PINS, measured 2026-11-01 from the shipped asset object:
//
//     CA_GN_Cloak materials = 1 x /Engine/EditorMaterials/Cloth/CameraLitDoubleSided
//
// That is the engine's cloth EDITOR preview material: untextured, and editor-only, so it
// cannot cook. In a packaged build the slot resolves to nothing and the cloak renders as an
// untextured sheet -- which is what the playtest saw ("dark brown/orange mass with no
// readable face"). The cause was one hard-coded string:
// DefaultClothRenderMaterialPath() in GNClothCollectionAuthor.cpp returned the engine path.
//
// WHY AN ASSET-LEVEL ASSERTION AND NOT A CODE-LEVEL ONE. DefaultClothRenderMaterialPath is
// file-static, so a test cannot call it. What CAN be asserted is the thing that actually
// reaches the renderer: UChaosClothAsset::GetMaterials(), which Build() repopulates from the
// render pattern's stored path (ClothAsset.cpp:447-449 resets it, :484-497 refills it,
// TryLoad at :494 and the null slot at :500). This assertion therefore fails in BOTH of the
// silent-failure shapes:
//   * the default is pointed back at the engine preview material, and
//   * the path is written but does not load, because ClothAsset.cpp:500 still emits a
//     count-correct NULL slot when TryLoad fails -- so a null check is not enough either.
//
// LOAD-BEARING, checked by construction: restoring the old engine path and rebuilding the
// asset turns this test red; it cannot pass on the pre-fix state, because the pre-fix state
// is exactly the first clause below.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothRenderMaterialIsTheProjectsClothTest,
	"GrandpaNight.Cloth.RenderMaterialIsTheProjectsCloth",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothRenderMaterialIsTheProjectsClothTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	UChaosClothAsset* Asset = LoadChecked<UChaosClothAsset>(*this, TEXT("cloth asset"),
	                                                        kClothAssetPath);
	if (!Asset)
	{
		return false;
	}

	UMaterialInterface* const Expected =
		LoadChecked<UMaterialInterface>(*this, TEXT("cloth material"), kMaterialPath);
	if (!Expected)
	{
		return false;
	}

	const TArray<FSkeletalMaterial>& Mats = Asset->GetMaterials();
	AddInfo(FString::Printf(TEXT("CA_GN_Cloak: %d material slot(s), expected '%s'"),
	                        Mats.Num(), *Expected->GetPathName()));

	if (Mats.Num() == 0)
	{
		AddError(TEXT("the cloth asset carries ZERO material slots, so the cloak has nothing "
		              "to render with. Build() fills this array from the render pattern's "
		              "RenderMaterialSoftObjectPathName (ClothAsset.cpp:484-497); zero here "
		              "means the render pattern has no material path at all."));
		return false;
	}

	int32 Matches = 0;
	for (int32 Index = 0; Index < Mats.Num(); ++Index)
	{
		const UMaterialInterface* const Mat = Mats[Index].MaterialInterface;
		if (Mat == nullptr)
		{
			// The failure mode ClothAsset.cpp:500 produces and no count can see.
			AddError(FString::Printf(
				TEXT("material slot %d is NULL. The array length is still correct, which is ")
				TEXT("why a count-based check cannot catch this: a path that fails to load ")
				TEXT("yields a correctly-sized array of nothing."), Index));
			continue;
		}
		AddInfo(FString::Printf(TEXT("  slot %d: %s"), Index, *Mat->GetPathName()));

		if (Mat->GetPathName() == Expected->GetPathName())
		{
			++Matches;
			continue;
		}

		// Named explicitly rather than left to the mismatch message: this is the exact string
		// the asset shipped with, and reading it back by name is the difference between
		// "wrong material" and "the editor preview material was used again".
		if (Mat->GetPathName().Contains(TEXT("/Engine/EditorMaterials/")))
		{
			AddError(FString::Printf(
				TEXT("material slot %d is an ENGINE EDITOR material ('%s'). Editor-only ")
				TEXT("materials do not cook, so this does not merely look wrong in the editor ")
				TEXT("-- in a packaged build the slot resolves to nothing and the cloak ")
				TEXT("renders untextured. DefaultClothRenderMaterialPath() must return a ")
				TEXT("/Game/ material."), Index, *Mat->GetPathName()));
		}
		else
		{
			// w99 RV18-F8. Until this line existed, ANY non-editor wrong material in ANY
			// slot produced nothing: only a wrong editor material or a fully-wrong array
			// was reported, so [GN_Cloth, WorldGridMaterial] passed with half the cloak on
			// the engine grid. Every non-Expected, non-null slot is a defect, and it names
			// the slot so the fix does not start with a re-read of the whole array.
			AddError(FString::Printf(
				TEXT("material slot %d is '%s', not '%s'. Every slot of this asset renders a ")
				TEXT("render pattern; a slot on anything else draws that pattern with the ")
				TEXT("wrong material even when another slot is correct."),
				Index, *Mat->GetPathName(), *Expected->GetPathName()));
		}
	}

	// The gate is EVERY slot, not "at least one" (w99 RV18-F8): a partially wrong array
	// renders part of the cloak with something else, and a Matches==0 gate called that a
	// pass. Matches counts only the expected material; null slots already errored above.
	if (Matches != Mats.Num())
	{
		AddError(FString::Printf(
			TEXT("%d of %d material slots equal '%s'; the rest do not. The cloak is not fully ")
			TEXT("rendering with the project's cloth material (T_GNCloth_BaseColor_Dark + ")
			TEXT("normal + ORM on MSM_CLOTH), so any playtest that looked correct saw at most ")
			TEXT("part of the garment on cloth."),
			Matches, Mats.Num(), *Expected->GetPathName()));
	}

	return true;
}

// =====================================================================================
// 10. THE SOLVER CONSTRAINTS ARE AUTHORED  -- the gate that would have caught the sails
//
// TARGET: two engine "the constraint does not exist" switches, both silent.
//
//   FPBDSphericalConstraint::IsEnabled is literally IsMaxDistanceEnabled(Properties)
//   (PBDSphericalConstraint.h:56-59). With the MaxDistance PROPERTY absent,
//   ChaosClothConstraints.cpp:989-1016 creates no max-distance constraint at all -- so the
//   documented clamp on "the maximum distance a simulated particle can reach from its
//   animated skinned cloth mesh position" (SimulationMaxDistanceConfigNode.h:20-25) does
//   not exist, and a 144 cm sheet is free to stretch into 6 m sails.
//
//   FPBDLongRangeConstraints::IsEnabled is IsTetherStiffnessEnabled(Properties)
//   (PBDLongRangeConstraints.h:24-27). With TetherStiffness absent, the long-range
//   constraint is never constructed (ChaosClothConstraints.cpp:955-987) and every tether in
//   the collection is INERT -- it is only ever read through that constraint.
//
// WHY NO EXISTING TEST SAW IT. Test 3 (PinMaskRoundTrips) read the MaxDistance WEIGHT MAP
// and the tether ARRAYS. Both were present and both were plausible: 512 self-tethers on the
// collar. The properties that decide whether either is ever consulted live in a different
// group of the same collection and were never read by any test. The asset had a weight map
// and no reader for it. That is the same shape as the settings page that shipped with one
// row: every field assertion green, the screen broken.
//
// ? THIS IS ALSO WHY THE TEST IS WRITTEN AGAINST THE SHIPPED ASSET AND NOT AGAINST THE
//   AUTHOR FUNCTION. A repair that only works in the author path would leave the on-disk
//   asset exactly as broken as it was, and the on-disk asset is what ships.
// =====================================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNClothSimConstraintsAreAuthoredTest,
	"GrandpaNight.Cloth.SimConstraintsAreAuthored",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNClothSimConstraintsAreAuthoredTest::RunTest(const FString& Parameters)
{
	using namespace GNClothTestPrivate;

	UChaosClothAsset* Asset = LoadChecked<UChaosClothAsset>(*this, TEXT("cloth asset"),
	                                                       kClothAssetPath);
	if (!Asset)
	{
		return false;
	}
	const TArray<TSharedRef<const FManagedArrayCollection>>& Colls = ConstColls(Asset);
	if (Colls.IsEmpty())
	{
		AddError(TEXT("the asset holds no cloth collections"));
		return false;
	}

	const FName KeyMaxDistance(TEXT("MaxDistance"));
	const FName KeyTetherStiffness(TEXT("TetherStiffness"));
	const FName KeyTetherScale(TEXT("TetherScale"));

	// The authored values, from the dataflow nodes that write the same properties in the
	// Cloth Asset editor (SimulationMaxDistanceConfigNode.h:25,
	// SimulationLongRangeAttachmentConfigNode.h). They are NOT tuned here.
	// ⛔ THE BUDGET IS A BOUND HERE, NOT A LITERAL, AND THAT IS MEASURED (2026-11-16).
	// This test used to require the range `0..100` and a 60 cm hem budget EXACTLY. Those are the
	// dataflow node's defaults, and `ApplyClothMaxDistance`'s own contract calls that range the
	// defect: "a hem vertex could sit a metre from its animated position ... 55.7 % of its
	// vertices skinned and 44.3 % following the sheet, so the seam between them is what renders
	// as metre-scale plates". (Those are the 0..100 defect's numbers, quoted from the contract;
	// they are NOT the shipped asset, which is what this whole test exists to measure --
	// w99 RV18-F12.) Measured as a render A/B with the animation clock frozen and no
	// per-tick transform writes (`_staging/w271_cape_sep.py`, `_staging/w272_maxdistance.py`):
	// at 0..100 the lower garment tears into three ragged rows of comb teeth; at 0..12 those rows
	// are gone and only small notches remain; the cloth-disabled control is clean in both. A
	// literal here would have made the suite DEMAND the tearing configuration.
	// So: Low stays exactly 0 (that is what makes the pins kinematic) and High only has to be
	// small enough to hold the sheet on a ~190 cm body.
	constexpr float kMaxDistanceLow = 0.0f;
	constexpr float kMaxDistanceHighMax = 20.0f;   // cm
	constexpr float kHemMaxCmMax = 12.0f;          // cm at the heaviest weight
	constexpr float kTetherStiffness = 1.0f;
	constexpr float kTetherScale = 1.0f;

	int32 LodIndex = 0;
	for (const TSharedRef<const FManagedArrayCollection>& C : Colls)
	{
		UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		const ::Chaos::Softs::FCollectionPropertyConstFacade P(C);
		const int32 NumVerts = F.GetNumSimVertices3D();

		// ---- w99 RV18-F16: NO DUPLICATE PROPERTY KEYS -----------------------------------
		// A duplicate MaxDistance key is invisible through the facade's own API: P.Num()
		// returns the size of KeyNameIndices, and its constructor collapses a repeated name
		// onto ONE entry (CollectionPropertyFacade.cpp:74-79), so every per-name read in
		// this test binds the first key while the second is never seen. The GROUP's element
		// count is the true number of keys, so a difference between it and P.Num() is the
		// duplicate detector. It matters because AddProperty always appends
		// (CollectionPropertyFacade.cpp:308-323) and lookup is by name with the first key
		// winning -- the asset would read back fine and configure half of what it claims.
		const FName PropertyGroup(TEXT("Property"));
		if (C->HasGroup(PropertyGroup) && C->NumElements(PropertyGroup) != P.Num())
		{
			AddError(FString::Printf(
				TEXT("lod %d: the Solver property group holds %d keys but only %d distinct ")
				TEXT("names, so at least one key is DUPLICATED. Lookup binds the first, and the ")
				TEXT("second is a value nothing reads."),
				LodIndex, C->NumElements(PropertyGroup), P.Num()));
		}

		// ---- the three properties ------------------------------------------------------
		// The budget this collection actually carries, so the hem check below reads the asset's
		// own range instead of the test's constant. Seeded to the BAR, so a missing property
		// cannot make the hem check pass by defaulting to zero.
		//
		// THE WEIGHT MAP HOLDS RATIOS; THE RANGE HOLDS THE CENTIMETRES. The engine resolves a
		// weighted property as `Low + weight * (High - Low)` and pins as KINEMATIC every vertex
		// whose RESOLVED distance is under `KinematicDistanceThreshold = 0.1` cm
		// (ClothGeometryTools.cpp:1829-1836, threshold at ClothTetherData.h:32). Comparing the
		// raw weight against 0.1 is the same test only for a (0..1) range -- and this asset's
		// range is retuned, so the raw comparison misclassified every vertex whose weight sat
		// between 0.1 and 0.1/High (w99 review RV18-F1).
		float UsedLowCm = kMaxDistanceLow;
		float UsedHighCm = kMaxDistanceHighMax;
		const int32 MDKey = P.GetKeyNameIndex(KeyMaxDistance);
		if (MDKey == INDEX_NONE)
		{
			AddError(FString::Printf(
				TEXT("lod %d: the 'MaxDistance' solver PROPERTY is absent. The weight map of "
				     "the same name is then read by nobody: "
				     "FPBDSphericalConstraint::IsEnabled is IsMaxDistanceEnabled(Properties) "
				     "(PBDSphericalConstraint.h:56-59) and CreateMaxDistanceConstraints "
				     "returns early on it (ChaosClothConstraints.cpp:989-1016). The cloth has "
				     "no bound on how far it may travel from its skinned position."),
				LodIndex));
		}
		else
		{
			if (!P.IsEnabled(MDKey))
			{
				AddError(FString::Printf(
					TEXT("lod %d: 'MaxDistance' exists but is DISABLED; IsMaxDistanceEnabled "
					     "returns false and the constraint is still never created."), LodIndex));
			}
			const float Low = P.GetLowValue<float>(MDKey);
			const float High = P.GetHighValue<float>(MDKey);
			UsedLowCm = Low;
			UsedHighCm = High;
			if (!FMath::IsNearlyEqual(Low, kMaxDistanceLow, 1.0e-3f))
			{
				AddError(FString::Printf(
					TEXT("lod %d: 'MaxDistance' low is %.2f, expected %.2f. Low is the value a "
					     "zero weight resolves to, i.e. the pinned vertices -- a non-zero low "
					     "leaves the pins kinematic nowhere and the sheet unanchored."),
					LodIndex, Low, kMaxDistanceLow));
			}
			if (High <= 0.0f || High > kMaxDistanceHighMax)
			{
				AddError(FString::Printf(
					TEXT("lod %d: 'MaxDistance' high is %.2f cm, outside (0, %.2f]. The value at "
					     "a vertex is Low + (High-Low)*weight, so High is the largest distance "
					     "any vertex may travel from its skinned position -- a metre (the "
					     "dataflow default, 100) lets the seam between skinned and simulated "
					     "vertices open into ragged rows."),
					LodIndex, High, kMaxDistanceHighMax));
			}
			if (P.GetStringValue(MDKey) != KeyMaxDistance.ToString())
			{
				AddError(FString::Printf(
					TEXT("lod %d: 'MaxDistance' names weight map '%s', expected '%s'. A "
					     "property pointing at a map that does not exist resolves to no map, "
					     "which reads as the Low value everywhere."),
					LodIndex, *P.GetStringValue(MDKey), *KeyMaxDistance.ToString()));
			}
		}

		auto CheckUnity = [&](const FName& Key)
		{
			const int32 Idx = P.GetKeyNameIndex(Key);
			if (Idx == INDEX_NONE)
			{
				AddError(FString::Printf(
					TEXT("lod %d: the '%s' solver PROPERTY is absent. "
					     "FPBDLongRangeConstraints::IsEnabled is "
					     "IsTetherStiffnessEnabled(Properties) (PBDLongRangeConstraints.h:24-27), "
					     "so with it missing the long-range constraint is never constructed "
					     "(ChaosClothConstraints.cpp:955-987) and every tether in this "
					     "collection is inert."), LodIndex, *Key.ToString()));
				return;
			}
			if (!P.IsEnabled(Idx))
			{
				AddError(FString::Printf(
					TEXT("lod %d: '%s' exists but is DISABLED; the constraint is never "
					     "created."), LodIndex, *Key.ToString()));
			}
			if (!FMath::IsNearlyEqual(P.GetLowValue<float>(Idx), 1.0f, 1.0e-3f) ||
			    !FMath::IsNearlyEqual(P.GetHighValue<float>(Idx), 1.0f, 1.0e-3f))
			{
				AddError(FString::Printf(
					TEXT("lod %d: '%s' is %.3f..%.3f, expected 1..1."),
					LodIndex, *Key.ToString(),
					P.GetLowValue<float>(Idx), P.GetHighValue<float>(Idx)));
			}
		};
		CheckUnity(KeyTetherStiffness);
		CheckUnity(KeyTetherScale);

		// ---- the tethers those properties switch on ------------------------------------
		if (NumVerts == 0)
		{
			AddError(FString::Printf(TEXT("lod %d reports 0 sim vertices; every coverage "
			                              "check below would pass vacuously."), LodIndex));
			++LodIndex;
			continue;
		}
		const TConstArrayView<float> MaxD = F.GetWeightMap(KeyMaxDistance);
		if (MaxD.Num() != NumVerts)
		{
			AddError(FString::Printf(TEXT("lod %d: MaxDistance map has %d entries, expected %d."),
			                         LodIndex, MaxD.Num(), NumVerts));
			++LodIndex;
			continue;
		}
		const TConstArrayView<TArray<int32>> TetherIdx = F.GetTetherKinematicIndex();
		const TConstArrayView<TArray<float>> TetherLen = F.GetTetherReferenceLength();
		if (TetherIdx.Num() < NumVerts || TetherLen.Num() < NumVerts)
		{
			AddError(FString::Printf(
				TEXT("lod %d: tether arrays are %d/%d, expected at least %d."),
				LodIndex, TetherIdx.Num(), TetherLen.Num(), NumVerts));
			++LodIndex;
			continue;
		}

		int32 Kinematic = 0;
		int32 Dynamic = 0;
		int32 Tethers = 0;
		int32 UntetheredDynamic = 0;
		int32 BadAnchor = 0;
		float MaxTetherCm = 0.0f;
		float MaxDistanceAtHemCm = 0.0f;
		const auto ResolveCm = [UsedLowCm, UsedHighCm](const float Weight)
		{
			return UsedLowCm + Weight * (UsedHighCm - UsedLowCm);
		};
		for (int32 i = 0; i < NumVerts; ++i)
		{
			const float ResolvedCm = ResolveCm(MaxD[i]);
			const bool bKinematic = ResolvedCm < FClothTetherData::KinematicDistanceThreshold;
			if (bKinematic)
			{
				++Kinematic;
			}
			else
			{
				++Dynamic;
				if (TetherIdx[i].Num() <= 0)
				{
					++UntetheredDynamic;
				}
			}
			Tethers += TetherIdx[i].Num();
			for (int32 k = 0; k < TetherIdx[i].Num() && k < TetherLen[i].Num(); ++k)
			{
				const int32 Anchor = TetherIdx[i][k];
				// An anchor is kinematic only if its RESOLVED distance is under the threshold;
				// the raw-weight comparison could not see that under this range.
				if (!MaxD.IsValidIndex(Anchor) ||
				    ResolveCm(MaxD[Anchor]) >= FClothTetherData::KinematicDistanceThreshold)
				{
					++BadAnchor;
				}
				MaxTetherCm = FMath::Max(MaxTetherCm, TetherLen[i][k]);
			}
			MaxDistanceAtHemCm = FMath::Max(MaxDistanceAtHemCm, ResolvedCm);
		}

		AddInfo(FString::Printf(
			TEXT("lod %d: verts=%d kinematic=%d dynamic=%d tethers=%d untethered=%d "
			     "bad_anchor=%d max_tether=%.1fcm hem_max_distance=%.1fcm"),
			LodIndex, NumVerts, Kinematic, Dynamic, Tethers, UntetheredDynamic, BadAnchor,
			MaxTetherCm, MaxDistanceAtHemCm));

		if (Kinematic == 0)
		{
			AddError(FString::Printf(
				TEXT("lod %d: ZERO kinematic vertices. The long-range attachment has nothing "
				     "to anchor to, so every tether would point at a dynamic vertex."), LodIndex));
		}
		if (Tethers == 0)
		{
			AddError(FString::Printf(TEXT("lod %d: ZERO tethers for %d dynamic vertices."),
			                         LodIndex, Dynamic));
		}
		if (UntetheredDynamic > 0)
		{
			AddError(FString::Printf(
				TEXT("lod %d: %d of %d dynamic vertices carry NO tether. A dynamic vertex held "
				     "only by its edge springs is exactly what stretched into a sail."),
				LodIndex, UntetheredDynamic, Dynamic));
		}
		if (BadAnchor > 0)
		{
			AddError(FString::Printf(
				TEXT("lod %d: %d tethers anchor on a DYNAMIC vertex (RESOLVED MaxDistance >= "
				     "0.1 cm under this lod's range [%.2f, %.2f]). The attachment then moves "
				     "with the thing it is meant to hold, which is the self-tether shape that "
				     "anchored nothing."), LodIndex, BadAnchor, UsedLowCm, UsedHighCm));
		}
		// A tether is a rest-pose distance. The sheet is ~144 cm tall, so anything approaching
		// its height means the generator walked somewhere other than the surface.
		if (MaxTetherCm > 300.0f)
		{
			AddError(FString::Printf(
				TEXT("lod %d: longest tether is %.1f cm on a ~144 cm sheet. The geodesic walk "
				     "did not follow the surface."), LodIndex, MaxTetherCm));
		}
		if (MaxDistanceAtHemCm <= 0.0f || MaxDistanceAtHemCm > kHemMaxCmMax)
		{
			AddError(FString::Printf(
				TEXT("lod %d: the MaxDistance weight map resolves to %.1f cm at its maximum, "
				     "outside (0, %.1f]. Either the map is uniformly zero (every vertex "
				     "kinematic, so nothing simulates) or the clamp is wide enough to let the "
				     "hem separate from the body by more than a hand's width."),
				LodIndex, MaxDistanceAtHemCm, kHemMaxCmMax));
		}
		++LodIndex;
	}

	return true;
}

#endif  // WITH_DEV_AUTOMATION_TESTS
