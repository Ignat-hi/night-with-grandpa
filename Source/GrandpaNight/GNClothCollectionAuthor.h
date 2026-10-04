// GNClothCollectionAuthor.h -- IN THE MODULE as of 2026-10-03. D4 fix applied 2026-10-04.
//
// ✅ D4 IS NOW FIXED IN THIS MODULE, by a POSITION-BASED skin-weight transfer written into
//   GNClothCollectionAuthor.cpp at stage [7.5], before SetClothCollections. What the fix had
//   to break, re-read against this build's engine source:
//   ManagedArrayCollection.h:36-37 requires every attribute in a group to be the same length,
//   so once Pat.Initialize sizes SimVertices3D, GetSimBoneIndices()/GetSimBoneWeights()
//   (CollectionClothFacade.h:335-336) each return ONE EMPTY ENTRY PER VERTEX.
//   ClothAsset.cpp:43 HasValidSkinweights then returns false,
//   ClothAsset.cpp:552 fires ensureAlwaysMsgf on every SetClothCollections, and
//   ClothAsset.cpp:554 calls BindMeshToRootBone, whose sim branch is
//   ClothGeometryTools.cpp:839-840:
//       BoneIndices[VertexIndex]  = { 0 };
//       BoneWeights[VertexIndex]  = { 1.0f };
//   Unfixed, the whole cloak binds to the skeleton root at weight 1.0. It drapes plausibly
//   while ignoring the spine, so a green build is NOT evidence that cloth works.
//
// ⛔ AND THE BUILD-TIME FIX ALONE WAS NOT ENOUGH -- THERE ARE TWO WRITE SITES.
//   The one above fires live, inside SetClothCollections. The SECOND is inside
//   UChaosClothAsset::Serialize (ClothAsset.cpp:188) at :211-232, which re-runs
//   BindMeshToRootBone and REPLACES the collection when the PACKAGE's recorded custom
//   version is below FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation
//   (= 198, FortniteMainBranchObjectVersions.inl:608). That one re-applies D4 on LOAD,
//   silently, after a correct fix. Two consequences, both acted on in the .cpp:
//     * stage [7.6] re-reads the weights off the ASSET after the engine has had its turn,
//       and REFUSES TO SAVE if the cloak came back degenerate -- covering write site 1;
//     * write site 2 cannot fire on an asset this module creates fresh and saves with the
//       same 5.8.3 engine, because the container is stamped with this engine's latest
//       version, which is >= 198 by construction. That is an argument, not a measurement,
//       so the receipt also tells the reader to MEASURE it: ClothAsset.cpp:227-228 log
//       "%ls had invalid simulation mesh skin weights. This asset must be resaved."
//       ZERO such lines on load is the positive proof. And
//       Tests/GNClothAssetTests.cpp::SimMeshIsSkinnedToRealBones reads the saved asset back
//       off disk, so a Serialize-time re-bind goes red rather than silent.
//
//   ⛔ WHAT THE FIX DELIBERATELY DID NOT DO: transfer by vertex INDEX. The sim verts are
//   GN_CloakCloth_sim.fbx -- 4,586 used verts, GN_CloakCloth_sim.pin.json:31 -- a STANDALONE
//   sheet sharing no vertex order with GN_Grandpa, so index i of one is meaningless for
//   index i of the other. An index-based transfer produces plausible, entirely arbitrary
//   weights, which is STRICTLY WORSE than bone 0 because it survives every count-based
//   check. See Research/cloth_d4_spec_2026-10-04.md §3.2.
//
// ⛔ The staged gate in this file STILL cannot see the contents. HasValidSimulationData() is
//   CollectionClothFacade.cpp:28-35 and reads, in full:
//
//       return IsValid() && GetNumSimPatterns() && GetNumSimVertices2D() &&
//              GetNumSimVertices3D() && GetNumSimFaces();
//
//   i.e. five COUNTS. It never looks at a bone index or a weight. THAT is why the new test
//   exists: it is the only assertion in the project that reads the arrays' contents.
//
// Part of the outcome-#9 handoff, authored 2026-10-01. See
// E:\GNight\Research\chaos_cloth_2026-10-01.md for the evidence and for why this has to be
// C++ and not a Python script.
//
// WHY C++ AND NOT PYTHON, MEASURED
//   Every write path for the data that actually makes cloth simulate is a PLAIN C++ class
//   with no UCLASS/USTRUCT, so the editor's Python API cannot reach any of it:
//
//     FCollectionClothFacade            CollectionClothFacade.h:39   (plain class)
//       .SetSolverGravity                 CollectionClothFacade.h:318
//       .SetSolverAirDamping              CollectionClothFacade.h:320
//       .SetSkeletalMeshSoftObjectPathName CollectionClothFacade.h:306
//       .AddWeightMap / .GetWeightMap     CollectionClothFacade.h:482 / :485
//       .GetTetherReferenceLength         CollectionClothFacade.h:338
//       .GetSimPattern(i)                CollectionClothFacade.h:361
//     FCollectionClothSimPatternFacade   CollectionClothSimPatternFacade.h:79
//       .Initialize(Pos2D, Pos3D, Indices, FabricIndex, Normals)
//                                        CollectionClothSimPatternFacade.h:97
//     FManagedArrayCollection            GeometryCollection/ManagedArrayCollection.h:55
//       -- also a plain struct, and the value that UChaosClothAsset::SetClothCollections
//          takes (ClothAsset.h:103) is an array of TSharedRef<FManagedArrayCollection>.
//
//   So `hasattr(unreal, 'FCollectionClothFacade')` is False and no amount of Python gets
//   there. The reachable-from-Python alternative is the runtime interactor
//   (UChaosClothAssetInteractor, ClothComponent.h:190), which is what
//   _staging/build/setup_cloak_cloth.py stage 4 already uses -- and that path writes
//   SOLVER PARAMETERS ONLY. It cannot create the sim pattern, the tethers, or the weight
//   maps. Those come from the Dataflow graph, which is also non-reflected.
//
// BUILD.cs HUNK -- APPLIED 2026-10-03, GrandpaNight.Build.cs:90-110
//       "Chaos",
//       "ChaosClothAsset",          // Plugins/ChaosClothAsset/Source/ChaosClothAsset
//       "ChaosClothAssetEngine",    // Plugins/ChaosClothAsset/Source/ChaosClothAssetEngine
//       "UnrealEd",                 // UPackage::SavePackage, FAssetToolsModule
//   });
//   "Chaos" was NOT in the brief's hunk and is here anyway, because it is not optional:
//   FManagedArrayCollection is CHAOS_API (ManagedArrayCollection.h:63) and
//   ChaosClothAsset.Build.cs:11-21 does NOT name Chaos either -- Core, CoreUObject,
//   GeometryCore, MeshConversion, ClothingSystemRuntimeCommon, RenderCore. So it does not
//   arrive transitively, and the include path for GeometryCollection/ManagedArrayCollection.h
//   comes from that module too.
//   "ChaosClothAssetEngine" is required separately from "ChaosClothAsset": they are two
//   modules sharing one include prefix, so naming only one resolves the header and then
//   fails at LINK.
//
// WHAT THIS DELIBERATELY DOES NOT DO
//   * It does not use UChaosClothAssetFactory. ClothAssetFactory.cpp:41-52 calls
//     SetDataflowFromTemplatePicker in interactive mode -- a MODAL DIALOG. A headless or
//     MCP-driven run would hang there. ClothAssetFactory.cpp:31-39 shows the non-interactive
//     branch, and :35 names the template it uses. This file sidesteps the factory entirely:
//     NewObject<UChaosClothAsset> + SetClothCollections + Build reaches the same object
//     with no dialog and no Dataflow template to instantiate.
//   * It does not touch BP_Threat.uasset, any .umap, Config/, or GN_Grandpa.uasset.
//   * It does not set any UPROPERTY on the cloth asset beyond the two that exist
//     (ClothAsset.h:245 Skeleton, :249 PhysicsAsset). There is no UPROPERTY for gravity,
//     damping, MaxDistance or self-collision -- they are collection attributes, and a
//     setattr onto the asset would have been a silent no-op.
//
// USAGE (Phase B, inside the editor, once the Build.cs hunk is applied and built)
//     UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject \
//         -ExecutePythonScript=E:/GNight/_staging/build/run_cloth_collection_author.py
//   or, from any editor Python:
//     unreal.GNClothAuthorLibrary.author_cloth_asset(
//         skeletal_mesh="/Game/GN_Character/GN_Grandpa",
//         output="/Game/GN_Character/CA_GN_Cloak")
//   Both are gated by bRequireAppliedToDisk; see AuthorClothAsset's FailLoud list.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNClothCollectionAuthor.generated.h"

