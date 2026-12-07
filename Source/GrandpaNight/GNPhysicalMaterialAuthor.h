// GNPhysicalMaterialAuthor.h -- authored 2026-10-06, lane W11-1.
//
// WHY THIS FILE EXISTS: THE FOOTSTEP BUS IS REAL AND COMPLETELY UNDISCRIMINATING.
//
//   UGNAudioDirector::ResolveFootstepSurface traces down from the foot and reads
//   UPhysicalMaterial::DetermineSurfaceType (GNAudioDirector.cpp:1481), then maps the result
//   through SurfaceTypeToFootstepSurface (:1484-1507), which has exactly three arms:
//       SurfaceType1 -> EGNSurface::WetConcrete
//       SurfaceType2 -> EGNSurface::Gravel
//       SurfaceType3 -> EGNSurface::MetalGrate
//       default:     -> EGNSurface::WetConcrete
//   That table is committed and correct (a2dfbaa) and THIS LANE DOES NOT EDIT IT.
//
//   EPhysicalSurface is a closed ORDINAL enum -- Engine/Source/Runtime/PhysicsCore/Public/
//   Chaos/ChaosEngineInterface.h:20-86 -- and UPhysicalMaterial::SurfaceType is a
//   TEnumAsByte<EPhysicalSurface> (PhysicalMaterial.h:181). UPhysicalMaterial::
//   DetermineSurfaceType returns that integer VERBATIM (PhysicalMaterial.cpp:186-193:
//   `return PhysicalMaterial->SurfaceType;` after a null check) -- there is NO string lookup,
//   so a "mis-named" surface is not even authorable. 63 slots exist (0..62) and 3 are used.
//   ⛔ WHEN THIS FILE WAS AUTHORED every step resolved to slot 0 (SurfaceType_Default) because
//   the project had no UPhysicalMaterial assets. THAT IS NO LONGER THE STATE, and a comment
//   saying "zero assets" here sends the next lane to rebuild what exists. Measured 2026-12-07:
//   four assets exist under Content/GrandpaNight/PhysicalMaterials/ (PM_GN_Default,
//   PM_GN_WetConcrete, PM_GN_Gravel, PM_GN_MetalGrate) and four material assets resolve to
//   PM_GN_WetConcrete. Gravel and MetalGrate remain UNASSIGNED: there is no gravel-surface
//   mesh, and the only metal-grate mesh (SM_IndCatwalk) was never imported.
//
// ⛔ WHY ORDINALS 1 / 2 / 3 AND NOT 0 / 1 / 2. Three reasons, all mechanical:
//   1. 0 IS SurfaceType_Default (ChaosEngineInterface.h:22) AND IS THE NULL FALLBACK.
//      PhysicalMaterial.cpp:187-190 substitutes GEngineDefaultPhysMaterial for a null argument,
//      so a project that put a real surface on slot 0 would have its no-material case
//      indistinguishable from its real case -- and `default:` in the audio table ALREADY maps
//      to WetConcrete, so slot 0 must stay the honest "unspecified" value.
//   2. SurfaceType_Max is 63 (ChaosEngineInterface.h:85) and is NOT assignable. 1, 2 and 3 sit
//      62, 61 and 60 below it (63 - 1/2/3), so even a fourth surface at 4 stays clear of the
//      sentinel. An earlier revision of this line said "four below it"; that arithmetic was
//      wrong, and it is corrected here rather than quietly dropped.
//   3. They are CONSECUTIVE FROM 1, so a fourth surface takes 4 and renumbering nothing. A
//      sparse layout (1, 40, 57) would be the layout that forces a renumber later.
//
// ⛔ AND THEY MUST NEVER BE RENAMED. Epic's own PhysicsSettingsDetails.cpp:142-146 warns that
//   surface names are PURE ALIASES over an integer: renaming SurfaceType2 to "SurfaceType7"
//   silently re-points every asset already assigned ordinal 2, with no warning and no migration.
//   That is why the table below is a compile-time constant with a name attached, rather than
//   something derived from a UENUM lookup that could be reordered under us.
//
// ⛔ WHY THE ASSIGNMENT GOES ON THE RENDER MATERIAL, NOT ON A BODY SETUP.
//   Engine/Source/Runtime/Engine/Private/PhysicsEngine/BodyInstance.cpp (line numbers re-read
//   against UE 5.9 on 2026-12-07; the 5.8 numbers this file shipped with were 7-13 lines low):
//     :3308-3309  the complex path's priority comment
//     :3332-3347  GetComplexPhysicalMaterials walks RENDER MATERIAL SLOTS --
//                 GetNumMaterials() then GetMaterial(MatIdx) then Material->GetPhysicalMaterial()
//     :3204-3205  the SIMPLE path's priority comment, and :3228-3231 is the ONLY place a
//                 UBodySetup is read at all.
//   UBodySetup has EXACTLY ONE PhysMaterial, declared at
//   Engine/Source/Runtime/Engine/Classes/PhysicsEngine/BodySetup.h:251 with
//   DisplayName="Simple Collision Physical Material". There is NO per-section array. A prior
//   lane's plan to set a per-section physical-material array CANNOT WORK and must not be
//   attempted; the real write target is the UMaterialInterface in the slot:
//     Engine/Public/Materials/Material.h:464          UMaterial::PhysMaterial
//     Engine/Public/Materials/MaterialInstance.h:687  UMaterialInstance::PhysMaterial
//     Engine/Public/Materials/MaterialInstance.h:753  UMaterialInstance::bOverridePhysMaterial
//   ⛔ bOverridePhysMaterial IS NOT OPTIONAL on a UMaterialInstance. MaterialInstance.cpp:
//     :2204       `if (bOverridePhysMaterial) { ... }`
//     :2218-2220  `else if (Parent) { return Parent->GetPhysicalMaterial(); }`
//   Setting PhysMaterial alone on an instance is a silent no-op and produces exactly the
//   kind of plausible-but-wrong result this project keeps shipping.
//
// ⛔ WHY NO UPhysicalMaterialFactoryNew. It EXISTS -- but it is in the EDITOR module:
//   Engine/Source/Editor/UnrealEd/Classes/Factories/PhysicalMaterialFactoryNew.h:18
//   (implemented at Engine/Source/Editor/UnrealEd/Private/Factories/EditorFactories.cpp:2213,
//   and pulled into UnrealEd.h). Naming UnrealEd broke the SHIPPING target on 2026-10-04
//   and Tests/GNModuleBoundaryTests.cpp now FAILS if any NON-RUNTIME-type module
//   appears in either dependency list (GrandpaNight.Build.cs:169-202). So the assets are created
//   the way GNClothCollectionAuthor.cpp already creates one: NewObject + CreatePackage +
//   UPackage::SavePackage (GNClothCollectionAuthor.cpp:3937 CreatePackage, :3071 SavePackage,
//   both CoreUObject). **GrandpaNight.Build.cs IS DELIBERATELY UNCHANGED by this lane.**

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "GNPhysicalMaterialAuthor.generated.h"

