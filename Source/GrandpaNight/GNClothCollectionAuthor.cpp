// GNClothCollectionAuthor.cpp -- IN THE MODULE as of 2026-10-03.
// Header and the full evidence: GNClothCollectionAuthor.h
// Report: E:\GNight\Research\chaos_cloth_2026-10-01.md
//
// ⛔ D4 IS NOT FIXED AND THE ENGINE SILENTLY REPAIRS IT. Every green test below is compatible
// with a cloak bound to the SKELETON ROOT at weight 1.0. The full chain and its line numbers
// are at the top of GNClothCollectionAuthor.h. Do not record outcome #9 as delivered on a
// green build.
//
// Every engine citation below was read out of
//   C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\ChaosClothAsset\Source
// on 2026-10-01, and is quoted at the line it was read from.

#include "GNClothCollectionAuthor.h"

#include "GeometryCollection/ManagedArrayCollection.h"
#include "ChaosClothAsset/ClothAsset.h"
#include "ChaosClothAsset/ClothComponent.h"
#include "ChaosClothAsset/CollectionClothFacade.h"
#include "ChaosClothAsset/CollectionClothFabricFacade.h"
#include "ChaosClothAsset/CollectionClothSimPatternFacade.h"
#include "Engine/SkeletalMesh.h"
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
#include "Misc/PackageName.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Rendering/SkeletalMeshRenderData.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"

