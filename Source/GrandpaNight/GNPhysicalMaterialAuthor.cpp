// GNPhysicalMaterialAuthor.cpp -- authored 2026-10-06, lane W11-1.
//
// ✅ COMPILED AND EXERCISED. The banner that used to sit here said "syntax-reviewed only and
//   was NOT compiled"; that was true for the authoring wave (the engine lane held UBT) and it
//   is no longer. The module builds and Tests/GNPhysicalMaterialTests.cpp runs in the suite --
//   five `Test Completed. Result={Success}` lines in _staging/testrun_w99_nullrhi.log
//   (:4230, :4239, :4246, :4259, :4271, run 2026-12-06). Every engine symbol called below was
//   re-read against the local UE 5.9 source at E:\fortnite\UE_5.9 on 2026-12-07 and carries a
//   file:line; a header reading is still NOT a link, which is why the Build.cs note at
//   GrandpaNight.Build.cs:57-70 exists.
//
// WHY C++ AND NOT EDITOR PYTHON -- and it is not the usual reason. The usual reason is that a
// write path is a plain C++ class; here the blocker is NARROWER and worth stating exactly,
// because "Python cannot do this" is a claim that keeps being wrong in this project:
//
//   1. EPhysicalSurface IS BlueprintType (ChaosEngineInterface.h:19) BUT every enumerator
//      except SurfaceType_Default is UMETA(Hidden) (:23-85), so the Python stub emits only
//      SURFACE_TYPE_DEFAULT. UMETA(Hidden) removes the enum from the stub; it does NOT remove
//      the value from the C++ type, which is why the table below can write ordinals 1..3 at
//      all.
//   2. The property is TEnumAsByte<EPhysicalSurface> (PhysicalMaterial.h:180-181), and the
//      Python nativizer rejects BOTH int and str for it -- 'Cannot nativize int as
//      PhysicalSurface' -- so there is no third spelling to try. The round trip works only for
//      the one enumerator that has a name in the stub.
//   3. There is no UPhysicalMaterialFactoryNew outside UnrealEd (see the .h), and the editor's
//      own "create physical material" path needs a UFactory, which is UnrealEd.
//   So authoring the assets is C++ or nothing, and this file is that nothing's other option.
//
// THE ENGINE CONTRACT, restated at each call site
//   EPhysicalSurface is a closed ordinal enum. ChaosEngineInterface.h:19-86:
//     :22  SurfaceType_Default  DisplayName="Default"   ordinal 0
//     :23  SurfaceType1                                  ordinal 1   UMETA(Hidden)
//     :24  SurfaceType2                                  ordinal 2   UMETA(Hidden)
//     :25  SurfaceType3                                  ordinal 3   UMETA(Hidden)
//     :26..:84 SurfaceType4..SurfaceType62               ordinals 4..62 UMETA(Hidden)
//     :85  SurfaceType_Max                               ordinal 63  (sentinel, NOT assignable)
//   So 64 enumerators, 63 assignable, and the project currently uses ONE of them.
//   UPhysicalMaterial::DetermineSurfaceType is PhysicalMaterial.cpp:186-193 and returns
//   PhysicalMaterial->SurfaceType verbatim after substituting GEngineDefaultPhysMaterial for a
//   null argument. There is no name -> value lookup anywhere on this path.
//
// WHY THE WRITE GOES ON THE RENDER MATERIAL AND NEVER ON A BODY SETUP
//   BodyInstance.cpp:3332-3347 (GetComplexPhysicalMaterials) reads, per render slot:
//     NumMaterials = EffectiveBodyInstanceOwner->GetNumMaterials()
//     Material     = EffectiveBodyInstanceOwner->GetMaterial(MatIdx)
//     PhysMat      = Material->GetPhysicalMaterial()
//   UBodySetup appears only in the SIMPLE path, BodyInstance.cpp:3228-3231, and it has exactly
//   one PhysMaterial, BodySetup.h:251, DisplayName "Simple Collision Physical Material".
//   There is no per-section array to write. Do not attempt one.
//
// WHY A TRANSIENT COMPONENT, AND WHY IT IS THE ENGINE'S OWN RESOLVER
//   FBodyInstance::GetComplexPhysicalMaterials(BodyInstance.h:940) is the exact static the
//   physics scene uses. It needs (a) a non-null FBodyInstance -- it opens with
//   `if (!ensure(BodyInstance)) return;` at BodyInstance.cpp:3287, so a default-constructed
//   stack FBodyInstance is mandatory, NOT optional and NOT a dummy, (b) GEngine->DefaultPhysMaterial
//   to be non-null (:3302-3306), which is true under EditorContext, and
//   (c) an IPhysicsBodyInstanceOwner. The static takes it as a TWeakObjectPtr<UPrimitiveComponent>
//   and resolves it through GetEffectiveBodyInstanceOwner (BodyInstance.cpp:3169), so an
//   UNREGISTERED UStaticMeshComponent is enough -- no world, no PIE. That is what makes the
//   census assertable from the headless suite instead of only in a running level.

#include "GNPhysicalMaterialAuthor.h"

#include "AssetRegistry/IAssetRegistry.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "HAL/FileManager.h"
#include "Logging/LogMacros.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstance.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "PhysicsEngine/BodyInstance.h"
#include "UObject/Package.h"
#include "UObject/SavePackage.h"
#include "UObject/UObjectGlobals.h"

DEFINE_LOG_CATEGORY_STATIC(LogGNPhysMat, Log, All);

namespace GNPhysMatPrivate
{
	// The three authored ordinals. These are CONSTANTS, not a lookup into the engine's enum by
	// name, for the reason in the header: Epic's PhysicsSettingsDetails.cpp:142-146 records
	// that these names are pure aliases over an integer, so a rename re-points every assigned
	// asset silently. Writing the integers down here means a future engine change that
	// reorders the enum fails a comparison instead of silently re-pointing the project.
	// Each is checked against the engine's own enumerator at the bottom of this namespace.
	static constexpr int32 OrdWetConcrete = 1;	// SurfaceType1  -> EGNSurface::WetConcrete
	static constexpr int32 OrdGravel		= 2;	// SurfaceType2  -> EGNSurface::Gravel
	static constexpr int32 OrdMetalGrate	= 3;	// SurfaceType3  -> EGNSurface::MetalGrate

	static const TCHAR* OrdinalPackageRoot = TEXT("/Game/");

	/** Fail-loud accumulator. Every reason is a stable "key: detail" token. */
	struct FReceipt
	{
		TArray<FString> Lines;
		TArray<FString> Failures;
		TMap<FString, float> Numbers;

		void Line(const FString& In) { Lines.Add(In); }
		void Fail(const FString& In) { Failures.Add(In); }
		void Num(const TCHAR* Key, const float V) { Numbers.Add(Key, V); }

		FString JoinFailures() const { return FString::Join(Failures, TEXT(" | ")); }
	};