class UPhysicalMaterial;

/**
 * The three surfaces the project has footstep FILES for, and the engine slot each one owns.
 *
 * `EGNSurface` in GNAudioDirector.h:209-217 is deliberately NOT reused here. That header is
 * owned by a committed lane and this one must not grow a dependency on it; instead the
 * ORDINALS live here and Tests/GNPhysicalMaterialTests.cpp asserts that
 * UGNAudioDirector::SurfaceTypeToFootstepSurface agrees with this table on all three. The
 * cross-check belongs in the test because that is where two modules meet.
 */
UENUM(BlueprintType)
enum class EGNSurfaceSlot : uint8
{
	/** ChaosEngineInterface.h:22. The null fallback (PhysicalMaterial.cpp:187-190). NOT authored. */
	Default		UMETA(DisplayName = "Default (engine fallback, NOT authored)"),

	/** ChaosEngineInterface.h:23, ordinal 1. UMETA(Hidden) in the engine, hence no Python symbol. */
	WetConcrete	UMETA(DisplayName = "SurfaceType1 (ordinal 1)"),

	/** ChaosEngineInterface.h:24, ordinal 2. */
	Gravel		UMETA(DisplayName = "SurfaceType2 (ordinal 2)"),

	/** ChaosEngineInterface.h:25, ordinal 3. */
	MetalGrate	UMETA(DisplayName = "SurfaceType3 (ordinal 3)")
};

