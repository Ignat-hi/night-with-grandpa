// Night with Grandpa — C++ gameplay module
// FNAF4-inspired survival loop: listen -> peek/flash -> defend -> survive till 6 AM.

using UnrealBuildTool;

public class GrandpaNight : ModuleRules
{
    public GrandpaNight(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

        PublicDependencyModuleNames.AddRange(new string[]
        {
            "Core",
            "CoreUObject",
            "Engine",
            "InputCore",
            "EnhancedInput",
            "AIModule",
            "NavigationSystem",
            "UMG",
            "Niagara",
            // NVIDIA DLSS 4.5 plugin (E:\GNight\Plugins) - required for
            // UStreamlineLibraryDLSSG, which is the ONLY way to select a
            // Frame Generation mode: there is no cvar for it. The mode is
            // exposed as EStreamlineDLSSGMode (Off/Auto/OnDynamic/2X..6X) and
            // SetDLSSGMode() writes the cvars itself. Omit this and the
            // Dynamic-MFG default below cannot compile.
            "StreamlineDLSSGBlueprint",
            // NVIDIA Reflex, for UStreamlineLibraryReflex. Same argument as the
            // line above, and the same reason a raw cvar write is WRONG here:
            //   * SetReflexMode() is the only writer that translates the Boost
            //     ordinal (3 - StreamlineLibraryReflex.h:36) into the cvar's own
            //     range (0..2 - StreamlineReflex.cpp:76-79). Writing a raw 3
            //     would appear to work only because GetFlags() clamps it
            //     (StreamlineReflex.cpp:274), i.e. by accident, not by design.
            //   * It reaches the cvars through
            //     FStreamlineMaxTickRateHandler::SetEnabled/SetFlags, which set
            //     them at ECVF_SetByCommandline (0x07) - StreamlineReflex.cpp:199,
            //     :259, :263, :267. SetGNCVarInt's default ECVF_SetByGameSetting
            //     (0x03) CANNOT move a cvar already held at 0x07, so a raw write
            //     would work on the first toggle and log "did not take" on every
            //     one after it.
            // Module name read from the plugin's own ModuleRules file name,
            // Plugins\StreamlineReflex\Source\StreamlineReflexBlueprint\
            // StreamlineReflexBlueprint.build.cs - not inferred from the folder.
            // Anchored on the "StreamlineDLSSGBlueprint" entry rather than on a
            // line number, because this file has grown under other lanes.
            "StreamlineReflexBlueprint",
            // PhysicsCore, for UPhysicalMaterial::DetermineSurfaceType, the one line
            // in this module that reads a surface trace's real material (the
            // ResolveFootstepSurface trace, GNAudioDirector.cpp:1364).
            //
            // WHY THIS WAS MISSING, because the header note at GNAudioDirector.h:151
            // already argued the include through carefully and the link still broke.
            // That argument was correct and incomplete: it reasoned about the
            // COMPILE, and the failure was at LINK. Engine is a public dependency and
            // names PhysicsCore, so `PhysicalMaterials/PhysicalMaterial.h` resolves
            // through Engine's propagated include paths and the declaration compiles
            // as `__declspec(dllimport)`. Nothing is exported without a link though,
            // so the call became an unresolved `__imp_?DetermineSurfaceType@...`:
            //
            //   Module.GrandpaNight.1.cpp.obj : error LNK2001: unresolved external
            //     symbol "__declspec(dllimport) public: static enum EPhysicalSurface
            //     __cdecl UPhysicalMaterial::DetermineSurfaceType(class UPhysicalMaterial
            //     const *)" ... fatal error LNK1120: 1 unresolved externals
            //
            // A header-only check cannot find this class of error, which is why the
            // same failure mode is written down again for the Slate/RenderCore/RHI
            // trio below.
            //
            // MEASURED, not assumed: the mangled name
            // `?DetermineSurfaceType@UPhysicalMaterial@@SA?AW4EPhysicalSurface@@PEBV1@@Z`
            // is present in UnrealEditor-PhysicsCore.dll's export-name table (it sits
            // in a contiguous run of mangled names between ...FPhysicsShapeReference_
            // Chaos@@ and ...EndCaptureChaosOverlap@), so the symbol IS exported and
            // naming the module is the whole fix. Declared PHYSICSCORE_API at
            // PhysicsCore/Public/PhysicalMaterials/PhysicalMaterial.h:242.
            //
            // PUBLIC and not private, because the type is not confined to a .cpp:
            // GNAudioDirector.h:159 includes PhysicalMaterial.h and :653 declares
            // `static EGNSurface SurfaceTypeToFootstepSurface(EPhysicalSurface)` on
            // this class's interface. A private dep would let THIS module compile and
            // fail every consumer of its own header.
            //
            // Safe for the Shipping target: PhysicsCore is a Runtime module
            // (Engine/Source/Runtime/PhysicsCore, ModuleRules defaults to Runtime), so
            // this does not reintroduce the Editor-module problem that broke Shipping
            // on 2026-10-04 -- Tests/GNModuleBoundaryTests.cpp enforces that.
            "PhysicsCore"
        });

        PublicIncludePaths.Add("GrandpaNight");

        PrivateDependencyModuleNames.AddRange(new string[]
        {
            "AudioMixer",
            "GameplayTasks",
            "Json",
            // Cutscenes: CS_INTRO / CS_MID / CS_FIN (GDD.md:162-164). Module
            // names read from the engine's own ModuleRules classes, not assumed:
            //   "LevelSequence"    -> Engine/Source/Runtime/LevelSequence/LevelSequence.Build.cs:5
            //   "MovieScene"       -> Engine/Source/Runtime/MovieScene/MovieScene.Build.cs:5
            //   "MovieSceneTracks" -> Engine/Source/Runtime/MovieSceneTracks/MovieSceneTracks.Build.cs:5
            // PRIVATE because no cutscene type crosses a public header of this
            // module. MovieScene and MovieSceneTracks are also PUBLIC deps of
            // LevelSequence (LevelSequence.Build.cs:14-15), so naming all three
            // is redundant on purpose: another module's dependency list is not a
            // contract we should be reading our own includes off. The Sequencer
            // half of the cutscenes is still unbuilt — see
            // Research/sequencer_event_track_workaround.md §7.2; AGNShotDirectorActor
            // is the half that does not depend on any LevelSequence asset.
            "LevelSequence",
            "MovieScene",
            "MovieSceneTracks",
            // Audio: USoundWave declares `public IAudioProxyDataFactory`
            // (Engine/Source/Runtime/Engine/Classes/Sound/SoundWave.h:421), and that
            // interface's key function CreateNewProxyData is NOT exported by Engine:
            // it is defined in the owning module at
            // Engine/Source/Runtime/AudioExtensions/Private/IAudioProxyInitializer.cpp:12
            // (declared AudioExtensions/Public/IAudioProxyInitializer.h:277). Any
            // translation unit that emits the vtable of a USoundWave subclass -
            // UGNFloatProceduralWave in GNAudio24.h, which routes a genuine 24-bit
            // / 48 kHz master through a float procedural voice - therefore needs the
            // AudioExtensions module linked. It fails at LINK with LNK2001 on
            // __imp_?CreateNewProxyData@IAudioProxyDataFactory, not at compile, so a
            // header-only check cannot find it. Same class of problem as the
            // Slate/RenderCore/RHI trio above.
            "AudioExtensions",
            // HDR nits calibration (GNNitCalibration). It reads the real framebuffer
            // back through FSlateApplication::TakeHDRScreenshot and converts it with
            // ConvertPixelDataToSCRGB, which is what turns a measured sample into
            // nits. Those symbols live in Slate / RenderCore / RHI and Engine does
            // NOT re-export them for a game module: omitting any of the three fails
            // to LINK with LNK2001, not to compile, so a header-only check cannot
            // find this. SlateCore comes with Slate; RHI is needed for GDynamicRHI
            // and FDynamicRHI.
  "Slate",
  "SlateCore",
  "RenderCore",
  "RHI",
  // GNMenuWidgetRenderTests.cpp renders the menu and the calibration screen to
  // PNG through FWidgetRenderer, which hands back a UTextureRenderTarget2D read
  // with ReadPixels. FImageUtils::CompressImageArray is declared in
  // Engine/Public/ImageUtils.h but the PNG encoder it calls lives in ImageCore,
  // and ImageCore is not a PUBLIC dependency of Engine - it comes in through
  // Engine's own private list, so a test that names the symbol needs it named
  // here. Without this the failure is at LINK with an unresolved
  // CompressImageArray, not at compile, so a header-only check cannot find it.
  "ImageCore",
  // Outcome #9, Chaos Cloth (GNClothCollectionAuthor.* + Tests/GNClothAssetTests.cpp).
  // Module names read out of the plugin's own ModuleRules files, not assumed:
  //   "ChaosClothAsset"        Engine/Plugins/ChaosClothAsset/Source/ChaosClothAsset/ChaosClothAsset.Build.cs:5
  //     owns CollectionClothFacade.h, CollectionClothFabricFacade.h,
  //     CollectionClothSimPatternFacade.h and EClothCollectionExtendedSchemas.
  //   "ChaosClothAssetEngine"  Engine/Plugins/ChaosClothAsset/Source/ChaosClothAssetEngine/
  //     owns ClothAsset.h and ClothComponent.h. NOTE the two are SEPARATE modules sharing
  //     one include prefix -- the headers are at <Module>/Public/ChaosClothAsset/*.h -- so
  //     naming only one of them resolves the include and then fails at LINK.
  //   "Chaos"                  FManagedArrayCollection, the value UChaosClothAsset::
  //     SetClothCollections takes (ClothAsset.h:103), is CHAOS_API
  //     (ManagedArrayCollection.h:63) and lives in Runtime/Experimental/Chaos. ChaosClothAsset
  //     itself does NOT name it (ChaosClothAsset.Build.cs:11-21 lists Core, CoreUObject,
  //     GeometryCore, MeshConversion, ClothingSystemRuntimeCommon, RenderCore), so it does
  //     NOT arrive transitively and this is a hard LINK dependency, not a belt-and-braces one.
  "Chaos",
  "ChaosClothAsset",
  "ChaosClothAssetEngine",
  // ClothingSystemRuntimeCommon: FClothTetherData, the engine's own long-range-attachment
  // tether generator (ClothTetherData.h). MEASURED 2026-11-07: the include resolves without
  // this line -- ChaosClothAssetEngine names it as a PUBLIC dependency
  // (ChaosClothAssetEngine.Build.cs:12-18), so the header is on our include path -- but the
  // SYMBOL does not, and the build failed at LINK with
  //   LNK2001 unresolved external symbol __imp_?GenerateTethers@FClothTetherData@@QEAAX...
  // A header-only check cannot find this class of failure, which is why it is written down.
  "ClothingSystemRuntimeCommon",
  // ⛔ "UnrealEd" WAS HERE AND IT BROKE THE SHIPPING TARGET. REMOVED 2026-10-04; read this
  // before adding any editor-only module back.
  //
  //   The symptom was not a compile error. UnrealEd.Build.cs:12-15 is
  //       if(!Target.bCompileAgainstEditor)
  //       {
  //           throw new BuildException("Unable to instantiate UnrealEd module for non-editor targets.");
  //       }
  //   so UBT threw while INSTANTIATING THE MODULE RULES -- before a single compile action was
  //   scheduled, with zero compiler diagnostics. The last green Shipping receipt,
  //   _staging\build_shipping9.log ("Result: Succeeded", 30.09 02:09:48), PREDATES the commit
  //   that added this line (a3f2e7b, 03.10 18:58:53) by 3 days 16 hours. AGENTS.md section 4's
  //   "green on both targets" was therefore stale, not optimistic.
  //
  //   ⛔ AND THE REASON IT WAS ADDED WAS FALSE. Both halves of the old note are wrong, and both
  //   were checkable in one grep:
  //     * "UPackage::SavePackage" is NOT in UnrealEd. It is declared in
  //       Runtime/CoreUObject/Public/UObject/SavePackage.h, and CoreUObject is already a PUBLIC
  //       dependency at line 15. The author includes it (GNClothCollectionAuthor.cpp:37) and
  //       calls it (:1218) -- neither needs UnrealEd.
  //     * "FAssetToolsModule" is not used AT ALL. A sweep of every .cpp/.h/.inl in this module
  //       for FAssetToolsModule | IAssetTools | AssetTools | GEditor | UEditorEngine |
  //       UAssetEditorSubsystem | UnrealEdGlobals | EditorUtility | "UnrealEd" returns exactly
  //       ONE hit, and it is this comment block. Nothing else. (AssetToolsModule.h does exist,
  //       at Developer/AssetTools/Public/ -- which is where a reader would have got the idea.)
  //   So the author needed no editor-only module, and the right fix is deletion, not guards.
  //   Nothing is wrapped in #if WITH_EDITOR because there is no editor-only surface to wrap --
  //   and a decorative guard that cannot fail is worse than none.
  //   ENFORCED BY: Tests/GNModuleBoundaryTests.cpp, which fails if ANY Editor- or
  //   Developer-category module ever appears in either dependency list.
  //   WHY NO NEW EDITOR MODULE INSTEAD: the author is a UBlueprintFunctionLibrary consumed
  //   only by editor Python and by Tests/GNClothAssetTests.cpp:73. A Runtime module may not
  //   depend on an Editor-type module, so moving the author to one would force the cloth test
  //   file across with it and re-baseline the suite this whole project measures itself by.
  // ---- D4: position-based skin-weight transfer, so the cloak binds to the SPINE --------
  // The defect these four exist for: the cloak's sim vertices were left with ONE EMPTY
  // bone-index entry each, ClothAsset.cpp:552 fired ensureAlwaysMsgf, :554 called
  // BindMeshToRootBone, and ClothGeometryTools.cpp:839-840 bound all 4,586 vertices to
  // bone 0 at weight 1.0. The fix samples the body's own skin weights at each sim vertex's
  // position, using the engine's own operator.
  //
  // ⛔ THE SPEC GOT THIS WRONG AND IT WAS WORTH CHECKING FIRST. Research/cloth_d4_spec_
  // 2026-10-04.md:586 and its UNVERIFIED row 1 (:1207) both say TransferBoneWeights.h
  // lives under DynamicMesh/Private/Operations/ and is therefore unreachable from a game
  // module, and rank "add the Build.cs prerequisite" as a separate blocking task (#6).
  // MEASURED: it is Public.
  //   Engine/Plugins/Runtime/GeometryProcessing/Source/DynamicMesh/
  //     Public/Operations/TransferBoneWeights.h   <- 303 lines, class UE::Geometry::
  //                                                      FTransferBoneWeights
  //     Private/Operations/TransferBoneWeights.cpp
  // There is no Private/Operations/TransferBoneWeights.h. So no blocker, and the fallback
  // in spec section 3.3 (hand-rolled nearest-bone-segment, weight 1.0) is NOT needed and is
  // NOT used -- it cannot express a spine/shoulder blend and the spec itself ranks it
  // inferior. Note DynamicMesh.Build.cs declares NO AnimationCore dependency even though
  // its own public header includes BoneWeights.h at line 8, which is why "AnimationCore" is
  // named explicitly here rather than relied on transitively.
  //
  //   "DynamicMesh"                Operations/TransferBoneWeights.h (FTransferBoneWeights),
  //                                DynamicMesh/DynamicMesh3.h. Module type Runtime /
  //                                LoadingPhase Default per GeometryProcessing.uplugin:14-17,
  //                                so it links into a game module.
  //   "MeshConversionEngineTypes"  SkeletalMeshLODRenderDataToDynamicMesh.h. This is the
  //                                ONLY converter for a skinned USkeletalMesh here --
  //                                FSkeletalMeshToDynamicMesh does not exist in this tree
  //                                (measured: 0 files), and it is a separate Runtime module
  //                                at Engine/Source/Runtime/MeshConversionEngineTypes.
  //   "SkeletalMeshDescription"    SkeletalMeshAttributes.h, for
  //                                FSkeletalMeshAttributes::DefaultSkinWeightProfileName
  //                                (:95). Reaches the project transitively through
  //                                MeshConversionEngineTypes, but named explicitly for the
  //                                reason already stated at :44-48 above -- another module's
  //                                dependency list is not a contract to read our own
  //                                includes off.
  //   "AnimationCore"              BoneWeights.h (UE::AnimationCore::FBoneWeights,
  //                                MaxInlineBoneWeightCount), included by
  //                                TransferBoneWeights.h:8.
  "DynamicMesh",
  "MeshConversionEngineTypes",
  "SkeletalMeshDescription",
  "AnimationCore",
  //   "GeometryCore"            DynamicMesh/DynamicMesh3.h -- which is NOT in DynamicMesh.
  //                            MEASURED: it lives at
  //                            Engine/Source/Runtime/GeometryCore/Public/DynamicMesh/DynamicMesh3.h,
  //                            i.e. GeometryCore owns the DynamicMesh headers and the
  //                            DynamicMesh module owns the OPERATIONS on them. DynamicMesh
  //                            reaches it transitively (DynamicMesh.Build.cs lists GeometryCore
  //                            as a PUBLIC dep), but this module includes the header
  //                            directly, so it is named directly for the reason at :44-48.
  //                            It also carries EOperationValidationResult, which is a
  //                            GLOBAL-namespace enum at GeometryTypes.h:58 and what
  //                            FTransferBoneWeights::Validate() returns
  //                            (TransferBoneWeights.h:230). Read it unqualified -- it is not
  //                            inside UE::Geometry, and spelling it UE::Geometry:: would fail.
  "GeometryCore",
  //   "ClothingSystemRuntimeInterface"  FClothingSimulationInstance::
  //                            FillContextAndPrepareTick, the call the cloth sim test
  //                            (Tests/GNClothAssetTests.cpp, Test 9) drives directly.
  //                            Declared in ClothingSimulationInstance.h (which
  //                            compiles on include) but DEFINED out-of-line in the
  //                            module -- without this the test links LNK2001 on
  //                            __imp_?FillContextAndPrepareTick (measured), the same
  //                            declare-vs-define class the PhysicsCore note at :50-90
  //                            records. Inline siblings (AppendSimulationData,
  //                            GetNumCloths) need no link, which is why only this
  //                            call exposes it. Runtime module, so Shipping-safe,
  //                            and GNModuleBoundaryTests only bars Editor/Developer.
  "ClothingSystemRuntimeInterface"
  });
    }
}