	/** "/Game/A/B/PM_X" -> "/Game/A/B/PM_X.uasset", or empty if the path is not under /Game. */
	static FString ResolvePackageFilename(const FString& AssetPath, FString& OutFailures)
	{
		OutFailures.Reset();
		if (AssetPath.IsEmpty())
		{
			OutFailures = TEXT("assetpath.empty");
			return FString();
		}
		if (!AssetPath.StartsWith(OrdinalPackageRoot))
		{
			// Saves outside /Game produce a .uasset the project's own content pipeline never
			// sees, so this is refused rather than written somewhere inconvenient.
			OutFailures = FString::Printf(TEXT("assetpath.not_under_Game: %s"), *AssetPath);
			return FString();
		}
		const FString Filename = FPackageName::LongPackageNameToFilename(
			AssetPath, FPackageName::GetAssetPackageExtension());
		if (Filename.IsEmpty())
		{
			OutFailures = FString::Printf(TEXT("assetpath.unresolvable: %s"), *AssetPath);
			return FString();
		}
		return Filename;
	}

	/** Save `Asset` in its own outermost package, with the flags the cloth author uses. */
	static bool SaveAsset(UObject* Asset, FString& OutFailures)
	{
		OutFailures.Reset();
		UPackage* Package = Asset->GetOutermost();
		if (!Package)
		{
			OutFailures = FString::Printf(TEXT("save.no_package: %s"), *Asset->GetPathName());
			return false;
		}
		// GNClothCollectionAuthor.cpp:3068-3071 is the working call in THIS module, copied
		// rather than re-derived, and it is the reason Build.cs needs no change: SavePackage
		// is declared in Runtime/CoreUObject/Public/UObject/SavePackage.h (FSavePackageArgs at
		// :64) and CoreUObject is already a PUBLIC dependency (GrandpaNight.Build.cs:15).
		const FString Filename = FPackageName::LongPackageNameToFilename(
			Package->GetName(), FPackageName::GetAssetPackageExtension());
		FSavePackageArgs Args;
		Args.TopLevelFlags = RF_Public | RF_Standalone;
		Args.SaveFlags = SAVE_NoError;
		if (!UPackage::SavePackage(Package, Asset, *Filename, Args))
		{
			OutFailures = FString::Printf(TEXT("save.failed: %s"), *Filename);
			return false;
		}
		return true;
	}

	/**
	 * How many ON-DISK packages reference `PackageName`, or INDEX_NONE when the registry
	 * cannot answer. This is the number the shared-material guard refuses on.
	 *
	 * ⛔ WHY THIS DOES NOT NAME "AssetRegistry" IN Build.cs. IAssetRegistry::Get() is an INLINE
	 *   accessor over a singleton that CoreUObject stores for exactly this purpose --
	 *   Misc/AssetRegistryInterface.h:333-345 says "many modules try to access the singleton
	 *   (and call virtual functions on it) without linking against the AssetRegistry module".
	 *   The one symbol read here, `IAssetRegistrySingleton::Singleton`, is COREUOBJECT_API
	 *   (:345), and GetReferencers is a pure virtual called through the loaded editor object,
	 *   so no import is emitted. The HEADER comes in transitively because Engine lists
	 *   AssetRegistry in its own PublicDependencyModuleNames (Engine.Build.cs:98, with the
	 *   comment "Here until we update all modules using AssetRegistry to add a dependency on
	 *   it"). If a future engine revision drops that line this fails to COMPILE -- loud, not
	 *   silent -- and the fix is to add "AssetRegistry" to GrandpaNight.Build.cs, which this
	 *   lane may not edit.
	 *
	 * ⛔ THE RETURN VALUE IS THREE-STATE. 0 = no package references it; N = N on-disk
	 *   referencers; INDEX_NONE = the registry has NO DEPENDENCY NODE for this package (a
	 *   material created this session and not yet saved, for example). INDEX_NONE must never
	 *   be read as "not shared" -- an unknown sharing state is exactly the case that must fail
	 *   closed. "On disk references ONLY" is the engine's own wording on this overload
	 *   (AssetRegistry/IAssetRegistry.h:587-597; GetReferencers' signature at :598-600), which
	 *   is the right scope for a guard whose
	 *   job is to protect content saved in a previous session.
	 */
	static int32 CountPackageReferencers(const FString& PackageName)
	{
		if (PackageName.IsEmpty())
		{
			return INDEX_NONE;
		}
		IAssetRegistry* Registry = IAssetRegistry::Get();
		if (!Registry)
		{
			return INDEX_NONE;
		}
		TArray<FName> Referencers;
		if (!Registry->GetReferencers(FName(*PackageName), Referencers,
			UE::AssetRegistry::EDependencyCategory::Package))
		{
			return INDEX_NONE;
		}
		return Referencers.Num();
	}

	/**
	 * Which UMaterialInterface subclasses carry a writable PhysMaterial, and where.
	 *
	 * UMaterialInterface::GetPhysicalMaterial is PURE_VIRTUAL (MaterialInterface.h:758), so the
	 * question "where does this subclass store its physical material?" has no single answer in
	 * the base class. Exactly two are handled, and both are handled for a REASON rather than for
	 * convenience:
	 *   UMaterial          Material.h:464           TObjectPtr<UPhysicalMaterial> PhysMaterial
	 *   UMaterialInstance  MaterialInstance.h:687   same field, PLUS a gate at :753
	 *                       (bOverridePhysMaterial) read by MaterialInstance.cpp:2204
	 * Anything else -- UMaterialInstanceDynamic, the layered types -- is REFUSED rather than
	 * guessed at, because an unknown storage location means an unknown outcome and this project
	 * has shipped several.
	 */
	static bool IsSupportedMaterialClass(const UMaterialInterface* Interface)
	{
		return Interface &&
			(Interface->IsA<UMaterial>() || Interface->IsA<UMaterialInstance>());
	}

	/**
	 * Write `PhysMat` onto the UMaterialInterface already sitting in `Interface`.
	 *
	 * Two branches and the second one is the trap: MaterialInstance.cpp:2204 is
	 * `if (bOverridePhysMaterial)`, and its `else if (Parent)` at :2218-2220 falls through to
	 * the PARENT (`return Parent->GetPhysicalMaterial()` at :2219).
	 * A UMaterialInstance with PhysMaterial set and bOverridePhysMaterial clear therefore
	 * returns the parent's physical material and reports success doing nothing -- the exact
	 * silent-wrong-answer shape this project has shipped a settings-page soft-lock over.
	 *
	 * Returns a reason string, empty on success. Never throws, never partially writes: both
	 * writes are plain field assignments on an already-loaded object.
	 */
	static FString ApplyPhysMaterialToInterface(UMaterialInterface* Interface, UPhysicalMaterial* PhysMat)
	{
		if (!Interface)
		{
			return TEXT("slot.material_null");
		}
		if (!PhysMat)
		{
			return TEXT("physmat.null");
		}
		// ⛔ MODIFY BEFORE THE WRITE. Without this the field assignment below is an untracked
		// in-memory edit: the package is never dirty, so it reads as "not changed" to every
		// save-or-discard decision, and a receipt that claims a save is claiming a write the
		// editor did not track (RV13 finding 14 in the w99 review). UObject::Modify
		// (Object.h:308, stub :317) marks the object's package dirty and transactional.
		Interface->Modify();
		if (UMaterial* AsMaterial = Cast<UMaterial>(Interface))
		{
			// Material.h:464 -- UPROPERTY(EditAnywhere, Category=PhysicalMaterial). Read back
			// by UMaterial::GetPhysicalMaterial at Material.cpp:2404-2411, which is what
			// BodyInstance.cpp:3346 calls. A UMaterial has no override flag: if PhysMaterial is
			// null it returns GEngine->DefaultPhysMaterial, so setting it is sufficient.
			AsMaterial->PhysMaterial = PhysMat;
			return FString();
		}
		if (UMaterialInstance* AsInstance = Cast<UMaterialInstance>(Interface))
		{
			// MaterialInstance.h:687 PhysMaterial, :753 bOverridePhysMaterial. BOTH are needed.
			AsInstance->PhysMaterial = PhysMat;
			AsInstance->bOverridePhysMaterial = 1;
			return FString();
		}
		// UMaterialInterface::GetPhysicalMaterial is PURE_VIRTUAL (MaterialInterface.h:758) and
		// its other overrides are not UMaterial/UMaterialInstance. IsSupportedMaterialClass is
		// the single place that knows that, so the two cannot drift.
		if (!IsSupportedMaterialClass(Interface))
		{
			return FString::Printf(TEXT("slot.material_unsupported_class: %s"),
				*Interface->GetClass()->GetName());
		}
		return FString();
	}

