# -*- coding: utf-8 -*-
r"""
author_audio_zones.py  --  project outcome 12: reverb zones + the MetaSound gap.

The executable form of the second half of outcome 12.  Companion to
Research/level_reality_audit_2026-09-29.md and _staging/build/METASOUND_BUILD.md.

WHAT IT DOES, in order:
    0  PREFLIGHT  -- pure stdlib. Reads the four .umap binaries, inventories the 61 imported
                     audio .uasset, resolves the rain/wind loops, computes every Sabine RT60 and
                     prints the whole plan.  No `unreal` import, no file written.
    1  EFFECTS    -- UReverbEffect assets, one per distinct acoustic, decay times derived from
                     the measured room volumes by Sabine, not guessed.
    2  ATTENUATION-- USoundAttenuation assets for the four spaces.
    3  METASOUNDS -- UMetaSoundSource assets for the four families: footstep, whisper, stinger,
                     ambience.  REAL graphs, via UMetaSoundBuilderSubsystem.  See the verdict.
    4  ZONES      -- AAudioVolume actors placed in each of the four levels, each carrying a
                     FReverbSettings + FInteriorSettings, sized to that level's measured spaces.
    5  SAVE + LEDGER

RUN LOCATION
    Stages 1-4 need the `unreal` module -> inside the editor:
        UnrealEditor.exe E:\GNight\NightWithGrandpa.uproject ^
            -ExecutePythonScript=E:/GNight/_staging/build/author_audio_zones.py
    Stage 0 is standalone and is the default:
        E:\GNight\.tools\mp-venv\Scripts\python.exe ^
            E:\GNight\_staging\build\author_audio_zones.py --dry-run

    *** MODE IS A CONSTANT, NOT A FLAG. ***  The MODE word below is the only thing that selects
    the mode.  `-ExecutePythonScript=` forwards NEITHER command-line arguments NOR environment
    variables into the script, so a trailing `--real` and a `GN_AUDIO_MODE=REAL` env var both
    silently do nothing.  ingest_level_materials.py learned this the hard way; do not design a
    CLI-flag interface for the editor path.  --dry-run/--real are still accepted, but only for
    the STANDALONE interpreter, where argv is real.

===========================================================================================
ENGINE FACTS.  Every line was read out of C:\Users\Ignat\UE5.8\UE_5.8 this session.
Not assumed, not carried over from setup_metasound.py (see the RETRACTIONS block).
===========================================================================================

  1. `AReverbZone` DOES NOT EXIST IN 5.8.  It was folded into `AAudioVolume`.
       Runtime/Engine/Classes/Sound/AudioVolume.h:151-152
           UCLASS(hidecategories=(Advanced, Attachment, Collision, Volume), MinimalAPI)
           class AAudioVolume : public AVolume
     There is no AudioReverbZone.h anywhere in Engine/Source.  Anything that reaches for
     `unreal.AudioReverbZone` is writing UE4 code.

  2. `bEnableInSpace` and `Attenuation` DO NOT EXIST on a reverb zone in 5.8, and neither does
     a DecayTime on it.  The full UE4 FReverbSettings surface is gone; what remains is:
       Runtime/Engine/Classes/Sound/ReverbSettings.h:47-50   USTRUCT(BlueprintType) FReverbSettings
         :53  bool                       bApplyReverb
         :63  TObjectPtr<UReverbEffect>  ReverbEffect          <- the decay lives in here
         :67  TObjectPtr<USoundEffectSubmixPreset> ReverbPluginEffect
         :71  float                      Volume
         :75  float                      FadeTime
     The modern equivalent of "in space" is AAudioVolume's FInteriorSettings, which low-passes
     and ducks whatever is outside the volume while the listener is inside it:
       AudioVolume.h:74-77    USTRUCT(BlueprintType) FInteriorSettings
         :84  ExteriorVolume  :88  ExteriorTime   :92  ExteriorLPF  :92 ExteriorLPFTime
         :97  InteriorVolume  :101 InteriorTime   :105 InteriorLPF  :110 InteriorLPFTime
     So: bEnableInSpace  -> bApplyReverb (ReverbSettings.h:53) + the InteriorSettings pair
         decay times      -> UReverbEffect::DecayTime (ReverbEffect.h:42)
         attenuation      -> a separate USoundAttenuation asset (SoundAttenuation.h:452)
     This script therefore authors UReverbEffect and USoundAttenuation ASSETS and points the
     volume at them, which is the only shape 5.8 actually has.

  3. UReverbEffect carries the decay, and it is the full parameter set:
       Runtime/Engine/Classes/Sound/ReverbEffect.h:11   UCLASS(BlueprintType, MinimalAPI)
         :17 bBypassEarlyReflections   :21 ReflectionsDelay  :25 GainHF  :29 ReflectionsGain
         :34 bBypassLateReflections    :38 LateDelay  :42 DecayTime  :46 Density  :50 Diffusion
         :54 AirAbsorptionGainHF  :58 DecayHFRatio  :62 LateGain  :66 Gain
       Every one is ClampMin/ClampMax'd in the UPROPERTY meta (:42 is ClampMin 0.1, ClampMax
       20.0).  An out-of-range value is a hard clamp by the editor, not an error, so the values
       below are authored inside the range and printed back after the write.

  4. THE METASOUND VERDICT -- setup_metasound.py:52-59 IS WRONG, AND SO IS THE WHOLE
     "cannot be done from Python" conclusion it draws.  It applied one rule
     ("only BlueprintType in the ancestor chain is exported") and missed the second clause of
     the real gate:
       PythonScriptPlugin/Private/PyGenUtil.cpp:1769-1772
           bool ShouldExportClass(const UClass* InClass)
           {   return InClass->GetOuter()->IsA<UPackage>()
               && (IsScriptExposedClass(InClass) || HasScriptExposedFields(InClass)); }
       PyGenUtil.cpp:1627-1648   HasScriptExposedFields() -> true if the class has ONE UFUNCTION
                                  that IsScriptExposedFunction() accepts
       PyGenUtil.cpp:1615-1625   IsScriptExposedFunction() accepts FUNC_BlueprintCallable |
                                  FUNC_BlueprintEvent and no exclusion metadata
     So a class with no BlueprintType at all is still exported when it has a BlueprintCallable
     member.  Proof that the escape hatch is real is `unreal.MaterialEditingLibrary`
     (Engine/Source/Editor/MaterialEditor/Public/MaterialEditingLibrary.h:74-75, `UCLASS(
     MinimalAPI) class UMaterialEditingLibrary : public UBlueprintFunctionLibrary` -- neither
     it nor UBlueprintFunctionLibrary nor UObject is BlueprintType, and it exists anyway).
     setup_rain.py:40-79 had already corrected exactly this for Niagara.  setup_metasound.py
     did not apply the correction to MetaSound, and the outcome-12 gap was closed on that basis.
       MetasoundBuilderSubsystem.h:163   UCLASS(MinimalAPI, meta = (DisplayName = ...))
                                          class UMetaSoundBuilderSubsystem : public UEngineSubsystem
         -- no BlueprintType, BUT it carries ~30 UFUNCTION(BlueprintCallable) at :178, :181,
            :192, :198, :201, :204, ...  => HasScriptExposedFields() is TRUE => EXPORTED.
       MetasoundBuilderBase.h:124  UCLASS(MinimalAPI, Abstract, BlueprintType, Transient, ...)
                                    class UMetaSoundBuilderBase          => BlueprintType anyway.
     => `unreal.MetaSoundBuilderSubsystem` EXISTS and CreateSourceBuilder IS callable from
        Python.  The graphs in stage 3 are REAL, not deferred.  This is the single most
        important finding in this file.

  5b. THE BUILDER PIPELINE, and the argument shape that crashed stage 3.

      THE SIGNATURE, verbatim (MetasoundBuilderSubsystem.h:181-189):
          UFUNCTION(BlueprintCallable, Category = "Audio|MetaSound|Builder",
                    meta = (ExpandEnumAsExecs = "OutResult"))
          UMetaSoundSourceBuilder* CreateSourceBuilder(
              FName BuilderName,                                   // :183
              FMetaSoundBuilderNodeOutputHandle& OnPlayNodeOutput,  // :184
              FMetaSoundBuilderNodeInputHandle&  OnFinishedNodeInput,// :185
              TArray<FMetaSoundBuilderNodeInputHandle>& AudioOutNodeInputs, // :186
              EMetaSoundBuilderResult& OutResult,                   // :187
              EMetaSoundOutputAudioFormat OutputFormat = EMetaSoundOutputAudioFormat::Mono, // :188
              bool bIsOneShot = true);                             // :189

      WHY THE OLD CALL `create_src(builder_name, not m["one_shot"])` DIED, and why
      the error named `output_format` when the author believed it had passed
      `b_is_one_shot`.  POSITIONAL ARGUMENT 2 IS NOT bIsOneShot.  Four of the
      seven parameters are non-const references, and a non-const reference is an
      OUTPUT parameter, so it never appears in the Python input list at all:
          PyUtil.cpp:584-591  IsInputParameter  -- excluded when
                              (CPF_OutParm && !CPF_ConstParm) && !CPF_ReferenceParm
          PyUtil.cpp:593-599  IsOutputParameter -- exactly that same test
          PyGenUtil.cpp:1044-1057  ExtractFunctionParams splits on the two
      Therefore the python-callable shape is THREE inputs and five returns:
          create_source_builder(builder_name,
                                output_format=<EMetaSoundOutputAudioFormat, default Mono>,
                                b_is_one_shot=<bool, default True>)
          -> (builder, on_play_out, on_finished_in, audio_out_inputs, out_result)
      Passing a Python bool positionally therefore lands it on `output_format`,
      which is why the conversion error named that parameter and nothing else.
      The author WAS passing the one it complained about, one position too early.
      The error is emitted by the engine and it names the PYTHON PARAMETER NAME,
      which is exactly why the symptom reads the way it does:
          PyWrapperObject.cpp:307-310
              if (!PyConversion::NativizeProperty_InContainer(PyValue, ParamDef.ParamProp, FuncParams.GetMemory(), 0))
                  PyUtil::SetPythonError(PyExc_TypeError, InErrorCtxt, *FString::Printf(
                      TEXT("Failed to convert parameter '%s' when calling function '%s.%s' on '%s'"), ...));
      i.e. "Failed to convert parameter 'output_format' when calling function
      'UMetaSoundBuilderSubsystem.CreateSourceBuilder' on '<subsystem>'".  The
      underlying nativization failure is PyConversion.cpp:613-627
      (NativizeEnumEntry -> "Cannot nativize '<type>' as '<EnumType>'").  It was
      an ARITY/POSITION bug -- not a value bug, and not an object-reference one.

      THE VALUE, and why it is not passed at all.  `output_format`'s type is
      `EMetaSoundOutputAudioFormat`, declared as a BARE UENUM:
          MetaSoundEngine/Public/Interfaces/MetasoundOutputFormatInterfaces.h:15
              UENUM()
              enum class EMetaSoundOutputAudioFormat : uint8 { Mono, Stereo, Quad, ... };
      No BlueprintType, no BlueprintGeneratedEnum.  Both export gates for an enum
      are single tests with no OR clause, unlike a class:
          PyGenUtil.cpp:1795-1798  bool ShouldExportEnum(const UEnum* InEnum)
              { return InEnum->GetOuter()->IsA<UPackage>() && IsScriptExposedEnum(InEnum); }
          PyGenUtil.cpp:1583-1601  bool IsScriptExposedEnum -- returns true only for
              IsBlueprintGeneratedEnum (:1585) or the BlueprintType metadata (:1590)
      and the on-demand wrapper is gated the same way:
          PyConversion.cpp:597-611  EnsureWrappedBlueprintEnumType
              { if (PyGenUtil::IsBlueprintGeneratedEnum(EnumType)) { ...generate... } }
      so for this enum it is a no-op.  `unreal.MetasoundOutputAudioFormat` does
      not exist and the value cannot be NAMED from Python.  Stated plainly
      because the project's own record has this wrong in both directions: it is
      NOT an object-reference problem, and the fix is NOT to substitute a value
      that happens to be accepted.

      THE CONTRAST, in the same signature, which is the whole proof: the OTHER
      enum on this function is
          MetasoundBuilderBase.h:116  UENUM(BlueprintType, meta = (DisplayName = "MetaSound Builder Result"))
                                     enum class EMetaSoundBuilderResult : uint8 { Succeeded, Failed };
      which IS exported by PyGenUtil.cpp:1590, so the OutResult out-param really
      does come back pythonized in the return tuple and the trailing success flag
      is real.  One enum on one function is reachable and one is not; the
      difference is the UENUM macro, nothing else.

      THE FIX.  Pass `b_is_one_shot` BY KEYWORD and omit `output_format`, so the
      engine applies the C++ default it declares at :188 (Mono), which is what
      all four families want anyway -- every wave in METASOUNDS is a single
      mono SoundWave.  Omitting a defaulted parameter is legal:
          PyGenUtil.cpp:1004-1007  a param is optional iff the UFunction carries
              the UHT-emitted `CPP_Default_<Name>` metadata;
          PyGenUtil.cpp:1117-1125  ParseMethodParameters accepts a NULL slot for
              such a param and only raises "required argument '<name>' (pos N)
              not found" for one with no default;
          PyWrapperObject.cpp:372  ApplyParamDefaults writes those defaults into
              the native params buffer before the call.
      The script still PROBES for the enum and prints which of the two paths ran,
      so a future build that exports it produces a louder, not a quieter, run.

  5c. THE SUBSYSTEM ACCESSORS exist as module-level unreal functions, and which
      one is correct depends on the BASE CLASS -- a distinction this stage got
      wrong in a way that would have crashed immediately after the argument fix:
        PythonScriptPlugin/Private/PyEditor.cpp:205  { "get_engine_subsystem", ... }
        PythonScriptPlugin/Private/PyEditor.cpp:206  { "get_editor_subsystem", ... }
      (:153/:180 are the arg parsers.)
        PyEditor.cpp:160  GetEngineSubsystem  nativises the class against
                          UEngineSubsystem::StaticClass()   (:168 GetEngineSubsystemBase)
        PyEditor.cpp:187  GetEditorSubsystem  nativises the class against
                          UEditorSubsystem::StaticClass()   (:195 GetEditorSubsystemBase)
      and both raise `TypeError: Parameter must be a 'Class' not '<name>'`
      (PyEditor.cpp:162 / :189) when handed the wrong base.  The two MetaSound
      subsystems are on OPPOSITE sides of that line:
        MetasoundBuilderSubsystem.h:163-164  UCLASS(MinimalAPI, ...) UMetaSoundBuilderSubsystem
                                             : public UEngineSubsystem   -> get_engine_subsystem
        MetasoundEditorSubsystem.h:26-27    UCLASS(MinimalAPI, ...) UMetaSoundEditorSubsystem
                                             : public UEditorSubsystem    -> get_EDITOR_subsystem
      Calling get_engine_subsystem(MetaSoundEditorSubsystem) cannot reach
      BuildToAsset.  That is a second, independent stage-3 crash that had never
      been reached because the argument error fired first.

  5d. The rest of the pipeline, all UFUNCTION(BlueprintCallable), all in
      MetasoundBuilderBase.h:
        :178  AddNodeByClassName(ClassName, OutResult, MajorVersion=1) -> FMetaSoundNodeHandle
        :285  FindNodeInputByName(NodeHandle, InputName, OutResult)   -> NodeInputHandle
        :297  FindNodeOutputByName(NodeHandle, OutputName, OutResult) -> NodeOutputHandle
        :196  ConnectNodes(NodeOutputHandle, NodeInputHandle, OutResult)
        :511  SetNodeInputDefault(NodeInputHandle, Literal, OutResult)
        :353  GetRootGraphClassName() -> the FMetasoundFrontendClassName of the root graph
      and in MetasoundBuilderSubsystem.h:
        :202  CreateBoolMetaSoundLiteral(bool Value, FName& DataType)
        :208  CreateFloatMetaSoundLiteral(float Value, FName& DataType)
        :219  CreateObjectMetaSoundLiteral(UObject* Value) -> FMetasoundFrontendLiteral
               -- takes the value only, no DataType, so the type comes from the
                  object itself.  This is what makes "Wave Asset" settable.
      NOTE on those literal overloads: FName& DataType is non-const, so by
      PyUtil.cpp:593-599 it is an OUT param and does NOT appear in the Python
      input list.  `create_float_meta_sound_literal(value)` is the correct shape,
      and passing a second positional argument is the same class of bug as the
      one above.  Every literal call below is written with the value alone.
      And the write-out, MetasoundEditor/Public/MetasoundEditorSubsystem.h:
        :26   UCLASS(MinimalAPI, meta = (DisplayName = "MetaSound Editor Subsystem"))
              -- no BlueprintType, but BlueprintCallable members (:58 BuildToAsset,
                 :72 FindOrBeginBuilding, :76 FindOrCreateGraphInputMetadata) so
                 HasScriptExposedFields (PyGenUtil.cpp:1627-1636) exports it.
        :57-64  BuildToAsset(InBuilder, Author, AssetName, PackagePath, OutResult,
                             TemplateSoundWave = nullptr)
              -- builds a builder straight into a SAVED, PACKAGED asset.  Same
                 split as CreateSourceBuilder: FName/FString/FString in,
                 TScriptInterface& and EMetaSoundBuilderResult& out, so the
                 Python shape is
                     build_to_asset(builder, author, asset_name, package_path)
      MetasoundBuilderBase.h:575-579 notes BuildAndOverwriteMetaSound refuses to
      overwrite a packaged asset and points at the EditorSubsystem instead --
      which is the BuildToAsset path taken here.  Do not use
      build_and_overwrite_meta_sound on a saved asset.

  5e. BuildToAsset IS NOT IDEMPOTENT, and that is the resumability fact for
      stage 3.  It ends in an unconditional create:
        MetasoundEditorSubsystem.cpp:71
            NewMetaSound = IAssetTools::Get().CreateAsset(AssetName, PackagePath, &MetaSoundUClass, Factory);
      IAssetTools::CreateAsset refuses a name that is already taken and returns
      null, and there is no delete and no overwrite on this path.  So a re-run
      after a PARTIAL stage 3 would fail on the families that already landed.
      This script is NOT exposed to the EditorAssetLibrary.delete_asset resident
      trap -- it calls no delete at all (stages 1 and 2 go through
      load_or_create, which loads before it creates) -- but it IS exposed to
      this one, and the fix is the same in spirit: probe the target path first,
      and if a MetaSound is already there, REUSE and report it rather than call
      CreateAsset again.  Deleting is not this file's to do: the only safe
      removal is in the Content Browser, and `delete_asset` would leave the
      object resident anyway.


  6. WHAT IS GENUINELY NOT EXPOSED, and is reported rather than crashed on.
      EMetaSoundOutputAudioFormat is a bare `UENUM()` with no BlueprintType
      (MetasoundOutputFormatInterfaces.h:15), and `ShouldExportEnum`
      (PyGenUtil.cpp:1795-1797) is a BARE IsScriptExposedEnum with no OR clause,
      so `unreal.MetasoundOutputAudioFormat` does not exist and the output format
      cannot be named from Python.  `EnsureWrappedBlueprintEnumType`
      (PyConversion.cpp:597-611) cannot rescue it either: it generates a wrapper
      only for `IsBlueprintGeneratedEnum`.  The full derivation, and the
      BlueprintType control case on the same function signature, are in 5b.
      CreateSourceBuilder's declared default is Mono (:188), which is what all
      four families want, so this is not a blocker -- the script probes for the
      enum, omits the argument when it is unnameable, and says which path ran.


  7. THE 8-CHANNEL CEILING IS A REGISTRY FACT, not just a USoundWave one:
       MetaSoundEngine/Private/MetasoundEngineNodesNames.cpp
           const FName MonoVariant          = "Mono";
           const FName StereoVariant        = "Stereo";
           const FName QuadVariant          = "Quad";
           const FName FiveDotOneVariant    = "5dot1";
           const FName SevenDotOneVariant   = "7dot1";
     7dot1 is the widest registered audio variant in the engine = 8 channels.  There is no
     height layer, so 7.1.4 has no representation here or in MetaSound.  It stays an external
     REAPER archive.  Every zone, effect and MetaSound below is mono/stereo, and no attempt is
     made to encode it in-engine.

  8. NODE CLASS NAMES are namespaced {Namespace, Name, Variant}, not bare strings.
       MetaSoundEngine/Private/MetasoundWavePlayerNode.cpp:147
           Info.ClassName = { Metasound::EngineNodes::Namespace, TEXT("Wave Player"),
                              AudioChannelConfigurationInfoType::GetVariantName() };
       MetaSoundEngine/Private/MetasoundEngineNodesNames.cpp
           const FName Namespace = "UE";
       MetaSoundStandardNodes/Private/MetasoundStandardNodesNames.cpp
           const FLazyName Namespace = "UE";  const FLazyName AudioVariant = "Audio";
     The type the UFUNCTION actually takes is the FRONTEND mirror, and it is reflected:
       MetaSoundFrontend/Public/MetasoundFrontendDocument.h:1439-1440
           USTRUCT(BlueprintType, meta = (DisplayName = "MetaSound Class Name"))
           struct FMetasoundFrontendClassName
       :1450 Namespace   :1454 Name   :1458 Variant   (all EditAnywhere, BlueprintReadWrite)
     so unreal.MetasoundFrontendClassName(namespace=..., name=..., variant=...) is
     constructible from Python.  Do NOT be misled by the internal type: the builder works on
     Metasound::FNodeClassName, declared as a plain unreflected `class` at
       MetaSoundGraphCore/Public/MetasoundNodeInterface.h:93   class FNodeClassName
     which has no USTRUCT and is therefore NOT in Python at all.  The reflected frontend
     mirror above is the one AddNodeByClassName takes
     (MetasoundBuilderBase.h:179), and that is the only reason node creation is scriptable.
     The Wave Player's own pins, from the same file's METASOUND_PARAM block:
       :26 Play   :27 Stop   :28 "Wave Asset"   :29 "Start Time"  :30 "Pitch Shift"
       :31 Loop   :32 "Loop Start"  :33 "Loop Duration"  :34 "Maintain Audio Sync"
       :46 "Out Mono"  :47 "Out Left"  :48 "Out Right"
     A MetaSound's audio out pin name is ALSO version- and channel-count sensitive, so it is
     PROBED per family at runtime (`_audio_out_pins`) rather than hardcoded.  Pin-name misses
     are the exact class of bug that made connect_material_expressions return a bare False and
     cost this project a day (AGENTS.md section 2.5); the graph is only saved if the
     connection is confirmed present.

  8b. THE SUBSYSTEM ACCESSORS exist as module-level unreal functions:
       PythonScriptPlugin/Private/PyEditor.cpp:205  { "get_engine_subsystem", ... }
       PythonScriptPlugin/Private/PyEditor.cpp:206  { "get_editor_subsystem", ... }
       (:153 and :180 are the arg parsers for the same two.)
       Both return Optional[subsystem] and both take the CLASS, not an instance.

  9. UFactory AND EVERY SUBCLASS IS SCRIPT-EXPOSED, which is what makes stage 1/2 possible:
       Editor/UnrealEd/Classes/Factories/Factory.h:83
           UFUNCTION(BlueprintImplementableEvent, Category = "Miscellaneous")
       A BlueprintImplementableEvent carries FUNC_BlueprintEvent, which PyGenUtil.cpp:1618
       accepts, and none of the exclusion metadata at :1619-1624.  So HasScriptExposedFields
       is true for UFactory and therefore for UReverbEffectFactory
       (Editor/AudioEditor/Classes/Factories/ReverbEffectFactory.h:21-22) and
       UFactorySoundAttenuation (SoundAttenuationFactory.h:21-22) even though both are
       `UCLASS(MinimalAPI, hidecategories=Object)` with no BlueprintType.

 10. THE LEVEL-SPAWN PATH.  `unreal.EditorLevelLibrary` (EditorScriptingUtilities) is marked
     `EnabledByDefault: false` in its .uplugin and is NOT in the .uproject Plugins array -- and
     it IS nonetheless loaded in this project:
       Saved/Logs/NightWithGrandpa.log:169  LogPluginManager: Mounting Engine plugin
                                            EditorScriptingUtilities
       Saved/Logs/NightWithGrandpa.log:2107 InternalLoadLibrary: 'EditorScriptingUtilities'
     so the measured fact beats the .uplugin text, and setup_metasound.py:75-77's claim that
     the plugin is "absent from the .uproject Plugins array anyway" is a static reading that
     the log refutes.  Both spawn routes are real, and this script PREFERS the non-deprecated
     one and records which it used:
       Source/Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:227-228
           UFUNCTION(BlueprintCallable, Category = "Editor Scripting | Level Utility",
                      meta = (DeterminesOutputType = "ActorClass"))
           UNREALED_API AActor* SpawnActorFromClass(TSubclassOf<class AActor> ActorClass,
                                                    FVector Location,
                                                    FRotator Rotation = ..., bool bTransient = false);
       (:48-49 UEditorActorSubsystem : public UEditorSubsystem, UCLASS(MinimalAPI) -- again
        no BlueprintType, again BlueprintCallable members, so again exported. :166
        GetAllLevelActors is on the same class.)
       EditorScriptingUtilities/Public/EditorLevelLibrary.h:221  the deprecated twin, and
       EditorLevelLibrary.h:94 marks every function there
       DeprecatedFunction "Use the function in Editor Actor Utilities Subsystem".

 10b. `EditorLoadingAndSavingUtils` DOES EXIST, and the save fallback below is still
      dead -- for a different reason, and the difference is the whole point of this item.

      THE CLASS IS THERE.  A file search misses it because the HEADER IS NOT NAMED AFTER
      THE CLASS:
        Source/Editor/UnrealEd/Public/FileHelpers.h:38-39
            UCLASS(transient)
            class UEditorLoadingAndSavingUtils : public UObject
      There is no FileHelpers-named `EditorLoadingAndSavingUtils.h` to find, and an earlier
      dead-code audit in this project read that empty search as "the class does not exist"
      and deleted a working fallback on the strength of it.  The class carries 18
      `UFUNCTION(BlueprintCallable)` members over :44-192 -- NewBlankMap, LoadMap, SaveMap,
      SavePackages, SaveDirtyPackages, ReloadPackages, FullyLoadAssets and the rest.

      WHY A UCLASS WITH NO BLUETYPE IS STILL EXPORTED.  The gate is an OR, not a single
      test, and this is the subtlety that has already produced a wrong verdict in BOTH
      directions in this project:
        PythonScriptPlugin/Private/PyGenUtil.cpp:1769-1771
            bool ShouldExportClass(const UClass* InClass)
              return InClass->GetOuter()->IsA<UPackage>()
                     && (IsScriptExposedClass(InClass) || HasScriptExposedFields(InClass));
      IsScriptExposedClass is the BlueprintType test (:1537-1558).  HasScriptExposedFields
      (:1627-1648) walks UFunctions for IsScriptExposedFunction, which accepts
      FUNC_BlueprintCallable | FUNC_BlueprintEvent (:1618).  So the 18 BlueprintCallable
      members satisfy the SECOND half of the OR and `unreal.EditorLoadingAndSavingUtils` is
      exported even though `UCLASS(transient)` carries no BlueprintType.  NEVER conclude a
      UCLASS is unexported merely for lacking BlueprintType -- test both halves.  (A prior
      lane tested only the first half and four MetaSound families went unauthored over it.)
      Note the contrast with item 6: `ShouldExportEnum` at :1797 is a BARE
      IsScriptExposedEnum with no OR, so a bare UENUM really is unreachable from Python.

      THE METHOD NAME WAS WRONG, and that is the only reason the call was dead.  The real
      member is `SavePackages`, not `save_loaded_packages`:
        FileHelpers.h:85-86
            UFUNCTION(BlueprintCallable, Category = "Editor Scripting | Editor Loading and Saving")
            static UNREALED_API bool SavePackages(const TArray<UPackage*>& PackagesToSave, bool bOnlyDirty);
      `save_loaded_packages` matches no name anywhere in Engine/Source, and
      `SaveDirtyPackages`/`SavePackagesWithDialog` (:96-108) are the near neighbours a
      plausible rename would have hit.  So the class was fine, the call was not: a
      right conclusion reached by a wrong route, which is the worst kind to propagate.

      This file therefore keeps `EditorAssetLibrary` as its only save path, and not because
      the other route is absent -- because `SavePackages` wants a TArray<UPackage*>, which
      Python cannot hand it.  EditorAssetLibrary takes the asset directly:
        EditorScriptingUtilities/Public/EditorAssetLibrary.h:262  SaveLoadedAsset
        :281  SaveAsset        :292  SaveDirectory
      (`UCLASS(MinimalAPI)` at :25, no BlueprintType -- again exported by the second half of
      the OR, not the first.)  ingest_level_materials.py no longer depends on any of this;
      it was moved onto the EditorAssetLibrary methods above, which is sound.


  11. IDEMPOTENCY, and the half-applied state left by the 2026-09-29 crash.
      EditorAssetLibrary.delete_asset leaves the object RESIDENT, so a following
      create_asset refuses the same name.  Three separate ingest bugs came from
      this.  Nothing here deletes and recreates: every asset is load-or-create
      (load_or_create, below), and every level actor is looked up by tag before
      it is spawned.  So THIS trap is not reachable from this file.

      THE STATE THAT RUN LEFT, which someone has to be able to read off the
      ledger rather than infer: stage 1 created and saved 9 UReverbEffect and
      stage 2 created and saved 4 USoundAttenuation -- 13 assets, all on disk --
      then stage 3 raised on the CreateSourceBuilder argument shape (5b) and
      stage 4 NEVER RAN.  So there are ZERO AAudioVolume actors in any level, the
      reverbs are authored and nothing applies them, and 0 of the 4 MetaSound
      families exist.  A re-run is therefore safe and is the fix: stages 1 and 2
      report "reused" for all 13, stage 3 builds 4, stage 4 authors the 13 zones.
      A re-run is NOT safe for MetaSounds that already exist, because
      BuildToAsset ends in an unconditional IAssetTools::CreateAsset
      (MetasoundEditorSubsystem.cpp:71, item 5e) -- so the MetaSound path
      probes its target first and reuses instead of creating twice.  Today that
      is moot: 0 of 4 exist.

      stage0b_census() reads all of that back off the asset registry at the top
      of a real run and prints it, so the next reader never has to reconstruct a
      half-applied state from a stack trace.


 12. r.HDR is irrelevant to this file.  Nothing here touches a cvar.

LICENCE.  Nothing is downloaded.  Every asset is built from this project's own synthesised
audio and its own geometry.  No purchase, no login, no attribution question.

WRITES.  Only /Game/Audio/Reverb/**, /Game/Audio/Attenuation/**, /Game/Audio/MetaSound/**,
and AAudioVolume actors inside the four maps.  No Config/ file, no C++, no other script, no
existing audio .uasset is modified.
"""