// ---- D4: the position-based skin-weight transfer -------------------------------------
// This include set is copied from the engine's own caller, and deliberately so -- the node
// that does this exact job compiles in this same build, so nothing here is guesswork:
//   TransferSkinWeightsNode.cpp:20  "Operations/TransferBoneWeights.h"
//   TransferSkinWeightsNode.cpp:11  "DynamicMesh/DynamicMesh3.h"
//   TransferSkinWeightsNode.cpp:23  "SkeletalMeshAttributes.h"
//   TransferSkinWeightsNode.cpp:28  "SkeletalMeshLODRenderDataToDynamicMesh.h"
//   TransferSkinWeightsNode.cpp:25  "BoneWeights.h"
#include "DynamicMesh/DynamicMesh3.h"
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
		UE_LOG(LogGNClothAuthor, Display, TEXT("[GNCloth] PASS %s (%d numbers) %s"),
		       *Stage, Nums.Num(), *Notes);
	}

	/** An empty stage is a failure. A stage that reports nothing is how the settings page
	 *  shipped with one row, so every stage carries a verdict whether or not it worked. */
	static void Empty(FGNClothAuthorResult& R, const FString& Stage, const FString& Why)
	{
		FGNClothAuthorStage S;
		S.Stage = Stage;
		S.bPassed = false;
		S.Notes = Why;
		R.Stages.Add(S);
		Fail(R, FString::Printf(TEXT("stage '%s' produced nothing: %s"), *Stage, *Why));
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
	 * The project-side mirror of ClothAsset.cpp:43-67 HasValidSkinweights, PLUS the
	 * degenerate-root case that HasValidSkinweights is happy to accept.
	 *
	 * WHY IT HAS TO EXIST TWICE. HasValidSkinweights is `static` inside
	 * `namespace UE::Chaos::ClothAsset::Private` in ClothAsset.cpp:41-67, so it cannot be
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
		int32 RenderVerts = 0;
		int32 RenderEmptyEntries = 0;
		int32 RenderDegenerateRoot = 0;
		/** Distinct bones the cloak actually touched, in name form, for the receipt. */
		TSet<FString> BonesObserved;

		/**
		 * True only when the cloak is genuinely skinned. Every clause names the defect it
		 * rejects, because "weights look odd" is not a finding a reader can act on.
		 */
		bool IsClean() const
		{
			// Skinned to NOTHING. The D4 state: Pat.Initialize sized the arrays and left one
			// EMPTY entry per vertex, so every loop above is vacuous and SimVerts can be 4,586.
			if (SimVerts > 0 && SimSkinnedToNonZeroBone == 0)
			{
				return false;
			}
			if (SimEmptyEntries > 0 || SimOutOfSkeleton > 0 || SimOverInfluence > 0 ||
			    SimBadWeightSum > 0)
			{
				return false;
			}
			// Render is validated separately by ClothAsset.cpp:220 the same way, so a render
			// group that exists but is unskinned is just as broken as a sim group that is.
			if (RenderVerts > 0 && (RenderEmptyEntries > 0 || RenderDegenerateRoot > 0))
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
			return FString::Printf(
				TEXT("sim_verts=%d sim_empty=%d sim_degenerate_root=%d sim_out_of_skeleton=%d ")
				TEXT("sim_bad_weight_sum=%d sim_over_%d_influences=%d sim_skinned_to_nonzero=%d ")
				TEXT("render_verts=%d render_empty=%d render_degenerate_root=%d bones=[%s]"),
				SimVerts, SimEmptyEntries, SimDegenerateRoot, SimOutOfSkeleton,
				SimBadWeightSum, MaxClothInfluences, SimOverInfluence,
				SimSkinnedToNonZeroBone, RenderVerts, RenderEmptyEntries, RenderDegenerateRoot,
				*FString::Join(Sorted, TEXT(",")));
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
			// ClothAsset.cpp:50 `check`s these agree. Audit rather than check, because a
			// check in a shipped asset takes the process down and tells you nothing about
			// which collection was wrong; a mismatch leaves SimSkinnedToNonZeroBone at 0,
			// which IsClean() already rejects.
			const int32 SimStride = FMath::Min3(NumSim, SimIndices.Num(), SimWeights.Num());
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
				for (int32 Influence = 0; Influence < Indices.Num(); ++Influence)
				{
					const int32 BoneIndex = Indices[Influence];
					Sum += Weights[Influence];
					// ReferenceSkeleton.h:361 IsValidIndex. Also what ClothAsset.cpp:59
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
					Out.BonesObserved.Add(RefSkeleton.GetRawRefBoneInfo()[BoneIndex].Name.ToString());
					if (BoneIndex != 0)
					{
						++Out.SimSkinnedToNonZeroBone;
					}
				}
				if (bAllInSkeleton && !FMath::IsNearlyEqual(Sum, 1.0f, WeightSumTolerance))
				{
					++Out.SimBadWeightSum;
				}
			}

			// ---- render group -------------------------------------------------------------
			// Only if one exists. ClothAsset.cpp:220 runs HasValidSkinweights on the render
			// group unconditionally, but its loop at :51 never executes when the arrays are
			// zero-length, so an ABSENT render group is vacuously valid and must not be
			// reported as a defect. A render group that exists and is unskinned is a defect,
			// and the counts below say which case this is.
			const int32 NumRender = F.GetNumRenderVertices();
			const TConstArrayView<TArray<int32>> RenderIndices = F.GetRenderBoneIndices();
			const TConstArrayView<TArray<float>> RenderWeights = F.GetRenderBoneWeights();
			Out.RenderVerts += NumRender;
			const int32 RenderStride = FMath::Min3(NumRender, RenderIndices.Num(), RenderWeights.Num());
			for (int32 VertexIndex = 0; VertexIndex < RenderStride; ++VertexIndex)
			{
				const TArray<int32>& Indices = RenderIndices[VertexIndex];
				const TArray<float>& Weights = RenderWeights[VertexIndex];
				if (Indices.IsEmpty() || Weights.IsEmpty())
				{
					++Out.RenderEmptyEntries;
					continue;
				}
				if (IsRootBoneBinding(Indices, Weights))
				{
					++Out.RenderDegenerateRoot;
				}
			}
		}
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
		if (const FSkeletalMeshRenderData* RenderData = Mesh->GetResourceForRendering())
		{
			if (RenderData->LODRenderData.IsValidIndex(0))
			{
				FSkeletalMeshLODRenderDataToDynamicMesh::ConversionOptions Opts;
				Opts.bWantUVs = false;
				Opts.bWantVertexColors = false;
				Opts.bWantMaterialIDs = false;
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
			OutError = TEXT("FTransferBoneWeights::Validate() failed, so no weights were "
			                "written. This is checked rather than ignored because an unvalidated "
			                "operator produces an EMPTY array per vertex -- which is the defect.");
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
		// The render mesh is UNWELDED -- ClothGeometryTools.cpp:620-621 indexes it through
		// SimVertex3DLookup, so render vertex i is NOT sim vertex i. Transferring by position
		// (TransferSkinWeightsNode.cpp:790-808) sidesteps the lookup entirely and is correct
		// for an unwelded topology for exactly the reason the sim path is.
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
				// Reported, not fatal: a render group with the wrong stride is the engine's
				// own HasValidRenderData() to complain about, and ClothAsset.cpp:220 treats a
				// zero-length render array as vacuously valid.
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
}  // namespace GNClothAuthorPrivate

FGNClothAuthorResult UGNClothAuthorLibrary::CensusClothAsset(const FString& AssetPath)
{
	using namespace GNClothAuthorPrivate;
	FGNClothAuthorResult R;
	R.AssetPath = AssetPath;

	UObject* Raw = LoadObject<UObject>(nullptr, *AssetPath);
	if (!Raw)
	{
		Empty(R, TEXT("load"), FString::Printf(TEXT("%s did not load"), *AssetPath));
		return R;
	}
	{
		TMap<FString, float> N;
		N.Add(TEXT("is_chaos_cloth_asset"), 0.0f);
		Pass(R, TEXT("load"), N, AssetPath);
	}

	// The check that matters. A UChaosClothAsset with zero simulation models is an empty
	// shell: it saves, it opens, and it renders nothing. ClothAsset.h:169-172 --
	//   GetNumClothSimulationModels() const
	//   { return ClothSimulationModel.IsValid() ? 1 : 0; }
	UChaosClothAsset* Asset = Cast<UChaosClothAsset>(Raw);
	if (!Asset)
	{
		TMap<FString, float> N;
		N.Add(TEXT("num_simulation_models"), -1.0f);
		Pass(R, TEXT("cast"), N,
		     FString::Printf(TEXT("%s is %s, NOT a UChaosClothAsset. GN_Cloth.uasset is a "
		                          "UMaterialInterface -- that mistake is already in Content."),
		                     *Raw->GetClass()->GetName(), *AssetPath));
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

	// ---- [6] tethers from the pin mask ---------------------------------------------------
	// A pin in 5.8 is a TETHER, not a flag:
	//   ClothCollectionAttribute.h:76  TetherKinematicIndex
	//   ClothCollectionAttribute.h:77  TetherReferenceLength
	//   CollectionClothFacade.h:337/:338   GetTetherKinematicIndex / GetTetherReferenceLength
	//   ClothCollection.h:23  MaxNumTetherAttachments = 4
	// KinematicIndex >= 0 means "attach this vertex to a kinematic (pinned) position";
	// ReferenceLength is the maximum distance it may travel, 0 == hard pin.
	TArrayView<TArray<int32>> TetherIdx = Cloth.GetTetherKinematicIndex();
	TArrayView<TArray<float>> TetherLen = Cloth.GetTetherReferenceLength();
	{
		const int32 Need = Cloth.GetNumSimVertices3D();
		if (TetherIdx.Num() < Need || TetherLen.Num() < Need)
		{
			Empty(R, TEXT("tethers"),
			      FString::Printf(TEXT("tether arrays are %d/%d, need at least %d"),
			                      TetherIdx.Num(), TetherLen.Num(), Need));
			Failures = R.Failures;
			return R;
		}
		const TArrayView<float> Pin = Cloth.GetWeightMap(WeightMapPin);
		const TArrayView<float> MaxD = Cloth.GetWeightMap(WeightMapMaxDistance);
		int32 NumTethers = 0;
		for (int32 i = 0; i < Need; ++i)
		{
			if (Pin[i] <= 0.0f)
			{
				TetherIdx[i].Reset();
				TetherLen[i].Reset();
				continue;
			}
			// One attachment per sim vertex. The first anchor is the skinned position of the
			// same vertex (self-tether), which is what makes a partially-weighted pin: the
			// fraction of Pin[i] is how much of the pin it takes.
			TetherIdx[i].Reset();
			TetherLen[i].Reset();
			TetherIdx[i].Add(i);
			TetherLen[i].Add(MaxD[i] * 100.0f * (1.0f - Pin[i]));
			++NumTethers;
		}
		TMap<FString, float> N;
		N.Add(TEXT("tethers"), float(NumTethers));
		// ClothCollection.h:23  static constexpr int8 MaxNumTetherAttachments = 4;
		// That header is under ChaosClothAsset/Private, so the constant cannot be named from
		// a game module. One attachment per vertex is well inside it, and the value is
		// recorded here so a future reader knows the limit was checked, not assumed.
		N.Add(TEXT("max_num_attachments"), 4.0f);
		Pass(R, TEXT("tethers"), N,
		     FString::Printf(TEXT("MaxDistance 0 == hard pin; grows to %.1f cm at the hem"),
		                      GClothSimSheetCache.HemMaxDistanceCm));
		if (NumTethers < 8)
		{
			Fail(R, FString::Printf(TEXT("only %d tethers. Fewer than 8 means the pin band "
			                             "did not survive; the cloak is unpinned."),
			                        NumTethers));
		}
	}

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
	//   ClothAsset.cpp:43-67           HasValidSkinweights returns false on
	//                                    `!BoneIndices[Index].Num()`.
	//   ClothAsset.cpp:552             ensureAlwaysMsgf fires.
	//   ClothAsset.cpp:554             BindMeshToRootBone.
	//   ClothGeometryTools.cpp:839-840 whose whole body is
	//                                    BoneIndices[i] = { 0 }; BoneWeights[i] = { 1.0f };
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

	TArray<TSharedRef<const FManagedArrayCollection>> Colls;
	Colls.Add(Collection);
	Asset->SetClothCollections(MoveTemp(Colls), /*bReregisterComponents*/ false);

	// ---- [7.6] READ THE WEIGHTS BACK OFF THE ASSET, and refuse to save a root-bound cloak --
	// THIS IS THE GUARD AGAINST BOTH WRITE SITES, and it exists because the build-time fix
	// alone is not sufficient. Two engine sites can overwrite what was just written:
	//
	//   WRITE SITE 1, live, in memory. ClothAsset.cpp:550-555 runs INSIDE
	//   SetClothCollections above. If HasValidSkinweights is false -- including for the
	//   RENDER group, :551 -- :552 fires an ensure and :554 calls BindMeshToRootBone. So
	//   verifying only the arrays I wrote proves nothing: this read is of the ASSET, after
	//   the engine has had its turn with it.
	//
	//   WRITE SITE 2, on load, and it is the one that survives a rebuild.
	//   UChaosClothAsset::Serialize, ClothAsset.cpp:188, and inside it :211-232:
	//       if (Ar.CustomVer(FFortniteMainBranchObjectVersion::GUID)
	//             < FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation)
	//       { ... :223 MakeShared a COPY ... :224 BindMeshToRootBone(NewClothCollection)
	//         ... :225 ClothCollection = MoveTemp(NewClothCollection); }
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
	//       5.8.3 engine at the line below, so its container is stamped with this engine's
	//       LATEST version, which is >= 198 by construction and the :211 test is false.
	//     * Therefore write site 2 cannot fire on this asset. That is an argument, not a
	//       measurement -- which is exactly why the OBSERVATION below exists.
	//     * MEASURE IT, do not argue it: ClothAsset.cpp:227-228 emit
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
				TEXT("D4 readback FAILED -- refusing to save. %s. ClothAsset.cpp:552-554 (this ")
				TEXT("call) or :211-232 (on the next load) rebound the cloak to bone 0, whose ")
				TEXT("body is `BoneIndices[i]={0}; BoneWeights[i]={1.0f};` at ")
				TEXT("ClothGeometryTools.cpp:839-840."),
				*Audit.Describe()));
		}
	}

	FText ErrorText;
	FText VerboseText;
	Asset->Build(ConstColls(Asset), nullptr, &ErrorText, &VerboseText);
	{
		TMap<FString, float> N;
		N.Add(TEXT("num_simulation_models"), float(Asset->GetNumClothSimulationModels()));
		N.Add(TEXT("error_text_len"), float(ErrorText.ToString().Len()));
		Pass(R, TEXT("build"), N, ErrorText.ToString());
	}
	if (!ErrorText.IsEmpty())
	{
		Fail(R, FString::Printf(TEXT("UChaosClothAsset::Build reported: %s"),
		                        *ErrorText.ToString()));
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
		Pass(R, TEXT("save"), N, Pkg);
		if (!bSaved)
		{
			Fail(R, FString::Printf(TEXT("SavePackage(%s) failed"), *Pkg));
		}
	}

	R.bPassed = R.Failures.IsEmpty();
	Failures = R.Failures;
	return R;
}