	/**
	 * Read the physical material the engine's resolver will find for `Interface`, WITHOUT
	 * writing anything.
	 *
	 * Goes through UMaterialInterface::GetPhysicalMaterial (MaterialInterface.h:758,
	 * PURE_VIRTUAL; MaterialInterface.h:736 is a different declaration -- measured 5.9)
	 * rather than reading PhysMaterial directly, because that getter is what
	 * BodyInstance.cpp:3346 calls and because UMaterial's getter substitutes
	 * GEngine->DefaultPhysMaterial for null (Material.cpp:2404-2411) -- the substitution is
	 * part of the answer, and skipping it would report "no material" where the engine reports
	 * "Default". A UMaterialInstance with bOverridePhysMaterial clear is reported as its
	 * PARENT's answer (MaterialInstance.cpp:2218-2219), deliberately, not as its own field.
	 */
	static UPhysicalMaterial* ReadInterfacePhysMaterial(UMaterialInterface* Interface)
	{
		return Interface ? Interface->GetPhysicalMaterial() : nullptr;
	}
} // namespace GNPhysMatPrivate

// =========================================================================
// The ordinal table
// =========================================================================

TArray<FGNPhysicalMaterialSpec> UGNPhysicalMaterialAuthorLibrary::GetPhysicalMaterialSpecs()
{
	using namespace GNPhysMatPrivate;

	TArray<FGNPhysicalMaterialSpec> Specs;
	Specs.Reserve(3);

	FGNPhysicalMaterialSpec Wet;
	Wet.Slot			= EGNSurfaceSlot::WetConcrete;
	Wet.SurfaceOrdinal	= OrdWetConcrete;
	Wet.AssetPath		= TEXT("/Game/GrandpaNight/PhysicalMaterials/PM_GN_WetConcrete");
	Wet.DisplayName		= TEXT("WetConcrete");
	Specs.Add(Wet);

	FGNPhysicalMaterialSpec Gravel;
	Gravel.Slot			= EGNSurfaceSlot::Gravel;
	Gravel.SurfaceOrdinal	= OrdGravel;
	Gravel.AssetPath		= TEXT("/Game/GrandpaNight/PhysicalMaterials/PM_GN_Gravel");
	Gravel.DisplayName		= TEXT("Gravel");
	Specs.Add(Gravel);

	FGNPhysicalMaterialSpec Grate;
	Grate.Slot			= EGNSurfaceSlot::MetalGrate;
	Grate.SurfaceOrdinal	= OrdMetalGrate;
	Grate.AssetPath		= TEXT("/Game/GrandpaNight/PhysicalMaterials/PM_GN_MetalGrate");
	Grate.DisplayName	= TEXT("MetalGrate");
	Specs.Add(Grate);

	return Specs;
}

int32 UGNPhysicalMaterialAuthorLibrary::CountMaterialReferencers(const FString& MaterialPath)
{
	using namespace GNPhysMatPrivate;

	if (MaterialPath.IsEmpty())
	{
		return INDEX_NONE;
	}

	// Both an object path ("/Game/X/M_Y.M_Y") and a package path reduce to the package name;
	// GetReferencers' first parameter is `FName PackageName` (IAssetRegistry.h:598).
	const FString PackageName = FPackageName::ObjectPathToPackageName(MaterialPath);
	return CountPackageReferencers(PackageName);
}

#if WITH_EDITOR

// =========================================================================
// Authoring
// =========================================================================