class UChaosClothAsset;

/**
 * The authored sim sheet, decoded from GN_CloakCloth_sim.fbx + GN_CloakCloth_sim.pin.json.
 *
 * Populated by ImportClothSimSheet(). AuthorClothAsset() REFUSES to run without it -- an
 * empty pattern produces an empty-shell cloth asset, which is the failure this whole file
 * is written against.
 */
struct FGNClothSimSheet
{
	/** Rest-shape positions, UE units (cm). CollectionClothSimPatternFacade.h:97. */
	TArray<FVector3f> Vertices;

	/** 2D pattern-space positions. The 2D layout is authored, NOT the FBX's UV. */
	TArray<FVector2f> Positions2D;

	/** Rest-shape normals, same order as Vertices. */
	TArray<FVector3f> Normals;

	/** Triangles, indices into Vertices. */
	TArray<FIntVector3> Triangles;

	/** Maps a sim-vertex index back to the FBX vertex index its colour came from. The two
	 *  orders are NOT the same, which is the whole reason the weight maps are written
	 *  through an indirection instead of copied in a loop. */
	TArray<int32> ColourVertexIndex;

	/** FBX LayerElementColor, interleaved RGBA, 4 floats per vertex. */
	TArray<float> Colours;

	/** Mirror of the generator's constants, so the receipt states what was actually built. */
	float HemMaxDistanceCm = 60.0f;
	float PinZ0 = 1.295151333808899f;
	float PinZ1 = 1.410151333808899f;