/** Per-mesh-slot outcome. Populated whether or not the write succeeded; never silently empty. */
USTRUCT(BlueprintType)
struct FGNSurfaceSlotReport
{
	GENERATED_BODY()

	/** Render material slot index, into UStaticMesh::GetStaticMaterials(). */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") int32 SlotIndex = INDEX_NONE;

	/** The material that was already in the slot, or the one written. Empty if the slot was null. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") FString MaterialPath;

	/** 0 when the slot held no physical material, otherwise the EPhysicalSurface integer. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") int32 SurfaceOrdinal = INDEX_NONE;

	/** True only when the write was made by this run. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") bool bWritten = false;

	/** Why this slot was refused, if it was. Empty on success. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") FString Notes;
};

/** One authored surface: the ordinal, the asset path, and what the engine calls it. */
USTRUCT(BlueprintType)
struct FGNPhysicalMaterialSpec
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") EGNSurfaceSlot Slot = EGNSurfaceSlot::Default;

	/** The EPhysicalSurface INTEGER, never its name. See the header's rename warning. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") int32 SurfaceOrdinal = 0;

	/** e.g. "/Game/GrandpaNight/PhysicalMaterials/PM_GN_WetConcrete". The .uasset path, no class suffix. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") FString AssetPath;

	/** A human label for the receipt. Carries no meaning to the engine. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") FString DisplayName;
};

/** Per-asset outcome. Every field is a measurement. */
USTRUCT(BlueprintType)
struct FGNPhysicalMaterialResult
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") bool bPassed = false;

	/** "<ordinal> -> <asset path>" or "<mesh> slot N" -- one line per thing done or attempted. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") TArray<FString> Lines;

	/** Every hard stop, joined with " | ". Empty string iff bPassed. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") FString Failures;

	/** Machine-readable counters, so a receipt is a number and not an adjective. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") TMap<FString, float> Numbers;
};

/**
 * A read-only census of what surface a mesh's render slots actually RESOLVE to.
 *
 * This exists because the number that matters is not "which material is in the slot" but "what
 * does the physics scene come back with", and the two are different claims. The census calls
 * the ENGINE's own resolver -- FBodyInstance::GetComplexPhysicalMaterials(
 * BodyInstance.h:940, implemented BodyInstance.cpp:3332-3347) -- through a transient
 * UStaticMeshComponent, then UPhysicalMaterial::DetermineSurfaceType, then
 * UGNAudioDirector::SurfaceTypeToFootstepSurface. Every decision point is the engine's; only
 * the mesh-to-component plumbing is ours, and that plumbing is what a trace does anyway.
 */
USTRUCT(BlueprintType)
struct FGNSurfaceCensus
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") bool bLoaded = false;
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") FString MeshPath;

	/** Render slot count as the engine's resolver reports it. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") int32 SlotCount = 0;

	/** Distinct EPhysicalSurface integers across the slots. 1 means "undiscriminating". */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") TArray<int32> DistinctOrdinals;

	/** Distinct EGNSurfaceSlot names (THIS file's table, not GNAudioDirector's).
	 *
	 *  ⛔ Deliberately NOT EGNSurface. Translating an EPhysicalSurface to an EGNSurface is
	 *  UGNAudioDirector::SurfaceTypeToFootstepSurface's job and this lane does not take a
	 *  dependency on a file it may not edit; the two tables are reconciled in
	 *  Tests/GNPhysicalMaterialTests.cpp, which is where two modules meet.
	 */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") TArray<FString> DistinctSurfaces;

	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") TArray<FGNSurfaceSlotReport> Slots;