FGNPhysicalMaterialResult UGNPhysicalMaterialAuthorLibrary::AuthorPhysicalMaterials(const bool bAllowOrdinalCorrection)
{
	using namespace GNPhysMatPrivate;

	FGNPhysicalMaterialResult R;
	FReceipt Rec;

	// Ordinals must be EXACTLY 1, 2, 3. Two independent checks, because the second is the one
	// that would matter: the literal table above could be edited without the engine enum being
	// touched, or vice versa, and the two disagreeing is precisely the state where assets get
	// written to slots the audio table will not read.
	static_assert(OrdWetConcrete == static_cast<int32>(SurfaceType1),
		"OrdWetConcrete must be the EPhysicalSurface integer of SurfaceType1");
	static_assert(OrdGravel == static_cast<int32>(SurfaceType2),
		"OrdGravel must be the EPhysicalSurface integer of SurfaceType2");
	static_assert(OrdMetalGrate == static_cast<int32>(SurfaceType3),
		"OrdMetalGrate must be the EPhysicalSurface integer of SurfaceType3");
	// And the reason 1/2/3 and not 0/1/2: slot 0 is the engine's null fallback.
	static_assert(OrdWetConcrete != static_cast<int32>(SurfaceType_Default),
		"Ordinal 0 is SurfaceType_Default and is the null fallback -- never author a project asset onto it");
	// And they must not collide with the sentinel.
	static_assert(OrdMetalGrate < static_cast<int32>(SurfaceType_Max),
		"An authored ordinal must stay below SurfaceType_Max");

	const TArray<FGNPhysicalMaterialSpec> Specs = GetPhysicalMaterialSpecs();

	// Pass 1 -- load or create all three. Nothing is saved until pass 2, so a refusal on the
	// third leaves ZERO new .uassets on disk. Three surfaces where two resolve to WetConcrete is
	// the defect this lane exists to remove; writing two and stopping would reproduce it in a
	// new place.
	TArray<UPhysicalMaterial*> Created;
	Created.Reserve(Specs.Num());

	for (const FGNPhysicalMaterialSpec& Spec : Specs)
	{
		Rec.Line(FString::Printf(TEXT("spec ordinal=%d name=%s path=%s"),
			Spec.SurfaceOrdinal, *Spec.DisplayName, *Spec.AssetPath));

		if (Spec.SurfaceOrdinal != OrdWetConcrete &&
			Spec.SurfaceOrdinal != OrdGravel &&
			Spec.SurfaceOrdinal != OrdMetalGrate)
		{
			Rec.Fail(FString::Printf(TEXT("ordinal.not_1_2_3: %d for %s"),
				Spec.SurfaceOrdinal, *Spec.AssetPath));
			continue;
		}

		FString PathFailure;
		const FString Filename = ResolvePackageFilename(Spec.AssetPath, PathFailure);
		if (!PathFailure.IsEmpty())
		{
			Rec.Fail(PathFailure);
			continue;
		}

		// UObject::StaticLoadObject / TryLoad rather than a bare NewObject, so an existing asset
		// is CORRECTED rather than shadowed. A second UPhysicalMaterial in a loaded package is
		// an asset-name collision, and the failure would appear as the old values persisting.
		UPhysicalMaterial* PhysMat = LoadObject<UPhysicalMaterial>(nullptr, *Spec.AssetPath);
		if (!PhysMat)
		{
			// CreatePackage is UObject/UObjectGlobals.h (CoreUObject, already a PUBLIC dep,
			// GrandpaNight.Build.cs:15). Same call the cloth author makes at
			// GNClothCollectionAuthor.cpp:3937.
			UPackage* Package = CreatePackage(*Spec.AssetPath);
			if (!Package)
			{
				Rec.Fail(FString::Printf(TEXT("package.create_failed: %s"), *Spec.AssetPath));
				continue;
			}
			// UObjectGlobals.h:1979 is
			//   NewObject(UObject* Outer, FName Name, EObjectFlags Flags, UObject* Template,
			//              bool bCopyTransientsFromClassDefaults, FObjectInstancingGraph*, ...)
			// so the Name is an FName and the OUTER ALREADY CARRIES THE PATH. The name must
			// therefore be the SHORT asset name; handing NewObject the full "/Game/.../PM_X"
			// asks for an object with that whole string as its name inside a package with the
			// same path, which is a different object and a load-time name collision on the next
			// open. FPackageName::GetLongPackageAssetName is PackageName.h:184.
			const FString ShortName = FPackageName::GetLongPackageAssetName(Spec.AssetPath);
			PhysMat = NewObject<UPhysicalMaterial>(Package, FName(*ShortName),
				RF_Public | RF_Standalone | RF_Transactional);
			if (!PhysMat)
			{
				Rec.Fail(FString::Printf(TEXT("asset.new_object_failed: %s"), *Spec.AssetPath));
				continue;
			}
			if (PhysMat->GetName() != ShortName)
			{
				// The object exists under the name we asked for; this is the cheap end-of-the-road
				// probe that catches a package whose CONTENTS disagree with its path, which is
				// the failure mode of creating an asset with the wrong Outer.
				Rec.Fail(FString::Printf(TEXT("asset.name_mismatch: wanted %s, got %s (package %s)"),
					*ShortName, *PhysMat->GetName(), *Package->GetName()));
				continue;
			}
			Rec.Line(FString::Printf(TEXT("created %s (outer=%s name=%s)"), *Filename,
				*Package->GetName(), *PhysMat->GetName()));

			// SurfaceType is TEnumAsByte<EPhysicalSurface> (PhysicalMaterial.h:180-181). The
			// assignment is the whole point of the asset: DetermineSurfaceType
			// (PhysicalMaterial.cpp:186-193) returns this integer verbatim.
			PhysMat->SurfaceType = static_cast<EPhysicalSurface>(Spec.SurfaceOrdinal);
			Rec.Num(TEXT("created_count"), 1.0f);
		}
		else
		{
			// An existing asset with a DIFFERENT ordinal is the signature of a renumbering
			// accident -- Epic's PhysicsSettingsDetails.cpp:142-146 says the names are pure
			// aliases over the integer, so a rename re-points assignments with no warning, and
			// the damage is only visible here, on the asset.
			const int32 Existing = static_cast<int32>(PhysMat->SurfaceType);
			if (Existing != Spec.SurfaceOrdinal)
			{
				if (!bAllowOrdinalCorrection)
				{
					Rec.Fail(FString::Printf(
						TEXT("ordinal.mismatch: %s holds %d, spec says %d (pass AllowOrdinalCorrection "
							 "to overwrite -- check for a renumber first)"),
						*Spec.AssetPath, Existing, Spec.SurfaceOrdinal));
					continue;
				}
				Rec.Line(FString::Printf(TEXT("ordinal.corrected %s %d -> %d"),
					*Spec.AssetPath, Existing, Spec.SurfaceOrdinal));
			}
			PhysMat->SurfaceType = static_cast<EPhysicalSurface>(Spec.SurfaceOrdinal);
			Rec.Num(TEXT("reused_count"), 1.0f);
		}

		Created.Add(PhysMat);
	}

	// Refuse the whole set rather than save a partial one.
	if (Rec.Failures.Num() > 0)
	{
		R.Lines		= Rec.Lines;
		R.Numbers	= Rec.Numbers;
		R.Failures	= Rec.JoinFailures();
		R.bPassed	= false;
		UE_LOG(LogGNPhysMat, Error,
			TEXT("[GNLog] physmat author REFUSED (%d failure(s), 0 saved): %s"),
			Rec.Failures.Num(), *R.Failures);
		return R;
	}

	// Pass 2 -- save. Every save is reported by NAME and BY the file size afterwards, because a
	// UPhysicalMaterial that saves as an empty shell is the same class of defect as a cloth
	// asset with no sim data: it exists, it opens, it resolves to the default.
	for (int32 Index = 0; Index < Created.Num(); ++Index)
	{
		UPhysicalMaterial* PhysMat = Created[Index];
		if (!PhysMat)
		{
			Rec.Fail(FString::Printf(TEXT("save.null_entry: index %d"), Index));
			continue;
		}

		// PostEditChangeProperty is declared PHYSICSCORE_API under `#if WITH_EDITOR`
		// (PhysicalMaterial.h:225). ⛔ THE CALL GRAPH THIS COMMENT USED TO CLAIM IS WRONG: it
		// said the function "calls RebuildPhysicalMaterials (:226)". Re-read against UE 5.9,
		// PostEditChangeProperty (PhysicalMaterial.cpp:70-88) calls GetPhysicsMaterial() and
		// FChaosEngineInterface::UpdateMaterial on THIS material's handle; RebuildPhysicalMaterials
		// is a SEPARATE static (:91-104) that walks every UPhysicalMaterial in the process, and
		// nothing on this path calls it. PostEditChange() is the parameterless forwarder
		// (UObject/Object.h:471, COREUOBJECT_API) and it is still the right call here -- the
		// engine's own hook for "this asset changed" -- because the property-name plumbing of the
		// Event form adds nothing for a single integer.
		PhysMat->PostEditChange();

		FString SaveFailure;
		if (!SaveAsset(PhysMat, SaveFailure))
		{
			Rec.Fail(SaveFailure);
			continue;
		}

		const FString Filename = FPackageName::LongPackageNameToFilename(
			PhysMat->GetOutermost()->GetName(), FPackageName::GetAssetPackageExtension());
		const int64 Bytes = IFileManager::Get().FileSize(*Filename);
		Rec.Line(FString::Printf(TEXT("saved %s ordinal=%d bytes=%lld"),
			*Filename, static_cast<int32>(PhysMat->SurfaceType), static_cast<long long>(Bytes)));
		Rec.Num(TEXT("saved_bytes"), static_cast<float>(Bytes));

		// A physical material that saved to almost nothing is an empty shell. UPhysicalMaterial
		// has ~15 reflected float/enum properties (PhysicalMaterial.h:113-215), so a real one
		// is comfortably over 1 kB; anything under that means the object had nothing to write
		// and the surface will silently resolve to Default again.
		if (Bytes > 0 && Bytes < 1024)
		{
			Rec.Fail(FString::Printf(TEXT("save.suspiciously_small: %s is %lld B"),
				*Filename, static_cast<long long>(Bytes)));
		}
	}

	R.Lines		= Rec.Lines;
	R.Numbers	= Rec.Numbers;
	R.Failures	= Rec.JoinFailures();
	R.bPassed	= (R.Failures.IsEmpty());

	// Rec.Numbers is TMap<FString, float>, so FindRef returns a FLOAT. %d on a float trips
	// UE's format-string checker (DNeedsIntegerArg); %.0f prints these counts as integers.
	UE_LOG(LogGNPhysMat, Log, TEXT("[GNLog] physmat author %s created=%.0f reused=%.0f: %s"),
		R.bPassed ? TEXT("PASSED") : TEXT("FAILED"),
		Rec.Numbers.FindRef(TEXT("created_count")),
		Rec.Numbers.FindRef(TEXT("reused_count")),
		R.bPassed ? TEXT("") : *R.Failures);

	return R;
}

