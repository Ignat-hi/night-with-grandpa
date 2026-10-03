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
            "StreamlineDLSSGBlueprint"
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
  //   "UnrealEd"               UPackage::SavePackage / FAssetToolsModule, used by the author
  //     to write CA_GN_Cloak. Editor-only, which is correct: the author is an editor tool.
  "Chaos",
  "ChaosClothAsset",
  "ChaosClothAssetEngine",
  "UnrealEd"
  });
    }
}
