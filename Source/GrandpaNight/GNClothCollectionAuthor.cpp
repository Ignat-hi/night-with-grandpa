// GNClothCollectionAuthor.cpp -- IN THE MODULE as of 2026-10-03.
// Header and the full evidence: GNClothCollectionAuthor.h
// Report: E:\GNight\Research\chaos_cloth_2026-10-01.md
//
// ⛔ D4 IS NOT FIXED AND THE ENGINE SILENTLY REPAIRS IT. Every green test below is compatible
// with a cloak bound to the SKELETON ROOT at weight 1.0. The full chain and its line numbers
// are at the top of GNClothCollectionAuthor.h. Do not record outcome #9 as delivered on a
// green build.
//
// Every engine citation below was re-read out of the tree THIS PROJECT BUILDS AGAINST,
//   E:\fortnite\UE_5.9\Engine\Plugins\ChaosClothAsset\Source
// (plus the Runtime modules it references), on 2026-12-06, and is quoted at the line it
// was read from. The older C:\Users\Ignat\UE5.8 tree is not present on this machine and
// several of its line numbers had already drifted under 5.9 (w99 review RV01-13).

#include "GNClothCollectionAuthor.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "GeometryCollection/ManagedArrayCollection.h"
#include "UObject/Linker.h" // ResetLoaders at :4373 (COREUOBJECT_API, UObject/Linker.h:677)
// Chaos/CollectionPropertyFacade.h: the SOLVER CONFIG the runtime actually reads. The typed
// FCollectionClothFacade setters (SetSolverGravity etc.) write the "Solver" attribute group,
// and NOTHING in the simulation reads that group -- the dataflow nodes convert it into a
// "Property" group entry (SimulationGravityConfigNode.cpp:27) and
// FChaosClothSimulationProperties::Initialize copies only the Property group
// (ClothComponent.cpp:26-40). So a constraint that is authored as an attribute is authored
// into a hole. MaxDistance and TetherStiffness live here.
#include "Chaos/CollectionPropertyFacade.h"
// ClothTetherData.h: FClothTetherData::GenerateTethers (declared :41-45), the engine's own
// long-range attachment generator. KinematicDistanceThreshold (0.1) is its cutoff
// (ClothTetherData.h:32) and the tuple order is (Kinematic, Dynamic, RefLength) -- see
// ClothEngineTools.cpp:38-58 (comment at :47). Reachable through
// ChaosClothAssetEngine's PUBLIC dependency on ClothingSystemRuntimeCommon
// (ChaosClothAssetEngine.Build.cs:12-18).
#include "ClothTetherData.h"
#include "ChaosClothAsset/ClothAsset.h"
#include "ChaosClothAsset/ClothCollectionGroup.h"
#include "ChaosClothAsset/ClothComponent.h"
// MeasureClothSimulation's read. GetClothSimulatedPosition_GameThread is declared at
// SkeletalMeshComponent.h:2587 and implemented at SkeletalMeshComponentPhysics.cpp:3794-3818;
// ClothingAssetBase.h:162 carries GetAssetGuid, which is the key that read is indexed by.
#include "Components/SkeletalMeshComponent.h"
#include "ClothingAssetBase.h"
#include "Engine/SkeletalMesh.h"
// Stage [7.4] calls FClothGeometryTools::CopySimMeshToRenderMesh (ClothGeometryTools.h:43) and
// FClothGeometryTools::HasRenderMesh (:28), both UE_API in the "ChaosClothAsset" module, which
// is already a private dependency at GrandpaNight.Build.cs:126. The UChaosClothAsset-level
// wrapper of the same name is NOT used: it is UE_DEPRECATED(5.6) (ClothAsset.h:126-127), it works
// on a COPY it then swaps in (ClothAsset.cpp:806, :810), and it would fight the OwnedColls
// arrangement that the [7.6] comment block exists to protect.
#include "ChaosClothAsset/ClothGeometryTools.h"
// UChaosClothAssetSKMClothingAsset is the OBJECT that binds a Chaos cloth asset to a mesh, and
// it is what SkeletalMesh.h:2297's TArray<TObjectPtr<UClothingAssetBase>> actually holds --
// UChaosClothAsset itself CANNOT go in that array (see the long comment above
// BindClothAssetToSection). This header includes ClothingAssetBase.h at its line 5, which is how
// UClothingAssetBase's class body becomes reachable at all; it lives in
// Runtime/ClothingSystemRuntimeInterface, a PRIVATE dependency of both ChaosClothAsset and
// ChaosClothAssetEngine, so it is reachable by INCLUDE PATH through the public chain
// GrandpaNight -> ChaosClothAssetEngine (Build.cs:127) -> ClothingSystemRuntimeCommon
// (ChaosClothAssetEngine.Build.cs:18) -> PublicIncludePathModuleNames.Add(
// "ClothingSystemRuntimeInterface") (ClothingSystemRuntimeCommon.Build.cs:3).
#include "ChaosClothAsset/ClothAssetSKMClothingAsset.h"
// Added 2026-11-14 for RebindClothSectionMapping. FChaosClothSimulationModel is the type
// UChaosClothAssetBase::GetClothSimulationModel returns, and its GetNumVertices(LodIndex)
// (ClothSimulationModel.h:128) is the bound every SourceMeshVertIndices[k] in the section's
// ClothMappingDataLODs must be below. Reached by include path through the same public chain that
// makes ClothAssetSKMClothingAsset.h reachable; the type has to be COMPLETE because the call is
// made on it, not merely named.
#include "ChaosClothAsset/ClothSimulationModel.h"
#include "ChaosClothAsset/CollectionClothFacade.h"
#include "ChaosClothAsset/CollectionClothFabricFacade.h"
#include "ChaosClothAsset/CollectionClothSimPatternFacade.h"
#include "Engine/SkeletalMesh.h"
// Added 2026-10-16 for SyncMeshRefSkeletonToSkeleton. USkeleton::GetReferenceSkeleton()
// (Animation/Skeleton.h:366) is the source of truth copied onto the mesh; Engine/Classes is an
// include root, so the include is "Animation/Skeleton.h", the same root the ASkeletalMeshActor
// include below uses. The type must be complete: GetReferenceSkeleton() is called on a USkeleton*
// and its returned FReferenceSkeleton& is handed to USkeletalMesh::SetRefSkeleton(const&).
#include "Animation/Skeleton.h"
// ASkeletalMeshActor lives in Engine/Classes/Animation/SkeletalMeshActor.h on this
// build. Engine/Classes is an include root, so the include is
// "Animation/SkeletalMeshActor.h" - which is what the engine's own callers use
// (Engine/Private/Animation/SkeletalMeshActor.cpp:3,
// Engine/Private/UnrealEngine.cpp:117). Neither GameFramework/SkeletalMeshActor.h
// nor Engine/SkeletalMeshActor.h exists; each fails with C1083 and takes the whole
// translation unit with it.
#include "Animation/SkeletalMeshActor.h"
#include "HAL/FileManager.h"
#include "Logging/LogMacros.h"
// BuildRenderGroupFromSimMesh TryLoad()s the render material and names it in its error, which
// is the only way a dead material path stops being a count-matching NULL (ClothAsset.cpp:500).
#include "Materials/MaterialInterface.h"
#include "Misc/CString.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "PhysicsEngine/PhysicsAsset.h"
// Added 2026-10-05 for BindClothAssetToSection. The binding is written on the SKELETAL MESH's
// LOD section, so the source-of-truth section types are needed. Both are Engine/Public and Engine
// is already a dependency (GrandpaNight.Build.cs:16) -- unlike FSkeletalMeshClothingSystemUtilities,
// which lives in the EDITOR module SkeletalMeshEditor and is deliberately NOT depended on, because
// Build.cs dropped UnrealEd on 2026-10-04 over the SHIPPING target (:128-148). The stage calls
// UChaosClothAssetSKMClothingAsset::BindToSkeletalMesh instead, which is the same work.
#include "Rendering/SkeletalMeshLODModel.h"
#include "Rendering/SkeletalMeshModel.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"
// Both live in Core/Public/UObject/ on this build -- re-measured, not carried over:
//   FortniteMainBranchObjectVersion.h  -> FFortniteMainBranchObjectVersion (ClothAssetSkinweightsValidation)
//   UE5MainStreamObjectVersion.h       -> FUE5MainStreamObjectVersion      (ClothCollectionSingleLodSchema)
// Stage [7.7] reads both off the saved package's custom version container, so these are
// needed by the code and not merely by a comment. FCustomVersionContainer and FCustomVersion
// come from Core/Public/Serialization/CustomVersion.h -- NOT "Serialization/ArchiveVersion.h",
// which does not exist in this tree and is a C1083 rather than a soft failure.
#include "UObject/FortniteMainBranchObjectVersion.h"
#include "UObject/UE5MainStreamObjectVersion.h"
#include "Serialization/CustomVersion.h"
#include "UObject/UObjectGlobals.h"

// ---- D4: the position-based skin-weight transfer -------------------------------------
// This include set is copied from the engine's own caller, and deliberately so -- the node
// that does this exact job compiles in this same build, so nothing here is guesswork:
//   TransferSkinWeightsNode.cpp:20  "Operations/TransferBoneWeights.h"
//   TransferSkinWeightsNode.cpp:11  "DynamicMesh/DynamicMesh3.h"
//   TransferSkinWeightsNode.cpp:23  "SkeletalMeshAttributes.h"
//   TransferSkinWeightsNode.cpp:28  "SkeletalMeshLODRenderDataToDynamicMesh.h"
//   TransferSkinWeightsNode.cpp:25  "BoneWeights.h"
#include "DynamicMesh/DynamicMesh3.h"
// FDynamicMeshAttributeSet is only FORWARD-declared by DynamicMesh3.h:46; the complete type
// is needed to call GetSkinWeightsAttribute() (DynamicMeshAttributeSet.h:417) and HasBones()
// (:522). Without this the two calls are C2027 "use of undefined type".
#include "DynamicMesh/DynamicMeshAttributeSet.h"
#include "Operations/TransferBoneWeights.h"
#include "SkeletalMeshAttributes.h"
#include "SkeletalMeshLODRenderDataToDynamicMesh.h"
#include "BoneWeights.h"

DEFINE_LOG_CATEGORY_STATIC(LogGNClothAuthor, Log, All);

// D2. The definition the header only DECLARED. GNClothCollectionAuthor.h:115 is
// `extern FGNClothSimSheet GClothSimSheetCache;` and AuthorClothAsset reads it 25 times --
// starting at :375 (`Vertices.Num() == 0`), then :384-:389 (the vertex budget), :408-:436 (the
// completeness gate), :447-:449 (the sim pattern), :482-:485 (the weight-map loop) and :556
// (the receipt). Nothing in the repo defined it, so every one of those reads was an
// unresolved external at LINK. It must live at file scope in the one translation unit that
// owns the type; an anonymous namespace would give it internal linkage and fail the very
// link it is here to fix.
FGNClothSimSheet GClothSimSheetCache;

namespace GNClothAuthorPrivate
{
	// ---- Sim budget, from _staging/build/CLOTH_SETUP.md:651 --------------------------------
	// :651 is "- [ ] Sim mesh vertex count in the 4,000-6,000 band. Log it." The file is
	// 802 lines and has no "4.14" numbering -- this used to say "section 4.14", which is a
	// pointer inherited from a comment in Tests/GNClothAssetTests.cpp rather than a line ever
	// read out of the file. Corrected 2026-10-04.
	static constexpr int32 SimVertMin = 4000;
	static constexpr int32 SimVertMax = 6000;

	// ---- Fabric defaults, read from the engine, not chosen ----------------------------
	// CollectionClothFabricFacade.h:11-26 FDefaultFabric
	//   BendingStiffness 100  StretchStiffness 100  BucklingRatio 0.5
	//   BucklingStiffness 50   Density 0.35           Friction 0.8
	//   Damping 0.1           Pressure 0.0            Layer INDEX_NONE
	//   CollisionThickness 1.0
	// A hood is heavy felt over endoskeleton plate: stiff in bending, near-inextensible in
	// stretch, and heavily damped or it oscillates forever in a dark room.
	using FFabric = UE::Chaos::ClothAsset::FDefaultFabric;
	using FAniso = UE::Chaos::ClothAsset::FCollectionClothFabricConstFacade::FAnisotropicData;

	// ---- Solver defaults, also read from the engine ------------------------------------
	// CollectionClothFacade.h:29-30
	//   inline static const FVector3f Gravity = FVector3f(0.0f, 0.0f, -980.665f);
	//   inline static constexpr float AirDamping = 0.035f;
	// -980.665 cm/s^2 is 9.80665 m/s^2 in UE units. Authoring 9.81 here would be a 100x
	// gravity bug that still looks plausible in a still frame.
	static const FVector3f SolverGravity(0.0f, 0.0f, -980.665f);
	static constexpr float SolverAirDamping = 0.035f;
	static constexpr float SolverTimeStep = 1.0f / 60.0f;
	static constexpr int32 SolverSubSteps = 4;

	// ---- Weight-map names --------------------------------------------------------------
	// These are the weight-map keys the CLOTH SOLVER looks up, not our names. The long-range
	// one is load-bearing in a way that is invisible:
	//   ChaosClothConstraints.cpp:996-1002
	//       FString MaxDistanceString = TEXT("MaxDistance");
	//       MaxDistanceString = FPBDSphericalConstraint::GetMaxDistanceString(ConfigProperties,
	//                                                                        MaxDistanceString);
	//       const TConstArrayView<FRealSingle> MaxDistances = WeightMaps.FindRef(MaxDistanceString);
	//       if (MaxDistances.Num() != NumParticles) { return; }   // <-- SILENT NO-OP
	//   A missing or mis-sized MaxDistance map disables the entire long-range constraint with
	//   no log, no assert, no error. The cloth then behaves like it has no tether at all.
	static const FName WeightMapPin(TEXT("PinWeights"));
	static const FName WeightMapMaxDistance(TEXT("MaxDistance"));
	static const FName WeightMapTear(TEXT("TearMask"));

	static void Fail(FGNClothAuthorResult& R, const FString& Text)
	{
		R.bPassed = false;
		R.Failures += (R.Failures.IsEmpty() ? TEXT("") : TEXT(" | ")) + Text;
		UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] FAIL: %s"), *Text);
	}

	static void Pass(FGNClothAuthorResult& R, const FString& Stage,
	                 const TMap<FString, float>& Nums = {}, const FString& Notes = {})
	{
		FGNClothAuthorStage S;
		S.Stage = Stage;
		S.bPassed = true;
		S.Numbers = Nums;
		S.Notes = Notes;
		R.Stages.Add(S);
		// The numbers go into the LOG LINE, not only into the returned struct. A receipt that
		// says "(9 numbers)" and keeps them in memory is unreadable from a log file, and the
		// log is what survives a session -- the struct does not.
		FString NumText;
		for (const TPair<FString, float>& Pair : Nums)
		{
			NumText += FString::Printf(TEXT(" %s=%.3f"), *Pair.Key, Pair.Value);
		}
		UE_LOG(LogGNClothAuthor, Display, TEXT("[GNCloth] PASS %s%s %s"),
		       *Stage, *NumText, *Notes);
	}

	/** An empty stage is a failure. A stage that reports nothing is how the settings page
	 *  shipped with one row, so every stage carries a verdict whether or not it worked.
	 *
	 *  ⛔ `bQuiet` EXISTS BECAUSE THIS FUNCTION IS POINTED AT BAD INPUT ON PURPOSE.
	 *  `CensusFailsLoudlyOnAMaterial` calls `CensusClothAsset` on a UMaterial and on a path
	 *  that does not exist, and asserts that the verdict comes back FALSE **and carries a
	 *  reason**. With the default (log at Error) the reason arrived - and took the enclosing
	 *  test down with it, because FAutomationTestBase treats any Error logged inside a test
	 *  as that test's failure. So the caller could not assert "it failed loudly" without also
	 *  being failed by the loudness. That is the wrong shape: the verdict belongs to the
	 *  RETURN VALUE and the stage list, and the log channel belongs to whoever is deciding
	 *  whether to abort. This function's own contract already says so -
	 *  "the caller must not treat a non-empty OutError as failure... it only fails on the
	 *  bool" (:705-707) - and the Error log was that contract's one exception, made by
	 *  accident rather than by decision.
	 *
	 *  So: `bQuiet` logs at Warning, which is still in the session log, still greppable, and
	 *  does not manufacture a failure in an unrelated test. The DEFAULT stays Error, because
	 *  AuthorClothAsset's own failures are supposed to be unmissable in a log nobody reads. */
	static void Empty(FGNClothAuthorResult& R, const FString& Stage, const FString& Why,
	                  bool bQuiet = false)
	{
		FGNClothAuthorStage S;
		S.Stage = Stage;
		S.bPassed = false;
		S.Notes = Why;
		R.Stages.Add(S);
		if (bQuiet)
		{
			R.bPassed = false;
			R.Failures += (R.Failures.IsEmpty() ? TEXT("") : TEXT(" | "))
				+ FString::Printf(TEXT("stage '%s' produced nothing: %s"), *Stage, *Why);
			UE_LOG(LogGNClothAuthor, Warning,
				TEXT("[GNCloth] stage '%s' produced nothing: %s"), *Stage, *Why);
		}
		else
		{
			Fail(R, FString::Printf(TEXT("stage '%s' produced nothing: %s"), *Stage, *Why));
		}
	}

	// ---- The MaxDistance property is a RANGE; the weight map holds RATIOS ---------------------
	// A weighted solver property resolves to a VALUE as Low + weight * (High - Low), and for
	// MaxDistance that value is centimetres. The engine resolves it exactly this way before
	// deciding which vertices are kinematic:
	//     ClothGeometryTools.cpp:1829-1832
	//         MaxDistanceOffsetRange = (Low, High - Low)
	//         if (Low + weight * (High - Low) < KinematicDistanceThreshold) -> kinematic
	// and the simulation model builds the same per-vertex distance at ClothEngineTools.cpp:198-211
	// (`FPointWeightMap(weightMap, Low, High - Low)`).
	//
	// A RAW weight compared against the 0.1 cm threshold is the same test only while the range
	// happens to be (0..1) -- the ClothEngineTools::GenerateTethers default (ClothEngineTools.h:40)
	// and the ONLY case where :102 passes the weight map straight to GenerateTethers. Every other
	// range takes the resolved path at :106-107. This asset's authored range is not (0..1), so
	// the range is read from the collection, never assumed.
	struct FGNMaxDistanceRange
	{
		float LowCm = 0.0f;
		float HighCm = 1.0f;  // the tether generator's own fallback range (ClothEngineTools.h:40)
		bool bFound = false;

		/** The centimetres the solver will use for this weight-map entry. */
		float ResolveCm(const float Weight) const { return LowCm + Weight * (HighCm - LowCm); }
	};

	static FGNMaxDistanceRange ReadMaxDistanceRangeCm(
		const TSharedRef<const FManagedArrayCollection>& Coll)
	{
		using namespace ::Chaos::Softs;
		FGNMaxDistanceRange Out;
		const FCollectionPropertyConstFacade Props(Coll);
		const int32 Key = Props.GetKeyNameIndex(FName(TEXT("MaxDistance")));
		if (Key != INDEX_NONE)
		{
			Out.LowCm = Props.GetLowValue<float>(Key);
			Out.HighCm = Props.GetHighValue<float>(Key);
			Out.bFound = true;
		}
		return Out;
	}

	// ---- Read-only verification of the constraints ------------------------------------------
	// Split out from ApplySimulationConstraints so the REPAIR path can run the SAME check on
	// the asset's own collections AFTER UChaosClothAsset::Build. That distinction is not
	// cosmetic: Build copies the input collection into a NEW FManagedArrayCollection and
	// re-appends the Property group (ClothAsset.cpp:429-507), so "the write succeeded" and
	// "the asset carries the write" are two different claims and only the second one ships.
	static bool VerifySimulationConstraints(
		const TSharedRef<const FManagedArrayCollection>& Coll,
		FGNClothAuthorResult& R,
		const FString& StagePrefix,
		const float HemMaxDistanceCm)
	{
		using namespace UE::Chaos::ClothAsset;
		using namespace ::Chaos::Softs;

		// THIS COLLECTION'S verdict, not the run's (w99 review RV01-08). `R.Failures` is one
		// shared string, so `return R.Failures.IsEmpty()` made LOD 1 inherit LOD 0's failure:
		// a later good collection could never clear the verdict, and a per-collection caller
		// could not tell which one failed. `Fail` appends, so a length delta is the exact test.
		const int32 FailuresBefore = R.Failures.Len();

		const FCollectionClothConstFacade Cloth(Coll);
		const int32 Need = Cloth.GetNumSimVertices3D();
		if (Need <= 0 || !Cloth.HasWeightMap(WeightMapMaxDistance))
		{
			Empty(R, StagePrefix + TEXT(".verify"),
			      FString::Printf(TEXT("%d sim vertices, MaxDistance map present=%d"),
			                      Need, Cloth.HasWeightMap(WeightMapMaxDistance) ? 1 : 0));
			return false;
		}
		const TConstArrayView<float> MaxD = Cloth.GetWeightMap(WeightMapMaxDistance);
		if (MaxD.Num() != Need)
		{
			Empty(R, StagePrefix + TEXT(".verify"),
			      FString::Printf(TEXT("MaxDistance map has %d entries, expected %d"),
			                      MaxD.Num(), Need));
			return false;
		}
		const TConstArrayView<TArray<int32>> TetherIdx = Cloth.GetTetherKinematicIndex();
		const TConstArrayView<TArray<float>> TetherLen = Cloth.GetTetherReferenceLength();
		if (TetherIdx.Num() < Need || TetherLen.Num() < Need)
		{
			Empty(R, StagePrefix + TEXT(".verify"),
			      FString::Printf(TEXT("tether arrays are %d/%d, need at least %d"),
			                      TetherIdx.Num(), TetherLen.Num(), Need));
			return false;
		}

		// CLASSIFY ON THE RESOLVED DISTANCE, NOT ON THE RAW WEIGHT. The weight map stores
		// ratios; the property range carries the centimetres. See FGNMaxDistanceRange above.
		const FGNMaxDistanceRange Range = ReadMaxDistanceRangeCm(Coll);

		int32 NumKinematic = 0;
		int32 NumDynamic = 0;
		int32 NumTethers = 0;
		int32 NumUntetheredDynamic = 0;
		int32 NumBadAnchor = 0;
		float MaxTetherCm = 0.0f;
		float MaxDistanceAtHemCm = 0.0f;
		for (int32 i = 0; i < Need; ++i)
		{
			const float ResolvedCm = Range.ResolveCm(MaxD[i]);
			const bool bKinematic = ResolvedCm < FClothTetherData::KinematicDistanceThreshold;
			if (bKinematic)
			{
				++NumKinematic;
			}
			else
			{
				++NumDynamic;
				if (TetherIdx[i].Num() <= 0)
				{
					++NumUntetheredDynamic;
				}
			}
			NumTethers += TetherIdx[i].Num();
			for (int32 k = 0; k < TetherIdx[i].Num() && k < TetherLen[i].Num(); ++k)
			{
				const int32 Kin = TetherIdx[i][k];
				// A tether anchor must itself be kinematic IN RESOLVED CENTIMETRES: an anchor
				// that still moves drags the thing it is meant to hold.
				if (!MaxD.IsValidIndex(Kin) ||
				    Range.ResolveCm(MaxD[Kin]) >= FClothTetherData::KinematicDistanceThreshold)
				{
					++NumBadAnchor;
				}
				MaxTetherCm = FMath::Max(MaxTetherCm, TetherLen[i][k]);
			}
			MaxDistanceAtHemCm = FMath::Max(MaxDistanceAtHemCm, ResolvedCm);
		}

		// Read the properties back off the collection, so the stage proves what the engine
		// will see rather than what the writer intended.
		const FCollectionPropertyConstFacade ConstProps(
			ConstCastSharedRef<const FManagedArrayCollection>(Coll));
		const int32 MDKey = ConstProps.GetKeyNameIndex(FName(TEXT("MaxDistance")));
		const int32 TSKey = ConstProps.GetKeyNameIndex(FName(TEXT("TetherStiffness")));
		const int32 SCKey = ConstProps.GetKeyNameIndex(FName(TEXT("TetherScale")));
		const bool bMaxDEnabled = MDKey != INDEX_NONE && ConstProps.IsEnabled(MDKey);
		const bool bTetherEnabled = TSKey != INDEX_NONE && ConstProps.IsEnabled(TSKey);
		const bool bScaleEnabled = SCKey != INDEX_NONE && ConstProps.IsEnabled(SCKey);

		{
			TMap<FString, float> N;
			N.Add(TEXT("sim_verts"), float(Need));
			N.Add(TEXT("kinematic"), float(NumKinematic));
			N.Add(TEXT("dynamic"), float(NumDynamic));
			N.Add(TEXT("tethers"), float(NumTethers));
			N.Add(TEXT("untethered_dynamic"), float(NumUntetheredDynamic));
			N.Add(TEXT("bad_anchor"), float(NumBadAnchor));
			N.Add(TEXT("max_tether_cm"), MaxTetherCm);
			N.Add(TEXT("maxdistance_low"), Range.bFound ? Range.LowCm : -1.0f);
			N.Add(TEXT("maxdistance_high"), Range.bFound ? Range.HighCm : -1.0f);
			N.Add(TEXT("maxdistance_hem_cm"), MaxDistanceAtHemCm);
			Pass(R, StagePrefix + TEXT(".constraints"), N,
			     FString::Printf(TEXT("MaxDistance enabled=%d TetherStiffness enabled=%d "
			                          "map='%s'"),
			                     bMaxDEnabled ? 1 : 0, bTetherEnabled ? 1 : 0,
			                     MDKey != INDEX_NONE
			                         ? *ConstProps.GetStringValue(MDKey) : TEXT("<absent>")));
		}

		if (!bMaxDEnabled)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': the 'MaxDistance' solver property is absent or disabled. "
				     "FPBDSphericalConstraint::IsEnabled then returns false and the max-distance "
				     "clamp is never created -- the cloth is free to stretch without limit."),
				*StagePrefix));
		}
		if (!bTetherEnabled)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': the 'TetherStiffness' solver property is absent or disabled. "
				     "FPBDLongRangeConstraints::IsEnabled then returns false and every tether "
				     "below is inert."),
				*StagePrefix));
		}
		if (!bScaleEnabled)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': the 'TetherScale' solver property is absent or disabled. "
				     "FPBDLongRangeConstraints::IsScaleEnabled then returns false, so every "
				     "tether length is ignored and the attachment only re-projects."),
				*StagePrefix));
		}
		if (NumTethers <= 0)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': ZERO tethers for %d dynamic vertices."),
				*StagePrefix, NumDynamic));
		}
		if (NumUntetheredDynamic > 0)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': %d of %d dynamic vertices have no tether. A dynamic vertex "
				     "with no long-range attachment is held only by its edge springs."),
				*StagePrefix, NumUntetheredDynamic, NumDynamic));
		}
		if (NumBadAnchor > 0)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': %d tethers anchor on a vertex whose RESOLVED MaxDistance is "
				     ">= 0.1 cm (range [%.2f, %.2f] cm), i.e. on a DYNAMIC vertex. The "
				     "attachment then follows the thing it is meant to hold and constrains "
				     "nothing."), *StagePrefix, NumBadAnchor, Range.LowCm, Range.HighCm));
		}
		if (MaxDistanceAtHemCm > 0.0f &&
		    FMath::Abs(MaxDistanceAtHemCm - HemMaxDistanceCm) > 1.0f)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': the MaxDistance weight map resolves to %.1f cm against "
				     "range [%.2f, %.2f] cm, but the authored hem distance is %.1f cm. The "
				     "property range and the map have drifted apart."), *StagePrefix,
				MaxDistanceAtHemCm, Range.LowCm, Range.HighCm, HemMaxDistanceCm));
		}
		return R.Failures.Len() == FailuresBefore;
	}

	// ---- Canonical Chaos Cloth solver constraints ------------------------------------------
	// THE DEFECT THIS CLOSES (found 2026-11-07, on a rendered frame, not in a test).
	//
	// The first authoring pass wrote a MaxDistance WEIGHT MAP and nothing that reads it. Two
	// solver PROPERTIES were never authored, and each one is a hard "the constraint does not
	// exist" switch, so both failures were silent in the only way that matters: a clean build,
	// a green suite, and a cloak that stretches from a 144 cm sheet into 6 m sails.
	//
	//   MaxDistance     FPBDSphericalConstraint::IsEnabled == IsMaxDistanceEnabled(...)
	//                   (PBDSphericalConstraint.h:56-59 + CollectionPropertyFacade.h:881).
	//                   Property absent => CreateMaxDistanceConstraints() creates NOTHING
	//                   (ChaosClothConstraints.cpp:989-1016, whose only branch is that
	//                   IsEnabled call). Its documented job is "the maximum distance a
	//                   simulated particle can reach from its animated skinned cloth mesh
	//                   position" (SimulationMaxDistanceConfigNode.h:20-25) -- the clamp that
	//                   stops a sheet becoming a sail.
	//   TetherStiffness FPBDLongRangeConstraints::IsEnabled == IsTetherStiffnessEnabled(...)
	//                   (PBDLongRangeConstraints.h:24-27). Property absent => the long-range
	//                   constraint is never constructed (ChaosClothConstraints.cpp:955-987),
	//                   so every authored tether is INERT -- and FClothTetherData is only
	//                   ever consulted through it.
	//
	// AND THE TETHERS WERE AUTHORED AGAINST THE WRONG MASK. The engine's generator sorts
	// KINEMATIC nodes by the RESOLVED MaxDistance (Low + weight*(High-Low)) being under 0.1 cm
	// (ClothGeometryTools.cpp:1829-1836, threshold at ClothTetherData.h:32) and then tethers
	// EVERY dynamic node to its nearest kinematic one. The old code
	// self-tethered only the PinWeights>0 collar to ITSELF, with a length derived from
	// MaxDistance. A vertex tethered to itself with length 0 is a vertex that never moves, and
	// the ~90% of the sheet below the collar got no tether at all.
	//
	// Values are Epic's own, read from the dataflow nodes that author the same properties in
	// the Cloth Asset editor -- not chosen here:
	//   SimulationMaxDistanceConfigNode.h:25   { true, 0.f, 100.f, "MaxDistance" }
	//   SimulationLongRangeAttachmentConfigNode.h  TetherStiffness { true, 1.f, 1.f },
	//                                               TetherScale { true, 1.f, 1.f },
	//                                               bUseGeodesicTethers = true
	// High=100 is the RANGE, not the distance: the value is Low + (High-Low)*weight, and this
	// sheet's weight map is 0 at the collar and 0.6 at the hem, i.e. exactly the authored
	// HemMaxDistanceCm = 60 cm. That identity is asserted below rather than assumed.
	/**
	 * Write the SOLVER group (gravity, air damping, time step, sub-steps) and PROVE it landed.
	 *
	 * ⛔ THE DEFECT THIS EXISTS FOR, measured 2026-11-14 rather than reasoned: the author wrote these
	 * four values at [3] -- before the collection had a Solvers element -- and every one of them was
	 * lost. The read-back from the saved asset, through the engine's own typed getters, was
	 *
	 *     dt = 0.03300   substeps = 1        <-- FDefaultSolver, CollectionClothFacade.h:27-32
	 *     gravity_z = -980.7, air = 0.0350   <-- also FDefaultSolver, which is WHY the loss was invisible
	 *
	 * because three of the four authored values ARE the engine defaults. `SetSolverTimeStep`
	 * (CollectionClothFacade.cpp:1061-1074) writes `(*GetSolverTimeStep())[0]` with NO
	 * HasSolverElement() guard, so on the zero-element group that exists at that moment the write
	 * goes nowhere; the element materialises later, during the collection's own initialisation, with
	 * attribute defaults. And the CONST getters fall back to FDefaultSolver when the element is
	 * absent (:227-240), so "the asset says 0.033" and "the asset says nothing" read identically.
	 *
	 * The result is a cloak integrating at 33 ms with ONE substep while its fabric is stiff
	 * (stretch 100, bending 100). That is the classic PBD under-resolution failure: the sheet does
	 * not run away to infinity, it writhes and throws metre-scale spikes and comes back -- exactly
	 * what the w213 time series shows, and exactly what no amount of constraint tuning can fix.
	 *
	 * Two consequences, both deliberate:
	 *   * it is written LATE, when the Solvers element is guaranteed to exist;
	 *   * it VERIFIES BY READ-BACK and fails the caller on a mismatch, because the getters' fallback
	 *     to the engine default is a measurement that cannot tell a write from a silence.
	 */
	static bool ApplySolverConfiguration(
		const TSharedRef<FManagedArrayCollection>& Coll,
		FGNClothAuthorResult& R,
		const FString& StagePrefix)
	{
		using namespace UE::Chaos::ClothAsset;
		using namespace ::Chaos::Softs;

		// ---- [a] the LEGACY Solvers group -------------------------------------------------
		// Written because it is the authored record the dataflow nodes convert FROM if a graph
		// is ever added, and because the shipped asset's byte scan carries these keys. It is
		// NOT what the runtime reads: the simulation copies only the PROPERTY group
		// (ClothComponent.cpp:27-45), so a read-back of this group certifies a dead write
		// (w99 review RV01-01). Kept for parity, gated on below only as legacy bookkeeping.
		{
			FCollectionClothFacade Cloth(Coll);
			if (!Cloth.HasSolverElement())
			{
				Fail(R, FString::Printf(
					TEXT("stage '%s.solver': the collection has no Solvers element "
					     "(GetNumElements(Solvers) != 1), so SetSolver* would write "
					     "(*Array)[0] on a ZERO-element array -- an unchecked write that goes "
					     "nowhere and leaves FDefaultSolver in charge. Refusing to report a "
					     "configuration that cannot land."), *StagePrefix));
				return false;
			}
			Cloth.SetSolverGravity(SolverGravity);
			Cloth.SetSolverAirDamping(SolverAirDamping);
			Cloth.SetSolverTimeStep(SolverTimeStep);
			Cloth.SetSolverSubSteps(SolverSubSteps);
		}

		// ---- [b] the runtime-facing Property keys -----------------------------------------
		// These are Chaos's own runtime key names, read from the Property group by
		// FChaosClothSimulationProperties (ClothComponent.cpp:27-45):
		//   NumSubsteps        int32      ChaosClothingSimulationSolver.h:519
		//   UseGravityOverride bool       ChaosClothingSimulationCloth.h:180
		//   GravityOverride    FVector3f  ...:181
		//   GravityScale       float      ...:182
		//   DampingCoefficient float      ...:197
		// THERE IS NO RUNTIME `TimeStep` KEY: the solver integrates on the frame DeltaTime and
		// optionally `DynamicSubstepDeltaTime` (...Solver.h:520). The authored TimeStep is
		// therefore legacy bookkeeping and is reported, never gated.
		{
			FCollectionPropertyMutableFacade Props(Coll);
			Props.DefineSchema();  // idempotent

			// AddProperty() ALWAYS appends (CollectionPropertyFacade.cpp:308-323); look the key
			// up first or a second call leaves two entries and the reader binds the first.
			auto SetOrAdd = [&Props](const FName& Key, const auto& Value) -> int32
			{
				const int32 Existing = Props.GetKeyNameIndex(Key);
				if (Existing != INDEX_NONE)
				{
					Props.SetValue(Key, Value);
					Props.SetEnabled(Existing, true);
					return Existing;
				}
				return Props.AddValue(Key, Value, ECollectionPropertyFlags::Enabled);
			};

			SetOrAdd(FName(TEXT("NumSubsteps")), SolverSubSteps);
			SetOrAdd(FName(TEXT("UseGravityOverride")), true);
			SetOrAdd(FName(TEXT("GravityOverride")), SolverGravity);
			SetOrAdd(FName(TEXT("GravityScale")), 1.0f);
			SetOrAdd(FName(TEXT("DampingCoefficient")), SolverAirDamping);
		}

		// ---- [c] verify on the group the runtime reads ------------------------------------
		const FCollectionPropertyConstFacade PropsAfter(Coll);
		const int32 GotNumSubsteps =
			PropsAfter.GetValue<int32>(FName(TEXT("NumSubsteps")), -1);
		const bool bGotUseOverride =
			PropsAfter.GetValue<bool>(FName(TEXT("UseGravityOverride")), false);
		const FVector3f GotGravityOverride = PropsAfter.GetValue<FVector3f>(
			FName(TEXT("GravityOverride")), FVector3f(0.0f, 0.0f, 0.0f));
		const float GotGravityScale =
			PropsAfter.GetValue<float>(FName(TEXT("GravityScale")), -1.0f);
		const float GotDamping =
			PropsAfter.GetValue<float>(FName(TEXT("DampingCoefficient")), -1.0f);

		const bool bSubStepsOk = (GotNumSubsteps == SolverSubSteps);
		// ALL THREE COMPONENTS, not just Z: a wrong X/Y is as wrong as a wrong Z, and the old
		// check could not see it (w99 review RV01-12).
		const bool bGravityOk =
			bGotUseOverride &&
			FMath::IsNearlyEqual(GotGravityOverride.X, SolverGravity.X, 0.01f) &&
			FMath::IsNearlyEqual(GotGravityOverride.Y, SolverGravity.Y, 0.01f) &&
			FMath::IsNearlyEqual(GotGravityOverride.Z, SolverGravity.Z, 0.01f) &&
			FMath::IsNearlyEqual(GotGravityScale, 1.0f, 1.0e-6f);
		const bool bDampingOk = FMath::IsNearlyEqual(GotDamping, SolverAirDamping, 1.0e-6f);

		// Legacy group, reported for continuity and never gated on (see [a]).
		const FCollectionClothConstFacade LegacyAfter(Coll);
		const FVector3f GotLegacyGravity = LegacyAfter.GetSolverGravity();
		const float GotLegacyAir = LegacyAfter.GetSolverAirDamping();
		const float GotLegacyTimeStep = LegacyAfter.GetSolverTimeStep();
		const int32 GotLegacySubSteps = LegacyAfter.GetSolverSubSteps();

		TMap<FString, float> N;
		N.Add(TEXT("num_substeps"), float(GotNumSubsteps));
		N.Add(TEXT("use_gravity_override"), bGotUseOverride ? 1.0f : 0.0f);
		N.Add(TEXT("gravity_override_x"), GotGravityOverride.X);
		N.Add(TEXT("gravity_override_y"), GotGravityOverride.Y);
		N.Add(TEXT("gravity_override_z"), GotGravityOverride.Z);
		N.Add(TEXT("gravity_scale"), GotGravityScale);
		N.Add(TEXT("damping_coefficient"), GotDamping);
		// The two element counts that decide whether a LATER copy of this collection keeps the
		// group: `Initialize` gates on `Other.IsValid(Solvers)`, and that includes
		// `GetNumElements(Lods) == 1` (CollectionClothFacade.cpp:23-26, :748). Reporting them
		// here is what turns "Build dropped it" from a guess into a measurement.
		N.Add(TEXT("solver_elements"), float(Coll->NumElements(ClothCollectionGroup::Solvers)));
		N.Add(TEXT("lods_elements"), float(Coll->NumElements(ClothCollectionGroup::Lods)));
		N.Add(TEXT("expected_sub_steps"), float(SolverSubSteps));
		N.Add(TEXT("expected_gravity_z"), SolverGravity.Z);
		// Renamed from the old `time_step`/`air_damping` keys: those numbers came from the
		// group only the editor reads, and the receipt is now explicit about which is which.
		N.Add(TEXT("legacy_solver_time_step"), GotLegacyTimeStep);
		N.Add(TEXT("legacy_solver_air_damping"), GotLegacyAir);
		N.Add(TEXT("legacy_solver_sub_steps"), float(GotLegacySubSteps));
		N.Add(TEXT("legacy_solver_gravity_z"), GotLegacyGravity.Z);
		N.Add(TEXT("verified"), (bGravityOk && bDampingOk && bSubStepsOk) ? 1.0f : 0.0f);
		Pass(R, StagePrefix + TEXT(".solver"), N, FString::Printf(
			TEXT("Property group read back substeps=%d gravity=(%.1f,%.1f,%.1f)x%.3f "
			     "damping=%.4f (the legacy Solvers group, which the runtime does NOT read, "
			     "carries dt=%.5f; there is no runtime TimeStep key)"),
			GotNumSubsteps, GotGravityOverride.X, GotGravityOverride.Y,
			GotGravityOverride.Z, GotGravityScale, GotDamping, GotLegacyTimeStep));

		if (!bSubStepsOk)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s.solver': the runtime 'NumSubsteps' key reads back as %d, "
				     "authored %d. This is the difference between a PBD solve that holds and "
				     "one that throws spikes, and it is the PROPERTY group that is read."),
				*StagePrefix, GotNumSubsteps, SolverSubSteps));
		}
		if (!bGravityOk)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s.solver': the runtime gravity keys read back as "
				     "UseGravityOverride=%d GravityOverride=(%.3f,%.3f,%.3f) GravityScale=%.4f, "
				     "authored 1 / (%.3f,%.3f,%.3f) / 1.0."), *StagePrefix,
				bGotUseOverride ? 1 : 0, GotGravityOverride.X, GotGravityOverride.Y,
				GotGravityOverride.Z, GotGravityScale, SolverGravity.X, SolverGravity.Y,
				SolverGravity.Z));
		}
		if (!bDampingOk)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s.solver': the runtime 'DampingCoefficient' key reads back as "
				     "%.4f, authored %.4f."), *StagePrefix, GotDamping, SolverAirDamping));
		}
		return bGravityOk && bDampingOk && bSubStepsOk;
	}

	static bool ApplySimulationConstraints(
		const TSharedRef<FManagedArrayCollection>& Coll,
		FGNClothAuthorResult& R,
		const FString& StagePrefix,
		const float HemMaxDistanceCm,
		// The distance budget is the ONE number that decides whether the sheet hangs where the
		// animation put it or falls away from the body: `ClothEngineTools.cpp:198-211` resolves
		// the property to `Low + weight * (High - Low)` and `ClothGeometryTools.cpp:1829-1832`
		// pins every vertex whose resolved distance is below 0.1 cm.
		//
		// THE RANGE BELONGS TO THE ASSET. A negative value means "keep the range already on the
		// collection" and is the default: the old defaults 0/100 re-applied that range on every
		// call, so a retuned asset (e.g. 0..12) was silently reset and each authored weight came
		// to mean a distance 100x away from what it was tuned against (w99 review RV01-05).
		// Only an explicit, non-negative pair rewrites an existing range.
		const float MaxDistanceLowCm = -1.0f,
		const float MaxDistanceHighCm = -1.0f)
	{
		using namespace UE::Chaos::ClothAsset;
		using namespace ::Chaos::Softs;

		// ---- [a] the properties -----------------------------------------------------------
		const FGNMaxDistanceRange ExistingRange = ReadMaxDistanceRangeCm(Coll);
		const bool bOverrideRange = MaxDistanceLowCm >= 0.0f && MaxDistanceHighCm >= 0.0f;
		const float LowCm = bOverrideRange ? MaxDistanceLowCm
		                  : (ExistingRange.bFound ? ExistingRange.LowCm : 0.0f);
		const float HighCm = bOverrideRange ? MaxDistanceHighCm
		                   : (ExistingRange.bFound ? ExistingRange.HighCm : 100.0f);

		{
			FCollectionPropertyMutableFacade Props(Coll);
			Props.DefineSchema();  // idempotent: AddAttribute returns the existing array

			// AddProperty() ALWAYS appends an element (CollectionPropertyFacade.cpp:308-323),
			// it does not look the key up. So a second call would leave two "MaxDistance"
			// entries and the reader would bind whichever the map found first. Look first.
			auto EnsureWeighted = [&Props](const FName& Key, const float Low, const float High,
			                               const ECollectionPropertyFlags Flags,
			                               const bool bRewriteExisting) -> int32
			{
				const int32 Existing = Props.GetKeyNameIndex(Key);
				if (Existing != INDEX_NONE)
				{
					// An existing RANGE is rewritten only on an explicit override; a range this
					// call has no opinion about is left exactly as it was authored.
					if (bRewriteExisting)
					{
						Props.SetWeightedValue(Existing, Low, High);
					}
					Props.SetEnabled(Existing, true);
					return Existing;
				}
				return Props.AddWeightedValue(Key, Low, High, Flags);
			};

			const ECollectionPropertyFlags IntrinsicFlags =
				ECollectionPropertyFlags::Enabled | ECollectionPropertyFlags::Intrinsic;

			// Intrinsic, like the dataflow node: changing it changes which vertices are
			// kinematic, which the simulation model has to be rebuilt to see.
			const int32 MaxDKey = EnsureWeighted(
				TEXT("MaxDistance"), LowCm, HighCm, IntrinsicFlags, bOverrideRange);
			// The property's STRING value is the weight map name
			// (ChaosClothingSimulationConfig.cpp:241 does the same for the legacy path).
			Props.SetStringValue(MaxDKey, WeightMapMaxDistance.ToString());
			// TetherStiffness/TetherScale are not ranges (Low == High == 1), so rewriting them
			// is a no-op by construction and cannot drift.
			EnsureWeighted(TEXT("TetherStiffness"), 1.0f, 1.0f,
			               ECollectionPropertyFlags::Enabled, /*bRewriteExisting=*/true);
			EnsureWeighted(TEXT("TetherScale"), 1.0f, 1.0f,
			               ECollectionPropertyFlags::Enabled, /*bRewriteExisting=*/true);
		}

		// ---- [b] read the collection back and generate the tethers ------------------------
		// The facade is built AFTER the property writes on purpose: AddProperty grows the
		// Property group and can reallocate, and a cached weight-map view would then point at
		// freed memory -- which reads as plausible numbers rather than as a crash.
		FCollectionClothFacade Cloth(Coll);
		const int32 Need = Cloth.GetNumSimVertices3D();
		if (Need <= 0)
		{
			Empty(R, StagePrefix + TEXT(".verts"), TEXT("collection has zero sim vertices"));
			return false;
		}
		if (!Cloth.HasWeightMap(WeightMapMaxDistance))
		{
			Empty(R, StagePrefix + TEXT(".maxdistance_map"),
			      FString::Printf(TEXT("weight map '%s' is missing. The MaxDistance property "
			                          "would then resolve to no map and every particle would "
			                          "read the Low value."),
			                      *WeightMapMaxDistance.ToString()));
			return false;
		}
		const TArrayView<float> MaxD = Cloth.GetWeightMap(WeightMapMaxDistance);
		if (MaxD.Num() != Need)
		{
			Empty(R, StagePrefix + TEXT(".maxdistance_map"),
			      FString::Printf(TEXT("weight map '%s' has %d entries, expected %d"),
			                      *WeightMapMaxDistance.ToString(), MaxD.Num(), Need));
			return false;
		}

		TArray<uint32> SimIndices;
		SimIndices.Reserve(Cloth.GetNumSimFaces() * 3);
		for (const FIntVector3& Face : Cloth.GetSimIndices3D())
		{
			if (Face[0] != INDEX_NONE && Face[1] != INDEX_NONE && Face[2] != INDEX_NONE &&
			    Face[0] != Face[1] && Face[0] != Face[2] && Face[1] != Face[2])
			{
				SimIndices.Add(uint32(Face[0]));
				SimIndices.Add(uint32(Face[1]));
				SimIndices.Add(uint32(Face[2]));
			}
		}
		if (SimIndices.IsEmpty())
		{
			Empty(R, StagePrefix + TEXT(".faces"), TEXT("no non-degenerate sim faces"));
			return false;
		}

		// THE MASK IS THE RESOLVED KINEMATIC SET, NOT THE RAW WEIGHTS. The float overload compares
		// each entry directly against 0.1 cm (ClothTetherData.cpp:73-84), which is the same test
		// as "resolved < 0.1 cm" only for a (0..1) property range. Mirroring the engine's own
		// branch (ClothEngineTools.cpp:100-108), resolve through the range this collection now
		// carries and hand GenerateTethers the TSet overload.
		const FGNMaxDistanceRange Range = ReadMaxDistanceRangeCm(Coll);
		TSet<int32> KinematicVertices;
		KinematicVertices.Reserve(Need);
		for (int32 i = 0; i < Need; ++i)
		{
			if (Range.ResolveCm(MaxD[i]) < FClothTetherData::KinematicDistanceThreshold)
			{
				KinematicVertices.Add(i);
			}
		}
		if (KinematicVertices.IsEmpty())
		{
			Empty(R, StagePrefix + TEXT(".kinematic"),
			      FString::Printf(TEXT("no kinematic vertices: every weight in '%s' resolves to "
			                          ">= %.2f cm against range [%.2f, %.2f] cm, so every tether "
			                          "would anchor on a moving vertex."),
			                      *WeightMapMaxDistance.ToString(),
			                      FClothTetherData::KinematicDistanceThreshold,
			                      Range.LowCm, Range.HighCm));
			return false;
		}

		FClothTetherData TetherData;
		TetherData.GenerateTethers(Cloth.GetSimPosition3D(),
		                           TConstArrayView<uint32>(SimIndices),
		                           KinematicVertices,
		                           /*bUseGeodesicDistance=*/true);

		TArrayView<TArray<int32>> TetherIdx = Cloth.GetTetherKinematicIndex();
		TArrayView<TArray<float>> TetherLen = Cloth.GetTetherReferenceLength();
		if (TetherIdx.Num() < Need || TetherLen.Num() < Need)
		{
			Empty(R, StagePrefix + TEXT(".tethers"),
			      FString::Printf(TEXT("tether arrays are %d/%d, need at least %d"),
			                      TetherIdx.Num(), TetherLen.Num(), Need));
			return false;
		}
		for (int32 i = 0; i < Need; ++i)
		{
			TetherIdx[i].Reset();
			TetherLen[i].Reset();
		}

		int32 NumTethers = 0;
		for (const TArray<TTuple<int32, int32, float>>& Batch : TetherData.Tethers)
		{
			for (const TTuple<int32, int32, float>& T : Batch)
			{
				// ClothEngineTools.cpp:44-56 spells the order out: "Tuple is Kinematic,
				// Dynamic, RefLength". Reading it the other way round writes every tether
				// onto the wrong vertex and still produces a full, plausible array.
				const int32 Kin = T.Get<0>();
				const int32 Dyn = T.Get<1>();
				if (!TetherIdx.IsValidIndex(Dyn) || !TetherIdx.IsValidIndex(Kin) || Dyn == Kin)
				{
					continue;
				}
				TetherIdx[Dyn].Add(Kin);
				TetherLen[Dyn].Add(T.Get<2>());
				++NumTethers;
			}
		}

		// ---- [c] verify on the data the solver will read ---------------------------------
		// The same function the repair path runs AFTER Build, so "I wrote it" and "the
		// asset carries it" can never be two different claims.
		return VerifySimulationConstraints(Coll, R, StagePrefix, HemMaxDistanceCm);
	}

	/** The CONST GetClothCollections() overload, ClothAsset.h:90-96.
	 *
	 *  The non-const overload at ClothAsset.h:83-87 is `UE_DEPRECATED(5.7, ...)` and every
	 *  call in this file used to bind to it, because `Asset` is a non-const pointer -- so
	 *  MSVC C4996 fired three times for no reason. That is a warning, not an error, and the
	 *  project has no warnings-as-errors, so it would have built. Spelling the receiver const
	 *  is the one-line fix; the alternative, deferring the pointer with auto&, would leak a
	 *  deprecated overload into three more call sites instead of removing one.
	 *
	 *  The const overload also does one more thing the deprecated one does not: it takes the
	 *  async-property read lock (ClothAsset.h:92, ClothCollectionAsyncProxy), so a read on a
	 *  cloth asset that is still loading blocks instead of reading a half-populated array. */
	static const TArray<TSharedRef<const FManagedArrayCollection>>& ConstColls(
		const UChaosClothAsset* Asset)
	{
		return Asset->GetClothCollections();
	}

	/**
	 * Write the solver configuration into the ASSET'S OWN collections, rebuild the simulation
	 * model from them, and verify the values by read-back ON THE PROPERTY GROUP -- the one the
	 * runtime reads (ClothComponent.cpp:27-45). The legacy Solvers group is still written (see
	 * ApplySolverConfiguration), but it is not what the gate below checks, because a read-back of
	 * that group certifies a write nothing simulates from (w99 review RV01-01).
	 *
	 * ⛔ WHY "WRITE INTO THE INPUT COLLECTION AND LET Build COPY IT" DOES NOT WORK -- measured
	 * 2026-11-14, and this is the second half of the same defect. The write demonstrably landed
	 * (`[dt=0.01667 sub=4]` read back off the collection that was handed to Build), and the asset
	 * read `[dt=0.03300 sub=1]` immediately afterwards. `UChaosClothAsset::Build(InClothCollections,
	 * ...)` (ClothAsset.cpp:453-482) does not pass the input through: it allocates a NEW collection
	 * per LOD, calls `DefineSchema()` on it with NO optional schemas (:458), and then
	 * `ClothFacade.Initialize(InClothFacade)` (:482). `Initialize` copies the Solvers group only
	 * when `Other.IsValid(EClothCollectionExtendedSchemas::Solvers) && Other.HasSolverElement()`
	 * (CollectionClothFacade.cpp:748); when that gate is false, `Reset()` (:724-741) has already
	 * left the new collection with no group at all, `Append` (:759) has no Solvers section, and the
	 * four const getters answer with `FDefaultSolver` (:226-243) -- which reads exactly like a
	 * configured asset at dt=0.033 / 1 sub-step.
	 *
	 * So the order is inverted on purpose: the collections are patched IN PLACE, and `Build(nullptr)`
	 * (ClothAsset.h:118, deprecated in 5.6 but the only public way to re-run it against the asset's
	 * own data) rebuilds `ClothSimulationModel` from `GetClothCollections()` (:647). Without that
	 * call the saved collections would be right and the model that actually simulates would be
	 * stale -- a green read-back on an asset that still explodes.
	 */
	static bool ApplySolverToAsset(
		UChaosClothAsset* Asset,
		FGNClothAuthorResult& R,
		const FString& StagePrefix,
		const bool bRebuildSimulationModel)
	{
		const TArray<TSharedRef<const FManagedArrayCollection>>& Colls = ConstColls(Asset);
		if (Colls.IsEmpty())
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': the asset holds no collections to configure."), *StagePrefix));
			return false;
		}

		bool bAllWrote = true;
		for (int32 LodIndex = 0; LodIndex < Colls.Num(); ++LodIndex)
		{
			// Same object the asset owns, reached through a mutable ref: no array structure is
			// changed, so SetClothCollections is not needed and its copy must not be paid for.
			TSharedRef<FManagedArrayCollection> Mutable =
				ConstCastSharedRef<FManagedArrayCollection>(Colls[LodIndex]);
			bAllWrote &= ApplySolverConfiguration(
				Mutable, R, FString::Printf(TEXT("%s.lod%d"), *StagePrefix, LodIndex));
		}
		if (!bAllWrote)
		{
			return false;
		}

		if (bRebuildSimulationModel)
		{
			PRAGMA_DISABLE_DEPRECATION_WARNINGS
			Asset->Build(nullptr);
			PRAGMA_ENABLE_DEPRECATION_WARNINGS
		}

		// The gate is the ASSET, not the ref we just wrote through -- if any future engine change
		// re-copies the collections behind us, this is the line that notices. It reads the
		// PROPERTY group, because that is what the solver config is built from
		// (ClothComponent.cpp:27-45); the legacy Solvers group survives Build and reads back
		// fine even though nothing consumes it (w99 review RV01-01).
		int32 Good = 0;
		FString Row;
		for (const TSharedRef<const FManagedArrayCollection>& Lod : ConstColls(Asset))
		{
			const ::Chaos::Softs::FCollectionPropertyConstFacade P(Lod);
			const int32 SubSteps = P.GetValue<int32>(FName(TEXT("NumSubsteps")), -1);
			const bool bOk = (SubSteps == SolverSubSteps);
			Good += bOk ? 1 : 0;
			Row += FString::Printf(TEXT("[num_substeps=%d %s] "), SubSteps,
			                       bOk ? TEXT("OK") : TEXT("STALE"));
		}
		const int32 NumAfter = ConstColls(Asset).Num();
		{
			TMap<FString, float> N;
			N.Add(TEXT("sim_models"), float(Asset->GetNumClothSimulationModels()));
			N.Add(TEXT("lods"), float(NumAfter));
			N.Add(TEXT("lods_ok"), float(Good));
			Pass(R, StagePrefix + TEXT(".readback"), N, Row);
		}
		if (Good != NumAfter)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': %d of %d collection(s) hold the solver configuration after the "
				     "rebuild. Refusing to continue."), *StagePrefix, NumAfter - Good, NumAfter));
			return false;
		}
		if (bRebuildSimulationModel && Asset->GetNumClothSimulationModels() == 0)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': GetNumClothSimulationModels() == 0 after the rebuild, so the "
				     "configured collections never reached a model that simulates."), *StagePrefix));
			return false;
		}
		return true;
	}

	/**
	 * Retune the cloth's MaxDistance budget IN PLACE, then rebuild the simulation model.
	 *
	 * WHAT THE NUMBER MEANS, measured against this engine build rather than assumed:
	 *   * `ClothEngineTools.cpp:198-211` resolves the property into a per-vertex maximum distance
	 *     of `Low + weight * (High - Low)`, so the weight map decides which vertices may travel;
	 *   * `ClothGeometryTools.cpp:1829-1836` then pins as KINEMATIC every vertex whose resolved
	 *     distance is under `KinematicDistanceThreshold = 0.1` cm (`ClothTetherData.h:32`);
	 *   * `FClothTetherData::GenerateTethers` takes the weight map only as a MASK for that same
	 *     cutoff (`ClothTetherData.cpp:73-84`) and derives tether LENGTHS geodesically from the
	 *     reference pose. So retuning the budget does NOT invalidate the authored tethers, and
	 *     this function deliberately does not touch them.
	 *
	 * WHY THE AUTHORED VALUE IS A DEFECT AND NOT A TASTE. Low 0 / High 100 cm let a hem vertex
	 * sit a metre from its animated position. Measured (w217/w218/w220/w222): the simulated sheet
	 * starts 45 cm BELOW the character's feet and spans 144 cm in Y against a 47 cm rest box.
	 * Section 2 of the skeletal mesh is bound to that sheet, and 9 301 of its 16 704 vertices are
	 * `0xffff` (skinned, `SkeletalMeshTypes.h:107-110`) while 7 403 follow the sheet -- so the
	 * seam between those two groups is stretched into the metre-scale plates in
	 * `Saved/shots/w222_s4_front_front.png`. A budget small enough to keep the sheet on the body
	 * closes that seam WITHOUT removing the simulation, which is the point of the fix.
	 */
	static bool ApplyMaxDistanceToAsset(
		UChaosClothAsset* Asset,
		FGNClothAuthorResult& R,
		const FString& StagePrefix,
		const float LowCm,
		const float HighCm,
		const bool bRebuildSimulationModel)
	{
		using namespace UE::Chaos::ClothAsset;
		using namespace ::Chaos::Softs;

		const FName KeyName(TEXT("MaxDistance"));
		const TArray<TSharedRef<const FManagedArrayCollection>>& Colls = ConstColls(Asset);
		if (Colls.IsEmpty())
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': the asset holds no collections to retune."), *StagePrefix));
			return false;
		}

		for (int32 LodIndex = 0; LodIndex < Colls.Num(); ++LodIndex)
		{
			TSharedRef<FManagedArrayCollection> Mutable =
				ConstCastSharedRef<FManagedArrayCollection>(Colls[LodIndex]);
			FCollectionPropertyMutableFacade Props(Mutable);
			Props.DefineSchema();  // idempotent

			const int32 Key = Props.GetKeyNameIndex(KeyName);
			if (Key == INDEX_NONE)
			{
				// AddProperty/AddWeightedValue ALWAYS appends (CollectionPropertyFacade.cpp:308-323).
				// Creating the key here would leave the asset with a second "MaxDistance" entry
				// while the reader binds whichever the name map found first -- a write that reads
				// back fine and configures nothing.
				Fail(R, FString::Printf(
					TEXT("stage '%s.lod%d': the collection has no 'MaxDistance' property to "
					     "retune. Refusing to add one, because a second key would be bound by "
					     "name and the first one would still win."), *StagePrefix, LodIndex));
				return false;
			}

			// The STRING value names the weight map. Leaving it alone is what preserves the
			// per-vertex ramp; only the Low/High range moves.
			const FString MapName = Props.GetStringValue(Key);
			Props.SetWeightedValue(Key, LowCm, HighCm);
			Props.SetEnabled(Key, true);
			{
				TMap<FString, float> N;
				N.Add(TEXT("lod"), float(LodIndex));
				N.Add(TEXT("low_cm"), LowCm);
				N.Add(TEXT("high_cm"), HighCm);
				Pass(R, FString::Printf(TEXT("%s.lod%d.write"), *StagePrefix, LodIndex), N,
				     FString::Printf(TEXT("MaxDistance %.2f..%.2f cm via weight map '%s'"),
				                     LowCm, HighCm, *MapName));
			}
		}

		if (bRebuildSimulationModel)
		{
			// The property is Intrinsic, and the kinematic set is decided at MODEL BUILD time
			// (ClothGeometryTools.cpp:1803). Without this the collections would be right and the
			// model that simulates would still carry the old budget.
			PRAGMA_DISABLE_DEPRECATION_WARNINGS
			Asset->Build(nullptr);
			PRAGMA_ENABLE_DEPRECATION_WARNINGS
		}

		// Gate on the ASSET's own collections, not on the refs written above.
		int32 Good = 0;
		FString Row;
		for (const TSharedRef<const FManagedArrayCollection>& Lod : ConstColls(Asset))
		{
			const FCollectionPropertyConstFacade P(Lod);
			const int32 Key = P.GetKeyNameIndex(KeyName);
			const bool bOk = Key != INDEX_NONE &&
				FMath::IsNearlyEqual(P.GetLowValue<float>(Key), LowCm, 1.0e-3f) &&
				FMath::IsNearlyEqual(P.GetHighValue<float>(Key), HighCm, 1.0e-3f);
			Good += bOk ? 1 : 0;
			Row += FString::Printf(TEXT("[%.2f..%.2f %s] "),
			                       Key != INDEX_NONE ? P.GetLowValue<float>(Key) : -1.0f,
			                       Key != INDEX_NONE ? P.GetHighValue<float>(Key) : -1.0f,
			                       bOk ? TEXT("OK") : TEXT("STALE"));
		}
		const int32 NumAfter = ConstColls(Asset).Num();
		{
			TMap<FString, float> N;
			N.Add(TEXT("sim_models"), float(Asset->GetNumClothSimulationModels()));
			N.Add(TEXT("lods"), float(NumAfter));
			N.Add(TEXT("lods_ok"), float(Good));
			Pass(R, StagePrefix + TEXT(".readback"), N, Row);
		}
		if (Good != NumAfter)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': %d of %d collection(s) hold the retuned budget after the "
				     "rebuild. Refusing to continue."), *StagePrefix, NumAfter - Good, NumAfter));
			return false;
		}
		if (bRebuildSimulationModel && Asset->GetNumClothSimulationModels() == 0)
		{
			Fail(R, FString::Printf(
				TEXT("stage '%s': GetNumClothSimulationModels() == 0 after the rebuild, so the "
				     "retuned budget never reached a model that simulates."), *StagePrefix));
			return false;
		}
		return true;
	}

	// ---- D4: influence budget and the audit ------------------------------------------------
	// TransferSkinWeightsNode.cpp:60 uses 8. The engine's HARD ceiling is 12 --
	// Engine/Source/Runtime/ClothingSystemRuntimeInterface/Public/ClothVertBoneData.h:24
	//   static const int8 MaxTotalInfluences = 12;
	// and it is a `check`, not an `ensure`, at ClothSimulationModel.cpp:306, so exceeding it
	// is a development-build CRASH. 12 is therefore a floor, not a target, and 8 is the
	// engine's own default.
	static constexpr int32 MaxClothInfluences = 8;
	static constexpr int32 EngineHardMaxInfluences = 12;
	static constexpr float WeightSumTolerance = 1.e-3f;

	/**
	 * The project-side mirror of ClothAsset.cpp:44-67 HasValidSkinweights, PLUS the
	 * degenerate-root case that HasValidSkinweights is happy to accept.
	 *
	 * WHY IT HAS TO EXIST TWICE. HasValidSkinweights is `static` inside
	 * `namespace UE::Chaos::ClothAsset::Private` in ClothAsset.cpp:42-67, so it cannot be
	 * called from here. Its logic is re-derived rather than shared, and the two places it is
	 * mirrored are: the author, immediately after SetClothCollections, and the test, on the
	 * asset loaded back from disk.
	 *
	 * THE EXTRA CLAUSE, and it is the whole point. HasValidSkinweights only asks "is every
	 * index a real bone?". `{0}` with weight `{1.0f}` PASSES it -- bone 0 is a real bone. So
	 * the engine's own predicate cannot distinguish "correctly skinned to the spine" from
	 * "BindMeshToRootBone ran". DegenerateRootVertices counts exactly that signature.
	 */
	struct FGNClothSkinweightAudit
	{
		int32 SimVerts = 0;
		int32 SimEmptyEntries = 0;
		int32 SimDegenerateRoot = 0;
		int32 SimOutOfSkeleton = 0;
		int32 SimBadWeightSum = 0;
		int32 SimOverInfluence = 0;
		int32 SimSkinnedToNonZeroBone = 0;
		/**
		 * ⛔ ADDED 2026-12-06 (w99 review RV01-06). Per-COLLECTION count of sim arrays that do
		 * not agree with GetNumSimVertices3D(). The walk below uses Min3, so a short array's tail
		 * is never visited: every per-vertex counter misses it, and an influence-weighted
		 * SimSkinnedToNonZeroBone could still exceed SimVerts. This counter is what makes the
		 * truncation itself a named defect instead of an invisible tail.
		 */
		int32 SimStrideMismatch = 0;
		int32 RenderVerts = 0;
		int32 RenderFaces = 0;
		int32 RenderPatterns = 0;
		int32 RenderEmptyEntries = 0;
		int32 RenderDegenerateRoot = 0;
		/**
		 * AND over every collection walked: F.HasValidRenderData(). This is a different
		 * predicate from any counter above -- it is the one the renderer and the test both
		 * actually ask. CollectionClothFacade.cpp:37-43 is IsValid() && GetNumRenderPatterns()
		 * && GetNumRenderVertices() && GetNumRenderFaces(), and those last three are ONE fact:
		 * SetNumRenderPatterns (:1391-1406) is the only writer of RenderPatterns and each
		 * pattern owns a (RenderVerticesStart/End, RenderFacesStart/End) pair, so zero patterns
		 * means zero vertices AND zero faces, structurally. Kept as a bool rather than derived
		 * from the counters because a derived value would restate the conclusion and not check
		 * it.
		 */
		bool bAllRenderDataValid = true;
		/**
		 * ⛔ ADDED 2026-10-04 (lane W4-R5). The number of DISTINCT bones the render
		 * group resolves to, and the height band it spans.
		 *
		 * WHY IT IS NOT A COUNTER LIKE THE OTHERS. RenderDegenerateRoot asks a
		 * question about ONE signature -- literally bone 0 at weight 1.0 -- and
		 * therefore cannot see a flat fill that happens to use a different index.
		 * `BindMeshToRootBone` is the engine's version of that flat fill; a stage
		 * ordering mistake that re-copied the SIM bones onto the render mesh after
		 * [7.5] would produce the mirror image (every vertex on one bone, not on
		 * bone 0) and would sail past RenderDegenerateRoot == 0.
		 *
		 * DistinctBones is the structural bound instead, and it holds for a reason
		 * that is about GEOMETRY rather than about this data: stage [7.5] transfers
		 * skin weights by sampling the nearest body TRIANGLE per vertex
		 * (TransferSkinWeightsNode.cpp:760-767, TransferClosestPointOnSurface),
		 * and the sheet spans 3.2 cm to 144.0 cm over a 189 cm figure. The nearest
		 * body surface to a hem vertex flaring to +/-46.8 cm in X is a LEG, and to a
		 * vertex at 144 cm under the collar it is a CLAVICLE. No SearchRadius
		 * changes that -- a radius is a match gate, and both are the only match for
		 * their own heights. So "one bone for the whole garment" is not a value
		 * this transfer can produce at any radius, which is what makes the bound
		 * safe rather than fitted.
		 */
		int32 RenderDistinctBones = 0;
		/** Height band the render group spans, cm. Reported so the reader can see
		 *  the distribution is over a real garment and not a flat patch. */
		float RenderZMin = 0.0f;
		float RenderZMax = 0.0f;
		// Distinct bones the SIM mesh actually touched, in name form, for the receipt.
		// The render mesh's own distribution is reported separately by the [7.4] receipt and by
		// Cloth.RenderMeshIsPopulatedAndSkinned; mixing the two here would make one name list
		// that cannot say which mesh it describes.
		TSet<FString> BonesObserved;
		/**
		 * ? ADDED 2026-11-14 (w226). PER-BONE INFLUENCE HISTOGRAM for the sim mesh.
		 *
		 * WHY A COUNT WAS NOT ENOUGH. `SimDistinctBones=16` and the sorted `bones=[...]` list
		 * both answered "how many" and "which names", and neither can distinguish a CORRECT
		 * 16-bone distribution (pelvis + the spine chain + clavicles + thighs, which is what a
		 * floor-length cape legitimately needs) from a BROKEN one where 5 100 hem vertices ride
		 * the spine and 40 ride `hand.L`. The defect being chased is exactly the second shape:
		 * `AuthorClothAsset` transfers weights with `FTransferBoneWeights` from the WHOLE body
		 * (see :1454-1463), so a hem vertex whose nearest body triangle is a hand inherits that
		 * hand's weights, and during an animation it is carried a metre out of the garment --
		 * which renders as the chrome blades the cloth A/B shows. The failure is a small subset,
		 * so the statistic that finds it is `count` per bone, not the set of names.
		 *
		 * Counts only vertices whose weight on that bone exceeds the printed floor (see the
		 * `0.01f` gate in the walk below), so a bone touched at 1e-4 by rounding does not
		 * masquerade as a supporter. MaxWeight is reported next to each count because
		 * `hand.L:3@1.00` and `hand.L:3@0.02` are different diagnoses: the first is a rigid
		 * mis-attachment, the second is a blend artefact worth ignoring.
		 */
		TMap<FString, int32> SimBoneVertexCount;
		TMap<FString, float> SimBoneMaxWeight;

		/**
		 * True only when the cloak is genuinely skinned. Every clause names the defect it
		 * rejects, because "weights look odd" is not a finding a reader can act on.
		 */
		bool IsClean() const
		{
			// ⛔ ADDED 2026-10-04, AND IT IS THE GATE THAT WAS PASSING BY TESTING NOTHING.
			// Every clause below is guarded by a `> 0` test, which is correct for the cases
			// they were written for and catastrophic for one case: a collection with ZERO sim
			// vertices satisfies all of them. The audit walks
			//   AuditClothSkinweights, :292  SimStride = Min3(NumSim, ...)
			// so with NumSim == 0 the per-vertex loop body never executes, no counter can
			// move, and IsClean() returns true for a collection that contains no cloth at all.
			//
			// This is not hypothetical. It is precisely how CA_GN_Cloak shipped an empty asset:
			// UChaosClothAsset::Build replaced the authored collection with a fresh
			// DefineSchema() one (see the [7.7] block below), this gate re-read the empty
			// collection at the save site, found nothing wrong with it, and let the save
			// through. A green gate is a statement about the data it looked at, and this one
			// was looking at nothing.
			if (SimVerts <= 0)
			{
				return false;
			}
			// Skinned to NOTHING. The D4 state: Pat.Initialize sized the arrays and left one
			// EMPTY entry per vertex, so every loop above is vacuous and SimVerts can be 4,586.
			if (SimSkinnedToNonZeroBone == 0)
			{
				return false;
			}
			if (SimEmptyEntries > 0 || SimOutOfSkeleton > 0 || SimOverInfluence > 0 ||
			    SimBadWeightSum > 0 || SimStrideMismatch > 0)
			{
				return false;
			}
			// ⛔ ADDED 2026-10-04, AND IT IS THE SAME VACUOUS PASS ONE GROUP OVER.
			// The clause this replaces was
			//     if (RenderVerts > 0 && (RenderEmptyEntries > 0 || RenderDegenerateRoot > 0))
			// i.e. "if a render group EXISTS and is broken, reject it" -- which is true, and
			// which passed on CA_GN_Cloak for exactly as long as the render group was ABSENT.
			// `RenderVerts > 0` is the same `> 0` guard the comment above this function calls
			// "the gate that was passing by testing nothing", applied to the render half.
			//
			// WHY AN ABSENT RENDER GROUP IS A DEFECT, restated because the old comment above
			// AuditClothSkinweights got it backwards and this function is the gate that has to
			// be right:
			//   * The engine has a name for the condition and it is FALSE, not vacuously true.
			//     FClothGeometryTools::HasRenderMesh, ClothGeometryTools.cpp:479-483, is
			//     `GetNumRenderVertices() > 0 && GetNumRenderFaces() > 0`, and its doc-comment
			//     at ClothGeometryTools.h:27 is "Return whether at least one pattern of this
			//     collection has any faces to render."
			//   * HasValidSkinweights IS vacuously true for an absent group (its :52 loop runs
			//     zero times and falls to `return true` at ClothAsset.cpp:67) -- but that is a
			//     fact about a SKIN-WEIGHT VALIDATOR, not about whether the cloak renders. The
			//     engine's own render-data boolean is a different function that never calls it.
			//   * And the engine treats the zero-render-data state as DEGRADED, not valid:
			//     UChaosClothAsset::CreatePreviewAssetCopy, ClothAsset.cpp:829-835, substitutes
			//     a sim-model preview when GetTotalFaces() is 0. So a thumbnail of the asset
			//     shows a proxy of the SIMULATION mesh, which looks plausible and is not the
			//     deliverable.
			//   * ClothAssetBuilder.cpp:161-162 derives NumSections from GetNumRenderPatterns(),
			//     so zero patterns means an FSkeletalMeshRenderData that is valid and EMPTY.
			//   * ClothAsset.cpp:461 does NOT catch it: Build rejects a LOD only when it has
			//     neither render NOR sim data. Sim-valid + render-invalid sails straight
			//     through -- which is precisely the state this asset shipped in.
			if (!bAllRenderDataValid)
			{
				return false;
			}
			if (RenderVerts <= 0)
			{
				// Belt to the braces above, and it names a DIFFERENT failure: bAllRenderDataValid
				// can only be false because one of the four conjuncts failed, and three of them
				// are counts. So RenderVerts == 0 with bAllRenderDataValid == true is not
				// reachable through the facade -- it means the collection was never walked at
				// all, which is the AuditClothSkinweights :336 `IsValid()` continue.
				return false;
			}
			if (RenderEmptyEntries > 0 || RenderDegenerateRoot > 0)
			{
				return false;
			}
			return true;
		}

		FString Describe() const
		{
			// Sorted, not TSet iteration order. A receipt gets diffed between runs, and an
			// unordered bone list makes every diff noisy for no informational gain.
			TArray<FString> Sorted = BonesObserved.Array();
			Sorted.Sort();
			// Per-bone counts, DESCENDING by count then alphabetical, so the receipt's first
			// entries are the bones that actually carry the garment and a mis-attached limb
			// sits at the tail where it is visible instead of buried in iteration order.
			TArray<TPair<FString, int32>> Histogram;
			Histogram.Reserve(SimBoneVertexCount.Num());
			for (const TPair<FString, int32>& Pair : SimBoneVertexCount)
			{
				Histogram.Add(Pair);
			}
			Histogram.Sort([](const TPair<FString, int32>& A, const TPair<FString, int32>& B)
			{
				if (A.Value != B.Value)
				{
					return A.Value > B.Value;
				}
				return A.Key < B.Key;
			});
			TArray<FString> HistogramParts;
			for (const TPair<FString, int32>& Pair : Histogram)
			{
				const float* MaxWeight = SimBoneMaxWeight.Find(Pair.Key);
				HistogramParts.Add(FString::Printf(TEXT("%s:%d@%.2f"), *Pair.Key, Pair.Value,
				                                   MaxWeight ? *MaxWeight : 0.0f));
			}
			return FString::Printf(
				TEXT("sim_verts=%d sim_empty=%d sim_degenerate_root=%d sim_out_of_skeleton=%d ")
				TEXT("sim_bad_weight_sum=%d sim_over_%d_influences=%d sim_skinned_to_nonzero=%d ")
				TEXT("sim_stride_mismatch=%d ")
			TEXT("render_patterns=%d render_verts=%d render_faces=%d render_empty=%d ")
			TEXT("render_degenerate_root=%d render_distinct_bones=%d render_data_valid=%d "
			     "render_z=[%.2f,%.2f] bones=[%s] sim_bone_hist=[%s]"),
				SimVerts, SimEmptyEntries, SimDegenerateRoot, SimOutOfSkeleton,
				SimBadWeightSum, MaxClothInfluences, SimOverInfluence,
				SimSkinnedToNonZeroBone, SimStrideMismatch, RenderPatterns, RenderVerts,
				RenderFaces, RenderEmptyEntries, RenderDegenerateRoot, RenderDistinctBones,
				bAllRenderDataValid ? 1 : 0, RenderZMin, RenderZMax,
				*FString::Join(Sorted, TEXT(",")),
				*FString::Join(HistogramParts, TEXT(",")));
		}
	};

	/** True for the literal body of ClothGeometryTools.cpp:839-840. */
	static bool IsRootBoneBinding(const TArray<int32>& Indices, const TArray<float>& Weights)
	{
		return Indices.Num() == 1 && Indices[0] == 0 && Weights.Num() == 1 &&
		       FMath::IsNearlyEqual(Weights[0], 1.0f, 1.e-4f);
	}

	/**
	 * Walk one collection and fill the audit. Never throws, never returns early on a bad
	 * vertex -- it counts every clause so the receipt can state ALL of them at once. An
	 * exception swallowed into a "0 problems" default is the failure mode this project has
	 * been bitten by repeatedly, so every read is length-checked before it is done.
	 */
	static void AuditClothSkinweights(const FReferenceSkeleton& RefSkeleton,
	                                  const TArray<TSharedRef<const FManagedArrayCollection>>& Colls,
	                                  FGNClothSkinweightAudit& Out)
	{
		using namespace UE::Chaos::ClothAsset;

		// ONE set for the whole walk, declared OUTSIDE the collection loop, and that
		// placement is the correctness of RenderDistinctBones rather than a style choice.
		// Accumulating `Out.RenderDistinctBones += Bones.Num()` per collection would count
		// the same bone once per collection that touches it: two collections that each
		// resolve to spine_02 alone would report 2 distinct bones and sail past the
		// `< 2` gate in [7.7], which is precisely the flat fill the gate exists to catch.
		// CA_GN_Cloak happens to have exactly one collection (num_collections=1 in the
		// [7.7] receipt) so both spellings agree today -- which is exactly why the wrong
		// one ships: it is correct on the only data anyone has.
		TSet<int32> AllRenderBones;

		for (const TSharedRef<const FManagedArrayCollection>& C : Colls)
		{
			FCollectionClothConstFacade F(C);
			if (!F.IsValid())
			{
				continue;
			}

			// ---- sim group ---------------------------------------------------------------
			const int32 NumSim = F.GetNumSimVertices3D();
			const TConstArrayView<TArray<int32>> SimIndices = F.GetSimBoneIndices();
			const TConstArrayView<TArray<float>> SimWeights = F.GetSimBoneWeights();
			Out.SimVerts += NumSim;
			// ClothAsset.cpp:51 `check`s these agree. Audit rather than check, because a
			// check in a shipped asset takes the process down and tells you nothing about
			// which collection was wrong. Min3 keeps the walk in bounds, but on its own it also
			// HIDES a partial truncation: the tail is simply never visited, so no per-vertex
			// counter can see it. The explicit mismatch counter below is what makes it a defect
			// (w99 review RV01-06).
			const int32 SimStride = FMath::Min3(NumSim, SimIndices.Num(), SimWeights.Num());
			if (SimIndices.Num() != NumSim || SimWeights.Num() != NumSim)
			{
				++Out.SimStrideMismatch;
			}
			for (int32 VertexIndex = 0; VertexIndex < SimStride; ++VertexIndex)
			{
				const TArray<int32>& Indices = SimIndices[VertexIndex];
				const TArray<float>& Weights = SimWeights[VertexIndex];
				if (Indices.IsEmpty() || Weights.IsEmpty())
				{
					++Out.SimEmptyEntries;
					continue;
				}
				if (Indices.Num() != Weights.Num())
				{
					++Out.SimBadWeightSum;
					continue;
				}
				if (IsRootBoneBinding(Indices, Weights))
				{
					++Out.SimDegenerateRoot;
					continue;
				}
				if (Indices.Num() > MaxClothInfluences)
				{
					++Out.SimOverInfluence;
				}
				float Sum = 0.0f;
				bool bAllInSkeleton = true;
				bool bVertexSkinnedToNonZeroBone = false;
				for (int32 Influence = 0; Influence < Indices.Num(); ++Influence)
				{
					const int32 BoneIndex = Indices[Influence];
					Sum += Weights[Influence];
					// ReferenceSkeleton.h:361 IsValidIndex. Also what ClothAsset.cpp:60
					// checks, and it is the only place an out-of-range index is caught.
					if (!RefSkeleton.IsValidIndex(BoneIndex))
					{
						++Out.SimOutOfSkeleton;
						bAllInSkeleton = false;
						continue;
					}
					// ReferenceSkeleton.h:273 GetRawRefBoneInfo, indexed by RAW bone index --
					// the same index space ClothSimulationModel.cpp:310 writes into
					// FClothVertBoneData::BoneIndices.
					const FString BoneName =
						RefSkeleton.GetRawRefBoneInfo()[BoneIndex].Name.ToString();
					Out.BonesObserved.Add(BoneName);
					// w226 histogram: one increment per VERTEX per bone, so the value is a
					// vertex count and not an influence count.
					if (Weights[Influence] > 0.01f)
					{
						Out.SimBoneVertexCount.FindOrAdd(BoneName) += 1;
						float& BoneMaxWeight = Out.SimBoneMaxWeight.FindOrAdd(BoneName, 0.0f);
						BoneMaxWeight = FMath::Max(BoneMaxWeight, Weights[Influence]);
					}
					if (BoneIndex != 0)
					{
						// PER VERTEX, not per influence. The [7.7] gate compares this against
						// SimVerts; counting influences let one heavily-weighted vertex satisfy
						// the gate for many, so a mostly-unskinned sheet passed (w99 RV01-06).
						bVertexSkinnedToNonZeroBone = true;
					}
				}
				if (bVertexSkinnedToNonZeroBone)
				{
					++Out.SimSkinnedToNonZeroBone;
				}
				if (bAllInSkeleton && !FMath::IsNearlyEqual(Sum, 1.0f, WeightSumTolerance))
				{
					++Out.SimBadWeightSum;
				}
			}

			// ---- render group -------------------------------------------------------------
			// ⛔ REWRITTEN 2026-10-04. The previous version of this comment read:
			//   "Only if one exists. ClothAsset.cpp:220 runs HasValidSkinweights on the render
			//    group unconditionally, but its loop at :51 never executes when the arrays are
			//    zero-length, so an ABSENT render group is vacuously valid and must not be
			//    reported as a defect."
			// and that conclusion is WRONG, on three counts. The observation underneath it is
			// true and is kept below; the conclusion drawn from it is deleted.
			//
			// 1. THE PREDICATE IS THE WRONG FUNCTION. ClothAsset.cpp:44-67 HasValidSkinweights is
			//    a SKIN-WEIGHT validator. Its :51 loop runs zero times on a zero-length array and
			//    falls to `return true` at :66 -- so yes, an absent render group is vacuously
			//    "valid skin weights". That was never the question. The question is whether the
			//    cloak RENDERS, and the engine answers that with two different functions that
			//    both return FALSE here:
			//      * FCollectionClothConstFacade::HasValidRenderData, CollectionClothFacade.cpp:37-43
			//        -- IsValid() && GetNumRenderPatterns() && GetNumRenderVertices() &&
			//           GetNumRenderFaces(). Four mandatory conjuncts. Never vacuous: it calls
			//           IsValid() itself, and the other three are counts.
			//      * FClothGeometryTools::HasRenderMesh, ClothGeometryTools.cpp:479-483 --
			//        `GetNumRenderVertices() > 0 && GetNumRenderFaces() > 0`, with the
			//        doc-comment at ClothGeometryTools.h:27 "Return whether at least one pattern
			//        of this collection has any faces to render."
			//    Promoting a skin-weight validator's vacuous case into a mesh validator's verdict
			//    is the whole error, and it is why Cloth.AssetHasSimulationData was red for a
			//    week with nothing in this file objecting.
			//
			// 2. "ClothAsset.cpp:220 runs it unconditionally" MISLOCATES THE CALL. It is
			//    ClothAsset.cpp:557-558, and the `ensure` it guards sits inside
			//    `if (!ensureAlwaysMsgf(...))` at :559, so it is a GUARDED check, not an
			//    unconditional one.
			//
			// 3. A LOOP THAT NEVER EXECUTES PROVES NOTHING ABOUT ITS ARRAY. It proves the loop
			//    had nothing to check. Quoting that as validation inverts the direction of the
			//    inference -- and the engine's own opinion of the state is unambiguous:
			//    ClothAsset.cpp:829-835 substitutes a sim-model PREVIEW for an asset with no
			//    render data, i.e. it treats it as degraded. A preview of the simulation mesh
			//    looks plausible in a thumbnail and is not the cloak.
			//
			// WHAT SURVIVES, and is the reason the counters below still exist: a render group
			// that is PRESENT and unskinned is a second, distinct defect, and it is the one the
			// ORDER of stage [7.4] relative to [7.5] decides -- see BuildRenderGroupFromSimMesh.
			const int32 NumRender = F.GetNumRenderVertices();
			const TConstArrayView<TArray<int32>> RenderIndices = F.GetRenderBoneIndices();
			const TConstArrayView<TArray<float>> RenderWeights = F.GetRenderBoneWeights();
			// Read the predicate the renderer and the test both ask, rather than inferring it
			// from NumRender. IsClean() gates on this field, so an absent render group can no
			// longer pass this audit by having nothing to walk.
			Out.bAllRenderDataValid &= F.HasValidRenderData();
			Out.RenderVerts += NumRender;
			Out.RenderFaces += F.GetNumRenderFaces();
			Out.RenderPatterns += F.GetNumRenderPatterns();
			const int32 RenderStride = FMath::Min3(NumRender, RenderIndices.Num(), RenderWeights.Num());
			// The render group's own height band, for the DistinctBones receipt. Read
			// through the facade with an IsValidIndex guard on EVERY access, because a
			// count of distinct bones printed next to a height band that was never
			// measured would be a receipt that looks complete and is not.
			const TConstArrayView<FVector3f> RenderPositions = F.GetRenderPosition();
			bool bAnyRenderZ = false;
			for (int32 VertexIndex = 0; VertexIndex < RenderStride; ++VertexIndex)
			{
				const TArray<int32>& Indices = RenderIndices[VertexIndex];
				const TArray<float>& Weights = RenderWeights[VertexIndex];

				if (RenderPositions.IsValidIndex(VertexIndex))
				{
					const float Z = RenderPositions[VertexIndex].Z;
					if (!bAnyRenderZ)
					{
						Out.RenderZMin = Z;
						Out.RenderZMax = Z;
						bAnyRenderZ = true;
					}
					else
					{
						Out.RenderZMin = FMath::Min(Out.RenderZMin, Z);
						Out.RenderZMax = FMath::Max(Out.RenderZMax, Z);
					}
				}

				if (Indices.IsEmpty() || Weights.IsEmpty())
				{
					++Out.RenderEmptyEntries;
					continue;
				}
				// Every bone a vertex is weighted toward counts, not just the heaviest
				// one. A group where vertex A is 60% spine_02 and vertex B is 40% spine_02
				// is two bones influencing the sheet, and collapsing that to "the dominant
				// index" would hide a real second influence.
				for (const int32 BoneIndex : Indices)
				{
					AllRenderBones.Add(BoneIndex);
				}
				if (IsRootBoneBinding(Indices, Weights))
				{
					++Out.RenderDegenerateRoot;
				}
			}
		}
		// Assigned once, after the whole walk, from the single set declared above.
		Out.RenderDistinctBones = AllRenderBones.Num();
	}

	/**
	 * The material slot the CLOAK'S GARMENT occupies, or INDEX_NONE.
	 *
	 * ? ADDED 2026-11-14 (w226), and this substring is the only thing on the whole path that
	 * identifies the garment. `GN_Cloth` is the slot the sheet itself was extracted from
	 * (_staging/geo/w162_extract_cape_sheet.py filters FBX `material_index == 2`), and the
	 * mesh's own slot order is measured by CensusClothBinding as
	 * `[0 mat=0 GN_Face] [1 mat=1 GN_Metal] [2 mat=2 GN_Cloth BOUND]`. Substring rather than
	 * equality so `GN_Cloth_Trim` still resolves; a miss FAILS the transfer with the slot list
	 * in OutError, never falls back to the whole body, because that fallback IS the defect
	 * (w99 review RV01-07 -- the old note was appended and the transfer carried on).
	 */
	static int32 FindGarmentMaterialSlot(const USkeletalMesh* Mesh)
	{
		if (Mesh == nullptr)
		{
			return INDEX_NONE;
		}
		const TArray<FSkeletalMaterial>& Slots = Mesh->GetMaterials();
		for (int32 SlotIndex = 0; SlotIndex < Slots.Num(); ++SlotIndex)
		{
			const UMaterialInterface* const SlotMaterial = Slots[SlotIndex].MaterialInterface;
			if (SlotMaterial != nullptr && SlotMaterial->GetName().Contains(TEXT("Cloth")))
			{
				return SlotIndex;
			}
		}
		return INDEX_NONE;
	}

	/**
	 * Populate SimBoneIndices/SimBoneWeights (and the render pair when a render group
	 * exists) from the body's own skin weights, SAMPLED BY POSITION.
	 *
	 * WHY NOT BY INDEX: SimVertices3D is GN_CloakCloth_sim.fbx -- 4,586 used verts per
	 * _staging/geo/GN_CloakCloth_sim.pin.json:31 -- a standalone sim sheet that shares no
	 * vertex order with GN_Grandpa. Index i of one is meaningless for index i of the other,
	 * so an index-based transfer yields plausible, entirely arbitrary weights: strictly
	 * worse than bone 0, because it survives every count-based check this project owns.
	 *
	 * WHY THIS OPERATOR: it is the engine's own. TransferSkinWeightsNode.cpp:760-767
	 * (TransferClosestPointOnSurface) drives the same per-vertex call off
	 * GetSimPosition3D()[VertexID], and the whole include set above was copied from that
	 * file's includes, so nothing here is guesswork about a version.
	 *
	 * @return false with the reason in OutError. Never returns true on a partial transfer:
	 * a half-skinned cloak is the exact defect class this file exists to prevent.
	 */
	static bool TransferBodySkinWeightsToCloth(USkeletalMesh* Mesh,
	                                           UE::Chaos::ClothAsset::FCollectionClothFacade& Cloth,
	                                           FString& OutError)
	{
		// ⛔ THIS USING-DIRECTIVE IS LOAD-BEARING, and it is here because the bare
		// names below DO NOT COMPILE WITHOUT IT. EOperationValidationResult is NOT
		// in the global namespace, whatever a change note may say: it is declared at
		// GeometryTypes.h:58 INSIDE `namespace UE {` (:8) `namespace Geometry {` (:10),
		// closed at :207/:208. So its real name is UE::Geometry::EOperationValidationResult
		// and `Validate() != EOperationValidationResult::Ok` at the call site below
		// resolves only through this line. Delete it and the build breaks; that is
		// why the reason is written down rather than left implicit.
		//
		// FDynamicMesh3 in the same namespace is why it is needed at all - and note
		// its count accessors carry NO Get prefix (see below).
		using namespace UE::Geometry;
		OutError.Reset();

		if (!Mesh)
		{
			OutError = TEXT("no skeletal mesh; cannot sample the body");
			return false;
		}
		const FReferenceSkeleton& RefSkeleton = Mesh->GetRefSkeleton();

		// Name -> RAW reference-skeleton index. TransferSkinWeightsNode.cpp:736-741 builds
		// exactly this, and it must be uint16 to match the operator's signature
		// (TransferBoneWeights.h:261) -- an int32 map compiles nowhere and silently fails to
		// deduce the exported template instantiation at TransferBoneWeights.cpp:769.
		TMap<FName, uint16> TargetBoneToIndex;
		TargetBoneToIndex.Reserve(RefSkeleton.GetRawBoneNum());
		for (int32 BoneIdx = 0; BoneIdx < RefSkeleton.GetRawBoneNum(); ++BoneIdx)
		{
			TargetBoneToIndex.Add(RefSkeleton.GetRawRefBoneInfo()[BoneIdx].Name, uint16(BoneIdx));
		}
		if (TargetBoneToIndex.IsEmpty())
		{
			OutError = FString::Printf(TEXT("%s has 0 raw bones"), *Mesh->GetPathName());
			return false;
		}

		// GN_Grandpa as a DynamicMesh3 carrying its skin weights under the profile name the
		// operator asks for. SkeletalMeshLODRenderDataToDynamicMesh.cpp:246 attaches that
		// profile and :252-261 populates the bone names from the SAME ref skeleton, which is
		// what makes the re-index a no-op lookup rather than a guess.
		//
		// The render-data path is taken deliberately rather than the node's mesh-description
		// path (TransferSkinWeightsNode.cpp:91-101): that one needs the MeshDescription module
		// and an FMeshDescription, and the render-data path takes the FReferenceSkeleton
		// directly, which is the one thing this function has to get right.
		FDynamicMesh3 SourceBodyMesh;
		bool bHaveSourceBody = false;
		// Hoisted out of the `if` so the Validate() diagnostic below can quote LOD0's skin
		// buffers. It was a declaration-in-condition, which scoped the name to that block --
		// so the one place that could explain WHY the converter skipped its skin-weights
		// block could not see it.
		const FSkeletalMeshRenderData* const RenderData = Mesh->GetResourceForRendering();
		if (RenderData != nullptr)
		{
			if (RenderData->LODRenderData.IsValidIndex(0))
			{
				FSkeletalMeshLODRenderDataToDynamicMesh::ConversionOptions Opts;
				Opts.bWantUVs = false;
				Opts.bWantVertexColors = false;
				// ? TRUE SINCE w226, because the source mesh is FILTERED DOWN to the garment's
				// own triangles below. Without the material attribute there is no way to tell a
				// cape triangle from an ankle triangle in the converted mesh.
				Opts.bWantMaterialIDs = true;
				Opts.bWantSkinWeights = true;   // TransferSkinWeightsNode.cpp:121
				bHaveSourceBody = FSkeletalMeshLODRenderDataToDynamicMesh::Convert(
					&RenderData->LODRenderData[0], RefSkeleton, Opts, SourceBodyMesh);
			}
		}
		// TriangleCount() and VertexCount() carry NO Get prefix -- DynamicMesh3.h:383 and
		// :378. Writing GetTriangleCount() is a clean compile error, which is why it is worth
		// reading the header rather than assuming the Unreal convention.
		if (!bHaveSourceBody || SourceBodyMesh.TriangleCount() == 0)
		{
			OutError = FString::Printf(
				TEXT("could not build a DynamicMesh3 from %s LOD0 (Convert=%d, tris=%d). Without ")
				TEXT("the body there is nothing to sample and the cloak has no bones to bind to."),
				*Mesh->GetPathName(), bHaveSourceBody ? 1 : 0, SourceBodyMesh.TriangleCount());
			return false;
		}

		// ---------------------------------------------------------------------------------
		// ? w226: SAMPLE THE GARMENT, NOT THE WHOLE BODY. This is the root-cause fix for the
		// metre-scale chrome blades the cloak renders when simulation is enabled.
		//
		// WHAT WAS WRONG. The operator below answers "which body triangle is nearest to this
		// point", and the source mesh was the ENTIRE LOD0 body (face + metal + cloth, 51 606
		// triangles). The sheet is a floor-length garment whose hem sits at z = 12.7 cm, i.e.
		// at ankle height, so for hundreds of hem vertices the nearest body surface is an
		// ANKLE and they inherit the foot's weights. Measured on the shipped asset after the
		// w226 census learned to count per bone (sim_bone_hist, 5 153 sim vertices):
		//
		//     pelvis:2294 clavicle_L:676 clavicle_R:670 spine_01:500 spine_02:485 spine_03:231
		//     thigh_R:193 thigh_L:173 foot_L:130@1.00 foot_R:125@1.00 shin_R:101 shin_L:86
		//     upperarm_R:64 forearm_L:20 upperarm_L:19 forearm_R:14
		//
		// 442 hem vertices rigidly attached at weight 1.00 to feet and shins, plus 117 to the
		// arms. A hem ring that is 85 % weighted to the pelvis and 15 % to the feet is torn
		// into tapered blades the moment the legs move, and that is exactly what the cloth
		// A/B in Saved/shots shows (skinned clean, cloth enabled -> blades) -- with MaxDistance
		// at 0..0, i.e. with the solver fully kinematic, so the blades are NOT solver drift.
		//
		// WHY THE FIX IS "FILTER THE SOURCE" AND NOT A RETUNED BUDGET. The garment's own skin
		// weights are measured CLEAN (_staging/w226_cape_weights.json, read from the authored
		// FBX, slot 2, 16 693 verts): pelvis / head / clavicle.L,R / spine_01..03 / neck, with
		// ZERO vertices on feet, shins, thighs or arms. So the correct weights already exist --
		// they are just on the cape, and the transfer was sampling the boot next to it. Keeping
		// only the garment's triangles makes the nearest surface to a cape vertex the cape.
		// ---------------------------------------------------------------------------------
		int32 GarmentTriangles = 0;
		int32 DroppedTriangles = 0;
		const int32 GarmentSlot = FindGarmentMaterialSlot(Mesh);
		if (GarmentSlot == INDEX_NONE)
		{
			TArray<FString> SlotNames;
			for (const FSkeletalMaterial& Slot : Mesh->GetMaterials())
			{
				SlotNames.Add(Slot.MaterialInterface != nullptr
					? Slot.MaterialInterface->GetName()
					: FString(TEXT("<none>")));
			}
			OutError += FString::Printf(
				TEXT("[w226 GARMENT NOT FOUND] no material slot of %s is named *Cloth*, so the ")
				TEXT("transfer WOULD sample the WHOLE body and hem vertices would inherit a ")
				TEXT("foot's weights. Slots: [%s]. "),
				*Mesh->GetPathName(), *FString::Join(SlotNames, TEXT(", ")));
			// REFUSE, do not fall back. The whole-body transfer is the w226 defect itself: a
			// hem vertex's nearest body surface is a boot, so the sheet inherits foot weights.
			// The old code appended this note and carried on, and AuthorClothAsset surfaced the
			// note as a PASS -- a material rename reinstated the defect and the asset still
			// saved (w99 review RV01-07). OutError already names every slot for the fix.
			return false;
		}
		else if (FDynamicMeshAttributeSet* const SourceAttrs = SourceBodyMesh.Attributes())
		{
			// `GetMaterialID()`, NOT `GetMaterialIDAttribute()` -- DynamicMeshAttributeSet.h:364
			// declares the former and the latter does not exist; and the conversion at
			// SkeletalMeshLODRenderDataToDynamicMesh.cpp:126-129 calls `EnableMaterialID()`
			// then `GetMaterialID()` on the same `bWantMaterialIDs` flag this path now sets.
			FDynamicMeshMaterialAttribute* const MaterialIDs =
				SourceAttrs->GetMaterialID();
			if (MaterialIDs == nullptr)
			{
				// bWantMaterialIDs was set, so this is a real finding and not a forgotten flag.
				// REFUSE, like the slot miss above: letting the transfer continue here is the
				// whole-body fallback the function's contract at :1676 forbids, wearing the
				// same passing receipt (w99 review RV01-07).
				OutError += TEXT(
					"[w226 NO MATERIAL IDS] the converted body mesh carries no material-id "
					"attribute, so the garment could not be isolated. The transfer would "
					"sample the WHOLE body and hem vertices would inherit a foot's weights. ");
				return false;
			}
			else
			{
				TArray<int32> DropTriangles;
				// MaxTriangleID / IsTriangle rather than an iterator: both are unambiguous
				// accessors on FDynamicMesh3, and a triangle ID is dense here anyway
				// (a render-data conversion writes ids 0..N-1, DynamicMesh3.h AppendTriangle).
				for (int32 TriangleID = 0; TriangleID < SourceBodyMesh.MaxTriangleID(); ++TriangleID)
				{
					if (!SourceBodyMesh.IsTriangle(TriangleID))
					{
						continue;
					}
					if (MaterialIDs->GetValue(TriangleID) == GarmentSlot)
					{
						++GarmentTriangles;
					}
					else
					{
						DropTriangles.Add(TriangleID);
					}
				}
				for (const int32 TriangleID : DropTriangles)
				{
					SourceBodyMesh.RemoveTriangle(TriangleID);
					++DroppedTriangles;
				}
			}
		}
		else
		{
			// The converted mesh carries NO attribute set at all, so there are no material ids
			// and the garment cannot be isolated. Same refusal as the two branches above: a
			// transfer that quietly samples the whole body is the w226 defect (RV01-07).
			OutError += FString::Printf(
				TEXT("[w226 NO ATTRIBUTES] the converted body mesh has no attribute set, so the ")
				TEXT("garment could not be isolated. The transfer would sample the WHOLE body. ")
				TEXT("Slot=%d."), GarmentSlot);
			return false;
		}
		if (GarmentSlot != INDEX_NONE)
		{
			OutError += FString::Printf(
				TEXT("[w226 garment source] kept %d garment triangles and dropped %d body ")
				TEXT("triangles before the transfer (slot %d, %d remain in the source mesh). "),
				GarmentTriangles, DroppedTriangles, GarmentSlot,
				SourceBodyMesh.TriangleCount());
		}
		if (SourceBodyMesh.TriangleCount() == 0)
		{
			OutError += FString::Printf(
				TEXT("[w226 EMPTY SOURCE] the garment filter left 0 triangles, so no vertex can ")
				TEXT("be skinned and the audit's SimSkinnedToNonZeroBone would read 0. ")
				TEXT("Slot=%d kept=%d."), GarmentSlot, GarmentTriangles);
			return false;
		}

		FTransferBoneWeights TransferBoneWeights(
			&SourceBodyMesh, FSkeletalMeshAttributes::DefaultSkinWeightProfileName);
		// Single-threaded on purpose. The author already builds its own tree and this runs
		// inside a commandlet-ish editor script; the operator's own parallel path is used by
		// a node that is already batched. bUseParallel only changes how ONE point is found
		// against the BVH, so this is a scheduling choice with no effect on the result.
		TransferBoneWeights.bUseParallel = false;
		TransferBoneWeights.MaxNumInfluences = MaxClothInfluences;
		TransferBoneWeights.TransferMethod =
			FTransferBoneWeights::ETransferBoneWeightsMethod::ClosestPointOnSurface;
		// SearchRadius / NormalThreshold stay at their -1 defaults (TransferBoneWeights.h:133
		// and :141) = "consider every point, ignore normals". That is CORRECT here rather than
		// lazy: the cloak is a separate sheet hanging outside the body, so a normal test would
		// reject legitimate matches. TransferSkinWeightsNode.cpp:60-63 documents the same.
		if (TransferBoneWeights.Validate() != EOperationValidationResult::Ok)
		{
			// ⛔ NAME THE CONDITION. FTransferBoneWeights::Validate() (TransferBoneWeights.cpp:
			// 152-181) returns the SAME Failed_UnknownReason for all five of its refusals, so
			// a generic "Validate() failed" cannot be acted on -- it can only be reverse-
			// engineered from the engine source, which is what this comment's predecessor had
			// to do. Each condition is therefore evaluated here and named, and the five are
			// reported TOGETHER rather than first-failure-only: they are not independent
			// (a mesh with no skin-weights attribute also has no bones attribute, because
			// SkeletalMeshLODRenderDataToDynamicMesh.cpp:240-252 attaches both inside one
			// `if (Adapter.HasSkinWeights() && Options.bWantSkinWeights)` block), so reporting
			// only the first one describes half the cause.
			//
// The five, verbatim from the engine:
			//   :154 SourceMesh == nullptr                     -- cannot happen; we pass &SourceBodyMesh
			//   :160 SourceBVH == nullptr && !InternalSourceBVH -- cannot happen; the ctor builds one
			//   :165 SourceMesh->HasAttributes() == false
			//   :170 GetSkinWeightsAttribute(SourceProfileName) == nullptr
			//   :175 !bIgnoreBoneAttributes && !HasBones()
			//
			// Evaluated against the LOCAL mesh rather than through the operator, because
			// FTransferBoneWeights keeps SourceMesh / SourceBVH / InternalSourceBVH /
			// SourceProfileName `protected` (TransferBoneWeights.h:197,:203,:206) and reading
			// them is a C2248. They are also not worth reading: two of the five are decided
			// before this point (we passed &SourceBodyMesh, and the ctor at
			// TransferBoneWeights.cpp:137-140 unconditionally builds a BVH), so the three
			// that can actually be false are measured here.
			//
			// The profile name is bound to an FString BEFORE the format call:
			// ProfileName.ToString() is a temporary, and *Temporary is exactly what
			// FormatStringSanErrors.inl's X(SNeedsDereferencedWideString) rejects at compile
			// time -- it cannot tell a temporary from an lvalue.
			const FName SkinProfileName = FSkeletalMeshAttributes::DefaultSkinWeightProfileName;
			const FString SkinProfileNameStr = SkinProfileName.ToString();
			const bool bHasAttributes = SourceBodyMesh.HasAttributes();
			// FDynamicMeshAttributeSet, NOT FDynamicMeshAttributes -- DynamicMesh3.h:46 forward-
			// declares it under the former name and :1039/:1043 returns it. And it already
			// returns nullptr when attributes are off, so no second guard is needed here.
			const FDynamicMeshAttributeSet* Attrs = SourceBodyMesh.Attributes();
			const bool bHasSkinAttr =
				Attrs != nullptr && Attrs->GetSkinWeightsAttribute(SkinProfileName) != nullptr;
			const bool bHasBones = Attrs != nullptr && Attrs->HasBones();
			// WHY the :225 block was skipped, measured at the buffer the adapter tests.
			// FSkeletalMeshLODRenderDataMeshAdapter::HasSkinWeights()
			// (SkeletalMeshLODRenderDataMeshAdapter.h:314-322) is a four-term AND:
			//   Mesh != nullptr && SkinWeightVertexBuffer.GetDataVertexBuffer() != nullptr
			//   && ->IsInitialized() && ->GetNumVertices() > 0
			// and SkeletalMeshLODRenderDataToDynamicMesh.cpp:225 gates the skin-weights AND the
			// bones attributes on it, so a false there removes both (:240-252) and Validate()
			// then fails twice. Each term is printed so the cause is a measurement. CPU access
			// is reported too, not because it gates HasSkinWeights (it does not) but because
			// the same header's ctor at :65 uses it to size SkinWeights, and a reader who
			// sees "0 verts" there will otherwise assume the same cause.
			const FSkeletalMeshLODRenderData* LOD0 =
				RenderData != nullptr && RenderData->LODRenderData.IsValidIndex(0)
					? &RenderData->LODRenderData[0]
					: nullptr;
			// `auto` rather than naming FDataVertexBuffer: that type lives in RenderCore and its
			// qualified spelling is not worth a guess when the pointer type is all that is used.
			const auto* SkinDVB =
				LOD0 != nullptr ? LOD0->SkinWeightVertexBuffer.GetDataVertexBuffer() : nullptr;
			const bool bCPUAccess =
				LOD0 != nullptr
					&& LOD0->StaticVertexBuffers.PositionVertexBuffer.GetAllowCPUAccess();
			OutError = FString::Printf(
				TEXT("FTransferBoneWeights::Validate() failed, so no weights were written. ")
				TEXT("Measured conditions (SourceMesh is &SourceBodyMesh and the operator's ctor ")
				TEXT("builds its own BVH, so those two cannot be the cause): ")
				TEXT("HasAttributes=%d (%s) SkinWeightsAttribute[%s]=%d (%s) HasBones=%d (%s). ")
				TEXT("bUseParallel=%d MaxNumInfluences=%d TransferMethod=%d. ")
				TEXT("Checked rather than ignored because an unvalidated operator produces an EMPTY ")
				TEXT("array per vertex -- which is the defect this stage exists to prevent."),
				bHasAttributes ? 1 : 0,
				bHasAttributes ? TEXT("ok") : TEXT("NO -- the converter never enabled attributes"),
				*SkinProfileNameStr,
				bHasSkinAttr ? 1 : 0,
				bHasSkinAttr
					? TEXT("ok")
					: TEXT("NO -- SkeletalMeshLODRenderDataToDynamicMesh.cpp:225 skipped the whole "
					       "block, so neither the skin-weights attribute nor the bones attribute "
					       "(:240-252) exists; that block is gated on "
					       "Adapter.HasSkinWeights() && Options.bWantSkinWeights"),
				bHasBones ? 1 : 0,
				bHasBones ? TEXT("ok") : TEXT("NO -- same skipped block (:250-252)"),
				TransferBoneWeights.bUseParallel ? 1 : 0,
				TransferBoneWeights.MaxNumInfluences,
				static_cast<int32>(TransferBoneWeights.TransferMethod));
			OutError += FString::Printf(
				TEXT(" | HasSkinWeights() terms: LOD0=%d DataVertexBuffer=%d IsInitialized=%d ")
				TEXT("SkinVerts=%d PositionCPUAccess=%d. The adapter ANDs these four ")
				TEXT("(SkeletalMeshLODRenderDataMeshAdapter.h:316-319); one false skips the block."),
				LOD0 != nullptr ? 1 : 0,
				SkinDVB != nullptr ? 1 : 0,
				(SkinDVB != nullptr && SkinDVB->IsInitialized()) ? 1 : 0,
				(SkinDVB != nullptr && SkinDVB->IsInitialized())
					? static_cast<int32>(SkinDVB->GetNumVertices())
					: -1,
				bCPUAccess ? 1 : 0);
			return false;
		}

		// ---- sim group ---------------------------------------------------------------------
		const int32 NumSim = Cloth.GetNumSimVertices3D();
		if (NumSim <= 0)
		{
			OutError = TEXT("the collection reports 0 sim vertices; there is nothing to skin");
			return false;
		}
		TArrayView<TArray<int32>> SimIndices = Cloth.GetSimBoneIndices();
		TArrayView<TArray<float>> SimWeights = Cloth.GetSimBoneWeights();
		const TArrayView<FVector3f> SimPositions = Cloth.GetSimPosition3D();
		if (SimIndices.Num() != NumSim || SimWeights.Num() != NumSim ||
		    SimPositions.Num() != NumSim)
		{
			OutError = FString::Printf(
				TEXT("sim arrays are %d indices / %d weights / %d positions against %d sim ")
				TEXT("vertices. ManagedArrayCollection.h:36-37 promises they agree, so this is ")
				TEXT("a finding, not a tolerance."),
				SimIndices.Num(), SimWeights.Num(), SimPositions.Num(), NumSim);
			return false;
		}
		int32 SimTransferFailures = 0;
		for (int32 VertexID = 0; VertexID < NumSim; ++VertexID)
		{
			// Reset FIRST, unconditionally. TransferBoneWeights.cpp:719-721 returns false on a
			// failed match WITHOUT touching OutBones, so without this the array keeps whatever
			// it had -- and the whole D4 defect is an array that is the right length and empty.
			SimIndices[VertexID].Reset();
			SimWeights[VertexID].Reset();
			if (!TransferBoneWeights.TransferWeightsToPoint(
					SimIndices[VertexID], SimWeights[VertexID], SimPositions[VertexID],
					&TargetBoneToIndex))
			{
				++SimTransferFailures;
			}
		}

		// ---- render group, only if one exists ------------------------------------------------
		// The render mesh is the SIM mesh TOPOLOGY, taken through a SimVertex3DLookup
		// indirection -- ClothGeometryTools.cpp:611 indexes position/normal and :620-621 the
		// bone arrays through it. That is correct as written and the transfer is by POSITION
		// (TransferSkinWeightsNode.cpp:790-808), so it sidesteps the lookup entirely and is
		// correct either way.
		//
		// ⛔ CORRECTED 2026-10-04. The first half of the old comment here was
		// "The render mesh is UNWELDED ... so render vertex i is NOT sim vertex i". The first
		// clause is right; the second was WRONG for this asset and would have taught the next
		// reader a falsehood. :533 does say `// Use 2D topology (unwelded mesh)` -- but welding
		// only happens through the SEAM machinery (CollectionClothSeamFacade.cpp:120 writes
		// SimVertex3DLookup[ReverseIndex] = PrimaryIndex3D), and this collection has ZERO
		// seams: SetNumSeams / AddSeam / GetNumSeams occur 0 times in this file, so the lookup
		// is the identity written at CollectionClothSimPatternFacade.cpp:280. Unwelded IN THE
		// CODE PATH, welded IN FACT -- and render vertex i IS sim vertex i here.
		//
		// The guard below is therefore `> 0` for a different reason than "only if one exists":
		// it is now "skip an absent group", and stage [7.4] runs before this function, so by
		// the time control arrives the group is present. The guard is kept because
		// TransferBodySkinWeightsToCloth is a static helper with no assertion about its caller's
		// ordering, and a function that indexes a render array it did not check the length of
		// would be the bug.
		int32 RenderTransferFailures = 0;
		int32 NumRender = 0;
		if (Cloth.GetNumRenderVertices() > 0)
		{
			NumRender = Cloth.GetNumRenderVertices();
			TArrayView<TArray<int32>> RenderIndices = Cloth.GetRenderBoneIndices();
			TArrayView<TArray<float>> RenderWeights = Cloth.GetRenderBoneWeights();
			const TArrayView<FVector3f> RenderPositions = Cloth.GetRenderPosition();
			if (RenderIndices.Num() == NumRender && RenderWeights.Num() == NumRender &&
			    RenderPositions.Num() == NumRender)
			{
				for (int32 VertexID = 0; VertexID < NumRender; ++VertexID)
				{
					RenderIndices[VertexID].Reset();
					RenderWeights[VertexID].Reset();
					if (!TransferBoneWeights.TransferWeightsToPoint(
							RenderIndices[VertexID], RenderWeights[VertexID],
							RenderPositions[VertexID], &TargetBoneToIndex))
					{
						++RenderTransferFailures;
					}
				}
			}
			else
			{
				// Reported, not fatal: a render group with the wrong stride is a real
				// finding, and it is HasValidRenderData()'s to state -- but
				// ClothAsset.cpp:54 returns false only on `!BoneIndices[i].Num()`, and this
				// branch is reached with non-zero counts, so the engine's own guard would NOT
				// catch it. It is left non-fatal here because [7.4] refuses to save on a
				// failed render group long before this note is reachable; see
				// BuildRenderGroupFromSimMesh's own verification list, which checks every one
				// of these lengths.
				//
				// ⛔ CORRECTED 2026-10-04. This branch used to justify itself with
				// "ClothAsset.cpp:220 treats a zero-length render array as vacuously valid."
				// Both halves were wrong: the call is at ClothAsset.cpp:557-558 (not :220), and
				// it is a guarded check -- the ensure sits inside `if (!ensureAlwaysMsgf(...))`
				// at :559 -- and vacuous truth about a skin-weight validator says nothing about
				// whether the cloak renders. See the rewritten comment in
				// AuditClothSkinweights for the full refutation.
				OutError += FString::Printf(
					TEXT("[render group skipped] %d verts but %d indices / %d weights / %d ")
					TEXT("positions; the sim group was skinned and the render group left alone. "),
					NumRender, RenderIndices.Num(), RenderWeights.Num(), RenderPositions.Num());
			}
		}

		if (SimTransferFailures > 0 || RenderTransferFailures > 0)
		{
			// APPEND, never assign: the render-skipped note above may already be in here, and
			// overwriting it with the failure text would drop the reason the render group was
			// skipped in the first place.
			OutError += FString::Printf(
				TEXT("the closest-point transfer failed for %d of %d sim vertices and %d of %d ")
				TEXT("render vertices. Every failed vertex keeps an EMPTY bone array, which is ")
				TEXT("precisely the D4 state, so this refuses to continue. "),
				SimTransferFailures, NumSim, RenderTransferFailures, NumRender);
			return false;
		}
		// NOTE: OutError is also used for NON-fatal warnings, so the caller must not treat a
		// non-empty OutError as failure -- it only fails on the bool. The caller is required to
		// SURFACE a non-empty OutError even when bReturnsTrue, or it is a swallowed message.
		return true;
	}

	/**
	 * The render material soft path handed to CopySimMeshToRenderMesh, and why it is this one.
	 *
	 * ⛔ THE CONTRACT THIS FUNCTION EXISTS TO HONOUR: Build() OWNS Asset->GetMaterials().
	 * UChaosClothAsset::Build, ClothAsset.cpp:447-449, does
	 *     TArray<FSkeletalMaterial>& OutMaterials = GetMaterials();  OutMaterials.Reset();
	 * and then repopulates it at :487-502 from the COLLECTION's per-pattern
	 * RenderMaterialSoftObjectPathName, TryLoad()ing each one at :494. So:
	 *   * Writing to Asset->GetMaterials() from here is SILENTLY UNDONE at :449. Do not do it.
	 *   * UChaosClothAsset::CopySimMeshToRenderMesh's own Materials assignment
	 *     (ClothAsset.cpp:814-821) is correct in THAT function only because it never calls
	 *     Build afterwards -- :793-822 ends at :821 with no Build. In AuthorClothAsset the
	 *     sequence is the opposite, so porting those five lines here would be a silent no-op.
	 *   * The ONLY input is therefore a LOADABLE soft path. A path that fails to load still
	 *     gets a slot (:500 is the empty-slot fallback) and the array is the right length, so
	 *     the failure surfaces later as a NULL material -- not as a count mismatch. Stage
	 *     [7.4] therefore TryLoad()s it and refuses to continue if it does not resolve.
	 *
	 * WHY THE PROJECT'S OWN MATERIAL, CORRECTED 2026-11-01. This function used to return
	 * the engine's cloth EDITOR preview material,
	 * /Engine/EditorMaterials/Cloth/CameraLitDoubleSided, on the reasoning that no M_GNCloth
	 * existed. That reasoning was half right and its conclusion was wrong, and the cost was
	 * visible on screen: the cloak rendered as an untextured white sheet over the whole
	 * character, so the antagonist read as a brown-orange mass with no face (playtest
	 * report). Measured this session, from the shipped asset object itself:
	 *   CA_GN_Cloak materials = 1 x CameraLitDoubleSided
	 *   (/Engine/EditorMaterials/Cloth/CameraLitDoubleSided.CameraLitDoubleSided).
	 *
	 * The missing piece was never a material -- it was the word "Cloth" in its name.
	 * GN_Cloth.uasset IS a UMaterial, and it is fully wired: BaseColor
	 * T_GNCloth_BaseColor_Dark, plus T_GNCloth_Normal and T_GNCloth_ORM, on MSM_CLOTH
	 * (measured in _staging/w74_mat_facts.json). It is also already the material on the
	 * skeletal mesh's cloth slot. So a real, textured, cookable game material existed the
	 * whole time; the engine editor material was chosen in preference to it.
	 *
	 * Two consequences worth keeping in view:
	 *   * An editor-only material does not cook. In a packaged build the slot resolves to
	 *     nothing and the cloth falls back further -- so this was not merely an ugly editor
	 *     preview, it was the shipped build as well.
	 *   * The engine fallback is still reachable deliberately, for a cloth asset being
	 *     previewed with no game material, but it must never be the default for a shipped
	 *     character. Passing it explicitly is the way to get it.
	 */
	static FSoftObjectPath DefaultClothRenderMaterialPath()
	{
		return FSoftObjectPath(TEXT("/Game/GN_Character/GN_Cloth.GN_Cloth"));
	}

	/**
	 * Populate the render group (RenderPatterns / RenderVertices / RenderFaces) from the
	 * authored sim mesh, using the engine's own writer.
	 *
	 * ⛔⛔ ORDERING IS LOAD-BEARING. THIS MUST RUN BEFORE STAGE [7.5] AND BEFORE
	 * SetClothCollections. Two engine lines make every other position fatal, and they fail in
	 * two DIFFERENT ways, which is why neither is obvious from the other:
	 *
	 *   (a) ClothGeometryTools.cpp:624-627 -- CopySimMeshToRenderMesh ENDS by calling
	 *         BindMeshToRootBone(ClothCollection, bBindSimMesh=false, bBindRenderMesh=true)
	 *       whose render half, :844-855, is
	 *         BoneIndices[VertexIndex] = { 0 };  BoneWeights[VertexIndex] = { 1.0f };
	 *       on EVERY render vertex, at :852-853. So running this stage AFTER [7.5] does not
	 *       merely overwrite the good transfer -- it RE-CREATES D4, byte-for-byte, on the
	 *       render mesh, and every count still looks correct. ClothingAssetToClothAssetExporter
	 *       .cpp:164-165 knows this and passes bBindRenderMesh=false *before* calling in.
	 *       Run [7.4] first and let [7.5]'s render branch overwrite :627's output.
	 *
	 *   (b) ClothAsset.cpp:551-561 -- inside SetClothCollections. HasValidSkinweights on a
	 *       POPULATED-but-unskinned render group returns FALSE (ClothAsset.cpp:54 rejects
	 *       `!BoneIndices[Index].Num()`), so :559 fires ensureAlwaysMsgf and :561 calls
	 *       BindMeshToRootBone. So running this stage AFTER SetClothCollections with the
	 *       weights not yet written also produces D4 on the render mesh.
	 *
	 * The two states are inverted, which is the whole trap:
	 *       absent render group  -> HasValidSkinweights VACUOUSLY true (:52 loop runs zero
	 *                                times, :67 returns true) -> :559 does NOT fire -> 0 render
	 *                                verts, test red, nothing renders, no log line anywhere.
	 *       present + skinned    -> true -> :552 does not fire -> correct.
	 *       present + unskinned  -> false -> :552 FIRES -> welded to bone 0.
	 * The middle row is the only safe one, and it requires [7.4] BEFORE [7.5] BEFORE
	 * SetClothCollections. That is why the caller's failure path is a HARD STOP (Empty +
	 * return) rather than Fail-and-continue: continuing past a half-built render group is how
	 * you get D4 instead of an honest error.
	 *
	 * @param Cloth            the facade already wrapping `Collection`
	 * @param Collection       the raw TSharedRef. ⛔ Cloth.GetClothCollection() is PRIVATE
	 *        (CollectionClothFacade.h:495 `private:`, :499 the accessor, reachable only by the
	 *        five friends at :501-503), so the facade cannot be asked for it -- the caller
	 *        already holds the TSharedRef at its MakeShared, and that is what gets passed.
	 * @param RenderMaterialPathName  stored on the render pattern
	 *        (CollectionClothRenderPatternFacade.cpp:274-277). MUST BE LOADABLE; see
	 *        DefaultClothRenderMaterialPath's comment for the whole material contract.
	 * @return false with the reason in OutError. Never true on a partial render group.
	 */
	// Spelled out in full, like every other facade in this file: `using namespace
	// UE::Chaos::ClothAsset;` lives in the BODY below and a parameter list is in the
	// declaration scope that precedes it, so the unqualified name is C2065 here.
	static bool BuildRenderGroupFromSimMesh(
		UE::Chaos::ClothAsset::FCollectionClothFacade& Cloth,
		const TSharedRef<FManagedArrayCollection>& Collection,
		const FSoftObjectPath& RenderMaterialPathName,
		FString& OutError)
	{
		using namespace UE::Chaos::ClothAsset;

		// The material contract, checked HERE rather than discovered later as a null slot.
		// ClothAsset.cpp:500 keeps the array the right length even when TryLoad() fails, so a
		// dead path is a count-matching null material, i.e. invisible to every count-based
		// assertion this file owns.
		UMaterialInterface* const Material =
			Cast<UMaterialInterface>(RenderMaterialPathName.TryLoad());
		if (Material == nullptr)
		{
			OutError = FString::Printf(
				TEXT("render material '%s' did not load. Build stores this path on the render ")
				TEXT("pattern (ClothGeometryTools.cpp:543) and TryLoad()s it into the asset at ")
				TEXT("ClothAsset.cpp:494; :500 still emits a slot when the load fails, so a dead ")
				TEXT("path yields a NULL material of the CORRECT count -- which every count-based ")
				TEXT("check passes. Refusing to build rather than producing that."),
				*RenderMaterialPathName.ToString());
			return false;
		}

		// Idempotence. DeleteRenderMesh is ClothGeometryTools.cpp:485-489 and is just
		// SetNumRenderPatterns(0). It is NOT required -- :537 overwrites the count anyway --
		// but calling it makes this function safe to run twice, and it MUST be before
		// CopySimMeshToRenderMesh, never between the two.
		FClothGeometryTools::DeleteRenderMesh(Collection);

		const int32 ExpectVerts = Cloth.GetNumSimVertices2D();
		const int32 ExpectFaces = Cloth.GetNumSimFaces();
		if (ExpectVerts <= 0 || ExpectFaces <= 0)
		{
			// CopySimMeshToRenderMesh is void and reads :539/:538 to size every render array.
			// On a zero sim mesh it would write a render group with 0 of everything, which is
			// indistinguishable from the state this stage exists to leave behind.
			OutError = FString::Printf(
				TEXT("the sim mesh is %d vertices 2D / %d faces. ClothGeometryTools.cpp:538-539 ")
				TEXT("sizes the ENTIRE render group from those two numbers, so calling the writer ")
				TEXT("now would reproduce exactly the empty render group this stage fixes."),
				ExpectVerts, ExpectFaces);
			return false;
		}

		// The engine's writer. bSingleRenderPattern=true is what
		// UChaosClothAsset::CopySimMeshToRenderMesh passes (ClothAsset.cpp:807), and it is
		// what makes :536 produce 1 pattern rather than GetNumSimPatterns().
		constexpr bool bSingleRenderPattern = true;
		FClothGeometryTools::CopySimMeshToRenderMesh(Collection, RenderMaterialPathName,
		                                              bSingleRenderPattern);

		// ---- VERIFY. The engine function returns void and reports nothing, so every
		// ---- acceptance check is written by hand on the far side of it.
		const FCollectionClothConstFacade Check(Collection);
		const int32 GotPatterns = Check.GetNumRenderPatterns();
		const int32 GotVerts = Check.GetNumRenderVertices();
		const int32 GotFaces = Check.GetNumRenderFaces();
		// :544/:545 copy these verbatim when bSingleRenderPattern is true. Asserting the
		// CONTRACT and not just the numbers means a regression in the sim sheet is caught as a
		// contract break rather than as two silently-changing counts.
		if (GotPatterns != 1 || GotVerts != ExpectVerts || GotFaces != ExpectFaces)
		{
			OutError = FString::Printf(
				TEXT("after CopySimMeshToRenderMesh the group is %d patterns / %d vertices / %d ")
				TEXT("faces, expected 1 / %d / %d. The counts come from GetNumSimVertices2D() and ")
				TEXT("GetNumSimFaces() at ClothGeometryTools.cpp:538-539 and are copied verbatim ")
				TEXT("at :544-545, so a mismatch means the writer did not run to completion."),
				GotPatterns, GotVerts, GotFaces, ExpectVerts, ExpectFaces);
			return false;
		}
		if (!Check.HasValidRenderData())
		{
			OutError = TEXT("HasValidRenderData() is still false after the writer ran. ")
				TEXT("CollectionClothFacade.cpp:37-43 also requires IsValid(), so this is the ")
				TEXT("schema rather than the arrays.");
			return false;
		}
		if (!FClothGeometryTools::HasRenderMesh(Collection))
		{
			OutError = TEXT("FClothGeometryTools::HasRenderMesh is false even though the counts ")
				TEXT("are right (ClothGeometryTools.cpp:479-483). Two different readers of the ")
				TEXT("same arrays disagreeing is a finding about the extents, not a tolerance.");
			return false;
		}

		// Every render vertex must arrive with a NON-EMPTY bone array. ⛔ It will arrive
		// ROOT-BOUND -- :627 binds it and only stage [7.5], which runs AFTER this one,
		// replaces that with the real transfer. So this check asserts non-emptiness, which is
		// what feeds ClothAsset.cpp:557-558, and deliberately does NOT assert non-degeneracy
		// here: asserting that here would fail on correct code.
		//
		// Empty is the state that trips the engine: ClothAsset.cpp:54 rejects
		// `!BoneIndices[Index].Num()`, :559 fires, :561 welds. Every array present and
		// populated is the precondition for [7.5] and for a silent pass at :559.
		const TConstArrayView<TArray<int32>> RenderIndices = Check.GetRenderBoneIndices();
		const TConstArrayView<TArray<float>> RenderWeights = Check.GetRenderBoneWeights();
		int32 EmptyEntries = 0;
		int32 StrideMismatch = 0;
		int32 RootBound = 0;
		const int32 Stride = FMath::Min3(GotVerts, RenderIndices.Num(), RenderWeights.Num());
		for (int32 VertexIndex = 0; VertexIndex < Stride; ++VertexIndex)
		{
			const TArray<int32>& Indices = RenderIndices[VertexIndex];
			const TArray<float>& Weights = RenderWeights[VertexIndex];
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
			if (Indices.Num() == 1 && Indices[0] == 0 &&
			    FMath::IsNearlyEqual(Weights[0], 1.0f, 1.e-4f))
			{
				++RootBound;
			}
		}
		if (RenderIndices.Num() != GotVerts || RenderWeights.Num() != GotVerts)
		{
			OutError = FString::Printf(
				TEXT("render bone arrays are %d indices / %d weights against %d render vertices. ")
				TEXT("ManagedArrayCollection.h:36-37 promises they agree, so this is a finding, ")
				TEXT("not a tolerance."), RenderIndices.Num(), RenderWeights.Num(), GotVerts);
			return false;
		}
		if (EmptyEntries > 0 || StrideMismatch > 0)
		{
			OutError = FString::Printf(
				TEXT("%d render vertices have an EMPTY bone array and %d have mismatched stride. ")
				TEXT("Empty is the D4 state: ClothAsset.cpp:54 returns false on it, :559 fires and ")
				TEXT(":554 welds the render mesh to bone 0. Refusing to continue."),
				EmptyEntries, StrideMismatch);
			return false;
		}

		// Zero-length tangents: REPORTED, NOT GATED. ClothGeometryTools.cpp:618-619 calls
		// Normalize() unguarded, and Normalize() on a zero FVector3f returns zero, with no log
		// and no assert. A vertex touched only by degenerate-UV triangles therefore ends up
		// with a zero tangent and nothing says so. That is a RENDER judgement (see
		// AGENTS.md 4.1) -- the count is a field assertion and the consequence is not, so the
		// count goes in the receipt and the render gate decides.
		int32 ZeroTangents = 0;
		const TConstArrayView<FVector3f> TangentU = Check.GetRenderTangentU();
		const TConstArrayView<FVector3f> TangentV = Check.GetRenderTangentV();
		for (int32 VertexIndex = 0; VertexIndex < GotVerts; ++VertexIndex)
		{
			if (TangentU.IsValidIndex(VertexIndex) && TangentV.IsValidIndex(VertexIndex) &&
			    TangentU[VertexIndex].IsNearlyZero() && TangentV[VertexIndex].IsNearlyZero())
			{
				++ZeroTangents;
			}
		}

		// The UV renormalisation and V-flip, :615-616. Proving the range is [0,1] shows that
		// block ran; the sim sheet's own u spans [0, 3.09] for the cylinder wrap, so a u that
		// came back above 1 would mean the divide never happened. Reported, not gated -- a
		// degenerate sheet legitimately produces an out-of-range corner.
		FVector2f MinUV(TNumericLimits<float>::Max());
		FVector2f MaxUV(TNumericLimits<float>::Lowest());
		const TConstArrayView<TArray<FVector2f>> UVs = Check.GetRenderUVs();
		for (int32 VertexIndex = 0; VertexIndex < GotVerts; ++VertexIndex)
		{
			if (!UVs.IsValidIndex(VertexIndex) || UVs[VertexIndex].IsEmpty())
			{
				continue;
			}
			MinUV = FVector2f::Min(MinUV, UVs[VertexIndex][0]);
			MaxUV = FVector2f::Max(MaxUV, UVs[VertexIndex][0]);
		}

		OutError = FString::Printf(
			TEXT("group=%d verts=%d faces=%d (from sim2D=%d simFaces=%d) zero_tangents=%d ")
			TEXT("root_bound_before_7_5=%d (expected: all of them -- ClothGeometryTools.cpp:852-853) ")
			TEXT("uv=[%.4f,%.4f]..[%.4f,%.4f] material=%s"),
			GotPatterns, GotVerts, GotFaces, ExpectVerts, ExpectFaces, ZeroTangents, RootBound,
			MinUV.X, MinUV.Y, MaxUV.X, MaxUV.Y, *Material->GetPathName());
		// NOTE: like TransferBodySkinWeightsToCloth, OutError carries a NON-FATAL report on
		// success. The bool is the verdict; the caller must surface this string either way or
		// it is a swallowed measurement.
		return true;
	}
}  // namespace GNClothAuthorPrivate

FGNClothAuthorResult UGNClothAuthorLibrary::CensusClothAsset(const FString& AssetPath)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = AssetPath;

	UObject* Raw = LoadObject<UObject>(nullptr, *AssetPath);
	if (!Raw)
	{
		// Quiet for the same reason as the cast below: a census pointed at a path that does
		// not exist is a census being USED, and FGNClothCensusFailsLoudlyOnAMaterial asserts
		// exactly that (GNClothAssetTests.cpp:553-561). The verdict is in the return value and
		// in stage 'load'; logging it at Error would fail the caller for asking the question.
		Empty(R, TEXT("load"), FString::Printf(TEXT("%s did not load"), *AssetPath),
		      /*bQuiet*/ true);
		return R;
	}
	{
		// ⛔ THIS NUMBER WAS A LITERAL 0.0f, so every receipt in this project has been
		// reporting "is_chaos_cloth_asset=0" beside the note "class=ChaosClothAsset" - an
		// instrument contradicting itself one field away, on the one question the whole
		// census exists to answer (FGNClothAssetIsNotAMaterialTest). A census that
		// hardcodes the answer to its own headline claim is AGENTS.md 3 trap 6: "matches
		// nothing" and "nothing is there" are the same sentence.
		TMap<FString, float> N;
		N.Add(TEXT("is_chaos_cloth_asset"),
		      Cast<UChaosClothAsset>(Raw) != nullptr ? 1.0f : 0.0f);
		Pass(R, TEXT("load"), N, AssetPath);
	}

	// The check that matters. A UChaosClothAsset with zero simulation models is an empty
	// shell: it saves, it opens, and it renders nothing. ClothAsset.h:169-172 --
	//   GetNumClothSimulationModels() const
	//   { return ClothSimulationModel.IsValid() ? 1 : 0; }
	UChaosClothAsset* Asset = Cast<UChaosClothAsset>(Raw);
	if (!Asset)
	{
		// ⛔ `Pass` HERE WAS A FALSE PASS, and it is why this stage went red for a week
		// with a message nobody could act on. A cast that did not happen was recorded as
		// a stage that PASSED, and the early return skipped the
		// `R.bPassed = R.Failures.IsEmpty()` normalisation at the bottom of this
		// function - so the caller got bPassed=false with an EMPTY Failures string.
		// That is the bare-False defect: a verdict with no reason, indistinguishable
		// from a crash. `Empty()` records the stage as failed AND states why, which is
		// what FGNClothCensusFailsLoudlyOnAMaterialTest actually asks for at
		// GNClothAssetTests.cpp:528-533.
		Empty(R, TEXT("cast"), FString::Printf(
			TEXT("%s is a %s, NOT a UChaosClothAsset. GN_Cloth.uasset is a UMaterial -- that "
			     "mistake is already in Content, and a census that passed it could not tell a "
			     "configured cloth asset from a file whose name merely starts with GN_Cloth."),
			*Raw->GetClass()->GetName(), *AssetPath),
			/*bQuiet*/ true);
		return R;
	}

	const int32 NumModels = Asset->GetNumClothSimulationModels();
	TMap<FString, float> N;
	N.Add(TEXT("num_simulation_models"), float(NumModels));
	N.Add(TEXT("num_collections"), float(ConstColls(Asset).Num()));
	Pass(R, TEXT("cast"), N, FString::Printf(TEXT("class=%s"), *Raw->GetClass()->GetName()));

	if (NumModels == 0)
	{
		Fail(R, FString::Printf(
			TEXT("%s is a UChaosClothAsset with 0 simulation models (ClothAsset.h:169-172). "
			     "It is an EMPTY SHELL: it will save and it will render nothing."),
			*AssetPath));
		return R;
	}

	// Walk the collections and measure. FCollectionClothConstFacade:
	//   HasValidSimulationData()  CollectionClothFacade.h:58
	//   HasValidRenderData()      CollectionClothFacade.h:61
	//   HasValidData()            CollectionClothFacade.h:64
	//   GetTetherReferenceLength() CollectionClothFacade.h:120
	//   GetWeightMapNames()        CollectionClothFacade.h:237
	const TArray<TSharedRef<const FManagedArrayCollection>>& Colls = ConstColls(Asset);
	int32 TotalTethers = 0;
	int32 TotalSimVerts = 0;
	bool bAllSimValid = true;
	bool bAllRenderValid = true;
	TArray<FString> WeightMapNames;

	for (const TSharedRef<const FManagedArrayCollection>& C : Colls)
	{
		UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
		bAllSimValid &= F.HasValidSimulationData();
		bAllRenderValid &= F.HasValidRenderData();
		TotalSimVerts += F.GetNumSimVertices3D();
		TotalTethers += F.GetTetherReferenceLength().Num();
		for (const FName& W : F.GetWeightMapNames())
		{
			WeightMapNames.AddUnique(W.ToString());
		}
	}

	TMap<FString, float> M;
	M.Add(TEXT("sim_verts"), float(TotalSimVerts));
	M.Add(TEXT("tethers"), float(TotalTethers));
	M.Add(TEXT("weight_maps"), float(WeightMapNames.Num()));
	M.Add(TEXT("sim_data_valid"), bAllSimValid ? 1.0f : 0.0f);
	M.Add(TEXT("render_data_valid"), bAllRenderValid ? 1.0f : 0.0f);
	Pass(R, TEXT("collections"), M, FString::Join(WeightMapNames, TEXT(",")));

	// ── [measure] THE ASSET'S OWN REST NUMBERS, IN CENTIMETRES ──────────────────────
	//
	// WHY THIS STAGE EXISTS. Every lever AROUND this asset has been swept and measured
	// inert while the cloak still tears into ribbons the moment simulation is switched on:
	// ClothMaxDistanceScale 1.0/0.5/0.2/0.0 (w203), ClothGeometryScale
	// 1.0/0.01/0.001/0.1/100 (w205), collision bodies removed in memory (w211), and a full
	// re-author through the proven w164 sequence (w209). None moved the picture.
	//
	// The one input nobody has read is the asset's OWN stored rest geometry. Three candidate
	// causes remain and they are distinguished by A SINGLE NUMBER:
	//   131 cm    the geometry is right, the solver is at fault
	//   1.31 cm   the x100 unit gate is lying (metres baked as centimetres)
	//   13100 cm  the x100 was applied twice
	// A receipt that cannot separate those three is not a diagnosis, so print all of them:
	// the sim sheet's AABB, the render group's AABB (a mismatch between the two is a mapping
	// fault, not a solver fault), and the tether reference lengths that are supposed to hold
	// the sheet to its animated rest pose.
	//
	// Reports, never gates. CensusClothAsset's verdict is consumed by
	// FGNClothCensusFailsLoudlyOnAMaterial and the cloth tests; adding a new failure branch
	// here would change their colour for a measurement they did not ask for.
	{
		const float Big = TNumericLimits<float>::Max();
		FVector3f SimMin(Big, Big, Big), SimMax(-Big, -Big, -Big);
		FVector3f RenMin(Big, Big, Big), RenMax(-Big, -Big, -Big);
		int32 SimCount = 0;
		int32 RenCount = 0;
		int32 TetheredVerts = 0;
		float TetherMin = Big;
		float TetherMax = 0.0f;
		// Skin-weight statistics. THIS IS THE SECOND HALF OF THE MEASUREMENT, and it is here
		// because of what the failure frame looks like rather than because of a theory: the
		// sheet is torn into tapered blades radiating from the body, which is the shape of
		// vertices being dragged toward DIFFERENT references, not the shape of generic solver
		// noise. If the cloth's own sim weights are empty, one-bone, or index a bone the
		// skeleton does not have, the animated reference pose is wrong and nothing about the
		// solver will ever save it.
		int32 SimEmptyWeights = 0;
		float SimWeightSumMin = Big;
		float SimWeightSumMax = 0.0f;
		int32 SimBoneMaxIndex = -1;
		TSet<int32> SimBones;
		int32 KinematicVerts = 0;
		int32 DynamicVerts = 0;
		/**
		 * ? ADDED 2026-11-14 (w226). Per-bone vertex histogram for the sim sheet.
		 *
		 * WHY A BONE COUNT CANNOT FIND THIS. `bones=16` and `maxidx=24` were both green while
		 * the sheet rendered blades metres long, because the defect is a SMALL SUBSET: the
		 * cloth author transfers weights through `FTransferBoneWeights` from the WHOLE body
		 * (see the `:1454` block), so a hem vertex whose nearest body triangle is a hand
		 * inherits that hand's weights and is carried a metre away by any animation. Both
		 * statistics above are invariant to that -- 16 bones is a plausible cape, and
		 * max-index 24 is also 24 whether the 24th vertex rides `jaw` or 2 000 ride it.
		 * A COUNT PER BONE separates "5 100 verts on spine_02, 40 on hand.L" from a correct
		 * "pelvis / spine_01..03 / neck / clavicles / thighs" distribution, so this is the
		 * statistic that can name the defect instead of gesturing at it.
		 */
		TMap<int32, int32> SimBoneVertexCount;
		TMap<int32, float> SimBoneMaxWeight;

		for (const TSharedRef<const FManagedArrayCollection>& C : Colls)
		{
			UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);

			const TConstArrayView<TArray<int32>> SimBoneIdx = F.GetSimBoneIndices();
			const TConstArrayView<TArray<float>> SimBoneW = F.GetSimBoneWeights();
			for (int32 VertexIndex = 0; VertexIndex < SimBoneIdx.Num(); ++VertexIndex)
			{
				const TArray<int32>& Idx = SimBoneIdx[VertexIndex];
				// A reference to a prvalue is still a copy (and one allocation per vertex at
				// that); the fallback is a shared empty array, not a constructed temporary.
				static const TArray<float> EmptyWeights;
				const TArray<float>& Wt =
					VertexIndex < SimBoneW.Num() ? SimBoneW[VertexIndex] : EmptyWeights;
				float Sum = 0.0f;
				for (int32 k = 0; k < Idx.Num(); ++k)
				{
					SimBones.Add(Idx[k]);
					SimBoneMaxIndex = FMath::Max(SimBoneMaxIndex, Idx[k]);
					if (k < Wt.Num())
					{
						Sum += Wt[k];
						if (Wt[k] > 0.01f)
						{
							++SimBoneVertexCount.FindOrAdd(Idx[k]);
							float& BoneMax = SimBoneMaxWeight.FindOrAdd(Idx[k], 0.0f);
							BoneMax = FMath::Max(BoneMax, Wt[k]);
						}
					}
				}
				if (Idx.IsEmpty())
				{
					++SimEmptyWeights;
				}
				SimWeightSumMin = FMath::Min(SimWeightSumMin, Sum);
				SimWeightSumMax = FMath::Max(SimWeightSumMax, Sum);
			}

			// The kinematic/dynamic split AS THE ENGINE RESOLVES IT: a vertex is kinematic when
			// its RESOLVED MaxDistance (Low + weight * (High - Low), ClothGeometryTools.cpp:
			// 1829-1832) is below KinematicDistanceThreshold = 0.1 cm (ClothTetherData.h:32).
			// The weight map alone holds ratios; comparing one to 0.1 is only that test while
			// the property range is (0..1). Printing the split rather than asserting it is the
			// point -- "512 of 5153 pinned" and "5120 pinned" are different cloth from one sheet.
			const FGNMaxDistanceRange MDRange = ReadMaxDistanceRangeCm(C);
			const TConstArrayView<float> MDMap = F.GetWeightMap(WeightMapMaxDistance);
			for (const float MaxDistValue : MDMap)
			{
				if (MDRange.ResolveCm(MaxDistValue) < 0.1f)
				{
					++KinematicVerts;
				}
				else
				{
					++DynamicVerts;
				}
			}

			const TConstArrayView<FVector3f> SimPos = F.GetSimPosition3D();
			for (const FVector3f& P : SimPos)
			{
				SimMin = FVector3f(FMath::Min(SimMin.X, P.X), FMath::Min(SimMin.Y, P.Y), FMath::Min(SimMin.Z, P.Z));
				SimMax = FVector3f(FMath::Max(SimMax.X, P.X), FMath::Max(SimMax.Y, P.Y), FMath::Max(SimMax.Z, P.Z));
				++SimCount;
			}

			const TConstArrayView<FVector3f> RenPos = F.GetRenderPosition();
			for (const FVector3f& P : RenPos)
			{
				RenMin = FVector3f(FMath::Min(RenMin.X, P.X), FMath::Min(RenMin.Y, P.Y), FMath::Min(RenMin.Z, P.Z));
				RenMax = FVector3f(FMath::Max(RenMax.X, P.X), FMath::Max(RenMax.Y, P.Y), FMath::Max(RenMax.Z, P.Z));
				++RenCount;
			}

			// TetherReferenceLength is per SIM VERTEX, not per tether: a value of 0 means
			// that vertex has no long-range constraint at all (which is the w98 defect this
			// project already fixed once, so it is worth re-measuring rather than assuming).
			const TConstArrayView<TArray<float>> TetherLens = F.GetTetherReferenceLength();
			for (const TArray<float>& Lens : TetherLens)
			{
				bool bAny = false;
				for (const float L : Lens)
				{
					if (L > 0.0f)
					{
						bAny = true;
						TetherMin = FMath::Min(TetherMin, L);
						TetherMax = FMath::Max(TetherMax, L);
					}
				}
				if (bAny)
				{
					++TetheredVerts;
				}
			}
		}

		TMap<FString, float> Q;
		Q.Add(TEXT("sim_verts_read"), float(SimCount));
		Q.Add(TEXT("render_verts_read"), float(RenCount));
		if (SimCount > 0)
		{
			Q.Add(TEXT("sim_span_x_cm"), SimMax.X - SimMin.X);
			Q.Add(TEXT("sim_span_y_cm"), SimMax.Y - SimMin.Y);
			Q.Add(TEXT("sim_span_z_cm"), SimMax.Z - SimMin.Z);
			Q.Add(TEXT("sim_span_max_cm"), FMath::Max3(SimMax.X - SimMin.X, SimMax.Y - SimMin.Y, SimMax.Z - SimMin.Z));
			Q.Add(TEXT("sim_min_z_cm"), SimMin.Z);
			Q.Add(TEXT("sim_max_z_cm"), SimMax.Z);
		}
		if (RenCount > 0)
		{
			Q.Add(TEXT("render_span_x_cm"), RenMax.X - RenMin.X);
			Q.Add(TEXT("render_span_y_cm"), RenMax.Y - RenMin.Y);
			Q.Add(TEXT("render_span_z_cm"), RenMax.Z - RenMin.Z);
			Q.Add(TEXT("render_span_max_cm"), FMath::Max3(RenMax.X - RenMin.X, RenMax.Y - RenMin.Y, RenMax.Z - RenMin.Z));
			Q.Add(TEXT("render_min_z_cm"), RenMin.Z);
			Q.Add(TEXT("render_max_z_cm"), RenMax.Z);
		}
		Q.Add(TEXT("tethered_sim_verts"), float(TetheredVerts));
		if (TetheredVerts > 0)
		{
			Q.Add(TEXT("tether_ref_min_cm"), TetherMin);
			Q.Add(TEXT("tether_ref_max_cm"), TetherMax);
		}
		Q.Add(TEXT("sim_empty_weights"), float(SimEmptyWeights));
		Q.Add(TEXT("sim_distinct_bones"), float(SimBones.Num()));
		Q.Add(TEXT("sim_bone_max_index"), float(SimBoneMaxIndex));
		if (SimCount > 0)
		{
			Q.Add(TEXT("sim_weight_sum_min"), SimWeightSumMin);
			Q.Add(TEXT("sim_weight_sum_max"), SimWeightSumMax);
		}
		Q.Add(TEXT("kinematic_verts"), float(KinematicVerts));
		Q.Add(TEXT("dynamic_verts"), float(DynamicVerts));

		// ---- [solver + fabric] the numbers the integrator runs on ---------------------------
		// The last question in this file that has never been asked FROM THE ASSET: do the
		// constants AuthorClothAsset writes (gravity -980.665, air damping 0.035, time step
		// 1/60, sub-steps 4 -- .cpp:162-165, written at :2456-2459) survive into the collection
		// the solver reads? The engine defaults are different and stingier: FDefaultSolver
		// (CollectionClothFacade.h:27-32) is SubSteps = 1 and TimeStep = 0.033f, and
		// FDefaultFabric (CollectionClothFabricFacade.h:11-26) is Damping 0.1 with Density 0.35.
		// "The writer intended" and "the solver reads" have been two different values in this
		// project before, so print the read-back instead of trusting the write.
		if (Colls.Num() > 0)
		{
			const TSharedRef<const FManagedArrayCollection>& C0 = Colls[0];
			UE::Chaos::ClothAsset::FCollectionClothConstFacade F0(C0);
			if (F0.HasSolverElement())
			{
				const FVector3f G = F0.GetSolverGravity();
				Q.Add(TEXT("solver_gravity_z"), G.Z);
				Q.Add(TEXT("solver_air_damping"), F0.GetSolverAirDamping());
				Q.Add(TEXT("solver_time_step"), F0.GetSolverTimeStep());
				Q.Add(TEXT("solver_sub_steps"), float(F0.GetSolverSubSteps()));
			}
			if (F0.GetNumFabrics() > 0)
			{
				const UE::Chaos::ClothAsset::FCollectionClothFabricConstFacade Fab = F0.GetFabric(0);
				const FVector3f Stretch = Fab.GetStretchStiffness().GetVectorDatas();
				const FVector3f Bend = Fab.GetBendingStiffness().GetVectorDatas();
				Q.Add(TEXT("fabric_density"), Fab.GetDensity());
				Q.Add(TEXT("fabric_damping"), Fab.GetDamping());
				Q.Add(TEXT("fabric_friction"), Fab.GetFriction());
				Q.Add(TEXT("fabric_stretch_weft"), Stretch.X);
				Q.Add(TEXT("fabric_stretch_warp"), Stretch.Y);
				Q.Add(TEXT("fabric_bending_weft"), Bend.X);
				Q.Add(TEXT("fabric_collision_thickness"), Fab.GetCollisionThickness());
				Q.Add(TEXT("fabric_layers"), float(Fab.GetLayer()));
			}
		}

		// The collection's reference bone is the space the solver runs in. It is printed
		// because it is the one binding-side input that is neither geometry nor weights: a
		// collection whose reference bone does not exist on the bound skeleton simulates in a
		// space the render mesh never uses, and no amount of constraint tuning repairs that.
		FString RefBone = TEXT("<none>");
		FString SolverRow = TEXT("<none>");
		for (const TSharedRef<const FManagedArrayCollection>& C : Colls)
		{
			UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
			const FName N2 = F.GetReferenceBoneName();
			if (RefBone == TEXT("<none>"))
			{
				RefBone = N2.IsNone() ? TEXT("<none>") : N2.ToString();
			}
			if (SolverRow == TEXT("<none>") && F.HasSolverElement() && F.GetNumFabrics() > 0)
			{
				const FVector3f G = F.GetSolverGravity();
				const UE::Chaos::ClothAsset::FCollectionClothFabricConstFacade Fab = F.GetFabric(0);
				const FVector3f Stretch = Fab.GetStretchStiffness().GetVectorDatas();
				SolverRow = FString::Printf(
					TEXT("gravity_z=%.1f air=%.4f dt=%.5f substeps=%d | density=%.3f damping=%.3f ")
					TEXT("friction=%.3f stretch=%.1f bend=%.1f thickness=%.3f layer=%d"),
					G.Z, F.GetSolverAirDamping(), F.GetSolverTimeStep(), F.GetSolverSubSteps(),
					Fab.GetDensity(), Fab.GetDamping(), Fab.GetFriction(), Stretch.X,
					Fab.GetBendingStiffness().GetVectorDatas().X, Fab.GetCollisionThickness(),
					Fab.GetLayer());
			}
		}

		// w226: resolve the per-bone histogram to NAMES and order it. Descending count then
		// ascending index, so the tail of the list is where a mis-attached limb shows up.
		FString BoneHistRow = TEXT("<none>");
		{
			const FReferenceSkeleton& BoneRefSkeleton = Asset->GetRefSkeleton();
			const TArray<FMeshBoneInfo>& RawBones = BoneRefSkeleton.GetRawRefBoneInfo();
			TArray<TPair<int32, int32>> Ordered;
			Ordered.Reserve(SimBoneVertexCount.Num());
			for (const TPair<int32, int32>& Pair : SimBoneVertexCount)
			{
				Ordered.Add(Pair);
			}
			Ordered.Sort([](const TPair<int32, int32>& A, const TPair<int32, int32>& B)
			{
				if (A.Value != B.Value)
				{
					return A.Value > B.Value;
				}
				return A.Key < B.Key;
			});
			TArray<FString> Parts;
			Parts.Reserve(Ordered.Num());
			for (const TPair<int32, int32>& Pair : Ordered)
			{
				const FString BoneName = RawBones.IsValidIndex(Pair.Key)
					? RawBones[Pair.Key].Name.ToString()
					: FString::Printf(TEXT("#%d"), Pair.Key);
				const float* BoneMaxWeight = SimBoneMaxWeight.Find(Pair.Key);
				Parts.Add(FString::Printf(TEXT("%s:%d@%.2f"), *BoneName, Pair.Value,
				                          BoneMaxWeight ? *BoneMaxWeight : 0.0f));
			}
			BoneHistRow = FString::Join(Parts, TEXT(","));
		}

		const FString Detail = FString::Printf(
			TEXT("sim[%d] x=%.3f y=%.3f z=%.3f .. x=%.3f y=%.3f z=%.3f | span=(%.3f, %.3f, %.3f) max=%.3f | ")
			TEXT("render[%d] span=(%.3f, %.3f, %.3f) max=%.3f z=%.3f..%.3f | tethers %d/%d ref=%.3f..%.3f | ")
			TEXT("skim empty=%d bones=%d maxidx=%d wsum=%.4f..%.4f | kinematic=%d dynamic=%d | refbone=%s | %s ")
			TEXT("| simbone_hist=[%s]"),
			SimCount,
			SimCount > 0 ? SimMin.X : 0.0f, SimCount > 0 ? SimMin.Y : 0.0f, SimCount > 0 ? SimMin.Z : 0.0f,
			SimCount > 0 ? SimMax.X : 0.0f, SimCount > 0 ? SimMax.Y : 0.0f, SimCount > 0 ? SimMax.Z : 0.0f,
			SimCount > 0 ? SimMax.X - SimMin.X : 0.0f,
			SimCount > 0 ? SimMax.Y - SimMin.Y : 0.0f,
			SimCount > 0 ? SimMax.Z - SimMin.Z : 0.0f,
			SimCount > 0 ? FMath::Max3(SimMax.X - SimMin.X, SimMax.Y - SimMin.Y, SimMax.Z - SimMin.Z) : 0.0f,
			RenCount,
			RenCount > 0 ? RenMax.X - RenMin.X : 0.0f,
			RenCount > 0 ? RenMax.Y - RenMin.Y : 0.0f,
			RenCount > 0 ? RenMax.Z - RenMin.Z : 0.0f,
			RenCount > 0 ? FMath::Max3(RenMax.X - RenMin.X, RenMax.Y - RenMin.Y, RenMax.Z - RenMin.Z) : 0.0f,
			RenCount > 0 ? RenMin.Z : 0.0f,
			RenCount > 0 ? RenMax.Z : 0.0f,
			TetheredVerts,
			TotalSimVerts,
			TetheredVerts > 0 ? TetherMin : 0.0f,
			TetheredVerts > 0 ? TetherMax : 0.0f,
			SimEmptyWeights,
			SimBones.Num(),
			SimBoneMaxIndex,
			SimCount > 0 ? SimWeightSumMin : 0.0f,
			SimCount > 0 ? SimWeightSumMax : 0.0f,
			KinematicVerts,
			DynamicVerts,
			*RefBone,
			*SolverRow,
			*BoneHistRow);
		Pass(R, TEXT("measure"), Q, Detail);
	}

	if (!bAllSimValid)
	{
		Fail(R, TEXT("HasValidSimulationData() is false on at least one collection "
		             "(CollectionClothFacade.h:58). The asset cannot simulate."));
	}
	if (WeightMapNames.IsEmpty())
	{
		Fail(R, TEXT("no weight maps. AddWeightMap is a no-op when the name already exists "
		             "(AddWeightMapNode.cpp:281), so check the NAME you asked for, not the call."));
	}
	if (!WeightMapNames.Contains(WeightMapMaxDistance.ToString()))
	{
		Fail(R, FString::Printf(
			TEXT("no '%s' weight map. ChaosClothConstraints.cpp:998-1002 returns early and "
			     "DISABLES the long-range constraint without a log when this map is missing "
			     "or its length != NumParticles. The cloth will simply have no tether."),
			*WeightMapMaxDistance.ToString()));
	}
	else
	{
		for (const TSharedRef<const FManagedArrayCollection>& C : Colls)
		{
			UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
			const TConstArrayView<float> MD = F.GetWeightMap(WeightMapMaxDistance);
			if (MD.Num() != F.GetNumSimVertices3D())
			{
				Fail(R, FString::Printf(
					TEXT("'%s' has %d entries, NumSimVertices3D is %d. Same silent-disable "
					     "as above, this time on size."),
					*WeightMapMaxDistance.ToString(), MD.Num(), F.GetNumSimVertices3D()));
			}
		}
	}

	R.bPassed = R.Failures.IsEmpty();
	return R;
}

/**
 * Point an EXISTING cloth asset's render material at a game material -- without
 * re-authoring the cloak.
 *
 * WHY THIS EXISTS RATHER THAN "just re-run AuthorClothAsset". The author rebuilds the
 * whole asset from the sim sheet, and its bind chain (stages [7.4]/[7.5], the D4 skinweight
 * audit, SetClothCollections) is the most delicate sequence in this module. A material is
 * one soft path per render pattern. Re-deriving 4,586 skinned vertices to change one string
 * is a blast radius that buys nothing.
 *
 * Neither of the two obvious shortcuts works, and both were measured this session:
 *   * Setting the asset's Materials array directly is a NO-OP, silently. UChaosClothAsset
 *     ::Build (ClothAsset.cpp:447-449) does GetMaterials().Reset() and repopulates from the
 *     COLLECTION's per-pattern RenderMaterialSoftObjectPathName (:487-502, TryLoad at :494).
 *     From Python the reflected `materials` property accepts the write, reads back the OLD
 *     value, and reports no error (_staging/w74_cloth_mat_fix.json: method 1 applied,
 *     after == before, fixed=false). That is the bare-False shape this file keeps rejecting.
 *   * Writing only the pattern path without Build leaves the asset's Materials array stale,
 *     because that array is Build's output, not its input.
 *
 * So this function does exactly the two halves Build needs: write the path on every render
 * pattern of every collection, then Build from an OWNED copy of the collection array.
 *
 * THE OWNED-COPY RULE IS NOT CEREMONY. See the long note in AuthorClothAsset at the
 * SetClothCollections call: `Build(ConstColls(Asset), ...)` aliases the asset's own member
 * array, and Build's `OutClothCollections.Reset()` (ClothAsset.cpp:445) empties the array
 * its own LOD loop then iterates -- zero iterations, an empty collection, a save that
 * writes 5,279 bytes, and every count-based gate still green. Handing Build a separate
 * array of the same shared refs is what makes its loop run.
 *
 * Refuses to save unless the material is verifiable on the far side of Build: a path that
 * does not resolve still yields a slot of the right count (ClothAsset.cpp:500), which is a
 * NULL material, which is invisible to every count. The read-back below is the only thing
 * that sees the difference between "one material" and "one material I chose".
 */
FGNClothAuthorResult UGNClothAuthorLibrary::SetClothRenderMaterial(
	const FString& AssetPath, const FString& MaterialPath)
{
	using namespace GNClothAuthorPrivate;
	using namespace UE::Chaos::ClothAsset;

	FGNClothAuthorResult R;
	R.AssetPath = AssetPath;

	UObject* const Raw = LoadObject<UObject>(nullptr, *AssetPath);
	UChaosClothAsset* const Asset = Cast<UChaosClothAsset>(Raw);
	if (Asset == nullptr)
	{
		// The wrong-way-round case is called out by name because it is the one this project
		// has already made: GN_Cloth is a UMaterial, and pointing a cloth call at it (or at a
		// material path where an asset path belongs) must say so rather than fail generically.
		Empty(R, TEXT("load"), FString::Printf(
			TEXT("'%s' did not load as a UChaosClothAsset (got %s). Note GN_Cloth is a ")
			TEXT("UMATERIAL, not a cloth asset -- pass it as MaterialPath, not AssetPath."),
			*AssetPath, Raw != nullptr ? *Raw->GetClass()->GetName() : TEXT("null")));
		return R;
	}

	UMaterialInterface* const Material =
		Cast<UMaterialInterface>(LoadObject<UObject>(nullptr, *MaterialPath));
	if (Material == nullptr)
	{
		Fail(R, FString::Printf(
			TEXT("material '%s' did not load. Build() stores this path on the render pattern ")
			TEXT("(ClothGeometryTools.cpp:543) and TryLoad()s it into the asset at ")
			TEXT("ClothAsset.cpp:494; :500 still emits a slot when the load fails, so a dead ")
			TEXT("path yields a NULL material of the CORRECT count -- which every count-based ")
			TEXT("check passes. Refusing to write it."),
			*MaterialPath));
		return R;
	}

	const FSoftObjectPath NewMaterialPath(Material);

	// A COPY of the array. The collection objects are shared with the asset on purpose --
	// that is what makes the write land -- but the ARRAY must be private so Build's Reset
	// on the asset's own member cannot reach it (see the function comment).
	TArray<TSharedRef<const FManagedArrayCollection>> OwnedColls = ConstColls(Asset);
	if (OwnedColls.Num() == 0)
	{
		Fail(R, TEXT("the cloth asset holds ZERO collections. There is no render pattern to ")
		        TEXT("write a material onto, and Build would have nothing to build from."));
		return R;
	}

	int32 CollectionsTouched = 0;
	int32 PatternsWritten = 0;
	for (const TSharedRef<const FManagedArrayCollection>& Coll : OwnedColls)
	{
		// The facade requires a non-const collection; the data IS the asset's own mutable
		// collection, reached through a const-ref array. This is the same object, not a copy.
		const TSharedRef<FManagedArrayCollection> Mutable =
			ConstCastSharedRef<FManagedArrayCollection>(Coll);
		FCollectionClothFacade Cloth(Mutable);
		if (Cloth.GetNumRenderPatterns() <= 0)
		{
			continue;
		}
		TArrayView<FSoftObjectPath> Paths = Cloth.GetRenderMaterialSoftObjectPathName();
		for (FSoftObjectPath& P : Paths)
		{
			P = NewMaterialPath;
			++PatternsWritten;
		}
		++CollectionsTouched;
	}

	{
		TMap<FString, float> N;
		N.Add(TEXT("collections"), float(OwnedColls.Num()));
		N.Add(TEXT("collections_with_patterns"), float(CollectionsTouched));
		N.Add(TEXT("render_materials_written"), float(PatternsWritten));
		Pass(R, TEXT("write"), N, NewMaterialPath.ToString());
	}

	if (PatternsWritten <= 0)
	{
		Fail(R, TEXT("no render pattern existed to write on. The render group would have to be ")
		        TEXT("rebuilt from the sim mesh (stage [7.4]) before a material can be set."));
		return R;
	}

	// ---- BUILD. This is the half that turns the pattern path into Asset->GetMaterials().
	FText ErrorText;
	FText VerboseText;
	Asset->Build(OwnedColls, nullptr, &ErrorText, &VerboseText);
	if (!ErrorText.IsEmpty())
	{
		Fail(R, FString::Printf(TEXT("UChaosClothAsset::Build reported: %s"),
		                        *ErrorText.ToString()));
		return R;
	}

	// ---- READ BACK OFF THE ASSET. Build is the only consumer that matters: the array it
	// ---- leaves behind is the one the renderer indexes. Checking my own input instead
	// ---- would verify the write, not the result.
	const TArray<FSkeletalMaterial>& Mats = Asset->GetMaterials();
	int32 Matches = 0;
	TArray<FString> Got;
	for (const FSkeletalMaterial& M : Mats)
	{
		FString Path = TEXT("<NULL>");
		if (M.MaterialInterface != nullptr)
		{
			if (M.MaterialInterface->GetPathName() == Material->GetPathName())
			{
				++Matches;
			}
			Path = M.MaterialInterface->GetPathName();
		}
		Got.Add(Path);
	}
	{
		TMap<FString, float> N;
		N.Add(TEXT("num_materials"), float(Mats.Num()));
		N.Add(TEXT("matching_target"), float(Matches));
		Pass(R, TEXT("material_readback"), N, FString::Join(Got, TEXT(" | ")));
	}

	if (Matches <= 0)
	{
		Fail(R, FString::Printf(
			TEXT("Build left NO material equal to '%s' on the asset (%d slots: %s). This is ")
			TEXT("the silent shape: a count-correct array of the wrong material. Refusing to ")
			TEXT("save."),
			*Material->GetPathName(), Mats.Num(), *FString::Join(Got, TEXT(" | "))));
		return R;
	}

	// ---- SAVE, then report the bytes. The size is the cheap probe that caught the empty
	// ---- collection (5,279 B) in this file's history; it costs one stat() and it is the
	// ---- only number that comes from DISK rather than from the object.
	UPackage* const Package = Asset->GetOutermost();
	const FString Pkg = FPackageName::LongPackageNameToFilename(
		Package->GetName(), FPackageName::GetAssetPackageExtension());
	const int32 BytesBefore = IFileManager::Get().FileSize(*Pkg);
	Package->MarkPackageDirty();
	FSavePackageArgs SaveArgs;
	SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
	SaveArgs.SaveFlags = SAVE_NoError;
	const bool bSaved = UPackage::SavePackage(Package, Asset, *Pkg, SaveArgs);
	{
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		N.Add(TEXT("file_bytes_before"), float(BytesBefore));
		N.Add(TEXT("file_bytes_after"),
		      bSaved ? float(IFileManager::Get().FileSize(*Pkg)) : 0.0f);
		Pass(R, TEXT("save"), N, Pkg);
	}
	if (!bSaved)
	{
		Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *Pkg));
		return R;
	}

	R.bPassed = R.Failures.IsEmpty();
	return R;
}

/**
 * Repair the SOLVER CONSTRAINTS of an existing cloth asset, in place.
 *
 * WHY THIS EXISTS RATHER THAN "just re-run AuthorClothAsset". The author rebuilds the whole
 * asset from the sim sheet, and its bind chain (stages [7.4]/[7.5], the D4 skinweight audit,
 * SetClothCollections) is the most delicate sequence in this module -- the same reason
 * SetClothRenderMaterial exists. The 100x bone-scale bind chain was repaired on 2026-11-06
 * (commit 626d964) and re-deriving it to add two properties would be a blast radius that buys
 * nothing. The two halves that matter here -- which vertices are kinematic and how the tethers
 * hang off them -- are functions of the weight map and the rest pose, both of which are
 * already in the collection.
 *
 * WHAT IT FIXES, in one sentence: the shipped asset carried a MaxDistance WEIGHT MAP and none
 * of the three solver PROPERTIES that make the engine read it, so the max-distance clamp was
 * never created and every authored tether was inert -- and the tethers it did carry were
 * self-attachments on the collar. The full derivation, with the engine call sites, is in the
 * comment block above ApplySimulationConstraints().
 *
 * The mutation is idempotent (EnsureWeighted looks the key up before adding; the tether arrays
 * are cleared before regeneration), so running it twice is safe and the second run's receipt
 * is a re-measurement rather than a second application.
 *
 * Refuses to save when any stage fails, and verifies on Asset->GetClothCollections() AFTER
 * Build -- because Build copies the input collection into a NEW FManagedArrayCollection
 * (ClothAsset.cpp:429-500), and a write that did not survive Build is a write that never
 * reached the solver.
 */
FGNClothAuthorResult UGNClothAuthorLibrary::RepairClothSimConstraints(
	const FString& AssetPath, float HemMaxDistanceCm)
{
	using namespace GNClothAuthorPrivate;
	using namespace UE::Chaos::ClothAsset;

	FGNClothAuthorResult R;
	R.AssetPath = AssetPath;

	UObject* const Raw = LoadObject<UObject>(nullptr, *AssetPath);
	UChaosClothAsset* const Asset = Cast<UChaosClothAsset>(Raw);
	if (Asset == nullptr)
	{
		Empty(R, TEXT("load"), FString::Printf(
			TEXT("'%s' did not load as a UChaosClothAsset (got %s)."),
			*AssetPath, Raw != nullptr ? *Raw->GetClass()->GetName() : TEXT("null")));
		return R;
	}

	// A COPY of the array, for the reason spelled out above SetClothRenderMaterial: Build's
	// OutClothCollections.Reset() (ClothAsset.cpp:445) empties the array it is handed, so
	// passing ConstColls(Asset) makes its own LOD loop run zero times.
	TArray<TSharedRef<const FManagedArrayCollection>> OwnedColls = ConstColls(Asset);
	if (OwnedColls.IsEmpty())
	{
		Empty(R, TEXT("collections"), TEXT("the asset holds no cloth collections"));
		return R;
	}

	// ---- BEFORE. The receipt has to be able to say what was wrong, not only that it is now
	// ---- right: "3 properties present" after a repair is unreadable without the number that
	// ---- preceded it, and a later reader has no way to tell a fix from a no-op.
	{
		int32 LodsWithMaxD = 0;
		int32 LodsWithTetherStiffness = 0;
		int32 LodsWithTetherScale = 0;
		int32 Verts = 0;
		int32 Tethers = 0;
		int32 SelfTethers = 0;
		for (const TSharedRef<const FManagedArrayCollection>& Lod : OwnedColls)
		{
			const FCollectionClothConstFacade C(Lod);
			const ::Chaos::Softs::FCollectionPropertyConstFacade P(Lod);
			Verts += C.GetNumSimVertices3D();
			LodsWithMaxD += P.IsEnabled(FName(TEXT("MaxDistance"))) ? 1 : 0;
			LodsWithTetherStiffness += P.IsEnabled(FName(TEXT("TetherStiffness"))) ? 1 : 0;
			LodsWithTetherScale += P.IsEnabled(FName(TEXT("TetherScale"))) ? 1 : 0;
			const TConstArrayView<TArray<int32>> Idx = C.GetTetherKinematicIndex();
			for (int32 i = 0; i < Idx.Num(); ++i)
			{
				Tethers += Idx[i].Num();
				for (int32 k = 0; k < Idx[i].Num(); ++k)
				{
					SelfTethers += (Idx[i][k] == i) ? 1 : 0;
				}
			}
		}
		TMap<FString, float> N;
		N.Add(TEXT("lods"), float(OwnedColls.Num()));
		N.Add(TEXT("sim_verts"), float(Verts));
		N.Add(TEXT("lods_maxdistance_enabled"), float(LodsWithMaxD));
		N.Add(TEXT("lods_tetherstiffness_enabled"), float(LodsWithTetherStiffness));
		N.Add(TEXT("lods_tetherscale_enabled"), float(LodsWithTetherScale));
		N.Add(TEXT("tethers"), float(Tethers));
		N.Add(TEXT("self_tethers"), float(SelfTethers));
		Pass(R, TEXT("before"), N,
		     FString::Printf(TEXT("%d/%d lod(s) had MaxDistance enabled, %d/%d had "
		                          "TetherStiffness, %d tethers of which %d were "
		                          "self-attachments"),
		                     LodsWithMaxD, OwnedColls.Num(), LodsWithTetherStiffness,
		                     OwnedColls.Num(), Tethers, SelfTethers));
	}


	// The collection OBJECTS stay shared with the asset -- that is what makes the write land.
	// Only the array is private.
	for (int32 LodIndex = 0; LodIndex < OwnedColls.Num(); ++LodIndex)
	{
		TSharedRef<FManagedArrayCollection> Mutable =
			ConstCastSharedRef<FManagedArrayCollection>(OwnedColls[LodIndex]);
		const FString Stage = FString::Printf(TEXT("lod%d"), LodIndex);
		ApplySimulationConstraints(Mutable, R, Stage, HemMaxDistanceCm);
	}
	if (!R.Failures.IsEmpty())
	{
		// Do not Build and do not save a half-repaired asset: a saved asset whose property
		// group is right but whose tethers are missing would pass the property check below
		// and still sail.
		return R;
	}

	// ---- BUILD. This is the half that turns the collection into the asset's collections.
	FText ErrorText;
	FText VerboseText;
	Asset->Build(OwnedColls, nullptr, &ErrorText, &VerboseText);
	if (!ErrorText.IsEmpty())
	{
		Fail(R, FString::Printf(TEXT("UChaosClothAsset::Build reported: %s"),
		                        *ErrorText.ToString()));
		return R;
	}

	// ---- READ BACK OFF THE ASSET. The collections Build leaves behind are NEW objects
	// ---- (ClothAsset.cpp:455-460), so this is a check of the shipped data, not of my input.
	{
		const TArray<TSharedRef<const FManagedArrayCollection>>& After = ConstColls(Asset);
		int32 NumVerified = 0;
		for (int32 LodIndex = 0; LodIndex < After.Num(); ++LodIndex)
		{
			const FString Stage = FString::Printf(TEXT("lod%d"), LodIndex);
			if (VerifySimulationConstraints(After[LodIndex], R, Stage, HemMaxDistanceCm))
			{
				++NumVerified;
			}
		}
		TMap<FString, float> N;
		N.Add(TEXT("lods"), float(After.Num()));
		N.Add(TEXT("lods_verified"), float(NumVerified));
		Pass(R, TEXT("readback"), N,
		     TEXT("verification ran on Asset->GetClothCollections(), i.e. after Build"));
		if (NumVerified != After.Num())
		{
			Fail(R, FString::Printf(
				TEXT("%d of %d collections did not carry the constraints through Build. "
				     "Refusing to save."), After.Num() - NumVerified, After.Num()));
			return R;
		}
	}

	// ---- SAVE, then report the bytes. The size is the cheap probe that caught the empty
	// ---- collection (5,279 B) in this file's history; it costs one stat() and it is the
	// ---- only number that comes from DISK rather than from the object.
	UPackage* const Package = Asset->GetOutermost();
	const FString Pkg = FPackageName::LongPackageNameToFilename(
		Package->GetName(), FPackageName::GetAssetPackageExtension());
	const int32 BytesBefore = IFileManager::Get().FileSize(*Pkg);
	Package->MarkPackageDirty();
	FSavePackageArgs SaveArgs;
	SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
	SaveArgs.SaveFlags = SAVE_NoError;
	const bool bSaved = UPackage::SavePackage(Package, Asset, *Pkg, SaveArgs);
	{
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		N.Add(TEXT("file_bytes_before"), float(BytesBefore));
		N.Add(TEXT("file_bytes_after"),
		      bSaved ? float(IFileManager::Get().FileSize(*Pkg)) : 0.0f);
		Pass(R, TEXT("save"), N, Pkg);
	}
	if (!bSaved)
	{
		Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *Pkg));
		return R;
	}

	R.bPassed = R.Failures.IsEmpty();
	return R;
}

FGNClothAuthorResult UGNClothAuthorLibrary::ConfigureClothSolver(const FString& AssetPath)
{
	using namespace GNClothAuthorPrivate;
	using namespace UE::Chaos::ClothAsset;

	FGNClothAuthorResult R;
	R.AssetPath = AssetPath;

	UObject* const Raw = LoadObject<UObject>(nullptr, *AssetPath);
	UChaosClothAsset* const Asset = Cast<UChaosClothAsset>(Raw);
	if (Asset == nullptr)
	{
		Empty(R, TEXT("load"), FString::Printf(
			TEXT("'%s' did not load as a UChaosClothAsset (got %s)."),
			*AssetPath, Raw != nullptr ? *Raw->GetClass()->GetName() : TEXT("null")));
		return R;
	}

	// A census BEFORE indexing anything: an asset with zero collections made the `[0]` in the
	// receipt block an unchecked TArray read, which is UB rather than a diagnostic (w99 RV01-02).
	const TArray<TSharedRef<const FManagedArrayCollection>>& BeforeColls = ConstColls(Asset);
	if (BeforeColls.IsEmpty())
	{
		Empty(R, TEXT("collections"), TEXT("the asset holds no cloth collections"));
		return R;
	}

	// ---- BEFORE -- so a later reader can tell a fix from a no-op -----------------------------
	{
		const FCollectionClothConstFacade C(BeforeColls[0]);
		const ::Chaos::Softs::FCollectionPropertyConstFacade P(BeforeColls[0]);
		const int32 BeforeNumSubsteps = P.GetValue<int32>(FName(TEXT("NumSubsteps")), -1);
		TMap<FString, float> N;
		N.Add(TEXT("before_time_step"), C.GetSolverTimeStep());
		N.Add(TEXT("before_sub_steps"), float(C.GetSolverSubSteps()));
		N.Add(TEXT("before_num_substeps_property"), float(BeforeNumSubsteps));
		Pass(R, TEXT("before"), N, FString::Printf(
			TEXT("legacy dt=%.5f substeps=%d; runtime 'NumSubsteps'=%d "
			     "(engine defaults: dt=0.03300 substeps=1)"),
			C.GetSolverTimeStep(), C.GetSolverSubSteps(), BeforeNumSubsteps));
	}

	// ---- WRITE INTO THE ASSET'S OWN COLLECTIONS, THEN REBUILD THE MODEL ---------------------
	// ⛔ NOT "write, then Build()": Build allocates NEW collections and its Initialize() only
	// copies the solver group when the input passes `IsValid(Solvers) && HasSolverElement()`
	// (CollectionClothFacade.cpp:748). Measured 2026-11-14: the write landed on the input
	// ([dt=0.01667 sub=4]) and the asset read [dt=0.03300 sub=1] straight after. ApplySolverToAsset()
	// carries the full derivation, inverts the order, and re-runs Build only to rebuild the model.
	if (!ApplySolverToAsset(Asset, R, TEXT("asset"), /*bRebuildSimulationModel=*/true))
	{
		// Do not save: a solver group that did not survive is saved as "configured" and then
		// simulates at the engine defaults again -- which is precisely how this defect hid.
		return R;
	}

	// ---- SAVE + the byte count that comes from DISK rather than from the object --------------
	UPackage* const Package = Asset->GetOutermost();
	const FString Pkg = FPackageName::LongPackageNameToFilename(
		Package->GetName(), FPackageName::GetAssetPackageExtension());
	const int32 BytesBefore = IFileManager::Get().FileSize(*Pkg);
	Package->MarkPackageDirty();
	FSavePackageArgs SaveArgs;
	SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
	SaveArgs.SaveFlags = SAVE_NoError;
	const bool bSaved = UPackage::SavePackage(Package, Asset, *Pkg, SaveArgs);
	{
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		N.Add(TEXT("file_bytes_before"), float(BytesBefore));
		N.Add(TEXT("file_bytes_after"),
		      bSaved ? float(IFileManager::Get().FileSize(*Pkg)) : 0.0f);
		Pass(R, TEXT("save"), N, Pkg);
	}
	if (!bSaved)
	{
		Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *Pkg));
		return R;
	}

	R.bPassed = R.Failures.IsEmpty();
	return R;
}

/**
 * ? ADDED 2026-11-14 (w226). Re-run the skin-weight transfer on an EXISTING cloak against the
 * GARMENT surface only, and refuse to save unless the hem stops riding the legs.
 *
 * WHY A SEPARATE ENTRY POINT INSTEAD OF RE-AUTHORING. `AuthorClothAsset` would also produce the
 * corrected weights, because the fix lives inside `TransferBodySkinWeightsToCloth` and therefore
 * applies to both. But a full re-author rebuilds the sheet, the render group, the materials, the
 * solver configuration and the MaxDistance budget, and the last measured re-author (w209) landed
 * the asset BACK at the exploded state and needed w214 + w223 to be re-applied by hand. This
 * function touches exactly the two weight arrays the defect lives in and nothing else, so the
 * solver (dt 0.01667 / 4 substeps) and the retuned MaxDistance budget survive it.
 *
 * THE GATE IS THE POINT. It does not merely re-read the arrays it wrote: it re-audits the asset's
 * OWN collections with `AuditClothSkinweights` and refuses to save if ANY sim vertex is still
 * carried by a foot, shin, thigh, upper arm, forearm or hand. That is the defect, stated as a
 * predicate, so a future rig change or a material rename that silently defeats the garment filter
 * fails here instead of shipping blades. The per-bone histogram is printed before AND after, so a
 * receipt can show the change rather than assert it.
 */
FGNClothAuthorResult UGNClothAuthorLibrary::ReskinClothAssetToGarment(
	const FString& AssetPath, const FString& SkeletalMeshPath)
{
	using namespace GNClothAuthorPrivate;
	using namespace UE::Chaos::ClothAsset;

	FGNClothAuthorResult R;
	R.AssetPath = AssetPath;

	UObject* const RawAsset = LoadObject<UObject>(nullptr, *AssetPath);
	UChaosClothAsset* const Asset = Cast<UChaosClothAsset>(RawAsset);
	if (Asset == nullptr)
	{
		Empty(R, TEXT("load_asset"), FString::Printf(
			TEXT("'%s' did not load as a UChaosClothAsset (got %s)."),
			*AssetPath, RawAsset != nullptr ? *RawAsset->GetClass()->GetName() : TEXT("null")));
		return R;
	}
	UObject* const RawMesh = LoadObject<UObject>(nullptr, *SkeletalMeshPath);
	USkeletalMesh* const Mesh = Cast<USkeletalMesh>(RawMesh);
	if (Mesh == nullptr)
	{
		Empty(R, TEXT("load_mesh"), FString::Printf(
			TEXT("'%s' did not load as a USkeletalMesh (got %s). The garment surface has to come ")
			TEXT("from the mesh the cloth is bound to, or the weights describe a different rig."),
			*SkeletalMeshPath, RawMesh != nullptr ? *RawMesh->GetClass()->GetName() : TEXT("null")));
		return R;
	}

	// ---- BEFORE: the audit as it stands, so the change is a measurement ---------------------
	{
		FGNClothSkinweightAudit Before;
		AuditClothSkinweights(Mesh->GetRefSkeleton(), ConstColls(Asset), Before);
		TMap<FString, float> N;
		N.Add(TEXT("sim_distinct_bones"), float(Before.BonesObserved.Num()));
		N.Add(TEXT("sim_verts"), float(Before.SimVerts));
		N.Add(TEXT("clean"), Before.IsClean() ? 1.0f : 0.0f);
		Pass(R, TEXT("skinning_before"), N, Before.Describe());
	}

	// ---- WRITE: transfer per LOD, in place, on the asset's own collections ------------------
	int32 LodsWritten = 0;
	for (const TSharedRef<const FManagedArrayCollection>& Coll : ConstColls(Asset))
	{
		const TSharedRef<FManagedArrayCollection> Mutable =
			ConstCastSharedRef<FManagedArrayCollection>(Coll);
		FCollectionClothFacade Cloth(Mutable);
		if (!Cloth.IsValid())
		{
			Fail(R, FString::Printf(
				TEXT("collection %d is not a valid cloth collection, so its sim weights cannot be ")
				TEXT("written. Refusing a partial reskin."), LodsWritten));
			return R;
		}
		FString TransferNotes;
		if (!TransferBodySkinWeightsToCloth(Mesh, Cloth, TransferNotes))
		{
			Fail(R, FString::Printf(TEXT("lod%d: the garment-restricted transfer failed: %s"),
			                        LodsWritten, *TransferNotes));
			return R;
		}
		if (!TransferNotes.IsEmpty())
		{
			// Non-fatal notes are SURFACED, never swallowed: they carry the garment triangle
			// counts, and a GARMENT NOT FOUND note is the difference between this fix and the
			// defect it removes.
			Pass(R, FString::Printf(TEXT("lod%d.transfer"), LodsWritten), {}, TransferNotes);
		}
		++LodsWritten;
	}
	if (LodsWritten == 0)
	{
		Fail(R, TEXT("the asset holds 0 collections; nothing was reskinned."));
		return R;
	}

	// ---- REBUILD: the simulation model carries its own copy of the bone arrays --------------
	PRAGMA_DISABLE_DEPRECATION_WARNINGS
	Asset->Build(nullptr);
	PRAGMA_ENABLE_DEPRECATION_WARNINGS

	// ---- AFTER: re-audit the ASSET, not the refs written above ------------------------------
	FGNClothSkinweightAudit After;
	AuditClothSkinweights(Mesh->GetRefSkeleton(), ConstColls(Asset), After);
	{
		TMap<FString, float> N;
		N.Add(TEXT("sim_distinct_bones"), float(After.BonesObserved.Num()));
		N.Add(TEXT("sim_verts"), float(After.SimVerts));
		N.Add(TEXT("sim_skinned_to_nonzero"), float(After.SimSkinnedToNonZeroBone));
		N.Add(TEXT("sim_models"), float(Asset->GetNumClothSimulationModels()));
		N.Add(TEXT("clean"), After.IsClean() ? 1.0f : 0.0f);
		Pass(R, TEXT("skinning_after"), N, After.Describe());
	}

	// The gate: no sim vertex may ride a limb. Prefix match because the rig names them
	// `foot_L` / `shin_R` / `hand_L`, and a hard-coded full name list would go stale on the
	// first side swap -- which is the shape of failure this project has already paid for.
	const TCHAR* const LimbPrefixes[] = {
		TEXT("foot_"), TEXT("shin_"), TEXT("thigh_"),
		TEXT("upperarm_"), TEXT("forearm_"), TEXT("hand_") };
	int32 LimbBoundVertices = 0;
	TArray<FString> LimbRows;
	for (const TPair<FString, int32>& BoneRow : After.SimBoneVertexCount)
	{
		for (const TCHAR* const Prefix : LimbPrefixes)
		{
			if (BoneRow.Key.StartsWith(Prefix))
			{
				LimbBoundVertices += BoneRow.Value;
				LimbRows.Add(FString::Printf(TEXT("%s:%d"), *BoneRow.Key, BoneRow.Value));
				break;
			}
		}
	}
	{
		TMap<FString, float> N;
		N.Add(TEXT("limb_bound_vertices"), float(LimbBoundVertices));
		N.Add(TEXT("limb_bones"), float(LimbRows.Num()));
		Pass(R, TEXT("garment_gate"), N,
		     LimbRows.IsEmpty() ? FString(TEXT("no sim vertex rides a limb"))
		                        : FString::Join(LimbRows, TEXT(",")));
	}
	if (LimbBoundVertices > 0)
	{
		Fail(R, FString::Printf(
			TEXT("%d sim vertices are still carried by limb bones after the garment-restricted ")
			TEXT("transfer (%s). The sheet's hem rides the legs, which tears it into blades as ")
			TEXT("soon as the legs move. NOT saved."),
			LimbBoundVertices, *FString::Join(LimbRows, TEXT(","))));
		return R;
	}
	if (!After.IsClean())
	{
		Fail(R, TEXT("the reskinned asset does not pass the skin-weight audit. NOT saved."));
		return R;
	}
	if (Asset->GetNumClothSimulationModels() == 0)
	{
		Fail(R, TEXT("GetNumClothSimulationModels() == 0 after the rebuild, so the new weights ")
		            TEXT("never reached a model that simulates. NOT saved."));
		return R;
	}

	// ---- SAVE + a byte count that comes from DISK rather than from the object ----------------
	UPackage* const Package = Asset->GetOutermost();
	const FString Pkg = FPackageName::LongPackageNameToFilename(
		Package->GetName(), FPackageName::GetAssetPackageExtension());
	const int32 BytesBefore = IFileManager::Get().FileSize(*Pkg);
	Package->MarkPackageDirty();
	FSavePackageArgs SaveArgs;
	SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
	SaveArgs.SaveFlags = SAVE_NoError;
	const bool bSaved = UPackage::SavePackage(Package, Asset, *Pkg, SaveArgs);
	{
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		N.Add(TEXT("file_bytes_before"), float(BytesBefore));
		N.Add(TEXT("file_bytes_after"),
		      bSaved ? float(IFileManager::Get().FileSize(*Pkg)) : 0.0f);
		Pass(R, TEXT("save"), N, Pkg);
	}
	if (!bSaved)
	{
		Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *Pkg));
		return R;
	}

	R.bPassed = R.Failures.IsEmpty();
	return R;
}

FGNClothAuthorResult UGNClothAuthorLibrary::ApplyClothMaxDistance(
	const FString& AssetPath, const float LowCm, const float HighCm, FString& Failures)
{
	using namespace GNClothAuthorPrivate;
	using namespace UE::Chaos::ClothAsset;
	using namespace ::Chaos::Softs;

	FGNClothAuthorResult R;
	R.AssetPath = AssetPath;

	UObject* const Raw = LoadObject<UObject>(nullptr, *AssetPath);
	UChaosClothAsset* const Asset = Cast<UChaosClothAsset>(Raw);
	if (Asset == nullptr)
	{
		Empty(R, TEXT("load"), FString::Printf(
			TEXT("'%s' did not load as a UChaosClothAsset (got %s)."),
			*AssetPath, Raw != nullptr ? *Raw->GetClass()->GetName() : TEXT("null")));
		Failures = R.Failures;
		return R;
	}

	// ---- BEFORE -- a later reader must be able to tell a fix from a no-op --------------------
	const FName KeyName(TEXT("MaxDistance"));
	// One row is enough to state the before-state; the write loop covers every
	// LOD. Written as an index rather than a for/break because clang's loop
	// analysis correctly flags a loop whose increment can never execute
	// (-Wloop-analysis) - the diagnostic was right about the shape of the code.
	const TArray<TSharedRef<const FManagedArrayCollection>>& BeforeColls = ConstColls(Asset);
	if (BeforeColls.Num() > 0)
	{
		const FCollectionPropertyConstFacade P(BeforeColls[0]);
		const int32 Key = P.GetKeyNameIndex(KeyName);
		TMap<FString, float> N;
		N.Add(TEXT("low_cm"), Key != INDEX_NONE ? P.GetLowValue<float>(Key) : -1.0f);
		N.Add(TEXT("high_cm"), Key != INDEX_NONE ? P.GetHighValue<float>(Key) : -1.0f);
		Pass(R, TEXT("before"), N, FString::Printf(
			TEXT("MaxDistance %.2f..%.2f cm (weight map '%s')"),
			Key != INDEX_NONE ? P.GetLowValue<float>(Key) : -1.0f,
			Key != INDEX_NONE ? P.GetHighValue<float>(Key) : -1.0f,
			Key != INDEX_NONE ? *P.GetStringValue(Key) : TEXT("<missing>")));
	}

	if (!ApplyMaxDistanceToAsset(Asset, R, TEXT("asset"), LowCm, HighCm,
	                             /*bRebuildSimulationModel=*/true))
	{
		// Do not save: a budget that did not survive the rebuild is saved as "retuned" and then
		// simulates with the old model -- exactly the shape of the solver defect that hid for days.
		Failures = R.Failures;
		return R;
	}

	// ---- SAVE + a byte count that comes from DISK rather than from the object ---------------
	UPackage* const Package = Asset->GetOutermost();
	const FString Pkg = FPackageName::LongPackageNameToFilename(
		Package->GetName(), FPackageName::GetAssetPackageExtension());
	const int32 BytesBefore = IFileManager::Get().FileSize(*Pkg);
	Package->MarkPackageDirty();
	FSavePackageArgs SaveArgs;
	SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
	SaveArgs.SaveFlags = SAVE_NoError;
	const bool bSaved = UPackage::SavePackage(Package, Asset, *Pkg, SaveArgs);
	{
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		N.Add(TEXT("file_bytes_before"), float(BytesBefore));
		N.Add(TEXT("file_bytes_after"),
		      bSaved ? float(IFileManager::Get().FileSize(*Pkg)) : 0.0f);
		Pass(R, TEXT("save"), N, Pkg);
	}
	if (!bSaved)
	{
		Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *Pkg));
		Failures = R.Failures;
		return R;
	}

	Failures = R.Failures;
	R.bPassed = R.Failures.IsEmpty();
	return R;
}

FGNClothAuthorResult UGNClothAuthorLibrary::AuthorClothAsset(
	const FString& SkeletalMeshPath, const FString& OutputAssetPath,
	FString& Failures, FName ReferenceBone, FString PhysicsAssetPath)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = OutputAssetPath;

	// ---- [1] mesh ------------------------------------------------------------------------
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *SkeletalMeshPath);
	if (!Mesh)
	{
		Empty(R, TEXT("mesh"), FString::Printf(TEXT("skeletal mesh %s did not load"),
		                                       *SkeletalMeshPath));
		Failures = R.Failures;
		return R;
	}
	UPhysicsAsset* Phys = LoadObject<UPhysicsAsset>(nullptr, *PhysicsAssetPath);
	if (!Mesh->GetPhysicsAsset() && !Phys)
	{
		Empty(R, TEXT("physics_asset"),
		      FString::Printf(TEXT("no physics asset at %s and %s has none either"),
		                      *PhysicsAssetPath, *SkeletalMeshPath));
		Failures = R.Failures;
		return R;
	}
	{
		TMap<FString, float> N;
		N.Add(TEXT("skeleton_bones"), float(Mesh->GetRefSkeleton().GetNum()));

		// LOD0 vertex count, read the way 5.8 exposes it.
		//
		// This line used to say GetResourceForRendering()->GetLODRenderData(0). MEASURED on
		// this build: that method DOES NOT EXIST. A search of the whole Engine module for
		// `GetLODRenderData` returns exactly one hit -- SkeletalRenderGPUSkin.h:290, a
		// no-argument accessor on a scene-proxy class, not this one. USkeletalMesh itself has
		// no GetNumVertices either (0 hits in SkeletalMesh.h for `GetNumVertices\s*\(`).
		// So the staged expression was a hard compile error, not a deprecation.
		//
		// What exists: FSkeletalMeshRenderData::LODRenderData is a public
		// TIndirectArray<FSkeletalMeshLODRenderData> (SkeletalMeshRenderData.h:20), and
		// FSkeletalMeshLODRenderData::GetNumVertices() returns uint32
		// (SkeletalMeshLODRenderData.h:290). TIndirectArray::IsValidIndex is at
		// IndirectArray.h:399 and is the checked accessor, which is the one to use -- the
		// whole file is written on the assumption that a zero here is a finding.
		float Lod0Verts = 0.0f;
		if (const FSkeletalMeshRenderData* RenderData = Mesh->GetResourceForRendering())
		{
			if (RenderData->LODRenderData.IsValidIndex(0))
			{
				Lod0Verts = float(RenderData->LODRenderData[0].GetNumVertices());
			}
		}
		N.Add(TEXT("mesh_verts_lod0"), Lod0Verts);
		Pass(R, TEXT("mesh"), N, SkeletalMeshPath);
	}

	// ---- [2] collection ------------------------------------------------------------------
	// ManagedArrayCollection.h:63  CHAOS_API FManagedArrayCollection();   -- default ctor exists
	// CollectionClothFacade.h:285  DefineSchema(EClothCollectionExtendedSchemas)
	// The schemas we need: Solvers (gravity/damping) and Fabrics (stiffness/damping).
	// ClothCollectionExtendedSchemas.h:13 Fabrics, :12 Solvers
	TSharedRef<FManagedArrayCollection> Collection = MakeShared<FManagedArrayCollection>();
	UE::Chaos::ClothAsset::FCollectionClothFacade Cloth(Collection);

	// EClothCollectionExtendedSchemas is declared inside `namespace UE::Chaos::ClothAsset`
	// (ClothCollectionExtendedSchemas.h:8, :11) and there is no using-directive for that
	// namespace anywhere in this translation unit -- the two Facade types on the lines above
	// are spelled out in full. Unqualified, this is an undeclared identifier (MSVC C2061),
	// so it is spelled out in full here too.
	const UE::Chaos::ClothAsset::EClothCollectionExtendedSchemas Schemas =
		UE::Chaos::ClothAsset::EClothCollectionExtendedSchemas::Solvers |
		UE::Chaos::ClothAsset::EClothCollectionExtendedSchemas::Fabrics;
	Cloth.DefineSchema(Schemas);

	// ClothCollectionAttribute.h:16 SkeletalMeshSoftObjectPathName, :15 PhysicsAsset..., :17
	// ReferenceBoneName. CollectionClothFacade.h:306/:304/:312 are the setters.
	Cloth.SetSkeletalMeshSoftObjectPathName(FSoftObjectPath(Mesh));
	Cloth.SetPhysicsAssetSoftObjectPathName(
		FSoftObjectPath(Phys ? Phys : Mesh->GetPhysicsAsset()));
	Cloth.SetReferenceBoneName(ReferenceBone);

	// Solvers. CollectionClothFacade.h:318-324.
	// ⛔ THIS WRITE IS NOT SUFFICIENT AND MUST NOT BE TRUSTED. It runs before the collection has
	// a Solvers element, and SetSolverTimeStep (:1061-1074) writes (*Array)[0] with NO element
	// guard, so all four values below are LOST here -- measured 2026-11-14: the saved asset reads
	// back dt=0.03300 substeps=1, i.e. FDefaultSolver. The authoritative write is [6b], through
	// ApplySolverConfiguration(), which runs once the element exists and verifies by read-back.
	Cloth.SetSolverGravity(SolverGravity);
	Cloth.SetSolverAirDamping(SolverAirDamping);
	Cloth.SetSolverTimeStep(SolverTimeStep);
	Cloth.SetSolverSubSteps(SolverSubSteps);
	{
		TMap<FString, float> N;
		N.Add(TEXT("gravity_z"), SolverGravity.Z);
		N.Add(TEXT("air_damping"), SolverAirDamping);
		N.Add(TEXT("sub_steps"), float(SolverSubSteps));
		Pass(R, TEXT("collection"), N, FString::Printf(TEXT("refbone=%s"),
		                                              *ReferenceBone.ToString()));
	}

	// ---- [3] fabric -----------------------------------------------------------------------
	// CollectionClothFacade.h:443 SetNumFabrics, :445 AddFabric, :447 GetFabric.
	// CollectionClothFabricFacade.h:127 Initialize(BendingStiffness, BucklingRatio,
	//     BucklingStiffness, StretchStiffness, Density, Friction, Damping, Pressure,
	//     Layer, CollisionThickness)
	Cloth.SetNumFabrics(1);
	UE::Chaos::ClothAsset::FCollectionClothFabricFacade Fabric = Cloth.GetFabric(0);
	Fabric.Initialize(
		FAniso(FFabric::BendingStiffness),   // 100 -- a stiff felt hood does not flap
		FFabric::BucklingRatio,              // 0.5
		FAniso(FFabric::BucklingStiffness),  // 50
		FAniso(FFabric::StretchStiffness),   // 100 -- near-inextensible, as cloth should be
		FFabric::Density,                    // 0.35 kg/m^2-ish, heavy felt
		FFabric::Friction,                   // 0.8
		FFabric::Damping,                    // 0.1
		FFabric::Pressure,                   // 0.0 -- a cloak is not an inflatable
		FFabric::Layer,                      // INDEX_NONE
		FFabric::CollisionThickness);        // 1.0 cm
	{
		TMap<FString, float> N;
		N.Add(TEXT("num_fabrics"), float(Cloth.GetNumFabrics()));
		N.Add(TEXT("stretch_stiffness"), FFabric::StretchStiffness);
		N.Add(TEXT("damping"), FFabric::Damping);
		Pass(R, TEXT("fabric"), N, TEXT("engine FDefaultFabric, overridden stiff/damped"));
	}

	// ---- [4] sim pattern from the authored sheet ----------------------------------------
	// The geometry arrives from the FBX sim sheet (GN_CloakCloth_sim.fbx, produced by
	// _staging/geo/gen_cloak_cloth_sim_2026.py). In 5.8 the pattern is NOT derived from the
	// FBX at runtime -- it is authored here as 2D pattern positions + 3D positions + faces,
	// because the FBX's own 2D layout is not the cloth pattern. CollectionClothSimPatternFacade.h:97
	//
	//   Initialize(const TArray<FVector2f>& Positions2D,
	//              const TArray<FVector3f>& Positions3D,
	//              const TArray<IndexType>&  Indices,
	//              const int32 FabricIndex = INDEX_NONE,
	//              const TArray<FVector3f>& Normals = {})
	//
	// Positions2D are the UV-space layout the 2D pattern is solved in; Positions3D are the
	// rest shape the 3D drape starts from; Indices are FIntVector3-style triangles.
	// The builder reads both back out of the imported sim mesh and the pin JSON.
	//
	// PHASE B DEPENDENCY: the imported USkeletalMesh for the sim sheet, and the reader for
	// GN_CloakCloth_sim.pin.json, are supplied by ImportClothSimSheet() below. Left as a
	// named seam rather than an inline blob, because it is the one part that needs the
	// editor to exist.
	if (GClothSimSheetCache.Vertices.Num() == 0)
	{
		Empty(R, TEXT("pattern"),
		      TEXT("no sim sheet loaded. ImportClothSimSheet() must run first; a cloth "
		           "asset with an empty pattern is the empty-shell case this file exists "
		           "to prevent."));
		Failures = R.Failures;
		return R;
	}
	if (GClothSimSheetCache.Vertices.Num() < SimVertMin ||
	    GClothSimSheetCache.Vertices.Num() > SimVertMax)
	{
		Empty(R, TEXT("pattern"),
		      FString::Printf(TEXT("sim mesh has %d verts, outside the %d-%d budget"),
		                      GClothSimSheetCache.Vertices.Num(), SimVertMin, SimVertMax));
		Failures = R.Failures;
		return R;
	}

	// The rest of the sheet's completeness, checked BEFORE the pattern is handed to the
	// engine. The two gates above only look at Vertices, and the weight-map loop at [5]
	// indexes ColourVertexIndex[i] for i in [0, NumSimVertices3D) and then Colours[Src*4+n].
	// A sheet that got as far as Vertices and no further -- which is exactly what a partial
	// or abandoned ImportClothSimSheet leaves behind, since the cache is a single global
	// that nothing resets on failure -- reads past the end of both arrays. TArray's
	// operator[] is unchecked, so that is a silent out-of-bounds read, not a crash, and it
	// would surface as a cloak with garbage pins.
	//
	// One gate, spelled out rather than derived: the indirection is only sound if
	// ColourVertexIndex has one entry per Vertices entry AND every entry it names is a
	// valid index into a 4-float-stride Colours array.
	{
		int32 BadIndex = INDEX_NONE;
		for (int32 i = 0; i < GClothSimSheetCache.ColourVertexIndex.Num(); ++i)
		{
			const int32 Src = GClothSimSheetCache.ColourVertexIndex[i];
			if (Src < 0 || Src * 4 + 3 >= GClothSimSheetCache.Colours.Num())
			{
				BadIndex = i;
				break;
			}
		}
		const bool bComplete =
			GClothSimSheetCache.Positions2D.Num() == GClothSimSheetCache.Vertices.Num() &&
			GClothSimSheetCache.Normals.Num() == GClothSimSheetCache.Vertices.Num() &&
			GClothSimSheetCache.ColourVertexIndex.Num() == GClothSimSheetCache.Vertices.Num() &&
			BadIndex == INDEX_NONE;
		if (!bComplete)
		{
			Empty(R, TEXT("pattern"),
			      FString::Printf(
				      TEXT("sim sheet is INCOMPLETE: verts=%d positions2d=%d normals=%d "
					   "triangles=%d colourVertexIndex=%d colours=%d%s. The weight-map "
					   "loop below indexes ColourVertexIndex[i] and Colours[Src*4+n] for "
					   "every sim vertex, so a short array is an out-of-bounds read, not a "
					   "short one."),
				      GClothSimSheetCache.Vertices.Num(),
				      GClothSimSheetCache.Positions2D.Num(),
				      GClothSimSheetCache.Normals.Num(),
				      GClothSimSheetCache.Triangles.Num(),
				      GClothSimSheetCache.ColourVertexIndex.Num(),
				      GClothSimSheetCache.Colours.Num(),
				      BadIndex == INDEX_NONE
					          ? TEXT("")
					          : *FString::Printf(TEXT("; first out-of-range colour index at entry %d"), BadIndex)));
			Failures = R.Failures;
			return R;
		}
	}

	Cloth.SetNumSimPatterns(1);                                   // CollectionClothFacade.h:357
	UE::Chaos::ClothAsset::FCollectionClothSimPatternFacade Pat = Cloth.GetSimPattern(0);
	Pat.Initialize(GClothSimSheetCache.Positions2D, GClothSimSheetCache.Vertices,
	               GClothSimSheetCache.Triangles, /*FabricIndex*/ 0,
	               GClothSimSheetCache.Normals);
	{
		TMap<FString, float> N;
		N.Add(TEXT("sim_verts"), float(Cloth.GetNumSimVertices3D()));
		N.Add(TEXT("sim_faces"), float(Cloth.GetNumSimFaces()));
		N.Add(TEXT("patterns"), float(Cloth.GetNumSimPatterns()));
		Pass(R, TEXT("pattern"), N);
	}

	// ---- [5] weight maps from the FBX vertex colours -------------------------------------
	// AddWeightMap / GetWeightMap: CollectionClothFacade.h:482 / :485.
	// The map must have EXACTLY GetNumSimVertices3D() entries or the solver silently drops
	// whatever reads it -- see the ChaosClothConstraints.cpp:998-1002 note above.
	Cloth.AddWeightMap(WeightMapPin);
	Cloth.AddWeightMap(WeightMapMaxDistance);
	Cloth.AddWeightMap(WeightMapTear);
	{
		TArrayView<float> Pin = Cloth.GetWeightMap(WeightMapPin);
		TArrayView<float> MaxD = Cloth.GetWeightMap(WeightMapMaxDistance);
		TArrayView<float> Tear = Cloth.GetWeightMap(WeightMapTear);
		const int32 Need = Cloth.GetNumSimVertices3D();
		if (Pin.Num() != Need || MaxD.Num() != Need || Tear.Num() != Need)
		{
			Empty(R, TEXT("weightmaps"),
			      FString::Printf(TEXT("AddWeightMap sized Pin=%d MaxDistance=%d Tear=%d, "
			                           "expected %d each. A mis-sized map disables its "
			                           "constraint with no log."),
			                      Pin.Num(), MaxD.Num(), Tear.Num(), Need));
			Failures = R.Failures;
			return R;
		}
		for (int32 i = 0; i < Need; ++i)
		{
			const int32 Src = GClothSimSheetCache.ColourVertexIndex[i];
			Pin[i] = GClothSimSheetCache.Colours[Src * 4 + 0];   // R = pin weight
			MaxD[i] = GClothSimSheetCache.Colours[Src * 4 + 1];  // G = MaxDistance, normalised
			Tear[i] = GClothSimSheetCache.Colours[Src * 4 + 2];  // B = tear marker
		}
		int32 FullyPinned = 0;
		for (int32 i = 0; i < Need; ++i)
		{
			FullyPinned += (Pin[i] >= 1.0f - KINDA_SMALL_NUMBER) ? 1 : 0;
		}
		TMap<FString, float> N;
		N.Add(TEXT("weight_map_len"), float(Need));
		N.Add(TEXT("fully_pinned"), float(FullyPinned));
		Pass(R, TEXT("weightmaps"), N,
		     FString::Printf(TEXT("Pin=%s MaxDistance=%s Tear=%s"),
		                      *WeightMapPin.ToString(), *WeightMapMaxDistance.ToString(),
		                      *WeightMapTear.ToString()));
		if (FullyPinned == 0)
		{
			Fail(R, TEXT("the pin mask round-tripped to ZERO fully-pinned vertices. The FBX "
			             "colours did not survive the import. A cloak with no pin at all "
			             "collapses onto the shoulders and the sim diverges."));
		}
	}

	// ---- [6] solver constraints: the properties AND the tethers ---------------------------
	// This used to be "tethers from the pin mask", and that block is the reason the cloak
	// stretched into sails on screen while every number in this file looked healthy:
	//   * it never authored the two PROPERTIES that switch the constraints on, so both
	//     constraints were never created at all, and the tethers it wrote were inert;
	//   * it self-tethered only the PinWeights>0 collar to itself, which anchors nothing and
	//     leaves the whole sheet below the collar with no long-range attachment.
	// ApplySimulationConstraints() carries the derivation and the verification. It is shared
	// with RepairClothSimConstraints() so the author path and the repair path cannot drift.
	if (!ApplySimulationConstraints(Collection, R, TEXT("6"), GClothSimSheetCache.HemMaxDistanceCm))
	{
		Failures = R.Failures;
		return R;
	}

	// ---- [6b] solver configuration -- DELIBERATELY MOVED BEYOND [7] ------------------------
	// The four values used to be written here, then at [3], and in both positions they were
	// lost: `UChaosClothAsset::Build(InClothCollections, ...)` does NOT carry the input across.
	// It allocates a NEW collection per LOD and copies the Solvers group only when the input
	// passes `IsValid(Solvers) && HasSolverElement()` (CollectionClothFacade.cpp:748), and
	// `Append` (:759) has no Solvers section at all -- so after Build the asset reads
	// dt=0.03300 / 1 sub-step, i.e. `FDefaultSolver`, which is what the shipped asset did for
	// five receipts. The authoritative write is now in [9], AFTER the build, through
	// ApplySolverToAsset(), which patches the asset's own collections and re-runs the model
	// build. Do not move it back here.

	// ---- [7] build the asset --------------------------------------------------------------
	// Deliberately NOT via UChaosClothAssetFactory: ClothAssetFactory.cpp:41-52 opens a modal
	// template picker in interactive mode. NewObject + SetClothCollections + Build is the same
	// object with no dialog.
	const FString PackageName = FPackageName::ObjectPathToPackageName(OutputAssetPath);
	const FString AssetName = FPackageName::GetShortName(OutputAssetPath);
	UPackage* Package = CreatePackage(*PackageName);
	if (!Package)
	{
		Empty(R, TEXT("package"), FString::Printf(TEXT("CreatePackage(%s) failed"), *PackageName));
		Failures = R.Failures;
		return R;
	}
	Package->FullyLoad();

	UChaosClothAsset* Asset = NewObject<UChaosClothAsset>(Package, *AssetName,
	                                                     RF_Public | RF_Standalone |
	                                                         RF_Transactional);
	if (!Asset)
	{
		Empty(R, TEXT("asset"), TEXT("NewObject<UChaosClothAsset> returned null"));
		Failures = R.Failures;
		return R;
	}

	// The only two editable UPROPERTYs on the whole asset. ClothAsset.h:245 Skeleton,
	// :249 PhysicsAsset. There is no UPROPERTY for gravity, damping or MaxDistance --
	// a setattr onto those would have been a silent no-op.
	Asset->SetSkeleton(Mesh->GetSkeleton());
	Asset->SetPhysicsAsset(Phys ? Phys : Mesh->GetPhysicsAsset());

	// ---- [7.4] RENDER GROUP: turn the sim mesh into a render mesh -------------------------
	// ⛔⛔ THIS STAGE'S POSITION IS THE WHOLE FIX. It must be HERE: after the sim pattern is
	// built, BEFORE [7.5] at the next line, and before SetClothCollections further down.
	// BuildRenderGroupFromSimMesh's doc comment carries the two engine lines that make each
	// other position fatal; in short, CopySimMeshToRenderMesh ENDS by binding the render mesh
	// to bone 0 (ClothGeometryTools.cpp:624-627 -> :852-853), so running this AFTER [7.5]
	// re-creates D4 on the render mesh with every count still correct.
	//
	// WHY IT IS NEEDED AT ALL. CA_GN_Cloak simulated 4,586 vertices and rendered NOTHING.
	// HasValidRenderData() (CollectionClothFacade.cpp:37-43) was false on three of its four
	// conjuncts, and those three are ONE absence: SetNumRenderPatterns is the only writer of
	// RenderPatterns and each pattern owns a (RenderVerticesStart/End, RenderFacesStart/End)
	// pair, so zero patterns means zero vertices and zero faces structurally. Nothing in this
	// file called it, because CensusClothAsset records it at :842 and never gates on it --
	// which it now does, in Audit::IsClean().
	{
		FString RenderError;
		if (!BuildRenderGroupFromSimMesh(Cloth, Collection, DefaultClothRenderMaterialPath(),
		                                 RenderError))
		{
			// ⛔ HARD STOP, not Fail-and-continue. If this stage half-succeeded and the run
			// continued, SetClothCollections below would evaluate the render group at
			// ClothAsset.cpp:557-558, find it populated-but-unskinned, fire :559 and call
			// :561's BindMeshToRootBone -- i.e. continuing produces D4 on the render mesh instead of
			// an honest error. An abort here is the cheaper failure.
			Empty(R, TEXT("rendermesh"), RenderError);
			Failures = R.Failures;
			return R;
		}
		TMap<FString, float> N;
		N.Add(TEXT("render_verts"), float(Cloth.GetNumRenderVertices()));
		N.Add(TEXT("render_faces"), float(Cloth.GetNumRenderFaces()));
		N.Add(TEXT("render_patterns"), float(Cloth.GetNumRenderPatterns()));
		// `render_verts` here and again in [7.5]'s receipt at the line below are the cheapest
		// possible confirmation this stage landed: [7.5] reads the count AFTER its own transfer,
		// and it is the number that was 0 before this stage existed.
		Pass(R, TEXT("rendermesh"), N, RenderError);
	}

	// ---- [7.5] D4: skin the sim + render vertices to the body, BY POSITION ---------------
	// THIS IS THE HIGHEST-VALUE EDIT IN THE FILE, and it must happen HERE: while `Cloth`
	// still wraps the live mutable `Collection`, and BEFORE SetClothCollections at the next
	// line, because that is the call which validates the weights and, on failure, destroys
	// them.
	//
	// The chain this exists to break, all re-read out of this build's engine source:
	//   ManagedArrayCollection.h:36-37  every attribute in a group is the same length, so
	//                                    Pat.Initialize at the line above sizes the bone
	//                                    arrays and leaves one EMPTY entry per vertex.
	//   CollectionClothFacade.h:335-336 GetSimBoneIndices()/GetSimBoneWeights() hand back one
	//                                    EMPTY TArray per vertex.
	//   ClothAsset.cpp:44-67           HasValidSkinweights returns false on
	//                                    `!BoneIndices[Index].Num()`.
	//   ClothAsset.cpp:559             ensureAlwaysMsgf fires.
	//   ClothAsset.cpp:561             BindMeshToRootBone.
	//   ClothGeometryTools.cpp:839-840 whose SIM half is
	//                                    BoneIndices[i] = { 0 }; BoneWeights[i] = { 1.0f };
	//   (the same function's RENDER half is :844-855, identical body at :852-853 -- that is
	//   the one stage [7.4] above exists to order itself against.)
	// Result: all 4,586 cloak vertices welded to the skeleton ROOT at weight 1.0, draping
	// plausibly while ignoring the spine.
	//
	// NOT BY INDEX -- see TransferBodySkinWeightsToCloth's comment. The sim verts are a
	// separate sheet (GN_CloakCloth_sim.pin.json:31, verts_used 4586) and share no vertex
	// order with the body, so an index-based transfer would be arbitrary rather than merely
	// wrong.
	{
		FString TransferError;
		if (!TransferBodySkinWeightsToCloth(Mesh, Cloth, TransferError))
		{
			// Refuse to save, loudly. Continuing would hand SetClothCollections an unskinned
			// collection and produce exactly the bone-0 asset this stage exists to prevent.
			Empty(R, TEXT("skinning"), TransferError);
			Failures = R.Failures;
			return R;
		}
		TMap<FString, float> N;
		N.Add(TEXT("sim_verts"), float(Cloth.GetNumSimVertices3D()));
		N.Add(TEXT("render_verts"), float(Cloth.GetNumRenderVertices()));
		N.Add(TEXT("max_influences"), float(MaxClothInfluences));
		N.Add(TEXT("engine_hard_max_influences"), float(EngineHardMaxInfluences));
		// TransferBodySkinWeightsToCloth uses OutError for NON-FATAL warnings too (the
		// render-group-skipped case), so it can be non-empty on success. Dropping it here
		// would be a swallowed message, which is the exact failure shape this file was written
		// to reject -- so it goes into the receipt.
		Pass(R, TEXT("skinning"), N,
		     FString::Printf(TEXT("position-based transfer from %s, MaxNumInfluences=%d. %s"),
		                      *Mesh->GetPathName(), MaxClothInfluences, *TransferError));
	}

	// ⛔⛔ THE SAVE-BOUNDARY FIX, 2026-10-04. THIS IS WHERE THE ARRAYS WERE BEING LOST. ⛔⛔
	//
	// The previous version of this line was:
	//
	//     TArray<TSharedRef<const FManagedArrayCollection>> Colls;
	//     Colls.Add(Collection);
	//     Asset->SetClothCollections(MoveTemp(Colls), false);
	//     ...
	//     Asset->Build(ConstColls(Asset), nullptr, &ErrorText, &VerboseText);   // <-- HERE
	//
	// `ConstColls(Asset)` is `Asset->GetClothCollectionsInternal()` (ClothAsset.h:221-225),
	// which returns a reference to the member `UChaosClothAsset::ClothCollections`
	// (ClothAsset.h:272) -- the SAME array `SetClothCollections` had just been handed.
	// `UChaosClothAsset::Build` (ClothAsset.cpp:429) then does, in this order:
	//
	//     :444  TArray<...>& OutClothCollections = GetClothCollectionsInternal();
	//     :445  OutClothCollections.Reset(InClothCollections.Num());
	//
	// `OutClothCollections` and `InClothCollections` are ALIASES of one array. The Reset on
	// :445 therefore empties the array the very next line iterates, so
	//
	//     :453  for (LodIndex = 0; LodIndex < InClothCollections.Num(); ++LodIndex)
	//
	// runs ZERO times. Every per-LOD copy in that function -- `ClothFacade.Initialize` at
	// :482, the fabric/pattern/weight-map copies that `Append` performs
	// (CollectionClothFacade.cpp:743-982, weight maps at :943-949), and the
	// SetSkeleton/SetReferenceSkeleton pair at :552-553 -- is skipped. Then:
	//
	//     :568  if (OutClothCollections.Num() < 1)   // true
	//     :570      ClothCollection = MakeShared<FManagedArrayCollection>();
	//     :572      ClothFacade.DefineSchema();       // EMPTY schema, and note: no
	//                                                 // Solvers/Fabrics extended schemas
	//     :573      OutClothCollections.Emplace(...);
	//     :577  PhysicsAsset = Cast<UPhysicsAsset>(PhysicsAssetPathName.TryLoad());
	//           // PhysicsAssetPathName is the default-constructed FSoftObjectPath declared
	//           // at :452 and only ever assigned inside the loop that did not run, so this
	//           // CLOBBERS the SetPhysicsAsset() from stage [7] with nullptr.
	//     :623  Build(InOutTransitionCache);          // builds a model from the EMPTY
	//                                                 // collection -- and it SUCCEEDS, which
	//                                                 // is why GetNumClothSimulationModels()
	//                                                 // is 1 and the gate at :1306 passed.
	//
	// So `Build` did not fail. It succeeded, on nothing, and REPLACED the asset's collections
	// with an empty one. The save at the bottom of this function then wrote that empty
	// collection to disk -- 5,279 bytes -- and a fresh process faithfully read back
	// sim_verts=0, weight_maps=0, sim_data_valid=0.
	//
	// WHY EVERY EARLIER GATE WAS GREEN, which is the part worth keeping:
	//   * stage [7.5] and stage [7.6] run BEFORE Build, against the authored collection, so
	//     they measured the real 4,586 skinned vertices and correctly reported
	//     sim_degenerate_root=0. They were right.
	//   * the SaveGate -- the `FGNClothSkinweightAudit SaveGate` audit that runs AFTER Build,
//     in the if/else chain above the SavePackage call -- re-audited the empty collection and --
	//     because every clause of IsClean() was guarded by `> 0` -- declared it clean. That is
	//     the false green, and IsClean() now rejects SimVerts == 0 for exactly this reason.
	//
	// THE FIX: keep an owned array that the asset does not share, hand Build THAT, and give
	// SetClothCollections a copy so the move cannot drain it. Build then copies our collection
	// into a fresh destination of its own and the asset ends up holding real data.
	TArray<TSharedRef<const FManagedArrayCollection>> OwnedColls;
	OwnedColls.Add(Collection);
	// A COPY, not a move. `SetClothCollections` takes its parameter by rvalue reference
	// (ClothAsset.h:103) and does `ClothCollections = MoveTemp(InClothCollections)`
	// (ClothAsset.cpp:423), so passing OwnedColls itself would drain it and reintroduce the
	// same emptiness one call later -- a smaller version of the same bug.
	Asset->SetClothCollections(TArray<TSharedRef<const FManagedArrayCollection>>(OwnedColls),
	                           /*bReregisterComponents*/ false);

	// ---- [7.6] READ THE WEIGHTS BACK OFF THE ASSET, and refuse to save a root-bound cloak --
	// THIS IS THE GUARD AGAINST BOTH WRITE SITES, and it exists because the build-time fix
	// alone is not sufficient. Two engine sites can overwrite what was just written:
	//
	//   WRITE SITE 1, live, in memory. ClothAsset.cpp:551-561 runs INSIDE
	//   SetClothCollections above. If HasValidSkinweights is false -- including for the
	//   RENDER group, :558 -- :559 fires an ensure and :561 calls BindMeshToRootBone. So
	//   verifying only the arrays I wrote proves nothing: this read is of the ASSET, after
	//   the engine has had its turn with it.
	//
	//   WRITE SITE 2, on load, and it is the one that survives a rebuild.
	//   UChaosClothAsset::Serialize, ClothAsset.cpp:189, and inside it :212-233:
	//       if (Ar.CustomVer(FFortniteMainBranchObjectVersion::GUID)
	//             < FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation)
	//       { ... :224 MakeShared a COPY ... :225 BindMeshToRootBone(NewClothCollection)
	//         ... :226 ClothCollection = MoveTemp(NewClothCollection); }
	//   So a package saved BELOW that version has D4 re-applied on every load, silently,
	//   AFTER a correct fix. A build-time-only patch therefore does not hold.
	//
	//   WHY THIS GUARD SURVIVES SERIALIZE, stated precisely rather than hopefully:
	//     * That block is gated on the PACKAGE's recorded custom version, and the constant is
	//       FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation = 198
	//       (Engine/Source/Runtime/Core/Public/UObject/FortniteMainBranchObjectVersions.inl
	//       :608, FORTNITE_MAIN_VERSION(ClothAssetSkinweightsValidation, 198)). It is
	//       reachable from a game module -- the enum is in a Public header, included via
	//       UObject/FortniteMainBranchObjectVersion.h.
	//     * The package is created FRESH at this line by CreatePackage and saved by this same
	//       5.9 engine at the line below, so its container is stamped with this engine's
	//       LATEST version, which is >= 198 by construction and the :212 test is false.
	//     * Therefore write site 2 cannot fire on this asset. That is an argument, not a
	//       measurement -- which is exactly why the OBSERVATION below exists.
	//     * MEASURE IT, do not argue it: ClothAsset.cpp:228-229 emit
	//       "%ls had invalid simulation mesh skin weights. This asset must be resaved."
	//       A load with ZERO such lines is positive proof the weights survived. grep the
	//       session log for "must be resaved" -- zero hits is the receipt.
	//     * The regression that would be invisible to both of the above is caught by the
	//       test on this file's own loaded-from-disk asset,
	//       Tests/GNClothAssetTests.cpp::SimMeshIsSkinnedToRealBones. If Serialize ever
	//       re-binds, that test sees {0}/{1.0f} and goes red.
	//
	// And the reason the save is gated rather than merely reported: an empty or root-bound
	// cloth asset saves CLEANLY, opens cleanly, and drapes plausibly. A warning in a receipt
	// nobody reads is how the settings page shipped with one row.
	{
		const FReferenceSkeleton& RefSkeleton = Mesh->GetRefSkeleton();
		FGNClothSkinweightAudit Audit;
		AuditClothSkinweights(RefSkeleton, ConstColls(Asset), Audit);

		TMap<FString, float> N;
		N.Add(TEXT("sim_verts"), float(Audit.SimVerts));
		N.Add(TEXT("sim_skinned_to_nonzero"), float(Audit.SimSkinnedToNonZeroBone));
		N.Add(TEXT("sim_degenerate_root"), float(Audit.SimDegenerateRoot));
		N.Add(TEXT("sim_empty"), float(Audit.SimEmptyEntries));
		Pass(R, TEXT("skinning_readback"), N, Audit.Describe());

		if (!Audit.IsClean())
		{
			Fail(R, FString::Printf(
				TEXT("D4 readback FAILED -- refusing to save. %s. ClothAsset.cpp:559-561 (this ")
				TEXT("call) or :211-232 (on the next load) rebound the cloak to bone 0, whose ")
				TEXT("body is `BoneIndices[i]={0}; BoneWeights[i]={1.0f};` at ")
				TEXT("ClothGeometryTools.cpp:839-840."),
				*Audit.Describe()));
		}
	}

	FText ErrorText;
	FText VerboseText;
	// ⛔ NOT `ConstColls(Asset)`. That is the alias that emptied the asset; see the long note
	// above. `OwnedColls` is a separate array holding the same collection, so Build's
	// `OutClothCollections.Reset()` (:438) cannot reach it and its LOD loop at :446 runs once.
	Asset->Build(OwnedColls, nullptr, &ErrorText, &VerboseText);
	{
		TMap<FString, float> N;
		N.Add(TEXT("num_simulation_models"), float(Asset->GetNumClothSimulationModels()));
		N.Add(TEXT("error_text_len"), float(ErrorText.ToString().Len()));
		// The instrumentation that localises the defect: these four are read off the ASSET
		// after Build has had its turn, and they are the numbers that were silently zero.
		// `build_out_collections` is what Build left in the asset; `owned_in_collections` is
		// what we handed it. A 1 vs 1 with a nonzero vertex count on both sides means the
		// copy happened. `build_out_collections=1` with `sim_verts=0` is the pre-fix signature
		// and is now impossible, because Build cannot produce an empty collection from a
		// non-empty input without the save gate at the bottom refusing to save.
		N.Add(TEXT("build_out_collections"), float(ConstColls(Asset).Num()));
		N.Add(TEXT("owned_in_collections"), float(OwnedColls.Num()));
		int32 BuildOutSimVerts = 0;
		int32 BuildOutWeightMaps = 0;
		int32 BuildOutRenderVerts = 0;
		int32 BuildOutRenderFaces = 0;
		int32 BuildOutRenderPatterns = 0;
		bool bBuildOutRenderDataValid = true;
		for (const TSharedRef<const FManagedArrayCollection>& C : ConstColls(Asset))
		{
			const UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
			BuildOutSimVerts += F.GetNumSimVertices3D();
			BuildOutWeightMaps += F.GetWeightMapNames().Num();
			BuildOutRenderVerts += F.GetNumRenderVertices();
			BuildOutRenderFaces += F.GetNumRenderFaces();
			BuildOutRenderPatterns += F.GetNumRenderPatterns();
			bBuildOutRenderDataValid &= F.HasValidRenderData();
		}
		N.Add(TEXT("sim_verts"), float(BuildOutSimVerts));
		N.Add(TEXT("weight_maps"), float(BuildOutWeightMaps));

		// ---- the render group, read off the ASSET after Build --------------------------
		// These cannot be asserted inside stage [7.4], because Build is what derives them:
		// ClothAsset.cpp:487-502 populates Asset->Materials from the collection's per-pattern
		// paths, and ClothAssetBuilder.cpp:161-162 derives the LOD's section count from
		// GetNumRenderPatterns(). Before Build runs, all three numbers below are still absent.
		N.Add(TEXT("render_verts"), float(BuildOutRenderVerts));
		N.Add(TEXT("render_faces"), float(BuildOutRenderFaces));
		N.Add(TEXT("render_patterns"), float(BuildOutRenderPatterns));
		N.Add(TEXT("render_data_valid"), bBuildOutRenderDataValid ? 1.0f : 0.0f);
		// The material slot. NumMaterials == GetNumRenderPatterns() (ClothAssetBuilder.cpp:161)
		// and :493 emits an EMPTY slot on a failed TryLoad(), so the COUNT is right either way
		// and only the null-ness is a finding. This is the check that makes "count-only" stop
		// being enough for the material half of the contract.
		// `MaterialInterface`, not `Material` -- SkinnedAssetCommon.h:432, and the name
		// `Material` does not exist on FSkeletalMaterial (measured, C2039).
		const int32 NumMaterials = Asset->GetMaterials().Num();
		N.Add(TEXT("materials"), float(NumMaterials));
		const bool bMaterialBound =
			NumMaterials > 0 && Asset->GetMaterials()[0].MaterialInterface != nullptr;
		N.Add(TEXT("material_bound"), bMaterialBound ? 1.0f : 0.0f);
		// The render data the renderer will actually draw, via the same call
		// UChaosClothAsset::CreatePreviewAssetCopy uses to decide an asset is degraded
		// (ClothAsset.cpp:829-832). Zero here means the thumbnail would show a SIM-MODEL
		// PROXY rather than the cloak, which is the failure that looks most like success.
		float BuildOutTotalFaces = 0.0f;
		float BuildOutRenderSections = 0.0f;
		if (const FSkeletalMeshRenderData* const RenderData = Asset->GetResourceForRendering())
		{
			if (RenderData->LODRenderData.IsValidIndex(0))
			{
				BuildOutTotalFaces = float(RenderData->LODRenderData[0].GetTotalFaces());
				// `RenderSections`, not `Sections` -- SkeletalMeshLODRenderData.h:143. The
				// `Sections` in ClothAssetBuilder.cpp:162 is a different class: LODModel there is
				// an FSkeletalMeshLODRenderInfo. Naming the right member matters here because the
				// count IS the point -- 1 pattern must become 1 draw section.
				BuildOutRenderSections =
					float(RenderData->LODRenderData[0].RenderSections.Num());
			}
		}
		N.Add(TEXT("render_total_faces"), BuildOutTotalFaces);
		N.Add(TEXT("render_sections"), BuildOutRenderSections);
		if (!bBuildOutRenderDataValid || BuildOutRenderPatterns <= 0 ||
		    BuildOutRenderVerts <= 0 || BuildOutRenderFaces <= 0)
		{
			Fail(R, FString::Printf(
				TEXT("Build left %d render patterns / %d verts / %d faces in the asset ")
				TEXT("(HasValidRenderData=%d), expected 1 / %d / %d. CopySimMeshToRenderMesh ")
				TEXT("wrote them into the collection we handed Build, so a loss here means Build ")
				TEXT("did not copy the render group -- ClothAsset.cpp:482 ClothFacade.Initialize ")
				TEXT("is the step that would have dropped it."),
				BuildOutRenderPatterns, BuildOutRenderVerts, BuildOutRenderFaces,
				bBuildOutRenderDataValid ? 1 : 0, BuildOutSimVerts, BuildOutSimVerts));
		}
		if (!bMaterialBound)
		{
			Fail(R, FString::Printf(
				TEXT("Asset->GetMaterials() has %d entries and [0].Material is %s after Build. ")
				TEXT("ClothAsset.cpp:500 emits an EMPTY slot when TryLoad() fails, so the count is ")
				TEXT("right either way and the null IS the finding."),
				NumMaterials,
				NumMaterials > 0 ? TEXT("null") : TEXT("<no slots>")));
		}
		if (BuildOutTotalFaces <= 0.0f)
		{
			Fail(R, TEXT("Asset->GetResourceForRendering()->LODRenderData[0].GetTotalFaces() is 0 ")
			         TEXT("after Build. UChaosClothAsset::CreatePreviewAssetCopy (ClothAsset.cpp:")
			         TEXT("816-823) treats exactly this as DEGRADED and substitutes a sim-model ")
			         TEXT("preview, so a screenshot of this asset would look plausible and show ")
			         TEXT("the simulation mesh rather than the cloak."));
		}
		Pass(R, TEXT("build"), N, ErrorText.ToString());
	}
	if (!ErrorText.IsEmpty())
	{
		Fail(R, FString::Printf(TEXT("UChaosClothAsset::Build reported: %s"),
		                        *ErrorText.ToString()));
	}

	// ---- [9] solver configuration, AFTER the build ------------------------------------------
	// After, not before, and the difference is the whole defect: `Build` above constructs new
	// collections and copies the Solvers group only through `Initialize`, gated on
	// `Other.IsValid(Solvers) && Other.HasSolverElement()` (CollectionClothFacade.cpp:748).
	// Writing earlier therefore leaves the ASSET's collections at `FDefaultSolver`, i.e.
	// dt=0.03300 with ONE sub-step, while every read-back taken before Build reports the
	// authored values. ApplySolverToAsset() patches the asset's own collections and re-runs
	// `Build(nullptr)`, which is the call that rebuilds `ClothSimulationModel` from them
	// (ClothAsset.cpp:623, :647) -- the values must be in the model, not just in the data.
	if (!ApplySolverToAsset(Asset, R, TEXT("solver"), /*bRebuildSimulationModel=*/true))
	{
		Failures = R.Failures;
		return R;
	}
	// The gate is re-evaluated, not cached from the readback above: Build() at the line above
	// is another engine call that could in principle touch the collections, so the condition
	// that decides whether to save is the most recent one.
	FGNClothSkinweightAudit SaveGate;
	AuditClothSkinweights(Mesh->GetRefSkeleton(), ConstColls(Asset), SaveGate);

	if (Asset->GetNumClothSimulationModels() == 0)
	{
		Fail(R, TEXT("GetNumClothSimulationModels() == 0 after Build (ClothAsset.h:169-172). "
		             "The asset is an empty shell. Refusing to save it, because an empty "
		             "cloth asset saves cleanly and renders nothing -- the same failure "
		             "shape as a settings page whose only exit is a label."));
	}
	else if (!SaveGate.IsClean())
	{
		Fail(R, FString::Printf(
			TEXT("D4 gate re-checked after Build and still FAILED -- refusing to save. %s"),
			*SaveGate.Describe()));
	}
	else
	{
		const FString Pkg = FPackageName::LongPackageNameToFilename(
			PackageName, FPackageName::GetAssetPackageExtension());
		FSavePackageArgs SaveArgs;
		SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
		SaveArgs.SaveFlags = SAVE_NoError;
		const bool bSaved = UPackage::SavePackage(Package, Asset, *Pkg, SaveArgs);
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		// The file size is the cheap end-of-the-road probe, and it is the number that first
		// exposed this defect: the empty asset measured 5,279 B, because Build had replaced
		// the collection and there was nothing left to write. Recorded so a future run can
		// see the same number move.
		N.Add(TEXT("file_bytes"), bSaved ? float(IFileManager::Get().FileSize(*Pkg)) : 0.0f);
		Pass(R, TEXT("save"), N, Pkg);
		if (!bSaved)
		{
			Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *Pkg));
		}
		else
		{
			// ---- [7.7] RE-READ THE FILE, DO NOT TRUST THE OBJECT ----------------------------
			// Everything above this block reads the IN-MEMORY asset. That object and the bytes
			// on disk are different claims, and this whole defect lived in the gap between
			// them: the author reported 4,586 skinned vertices and the census, in a fresh
			// process, reported 0. So the last thing this function does is evict the asset from
			// memory and load the PACKAGE BACK, then measure the loaded copy.
			//
			// `ResetLoaders` is what makes this a real reload rather than a re-read of the same
			// object: without it `StaticLoadObject` finds the live UChaosClothAsset still in
			// memory and hands the same pointer straight back, which would make this stage a
			// no-op that always passes. `ResetLoaders(UObject* InOuter)` is Linker.h:677 -- it
			// takes the OUTER, not a package name, which is why a name here is a C2665 rather
			// than a silent no-op. The in-process reload is weaker evidence than a fresh
			// process -- it cannot catch a linker-state difference -- so it is a gate here and
			// the fresh-process census remains the receipt.
			CollectGarbage(GARBAGE_COLLECTION_KEEPFLAGS);
			ResetLoaders(Package);

			UChaosClothAsset* const Reloaded = Cast<UChaosClothAsset>(
				StaticLoadObject(nullptr, nullptr, *OutputAssetPath));
			if (Reloaded == nullptr)
			{
				Fail(R, FString::Printf(
					TEXT("[7.7] %s did not load back after being saved. A package that cannot be "
					     "re-read is not a package."), *OutputAssetPath));
			}
			else
			{
				int32 ReloadedSimVerts = 0;
				int32 ReloadedWeightMaps = 0;
				int32 ReloadedRenderVerts = 0;
				int32 ReloadedTethers = 0;
				bool bReloadedSimValid = true;
				for (const TSharedRef<const FManagedArrayCollection>& C : ConstColls(Reloaded))
				{
					const UE::Chaos::ClothAsset::FCollectionClothConstFacade F(C);
					bReloadedSimValid &= F.HasValidSimulationData();
					ReloadedSimVerts += F.GetNumSimVertices3D();
					ReloadedRenderVerts += F.GetNumRenderVertices();
					ReloadedTethers += F.GetTetherReferenceLength().Num();
					ReloadedWeightMaps += F.GetWeightMapNames().Num();
				}

				// The two custom versions that gate the two engine write sites, MEASURED on
				// the package that was just written rather than argued from first principles:
				//   FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation = 198
				//     gates ClothAsset.cpp:212-233, the load-time BindMeshToRootBone.
				//   FUE5MainStreamObjectVersion::ClothCollectionSingleLodSchema = 118
				//     gates ClothAsset.cpp:74-89, which calls ClothCollection->Reset() at :82
				//     and DefineSchema() at :84 -- i.e. it would discard every array on load.
				//     FArchive::CustomVer returns -1 for an ABSENT guid, and -1 < 118, so an
				//     unstamped package would take that branch. This is the number that says
				//     whether it did.
				// `UPackage::GetCustomVersions()` DOES NOT EXIST in this build -- that is a C2039, and
				// `UPackage` inherits no such accessor from UObject either.
				//
				// ⛔ AND `UPackage::GetLinkerCustomVersions()` IS ALSO THE WRONG CONTAINER,
				// MEASURED. It read -1 for BOTH GUIDs on a package whose arrays provably
				// survived this very reload: `ClothAsset.cpp:82` Reset()s the collection
				// outright when CustomVer < 118, and the numbers below read sim_verts=4586
				// and weight_maps=3, so CustomVer was >= 118 and that branch did NOT run.
				//
				// The reason is Package.h:598. `GetLinkerCustomVersions` returns the
				// PACKAGE-LEVEL `FAdditionalInfo::LinkerCustomVersion`, which the linker does
				// not populate from an object's `Ar.UsingCustomVersion` declarations.
				// `UChaosClothAsset::Serialize` declares its own two GUIDs at
				// `ClothAsset.cpp:196-197` (and `:72` for the stream one), and THOSE tags are
				// what `FArchive::CustomVer` reads back. The accessor for that is
				// `UObjectBaseUtility::GetLinkerCustomVersion(FGuid)`
				// (`ObjectBaseUtility.cpp:56`): it returns the linker's
				// `Summary.GetCustomVersionContainer()` when a loader exists - the same
				// container the archive reads - and falls back to the package-level one when
				// there is none. So THAT is what this stage reads now, and the package-level
				// reading is kept beside it so the difference is visible in the receipt
				// instead of being something the next reader has to rediscover.
				const int32 SkinVerNum =
					Reloaded->GetLinkerCustomVersion(FFortniteMainBranchObjectVersion::GUID);
				const int32 LodVerNum =
					Reloaded->GetLinkerCustomVersion(FUE5MainStreamObjectVersion::GUID);
				const FCustomVersionContainer& Versions =
					Reloaded->GetOutermost()->GetLinkerCustomVersions();
				const FCustomVersion* const SkinVer =
					Versions.GetVersion(FFortniteMainBranchObjectVersion::GUID);
				const FCustomVersion* const LodVer =
					Versions.GetVersion(FUE5MainStreamObjectVersion::GUID);

				// ⛔ AND THE VERSION IS ONLY A PROXY, so the stage now also measures the
				// BEHAVIOUR it stands in for. `ClothAsset.cpp:212-233` does exactly one
				// thing when it fires: it copies the collection and calls
				// `FClothGeometryTools::BindMeshToRootBone` (:225) - the degenerate bind this
				// whole author exists to avoid, BoneIndices={0} and BoneWeights={1.0f} for
				// every vertex (ClothGeometryTools.cpp:839-840). So "did Serialize weld the
				// cloak to bone 0" is answerable by auditing the RELOADED collection's skin
				// weights, which is a direct measurement of the outcome rather than an
				// inference from a number. The audit is the gate; the version corroborates.
				FGNClothSkinweightAudit ReloadAudit;
				AuditClothSkinweights(Reloaded->GetRefSkeleton(), ConstColls(Reloaded), ReloadAudit);

				TMap<FString, float> M;
				M.Add(TEXT("sim_verts"), float(ReloadedSimVerts));
				M.Add(TEXT("render_verts"), float(ReloadedRenderVerts));
				M.Add(TEXT("weight_maps"), float(ReloadedWeightMaps));
				M.Add(TEXT("tethers"), float(ReloadedTethers));
				M.Add(TEXT("sim_data_valid"), bReloadedSimValid ? 1.0f : 0.0f);
				M.Add(TEXT("num_collections"), float(ConstColls(Reloaded).Num()));
				M.Add(TEXT("num_simulation_models"), float(Reloaded->GetNumClothSimulationModels()));
				M.Add(TEXT("reloaded_sim_skinned_to_nonzero"), float(ReloadAudit.SimSkinnedToNonZeroBone));
				M.Add(TEXT("reloaded_sim_degenerate_root"), float(ReloadAudit.SimDegenerateRoot));
				M.Add(TEXT("reloaded_sim_verts"), float(ReloadAudit.SimVerts));
				// ⛔ ADDED 2026-10-04 (lane W4-R5). The render half of the SAME audit,
				// which was computed from the reloaded collection and then dropped on
				// the floor -- the receipt carried six `reloaded_` keys and every one of
				// them was about the sim mesh. A receipt that cannot say what the render
				// group looks like on disk is a receipt about half the asset, and the
				// half that is actually drawn.
				M.Add(TEXT("reloaded_render_verts"), float(ReloadAudit.RenderVerts));
				M.Add(TEXT("reloaded_render_faces"), float(ReloadAudit.RenderFaces));
				M.Add(TEXT("reloaded_render_patterns"), float(ReloadAudit.RenderPatterns));
				M.Add(TEXT("reloaded_render_degenerate_root"), float(ReloadAudit.RenderDegenerateRoot));
				M.Add(TEXT("reloaded_render_empty"), float(ReloadAudit.RenderEmptyEntries));
				M.Add(TEXT("reloaded_render_data_valid"), ReloadAudit.bAllRenderDataValid ? 1.0f : 0.0f);
				M.Add(TEXT("reloaded_render_distinct_bones"), float(ReloadAudit.RenderDistinctBones));
				M.Add(TEXT("reloaded_render_z_min_cm"), ReloadAudit.RenderZMin);
				M.Add(TEXT("reloaded_render_z_max_cm"), ReloadAudit.RenderZMax);
				// The ARCHIVE's reading - the container FArchive::CustomVer consults.
				M.Add(TEXT("archive_skinweights_version"), float(SkinVerNum));
				M.Add(TEXT("archive_single_lod_schema_version"), float(LodVerNum));
				// The PACKAGE container's reading, kept so the gap between the two is in the
				// receipt rather than in the next reader's head.
				M.Add(TEXT("pkg_skinweights_version"),
				      SkinVer ? float(SkinVer->Version) : -1.0f);
				M.Add(TEXT("pkg_single_lod_schema_version"),
				      LodVer ? float(LodVer->Version) : -1.0f);
				M.Add(TEXT("engine_skinweights_version"),
				      float(int32(FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation)));
				M.Add(TEXT("engine_single_lod_schema_version"),
				      float(int32(FUE5MainStreamObjectVersion::ClothCollectionSingleLodSchema)));
				Pass(R, TEXT("reload"), M, FString::Printf(
					TEXT("read back %s from disk, not the in-memory object; archive_ version "
						 "pair is UObjectBaseUtility::GetLinkerCustomVersion's, pkg_ pair is "
						 "the package container's"), *Pkg));

				// THE GATE. `sim_verts == 0` is the exact number the fresh-process census
				// reported, so it is the exact number asserted here. The skinweight version
				// is asserted too, because "the arrays came back" and "the engine will not
				// silently re-bind them to bone 0 on the next load" are separate claims.
				if (ReloadedSimVerts <= 0)
				{
					Fail(R, FString::Printf(
						TEXT("[7.7] the saved file reads back with sim_verts=%d. The author "
						     "reported %d before the save, so the arrays were lost between "
						     "Build() and the package write -- this stage exists to catch that "
						     "and it just did."),
						ReloadedSimVerts, SaveGate.SimVerts));
				}
				if (ReloadedWeightMaps <= 0)
				{
					Fail(R, FString::Printf(
						TEXT("[7.7] the saved file reads back with weight_maps=%d. AddWeightMap "
						     "wrote three and the solver silently drops any map whose length "
						     "is not NumSimVertices3D."),
						ReloadedWeightMaps));
				}
				// THE DECISIVE GATE: did the load re-bind the cloak to the skeleton root?
				// This replaces a version-number gate, and it is strictly stronger: a version
				// is a proxy for a behaviour, and this IS the behaviour.
				if (ReloadAudit.SimVerts <= 0)
				{
					Fail(R, TEXT("[7.7] the reloaded asset has no simulation mesh at all, so "
						"every skin-weight assertion below would pass vacuously. Failing loudly "
						"rather than reporting a clean run on an empty collection."));
				}
				else if (ReloadAudit.SimDegenerateRoot > 0)
				{
					Fail(R, FString::Printf(
						TEXT("[7.7] %d of the %d reloaded simulation vertices are bound to bone 0 "
						     "at weight 1.0 - exactly what ClothAsset.cpp:225 (BindMeshToRootBone) "
						     "writes. Serialize re-bound the cloak on load, so it drapes plausibly "
						     "and ignores the spine entirely."),
						ReloadAudit.SimDegenerateRoot, ReloadAudit.SimVerts));
				}
				else if (ReloadAudit.SimSkinnedToNonZeroBone < ReloadAudit.SimVerts)
				{
					Fail(R, FString::Printf(
						TEXT("[7.7] only %d of %d reloaded simulation vertices carry a non-zero "
						     "skin weight. The weights did not survive the package write."),
						ReloadAudit.SimSkinnedToNonZeroBone, ReloadAudit.SimVerts));
				}

				// ---- AND NOW THE RENDER HALF, WHICH IS THE ONE THAT WAS MISSING -------
				//
				// ⛔ ADDED 2026-10-04 (lane W4-R5). The audit object above is produced by
				// AuditClothSkinweights, which fills BOTH halves -- SimDegenerateRoot at :437
				// and RenderDegenerateRoot at :537 -- and this stage then gated only the sim
				// half. The render value was computed from the RELOADED collection and
				// discarded. Its own banner at :2125-2133 says the audit is the gate and
				// the version only corroborates, so the half that is discarded is half the
				// claim the comment makes.
				//
				// WHY IT IS REACHABLE RATHER THAN HYPOTHETICAL. ClothAsset.cpp:212-233 runs
				// its repair on load and calls, at :225,
				//   BindMeshToRootBone(NewClothCollection, !bHasValidSimSkinweights,
				//                                    !bHasValidRenderSkinweights);
				// The two flags are INDEPENDENT. bBindSimMesh and bBindRenderMesh are two
				// separate parameters (ClothGeometryTools.cpp:820-823) driving two separate
				// loops (:831-842 sim, :844-855 render), so a collection whose SIM weights are
				// valid and whose RENDER weights are not gets `false, true` -- the render mesh
				// is welded to bone 0 and the sim mesh is left completely alone. Every sim
				// gate above passes on exactly that state. So the one defect this whole author
				// exists to prevent -- a render group welded to the root -- passed the gate
				// that was supposed to catch it, by construction.
				//
				// WHY NO ENGINE FIX IS AVAILABLE, MEASURED NOT ASSUMED. The engine's only
				// skin-weight predicate is HasValidSkinweights, ClothAsset.cpp:44-67, and it
				// asks two things: is each array non-empty (:53) and is each index a real bone
				// (:59). It never looks at the distribution and never looks at a weight
				// value. `{0}` with weight `{1.0f}` passes it, because bone 0 is a real bone.
				// So a fully root-bound render group returns TRUE at :66, :224 never fires,
				// :552's ensureAlwaysMsgf never fires, and bAllRenderDataValid is still 1.
				// There is no engine-side signal to gate on, which is why the gate is here.
				//
				// NON-VACUITY, and it is checked in this order on purpose. A `> 0` guard is
				// the shape that made the previous version of IsClean() pass by testing
				// nothing (see :286-299): with zero render vertices no counter can move and
				// the gate is silent. So RenderVerts is demanded FIRST, non-zero, and only
				// then is degeneracy read. RenderVerts <= 0 on a reloaded asset is itself a
				// failure -- it is the state CA_GN_Cloak once shipped in.
				if (ReloadAudit.RenderVerts <= 0)
				{
					Fail(R, FString::Printf(
						TEXT("[7.7] the reloaded asset has %d render patterns / %d render vertices "
						     "/ %d render faces. The cloak SIMULATES and RENDERS NOTHING: "
						     "ClothAssetBuilder.cpp:161-162 derives NumSections from "
						     "GetNumRenderPatterns(), so there is no FSkelMeshSection to draw, "
						     "and UChaosClothAsset::CreatePreviewAssetCopy (ClothAsset.cpp:829-835) "
						     "substitutes a SIM-MODEL PREVIEW so a thumbnail of this asset looks "
						     "plausible and is not the cloak. Checked before the degeneracy "
						     "clauses below because all of them are vacuous at zero vertices."),
						ReloadAudit.RenderPatterns, ReloadAudit.RenderVerts,
						ReloadAudit.RenderFaces));
				}
				else if (!ReloadAudit.bAllRenderDataValid)
				{
					Fail(R, TEXT("[7.7] HasValidRenderData() is false on the RELOADED asset "
						"(CollectionClothFacade.cpp:37-43). The in-memory gate accepted this "
						"collection, so the save round-trip lost render data."));
				}
				else if (ReloadAudit.RenderEmptyEntries > 0)
				{
					Fail(R, FString::Printf(
						TEXT("[7.7] %d of the %d reloaded render vertices have an EMPTY bone "
						     "index or weight array. That is the D4 state on the render group: "
						     "the arrays are sized and never written."),
						ReloadAudit.RenderEmptyEntries, ReloadAudit.RenderVerts));
				}
				else if (ReloadAudit.RenderDegenerateRoot > 0)
				{
					Fail(R, FString::Printf(
						TEXT("[7.7] %d of the %d reloaded RENDER vertices are bound to bone 0 at "
						     "weight 1.0 - the literal body of ClothGeometryTools.cpp:852-853, "
						     "reached through ClothAsset.cpp:225's BindMeshToRootBone with "
						     "bBindSimMesh=false and bBindRenderMesh=true. The simulation mesh "
						     "is correctly skinned, which is why every sim gate above passed; "
						     "the render mesh is the one the player sees, and it now drapes "
						     "plausibly off the skeleton root and ignores the spine entirely. "
						     "Nothing in the engine reports this: HasValidSkinweights "
						     "(ClothAsset.cpp:44-67) only asks whether each index is a real bone, "
						     "and bone 0 is one."),
						ReloadAudit.RenderDegenerateRoot, ReloadAudit.RenderVerts));
				}
				// The generalization, and it is the one that would have caught the case
				// above without knowing which bone the engine picked. A render group whose
				// vertices ALL carry the identical single (bone, weight=1.0) signature is
				// flat-filled by definition, whatever the index is: no position-based
				// transfer over a sheet spanning 3.2-144.0 cm can return one bone for the
				// whole garment, because the nearest body triangle at the hem is a leg and at
				// the collar it is a clavicle. The measured value on a healthy asset is far
				// from this bound -- 12 distinct bones, with 712 of 4586 vertices (15.53%)
				// OFF the dominant one -- so the threshold is the structural ceiling rather
				// than a number fitted to the data.
				else if (ReloadAudit.RenderDistinctBones < 2)
				{
					Fail(R, FString::Printf(
						TEXT("[7.7] the reloaded render group resolves to %d distinct bone(s). A "
						     "sheet spanning %.1f-%.1f cm cannot be nearest-triangle skinned to a "
						     "single bone, so this is a flat fill wearing a non-zero bone index "
						     "-- the same defect as root-binding, one index away from being "
						     "invisible to the {0}/{1.0} check above."),
						ReloadAudit.RenderDistinctBones, ReloadAudit.RenderZMin,
						ReloadAudit.RenderZMax));
				}
				// The version is asserted too, as CORROBORATION and not as the claim: the
				// audit above is what proves the behaviour, and this is the number that
				// explains it. A version that disagrees with a PASSING audit is a defect in
				// this reading rather than in the asset, so it is reported and not failed on -
				// and saying so here is the point, because the previous version of this gate
				// failed on the proxy and would have kept failing on a healthy asset.
				if (SkinVerNum < int32(FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation))
				{
					// `UE_LOG`, not `AddInfo`: this is a library UFUNCTION, not a test, and
					// FAutomationTestBase's reporting helpers do not exist here. The line is
					// still the receipt - it lands in the session log under LogGNClothAuthor,
					// which is where the "must be resaved" grep reads from.
					UE_LOG(LogGNClothAuthor, Display,
						TEXT("[7.7] the ARCHIVE reports FFortniteMainBranchObjectVersion %d "
							 "(package container: %d), below ClothAssetSkinweightsValidation (%d) "
							 "- and the reloaded audit found %d degenerate-root vertices out of "
							 "%d, so ClothAsset.cpp:212 did not fire. Read the audit, not the "
							 "version: :225 is the only thing that version gates, and the audit "
							 "measures :225's effect directly."),
						SkinVerNum, SkinVer ? int32(SkinVer->Version) : -1,
						int32(FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation),
						ReloadAudit.SimDegenerateRoot, ReloadAudit.SimVerts);
				}
			}
		}
	}

	R.bPassed = R.Failures.IsEmpty();
	Failures = R.Failures;
	return R;
}

// =====================================================================================
// GNClothSimSheetDecode -- the text decoders behind ImportClothSimSheet().
//
// ⛔ WHY THERE IS NO INTERCHANGE IMPORT HERE. The previous version of this function refused,
//   at :1310, on the stated grounds that the decode "needs an editor-only Interchange FBX
//   import (scale 1.0, fresh asset name) to read the sim mesh's vertex order and
//   LayerElementColor". That reason was FALSE and has been measured away.
//
//   _staging/geo/GN_CloakCloth_sim.fbx is 101 lines of ASCII, 667,143 bytes, read with
//   [System.IO.File]::ReadAllLines. Every array the sheet needs is a plain comma-separated
//   float list on ONE line, and the six node headers are:
//
//     :33  Vertices: *13758 {            body :34
//     :36  PolygonVertexIndex: *27000 {  body :37
//     :45  Normals: *13758 {             body :46
//     :54  Colors: *18344 {              body :55
//     :63  UV: *9172 {                   body :64
//     :66  UVIndex: *4586 {              body :67
//
//   There is no FBX SDK, no Interchange, no UAssetImportTask, no stale-asset cache and no
//   unit-conversion step anywhere in this path. The header declares UnitScaleFactor 100
//   (:20) and the geometry is in METRES (:3), so the x100 that turns metres into UE units
//   is applied HERE, explicitly, by this code -- and it is checked against
//   bounds_cm_predicted rather than trusted. An importer would have applied it invisibly.
//
// ⚠️ COMPILE SURFACE, all re-read against this engine tree on 2026-10-04. Three of the
//   obvious spellings do NOT exist here, and each was a hard C1083/C2061 rather than a
//   deprecation:
//     * FString::ParseIntoArrayLines DOES exist, but not in Containers/UnrealString.h --
//       it is in Containers/UnrealString.h.inl:1770, which UnrealString.h:18 includes.
//     * FCString::Strtod does NOT exist in this build's Misc/CString.h. Only Atod (:515)
//       and Atoi (:500) do. So no Strtod-based scanner.
//     * FString::Split has only the two-way LeftS/RightS form here
//       (UnrealString.h.inl:1325/:1329); there is no TArray-filling overload, so the
//       comma split uses ParseIntoArray (UnrealString.h.inl:1746).
//   Json is already in GrandpaNight.Build.cs:38, so Dom/JsonObject.h and
//   Serialization/JsonSerializer.h add NO module dependency.
// =====================================================================================
namespace GNClothSimSheetDecode
{
	// ---- refusal plumbing ----------------------------------------------------------------
	// Every refusal is emitted as "<key>: <detail>" and the list is joined with " | ". The
	// keys are stable tokens, not prose, so a caller -- a Python lane, a test, or a grep --
	// can branch on one without reading an English sentence. The full key list is
	// enumerated on the declaration in GNClothCollectionAuthor.h.
	using FReasons = TArray<FString>;

	static void SheetReason(FReasons& R, const TCHAR* Key, const FString& Detail)
	{
		R.Add(FString::Printf(TEXT("%s: %s"), Key, *Detail));
	}

	static FString SheetJoinReasons(const FReasons& R)
	{
		FString Out;
		for (const FString& S : R)
		{
			if (!Out.IsEmpty())
			{
				Out += TEXT(" | ");
			}
			Out += S;
		}
		return Out;
	}

	// ---- one FBX array node ---------------------------------------------------------------
	// An FBX array is a header line `Name: *COUNT {` followed by a body line `a: v,v,v,...`.
struct FSheetFbxNode
	{
		int32 Declared = 0;
		TArray<double> Values;
		/** Tokens rejected by IsNumeric(). COUNTED, never defaulted to 0. */
		int32 Malformed = 0;
		FString FirstMalformed;
		bool bHeaderFound = false;
	};

/** One FBX node, by its header key. Shared by the reader and the malformed-token report. */
struct FSheetFbxNodeRef
{
	const TCHAR* Key;
	FSheetFbxNode* Node;
};

/**
 * Locate one node and parse its body.
 *
 * WHY IsNumeric() GATES THE VALUE AND NOT THE OTHER WAY ROUND. FCString::Atod
 * (Misc/CString.h:515) returns 0.0 for anything it cannot read, so a malformed token would
 * enter the sheet as a REAL ZERO and surface much later as a pin mask that quietly does not
 * pin -- with no path back to the token that caused it. FString::IsNumeric()
 * (Containers/UnrealString.h.inl:1362) is the engine's own "digits, at most one dot,
 * optionally signed" predicate (String/Numeric.h:11-16) and is an exact fit for this file:
 * all 88,558 tokens across the six body lines match ^[+-]?[0-9]+(\.[0-9]+)?$ with zero
 * embedded whitespace, zero exponents and zero nan/inf, measured this session. So anything it
 * rejects really is malformed, and it is counted instead of defaulted.
 *
 * Returns false for a header it cannot read, a body it cannot find, or an absent node.
 * bHeaderFound distinguishes the last one, so the caller can say WHICH.
 */
static bool SheetReadFbxNode(const TArray<FString>& Lines, const TCHAR* Key, FSheetFbxNode& Out)
{
	const FString Prefix = FString::Printf(TEXT("%s: *"), Key);
	for (int32 i = 0; i < Lines.Num(); ++i)
	{
		FString Head = Lines[i];
		Head.TrimStartAndEndInline();
		// The header lines are indented 8 spaces on this file. StartsWith on the RAW line
		// would match nothing and look exactly like a file that carries no arrays at all.
		if (!Head.StartsWith(Prefix, ESearchCase::CaseSensitive))
		{
			continue;
		}
		Out.bHeaderFound = true;
		const int32 Star = Head.Find(TEXT("*"), ESearchCase::CaseSensitive);
		const int32 Brace = Head.Find(TEXT("{"), ESearchCase::CaseSensitive);
		if (Star == INDEX_NONE || Brace == INDEX_NONE || Brace < Star + 2)
		{
			return false;
		}
		Out.Declared = FCString::Atoi(*Head.Mid(Star + 1, Brace - Star - 1));

		if (i + 1 >= Lines.Num())
		{
			return false;   // header present, payload absent
		}
		FString Body = Lines[i + 1];
		Body.TrimStartAndEndInline();
		const int32 Marker = Body.Find(TEXT("a:"), ESearchCase::CaseSensitive);
		if (Marker == INDEX_NONE)
		{
			return false;   // the next line is not an `a:` payload
		}
		Body = Body.Mid(Marker + 2);
		Body.TrimStartAndEndInline();

		TArray<FString> Tokens;
		// bInCullEmpty=false on purpose. A stray or trailing comma yields an EMPTY token,
		// which IsNumeric() rejects, which lands in Malformed. Culling empties would hide
		// exactly the malformation this counter exists to catch.
		Body.ParseIntoArray(Tokens, TEXT(","), /*bInCullEmpty=*/false);
		Out.Values.Reserve(Tokens.Num());
		for (const FString& Tok : Tokens)
		{
			if (!Tok.IsNumeric())
			{
				++Out.Malformed;
				if (Out.FirstMalformed.IsEmpty())
				{
					Out.FirstMalformed = Tok;
				}
				continue;
			}
			Out.Values.Add(FCString::Atod(*Tok));
		}
		return true;
	}
	return false;
}

// ---- JSON accessors that cannot default ------------------------------------------------
// GetNumberField (Dom/JsonObject.h:406) is deliberately NOT used anywhere below. A missing key
// would come back as 0.0, and an authored 0 is a real value in this file -- pin weight 0 IS
// the free region. So "absent" and "authored zero" would be the same number, which is exactly
// the disease recorded at AGENTS.md section 3 trap 6, where project_point_to_navigation's
// query_extent defaulted to (0,0,0), matched nothing, and was read for a week as "these meshes
// carry no collision". TryGetNumberField (Dom/JsonObject.h:414/:417/:426) and the TryGet*Field
// family on FJsonValue (Dom/JsonValue.h:44/:83/:89) distinguish the two, so every read below
// returns a bool and a refusal names the key that was absent.
static bool SheetJsonNum(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, double& Out)
{
	return O.IsValid() && O->TryGetNumberField(Key, Out);
}
static bool SheetJsonInt(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, int64& Out)
{
	double D = 0.0;
	if (!SheetJsonNum(O, Key, D))
	{
		return false;
	}
	Out = static_cast<int64>(D);
	return true;
}
static bool SheetJsonObj(const TSharedPtr<FJsonObject>& O, const TCHAR* Key,
                const TSharedPtr<FJsonObject>*& Out)
{
	return O.IsValid() && O->TryGetObjectField(Key, Out) && Out != nullptr && Out->IsValid();
}
static bool SheetJsonArr(const TSharedPtr<FJsonObject>& O, const TCHAR* Key,
                const TArray<TSharedPtr<FJsonValue>>*& Out)
{
	return O.IsValid() && O->TryGetArrayField(Key, Out) && Out != nullptr;
}
static bool SheetJsonStr(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, FString& Out)
{
	return O.IsValid() && O->TryGetStringField(Key, Out);
}
/** A two-number [lo,hi] axis range: bounds_m.x, bounds_cm_predicted.z, and so on. */
static bool SheetJsonAxis2(const TSharedPtr<FJsonObject>& O, const TCHAR* Key, double& Lo, double& Hi)
{
	const TArray<TSharedPtr<FJsonValue>>* A = nullptr;
	if (!SheetJsonArr(O, Key, A) || A->Num() != 2)
	{
		return false;
	}
	const TSharedPtr<FJsonValue>& LoV = (*A)[0];
	const TSharedPtr<FJsonValue>& HiV = (*A)[1];
	if (!LoV.IsValid() || !HiV.IsValid())
	{
		return false;
	}
	return LoV->TryGetNumber(Lo) && HiV->TryGetNumber(Hi);
}
}  // namespace GNClothSimSheetDecode

// =====================================================================================
// ImportClothSimSheet -- decode GN_CloakCloth_sim.fbx + .pin.json into GClothSimSheetCache.
//
// WHY THIS NEEDS A BODY AT ALL, and not a `return false` on one line
//   It is declared UFUNCTION(BlueprintCallable) at GNClothCollectionAuthor.h:277-280. UHT
//   emits a static exec wrapper that calls the function by name, so a declaration with no
//   definition is not a dead branch -- it is an unresolved external at LINK, and the whole
//   game module fails to link, taking every other test in the project with it.
//
// WHAT IT DOES NOW, and the contract it keeps
//   It fills all six arrays of FGNClothSimSheet plus the three mirror constants, verifies
//   the decode against the sidecar, and only then ASSIGNS GClothSimSheetCache -- last, so
//   any refusal below leaves the cache empty and AuthorClothAsset's stage-4 gate at :838
//   fires by name. A partially filled sheet is the one outcome strictly worse than an empty
//   one, and the completeness gate at :869-906 exists precisely because that was possible.
//
// TWO CONSTRAINTS ON THE CALLER, both unchanged and both from the code
//   1. SAME PROCESS. GClothSimSheetCache is a file-scope global (:63) and this function
//      RESETS it on entry. Two editor invocations will not work; the second wipes the
//      first's sheet.
//   2. Failures is ASSIGNED, not appended, by all three entry points (:710, :1229, and
//      Failures.Reset() below), so a Blueprint caller may hand the same variable in twice.
//
// NOT EDITOR-ONLY, and deliberately so: every call here is Core (FFileHelper, FString) or
// Json (FJsonSerializer). There is no WITH_EDITOR gate on this path and none is needed.
// =====================================================================================
bool UGNClothAuthorLibrary::ImportClothSimSheet(
	const FString& FbxPath, const FString& JsonPath, FString& Failures)
{
	using namespace GNClothSimSheetDecode;

	FReasons R;

	// Failures is ASSIGNED by AuthorClothAsset and CensusClothAsset, and a Blueprint caller
	// can hand the same variable in twice. Clear it first so this function cannot report a
	// previous call's failures as its own.
	Failures.Reset();

	// The cache is a process-global that nothing resets on success, so a failed import must
	// not leave a previous run's sheet in place for AuthorClothAsset to pick up as if it
	// were fresh.
	GClothSimSheetCache.Reset();

	// ---- [0] both inputs present and non-empty, ON THIS MACHINE ----------------------------
	// A path that exists on the author's box and not on the build box reads identically to a
	// typo, so the size is measured rather than the existence assumed.
	int64 FbxBytes = IFileManager::Get().FileSize(*FbxPath);
	int64 JsonBytes = IFileManager::Get().FileSize(*JsonPath);
	if (FbxBytes <= 0)
	{
		SheetReason(R, TEXT("fbx.missing"),
			FString::Printf(TEXT("'%s' is missing or empty; FileSize reports %lld"),
			                *FbxPath, static_cast<long long>(FbxBytes)));
	}
	if (JsonBytes <= 0)
	{
		SheetReason(R, TEXT("json.missing"),
			FString::Printf(TEXT("'%s' is missing or empty; FileSize reports %lld"),
			                *JsonPath, static_cast<long long>(JsonBytes)));
	}
	if (R.Num() > 0)
	{
		Failures = SheetJoinReasons(R);
		UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet: %s"), *Failures);
		return false;
	}

	// ---- [1] read both files as TEXT --------------------------------------------------------
	// LoadFileToString, not a byte read and not an importer. The FBX is ASCII (measured: all
	// 101 lines printable, every array a plain comma-separated float list) and the sidecar is
	// JSON. Neither needs a binary path, and neither has a stale-asset cache to go wrong.
	FString FbxText;
	FString JsonText;
	if (!FFileHelper::LoadFileToString(FbxText, *FbxPath))
	{
		SheetReason(R, TEXT("fbx.read"),
			FString::Printf(TEXT("LoadFileToString failed on '%s'"), *FbxPath));
	}
	if (!FFileHelper::LoadFileToString(JsonText, *JsonPath))
	{
		SheetReason(R, TEXT("json.read"),
			FString::Printf(TEXT("LoadFileToString failed on '%s'"), *JsonPath));
	}
	if (R.Num() > 0)
	{
		Failures = SheetJoinReasons(R);
		UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet: %s"), *Failures);
		return false;
	}

	TArray<FString> Lines;
	// bInCullEmpty=false so line indices stay faithful to the file. SheetReadFbxNode then requires the
	// line after a header to actually start with `a:`, so a blank line cannot be mistaken for
	// a payload -- it becomes a refusal instead.
	FbxText.ParseIntoArrayLines(Lines, /*bInCullEmpty=*/false);

	TSharedPtr<FJsonObject> Root;
	{
		const TSharedRef<TJsonReader<TCHAR>> Reader = TJsonReaderFactory<TCHAR>::Create(JsonText);
		// FJsonSerializer is an alias for TJsonSerializer<FJsonSerializerPolicy_JsonObject>
		// (Serialization/JsonSerializer.h:676), whose FMapOfValues is TSharedPtr<FJsonObject>
		// (:18) -- that is the overload taken here.
		if (!FJsonSerializer::Deserialize(Reader, Root) || !Root.IsValid())
		{
			SheetReason(R, TEXT("json.parse"),
				FString::Printf(TEXT("FJsonSerializer::Deserialize failed on '%s'"), *JsonPath));
			Failures = SheetJoinReasons(R);
			UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet: %s"), *Failures);
			return false;
		}
	}

	// ---- [2] the six FBX nodes --------------------------------------------------------------
	FSheetFbxNode NVert, NPoly, NNrm, NCol, NUV, NUVI;
	const FSheetFbxNodeRef Nodes[] = {
		{TEXT("Vertices"), &NVert},        {TEXT("PolygonVertexIndex"), &NPoly},
		{TEXT("Normals"), &NNrm},          {TEXT("Colors"), &NCol},
		{TEXT("UV"), &NUV},               {TEXT("UVIndex"), &NUVI},
	};
	for (const FSheetFbxNodeRef& N : Nodes)
	{
		if (SheetReadFbxNode(Lines, N.Key, *N.Node))
		{
			continue;
		}
		SheetReason(R, *FString::Printf(TEXT("fbx.node.%s"),
			N.Node->bHeaderFound ? TEXT("unreadable") : TEXT("absent")),
			FString::Printf(TEXT("'%s: *' %s in %s (%d lines). Expected the FBX form "
			                     "`Name: *COUNT {` on one line and `a: v,v,...` on the next."),
			                N.Key,
			                N.Node->bHeaderFound ? TEXT("was found but could not be read")
			                                      : TEXT("does not appear"),
			                *FbxPath, Lines.Num()));
		// Poison the declared count so no later stage can size an array from a node that was
		// never read. A header that parsed but whose body is absent is the dangerous case:
		// Declared would otherwise be a real number over an empty array.
		N.Node->Declared = INDEX_NONE;
	}
	// Every malformed token in the file, named per node, before anything else. A decode that
	// quietly substitutes 0 for a token it could not read is the exact failure mode this
	// function exists to prevent, so it is reported AND fatal.
	for (const FSheetFbxNodeRef& N : Nodes)
	{
		if (N.Node->Malformed > 0)
		{
			SheetReason(R, *FString::Printf(TEXT("fbx.%s.malformed"), N.Key),
				FString::Printf(TEXT("%d tokens after '%s: *' are not a bare decimal; first was "
				                     "'%s'. Refusing rather than defaulting them to 0."),
				                N.Node->Malformed, N.Key, *N.Node->FirstMalformed));
		}
	}

	// ---- [3] the sidecar's scalars, read BEFORE the arrays are sized from them ---------------
	// counts, pin and tatter are read first so that every array size in [4] is checked against
	// an INDEPENDENT statement of the same quantity, from a different file, rather than
	// against itself.
	const TSharedPtr<FJsonObject>* CountsObj = nullptr;
	const TSharedPtr<FJsonObject>* PinObj = nullptr;
	const TSharedPtr<FJsonObject>* TatterObj = nullptr;
	const TSharedPtr<FJsonObject>* BoundsM = nullptr;
	const TSharedPtr<FJsonObject>* BoundsCm = nullptr;
	const TSharedPtr<FJsonObject>* EdgeObj = nullptr;
	int64 JsonRings = 0, JsonSeg = 0, JsonAuthored = 0, JsonUsed = 0, JsonTris = 0;
	int64 JsonFullyPinned = 0, JsonBoundary = 0, JsonNonManifold = 0, NotchSegments = 0;
	double JsonZ0 = 0.0, JsonZ1 = 0.0, JsonHemCm = 0.0;
	double EdgeMinM = 0.0, EdgeMedianM = 0.0, EdgeMaxM = 0.0;
	FString Licence;
	{
		if (!SheetJsonObj(Root, TEXT("counts"), CountsObj))   { SheetReason(R, TEXT("json.field.counts"), TEXT("missing or not an object")); }
		if (!SheetJsonObj(Root, TEXT("pin"), PinObj))         { SheetReason(R, TEXT("json.field.pin"), TEXT("missing or not an object")); }
		if (!SheetJsonObj(Root, TEXT("tatter"), TatterObj))   { SheetReason(R, TEXT("json.field.tatter"), TEXT("missing or not an object")); }
		if (!SheetJsonObj(Root, TEXT("bounds_m"), BoundsM))   { SheetReason(R, TEXT("json.field.bounds_m"), TEXT("missing or not an object")); }
		if (!SheetJsonObj(Root, TEXT("edge_length_m"), EdgeObj)) { SheetReason(R, TEXT("json.field.edge_length_m"), TEXT("missing or not an object")); }
		if (!SheetJsonObj(Root, TEXT("bounds_cm_predicted"), BoundsCm))
		{
			SheetReason(R, TEXT("json.field.bounds_cm_predicted"), TEXT("missing or not an object"));
		}
		if (!SheetJsonStr(Root, TEXT("licence"), Licence) || Licence.IsEmpty())
		{
			// Provenance is a hard project rule (AGENTS.md section 2.6). A sim sheet whose
			// licence line is absent is a sheet nobody can account for, so this refuses.
			SheetReason(R, TEXT("json.field.licence"), TEXT("missing or empty"));
		}
		if (CountsObj)
		{
			// ⛔ counts has FIVE keys -- rings, seg, verts_authored, verts_used, tris
			// (pin.json:28-32). There is NO counts.pin.fully_pinned: the pinned count is a
			// TOP-LEVEL sibling at pin.json:36. Reading counts.pin here returns FALSE, not 0,
			// and that distinction is the entire reason the accessors above return bool.
			if (!SheetJsonInt(*CountsObj, TEXT("rings"), JsonRings))             { SheetReason(R, TEXT("json.field.counts.rings"), TEXT("missing or not a number")); }
			if (!SheetJsonInt(*CountsObj, TEXT("seg"), JsonSeg))                 { SheetReason(R, TEXT("json.field.counts.seg"), TEXT("missing or not a number")); }
			if (!SheetJsonInt(*CountsObj, TEXT("verts_authored"), JsonAuthored)) { SheetReason(R, TEXT("json.field.counts.verts_authored"), TEXT("missing or not a number")); }
			if (!SheetJsonInt(*CountsObj, TEXT("verts_used"), JsonUsed))         { SheetReason(R, TEXT("json.field.counts.verts_used"), TEXT("missing or not a number")); }
			if (!SheetJsonInt(*CountsObj, TEXT("tris"), JsonTris))               { SheetReason(R, TEXT("json.field.counts.tris"), TEXT("missing or not a number")); }
		}
		if (PinObj)
		{
			if (!SheetJsonNum(*PinObj, TEXT("z_weight0_below"), JsonZ0))       { SheetReason(R, TEXT("json.field.pin.z_weight0_below"), TEXT("missing or not a number")); }
			if (!SheetJsonNum(*PinObj, TEXT("z_weight1_above"), JsonZ1))       { SheetReason(R, TEXT("json.field.pin.z_weight1_above"), TEXT("missing or not a number")); }
			if (!SheetJsonNum(*PinObj, TEXT("hem_max_distance_cm"), JsonHemCm)) { SheetReason(R, TEXT("json.field.pin.hem_max_distance_cm"), TEXT("missing or not a number")); }
		}
		if (TatterObj)
		{
			// ⛔ tatter carries NO counts -- four shaping parameters only (pin.json:21-26):
			// hem_swing_m, scallops, notch_segments, notch_depth_rings. notch_segments is the
			// one with teeth: it is used in [5.8] to PREDICT which vertices the tatter removed.
			if (!SheetJsonInt(*TatterObj, TEXT("notch_segments"), NotchSegments))
			{
				SheetReason(R, TEXT("json.field.tatter.notch_segments"), TEXT("missing or not a number"));
			}
		}
		if (!SheetJsonInt(Root, TEXT("fully_pinned"), JsonFullyPinned))       { SheetReason(R, TEXT("json.field.fully_pinned"), TEXT("missing or not a number")); }
		if (!SheetJsonInt(Root, TEXT("boundary_edges"), JsonBoundary))       { SheetReason(R, TEXT("json.field.boundary_edges"), TEXT("missing or not a number")); }
		if (!SheetJsonInt(Root, TEXT("nonmanifold_edges"), JsonNonManifold)) { SheetReason(R, TEXT("json.field.nonmanifold_edges"), TEXT("missing or not a number")); }
		if (EdgeObj)
		{
			if (!SheetJsonNum(*EdgeObj, TEXT("min"), EdgeMinM))       { SheetReason(R, TEXT("json.field.edge_length_m.min"), TEXT("missing or not a number")); }
			if (!SheetJsonNum(*EdgeObj, TEXT("median"), EdgeMedianM)) { SheetReason(R, TEXT("json.field.edge_length_m.median"), TEXT("missing or not a number")); }
			if (!SheetJsonNum(*EdgeObj, TEXT("max"), EdgeMaxM))       { SheetReason(R, TEXT("json.field.edge_length_m.max"), TEXT("missing or not a number")); }
		}
	}

	// ---- [2b] RANGE VALIDATION BEFORE USE -------------------------------------------------
	// A sidecar is data, and "present and numeric" is not "usable": `seg` is a divisor and the
	// modulo base at [5.8], `notch_segments` drives that loop, and verts_authored/verts_used/tris
	// size arrays and are cast to int32. A zero seg is a division by zero, a negative one is a
	// negative modulo, and a value above INT32_MAX truncates silently on the cast. None of those
	// is caught by JSON parsing, so they are caught here (w99 review RV01-03).
	{
		const int64 Int32Max = static_cast<int64>(TNumericLimits<int32>::Max());
		const TCHAR* BadKey = nullptr;
		FString BadWhy;
		if (JsonAuthored < 0 || JsonAuthored > Int32Max)
		{
			BadKey = TEXT("json.range.counts.verts_authored");
			BadWhy = FString::Printf(TEXT("verts_authored=%lld outside [0, %lld]"),
			                         static_cast<long long>(JsonAuthored),
			                         static_cast<long long>(Int32Max));
		}
		else if (JsonUsed < 0 || JsonUsed > Int32Max)
		{
			BadKey = TEXT("json.range.counts.verts_used");
			BadWhy = FString::Printf(TEXT("verts_used=%lld outside [0, %lld]"),
			                         static_cast<long long>(JsonUsed),
			                         static_cast<long long>(Int32Max));
		}
		else if (JsonTris < 0 || JsonTris > Int32Max)
		{
			BadKey = TEXT("json.range.counts.tris");
			BadWhy = FString::Printf(TEXT("tris=%lld outside [0, %lld]"),
			                         static_cast<long long>(JsonTris),
			                         static_cast<long long>(Int32Max));
		}
		else if (JsonSeg < 1 || JsonSeg > Int32Max)
		{
			BadKey = TEXT("json.range.counts.seg");
			BadWhy = FString::Printf(TEXT("seg=%lld is not a positive divisor"),
			                         static_cast<long long>(JsonSeg));
		}
		else if (NotchSegments < 0 || NotchSegments > JsonSeg)
		{
			BadKey = TEXT("json.range.tatter.notch_segments");
			BadWhy = FString::Printf(TEXT("notch_segments=%lld outside [0, seg=%lld]"),
			                         static_cast<long long>(NotchSegments),
			                         static_cast<long long>(JsonSeg));
		}
		if (BadKey != nullptr)
		{
			SheetReason(R, BadKey, BadWhy);
			Failures = SheetJoinReasons(R);
			UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet: %s"), *Failures);
			return false;
		}
	}

	// bounds_cm_predicted is stated independently of bounds_m, so the two must agree. If the
	// sidecar ever carried a predicted block that had been hand-edited, this is where it shows.
	if (BoundsM && BoundsCm)
	{
		const TCHAR* Axes[3] = {TEXT("x"), TEXT("y"), TEXT("z")};
		for (int32 A = 0; A < 3; ++A)
		{
			double MLo = 0.0, MHi = 0.0, CLo = 0.0, CHi = 0.0;
			if (!SheetJsonAxis2(*BoundsM, Axes[A], MLo, MHi) || !SheetJsonAxis2(*BoundsCm, Axes[A], CLo, CHi))
			{
				SheetReason(R, *FString::Printf(TEXT("json.field.bounds_%s.%s"),
					Axes[A], Axes[A]),
					TEXT("missing or not a two-number [lo,hi] array"));
				continue;
			}
			if (FMath::Abs(CLo - MLo * 100.0) > 1e-6 || FMath::Abs(CHi - MHi * 100.0) > 1e-6)
			{
				SheetReason(R, TEXT("json.bounds_cm_predicted"),
					FString::Printf(TEXT("axis %s: bounds_cm_predicted [%f, %f] is not bounds_m "
					                     "[%f, %f] x 100"), Axes[A], CLo, CHi, MLo, MHi));
			}
		}
	}
	if (R.Num() > 0)
	{
		Failures = SheetJoinReasons(R);
		UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet: %s"), *Failures);
		return false;
	}

	// ---- [4] array sizes, each checked against an INDEPENDENT statement of the same count ----
	// The FBX's declared counts and the sidecar's counts come from two files written by two
	// different programs. Agreement is evidence; either one alone is a claim.
	const int32 NumVerts = NVert.Declared / 3;
	const int32 NumTris = NPoly.Declared / 3;
	{
		if (NVert.Declared % 3 != 0)
		{
			SheetReason(R, TEXT("fbx.Vertices.stride"),
				FString::Printf(TEXT("declared %d, not a multiple of 3"), NVert.Declared));
		}
		if (NPoly.Declared % 3 != 0)
		{
			SheetReason(R, TEXT("fbx.PolygonVertexIndex.stride"),
				FString::Printf(TEXT("declared %d, not a multiple of 3"), NPoly.Declared));
		}
		const TCHAR* WantKey[6] = {
			TEXT("Vertices"), TEXT("PolygonVertexIndex"), TEXT("Normals"),
			TEXT("Colors"), TEXT("UV"), TEXT("UVIndex")
		};
		const int32 WantVal[6] = {
			3 * static_cast<int32>(JsonUsed), 3 * static_cast<int32>(JsonTris), NVert.Declared,
			4 * static_cast<int32>(JsonUsed), 2 * static_cast<int32>(JsonUsed),
			static_cast<int32>(JsonUsed)
		};
		for (int32 i = 0; i < 6; ++i)
		{
			if (Nodes[i].Node->Declared != WantVal[i])
			{
				SheetReason(R, *FString::Printf(TEXT("fbx.%s.declared"), WantKey[i]),
					FString::Printf(TEXT("declared %d, sidecar implies %d"),
					                Nodes[i].Node->Declared, WantVal[i]));
			}
			// And the parsed token count must equal the declared count, independently of the
			// expectation above: a body that is short is a body that was cut off.
			if (Nodes[i].Node->Values.Num() != Nodes[i].Node->Declared)
			{
				SheetReason(R, *FString::Printf(TEXT("fbx.%s.parsed"), WantKey[i]),
					FString::Printf(TEXT("parsed %d values, header declared %d"),
					                Nodes[i].Node->Values.Num(), Nodes[i].Node->Declared));
			}
		}
		// The vertex budget of _staging/build/CLOTH_SETUP.md:651, checked HERE as well as at
		// :847. Duplicated deliberately: this one names the import as the culprit.
		if (NumVerts < GNClothAuthorPrivate::SimVertMin || NumVerts > GNClothAuthorPrivate::SimVertMax)
		{
			SheetReason(R, TEXT("fbx.budget"),
				FString::Printf(TEXT("%d sim verts, outside the %d-%d budget"), NumVerts,
				                GNClothAuthorPrivate::SimVertMin, GNClothAuthorPrivate::SimVertMax));
		}
	}
	if (R.Num() > 0)
	{
		Failures = SheetJoinReasons(R);
		UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet: %s"), *Failures);
		return false;
	}

	// ---- [5] the sheet ----------------------------------------------------------------------
	// Built into a LOCAL and assigned to the cache only after every gate has passed, so a
	// refusal leaves GClothSimSheetCache empty and stage [4]'s gate at :838 fires by name. A
	// partially filled sheet is the one outcome strictly worse than an empty one, and the
	// completeness gate at :869-906 exists precisely because that was possible.
	FGNClothSimSheet Sheet;

	// ---- [5.1] Vertices. METRES -> UE UNITS (cm). The x100 is OURS, and [5.7] checks it.
	// The FBX header says "Geometry in METRES" (:3) and UnitScaleFactor 100 (:20). Nothing
	// else on this path converts units, so this is the only place it happens.
	Sheet.Vertices.Reserve(NumVerts);
	for (int32 i = 0; i < NumVerts; ++i)
	{
		Sheet.Vertices.Add(FVector3f(
			float(NVert.Values[i * 3 + 0] * 100.0),
			float(NVert.Values[i * 3 + 1] * 100.0),
			float(NVert.Values[i * 3 + 2] * 100.0)));
	}

	// ---- [5.2] PolygonVertexIndex -> triangles, per corner, with the FBX end-marker rule ----
	// An index k < 0 means vertex -k-1, NOT abs(k). Taking abs() inflates the maximum index
	// to 4586 on a 4,586-vertex mesh -- measured on this file the resolved maximum is 4585 --
	// and the error is silent. So every corner is range-checked here and the offenders are
	// COUNTED rather than tripped over: Vertices is never indexed with an unvalidated value.
	{
		int32 BadCorners = 0;
		FString FirstBad;
		Sheet.Triangles.Reserve(NumTris);
		for (int32 t = 0; t < NumTris; ++t)
		{
			int32 Tri[3] = {INDEX_NONE, INDEX_NONE, INDEX_NONE};
			bool bCornerOk = true;
			for (int32 k = 0; k < 3; ++k)
			{
				const double Raw = NPoly.Values[t * 3 + k];
				const int32 Resolved = (Raw >= 0.0) ? int32(Raw) : (int32(-Raw) - 1);
				if (!Sheet.Vertices.IsValidIndex(Resolved))
				{
					++BadCorners;
					bCornerOk = false;
					if (FirstBad.IsEmpty())
					{
						FirstBad = FString::Printf(
							TEXT("triangle %d corner %d resolves to %d, outside %d verts"),
							t, k, Resolved, NumVerts);
					}
					continue;
				}
				Tri[k] = Resolved;
			}
			if (!bCornerOk)
			{
				continue;   // counted above; do NOT emit a triangle holding a placeholder index
			}
			Sheet.Triangles.Add(FIntVector3(Tri[0], Tri[1], Tri[2]));
		}
		if (BadCorners > 0)
		{
			SheetReason(R, TEXT("fbx.tri.index"),
				FString::Printf(TEXT("%d of %d corners are out of range; first: %s. Emitted %d "
				                     "triangles. An unchecked index here is the out-of-bounds "
				                     "read GNClothCollectionAuthor.h warns about."),
				                BadCorners, NumTris * 3, *FirstBad, Sheet.Triangles.Num()));
		}
		else if (Sheet.Triangles.Num() != static_cast<int32>(JsonTris))
		{
			SheetReason(R, TEXT("fbx.tri.count"),
				FString::Printf(TEXT("emitted %d triangles, sidecar says %lld"),
				                Sheet.Triangles.Num(), static_cast<long long>(JsonTris)));
		}
	}

	// ---- [5.3] Normals. Unit vectors already: NO x100. --------------------------------------
	// ⛔ Vertices and Normals are BOTH declared *13758 on this file and only the former is in
	// metres. Scaling the normals would tilt the rest shape by 100x.
	Sheet.Normals.Reserve(NumVerts);
	for (int32 i = 0; i < NumVerts; ++i)
	{
		Sheet.Normals.Add(FVector3f(float(NNrm.Values[i * 3 + 0]),
		                            float(NNrm.Values[i * 3 + 1]),
		                            float(NNrm.Values[i * 3 + 2])));
	}

	// ---- [5.4] Positions2D = UV[UVIndex[i]] --------------------------------------------------
	// The indirection is kept even though UVIndex is the IDENTITY on this file (measured: all
	// 4,586 entries equal their own index, zero exceptions), because the FBX declares
	// ReferenceInformationType "IndexToDirect" at :62 -- identity is this file's property,
	// not the format's guarantee, and the indirection costs nothing.
	//
	// ⛔ AND THE UV IS NOT A DEGENERATE STRIP, which was worth measuring rather than assuming.
	// On the :64 body: u spans [0, 3.092505] with 4,514 non-zero entries and v spans [0, 1]
	// with 4,528 non-zero -- a genuine 2D (seg, ring) unwrap. A strip would have put every 2D
	// pattern position on one line and made the pattern zero-area. It is not one.
	{
		int32 BadUV = 0;
		FString FirstBadUV;
		Sheet.Positions2D.Reserve(NumVerts);
		for (int32 i = 0; i < NumVerts; ++i)
		{
			const int32 Src = int32(NUVI.Values[i]);
			if (Src < 0 || Src * 2 + 1 >= NUV.Values.Num())
			{
				++BadUV;
				if (FirstBadUV.IsEmpty())
				{
					FirstBadUV = FString::Printf(TEXT("UVIndex[%d]=%d is outside UV (%d floats)"),
					                             i, Src, NUV.Values.Num());
				}
				continue;
			}
			Sheet.Positions2D.Add(FVector2f(float(NUV.Values[Src * 2 + 0]),
			                                float(NUV.Values[Src * 2 + 1])));
		}
		if (BadUV > 0)
		{
			SheetReason(R, TEXT("fbx.uvindex.range"),
				FString::Printf(TEXT("%d of %d UVIndex entries are out of range; first: %s. "
				                     "Emitted %d 2D positions."),
				                BadUV, NumVerts, *FirstBadUV, Sheet.Positions2D.Num()));
		}
	}

	// ---- [5.5] Colours: interleaved RGBA, 4 floats per vertex, ALREADY in the compacted -----
	// order the triangles use. "Interleaved" is not an assumption -- [5.8] proves it from the
	// minimum alpha, which a channel-planar block cannot produce.
	Sheet.Colours.Reserve(NCol.Values.Num());
	for (int32 i = 0; i < NCol.Values.Num(); ++i)
	{
		Sheet.Colours.Add(float(NCol.Values[i]));
	}

	// ---- [5.6] ColourVertexIndex: IDENTITY, POPULATED, AND VALIDATED --------------------------
	// ⛔ ON THIS FILE THE MAP IS THE IDENTITY, and that is measured rather than assumed:
	//   * UVIndex: *4586 (:66) parses to 4,586 entries with 0 differing from their own index.
	//   * gen_cloak_cloth_sim_2026.py:263-264 emits tri0 = (v00, v10, v11) = (0, 64, 65) and
	//     tri1 = (0, 65, 1) in AUTHORED index space. The FBX's first two triples are
	//     (0,58,-60) and (0,59,-2); the end-marker rule (-k-1) gives (0, 58, 59) and
	//     (0, 59, 1). The rank of each authored index in the ascending `used` list, computed
	//     from the 22 removed tatter verts, is rank(0)=0, rank(1)=1, rank(64)=58, rank(65)=59 --
	//     so the compacted form is EXACTLY what the FBX carries. Both arrays agree.
	//   * [5.8] then re-checks all 4,586 positions of the FBX colour block against the sidecar's
	//     own vertex_colours -- a different file.
	//
	// ⛔ THE ARRAY MUST BE POPULATED ANYWAY. The weight-map loop at :943-949 indexes
	// ColourVertexIndex[i] for i in [0, GetNumSimVertices3D()) -- a count that loop does not
	// control -- and then Colours[Src*4+n]. TArray::operator[] is unchecked. The completeness
	// gate at :869-906 is the ONLY thing between a short array and a silent out-of-bounds
	// read, and it requires ColourVertexIndex.Num() == Vertices.Num(). So the array stays,
	// filled with the identity, and every entry is validated below so that a future
	// regeneration which DOES reorder the colour layer is caught here rather than three
	// stages downstream. Do not remove it.
	{
		Sheet.ColourVertexIndex.Init(0, NumVerts);
		int32 BadMap = 0;
		int32 FirstBad = INDEX_NONE;
		for (int32 i = 0; i < Sheet.ColourVertexIndex.Num(); ++i)
		{
			Sheet.ColourVertexIndex[i] = i;
			const int32 Src = Sheet.ColourVertexIndex[i];
			if (Src < 0 || Src * 4 + 3 >= Sheet.Colours.Num())
			{
				++BadMap;
				if (FirstBad == INDEX_NONE)
				{
					FirstBad = i;
				}
			}
		}
		if (BadMap > 0)
		{
			SheetReason(R, TEXT("fbx.colourindex.range"),
				FString::Printf(TEXT("%d of %d colour indices do not address a 4-float stride "
				                     "inside %d colours; first at entry %d"),
				                BadMap, Sheet.ColourVertexIndex.Num(),
				                Sheet.Colours.Num(), FirstBad));
		}
	}
	if (R.Num() > 0)
	{
		Failures = SheetJoinReasons(R);
		UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet: %s"), *Failures);
		return false;
	}

	// ---- [5.7] bounds: the x100 is VERIFIED, not assumed -------------------------------------
	// ⛔ A default-valued instrument parameter that silently matches nothing is a documented
	// disease in this project (AGENTS.md section 3 trap 6), so the unit conversion is checked
	// against the sidecar's own prediction rather than assumed to have happened.
	//
	// TOLERANCE 0.5 cm, and here is why that is not slack. The FBX body writes SIX decimals
	// (:34), so a metre-scale value carries 0.01 mm of text. Measured this session, parsed
	// minima and maxima against bounds_cm_predicted:
	//     x min -46.6807 vs -46.800000000000004  ->  0.119300 cm
	//     x max  46.800000000000004  (exact)
	//     y min/max -38.8790 vs -38.879020316027365 ->  0.000020 cm
	//     z min   3.2237 vs   3.2237129570954814  ->  0.000013 cm
	//     z max 144.0151  (exact)
	// The largest gap is 0.1193 cm and it is NOT float noise: x-min is genuinely -0.468 m,
	// bounds_m.x[0] states -0.468, and bounds_cm_predicted.x[0] states -46.8. The sidecar rounds
	// that one face outward. It is inside the tolerance and it is named here so the next reader
	// does not mistake the margin for slack nobody accounted for.
	//
	// What the tolerance is FOR: a metre-scale readback lands at z max 1.44 and misses by
	// 142 cm, and a double-converted readback lands at 14 401.5 and misses by the same. The
	// check cannot tell you WHICH mistake you made -- only that you made one.
	{
		const TCHAR* Axes[3] = {TEXT("x"), TEXT("y"), TEXT("z")};
		double Lo[3];
		double Hi[3];
		// Seeded from the first vertex rather than from TNumericLimits, which does not exist
		// under that name in this build's Core. NumVerts >= 4000 is already guaranteed by the
		// budget gate above, so vertex 0 exists.
		const FVector3f& Seed = Sheet.Vertices[0];
		Lo[0] = Seed.X; Lo[1] = Seed.Y; Lo[2] = Seed.Z;
		Hi[0] = Seed.X; Hi[1] = Seed.Y; Hi[2] = Seed.Z;
		for (const FVector3f& P : Sheet.Vertices)
		{
			const double V[3] = {double(P.X), double(P.Y), double(P.Z)};
			for (int32 A = 0; A < 3; ++A)
			{
				Lo[A] = FMath::Min(Lo[A], V[A]);
				Hi[A] = FMath::Max(Hi[A], V[A]);
			}
		}
		for (int32 A = 0; A < 3; ++A)
		{
			double PLo = 0.0, PHi = 0.0;
			if (!SheetJsonAxis2(*BoundsCm, Axes[A], PLo, PHi))
			{
				SheetReason(R, *FString::Printf(TEXT("json.field.bounds_cm_predicted.%s"), Axes[A]),
					TEXT("missing or not a two-number [lo,hi] array"));
				continue;
			}
			const double DLo = FMath::Abs(Lo[A] - PLo);
			const double DHi = FMath::Abs(Hi[A] - PHi);
			if (DLo > 0.5 || DHi > 0.5)
			{
				SheetReason(R, TEXT("fbx.bounds"),
					FString::Printf(TEXT("axis %s: parsed [%f, %f] cm against bounds_cm_predicted "
					                     "[%f, %f] cm; deltas %f / %f cm, tolerance 0.5. Either the "
					                     "x100 was not applied, or UnitScaleFactor was honoured twice."),
					                Axes[A], Lo[A], Hi[A], PLo, PHi, DLo, DHi));
			}
			else
			{
				UE_LOG(LogGNClothAuthor, Verbose,
					TEXT("[GNCloth] bounds %s parsed [%f, %f] predicted [%f, %f] delta %f / %f cm"),
					*FString(Axes[A]), Lo[A], Hi[A], PLo, PHi, DLo, DHi);
			}
		}
	}

	// ---- [5.8] pin mask, colour interleaving, vertex order, tatter, edges -------------------
	// Six independent measurements, each against a DIFFERENT source. Anything with no
	// counterpart in the sidecar is REPORTED rather than asserted -- see PinPositive below.
	int32 FullyPinned = 0, PinPositive = 0, Ramp = 0, Tear = 0;
	int32 RampRings = 0, RemovedTotal = 0, UniqueEdges = 0;
	double GMax = 0.0, AMin = 2.0;
	// Measured from the FBX's own edge set. Kept beside the sidecar's edge_length_m so the
	// receipt shows both; see the block at the end of this section for why the lengths are
	// reported rather than asserted.
	double EdgeMinMeasuredM = 0.0, EdgeMedianMeasuredM = 0.0, EdgeMaxMeasuredM = 0.0;
	{
		for (int32 i = 0; i < Sheet.Colours.Num() / 4; ++i)
		{
			const double Rr = double(Sheet.Colours[i * 4 + 0]);
			const double Gg = double(Sheet.Colours[i * 4 + 1]);
			const double Bb = double(Sheet.Colours[i * 4 + 2]);
			const double Aa = double(Sheet.Colours[i * 4 + 3]);
			if (Rr >= 1.0 - 1e-6)      { ++FullyPinned; }
			else if (Rr > 0.0)         { ++Ramp; }
			if (Rr > 0.0)              { ++PinPositive; }
			if (Bb >= 1.0 - 1e-6)      { ++Tear; }
			GMax = FMath::Max(GMax, Gg);
			AMin = FMath::Min(AMin, Aa);
		}
		// (a) fully pinned, against the sidecar's top-level `fully_pinned` (pin.json:36).
		if (FullyPinned != static_cast<int32>(JsonFullyPinned))
		{
			SheetReason(R, TEXT("fbx.pin.count"),
				FString::Printf(TEXT("colours give %d fully-pinned verts (R >= 1-1e-6); the "
				                     "sidecar's top-level fully_pinned says %lld"),
				                FullyPinned, static_cast<long long>(JsonFullyPinned)));
		}
		// (b) interleaving. A channel-planar block (all R, then all G, then all B, then all A)
		// has min alpha 0.0 here, and Colours[Src*4+n] would then read three channels of the
		// wrong vertex -- a cloth pinned by somebody else's weight map.
		if (FMath::Abs(AMin - 1.0) > 1e-6)
		{
			SheetReason(R, TEXT("fbx.colours.interleave"),
				FString::Printf(TEXT("min alpha is %f, expected 1.0. A channel-planar block has "
				                     "min alpha 0.0, and Colours[Src*4+n] would read the wrong "
				                     "channel"), AMin));
		}
		// (c) max G against hem_max_distance_cm / 100 (pin.json:19). This is the channel
		// TetherLen is built from at :1007 as MaxD * 100.0f; if G were metres rather than
		// metres/100 the hem would get a 6,000 cm tether instead of 60 cm.
		if (FMath::Abs(GMax - JsonHemCm / 100.0) > 1e-4)
		{
			SheetReason(R, TEXT("fbx.pin.range"),
				FString::Printf(TEXT("max G is %f, expected hem_max_distance_cm/100 = %f. This "
				                     "is the channel TetherLen is built from at :1007"),
				                GMax, JsonHemCm / 100.0));
		}
		// (d) PinPositive is REPORTED, not asserted against a literal. 512 -- 128 pinned plus
		// 384 ramp -- is what the colours carry on this file, and 512 is what stage [6] will
		// emit as tethers because :995 resets every Pin <= 0. But no field in the sidecar
		// states it, and hard-coding a measured number into the decoder is how the next
		// regeneration gets a green run against a stale expectation. Only a contradiction
		// inside the mask itself is fatal here.
		if (PinPositive < FullyPinned || PinPositive > Sheet.Vertices.Num())
		{
			SheetReason(R, TEXT("fbx.pin.count"),
				FString::Printf(TEXT("%d verts carry R > 0, which cannot be reconciled with %d "
				                     "fully-pinned over %d verts"), PinPositive, FullyPinned,
				                Sheet.Vertices.Num()));
		}
		// (e) the ramp's ring count is PREDICTED from three sidecar fields that have nothing to
		// do with colour: counts.rings, bounds_m.z, and the pin band. The generator lays ring
		// i at z = Z_MIN + (Z_MAX - Z_MIN) * i / (rings - 1) (gen_cloak_cloth_sim_2026.py:199)
		// and pin_weight(z) (:175-181) is strictly between 0 and 1 only for PinZ0 < z < PinZ1.
		// Measured on this file the fractional crossings are 63.6878 and 69.4871, so rings
		// 64..69 are the ramp (6 rings) and ring 70 is already fully pinned. The margins are about 0.01 m, far
		// above double-precision noise on those values.
		{
			double MLo = 0.0, MHi = 0.0;
			if (SheetJsonAxis2(*BoundsM, TEXT("z"), MLo, MHi) && JsonRings >= 2)
			{
				const double Dz = (MHi - MLo) / static_cast<double>(JsonRings - 1);
				for (int64 i = 0; i < JsonRings; ++i)
				{
					const double Z = MLo + Dz * static_cast<double>(i);
					if (Z > JsonZ0 && Z < JsonZ1)
					{
						++RampRings;
					}
				}
			}
			else
			{
				SheetReason(R, TEXT("json.field.bounds_m.z"),
					TEXT("missing, not a two-number array, or counts.rings < 2 -- the ramp ring "
					     "count cannot be predicted"));
			}
			// (e2) COMPARE the prediction with the measurement. (e) alone only fails when the
			// prediction cannot be MADE; a sidecar whose ring count or Z bounds had drifted from
			// the FBX left the two numbers merely printed side by side (w99 review RV01-09). The
			// measured ring count comes from the GEOMETRY -- distinct z among ramp vertices --
			// so it assumes neither `seg`, nor ring order, nor the colour layer's layout, and the
			// two numbers are independent.
			{
				TArray<double> RampZs;
				const int32 ColourVerts = Sheet.Colours.Num() / 4;
				for (int32 i = 0; i < ColourVerts && i < Sheet.Vertices.Num(); ++i)
				{
					const float Rr = Sheet.Colours[i * 4 + 0];
					if (Rr > 0.0f && Rr < 1.0f - 1e-6f)
					{
						RampZs.Add(double(Sheet.Vertices[i].Z));
					}
				}
				RampZs.Sort();
				int32 MeasuredRampRings = 0;
				for (int32 i = 0; i < RampZs.Num(); ++i)
				{
					if (i == 0 || RampZs[i] - RampZs[i - 1] > 1e-4)
					{
						++MeasuredRampRings;
					}
				}
				if (RampRings > 0 && MeasuredRampRings != RampRings)
				{
					SheetReason(R, TEXT("fbx.pin.ramp_rings"),
						FString::Printf(
							TEXT("the sidecar predicts %d ramp ring(s) from counts.rings=%lld, "
							     "bounds_m.z and the pin band; the colours/geometry carry %d "
							     "(distinct z among %d ramp verts). The two files no longer "
							     "describe the same surface."),
							RampRings, static_cast<long long>(JsonRings), MeasuredRampRings,
							RampZs.Num()));
				}
			}
		}

		// (f) vertex_colours: 4,586 objects of {v, p_m[3], r, g, b} in COMPACTED order
		// (pin.json:71). `v` is the AUTHORED index (gen:195, ring-major, index = ring*seg + s)
		// and the array POSITION is the compact rank -- so the last entry carries v = 4607, not
		// 4585. Correlate by POSITION, never by `v`.
		{
const TArray<TSharedPtr<FJsonValue>>* VC = nullptr;
		// ⛔ ORDER IS LOAD-BEARING, AND IT WAS WRONG ONCE. `VCN` used to be computed on the
		// line ABOVE the SheetJsonArr call that populates `VC`, so it was unconditionally 0:
		// `VC ? VC->Num() : 0` sees a pointer that is still nullptr. `0 != 4586` is therefore
		// always true, the reason fires on every run, and the whole validation block below
		// was DEAD CODE that had never executed. The visible symptom was not a wrong vertex
		// count -- it was that :2387 (`if (R.Num() > 0) return false`) refused the import on
		// that one reason, `GClothSimSheetCache` was never assigned (:2414), and
		// AuthorClothAsset then failed at :844 with "no sim sheet loaded" -- a message that
		// points at the CALL SEQUENCE while the defect is three hundred lines earlier in this
		// same file. pin.json DOES carry 4,586 vertex_colours entries (measured), so the
		// array was there and the reader was reading a stale pointer.
		// Read the array FIRST, then count it.
		const bool bGotVC = SheetJsonArr(Root, TEXT("vertex_colours"), VC);
		const int32 VCN = VC ? static_cast<int32>(VC->Num()) : 0;
		if (!bGotVC || VCN != static_cast<int32>(JsonUsed))
			{
				SheetReason(R, TEXT("json.field.vertex_colours"),
					FString::Printf(TEXT("array has %d entries or is absent; counts.verts_used is "
					                     "%lld"), VCN, static_cast<long long>(JsonUsed)));
			}
			else
			{
				int32 JsonVC = 0, VCMissing = 0, VCMismatch = 0, PosMismatch = 0;
				int32 RemovedAtRing0 = 0;
				FString FirstVCMismatch;
				// ⛔ TBitArray's ctor on this build is TBitArray(bool bValue, int32 InNumBits)
				// (Containers/BitArray.h:403) -- VALUE FIRST, then the count. Written the other
				// way round it still compiles, because 4586 converts to bool and false
				// converts to int32, and it produces an array of 0 bits that reports every
				// index invalid. That is a silent inversion, not a type error.
				TBitArray<> Authored(false, static_cast<int32>(JsonAuthored));
				for (const TSharedPtr<FJsonValue>& V : *VC)
				{
					const TSharedPtr<FJsonObject>* Entry = nullptr;
					if (!V.IsValid() || !V->TryGetObject(Entry) || Entry == nullptr ||
					    !Entry->IsValid())
					{
						++VCMissing;
						continue;
					}
					const TSharedPtr<FJsonObject>& E = *Entry;
					int64 AuthoredIdx = 0;
					double Rr = 0.0, Gg = 0.0, Bb = 0.0;
					const bool bKeys = SheetJsonInt(E, TEXT("v"), AuthoredIdx) &&
					                   SheetJsonNum(E, TEXT("r"), Rr) && SheetJsonNum(E, TEXT("g"), Gg) &&
					                   SheetJsonNum(E, TEXT("b"), Bb);
					const TArray<TSharedPtr<FJsonValue>>* PM = nullptr;
					double P0 = 0.0, P1 = 0.0, P2 = 0.0;
					const bool bPos = bKeys && SheetJsonArr(E, TEXT("p_m"), PM) && PM->Num() == 3 &&
					                  (*PM)[0].IsValid() && (*PM)[1].IsValid() && (*PM)[2].IsValid() &&
					                  (*PM)[0]->TryGetNumber(P0) && (*PM)[1]->TryGetNumber(P1) &&
					                  (*PM)[2]->TryGetNumber(P2);
					if (!bKeys || !bPos || !Authored.IsValidIndex(static_cast<int32>(AuthoredIdx)))
					{
						++VCMissing;
						continue;
					}
					++JsonVC;
					Authored[static_cast<int32>(AuthoredIdx)] = true;

					// Positional correlation with the FBX colour block. Tolerance 1e-6: the
					// values are 0..1 and Sheet.Colours is float32, whose resolution there is
					// about 6e-8. This is the only check in the function that would notice a
					// REORDERING, which no count can.
					const int32 C = JsonVC - 1;
					if (C < Sheet.Colours.Num() / 4 &&
					    (FMath::Abs(Rr - double(Sheet.Colours[C * 4 + 0])) > 1e-6 ||
					     FMath::Abs(Gg - double(Sheet.Colours[C * 4 + 1])) > 1e-6 ||
					     FMath::Abs(Bb - double(Sheet.Colours[C * 4 + 2])) > 1e-6))
					{
						++VCMismatch;
						if (FirstVCMismatch.IsEmpty())
						{
							FirstVCMismatch = FString::Printf(
								TEXT("position %d (v=%lld): sidecar rgb %f/%f/%f against fbx "
								     "%f/%f/%f"), C, static_cast<long long>(AuthoredIdx),
								Rr, Gg, Bb, double(Sheet.Colours[C * 4 + 0]),
								double(Sheet.Colours[C * 4 + 1]),
								double(Sheet.Colours[C * 4 + 2]));
						}
					}
					// And the position itself against the FBX vertex block. Tolerance 1e-3 cm:
					// Sheet.Vertices is float32, and 144.0151 cm resolves to about 1.5e-5 cm.
					if (C < Sheet.Vertices.Num() &&
					    (FMath::Abs(P0 * 100.0 - double(Sheet.Vertices[C].X)) > 1e-3 ||
					     FMath::Abs(P1 * 100.0 - double(Sheet.Vertices[C].Y)) > 1e-3 ||
					     FMath::Abs(P2 * 100.0 - double(Sheet.Vertices[C].Z)) > 1e-3))
					{
						++PosMismatch;
					}
				}

				if (VCMissing > 0)
				{
					SheetReason(R, TEXT("json.field.vertex_colours"),
						FString::Printf(TEXT("%d entries are missing v / r / g / b / p_m, or "
						                     "name an authored index outside [0, %lld)"),
						                VCMissing, static_cast<long long>(JsonAuthored)));
				}
				if (VCMismatch > 0)
				{
					SheetReason(R, TEXT("fbx.colour.order"),
						FString::Printf(TEXT("%d of %d positions disagree with the sidecar's "
						                     "vertex_colours; first: %s. The colour layer and the "
						                     "triangle layer are in DIFFERENT orders -- which is "
						                     "what ColourVertexIndex exists to express, and it "
						                     "is filled with the identity."),
						                VCMismatch, JsonVC, *FirstVCMismatch));
				}
				if (PosMismatch > 0)
				{
					SheetReason(R, TEXT("fbx.vertex.order"),
						FString::Printf(TEXT("%d of %d positions disagree with the sidecar's "
						                     "p_m x 100. Vertices and vertex_colours are not in "
						                     "the same order."), PosMismatch, JsonVC));
				}

				// The tatter gate. gen_cloak_cloth_sim_2026.py:212-214 places
				// HEM_NOTCH_SEGMENTS notches at s = int((k + 0.5) * seg / notch_segments) % seg,
				// so with seg = 64 and notch_segments = 6 that is {5,16,26,37,48,58} -- and ring
				// 0, whose authored index is s itself, loses exactly those six. Rebuilding the
				// set from the sidecar's OWN tatter parameters and checking it against the holes
				// in vertex_colours is a real use for `tatter`, and it fails loudly if the two
				// files ever stop describing the same surface.
				for (int64 k = 0; k < NotchSegments; ++k)
				{
					const int32 S = static_cast<int32>(
						(static_cast<double>(k) + 0.5) * static_cast<double>(JsonSeg) /
						static_cast<double>(NotchSegments)) % static_cast<int32>(JsonSeg);
					if (!Authored.IsValidIndex(S) || !Authored[S])
					{
						++RemovedAtRing0;
					}
				}
				RemovedTotal = static_cast<int32>(JsonAuthored - JsonUsed);
				if (RemovedAtRing0 != static_cast<int32>(NotchSegments))
				{
					SheetReason(R, TEXT("json.tatter.notch_segments"),
						FString::Printf(TEXT("the tatter parameters predict %lld notches removed "
						                     "from ring 0, but %d of them are actually absent "
						                     "from vertex_colours (notch_segments=%lld seg=%lld)"),
						                static_cast<long long>(NotchSegments), RemovedAtRing0,
						                static_cast<long long>(NotchSegments),
						                static_cast<long long>(JsonSeg)));
				}
				if (RemovedTotal < static_cast<int32>(NotchSegments))
				{
					SheetReason(R, TEXT("json.counts"),
						FString::Printf(TEXT("verts_authored - verts_used = %d, fewer than the "
						                     "%lld ring-0 notches the tatter parameters describe"),
						                RemovedTotal, static_cast<long long>(NotchSegments)));
				}

				// Edge statistics. gen_cloak_cloth_sim_2026.py:270-272 keys an edge dict by the
				// UNDIRECTED pair (min,max), so :279 and :285 measure min / median / max over
				// UNIQUE UNDIRECTED edges -- not over the 27,000 triangle uses. :273-274 define
				// boundary_edges as the unique edges used exactly once and nonmanifold as those
				// used more than twice, which is where the sidecar's top-level
				// boundary_edges / nonmanifold_edges (:34, :35) come from.
				// np.median AVERAGES the two central values when the count is even, which is
				// reproduced below; taking sorted[N/2] alone would be a different number.
				{
					TMap<uint64, int32> Uses;
					for (const FIntVector3& T : Sheet.Triangles)
					{
						const int32 Corner[3] = {T.X, T.Y, T.Z};
						for (int32 k = 0; k < 3; ++k)
						{
							const int32 A = Corner[k];
							const int32 Bv = Corner[(k + 1) % 3];
							const uint32 Lo32 = static_cast<uint32>(FMath::Min(A, Bv));
							const uint32 Hi32 = static_cast<uint32>(FMath::Max(A, Bv));
							Uses.FindOrAdd((static_cast<uint64>(Lo32) << 32) | Hi32) += 1;
						}
					}
					int64 Boundary = 0, NonManifold = 0;
					TArray<double> LenM;
					LenM.Reserve(Uses.Num());
					for (const TPair<uint64, int32>& E : Uses)
					{
						const int32 A = static_cast<int32>(uint32(E.Key >> 32));
						const int32 Bv = static_cast<int32>(uint32(E.Key & 0xFFFFFFFFull));
						if (E.Value == 1) { ++Boundary; }
						if (E.Value > 2)  { ++NonManifold; }
						const FVector3f& PA = Sheet.Vertices[A];
						const FVector3f& PB = Sheet.Vertices[Bv];
						const double Dx = double(PB.X - PA.X);
						const double Dy = double(PB.Y - PA.Y);
						const double Dz = double(PB.Z - PA.Z);
						LenM.Add(FMath::Sqrt(Dx * Dx + Dy * Dy + Dz * Dz) / 100.0);
					}
LenM.Sort();
					UniqueEdges = LenM.Num();
					if (UniqueEdges > 0)
					{
						EdgeMinMeasuredM = LenM[0];
						EdgeMaxMeasuredM = LenM[UniqueEdges - 1];
						// np.median AVERAGES the two central values when the count is even.
						// Taking sorted[N/2] alone would be a different number.
						EdgeMedianMeasuredM = (UniqueEdges % 2 == 1)
							? LenM[UniqueEdges / 2]
							: 0.5 * (LenM[UniqueEdges / 2 - 1] + LenM[UniqueEdges / 2]);
					}
					else
					{
						SheetReason(R, TEXT("fbx.edges.unique"), TEXT("no edges at all"));
					}
					// ⛔ THE THREE LENGTHS ARE REPORTED, NOT ASSERTED, AND THAT IS A MEASURED
					// DECISION -- NOT SLACK. The sidecar's edge_length_m is NOT a statistic over
					// the FBX's edge set. Measured on this exact pair of files:
					//     sidecar edge_length_m.min    = 0.008244460928 m   FBX  0.008244014 m  OK
					//     sidecar edge_length_m.median = 0.029425303086 m   FBX  0.029431877 m  OK
					//     sidecar edge_length_m.max    = 0.077167097704 m   FBX  0.936111479 m  OFF
					// min and median agree to 4.5e-7 and 6.6e-6 m -- the six-decimal text
					// rounding, nothing more. max is out by 11x. The four edges above 0.08 m all
					// touch vertex 0, and vertex 0 sits at (0.468000, 0, 0.127) m while its
					// neighbours sit near (-0.466, 0, 0.127) m -- the seam the wrap at
					// gen_cloak_cloth_sim_2026.py:257 (`s2 = (s + 1) % seg`) opens. So the FBX
					// genuinely carries ~0.936 m seam edges that the sidecar's max does not
					// describe, and asserting it would REFUSE A PERFECTLY GOOD FILE. min and
					// median are logged beside the sidecar's values so the next reader can see
					// which two agree and which one does not.
					//
					// What IS asserted is the edge set's COMBINATORICS, and those match exactly:
					//   3 * triangles = 2 * interior_edges + boundary_edges
					// so unique = interior + boundary = (3T - B)/2 + B. On this file
					// (3*9000 - 172)/2 + 172 = 13586 = the measured unique count.
					{
						const int32 Interior = (3 * static_cast<int32>(JsonTris) -
						                         static_cast<int32>(JsonBoundary)) / 2;
						if (Boundary != JsonBoundary)
						{
							SheetReason(R, TEXT("fbx.edges.boundary"),
								FString::Printf(TEXT("%lld unique edges are used by exactly one "
								                     "triangle; sidecar says %lld"),
								                static_cast<long long>(Boundary),
								                static_cast<long long>(JsonBoundary)));
						}
						if (NonManifold != JsonNonManifold)
						{
							SheetReason(R, TEXT("fbx.edges.nonmanifold"),
								FString::Printf(TEXT("%lld unique edges are used by more than two "
								                     "triangles; sidecar says %lld"),
								                static_cast<long long>(NonManifold),
								                static_cast<long long>(JsonNonManifold)));
						}
						if (UniqueEdges != Interior + static_cast<int32>(JsonBoundary))
						{
							SheetReason(R, TEXT("fbx.edges.unique"),
								FString::Printf(TEXT("%d unique undirected edges, but %lld triangle "
								                     "uses with %lld boundary edges imply %d"),
								                UniqueEdges, static_cast<long long>(JsonTris),
								                static_cast<long long>(JsonBoundary),
								                Interior + static_cast<int32>(JsonBoundary)));
						}
						// Euler characteristic, logged as a measurement. It is 0 here, not 2:
						// gen:257 wraps the segment direction, so the sheet is a CYLINDER and
						// 4586 - 13586 + 9000 = 0 is the correct answer for one. A comment
						// claiming 2 would be wrong for this topology, so it is computed.
						UE_LOG(LogGNClothAuthor, Display,
							TEXT("[GNCloth] edge set: unique=%d boundary=%lld nonmanifold=%lld ")
							TEXT("interior=%d euler_V-E+F=%d (0 = cylinder, the segment direction ")
							TEXT("wraps at gen:257) | lengths m measured min=%.9f median=%.9f ")
							TEXT("max=%.9f vs sidecar min=%.9f median=%.9f max=%.9f -- max is ")
							TEXT("REPORT-ONLY, see the comment above"),
							UniqueEdges, static_cast<long long>(Boundary),
							static_cast<long long>(NonManifold), Interior,
							Sheet.Vertices.Num() - UniqueEdges + static_cast<int32>(JsonTris),
							EdgeMinMeasuredM, EdgeMedianMeasuredM, EdgeMaxMeasuredM,
							EdgeMinM, EdgeMedianM, EdgeMaxM);
					}
				}
			}
		}
	}

	// The mirror constants, read from the sidecar rather than left at this file's defaults, so
	// a regenerated sidecar with a different band changes them here instead of being
	// contradicted by a hard-coded literal in the receipt.
	Sheet.HemMaxDistanceCm = float(JsonHemCm);
	Sheet.PinZ0 = float(JsonZ0);
	Sheet.PinZ1 = float(JsonZ1);

	if (R.Num() > 0)
	{
		Failures = SheetJoinReasons(R);
		UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet: %s"), *Failures);
		return false;
	}

	UE_LOG(LogGNClothAuthor, Display,
		TEXT("[GNCloth] sim sheet DECODED FROM TEXT, no importer: verts=%d tris=%d positions2d=%d ")
		TEXT("normals=%d colours=%d colourindex=%d unique_edges=%d boundary=%lld nonmanifold=%lld ")
		TEXT("fully_pinned=%d ramp=%d pin_positive(R>0)=%d free=%d tear(B==1)=%d gmax=%.4f ")
		TEXT("amin=%.4f ramp_rings=%d removed_total=%d hem_cm=%.1f pin_z=[%f, %f] ")
		TEXT("edge_m_fbx[min=%.9f median=%.9f max=%.9f] edge_m_sidecar[min=%.9f median=%.9f ")
		TEXT("max=%.9f] fbx=%lldB json=%lldB licence=\"%s\""),
		Sheet.Vertices.Num(), Sheet.Triangles.Num(), Sheet.Positions2D.Num(),
		Sheet.Normals.Num(), Sheet.Colours.Num(), Sheet.ColourVertexIndex.Num(), UniqueEdges,
		JsonBoundary, JsonNonManifold, FullyPinned, Ramp, PinPositive,
		Sheet.Vertices.Num() - PinPositive, Tear, GMax, AMin, RampRings, RemovedTotal,
		JsonHemCm, JsonZ0, JsonZ1,
		EdgeMinMeasuredM, EdgeMedianMeasuredM, EdgeMaxMeasuredM,
		EdgeMinM, EdgeMedianM, EdgeMaxM,
		static_cast<long long>(FbxBytes), static_cast<long long>(JsonBytes), *Licence);

	// ---- [6] assign LAST --------------------------------------------------------------------
	// Every gate above has passed, so this is the first line that makes the sheet visible to
	// AuthorClothAsset. Assigning earlier would leave a partial sheet behind on any refusal,
	// and the cache is a global that nothing else resets.
	GClothSimSheetCache = Sheet;
	return true;
}

// ============================================================================================
// BINDING: put CA_GN_Cloak on a SECTION of GN_Grandpa.  ADDED 2026-10-05 (W7).
// ============================================================================================
//
// WHY A C++ STAGE AT ALL, WHEN A PRIOR LANE HAD A PYTHON SCRIPT FOR THIS
// ==============================================================================
// _staging/audio/w6_cloth_bind.py is the prior attempt and its result is a correct refusal: every
// strategy failed with
//     "SkeletalMesh: Property 'MeshClothingAssets' for attribute 'mesh_clothing_assets'
//      on 'SkeletalMesh' is read-only"
// and it did NOT save, so nothing was half-bound. That refusal is not a missing capability. It is
// the property's own declaration:
//
//   Engine/Source/Runtime/Engine/Classes/Engine/SkeletalMesh.h:2295-2297
//       UE_DEPRECATED(4.27, "Please do not access this member directly; use
//                          USkeletalMesh::GetMeshClothingAssets() or SetMeshClothingAssets().")
//       UPROPERTY(VisibleAnywhere, BlueprintGetter = ..., BlueprintSetter = ..., Category = Clothing)
//       TArray<TObjectPtr<UClothingAssetBase>> MeshClothingAssets;
//
// `VisibleAnywhere` is exactly why Python refuses. The editor Cloth panel can bind and Python
// cannot, and neither is broken.
//
// ⛔⛔ THREE FACTS THAT INVALIDATED THE OBVIOUS IMPLEMENTATION, EACH FOUND BY COMPILING OR BY
// READING THE ENGINE, AND EACH OF WHICH WOULD HAVE PRODUCED A BINDING THAT SAVES AND RENDERS
// NOTHING. They are recorded because the brief's premise was wrong on all three, and a future
// reader who trusts the brief over this block will reintroduce them.
//
//  1. `UChaosClothAsset` IS NOT A `UClothingAssetBase`. The array is
//     `TArray<TObjectPtr<UClothingAssetBase>>`, and the obvious `SetMeshClothingAssets({Cloth})`
//     does not compile: C2440, "cannot convert from 'UChaosClothAsset *' to
//     'UClothingAssetBase *'". The real hierarchy is
//         ClothAssetBase.h:45-49   class UChaosClothAssetBase : public USkinnedAsset,
//                                                      public IDataflowContentOwner,
//                                                      public IDataflowInstanceInterface
//         ClothAsset.h:41          class UChaosClothAsset : public UChaosClothAssetBase
//     -- USkinnedAsset, NOT UClothingAssetBase. So the brief's "FClothingSet is not reflected to
//     Python" was pointing at the wrong object: there is no FClothingSet in 5.8 at all (zero hits
//     for `struct FClothingSet` across Engine/Source/Runtime), and the array was never the
//     binding.
//
//  2. WHAT GOES IN THE ARRAY IS A WRAPPER OBJECT, not the cloth asset:
//         ClothAssetSKMClothingAsset.h:18
//             class UChaosClothAssetSKMClothingAsset final : public UClothingAssetBase
//         ClothAssetSKMClothingAsset.h:88-89
//             UPROPERTY(EditAnywhere, Category = "Chaos Cloth Asset")
//             TObjectPtr<const UChaosClothAssetBase> Asset;
//         ClothAssetSKMClothingAsset.h:30   void SetAsset(const UChaosClothAssetBase* InAsset)
//
//  3. THE WRAPPER MUST BE OUTERED BY THE MESH, and this is a hard gate, not a style rule:
//         ClothAssetSKMClothingAsset.cpp:8   !ensure(SkeletalMesh == GetOuter())
//         SkeletalMesh.cpp:918               if (InNewAsset && InNewAsset->GetOuter() == this)
//     NewObject<>(GetTransientPackage()) would fail both. A wrapper created with the wrong outer
//     is a binding the engine refuses and reports as an ensure, not as an error.
//
// ⛔ AND ONE MORE `ensure` THAT IS EASY TO MISS AND WAS NOT IN THE BRIEF:
//         ClothAssetSKMClothingAsset.cpp:13  !ensure(MeshLodIndex == AssetLodIndex)
// The MESH LOD and the CLOTH LOD must be the SAME integer. Passing ClothLodIndex=0 while binding
// LOD 1 is refused, and it would have looked like an unrelated cloth bug.
//
// WHERE THE SECTION WRITE ACTUALLY HAPPENS
// =========================================
// Nowhere in this function. `UChaosClothAssetSKMClothingAsset::BindToSkeletalMesh` does it, and it
// does MORE than a field assignment would:
//     ClothAssetSKMClothingAsset.cpp:28-31  resets ClothMappingDataLODs
//     :33                                 SkelMeshSection.ClothingData.AssetGuid = AssetGuid
//                                              (the WRAPPER's own guid, minted per instance in the
//                                               ctor at :6, NOT Asset->GetAssetGuid())
//     :36                                 CorrespondClothAssetIndex, resolved by verify()ing the
//                                              array -- so the array must ALREADY contain the wrapper
//     :43-72                              resolves the simulation model, and warns rather than
//                                              failing if there is none
//     (tail)                              invalidates the DDC key when it repairs a partial bind
// Hand-writing `ClothingData.AssetGuid` instead, which is what a first draft of this file did,
// bypasses the mapping reset, the asset index, the model resolution and the DDC invalidation, and
// leaves the section pointing at a garment the renderer cannot map.
//
// ⛔ THE BRIEF'S TransferSkinWeights POINT IS ABOUT THE RENDER GROUP, NOT THE BINDING, and the two
// must not be conflated. Epic's Dataflow node `TransferSkinWeights` moves skin WEIGHTS from the
// body onto the cloth SIM mesh so the render group follows the torso; `BindToRootBone` binds an
// entire mesh to the single root bone and is the operation to AVOID. Neither is reachable from
// here, and neither is needed: the weight transfer for THIS asset was already done earlier in this
// same file by `TransferBodySkinWeightsToCloth` (:636), position-based against the real body mesh.
// This stage must not touch weights, or it would undo that.
//
// ⛔ THE PHYSICS ASSET IS NOT INVOLVED. GetSectionClothingAsset reads the skeletal mesh's render
// sections and never the physics asset; the physics asset carries collision only. This stage never
// opens BP_Threat, and the receipt prints its SHA256 before and after.

// ⛔ AND THIS WHOLE STAGE IS `WITH_EDITOR`-ONLY, which is not a limitation worked around -- it is
// what the engine's own declarations say, and getting it wrong is how UnrealEd came to be a
// dependency once already (GrandpaNight.Build.cs:128-148 records that removing UnrealEd is what
// made the SHIPPING target link again):
//     ClothAssetSKMClothingAsset.h:27-30  "@note This is only possible WITH_EDITOR since the
//                                            Skeletal Mesh might need to be rebuild..."
//     ClothAssetSKMClothingAsset.h:57,68  the UClothingAssetBase overrides sit inside
//                                            `#if WITH_EDITOR` ... `#endif`
//     USkinnedAsset::GetImportedModel()    editor-only; FSkeletalMeshModel does not exist in a
//                                            non-editor build at all
//     USkeletalMesh::Build()               editor-only
// So the SHIPPING stub below REFUSES with a reason. It does not report success, and it does not
// quietly no-op: a binder that returns true in a build that cannot bind is the worst of the three
// outcomes, because the caller would then believe a garment exists.
#if WITH_EDITOR

FGNClothAuthorResult UGNClothAuthorLibrary::BindClothAssetToSection(
	const FString& ClothAssetPath, const FString& SkeletalMeshPath,
	int32 MeshLodIndex, int32 SectionIndex, int32 ClothLodIndex,
	FString& Failures)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = SkeletalMeshPath;

	// ---- [1] both assets load -------------------------------------------------------------
	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *SkeletalMeshPath);
	if (!Mesh)
	{
		Empty(R, TEXT("mesh"), FString::Printf(TEXT("skeletal mesh %s did not load"), *SkeletalMeshPath));
		Failures = R.Failures;
		return R;
	}
	UChaosClothAsset* Cloth = LoadObject<UChaosClothAsset>(nullptr, *ClothAssetPath);
	if (!Cloth)
	{
		Empty(R, TEXT("cloth"), FString::Printf(
			TEXT("%s did not load as a UChaosClothAsset"), *ClothAssetPath));
		Failures = R.Failures;
		return R;
	}

	// ---- [2] an EMPTY cloth asset binds and renders nothing ---------------------------------
	// GetNumClothSimulationModels() returns 0 when the sim model is invalid (ClothAsset.h:169-172),
	// so a freshly created or failed-Build asset reports 0 forever. Binding one produces a mesh
	// that saves, opens, and simulates nothing. Same gate, same reason, as AuthorClothAsset's.
	if (Cloth->GetNumClothSimulationModels() == 0)
	{
		Fail(R, TEXT("GetNumClothSimulationModels() == 0. Binding an EMPTY cloth asset produces a "
		             "mesh that saves cleanly and renders nothing -- the same failure shape as a "
		             "settings page whose only exit is a label. Refusing."));
		Failures = R.Failures;
		return R;
	}

	// ---- [3] the LOD, the SECTION, and MeshLod == ClothLod --------------------------------
	// Every index bounds-checked against the real counts, and the refusal NAMES the number rather
	// than saying "invalid index" (the AGENTS.md 3 trap 6 shape).
	FSkeletalMeshModel* Imported = Mesh->GetImportedModel();
	if (!Imported)
	{
		Empty(R, TEXT("imported_model"), FString::Printf(
			TEXT("%s has no imported model, so it has no sections to bind to"), *SkeletalMeshPath));
		Failures = R.Failures;
		return R;
	}
	if (!Imported->LODModels.IsValidIndex(MeshLodIndex))
	{
		Fail(R, FString::Printf(TEXT("LOD %d is out of range; the mesh has %d LODs"),
			MeshLodIndex, Imported->LODModels.Num()));
		Failures = R.Failures;
		return R;
	}
	const int32 NumSections = Imported->LODModels[MeshLodIndex].Sections.Num();
	if (!Imported->LODModels[MeshLodIndex].Sections.IsValidIndex(SectionIndex))
	{
		Fail(R, FString::Printf(
			TEXT("section %d is out of range; LOD %d has %d sections. A section index is NOT "
			     "interchangeable with a material slot on a mesh whose sections an import rebuilt."),
			SectionIndex, MeshLodIndex, NumSections));
		Failures = R.Failures;
		return R;
	}
	if (MeshLodIndex != ClothLodIndex)
	{
		// Checked HERE rather than left to the engine's ensure() at
		// ClothAssetSKMClothingAsset.cpp:13, because an ensure inside a call this function makes
		// is reported by the engine and not by this receipt -- and this receipt is the thing a
		// later run compares against.
		Fail(R, FString::Printf(
			TEXT("MeshLodIndex %d != ClothLodIndex %d. UChaosClothAssetSKMClothingAsset::"
			     "BindToSkeletalMesh ensure()s that they are equal (ClothAssetSKMClothingAsset.cpp:13) "
			     "and returns false, so this would be an engine-side warning rather than a clean "
			     "refusal here."), MeshLodIndex, ClothLodIndex));
		Failures = R.Failures;
		return R;
	}
	{
		TMap<FString, float> N;
		N.Add(TEXT("lod_models"), float(Imported->LODModels.Num()));
		N.Add(TEXT("sections_in_lod"), float(NumSections));
		N.Add(TEXT("requested_lod"), float(MeshLodIndex));
		N.Add(TEXT("requested_section"), float(SectionIndex));
		N.Add(TEXT("sim_models"), float(Cloth->GetNumClothSimulationModels()));
		Pass(R, TEXT("target_section"), N, FString::Printf(
			TEXT("LOD %d section %d of %d, cloth LOD %d, %d sim model(s)"),
			MeshLodIndex, SectionIndex, NumSections, ClothLodIndex,
			Cloth->GetNumClothSimulationModels()));
	}

	// ---- [4] the WRAPPER, outered by the mesh ----------------------------------------------
	// NewObject<...>(Mesh) and NOT GetTransientPackage(): BindToSkeletalMesh ensure()s
	// `SkeletalMesh == GetOuter()` (ClothAssetSKMClothingAsset.cpp:8) and USkeletalMesh::
	// AddClothingAsset checks `InNewAsset->GetOuter() == this` (SkeletalMesh.cpp:918). The
	// wrapper is also a UPROPERTY element of the mesh's array, so it must live in the mesh's
	// package to be serialised with it.
	UChaosClothAssetSKMClothingAsset* Binding = NewObject<UChaosClothAssetSKMClothingAsset>(
		Mesh, UChaosClothAssetSKMClothingAsset::StaticClass(), NAME_None,
		RF_Transactional | RF_TextExportTransient);
	if (!Binding)
	{
		Fail(R, FString::Printf(TEXT("NewObject<UChaosClothAssetSKMClothingAsset>(%s) returned null"),
			*SkeletalMeshPath));
		Failures = R.Failures;
		return R;
	}
	{
		TMap<FString, float> N;
		N.Add(TEXT("outer_is_the_mesh"), (Binding->GetOuter() == Mesh) ? 1.0f : 0.0f);
		if (Binding->GetOuter() != Mesh)
		{
			// Cannot happen through NewObject(Mesh), so this is a canary rather than a branch:
			// if it ever fires, the outer argument changed and the engine's two ensures are
			// about to refuse a binding that this receipt would otherwise call clean.
			Fail(R, TEXT("the wrapper's Outer is not the mesh. BindToSkeletalMesh ensure()s "
			             "SkeletalMesh == GetOuter() and AddClothingAsset checks the same thing; "
			             "both would refuse."));
			Failures = R.Failures;
			return R;
		}
		Binding->SetAsset(Cloth);
		Pass(R, TEXT("wrapper"), N, FString::Printf(
			TEXT("%s outered by %s, asset set"),
			*Binding->GetName(), *Mesh->GetName()));
	}

	// ---- [5] the array, BEFORE the bind ----------------------------------------------------
	// Order is load-bearing and is Epic's own: BindToSkeletalMesh does
	// `verify(SkeletalMesh->GetMeshClothingAssets().Find(this, AssetIndex))`
	// (ClothAssetSKMClothingAsset.cpp:36) to resolve the render-side asset index, so binding
	// first and adding second trips a verify. The editor helper's own sequence is
	// BindToSkeletalMesh -> verify, and it passes because UChaosClothAssetSKMClothingAsset's
	// BindToSkeletalMesh path adds itself; this stage adds first and CHECKS, which is the same
	// end state with the failure surfaced as a receipt line instead of an assert.
	int32 AssetIndex = INDEX_NONE;
	{
		TArray<UClothingAssetBase*> Current = Mesh->GetMeshClothingAssets();
		const int32 Before = Current.Num();
		Current.AddUnique(Binding);
		Mesh->SetMeshClothingAssets(Current);
		const int32 After = Mesh->GetMeshClothingAssets().Num();
		const bool bInArray = Mesh->GetMeshClothingAssets().Find(Binding, AssetIndex);
		TMap<FString, float> N;
		N.Add(TEXT("array_before"), float(Before));
		N.Add(TEXT("array_after"), float(After));
		N.Add(TEXT("wrapper_index"), float(AssetIndex));
		if (!bInArray)
		{
			Fail(R, FString::Printf(
				TEXT("SetMeshClothingAssets ran but the wrapper is NOT in the array on read-back "
				     "(%d -> %d). Epic's binder verify()s exactly this "
				     "(ClothAssetSKMClothingAsset.cpp:36), so continuing would reach an assert."),
				Before, After));
			Failures = R.Failures;
			return R;
		}
		Pass(R, TEXT("clothing_array"), N, FString::Printf(
			TEXT("%d -> %d entries, wrapper at index %d"), Before, After, AssetIndex));
	}

	// ---- [5b] UserSectionsData -- THE WRITE THAT ACTUALLY PERSISTS, AND IT MUST COME FIRST ----
	//
	// ⛔ THIS IS THE THIRD WRITE, AND IT IS THE ONE THE FIRST TWO ATTEMPTS WERE MISSING.
	// A prior run of this function reached [6] successfully -- clothing_array 0->1,
	// BindToSkeletalMesh returned TRUE -- and then GetSectionClothingAsset(0,2) came back
	// NULL, which is why the binder refused to save. That refusal was CORRECT: the write
	// was incomplete. The missing state is a SECOND copy of the binding.
	//
	// ⛔ WHY THERE ARE TWO COPIES, AND WHY ONLY ONE OF THEM COUNTS.
	//   * FSkeletalMeshLODModel::Sections[i]            (FSkelMeshSection)             -- a CACHE
	//   * FSkeletalMeshLODModel::UserSectionsData[Key]  (FSkelMeshSourceSectionUserData) -- the TRUTH
	// The copy runs ONE WAY. FSkeletalMeshLODModel::SyncronizeUserSectionsDataArray
	// (SkeletalMeshLODModel.cpp:1207) does, at :1220-1222,
	//
	//     Section.CorrespondClothAssetIndex  = SectionUserData.CorrespondClothAssetIndex;
	//     Section.ClothingData.AssetGuid     = SectionUserData.ClothingData.AssetGuid;
	//     Section.ClothingData.AssetLodIndex = SectionUserData.ClothingData.AssetLodIndex;
	//
	// userdata -> section. The only reverse copy is the bResetNonUsedSection branch at
	// :1226-1248, which the comment at :1225 restricts to a RE-IMPORT ("Reset normally
	// happen when we re-import a skeletalmesh ... we never want to reset this when we build").
	//
	// ⛔ AND THAT SYNC RUNS *INSIDE* BindToSkeletalMesh, WHICH IS WHY ORDER IS EVERYTHING.
	// ClothAssetSKMClothingAsset.cpp:271 opens
	//     FScopedSkeletalMeshPostEditChange SkeletalMeshPostEditChange(SkeletalMesh);
	// and that helper's DESTRUCTOR is what triggers the post-edit change
	// (SkeletalMeshTypes.h:271-275: "This destructor decrement the skeletal mesh
	// PostEditChangeStackCounter. If the stack counter is zero after the decrement, the
	// skeletal mesh PostEditChange will be call. The component will also be register to the
	// world and there render data resources will be rebuild."). The scope closes while
	// BindToSkeletalMesh is STILL ON THE STACK, i.e. BEFORE it returns to this function.
	//
	// So the previous attempt's timeline was, measured rather than assumed:
	//     :286  BindToSkeletalMesh writes Sections[2].ClothingData.AssetGuid = <valid>
	//     ...   scope exit -> PostEditChange -> SyncronizeUserSectionsDataArray
	//     ...   -> Sections[2] OVERWRITTEN with UserSectionsData's still-zero guid
	//     (returns true anyway -- the guid assignment is on the no-early-return path)
	//     Mesh->Build() -> BuildLODModel (SkeletalMesh.cpp:6948) takes the `else` branch for a
	//        legacy imported model and syncs AGAIN (:6971)
	//     FSkeletalMeshLODRenderData copies Section -> RenderSection (:420)
	//     GetSectionClothingAsset reads it and `if (ClothingAssetGuid.IsValid())`
	//        (SkeletalMesh.cpp:964) is FALSE for a zero guid -> nullptr.
	//
	// MEASURED CONFIRMATION of the clobber: this function's own guard, reading the section
	// AFTER a successful bind, reported
	//     "the section's ClothingData.AssetGuid is not a valid FGuid after BindToSkeletalMesh"
	// while Binding->GetAssetGuid() is valid -- the wrapper's ctor assigns it
	// (ClothAssetSKMClothingAsset.cpp:129 `UClothingAssetBase::AssetGuid = FGuid::NewGuid();`
	// under `if (!IsTemplate())`). The guid is born valid and arrives at this line invalid, so
	// something between the two rewrote it. That something is the scope-exit sync above.
	//
	// WRITING IT FIRST IS THEREFORE THE FIX, not a workaround: it hands the sync something
	// correct to propagate FORWARD into Sections, so :286 and the scope-exit sync agree
	// instead of fighting.
	//
	// Epic's own UNBIND path writes all three of these fields
	// (ClothAssetSKMClothingAsset.cpp:63-66) and its post-bind path mirrors the section back up
	// (:103-104), so this state is not an invention -- it is the half of Epic's own pair that
	// BindToSkeletalMesh leaves to its caller.
	{
		FSkeletalMeshLODModel& LODModel = Imported->LODModels[MeshLodIndex];
		const FSkelMeshSection& Section = LODModel.Sections[SectionIndex];
		const FGuid WrapperGuid = Binding->GetAssetGuid();

		if (!WrapperGuid.IsValid())
		{
			// Cannot happen through NewObject: the ctor assigns it unless the object is a
			// template (ClothAssetSKMClothingAsset.cpp:127-130). Asserted rather than assumed,
			// because a zero guid here is the exact value GetSectionClothingAsset rejects, and
			// persisting it would write a binding that provably cannot resolve.
			Fail(R, TEXT("the wrapper's GetAssetGuid() is not a valid FGuid, so there is nothing to "
			             "record in UserSectionsData. UChaosClothAssetSKMClothingAsset's constructor "
			             "assigns it unless the object is a template "
			             "(ClothAssetSKMClothingAsset.cpp:127-130), so this means the wrapper is a CDO "
			             "or the ctor did not run."));
			Failures = R.Failures;
			return R;
		}

		// The key is OriginalDataSectionIndex, NOT SectionIndex. UserSectionsData is a map keyed
		// by the ORIGINAL imported section, because bone chunking makes its size differ from
		// Sections (SkeletalMeshLODModel.h:301-303: "the key (int32) is the original imported
		// section data, because of BONE chunk the size of this array is not the same as the
		// Sections array. Use the section's OriginalDataSectionIndex to index it"). Epic indexes
		// it by that same field (ClothAssetSKMClothingAsset.cpp:59, :63), so indexing by
		// SectionIndex would write a different entry on any bone-chunked mesh.
		FSkelMeshSourceSectionUserData& UserData =
			FSkelMeshSourceSectionUserData::GetSourceSectionUserData(LODModel.UserSectionsData, Section);
		UserData.ClothingData.AssetGuid = WrapperGuid;
		UserData.ClothingData.AssetLodIndex = ClothLodIndex;
		UserData.CorrespondClothAssetIndex = static_cast<int16>(AssetIndex);

		TMap<FString, float> N;
		N.Add(TEXT("original_data_section_index"), float(Section.OriginalDataSectionIndex));
		N.Add(TEXT("asset_guid_valid"), WrapperGuid.IsValid() ? 1.0f : 0.0f);
		N.Add(TEXT("asset_lod_index"), float(ClothLodIndex));
		N.Add(TEXT("correspond_cloth_asset_index"), float(AssetIndex));
		Pass(R, TEXT("user_sections_data"), N, FString::Printf(
			TEXT("UserSectionsData[OriginalDataSectionIndex=%d] <- guid=%s asset_lod=%d correspond_index=%d "
			     "(written BEFORE BindToSkeletalMesh so its scope-exit PostEditChange propagates it forward)"),
			Section.OriginalDataSectionIndex, *WrapperGuid.ToString(), ClothLodIndex, AssetIndex));
	}
	// ---- [6] the bind, done by the engine's own implementation -----------------------------
	Mesh->Modify();
	Binding->Modify();
	// ⛔ CALLED THROUGH A `UClothingAssetBase*`, and this is not a stylistic choice. C++ checks
	// access on the STATIC type of the object, and the two declarations differ:
	//     ClothingAssetBase.h:41-42          PUBLIC   virtual bool BindToSkeletalMesh(...)
	//     ClothAssetSKMClothingAsset.h:62    PRIVATE  ... override;
	// Calling Binding->BindToSkeletalMesh(...) is C2248, "cannot access private member". Epic's own
	// binder gets away with it because FSkeletalMeshClothingSystemUtilities holds a
	// UClothingAssetBase* (SkeletalMeshClothingSystemUtilities.cpp:14 takes one), so this is the
	// SAME call Epic makes, not a workaround for one.
	UClothingAssetBase* const AsBase = Binding;
	if (!AsBase->BindToSkeletalMesh(Mesh, MeshLodIndex, SectionIndex, ClothLodIndex))
	{
		Fail(R, FString::Printf(
			TEXT("BindToSkeletalMesh(LOD %d, section %d, cloth LOD %d) returned false. Its own "
			     "ensure()s cover a null mesh, a wrong Outer, a missing imported model, an "
			     "out-of-range LOD or section, and MeshLodIndex != AssetLodIndex "
			     "(ClothAssetSKMClothingAsset.cpp:8-13); the first four were checked above, so "
			     "look at the ensure log for the one that fired."),
			MeshLodIndex, SectionIndex, ClothLodIndex));
		Failures = R.Failures;
		return R;
	}
	{
		TMap<FString, float> N;
		N.Add(TEXT("bound"), 1.0f);
		Pass(R, TEXT("bind"), N, FString::Printf(
			TEXT("BindToSkeletalMesh(LOD %d, section %d, cloth LOD %d)"),
			MeshLodIndex, SectionIndex, ClothLodIndex));
	}

	// ---- [7] VERIFY by the ENGINE'S OWN LOOKUP ----------------------------------------------
	// GetSectionClothingAsset is the same accessor the renderer and
	// FSkeletalMeshClothingSystemUtilities use, and it resolves
	// LODRenderData -> RenderSections -> ClothingData.AssetGuid -> FindByPredicate on the array.
	// Re-reading the two fields this stage wrote would only prove that assignment works; reading
	// back through the engine's lookup is the only check that can FAIL.
	//
	// Build() first, and it is required rather than an optimisation: GetSectionClothingAsset
	// reads GetResourceForRendering(), which is built data, so without a rebuild the lookup
	// would consult render sections that predate the bind and report a false negative.
	Mesh->Build();
	UClothingAssetBase* const Found = Mesh->GetSectionClothingAsset(MeshLodIndex, SectionIndex);
	{
		TMap<FString, float> N;
		N.Add(TEXT("resolves"), Found ? 1.0f : 0.0f);
		N.Add(TEXT("resolves_to_our_wrapper"), (Found == Binding) ? 1.0f : 0.0f);
		if (Found == nullptr)
		{
			// The failure shape this stage exists to catch, stated as a refusal rather than a
			// save: the array holds the wrapper, the section carries the guid, and the link
			// still does not resolve -- so the garment would not render.
			Fail(R, FString::Printf(
				TEXT("GetSectionClothingAsset(%d,%d) is NULL after a successful "
				     "BindToSkeletalMesh, so the garment will NOT render even though the array "
				     "holds %d entries. This is exactly the shape of a binding that saves "
				     "cleanly and does nothing."),
				MeshLodIndex, SectionIndex, Mesh->GetMeshClothingAssets().Num()));
			Failures = R.Failures;
			return R;
		}
		if (Found != Binding)
		{
			Fail(R, FString::Printf(
				TEXT("GetSectionClothingAsset(%d,%d) resolved to %s, not the wrapper just bound. "
				     "Something else already had a garment on this section."),
				MeshLodIndex, SectionIndex, *Found->GetName()));
			Failures = R.Failures;
			return R;
		}
		Pass(R, TEXT("engine_lookup"), N, FString::Printf(
			TEXT("GetSectionClothingAsset(%d,%d) -> %s"),
			MeshLodIndex, SectionIndex, *Found->GetName()));
	}

	// ---- [8] SAVE. Never on a failure. -----------------------------------------------------
	// A failed run must leave the mesh on disk untouched: BP_Threat references GN_Grandpa, and a
	// mesh with a half-written clothing binding is a worse state than an unbound one. The gate is
	// R.Failures.IsEmpty(), the same normalisation CensusClothAsset:1367 and
	// AuthorClothAsset:2432 use, so "did anything fail" has one definition in this file.
	if (R.Failures.IsEmpty())
	{
		Mesh->MarkPackageDirty();
		const FString Pkg = Mesh->GetOutermost()->GetName();
		const FString File = FPackageName::LongPackageNameToFilename(
			Pkg, FPackageName::GetAssetPackageExtension());
		FSavePackageArgs SaveArgs;
		SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
		SaveArgs.SaveFlags = SAVE_NoError;
		const bool bSaved = UPackage::SavePackage(Mesh->GetOutermost(), Mesh, *File, SaveArgs);
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		N.Add(TEXT("file_bytes"), bSaved ? float(IFileManager::Get().FileSize(*File)) : 0.0f);
		Pass(R, TEXT("save"), N, File);
		if (!bSaved)
		{
			Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *File));
		}
	}

	R.bPassed = R.Failures.IsEmpty();
	Failures = R.Failures;
	return R;
}

// ---- the sim->render mapping, measured rather than assumed -----------------------------------
// `FSkelMeshSection::ClothMappingDataLODs[0]` holds one `FMeshToMeshVertData` per RENDER vertex of
// the section (SkeletalMeshTypes.h:94-116). Each entry names three SIM vertices and a barycentric
// plus a static flag in `SourceMeshVertIndices[3]` (0xFFFF = normal skinning, anything else = use
// the sim). `ComputeVertexContributions` (ClothingMeshUtils.cpp:1150-1201) decides that flag at
// BIND time from the `MaxDistance` weight map, and the engine only ever regenerates the array from
// editor tooling -- so this struct's numbers are the state the renderer is actually walking.
namespace GNClothMappingPrivate
{
	struct FStats
	{
		int32 Entries = 0;
		int32 Static = 0;
		int32 Cloth = 0;
		int32 Blend = 0;
		int32 MaxSrc = -1;
		int32 OutOfRange = 0;
		int32 NonFinite = 0;

		// ---- NON-DEGENERACY: well-formed is not the same as useful -------------------------------
		// Every gate above can pass on a mapping that renders the garment as flat panes: an entry
		// whose three indices name a VALID triangle, with a finite barycentric that sums to 1, is
		// well-formed even if ten thousand render vertices all name the SAME triangle. Three
		// quantities separate the two cases, and none of them was ever read here:
		//   DistinctTris  how many different sim triangles the section is spread over. A decimated
		//                 proxy of ~5.1k vertices has ~10k triangles; thousands of render vertices
		//                 sharing a handful of triangles is a collapsed mapping.
		//   UniqueSimVerts how many distinct sim vertices are referenced at all.
		//   BaryNeg/BaryNegWorst  entries whose barycentric is NEGATIVE. A negative barycentric is
		//                 not an error in itself -- GenerateMeshToMeshVertData legitimately
		//                 extrapolates a vertex slightly outside its triangle -- but the resolved
		//                 position is then OUTSIDE the triangle's plane, and with a coarse proxy
		//                 triangle that extrapolation is metres long. What a blade is.
		int32 DistinctTris = 0;
		int32 UniqueSimVerts = 0;
		int32 BaryNeg = 0;
		float BaryNegWorst = 0.f;
		int32 BarySumBad = 0;

		FString Describe() const
		{
			return FString::Printf(
				TEXT("entries=%d static=%d cloth=%d blend=%d max_src_index=%d out_of_range=%d "
				     "nonfinite=%d distinct_tris=%d unique_sim_verts=%d bary_neg=%d "
				     "bary_neg_worst=%.3f bary_sum_bad=%d"),
				Entries, Static, Cloth, Blend, MaxSrc, OutOfRange, NonFinite, DistinctTris,
				UniqueSimVerts, BaryNeg, BaryNegWorst, BarySumBad);
		}
	};

	// `SimVerts` may be 0/negative when the sim model could not be read; the index-range check is
	// then skipped rather than reported as zero overflows, because "no bound to compare against"
	// and "nothing out of range" are different claims.
	static FStats Measure(const FSkelMeshSection& Section, const int32 SimVerts)
	{
		FStats S;
		if (Section.ClothMappingDataLODs.Num() == 0)
		{
			return S;
		}
		const TArray<FMeshToMeshVertData>& Map = Section.ClothMappingDataLODs[0];
		S.Entries = Map.Num();
		TSet<uint64> Tris;
		TSet<uint16> SimVertsSeen;
		Tris.Reserve(Map.Num());
		SimVertsSeen.Reserve(Map.Num());
		for (const FMeshToMeshVertData& D : Map)
		{
			if (D.SourceMeshVertIndices[3] == 0xFFFF)
			{
				++S.Static;
			}
			else if (D.SourceMeshVertIndices[3] == 0)
			{
				++S.Cloth;
			}
			else
			{
				++S.Blend;
			}
			for (int32 k = 0; k < 3; ++k)
			{
				const int32 Idx = int32(D.SourceMeshVertIndices[k]);
				S.MaxSrc = FMath::Max(S.MaxSrc, Idx);
				SimVertsSeen.Add(D.SourceMeshVertIndices[k]);
				if (SimVerts > 0 && Idx >= SimVerts)
				{
					++S.OutOfRange;
				}
			}
			// The triangle's identity as the three indices in the order the binder wrote them.
			Tris.Add((uint64(D.SourceMeshVertIndices[0]) << 32)
				| (uint64(D.SourceMeshVertIndices[1]) << 16)
				| uint64(D.SourceMeshVertIndices[2]));
			const FVector4f& P = D.PositionBaryCoordsAndDist;
			if (!FMath::IsFinite(P.X) || !FMath::IsFinite(P.Y) || !FMath::IsFinite(P.Z)
				|| !FMath::IsFinite(P.W))
			{
				++S.NonFinite;
			}
			else
			{
				const float Worst = FMath::Min3(P.X, P.Y, P.Z);
				if (Worst < 0.f)
				{
					++S.BaryNeg;
					S.BaryNegWorst = FMath::Min(S.BaryNegWorst, Worst);
				}
				if (FMath::Abs(P.X + P.Y + P.Z - 1.f) > 0.01f)
				{
					++S.BarySumBad;
				}
			}
		}
		S.DistinctTris = Tris.Num();
		S.UniqueSimVerts = SimVertsSeen.Num();
		return S;
	}

	// ---- does each entry actually land on its own render vertex? -------------------------------
	// The strongest correspondence test there is, and it needs no simulation: resolve the mapping
	// against the sheet's REST positions and compare with the vertex's own rest position. A render
	// vertex the sheet genuinely covers resolves within a fraction of a centimetre (the sheet is
	// the garment's OUTER skin, so its partner on the inner skin sits ~0.5 cm away). A vertex the
	// sheet does not cover resolves metres away -- the hood is 45 cm above the sheet's top, and
	// `bary_neg_worst=-274.35` is that distance in triangle-widths.
	//
	// `W` (the offset along the sim triangle's normal) is deliberately ignored: it is 1-3 cm on
	// this sheet and including it would need the triangle's reconstructed normal, while the
	// quantity that matters -- covered vs not covered -- is decided by tens of centimetres.
	struct FResolve
	{
		int32 Tested = 0;
		int32 SkippedStatic = 0;
		float MaxErr = 0.f;
		float AvgErr = 0.f;
		int32 Over1 = 0;
		int32 Over2 = 0;
		int32 Over5 = 0;
		int32 Over10 = 0;
		int32 Over20 = 0;

		// STATIC entries are measured too, because "the binder flagged it static" and "the sheet
		// covers it" are different claims and the first does not imply the second. Whatever the
		// binder decided, a vertex whose rest position is 45 cm from its own sim triangle tells you
		// the sheet does not reach it.
		int32 StaticTested = 0;
		int32 StaticOver2 = 0;
		float StaticMaxErr = 0.f;

		// Per-height buckets, because the two halves of this section live at different z: the skirt
		// (and its lining) below ~144, the hood above ~147. A single max error cannot say which half
		// failed, and the remedy is completely different for each.
		static constexpr int32 NumBands = 6;
		static int32 BandOf(const float Z)
		{
			if (Z < 40.f) { return 0; }
			if (Z < 80.f) { return 1; }
			if (Z < 120.f) { return 2; }
			if (Z < 144.5f) { return 3; }
			if (Z < 170.f) { return 4; }
			return 5;
		}
		static const TCHAR* BandName(const int32 i)
		{
			static const TCHAR* const Names[NumBands] =
				{ TEXT("<40"), TEXT("40-80"), TEXT("80-120"), TEXT("120-144"), TEXT("144-170"),
				  TEXT(">=170") };
			return Names[i];
		}
		int32 DynBandN[NumBands] = {};
		int32 DynBandOver2[NumBands] = {};
		int32 StatBandN[NumBands] = {};
		int32 StatBandOver2[NumBands] = {};

		FString Describe() const
		{
			FString DynBands, StatBands;
			for (int32 i = 0; i < NumBands; ++i)
			{
				DynBands += FString::Printf(TEXT("%s%s:%d/%d"), i ? TEXT(" ") : TEXT(""),
					BandName(i), DynBandOver2[i], DynBandN[i]);
				StatBands += FString::Printf(TEXT("%s%s:%d/%d"), i ? TEXT(" ") : TEXT(""),
					BandName(i), StatBandOver2[i], StatBandN[i]);
			}
			return FString::Printf(
				TEXT("tested=%d static_skipped=%d max_err=%.2f avg_err=%.2f over1=%d over2=%d "
				     "over5=%d over10=%d over20=%d | static_tested=%d static_over2=%d "
				     "static_max_err=%.2f | dyn_over2/n[%s] | stat_over2/n[%s]"),
				Tested, SkippedStatic, MaxErr, AvgErr, Over1, Over2, Over5, Over10, Over20,
				StaticTested, StaticOver2, StaticMaxErr, *DynBands, *StatBands);
		}
	};

	static FResolve MeasureResolve(const TArray<FMeshToMeshVertData>& Map,
		const TArray<FVector3f>& SimRest, const TArray<FVector3f>& Target)
	{
		FResolve Out;
		const int32 N = FMath::Min(Map.Num(), Target.Num());
		double Sum = 0.0;
		for (int32 i = 0; i < N; ++i)
		{
			const FMeshToMeshVertData& D = Map[i];
			const int32 I0 = int32(D.SourceMeshVertIndices[0]);
			const int32 I1 = int32(D.SourceMeshVertIndices[1]);
			const int32 I2 = int32(D.SourceMeshVertIndices[2]);
			if (!SimRest.IsValidIndex(I0) || !SimRest.IsValidIndex(I1) || !SimRest.IsValidIndex(I2))
			{
				continue;
			}
			const FVector4f& B = D.PositionBaryCoordsAndDist;
			if (!FMath::IsFinite(B.X) || !FMath::IsFinite(B.Y) || !FMath::IsFinite(B.Z))
			{
				continue;
			}
			const FVector3f Resolved = SimRest[I0] * B.X + SimRest[I1] * B.Y + SimRest[I2] * B.Z;
			const float Err = (Resolved - Target[i]).Size();
			const int32 Band = FResolve::BandOf(Target[i].Z);
			const bool bStatic = D.SourceMeshVertIndices[3] == 0xFFFF;
			if (bStatic)
			{
				++Out.StaticTested;
				Out.StatBandN[Band] += 1;
				if (Err > 2.f)
				{
					++Out.StaticOver2;
					Out.StatBandOver2[Band] += 1;
				}
				Out.StaticMaxErr = FMath::Max(Out.StaticMaxErr, Err);
				++Out.SkippedStatic;
				continue;
			}
			++Out.Tested;
			Out.DynBandN[Band] += 1;
			if (Err > 2.f)
			{
				Out.DynBandOver2[Band] += 1;
			}
			Sum += double(Err);
			Out.MaxErr = FMath::Max(Out.MaxErr, Err);
			Out.Over1 += Err > 1.f ? 1 : 0;
			Out.Over2 += Err > 2.f ? 1 : 0;
			Out.Over5 += Err > 5.f ? 1 : 0;
			Out.Over10 += Err > 10.f ? 1 : 0;
			Out.Over20 += Err > 20.f ? 1 : 0;
		}
		Out.AvgErr = Out.Tested > 0 ? float(Sum / double(Out.Tested)) : 0.f;
		return Out;
	}
}

FGNClothAuthorResult UGNClothAuthorLibrary::RebindClothSectionMapping(
	const FString& SkeletalMeshPath, const int32 MeshLodIndex, const int32 SectionIndex,
	const bool bSave)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = SkeletalMeshPath;

#if !WITH_EDITOR
	// The mapping lives on FSkeletalMeshLODModel / FSkelMeshSection, both WITH_EDITORONLY_DATA.
	// Refused with its reason rather than passed quietly: a packaged build cannot regenerate this
	// data, and a silent success would make an inert run look like a repair.
	Empty(R, TEXT("editor_only"),
		TEXT("RebindClothSectionMapping is an AUTHORING operation: ClothMappingDataLODs lives on "
		     "FSkelMeshSection (WITH_EDITORONLY_DATA). Run it in the editor; the mapping it writes "
		     "is saved INTO the mesh and needs no editor at runtime."));
	R.bPassed = false;
	return R;
#else
	USkeletalMesh* const Mesh = LoadObject<USkeletalMesh>(nullptr, *SkeletalMeshPath);
	if (!Mesh)
	{
		Empty(R, TEXT("mesh"),
			FString::Printf(TEXT("skeletal mesh %s did not load"), *SkeletalMeshPath));
		return R;
	}
	FSkeletalMeshModel* const Imported = Mesh->GetImportedModel();
	if (!Imported || !Imported->LODModels.IsValidIndex(MeshLodIndex))
	{
		Empty(R, TEXT("lod"), FString::Printf(
			TEXT("LOD %d is not in the imported model (%d LOD model(s))"),
			MeshLodIndex, Imported ? Imported->LODModels.Num() : 0));
		return R;
	}
	FSkeletalMeshLODModel& LOD = Imported->LODModels[MeshLodIndex];
	if (!LOD.Sections.IsValidIndex(SectionIndex))
	{
		Empty(R, TEXT("section"), FString::Printf(
			TEXT("section %d is not in LOD %d (%d section(s))"),
			SectionIndex, MeshLodIndex, LOD.Sections.Num()));
		return R;
	}

	// The wrapper is resolved through the ENGINE'S OWN lookup, which is the same path the renderer
	// and FSkeletalMeshClothingSystemUtilities walk. A guid read back from a field we wrote
	// ourselves would only prove that assignment works.
	UClothingAssetBase* const Binding = Mesh->GetSectionClothingAsset(MeshLodIndex, SectionIndex);
	if (!Binding)
	{
		Empty(R, TEXT("binding"), FString::Printf(
			TEXT("section %d of LOD %d resolves no cloth asset, so there is no mapping to rebuild. "
			     "This function re-binds an EXISTING wrapper; BindClothAssetToSection is what "
			     "creates one."), SectionIndex, MeshLodIndex));
		return R;
	}

	// The cloth LOD the section was bound to, and the sim model's vertex count. The second number
	// is the bound every source index has to be below -- without it, "index 16692" looks like an
	// ordinary number instead of an out-of-range read.
	const FSkelMeshSourceSectionUserData& UserData =
		FSkelMeshSourceSectionUserData::GetSourceSectionUserData(LOD.UserSectionsData,
			LOD.Sections[SectionIndex]);
	const int32 ClothLod = int32(UserData.ClothingData.AssetLodIndex);

	int32 SimVerts = 0;
	int32 SimModelIndex = INDEX_NONE;
	// ---- do the two surfaces even occupy the same place? --------------------------------------
	// `BindToSkeletalMesh` builds the mapping from exactly two vertex sets
	// (ClothAssetSKMClothingAsset.cpp:432-476): the SKM section's `SoftVertices` as the TARGET, and
	// `ClothSimulationModel->GetPositions()` as the SOURCE, matched by a 100 cm kernel that is
	// allowed to EXTRAPOLATE. When the two coincide, every render vertex has a triangle under it
	// and its barycentric stays inside [0,1]. When the source sits somewhere else, the kernel finds
	// the nearest patch instead of the right one and the generation extrapolates -- which is the
	// measured `bary_neg_worst=-274.35`. Reporting both boxes in one stage is the only measurement
	// that separates "the binder is broken" from "the two surfaces disagree", and the remedy is
	// different for each.
	FVector3f SimMin(1.0e30f, 1.0e30f, 1.0e30f), SimMax(-1.0e30f, -1.0e30f, -1.0e30f), SimC(0.f);
	FVector3f TarMin(1.0e30f, 1.0e30f, 1.0e30f), TarMax(-1.0e30f, -1.0e30f, -1.0e30f), TarC(0.f);
	int32 SimN = 0;
	int32 TarN = 0;
	TArray<FVector3f> SimPts;
	TArray<FVector3f> TarPts;
	if (const UChaosClothAssetSKMClothingAsset* const Wrapper =
			Cast<UChaosClothAssetSKMClothingAsset>(Binding))
	{
		SimModelIndex = Wrapper->GetClothSimulationModelIndex();
		if (const UChaosClothAssetBase* const Inner = Wrapper->GetAsset())
		{
			if (SimModelIndex != INDEX_NONE)
			{
				if (const TSharedPtr<const FChaosClothSimulationModel> Model =
						Inner->GetClothSimulationModel(SimModelIndex))
				{
					SimVerts = Model->GetNumVertices(ClothLod);
					const TConstArrayView<FVector3f> Source = Model->GetPositions(ClothLod);
					SimPts.Reserve(Source.Num());
					for (const FVector3f& P : Source)
					{
						SimPts.Add(P);
						SimMin = FVector3f(FMath::Min(SimMin.X, P.X), FMath::Min(SimMin.Y, P.Y),
							FMath::Min(SimMin.Z, P.Z));
						SimMax = FVector3f(FMath::Max(SimMax.X, P.X), FMath::Max(SimMax.Y, P.Y),
							FMath::Max(SimMax.Z, P.Z));
						SimC += P;
					}
					SimN = SimPts.Num();
					if (SimN > 0)
					{
						SimC /= float(SimN);
					}
				}
			}
		}
	}
	{
		const FSkelMeshSection& TarSec = LOD.Sections[SectionIndex];
		TarPts.Reserve(TarSec.SoftVertices.Num());
		for (const FSoftSkinVertex& V : TarSec.SoftVertices)
		{
			const FVector3f& P = V.Position;
			TarPts.Add(P);
			TarMin = FVector3f(FMath::Min(TarMin.X, P.X), FMath::Min(TarMin.Y, P.Y),
				FMath::Min(TarMin.Z, P.Z));
			TarMax = FVector3f(FMath::Max(TarMax.X, P.X), FMath::Max(TarMax.Y, P.Y),
				FMath::Max(TarMax.Z, P.Z));
			TarC += P;
		}
		TarN = TarSec.SoftVertices.Num();
		if (TarN > 0)
		{
			TarC /= float(TarN);
		}
	}
	if (SimN > 0 && TarN > 0)
	{
		// What each section IS, not just how many vertices it has. A cloth binding is PER SECTION,
		// so the only question that decides the remedy is whether the cloak is alone in section 2 or
		// shares it with the rest of the body: if it shares it, the sheet can never cover the
		// section, the binder must extrapolate somewhere, and no mapping repair can fix that.
		FString Table;
		const TArray<FSkeletalMaterial>& Mats = Mesh->GetMaterials();
		for (int32 SI = 0; SI < LOD.Sections.Num(); ++SI)
		{
			const FSkelMeshSection& Sec = LOD.Sections[SI];
			const int32 Slot = int32(Sec.MaterialIndex);
			const FString MatName = Mats.IsValidIndex(Slot) && Mats[Slot].MaterialInterface
				? Mats[Slot].MaterialInterface->GetName()
				: FString(TEXT("null"));
			FVector3f Lo(1.0e30f, 1.0e30f, 1.0e30f), Hi(-1.0e30f, -1.0e30f, -1.0e30f);
			for (const FSoftSkinVertex& V : Sec.SoftVertices)
			{
				Lo = FVector3f(FMath::Min(Lo.X, V.Position.X), FMath::Min(Lo.Y, V.Position.Y),
					FMath::Min(Lo.Z, V.Position.Z));
				Hi = FVector3f(FMath::Max(Hi.X, V.Position.X), FMath::Max(Hi.Y, V.Position.Y),
					FMath::Max(Hi.Z, V.Position.Z));
			}
			Table += FString::Printf(
				TEXT("[%d slot=%d mat=%s verts=%d tris=%d z=%.1f..%.1f y=%.1f..%.1f x=%.1f..%.1f] "),
				SI, Slot, *MatName, Sec.GetNumVertices(), int32(Sec.NumTriangles),
				Lo.Z, Hi.Z, Lo.Y, Hi.Y, Lo.X, Hi.X);
		}
		TMap<FString, float> N;
		N.Add(TEXT("sections"), float(LOD.Sections.Num()));
		Pass(R, TEXT("sections"), N, Table);
	}
	if (SimN > 0 && TarN > 0)
	{
		// Source vertices that fall inside the target's own box. A decimated copy of the garment
		// scores ~100 %; a source in another frame or at another size scores low, and that is the
		// number that names the defect.
		int32 Covered = 0;
		for (const FVector3f& P : SimPts)
		{
			if (P.X >= TarMin.X && P.X <= TarMax.X && P.Y >= TarMin.Y && P.Y <= TarMax.Y
				&& P.Z >= TarMin.Z && P.Z <= TarMax.Z)
			{
				++Covered;
			}
		}
		// ---- is the sheet in the garment's own frame? ------------------------------------------
		// A bounding box cannot answer this. A cloak that flares backwards and a hood that overhangs
		// forwards produce the same two y extremes as a Y-MIRRORED sheet does, so `sim_in_target_box`
		// reads 97.5 % in both cases and a mirror is invisible to the instrument that was used.
		// A nearest-neighbour distance is not: if the sheet is the garment's own outer skin, every
		// sheet vertex has a garment vertex within a few millimetres; if it is mirrored it lands on
		// the far side of a 47 cm deep body and reads centimetres. The two reflected arms are
		// measured on purpose -- an instrument that cannot report the failure it is looking for is
		// not evidence -- and the x-mirror is the specificity control, because the garment is not
		// symmetric in x.
		auto NearestStats = [](const TArray<FVector3f>& From, const TArray<FVector3f>& To,
			const bool bMirrorY, const bool bMirrorX, float& Mean, float& P90, float& Max)
		{
			TArray<float> D;
			D.Reserve(From.Num());
			for (const FVector3f& A : From)
			{
				const float AX = bMirrorX ? -A.X : A.X;
				const float AY = bMirrorY ? -A.Y : A.Y;
				float Best = 1.0e30f;
				for (const FVector3f& B : To)
				{
					const float DX = AX - B.X, DY = AY - B.Y, DZ = A.Z - B.Z;
					const float S = DX * DX + DY * DY + DZ * DZ;
					if (S < Best) { Best = S; }
				}
				D.Add(FMath::Sqrt(Best));
			}
			D.Sort();
			Mean = 0.f;
			if (D.Num() > 0)
			{
				double Sum = 0.0;
				for (const float V : D) { Sum += double(V); }
				Mean = float(Sum / double(D.Num()));
				P90 = D[FMath::Clamp(int32(D.Num() * 9 / 10), 0, D.Num() - 1)];
				Max = D.Last();
			}
			else
			{
				P90 = 0.f;
				Max = 0.f;
			}
		};
		float NnIdMean = 0.f, NnIdP90 = 0.f, NnIdMax = 0.f;
		float NnMyMean = 0.f, NnMyP90 = 0.f, NnMyMax = 0.f;
		float NnMxMean = 0.f, NnMxP90 = 0.f, NnMxMax = 0.f;
		NearestStats(SimPts, TarPts, false, false, NnIdMean, NnIdP90, NnIdMax);
		NearestStats(SimPts, TarPts, true, false, NnMyMean, NnMyP90, NnMyMax);
		NearestStats(SimPts, TarPts, false, true, NnMxMean, NnMxP90, NnMxMax);

		TMap<FString, float> N;
		N.Add(TEXT("sim_n"), float(SimN));
		N.Add(TEXT("target_n"), float(TarN));
		N.Add(TEXT("sim_in_target_box"), float(Covered));
		N.Add(TEXT("sim_in_target_box_pct"),
			float(100.0 * double(Covered) / double(SimN)));
		N.Add(TEXT("centroid_dx"), SimC.X - TarC.X);
		N.Add(TEXT("centroid_dy"), SimC.Y - TarC.Y);
		N.Add(TEXT("centroid_dz"), SimC.Z - TarC.Z);
		N.Add(TEXT("centroid_dist"), (SimC - TarC).Size());
		N.Add(TEXT("nn_identity_mean_cm"), NnIdMean);
		N.Add(TEXT("nn_identity_p90_cm"), NnIdP90);
		N.Add(TEXT("nn_identity_max_cm"), NnIdMax);
		N.Add(TEXT("nn_mirrorY_mean_cm"), NnMyMean);
		N.Add(TEXT("nn_mirrorY_p90_cm"), NnMyP90);
		N.Add(TEXT("nn_mirrorY_max_cm"), NnMyMax);
		N.Add(TEXT("nn_mirrorX_mean_cm"), NnMxMean);
		N.Add(TEXT("nn_mirrorX_p90_cm"), NnMxP90);
		N.Add(TEXT("nn_mirrorX_max_cm"), NnMxMax);
		N.Add(TEXT("sim_span_x"), SimMax.X - SimMin.X);
		N.Add(TEXT("sim_span_y"), SimMax.Y - SimMin.Y);
		N.Add(TEXT("sim_span_z"), SimMax.Z - SimMin.Z);
		N.Add(TEXT("target_span_x"), TarMax.X - TarMin.X);
		N.Add(TEXT("target_span_y"), TarMax.Y - TarMin.Y);
		N.Add(TEXT("target_span_z"), TarMax.Z - TarMin.Z);
		Pass(R, TEXT("surfaces"), N, FString::Printf(
			TEXT("source(sim) n=%d box=(%.1f,%.1f,%.1f)..(%.1f,%.1f,%.1f) c=(%.1f,%.1f,%.1f) | ")
			TEXT("target(section) n=%d box=(%.1f,%.1f,%.1f)..(%.1f,%.1f,%.1f) c=(%.1f,%.1f,%.1f) | ")
			TEXT("source_inside_target=%.1f%% centroid_dist=%.1f | ")
			TEXT("nn identity mean=%.2f p90=%.2f max=%.2f | mirrorY mean=%.2f p90=%.2f max=%.2f | ")
			TEXT("mirrorX mean=%.2f p90=%.2f max=%.2f"),
			SimN, SimMin.X, SimMin.Y, SimMin.Z, SimMax.X, SimMax.Y, SimMax.Z,
			SimC.X, SimC.Y, SimC.Z,
			TarN, TarMin.X, TarMin.Y, TarMin.Z, TarMax.X, TarMax.Y, TarMax.Z,
			TarC.X, TarC.Y, TarC.Z,
			100.0 * double(Covered) / double(SimN), (SimC - TarC).Size(),
			NnIdMean, NnIdP90, NnIdMax, NnMyMean, NnMyP90, NnMyMax, NnMxMean, NnMxP90, NnMxMax));
	}

	const GNClothMappingPrivate::FStats Before =
		GNClothMappingPrivate::Measure(LOD.Sections[SectionIndex], SimVerts);
	{
		TMap<FString, float> N;
		N.Add(TEXT("section_verts"), float(LOD.Sections[SectionIndex].GetNumVertices()));
		N.Add(TEXT("sim_verts"), float(SimVerts));
		N.Add(TEXT("cloth_lod"), float(ClothLod));
		N.Add(TEXT("sim_model_index"), float(SimModelIndex));
		N.Add(TEXT("entries"), float(Before.Entries));
		N.Add(TEXT("static"), float(Before.Static));
		N.Add(TEXT("cloth"), float(Before.Cloth));
		N.Add(TEXT("blend"), float(Before.Blend));
		N.Add(TEXT("max_src_index"), float(Before.MaxSrc));
		N.Add(TEXT("out_of_range"), float(Before.OutOfRange));
		N.Add(TEXT("nonfinite"), float(Before.NonFinite));
		Pass(R, TEXT("mapping.before"), N, Before.Describe());
	}

	Mesh->Modify();
	Binding->Modify();
	// Called through UClothingAssetBase, not the concrete type: the override is PRIVATE on
	// UChaosClothAssetSKMClothingAsset (ClothAssetSKMClothingAsset.h:62), so a direct call is
	// C2248. This is the same static type Epic's own binder uses.
	UClothingAssetBase* const AsBase = Binding;
	if (!AsBase->BindToSkeletalMesh(Mesh, MeshLodIndex, SectionIndex, ClothLod))
	{
		Fail(R, FString::Printf(
			TEXT("BindToSkeletalMesh(LOD %d, section %d, cloth LOD %d) returned false; see the "
			     "ensure log for which of its checks fired."),
			MeshLodIndex, SectionIndex, ClothLod));
		return R;
	}

	// `Mesh->Build()` follows the bind for the same reason BindClothAssetToSection calls it, and
	// the section is re-read through the imported model afterwards rather than reusing the
	// reference taken above, because the model's arrays are not promised to survive a rebuild.
	Mesh->Build();
	FSkeletalMeshModel* const Rebuilt = Mesh->GetImportedModel();
	if (!Rebuilt || !Rebuilt->LODModels.IsValidIndex(MeshLodIndex)
		|| !Rebuilt->LODModels[MeshLodIndex].Sections.IsValidIndex(SectionIndex))
	{
		Fail(R, TEXT("the imported model or its section disappeared across Build()"));
		return R;
	}
	FSkelMeshSection& After_Section = Rebuilt->LODModels[MeshLodIndex].Sections[SectionIndex];
	const GNClothMappingPrivate::FStats After =
		GNClothMappingPrivate::Measure(After_Section, SimVerts);
	{
		TMap<FString, float> N;
		N.Add(TEXT("section_verts"), float(After_Section.GetNumVertices()));
		N.Add(TEXT("sim_verts"), float(SimVerts));
		N.Add(TEXT("entries"), float(After.Entries));
		N.Add(TEXT("static"), float(After.Static));
		N.Add(TEXT("cloth"), float(After.Cloth));
		N.Add(TEXT("blend"), float(After.Blend));
		N.Add(TEXT("max_src_index"), float(After.MaxSrc));
		N.Add(TEXT("out_of_range"), float(After.OutOfRange));
		N.Add(TEXT("nonfinite"), float(After.NonFinite));
		Pass(R, TEXT("mapping.after"), N, After.Describe());
	}

	// ---- hand the vertices the sheet does not cover to normal skinning -------------------------
	// `mapping.after` proves the mapping is WELL-FORMED: one entry per render vertex, every source
	// index inside the sim buffer, every barycentric finite. It proves nothing about whether an
	// entry is RIGHT, and on this asset it was not: 68.5 % of the garment's render vertices
	// resolve outside their own sim triangle, worst -274.35 triangle-widths. A barycentric blown
	// out that far places the vertex a multiple of the garment's own size from where it belongs,
	// which is what a blade is.
	//
	// The cause is coverage, not arithmetic. The sheet is the garment's OUTER skin and it is the
	// SKIRT only -- `gen_cloak_cloth_sim_from_cape.py:65-85`, USE_COMPONENTS = (0,), a documented
	// decision. It tops out at z=144.0. The BOUND SECTION is the whole of material slot 2, which
	// runs to z=189.6 because it contains the hood on its own component. Those 6 384 hood vertices
	// are inside the section, so the binder maps them onto a sheet that has no hood and must
	// extrapolate them 45 cm to do it. "Not in the sheet" is not "not bound to the sheet".
	//
	// A vertex the sheet cannot cover at REST can never be simulated correctly in motion, so this
	// is settled with rest data alone: resolve each entry against the sheet's rest positions and
	// compare with that vertex's own rest position. Entries beyond CoverageTolCm get
	// SourceMeshVertIndices[3] = 0xFFFF, the engine's own encoding for "no simulation, normal
	// skinning" (SkeletalMeshTypes.h:108-111; SkeletalRenderCPUSkin.cpp:924/:988 computes
	// VertexBlend = ClothBlendWeight * (1 - flag/65535), so 0xFFFF draws skinning only). That is
	// the documented intent for the hood -- rigid geometry riding the skeleton -- which the
	// generated mapping did not implement.
	//
	// The tolerance is 2 cm because the sheet is the outer skin while the section carries BOTH
	// skins: the inner lining sits ~0.5 cm behind the sheet and must stay cloth-driven, or the
	// two layers separate at the hem.
	constexpr float CoverageTolCm = 2.0f;
	TArray<FVector3f> ResolveTarget;
	ResolveTarget.Reserve(After_Section.SoftVertices.Num());
	for (const FSoftSkinVertex& V : After_Section.SoftVertices)
	{
		ResolveTarget.Add(V.Position);
	}

	if (After_Section.ClothMappingDataLODs.Num() > 0 && SimPts.Num() > 0)
	{
		const GNClothMappingPrivate::FResolve CoverBefore = GNClothMappingPrivate::MeasureResolve(
			After_Section.ClothMappingDataLODs[0], SimPts, ResolveTarget);
		{
			TMap<FString, float> N;
			N.Add(TEXT("entries"), float(After_Section.ClothMappingDataLODs[0].Num()));
			N.Add(TEXT("tested"), float(CoverBefore.Tested));
			N.Add(TEXT("static_skipped"), float(CoverBefore.SkippedStatic));
			N.Add(TEXT("max_err_cm"), CoverBefore.MaxErr);
			N.Add(TEXT("avg_err_cm"), CoverBefore.AvgErr);
			N.Add(TEXT("over1"), float(CoverBefore.Over1));
			N.Add(TEXT("over2"), float(CoverBefore.Over2));
			N.Add(TEXT("over5"), float(CoverBefore.Over5));
			N.Add(TEXT("over10"), float(CoverBefore.Over10));
			N.Add(TEXT("over20"), float(CoverBefore.Over20));
			N.Add(TEXT("static_tested"), float(CoverBefore.StaticTested));
			N.Add(TEXT("static_over2"), float(CoverBefore.StaticOver2));
			N.Add(TEXT("static_max_err_cm"), CoverBefore.StaticMaxErr);
			Pass(R, TEXT("resolve.before"), N, CoverBefore.Describe());
		}

		int32 ForcedStatic = 0;
		{
			TArray<FMeshToMeshVertData>& Map = After_Section.ClothMappingDataLODs[0];
			const int32 N = FMath::Min(Map.Num(), ResolveTarget.Num());
			for (int32 i = 0; i < N; ++i)
			{
				FMeshToMeshVertData& D = Map[i];
				if (D.SourceMeshVertIndices[3] == 0xFFFF)
				{
					continue;
				}
				const int32 I0 = int32(D.SourceMeshVertIndices[0]);
				const int32 I1 = int32(D.SourceMeshVertIndices[1]);
				const int32 I2 = int32(D.SourceMeshVertIndices[2]);
				if (!SimPts.IsValidIndex(I0) || !SimPts.IsValidIndex(I1) || !SimPts.IsValidIndex(I2))
				{
					// An out-of-range entry is caught by the gates below; flagging it here would hide
					// it behind a legitimate-looking static count.
					continue;
				}
				const FVector4f& B = D.PositionBaryCoordsAndDist;
				if (!FMath::IsFinite(B.X) || !FMath::IsFinite(B.Y) || !FMath::IsFinite(B.Z))
				{
					continue;
				}
				const FVector3f Resolved =
					SimPts[I0] * B.X + SimPts[I1] * B.Y + SimPts[I2] * B.Z;
				if ((Resolved - ResolveTarget[i]).Size() > CoverageTolCm)
				{
					D.SourceMeshVertIndices[3] = 0xFFFF;
					++ForcedStatic;
				}
			}
		}

		const GNClothMappingPrivate::FResolve CoverAfter = GNClothMappingPrivate::MeasureResolve(
			After_Section.ClothMappingDataLODs[0], SimPts, ResolveTarget);
		{
			TMap<FString, float> N;
			N.Add(TEXT("forced_static"), float(ForcedStatic));
			N.Add(TEXT("tested"), float(CoverAfter.Tested));
			N.Add(TEXT("static_skipped"), float(CoverAfter.SkippedStatic));
			N.Add(TEXT("max_err_cm"), CoverAfter.MaxErr);
			N.Add(TEXT("avg_err_cm"), CoverAfter.AvgErr);
			N.Add(TEXT("over1"), float(CoverAfter.Over1));
			N.Add(TEXT("over2"), float(CoverAfter.Over2));
			N.Add(TEXT("over5"), float(CoverAfter.Over5));
			N.Add(TEXT("over10"), float(CoverAfter.Over10));
			N.Add(TEXT("over20"), float(CoverAfter.Over20));
			N.Add(TEXT("static_tested"), float(CoverAfter.StaticTested));
			N.Add(TEXT("static_over2"), float(CoverAfter.StaticOver2));
			N.Add(TEXT("static_max_err_cm"), CoverAfter.StaticMaxErr);
			Pass(R, TEXT("resolve.after"), N, CoverAfter.Describe());
		}

		// Gates. The first is "the sheet corresponds where it claims to": after the flag pass no
		// simulated entry may resolve further than the tolerance, or the pass did not work.
		if (CoverAfter.Over2 > 0)
		{
			Fail(R, FString::Printf(
				TEXT("%d entries still resolve further than %.1f cm from their own render vertex "
				     "after the coverage pass (worst %.2f cm). Those vertices are simulated by a "
				     "sheet that does not cover them, which is exactly what renders as blades."),
				CoverAfter.Over2, CoverageTolCm, CoverAfter.MaxErr));
		}
		// The second is that the pass left something to simulate. If the sheet corresponds to
		// almost nothing, the honest reading is "this sheet is the wrong sheet", not "the garment
		// is now rigid".
		const int32 SimulatedAfter = After.Entries - ForcedStatic - After.Static;
		const float SimulatedPct = After.Entries > 0
			? 100.0f * float(SimulatedAfter) / float(After.Entries)
			: 0.f;
		{
			TMap<FString, float> N;
			N.Add(TEXT("simulated"), float(SimulatedAfter));
			N.Add(TEXT("simulated_pct"), SimulatedPct);
			Pass(R, TEXT("coverage"), N, FString::Printf(
				TEXT("forced_static=%d simulated=%d of %d (%.1f%%) tol=%.1f cm"),
				ForcedStatic, SimulatedAfter, After.Entries, SimulatedPct, CoverageTolCm));
		}
		if (SimulatedPct < 25.f)
		{
			Fail(R, FString::Printf(
				TEXT("only %.1f %% of the section would still be cloth-driven after the coverage pass "
				     "(%d of %d vertices). At that point the sheet does not correspond to the "
				     "garment and flagging the rest static would make the cloak rigid by accident. "
				     "The sheet has to be regenerated to cover the bound section "
				     "(gen_cloak_cloth_sim_from_cape.py USE_COMPONENTS), not papered over here."),
				SimulatedPct, SimulatedAfter, After.Entries));
		}
	}
	else
	{
		Fail(R, TEXT("no cloth mapping or no sim rest positions to measure coverage against, so "
		             "the correspondence between this sheet and this section was never checked."));
	}

	// ---- the gates: properties the renderer depends on, checked AFTER the rebuild --------------
	// One entry per RENDER vertex. The shader indexes this array by the section's vertex index, so
	// a short array is an out-of-bounds read and a long one is dead data.
	const int32 SectionVerts = After_Section.GetNumVertices();
	if (After.Entries != SectionVerts)
	{
		Fail(R, FString::Printf(
			TEXT("the mapping has %d entries but the section has %d vertices. The renderer indexes "
			     "the mapping by render vertex, so the difference is %d vertices of undefined "
			     "position -- which is what a blade is."),
			After.Entries, SectionVerts, FMath::Abs(After.Entries - SectionVerts)));
	}
	if (SimVerts > 0 && After.OutOfRange > 0)
	{
		Fail(R, FString::Printf(
			TEXT("%d of %d source indices name a vertex outside the %d-vertex simulation model "
			     "(max index seen %d). Each one reads whatever follows the sim buffer."),
			After.OutOfRange, After.Entries * 3, SimVerts, After.MaxSrc));
	}
	if (After.NonFinite > 0)
	{
		Fail(R, FString::Printf(
			TEXT("%d mapping entries carry a non-finite barycentric coordinate, so the resolved "
			     "vertex position is undefined."), After.NonFinite));
	}
	if (SimVerts <= 0)
	{
		Fail(R, TEXT("the sim model's vertex count could not be read, so the source index range "
		             "could not be checked. Not saving a mapping whose indices were never "
		             "validated."));
	}

	if (bSave && R.Failures.IsEmpty())
	{
		Mesh->MarkPackageDirty();
		const FString Pkg = Mesh->GetOutermost()->GetName();
		const FString File = FPackageName::LongPackageNameToFilename(
			Pkg, FPackageName::GetAssetPackageExtension());
		FSavePackageArgs SaveArgs;
		SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
		SaveArgs.SaveFlags = SAVE_NoError;
		const bool bSaved = UPackage::SavePackage(Mesh->GetOutermost(), Mesh, *File, SaveArgs);
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		N.Add(TEXT("file_bytes"), bSaved ? float(IFileManager::Get().FileSize(*File)) : 0.0f);
		Pass(R, TEXT("save"), N, File);
		if (!bSaved)
		{
			Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *File));
		}
	}

	R.bPassed = R.Failures.IsEmpty();
	return R;
#endif // !WITH_EDITOR -- closes the INNER guard (opened at the top of this function); the
       // outer #if WITH_EDITOR is the file-level one, closed after the SHIPPING stub section.
}

FGNClothAuthorResult UGNClothAuthorLibrary::SyncMeshRefSkeletonToSkeleton(
	const FString& SkeletalMeshPath, FString& Failures, FString SkeletonPath)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = SkeletalMeshPath;

	USkeletalMesh* const Mesh = LoadObject<USkeletalMesh>(nullptr, *SkeletalMeshPath);
	if (!Mesh)
	{
		Fail(R, FString::Printf(TEXT("no USkeletalMesh at '%s'"), *SkeletalMeshPath));
		Failures = R.Failures;
		return R;
	}
	USkeleton* const Skel = LoadObject<USkeleton>(nullptr, *SkeletonPath);
	if (!Skel)
	{
		Fail(R, FString::Printf(TEXT("no USkeleton at '%s'"), *SkeletonPath));
		Failures = R.Failures;
		return R;
	}

	const FReferenceSkeleton& SkelRef = Skel->GetReferenceSkeleton();
	const FReferenceSkeleton& MeshRef = Mesh->GetRefSkeleton();
	const TArray<FMeshBoneInfo>& MB = MeshRef.GetRawRefBoneInfo();
	const TArray<FMeshBoneInfo>& SB = SkelRef.GetRawRefBoneInfo();
	const TArray<FTransform>& SBPose = SkelRef.GetRawRefBonePose();

	// ---- [1] COMPATIBILITY. Refuse, do not save. -------------------------------------------
	{
		TMap<FString, float> N;
		N.Add(TEXT("mesh_bones"), float(MB.Num()));
		N.Add(TEXT("skeleton_bones"), float(SB.Num()));
		if (MB.Num() != SB.Num())
		{
			Fail(R, FString::Printf(
				TEXT("bone COUNT differs: mesh %d, skeleton %d. Copying a ref skeleton across a "
				     "different bone list would repoint every skin weight by index, which is worse "
				     "than the 100x because it survives every count-based check."),
				MB.Num(), SB.Num()));
			Failures = R.Failures;
			return R;
		}
		int32 Mismatched = 0;
		FString FirstBad;
		for (int32 i = 0; i < MB.Num(); ++i)
		{
			const bool bName = (MB[i].Name != SB[i].Name);
			const bool bParent = (MeshRef.GetParentIndex(i) != SkelRef.GetParentIndex(i));
			if (bName || bParent)
			{
				++Mismatched;
				if (FirstBad.IsEmpty())
				{
					FirstBad = FString::Printf(TEXT("[%d mesh='%s' parent=%d | skel='%s' parent=%d]"),
						i, *MB[i].Name.ToString(), MeshRef.GetParentIndex(i),
						*SB[i].Name.ToString(), SkelRef.GetParentIndex(i));
				}
			}
		}
		N.Add(TEXT("mismatched"), float(Mismatched));
		if (Mismatched > 0)
		{
			Fail(R, FString::Printf(
				TEXT("%d of %d bone(s) differ in name or parent, first %s. Skin weights address bones "
				     "by index, so this copy would silently repoint them."),
				Mismatched, MB.Num(), *FirstBad));
			Failures = R.Failures;
			return R;
		}
		Pass(R, TEXT("bone_list"), N, TEXT("names and parents match 1:1"));
	}

	// ---- [2] SOURCE. A bad skeleton must not be laundered into the mesh. -------------------
	{
		float MaxAbs = 0.0f;
		int32 Bad = 0;
		for (int32 i = 0; i < SBPose.Num(); ++i)
		{
			const FVector S = SBPose[i].GetScale3D();
			const float D = float(FMath::Max3(FMath::Abs(S.X - 1.0), FMath::Abs(S.Y - 1.0),
			                                  FMath::Abs(S.Z - 1.0)));
			if (D > 1e-4f) { ++Bad; }
			MaxAbs = FMath::Max(MaxAbs, D);
		}
		TMap<FString, float> N;
		N.Add(TEXT("skeleton_bones_with_scale_not_one"), float(Bad));
		N.Add(TEXT("skeleton_max_abs_scale_minus_one"), MaxAbs);
		if (Bad != 0)
		{
			Fail(R, FString::Printf(
				TEXT("the SOURCE skeleton '%s' has %d bone(s) at scale != 1 (max |s-1| = %g). "
				     "Refusing to copy a bad pose into the mesh -- point this at the repaired "
				     "GN_Grandpa_Skeleton."),
				*SkeletonPath, Bad, MaxAbs));
			Failures = R.Failures;
			return R;
		}
		Pass(R, TEXT("source_skeleton"), N, TEXT("source ref pose is all scale 1.0"));
	}

	// ---- [3] BEFORE. The defect is a scale on the root; measure it, do not assume it. ------
	{
		const TArray<FTransform>& MBPose = MeshRef.GetRawRefBonePose();
		float MaxAbs = 0.0f;
		int32 Bad = 0;
		int32 Spine = INDEX_NONE;
		for (int32 i = 0; i < MBPose.Num(); ++i)
		{
			const FVector S = MBPose[i].GetScale3D();
			const float D = float(FMath::Max3(FMath::Abs(S.X - 1.0), FMath::Abs(S.Y - 1.0),
			                                  FMath::Abs(S.Z - 1.0)));
			if (D > 1e-4f) { ++Bad; }
			MaxAbs = FMath::Max(MaxAbs, D);
			if (MB[i].Name == FName(TEXT("spine_02"))) { Spine = i; }
		}
		TMap<FString, float> N;
		N.Add(TEXT("bones_with_scale_not_one"), float(Bad));
		N.Add(TEXT("max_abs_scale_minus_one"), MaxAbs);
		N.Add(TEXT("root_scale_x"), float(MBPose.Num() ? MBPose[0].GetScale3D().X : 0.0));
		N.Add(TEXT("spine02_index"), float(Spine));
		Pass(R, TEXT("before"), N, TEXT("mesh inline ref pose, measured off the asset"));
	}

	// ---- [4] WRITE. One field; the rest is derived. ----------------------------------------
	Mesh->Modify();
	Mesh->SetRefSkeleton(SkelRef);
	// SetRefSkeleton does NOT do this (measured: it only assigns + GetSkeleton()->RemoveLinkup),
	// and the package is about to be saved, so the inverse-bind matrices must be refreshed here or
	// the asset would persist matrices computed for the old pose.
	Mesh->CalculateInvRefMatrices();

	// ---- [5] AFTER. Re-read off the mesh, not off the intent. ------------------------------
	{
		const TArray<FTransform>& NowPose = Mesh->GetRefSkeleton().GetRawRefBonePose();
		float MaxAbs = 0.0f;
		int32 Bad = 0;
		int32 FirstBad = INDEX_NONE;
		for (int32 i = 0; i < NowPose.Num(); ++i)
		{
			const FVector S = NowPose[i].GetScale3D();
			const float D = float(FMath::Max3(FMath::Abs(S.X - 1.0), FMath::Abs(S.Y - 1.0),
			                                  FMath::Abs(S.Z - 1.0)));
			if (D > 1e-4f) { ++Bad; if (FirstBad == INDEX_NONE) { FirstBad = i; } }
			MaxAbs = FMath::Max(MaxAbs, D);
		}
		TMap<FString, float> N;
		N.Add(TEXT("bones_with_scale_not_one"), float(Bad));
		N.Add(TEXT("max_abs_scale_minus_one"), MaxAbs);
		N.Add(TEXT("root_scale_x"), float(NowPose.Num() ? NowPose[0].GetScale3D().X : 0.0));
		Pass(R, TEXT("after"), N, TEXT("mesh inline ref pose, re-read from the asset"));
		if (Bad != 0)
		{
			Fail(R, FString::Printf(
				TEXT("%d bone(s) still at scale != 1 after the copy (first index %d, max |s-1| = %g). "
				     "Refusing to save: the cloak's pins would still freeze 100x off-seat."),
				Bad, FirstBad, MaxAbs));
		}
	}

	// ---- [6] SAVE. Never on a failure (same gate and idiom as BindClothAssetToSection). ----
	if (R.Failures.IsEmpty())
	{
		Mesh->MarkPackageDirty();
		const FString Pkg = Mesh->GetOutermost()->GetName();
		const FString File = FPackageName::LongPackageNameToFilename(
			Pkg, FPackageName::GetAssetPackageExtension());
		FSavePackageArgs SaveArgs;
		SaveArgs.TopLevelFlags = RF_Public | RF_Standalone;
		SaveArgs.SaveFlags = SAVE_NoError;
		const bool bSaved = UPackage::SavePackage(Mesh->GetOutermost(), Mesh, *File, SaveArgs);
		TMap<FString, float> N;
		N.Add(TEXT("saved"), bSaved ? 1.0f : 0.0f);
		N.Add(TEXT("file_bytes"), bSaved ? float(IFileManager::Get().FileSize(*File)) : 0.0f);
		Pass(R, TEXT("save"), N, File);
		if (!bSaved)
		{
			Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *File));
		}
	}

	R.bPassed = R.Failures.IsEmpty();
	Failures = R.Failures;
	return R;
}

#else // !WITH_EDITOR -- the SHIPPING stub

FGNClothAuthorResult UGNClothAuthorLibrary::BindClothAssetToSection(
	const FString& ClothAssetPath, const FString& SkeletalMeshPath,
	int32 MeshLodIndex, int32 SectionIndex, int32 ClothLodIndex,
	FString& Failures)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = SkeletalMeshPath;
	// The parameters are named in the refusal so the receipt says which call was attempted, which
	// is the difference between a diagnosable log line and "cloth did not bind".
	Fail(R, FString::Printf(
		TEXT("BindClothAssetToSection is an AUTHORING operation and is compiled out of a "
		     "non-editor build: %s -> %s LOD %d section %d cloth LOD %d. Every API it needs is "
		     "WITH_EDITOR (ClothAssetSKMClothingAsset.h:27-30 and :57-68, USkinnedAsset::"
		     "GetImportedModel, USkeletalMesh::Build), and pulling them in would mean depending on "
		     "an editor module -- which is exactly what broke the SHIPPING target once before "
		     "(GrandpaNight.Build.cs:128-148). Bind in the editor; the result is saved INTO the "
		     "mesh and needs no editor at runtime."),
		*ClothAssetPath, *SkeletalMeshPath, MeshLodIndex, SectionIndex, ClothLodIndex));
	R.bPassed = false;
	Failures = R.Failures;
	return R;
}

FGNClothAuthorResult UGNClothAuthorLibrary::SyncMeshRefSkeletonToSkeleton(
	const FString& SkeletalMeshPath, FString& Failures, FString SkeletonPath)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = SkeletalMeshPath;
	// The parameters are named in the refusal so the receipt says which call was attempted.
	Fail(R, FString::Printf(
		TEXT("SyncMeshRefSkeletonToSkeleton is an AUTHORING operation and is compiled out of a "
		     "non-editor build: %s <- %s. It overwrites the mesh's INLINE reference skeleton, which "
		     "is saved INTO the mesh and needs no editor at runtime; the write itself is "
		     "USkeletalMesh::SetRefSkeleton + CalculateInvRefMatrices, both non-editor, but like "
		     "every other authoring tool in this file it is gated WITH_EDITOR so the SHIPPING "
		     "target never grows an editor dependency again (GrandpaNight.Build.cs:128-148). "
		     "Run it in the editor."),
		*SkeletalMeshPath, *SkeletonPath));
	R.bPassed = false;
	Failures = R.Failures;
	return R;
}

FGNClothAuthorResult UGNClothAuthorLibrary::RebindClothSectionMapping(
	const FString& SkeletalMeshPath, const int32 MeshLodIndex, const int32 SectionIndex,
	const bool bSave)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = SkeletalMeshPath;
	// WHY THIS STUB EXISTS AT ALL, and it is a LINK failure rather than a style choice.
	// Measured 2026-11-22: the SHIPPING link failed with
	//   Module.GrandpaNight.1.cpp.obj : error LNK2001: unresolved external symbol
	//   "UGNClothAuthorLibrary::RebindClothSectionMapping(FString const &, int, int, bool)"
	// The body lives inside `#if WITH_EDITOR` (it writes FSkelMeshSection::ClothMappingDataLODs,
	// which is WITH_EDITORONLY_DATA), but the HEADER declares it unconditionally and it carries
	// UFUNCTION(BlueprintCallable) -- so UHT emits an exec thunk into every configuration, and
	// the thunk references a symbol that a non-editor build never defines. Declaring it
	// conditionally would hide it from the Blueprint palette and from UHT; a refusal stub keeps
	// the surface identical in both targets and cannot silently report success.
	Fail(R, FString::Printf(
		TEXT("RebindClothSectionMapping is an AUTHORING operation and is compiled out of a "
		     "non-editor build: %s LOD %d section %d (save=%d). ClothMappingDataLODs lives on "
		     "FSkelMeshSection, which is WITH_EDITORONLY_DATA, so a packaged build cannot "
		     "regenerate it. The mapping it writes is saved INTO the mesh and needs no editor at "
		     "runtime -- run it in the editor."),
		*SkeletalMeshPath, MeshLodIndex, SectionIndex, bSave ? 1 : 0));
	R.bPassed = false;
	return R;
}

#endif // WITH_EDITOR

FGNClothAuthorResult UGNClothAuthorLibrary::CensusClothBinding(
	const FString& SkeletalMeshPath, int32 MeshLodIndex, int32 SectionIndex)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = SkeletalMeshPath;

	USkeletalMesh* Mesh = LoadObject<USkeletalMesh>(nullptr, *SkeletalMeshPath);
	if (!Mesh)
	{
		Empty(R, TEXT("mesh"), FString::Printf(TEXT("skeletal mesh %s did not load"), *SkeletalMeshPath));
		R.bPassed = R.Failures.IsEmpty();
		return R;
	}
	TMap<FString, float> N;
	N.Add(TEXT("clothing_assets_in_array"), float(Mesh->GetMeshClothingAssets().Num()));
	// The real name is HasACTIVEClothingAssets, not HasAnyClothingAssets (SkeletalMesh.h:2344),
	// and the difference between the two is the difference between "in the array" and "in use on
	// a section" -- which is precisely the distinction this whole stage turns on.
	N.Add(TEXT("has_active_clothing"), Mesh->HasActiveClothingAssets() ? 1.0f : 0.0f);

	const UClothingAssetBase* const Found = Mesh->GetSectionClothingAsset(MeshLodIndex, SectionIndex);
	N.Add(TEXT("section_resolves"), Found ? 1.0f : 0.0f);

	// ---- PER-SECTION TABLE ------------------------------------------------------------------
	// ⛔ THIS EXISTS BECAUSE CHOOSING THE SECTION IS A SILHOUETTE DECISION, AND PYTHON CANNOT
	// INFORM IT. `UChaosClothAssetSKMClothingAsset::BindToSkeletalMesh(Mesh, Lod, Section, ...)`
	// binds the cloth asset TO AN EXISTING SECTION -- it does not add one. So binding to a section
	// that currently carries BODY geometry hands that geometry to the cloth solver and the
	// character renders as cloth. Deciding which section is safe needs per-section TRIANGLE
	// COUNTS, and the LOD model is not reflected to Python at all, so a Python driver cannot
	// measure it and would have to guess from a material list.
	//
	// Reading it here is exact: FSkelMeshSection carries the material slot name, and its triangle
	// count is the sum of the section's triangles (SkeletalMeshLODModel.h, FSkelMeshSection), which
	// is what actually gets handed to the solver. A section reporting 0 triangles is provably free
	// of body geometry, and that is the only evidence a "bind here" decision should be made on.
#if WITH_EDITOR
	if (FSkeletalMeshModel* const Imported = Mesh->GetImportedModel())
	{
		N.Add(TEXT("lod_models"), float(Imported->LODModels.Num()));
		if (Imported->LODModels.IsValidIndex(MeshLodIndex))
		{
			const FSkeletalMeshLODModel& LOD = Imported->LODModels[MeshLodIndex];
			N.Add(TEXT("sections_in_lod"), float(LOD.Sections.Num()));
			int32 FreeSections = 0;
			int32 AlreadyBound = 0;
			FString Row;
			for (int32 i = 0; i < LOD.Sections.Num(); ++i)
			{
				const FSkelMeshSection& S = LOD.Sections[i];
				// `NumTriangles`, not a `Triangles` array: SkeletalMeshLODModel.h:30-31 declares
				// "The number of triangles in this section" as a uint32. A first draft summed an
				// index array that this struct does not have (C2039), which is the same class of
				// mistake as treating FClothingSet as a real type -- assuming a shape from a
				// neighbouring engine version instead of reading the header.
				// And `MaterialIndex`, a uint16, not a name: the material NAME lives on the LOD's
				// section-info map, not on the section (SkeletalMeshLODModel.h:24-25).
				const int32 Tris = int32(S.NumTriangles);
				const bool bFree = (Tris == 0);
				const bool bBound = S.HasClothingData();
				if (bFree) { ++FreeSections; }
				if (bBound) { ++AlreadyBound; }
				// The rows go in Notes, not Numbers: Numbers is TMap<FString,float> keyed by a
				// stable name, and a per-section row has no stable name to key on -- inventing
				// "section_0" here would make the receipt look machine-parseable when the only
				// honest way to read a row is in order.
				Row += FString::Printf(TEXT("[%d mat=%d tris=%d verts=%d%s%s] "),
					i, int32(S.MaterialIndex), Tris, S.GetNumVertices(),
					bFree ? TEXT(" FREE") : TEXT(""),
					bBound ? TEXT(" BOUND") : TEXT(""));
			}
			N.Add(TEXT("sections_with_zero_tris"), float(FreeSections));
			N.Add(TEXT("sections_already_bound"), float(AlreadyBound));
			Pass(R, TEXT("section_table"), N, Row);
		}
		else
		{
			Fail(R, FString::Printf(TEXT("LOD %d is out of range; the mesh has %d LODs"),
				MeshLodIndex, Imported->LODModels.Num()));
		}
	}
	else
	{
		N.Add(TEXT("lod_models"), 0.0f);
		Fail(R, TEXT("the mesh has no imported model, so it has no sections and no cloth can bind"));
	}
#else // !WITH_EDITOR
	// ⛔ A PACKAGED BUILD HAS NO IMPORTED MODEL TO READ, AND THAT IS NOT A DEFECT.
	// USkeletalMesh::GetImportedModel() and FSkeletalMeshModel / FSkeletalMeshLODModel /
	// FSkelMeshSection are editor-only DATA -- the same gate this file already documents for the
	// authoring stage. A shipped build has no cooked source model, so the per-section triangle table
	// (which exists to choose a SAFE SECTION TO BIND AT AUTHORING TIME) cannot be produced here.
	// Record the absence as -1, not 0: 0 is a real answer ("the mesh has no imported model") and
	// conflating the two would make a shipping run look like a binding defect that does not exist.
	// The stage still passes with its reason attached, because every other number in this census
	// (clothing array, HasActiveClothingAssets, the resolved section) IS runtime-readable and is
	// reported above.
	N.Add(TEXT("lod_models"), -1.0f);
	Pass(R, TEXT("section_table"), N,
	     TEXT("not readable in a non-editor build: GetImportedModel/FSkeletalMeshModel are "
	          "WITH_EDITORONLY_DATA. Run this census in the editor for the per-section table."));
#endif // WITH_EDITOR

	if (Found)
	{
		// Cast, not a direct call: GetNumClothSimulationModels() is on UChaosClothAssetBase
		// (ClothAsset.h:169), not on the abstract UClothingAssetBase (ClothingAssetBase.h:26,
		// `UCLASS(Abstract, MinimalAPI)` carrying only Bind/Unbind/GetAssetGuid). A null cast
		// reports -1 rather than 0, because 0 is the very value being looked for.
		const UChaosClothAssetSKMClothingAsset* const AsWrapper =
			Cast<UChaosClothAssetSKMClothingAsset>(Found);
		const UChaosClothAssetBase* const Inner = AsWrapper ? AsWrapper->GetAsset() : nullptr;
		N.Add(TEXT("resolved_is_wrapper"), AsWrapper ? 1.0f : 0.0f);
		N.Add(TEXT("inner_asset_is_chaos"), Cast<UChaosClothAsset>(Inner) ? 1.0f : 0.0f);
		const int32 SimModels = Cast<UChaosClothAsset>(Inner)
			? Cast<UChaosClothAsset>(Inner)->GetNumClothSimulationModels() : -1;
		N.Add(TEXT("inner_sim_models"), float(SimModels));
		Pass(R, TEXT("binding"), N, FString::Printf(
			TEXT("LOD %d section %d -> wrapper %s -> %s (%d sim model(s))"),
			MeshLodIndex, SectionIndex, *Found->GetName(),
			Inner ? *Inner->GetName() : TEXT("(null)"), SimModels));
	}
	else
	{
		// NOT a failure. A census that cannot report "unbound" cannot report "bound" either, and
		// this is the before/after measurement BindClothAssetToSection is compared against.
		Pass(R, TEXT("binding"), N, FString::Printf(
			TEXT("LOD %d section %d -> UNBOUND"), MeshLodIndex, SectionIndex));
	}

	// ---- the MAPPING the render deformer consumes -------------------------------------------
	// ⛔ THIS IS THE ONE STRUCTURE THAT SITS BETWEEN A HEALTHY SIMULATION AND A TORN PICTURE, AND
	// IT WAS THE LAST THING MEASURED. Everything upstream is clean: the asset's rest sheet is
	// 71.25 x 47.23 x 131.29 cm (w212) and the SIMULATED particles measure 144.14 x 70.40 x
	// 133.69 cm at runtime (w215, `MeasureClothSimulation`) -- i.e. the solver is NOT exploding,
	// which is why every solver-side lever from w203 to w214 was inert. The picture still tears.
	//
	// What is left is `FSkelMeshSection::ClothMappingDataLODs`, the wrap-deformer data that turns
	// simulated sim-mesh positions into SKM section vertices. Its contract is in
	// SkeletalMeshTypes.h:94-131, and it has three ways to produce metre-scale blades with no
	// warning at all -- all of which are visible in the numbers below:
	//
	//   * length mismatch -- the deformer indexes one entry per SECTION VERTEX. An array shorter
	//     than `GetNumVertices()` means uninitialised reads, i.e. arbitrary positions.
	//   * `SourceMeshVertIndices[3] == 0xffff` means "use no simulation, skin normally"
	//     (SkeletalMeshTypes.h:107-110). A large count of those is a section that is half-skinned
	//     and half-simulated, and the seams between the halves are the blades.
	//   * `SourceMeshVertIndices[0..2]` outside the sim mesh's vertex count, or a non-finite
	//     barycentric offset, makes the deformer read another buffer's memory.
	//
	// Report, never gate: this stage exists to be quoted in a receipt, and a FAIL here on a
	// section that renders correctly would teach the next reader to ignore the gate.
#if WITH_EDITOR
	if (FSkeletalMeshModel* const ImportedModel = Mesh->GetImportedModel())
	{
		if (ImportedModel->LODModels.IsValidIndex(MeshLodIndex) &&
			ImportedModel->LODModels[MeshLodIndex].Sections.IsValidIndex(SectionIndex))
		{
			const FSkelMeshSection& S = ImportedModel->LODModels[MeshLodIndex].Sections[SectionIndex];
			TMap<FString, float> M;
			M.Add(TEXT("verts"), float(S.GetNumVertices()));
			M.Add(TEXT("mapping_lods"), float(S.ClothMappingDataLODs.Num()));
			const int32 MappingLen = S.ClothMappingDataLODs.Num() > 0
				? S.ClothMappingDataLODs[0].Num() : 0;
			M.Add(TEXT("mapping_len"), float(MappingLen));

			int32 NoSim = 0;         // SourceMeshVertIndices[3] == 0xffff -> skinned, not simulated
			int32 ZeroTri = 0;       // all three indices == 0xffff
			int32 ZeroWeight = 0;    // Weight <= 0
			int32 WeirdWeight = 0;   // Weight outside (0, 1]
			int32 NonFinite = 0;     // any non-finite barycentric component
			int32 MaxIndex = -1;
			float MinWeight = TNumericLimits<float>::Max();
			float MaxWeight = -TNumericLimits<float>::Max();
			FString Sample;
			for (int32 i = 0; i < MappingLen; ++i)
			{
				const FMeshToMeshVertData& Data = S.ClothMappingDataLODs[0][i];
				if (Data.SourceMeshVertIndices[3] == 0xffff) { ++NoSim; }
				if (Data.SourceMeshVertIndices[0] == 0xffff &&
					Data.SourceMeshVertIndices[1] == 0xffff &&
					Data.SourceMeshVertIndices[2] == 0xffff) { ++ZeroTri; }
				for (int32 k = 0; k < 3; ++k)
				{
					if (Data.SourceMeshVertIndices[k] != 0xffff)
					{
						MaxIndex = FMath::Max(MaxIndex, int32(Data.SourceMeshVertIndices[k]));
					}
				}
				if (Data.Weight <= 0.0f) { ++ZeroWeight; }
				if (Data.Weight > 1.0f + KINDA_SMALL_NUMBER) { ++WeirdWeight; }
				MinWeight = FMath::Min(MinWeight, Data.Weight);
				MaxWeight = FMath::Max(MaxWeight, Data.Weight);
				const FVector4f& P = Data.PositionBaryCoordsAndDist;
				if (!FMath::IsFinite(P.X) || !FMath::IsFinite(P.Y) ||
					!FMath::IsFinite(P.Z) || !FMath::IsFinite(P.W)) { ++NonFinite; }
				if (i < 3)
				{
					Sample += FString::Printf(TEXT("[%d tri=%u,%u,%u w=%.3f pos=(%.2f,%.2f,%.2f,%.2f)] "), i,
						unsigned(Data.SourceMeshVertIndices[0]), unsigned(Data.SourceMeshVertIndices[1]),
						unsigned(Data.SourceMeshVertIndices[2]), Data.Weight,
						P.X, P.Y, P.Z, P.W);
				}
			}
			M.Add(TEXT("no_sim_entries"), float(NoSim));
			M.Add(TEXT("zero_tri_entries"), float(ZeroTri));
			M.Add(TEXT("zero_weight_entries"), float(ZeroWeight));
			M.Add(TEXT("weight_above_one"), float(WeirdWeight));
			M.Add(TEXT("non_finite"), float(NonFinite));
			M.Add(TEXT("max_sim_index"), float(MaxIndex));
			if (MappingLen > 0)
			{
				M.Add(TEXT("weight_min"), MinWeight);
				M.Add(TEXT("weight_max"), MaxWeight);
			}
			Pass(R, TEXT("mapping"), M, FString::Printf(
				TEXT("len=%d of %d verts | no_sim=%d zero_tri=%d zero_w=%d w>1=%d nonfinite=%d "
				     "max_index=%d | %s"),
				MappingLen, S.GetNumVertices(), NoSim, ZeroTri, ZeroWeight, WeirdWeight,
				NonFinite, MaxIndex, *Sample));
		}
	}
#endif

	R.bPassed = R.Failures.IsEmpty();
	return R;
}

// ---- the runtime measurement the asset-side instruments could not make ----------------------
// Header doc carries the full derivation. The short version: every asset-side number is clean,
// every component-side lever is inert, and the picture still tears -- so the next number has to
// come from the SIMULATION, not from the data it was built from.
FString UGNClothAuthorLibrary::MeasureClothSimulation(
	USkeletalMeshComponent* MeshComponent, const int32 SampleCap)
{
	if (MeshComponent == nullptr)
	{
		return TEXT("component=null");
	}
	const USkeletalMesh* const Mesh = MeshComponent->GetSkeletalMeshAsset();
	if (Mesh == nullptr)
	{
		return TEXT("mesh=null");
	}

	// `bDisableClothSimulation` and `ClothBlendWeight` are reported because both DESTROY the
	// meaning of the number: with simulation off the buffer is stale, and with blend weight 0
	// the render path ignores it entirely (SkeletalMeshComponentPhysics.cpp:2635-2636). A span
	// read in either state is not a measurement of the simulation.
	FString Out = FString::Printf(
		TEXT("sim_disabled=%d blend_weight=%.3f assets=%d"),
		MeshComponent->bDisableClothSimulation ? 1 : 0, MeshComponent->ClothBlendWeight,
		Mesh->GetMeshClothingAssets().Num());

	const FTransform& ComponentToWorld = MeshComponent->GetComponentTransform();

	const TArray<UClothingAssetBase*>& Assets = Mesh->GetMeshClothingAssets();
	for (int32 AssetIndex = 0; AssetIndex < Assets.Num(); ++AssetIndex)
	{
		const UClothingAssetBase* const Asset = Assets[AssetIndex];
		if (Asset == nullptr)
		{
			Out += FString::Printf(TEXT("\nasset[%d] null"), AssetIndex);
			continue;
		}

		const FGuid Guid = Asset->GetAssetGuid();
		int32 Found = 0;
		int32 MissStreak = 0;
		FBox WorldBox(ForceInit);
		// The buffer arrives in component space (measured, w217) -- no inverse transform is taken
		// here on purpose, because doing so was the error that produced a phantom 18 m offset.

		FString FirstRaw;
		for (int32 Index = 0; Index < SampleCap && MissStreak < 64; ++Index)
		{
			FVector WorldPos;
			if (!MeshComponent->GetClothSimulatedPosition_GameThread(Guid, Index, WorldPos))
			{
				++MissStreak;
				continue;
			}
			MissStreak = 0;
			if (Found < 3)
			{
				FirstRaw += FString::Printf(TEXT("[%d=(%.1f,%.1f,%.1f)] "), Index,
					WorldPos.X, WorldPos.Y, WorldPos.Z);
			}
			++Found;
			WorldBox += WorldPos;
		}

		if (Found == 0)
		{
			// NOT zero-length geometry -- an unpopulated buffer. The distinction matters: this
			// read is empty before the first cloth tick completes, so a zero here on frame 1 is
			// a harness error, not a finding.
			Out += FString::Printf(TEXT("\nasset[%d] %s count=0 (no simulated positions: buffer empty)"),
			                       AssetIndex, *Asset->GetName());
			continue;
		}

		// ⛔ THE SPACE WAS MEASURED, NOT ASSUMED, AND THE FIRST ASSUMPTION WAS WRONG. I labelled this
		// buffer "world" and inverse-transformed it to get component space; the resulting box sat
		// 3 708 cm from the component and read as an 18 m displacement (w215), which looked like a
		// reference-frame defect. It is not one. `GetClothSimulatedPosition_GameThread`
		// (SkeletalMeshComponentPhysics.cpp:3794-3818) returns `ActorData->Positions[i]` VERBATIM,
		// and that buffer is COMPONENT SPACE: the actor sat at (-805.7, 3662.2, 113.7) while the
		// buffer reported x -28.4..30.1, i.e. within a metre of the component origin (w217). The
		// "18 m" was my inverse transform applied to data that was already local.
		//
		// So the box below is reported in the space it arrives in, labelled `buf_`, and the world
		// box is the FORWARD transform of it -- the direction that cannot double-count. The two
		// numbers that matter are the SHEET's extent (does it explode) and its offset from the
		// authored rest box (12.728..144.015 in z, w212: does it hang where it was built).
		const FBox WorldBoxTransformed = WorldBox.TransformBy(ComponentToWorld);
		const FVector BufSpan = WorldBox.GetSize();
		const FVector CompLoc = ComponentToWorld.GetLocation();
		const FVector BufCenter = WorldBox.GetCenter();
		Out += FString::Printf(
			TEXT("\nasset[%d] %s count=%d comp_loc=(%.1f,%.1f,%.1f) buf_min=(%.2f,%.2f,%.2f) ")
			TEXT("buf_max=(%.2f,%.2f,%.2f) buf_center=(%.2f,%.2f,%.2f) buf_span=(%.2f,%.2f,%.2f) ")
			TEXT("world_center=(%.1f,%.1f,%.1f) raw=%s"),
			AssetIndex, *Asset->GetName(), Found,
			CompLoc.X, CompLoc.Y, CompLoc.Z,
			WorldBox.Min.X, WorldBox.Min.Y, WorldBox.Min.Z,
			WorldBox.Max.X, WorldBox.Max.Y, WorldBox.Max.Z,
			BufCenter.X, BufCenter.Y, BufCenter.Z,
			BufSpan.X, BufSpan.Y, BufSpan.Z,
			WorldBoxTransformed.GetCenter().X, WorldBoxTransformed.GetCenter().Y,
			WorldBoxTransformed.GetCenter().Z, *FirstRaw);
	}
	return Out;
}