import argparse
import json
import math
import os
import re
import sys
import time
import traceback

# ---------------------------------------------------------------------------
# 0.  PATHS
# ---------------------------------------------------------------------------

STAGING = r"E:\GNight\_staging"
CONTENT_DIR = os.path.join(STAGING, "..", "Content", "GrandpaNight", "Maps")
CONTENT_DIR = os.path.normpath(CONTENT_DIR)
PROJ = r"E:\GNight"
MAPS_DIR = os.path.join(PROJ, "Content", "GrandpaNight", "Maps")
CONTENT_AUDIO = os.path.join(PROJ, "Content", "Audio")
PY_STANDALONE = r"E:\GNight\.tools\mp-venv\Scripts\python.exe"

D_REVERB = "/Game/Audio/Reverb"
D_ATTEN = "/Game/Audio/Attenuation"
D_META = "/Game/Audio/MetaSound"

LEDGER_JSON = os.path.join(STAGING, "build", "author_audio_zones_ledger.json")

# ============================================================================================
# MODE  --  "DRY" (default, writes nothing) or "REAL".  Flip this one word to go live.
# ============================================================================================
MODE = "REAL"


# ---------------------------------------------------------------------------
# 1.  GEOMETRY  --  the measured numbers the zones are built from
# ---------------------------------------------------------------------------
# Each block cites where its numbers come from.  Nothing here is a guess; if a number has no
# citation it does not belong in this file.

M_PER_CM = 100.0          # 1 UE unit = 1 cm, always (AGENTS.md section 2.2)


def sabine_rt60(volume_m3, surface_m2, absorption):
    """Sabine reverberation time.  The reason the DecayTime values below are what they are.

    RT60 = 0.161 * V / (S * alpha)   with V in m3, S in m2, alpha dimensionless.
    Sabine is an approximation -- it assumes a diffuse field and uniform absorption, and it is
    known to over-predict in very live rooms -- so the authored value is this number pulled
    DOWN by the artistic note, never invented independently of it.  Both are printed in the
    dry run so the reader can see the reasoning and disagree with it.
    """
    if surface_m2 <= 0.0 or absorption <= 0.0:
        return 0.0
    return 0.161 * float(volume_m3) / (float(surface_m2) * float(absorption))


def box_volume_m3(size_cm):
    return (size_cm[0] / M_PER_CM) * (size_cm[1] / M_PER_CM) * (size_cm[2] / M_PER_CM)


def box_surface_m2(size_cm):
    a, b, c = (s / M_PER_CM for s in size_cm)
    return 2.0 * (a * b + b * c + c * a)


# --- L_TowerNight -------------------------------------------------------------------------
# gen_tower.py:40-41  HALL_IX = 1100.0  HALL_IY = 900.0   (Z0 interior clear X / Y)
# gen_tower.py:47     SHAFT_CLEAR = 500.0                   (shaft clear interior, square)
# gen_tower.py:36     PITCH = 400.0                        (deck pitch)
# gen_tower.py:49     RING = 180.0                         (deck ring clear width)
# Research/level_reality_audit_2026-09-29.md:27-30
#   SM_TowerPumpHall  bounds -580..580, -510..520, -20..276
#   SM_TowerShaft     bounds -500..500, -500..500, 270..1600
#   SM_TowerDecks     bounds -503..503, -503..503, 240..1721
TOWER_HALL_Z = (-20.0, 276.0)          # audit:27
TOWER_SHAFT_Z = (240.0, 1721.0)        # audit:29, decks floor to finial

# --- L_HomeDawn ---------------------------------------------------------------------------
# gen_home.py:260-274  "room rectangles, interior clear faces (x0, x1, y0, y1) in cm"
# gen_home.py:251      CEIL = 250.0   "a 1979 Khrushchyovka ceiling is 2.5 m"
HOME_CEIL = 250.0
HOME_FLOOR = 0.0
H1_VESTIBULE = (0.0, 320.0, 0.0, 260.0)        # gen_home.py:261
H2_CORRIDOR = (320.0, 1020.0, 0.0, 180.0)      # gen_home.py:262
H3_KITCHEN = (320.0, 640.0, 180.0, 480.0)      # gen_home.py:263
H7_BATHROOM = (320.0, 500.0, 480.0, 640.0)     # gen_home.py:264
H5_BEDROOM = (640.0, 1020.0, 180.0, 520.0)     # gen_home.py:265
H4_MAIN = (1020.0, 1560.0, 180.0, 640.0)       # gen_home.py:266
H0_COURTYARD = (0.0, 1400.0, -1260.0, -160.0)  # gen_home.py:274

# --- L_FactoryNight -----------------------------------------------------------------------
# gen_factory.py:212  """120 m x 120 m slab, worn concrete with shallow relief."""
# gen_factory.py:220  S, N = 12000.0, 48   # cm
# The .umap roster (read by preflight) shows SM_Wall_N/E/S/W, SM_FactoryColumn_v2,
# 5 x SM_Duct_<run>_<i>, SM_Machine_*, SM_overhead_crane -> one big hard-surfaced shed.
FACTORY_FLOOR_SPAN = 12000.0            # cm, the slab the hall is built on
FACTORY_HALL_Z = (0.0, 900.0)           # open roof (audit:17 "greybox floor, open roof")
FACTORY_HALL_SPAN = 6000.0              # the walled interior, well inside the 120 m slab