	void Reset()
	{
		Vertices.Reset(); Positions2D.Reset(); Normals.Reset(); Triangles.Reset();
		ColourVertexIndex.Reset(); Colours.Reset();
	}
};

/** Process-local, single-threaded, editor-only. Not a UPROPERTY; does not need to be. */
extern FGNClothSimSheet GClothSimSheetCache;

/** Per-stage outcome. Populated whether or not the run succeeded; never silently empty. */
USTRUCT(BlueprintType)
struct FGNClothAuthorStage
{
	GENERATED_BODY()

	/** Stage identifier, e.g. "mesh", "collection", "pattern", "tethers", "weightmaps", "build". */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Cloth") FString Stage;

	/** False the moment the stage did not do what it claims. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Cloth") bool bPassed = false;

	/** Exact numbers, so the receipt is a measurement and not an adjective. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Cloth") TMap<FString, float> Numbers;

	/** Empty when bPassed. Never write a failure into Notes and pass the stage. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Cloth") FString Notes;
};

USTRUCT(BlueprintType)
struct FGNClothAuthorResult
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "GN|Cloth") bool bPassed = false;
	UPROPERTY(BlueprintReadOnly, Category = "GN|Cloth") FString AssetPath;
	UPROPERTY(BlueprintReadOnly, Category = "GN|Cloth") TArray<FGNClothAuthorStage> Stages;

	/** Every hard stop, joined. Empty string iff bPassed. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Cloth") FString Failures;
};

UCLASS()
class UGNClothAuthorLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Build /Game/GN_Character/CA_GN_Cloak from the authored sim sheet.
	 *
	 * Fails loudly, on purpose, at each of these -- every one of them is a silent-success
	 * mode this project has already been bitten by:
	 *   1. the FBX-derived sim mesh is empty or under 4,000 verts (budget,
	 *      _staging/build/CLOTH_SETUP.md:651 -- ":651", not a "4.14" section)
	 *   2. the pin mask round-trips to zero fully-pinned vertices
	 *   3. the MaxDistance weight map is absent or its length != NumSimVertices3D, because
	 *      ChaosClothConstraints.cpp:998-1002 RETURNS EARLY and silently disables the
	 *      whole long-range constraint when the weight map is missing or mis-sized. That is
	 *      the single most important gate in this file: it is the engine's own no-op.
	 *   4. fewer than 8 tethers exist after the mask is applied
	 *   5. UChaosClothAsset::Build reports an error, or GetNumClothSimulationModels() stays 0
	 *      (ClothAsset.h:169-172 returns 0 when ClothSimulationModel is invalid, so a
	 *      freshly created asset ALWAYS reports 0 until Build succeeds -- reporting 0 is not
	 *      a failure, but persisting 0 is)
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Author GN Cloth Asset",
			AutoCreateRefTerm = "Failures", AdvancedDisplay = "ReferenceBone,PhysicsAsset"))
	static FGNClothAuthorResult AuthorClothAsset(
		UPARAM(DisplayName = "Skeletal Mesh") const FString& SkeletalMeshPath,
		UPARAM(DisplayName = "Output Asset") const FString& OutputAssetPath,
		// Failures comes THIRD, before the defaulted arguments, and that ordering is
		// forced by the language rather than chosen for readability. C++ requires that
		// once a parameter has a default argument, every parameter after it does too,
		// so the original order (ReferenceBone=..., PhysicsAssetPath=..., then a
		// defaulted-less FString& Failures) is ill-formed and the compiler rejects the
		// declaration with C2548 'missing default argument for parameter 5'.
		//
		// A reference cannot be given a meaningful default, so the out-param moves up
		// instead. Nothing is lost: it is still the last thing written, still assigned
		// (not appended) on every exit, and AutoCreateRefTerm still finds it by name.
		UPARAM(DisplayName = "Failures") FString& Failures,
		UPARAM(DisplayName = "Reference Bone") FName ReferenceBone = TEXT("spine_02"),
		UPARAM(DisplayName = "Physics Asset") FString PhysicsAssetPath = TEXT("/Game/GN_Character/GN_Grandpa_PhysicsAsset"));

	/**
	 * Read-only census of a cloth asset. Exists so the tests have something to assert
	 * against and so "does a cloth asset exist" is a measurement.
	 *
	 * The one assertion that matters most: a UChaosClothAsset with
	 * GetNumClothSimulationModels() == 0 is an EMPTY SHELL -- it will save, it will open,
	 * and it will render nothing. That is the same class of defect as a settings page
	 * whose only exit renders as a label.
	 */
	UFUNCTION(BlueprintPure, Category = "GN|Cloth",
		meta = (DisplayName = "Census GN Cloth Asset"))
	static FGNClothAuthorResult CensusClothAsset(
		UPARAM(DisplayName = "Asset") const FString& AssetPath);

	/**
	 * Decode GN_CloakCloth_sim.fbx into GClothSimSheetCache.
	 *
	 * PHASE B. Needs the editor, so it is not implemented here. Two measured constraints on
	 * whoever implements it:
	 *   * Import under a FRESH asset name. get_bounds / get_triangle_count return STALE
	 *     values on a reused asset path (WAVE_BRIEF section 3), so verify, then move.
	 *   * Import scale is 1.0, NOT 100. The Interchange importer already converts m->cm; 100
	 *     is a second conversion. The generator writes metres and declares
	 *     UnitScaleFactor 100, so the predicted UE bounds are
	 *        x [-46.68, 46.80]  y [-38.88, 38.88]  z [3.22, 144.02] cm
	 *     and a bounds readback outside that by more than ~1% means the unit declaration
	 *     was not honoured -- check UnitScaleFactor before anything else.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Import GN Cloth Sim Sheet"))
	static bool ImportClothSimSheet(
		UPARAM(DisplayName = "Fbx Path On Disk") const FString& FbxPath,
		UPARAM(DisplayName = "Pin JSON Path") const FString& JsonPath,
		UPARAM(DisplayName = "Failures") FString& Failures);
};