FGNPhysicalMaterialResult UGNPhysicalMaterialAuthorLibrary::AssignSurfaceToMeshSlots(
	const FString& MeshPath, const EGNSurfaceSlot Surface, const TArray<int32>& SlotIndices,
	const FString& PhysicalMaterialPath, FString& Failures)
{
	using namespace GNPhysMatPrivate;

	FGNPhysicalMaterialResult R;
	FReceipt Rec;
	Failures.Reset();

	// ---- the physical material must exist and carry the ordinal this slot names ---------
	UPhysicalMaterial* PhysMat = LoadObject<UPhysicalMaterial>(nullptr, *PhysicalMaterialPath);
	if (!PhysMat)
	{
		R.Failures = Failures = FString::Printf(
			TEXT("physmat.load_failed: %s -- run AuthorPhysicalMaterials first"), *PhysicalMaterialPath);
		return R;
	}

	const int32 WantedOrdinal =
		(Surface == EGNSurfaceSlot::Gravel)		? OrdGravel		:
		(Surface == EGNSurfaceSlot::MetalGrate)	? OrdMetalGrate	:
		(Surface == EGNSurfaceSlot::WetConcrete)	? OrdWetConcrete	: INDEX_NONE;
	if (WantedOrdinal == INDEX_NONE)
	{
		R.Failures = Failures = TEXT(
			"surface.refused: EGNSurfaceSlot::Default is the engine's null fallback "
			"(ChaosEngineInterface.h:22, PhysicalMaterial.cpp:187-190) and is never authored");
		return R;
	}
	if (static_cast<int32>(PhysMat->SurfaceType) != WantedOrdinal)
	{
		// Authoring a slot as Gravel while pointing at a WetConcrete asset is the exact
		// mis-pointing this whole file is built to prevent, and it would produce a plausible
		// result -- a saved mesh whose audio reads as concrete while the caller believes it
		// read gravel.
		R.Failures = Failures = FString::Printf(
			TEXT("physmat.ordinal_mismatch: %s holds ordinal %d, slot %s means ordinal %d"),
			*PhysicalMaterialPath, static_cast<int32>(PhysMat->SurfaceType),
			*UEnum::GetValueAsString(Surface), WantedOrdinal);
		return R;
	}

	// ---- the mesh ---------------------------------------------------------------------
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *MeshPath);
	if (!Mesh)
	{
		R.Failures = Failures = FString::Printf(TEXT("mesh.load_failed: %s"), *MeshPath);
		return R;
	}

	// UStaticMesh::GetStaticMaterials() -- StaticMesh.h:1146 (mutable) / :1155 (const) -- is
	// the RENDER MATERIAL SLOT array, declared at :1114-1115 with
	// BlueprintGetter=GetStaticMaterials. Its element is FStaticMaterial, StaticMesh.h:505, and
	// the field that holds the material is `MaterialInterface` at :526. NOT `UBodySetup` --
	// see the header. (All five lines re-read against UE 5.9 on 2026-12-07; the 5.8 numbers
	// this comment shipped with were 10-20 lines low and pointed at unrelated declarations.)
	TArray<FStaticMaterial>& Slots = Mesh->GetStaticMaterials();
	if (Slots.Num() == 0)
	{
		R.Failures = Failures = FString::Printf(TEXT("mesh.no_render_slots: %s"), *MeshPath);
		return R;
	}
	Rec.Line(FString::Printf(TEXT("mesh %s render_slots=%d"), *MeshPath, Slots.Num()));

	// An empty SlotIndices means every slot. Resolved to an explicit set so the loop below has
	// one code path and the receipt lists every index it touched.
	TArray<int32> Targets;
	if (SlotIndices.Num() > 0)
	{
		Targets = SlotIndices;
	}
	else
	{
		for (int32 Index = 0; Index < Slots.Num(); ++Index)
		{
			Targets.Add(Index);
		}
	}

	int32 Written = 0;
	int32 Refused = 0;

	// ---- PHASE 1: VALIDATE EVERY TARGET SLOT, WRITING NOTHING -----------------------------
	// ⛔ THIS PHASE EXISTS BECAUSE A SINGLE-PASS LOOP IS A REAL DEFECT, not a style preference.
	//   A write is an in-memory mutation of a LOADED asset, and it happens whether or not this
	//   function ends up refusing. A single-pass loop that writes slot 0, then refuses on slot 1,
	//   leaves the mesh unsaved and the material DIRTY in the editor session -- so the change is
	//   not on disk but is live, and an unrelated "save all" writes it out with no log line and
	//   no test failing. That is precisely the class of silent partial state this project's
	//   warning archive is made of. Validating first makes "refused" mean "nothing was touched",
	//   which is a claim the receipt can then actually make -- and there is a number for it,
	//   mutated_before_refusal, so it is measured rather than promised.
	//
	// SlotChecks runs in parallel with Targets. Refused counts the entries carrying a reason.
	struct FSlotCheck
	{
		UMaterialInterface* Interface = nullptr;
		int32 ExistingOrdinal = INDEX_NONE;
		FString Refusal;
	};
	TArray<FSlotCheck> SlotChecks;
	SlotChecks.Reserve(Targets.Num());

	for (const int32 Index : Targets)
	{
		FSlotCheck Check;

		if (!Slots.IsValidIndex(Index))
		{
			Check.Refusal = FString::Printf(TEXT("slot.index_out_of_range: %d (mesh has %d)"),
				Index, Slots.Num());
		}
		else
		{
			UMaterialInterface* Interface = Slots[Index].MaterialInterface.Get();
			const FString InterfacePath = Interface ? Interface->GetPathName() : FString(TEXT("<null>"));
			Rec.Line(FString::Printf(TEXT("slot %d material=%s"), Index, *InterfacePath));

			if (!Interface)
			{
				Check.Refusal = FString::Printf(TEXT("slot.material_null: %s slot %d"),
					*MeshPath, Index);
			}
			else if (!IsSupportedMaterialClass(Interface))
			{
				// Checked HERE, in phase 1, so an unsupported subclass is refused BEFORE
				// anything is written. ApplyPhysMaterialToInterface's two branches are UMaterial
				// (Material.h:464) and UMaterialInstance (MaterialInstance.h:687 + :753);
				// anything else has a storage location this file cannot see, and guessing is
				// how a surface silently does not take.
				Check.Refusal = FString::Printf(TEXT("slot.material_unsupported_class: %s"),
					*Interface->GetClass()->GetName());
			}
			else
			{
				// ⛔ AND THE REFUSAL THAT MATTERS, which is the shared-material one. A material
				// already carrying a different, non-default surface is OWNED; writing here
				// re-points every OTHER mesh that shares it, silently. Measured, not
				// hypothetical: _staging/build/level_materials_report.txt:532-541 puts
				// M_Tower_Metal in the slot of TEN tower meshes, and :546/:552 puts
				// M_Home_Courtyard in two. Writing MetalGrate onto M_Tower_Metal would make the
				// tank, the finial, the shop-window bridge, the ladder and the shaft all report
				// grating -- no error, no warning, and a footstep system that is now confidently
				// wrong on seven meshes instead of quietly wrong on all of them. The caller must
				// duplicate the shared material first; this lane does not create materials.
				Check.Interface = Interface;
				UPhysicalMaterial* Existing = ReadInterfacePhysMaterial(Interface);
				Check.ExistingOrdinal = Existing ? static_cast<int32>(Existing->SurfaceType)
					: INDEX_NONE;

				// A write that does not change the resolved ordinal is not a re-point -- it
				// writes the value that is already there -- so it is allowed and a re-run of
				// the author is idempotent. Everything else falls through to the sharing gate.
				const bool bChangesOrdinal = Check.ExistingOrdinal != WantedOrdinal;

				if (Check.ExistingOrdinal != INDEX_NONE &&
					Check.ExistingOrdinal != static_cast<int32>(SurfaceType_Default) &&
					Check.ExistingOrdinal != WantedOrdinal)
				{
					Check.Refusal = FString::Printf(
						TEXT("slot.material_owned_by_another_surface: %s slot %d holds %s ordinal %d, "
							 "requested ordinal %d -- DUPLICATE the material first; it is shared"),
						*MeshPath, Index, *InterfacePath, Check.ExistingOrdinal, WantedOrdinal);
				}
				else if (bChangesOrdinal)
				{
					// ⛔ THE SECOND GATE, and the reason ownership alone was not enough: an
					// UNASSIGNED material shared by ten meshes carries ordinal 0, so the FIRST
					// write onto it succeeded and re-pointed all ten. The Asset Registry's
					// on-disk referencer count is the only measurement of "shared" available
					// without a caller-supplied mesh list. INDEX_NONE means the registry knows
					// no dependency node for the package -- an unknown, and an unknown must
					// REFUSE: a false allow silently corrupts every mesh that shares it, while
					// a false refusal is visible in the receipt and has an obvious remedy.
					const UPackage* MaterialPackage = Interface->GetOutermost();
					const FString MaterialPackageName = MaterialPackage ? MaterialPackage->GetName()
						: FString();
					const int32 Referencers = CountPackageReferencers(MaterialPackageName);
					if (Referencers == INDEX_NONE)
					{
						Check.Refusal = FString::Printf(
							TEXT("slot.material_sharing_unverified: %s slot %d -- the Asset Registry has no dependency node for %s, so whether it is shared CANNOT be verified. Save the material (or duplicate it for this mesh) and re-run; an unverified sharing state is refused rather than guessed"),
							*MeshPath, Index, *InterfacePath);
					}
					else if (Referencers > 1)
					{
						Check.Refusal = FString::Printf(
							TEXT("slot.material_shared: %s slot %d -- %s is referenced by %d on-disk package(s); writing it re-points EVERY mesh that shares it. DUPLICATE the material for this mesh first"),
							*MeshPath, Index, *InterfacePath, Referencers);
					}
				}
			}
		}

		if (!Check.Refusal.IsEmpty())
		{
			Rec.Fail(Check.Refusal);
			++Refused;
		}
		SlotChecks.Add(Check);
	}

	// ---- ONE REFUSAL, ZERO WRITES ------------------------------------------------------
	if (Refused > 0)
	{
		Rec.Num(TEXT("slots_written"), 0.0f);
		Rec.Num(TEXT("slots_refused"), static_cast<float>(Refused));
		Rec.Num(TEXT("saved"), 0.0f);
		Rec.Num(TEXT("mutated_before_refusal"), 0.0f);
		R.Lines		= Rec.Lines;
		R.Numbers	= Rec.Numbers;
		R.Failures	= Rec.JoinFailures();
		R.bPassed	= false;
		Failures	= R.Failures;
		UE_LOG(LogGNPhysMat, Error,
			TEXT("[GNLog] physmat assign REFUSED %s (%d target slot(s), %d refused, 0 written, 0 mutated, 0 saved): %s"),
			*MeshPath, Targets.Num(), Refused, *R.Failures);
		return R;
	}

	// ---- PHASE 2: WRITE ----------------------------------------------------------------
	// Every target passed phase 1, so nothing below can refuse on account of a slot.
	TArray<UMaterialInterface*> ChangedInterfaces;	// distinct outer packages are what get saved
	bool bAnySlotPointerChanged = false;			// true = the MESH asset itself changed

	for (int32 CheckIndex = 0; CheckIndex < SlotChecks.Num(); ++CheckIndex)
	{
		const int32 Index = Targets[CheckIndex];
		UMaterialInterface* Interface = SlotChecks[CheckIndex].Interface;
		UMaterialInterface* const SlotPointerBefore = Slots[Index].MaterialInterface.Get();

		const FString WriteFailure = ApplyPhysMaterialToInterface(Interface, PhysMat);
		if (!WriteFailure.IsEmpty())
		{
			// Unreachable given phase 1, and REPORTED rather than asserted away: if a future
			// edit adds a refusal inside ApplyPhysMaterialToInterface, the bug must surface as a
			// write that did not take rather than as a green run.
			Rec.Fail(FString::Printf(
				TEXT("slot.%s: %s slot %d (UNREACHABLE: phase 1 accepted this slot)"),
				*WriteFailure, *MeshPath, Index));
			++Refused;
			continue;
		}

		// Re-read through the engine's own getter rather than trusting the field write. The two
		// are different claims, and this project has been wrong about exactly that gap.
		UPhysicalMaterial* Check = ReadInterfacePhysMaterial(Interface);
		const int32 CheckOrdinal = Check ? static_cast<int32>(Check->SurfaceType) : INDEX_NONE;
		if (CheckOrdinal != WantedOrdinal)
		{
			Rec.Fail(FString::Printf(
				TEXT("slot.readback_mismatch: %s slot %d reads ordinal %d after writing %d"),
				*MeshPath, Index, CheckOrdinal, WantedOrdinal));
			++Refused;
			continue;
		}

		// Did the SLOT ARRAY itself change? ApplyPhysMaterialToInterface writes a field on the
		// material, not the pointer, so this is normally false -- but it is measured rather than
		// assumed, and it is the only condition under which the MESH package needs a save.
		const bool bPointerChanged = Slots[Index].MaterialInterface.Get() != SlotPointerBefore;
		bAnySlotPointerChanged |= bPointerChanged;

		ChangedInterfaces.AddUnique(Interface);
		Rec.Line(FString::Printf(TEXT("slot %d written ordinal=%d"), Index, CheckOrdinal));
		++Written;
	}

	Rec.Num(TEXT("slots_written"), static_cast<float>(Written));
	Rec.Num(TEXT("slots_refused"), static_cast<float>(Refused));

	// A read-back failure still means unsaved -- but the memory is already dirty by this point,
	// which is the whole reason phase 1 exists. Refusing to save is the only correct move, and
	// the receipt says so with a number rather than a prose apology.
	if (Refused > 0)
	{
		Rec.Num(TEXT("saved"), 0.0f);
		Rec.Num(TEXT("mutated_before_refusal"), static_cast<float>(Written));
		R.Lines		= Rec.Lines;
		R.Numbers	= Rec.Numbers;
		R.Failures	= Rec.JoinFailures();
		R.bPassed	= false;
		Failures	= R.Failures;
		UE_LOG(LogGNPhysMat, Error,
			TEXT("[GNLog] physmat assign REFUSED ON READBACK %s (%d written, 0 saved; those %d slot(s) ")
			TEXT("ARE MUTATED IN MEMORY -- discard the editor session without saving): %s"),
			*MeshPath, Written, Written, *R.Failures);
		return R;
	}

	// ⛔ THE MATERIAL'S PACKAGE CARRIES THE ASSIGNMENT, NOT THE MESH'S. UMaterial::PhysMaterial
	//   (Material.h:464) and UMaterialInstance::PhysMaterial + bOverridePhysMaterial
	//   (MaterialInstance.h:687/:753) are fields of the MATERIAL asset. The mesh's render-slot
	//   array still points at the same UMaterialInterface before and after -- verified per slot
	//   above, not assumed -- so saving the mesh would persist nothing of the change. That was
	//   the defect RV13 finding 14 in the w99 review names: the shipped content was correct
	//   only because _staging/build/w11b_cloth_and_physmat.py:226-227 called save_directory(...,
	//   recursive=True) afterwards, a step this function's own receipt never mentioned.
	//
	//   Each distinct material package written is saved here, and `saved` counts PACKAGES. The
	//   mesh is saved only when a slot POINTER changed, which is the one way this function can
	//   modify the mesh asset itself.
	int32 SavedPackageCount = 0;
	TSet<FString> SavedPackageNames;

	for (UMaterialInterface* Interface : ChangedInterfaces)
	{
		if (Interface == nullptr)
		{
			continue;
		}
		UPackage* MaterialPackage = Interface->GetOutermost();
		if (!MaterialPackage)
		{
			Rec.Fail(FString::Printf(TEXT("save.no_package: %s"), *Interface->GetPathName()));
			continue;
		}
		const FString PackageName = MaterialPackage->GetName();
		if (SavedPackageNames.Contains(PackageName))
		{
			continue;
		}

		FString SaveFailure;
		if (!SaveAsset(Interface, SaveFailure))
		{
			Rec.Fail(SaveFailure);
			continue;
		}

		const FString Filename = FPackageName::LongPackageNameToFilename(
			PackageName, FPackageName::GetAssetPackageExtension());
		const int64 Bytes = IFileManager::Get().FileSize(*Filename);
		Rec.Line(FString::Printf(TEXT("saved material %s bytes=%lld"),
			*Filename, static_cast<long long>(Bytes)));
		SavedPackageNames.Add(PackageName);
		++SavedPackageCount;
	}

	if (bAnySlotPointerChanged)
	{
		Mesh->PostEditChange();
		FString MeshSaveFailure;
		if (!SaveAsset(Mesh, MeshSaveFailure))
		{
			Rec.Fail(MeshSaveFailure);
		}
		else
		{
			Rec.Line(FString::Printf(TEXT("saved mesh %s"), *MeshPath));
			++SavedPackageCount;
		}
	}

	Rec.Num(TEXT("saved"), static_cast<float>(SavedPackageCount));

	R.Lines		= Rec.Lines;
	R.Numbers	= Rec.Numbers;
	R.Failures	= Rec.JoinFailures();
	R.bPassed	= R.Failures.IsEmpty();
	Failures	= R.Failures;

	UE_LOG(LogGNPhysMat, Log,
		TEXT("[GNLog] physmat assign %s ordinal=%d slots_written=%d saved_packages=%d %s"),
		*MeshPath, WantedOrdinal, Written, SavedPackageCount, R.bPassed ? TEXT("") : *R.Failures);

	return R;
}