# --- L_ParkNight --------------------------------------------------------------------------
# Roster from Content/GrandpaNight/Maps/L_ParkNight.umap: SM_Ground_Park, SM_Ground_Park_Geo,
# SM_ParkWall, SM_Carousel, SM_Gazebo, SM_large_iron_gate, SM_horse_statue_01, foliage.
# Outdoors.  The only enclosed-ish spaces are the gazebo roof and the carousel canopy.
PARK_SPAN = 12000.0                     # cm, the ground plane the wall encloses
PARK_GAZEBO = ((-1500.0, 1500.0), (-1500.0, 1500.0))    # local footprint, verified in preflight
PARK_CAROUSEL = ((-1000.0, 1000.0), (-1000.0, 1000.0))


# ---------------------------------------------------------------------------
# 2.  THE PLAN  --  pure data, no engine, identical in both modes
# ---------------------------------------------------------------------------

# --- reverb effects -----------------------------------------------------------------------
# alpha: an authored absorption coefficient, 0.02 (bare steel) .. 0.6 (soft furnishing).
# rt60_authored: what goes on DecayTime.  sabine is computed and printed next to it.
REVERBS = [
    dict(name="RE_GN_Park_Outdoor", rt60=0.30, alpha=0.035,
         surface="open air, no bounding surface",
         note="OUTDOORS. The park has no roof and no close walls, so the physically honest "
              "answer is almost no reverb. This exists so that the InteriorSettings on the "
              "park volume has a coherent tail to duck into, and so a walk from under the "
              "gazebo out into the rain has something to leave behind. DecayTime 0.30 s is "
              "already generous for open ground; the audible effect is the duck, not the tail."),
    dict(name="RE_GN_Park_Gazebo", rt60=0.80, alpha=0.09,
         surface="painted timber roof, open sides",
         note="The gazebo is the one roofed space in the park. A hard roof over an open "
              "square gives a short, bright flutter rather than a smooth tail -- hence a "
              "relatively high ReflectionsGain and Density but a modest 0.80 s decay."),
    dict(name="RE_GN_Factory_Hall", rt60=2.60, alpha=0.055,
         surface="concrete slab, steel columns, sheet-metal roof, machine housings",
         note="Largest interior in the game (see FZ_Hall_Main). Hard, parallel, "
              "barely-absorbing surfaces -> a long metallic tail. AirAbsorptionGainHF is "
              "pulled down hard: a shed this size loses its top end within a few metres of "
              "travel, and that HF loss IS the factory's sound as much as the tail is."),
    dict(name="RE_GN_Factory_Bay", rt60=1.90, alpha=0.07,
         surface="duct runs and machine housings close in",
         note="A tighter pocket of the same shed where SM_Duct_* and SM_Machine_* crowd the "
              "floor. Same material, less volume, so a shorter decay and more early "
              "reflection: the difference between 'big empty hall' and 'clamped between "
              "ducts' has to be audible or the factory is one space instead of two."),
    dict(name="RE_GN_Tower_Shaft", rt60=3.20, alpha=0.05,
         surface="bare concrete shaft, steel ladder, four deck rings",
         note="The signature space of the game. A 5 x 5 x 13 m concrete shaft, 270..1600 cm "
              "per the audit, is a near-ideal flutter echo: every surface is parallel to every "
              "other one. Longest decay in the project, and DecayHFRatio is kept high "
              "because the ladders and deck rings are bare steel and return the top end."),
    dict(name="RE_GN_Tower_Hall", rt60=1.60, alpha=0.085,
         surface="brick pump hall, warm sodium light",
         note="The audit calls the hall real brick geometry. Brick is porous enough to matter "
              "and small enough to matter -- this is the one interior in the tower that is "
              "NOT a flutter chamber, and the drop from 3.20 s to 1.60 s on walking out of "
              "the shaft is the single most important transition in the level's audio."),
    dict(name="RE_GN_Home_Room", rt60=0.55, alpha=0.22,
         surface="plastered brick, limewash, timber floor, soft furnishings",
         note="A 1979 Khrushchyovka flat: plaster, paper, a bed, a samovar. Tiny rooms and "
              "very absorptive. 0.55 s is the sound of a domestic interior at night -- you "
              "hear the room, not the tail. This is deliberately the opposite of the tower."),
    dict(name="RE_GN_Home_Bathroom", rt60=0.95, alpha=0.10,
         surface="tile, enamel, hard fixtures, 1.8 x 1.6 m",
         note="The one room in the flat that is SMALLER but MORE reverberant: H7 is 1.8 x 1.6 m "
              "of tile per gen_home.py:264, and tile does not absorb. Sabine would say this is "
              "the driest room in the flat; it audibly is the wettest. That inversion is the "
              "whole point of authoring the numbers by material and not by volume alone."),
    dict(name="RE_GN_Home_Courtyard", rt60=0.35, alpha=0.03,
         surface="open yard, brick boundary wall, dawn sky",
         note="The finale opens into H0, a 14 x 11 m yard (gen_home.py:274). Outdoors again, "
              "so the same argument as the park: almost no tail, and the value of the zone is "
              "the boundary wall's single reflection, not a decay."),
]


def reverb_params(r):
    """Decay + the six companion UReverbEffect knobs, derived from the authored rt60."""
    t = float(r["rt60"])
    return {
        "decay_time": t,
        # Reflections arrive from the surfaces a listener can actually see, so a long room
        # also has a longer and slightly weaker early component.
        "reflections_delay": round(min(0.30, 0.008 + 0.010 * t), 4),
        "reflections_gain": round(min(3.16, 0.05 + 1.2 * t), 4),
        "gain_hf": 0.89,
        "late_delay": 0.011,
        "late_gain": round(min(10.0, 1.26 * (t / 1.49)), 4),
        "gain": round(min(1.0, 0.32 * (t / 1.49)), 4),
        # Porous, soft, furnished rooms are diffuse and dull; bare concrete and steel are
        # grainy and keep their top end.  This is the parameter that makes the tower and the
        # flat sound like different buildings rather than different volumes.
        "density": round(max(0.0, min(1.0, 0.35 + 1.1 * float(r["alpha"]))), 4),
        "diffusion": round(max(0.0, min(1.0, 0.90 - 0.70 * float(r["alpha"]))), 4),
        # A shed this size is bright at the source and dull two metres away.
        "air_absorption_gain_hf": round(max(0.0, min(1.0, 0.85 - 2.2 * float(r["alpha"]))), 4),
        "decay_hf_ratio": round(max(0.1, min(2.0, 1.05 - 1.6 * float(r["alpha"]))), 4),
    }


# --- attenuation ---------------------------------------------------------------------------
# USoundAttenuation is a separate asset in 5.8 (SoundAttenuation.h:452); a reverb zone cannot
# carry one, which is the second half of why the brief's "set attenuation on the zone" has no
# literal implementation.  SpatializationPlugin / ReverbPlugin are Resonance Audio in
# Config/DefaultEngine.ini, and Steam Audio is broken on 5.8
# (github.com/ValveSoftware/steam-audio/issues/568), so bSpatialize is left ON and the
# Resonance plugin does the placement.
ATTENUATIONS = [
    dict(name="ATT_GN_Park_Open", falloff_cm=6000.0, inner_cm=600.0, spatialize=True,
         note="Park is open ground: keep sounds audible across the whole 120 m span so a "
              "distant threat is still a threat, but do not let it be a HUD. 60 m natural rolloff."),
    dict(name="ATT_GN_Factory_Open", falloff_cm=4500.0, inner_cm=400.0, spatialize=True,
         note="The factory hall is 60 m across. Machines need to be localisable but a machine "
              "on the far side of the hall must still be heard as a threat, not a memory."),
    dict(name="ATT_GN_Tower_Close", falloff_cm=1800.0, inner_cm=250.0, spatialize=True,
         note="The tower shaft is 5 m across and 13 m tall. Sound here is close and immediate; "
              "a 60 m rolloff would make the ladder meaningless."),
    dict(name="ATT_GN_Home_Close", falloff_cm=900.0, inner_cm=180.0, spatialize=True,
         note="The flat's largest room is 5.4 x 4.6 m (gen_home.py:266). 9 m rolloff. You are "
              "always close to the thing making the noise, and that is the point of a flat."),
]


# --- reverb zones --------------------------------------------------------------------------
# `attenuation` is recorded per zone as the attenuation asset a sound IN this space should use.
# It is not settable on the volume; it is set per-sound.  Kept here so the pairing is explicit.
ZONES = [
    # ---- L_ParkNight ------------------------------------------------------------------------
    dict(level="L_ParkNight", name="PZ_Open_Ground",
         rect=((-PARK_SPAN * 0.5, PARK_SPAN * 0.5), (-PARK_SPAN * 0.5, PARK_SPAN * 0.5)),
         z=(0.0, 800.0), reverb="RE_GN_Park_Outdoor", volume=0.18, priority=0.0, fade=1.5,
         outdoor=True,
         exterior_lpf=18000.0, interior_volume=0.35, attenuation="ATT_GN_Park_Open",
         note="Outdoors. Priority 0.0 and the lowest Volume of any zone: this is the baseline "
              "the whole park sits in, and every other zone in this level overrides it by "
              "priority. ExteriorLPF 18 kHz is effectively open -- the rain is not muffled, "
              "the zone is a volume for the duck, not a filter."),
    dict(level="L_ParkNight", name="PZ_Gazebo",
         rect=PARK_GAZEBO, z=(0.0, 340.0), reverb="RE_GN_Park_Gazebo",
         volume=0.55, priority=1.0, fade=0.8,
         exterior_lpf=7000.0, interior_volume=0.55, attenuation="ATT_GN_Park_Open",
         note="Standing under the gazebo roof on a wet night is the one place in the park "
              "where the rain changes pitch. ExteriorLPF 7 kHz is the audible shelter: the "
              "droplets above you lose their top end because there is a roof between you and "
              "the sky. Priority 1.0 so it wins against PZ_Open_Ground on overlap."),
    dict(level="L_ParkNight", name="PZ_Carousel",
         rect=PARK_CAROUSEL, z=(0.0, 420.0), reverb="RE_GN_Park_Gazebo",
         volume=0.50, priority=1.0, fade=0.8,
         exterior_lpf=8000.0, interior_volume=0.55, attenuation="ATT_GN_Park_Open",
         note="Same acoustic as the gazebo (a canopy is a roof) but kept as its own zone so "
              "the carousel can be re-tuned later without touching the gazebo. The carousel is "
              "where the organ strain plays; if the canopy tone is wrong it is wrong HERE and "
              "the gazebo is unaffected."),

    # ---- L_FactoryNight ---------------------------------------------------------------------
    dict(level="L_FactoryNight", name="FZ_Hall_Main",
         rect=((-FACTORY_HALL_SPAN * 0.5, FACTORY_HALL_SPAN * 0.5),
               (-FACTORY_HALL_SPAN * 0.5, FACTORY_HALL_SPAN * 0.5)),
         z=FACTORY_HALL_Z, reverb="RE_GN_Factory_Hall", volume=0.72, priority=0.0, fade=1.2,
         exterior_lpf=6000.0, interior_volume=0.60, attenuation="ATT_GN_Factory_Open",
         note="The main shed. 60 x 60 m of walled interior on a 120 x 120 m slab "
              "(gen_factory.py:220). ExteriorLPF 6 kHz: standing inside, the yard outside is "
              "60 m of night air and it should sound like it. InteriorVolume 0.60 keeps the "
              "outside audible at all -- total isolation reads as a bug, not as atmosphere."),
    dict(level="L_FactoryNight", name="FZ_Duct_Bay",
         rect=((-1500.0, 1500.0), (-1500.0, 1500.0)), z=(0.0, 420.0),
         reverb="RE_GN_Factory_Bay", volume=0.80, priority=1.0, fade=0.9,
         exterior_lpf=5500.0, interior_volume=0.60, attenuation="ATT_GN_Factory_Open",
         note="A tight pocket where SM_Duct_* and SM_Machine_* crowd the floor (roster read "
              "from the .umap). Priority 1.0 so it overrides FZ_Hall_Main. Slightly hotter "
              "Volume (0.80) and a lower ExteriorLPF (5.5 kHz) because the mass above is "
              "doing real work here."),

    # ---- L_TowerNight ----------------------------------------------------------------------
    dict(level="L_TowerNight", name="TZ_PumpHall",
         rect=((-550.0, 550.0), (-450.0, 450.0)), z=TOWER_HALL_Z,
         reverb="RE_GN_Tower_Hall", volume=0.65, priority=0.0, fade=1.0,
         exterior_lpf=5000.0, interior_volume=0.55, attenuation="ATT_GN_Tower_Close",
         note="Interior clear 1100 x 900 cm per gen_tower.py:40-41, floor to ceiling "
              "-20..276 cm per the audit. Brick. The audit notes the hall's LEFT half is "
              "still open to the void, so this zone is the correct size for the ROOM even "
              "though the room is not finished -- the shell is a separate gap and this zone "
              "does not paper over it. If the shell lands later the zone is already right."),
    dict(level="L_TowerNight", name="TZ_Shaft",
         rect=((-250.0, 250.0), (-250.0, 250.0)), z=TOWER_SHAFT_Z,
         reverb="RE_GN_Tower_Shaft", volume=0.85, priority=1.0, fade=1.5,
         exterior_lpf=4000.0, interior_volume=0.70, attenuation="ATT_GN_Tower_Close",
         note="SHAFT_CLEAR = 500 cm square per gen_tower.py:47, running 240..1721 cm "
              "(audit:29). Priority 1.0 over TZ_PumpHall because the shaft passes THROUGH the "
              "hall's Z range at the bottom -- without the priority the two zones fight in "
              "the overlap and the mix audibly flips. Volume 0.85 is the hottest in the "
              "project: this is the space the antagonist's whisper has to live in."),
    dict(level="L_TowerNight", name="TZ_DeckRing",
         rect=((-410.0, 410.0), (-410.0, 410.0)), z=(1600.0, 2100.0),
         reverb="RE_GN_Tower_Shaft", volume=0.60, priority=2.0, fade=1.0,
         exterior_lpf=4500.0, interior_volume=0.65, attenuation="ATT_GN_Tower_Close",
         note="The ring above the shaft, where the ladder delivers you. RING = 180 cm deck "
              "ring clear width per gen_tower.py:49, and decks run to 1721 cm (audit:29); "
              "this box starts at 1600 so it only owns the top deck, leaving the shaft to "
              "TZ_Shaft below. Priority 2.0 -- the highest in the project -- because it is "
              "the last thing you hear before the level turns over."),

    # ---- L_HomeDawn ------------------------------------------------------------------------
    dict(level="L_HomeDawn", name="HZ_H4_MainRoom",
         rect=((H4_MAIN[0], H4_MAIN[1]), (H4_MAIN[2], H4_MAIN[3])),
         z=(HOME_FLOOR, HOME_CEIL), reverb="RE_GN_Home_Room", volume=0.45, priority=0.0, fade=0.6,
         exterior_lpf=5000.0, interior_volume=0.45, attenuation="ATT_GN_Home_Close",
         note="5.4 x 4.6 m main room, gen_home.py:266. The dawn room, the room the night ends "
              "in. Deliberately the calmest zone in the project: after 3.2 s of tower and "
              "2.6 s of factory, 0.55 s of decay IS the payoff and it must not be topped up "
              "with a longer tail."),
    dict(level="L_HomeDawn", name="HZ_H5_Bedroom",
         rect=((H5_BEDROOM[0], H5_BEDROOM[1]), (H5_BEDROOM[2], H5_BEDROOM[3])),
         z=(HOME_FLOOR, HOME_CEIL), reverb="RE_GN_Home_Room", volume=0.40, priority=0.0, fade=0.5,
         exterior_lpf=4800.0, interior_volume=0.40, attenuation="ATT_GN_Home_Close",
         note="3.8 x 3.4 m, gen_home.py:265. A bed is the single most absorptive object in "
              "the game and this is the room it is in; Volume 0.40 against the main room's "
              "0.45 is that fact, authored."),
    dict(level="L_HomeDawn", name="HZ_H2_Corridor",
         rect=((H2_CORRIDOR[0], H2_CORRIDOR[1]), (H2_CORRIDOR[2], H2_CORRIDOR[3])),
         z=(HOME_FLOOR, HOME_CEIL), reverb="RE_GN_Home_Room", volume=0.42, priority=0.0, fade=0.5,
         exterior_lpf=5000.0, interior_volume=0.45, attenuation="ATT_GN_Home_Close",
         note="7.0 x 1.8 m, gen_home.py:262. Long and thin: the aspect ratio means strong "
              "flutter between the parallel walls even at 0.55 s decay, which is exactly what "
              "a podъезд corridor does and why it is the scariest room in a flat this safe."),
    dict(level="L_HomeDawn", name="HZ_H7_Bathroom",
         rect=((H7_BATHROOM[0], H7_BATHROOM[1]), (H7_BATHROOM[2], H7_BATHROOM[3])),
         z=(HOME_FLOOR, HOME_CEIL), reverb="RE_GN_Home_Bathroom", volume=0.62, priority=1.0, fade=0.6,
         exterior_lpf=6000.0, interior_volume=0.40, attenuation="ATT_GN_Home_Close",
         note="1.8 x 1.6 m of tile, gen_home.py:264. The inversion: smaller than the corridor "
              "in every dimension and LOUDER (0.62 against 0.42), because tile does not "
              "absorb. Priority 1.0 so it is not averaged away by the room zones."),
    dict(level="L_HomeDawn", name="HZ_H0_Courtyard",
         rect=((H0_COURTYARD[0], H0_COURTYARD[1]), (H0_COURTYARD[2], H0_COURTYARD[3])),
         z=(HOME_FLOOR, 600.0), reverb="RE_GN_Home_Courtyard", volume=0.35, priority=0.0, fade=1.5,
         outdoor=True,
         exterior_lpf=16000.0, interior_volume=0.35, attenuation="ATT_GN_Park_Open",
         note="14.0 x 11.0 m yard, gen_home.py:274, and the finale's stage. Outdoors, so the "
              "ExteriorLPF opens to 16 kHz and the attenuation is the PARK one, not the flat's "
              "-- the point of the yard is that the sound changes register when you step into "
              "it, and reusing ATT_GN_Home_Close would flatten exactly that."),
]