	/** "distinct_ordinals" and "slot_count". The first is the assertion's whole argument. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") TMap<FString, float> Numbers;

	/** Empty iff bLoaded. */
	UPROPERTY(BlueprintReadOnly, Category = "GN|Surface") FString Failures;
};

UCLASS()
class UGNPhysicalMaterialAuthorLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * The three (ordinal, asset path) pairs this project authors, as DATA.
	 *
	 * Ordinals are the whole point; see the file header. Returns exactly three entries and
	 * NEVER includes EGNSurfaceSlot::Default, because slot 0 is the engine's null fallback
	 * (PhysicalMaterial.cpp:187-190) and a project asset on slot 0 would make "no material"
	 * and "wet concrete" the same answer.
	 */
	UFUNCTION(BlueprintPure, Category = "GN|Surface",
		meta = (DisplayName = "GN Physical Material Specs"))
	static TArray<FGNPhysicalMaterialSpec> GetPhysicalMaterialSpecs();

	/**
	 * How many ON-DISK packages reference the package that holds `MaterialPath`, or INDEX_NONE
	 * when the Asset Registry cannot answer.
	 *
	 * This is the number AssignSurfaceToMeshSlots refuses on. A material with more than one
	 * referencer is shared, and writing its physical material re-points every mesh that uses
	 * it. Read-only and safe to call at any time in an editor.
	 *
	 * ⛔ INDEX_NONE IS NOT ZERO. It means the registry has no dependency node for the package
	 *   (typically a material created this session and not yet saved), and no caller may read
	 *   it as "not shared" -- that is precisely the fail-open direction the guard must not have.
	 *   `MaterialPath` may be an object path ("/Game/X/M_Y.M_Y") or a package path; both are
	 *   reduced through FPackageName::ObjectPathToPackageName.
	 */
	UFUNCTION(BlueprintPure, Category = "GN|Surface",
		meta = (DisplayName = "Count GN Material Referencers"))
	static int32 CountMaterialReferencers(
		UPARAM(DisplayName = "Material") const FString& MaterialPath);

	/**
	 * Create (or correct) and SAVE the three UPhysicalMaterial assets.
	 *
	 * Refuses, without saving, on: an ordinal that is not 1, 2 or 3; an asset path that is not
	 * under /Game/; a package whose existing asset is not a UPhysicalMaterial; or SavePackage
	 * returning false. Never a partial set on disk -- three surfaces where two resolve to
	 * WetConcrete is the defect this whole lane exists to remove, so writing two and stopping
	 * would reproduce it.
	 *
	 * ALSO refuses to LOWER an ordinal silently. If a package already exists with a different
	 * SurfaceType, that is reported as a mismatch rather than overwritten, because lowering it
	 * is exactly what a renumbering accident looks like from the asset side. Pass
	 * bAllowOrdinalCorrection to make the write anyway.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Surface",
		meta = (DisplayName = "Author GN Physical Materials",
			AdvancedDisplay = "bAllowOrdinalCorrection"))
	static FGNPhysicalMaterialResult AuthorPhysicalMaterials(
		UPARAM(DisplayName = "Allow Ordinal Correction") bool bAllowOrdinalCorrection = false);

	/**
	 * Write one authored surface onto the RENDER MATERIAL SLOTS of one static mesh, and save
	 * the MATERIAL PACKAGES it wrote.
	 *
	 * ⛔ THE ASSIGNMENT LIVES IN THE MATERIAL'S PACKAGE, NOT THE MESH'S. UMaterial::PhysMaterial
	 *   (Material.h:464) and UMaterialInstance::PhysMaterial + bOverridePhysMaterial
	 *   (MaterialInstance.h:687/:753) are fields of the material asset; the mesh's render-slot
	 *   array still points at the same UMaterialInterface before and after. An earlier revision
	 *   of this function saved only the mesh, which persists nothing of the change -- the
	 *   defect RV13 finding 14 in the w99 review names. Each distinct material package written
	 *   is saved; the mesh is saved only if a slot POINTER changed.
	 *
	 * ⛔ REFUSES WHEN THE SLOT'S MATERIAL IS SHARED OR ALREADY OWNS A DIFFERENT SURFACE.
	 *   This is not defensive padding, it is the single most dangerous thing this function
	 *   could do silently. Measured: _staging/build/level_materials_report.txt:532-541 puts
	 *   M_Tower_Metal in the slot of TEN tower meshes (SM_TowerShaft, SM_Tower_ShaftShell,
	 *   SM_TowerDecks, SM_Tower_Tank, SM_TowerRoofDeck, SM_TowerFinial, SM_TowerBridge,
	 *   SM_TowerWindow, SM_TowerLadder, SM_TowerServiceSlot), and :546/:552 shows
	 *   M_Home_Courtyard shared by SM_Home_Ground and SM_Home_Courtyard. Writing MetalGrate
	 *   onto M_Tower_Metal would make the tank, the finial and the shop-window bridge all
	 *   report grating -- no error, no warning, and a footstep system that is now confidently
	 *   wrong on seven meshes instead of quietly wrong on all of them. The caller must first
	 *   duplicate the shared material; this file does not create materials.
	 *
	 *   Ownership alone was not enough, and that is the second gate: an UNASSIGNED material
	 *   shared by ten meshes carries ordinal 0, so the first write onto it succeeded while
	 *   re-pointing all ten. A write that would CHANGE the resolved ordinal is therefore also
	 *   refused when the material's package has more than one ON-DISK referencer
	 *   (`slot.material_shared`), and refused when the Asset Registry cannot answer at all
	 *   (`slot.material_sharing_unverified`) -- an unknown sharing state must fail closed,
	 *   because a false allow silently corrupts every mesh that shares the material. A write
	 *   that does not change the ordinal is allowed, so re-running the author is idempotent.
	 *   Use CountMaterialReferencers() to see the number the gate uses.
	 *
	 * Slots: pass SlotIndices empty to mean "every slot", or a subset. Per-slot outcomes come
	 * back in FGNPhysicalMaterialResult::Numbers and Lines -- one refused slot is a failure,
	 * not a warning.
	 */
	UFUNCTION(BlueprintCallable, Category = "GN|Surface",
		meta = (DisplayName = "Assign GN Surface To Mesh Slots"))
	static FGNPhysicalMaterialResult AssignSurfaceToMeshSlots(
		UPARAM(DisplayName = "Mesh") const FString& MeshPath,
		UPARAM(DisplayName = "Surface") EGNSurfaceSlot Surface,
		UPARAM(DisplayName = "Slot Indices") const TArray<int32>& SlotIndices,
		UPARAM(DisplayName = "Physical Material") const FString& PhysicalMaterialPath,
		UPARAM(DisplayName = "Failures") FString& Failures);

	/**
	 * Read-only. Resolve every render slot of a mesh through the ENGINE's own
	 * GetComplexPhysicalMaterials and report the surface each one becomes.
	 *
	 * Needs no world and no PIE, so it is assertable from the automation suite -- which is the
	 * property that makes the footstep surface system testable at all. A census that could not
	 * say "all slots are WetConcrete" could not say "two slots differ" either.
	 *
	 * ⛔ IT DOES NEED `GEngine` AND A NON-NULL `GEngine->DefaultPhysMaterial`. The engine's own
	 *   resolver logs and returns an EMPTY array in that state (BodyInstance.cpp:3302-3306),
	 *   which is indistinguishable from "this mesh has no render slots". An earlier revision
	 *   promised "no editor" and then reported the bail-out as `slots=0, bLoaded=true`; it now
	 *   returns bLoaded=false with `engine.default_physmat_missing` instead.
	 */
	UFUNCTION(BlueprintPure, Category = "GN|Surface",
		meta = (DisplayName = "Census GN Mesh Surfaces"))
	static FGNSurfaceCensus CensusMeshSurfaces(
		UPARAM(DisplayName = "Mesh") const FString& MeshPath);
};