#else // !WITH_EDITOR -- the SHIPPING stub

// Authoring writes .uasset packages and calls UPhysicalMaterial::PostEditChange, which is
// declared under `#if WITH_EDITOR` (PhysicalMaterial.h:225). Guarding is not optional
// decoration: the alternative is depending on an editor module, which is precisely what broke
// the SHIPPING target on 2026-10-04 (GrandpaNight.Build.cs:169-202, enforced by
// Tests/GNModuleBoundaryTests.cpp). The stub refuses with the attempted paths NAMED, because a
// refusal that does not say what it refused leaves the reader guessing whether the call happened.

FGNPhysicalMaterialResult UGNPhysicalMaterialAuthorLibrary::AuthorPhysicalMaterials(const bool bAllowOrdinalCorrection)
{
	FGNPhysicalMaterialResult R;
	R.bPassed = false;
	R.Lines.Add(FString::Printf(
		TEXT("AuthorPhysicalMaterials is an AUTHORING operation and is compiled out of a non-editor ")
		TEXT("build (AllowOrdinalCorrection=%d). It calls UPhysicalMaterial::PostEditChange, which is ")
		TEXT("`#if WITH_EDITOR` (PhysicalMaterial.h:225), and UPackage::SavePackage on a new ")
		TEXT("package. Reach it in the editor; the surface values it writes are saved INTO the ")
		TEXT("assets and need no editor at runtime."),
		bAllowOrdinalCorrection ? 1 : 0));
	R.Failures = R.Lines[0];
	return R;
}