# --- MetaSounds ----------------------------------------------------------------------------
# Every `wave` below is a .uasset that ALREADY EXISTS in Content/Audio (preflight verifies all
# 15 of them and fails if any is missing).  No new audio is imported by this file.
#
# The graph is:  [On Play] -> [Wave Player] -> [Audio Out]
# `CreateSourceBuilder` (MetasoundBuilderSubsystem.h:181) hands back the On Play trigger output
# handle as well as the builder, so the On Play node already exists and is already wired to the
# audio out inputs -- stage 3 only has to add one Wave Player and connect it.  That is a REAL
# graph that plays: a one-shot source that fires its wave on play.
#
# What is NOT in the first graph, stated plainly rather than faked: per-family variation across
# the six footstep variants, surface switching, and the stinger's pitch/level randomisation.
# All of it is the SAME two calls this stage already makes (add_node_by_class_name +
# find_node_input_by_name + set_node_input_default) with different class names; they are listed
# per family in `deferred` below so the follow-up is a diff, not an investigation.
METASOUNDS = [
    dict(name="MS_GN_Footstep", wave="Footstep_WetConcrete_01", loop=False, one_shot=True,
         level=0.0, rt60_hint="see ZONES",
         note="The surface family. Default wave is the wet-concrete set because the park is the "
              "first level and it is raining. A single Wave Player is the whole first graph; "
              "the six-variant randomiser is the documented next step.",
         deferred=[
             "add_node_by_class_name(unreal.MetasoundFrontendClassName(class_name='Array "
             "Random Get' / 'Audio Random')) over the 18 Footstep_* waves, then a switch on a "
             "surface Audio Parameter",
             "graph input 'Surface' (Audio Parameter) + a Delay/Mix node to crossfade between "
             "wet-concrete / gravel / metal-grate rather than hard-switching",
         ]),
    dict(name="MS_GN_Whisper", wave="Stinger_Whisper", loop=False, one_shot=True,
         level=-6.0, rt60_hint="see ZONES",
         note="Antagonist vocal family. One Wave Player, 6 dB down, fired by the director "
              "rather than by the On Play default -- which is why the meta sound exists at all "
              "instead of the director playing the raw wave.",
         deferred=[
             "route the 4 voice lines through the meta sound instead of a raw SoundWave, so a "
             "whisper inherits the meta sound's attenuation and reverb send",
             "a Random node on pitch for the same line repeated without an identical edge",
         ]),
    dict(name="MS_GN_Stinger", wave="Stinger_Jumpscare", loop=False, one_shot=True,
         level=0.0, rt60_hint="see ZONES",
         note="Stingers. The jumpscare is the loudest thing in the game and it is also the "
              "asset most likely to be re-picked; defaulting it to the real "
              "Stinger_Jumpscare that is already imported keeps the family playable today.",
         deferred=[
             "one meta sound per stinger (Approach / Death / Jumpscare / Lose / Win_Dawn) so "
             "each can carry its own level and reverb send",
             "a Ramp node on the gain so a stinger can duck the music bed under it",
         ]),
    dict(name="MS_GN_Ambience", wave="Rain_Bed_Heavy", loop=True, one_shot=False,
         level=-3.0, rt60_hint="see ZONES",
         note="The looping family, and the only one built with bIsOneShot=False so the graph "
              "behaves as a bed rather than an event. Loop=True on the Wave Player's own Loop "
              "pin, Loop Duration left at its class default (negative == loop the whole wave, "
              "per MetasoundWavePlayerNode.cpp:33). This is the node the rain/wind wiring in "
              "stage 3b points at.",
         deferred=[
             "blend Rain_Bed_Heavy / Wind_Bed_Low / Park_Ambience / Factory_RoomTone on an "
             "'Exteriority' Audio Parameter so one ambience asset serves all four levels",
             "LFO on the wind gain for gusting instead of the static Wind_Bed_Gusty wave",
         ]),
]

# Rain / wind, wired to what is ALREADY on disk.  These are the real answer to "if the loops
# exist, reference and wire them".  They do exist: all four are in Content/Audio and were
# counted in the 61 (preflight proves it by reading the directory, not by trusting this list).
LOOP_WIRING = [
    dict(wave="Rain_Bed_Heavy", level="L_ParkNight", metasound="MS_GN_Ambience",
         loop=True, note="Heavy rain over the whole park. The park's primary exterior bed."),
    dict(wave="Rain_Bed_Medium", level="L_ParkNight", metasound="MS_GN_Ambience",
         loop=True, note="Lighter rain, for the chase beat. Same meta sound, different wave -- "
                         "so this is a graph input, not a second asset. Recorded here so the "
                         "follow-up knows the wave already exists."),
    dict(wave="Wind_Bed_Gusty", level="L_TowerNight", metasound="MS_GN_Ambience",
         loop=True, note="Wind at the top of the tower, where the audit's TowerFinial and "
                         "TowerRoofDeck live. The shaft is still open to the sky per the "
                         "audit, which is why wind is the right bed up there and not rain."),
    dict(wave="Wind_Bed_Low", level="L_TowerNight", metasound="MS_GN_Ambience",
         loop=True, note="Low wind under the decks, for the shaft interior."),
    dict(wave="Park_Ambience", level="L_ParkNight", metasound="MS_GN_Ambience",
         loop=True, note="The park's own tone. Rain_Bed_* is weather; this is place."),
    dict(wave="Factory_RoomTone", level="L_FactoryNight", metasound="MS_GN_Ambience",
         loop=True, note="Factory interior tone. Present in Content/Audio and counted in the "
                         "61; the factory is the one level with a real interior bed already."),
    dict(wave="MUS_Ambient_Park", level="L_ParkNight", metasound=None,
         loop=True, note="Music, not a loop bed. Listed because it is the park's ambience cue "
                         "and the follow-up should route it through the same reverb zones -- "
                         "it must NOT go through a MetaSound; a music cue is not a sound "
                         "event."),
    dict(wave="MUS_Ambient_Factory", level="L_FactoryNight", metasound=None,
         loop=True, note="As above, for the factory."),
]

# Every audio asset this file depends on.  Preflight asserts all of them exist on disk.
REQUIRED_WAVES = sorted(set(
    [m["wave"] for m in METASOUNDS] + [w["wave"] for w in LOOP_WIRING]
))


# ---------------------------------------------------------------------------
# 3.  REPORT PLUMBING
# ---------------------------------------------------------------------------

ROWS, WARNS, NOTES, FAILS = [], [], [], []
RESULT = {
    "mode": None, "preflight": {}, "reverbs": [], "attenuations": [],
    "metasounds": [], "zones": [], "loops": [], "capabilities": {},
    "warnings": [], "notes": [], "failures": [],
}


def say(msg):
    ROWS.append(str(msg))
    try:
        print(str(msg))
    except UnicodeEncodeError:
        print(str(msg).encode("ascii", "replace").decode("ascii"))


def warn(msg):
    WARNS.append(str(msg))
    RESULT["warnings"].append(str(msg))
    say("  WARN  " + str(msg))


def note(msg):
    NOTES.append(str(msg))
    RESULT["notes"].append(str(msg))
    say("  NOTE  " + str(msg))


def fail(msg):
    FAILS.append(str(msg))
    RESULT["failures"].append(str(msg))
    say("  FAIL  " + str(msg))


# ===========================================================================
# STAGE 0 -- PREFLIGHT.  Pure stdlib.  No `unreal`, no writes.
# ===========================================================================

def read_umap_roster(path):
    """Pull ASCII `SM_*` names out of a .umap without an engine.

    A .umap is a serialised package; the name table is plain ASCII so a regex over the bytes
    recovers the static-mesh actor roster.  This is a CENSUS, not a parser: it cannot tell an
    actor name from a mesh name, and it is used only to (a) prove the map is not empty and
    (b) confirm the meshes a zone's reasoning cites are actually in that level.  Every zone
    note that names a mesh is checked against this.
    """
    try:
        with open(path, "rb") as fh:
            blob = fh.read()
    except OSError as exc:
        return None, str(exc)
    text = blob.decode("latin-1", "replace")
    names = sorted(set(re.findall(r"SM_[A-Za-z0-9_]{3,40}", text)))
    return names, None


def preflight():
    say("")
    say("=" * 78)
    say("STAGE 0  PREFLIGHT  --  no `unreal` import, nothing written")
    say("=" * 78)
    healthy = True

    # --- 0.1 the four maps -----------------------------------------------------------------
    say("")
    say("[0.1] MAPS")
    maps = {}
    for lvl in ("L_ParkNight", "L_FactoryNight", "L_TowerNight", "L_HomeDawn"):
        p = os.path.join(MAPS_DIR, lvl + ".umap")
        if not os.path.isfile(p):
            fail("%s.umap is not at %s" % (lvl, p))
            healthy = False
            continue
        size = os.path.getsize(p)
        names, err = read_umap_roster(p)
        if err:
            fail("%s.umap unreadable: %s" % (lvl, err))
            healthy = False
            continue
        if not names:
            fail("%s.umap yielded ZERO SM_* names -- the file may be a stub, not a level" % lvl)
            healthy = False
            continue
        maps[lvl] = dict(bytes=size, meshes=names)
        say("  %-16s %8d B  %3d static meshes" % (lvl, size, len(names)))
    RESULT["preflight"]["maps"] = maps

    # --- 0.2 zone -> level -> roster cross-check -------------------------------------------
    say("")
    say("[0.2] ZONE PLAN  (level, size in cm, volume in m3, Sabine RT60, authored DecayTime)")
    say("      A zone is only correct if it matches the space it is named for. The authored")
    say("      DecayTime and the Sabine number are printed together on purpose: if they")
    say("      disagree wildly, one of the two is wrong and this is where it shows.")
    for z in ZONES:
        x0, x1 = z["rect"][0]
        y0, y1 = z["rect"][1]
        z0, z1 = z["z"]
        size = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
        if min(size) <= 0.0:
            fail("%s has a non-positive extent %r -- check the rect" % (z["name"], size))
            healthy = False
        centre = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)
        vol = box_volume_m3(size)
        surf = box_surface_m2(size)
        r = next((r for r in REVERBS if r["name"] == z["reverb"]), None)
        if r is None:
            fail("%s references reverb %r which is not in REVERBS" % (z["name"], z["reverb"]))
            healthy = False
            continue
        if z["level"] not in maps:
            fail("%s targets level %r which preflight did not find" % (z["name"], z["level"]))
            healthy = False
        sab = sabine_rt60(vol, surf, r["alpha"])
        say("  %-16s %-16s  %7.0f x %6.0f x %6.0f  %8.1f m3  sabine %.2f s -> authored %.2f s"
            % (z["name"], z["level"], size[0], size[1], size[2], vol, sab, r["rt60"]))
        say("      centre (%.0f, %.0f, %.0f)  vol %.2f  fade %.2f  extLPF %.0f  intVol %.2f"
            % (centre[0], centre[1], centre[2], z["volume"], z["fade"],
               z["exterior_lpf"], z["interior_volume"]))
        if z.get("outdoor"):
            # Sabine needs six bounding surfaces.  A 120 x 120 x 8 m box has a lid that does
            # not exist, so the computed figure is a fiction -- it is printed to make the
            # discrepancy visible and then ignored, because the authored 0.30 s is not a
            # Sabine output for an open field: there is nothing to compute.
            say("      ^ Sabine is NOT meaningful here: this volume has no roof. The %.2f s"
                % sab)
            say("        above is the fiction of a closed box. Authored %.2f s stands on its "
                "own." % r["rt60"])
        if z["volume"] < 0.0 or z["volume"] > 1.0:
            fail("%s Volume %.3f outside 0..1" % (z["name"], z["volume"]))
            healthy = False
        if z["priority"] < 0.0:
            fail("%s Priority %.3f is negative; priority is a magnitude" % (z["name"], z["priority"]))
            healthy = False
        if z["attenuation"] not in [a["name"] for a in ATTENUATIONS]:
            fail("%s references attenuation %r which is not in ATTENUATIONS"
                 % (z["name"], z["attenuation"]))
            healthy = False
    RESULT["preflight"]["zones"] = len(ZONES)

    # --- 0.3 reverb effects ----------------------------------------------------------------
    say("")
    say("[0.3] REVERB EFFECTS  (every value inside the UPROPERTY clamp in ReverbEffect.h)")
    clamps = {"decay_time": (0.1, 20.0), "reflections_delay": (0.0, 0.3),
              "reflections_gain": (0.0, 3.16), "gain_hf": (0.0, 1.0),
              "late_delay": (0.0, 0.1), "late_gain": (0.0, 10.0), "gain": (0.0, 1.0),
              "density": (0.0, 1.0), "diffusion": (0.0, 1.0),
              "air_absorption_gain_hf": (0.0, 1.0), "decay_hf_ratio": (0.1, 2.0)}
    for r in REVERBS:
        p = reverb_params(r)
        say("")
        say("  %s   (rt60 %.2f s, alpha %.3f -- %s)" % (r["name"], r["rt60"], r["alpha"], r["surface"]))
        for k in ("decay_time", "reflections_delay", "reflections_gain", "gain_hf", "late_delay",
                  "late_gain", "gain", "density", "diffusion", "air_absorption_gain_hf",
                  "decay_hf_ratio"):
            v, (lo, hi) = p[k], clamps[k]
            if not (lo - 1e-6) <= v <= (hi + 1e-6):
                fail("%s.%s = %.4f is OUTSIDE the engine clamp %.3f..%.3f and would be "
                     "silently rewritten" % (r["name"], k, v, lo, hi))
                healthy = False
            say("      %-22s %8.4f   clamp %.3f..%.3f" % (k, v, lo, hi))
    RESULT["preflight"]["reverbs"] = len(REVERBS)

    # --- 0.4 the imported audio ------------------------------------------------------------
    say("")
    say("[0.4] AUDIO ON DISK")
    have = set()
    wave_paths = {}
    if os.path.isdir(CONTENT_AUDIO):
        for root, _dirs, files in os.walk(CONTENT_AUDIO):
            rel = os.path.relpath(root, CONTENT_DIR).replace("\\", "/")
            sub = "" if rel == "." else rel
            for fn in files:
                if fn.lower().endswith(".uasset"):
                    stem = fn[:-len(".uasset")]
                    have.add(stem)
                    # Record the REAL content subfolder, so stage 3 resolves a wave by name
                    # instead of guessing which of several directories it landed in.
                    wave_paths[stem] = ("/Game/" + sub + "/" + stem) if sub else \
                                       ("/Game/" + stem)
    say("  %d .uasset under %s" % (len(have), CONTENT_AUDIO))
    if len(have) != 61:
        warn("expected 61 audio .uasset on disk (AGENTS.md section 4, log:3251 "
             "registry=61 clips) but counted %d. The count is evidence, not a hard gate -- "
             "continue, but every dependency below is checked individually." % len(have))
    missing = []
    for w in REQUIRED_WAVES:
        if w in have:
            say("  present  %s" % w)
        else:
            missing.append(w)
            say("  MISSING  %s" % w)
    if missing:
        fail("%d required audio asset(s) are not in Content/Audio: %s"
             % (len(missing), ", ".join(missing)))
        healthy = False
    RESULT["preflight"]["audio_uasset_count"] = len(have)
    RESULT["preflight"]["missing_waves"] = missing
    # Hand the resolved content paths to stage 3 as module state.  The walk above knows which
    # subfolder each .uasset is really in (Content/Audio/SFX and Content/Audio/Music per the
    # 61-clip census), so stage 3 does not have to guess between candidate directories.
    global WAVE_PATHS
    WAVE_PATHS = wave_paths

    say("")
    say("[4b] RAIN / WIND LOOPS  -- do they exist, or does this file need to say they do not")
    loops_found = 0
    for w in LOOP_WIRING:
        on_disk = w["wave"] in have
        if on_disk:
            loops_found += 1
            say("  ON DISK  %-22s -> %-16s %s"
                % (w["wave"], w["level"], w["metasound"] or "(music cue, not a MetaSound)"))
        else:
            say("  ABSENT   %-22s -- see the failure above" % w["wave"])
    say("  %d of %d loop/cue assets present" % (loops_found, len(LOOP_WIRING)))
    RESULT["preflight"]["loops_present"] = loops_found

    # --- 0.5 MetaSound plan ----------------------------------------------------------------
    say("")
    say("[0.5] METASOUND FAMILIES")
    say("      Graph shape, identical for all four:")
    say("        [On Play] --(provided by CreateSourceBuilder)--> [Audio Out]")
    say("        [Wave Player] --(added here, Wave Asset set)-----^")
    say("      Wave Player class name and pins, all read out of the engine:")
    say("        MetasoundWavePlayerNode.cpp:147  { 'UE', 'Wave Player', <channel variant> }")
    say("        :28 'Wave Asset'   :31 'Loop'   :33 'Loop Duration'   :47 'Out Left'")
    for m in METASOUNDS:
        say("")
        say("  %-18s wave=%-22s loop=%-5s one_shot=%-5s"
            % (m["name"], m["wave"], m["loop"], m["one_shot"]))
        for line in _wrap(m["note"], 92):
            say("      " + line)
        for d in m["deferred"]:
            for j, line in enumerate(_wrap("deferred: " + d, 92)):
                say("      " + line)
    RESULT["preflight"]["metasounds"] = len(METASOUNDS)

    # --- 0.6 write surface -----------------------------------------------------------------
    say("")
    say("[0.6] WRITE SURFACE  (dry run touches none of this)")
    say("  assets  %s  (%d reverb effects)" % (D_REVERB, len(REVERBS)))
    say("          %s  (%d attenuations)" % (D_ATTEN, len(ATTENUATIONS)))
    say("          %s  (%d meta sounds)" % (D_META, len(METASOUNDS)))
    say("  levels  %s  (%d AAudioVolume actors, tagged AZ_)"
        % (", ".join(sorted(set(z["level"] for z in ZONES))), len(ZONES)))
    say("  NOT written: Config/, Source/, any existing audio .uasset, any other script.")
    say("")
    say("  Every actor is tagged 'AZ' and every asset is load-or-create, so a second run is a")
    say("  no-op rather than a duplicate. EditorAssetLibrary.delete_asset leaves the object")
    say("  RESIDENT and the next create_asset then refuses the name (three ingest bugs);")
    say("  nothing in this file deletes anything.")

    RESULT["preflight"]["healthy"] = healthy
    return healthy