// =====================================================================================
// ImportClothSimSheet -- the body UHT's thunk was calling and could not find.
//
// WHY THIS NEEDS A BODY AT ALL, and not a `return false` on one line
//   It is declared UFUNCTION(BlueprintCallable) at GNClothCollectionAuthor.h:210-215. UHT
//   emits a static exec wrapper that calls the function by name, so a declaration with no
//   definition is not a dead branch -- it is an unresolved external at LINK, and the whole
//   game module fails to link, taking every other test in the project with it.
//
// HONEST SCOPE -- THIS IS THE MINIMUM, NOT THE FULL DECODE
//   The full decode needs an FBX import through Interchange (UAssetImportTask /
//   UInterchangeManager, editor-only) to obtain the sim mesh's VERTEX ORDER and its
//   LayerElementColor, plus FFileHelper for the pin sidecar, and it must fill all seven
//   FGNClothSimSheet fields including ColourVertexIndex. None of that can be exercised or
//   even compiled-and-run without the editor, which this lane does not hold.
//
//   So this body does the half that CAN be done without an import -- it proves both source
//   files are present and non-empty on THIS machine, and reports their measured sizes --
//   and then refuses, by name, with the reason. It does NOT fake success and it does NOT
//   half-fill GClothSimSheetCache. A partially filled sheet is the one outcome strictly
//   worse than an empty one: the gates in AuthorClothAsset now require Positions2D, Normals
//   and ColourVertexIndex to be exactly Vertices long, so a partial fill is REJECTED rather
//   than read out of bounds. That gate is the reason this can honestly be a stub.
// =====================================================================================
bool UGNClothAuthorLibrary::ImportClothSimSheet(
	const FString& FbxPath, const FString& JsonPath, FString& Failures)
{
	FString Notes;
	// AuthorClothAsset and CensusClothAsset both ASSIGN to Failures rather than append, and
	// a Blueprint caller can hand the same variable in twice. Clear it first so this function
	// cannot report a previous call's failures as its own.
	Failures.Reset();
	auto Require = [&Notes, &Failures](const FString& Label, const FString& Path)
	{
		const int64 Bytes = IFileManager::Get().FileSize(*Path);
		if (Bytes <= 0)
		{
			Failures += FString::Printf(
				TEXT("%s is missing or empty at '%s' (FileSize reports %lld). "),
				*Label, *Path, static_cast<long long>(Bytes));
			return false;
		}
		Notes += FString::Printf(TEXT("%s=%lld bytes "), *Label,
		                         static_cast<long long>(Bytes));
		return true;
	};

	// The cache is a process-global that is never reset, so a failed import must not leave
	// a previous run's sheet in place for AuthorClothAsset to pick up as if it were fresh.
	GClothSimSheetCache.Reset();

	const bool bFbx = Require(TEXT("fbx"), FbxPath);
	const bool bJson = Require(TEXT("sidecar"), JsonPath);

	Failures += FString::Printf(
		TEXT("ImportClothSimSheet is NOT IMPLEMENTED: it needs an editor-only Interchange "
		     "FBX import (scale 1.0, fresh asset name) to read the sim mesh's vertex order "
		     "and LayerElementColor, plus the pin sidecar. It will fill all seven "
		     "FGNClothSimSheet fields including ColourVertexIndex and only then assign "
		     "GClothSimSheetCache. Sources located: fbx=%s sidecar=%s. Measured on disk "
		     "right now: %s"
		     "Until it is written, AuthorClothAsset() fails at the 'pattern' stage by design "
		     "-- that failure is correct behaviour, not a regression. Do not work around it "
		     "by filling GClothSimSheetCache by hand: a sheet without ColourVertexIndex "
		     "cannot build the weight maps, and AuthorClothAsset now rejects a short one."),
		bFbx ? TEXT("found") : TEXT("MISSING"),
		bJson ? TEXT("found") : TEXT("MISSING"),
		// `*Notes`, because Notes is an FString and the format checker deduces
		// arguments BY VALUE (FormatStringSan.h:84, std::decay_t<Ts>...). An FString
		// deduced by value stays an FString, which does not satisfy `%s` - it
		// reports "'%s' expects character pointer but got character". FString's
		// operator* returns const TCHAR* by value, so dereferencing here is what
		// turns it into the pointer the specifier wants.
		*Notes);

	UE_LOG(LogGNClothAuthor, Error, TEXT("[GNCloth] ImportClothSimSheet(%s, %s): %s"),
	       *FbxPath, *JsonPath, *Failures);
	return false;
}
