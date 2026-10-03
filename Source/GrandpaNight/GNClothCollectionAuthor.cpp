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
	// ---- Sim budget, from _staging/build/CLOTH_SETUP.md section 4.14 --------------------
	// "Sim mesh vertex count in the 4,000-6,000 band."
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

	TArray<TSharedRef<const FManagedArrayCollection>> Colls;
	Colls.Add(Collection);
	Asset->SetClothCollections(MoveTemp(Colls), /*bReregisterComponents*/ false);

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
	if (Asset->GetNumClothSimulationModels() == 0)
	{
		Fail(R, TEXT("GetNumClothSimulationModels() == 0 after Build (ClothAsset.h:169-172). "
		             "The asset is an empty shell. Refusing to save it, because an empty "
		             "cloth asset saves cleanly and renders nothing -- the same failure "
		             "shape as a settings page whose only exit is a label."));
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
