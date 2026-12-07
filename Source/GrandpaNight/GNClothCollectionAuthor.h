// GNClothCollectionAuthor.h -- IN THE MODULE as of 2026-10-03. D4 fix applied 2026-10-04.
//
// ✅ D4 IS NOW FIXED IN THIS MODULE, by a POSITION-BASED skin-weight transfer written into
//   GNClothCollectionAuthor.cpp at stage [7.5], before SetClothCollections. What the fix had
//   to break, re-read against this build's engine source:
//   ManagedArrayCollection.h:36-37 requires every attribute in a group to be the same length,
//   so once Pat.Initialize sizes SimVertices3D, GetSimBoneIndices()/GetSimBoneWeights()
//   (CollectionClothFacade.h:335-336) each return ONE EMPTY ENTRY PER VERTEX.
//   ClothAsset.cpp:44 HasValidSkinweights then returns false,
//   ClothAsset.cpp:559 fires ensureAlwaysMsgf on every SetClothCollections, and
//   ClothAsset.cpp:561 calls BindMeshToRootBone, whose sim branch is
//   ClothGeometryTools.cpp:839-840:
//       BoneIndices[VertexIndex]  = { 0 };
//       BoneWeights[VertexIndex]  = { 1.0f };
//   Unfixed, the whole cloak binds to the skeleton root at weight 1.0. It drapes plausibly
//   while ignoring the spine, so a green build is NOT evidence that cloth works.
//
// ⛔ AND THE BUILD-TIME FIX ALONE WAS NOT ENOUGH -- THERE ARE TWO WRITE SITES.
//   The one above fires live, inside SetClothCollections. The SECOND is inside
//   UChaosClothAsset::Serialize (ClothAsset.cpp:189) at :212-233, which re-runs
//   BindMeshToRootBone and REPLACES the collection when the PACKAGE's recorded custom
//   version is below FFortniteMainBranchObjectVersion::ClothAssetSkinweightsValidation
//   (= 198, FortniteMainBranchObjectVersions.inl:608). That one re-applies D4 on LOAD,
//   silently, after a correct fix. Two consequences, both acted on in the .cpp:
//     * stage [7.6] re-reads the weights off the ASSET after the engine has had its turn,
//       and REFUSES TO SAVE if the cloak came back degenerate -- covering write site 1;
//     * write site 2 cannot fire on an asset this module creates fresh and saves with the
//       same 5.9 engine, because the container is stamped with this engine's latest
//       version, which is >= 198 by construction. That is an argument, not a measurement,
//       so the receipt also tells the reader to MEASURE it: ClothAsset.cpp:228-229 log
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
//   });
//
// ⛔ "UnrealEd" WAS IN THAT HUNK AND WAS NEVER NEEDED. Removed 2026-10-04.
//   The line above used to read `"UnrealEd",  // UPackage::SavePackage, FAssetToolsModule`.
//   Both halves were false, and the file itself is the proof:
//     * SavePackage is CoreUObject, not UnrealEd -- see the include at .cpp:37
//       ("UObject/SavePackage.h" -> Runtime/CoreUObject/Public/) and the call at .cpp:1218.
//       CoreUObject is a PUBLIC dep of this module already.
//     * FAssetToolsModule is not referenced anywhere in this module. Not in this file, not in
//       the .cpp, not in the seven tests. The single occurrence in the whole module was that
//       comment.
//   It broke the SHIPPING target rather than the Editor target: UnrealEd.Build.cs:12-15 throws
//   BuildException for any non-editor target, at module-rules instantiation, with zero compiler
//   output. Full derivation in GrandpaNight.Build.cs and Tests/GNModuleBoundaryTests.cpp.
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

	/** Maps a sim-vertex index back to the FBX vertex index its colour came from.
	 *
	 *  ⛔ CORRECTED 2026-10-04. This comment used to say the two orders are NOT the same and
	 *  that the indirection was "the whole reason" the weight maps are written through it.
	 *  That is FALSE on GN_CloakCloth_sim.fbx, and it is measured rather than assumed:
	 *    * `UVIndex: *4586` (fbx:66) parses to 4,586 entries with ZERO differing from their own
	 *      index -- literally 0,1,2,3,...
	 *    * gen_cloak_cloth_sim_2026.py:263-264 emits tri0 = (v00, v10, v11) = (0, 64, 65) and
	 *      tri1 = (0, 65, 1) in AUTHORED index space. The FBX's first two triples are
	 *      (0,58,-60) and (0,59,-2); the FBX end-marker rule (k < 0 means vertex -k-1) gives
	 *      (0, 58, 59) and (0, 59, 1). Ranking each authored index in the ascending `used`
	 *      list, computed from the 22 vertices the hem notches remove, gives rank(0)=0,
	 *      rank(1)=1, rank(64)=58, rank(65)=59 -- so the compacted form is EXACTLY what the
	 *      FBX carries. Both arrays agree.
	 *
	 *  ⛔ AND THE ARRAY MUST BE POPULATED ANYWAY. The weight-map loop in
	 *  GNClothCollectionAuthor.cpp:943-949 indexes this array for i in
	 *  [0, GetNumSimVertices3D()) -- a count that loop does not control -- and then
	 *  Colours[Src*4+n]. TArray::operator[] is unchecked, so a short array is a silent
	 *  out-of-bounds read, not a short one. The completeness gate at :869-906 is the only
	 *  thing preventing it, and it requires ColourVertexIndex.Num() == Vertices.Num().
	 *  ImportClothSimSheet therefore fills this with the identity and validates every entry,
	 *  so a future regeneration that DOES reorder the colour layer is caught at the import
	 *  rather than three stages downstream. Do not remove it, and do not remove the gate. */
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
	 * Point an EXISTING cloth asset's render material at a game material, in place.
	 *
	 * This is the material half of authoring, split out because re-running AuthorClothAsset
	 * to change one string re-derives the whole bind chain -- 4,586 skinned vertices, the D4
	 * audit, SetClothCollections -- for no benefit. It writes
	 * RenderMaterialSoftObjectPathName on every render pattern of every collection, calls
	 * UChaosClothAsset::Build from an OWNED copy of the collection array, verifies the
	 * result on Asset->GetMaterials(), and only then saves.
	 *
	 * Why splitting it is safe: Build() owns GetMaterials() (ClothAsset.cpp:447-449), and its
	 * only per-material input is the pattern's stored path (:489). Writing that path and
	 * re-Building is therefore the complete operation, not a partial one.
	 *
	 * Fails loudly, and does not save, when: the asset path is not a UChaosClothAsset, the
	 * material path does not load, the asset holds no collections, no render pattern exists
	 * to write on, Build reports an error, or Build leaves no slot equal to the requested
	 * material (the count-correct-NULL-material shape that every count check passes).
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Set GN Cloth Render Material"))
	static FGNClothAuthorResult SetClothRenderMaterial(
		UPARAM(DisplayName = "Asset") const FString& AssetPath,
		UPARAM(DisplayName = "Material") const FString& MaterialPath);

	/**
	 * Repair the SOLVER CONSTRAINTS of an existing cloth asset in place -- the properties that
	 * switch the max-distance clamp and the long-range attachment ON, plus tethers generated
	 * by the engine's own geodesic generator.
	 *
	 * WHY THIS EXISTS. The shipped CA_GN_Cloak carried a MaxDistance weight map and none of the
	 * three solver properties that make the engine read it. `FPBDSphericalConstraint::IsEnabled`
	 * is literally `IsMaxDistanceEnabled(PropertyCollection)` (PBDSphericalConstraint.h:56-59),
	 * so with the property absent `CreateMaxDistanceConstraints()` creates nothing
	 * (ChaosClothConstraints.cpp:989-1016) and the cloth is free to stretch without limit. The
	 * same shape applies to `FPBDLongRangeConstraints::IsEnabled == IsTetherStiffnessEnabled(...)`
	 * (:955-987): with the property absent the long-range constraint is never constructed, so
	 * every authored tether is inert. Both failures are silent -- no log, no assert -- and the
	 * only instrument that sees them is a rendered frame, which is how they were found.
	 *
	 * The tethers it writes are generated by `FClothTetherData::GenerateTethers` from the
	 * MaxDistance mask, which is Epic's own algorithm (the one the Cloth Asset dataflow LRA node
	 * calls). The previous code self-tethered the collar to itself, which anchors nothing and
	 * leaves the whole sheet below it unattached.
	 *
	 * Idempotent: existing keys are updated rather than duplicated, and the tether arrays are
	 * cleared before regeneration. Refuses to save unless the constraints verify on
	 * `Asset->GetClothCollections()` AFTER `UChaosClothAsset::Build`, because Build copies the
	 * collection into a new object (ClothAsset.cpp:429-500) and a write that did not survive it
	 * never reached the solver.
	 *
	 * THE RANGE IS THE ASSET'S, NOT THIS CALL'S. Repair never rewrites the MaxDistance range: a
	 * missing property is created at the default 0..100, and an existing one is preserved exactly
	 * as authored. The hem distance is compared against the RESOLVED value `Low + weight *
	 * (High - Low)` in centimetres (ClothGeometryTools.cpp:1829-1832), not against the raw
	 * weight, so a retuned asset (0..12) verifies against its own range instead of being silently
	 * reset to 0..100 on every call (w99 review RV01-05).
	 *
	 * @param AssetPath          a /Game/... path to the UChaosClothAsset.
	 * @param HemMaxDistanceCm   the authored max-distance at the hem, in centimetres, compared
	 *                           against the resolved per-vertex distance. Defaults to the author's
	 *                           own 60 cm.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Repair GN Cloth Sim Constraints"))
	static FGNClothAuthorResult RepairClothSimConstraints(
		UPARAM(DisplayName = "Asset") const FString& AssetPath,
		UPARAM(DisplayName = "Hem Max Distance Cm") float HemMaxDistanceCm = 60.0f);

	/**
	 * Write the SOLVER configuration (gravity, air damping, time step, sub-steps) into an
	 * EXISTING cloth asset, verify it off the built asset, and save.
	 *
	 * WHY A SEPARATE ENTRY POINT AND NOT "just re-author". Re-authoring re-derives the whole bind
	 * chain for four floats, which is the blast radius SetClothRenderMaterial() exists to avoid.
	 * The solver group is a handful of attributes on a collection that is already complete, so the
	 * repair is: write, Build from an OWNED copy of the collection array, read back off the asset.
	 *
	 * WHY IT VERIFIES BY READ-BACK. The four typed getters fall back to `FDefaultSolver` when the
	 * collection has no Solvers element (CollectionClothFacade.cpp:221-244), and three of this
	 * project's authored values ARE those defaults -- so "the asset says 0.033 / 1 sub-step" is
	 * what a NEVER-WRITTEN asset looks like. A check that cannot tell a write from a silence is the
	 * exact trap that let a cloak integrate at 33 ms with one sub-step through five receipts.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		Meta = (DisplayName = "Configure Cloth Solver"))
	static FGNClothAuthorResult ConfigureClothSolver(
		UPARAM(DisplayName = "Asset") const FString& AssetPath);

	/**
	 * Retune the MaxDistance budget on an existing cloth asset, rebuild its simulation model and
	 * save it -- no re-author, no re-bind.
	 *
	 * WHAT THE BUDGET IS, measured on this build: `ClothEngineTools.cpp:198-211` resolves the
	 * property into `Low + weight * (High - Low)` centimetres per vertex, and
	 * `ClothGeometryTools.cpp:1829-1836` pins every vertex under `KinematicDistanceThreshold`
	 * (0.1 cm, `ClothTetherData.h:32`) as kinematic. Tether lengths are geodesic and their mask is
	 * the WEIGHT MAP, not this range (`ClothTetherData.cpp:73-84`), so retuning does not disturb
	 * the authored tethers.
	 *
	 * WHY IT EXISTS. The authored range was 0..100 cm, i.e. a hem vertex could sit a metre from
	 * its animated position; measured, the simulated sheet hung 45 cm below the character's feet
	 * and spanned 144 cm in Y against a 47 cm rest box. Section 2 of the skeletal mesh is bound to
	 * that sheet with 55.7 % of its vertices skinned (`0xffff`) and 44.3 % following the sheet, so
	 * the seam between them is what renders as metre-scale plates. A budget small enough to hold
	 * the sheet on the body closes the seam while keeping the simulation live -- which is the
	 * requirement: the sim must drive the real cape, not a proxy and not nothing.
	 *
	 * FAILS LOUDLY when the collection has no `MaxDistance` key (adding one would leave a second
	 * entry bound by name) and when the read-back off the ASSET does not match the request.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		Meta = (DisplayName = "Apply Cloth MaxDistance"))
	static FGNClothAuthorResult ApplyClothMaxDistance(
		UPARAM(DisplayName = "Asset") const FString& AssetPath,
		UPARAM(DisplayName = "LowCm") float LowCm,
		UPARAM(DisplayName = "HighCm") float HighCm,
		FString& Failures);

	/**
	 * Re-run the cloak's skin-weight transfer against the GARMENT's own surface, on the asset
	 * already on disk, and refuse to save unless the hem stops riding the legs.
	 *
	 * ? WHY THIS EXISTS (2026-11-14, w226). The transfer sampled the WHOLE body, so the nearest
	 * body triangle to a floor-length hem vertex is an ANKLE. Measured on the shipped asset:
	 * `foot_L:130@1.00 foot_R:125@1.00 shin_R:101 shin_L:86` plus 117 arm vertices, out of 5 153
	 * sim vertices -- 442 hem vertices rigidly bound to the legs. The cloth A/B proves the
	 * consequence without any solver in the loop: skinned is clean, and with the solver fully
	 * kinematic the same sheet renders metre-scale chrome blades, so the blades are the WEIGHTS,
	 * not simulation drift. The garment's own weights were measured clean in the authored FBX
	 * (`_staging/w226_cape_weights.json`: pelvis / head / clavicle.L,R / spine_01..03 / neck,
	 * zero below the hips), so the correct weights already existed next to the wrong ones.
	 *
	 * Touches only SimBoneIndices/SimBoneWeights (and the render pair), then `Build(nullptr)`, so
	 * the solver configuration and the MaxDistance budget survive. Refuses to save on: a failed
	 * transfer on any LOD, any surviving limb-bound sim vertex, a failed skin-weight audit, zero
	 * simulation models after the rebuild, or a failed SavePackage.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		Meta = (DisplayName = "Reskin Cloth Asset To Garment"))
	static FGNClothAuthorResult ReskinClothAssetToGarment(
		UPARAM(DisplayName = "Asset") const FString& AssetPath,
		UPARAM(DisplayName = "Skeletal Mesh") const FString& SkeletalMeshPath);

	/**
	 * Bind a cloth asset to ONE SECTION of a skeletal mesh's LOD 0 -- the operation Epic's own
	 * Cloth panel performs, and the thing a cloth asset on disk is NOT until it happens.
	 *
	 * ⛔ WHY THIS EXISTS, AND WHY IT IS NOT A PYTHON SCRIPT
	 * ==================================================
	 * `SkeletalMesh.mesh_clothing_assets` is `VisibleAnywhere`
	 * (SkeletalMesh.h:2296), so Python's set_editor_property is refused with
	 * "is read-only". That refusal is CORRECT and permanent: it is the property's declaration,
	 * not a missing capability. The editor Cloth panel can bind; Python cannot; neither is broken.
	 *
	 * ⛔ AND IT IS TWO WRITES, NOT ONE -- the single most important line in this declaration.
	 * `MeshClothingAssets` is a FLAT `TArray<TObjectPtr<UClothingAssetBase>>` (SkeletalMesh.h:2297)
	 * and there is NO `FClothingSet` in 5.8. The array is NOT the binding. The binding is an
	 * `FGuid` stored on the SECTION:
	 *   SkeletalMeshTypes.h:208      FClothingSectionData { FGuid AssetGuid; int32 AssetLodIndex; }
	 *   SkeletalMeshLODModel.h:261   FSkelMeshSourceSectionUserData::HasClothingData()
	 *   SkeletalMesh.cpp:949-975     GetSectionClothingAsset resolves the section against the
	 *                                array by comparing GetAssetGuid() to that guid
	 * So populating the array alone produces a mesh that SAVES, OPENS, and RENDERS NOTHING.
	 * Both writes happen here and stage [6] verifies with the engine's own lookup rather than
	 * by re-reading the two fields it just assigned.
	 *
	 * ⛔ THE PHYSICS ASSET IS NOT INVOLVED, and that is not a shortcut. GetSectionClothingAsset
	 * reads the skeletal mesh's render sections and never the physics asset; the physics asset
	 * carries collision only.
	 *
	 * REFUSES, WITHOUT SAVING, on any of: cloth asset not a UChaosClothAsset; zero cloth
	 * simulation models (an empty shell that saves cleanly and simulates nothing); an invalid
	 * AssetGuid (the section link could never resolve); LOD or section index out of range; the
	 * asset absent from the array on read-back; or GetSectionClothingAsset still null after the
	 * write. Never a partial bind on disk -- BP_Threat references GN_Grandpa, and a mesh with a
	 * dangling clothing reference is a load error in every consumer.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Bind GN Cloth Asset To Section", AutoCreateRefTerm = "Failures"))
	static FGNClothAuthorResult BindClothAssetToSection(
		UPARAM(DisplayName = "Cloth Asset") const FString& ClothAssetPath,
		UPARAM(DisplayName = "Skeletal Mesh") const FString& SkeletalMeshPath,
		UPARAM(DisplayName = "Mesh LOD Index") int32 MeshLodIndex,
		UPARAM(DisplayName = "Section Index") int32 SectionIndex,
		UPARAM(DisplayName = "Cloth LOD Index") int32 ClothLodIndex,
		UPARAM(DisplayName = "Failures") FString& Failures);

	/**
	 * Read-only census of a cloth BINDING: does the asset sit in the mesh's clothing array, is
	 * it active, and does the engine's own GetSectionClothingAsset resolve the requested section?
	 *
	 * Reports UNBOUND as a successful census rather than a failure. A census that could not say
	 * "unbound" could not say "bound" either, and this is the before/after measurement for
	 * BindClothAssetToSection.
	 */
	UFUNCTION(BlueprintPure, Category = "GN|Cloth",
		meta = (DisplayName = "Census GN Cloth Binding"))
	static FGNClothAuthorResult CensusClothBinding(
		UPARAM(DisplayName = "Skeletal Mesh") const FString& SkeletalMeshPath,
		UPARAM(DisplayName = "Mesh LOD Index") int32 MeshLodIndex,
		UPARAM(DisplayName = "Section Index") int32 SectionIndex);

	/**
	 * Rebind the section's EXISTING cloth wrapper, which is what regenerates the sim->render
	 * mapping (`FSkelMeshSection::ClothMappingDataLODs`) that the renderer actually walks.
	 *
	 * ⛔ WHY THIS EXISTS, MEASURED. `USkeletalMesh::Build()` does NOT rebind anything: every
	 * `BindToSkeletalMesh` call site in the engine is editor tooling
	 * (`SkeletalMeshClothingSystemUtilities.cpp:66`, `PersonaMeshDetails.cpp:6937`,
	 * `LODUtilities.cpp:3562`). So the mapping -- one `FMeshToMeshVertData` per RENDER vertex,
	 * carrying the three sim-vertex indices plus the static/cloth blend that
	 * `ComputeVertexContributions` (`ClothingMeshUtils.cpp:1150-1180`) baked from the
	 * `MaxDistance` map -- is frozen at whatever the geometry and the budget were when the
	 * section was last bound. Changing the budget afterwards cannot reach the renderer.
	 *
	 * The measurement that proved it mattered: with the simulation pinned fully kinematic
	 * (`MaxDistance` 0..0, so every cloth vertex follows the animation exactly) and
	 * `cloth_blend_weight = 1`, the garment STILL renders as metre-scale blades. Physics that
	 * cannot move cannot tear anything, so the tear is in the mapping, not in the solver.
	 *
	 * This is a DATA repair on the skeletal mesh: no wrapper is created (that is what
	 * BindClothAssetToSection does, and it grows the array on every call), no reimport, no new
	 * geometry. It reports the mapping's own statistics before and after -- entry count against
	 * the section's vertex count, the static/cloth/blend split, and whether any sim index the
	 * mapping names is outside the sim model -- and refuses to save unless every one of those is
	 * clean afterwards.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Rebind GN Cloth Section Mapping"))
	static FGNClothAuthorResult RebindClothSectionMapping(
		UPARAM(DisplayName = "Skeletal Mesh") const FString& SkeletalMeshPath,
		UPARAM(DisplayName = "Mesh LOD Index") int32 MeshLodIndex,
		UPARAM(DisplayName = "Section Index") int32 SectionIndex,
		UPARAM(DisplayName = "Save") bool bSave);

	/**
	 * Decode GN_CloakCloth_sim.fbx + GN_CloakCloth_sim.pin.json into GClothSimSheetCache.
	 *
	 * ⛔ IMPLEMENTED 2026-10-04, AND THE OLD REASON FOR NOT IMPLEMENTING IT WAS FALSE.
	 * The stub claimed the decode "needs the editor" and specifically "an editor-only
	 * Interchange FBX import (scale 1.0, fresh asset name)". Measured away:
	 * _staging/geo/GN_CloakCloth_sim.fbx is 101 lines of ASCII, 667,143 bytes, and every array
	 * the sheet needs is a plain comma-separated float list on ONE line:
	 *     :33 Vertices: *13758            :36 PolygonVertexIndex: *27000
	 *     :45 Normals: *13758             :54 Colors: *18344
	 *     :63 UV: *9172                  :66 UVIndex: *4586
	 * There is no FBX SDK, no Interchange, no UAssetImportTask, and no stale-asset cache on
	 * this path. FFileHelper + FString do the whole job, and neither is editor-only.
	 *
	 * ⛔ THE TWO WARNINGS THIS COMMENT USED TO CARRY ARE ALSO RETIRED, because both were
	 * about an Interchange import, which no longer exists here:
	 *   * "get_bounds / get_triangle_count return STALE values on a reused asset path" -- there
	 *     is no asset and no asset path. A text parse cannot go stale.
	 *   * "Import scale is 1.0, NOT 100. The Interchange importer already converts m->cm" --
	 *     no importer is involved. The FBX header says "Geometry in METRES" (:3) and declares
	 *     UnitScaleFactor 100 (:20), so the x100 is applied EXPLICITLY by the decoder and then
	 *     CHECKED against the sidecar's own bounds_cm_predicted at a stated 0.5 cm tolerance.
	 *     A metre-scale readback lands at z max 1.44 and misses by 142 cm; a double-converted
	 *     one lands at 14,401.5 and misses by the same. The check cannot say WHICH mistake you
	 *     made, only that you made one.
	 *
	 * CONTRACT
	 *   * Returns false and fills Failures with machine-readable reasons on ANY failure. Each
	 *     reason is "<key>: <detail>", and the list is joined with " | ", so a caller can
	 *     branch on a stable token instead of parsing prose. The key set is:
	 *       fbx.missing, fbx.read, fbx.node.<Name>.{absent,unreadable}, fbx.<Name>.malformed,
	 *       fbx.<Name>.declared, fbx.<Name>.parsed, fbx.Vertices.stride,
	 *       fbx.PolygonVertexIndex.stride, fbx.budget, fbx.tri.index, fbx.tri.count,
	 *       fbx.uvindex.range, fbx.colourindex.range, fbx.bounds, fbx.pin.count,
	 *       fbx.pin.range, fbx.colours.interleave, fbx.colour.order, fbx.vertex.order,
	 *       fbx.edges.{boundary,nonmanifold,unique},
	 *       json.missing, json.read, json.parse, json.field.<path>, json.bounds_cm_predicted,
	 *       json.counts, json.tatter.notch_segments
	 *   * Assigns GClothSimSheetCache LAST, so any refusal leaves it EMPTY and
	 *     AuthorClothAsset's stage-[4] gate fires by name rather than reading a partial sheet.
	 *   * RESETS the cache on entry. It is a file-scope global, so two editor invocations do
	 *     not work: the second wipes the first's sheet. Call this and AuthorClothAsset in the
	 *     SAME process.
	 *   * Uses no editor-only API and adds no module dependency -- Json is already in
	 *     GrandpaNight.Build.cs:38.
	 *
	 * WHAT IS ASSERTED AGAINST WHAT. Where the sidecar states the same quantity the FBX
	 * does, the two must agree or the import refuses: vert count, tri count, all five array
	 * strides, fully-pinned count, boundary and non-manifold edge counts, min/median/max
	 * unique-edge length, bounds_cm_predicted against bounds_m x 100, and -- the only check
	 * that could catch a REORDERING, which no count can -- all 4,586 positions of the FBX
	 * colour and vertex blocks against the sidecar's own vertex_colours. Where the sidecar
	 * states nothing (the 512 tethers, the 384-vertex pin ramp, the 410 tear marks), the
	 * decoder LOGS the measured value and does not hardcode it: a measured number baked into
	 * the decoder is how the next regeneration gets a green run against a stale expectation.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Import GN Cloth Sim Sheet"))
	static bool ImportClothSimSheet(
		UPARAM(DisplayName = "Fbx Path On Disk") const FString& FbxPath,
		UPARAM(DisplayName = "Pin JSON Path") const FString& JsonPath,
		UPARAM(DisplayName = "Failures") FString& Failures);

	/**
	 * Make a skeletal mesh's INLINE reference skeleton identical to its skeleton's -- the one
	 * write the cloak's unit defect needs, and the one the skeleton-side fix provably could not make.
	 *
	 * ? THE DEFECT, MEASURED, AND WHY THE SKELETON-SIDE REPAIR WAS NOT ENOUGH
	 * ======================================================================
	 * GN_Grandpa_v43 ships a bind chain whose ROOT carries scale (100,100,100) while the other 24
	 * bones sit at scale 1 with METRE-valued locals (live rawl pelvis t=(0,-0.9,0)). Chaos strips
	 * refbone scale to 1 (ChaosClothingSimulationCloth.cpp:1005-1006, FRigidTransform3), so the
	 * 128 infinite-mass cloak pins freeze 100x off their authored seat -- predicted (0,-24.55,-5.08),
	 * measured (0,-23,-5) -- and the sheet is dragged 216 -> 5934 cm.
	 *
	 * The 100x lives on the MESH's OWN inline FReferenceSkeleton, and the RUNTIME does not read the
	 * USkeleton's:
	 *   BoneContainer.cpp:150             RefSkeleton = &AssetSkeletalMeshObj->GetRefSkeleton();
	 *   SkeletalMesh.cpp:4185-4199        PostLoad -> FReferenceSkeleton::RebuildRefSkeleton
	 *   ReferenceSkeleton.cpp:484-495     copies RAW -> FINAL, and nothing else but virtual bones
	 * So repairing the USkeleton's ref pose (the 2026-10-16 skeleton apply) left the runtime
	 * composing from the mesh's RAW 100x root, and the defect survived byte-for-byte.
	 *
	 * ? WHAT IT DOES, AND THE ONE API TRAP
	 * ====================================
	 *   Mesh->SetRefSkeleton(Skel->GetReferenceSkeleton());  then  Mesh->CalculateInvRefMatrices();
	 * SetRefSkeleton (SkeletalMesh.h:2073) does ONLY `RefSkeleton = InRefSkeleton;` plus
	 * GetSkeleton()->RemoveLinkup(this) -- measured, not assumed -- so it does NOT refresh the
	 * inverse-bind matrices, and they must be recomputed here while the package is dirty, or the
	 * saved asset persists inv matrices computed for the OLD pose. RebuildRefSkeletonNameToIndexMap
	 * (SkeletalMesh.h:2933) is deliberately NOT called: it sits in the private block opened at :2865
	 * and is unneeded, because SetRefSkeleton copies the skeleton's FReferenceSkeleton WHOLESALE
	 * (RawNameToIndexMap included) and PostLoad rebuilds Final from Raw anyway.
	 *
	 * ? IT REFUSES, WITHOUT SAVING, unless the two bone lists match 1:1 on NAME and PARENT.
	 * Skin weights address bones BY INDEX, so a reordered copy would silently repoint every vertex's
	 * weight to the wrong bone -- strictly worse than the 100x, because it survives every
	 * count-based check. It also refuses if the SOURCE skeleton is itself not all-scale-1, so a
	 * mis-pointed skeleton cannot launder a bad pose into the mesh.
	 *
	 * The mesh's clothing binding, materials, LODs and sockets are untouched: this writes ONE field
	 * and re-derives two arrays from it. Pair it with BindClothAssetToSection (which already exists)
	 * as the verification that the inline garment still resolves after the write.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Sync Mesh Ref Skeleton To Skeleton", AutoCreateRefTerm = "Failures"))
	static FGNClothAuthorResult SyncMeshRefSkeletonToSkeleton(
		UPARAM(DisplayName = "Skeletal Mesh") const FString& SkeletalMeshPath,
		// Failures comes BEFORE the defaulted argument, for the same language reason documented on
		// AuthorClothAsset above: a reference cannot carry a meaningful default, and once one
		// parameter has a default every later one must too, so the out-param moves up.
		UPARAM(DisplayName = "Failures") FString& Failures,
		UPARAM(DisplayName = "Skeleton") FString SkeletonPath = TEXT("/Game/GN_Character/GN_Grandpa_Skeleton"));

	/**
	 * READ THE SIMULATED PARTICLE POSITIONS off a live component and report their span.
	 *
	 * ⛔ WHY THIS EXISTS, AND WHY NOTHING ELSE COULD ANSWER IT. Every instrument used on this
	 * cloak until 2026-11-14 measures the ASSET -- the collection's `SimPosition3D`, the tethers,
	 * the skin weights, the solver group -- and all of those are measured clean (w212). Meanwhile
	 * the rendered cloak tears into metre-scale blades (w213), and the levers around it are all
	 * measurably INERT: `ClothMaxDistanceScale` (w203), `ClothGeometryScale` (w205), the physics
	 * asset (w211), and now the solver itself, whose configuration is proven written, saved and
	 * re-read as `dt=0.01667 substeps=4` (w214) while the blades are unchanged.
	 *
	 * "The asset is right and the picture is wrong" leaves exactly two mechanisms, and they are
	 * distinguished by ONE number that nothing in this project has read yet:
	 *
	 *   SIM EXPLODES      the reference frame holds ~131 cm (`w212`: 71.25 x 47.23 x 131.29) and
	 *                     the simulated particles are metres apart -> the integrator, the
	 *                     kinematic set, or the space the sheet is solved in.
	 *   MAPPING IS WRONG  the particles stay ~131 cm and the SKM section still tears -> the defect
	 *                     is `GenerateMeshToMeshVertData` (ClothAssetSKMClothingAsset.cpp:427-476),
	 *                     which is the path taken whenever the section's vertex count differs from
	 *                     the cloth asset's render pattern -- 32 590 tris of section 2 against
	 *                     5 153 render-pattern vertices, so that is OUR path.
	 *
	 * The read is `USkeletalMeshComponent::GetClothSimulatedPosition_GameThread`
	 * (SkeletalMeshComponent.h:2587, implementation SkeletalMeshComponentPhysics.cpp:3794-3818):
	 * it walks `GetCurrentClothingData_GameThread()` by CLOTHING ASSET INDEX and returns
	 * `ActorData->Positions[i]` VERBATIM -- which is COMPONENT space, not world (measured, w217:
	 * the actor sat at (-805.7, 3662.2, 113.7) while the buffer reported x -28.4..30.1; the
	 * earlier "18 m offset" was an inverse transform applied to data that was already local).
	 * The output labels the raw box `buf_min` / `buf_max` / `buf_center` / `buf_span`, and
	 * `world_center` is the FORWARD transform of that box. Sampling index 0..N-1 through it
	 * needs no proxy, no module link and no engine change.
	 *
	 * THE ANSWER IS A SPAN, NOT A COUNT. A count proves the buffer exists; only the extent says
	 * whether the sheet left the body. `buf_span` is the box in COMPONENT space, which is the
	 * only space in which the 131.29 cm rest span is a meaningful comparison -- world space
	 * inflates under the actor's rotation. (An earlier version of this comment promised a
	 * `local_span` field and called the buffer world space; the implementation was always
	 * component space, and these names now match what it emits.)
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Cloth",
		meta = (DisplayName = "Measure Cloth Simulation"))
	static FString MeasureClothSimulation(
		UPARAM(DisplayName = "Mesh Component") USkeletalMeshComponent* MeshComponent,
		UPARAM(DisplayName = "Sample Cap") int32 SampleCap = 40000);
};