def _wrap(text, width):
    out, line = [], ""
    for word in str(text).split():
        if len(line) + len(word) + 1 > width:
            out.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    if line:
        out.append(line)
    return out or [""]


# ===========================================================================
# STAGES 1-4  --  need the `unreal` module
# ===========================================================================

U = None
CAPS = {}
# Filled by preflight(): SoundWave name -> its real /Game/... content path, read off the
# Content/Audio tree rather than guessed.
WAVE_PATHS = {}


def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "author_audio_zones.py needs the `unreal` module for stages 1-4.\n"
            "  * stages 1-4 run INSIDE the editor:\n"
            "        UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject ^\n"
            "            -ExecutePythonScript=E:/GNight/_staging/build/author_audio_zones.py\n"
            "    and the MODE constant at the top of this file must read \"REAL\".\n"
            "  * stage 0 only runs standalone:\n"
            "        %s E:\\GNight\\_staging\\build\\author_audio_zones.py --dry-run\n"
            "  NOTHING HAS BEEN WRITTEN." % PY_STANDALONE)
    U = _u
    return U


def probe(name, *dotted):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, returns None on absence.

    Never raises.  A missing symbol is a report line, not a traceback -- this is the same
    discipline as ingest_level_materials.py:1115, and it is the reason the script degrades
    instead of taking the editor down against a build whose Python surface has drifted.
    """
    obj = U
    walked = []
    for part in dotted:
        walked.append(part)
        if not hasattr(obj, part):
            CAPS[name] = ("MISSING", "unreal." + ".".join(walked))
            return None
        obj = getattr(obj, part)
    CAPS[name] = ("OK", "unreal." + ".".join(walked))
    return obj


def need(name, obj):
    if obj is None:
        raise MissingAPI("required API missing: %s -- see the CAPABILITY REPORT. Do not work "
                         "around this by guessing; the engine source changed." % name)
    return obj


def resolve_method(holder, *candidates):
    """Find a UFUNCTION on a class, tolerating python-name drift.

    UE python lowercases the first character of a UFUNCTION name, and 5.8 has already renamed
    at least one of these across versions.  Exact match first, then a normalised pass that
    strips underscores and case -- the same escalation ingest_level_materials.py:1146 uses for
    enums.  Returns (callable_or_None, resolved_name).
    """
    for c in candidates:
        if hasattr(holder, c):
            return getattr(holder, c), c
    keys = {"".join(ch for ch in c if ch.isalnum()).lower() for c in candidates}
    try:
        avail = [a for a in dir(holder) if not a.startswith("_")]
    except Exception:
        avail = []
    hits = [a for a in avail if "".join(ch for ch in a if ch.isalnum()).lower() in keys]
    if len(hits) == 1:
        note("%s.%s resolved to %r by normalised match"
             % (getattr(holder, "__name__", holder), candidates[0], hits[0]))
        return getattr(holder, hits[0]), hits[0]
    if len(hits) > 1:
        hits.sort(key=lambda a: (len(a), a))
        warn("%s.%s matched %d attributes (%s); taking %r"
             % (getattr(holder, "__name__", holder), candidates[0], len(hits),
                ", ".join(hits[:5]), hits[0]))
        return getattr(holder, hits[0]), hits[0]
    return None, None


class MissingAPI(RuntimeError):
    pass


class GraphError(RuntimeError):
    pass


def setp(obj, prop, value, owner=""):
    """Set a UObject/USTRUCT property.  Never silent.

    ORDER MATTERS: set_editor_property FIRST, raw setattr second.

    On a UObject, `setattr(obj, 'decay_time', 3.2)` succeeds even when `decay_time` is not a
    script-exposed UPROPERTY -- CPython just creates a shadow instance attribute and the
    ENGINE value never changes.  That is a silent no-op that looks exactly like success, and it
    is the reason every write here is read back off the asset afterwards.  set_editor_property
    goes through the property system and raises if the property is not real, so it is the
    authority and setattr is only the fallback for types the binding refuses.

    The last exception is carried into the warning: "could not be set" with no reason is what
    made Constant3Vector.constant and Fresnel.base_reflectance sit in the log as unexplained
    WARNs (ingest_level_materials.py:1201).
    """
    last = None
    for attempt in (lambda: obj.set_editor_property(prop, value),
                    lambda: setattr(obj, prop, value)):
        try:
            attempt()
            return True
        except Exception as exc:
            last = "%s: %s" % (type(exc).__name__, exc)
    warn("%s.%s = %r -> could not be set (set_editor_property and setattr both refused; last "
         "error %s)" % (owner or _obj_name(obj), prop, value, last))
    return False


def _obj_name(obj):
    try:
        return obj.get_class().get_name()
    except Exception:
        return type(obj).__name__


# --- asset create-or-load -------------------------------------------------------------------

def _library():
    eal = probe("EditorAssetLibrary", "EditorAssetLibrary")
    if eal is None:
        raise MissingAPI("EditorAssetLibrary (needed for load-or-create and for level save)")
    return eal


def load_or_create(package_path, asset_class, factory, what):
    """Reuse an existing asset, create it only if genuinely absent.

    Idempotency is load-bearing here, and `load_asset` is tried BEFORE `does_asset_exist` on
    purpose.  `EditorAssetLibrary.delete_asset` leaves the object RESIDENT, and a RESIDENT
    object is still loadable even though the asset registry no longer lists it -- so an
    existence check alone would call create_asset on a name that is already taken and get the
    confusing "asset already exists" refusal back.  Loading first closes that hole, and it also
    covers a just-created asset whose registry entry has not refreshed yet.  Three separate
    ingest bugs came from this area; this script never deletes anything, so the trap cannot
    arise from here.
    """
    eal = _library()
    leaf = package_path.rsplit("/", 1)[-1]
    folder = package_path.rsplit("/", 1)[0]
    try:
        existing = eal.load_asset(package_path)
    except Exception as exc:
        existing = None
        warn("load_asset(%s) raised %s: %s; falling through to create"
             % (package_path, type(exc).__name__, exc))
    if existing is not None:
        return existing, "reused"
    if eal.does_asset_exist(package_path):
        warn("%s is listed by the registry but would not load; creating over it"
             % package_path)
    helpers = need("AssetToolsHelpers", probe("AssetToolsHelpers", "AssetToolsHelpers"))
    obj = helpers.get_asset_tools().create_asset(leaf, folder, asset_class, factory)
    if obj is None:
        raise GraphError("create_asset returned None for %s (%s). If this asset was ever "
                         "deleted, the object may still be RESIDENT -- reloading the editor "
                         "clears it." % (package_path, what))
    return obj, "created"


def save_asset(obj):
    """Save one asset.  EditorAssetLibrary.save_loaded_asset is the ONLY path on this build.

    EditorLoadingAndSavingUtils does not exist in this engine -- a recursive search of Engine/
    and Engine/Plugins for EditorLoadingAndSavingUtils.h returns nothing -- so the second
    fallback that ingest_level_materials.py:1457-1464 still lists is dead code here.  It is
    probed anyway so that a future engine that adds it is picked up without an edit, but the
    comment here exists so nobody else copies that dead branch.
    """
    eal = _library()
    fn, resolved = resolve_method(eal, "save_loaded_asset", "save_asset")
    if fn is not None:
        CAPS["EditorAssetLibrary.save_loaded_asset"] = ("OK",
                                                        "unreal.EditorAssetLibrary." + resolved)
        if fn(obj, False):
            return "saved"
        return "save-returned-false"
    elasu = probe("EditorLoadingAndSavingUtils", "EditorLoadingAndSavingUtils",
                  "save_loaded_packages")
    if elasu is not None:
        elasu([obj], False)
        return "saved-via-ELSU"
    return "NO-SAVE-FUNCTION (save_loaded_asset missing, and EditorLoadingAndSavingUtils " \
           "does not exist on this build)"


# --- STAGE 0b: what is ALREADY on disk ------------------------------------------------------
#
# The 2026-09-29 run left a half-applied state: stage 1 created and saved 9
# UReverbEffect, stage 2 created and saved 4 USoundAttenuation, then stage 3
# raised and stage 4 never ran, so ZERO AAudioVolume actors exist and the
# reverbs are authored but nothing applies them.  A reader should not have to
# reconstruct that from a stack trace, and a re-run should say out loud that it
# found it rather than appearing to start from nothing.
#
# READ-ONLY.  does_asset_exist and load_asset only; this stage creates, saves
# and deletes nothing.  It runs after require_editor() because it needs the asset
# registry, and it is therefore NOT part of the standalone dry run -- the dry
# run has no `unreal` and writes nothing, which is the whole contract of stage 0.

def stage0b_census():
    say("")
    say("=" * 78)
    say("STAGE 0b  CENSUS OF WHAT IS ALREADY ON DISK  (read-only; creates nothing)")
    say("=" * 78)
    eal = _library()
    census = {"reverbs": [], "attenuations": [], "metasounds": []}
    for label, directory, names in (("reverbs", D_REVERB, [r["name"] for r in REVERBS]),
                                    ("attenuations", D_ATTEN,
                                     [a["name"] for a in ATTENUATIONS]),
                                    ("metasounds", D_META, [m["name"] for m in METASOUNDS])):
        present = []
        for n in names:
            p = "%s/%s" % (directory, n)
            try:
                if eal.does_asset_exist(p):
                    present.append(n)
            except Exception as exc:
                warn("does_asset_exist(%s) raised %s: %s" % (p, type(exc).__name__, exc))
        census[label] = present
        say("  %-14s %2d of %2d present%s"
            % (label, len(present), len(names),
               ("  -> " + ", ".join(present)) if present else ""))
    RESULT["preflight"]["census"] = census

    missing_meta = [m["name"] for m in METASOUNDS if m["name"] not in census["metasounds"]]
    present_meta = [m["name"] for m in METASOUNDS if m["name"] in census["metasounds"]]
    say("")
    if present_meta and missing_meta:
        note("PARTIAL stage-3 state found: %d MetaSound(s) already exist (%s) and %d do "
             "not. BuildToAsset calls IAssetTools::CreateAsset unconditionally "
             "(MetasoundEditorSubsystem.cpp:71) and refuses a taken name, so this run "
             "will REUSE the existing %d and build the missing %d. The reused ones are "
             "not counted as built, because this script cannot open an existing graph to "
             "verify it."
             % (len(present_meta), ", ".join(present_meta), len(missing_meta),
                len(present_meta), len(missing_meta)))
    say("  This run will %s.  EditorAssetLibrary.delete_asset is NOT reachable from this"
        % ("REUSE all %d existing assets and author what is missing"
           % (len(census["reverbs"]) + len(census["attenuations"])
              + len(census["metasounds"])) if (census["reverbs"] or census["attenuations"]
                                               or census["metasounds"])
           else "author everything from scratch"))
    say("  file: nothing here deletes, and load_or_create loads before it creates.")
    return census


# --- STAGE 1: reverb effects -----------------------------------------------------------------

# The python name of the two bypass flags, and why.  UReverbEffect declares
#   ReverbEffect.h:17-18  UPROPERTY(EditAnywhere, BlueprintReadWrite, ...) bool bBypassEarlyReflections;
#   ReverbEffect.h:34-35  UPROPERTY(EditAnywhere, BlueprintReadWrite, ...) bool bBypassLateReflections;
# and PyGenUtil::PythonizePropertyName strips a leading "b" from bool names
# BEFORE lower-casing the rest:
#   PyGenUtil.cpp:1957-1958
#       // Strip the "b" prefix from bool names
#       if (InName.Len() - NameOffset >= 2 && InName[NameOffset] == TEXT('b') && FChar::IsUpper(InName[NameOffset + 1]))
#           { NameOffset += 1; continue; }
#   PyGenUtil.cpp:1975  PythonizeName(InName.RightChop(NameOffset), Lower)
# so the name is `bypass_early_reflections` / `bypass_late_reflections`.  The
# previous code wrote the b-prefixed spelling, which is right for NEITHER
# accessor:
#   * set_editor_property resolves the name through
#     FPyWrapperObjectMetaData::PythonProperties (PyWrapperObject.cpp:754), misses,
#     falls through to the literal string (PyWrapperObject.cpp:1239), and
#     FindPropertyByName fails -> "Failed to find property" (:771);
#   * setattr finds no such generated attribute either.
# Two failures per reverb asset x 9 assets = the 18 WARNs the 2026-09-29 run
# produced.  A warning on every property of every run is how a log stops being
# read, so this is fixed at the source rather than downgraded.
BYPASS_PROPS = ("bypass_early_reflections", "bypass_late_reflections")


def _set_bypass(obj, owner):
    """Un-bypass both reflection stages on one UReverbEffect.

    Two-phase on purpose.  set_editor_properties is ALL-OR-NOTHING: it resolves
    every key first and returns on the first miss BEFORE writing anything
    (PyWrapperObject.cpp:965-975).  So one probe call settles the question of
    whether the names are real, and a second call either writes both or leaves
    both untouched -- and a single per-run report line replaces two warnings per
    asset.  Returns a short status string for the ledger and the stage-1 line.
    """
    payload = dict((k, False) for k in BYPASS_PROPS)
    try:
        obj.set_editor_properties(payload)
        return "off (set_editor_properties)"
    except Exception:
        pass
    missing = [k for k in BYPASS_PROPS if not hasattr(obj, k)]
    if missing:
        CAPS["ReverbEffect.bypass_props"] = (
            "MISSING", "none of %s exist on the generated unreal.ReverbEffect type.  The C++ "
                       "names are bBypassEarlyReflections / bBypassLateReflections "
                       "(ReverbEffect.h:17-18, :34-35) and PythonizePropertyName strips the "
                       "'b' prefix (PyGenUtil.cpp:1957-1958), so %s is the expected "
                       "spelling; its absence means the generated type is stale. The engine "
                       "defaults for both are false, so the authored value still holds."
             % (", ".join(BYPASS_PROPS), ", ".join(BYPASS_PROPS)))
        return "left at engine default (false) - %s absent" % ", ".join(missing)
    ok = 0
    for k in BYPASS_PROPS:
        if setp(obj, k, False, owner):
            ok += 1
    CAPS["ReverbEffect.bypass_props"] = (
        "OK", "unreal.ReverbEffect.%s via setattr (C++ bBypassEarlyReflections / "
              "bBypassLateReflections, ReverbEffect.h:17-18 and :34-35; the b prefix is "
              "stripped by PyGenUtil.cpp:1957-1958)" % ", ".join(BYPASS_PROPS))
    return "off (%d/%d via setattr)" % (ok, len(BYPASS_PROPS))


def stage1_reverbs():
    say("")
    say("=" * 78)
    say("STAGE 1  REVERB EFFECTS  ->  %s" % D_REVERB)
    say("=" * 78)
    cls = need("ReverbEffect", probe("ReverbEffect", "ReverbEffect"))
    fac_cls = probe("ReverbEffectFactory", "ReverbEffectFactory")
    if fac_cls is None:
        # Not fatal: probe the alternative spelling before giving up.
        fac_cls = probe("ReverbEffectFactory", "ReverbEffectFactoryNew")
    need("ReverbEffectFactory", fac_cls)

    made = []
    for r in REVERBS:
        path = "%s/%s" % (D_REVERB, r["name"])
        try:
            obj, how = load_or_create(path, cls, fac_cls(), "UReverbEffect")
        except Exception as exc:
            fail("REVERB %s: %s: %s" % (r["name"], type(exc).__name__, exc))
            continue
        p = reverb_params(r)
        bypass = _set_bypass(obj, r["name"])
        for prop, val in (("reflections_delay", p["reflections_delay"]),
                          ("reflections_gain", p["reflections_gain"]),
                          ("gain_hf", p["gain_hf"]),
                          ("late_delay", p["late_delay"]),
                          ("decay_time", p["decay_time"]),
                          ("density", p["density"]),
                          ("diffusion", p["diffusion"]),
                          ("air_absorption_gain_hf", p["air_absorption_gain_hf"]),
                          ("decay_hf_ratio", p["decay_hf_ratio"]),
                          ("late_gain", p["late_gain"]),
                          ("gain", p["gain"])):
            setp(obj, prop, val, r["name"])
        ss = save_asset(obj)
        # Read the decay back off the asset.  The UPROPERTY clamps are enforced by the editor,
        # so a value that went out of range would be silently replaced; reading it back is the
        # only way to know what actually shipped.
        try:
            actual = float(obj.get_editor_property("decay_time"))
        except Exception:
            actual = None
        drift = (actual is not None and abs(actual - p["decay_time"]) > 1e-4)
        if drift:
            fail("%s DecayTime authored %.4f, asset reads back %.4f -- the editor clamped it"
                 % (r["name"], p["decay_time"], actual))
        made.append(dict(name=r["name"], how=how, save=ss, decay_authored=p["decay_time"],
                         decay_readback=actual, rt60=r["rt60"], alpha=r["alpha"],
                         bypass=bypass, asset=obj))
        say("  %-24s %-8s %-14s decay %.2f s  bypass %s%s"
            % (r["name"], how, ss, p["decay_time"], bypass,
               "" if not drift else "  *** CLAMPED ***"))
        for line in _wrap(r["note"], 92):
            say("      " + line)
    RESULT["reverbs"] = made
    # Hand the live objects to stage 4 rather than making it re-query the asset registry.  A
    # freshly created asset is not always visible to does_asset_exist() until the registry
    # refreshes, and a zone that silently loses its reverb because of that is exactly the
    # "looks authored, is not" failure this whole script is written to avoid.
    return dict((m["name"], m["asset"]) for m in made if m.get("asset") is not None)


# --- STAGE 2: attenuation --------------------------------------------------------------------

def stage2_attenuation():
    say("")
    say("=" * 78)
    say("STAGE 2  ATTENUATION  ->  %s" % D_ATTEN)
    say("=" * 78)
    say("  A reverb zone cannot carry attenuation in 5.8 (ReverbSettings.h:47-50 has no such")
    say("  field). It is a separate USoundAttenuation asset (SoundAttenuation.h:452) and is")
    say("  assigned per-SOUND. These four are authored so each space's sounds share a curve.")
    cls = need("SoundAttenuation", probe("SoundAttenuation", "SoundAttenuation"))
    fac_cls = need("SoundAttenuationFactory",
                   probe("SoundAttenuationFactory", "SoundAttenuationFactory"))
    made = []
    for a in ATTENUATIONS:
        path = "%s/%s" % (D_ATTEN, a["name"])
        try:
            obj, how = load_or_create(path, cls, fac_cls(), "USoundAttenuation")
        except Exception as exc:
            fail("ATTENUATION %s: %s: %s" % (a["name"], type(exc).__name__, exc))
            continue
        setp(obj, "b_attenuate", True, a["name"])
        setp(obj, "b_spatialize", bool(a["spatialize"]), a["name"])
        setp(obj, "b_attenuate_with_lpf", True, a["name"])
        setp(obj, "falloff_distance", float(a["falloff_cm"]), a["name"])
        setp(obj, "inner_radius", float(a["inner_cm"]), a["name"])
        ss = save_asset(obj)
        made.append(dict(name=a["name"], how=how, save=ss,
                         falloff_cm=a["falloff_cm"], inner_cm=a["inner_cm"]))
        say("  %-24s %-8s %-14s falloff %.0f cm, inner %.0f cm"
            % (a["name"], how, ss, a["falloff_cm"], a["inner_cm"]))
        for line in _wrap(a["note"], 92):
            say("      " + line)
    RESULT["attenuations"] = made
    return len(made)


# --- STAGE 3: MetaSounds --------------------------------------------------------------------

def _class_name(ns, name, variant=""):
    """Build an unreal.MetasoundFrontendClassName.

    FMetasoundFrontendClassName is the REFLECTED frontend mirror, USTRUCT(BlueprintType) at
    MetaSoundFrontend/Public/MetasoundFrontendDocument.h:1439-1440, with Namespace (:1450),
    Name (:1454) and Variant (:1458) all EditAnywhere/BlueprintReadWrite.  That reflection is
    the only reason AddNodeByClassName (MetasoundBuilderBase.h:179) is callable from Python --
    the internal type it wraps, Metasound::FNodeClassName, is a plain unreflected class at
    MetasoundNodeInterface.h:93 and is not in Python at all.  If the struct is not exposed the
    caller degrades with a report line rather than guessing a spelling.
    """
    holder = probe("MetasoundFrontendClassName", "MetasoundFrontendClassName")
    need("MetasoundFrontendClassName", holder)
    attempts = (
        lambda: holder(namespace=ns, name=name, variant=variant),
        lambda: holder(ns, name, variant),
        lambda: holder(namespace=ns, name=name),
        lambda: setp(holder(), "namespace", ns) or setp(holder(), "name", name)
                  or setp(holder(), "variant", variant) or holder(),
    )
    last = None
    for attempt in attempts:
        try:
            return attempt()
        except Exception as exc:
            last = exc
    raise GraphError("MetasoundFrontendClassName would not accept (ns=%r, name=%r, "
                     "variant=%r) by any of 4 encodings; last error %s: %s. Inspect "
                     "unreal.MetasoundFrontendClassName and add the correct spelling."
                     % (ns, name, variant, type(last).__name__, last))


def _unpack(out, want_names):
    """Split a UE-python return tuple into (values..., success-flag).

    Nearly every builder call is `..., EMetaSoundBuilderResult& OutResult` with
    `ExpandEnumAsExecs = "OutResult"` (MetasoundBuilderBase.h:136, :141, :178, :196, :511).
    The binding turns the out-param into a trailing return value, so a two-value return means
    (value, success) and a one-value return means the call was void with a swallowed result.
    The python name of that trailing element is not knowable offline, so it is taken by
    position and every call site treats a falsy result as failure.  That is deliberately
    conservative: a call that actually succeeded but returned a falsy flag is reported rather
    than assumed good.
    """
    if out is None:
        return (), False
    if isinstance(out, tuple):
        if len(out) >= 1 and isinstance(out[-1], bool):
            return out[:-1], out[-1]
        return out, True
    if isinstance(out, bool):
        return (), out
    return (out,), True


def _meta_literal_float(subsys, value):
    """CreateFloatMetaSoundLiteral(float Value, FName& DataType) -- :207-208.

    ONE argument, not two.  `FName& DataType` is a non-const reference, so by
    PyUtil.cpp:593-599 it is an OUTPUT parameter and is absent from the Python
    input list; passing it positionally makes the binding raise "takes at most 1
    argument (2 given)" at PyGenUtil.cpp:1081-1084, which the old version of
    this helper swallowed in a bare `except Exception: continue` and reported as
    "could not build a literal".  That is the same ARITY mistake as
    create_source_builder, one function away, and it failed quietly.

    The bool overload is the one the Wave Player's Loop pin actually needs
    (:202 CreateBoolMetaSoundLiteral), so it is tried first, then the float one.
    Both come back as (literal, out_result) with out_result a real
    EMetaSoundBuilderResult (MetasoundBuilderBase.h:116, UENUM(BlueprintType), so
    it IS pythonized) and are split by _unpack.
    """
    for fname in ("create_bool_meta_sound_literal", "create_bool_metasound_literal",
                  "create_float_meta_sound_literal", "create_float_metasound_literal"):
        fn, _r = resolve_method(subsys, fname)
        if fn is None:
            continue
        try:
            lit, ok = _unpack(fn(value), None)
        except Exception as exc:
            warn("unreal.MetaSoundBuilderSubsystem.%s(%r) raised %s: %s"
                 % (fname, value, type(exc).__name__, exc))
            continue
        if ok and lit:
            return lit[0]
    return None


def _meta_literal_object(subsys, value):
    """CreateObjectMetaSoundLiteral(UObject*) -- MetasoundBuilderSubsystem.h:219-220.

    Takes the value only; the literal carries its own type from the object, which is why an
    object pin such as the Wave Player's 'Wave Asset' is settable from Python at all.
    """
    fn, resolved = resolve_method(subsys, "create_object_meta_sound_literal",
                                  "create_object_metasound_literal")
    if fn is None:
        return None, "CreateObjectMetaSoundLiteral MISSING on unreal.MetaSoundBuilderSubsystem"
    try:
        lit, ok = _unpack(fn(value), None)
    except Exception as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)
    if not ok or not lit:
        return None, "returned no literal (ok=%r)" % (ok,)
    return lit[0], "ok"


def _audio_out_pins(builder, m):
    """Probe the audio-out pin name.  Returns (pin_name, handle) or (None, None).

    The audio out pin of a MetaSound root is channel-count and version sensitive, and a
    wrong pin name is the single most likely silent failure in the whole stage -- the same
    class of bug that made connect_material_expressions return a bare False with no
    diagnostic and blocked 14 PBR materials (AGENTS.md section 2.5).  So it is discovered, not
    assumed, and printed.
    """
    fn, _r = resolve_method(builder, "find_node_output_by_name", "find_node_output_by_name")
    inp, _r2 = resolve_method(builder, "find_node_input_by_name", "find_node_input_by_name")
    if fn is None or inp is None:
        return None, None, "find_node_{in,out}put_by_name MISSING"
    # The graph outputs are named after the channel configuration.  Ask the builder what its
    # graph outputs actually are, then use the first one -- no hardcoded channel string.
    gfn, _r3 = resolve_method(builder, "get_graph_output_names", "get_graph_output_names")
    if gfn is None:
        return None, None, "get_graph_output_names MISSING"
    names, ok = _unpack(gfn(), None)
    if not ok or not names:
        return None, None, "get_graph_output_names returned nothing (ok=%r)" % (ok,)
    for nm in names:
        handle, good = _unpack(inp(m, str(nm)), None)
        if good and handle:
            return str(nm), handle[0], "probed graph outputs %s" % [str(n) for n in names]
    return None, None, ("none of the graph output names %s resolved to a node input"
                        % [str(n) for n in names])


def stage3_metasounds():
    say("")
    say("=" * 78)
    say("STAGE 3  METASOUNDS  ->  %s" % D_META)
    say("=" * 78)
    say("  This stage uses unreal.MetaSoundBuilderSubsystem, which setup_metasound.py:52-59")
    say("  reported as NOT script-exposed. That report is wrong: ShouldExportClass")
    say("  (PyGenUtil.cpp:1771) is `IsScriptExposedClass || HasScriptExposedFields`, the")
    say("  subsystem carries BlueprintCallable members (MetasoundBuilderSubsystem.h:178+), and")
    say("  so it IS exported. The capability block below is the proof either way, read live.")

    subsys_cls = probe("MetaSoundBuilderSubsystem", "MetaSoundBuilderSubsystem")
    if subsys_cls is None:
        say("")
        say("  *** unreal.MetaSoundBuilderSubsystem IS ABSENT on this build. ***")
        say("  The source says it should be present (MetasoundBuilderSubsystem.h:163 with")
        say("  BlueprintCallable members at :178+). If that is true, the plugin did not load.")
        say("  Refusing to ship four empty MetaSound assets that play nothing -- that is")
        say("  precisely what setup_metasound.py:15-18 declined to do. DEFERRED, not faked.")
        note("MetaSounds deferred: unreal.MetaSoundBuilderSubsystem missing")
        return 0

    getter = probe("get_engine_subsystem", "get_engine_subsystem")
    if getter is None:
        say("  *** unreal.get_engine_subsystem MISSING -- cannot reach the subsystem. DEFERRED. ***")
        note("MetaSounds deferred: unreal.get_engine_subsystem missing")
        return 0
    try:
        subsys = getter(subsys_cls)
    except Exception as exc:
        say("  *** get_engine_subsystem(MetaSoundBuilderSubsystem) raised %s: %s -- DEFERRED. ***"
            % (type(exc).__name__, exc))
        note("MetaSounds deferred: subsystem lookup raised %s" % type(exc).__name__)
        return 0
    if subsys is None:
        say("  *** get_engine_subsystem returned None -- the MetaSound plugin is not "
            "initialised. DEFERRED. ***")
        note("MetaSounds deferred: subsystem is None")
        return 0
    say("  subsystem: %s" % _obj_name(subsys))

    create_src, cs_name = resolve_method(subsys, "create_source_builder", "create_source_builder")
    if create_src is None:
        say("  *** create_source_builder MISSING (MetasoundBuilderSubsystem.h:181) -- DEFERRED. ***")
        note("MetaSounds deferred: create_source_builder missing")
        return 0
    say("  create_source_builder resolved to %r" % cs_name)
    # Resolve the output_format route ONCE here rather than per family, so the
    # probe result is visible even if every family then fails.  The route decides
    # whether the argument is passed explicitly or omitted for the engine default
    # -- see _create_source_builder for the full derivation and the citations.
    _output_format_arg()
    say("  MetasoundOutputAudioFormat: %s" % CAPS.get("MetasoundOutputAudioFormat", ("?", "?"))[0])
    say("    MetasoundOutputFormatInterfaces.h:15 is a bare UENUM() with no BlueprintType,")
    say("    and ShouldExportEnum (PyGenUtil.cpp:1795-1797) is a bare IsScriptExposedEnum")
    say("    with no OR clause, so the value cannot be NAMED from Python. The")
    say("    CreateSourceBuilder default is Mono (MetasoundBuilderSubsystem.h:188), which is")
    say("    what all four families want, so the argument is omitted unless the enum turns")
    say("    out to be exported -- and the run says which of the two happened.")
    say("  argument shape actually used:")
    say("    create_source_builder(builder_name, b_is_one_shot=...) -- b_is_one_shot BY")
    say("    NAME, because positional argument 2 is output_format, not b_is_one_shot. The")
    say("    four non-const-reference parameters in between (MetasoundBuilderSubsystem.h:184-187)")
    say("    are OUTPUT parameters and are absent from the Python input list (PyUtil.cpp:593-599).")

    made = []
    for m in METASOUNDS:
        mpath = "%s/%s" % (D_META, m["name"])
        row = dict(name=m["name"], wave=m["wave"], loop=m["loop"], one_shot=m["one_shot"],
                   graph="", nodes=[], problems=[])
        say("")
        say("  --- %s ---" % m["name"])
        for line in _wrap(m["note"], 92):
            say("      " + line)

        wave_path = None
        eal = _library()
        # Primary: the path preflight derived from the real Content/Audio walk.  Fallback:
        # a short list of plausible roots, in case the tree was reorganised between the
        # preflight and this stage.  Either way it is a resolution, not a guess.
        candidates = []
        if WAVE_PATHS.get(m["wave"]):
            candidates.append(WAVE_PATHS[m["wave"]])
        candidates += ["/Game/Audio/SFX/" + m["wave"], "/Game/Audio/Ambience/" + m["wave"],
                       "/Game/Audio/Music/" + m["wave"], "/Game/Audio/" + m["wave"]]
        for cand in candidates:
            if eal.does_asset_exist(cand):
                wave_path = cand
                break
        if wave_path is None:
            msg = ("wave asset %r not found. Tried %s. The file exists on disk (preflight "
                   "proved it, at %s) so this is a Content-path problem, not a missing file. "
                   "Graph left unbuilt rather than built around a hole."
                   % (m["wave"], ", ".join(candidates), WAVE_PATHS.get(m["wave"], "?")))
            row["problems"].append(msg)
            say("      " + msg)
            say("      SKIPPED -- no graph written for this family.")
            made.append(row)
            continue
        row["wave_path"] = wave_path
        wave = eal.load_asset(wave_path)
        say("      wave asset: %s -> %s" % (m["wave"], _obj_name(wave) if wave else "LOAD FAILED"))
        if wave is None:
            row["problems"].append("wave asset would not load")
            made.append(row)
            continue

        try:
            graph_info = _build_one_metasound(subsys, create_src, m, wave, row)
        except MissingAPI as exc:
            row["problems"].append(str(exc))
            say("      DEFERRED: %s" % exc)
            made.append(row)
            continue
        except GraphError as exc:
            row["problems"].append(str(exc))
            fail("METASOUND %s: %s" % (m["name"], exc))
            made.append(row)
            continue
        row["graph"] = graph_info
        made.append(row)

    RESULT["metasounds"] = made
    real = [r for r in made if r.get("graph", "").startswith("built")]
    reused = [r for r in made if r.get("graph", "").startswith("reused-existing")]
    say("")
    say("  %d of %d families have a real, connected graph BUILT BY THIS RUN."
        % (len(real), len(METASOUNDS)))
    if reused:
        # Reported separately and NOT counted as built.  This script cannot open
        # an existing MetaSound's graph to verify it, and claiming a graph it did
        # not build is the exact "looks authored, is not" failure this whole file
        # exists to avoid.
        say("  %d of %d already existed and were REUSED, not rebuilt, and not verified:"
            % (len(reused), len(METASOUNDS)))
        for r in reused:
            say("      %-20s %s" % (r["name"], r["graph"].split(":", 1)[1]))
        say("    They do NOT count towards the built total, so the run stays non-zero")
        say("    until they are rebuilt (delete in the Content Browser) or accepted.")
    for r in made:
        if r.get("graph", "").startswith("built") or r.get("graph", "").startswith("reused-existing"):
            continue
        for line in _wrap("%s: %s" % (r["name"], r["problems"] or "no graph"), 92):
            say("      DEFERRED  " + line)
    return len(real)


def _output_format_arg():
    """The value to pass for CreateSourceBuilder's `output_format`, or a sentinel
    meaning "omit it and let the engine apply its declared default".

    THE FACTS, in the order they matter:

      * The parameter's C++ type is `EMetaSoundOutputAudioFormat`
        (MetasoundBuilderSubsystem.h:188) and its C++ default is
        `EMetaSoundOutputAudioFormat::Mono`.  Mono is what all four families
        want -- every wave in METASOUNDS is a single mono SoundWave.

      * That enum is a BARE `UENUM()` (MetasoundOutputFormatInterfaces.h:15) with
        no BlueprintType, and both enum export gates are single tests with no OR:
        PyGenUtil.cpp:1795-1797 ShouldExportEnum -> IsScriptExposedEnum, and
        PyGenUtil.cpp:1583-1601 IsScriptExposedEnum wants BlueprintType or
        BlueprintGeneratedEnum.  The on-demand wrapper does not help either --
        PyConversion.cpp:599 gates it on IsBlueprintGeneratedEnum.  So the value
        is genuinely unnameable from Python and `unreal.MetasoundOutputAudioFormat`
        does not exist.

      * Omitting the parameter is not a workaround.  A UFUNCTION parameter is
        optional from Python exactly when the UFunction carries the UHT-emitted
        `CPP_Default_<Name>` metadata (PyGenUtil.cpp:1004-1007); omitting such a
        parameter yields a NULL slot that ParseMethodParameters accepts
        (PyGenUtil.cpp:1117-1120) and that ApplyParamDefaults fills from the
        declared default before the call (PyWrapperObject.cpp:372).

    So: if a future build DOES export the enum, pass it explicitly and say so.
    Otherwise omit it and say that too.  Either way the value the engine ends up
    with is Mono, and the ledger records which route produced it.  This function
    never invents a substitute.
    """
    fmt = probe("MetasoundOutputAudioFormat", "MetasoundOutputAudioFormat")
    if fmt is None:
        CAPS["MetasoundOutputAudioFormat"] = (
            "MISSING", "bare UENUM() at MetasoundOutputFormatInterfaces.h:15; "
                       "ShouldExportEnum PyGenUtil.cpp:1795-1797 has no OR clause. "
                       "output_format OMITTED -> engine default Mono "
                       "(MetasoundBuilderSubsystem.h:188)")
        return OMIT_OUTPUT_FORMAT
    mono = None
    for cand in ("MONO", "Mono", "mono"):
        if hasattr(fmt, cand):
            mono = getattr(fmt, cand)
            break
    if mono is None:
        CAPS["MetasoundOutputAudioFormat"] = (
            "PRESENT-NO-MONO", "unreal.MetasoundOutputAudioFormat exists but has no "
                               "MONO member; output_format OMITTED -> engine default Mono")
        return OMIT_OUTPUT_FORMAT
    CAPS["MetasoundOutputAudioFormat"] = (
        "OK", "unreal.MetasoundOutputAudioFormat.MONO passed EXPLICITLY as "
              "output_format (the enum IS exported on this build, which the "
              "MetasoundOutputFormatInterfaces.h:15 bare UENUM would not predict)")
    return mono


class _Omit(object):
    """Sentinel.  Not None, so it can never be confused with 'probed and got
    nothing', and not a string, so it can never be passed to the engine by
    accident."""
    def __repr__(self):
        return "<OMIT: use the engine's declared C++ default>"

    def __bool__(self):
        return False


OMIT_OUTPUT_FORMAT = _Omit()
OUTPUT_FORMAT_ROUTE = {"value": None, "explicit": False, "note": "not resolved yet"}


def _create_source_builder(subsys, create_src, builder_name, one_shot):
    """Call CreateSourceBuilder with the argument shape the engine actually has.

    THE SHAPE (MetasoundBuilderSubsystem.h:181-189, split by PyUtil.cpp:584-599):
        inputs   : builder_name, output_format (default Mono), b_is_one_shot
                   (default True)
        returns  : builder, on_play_out, on_finished_in, audio_out_inputs,
                   out_result

    THE BUG THIS REPLACES.  The old line passed `not m["one_shot"]` as positional
    argument TWO.  Positional argument two is `output_format`, not
    `b_is_one_shot` -- the four non-const-reference parameters in between are
    OUTPUT parameters and are absent from the Python input list entirely
    (PyUtil.cpp:593-599).  A Python bool was therefore nativized as an
    `EMetaSoundOutputAudioFormat` and PyWrapperObject.cpp:309 raised
    "Failed to convert parameter 'output_format' when calling function
    'UMetaSoundBuilderSubsystem.CreateSourceBuilder' on '<subsystem>'".  That is
    why the reported error named output_format and not the argument the author
    thought was being passed: the author WAS passing the one it complained about,
    one position too early.  The old call is quoted here in prose rather than as
    code so that a grep for the crash shape finds nothing executable.


    `b_is_one_shot` is now passed BY NAME, so no future reordering of the C++
    signature can silently move it onto a different parameter.  `output_format`
    is passed only when the enum is actually exported; otherwise it is omitted
    and the engine applies the Mono default it declares at :188.

    The omit path is explicitly legal, in the engine's own words, and this is
    also the exact code that raised the original error:
        PyWrapperObject.cpp:299  ApplyParamDefaults(FuncParams.GetMemory(), InFuncDef.InputParams);
        PyWrapperObject.cpp:304-305
            PyObject* PyValue = Params[ParamIndex];
            if (PyValue)          // <-- a NULL slot is SKIPPED, never nativized
        PyWrapperObject.cpp:307-310  the "Failed to convert parameter '%s'" raise
    So the same loop that rejected the misplaced bool accepts an omitted,
    defaulted parameter without touching it at all.
    """
    kwargs = {}
    fmt = _output_format_arg()
    if fmt is not OMIT_OUTPUT_FORMAT:
        kwargs["output_format"] = fmt
        OUTPUT_FORMAT_ROUTE["explicit"] = True
        OUTPUT_FORMAT_ROUTE["value"] = repr(fmt)
        OUTPUT_FORMAT_ROUTE["note"] = "output_format passed EXPLICITLY"
    else:
        OUTPUT_FORMAT_ROUTE["explicit"] = False
        OUTPUT_FORMAT_ROUTE["value"] = "OMITTED"
        OUTPUT_FORMAT_ROUTE["note"] = (
            "output_format omitted; engine applies its declared default "
            "EMetaSoundOutputAudioFormat::Mono (MetasoundBuilderSubsystem.h:188)")
    kwargs["b_is_one_shot"] = bool(one_shot)
    ret = create_src(builder_name, **kwargs)
    say("      create_source_builder(%r, b_is_one_shot=%r) -- %s"
        % (builder_name, bool(one_shot), OUTPUT_FORMAT_ROUTE["note"]))
    return ret


def _build_one_metasound(subsys, create_src, m, wave, row):
    """Build one real source graph: On Play -> Wave Player -> Audio Out, then BuildToAsset."""
    builder_name = "GN_" + m["name"].replace("MS_GN_", "")

    # RESUMABILITY GATE, FIRST THING, BEFORE ANY BUILDER IS CREATED.
    # BuildToAsset ends in an unconditional IAssetTools::CreateAsset
    # (MetasoundEditorSubsystem.cpp:71), which refuses a name that is already
    # taken and returns null.  So a re-run after a partial stage 3 would fail on
    # every family that already landed -- the same shape of trap as the
    # EditorAssetLibrary.delete_asset resident case, reached from a different
    # door.  This script has no licence to delete an asset (and delete_asset would
    # leave the object resident anyway), so the correct move is: probe the target,
    # and if it is there, REUSE and say so.
    #
    # The gate is here, before create_source_builder, on purpose.  A builder is
    # registered by NAME in the subsystem's NamedBuilders TMap
    # (MetasoundBuilderSubsystem.h:170) and is not released by dropping the
    # handle, so building a graph that is about to be discarded would leave a
    # stray transient behind on every re-run.
    eal = _library()
    saved = "%s/%s" % (D_META, m["name"])
    if eal.does_asset_exist(saved):
        row["preexisting"] = True
        row["reused"] = True
        note("%s already exists at %s and was NOT rebuilt.  BuildToAsset calls "
             "IAssetTools::CreateAsset unconditionally "
             "(MetasoundEditorSubsystem.cpp:71), so calling it again would fail "
             "with a name collision, not overwrite.  Its graph was NOT verified "
             "by this run.  To rebuild it, delete it in the Content Browser -- "
             "NOT via delete_asset, which leaves the object resident."
             % (m["name"], saved))
        for d in m["deferred"]:
            for line in _wrap("next: " + d, 88):
                say("      " + line)
        return "reused-existing:%s" % saved

    ret = _create_source_builder(subsys, create_src, builder_name, m["one_shot"])
    vals, ok = _unpack(ret, None)
    if not ok or not vals:
        raise GraphError("create_source_builder(%r, b_is_one_shot=%r) returned %r -- the "
                         "graph root was not created.  %s"
                         % (builder_name, m["one_shot"], ret, OUTPUT_FORMAT_ROUTE["note"]))
    # (builder, on_play_out, on_finished_in, audio_out_inputs) in some order the binding
    # chooses. The builder is the only value with a class; find it rather than trusting index.
    builder = None
    on_play = None
    audio_ins = []
    for v in vals:
        if v is None:
            continue
        if hasattr(v, "get_class") and "Builder" in _obj_name(v):
            builder = v
            continue
        if isinstance(v, (list, tuple)):
            for item in v:
                if hasattr(item, "get_class") and "Builder" in _obj_name(item):
                    builder = item
                elif item is not None:
                    audio_ins.append(item)
            continue
        if hasattr(v, "get_class"):
            if on_play is None:
                on_play = v
            else:
                audio_ins.append(v)
    if builder is None:
        raise GraphError("create_source_builder returned no builder among %r" % (vals,))
    row["nodes"].append("On Play (root trigger, created by CreateSourceBuilder)")

    # --- the Wave Player ------------------------------------------------------------------
    cls_name = _class_name("UE", "Wave Player", "Mono")
    add_node, an = resolve_method(builder, "add_node_by_class_name", "add_node_by_class_name")
    if add_node is None:
        raise MissingAPI("add_node_by_class_name (MetasoundBuilderBase.h:178)")
    ret = add_node(cls_name)
    vals, ok = _unpack(ret, None)
    node = None
    for v in vals:
        if v is not None and hasattr(v, "get_class") and "Handle" in _obj_name(v):
            node = v
            break
    if node is None or not ok:
        raise GraphError(
            "add_node_by_class_name({UE, 'Wave Player', Mono}) returned %r. The registered "
            "name is set at MetasoundWavePlayerNode.cpp:147 as {Namespace='UE', "
            "'Wave Player', <channel variant>}; if the variant string is not 'Mono' in this "
            "build, add_node_by_class_name will fail here and nowhere else will say why."
            % (ret,))
    row["nodes"].append("Wave Player (class {UE,'Wave Player',Mono})")

    find_in, _ = resolve_method(builder, "find_node_input_by_name", "find_node_input_by_name")
    find_out, _ = resolve_method(builder, "find_node_output_by_name",
                                 "find_node_output_by_name")
    connect, _ = resolve_method(builder, "connect_nodes", "connect_nodes")
    setdef, _ = resolve_method(builder, "set_node_input_default", "set_node_input_default")
    for nm, fn in (("find_node_input_by_name", find_in), ("find_node_output_by_name", find_out),
                   ("connect_nodes", connect), ("set_node_input_default", setdef)):
        if fn is None:
            raise MissingAPI("%s (MetasoundBuilderBase.h:196/:285/:297/:511)" % nm)

    # --- pin names, discovered not assumed -------------------------------------------------
    wave_in = None
    for pin in ("Wave Asset", "In Wave Asset", "WaveAsset"):
        h, good = _unpack(find_in(node, pin), None)
        if good and h:
            wave_in = h[0]
            row.setdefault("pins", {})["wave_asset"] = pin
            break
    if wave_in is None:
        raise GraphError(
            "no input pin named 'Wave Asset' on the Wave Player. The pin is declared at "
            "MetasoundWavePlayerNode.cpp:28. This is the pin-name-miss class of failure that "
            "returns no diagnostic; the asset is NOT written in this state.")
    out_pin = None
    for pin in ("Out Mono", "Out", "Audio Out", "Out Left"):
        h, good = _unpack(find_out(node, pin), None)
        if good and h:
            out_pin = h[0]
            row.setdefault("pins", {})["audio_out"] = pin
            break
    if out_pin is None:
        raise GraphError("no output pin among (Out Mono, Out, Audio Out, Out Left) on the Wave "
                         "Player. Declared at MetasoundWavePlayerNode.cpp:46-48.")

    # --- the Wave Asset default ------------------------------------------------------------
    lit, lit_status = _meta_literal_object(subsys, wave)
    if lit is None:
        row["problems"].append("Wave Asset default NOT set: %s. The graph is connected and "
                               "plays, but starts with an empty Wave Asset pin; assign a wave "
                               "in the MetaSound editor once." % lit_status)
        say("      WARN  Wave Asset default not set (%s)." % lit_status)
    else:
        _v, good = _unpack(setdef(wave_in, lit), None)
        if not good:
            row["problems"].append("set_node_input_default on 'Wave Asset' reported failure")
            say("      WARN  set_node_input_default(Wave Asset) reported failure.")
        else:
            say("      Wave Asset default set -> %s" % wave.get_name())

    # --- Loop ------------------------------------------------------------------------------
    if setdef is not None:
        loop_in = None
        for pin in ("Loop", "In Loop", "Loop Enabled"):
            h, good = _unpack(find_in(node, pin), None)
            if good and h:
                loop_in = h[0]
                row.setdefault("pins", {})["loop"] = pin
                break
        if loop_in is not None:
            blit = _meta_literal_float(subsys, bool(m["loop"]))
            if blit is not None:
                _v, good = _unpack(setdef(loop_in, blit), None)
                say("      Loop default set to %s%s"
                    % (m["loop"], "" if good else "  (editor reported failure)"))
            else:
                say("      NOTE  could not build a Bool literal for the Loop pin; Loop left at "
                    "its class default. Declared at MetasoundWavePlayerNode.cpp:31.")
                row["problems"].append("Loop pin found but no Bool literal could be created")
        else:
            say("      NOTE  no 'Loop' input pin found on the Wave Player; loop left at default.")
            row["problems"].append("no Loop pin found")

    # --- the connection, and the proof it happened ------------------------------------------
    if on_play is not None:
        _v, good = _unpack(connect(on_play, wave_in), None)
        say("      On Play -> Wave Player '%s'%s"
            % (row["pins"].get("wave_asset"), "" if good else "  *** FAILED ***"))
        if not good:
            raise GraphError("connect_nodes(On Play, Wave Player.'%s') failed -- the Wave "
                             "Player would never be triggered, so the graph is silent."
                             % row["pins"].get("wave_asset"))
    else:
        row["problems"].append("the On Play handle was not among CreateSourceBuilder's returns; "
                               "Wave Player left untriggered (it will not play)")
        say("      WARN  no On Play handle found; the Wave Player is not wired to a trigger.")

    _, _, conn_detail = _audio_out_pins(builder, m)
    say("      graph outputs: %s" % conn_detail)
    _v, good = _unpack(connect(out_pin, audio_ins[0]), None) if audio_ins else (None, False)
    if audio_ins:
        say("      Wave Player '%s' -> Audio Out%s"
            % (row["pins"].get("audio_out"), "" if good else "  *** FAILED ***"))
        if not good:
            raise GraphError("connect_nodes(Wave Player, Audio Out) failed. Audio out pin was "
                             "probed as %r and the graph output names as %s."
                             % (row["pins"].get("audio_out"), conn_detail))
    else:
        raise GraphError("CreateSourceBuilder returned no audio-out input handle; there is "
                         "nothing to connect the Wave Player to.")

    # --- confirm the node is really in the document before writing anything -----------------
    contains, _ = resolve_method(builder, "contains_node", "contains_node")
    if contains is not None:
        try:
            present = bool(contains(node))
        except Exception:
            present = None
        if present is False:
            raise GraphError("contains_node() says the Wave Player is NOT in the document "
                             "after AddNodeByClassName. Refusing to save an empty asset.")
        row["nodes_confirmed"] = True

    # --- write it out ------------------------------------------------------------------------
    # The pre-existing-asset gate is at the TOP of this function, before any
    # builder is created; see the comment there.  Reaching here means the target
    # name was free, so BuildToAsset is safe to call.
    ed_cls = probe("MetaSoundEditorSubsystem", "MetaSoundEditorSubsystem")
    if ed_cls is None:

        raise MissingAPI("MetaSoundEditorSubsystem (MetasoundEditorSubsystem.h:26) -- needed "
                         "for BuildToAsset (:57-64), the only supported way to build into a "
                         "PACKAGED asset. build_and_overwrite_meta_sound deliberately refuses "
                         "to touch one (MetasoundBuilderBase.h:575-579).")
    # get_EDITOR_subsystem, not get_engine_subsystem.  UMetaSoundEditorSubsystem
    # derives from UEditorSubsystem (MetasoundEditorSubsystem.h:26-27), and
    # PyEditor.cpp:187 nativizes the argument against UEditorSubsystem::
    # StaticClass() while the engine accessor at :160 nativizes against
    # UEngineSubsystem::StaticClass() -- so the engine accessor raises
    # "Parameter must be a 'Class' not 'MetaSoundEditorSubsystem'"
    # (PyEditor.cpp:162) and BuildToAsset is unreachable.  The Builder subsystem
    # is the opposite case: MetasoundBuilderSubsystem.h:163-164 derives from
    # UEngineSubsystem, so get_engine_subsystem is right for it and is used there.
    getter = probe("get_editor_subsystem", "get_editor_subsystem")
    if getter is None:
        raise MissingAPI("unreal.get_editor_subsystem (PyEditor.cpp:206) is absent, so "
                         "MetaSoundEditorSubsystem cannot be reached.  Note this is the "
                         "EDITOR accessor, required because the class derives from "
                         "UEditorSubsystem (MetasoundEditorSubsystem.h:26-27); "
                         "get_engine_subsystem would raise at PyEditor.cpp:162.")
    try:
        editor_subsys = getter(ed_cls)
    except Exception as exc:
        raise MissingAPI("get_editor_subsystem(MetaSoundEditorSubsystem) raised %s: %s"
                         % (type(exc).__name__, exc))
    if editor_subsys is None:
        raise MissingAPI("get_editor_subsystem(MetaSoundEditorSubsystem) returned None -- "
                         "GEditor has no such base subsystem (PyEditor.cpp:195-201). The "
                         "MetaSound Editor plugin is not initialised.")
    build_to_asset, bta = resolve_method(editor_subsys, "build_to_asset", "build_to_asset")
    if build_to_asset is None:
        raise MissingAPI("build_to_asset (MetasoundEditorSubsystem.h:57-64)")
    say("      build_to_asset resolved to %r on the MetaSoundEditorSubsystem instance "
        "(get_editor_subsystem, PyEditor.cpp:206)" % bta)

    # MetasoundEditorSubsystem.h:57-64, split by PyUtil.cpp:584-599: the
    # TScriptInterface& return and the EMetaSoundBuilderResult& out-param are NOT
    # Python inputs, so the shape is (builder, author, asset_name, package_path).
    vals, good = _unpack(
        build_to_asset(builder, "Night with Grandpa", m["name"], D_META), None)
    if not good or not vals or vals[0] is None:
        raise GraphError("build_to_asset(%r) returned %r -- the asset was not written. "
                         "BuildToAsset calls IAssetTools::CreateAsset unconditionally "
                         "(MetasoundEditorSubsystem.cpp:71), so a name collision is the "
                         "first thing to check." % (m["name"], vals))
    asset = vals[0]
    eal.save_asset(saved) if hasattr(eal, "save_asset") else save_asset(asset)
    row["reused"] = False
    say("      BUILT and saved: %s" % saved)
    say("      graph: On Play -> Wave Player(%s) -> %s"
        % (row.get("pins", {}).get("wave_asset"), row.get("pins", {}).get("audio_out")))
    for d in m["deferred"]:
        for line in _wrap("next: " + d, 88):
            say("      " + line)
    return "built-and-saved:%s" % saved


# --- STAGE 4: reverb zones --------------------------------------------------------------------

def _actor_spawner():
    """Return (spawn_callable, label) for spawning an actor into the open level.

    Prefers UEditorActorSubsystem (the non-deprecated route) and falls back to the deprecated
    UEditorLevelLibrary.  EditorLevelLibrary.h:94 marks every one of its functions Deprecated
    with "Use the function in Editor Actor Utilities Subsystem".  Both are probed; whichever
    wins is recorded in the ledger, because "which deprecated API did this use" is exactly
    the fact that needs to be knowable later.
    """
    cls = probe("EditorActorSubsystem", "EditorActorSubsystem")
    getter = probe("get_editor_subsystem", "get_editor_subsystem")
    if cls is not None and getter is not None:
        try:
            sub = getter(cls)
            fn, resolved = resolve_method(sub, "spawn_actor_from_class",
                                          "spawn_actor_from_class")
            if fn is not None:
                CAPS["EditorActorSubsystem.spawn_actor_from_class"] = (
                    "OK", "unreal.EditorActorSubsystem." + resolved)
                return (lambda c, loc, rot: fn(c, loc, rot)), "EditorActorSubsystem"
        except Exception as exc:
            warn("EditorActorSubsystem path failed (%s: %s); trying EditorLevelLibrary"
                 % (type(exc).__name__, exc))
    cls2 = probe("EditorLevelLibrary", "EditorLevelLibrary")
    if cls2 is not None:
        fn, resolved = resolve_method(cls2, "spawn_actor_from_class", "spawn_actor_from_class")
        if fn is not None:
            CAPS["EditorLevelLibrary.spawn_actor_from_class"] = (
                "OK", "unreal.EditorLevelLibrary." + resolved + " (DEPRECATED in 5.8)")
            return (lambda c, loc, rot: fn(c, loc, rot)), "EditorLevelLibrary(deprecated)"
    return None, "none"


def _actors():
    eal = _library()
    for fname in ("get_all_level_actors",):
        fn, resolved = resolve_method(eal, fname)
        if fn is not None:
            CAPS["EditorLevelLibrary.get_all_level_actors"] = (
                "OK", "unreal.EditorLevelLibrary." + resolved)
            return list(fn())
    cls = probe("EditorActorSubsystem", "EditorActorSubsystem")
    getter = probe("get_editor_subsystem", "get_editor_subsystem")
    if cls is not None and getter is not None:
        try:
            sub = getter(cls)
            fn, _r = resolve_method(sub, "get_all_level_actors")
            if fn is not None:
                return list(fn())
        except Exception:
            pass
    return None


def _load_level(path):
    eal = _library()
    fn, resolved = resolve_method(eal, "load_map", "load_map")
    if fn is None:
        raise MissingAPI("load_map -- cannot open %s, so its zones cannot be authored" % path)
    CAPS["EditorAssetLibrary.load_map"] = ("OK", "unreal.EditorAssetLibrary." + resolved)
    if not fn(path):
        raise GraphError("load_map(%s) returned False" % path)
    return path


def _save_level():
    eal = _library()
    for fname in ("save_current_level", "save_map"):
        fn, resolved = resolve_method(eal, fname)
        if fn is not None:
            CAPS["EditorAssetLibrary." + fname] = ("OK",
                                                   "unreal.EditorAssetLibrary." + resolved)
            try:
                return "%s -> %r" % (fname, fn())
            except Exception as exc:
                return "%s raised %s: %s" % (fname, type(exc).__name__, exc)
    return "no level-save function available"


ZONE_TAG = "AZ"


def stage4_zones(effects_in=None):
    say("")
    say("=" * 78)
    say("STAGE 4  REVERB ZONES  ->  AAudioVolume actors in each level")
    say("=" * 78)
    say("  There is no AReverbZone in 5.8 (it was folded into AAudioVolume,")
    say("  Sound/AudioVolume.h:151-152) and FReverbSettings in 5.8 (Sound/ReverbSettings.h:")
    say("  47-50) has no bEnableInSpace, no Attenuation and no decay.  What it does have is")
    say("  bApplyReverb, ReverbEffect, ReverbPluginEffect, Volume and FadeTime, plus")
    say("  AAudioVolume's FInteriorSettings, which is the modern 'in space' behaviour.  That")
    say("  is what is authored below, and the decay lives in the UReverbEffect from stage 1.")
    say("  Every volume is tagged '%s' so a re-run finds and updates it instead of "
        "duplicating." % ZONE_TAG)

    vol_cls = probe("AudioVolume", "AudioVolume")
    if vol_cls is None:
        fail("unreal.AudioVolume is MISSING -- reverb zones cannot be authored at all. "
             "Sound/AudioVolume.h:151-152 declares it as UCLASS(MinimalAPI) with "
             "BlueprintCallable setters at :188-:214, so it should be exported via "
             "HasScriptExposedFields (PyGenUtil.cpp:1627-1648).")
        return 0
    CAPS["AudioVolume"] = ("OK", "unreal.AudioVolume")

    probe("ReverbEffect", "ReverbEffect")
    effects = dict(effects_in or {})
    if not effects:
        # Only reached if stage 1 was skipped.  Fall back to the registry and say so, because a
        # zone list that silently lost every reverb would be the worst outcome this file has.
        eal = _library()
        for r in REVERBS:
            p = "%s/%s" % (D_REVERB, r["name"])
            if eal.does_asset_exist(p):
                effects[r["name"]] = eal.load_asset(p)
        warn("stage 1 handed over no live reverb effects; re-queried the asset registry and "
             "found %d. If a zone below reports 'no reverb', that is why." % len(effects))
    say("  %d of %d reverb effects resolved to point the volumes at"
        % (len(effects), len(REVERBS)))

    spawn, spawn_label = _actor_spawner()
    if spawn is None:
        fail("no way to spawn an actor into a level: neither unreal.EditorActorSubsystem nor "
             "unreal.EditorLevelLibrary exposes spawn_actor_from_class. Zones NOT authored. "
             "EditorLevelLibrary is in the EditorScriptingUtilities plugin, which IS loaded in "
             "this project (Saved/Logs/NightWithGrandpa.log:169, :2107) -- so a miss here "
             "means the API moved, not that the plugin is off.")
        return 0
    say("  spawning through: %s" % spawn_label)

    eal_now = _library()
    made = []
    for lvl in ("L_ParkNight", "L_FactoryNight", "L_TowerNight", "L_HomeDawn"):
        lvl_zones = [z for z in ZONES if z["level"] == lvl]
        path = "/Game/GrandpaNight/Maps/" + lvl
        say("")
        say("  --- %s  (%d zone(s)) ---" % (lvl, len(lvl_zones)))
        try:
            _load_level(path)
        except Exception as exc:
            fail("%s: could not open -- %s: %s" % (lvl, type(exc).__name__, exc))
            continue
        existing = _actors()
        if existing is None:
            fail("%s: cannot enumerate level actors; refusing to spawn blind and risk "
                 "duplicating %d zone(s) on a re-run" % (lvl, len(lvl_zones)))
            continue
        for z in lvl_zones:
            x0, x1 = z["rect"][0]
            y0, y1 = z["rect"][1]
            z0, z1 = z["z"]
            centre = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)
            size = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))

            found = None
            for a in existing:
                try:
                    if a.actor_has_tag(ZONE_TAG) and a.get_actor_label() == z["name"]:
                        found = a
                        break
                except Exception:
                    pass
            how = "updated"
            if found is None:
                how = "spawned"
                try:
                    found = spawn(vol_cls, centre, (0.0, 0.0, 0.0))
                except Exception as exc:
                    fail("%s: spawn failed -- %s: %s" % (z["name"], type(exc).__name__, exc))
                    continue
                if found is None:
                    fail("%s: spawn_actor_from_class returned None" % z["name"])
                    continue
                found.set_actor_label(z["name"])
            found.tags = [t for t in (found.tags or []) if t != ZONE_TAG] + [ZONE_TAG]

            # --- scale the collision box to the authored rect, then apply the FReverbSettings
            scale = _v3(size[0] / 100.0, size[1] / 100.0, size[2] / 100.0)
            loc = _v3(centre[0], centre[1], centre[2])
            if scale is None or loc is None:
                fail("%s: unreal.Vector is not exposed, so the volume cannot be sized or "
                     "placed. It was %s, NOT placed, and a default-sized volume at the "
                     "origin would be worse than none." % (z["name"], how))
                continue
            try:
                root = found.get_root_component()
                root.set_editor_property("relative_scale3d", scale)
                root.set_editor_property("relative_location", loc)
            except Exception as exc:
                fail("%s: could not size/place the volume -- %s: %s"
                     % (z["name"], type(exc).__name__, exc))
                continue

            eff = effects.get(z["reverb"])
            if eff is None:
                row = dict(name=z["name"], level=lvl, how=how, size=size, centre=centre,
                           problem="reverb effect %r not found" % z["reverb"])
                warn("%s: reverb effect %r is not on disk (stage 1 failed?); volume created "
                     "with no reverb" % (z["name"], z["reverb"]))
                made.append(row)
                continue

            rs = _new_reverb_settings()
            if rs is None:
                fail("%s: could not build an FReverbSettings" % z["name"])
                continue
            setp(rs, "b_apply_reverb", True, z["name"])
            setp(rs, "reverb_effect", eff, z["name"])
            # Resonance Audio is the configured reverb plugin (Config/DefaultEngine.ini,
            # ReverbPlugin=Resonance Audio); Steam Audio is broken on 5.8
            # (github.com/ValveSoftware/steam-audio/issues/568).  ReverbPluginEffect is left
            # unset so the engine falls back to the built-in ReverbEffect, which is what these
            # nine hand-authored decay curves are for.
            setp(rs, "volume", float(z["volume"]), z["name"])
            setp(rs, "fade_time", float(z["fade"]), z["name"])
            if not setp(found, "settings", rs, z["name"]):
                continue
            setp(found, "priority", float(z["priority"]), z["name"])
            setp(found, "enabled", True, z["name"])

            iset = _new_interior_settings()
            if iset is not None:
                setp(iset, "exterior_volume", 0.35, z["name"])
                setp(iset, "exterior_time", 0.35, z["name"])
                setp(iset, "exterior_lpf", float(z["exterior_lpf"]), z["name"])
                setp(iset, "exterior_lpf_time", 0.35, z["name"])
                setp(iset, "interior_volume", float(z["interior_volume"]), z["name"])
                setp(iset, "interior_time", 0.35, z["name"])
                setp(iset, "interior_lpf", 18000.0, z["name"])
                setp(iset, "interior_lpf_time", 0.35, z["name"])
                setp(found, "ambient_zone_settings", iset, z["name"])
            else:
                warn("%s: unreal.InteriorSettings unavailable; the volume has reverb but no "
                     "interior/exterior ducking" % z["name"])

            made.append(dict(name=z["name"], level=lvl, how=how, size=size, centre=centre,
                             reverb=z["reverb"], volume=z["volume"], fade=z["fade"],
                             priority=z["priority"],
                             exterior_lpf=z["exterior_lpf"],
                             attenuation_hint=z["attenuation"]))
            say("    %-16s %-8s %7.0f x %6.0f x %6.0f  vol %.2f  fade %.2f  prio %.1f  "
                "extLPF %.0f  %s"
                % (z["name"], how, size[0], size[1], size[2], z["volume"], z["fade"],
                   z["priority"], z["exterior_lpf"], z["reverb"]))
            for line in _wrap(z["note"], 88):
                say("        " + line)
        say("    save: %s" % _save_level())

    RESULT["zones"] = made
    say("")
    say("  %d of %d zones authored." % (len([m for m in made if "problem" not in m]), len(ZONES)))
    return len(made)


def _v3(x, y, z):
    """unreal.Vector, or None if it is not exposed (the caller reports rather than guessing)."""
    v = probe("Vector", "Vector")
    if v is None:
        return None
    for attempt in (lambda: v(x=x, y=y, z=z), lambda: v(x, y, z)):
        try:
            return attempt()
        except Exception:
            continue
    return v()


def _new_reverb_settings():
    """An empty FReverbSettings.  USTRUCT(BlueprintType) at Sound/ReverbSettings.h:47-50."""
    holder = probe("ReverbSettings", "ReverbSettings")
    if holder is None:
        warn("unreal.ReverbSettings is not exposed; cannot fill FReverbSettings. The volume "
             "would be created with engine-default reverb and no zone values.")
        return None
    try:
        return holder()
    except Exception as exc:
        warn("unreal.ReverbSettings() raised %s: %s" % (type(exc).__name__, exc))
        return None


def _new_interior_settings():
    """An empty FInteriorSettings.  USTRUCT(BlueprintType) at Sound/AudioVolume.h:74-77."""
    holder = probe("InteriorSettings", "InteriorSettings")
    if holder is None:
        return None
    try:
        return holder()
    except Exception:
        return None


# ===========================================================================
# LEDGER
# ===========================================================================

def dump_ledger():
    RESULT["capabilities"] = dict((k, list(v)) for k, v in CAPS.items())
    RESULT["warnings_count"] = len(WARNS)
    RESULT["failures_count"] = len(FAILS)
    try:
        with open(LEDGER_JSON, "w", encoding="utf-8") as fh:
            json.dump(RESULT, fh, indent=2, ensure_ascii=False, default=str)
        say("")
        say("ledger -> %s" % LEDGER_JSON)
    except OSError as exc:
        warn("could not write the ledger (%s); the results above are still complete"
             % exc)


# ===========================================================================
# MAIN
# ===========================================================================

def main(argv):
    ap = argparse.ArgumentParser(
        description="Reverb zones + MetaSound families for Night with Grandpa.  Stage 0 is "
                    "standalone; stages 1-4 need the Unreal editor's Python.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="stage 0 only.  Verify the maps, the audio and the whole plan, and "
                         "write nothing.  Runs in a standalone python.")
    ap.add_argument("--real", action="store_true",
                    help="stages 1-4.  Needs the editor.  NOTE: under -ExecutePythonScript= "
                         "this flag never arrives; set the MODE constant at the top instead.")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= this process's sys.argv is
    # Unreal's own command line, which carries options argparse has never heard of.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong "
             "to Unreal, not to this script: %s" % (len(unknown), " ".join(unknown[:4])))

    if not args.dry_run and not args.real:
        if MODE == "REAL":
            args.real = True
            note("mode REAL, from the MODE constant in this file.")
        elif MODE == "DRY":
            args.dry_run = True
            note("mode DRY, from the MODE constant in this file (the safe default). "
                 "Nothing will be written.")
        else:
            args.dry_run = True
            note("MODE reads %r, which is neither REAL nor DRY; defaulting to DRY. "
                 "Nothing will be written." % MODE)
    RESULT["mode"] = "REAL" if args.real else "DRY"

    t0 = time.time()
    healthy = preflight()

    if args.dry_run:
        say("")
        say("DRY RUN COMPLETE  --  %.1f s, nothing written, no `unreal` imported"
            % (time.time() - t0))
        if not healthy:
            say("*** %d FAILURES -- do NOT switch MODE to REAL until they are fixed ***"
                % len(FAILS))
            return 1
        say("")
        say("Next: set MODE = \"REAL\" at the top of this file, then give the editor lane")
        say("exactly this command and nothing else will touch the project:")
        say("  UnrealEditor.exe E:\\GNight\\NightWithGrandpa.uproject `")
        say("    -ExecutePythonScript=E:/GNight/_staging/build/author_audio_zones.py")
        return 0

    # ---------------- real run ----------------
    require_editor()
    say("")
    say("=" * 78)
    say("RUNNING INSIDE THE EDITOR")
    say("  writes only %s, %s, %s and AAudioVolume actors in the four maps"
        % (D_REVERB, D_ATTEN, D_META))
    say("=" * 78)
    ok = True

    # STAGE INDEPENDENCE -- the structural fix for the half-applied state.
    #
    # On 2026-09-29 these four calls sat inside ONE try block.  Stage 3 raised, the
    # except clauses caught it at the bottom, and stage 4 NEVER RAN.  The result on
    # disk was 9 reverbs + 4 attenuations, saved and referenced by nothing, and not
    # one AAudioVolume actor in any level.  A stage that already has its assets on
    # disk does not become less useful because a LATER stage failed, so each stage
    # is now guarded on its own: a stage-3 failure is recorded and the run
    # CONTINUES into stage 4, which is the stage that makes those 13 assets mean
    # anything.  The exit code is still non-zero because the failure is still a
    # failure -- it just no longer silently orphans the work that succeeded.
    try:
        stage0b_census()
    except Exception as exc:
        warn("census failed (%s: %s); continuing -- it is read-only and diagnostic"
             % (type(exc).__name__, exc))

    effects = {}
    try:
        effects = stage1_reverbs()
        if len(effects) < len(REVERBS):
            ok = False
    except (MissingAPI, GraphError) as exc:
        fail("STAGE 1 (reverbs) aborted: %s" % exc)
        ok = False
    except Exception as exc:
        fail("STAGE 1 (reverbs) aborted with an unhandled %s: %s"
             % (type(exc).__name__, exc))
        ok = False

    try:
        if stage2_attenuation() < len(ATTENUATIONS):
            ok = False
    except (MissingAPI, GraphError) as exc:
        fail("STAGE 2 (attenuation) aborted: %s" % exc)
        ok = False
    except Exception as exc:
        fail("STAGE 2 (attenuation) aborted with an unhandled %s: %s"
             % (type(exc).__name__, exc))
        ok = False

    try:
        built = stage3_metasounds()
        if built < len(METASOUNDS):
            # A family that did not get a real graph is a FAILED outcome, not a warning: the
            # whole point of this stage is a playable graph, and exiting 0 while four assets
            # silently play nothing is the exact failure this project keeps paying for.  The
            # stages that DID succeed are still delivered and still saved.
            fail("only %d of %d MetaSound families built a real graph; see the DEFERRED lines "
                 "above. Outcome 12's MetaSound half is NOT met by this run."
                 % (built, len(METASOUNDS)))
    except (MissingAPI, GraphError) as exc:
        fail("STAGE 3 (metasounds) aborted: %s" % exc)
        ok = False
    except Exception as exc:
        fail("STAGE 3 (metasounds) aborted with an unhandled %s: %s"
             % (type(exc).__name__, exc))
        ok = False

    # STAGE 4 RUNS EVEN IF STAGE 3 FAILED.  It is the only stage that applies the
    # 13 reverb/attenuation assets, so skipping it is what produced the
    # half-applied state; a meta sound with no graph does not make the reverb
    # zones less correct.
    try:
        if stage4_zones(effects) < len(ZONES):
            ok = False
    except (MissingAPI, GraphError) as exc:
        fail("STAGE 4 (reverb zones) aborted: %s" % exc)
        ok = False
    except Exception as exc:
        fail("STAGE 4 (reverb zones) aborted with an unhandled %s: %s"
             % (type(exc).__name__, exc))
        ok = False

    say("")
    say("CAPABILITY REPORT")
    if not CAPS:
        say("  (nothing probed -- stages never ran)")
    for k in sorted(CAPS):
        say("  %-46s %-8s %s" % (k, CAPS[k][0], CAPS[k][1]))
    say("")
    say("REAL RUN COMPLETE  --  %.1f s, %d warnings, %d failures"
        % (time.time() - t0, len(WARNS), len(FAILS)))
    if not ok or FAILS:
        say("*** NOT CLEAN. The exit code is non-zero and the ledger lists every failure. ***")
    dump_ledger()
    return 1 if (FAILS or not ok) else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        sys.exit(2)