FGNPhysicalMaterialResult UGNPhysicalMaterialAuthorLibrary::AssignSurfaceToMeshSlots(
	const FString& MeshPath, const EGNSurfaceSlot Surface, const TArray<int32>& SlotIndices,
	const FString& PhysicalMaterialPath, FString& Failures)
{
	FGNPhysicalMaterialResult R;
	R.bPassed = false;
	R.Lines.Add(FString::Printf(
		TEXT("AssignSurfaceToMeshSlots is an AUTHORING operation and is compiled out of a non-editor ")
		TEXT("build: mesh=%s surface=%s slots=%d physmat=%s. UMaterialInterface::Modify and the ")
		TEXT("MATERIAL package save are editor-time; assign in the editor, and the value is saved INTO ")
		TEXT("the material asset the slot already points at."),
		*MeshPath, *UEnum::GetValueAsString(Surface), SlotIndices.Num(), *PhysicalMaterialPath));
	R.Failures = Failures = R.Lines[0];
	return R;
}

#endif // WITH_EDITOR

// =========================================================================
// Census -- NOT editor-gated, and deliberately so
// =========================================================================

FGNSurfaceCensus UGNPhysicalMaterialAuthorLibrary::CensusMeshSurfaces(const FString& MeshPath)
{
	using namespace GNPhysMatPrivate;

	FGNSurfaceCensus Out;
	Out.MeshPath = MeshPath;

	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *MeshPath);
	if (!Mesh)
	{
		Out.Failures = FString::Printf(TEXT("mesh.load_failed: %s"), *MeshPath);
		return Out;
	}

	// The engine's OWN resolver, reached without a world. Line numbers re-read against UE 5.9
	// on 2026-12-07; the ones this comment shipped with were 5.8 and 7-13 lines low.
	//
	// FBodyInstance::GetComplexPhysicalMaterials(const FBodyInstance*, TWeakObjectPtr<
	// UPrimitiveComponent>, TArray<UPhysicalMaterial*>&, TArray<FPhysicalMaterialMaskParams>*,
	// IPhysicsBodyInstanceOwner*) -- BodyInstance.h:940, implemented BodyInstance.cpp:3285.
	// Three requirements, all load-bearing:
	//   * a non-null FBodyInstance: :3287 is `if (!ensure(BodyInstance)) { return; }`, so a
	//     default-constructed stack FBodyInstance is MANDATORY. It is public (BodyInstance.h:745
	//     is its public constructor; the struct's PhysMaterialOverride sits at :686)
	//     and it is not a dummy -- it is the `this` the real resolver indexes.
	//   * GEngine->DefaultPhysMaterial non-null: :3302-3306 logs an error and returns NOTHING
	//     otherwise, which would read as "zero slots" rather than as a missing engine init.
	//     EditorContext guarantees it, and the gate below CHECKS it rather than trusting it.
	//   * an IPhysicsBodyInstanceOwner, taken here as the TWeakObjectPtr<UPrimitiveComponent>
	//     overload parameter and resolved by GetEffectiveBodyInstanceOwner
	//     (BodyInstance.cpp:3169). An UNREGISTERED component is enough -- no world, no PIE.
	// That last point is the whole reason this is assertable from the headless suite: the
	// footstep surface system finally has an instrument that does not need a running level.
	//
	// ⛔ AND THE ENGINE'S BAIL-OUT IS THE DEFAULT-VALUED-INSTRUMENT TRAP IN ENGINE FORM.
	//   `if(!GEngine || !GEngine->DefaultPhysMaterial) { log; return; }` leaves OutPhysMaterials
	//   EMPTY, which this function would otherwise report as `bLoaded=true, slots=0` -- a
	//   missing engine init wearing the exact shape of "this mesh has no render slots". The
	//   gate below turns that into a named failure and leaves bLoaded false, so no caller can
	//   compare the zero.
	if (GEngine == nullptr || GEngine->DefaultPhysMaterial == nullptr)
	{
		Out.Failures = FString::Printf(
			TEXT("engine.default_physmat_missing: GEngine=%s, GEngine->DefaultPhysMaterial=%s -- ")
			TEXT("the engine's resolver returns an EMPTY array in this state ")
			TEXT("(BodyInstance.cpp:3302-3306), which would read as a mesh with no render slots"),
			GEngine ? TEXT("set") : TEXT("null"),
			(GEngine && GEngine->DefaultPhysMaterial) ? TEXT("set") : TEXT("null"));
		return Out;
	}

	FBodyInstance BodyInstance;
	UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(GetTransientPackage());
	if (!Component)
	{
		Out.Failures = TEXT("component.new_object_failed");
		return Out;
	}
	Component->SetStaticMesh(Mesh);

	TArray<UPhysicalMaterial*> Resolved;
	FBodyInstance::GetComplexPhysicalMaterials(&BodyInstance, Component, Resolved, nullptr, nullptr);
	// NewObject'd against the transient package with no outer chain, so it is unreachable and
	// collected on the next GC. It is not registered to a world, so there is nothing to unregister.

	Out.SlotCount = Resolved.Num();
	Out.bLoaded = true;

	for (int32 Index = 0; Index < Resolved.Num(); ++Index)
	{
		FGNSurfaceSlotReport SlotReport;
		SlotReport.SlotIndex = Index;

		// The material that produced this physical material, read off the mesh's own render
		// slots (StaticMesh.h:1114-1115 StaticMaterials; FStaticMaterial::MaterialInterface at
		// :526). Reported so a refusal from AssignSurfaceToMeshSlots can be
		// matched to a census row.
		const TArray<FStaticMaterial>& RenderSlots = Mesh->GetStaticMaterials();
		if (RenderSlots.IsValidIndex(Index) && IsValid(RenderSlots[Index].MaterialInterface.Get()))
		{
			SlotReport.MaterialPath = RenderSlots[Index].MaterialInterface->GetPathName();
		}

		UPhysicalMaterial* ResolvedMat = Resolved[Index];
		// UPhysicalMaterial::DetermineSurfaceType -- PhysicalMaterial.h:242, PHYSICSCORE_API,
		// implemented PhysicalMaterial.cpp:186-193. Called with the RESOLVED material, which is
		// never null here because the resolver substitutes GEngine->DefaultPhysMaterial per slot
		// (BodyInstance.cpp:3342). Passing the resolver's output through the engine's own
		// decision function, rather than reading SurfaceType directly, is what makes this a
		// census of the real answer and not of our own guess at it.
		const EPhysicalSurface SurfaceType = UPhysicalMaterial::DetermineSurfaceType(ResolvedMat);
		SlotReport.SurfaceOrdinal = static_cast<int32>(SurfaceType);
		if (ResolvedMat)
		{
			SlotReport.Notes = FString::Printf(TEXT("physmat=%s"),
				*ResolvedMat->GetPathName());
		}

		Out.DistinctOrdinals.AddUnique(SlotReport.SurfaceOrdinal);
		Out.Slots.Add(SlotReport);
	}

	// Labels from THIS module's table. Deliberately not EGNSurface -- see the header.
	for (const int32 Ordinal : Out.DistinctOrdinals)
	{
		const TCHAR* Label = TEXT("Unknown");
		switch (Ordinal)
		{
		case 0: Label = TEXT("Default"); break;
		case OrdWetConcrete: Label = TEXT("WetConcrete"); break;
		case OrdGravel: Label = TEXT("Gravel"); break;
		case OrdMetalGrate: Label = TEXT("MetalGrate"); break;
		default: break;
		}
		Out.DistinctSurfaces.Add(Label);
	}

	// The number the whole lane turns on. 1 means the mesh cannot discriminate: every step on it
	// resolves to the same surface. ⛔ THIS COMMENT USED TO SAY the project was in that state on
	// all four levels "because there are zero PhysicalMaterial assets (0 in 643 Content
	// packages)". That is FALSE and it is the kind of false that manufactures work: four
	// .uasset files exist under Content/GrandpaNight/PhysicalMaterials/ (PM_GN_Default,
	// PM_GN_WetConcrete, PM_GN_Gravel, PM_GN_MetalGrate), and the floors of all four levels
	// census as ordinal 1. Read the number this function returns, not a stale claim about it.
	Out.Numbers.Add(TEXT("distinct_ordinals"), static_cast<float>(Out.DistinctOrdinals.Num()));
	Out.Numbers.Add(TEXT("slot_count"), static_cast<float>(Out.SlotCount));

	UE_LOG(LogGNPhysMat, Log,
		TEXT("[GNLog] physmat census mesh=%s slots=%d distinct_ordinals=%d [%s]"),
		*MeshPath, Out.SlotCount, Out.DistinctOrdinals.Num(),
		*FString::Join(Out.DistinctSurfaces, TEXT(",")));

	return Out;
}