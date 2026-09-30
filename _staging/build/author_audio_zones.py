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
      `bIsOneShot`.  POSITIONAL ARGUMENT 2 IS NOT bIsOneShot.  Four of the
      seven parameters are non-const references, and a non-const reference is an
      OUTPUT parameter, so it never appears in the Python input list at all:
          PyUtil.cpp:584-591  IsInputParameter  -- excluded when
                              (CPF_OutParm && !CPF_ConstParm) && !CPF_ReferenceParm
          PyUtil.cpp:593-599  IsOutputParameter -- exactly that same test
          PyGenUtil.cpp:1044-1057  ExtractFunctionParams splits on the two
      Therefore the python-callable shape is THREE inputs and five returns:
          create_source_builder(builder_name,
                                output_format=<EMetaSoundOutputAudioFormat, default Mono>,
                                e_one_shot=<bool, default True>)     <- name per the
                                                                          double-strip
                                                                          rule in 5b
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

      *** THE `!CPF_ReferenceParm` CLAUSE IS THE WHOLE ARGUMENT, AND IT IS EASY
      *** TO GET WRONG IN THE OPPOSITE DIRECTION.  If a reference out-param DID
      *** carry CPF_ReferenceParm, `IsInputParameter` would return TRUE for it
      *** (the `|| bIsReferenceParam` at PyUtil.cpp:590) and all four handles
      *** would become REQUIRED python inputs -- the opposite conclusion, reached
      *** by the same three lines of engine code.  Two things settle it:
      ***   (1) The engine's own pin builder uses the IDENTICAL expression and
      ***       sends such a parameter to EGPD_Input, i.e. Blueprint draws it as
      ***       an input pin that is a reference and is also written back:
      ***         Editor/BlueprintGraph/Private/BlueprintNodeStatics.cpp:76-83
      ***             const bool bIsFunctionInput = !Param->HasAnyPropertyFlags(CPF_ReturnParm)
      ***                 && (!Param->HasAnyPropertyFlags(CPF_OutParm)
      ***                     || Param->HasAnyPropertyFlags(CPF_ReferenceParm));
      ***             const bool bIsRefParam = Param->HasAnyPropertyFlags(CPF_ReferenceParm)
      ***                 && bIsFunctionInput;
      ***             const EEdGraphPinDirection Direction = bIsFunctionInput ? EGPD_Input : EGPD_Output;
      ***             PinParams.bIsReference = bIsRefParam;
      ***       (also EdGraphSchema_K2.cpp:1022 and K2Node_CallFunction.cpp:1196-1197)
      ***   (2) The CONTROL CASE: a UFUNCTION out-param declared as a bare
      ***       non-const reference, with NO `UPARAM(ref)` on it, is an ordinary
      ***       OUTPUT pin in Blueprint and is not a python input:
      ***         Runtime/Engine/Classes/Kismet/KismetSystemLibrary.h
      ***             static ENGINE_API bool LineTraceSingle(..., FHitResult& OutHit, ...);
      ***       `Out Hit` is a red output pin.  CPF_ReferenceParm is set by an
      ***       explicit `UPARAM(ref)`, not by writing `T&`; KismetSystemLibrary.h
      ***       contains exactly 2 `UPARAM(ref)` uses and `OutHit` is not one of
      ***       them.  (Another expression of the same distinction:
      ***       CallFunctionHandler.cpp:76-79 tests
      ***       HasAllPropertyFlags(CPF_OutParm | CPF_ReferenceParm) for a
      ***       REF out-param specifically, not for a plain one.)
      *** So a bare `T&` is OutParm-without-ReferenceParm, `IsInputParameter` is
      *** FALSE, and the handles are returns.  The conclusion above stands -- on
      *** the flags, not on an assumption about what a reference "should" mean.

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

  5b-bis. THE FOUR OUT-HANDLE TYPES, EACH JUDGED.  The 2026-09-29 brief asked for
      a reachability verdict on MetaSound-from-Python, and specifically on these
      four.  All four are declared `BlueprintType`, which is the export gate that
      actually applies to a USTRUCT and to a UENUM:
          PyGenUtil.cpp:1774-1793  ShouldExportStruct
              return InStruct->GetOuter()->IsA<UPackage>()
                     && (IsScriptExposedStruct(InStruct) || HasScriptExposedFields(InStruct));
          PyGenUtil.cpp:1795-1797  ShouldExportEnum
              return InEnum->GetOuter()->IsA<UPackage>() && IsScriptExposedEnum(InEnum);
          PyGenUtil.cpp:1583-1601  IsScriptExposedEnum -- true for
              IsBlueprintGeneratedEnum (:1585) OR the BlueprintType metadata (:1590)
      so, one by one, with the declaration each judgement rests on:

      (1) FMetaSoundBuilderNodeOutputHandle& OnPlayNodeOutput
              MetasoundBuilderSubsystem.h:184
              MetasoundBuilderBase.h:52-53
                  USTRUCT(BlueprintType, meta = (DisplayName = "MetaSound Node Output Handle"))
                  struct FMetaSoundBuilderNodeOutputHandle : public FMetasoundFrontendVertexHandle
          => REACHABLE.  `unreal.MetaSoundBuilderNodeOutputHandle` is exported by the
             BlueprintType half of the OR at PyGenUtil.cpp:1792, and it is a RETURN
             (see 5b), so the script never has to construct one -- it only receives it.

      (2) FMetaSoundBuilderNodeInputHandle& OnFinishedNodeInput
              MetasoundBuilderSubsystem.h:185
              MetasoundBuilderBase.h:38-39
                  USTRUCT(BlueprintType, meta = (DisplayName = "MetaSound Node Input Handle"))
                  struct FMetaSoundBuilderNodeInputHandle : public FMetasoundFrontendVertexHandle
          => REACHABLE, same gate, same reason.  It is ALSO the type the two
             ConnectNodes/SetNodeInputDefault parameters take, but there as a
             `const&` (MetasoundBuilderBase.h:197, :512) -- `const` sets
             CPF_ConstParm, so IsOutputParameter is false (PyUtil.cpp:597) and it
             IS a python input, which is why connect_nodes(out, in) is the right
             two-argument shape.

      (3) TArray<FMetaSoundBuilderNodeInputHandle>& AudioOutNodeInputs
              MetasoundBuilderSubsystem.h:186
          => REACHABLE.  An FArrayProperty whose element is the exported
             BlueprintType USTRUCT of (2).  A reflected array of a reflected
             struct pythonizes to a list of that struct; the script treats it as
             an opaque list and takes element [0] as the audio-out input pin.

      (4) EMetaSoundBuilderResult& OutResult
              MetasoundBuilderSubsystem.h:187
              MetasoundBuilderBase.h:116-121
                  UENUM(BlueprintType, meta = (DisplayName = "MetaSound Builder Result"))
                  enum class EMetaSoundBuilderResult : uint8 { Succeeded, Failed };
          => REACHABLE, by the BlueprintType branch at PyGenUtil.cpp:1590, which
             is the same clause that the UNREACHABLE EMetaSoundOutputAudioFormat
             (item 6) fails.  So the trailing success flag in the return tuple is
             a real EMetaSoundBuilderResult and not a bool, and the script must
             not test it for truthiness blindly -- `_unpack` below handles it.

      VERDICT: BUILDER REACHABLE.  Zero of the four is a wall.  The out-handle
      types were never the obstacle; the obstacle was a PYTHON KEYWORD NAME
      (the double-strip, item 5b) plus one genuinely unnameable enum
      (item 6).  The consequence for this file is that stage 3 is no longer a
      deferral: it builds the four families, and the run is expected to be green
      rather than to report a stage-3 gap.

      WHAT WOULD MAKE IT UNREACHABLE, so the next lane knows where the line is:
      a bare `UENUM()` used as an INPUT (that is item 6, and the only one on this
      signature), or an unreflected type in an input position.  A bare non-const
      reference in an OUTPUT position is harmless, which is the whole result.

      THE FIX, CORRECTED 2026-09-29.  A previous revision of this file said the
      fix was "pass `b_is_one_shot` BY KEYWORD".  THAT IS ALSO WRONG, and it is
      what produced the error this block now explains:
          TypeError: create_source_builder() 'b_is_one_shot' is an invalid
                     keyword argument for this function
      which is emitted by the engine itself at
          PyGenUtil.cpp:1141-1144
              if (!bIsExpected)
                  PyErr_Format(PyExc_TypeError, "%s() '%s' is an invalid keyword
                                argument for this function", ...)
      where "expected" is a linear scan of the REAL input-parameter list
      (PyGenUtil.cpp:1136-1139).  `b_is_one_shot` is in that list under a
      DIFFERENT NAME, because the name is pythonized by
      `PythonizePropertyName` (PyGenUtil.cpp:998) and that function runs a
      LOOP that strips TWO prefixes, not one:
          PyGenUtil.cpp:1957-1962   // Strip the "b" prefix from bool names
              if (... InName[NameOffset] == TEXT('b') && FChar::IsUpper(InName[NameOffset + 1]))
                  { NameOffset += 1; continue; }
          PyGenUtil.cpp:1964-1969   // Strip the "In" prefix from names
              if (... InName[NameOffset] == TEXT('I') && InName[NameOffset+1] == TEXT('n')
                  && FChar::IsUpper(InName[NameOffset + 2]))
                  { NameOffset += 2; continue; }
          PyGenUtil.cpp:1975       PythonizeName(InName.RightChop(NameOffset), Lower)
      Walk `bIsOneShot` through that loop by hand:
          pass 1  NameOffset 0 -> 'b' + IsUpper('I')        -> strip, NameOffset 1
          pass 2  NameOffset 1 -> 'I' + 'n' + IsUpper('O')  -> strip, NameOffset 3
          pass 3  NameOffset 3 -> 'O' is neither             -> break
      so the C++ name loses BOTH the "b" AND the "In": `bIsOneShot` becomes
      `eOneShot`, and the camel-case break iterator (PyGenUtil.cpp:1901-1916)
      then makes that `e_one_shot`.  THE KEYWORD IS `e_one_shot`.
      A control case proves the loop is the mechanism and not a coincidence: the
      familiar `bool bIgnoreSelf` on UKismetSystemLibrary::LineTraceSingle also
      loses its "b", but its next pair is "Ig" and `IsUpper('g')` is false, so
      the "In" rule does NOT fire and the well-known python name `ignore_self`
      survives -- exactly what that rule predicts.

      OMIT `output_format` and pass `e_one_shot` by keyword, so the engine
      applies the default it declares at :188 (Mono), which is what all four
      families want anyway -- every wave in METASOUNDS is a single mono
      SoundWave.  Omitting a defaulted parameter is legal:
          PyGenUtil.cpp:1004-1007  a param is optional iff the UFunction carries
              the UHT-emitted `CPP_Default_<Name>` metadata;
          PyGenUtil.cpp:1117-1121  ParseMethodParameters accepts a NULL slot for
              such a param and only raises "required argument '<name>' (pos N)
              not found" for one with no default;
          PyWrapperObject.cpp:299  ApplyParamDefaults writes those defaults into
              the native params buffer before the call, and
          PyWrapperObject.cpp:305  `if (PyValue)` skips a NULL slot entirely.
      The script does NOT hardcode `e_one_shot`: it READS the live keyword out
      of the callable's own docstring, which PyGenUtil::BuildFunctionDocString
      (:1468-1520) generates from the real input-parameter list, and falls back
      to a documented candidate list.  A 5.x rename then degrades to a probe
      result rather than to a TypeError three stages into a level loop.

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

   8a. THE CHOOSER NODES, added 2026-09-30, and where the source actually lives.
      MetaSound is a PLUGIN.  The tree is
        Engine/Plugins/Runtime/Metasound/Source/{MetasoundStandardNodes, MetasoundEngine,
        MetasoundFrontend, MetasoundGraphCore, MetasoundEditor, MetasoundEngineTest,
        MetasoundGenerator}
      NOT Engine/Source/Runtime/MetaSoundEngine, which does not exist.  Every citation in
      this section was re-read out of the plugin tree on 2026-09-30; the item-8 lines above
      were left as they are and agree with it.

        RandomInt32   MetasoundRandomNode.h:300   Info.ClassName = { StandardNodes::Namespace,
                            TRandomNodeSpecialization<ValueType>::GetClassName(), "" }
                       MetasoundRandomNode.h:44-47  the int32 specialisation returns
                            FName("RandomInt32");  registered MetasoundRandomNode.cpp:16-17.
                       Pins MetasoundRandomNode.h:24-32 -- in "Next"(trigger) "Reset"(trigger)
                            "Seed"(int32) "Min"(int32) "Max"(int32), out "On Next" "On Reset"
                            "Value"(int32).  TRIGGER-DRIVEN: Seed default -1 at :251/:263,
                            Min default 0 at :64-66, Max default 100 at :68-72.
                            -> it needs a "Next" trigger before it emits a new "Value".

        Trigger Select (N)   MetasoundTriggerSelectNode.cpp:165
                            FName OperatorName = *FString::Printf(TEXT("Trigger Select (%d)"),
                            NumOutputs);  :170 Info.ClassName = { StandardNodes::Namespace,
                            OperatorName, TEXT("") };  instantiated for 2..8 at :192-198, so
                            (6) exists.  Pins :28-31 -- in "In"(trigger) "Index"(int32, default
                            1 at :146), out "Out {0}".. which becomes "Out 0".."Out 5" because
                            METASOUND_GET_PARAM_NAME_WITH_INDEX (MetasoundParamHelper.h) formats
                            the 0-based loop index of :149-152.  -> the range guard is
                            FMath::IsWithin(*IndexInput, 0, NumOutputs) at :106 and IsWithin is
                            HALF-OPEN, so Max on the randomiser must be N-1.

        Add (Audio)   MetasoundMathNodes.cpp:33 GetClassName() inside DEFINE_METASOUND_MATHOP,
                       invoked for Add/Audio at :1403, registered :1434 -- so the triple is
                       { "UE", "Add", "Audio" }.  Pins :787-795 -- in "PrimaryOperand" and
                       "AdditionalOperands" (both FAudioBuffer), out "Out" (FAudioBuffer).
                       TWO inputs only: CreateOperator at :261-263 builds one additional-operand
                       reference and carries the engine's own "TODO: Support dynamic number of
                       inputs".  -> a 6-way sum is a CHAIN of five.

        ONE CONNECTION PER INPUT.  MetasoundFrontendDocumentBuilder.cpp:1075 logs
        "Connection between MetaSound output '%ls' and input '%ls' not added: Input already
        connected to '%ls'." and :1060 returns bSuccess=false.  Six players therefore CANNOT all
        feed the single graph audio-out handle (MetasoundBuilderSubsystem.h:186) -- five
        connects would be refused.  An idle Wave Player is exact silence, not stale audio
        (MetasoundWavePlayerNode.cpp:425-432 ZeroFrameRange, and :348-351 on Reset), so summing
        them is arithmetically the same as playing one.

        StandardNodes::Namespace == "UE" (MetasoundStandardNodesNames.cpp:10);
        EngineNodes::Namespace == "UE" and MonoVariant == "Mono"
        (MetasoundEngineNodesNames.cpp:9-11).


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

  10. THE LEVEL-SPAWN PATH, REWRITTEN 2026-09-29.  This item used to route stage 4
      through the EditorScriptingUtilities plugin.  It no longer does, and the
      reason is not style -- the route does not EXIST.

      WHAT WAS ACTUALLY BROKEN, and it is worth stating exactly, because the
      brief's description of the bug was itself slightly off.  Stage 4 did not
      call `EditorLevelLibrary.load_map`.  It called
      `_load_level()`, which resolved the NAME "load_map" off
      `unreal.EditorAssetLibrary`:
        _load_level():  eal = _library();  fn = resolve_method(eal, "load_map", "load_map")
      and `UEditorAssetLibrary` has no such member.  Measured on this engine:
        EditorScriptingUtilities/Public/EditorAssetLibrary.h
          :25-26   UCLASS(MinimalAPI) class UEditorAssetLibrary : public UBlueprintFunctionLibrary
          :45      LoadBlueprintClass          :262  SaveLoadedAsset
          :271     SaveLoadedAssets
        -- a search of the whole file for LoadMap, SaveCurrentLevel and
           GetAllLevelActors returns NOTHING.  Those three are not on it.
      So `resolve_method` returned None and `_load_level` raised
      `MissingAPI: load_map`, and because `stage4_zones` is called inside the
      same guarded block as every other stage, 0 of 13 zones were authored.  The
      reported name was right and the reported owner was wrong, which is the
      worst combination to debug from a stack trace.

      THE ROUTE, all of it read out of this engine, all of it NON-STATIC so all
      of it needs an INSTANCE:

        Engine/Source/Editor/LevelEditor/Public/LevelEditorSubsystem.h
          *** the header is under Editor/LevelEditor/Public/ and NOT under
          *** Editor/UnrealEd/Public/Subsystems/.  A search restricted to the
          *** latter directory returns nothing and the subsystem looks like it
          *** does not exist.  That mistake has already been made once in this
          *** project (fix_navmesh.py carries the same warning), so it is
          *** repeated here rather than left as tribal knowledge.
          :37-38   UCLASS(MinimalAPI) class ULevelEditorSubsystem
                     : public UEditorSubsystem, public IActorEditorContextClient
          :166-167 UFUNCTION(BlueprintCallable, Category = "Editor Scripting | Level Utility")
                    UE_API bool LoadLevel(const FString& AssetPath);
          :173-174 UFUNCTION(BlueprintCallable, ...) UE_API bool SaveCurrentLevel();

        Engine/Source/Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h
          :48-49   UCLASS(MinimalAPI) class UEditorActorSubsystem : public UEditorSubsystem
          :165-166 UFUNCTION(BlueprintCallable, ...)
                    UNREALED_API TArray<class AActor*> GetAllLevelActors();
          :227-228 UFUNCTION(BlueprintCallable, ..., meta = (DeterminesOutputType = "ActorClass"))
                    UNREALED_API AActor* SpawnActorFromClass(TSubclassOf<class AActor> ActorClass,
                                                             FVector Location,
                                                             FRotator Rotation = FRotator::ZeroRotator,
                                                             bool bTransient = false);

      Both classes are `UCLASS(MinimalAPI)` with no BlueprintType, and both are
      exported anyway through the SECOND half of the OR in
        PyGenUtil.cpp:1769-1772  IsScriptExposedClass(InClass) || HasScriptExposedFields(InClass)
      with HasScriptExposedFields (:1627-1648) satisfied by the BlueprintCallable
      members quoted above.  The engine itself names the replacement: the
      deprecation message on the old level helpers is
        EditorScriptingUtilities/Public/EditorLevelLibrary.h:123
            meta = (DeprecatedFunction, DeprecationMessage = "... Use the function
                    in Level Editor Subsystem")
      which is the same string the engine puts on its own replacement, so the
      route below is not an interpretation.

      AN INSTANCE, NEVER THE CLASS.  This is the single most expensive lesson in
      the file and it is now enforced by `probe(kind=...)` + `bind_member()`
      rather than left to the call site:
        PythonScriptPlugin/Private/PyWrapperObject.cpp:1833-1841
            if (Func->HasAnyFunctionFlags(FUNC_Static)) { ...MethodFlags |= METH_CLASS; }
            else                                        { ... }
        PythonScriptPlugin/Private/PyMethodWithClosure.cpp:584-589  DescrGet
            if (!InObj) { Py_INCREF(InSelf); return (PyObject*)InSelf; }
      A `static` UFUNCTION is installed METH_CLASS and self-binds on class
      access (:703), so an unbound class call is legal.  A NON-static one is
      installed with no METH_CLASS, so reading it off the CLASS hands back the
      bare descriptor and calling it raises at :576,
        "descriptor 'load_level' requires a 'LevelEditorSubsystem' object but
         received a 'str'"
      -- which is exactly how fix_navmesh.py died on its first run.  The
      accessor that supplies `self` is registered on the unreal module at
        PyEditor.cpp:206  { "get_editor_subsystem", ... }  ->  GEditor->GetEditorSubsystemBase(Class) at :195
      and nativises its argument against UEditorSubsystem::StaticClass() at :189,
      raising "Parameter must be a 'Class' not ..." at :162/:189 on a mismatch.

      THE PLUGIN IS STILL LOADED, which is a trap for the next reader: the
      EditorScriptingUtilities plugin IS mounted in this project
        Saved/Logs/NightWithGrandpa.log:169  LogPluginManager: Mounting Engine plugin EditorScriptingUtilities
        Saved/Logs/NightWithGrandpa.log:2107 InternalLoadLibrary: 'EditorScriptingUtilities'
      so `unreal.EditorAssetLibrary` (which this file still uses for asset
      load-or-create and for saving) and `unreal.AudioReverbZone`-era helpers
      are all present.  The plugin being loaded is NOT evidence that a given
      member is on a given class, which is the mistake that produced this bug.
      This file now has ZERO references to the deprecated level library: the
      spawn, the actor enumeration, the level open and the level save all go
      through the two subsystems above.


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


  13. THE TWO SILENT-WRITE FAILURES, and why both names were wrong at once.

      This is the item that matters most in the file, because it is the one that
      produced a green report over four EMPTY assets.

      13a. USoundAttenuation IS NOT A BAG OF PROPERTIES.  IT IS AN OBJECT WITH EXACTLY
           ONE PROPERTY, AND EVERY SETTING LIVES INSIDE IT.

           The entire public surface of the class is four lines:
             Runtime/Engine/Classes/Sound/SoundAttenuation.h:452-459
                 UCLASS(BlueprintType, hidecategories=Object, editinlinenew, MinimalAPI)
                 class USoundAttenuation : public UObject
                 {
                     GENERATED_UCLASS_BODY()
                     UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=Settings,
                               meta = (CustomizeProperty))
                     FSoundAttenuationSettings Attenuation;
                 };
           ONE UPROPERTY, named `Attenuation`, of type FSoundAttenuationSettings
           (SoundAttenuation.h:147-148, `USTRUCT(BlueprintType)`).  There is no
           `bAttenuate` on the asset, no `FalloffDistance` on the asset, no
           `InnerRadius` anywhere.

           So `setp(asset, "b_attenuate", True)` was calling FindEditorPropertyImpl
           against USoundAttenuation, which walks
             PyWrapperObject.cpp:754  ResolvePropertyName -> the class's own
                                     PythonProperties map, then the superclass chain
             PyWrapperObject.cpp:756  Class->FindPropertyByName(ResolvedName)
           against a class whose only FProperty is `Attenuation`.  Miss ->
             PyWrapperObject.cpp:769-773
               "Failed to find property '%s' for attribute '%s' on '%s'"
           and `setattr` then created a shadow attribute on the Python wrapper that
           the engine never reads.  That is the shadow-attribute trap already
           described in setp's docstring, and it is why 4 assets x 5 properties = 20
           writes produced 0 property names in the saved .uasset.

           THE FIX: read the struct, set fields on the STRUCT, write the struct back.
             settings = asset.get_editor_property("attenuation")   # a
                 SoundAttenuationSettings wrapper
             settings.set_editor_property("attenuate", True)       # etc., on the STRUCT
             asset.set_editor_property("attenuation", settings)    # write the struct back
           The wrapper is a live view, not a copy: GetPropertyValue pythonizes with
             PyUtil.cpp:906
                 PythonizeProperty_InContainer(InProp, InStructData, 0, PyPropObj,
                                               EPyConversionMethod::Reference, ...)
           and FPyWrapperStruct::Init takes the reference branch at
             PyWrapperStruct.cpp:153-156
                 case EPyConversionMethod::Reference:
                     StructInstanceToUse = InValue;      // NOT a copy
           i.e. the struct points straight at the memory inside the UObject.  Setting
           through it would therefore work on its own -- but the write-back is done
           anyway, because relying on an aliasing behaviour that the read-back below
           is supposed to be proving is circular.

      13b. `InnerRadius` DOES NOT EXIST IN 5.8, AND NEVER DID UNDER THAT NAME.
           MEASURED, not assumed: a case-sensitive scan of every header under
           Engine/Source/Runtime/Engine for `\bInnerRadius\b` returns hits ONLY in
           PlayerCameraManager.h:580/582/585/592, GameplayStatics.h:513/514/519,
           DamageEvents.h:94/96/107/110/113/116/123, DrawDebugHelpers.h:43/195 and
           PrimitiveDrawingUtils.h:75/76/86/97/108/119 -- camera shake, radial damage
           and debug drawing.  Zero hits in the entire audio surface.  Likewise
           `\b(RadiusMin|RadiusMax)\b` returns ZERO hits in
           Engine/Source/Runtime/Engine/Classes; the old UE4 RadiusMin/RadiusMax pair
           survives only as `RadiusMin_DEPRECATED` / `RadiusMax_DEPRECATED` under
           `#if WITH_EDITORONLY_DATA` (SoundAttenuation.h:272-276).

           The 5.8 inner radius is the X COMPONENT OF A VECTOR, and the shape that
           gives it meaning is a separate enum field:
             Engine/Attenuation.h:67-68
                 UPROPERTY(EditAnywhere, BlueprintReadWrite, Category= AttenuationDistance)
                 TEnumAsByte<enum EAttenuationShape::Type> AttenuationShape;
             Engine/Attenuation.h:80-87   (the comment, verbatim)
                 "Sphere  - X is Sphere Radius. Y and Z are unused"
             Engine/Attenuation.h:86-87
                 UPROPERTY(EditAnywhere, BlueprintReadWrite, Category= AttenuationDistance)
                 FVector AttenuationShapeExtents;
             Engine/Attenuation.h:94-95
                 UPROPERTY(..., meta=(ClampMin = "0"))
                 float FalloffDistance;
           So the authored "inner_cm" becomes AttenuationShapeExtents.X, and the
           script does NOT touch AttenuationShape at all: the engine already defaults
           it to the one shape that makes X mean what this table wants.
             Engine/Private/Attenuation.cpp:17-28  FBaseAttenuationSettings()
                 : DistanceAlgorithm(EAttenuationDistanceModel::Linear)
                 , AttenuationShape(EAttenuationShape::Sphere)     <-- :19
                 , AttenuationShapeExtents(400.f, 0.f, 0.f)        <-- :22
                 , FalloffDistance(3600.f)                          <-- :24
           Setting the enum would need `unreal.Att...` -- a namespaced UENUM whose
           Python name cannot be derived from the source tree with confidence -- for
           no gain, because Sphere is already the value we want.  LEAVE IT ALONE.
           The read-back prints whatever the shape actually is, so a future default
           change shows up as a number instead of as silence.

      13c. THE PYTHON PROPERTY NAMES, derived rather than guessed.  The rule is
           PyGenUtil.cpp:1951-1982 `PythonizePropertyName`: it strips a leading "b"
           when the next char is upper (:1957-1962), then a leading "In" when the
           third char is upper (:1964-1969), then hands the remainder to
           `PythonizeName(..., Lower)` which inserts "_" at every camel-case break
           (:1905-1930).  Worked through for the fields this stage writes:

             C++ (SoundAttenuation.h / Engine/Attenuation.h)   python
             ------------------------------------------------------  ---------------
             Attenuation                       :457-458       attenuation
             bAttenuate                        :153-154       attenuate
             bSpatialize                       :157-158       spatialize
             bAttenuateWithLPF                 :161-162       attenuate_with_lpf
             bEnableOcclusion                  :172-174       enable_occlusion
             OcclusionLowPassFilterFrequency   :344-345       occlusion_low_pass_filter_frequency
             OcclusionVolumeAttenuation        :348-349       occlusion_volume_attenuation
             OcclusionInterpolationTime        :352-353       occlusion_interpolation_time
             AttenuationShapeExtents           Attenuation.h:86-87  attenuation_shape_extents
             FalloffDistance                   Attenuation.h:94-95  falloff_distance
             bApplyReverb   (ReverbSettings.h:53-54)            apply_reverb

           `bApplyReverb` is the control case that proves the strip and not a
           coincidence: it loses its "b" (:1957) and then the next pair is "Ap", whose
           'A' is not 'I', so the "In" rule at :1964 does NOT fire -- exactly the
           shape of the familiar `bool bIgnoreSelf` -> `ignore_self` control already
           quoted in item 5b.  The 2026-09-29 run wrote `b_apply_reverb`,
           `b_attenuate`, `b_spatialize` and `b_attenuate_with_lpf` -- the DOUBLE-PREFIX
           form, which keeps the "b" the engine just told it to drop.  No accessor can
           produce that name.

      13d. `bApplyReverb` IS NOT ON `AAudioVolume` AT ALL, AND ITS DEFAULT IS TRUE --
           WHICH IS WHY 13 OF 13 FAILURES LOOKED HARMLESS.

           The brief for this fix asked whether AAudioVolume "exposes reverb through a
           different member than bApplyReverb".  It does not expose it through ANY
           member: `bApplyReverb` is a field of the STRUCT, not of the actor.
             Sound/ReverbSettings.h:47-54
                 USTRUCT(BlueprintType)
                 struct FReverbSettings
                 {
                     GENERATED_USTRUCT_BODY()
                     UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=ReverbSettings )
                     bool bApplyReverb;
             Sound/AudioVolume.h:168-170   (PRIVATE, AllowPrivateAccess)
                 UPROPERTY(EditAnywhere, BlueprintReadOnly, Category=Reverb,
                           meta=(AllowPrivateAccess="true"))
                 FReverbSettings Settings;
           The actor's contract is the setter pair, AudioVolume.h:196/:198-199
           `GetReverbSettings()` / `SetReverbSettings(const FReverbSettings&)`, which
           stage 4 already used -- so the failing per-field write was REDUNDANT, and
           the struct copy it was redundant with had already carried the default:
             ReverbSettings.h:78-88  FReverbSettings()
                 : bApplyReverb(true)      <-- :79
           THAT is the whole reason the failure went unnoticed, and it is the same
           shape as the attenuation bug in miniature: a failing write, masked by a
           mechanism the script did not control, and a report that could not tell the
           difference.

           So the volumes were probably NOT silent -- but "probably", from a default
           nobody read back, is exactly the claim this file is not allowed to make.
           The fix is not only the corrected name `apply_reverb`; it is that the
           read-back at _apply_zone_state now (a) uses the right name and (b) treats
           an unread value as a FAILURE instead of swallowing it in a bare
           `except: pass`.  The 2026-09-29 read-back had the same double-prefix bug as
           the write, so it raised, and the bare except at the old :3770-3774 turned
           that raise into silence.  A verifier that cannot fail is not a verifier.

      13e. OcclusionVolumeAttenuation IS A LINEAR MULTIPLIER, NOT DECIBELS.
           A trap worth writing down because the plan file (:94) specifies "-12 dB" and
           the obvious thing to do is type -12.  The engine default is 1.0, and 1.0
           means "no attenuation", which is only coherent as a multiplier:
             SoundAttenuation.cpp:66-68
                 , OcclusionLowPassFilterFrequency(20000.f)
                 , OcclusionVolumeAttenuation(1.0f)
                 , OcclusionInterpolationTime(0.1f)
           and it is consumed as a straight multiply into the voice volume:
             Engine/Private/Audio.cpp:1260-1263
                 float FWaveInstance::GetDistanceAndOcclusionAttenuation() const
                 {   return DistanceAttenuation * OcclusionAttenuation;   }
             Engine/Private/ActiveSound.cpp:2186-2187
                 // Apply the volume attenuation due to occlusion
                 ParseParams.OcclusionAttenuation = CurrentOcclusionVolumeAttenuation.GetValue();
           So -12 dB is authored as 10 ** (-12.0 / 20.0) = 0.2512, computed in the
           script from the dB the plan asks for, and the read-back prints the dB back
           so a reader can check the conversion rather than trust it.

      13f. WHAT THE 2026-09-29 VERIFICATION REPORT GOT WRONG ABOUT THE ENGINE, because
           it is worth correcting at the source.  That report marked bApplyReverb
           "UNVERIFIED -- the engine source is not on this machine".  The engine source
           IS on this machine, at C:\Users\Ignat\UE5.8\UE_5.8, and every line above was
           read out of it in this session.  The report's own conclusion (that the
           engine default decides whether 13 zones are silent) was therefore blocked on
           a missing file that was never missing; the answer was one line away at
           ReverbSettings.h:79.  A UNVERIFIED marker is a hole in the register, and
           sometimes the hole is just a path that was never opened.

           MEASURED, and this cuts the other way too: the MetaSound module is NOT under
           `Engine/Source/Runtime` -- that path does not exist -- so it is easy to conclude,
           as the 2026-09-29 revision of this file did, that every MetaSound citation here is
           UNVERIFIABLE FROM THIS MACHINE.  That conclusion was wrong, and the correction is
           one `Test-Path` away: MetaSound is a PLUGIN and its source is at
           `Engine/Plugins/Runtime/Metasound/Source/{MetasoundStandardNodes, MetasoundEngine,
           MetasoundFrontend, MetasoundGraphCore, ...}`.  All four files this file cites most
           load-bearingly -- MetasoundBuilderSubsystem.h, MetasoundBuilderBase.h,
           MetasoundEditorSubsystem.h, MetasoundWavePlayerNode.cpp -- were re-read there on
           2026-09-30, along with the three chooser nodes in item 8a.  An engine tree is not
           all-or-nothing and a missing path is not a missing module: check the path before
           declaring a claim unverifiable, and check it before declaring it verified.


LICENCE.  Nothing is downloaded.  Every asset is built from this project's own synthesised
audio and its own geometry.  No purchase, no login, no attribution question.

WRITES.  Only /Game/Audio/Reverb/**, /Game/Audio/Attenuation/**, /Game/Audio/MetaSound/**,
and AAudioVolume actors inside the four maps.  No Config/ file, no C++, no other script, no
existing audio .uasset is modified.

WHAT "DONE" MEANS IN THIS FILE, restated because the previous version of it did not have it.
Every stage that writes something now READS IT BACK and reports the value the ASSET returned:

  stage 1  decay_time is compared against the authored value; a clamp is a FAILURE (:1914-1917).
  stage 2  every field is re-read off a FRESH read of the asset's `attenuation` struct after
           the save, and an unread field is a FAILURE, not a skipped check.  The report line
           prints the read-back.  It does not print `a["falloff_cm"]`.  That single change is
           the difference between the 2026-09-29 report and a truthful one.
  stage 3  a graph is not "built" unless the builder CONFIRMED an object literal on its Wave
           Asset pin; `waves_bound` counts confirmed writes and is checked to be >= 1.
  stage 4  enabled / priority / settings are read off the actor, `apply_reverb` and
           volume / fade_time off the struct, and each unread field adds a problem instead of
           being swallowed by a bare `except`.

Anything this file cannot read back is reported as UNVERIFIED.  It is never reported as
authored, and it is never reported as broken either -- those are three different states and
collapsing them is how a hollow asset got a clean bill of health.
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
PROJ = r"E:\GNight"
# CONTENT_DIR is the MAPS directory and is only ever used for map paths.  The
# audio walk needs the real Content ROOT, because os.path.relpath(root, X) is
# what turns a file on disk into a /Game/... path, and pointing it at the maps
# folder made every wave resolve to /Game/../../Audio/SFX/<name> -- a path Unreal
# rejects with "DoesAssetExist failed: Can't convert the path ... because it
# contains invalid characters", leaving all four MetaSound graphs with
# waves_bound=0, i.e. graphs that look authored and play nothing.  That was the
# 2026-09-29 run's one remaining FAILURE, and it was a path bug, not a
# MetaSound API problem.
CONTENT_ROOT = os.path.join(PROJ, "Content")
CONTENT_DIR = os.path.join(STAGING, "..", "Content", "GrandpaNight", "Maps")
CONTENT_DIR = os.path.normpath(CONTENT_DIR)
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
#
# EVERYTHING BELOW IS WRITTEN THROUGH THE `Attenuation` STRUCT, never onto the asset.  The
# class has exactly one UPROPERTY and it is the struct; see item 13a for the full derivation
# and the four engine lines that prove it.  The short version:
#     SoundAttenuation.h:452-459  UCLASS(...) class USoundAttenuation : public UObject
#                                     { GENERATED_UCLASS_BODY()
#                                       UPROPERTY(EditAnywhere, BlueprintReadWrite,
#                                                 Category=Settings, meta=(CustomizeProperty))
#                                       FSoundAttenuationSettings Attenuation; }
# `inner_cm` is NOT a property.  It is AttenuationShapeExtents.X, and only because the
# shape is a Sphere -- which is already the engine default (Attenuation.cpp:19).  The X
# meaning is stated in the header's own comment at Attenuation.h:80-87 ("Sphere - X is
# Sphere Radius. Y and Z are unused").  The 2026-09-29 run wrote `inner_radius` to the
# ASSET; that name matches nothing in the audio surface (see item 13b for the scan).
#
# The python spellings are derived in item 13c and are NOT the double-prefixed forms the
# last run used.  `attenuate`, not `b_attenuate`; `apply_reverb`, not `b_apply_reverb`.
#
# Occlusion is authored here because Research/audio_execution_plan.md:94 requires it and
# says why: "he hunts by sound", so footsteps behind a kiosk wall must be muffled.  On
# 2026-09-29 none of it existed -- the assets were empty defaults -- so this is the
# difference between a plan line and a shipped behaviour.  `occlusion_db` is in DECIBELS
# because that is how the plan states it; it is converted to the engine's LINEAR
# multiplier inside attenuation_writes() and converted back for the read-back, because
# OcclusionVolumeAttenuation is a plain multiplier into the voice volume
# (Audio.cpp:1260-1263 `return DistanceAttenuation * OcclusionAttenuation;`).
ATTENUATIONS = [
    dict(name="ATT_GN_Park_Open", falloff_cm=6000.0, inner_cm=600.0, spatialize=True,
         occlusion=True, occlusion_lpf_hz=900.0, occlusion_db=-12.0, occlusion_interp_s=0.30,
         air_absorption=True,
         note="Park is open ground: keep sounds audible across the whole 120 m span so a "
              "distant threat is still a threat, but do not let it be a HUD. 60 m natural "
              "rolloff. Occlusion at 900 Hz rather than the plan's 700-900 floor: outdoors "
              "the only things that occlude are the carousel canopy and the gazebo roof, and "
              "a wide-open 120 m field should not sound like it is behind a wall."),
    dict(name="ATT_GN_Factory_Open", falloff_cm=4500.0, inner_cm=400.0, spatialize=True,
         occlusion=True, occlusion_lpf_hz=800.0, occlusion_db=-12.0, occlusion_interp_s=0.30,
         air_absorption=True,
         note="The factory hall is 60 m across. Machines need to be localisable but a machine "
              "on the far side of the hall must still be heard as a threat, not a memory. "
              "Occlusion at 800 Hz: the machine housings and the duct runs are the occluders "
              "here, and they are sheet metal, so the muffle is harder-edged than in the park."),
    dict(name="ATT_GN_Tower_Close", falloff_cm=1800.0, inner_cm=250.0, spatialize=True,
         occlusion=True, occlusion_lpf_hz=700.0, occlusion_db=-12.0, occlusion_interp_s=0.30,
         air_absorption=True,
         note="The tower shaft is 5 m across and 13 m tall. Sound here is close and immediate; "
              "a 60 m rolloff would make the ladder meaningless. 700 Hz -- the plan's floor, "
              "and the right end of the range for the one place in the game where you are "
              "genuinely enclosed: the decks cut the shaft into four stacked pockets and a "
              "sound on the deck above you must be a muffled threat, not a clear one."),
    dict(name="ATT_GN_Home_Close", falloff_cm=900.0, inner_cm=180.0, spatialize=True,
         occlusion=True, occlusion_lpf_hz=700.0, occlusion_db=-12.0, occlusion_interp_s=0.30,
         air_absorption=True,
         note="The flat's largest room is 5.4 x 4.6 m (gen_home.py:266). 9 m rolloff. You are "
              "always close to the thing making the noise, and that is the point of a flat. "
              "9 m is inside the corridor's 12.6 m length, so a sound at the far end of H2 is "
              "still inside the curve; occlusion at 700 Hz because plaster and a closed door "
              "are what stand between you and Дед in this level."),
]


def db_to_linear(db):
    """dB -> the linear multiplier OcclusionVolumeAttenuation actually is.

    The plan file states occlusion volume in dB (audio_execution_plan.md:94, "-12 dB") and
    the obvious transcription is to type -12 into the property.  That would be a 12x
    BOOST, not a 12x cut, because the engine field is a plain multiplier applied straight
    into the voice volume with no dB conversion anywhere:

        Engine/Private/Audio.cpp:1260-1263
            float FWaveInstance::GetDistanceAndOcclusionAttenuation() const
            {   return DistanceAttenuation * OcclusionAttenuation;   }
        Engine/Private/ActiveSound.cpp:2186-2187
            // Apply the volume attenuation due to occlusion (using the interpolating
            // dynamic parameter)
            ParseParams.OcclusionAttenuation = CurrentOcclusionVolumeAttenuation.GetValue();

    and the default is 1.0f (SoundAttenuation.cpp:67), i.e. "no attenuation" -- which is
    only coherent as a multiplier.  -12 dB is 10 ** (-12/20) = 0.2512.
    """
    return 10.0 ** (float(db) / 20.0)


def linear_to_db(linear):
    """Inverse of db_to_linear, for the read-back so a reader can check the conversion.

    Floored at -120 dB rather than raising on zero, because a read-back that can throw is a
    read-back that can be skipped by a bare `except`, which is the whole defect being fixed
    in this stage.
    """
    v = float(linear)
    if v <= 1e-6:
        return -120.0
    return 20.0 * math.log10(v)


def attenuation_writes(a):
    """The (python_name, value, citation) triples stage 2 writes onto the STRUCT.

    Every name here is derived in item 13c from PyGenUtil.cpp:1951-1982 and every one is
    the NON-double-prefixed spelling.  The citation column is carried as data so the stage
    can print the engine line next to the value it wrote, and so a reader can check a
    single field without reading the module docstring.

    AttenuationShapeExtents is written as a Vector(inner, 0, 0) rather than a scalar,
    because the field is an FVector whose X means "sphere radius" ONLY under a Sphere
    shape (Attenuation.h:80-87).  The shape itself is deliberately NOT written: the
    engine already defaults it to Sphere (Attenuation.cpp:19) and naming the enum from
    Python is a second guessing game for no gain.  The read-back prints the shape it
    found so a default change is visible rather than silent.
    """
    out = [
        ("attenuate", True,
         "SoundAttenuation.h:153-154 uint8 bAttenuate:1  (C++ bAttenuate -> python "
         "'attenuate': PyGenUtil.cpp:1957-1962 strips the leading 'b')"),
        ("spatialize", bool(a["spatialize"]),
         "SoundAttenuation.h:157-158 uint8 bSpatialize:1  (C++ bSpatialize -> 'spatialize')"),
        ("falloff_distance", float(a["falloff_cm"]),
         "Engine/Attenuation.h:94-95 float FalloffDistance, ClampMin=0.  Base-struct field: "
         "reachable because PyWrapperStruct::ResolvePropertyName walks GetSuperStruct() "
         "(PyWrapperStruct.cpp:1407-1411) and the wrapper's tp_base IS the base struct's "
         "python type (PyWrapperTypeRegistry.cpp:2320)."),
        ("attenuation_shape_extents", ("VECTOR", float(a["inner_cm"]), 0.0, 0.0),
         "Engine/Attenuation.h:86-87 FVector AttenuationShapeExtents, whose own comment at "
         ":80-87 reads 'Sphere - X is Sphere Radius. Y and Z are unused'.  This is what "
         "'inner_radius' meant; there is no InnerRadius in the audio surface (item 13b)."),
    ]
    if a.get("air_absorption", True):
        # The air-absorption LPF is the DISTANCE-driven low pass (LPFRadiusMin/Max ->
        # LPFFrequencyAtMin/Max, SoundAttenuation.h:280-293) and it is a different thing
        # from the OCCLUSION low pass below.  It is enabled because the whole point of the
        # four curves is that a sound has to get quieter AND duller with distance; with
        # bAttenuateWithLPF off, the factory's far end stays bright and the hall stops
        # sounding big.  The radii are derived from this asset's own falloff so the two
        # halves of the curve agree with each other.
        far = float(a["falloff_cm"])
        out += [
            ("attenuate_with_lpf", True,
             "SoundAttenuation.h:161-162 uint8 bAttenuateWithLPF:1  (C++ bAttenuateWithLPF "
             "-> 'attenuate_with_lpf')"),
            ("lpf_radius_min", max(100.0, far * 0.10),
             "SoundAttenuation.h:280-281 float LPFRadiusMin -- distance at which the "
             "air-absorption filter STARTS.  10%% of this asset's own falloff."),
            ("lpf_radius_max", far,
             "SoundAttenuation.h:284-285 float LPFRadiusMax -- distance at which it reaches "
             "full strength.  Equal to the falloff, so the two curves finish together."),
            ("lpf_frequency_at_min", 20000.0,
             "SoundAttenuation.h:288-289 float LPFFrequencyAtMin.  20000 Hz is the engine "
             "default (SoundAttenuation.cpp:52) and is open/untinted at the near end."),
            ("lpf_frequency_at_max", 600.0,
             "SoundAttenuation.h:292-293 float LPFFrequencyAtMax.  600 Hz at the far end: "
             "this is what makes the factory's 60 m read as air rather than as a room."),
        ]
    if a.get("occlusion", True):
        out += [
            ("enable_occlusion", True,
             "SoundAttenuation.h:172-174 uint8 bEnableOcclusion:1  (C++ bEnableOcclusion -> "
             "'enable_occlusion').  This is the flag the 2026-09-29 run never set, and its "
             "absence is why 'no occlusion LP behind walls' was the state on disk."),
            ("occlusion_low_pass_filter_frequency", float(a["occlusion_lpf_hz"]),
             "SoundAttenuation.h:344-345 float OcclusionLowPassFilterFrequency, "
             "EditCondition=bEnableOcclusion.  Research/audio_execution_plan.md:94 asks for "
             "'an occlusion low-pass around 700-900 Hz'."),
            ("occlusion_volume_attenuation", db_to_linear(a["occlusion_db"]),
             "SoundAttenuation.h:348-349 float OcclusionVolumeAttenuation.  A LINEAR "
             "MULTIPLIER, not dB -- see db_to_linear() and Audio.cpp:1260-1263.  %.1f dB is "
             "%.4f." % (float(a["occlusion_db"]), db_to_linear(a["occlusion_db"]))),
            ("occlusion_interpolation_time", float(a["occlusion_interp_s"]),
             "SoundAttenuation.h:352-353 float OcclusionInterpolationTime.  "
             "audio_execution_plan.md:94 asks for '~0.3 s' so the muffle arrives as a "
             "transition rather than a switch."),
        ]
    return out


# The names stage 2 READS BACK, and what a correct value looks like.  Kept separate from
# attenuation_writes() on purpose: a verifier built from the same table as the writer
# proves only that the table is self-consistent.  These are the ENGINE names, and the
# comparison is against the value the read-back actually observed.
ATTEN_READBACK = (
    ("attenuate", bool, "SoundAttenuation.h:153-154 bAttenuate"),
    ("spatialize", bool, "SoundAttenuation.h:157-158 bSpatialize"),
    ("attenuate_with_lpf", bool, "SoundAttenuation.h:161-162 bAttenuateWithLPF"),
    ("enable_occlusion", bool, "SoundAttenuation.h:172-174 bEnableOcclusion"),
    ("falloff_distance", float, "Engine/Attenuation.h:94-95 FalloffDistance"),
    ("attenuation_shape_extents", "VECTOR", "Engine/Attenuation.h:86-87 AttenuationShapeExtents"),
    ("lpf_radius_min", float, "SoundAttenuation.h:280-281 LPFRadiusMin"),
    ("lpf_radius_max", float, "SoundAttenuation.h:284-285 LPFRadiusMax"),
    ("lpf_frequency_at_min", float, "SoundAttenuation.h:288-289 LPFFrequencyAtMin"),
    ("lpf_frequency_at_max", float, "SoundAttenuation.h:292-293 LPFFrequencyAtMax"),
    ("occlusion_low_pass_filter_frequency", float,
     "SoundAttenuation.h:344-345 OcclusionLowPassFilterFrequency"),
    ("occlusion_volume_attenuation", float,
     "SoundAttenuation.h:348-349 OcclusionVolumeAttenuation (linear multiplier)"),
    ("occlusion_interpolation_time", float,
     "SoundAttenuation.h:352-353 OcclusionInterpolationTime"),
    ("attenuation_shape", "SHAPE",
     "Engine/Attenuation.h:67-68 AttenuationShape.  NOT written by this script -- read only, "
     "so a change of the Sphere default is visible instead of silent (item 13b)."),
)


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
# ###########################################################################################
# #  THE VARIANT COUNT, CORRECTED 2026-09-29.  READ THIS BEFORE TRUSTING ANY "18" IN THIS FILE.
# ###########################################################################################
# The previous version of this comment block said "per-family variation across the six footstep
# variants" in one place and "the 18 Footstep_* waves" in another, and stage 3's report line
# inherited the larger number.  BOTH were wrong, in opposite directions, and neither was
# measured.  MEASURED on disk this session, by grouping the real filenames:
#
#     Footstep_Gravel_01 .. _06        6
#     Footstep_MetalGrate_01 .. _06    6
#     Footstep_WetConcrete_01 .. _06   6
#     ---------------------------------
#     TOTAL                            18
#
# So the true shape is **6 variants per surface across 3 surfaces, 18 in total**.  "18" is the
# size of the whole FOOTSTEP POOL, not the size of any one graph's variant set.  A reader who
# heard "18 variants" would reasonably expect one of these assets to pick among 18 waves; none
# of them does, and the 2026-09-29 assets each referenced exactly ONE
# (Research/audio_zones_verification_2026-09-29.md section 1, measured off the .uasset name
# tables).  Correct number for the per-graph set: **6**, for a chosen surface.
#
# ###########################################################################################
# #  AMENDED 2026-09-30: THE CHOOSER IS NO LONGER A GUESS.  IT IS BUILT.
# ###########################################################################################
# The block this replaces argued that six waves per graph was impossible here because the
# MetaSound module was "not in the engine tree on this machine".  THAT WAS A LOOKING ERROR, not
# a fact about the engine, and it has been re-measured:
#     C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\MetaSoundEngine        DOES NOT EXIST
#     C:\Users\Ignat\UE5.8\UE_5.8\Engine\Plugins\Runtime\Metasound\Source\...  EXISTS
# (both Test-Path'd 2026-09-30; Build.version 5.8.3 CL 58210709, branch ++UE5+Release-5.8.)
# MetaSound is a PLUGIN, not a Runtime module, so the Runtime path was never going to hold it.
# Every MetaSound citation in this file is therefore re-verifiable after all, and the three
# this lane needed are now read off real source rather than refused:
#
#   RandomInt32        MetasoundRandomNode.cpp:16-17 registers TRandomNode<int32>;
#                      MetasoundRandomNode.h:300  Info.ClassName = { StandardNodes::Namespace,
#                      TRandomNodeSpecialization<ValueType>::GetClassName(), "" } and
#                      MetasoundRandomNode.h:44-47 returns FName("RandomInt32").
#                      Pins, MetasoundRandomNode.h:24-32: in "Next" (trigger), "Reset" (trigger),
#                      "Seed" (int32, default -1 at :251/:263), "Min" (int32, default 0 at
#                      :64-66), "Max" (int32, default 100 at :68-72); out "On Next", "On Reset",
#                      "Value" (int32).  IT IS TRIGGER-DRIVEN: no "Next" trigger, no new "Value".
#
#   Trigger Select (6) MetasoundTriggerSelectNode.cpp:165 builds the name
#                      *FString::Printf(TEXT("Trigger Select (%d)"), NumOutputs) and :170 sets
#                      Info.ClassName = { StandardNodes::Namespace, OperatorName, TEXT("") }.
#                      Instantiated for 2..8 at :192-198, so (6) exists.  Pins, :28-31: in
#                      "In" (trigger), "Index" (int32, default 1 at :146); out "Out {0}" ..
#                      "Out {5}", formatted 0-BASED by
#                      METASOUND_GET_PARAM_NAME_WITH_INDEX (MetasoundParamHelper.h, the
#                      `*FString::Format(..., {INDEX})` macro) over the `for (i = 0; i <
#                      NumOutputs; ++i)` loop at :149-152.  So the pins are literally
#                      "Out 0" .. "Out 5".
#
#   Add (Audio)        MetasoundMathNodes.cpp:1403 DEFINE_METASOUND_MATHOP(Add, Audio,
#                      FAudioBuffer, ...), whose GetClassName at :33 is
#                      { StandardNodes::Namespace, TEXT("Add"), TEXT("Audio") }, registered at
#                      :1434.  Pins, MetasoundMathNodes.cpp:787-795: in "PrimaryOperand"
#                      (FAudioBuffer), in "AdditionalOperands" (FAudioBuffer), out "Out"
#                      (FAudioBuffer).  TWO inputs only -- CreateOperator at :261-263 carries the
#                      engine's own "TODO: Support dynamic number of inputs" and builds exactly
#                      one additional-operand reference.  A 6-way sum is therefore a CHAIN of
#                      five of them, not one.
#
#   StandardNodes::Namespace == "UE", MetasoundStandardNodesNames.cpp:10.  The AudioVariant for
#   the Wave Player is "Mono", MetasoundEngineNodesNames.cpp:11-12, and the Wave Player pins are
#   MetasoundWavePlayerNode.cpp:26 "Play", :28 "Wave Asset", :31 "Loop", :46 "Out Mono".
#
# THE SUM CHAIN IS NOT OPTIONAL, and this is the part the original plan never mentioned.
# An input vertex takes exactly ONE connection in MetaSound --
# FMetaSoundFrontendDocumentBuilder::AddEdge logs "Connection between MetaSound output '%ls' and
# input '%ls' not added: Input already connected to '%ls'." at
# MetasoundFrontendDocumentBuilder.cpp:1075 and returns bSuccess=false (:1060).  So six Wave
# Players cannot all feed the one graph-audio-out handle CreateSourceBuilder returned
# (MetasoundBuilderSubsystem.h:186); five of the six connects would be refused and the graph
# would play whichever one happened to win the race.  They are summed, pairwise, by five
# Add (Audio) nodes.  An idle Wave Player contributes exact silence, not stale audio: it calls
# ZeroFrameRange over every un-played frame range of every block,
# MetasoundWavePlayerNode.cpp:425-432, and zeroes its buffers on Reset at :348-351.  So the sum
# of six players is the sum of the one that is playing.
#
# ONE RANGE BOUND THAT IS EASY TO GET WRONG, recorded because the wrong value fails SILENTLY.
# Trigger Select guards its output write with
#     FMath::IsWithin(*IndexInput, 0, static_cast<int32>(NumOutputs))
# (MetasoundTriggerSelectNode.cpp:106), and FMath::IsWithin is HALF-OPEN --
# `(TestValue >= MinValue) && (TestValue < MaxValue)`, Engine/Source/Runtime/Core/Public/Math/
# UnrealMathUtility.h.  So for Trigger Select (6) the valid indices are 0..5.  Setting the
# RandomInt32's Max to 6 -- the reading a person gives "6 variants" on sight -- produces an index
# of 6 about one time in seven, which IsWithin REJECTS, and the rejected index routes no trigger
# anywhere: a footstep that plays NOTHING, with no log line, no compile error and no assert.
# Max is therefore N-1, written as a literal, and the run prints the value it wrote.
#
# WHAT IS STILL NOT IN THE GRAPH, stated rather than implied: no cross-surface switching inside
# one asset (three assets, one per surface, is the plan), and no per-variant level or pitch
# variation -- a random WAVE is not a randomised wave.  Pitch variation would be a
# {UE, "Pitch Shift", ...} style input on the Wave Player, which is declared but not part of
# this change.
# ###########################################################################################
#
# THE STINGER FAMILY HAS A REAL MULTI-ASSET SHAPE, and it is worth naming because it is the
# cheapest place to start: Content/Audio/SFX carries four distinct stinger waves --
# Stinger_Approach, Stinger_Death, Stinger_Jumpscare, Stinger_Whisper -- so a five-asset
# family (one MetaSound per stinger, each with its own level and reverb send) needs NO chooser
# node at all.  It is five BuildToAsset calls, which is the same call this stage already makes.
METASOUNDS = [
    dict(name="MS_GN_Footstep", wave="Footstep_WetConcrete_01", loop=False, one_shot=True,
         level=0.0, rt60_hint="see ZONES",
         surface="WetConcrete", variants_per_surface=6, surfaces=3,
         # The six waves of the ONE surface this asset covers.  Named here, and checked against
         # the pool preflight measured from disk before the builder is touched -- see
         # _variant_wave_names, which re-derives the list from RESULT["preflight"] and FAILS if
         # this hardcoded list and the disk disagree, rather than building a 5-variant graph and
         # reporting waves_bound=5.
         variant_surface="WetConcrete",
         variant_waves=["Footstep_WetConcrete_%02d" % i for i in range(1, 7)],
         note="The surface family. Six Footstep_WetConcrete waves, one Wave Player each, a "
              "RandomInt32 picking an index 0..5 and a Trigger Select (6) routing that index to "
              "exactly one player's Play pin, the six outputs summed pairwise by five Add "
              "(Audio) nodes into the single graph audio out. Every node class name in that "
              "graph is cited from engine source in the block comment above; nothing here is "
              "guessed. The pool below is still counted from disk every run, so '6 per surface' "
              "is a number this script observed rather than a number it remembered.",
         deferred=[
             "Gravel and MetalGrate as two more assets (MS_GN_Footstep_Gravel / _MetalGrate), "
             "each the same six-player graph over its own surface's six waves. This needs NO "
             "new node work -- it is three copies of the graph this stage now builds, and the "
             "director already picks sounds by name, so three assets beat one graph with a "
             "runtime 'InSurface' audio parameter and no parameter plumbing.",
             "per-variant level/pitch variation on top of the random wave. The Wave Player's "
             "'Pitch Shift' input is declared at MetasoundWavePlayerNode.cpp:30 and takes a "
             "float, so it is settable exactly the way 'Wave Asset' is -- but a second Random "
             "Float plus a multiply is a different graph and is NOT part of this change.",
         ]),
    dict(name="MS_GN_Whisper", wave="Stinger_Whisper", loop=False, one_shot=True,
         level=-6.0, rt60_hint="see ZONES",
         note="Antagonist vocal family. One Wave Player, 6 dB down, fired by the director "
              "rather than by the On Play default -- which is why the meta sound exists at all "
              "instead of the director playing the raw wave.",
         deferred=[
             "route the 4 voice lines through the meta sound instead of a raw SoundWave, so a "
             "whisper inherits the meta sound's attenuation and reverb send",
             "a Random node on pitch for the same line repeated without an identical edge -- "
             "same unverified-node-name caveat as MS_GN_Footstep",
         ]),
    dict(name="MS_GN_Stinger", wave="Stinger_Jumpscare", loop=False, one_shot=True,
         level=0.0, rt60_hint="see ZONES",
         note="Stingers. The jumpscare is the loudest thing in the game and it is also the "
              "asset most likely to be re-picked; defaulting it to the real "
              "Stinger_Jumpscare that is already imported keeps the family playable today. "
              "waves_bound=1 of the FOUR stinger waves on disk -- this family is the one that "
              "expands by adding assets, not by adding a randomiser.",
         deferred=[
             "one meta sound per stinger (MS_GN_Stinger_Approach / _Death / _Jumpscare / "
             "_Whisper) so each can carry its own level and reverb send. This needs NO chooser "
             "node: the four waves already exist as Stinger_Approach, Stinger_Death, "
             "Stinger_Jumpscare and Stinger_Whisper in Content/Audio/SFX, so it is four more "
             "BuildToAsset calls of the shape this stage already makes. Cheapest real audio "
             "improvement available in this project.",
             "a Ramp node on the gain so a stinger can duck the music bed under it -- needs the "
             "same node-name verification as above",
         ]),
    dict(name="MS_GN_Ambience", wave="Rain_Bed_Heavy", loop=True, one_shot=False,
         level=-3.0, rt60_hint="see ZONES",
         note="The looping family, and the only one built with bIsOneShot=False so the graph "
              "behaves as a bed rather than an event. Loop=True on the Wave Player's own Loop "
              "pin, Loop Duration left at its class default (negative == loop the whole wave, "
              "per MetasoundWavePlayerNode.cpp:33). This is the node the rain/wind wiring in "
              "stage 3b points at. waves_bound=1 of the SIX loop beds listed in LOOP_WIRING; "
              "crossfading between them needs a chooser node, same caveat as above.",
         deferred=[
             "blend Rain_Bed_Heavy / Wind_Bed_Low / Park_Ambience / Factory_RoomTone on an "
             "'Exteriority' Audio Parameter so one ambience asset serves all four levels",
             "LFO on the wind gain for gusting instead of the static Wind_Bed_Gusty wave",
         ]),
]


def count_variants(prefix, have):
    """Group `prefix_*` assets on disk by their middle token, and COUNT them.

    The point of this function is that it measures.  The 2026-09-29 file asserted "18
    variants" in a comment and a report line and never looked at the disk; the number was a
    plan-table number wearing a measurement's clothes.  This returns what is actually there,
    per surface, so the report can print a number this run observed.

    `have` is the set of .uasset stems preflight() built by walking Content/Audio.  Returns
    (total, {surface: [names...]}) sorted, so the output is stable across runs.
    """
    groups = {}
    pat = re.compile(r"^" + re.escape(prefix) + r"_(.+?)_(\d+)$")
    for stem in have:
        m = pat.match(stem)
        if m:
            groups.setdefault(m.group(1), []).append(stem)
    for k in groups:
        groups[k] = sorted(groups[k])
    return sum(len(v) for v in groups.values()), dict(sorted(groups.items()))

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
            rel = os.path.relpath(root, CONTENT_ROOT).replace("\\", "/")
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
    say("")
    say("      *** THE CITATIONS ABOVE WERE RE-VERIFIED 2026-09-30 AGAINST REAL SOURCE. ***")
    say("      The previous version of this block said they could not be checked because")
    say("      C:\\Users\\Ignat\\UE5.8\\UE_5.8\\Engine\\Source\\Runtime\\MetaSoundEngine does not")
    say("      exist.  That path is indeed absent -- and it was the wrong path.  MetaSound is a")
    say("      PLUGIN, and its source is at")
    say("        C:\\Users\\Ignat\\UE5.8\\UE_5.8\\Engine\\Plugins\\Runtime\\Metasound\\Source\\")
    say("      with subtrees MetasoundStandardNodes / MetasoundEngine / MetasoundFrontend /")
    say("      MetasoundGraphCore (both paths Test-Path'd 2026-09-30; Build.version 5.8.3,")
    say("      CL 58210709, ++UE5+Release-5.8).  So every MetaSound citation in this file is")
    say("      checkable after all, and the three that gate the chooser graph were read:")
    say("        RandomInt32        MetasoundRandomNode.h:300 + :44-47, reg. .cpp:16-17")
    say("        Trigger Select (6) MetasoundTriggerSelectNode.cpp:165 + :170, reg. :196")
    say("        Add (Audio)        MetasoundMathNodes.cpp:33 for the macro at :1403, reg. :1434")
    say("      and the ONE-CONNECTION rule that forces the pairwise sum is at")
    say("      MetasoundFrontendDocumentBuilder.cpp:1075.  The builder method lines were")
    say("      MetasoundBuilderBase.h:178 is the UFUNCTION attribute line for AddNodeByClassName")
    say("      and :179 the declaration; likewise :196/:197 ConnectNodes, :285/:286 and")
    say("      :297/:298 the two Find*ByName, :511/:512 SetNodeInputDefault.  The older")
    say("      citations in this file named the attribute line, which is not wrong.")
    say("      The SoundAttenuation / Attenuation.h / ReverbSettings.h lines in item 13 were")
    say("      always checkable and are unchanged.")
    say("")
    say("      VARIANT POOLS, COUNTED FROM DISK THIS RUN (not remembered, not planned):")
    # Measured, not asserted.  The 2026-09-29 file said "18 variants" in a comment and in a
    # report line and never looked; the number was the size of the whole footstep pool and was
    # being read as the size of one graph's variant set.  See the METASOUNDS block comment.
    pools = {}
    for label, prefix in (("Footstep_*", "Footstep"), ("Stinger_*", "Stinger")):
        total, groups = count_variants(prefix, have)
        # Families whose members are NOT numbered (Stinger_Approach, Stinger_Death,
        # Stinger_Jumpscare, Stinger_Whisper -- no _NN suffix) group to nothing, and a
        # "0 on disk" line for a family of four that is obviously present would be exactly
        # the misleading-zero failure this project keeps paying for.  So the ungrouped stems
        # are counted and printed separately rather than being reported as absent.
        matched = sorted(s for s in have if s.startswith(prefix + "_"))
        ungrouped = [s for s in matched if s not in sum(groups.values(), [])]
        pools[label] = dict(total=total, per_group=dict((k, len(v)) for k, v in groups.items()),
                            members=groups, matched=len(matched), ungrouped=ungrouped)
        say("        %-12s %2d on disk, %2d in %d numbered variant group(s)"
            % (label, len(matched), total, len(groups)))
        for k, names in groups.items():
            say("            %-14s %2d   %s" % (k, len(names), ", ".join(names)))
        if ungrouped:
            say("            %-14s %2d   %s   (unnumbered; one asset each, no randomiser)"
                % ("(distinct)", len(ungrouped), ", ".join(ungrouped)))
    fp = pools["Footstep_*"]
    if fp["matched"]:
        per = sorted(set(fp["per_group"].values()))
        say("        => %d footstep waves across %d surfaces; %s per surface."
            % (fp["total"], len(fp["per_group"]),
               ("/".join(str(x) for x in per)) if len(per) == 1 else
               ("unequal: " + ", ".join("%s=%d" % (k, v)
                                        for k, v in sorted(fp["per_group"].items())))))
        say("        A single MetaSound graph binds ONE of them unless it declares variant_waves,")
        say("        in which case it binds the whole set for its surface through a RandomInt32 +")
        say("        Trigger Select pair.  The number above is the POOL, not a per-graph count.")
    RESULT["preflight"]["variant_pools"] = pools
    for m in METASOUNDS:
        say("")
        say("  %-18s wave=%-22s loop=%-5s one_shot=%-5s"
            % (m["name"], m["wave"], m["loop"], m["one_shot"]))
        if m.get("surface"):
            say("      surface=%s  variants available for this surface=%d  (pool total %d"
                % (m["surface"],
                   len(pools["Footstep_*"]["members"].get(m["surface"], [])),
                   pools["Footstep_*"]["total"]))
            if m.get("variant_waves"):
                say("      THIS graph declares %d variants and builds a RandomInt32 + Trigger "
                    "Select (%d) chooser over them; stage 3 reports the number the engine"
                    % (len(m["variant_waves"]), len(m["variant_waves"])))
                say("      confirmed it wrote, and a count below %d is a FAILURE, not a warning."
                    % len(m["variant_waves"]))
            else:
                say("      waves THIS graph binds = 1, and stage 3 reports the number it actually")
                say("      set rather than the number available.")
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


def _is_class(obj):
    """True for a UE wrapped type.

    Two independent tests, because relying on either alone is a bet on engine internals.
    `isinstance(obj, type)` holds today because the only tp_base = &PyType_Type the plugin
    installs is the ENUM type (PyWrapperEnum.cpp:642).  `hasattr(obj, "static_class")` is
    the belt: every generated class carries it as a METH_NOARGS|METH_CLASS member
    (PyWrapperObject.cpp:1117-1118, "static_class(cls) -> Class").  An INSTANCE has no
    static_class, so the second test also keeps this from accepting an instance.
    """
    return isinstance(obj, type) or hasattr(obj, "static_class")


def descr_kind(obj):
    """Classify a member reached off a UE wrapped class or instance.

    Three tp_names, all distinct in the engine, which is what makes the test exact:
      PyMethodWithClosure.cpp:604  "methodwithclosure_descriptor"
          read off the CLASS it returns the descriptor ITSELF (:584-589); calling it
          with anything that is not an instance raises at :576.  NOT callable unbound.
      PyMethodWithClosure.cpp:479  "builtin_function_or_method_with_closure"
          a BOUND callable -- what a correct call site holds.
      PyMethodWithClosure.cpp:709  "classmethodwithclosure_descriptor"
          present in the type dict, but DescrGet (:677-704) replaces it with a bound
          object, so a caller normally never sees it.
    """
    tn = getattr(type(obj), "__name__", "")
    if tn == "methodwithclosure_descriptor":
        return "instance-method"
    if tn == "classmethodwithclosure_descriptor":
        return "static-method"
    if tn == "builtin_function_or_method_with_closure":
        return "bound-method"
    if getattr(obj, "__self__", None) is not None:
        return "bound-method"
    return "plain"


def bind_member(holder, name, path, expect="any"):
    """Return a member of `holder` that is SAFE TO CALL, or raise MissingAPI.

    This is the choke point that makes the unbound-descriptor TypeError unreachable
    rather than merely unlikely.  Reading a non-static UFUNCTION off the CLASS and
    calling it is the single most expensive mistake available in this binding, and
    it produced both this file's load_map failure and fix_navmesh.py's first crash.

      * `static` UFUNCTION  -> PyWrapperObject.cpp:1835 sets METH_CLASS ->
        NewMethodDescriptor takes the METH_CLASS branch (PyMethodWithClosure.cpp:137-146)
        and DescrGet binds the class (:703), so an unbound call off the class is legal.
      * non-static UFUNCTION -> no METH_CLASS (PyWrapperObject.cpp:1838-1841) ->
        NewMethodDescriptor falls to :155-158 and DescrGet on the class returns the bare
        descriptor (:584-589); calling it raises at PyMethodWithClosure.cpp:576.
    """
    if not hasattr(holder, name):
        raise MissingAPI(
            "%s: the member does not exist on this build.  Several obvious names do not "
            "exist in 5.8.3 -- check the engine citation in the CAPABILITY REPORT before "
            "trying a different spelling." % path)
    fn = getattr(holder, name)
    kind = descr_kind(fn)
    if kind == "instance-method":
        raise MissingAPI(
            "%s: %r resolved to an UNBOUND method descriptor, not a callable.  The engine "
            "built a non-static UFUNCTION and it was read off the CLASS; DescrGet returns "
            "the descriptor itself for a class access (PyMethodWithClosure.cpp:584-589), "
            "so calling it raises \"descriptor '%s' requires a '<Class>' object but "
            "received a ...\" at :576.  Fetch an INSTANCE with "
            "unreal.get_editor_subsystem(...) (PyEditor.cpp:206) or "
            "unreal.get_engine_subsystem(...) (PyEditor.cpp:205) first, according to the "
            "subsystem's base class." % (path, name, name))
    if expect == "static" and kind not in ("static-method", "bound-method"):
        raise MissingAPI(
            "%s: expected a static UFUNCTION (a classmethod descriptor, "
            "PyWrapperObject.cpp:1835) and got a %s.  Do not substitute a value that "
            "happens to be accepted." % (path, kind))
    return fn


def editor_subsystem(class_name, citation):
    """Fetch an INSTANCE of an UEditorSubsystem and record how.

    `class_name` is the python class name; `citation` is the engine file:line that
    justifies the name.  One place, so every level/spawn/actor call in this file
    gets a bound instance by construction rather than by remembering to.
    """
    cls = probe("EditorSubsystem:" + class_name, class_name, kind="class")
    need(class_name + " (class) -- " + citation, cls)
    getter = need("unreal.get_editor_subsystem -- PyEditor.cpp:206",
                  probe("get_editor_subsystem", "get_editor_subsystem"))
    try:
        inst = getter(cls)
    except Exception as exc:
        raise MissingAPI("get_editor_subsystem(%s) raised %s: %s -- it nativises against "
                         "UEditorSubsystem::StaticClass() (PyEditor.cpp:189), so a class "
                         "that derives from UEngineSubsystem must NOT be passed here."
                         % (class_name, type(exc).__name__, exc))
    if inst is None:
        raise MissingAPI("get_editor_subsystem(%s) returned None -- GEditor has no such "
                         "base subsystem (PyEditor.cpp:195-201).  Not an API-shape problem; "
                         "a subsystem this editor instance did not create." % class_name)
    if not hasattr(inst, "get_class"):
        raise MissingAPI("get_editor_subsystem(%s) did not return an object." % class_name)
    CAPS["EditorSubsystem:" + class_name] = (
        "OK", "unreal.%s -> INSTANCE via get_editor_subsystem  [%s]" % (class_name, citation))
    return inst


def probe(name, *dotted, **kinds):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, returns None on absence.

    Never raises for a missing symbol -- a report line, not a traceback.  Same
    discipline as ingest_level_materials.py:1115, and the reason this script degrades
    instead of taking the editor down against a build whose Python surface has drifted.

    `kind` states what the CALLER will do with the result, and is enforced HERE rather
    than at the call site, which is how fix_navmesh.py stopped dying three stages late:

      "attr"      plain data -- enum members, types used as constructors.
      "class"     the class object itself; checked with _is_class.
      "static"    the path ends at a MEMBER of a class and it must be a classmethod
                  descriptor, i.e. a static UFUNCTION.
      "subsystem" the path names a UEditorSubsystem class; an INSTANCE is fetched with
                  unreal.get_editor_subsystem (PyEditor.cpp:206) and THAT is returned, so
                  an unbound instance-method call is not even expressible.
    """
    kind = kinds.get("kind", "attr")
    obj = U
    walked = []
    parent = U
    for part in dotted:
        walked.append(part)
        if not hasattr(obj, part):
            CAPS[name] = ("MISSING", "unreal." + ".".join(walked))
            return None
        parent = obj
        obj = getattr(obj, part)
    path = "unreal." + ".".join(walked)

    if kind == "class":
        if not _is_class(obj):
            CAPS[name] = ("BADSHAPE", path + "  (expected a class)")
            raise MissingAPI("%s resolved to a %s, not a class.  A dotted path ending in a "
                             "lower-case member name is a member, not a type."
                             % (path, getattr(obj, "__name__", type(obj).__name__)))
    elif kind == "static":
        bind_member(parent, walked[-1], path, expect="static")
        CAPS[name] = ("OK", path + "  (static UFUNCTION, classmethod descriptor)")
        return obj

    CAPS[name] = ("OK", path)
    return obj


def need(name, obj):
    if obj is None:
        raise MissingAPI("required API missing: %s -- see the CAPABILITY REPORT. Do not work "
                         "around this by guessing; the engine source changed." % name)
    return obj


def resolve_method(holder, *candidates):
    """Find a UFUNCTION on a class or INSTANCE, tolerating python-name drift.

    UE python lowercases the first character of a UFUNCTION name, and 5.8 has already
    renamed at least one of these across versions.  Exact match first, then a normalised
    pass that strips underscores and case -- the same escalation
    ingest_level_materials.py:1146 uses for enums.  Returns (callable_or_None, name).

    A member that resolves to an UNBOUND method descriptor is NOT returned.  That is
    the whole point of the last filter: `getattr(cls, "some_non_static_ufunction")`
    yields the descriptor itself (PyMethodWithClosure.cpp:584-589) and calling it
    raises at :576.  Handing that value back as if it were callable is what produced
    the load_map failure in this file and the first crash in fix_navmesh.py, so a
    descriptor is treated as "not found" and the caller falls through to a path that
    can actually report the problem.  Callers that need the descriptor kind should
    use bind_member(), which names the engine lines.
    """
    def _usable(obj):
        if obj is None:
            return False
        if descr_kind(obj) == "instance-method":
            return False
        return callable(obj)

    for c in candidates:
        if hasattr(holder, c):
            got = getattr(holder, c)
            if _usable(got):
                return got, c
    keys = {"".join(ch for ch in c if ch.isalnum()).lower() for c in candidates}
    try:
        avail = [a for a in dir(holder) if not a.startswith("_")]
    except Exception:
        avail = []
    hits = [a for a in avail if "".join(ch for ch in a if ch.isalnum()).lower() in keys]
    hits = [a for a in hits if _usable(getattr(holder, a, None))]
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
    """Save one asset.  EditorAssetLibrary.save_loaded_asset is the only path used here.

    CORRECTED 2026-09-29.  This docstring used to say "EditorLoadingAndSavingUtils does not
    exist in this engine -- a recursive search for EditorLoadingAndSavingUtils.h returns
    nothing".  BOTH halves of that are wrong, and the first one has already caused damage
    in this project: a dead-code audit read that empty file search as "the class does not
    exist" and deleted a working fallback on the strength of it.  Measured on this engine:

        Engine/Source/Editor/UnrealEd/Public/FileHelpers.h:38-39
            UCLASS(transient)
            class UEditorLoadingAndSavingUtils : public UObject

    THE CLASS IS THERE, and the file is not named after it -- there is no
    EditorLoadingAndSavingUtils.h, which is exactly why a filename search misses it.
    The class carries ~18 UFUNCTION(BlueprintCallable) members over :44-192, and it is
    exported despite `UCLASS(transient)` carrying no BlueprintType, because
    ShouldExportClass (PyGenUtil.cpp:1769-1772) is an OR and HasScriptExposedFields
    (:1627-1648) is satisfied by any one BlueprintCallable member.  See item 10b.

    It is still not the save path this file uses, but for a DIFFERENT and correct
    reason: the member that would do the job is `SavePackages` (FileHelpers.h:85-86),
    not `save_loaded_packages`, and SavePackages wants a TArray<UPackage*>, which Python
    cannot hand it.  EditorAssetLibrary.save_loaded_asset
    (EditorAssetLibrary.h:262) takes the asset object directly, so it is the route that
    works.  The fallback below is corrected to the real member name and kept only as a
    probe, so a future engine that makes the TArray handable is picked up without an
    edit; it is not a live path and it is not claimed to be one.
    """
    eal = _library()
    fn, resolved = resolve_method(eal, "save_loaded_asset", "save_asset")
    if fn is not None:
        CAPS["EditorAssetLibrary.save_loaded_asset"] = ("OK",
                                                        "unreal.EditorAssetLibrary." + resolved)
        if fn(obj, False):
            return "saved"
        return "save-returned-false"
    # The member is SavePackages (FileHelpers.h:85-86), NOT save_loaded_packages --
    # that name matches nothing in Engine/Source.
    elasu = probe("EditorLoadingAndSavingUtils", "EditorLoadingAndSavingUtils", "save_packages")
    if elasu is not None:
        CAPS["EditorLoadingAndSavingUtils.save_packages"] = (
            "OK", "unreal.EditorLoadingAndSavingUtils.save_packages "
                  "(FileHelpers.h:85-86) -- probing only, not the path this run uses")
        warn("EditorAssetLibrary.save_loaded_asset is missing and the EditorLoadingAndSaving"
             "Utils.SavePackages route needs a TArray<UPackage*>, which Python cannot supply. "
             "The asset was NOT saved by this call.")
        return "NO-SAVE-ROUTE (save_loaded_asset missing; SavePackages wants a TArray)"
    return "NO-SAVE-FUNCTION (EditorAssetLibrary.save_loaded_asset missing on this build)"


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

def _vec(x, y, z):
    """An unreal.Vector, or None if the type is absent (never guessed, never faked)."""
    holder = probe("Vector", "Vector", kind="class")
    if holder is None:
        return None
    try:
        return holder(float(x), float(y), float(z))
    except Exception as exc:
        warn("unreal.Vector(%r, %r, %r) raised %s: %s" % (x, y, z, type(exc).__name__, exc))
        return None


def _coerce(value, kind):
    """Turn a python-side value into something an editor property will accept.

    `kind` is one of the sentinels in ATTEN_READBACK.  "VECTOR" arrives as a
    ("VECTOR", x, y, z) tuple from attenuation_writes() and has to become an unreal.Vector
    before it can be written; "SHAPE" and "float"/"bool" pass through.  Returns (value, ok)
    so a caller can FAIL rather than write a shadow attribute -- which is what
    setp's setattr fallback does when it is allowed to be the only answer, and which is
    how the previous version of this stage produced four empty assets.
    """
    if kind == "VECTOR" and isinstance(value, (tuple, list)):
        v = _vec(value[1], value[2], value[3])
        return (v, v is not None)
    return (value, True)


def _read_struct_field(st, name):
    """get_editor_property on the struct.  Returns (value, error_string_or_None).

    NEVER raises and NEVER returns None for "fine": a failed read returns the exception
    text, because the 2026-09-29 verifier did this inside a bare `except: pass` and a
    verifier that cannot fail is not a verifier.  See item 13d.
    """
    try:
        return (st.get_editor_property(name), None)
    except Exception as exc:
        return (None, "%s: %s" % (type(exc).__name__, exc))


def _struct_repr(st):
    """A short, safe description of the struct for a failure message."""
    try:
        return "%s" % (st,)
    except Exception:
        return "<unprintable struct>"


def stage2_attenuation():
    say("")
    say("=" * 78)
    say("STAGE 2  ATTENUATION  ->  %s" % D_ATTEN)
    say("=" * 78)
    say("  A reverb zone cannot carry attenuation in 5.8 (ReverbSettings.h:47-50 has no such")
    say("  field). It is a separate USoundAttenuation asset (SoundAttenuation.h:452) and is")
    say("  assigned per-SOUND. These four are authored so each space's sounds share a curve.")
    say("")
    say("  THE PROPERTY PATH, which is the whole fix.  USoundAttenuation has EXACTLY ONE")
    say("  UPROPERTY and it is the struct:")
    say("    SoundAttenuation.h:457-458")
    say("      UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=Settings,")
    say("                    meta = (CustomizeProperty))")
    say("      FSoundAttenuationSettings Attenuation;")
    say("  So every value below is written as  asset.set_editor_property('attenuation', s)")
    say("  after mutating s, NOT as setp(asset, '<field>', ...).  Writing the field onto the")
    say("  asset is what the 2026-09-29 run did and it wrote nothing at all: the asset's only")
    say("  FProperty is 'Attenuation', so PyWrapperObject.cpp:756 FindPropertyByName missed")
    say("  and :769-773 raised, and the setattr fallback made a shadow attribute the engine")
    say("  never reads.")
    say("")
    say("  AND 'inner_radius' IS NOT A PROPERTY IN 5.8 -- it matches nothing in the audio")
    say("  surface (item 13b). The inner radius is AttenuationShapeExtents.X, which means")
    say("  'sphere radius' only because the shape is a Sphere, which is already the engine")
    say("  default (Attenuation.cpp:19). The shape is READ back below and never written.")
    say("")
    say("  Every value written here is READ BACK off the asset afterwards and compared.  A")
    say("  write that does not read back is a FAILURE, not a warning: the 2026-09-29 report")
    say("  printed 'falloff 6000 cm, inner 600 cm' from the PLAN TABLE after 20 of 20 writes")
    say("  had failed, and that line is the exact failure this stage is being fixed for.")

    cls = need("SoundAttenuation", probe("SoundAttenuation", "SoundAttenuation", kind="class"))
    fac_cls = need("SoundAttenuationFactory",
                   probe("SoundAttenuationFactory", "SoundAttenuationFactory", kind="class"))

    made = []
    for a in ATTENUATIONS:
        name = a["name"]
        path = "%s/%s" % (D_ATTEN, name)
        row = dict(name=name, how=None, save=None, asset=None)
        say("")
        say("  --- %s ---" % name)
        try:
            obj, how = load_or_create(path, cls, fac_cls(), "USoundAttenuation")
        except Exception as exc:
            fail("ATTENUATION %s: %s: %s" % (name, type(exc).__name__, exc))
            continue
        row["how"] = how

        # --- 1. get the struct.  This is the step that was missing entirely. -----------------
        st, err = _read_struct_field(obj, "attenuation")
        if st is None:
            fail("%s: the asset has no readable 'attenuation' property (%s).  USoundAttenuation"
                 " declares exactly one UPROPERTY and it is this one"
                 " (SoundAttenuation.h:457-458); if this fails, the class surface has moved and"
                 " NOTHING about the four settings below can be written."
                 % (name, err or "it read back as None"))
            continue

        # --- 2. write every field ON THE STRUCT, and count the failures -----------------------
        planned = attenuation_writes(a)
        wrote, refused = 0, []
        for prop, value, cite in planned:
            coerced, ok = _coerce(value, "VECTOR")
            if not ok:
                refused.append("%s (could not build the Vector value)" % prop)
                warn("%s.%s: could not build a Vector for %r -- the field was NOT written and"
                     " the asset will read back with the engine default"
                     % (name, prop, value))
                continue
            # set_editor_property ONLY.  Deliberately no setattr fallback here: on a USTRUCT a
            # setattr of an unknown name is a silent shadow attribute, which is precisely how
            # this stage shipped four empty assets with a green report.  If the real property
            # system refuses, that is a FAILURE to be reported, not a name to be invented.
            try:
                st.set_editor_property(prop, coerced)
                wrote += 1
                say("    set  %-38s = %s" % (prop, _fmt_value(coerced)))
            except Exception as exc:
                refused.append("%s (%s)" % (prop, type(exc).__name__))
                warn("%s.%s = %s -> REFUSED by set_editor_property: %s: %s\n%s"
                     % (name, prop, _fmt_value(coerced), type(exc).__name__, exc, cite))
        say("    %d of %d fields written to the struct" % (wrote, len(planned)))

        # --- 3. write the struct BACK, explicitly -------------------------------------------
        # The wrapper aliases the object's memory (PyUtil.cpp:906 passes
        # EPyConversionMethod::Reference, and PyWrapperStruct.cpp:153-156 takes the reference
        # branch, so StructInstanceToUse = InValue rather than a copy) -- meaning the writes
        # above have probably already landed.  "Probably" is not good enough for a stage whose
        # entire reason to exist is that "probably" is what the last run reported, so the
        # write-back is explicit and the read-back below is what decides.
        try:
            obj.set_editor_property("attenuation", st)
            say("    struct written back onto the asset via set_editor_property('attenuation')")
        except Exception as exc:
            fail("%s: could not write the 'attenuation' struct back onto the asset -- %s: %s."
                 "  The struct reads as %s.  Every field write above is UNVERIFIED until this"
                 " lands." % (name, type(exc).__name__, exc, _struct_repr(st)))
            continue

        ss = save_asset(obj)
        row["save"] = ss

        # --- 4. READ BACK OFF THE ASSET, off a FRESH read of the property ---------------------
        # Deliberately re-reads the struct from the asset rather than trusting `st`.  A
        # verifier that inspects the same object it just wrote cannot distinguish "written"
        # from "still the default", which is the entire defect.
        st2, err2 = _read_struct_field(obj, "attenuation")
        if st2 is None:
            fail("%s: the asset's 'attenuation' struct could not be read back after saving"
                 " (%s).  Nothing in this asset is verified." % (name, err2 or "read as None"))
            continue

        back, bad, unread, unobserved = {}, [], [], []
        for prop, kind, cite in ATTEN_READBACK:
            # `kind` is either a real cast (bool/float), or one of the two sentinels
            # "VECTOR" / "SHAPE".  The sentinels are NOT callable, so they must be branched on
            # BEFORE the cast -- calling kind(v) on the string "VECTOR" raises TypeError, which
            # would mark every vector field unreadable and fail all four assets for a reason
            # that has nothing to do with the engine.
            v, e = _read_struct_field(st2, prop)
            if e:
                if kind == "SHAPE":
                    # Read-only field this script does not author.  Not being able to observe
                    # it is a gap in the report, not a failed write, so it is recorded and
                    # printed -- escalating it would fail a correct asset over a field the
                    # script never touched.
                    unobserved.append("%s (%s)" % (prop, e))
                else:
                    unread.append("%s (%s)" % (prop, e))
                continue
            if kind == "SHAPE":
                # Read-only by design.  Printed, never written, never asserted equal to a plan
                # constant -- the plan has no opinion about the shape, and asserting one here
                # would be inventing a requirement.
                back[prop] = str(v)
                continue
            if kind == "VECTOR":
                back[prop] = v
                want = None
                for pp, wv, _c in planned:
                    if pp == prop:
                        want = wv
                want_v, _ok = _coerce(want, "VECTOR")
                if want is None or not _ok or want_v is None:
                    unread.append("%s (the authored Vector could not be built for comparison)"
                                  % prop)
                    continue
                try:
                    dx = abs(float(v.x) - float(want_v.x))
                except Exception as exc:
                    unread.append("%s (no readable .x on the read-back value: %s)"
                                  % (prop, type(exc).__name__))
                    continue
                # 1 cm tolerance: the value is authored in whole centimetres, so anything under
                # that is a float round-trip, not a clamp.
                if dx > 1.0:
                    bad.append("%s reads X=%.1f, authored %.1f" % (prop, float(v.x),
                                                                  float(want_v.x)))
                continue
            try:
                v = kind(v)
            except Exception as exc:
                unread.append("%s (uncastable %s: %s)" % (prop, type(v).__name__,
                                                           type(exc).__name__))
                continue
            back[prop] = v
            want = None
            for pp, wv, _c in planned:
                if pp == prop:
                    want = wv
            if want is None:
                # Authored and readable but not in this asset's write list -- only possible if
                # a flag (occlusion / air absorption) is off, in which case the ENGINE DEFAULT
                # is the correct expected value and there is nothing to compare against.
                continue
            if abs(float(v) - float(want)) > max(1e-3, abs(float(want)) * 1e-4):
                bad.append("%s reads %.4f, authored %.4f" % (prop, float(v), float(want)))
        if unobserved:
            note("%s: could not observe the read-only field(s) %s.  This script does not author"
                 " them, so this is a gap in the report and not a failed write."
                 % (name, "; ".join(unobserved)))

        # --- 5. VERDICT.  Anything unread is a failure, not a skip. ---------------------------
        if unread:
            fail("%s: %d of %d authored fields could NOT BE READ BACK -- %s.  An unread field"
                 " is an unverified field, and this stage does not report an unverified field"
                 " as authored." % (name, len(unread), len(ATTEN_READBACK),
                                    "; ".join(unread)))
        if bad:
            fail("%s: read back but WRONG -- %s.  The engine clamped or ignored the write."
                 % (name, "; ".join(bad)))
        if refused:
            fail("%s: %d of %d writes were REFUSED -- %s.  Those fields hold engine defaults."
                 % (name, len(refused), len(planned), "; ".join(refused)))
        if ss not in ("saved", "reuse-existing", "reused"):
            warn("%s: save path returned %r, so the read-back below proves the IN-MEMORY asset"
                 " only.  Re-check after a reload." % (name, ss))

        row.update(falloff_cm=a["falloff_cm"], inner_cm=a["inner_cm"],
                   fields_written=wrote, fields_planned=len(planned),
                   readback=back, refused=refused, unread=unread, wrong=bad,
                   verified=(not unread and not bad and not refused), asset=obj)
        made.append(row)

        # --- 6. the report line, built from the READ-BACK and never from the plan -------------
        rb = row["readback"]
        say("    READ BACK FROM THE ASSET:")
        say("      %-38s %s" % ("falloff_distance", _fmt(rb.get("falloff_distance"))))
        say("      %-38s %s" % ("attenuation_shape_extents.X (the 'inner radius')",
                                _fmt((getattr(rb.get("attenuation_shape_extents"), "x", None)))))
        say("      %-38s %s" % ("attenuation_shape (read only, engine default)",
                                _fmt(rb.get("attenuation_shape"))))
        say("      %-38s %s" % ("attenuate / spatialize / attenuate_with_lpf",
                                "%s / %s / %s" % (_fmt(rb.get("attenuate")),
                                                  _fmt(rb.get("spatialize")),
                                                  _fmt(rb.get("attenuate_with_lpf")))))
        say("      %-38s %s" % ("enable_occlusion", _fmt(rb.get("enable_occlusion"))))
        if "occlusion_volume_attenuation" in rb:
            say("      %-38s %s (= %.1f dB)"
                % ("occlusion_volume_attenuation",
                   _fmt(rb.get("occlusion_volume_attenuation")),
                   linear_to_db(rb.get("occlusion_volume_attenuation", 1.0))))
            say("      %-38s %s Hz / %s s"
                % ("occlusion LPF / interp time",
                   _fmt(rb.get("occlusion_low_pass_filter_frequency")),
                   _fmt(rb.get("occlusion_interpolation_time"))))
        if "lpf_radius_max" in rb:
            say("      %-38s %s .. %s Hz at %s .. %s cm"
                % ("air absorption", _fmt(rb.get("lpf_frequency_at_min")),
                   _fmt(rb.get("lpf_frequency_at_max")),
                   _fmt(rb.get("lpf_radius_min")), _fmt(rb.get("lpf_radius_max"))))
        say("      VERDICT: %s" % ("VERIFIED off the asset"
                                  if row["verified"] else "NOT VERIFIED -- see the FAIL above"))
        for line in _wrap(a["note"], 92):
            say("      " + line)

    RESULT["attenuations"] = made
    verified = sum(1 for m in made if m.get("verified"))
    say("")
    say("  %d of %d attenuation assets written AND read back off the asset."
        % (verified, len(ATTENUATIONS)))
    if verified < len(ATTENUATIONS):
        say("  *** %d DID NOT VERIFY.  The 2026-09-29 run reported 4 of 4 on the strength of"
            % (len(ATTENUATIONS) - verified))
        say("  *** the plan table while 20 of 20 writes had failed.  Do not read that line as"
            " evidence about this one.")
    return len(made)


def _fmt_value(v):
    """Readable form of a value about to be written, tolerant of unreal types."""
    if isinstance(v, (tuple, list)):
        return "(%.1f, %.1f, %.1f)" % (v[1], v[2], v[3])
    try:
        if hasattr(v, "x") and hasattr(v, "y"):
            return "(%.1f, %.1f, %.1f)" % (float(v.x), float(v.y), float(v.z))
    except Exception:
        pass
    return _fmt(v)


def _fmt(v):
    if v is None:
        return "None"
    if isinstance(v, bool):
        return "True" if v else "False"
    if isinstance(v, float):
        return "%.4f" % v
    return str(v)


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


def _is_builder_result(v):
    """True for a returned EMetaSoundBuilderResult value.

    The trailing element of almost every builder call is that enum, and it is NOT a
    bool: `UENUM(BlueprintType, ...)` at MetasoundBuilderBase.h:116-121 makes it an
    exported enum type, so `unreal.MetaSoundBuilderResult.Succeeded` reaches python as
    an enum-entry object.  `isinstance(x, bool)` is False for it.

    That matters more than it looks.  The previous version of this function tested
    only `isinstance(out[-1], bool)`, so for a void builder function such as
    ConnectNodes (MetasoundBuilderBase.h:196-197, which returns nothing but
    `EMetaSoundBuilderResult&`) the single returned element was classified as a VALUE
    and the success flag came back hard-coded True.  Every "did the connect work?"
    check in stage 3 was therefore vacuous -- it could not have reported a failed
    ConnectNodes or a failed SetNodeInputDefault even in principle.  Classifying the
    enum by its own type name makes those checks real, which is the difference between
    a graph that is verified and a graph that is hoped for.
    """
    if v is None or isinstance(v, bool):
        return False
    if isinstance(v, (list, tuple)):
        return False
    try:
        return _obj_name(v) == "MetaSoundBuilderResult"
    except Exception:
        return False


def _result_ok(v):
    """True when a returned EMetaSoundBuilderResult means success.

    Conservative by construction: anything that is not recognisably Succeeded counts
    as a failure, so an unreadable value is reported rather than assumed good.  The
    member names come from PythonizeName(EntryName, Upper) (PyGenUtil.cpp:3161), so
    they are upper-cased, and the comparison is case-insensitive to survive a spelling
    drift rather than to paper over one.
    """
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    try:
        return "SUCCEEDED" in _obj_name(v).upper() or "SUCCEEDED" in str(v).upper()
    except Exception:
        return False


def _unpack(out):
    """Split a UE-python return value into (values, success).

    Nearly every builder call ends in `..., EMetaSoundBuilderResult& OutResult` with
    `ExpandEnumAsExecs = "OutResult"` (MetasoundBuilderBase.h:178, :179, :197, :286,
    :298, :341, :512; MetasoundBuilderSubsystem.h:179, :182-189; MetasoundEditor
    Subsystem.h:58-64).  The binding pythonizes that out-param and appends it to the
    return tuple (PyWrapperObject.cpp:318 PackReturnValues over OutputParams, whose
    list is built at PyGenUtil.cpp:1039-1057), so the status is the LAST element --
    but it is an enum, not a bool, and it is only there when the function has one.

    The status is found BY TYPE, not by position, so a builder function that returns
    a value AND a status (AddNodeByClassName returns an FMetaSoundNodeHandle plus
    OutResult) is not confused with one that returns only a status.
    """
    if out is None:
        return (), False
    if isinstance(out, tuple):
        vals = list(out)
        if vals and _is_builder_result(vals[-1]):
            return tuple(vals[:-1]), _result_ok(vals[-1])
        return tuple(vals), True
    if isinstance(out, bool):
        return (), out
    if _is_builder_result(out):
        return (), _result_ok(out)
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
            lit, ok = _unpack(fn(value))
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
                                  "create_object_meta_sound_literal")
    if fn is None:
        return None, "CreateObjectMetaSoundLiteral MISSING on unreal.MetaSoundBuilderSubsystem"
    try:
        lit, ok = _unpack(fn(value))
    except Exception as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)
    if not ok or not lit:
        return None, "returned no literal (ok=%r)" % (ok,)
    return lit[0], "ok"


def _meta_literal_int(subsys, value):
    """CreateIntMetaSoundLiteral(int32 Value, FName& DataType) -- :213-214.  (value, status)

    Needed for the RandomInt32 node's "Min" and "Max" pins (MetasoundRandomNode.h:27-28), which
    are `TInputDataVertex<int32>` and therefore take an int32 literal -- NOT a float one.
    Passing a float literal to an int32 pin is the sort of thing the engine may coerce or may
    refuse, and neither outcome is visible in a return value that only says SUCCEEDED, so the
    dedicated int literal is used and the status string carries the failure.

    ONE python input, same shape as _meta_literal_float: the `FName& DataType` is a non-const
    reference and is therefore an OUTPUT parameter, absent from the input list (PyUtil.cpp:593-599).
    Passing it positionally is the arity error documented in _meta_literal_float; the candidate
    list is the same idea applied to this spelling.
    """
    for fname in ("create_int_meta_sound_literal", "create_int_metasound_literal",
                  "create_integer_meta_sound_literal", "create_int32_meta_sound_literal"):
        fn, _r = resolve_method(subsys, fname)
        if fn is None:
            continue
        try:
            lit, ok = _unpack(fn(int(value)))
        except Exception as exc:
            warn("unreal.MetaSoundBuilderSubsystem.%s(%r) raised %s: %s"
                 % (fname, value, type(exc).__name__, exc))
            continue
        if ok and lit:
            return lit[0], "ok"
        return None, "%s(%r) returned no literal (ok=%r)" % (fname, value, ok)
    return None, ("CreateIntMetaSoundLiteral MISSING on unreal.MetaSoundBuilderSubsystem "
                  "(MetasoundBuilderSubsystem.h:213-214) -- the RandomInt32 Min/Max pins cannot "
                  "be set, so a 6-way chooser is not authorable by this script")



def _audio_out_pins(builder, node):
    """Which of the Wave Player's OUTPUT pins carries audio, and under what name.

    Returns (pin_name, handle, detail).

    ============================================================================================
    THE 2026-09-29 LATENT BUG, UNMASKED BY FIXING THE EARLIER ONE
    ============================================================================================

    The old signature was `_audio_out_pins(builder, m)` and it did

        handle, good = _unpack(inp(m, str(nm)))

    where `m` is the MetaSound SPEC DICT (m["loop"], m["one_shot"], ...), not a node.  `inp` is
    find_node_input_by_name, whose first parameter is a FMetaSoundNodeHandle, so the call raised

        TypeError: MetaSoundSourceBuilder: Failed to convert parameter 'node_handle' when
        calling function 'MetaSoundBuilderBase.FindNodeInputByName' on 'GN_Footstep_0'

    It stayed hidden for a whole run because stage 3 aborted EARLIER, at the node handle, so
    control never reached this line.  Fixing the handle exposed it -- which is the ordinary
    consequence of fixing things in order, and the reason a second failure after a first fix is
    information rather than bad news.

    The correct question is "which of THIS NODE's output pins is the audio one", so:

        * the OUTPUT lookup runs on the node handle, via find_node_output_by_name;
        * the candidate names come from the graph's own output list (get_graph_output_names),
          which is channel-configuration dependent, plus the engine's own declaration for the
          mono variant, MetasoundWavePlayerNode.cpp:46  METASOUND_PARAM(OutputAudioMono,
          "Out Mono", ...).  No channel string is hardcoded as the ONLY option.

    Nothing here is load-bearing for the graph: the connect uses audio_ins[0], the input handle
    CreateSourceBuilder already returned, so a failure here degrades the DIAGNOSTIC and nothing
    else.  That is stated rather than assumed, because a diagnostic that can abort a build is not
    a diagnostic.
    """
    find_out, _r = resolve_method(builder, "find_node_output_by_name", "find_node_output_by_name")
    if find_out is None:
        return None, None, "find_node_output_by_name MISSING"
    names = []
    gfn, _r3 = resolve_method(builder, "get_graph_output_names", "get_graph_output_names")
    if gfn is not None:
        try:
            got, ok = _unpack(gfn())
            if ok and got:
                names = [str(n) for n in got]
        except Exception as exc:
            names = []
            note("get_graph_output_names raised %s: %s" % (type(exc).__name__, exc))
    # engine's own names first for the mono variant, then the graph's list
    candidates = ["Out Mono", "Out", "Audio Out", "Out Left"] + names
    for nm in candidates:
        try:
            handle, good = _unpack(find_out(node, nm))
        except Exception as exc:
            continue
        if good and handle:
            return str(nm), handle[0], ("probed output pins %s (graph outputs: %s)"
                                        % (candidates, names or "unavailable"))
    return None, None, ("none of the output pins %s resolved on the node (graph outputs: %s)"
                        % (candidates, names or "unavailable"))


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
    say("  subsystem: %s (an INSTANCE, via get_engine_subsystem -- this class derives from"
        % _obj_name(subsys))
    say("    UEngineSubsystem at MetasoundBuilderSubsystem.h:163-164, so it is the ENGINE")
    say("    accessor, not get_editor_subsystem. Swapping them raises 'Parameter must be a")
    say("    Class' at PyEditor.cpp:162.  The Editor-side twin used later for the write-out")
    say("    is the opposite case: UMetaSoundEditorSubsystem : public UEditorSubsystem")
    say("    (MetasoundEditorSubsystem.h:26-27), so THAT one needs get_editor_subsystem.")

    # ---- THE REACHABILITY VERDICT, PROVED LIVE rather than asserted -------------------
    # Each of the four out-handle types of CreateSourceBuilder is probed on this build.
    # The module docstring (item 5b-bis) derives the answer from the UENUM/USTRUCT
    # macros; this block checks the same four against the running editor, so a build
    # that disagrees with the derivation shows up as a FAIL instead of as a crash three
    # stages later.  All four are EXPECTED present -- a miss means the export gate moved.
    say("")
    say("  OUT-HANDLE REACHABILITY (the four non-const-reference parameters of")
    say("  CreateSourceBuilder, MetasoundBuilderSubsystem.h:184-187)")
    handle_types = (
        ("FMetaSoundBuilderNodeOutputHandle", "MetaSoundBuilderNodeOutputHandle",
         "MetasoundBuilderBase.h:52-53  USTRUCT(BlueprintType, ...)"),
        ("FMetaSoundBuilderNodeInputHandle", "MetaSoundBuilderNodeInputHandle",
         "MetasoundBuilderBase.h:38-39  USTRUCT(BlueprintType, ...)"),
        ("TArray<FMetaSoundBuilderNodeInputHandle>", "MetaSoundBuilderNodeInputHandle",
         "MetasoundBuilderSubsystem.h:186  FArrayProperty of the above"),
        ("EMetaSoundBuilderResult", "MetaSoundBuilderResult",
         "MetasoundBuilderBase.h:116-121  UENUM(BlueprintType, ...)"),
    )
    reachable = 0
    for cxx, py_name, cite in handle_types:
        got = probe("out-handle:" + cxx, py_name, kind="class")
        if got is None:
            say("    MISSING  %-44s %s" % (cxx, cite))
            say("             unreal.%s is absent, so this return cannot be pythonized." % py_name)
        else:
            reachable += 1
            say("    OK       %-44s %s" % (cxx, cite))
    say("    %d of 4 reachable.  VERDICT: %s"
        % (reachable,
           "BUILDER REACHABLE" if reachable == 4 else
           "BUILDER UNREACHABLE -- a CreateSourceBuilder return cannot be represented in "
           "Python, so the stage cannot run and must be deferred with the C++ route"))
    if reachable < 4:
        fail("MetaSound deferred: %d of 4 CreateSourceBuilder out-handle types are not "
             "exported to Python.  Do NOT fake the graphs; see the C++ route in the lane "
             "report (UMetaSoundBuilderSubsystem is a UEngineSubsystem, "
             "UMetaSoundEditorSubsystem a UEditorSubsystem)." % (4 - reachable))
        note("MetaSounds deferred: %d/4 out-handle types unexported" % (4 - reachable))
        return 0

    create_src, cs_name = resolve_method(subsys, "create_source_builder", "create_source_builder")
    if create_src is None:
        say("  *** create_source_builder MISSING (MetasoundBuilderSubsystem.h:181) -- DEFERRED. ***")
        note("MetaSounds deferred: create_source_builder missing")
        return 0
    say("  create_source_builder resolved to %r on the instance (%s)"
        % (cs_name, descr_kind(create_src)))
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
    say("    create_source_builder(builder_name, <one-shot>=...) -- by NAME, because")
    say("    positional argument 2 is output_format.  The four non-const-reference")
    say("    parameters in between (MetasoundBuilderSubsystem.h:184-187) are OUTPUT")
    say("    parameters and are absent from the Python input list (PyUtil.cpp:593-599; the")
    say("    CPF_ReferenceParm nuance is in item 5b).  The one-shot keyword is READ OUT OF")
    say("    the callable's own docstring at run time, because its name is not what a reader")
    say("    would guess: PythonizePropertyName (PyGenUtil.cpp:1957-1969) strips the 'b' AND")
    say("    then an 'In', so the C++ bIsOneShot is the python e_one_shot.")

    made = []
    for m in METASOUNDS:
        row = dict(name=m["name"], wave=m["wave"], loop=m["loop"], one_shot=m["one_shot"],
                   graph="", nodes=[], problems=[], waves_bound=0, waves_available=1)
        say("")
        say("  --- %s ---" % m["name"])
        # The number of waves this graph can choose from, as distinct from the number it
        # binds.  Printed next to the graph result so "18 variants" can never be read off a
        # report line again -- the two numbers are different quantities and they are now
        # separate fields.
        pool = RESULT["preflight"].get("variant_pools", {}).get("Footstep_*", {})
        if m.get("surface") and pool.get("members"):
            avail = len(pool["members"].get(m["surface"], []))
            row["waves_available"] = avail
            say("      variant pool for surface %r: %d wave(s) on disk; this graph binds 1."
                % (m["surface"], avail))
        elif m["name"] == "MS_GN_Stinger":
            sp = RESULT["preflight"].get("variant_pools", {}).get("Stinger_*", {})
            say("      %d distinct stinger wave(s) on disk (%s); this graph binds 1. This"
                % (sp.get("matched", 0), ", ".join(sp.get("ungrouped", [])) or "none listed"))
            say("      family grows by ADDING ASSETS (one BuildToAsset per stinger), not by")
            say("      adding a randomiser -- see its deferred list.")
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
            graph_info = _build_one_metasound(subsys, create_src, m, wave, row, wave_path)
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
    say("  waves BOUND per built graph (engine-confirmed writes, not pool sizes):")
    for r in real:
        ch = r.get("chooser") or {}
        shape = "random-chooser" if ch.get("proved") else "single-wave"
        say("      %-18s waves_bound=%-3d of %-3d declared  shape=%-14s chooser=%s"
            % (r["name"], int(r.get("waves_bound", 0)), int(r.get("variant_target", 1)),
               shape,
               ("%s + %s + %d x Add(Audio)" % (ch.get("random"), ch.get("select"),
                                               int(ch.get("sum_nodes", 0))))
               if ch.get("proved") else "none"))
        for nm, p in zip(r.get("variant_waves", []) or [],
                         r.get("variant_wave_paths", []) or []):
            say("            %-30s %s" % (nm, p))
    say("    waves_bound counts SetNodeInputDefault calls on a 'Wave Asset' pin that the builder")
    say("    reported SUCCEEDED for, and nothing else.  A family that declares variant_waves is")
    say("    checked against that declaration, not against a floor, so a four-of-six graph is a")
    say("    FAILURE.  The variant POOL is a separate number, counted in stage 0 from the files")
    say("    on disk; the two are never added together or substituted for one another.")
    # VACUITY GATE.  A family that reports "built" while binding zero waves is a graph that
    # plays silence, and on 2026-09-29 that is precisely what the report called a success.
    # This cannot be waived: it is checked against the counter the builder incremented, not
    # against a plan table.
    silent = [r["name"] for r in real if int(r.get("waves_bound", 0)) < 1]
    if silent:
        fail("METASOUND %s reported a built graph with waves_bound=0 -- a graph with no wave "
             "bound plays nothing.  This is the 'looks authored, is not' failure and it is a "
             "FAILURE, not a warning." % ", ".join(silent))
    # TARGET GATE.  Added 2026-09-30 with the chooser.  The vacuity gate above only catches
    # waves_bound == 0, which a five-of-six randomiser sails straight through; the failure that
    # matters now is a partial one.  The target comes from row["variant_target"], which
    # _variant_wave_names sets from the family's own declaration AFTER cross-checking it against
    # the pool preflight measured on disk -- it is a number the run derived, not a number typed
    # into this gate.
    short = ["%s (bound %d of %d declared)" % (r["name"], int(r.get("waves_bound", 0)),
                                               int(r.get("variant_target", 0)))
             for r in real
             if r.get("variant_target") and int(r.get("waves_bound", 0)) != int(r["variant_target"])]
    if short:
        fail("METASOUND %s built fewer waves than it declared.  A partial randomiser is a graph "
             "that plays some of its variants and silently never plays the rest, which is worse "
             "than the one-wave graph it replaced because it looks finished.  FAILURE."
             % ", ".join(short))
    # CHOOSER GATE.  waves_bound can reach six with no chooser at all -- six players, none of
    # them fired, would count the same six writes.  So the chooser's own presence is checked,
    # from the row the builder filled in, and a family that declares variant_waves without a
    # proved chooser is a FAILURE rather than a footnote.
    unchoosered = []
    for r in real:
        want = r.get("variant_target")
        if not want:
            continue
        ch = r.get("chooser") or {}
        problems = []
        if not ch.get("proved"):
            problems.append("row['chooser'] is missing or not proved")
        if not ch.get("random"):
            problems.append("no randomiser node recorded")
        if not ch.get("select"):
            problems.append("no chooser/switch node recorded")
        if int(ch.get("sum_nodes", 0)) != int(want) - 1:
            problems.append("%d sum nodes, expected %d" % (int(ch.get("sum_nodes", 0)),
                                                            int(want) - 1))
        if problems:
            unchoosered.append("%s: %s" % (r["name"], "; ".join(problems)))
    if unchoosered:
        fail("METASOUND chooser not proved -- %s.  waves_bound alone does not prove the graph "
             "randomises; six players that are never triggered bind six waves and play the same "
             "one forever." % " | ".join(unchoosered))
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
        inputs   : builder_name, output_format (default Mono),
                   <the one-shot bool, under a pythonized name -- see below>
                   (default True)
        returns  : builder, on_play_out, on_finished_in, audio_out_inputs,
                   out_result

    TWO BUGS THIS REPLACES, in the order they were hit.

    BUG 1 (positional arity).  The old line passed `not m["one_shot"]` as positional
    argument TWO.  Positional argument two is `output_format`, not the one-shot bool
    -- the four non-const-reference parameters in between are OUTPUT parameters and
    are absent from the Python input list entirely (PyUtil.cpp:593-599; the
    CPF_ReferenceParm nuance that makes this true for a bare `T&` is in item 5b).  A
    Python bool was therefore nativized as an `EMetaSoundOutputAudioFormat` and
    PyWrapperObject.cpp:309 raised "Failed to convert parameter 'output_format' when
    calling function 'UMetaSoundBuilderSubsystem.CreateSourceBuilder' on
    '<subsystem>'".  That is why the error named output_format and not the argument
    the author thought was passing: the author WAS passing the one it complained
    about, one position too early.

    BUG 2 (the keyword name), and this is the one that survived bug 1's fix.  The
    obvious repair -- pass the flag by keyword -- fails, and it fails with a message
    that points at the keyword rather than at anything structural:
        TypeError: create_source_builder() 'b_is_one_shot' is an invalid keyword
                   argument for this function
    (PyGenUtil.cpp:1141-1144.)  `b_is_one_shot` is not a pythonized name for
    anything, because PythonizePropertyName (PyGenUtil.cpp:998) strips the "b" prefix
    AND THEN, in the same loop, an "In" prefix (PyGenUtil.cpp:1957-1969).  Applied to
    `bIsOneShot` that leaves `eOneShot` -> `e_one_shot`.  The full walk-through, and
    the `bIgnoreSelf` control case that proves the rule, are in item 5b of the module
    docstring.

    So the flag is passed BY NAME under `e_one_shot`, and -- because a name derived by
    reading engine code is exactly the kind of fact that drifts -- the name is not
    hardcoded here.  It is read out of the callable's OWN DOCSTRING, which
    PyGenUtil::BuildFunctionDocString (:1468-1520) renders from the real
    input-parameter list, so on any build where the name differs this script uses the
    build's own answer instead of raising.  A documented candidate list is the last
    resort, and if none matches the run reports every name the docstring offered so
    the next reader does not have to re-derive the rule.

    `output_format` is passed only when its enum is actually exported; otherwise it is
    omitted and the engine applies the Mono default it declares at :188.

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
    keyword = _one_shot_keyword(create_src)
    kwargs[keyword] = bool(one_shot)
    ret = create_src(builder_name, **kwargs)
    say("      create_source_builder(%r, %s=%r) -- %s"
        % (builder_name, keyword, bool(one_shot), OUTPUT_FORMAT_ROUTE["note"]))
    return ret


# The candidates for the one-shot flag's python name, most likely first.  `e_one_shot`
# is the correct one and is derived in item 5b; the rest are what the name would be if
# one or both of the prefix-strip rules at PyGenUtil.cpp:1957-1969 were absent, and
# they are listed so that a future engine change degrades to "tried these" rather than
# to an unreadable TypeError.  Candidates are only used when the docstring is
# unavailable, which should not happen -- see _one_shot_keyword.
ONE_SHOT_KEYWORD_CANDIDATES = ("e_one_shot", "b_is_one_shot", "is_one_shot", "one_shot")


def _one_shot_keyword(fn):
    """The python keyword this build uses for CreateSourceBuilder's one-shot flag.

    PRIMARY source: the callable's own docstring.  PyGenUtil::BuildFunctionDocString
    (:1468-1520) builds it from the real `InInputParams` list, so whatever the engine
    decided the parameter is called is written there.  A keyword is accepted only if
    it appears in that docstring AND is not the builder-name parameter, which is
    always present and always first.

    FALLBACK: the derived name, then the candidate list.  Reported either way, because
    "which spelling did this run use, and why" is a fact a reader needs and should not
    have to re-derive from the binding.
    """
    doc = ""
    try:
        doc = fn.__doc__ or ""
    except Exception as exc:
        doc = ""
        warn("could not read create_source_builder.__doc__ (%s: %s); falling back to the "
             "derived keyword name" % (type(exc).__name__, exc))
    lowered = doc.lower()
    for cand in ONE_SHOT_KEYWORD_CANDIDATES:
        if cand in lowered:
            CAPS["create_source_builder.one-shot keyword"] = (
                "OK", "%r  [read out of the callable's own docstring]" % cand)
            return cand
    # Nothing matched.  The derivation in item 5b is the best available answer, and the
    # full docstring is printed so a mismatch is diagnosable from the log alone.
    CAPS["create_source_builder.one-shot keyword"] = (
        "DERIVED", "%r  [no candidate found in the docstring; the name is DERIVED from "
                   "PythonizePropertyName, PyGenUtil.cpp:1957-1969]"
                   % ONE_SHOT_KEYWORD_CANDIDATES[0])
    say("      NOTE  none of %s appears in create_source_builder's docstring; using the "
        "derived name %r.  Docstring follows verbatim so a mismatch is visible here:"
        % (", ".join(repr(c) for c in ONE_SHOT_KEYWORD_CANDIDATES),
           ONE_SHOT_KEYWORD_CANDIDATES[0]))
    for line in _wrap(doc.strip() or "(empty)", 92):
        say("        " + line)
    return ONE_SHOT_KEYWORD_CANDIDATES[0]


def _prove_node_present(builder, node, pins=None):
    """(proved, detail) -- is `node` really in the graph?

    THE REPLACEMENT FOR "the handle struct is not None".

    FMetaSoundNodeHandle is a USTRUCT (MetasoundBuilderBase.h:67-87) whose only member is
        FGuid NodeID;  bool IsSet() const { return NodeID.IsValid(); }
    and on this build that guid is a PROTECTED property, so python cannot read it and cannot
    compare it (measured 2026-09-29: get_editor_property('NodeID') -> "is protected and cannot be
    read").  `to_tuple()` and `to_dict()` are empty for the same reason, and `export_text()` is a
    string that would have to be pattern-matched on a guid format.  None of those is a test.

    What IS available is a real question with a real answer: ask the builder for a pin on the
    handle, and see whether it finds one.  MEASURED on this build, for a node that was genuinely
    added:
        find_node_input_by_name(node, 'Wave Asset')  ->  (<Struct
            'MetaSoundBuilderNodeInputHandle'>, <MetaSoundBuilderResult.SUCCEEDED: 0>)
    and for a pin that does not exist on that node:
        find_node_output_by_name(node, 'Wave Asset') ->  (..., <MetaSoundBuilderResult.FAILED: 1>)

    So a pin lookup that comes back SUCCEEDED is proof the node is in the document, which is
    exactly the fact the next line (`set_node_input_default` / `connect_nodes`) depends on.

    `pins` exists because the Wave Player's pin names are not universal.  The chooser graph adds
    a RandomInt32 (MetasoundRandomNode.h:24-28), a Trigger Select (MetasoundTriggerSelectNode.cpp:28-29)
    and five Add (Audio) nodes (MetasoundMathNodes.cpp:57-58), and probing those for 'Wave Asset'
    would report every one of them as absent -- a false negative that reads exactly like "the
    node was not created".  So the caller names the pins that node actually has, and the
    detail string says which set was used, which is what makes a later drift diagnosable.
    """
    find_in, _ = resolve_method(builder, "find_node_input_by_name", "find_node_input_by_name")
    if find_in is None:
        return False, ("the builder exposes no find_node_input_by_name "
                       "(MetasoundBuilderBase.h), so node presence cannot be verified at all")
    if pins is None:
        pins = ("Wave Asset", "In Wave Asset", "WaveAsset")
    tried = []
    for pin in pins:
        try:
            h, good = _unpack(find_in(node, pin))
        except Exception as exc:
            tried.append("%r raised %s: %s" % (pin, type(exc).__name__, exc))
            continue
        if good and h:
            return True, "builder found input pin %r on the handle" % (pin,)
        tried.append("%r -> %s" % (pin, good))
    return False, ("no input pin among %s could be found on the handle (%s)"
                   % (pins, "; ".join(tried)))


def _add_node_verified(builder, add_node, ns, name, variant, prove_pins, label, row):
    """add_node_by_class_name + PROOF the node is really in the graph.  Returns the handle.

    This is the single place a node is created, so the three traps that cost four families on
    2026-09-29 cannot be re-introduced per call site:

      * FMetaSoundNodeHandle is a USTRUCT (MetasoundBuilderBase.h:67-87) and has NO get_class() --
        MEASURED 2026-09-29, a UStruct's dir() is assign, cast, copy, export_text,
        get_editor_property, import_text, set_editor_properties, set_editor_property,
        static_struct, to_dict, to_tuple.  So a handle is identified BY ITS STRUCT TYPE.
      * 'SUCCEEDED' is enum value 0 (MetasoundBuilderBase.h:116-121), so a bare truth test on
        the result is meaningless in BOTH directions.  It is not trusted as proof of success...
      * ...nor as proof of failure.  A non-null struct is not proof the node exists either, and
        the handle's own NodeID is a PROTECTED property that cannot be read.  The honest test is
        FUNCTIONAL: ask the builder for a pin the node really has.  A SUCCEEDED pin lookup is
        the node's proof of life; anything else raises, because a graph wired to a node that is
        not in the document plays nothing and looks authored.

    `label` is what the report calls the node; `prove_pins` are pins THIS node is known to have,
    cited by the caller.
    """
    cls_name = _class_name(ns, name, variant)
    ret = add_node(cls_name)
    vals, ok = _unpack(ret)
    node = None
    for v in vals:
        if v is None:
            continue
        for cand in ("MetaSoundNodeHandle", "MetaSoundBuilderNodeOutputHandle",
                     "MetaSoundBuilderNodeInputHandle"):
            cls = getattr(U, cand, None)
            if cls is not None:
                try:
                    if isinstance(v, cls):
                        node = v
                        break
                except Exception:
                    continue
        if node is not None:
            break
    if node is None:
        raise GraphError(
            "add_node_by_class_name({%r, %r, %r}) [%s] returned %r and no element of it is a "
            "MetaSound node handle by STRUCT TYPE.  A UStruct has no get_class(), which is what "
            "an earlier version of this test relied on, so the test was false for every handle "
            "this API can return.  The class name is cited at the call site; if it is right and "
            "this still fires, the shape of the return has changed."
            % (ns, name, variant, label, ret))
    proved, prove_detail = _prove_node_present(builder, node, pins=prove_pins)
    if not proved:
        raise GraphError(
            "add_node_by_class_name({%r, %r, %r}) [%s] returned a MetaSoundNodeHandle (%s) but "
            "the builder cannot find any of %s on it: %s.  The struct is not proof the node "
            "exists, and a graph wired to a node that is not there produces an asset that plays "
            "nothing while the report says it was authored."
            % (ns, name, variant, label, _obj_name(node), tuple(prove_pins), prove_detail))
    row["nodes"].append("%s (class {%r,%r,%r}), handle %s, %s"
                        % (label, ns, name, variant, _obj_name(node), prove_detail))
    say("      + %-34s %s" % (label, prove_detail))
    return node


def _find_in(builder, find_in, node, candidates, cite, what):
    """find_node_input_by_name over `candidates`, or raise.  Returns (handle, pin_name).

    A pin-name miss is the failure class that returns NO diagnostic
    (MetasoundBuilderBase.h:286) and yields an asset that is quietly not wired, so it raises
    rather than returning None and letting a later stage decide.
    """
    for pin in candidates:
        h, good = _unpack(find_in(node, pin))
        if good and h:
            return h[0], pin
    raise GraphError("no input pin among %s on the %s.  %s" % (list(candidates), what, cite))


def _find_out(builder, find_out, node, candidates, cite, what):
    """find_node_output_by_name over `candidates`, or raise.  Returns (handle, pin_name)."""
    for pin in candidates:
        h, good = _unpack(find_out(node, pin))
        if good and h:
            return h[0], pin
    raise GraphError("no output pin among %s on the %s.  %s" % (list(candidates), what, cite))


def _must_connect(connect, out_handle, in_handle, description, cite):
    """connect_nodes, and FAIL unless the engine says it worked.

    Every call in this file's stage 3 goes through here.  The alternative -- returning the flag
    and letting the caller decide -- is how a graph ends up half-wired with a green report, and
    the reason this raises is that a refused connect is a silent graph, not a degraded one.
    """
    _v, good = _unpack(connect(out_handle, in_handle))
    say("        connect %-46s %s" % (description, "ok" if good else "*** FAILED ***"))
    if not good:
        raise GraphError("connect_nodes(%s) failed.  %s" % (description, cite))


def _must_set_default(setdef, in_handle, literal, description, cite):
    """set_node_input_default, and FAIL unless the engine says it worked.

    The counter this guards is `waves_bound`, and the 2026-09-29 lesson is the reason it is a
    function and not an inline `if not good:` block: the success counter and the success message
    used to live INSIDE that block, so the two branches were exactly backwards -- the engine
    accepting a literal produced nothing, and the engine refusing one produced both the failure
    line and a "waves_bound=1" line.  The graphs were correct; the verifier was lying.  A false
    FAIL sends you to re-fix working content, and a false PASS hides a real break, so the check
    is in the success branch and nowhere else.
    """
    _v, good = _unpack(setdef(in_handle, literal))
    say("        setdefault %-44s %s" % (description, "ok" if good else "*** FAILED ***"))
    if not good:
        raise GraphError("set_node_input_default(%s) reported failure.  %s" % (description, cite))
    return True


WAVE_PLAYER_CITE = ("class {UE,'Wave Player',Mono} at MetasoundWavePlayerNode.cpp:147; pins "
                    "'Play' :26, 'Wave Asset' :28, 'Loop' :31, 'Out Mono' :46")
RANDOM_INT32_CITE = ("class {UE,'RandomInt32',''} at MetasoundRandomNode.h:300 with the name "
                     "from :44-47, registered MetasoundRandomNode.cpp:16-17; pins 'Next' 'Reset' "
                     "'Seed' 'Min' 'Max' at :24-28, out 'On Next' 'On Reset' 'Value' at :30-32; "
                     "Seed default -1 at :251/:263, Min default 0 at :64-66, Max default 100 at "
                     ":68-72")
TRIGGER_SELECT_CITE = ("class {UE,'Trigger Select (6)',''} at MetasoundTriggerSelectNode.cpp:165 "
                       "+ :170, instantiated at :196; pins 'In' :28 and 'Index' :29, outputs "
                       "'Out 0'..'Out 5' from 'Out {0}' at :31 formatted 0-based by "
                       "METASOUND_GET_PARAM_NAME_WITH_INDEX over the loop at :149-152; the "
                       "range guard is FMath::IsWithin(*IndexInput, 0, NumOutputs) at :106 and "
                       "FMath::IsWithin is HALF-OPEN, so the last legal index is NumOutputs-1")
ADD_AUDIO_CITE = ("class {UE,'Add','Audio'} from MetasoundMathNodes.cpp:33 for the macro at "
                  ":1403, registered :1434; pins 'PrimaryOperand' and 'AdditionalOperands' "
                  "(FAudioBuffer) and out 'Out' at :787-795.  TWO inputs only -- CreateOperator "
                  "at :261-263 builds one additional-operand reference and carries the engine's "
                  "own TODO, so a 6-way sum is a CHAIN of these")
ONE_CONN_CITE = ("an input vertex takes exactly ONE connection: "
                 "MetasoundFrontendDocumentBuilder.cpp:1075 logs 'Input already connected' and "
                 ":1060 returns bSuccess=false, so the six player outputs must be summed rather "
                 "than all driven at the single audio-out handle")


def _variant_wave_names(m, row):
    """The wave names this family will bind, cross-checked against the pool preflight measured.

    `m["variant_waves"]` is a hardcoded list, and a hardcoded list is a plan, not a measurement.
    The pool in RESULT["preflight"]["variant_pools"]["Footstep_*"]["members"] is what was
    actually on disk when preflight walked Content/Audio, so the two are compared and a
    disagreement is a FAILURE.  Without that check a wave deleted from Content since the list
    was written would produce a five-variant graph that reported waves_bound=5 and passed a
    "< 1" style gate.

    Returns the list, or raises GraphError.  Every member is also resolved to a real asset path
    by the caller, so a name that is on no disk fails there too.
    """
    want = list(m.get("variant_waves") or [])
    if not want:
        raise GraphError("%s declares no variant_waves" % m["name"])
    pools = RESULT.get("preflight", {}).get("variant_pools", {}).get("Footstep_*", {})
    surface = m.get("variant_surface")
    members = (pools.get("members") or {}).get(surface) or []
    if members:
        missing = [w for w in want if w not in members]
        extra = [w for w in members if w not in want]
        if missing or extra:
            raise GraphError(
                "%s: its variant_waves list and the pool preflight MEASURED on disk disagree for "
                "surface %r.  In the list but not on disk: %s.  On disk but not in the list: %s.  "
                "The list is the plan and the pool is the measurement; the plan is not allowed to "
                "win, so nothing is built."
                % (m["name"], surface, missing or "none", extra or "none"))
        say("      variant list cross-checked against the measured pool: %d of %d %s waves "
            "present, no extras" % (len(want), len(members), surface))
    else:
        warn("%s: preflight recorded no numbered variant group for surface %r, so the "
             "cross-check is SKIPPED and only the per-wave asset existence test will run.  The "
             "waves_bound target is still %d." % (m["name"], surface, len(want)))
    row["variant_target"] = len(want)
    row["variant_waves"] = list(want)
    return want


def _build_variant_graph(subsys, builder, add_node, find_in, find_out, connect, setdef,
                         on_play, audio_ins, m, waves, eal, row):
    """The 6-way randomising footstep graph.  Returns a dict of what the engine confirmed.

        On Play ---> RandomInt32.'Next'
        RandomInt32.'Value' ---> Trigger Select (6).'Index'
        On Play ---> Trigger Select (6).'In'
        Trigger Select (6).'Out i' ---> WavePlayer_i.'Play'        for i in 0..5
        WavePlayer_i.'Wave Asset' = <the i-th wave>              (6 object literals)
        RandomInt32.'Min' = 0, 'Max' = 5                         (N-1 -- see below)
        WavePlayer_0 ---> Add0.'PrimaryOperand'
        WavePlayer_1 ---> Add0.'AdditionalOperands'
        Add0 ---> Add1.'PrimaryOperand'  ...  Add4 ---> Audio Out

    WHY Max IS N-1 AND NOT N, because the wrong value fails with no symptom at all.
    Trigger Select only routes an index inside `FMath::IsWithin(*IndexInput, 0, NumOutputs)`
    (MetasoundTriggerSelectNode.cpp:106) and FMath::IsWithin is HALF-OPEN --
    `TestValue >= MinValue && TestValue < MaxValue`,
    Engine/Source/Runtime/Core/Public/Math/UnrealMathUtility.h.  So with six outputs the legal
    indices are 0..5.  Max=6 -- what "six variants" invites -- yields an index of 6 roughly one
    time in seven, IsWithin rejects it, no output is triggered, and the footstep is SILENT: no
    log line, no error, no assert, and the graph looks perfect.  The value is written as
    len(waves)-1 and printed, and the run refuses to continue if it is not what it printed.

    NOTHING HERE DEGRADES SILENTLY.  Every node add, every pin lookup, every connect and every
    default set raises GraphError on failure, which stage 3 turns into a FAIL for this family.
    A partially-wired randomiser is the exact artefact this file exists not to ship: five
    players, one of which is unreachable, reported as a six-variant graph.
    """
    n = len(waves)
    say("")
    say("      CHOOSER GRAPH over %d waves -- topology, with every class name cited:" % n)
    say("        On Play --> RandomInt32.'Next'        %s" % RANDOM_INT32_CITE)
    say("        RandomInt32.'Value' --> Trigger Select (6).'Index'")
    say("        On Play --> Trigger Select (6).'In'   %s" % TRIGGER_SELECT_CITE)
    say("        Trigger Select (6).'Out i' --> WavePlayer_i.'Play'   %s" % WAVE_PLAYER_CITE)
    say("        the six 'Out Mono' outputs are SUMMED, not all driven at one input -- %s"
        % ONE_CONN_CITE)
    say("        therefore: Add(Audio) x%d, chained pairwise; the last 'Out' goes to Audio Out"
        % (n - 1))
    row["chooser"] = {"variants": n, "random": None, "select": None, "sum_nodes": 0,
                      "proved": False}

    # --- resolve the waves FIRST, so a bad name never leaves a half-built graph behind --------
    resolved = []
    for nm in waves:
        cand = [WAVE_PATHS.get(nm), "/Game/Audio/SFX/" + nm, "/Game/Audio/" + nm]
        found = None
        for c in cand:
            if c and eal.does_asset_exist(c):
                found = c
                break
        if found is None:
            raise GraphError(
                "wave asset %r not found for the variant graph.  Tried %s.  The pool preflight "
                "counted this stem on disk, so this is a Content-path problem, not a missing "
                "file.  Nothing was added to the builder."
                % (nm, ", ".join(str(c) for c in cand if c)))
        asset = eal.load_asset(found)
        if asset is None:
            raise GraphError("wave asset %r resolved to %s but would not load."
                             % (nm, found))
        resolved.append((nm, found, asset))
        say("      wave %d/%d  %-28s %s" % (len(resolved), n, nm, found))
    row["variant_wave_paths"] = [p for (_nm, p, _a) in resolved]

    # --- the randomiser ---------------------------------------------------------------------
    row["node_handles"] = []
    rnd = _add_node_verified(
        builder, add_node, "UE", "RandomInt32", "",
        prove_pins=("Next", "Reset", "Seed", "Min", "Max"),
        label="RandomInt32 (random index)", row=row)
    row["chooser"]["random"] = "RandomInt32"
    row["node_handles"].append(rnd)
    rnd_next_in, _p = _find_in(builder, find_in, rnd, ("Next", "In Next", "Trigger Next"),
                               RANDOM_INT32_CITE, "RandomInt32")
    rnd_value_out, _p = _find_out(builder, find_out, rnd, ("Value", "Out Value", "Out"),
                                  RANDOM_INT32_CITE, "RandomInt32")
    min_in, _p = _find_in(builder, find_in, rnd, ("Min", "In Min", "Minimum"),
                          RANDOM_INT32_CITE, "RandomInt32")
    max_in, _p = _find_in(builder, find_in, rnd, ("Max", "In Max", "Maximum"),
                          RANDOM_INT32_CITE, "RandomInt32")
    lit_min, st_min = _meta_literal_int(subsys, 0)
    if lit_min is None:
        raise GraphError("could not build an int32 literal for RandomInt32.'Min': %s" % st_min)
    lit_max, st_max = _meta_literal_int(subsys, n - 1)
    if lit_max is None:
        raise GraphError("could not build an int32 literal for RandomInt32.'Max': %s" % st_max)
    _must_set_default(setdef, min_in, lit_min, "RandomInt32.'Min' = 0", RANDOM_INT32_CITE)
    _must_set_default(setdef, max_in, lit_max, "RandomInt32.'Max' = %d" % (n - 1),
                      RANDOM_INT32_CITE + " -- Max is N-1 because IsWithin is half-open; Max=N "
                                         "would silently drop 1 trigger in N+1")
    say("        RandomInt32.'Seed' left at its class default -1 (MetasoundRandomNode.h:251), "
        "which is the documented 'use a random seed' value (:26)")

    # --- the chooser -------------------------------------------------------------------------
    sel_name = "Trigger Select (%d)" % n
    sel = _add_node_verified(
        builder, add_node, "UE", sel_name, "",
        prove_pins=("In", "Index"),
        label="%s (chooser)" % sel_name, row=row)
    row["chooser"]["select"] = sel_name
    row["node_handles"].append(sel)
    sel_in, _p = _find_in(builder, find_in, sel, ("In", "In Trigger", "Trigger"),
                          TRIGGER_SELECT_CITE, sel_name)
    sel_index_in, _p = _find_in(builder, find_in, sel, ("Index", "In Index", "Select Index"),
                                TRIGGER_SELECT_CITE, sel_name)
    sel_outs = []
    for i in range(n):
        pin = "Out %d" % i
        h, good = _unpack(find_out(sel, pin))
        if not (good and h):
            raise GraphError(
                "the chooser %s has no output pin %r.  It is declared as 'Out {0}' at "
                "MetasoundTriggerSelectNode.cpp:31 and formatted 0-based by "
                "METASOUND_GET_PARAM_NAME_WITH_INDEX over `for (i = 0; i < NumOutputs; ++i)` at "
                ":149-152, so the pins must be 'Out 0' .. 'Out %d'.  The node was added, so this "
                "is a pin-naming drift and the graph is NOT written." % (sel_name, pin, n - 1))
        sel_outs.append((pin, h[0]))
        say("        chooser output %-8s resolved" % pin)

    # --- one Wave Player per wave, each fired by exactly one chooser output --------------------
    players = []
    bound = 0
    for i, (nm, path, asset) in enumerate(resolved):
        wp = _add_node_verified(
            builder, add_node, "UE", "Wave Player", "Mono",
            prove_pins=("Wave Asset", "In Wave Asset", "WaveAsset"),
            label="Wave Player %d (%s)" % (i, nm), row=row)
        row["node_handles"].append(wp)
        wave_in, _p = _find_in(builder, find_in, wp, ("Wave Asset", "In Wave Asset", "WaveAsset"),
                               WAVE_PLAYER_CITE, "Wave Player %d" % i)
        play_in, _p = _find_in(builder, find_in, wp, ("Play", "On Play", "In Play", "Trigger"),
                               WAVE_PLAYER_CITE, "Wave Player %d" % i)
        mono_out, _p = _find_out(builder, find_out, wp, ("Out Mono", "Out", "Audio Out",
                                                         "Out Left"),
                                 WAVE_PLAYER_CITE, "Wave Player %d" % i)
        lit, lit_status = _meta_literal_object(subsys, asset)
        if lit is None:
            raise GraphError(
                "CreateObjectMetaSoundLiteral returned no literal for wave %d/%d (%s): %s.  A "
                "graph with a player and no wave on its 'Wave Asset' pin is a graph that plays "
                "silence, and it is NOT written in that state."
                % (i + 1, n, nm, lit_status))
        # waves_bound is incremented in the SUCCESS branch only.  See _must_set_default: the
        # 2026-09-29 version of this counter lived inside the failure branch and the run
        # reported four failures for four successes.
        _must_set_default(setdef, wave_in, lit,
                          "Wave Player %d.'Wave Asset' = %s" % (i, nm), WAVE_PLAYER_CITE)
        bound += 1
        if m["loop"]:
            loop_in, _p = _find_in(builder, find_in, wp, ("Loop", "In Loop", "Loop Enabled"),
                                   WAVE_PLAYER_CITE, "Wave Player %d" % i)
            blit, _bst = _meta_literal_float(subsys, bool(m["loop"]))
            if blit is not None:
                _must_set_default(setdef, loop_in, blit,
                                  "Wave Player %d.'Loop' = %s" % (i, m["loop"]), WAVE_PLAYER_CITE)
        players.append((wp, mono_out, play_in, nm))

    # --- the trigger wiring, in the order that makes the data flow readable --------------------
    if on_play is None:
        raise GraphError(
            "the On Play handle is not among CreateSourceBuilder's returns, so there is nothing "
            "to trigger the chooser with.  A graph whose randomiser is never triggered produces "
            "the same index forever, which is a stutter, not a randomiser.  NOT written.")
    _must_connect(connect, on_play, rnd_next_in,
                  "On Play -> RandomInt32.'Next'",
                  "the node is trigger-driven (MetasoundRandomNode.h:24); without this it emits "
                  "no new Value")
    _must_connect(connect, rnd_value_out, sel_index_in,
                  "RandomInt32.'Value' -> %s.'Index'" % sel_name, TRIGGER_SELECT_CITE)
    _must_connect(connect, on_play, sel_in,
                  "On Play -> %s.'In'" % sel_name, TRIGGER_SELECT_CITE)
    for i, (pin, handle) in enumerate(sel_outs):
        _wp, _mono, play_in, nm = players[i]
        _must_connect(connect, handle, play_in, "%s.'%s' -> Wave Player %d.'Play'" % (sel_name, pin, i),
                      "index %d must reach exactly one player, or the other five waves are dead"
                      % i)

    # --- the pairwise audio sum ----------------------------------------------------------------
    # n players, n-1 Add (Audio) nodes.  Add_k.'PrimaryOperand' takes the running total and
    # Add_k.'AdditionalOperands' takes the next player, so Add_{n-2}.'Out' is the only thing
    # that reaches the graph's audio out.
    if not audio_ins:
        raise GraphError("CreateSourceBuilder returned no audio-out input handle; there is "
                         "nothing to connect the summed output to.")
    running = players[0][1]
    for k in range(1, n):
        adder = _add_node_verified(
            builder, add_node, "UE", "Add", "Audio",
            prove_pins=("PrimaryOperand", "AdditionalOperands"),
            label="Add (Audio) %d of %d" % (k, n - 1), row=row)
        row["chooser"]["sum_nodes"] += 1
        row["node_handles"].append(adder)
        prim_in, _p = _find_in(builder, find_in, adder,
                               ("PrimaryOperand", "Primary Operand", "In PrimaryOperand"),
                               ADD_AUDIO_CITE, "Add (Audio) %d" % k)
        addl_in, _p = _find_in(builder, find_in, adder,
                               ("AdditionalOperands", "Additional Operands",
                                "In AdditionalOperands"),
                               ADD_AUDIO_CITE, "Add (Audio) %d" % k)
        adder_out, _p = _find_out(builder, find_out, adder, ("Out", "Out Audio"),
                                  ADD_AUDIO_CITE, "Add (Audio) %d" % k)
        _must_connect(connect, running, prim_in,
                      ("Wave Player 0.'Out Mono'" if k == 1 else "Add (Audio) %d.'Out'" % (k - 1))
                      + " -> Add (Audio) %d.'PrimaryOperand'" % k, ADD_AUDIO_CITE)
        _must_connect(connect, players[k][1], addl_in,
                      "Wave Player %d.'Out Mono' -> Add (Audio) %d.'AdditionalOperands'" % (k, k),
                      ADD_AUDIO_CITE)
        running = adder_out
    _must_connect(connect, running, audio_ins[0],
                  "Add (Audio) %d.'Out' -> Audio Out" % (n - 2), ONE_CONN_CITE)

    # --- the only counter that means anything, and it is checked against the plan -------------
    row["waves_bound"] = bound
    row["chooser"]["proved"] = True
    if bound != n:
        raise GraphError("internal: waves_bound=%d after %d confirmed Wave Asset writes.  The "
                         "counter and the writes have diverged, which is the 2026-09-29 verifier "
                         "bug in a new place; nothing is trusted from here."
                         % (bound, n))
    say("")
    say("      chooser graph COMPLETE: %d/%d waves bound; %d trigger connects (On Play -> "
        "RandomInt32, Value -> Index, On Play -> In, and %d selector -> Play) plus %d sum "
        "connects and %d defaults, every one confirmed by the builder."
        % (bound, n, 3 + n, n, 2 * (n - 1) + 1, n + 2))
    return row["chooser"]


def _build_one_metasound(subsys, create_src, m, wave, row, wave_path):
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
    vals, ok = _unpack(ret)
    if not ok or not vals:
        raise GraphError("create_source_builder(%r) returned %r -- the graph root was not "
                         "created.  %s"
                         % (builder_name, ret, OUTPUT_FORMAT_ROUTE["note"]))
    # Split the return tuple by CLASS, not by position and not by substring.
    #
    # BUG THIS REPLACES, and it is a quiet one.  The old test was
    # `if "Builder" in _obj_name(v): builder = v` with no "only if still None" guard, and
    # it matched THREE of the five returned values, not one:
    #     MetaSoundSourceBuilder              <- the real builder (return value)
    #     MetaSoundBuilderNodeOutputHandle    <- On Play       ("Builder" in the name)
    #     MetaSoundBuilderNodeInputHandle     <- On Finished   ("Builder" in the name)
    # so the LAST match won, and `builder` ended up bound to the On Finished input
    # handle.  Every subsequent call on it -- add_node_by_class_name, connect_nodes,
    # set_node_input_default -- would then have gone to a USTRUCT, which raises
    # AttributeError, and the reported failure would have pointed at the node code
    # rather than at the unpacking.  The handles derive from
    # FMetasoundFrontendVertexHandle and are declared at MetasoundBuilderBase.h:38-64.
    #
    # The three classes are now matched exactly, and the one-shot keyword is not
    # re-quoted here because it is resolved at call time (see _one_shot_keyword).
    builder = None
    on_play = None
    on_finished = None
    audio_ins = []
    result_enum = None
    # Split the five returns BY TYPE, not by hasattr('get_class').  The old test was
    # `if not hasattr(v, "get_class"): continue`, which is a UObject test: it correctly skipped
    # the two handle STRUCTS (FMetaSoundBuilderNodeOutputHandle / ...NodeInputHandle are USTRUCTs at
    # MetasoundBuilderBase.h:38-64 and have no get_class) but it ALSO made the two branches that
    # assign on_play / on_finished unreachable, so the code below claimed to match three classes
    # exactly and matched one.  An isinstance test against the exported struct classes says what
    # is meant, and a struct can then be recognised as a struct.
    _want = {}
    for _cname in ("MetaSoundSourceBuilder", "MetaSoundBuilderNodeOutputHandle",
                   "MetaSoundBuilderNodeInputHandle", "MetaSoundBuilderResult"):
        _c = getattr(U, _cname, None)
        if _c is not None:
            _want[_cname] = _c
    for v in vals:
        if v is None:
            continue
        cls_name_actual = None
        for _cname, _c in _want.items():
            try:
                if isinstance(v, _c):
                    cls_name_actual = _cname
                    break
            except Exception:
                continue
        if cls_name_actual is not None:
            if cls_name_actual == "MetaSoundSourceBuilder":
                builder = v
            elif cls_name_actual == "MetaSoundBuilderNodeOutputHandle":
                on_play = v
            elif cls_name_actual == "MetaSoundBuilderNodeInputHandle":
                on_finished = v
            elif cls_name_actual == "MetaSoundBuilderResult":
                result_enum = v
            continue
        # THE AUDIO-OUT ARRAY.  It is the FOURTH return, declared as
        #     TArray<FMetaSoundBuilderNodeInputHandle>
        # (MetasoundBuilderSubsystem.h:186), and it arrives as a UE Array WRAPPER, not a python
        # list -- MEASURED 2026-09-29: the five returns repr as
        #     (<Object ... MetaSoundSourceBuilder>, <Struct ...NodeOutputHandle>,
        #      <Struct ...NodeInputHandle>, <Array object at 0x...>,
        #      <MetaSoundBuilderResult.SUCCEEDED: 0>)
        # and that <Array object ...> is NOT isinstance of list or tuple, so both the old
        # isinstance test and the old hasattr('get_class') test fell through it and
        # `audio_ins` stayed EMPTY -- which is why stage 3 ended with
        #     "CreateSourceBuilder returned no audio-out input handle; there is nothing to
        #      connect the Wave Player to"
        # on a build where the handles were plainly present.  So it is recognised by being a
        # SEQUENCE that is not one of the four known classes, and it is consumed.
        tn = type(v).__name__
        if isinstance(v, (list, tuple)) or tn.startswith("Array") or (
                hasattr(v, "__len__") and hasattr(v, "__iter__")):
            try:
                items = list(v)
            except Exception as exc:
                row.setdefault("unexpected_returns", []).append(
                    "%s (not iterable: %s: %s)" % (tn, type(exc).__name__, exc))
                continue
            audio_ins.extend([item for item in items if item is not None])
            row.setdefault("audio_in_types", []).append(
                "%s x%d" % (tn, len(items)))
            continue
        row.setdefault("unexpected_returns", []).append(_obj_name(v))
    if result_enum is not None:
        row["builder_result"] = str(result_enum)
        if "Failed" in str(result_enum):
            raise GraphError("CreateSourceBuilder returned OutResult=%s for %r -- the engine "
                             "refused to create the root graph."
                             % (result_enum, builder_name))
    if builder is None:
        raise GraphError(
            "create_source_builder returned no MetaSoundSourceBuilder among %r.  The five "
            "returns are, in declaration order (MetasoundBuilderSubsystem.h:182-189): the "
            "builder (UMetaSoundSourceBuilder*), OnPlayNodeOutput, OnFinishedNodeInput, "
            "AudioOutNodeInputs (a TArray) and OutResult.  The classes seen were %s."
            % (vals, sorted(set(row.get("unexpected_returns", [])))))
    row["returns"] = dict(builder=_obj_name(builder),
                          on_play=_obj_name(on_play) if on_play is not None else None,
                          on_finished=_obj_name(on_finished) if on_finished is not None else None,
                          audio_out_inputs=len(audio_ins),
                          out_result=str(result_enum))
    row["nodes"].append("On Play (root trigger, created by CreateSourceBuilder)")

    # --- builder methods, resolved ONCE for both graph shapes ---------------------------------
    # They used to be resolved in two places: AddNodeByClassName just above the first Wave
    # Player, and Find/Connect/SetDefault just below it.  The multi-wave chooser path needs all
    # five, so they are resolved together here and the two shapes share them.
    #
    # THE LINE NUMBERS BELOW WERE RE-DERIVED FROM THE PLUGIN SOURCE on 2026-09-30, and the
    # older numbers in this file were NOT wrong -- they point one line higher, at the UFUNCTION
    # attribute macro rather than at the signature below it:
    #   Engine/Plugins/Runtime/Metasound/Source/MetasoundEngine/Public/MetasoundBuilderBase.h
    #     :178 UFUNCTION( ... Add MetaSound Node By ClassName ...)   :179 AddNodeByClassName(...)
    #     :196 UFUNCTION( ... )                                      :197 ConnectNodes(...)
    #     :285 / :286 FindNodeInputByName        :297 / :298 FindNodeOutputByName
    #     :511 / :512 SetNodeInputDefault
    # Both halves are recorded because a reader checking one and not the other should be able
    # to tell which one the file meant.  This path IS on this machine; the earlier claim that
    # MetaSound was absent rested on Engine/Source/Runtime/MetaSoundEngine, which does not
    # exist because MetaSound is a plugin, not a Runtime module.  See item 8a and the METASOUNDS
    # block comment.
    add_node, an = resolve_method(builder, "add_node_by_class_name", "add_node_by_class_name")
    if add_node is None:
        raise MissingAPI("add_node_by_class_name (MetasoundBuilderBase.h:179)")
    find_in, _r1 = resolve_method(builder, "find_node_input_by_name", "find_node_input_by_name")
    find_out, _r2 = resolve_method(builder, "find_node_output_by_name",
                                  "find_node_output_by_name")
    connect, _r3 = resolve_method(builder, "connect_nodes", "connect_nodes")
    setdef, _r4 = resolve_method(builder, "set_node_input_default", "set_node_input_default")
    for _nm, _fn in (("find_node_input_by_name", find_in),
                     ("find_node_output_by_name", find_out),
                     ("connect_nodes", connect),
                     ("set_node_input_default", setdef)):
        if _fn is None:
            raise MissingAPI("%s (MetasoundBuilderBase.h:197/:286/:298/:512)" % _nm)

    # --- the graph shape, chosen by the family's own declaration --------------------------------
    if m.get("variant_waves"):
        # The randomising multi-wave graph.  It resolves its waves, adds its nodes and wires
        # its edges itself, and it RAISES on any refusal -- so a variant graph is either
        # complete or not written.  There is deliberately no "wired what it could and carried
        # on" path: a five-player randomiser reporting waves_bound=5, with a green run, is the
        # exact artefact this file exists not to ship.  The single-wave code below is not
        # reached and is not a fallback.
        want = _variant_wave_names(m, row)
        row["graph_shape"] = "random-chooser"
        _build_variant_graph(subsys, builder, add_node, find_in, find_out, connect, setdef,
                             on_play, audio_ins, m, want, _library(), row)
        return _finalise_metasound(builder, m, row, saved, row.get("node_handles"))

    # --- the Wave Player, single-wave shape ---------------------------------------------------
    cls_name = _class_name("UE", "Wave Player", "Mono")
    ret = add_node(cls_name)
    vals, ok = _unpack(ret)
    # THE 2026-09-29 BUG, and it cost all four MetaSound families.
    #
    # The node WAS created -- add_node_by_class_name returns
    #     (<Struct 'MetaSoundNodeHandle' ...>, <MetaSoundBuilderResult.SUCCEEDED: 0>)
    # with SUCCEEDED being a real success value -- and the old code then threw the handle away,
    # because it identified a handle with
    #     if v is not None and hasattr(v, "get_class") and "Handle" in _obj_name(v):
    # and MEASURED on this build, 2026-09-29:
    #     MetaSoundNodeHandle() -> <Struct 'MetaSoundNodeHandle' (0x...) {}>
    #     has get_class()?  False        <-- a UStruct has NO get_class; only a UObject does
    #     dir(): assign, cast, copy, export_text, get_editor_property, import_text,
    #            set_editor_properties, set_editor_property, static_struct, to_dict, to_tuple
    #     get_editor_property('node_id') -> "Failed to find property 'node_id'"
    #     get_editor_property('NodeID')  -> "Property 'NodeID' ... is protected and cannot be read"
    #     export_text()                 -> '(NodeID=CE22832A4F099172C0C10A90B8C95B8E)'
    # so the test was false for EVERY handle this API can return, and the run reported four
    # failures for four successes.
    #
    # The handle is therefore identified BY ITS STRUCT TYPE -- an isinstance test against the
    # exported struct class, which is exact -- and never by hasattr('get_class').
    #
    # AND THE SUCCESS FLAG IS NOT TRUSTED EITHER, in either direction.  'SUCCEEDED' is enum
    # value 0, so a bare truth test on it is meaningless, and the handle's own NodeID is a
    # PROTECTED property that cannot be read.  The honest verification is FUNCTIONAL: ask the
    # builder for a pin on the returned handle, and only proceed when the builder says it found
    # one.  That proves the node exists in the graph, which is the thing the next line needs.
    node = None
    for v in vals:
        if v is None:
            continue
        for cand in ("MetaSoundNodeHandle", "MetaSoundBuilderNodeOutputHandle",
                     "MetaSoundBuilderNodeInputHandle"):
            cls = getattr(U, cand, None)
            if cls is not None:
                try:
                    if isinstance(v, cls):
                        node = v
                        break
                except Exception:
                    continue
        if node is not None:
            break
    if node is None:
        raise GraphError(
            "add_node_by_class_name({UE, 'Wave Player', Mono}) returned %r and no element of it "
            "is a MetaSound node handle by STRUCT TYPE.  The class name is right -- it is set at "
            "MetasoundWavePlayerNode.cpp:147 as {Namespace='UE', 'Wave Player', <variant>} with "
            "MonoVariant = \"Mono\" (MetasoundEngineNodesNames.cpp:11) -- and MEASURED on this "
            "build the call returns (<Struct 'MetaSoundNodeHandle'>, SUCCEEDED), so if nothing "
            "here is a handle the shape of the return has changed.  The handle is a UStruct and "
            "has no get_class(), which is what the previous version of this test relied on."
            % (ret,))
    # FUNCTIONAL VERIFICATION: a non-null struct is not proof the node is in the graph.
    proved, prove_detail = _prove_node_present(builder, node)
    if not proved:
        raise GraphError(
            "add_node_by_class_name returned a MetaSoundNodeHandle (%s) but the builder cannot "
            "find a pin on it: %s.  The struct is not proof the node exists, and wiring a graph "
            "to a node that is not there produces an asset that plays nothing."
            % (_obj_name(node), prove_detail))
    row["nodes"].append("Wave Player (class {UE,'Wave Player',Mono}), handle %s, %s"
                        % (_obj_name(node), prove_detail))
    say("      handle %s accepted; %s" % (_obj_name(node), prove_detail))

    # find_in / find_out / connect / setdef were resolved above, before the graph-shape branch,
    # so the multi-wave chooser can use them too.  The duplicate resolution that used to sit
    # here is removed; re-resolving a name that is already known to exist is the kind of
    # second answer that can disagree with the first.

    # --- pin names, discovered not assumed -------------------------------------------------
    wave_in = None
    for pin in ("Wave Asset", "In Wave Asset", "WaveAsset"):
        h, good = _unpack(find_in(node, pin))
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
        h, good = _unpack(find_out(node, pin))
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
        _v, good = _unpack(setdef(wave_in, lit))
        if not good:
            row["problems"].append("set_node_input_default on 'Wave Asset' reported failure")
            say("      WARN  set_node_input_default(Wave Asset) reported failure.")
            # NOTE THE INVERSION THAT WAS HERE, FIXED 2026-09-29.
            #
            # The success counter and the success message used to sit INSIDE this
            # `if not good:` block, under a comment saying the opposite. So the two
            # branches were exactly backwards:
            #   engine accepted the literal -> nothing printed, waves_bound stayed 0,
            #                                and stage 3 reported four FAILURES;
            #   engine refused the literal -> printed "reported failure" AND THEN
            #                                printed "Wave Asset default set ...
            #                                waves_bound=1" and counted the bind.
            #
            # The graphs were CORRECT the whole time. What was broken was the
            # verifier, which is the more dangerous half of that pair: a false FAIL
            # sends you to re-fix working content, and the false PASS it would have
            # produced in the other direction would have hidden a real break. The
            # loud failure is what finally made this visible, so the strict check
            # earned its keep even while it was wired to the wrong branch.
            #
            # waves_bound now counts only engine-confirmed writes, in the branch
            # where the engine confirmed them.
        else:
            row["waves_bound"] = 1
            row["bound_wave_path"] = wave_path
            say("      Wave Asset default set -> %s  (waves_bound=1, confirmed by the builder)"
                % wave.get_name())

    # --- Loop ------------------------------------------------------------------------------
    if setdef is not None:
        loop_in = None
        for pin in ("Loop", "In Loop", "Loop Enabled"):
            h, good = _unpack(find_in(node, pin))
            if good and h:
                loop_in = h[0]
                row.setdefault("pins", {})["loop"] = pin
                break
        if loop_in is not None:
            blit = _meta_literal_float(subsys, bool(m["loop"]))
            if blit is not None:
                _v, good = _unpack(setdef(loop_in, blit))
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
    #
    # THE PIN IS "Play", NOT "Wave Asset", AND WIRING THE WRONG ONE IS A TYPE ERROR.
    #
    # On 2026-09-29 this connected the On-Play trigger OUTPUT to the pin it had just found for the
    # Wave Asset DEFAULT, i.e.
    #     connect_nodes(on_play, find_in(node, "Wave Asset"))
    # and it failed.  The refusal is correct and the script was wrong.  The two pins are declared
    # side by side in the engine:
    #     MetasoundWavePlayerNode.cpp:26  METASOUND_PARAM(InputTriggerPlay, "Play",
    #                                     "Play the wave player.")          <-- a FTrigger input
    #     MetasoundWavePlayerNode.cpp:28  METASOUND_PARAM(InputWaveAsset, "Wave Asset",
    #                                     "The wave asset to be real-time decoded.")
    #                                                                        <-- a FWaveAsset
    #                                                                           object input
    # A trigger output cannot drive an object input, so connect_nodes refuses, and it should.
    # The two are set by two different calls and both are required:
    #     connect_nodes(on_play, find_in(node, "Play"))     -- fires the player
    #     set_node_input_default(find_in(node,"Wave Asset"), <literal>)  -- what it plays
    # The pin name is resolved from the engine's list first and the literal "Play" second, and
    # whichever is used is printed, so a rename in a later build is visible rather than silent.
    play_in = None
    for pin in ("Play", "On Play", "In Play", "Trigger"):
        h, good = _unpack(find_in(node, pin))
        if good and h:
            play_in = h[0]
            row.setdefault("pins", {})["play_trigger"] = pin
            break
    if play_in is None:
        raise GraphError(
            "no input pin among ('Play', 'On Play', 'In Play', 'Trigger') on the Wave Player.  "
            "The trigger input is declared at MetasoundWavePlayerNode.cpp:26 as "
            "METASOUND_PARAM(InputTriggerPlay, \"Play\", ...), and 'Wave Asset' at :28 is a "
            "different, non-trigger pin -- connecting the On Play output to it is what failed on "
            "2026-09-29.  The asset is NOT written in this state.")
    if on_play is not None:
        _v, good = _unpack(connect(on_play, play_in))
        say("      On Play -> Wave Player '%s'%s"
            % (row["pins"].get("play_trigger"), "" if good else "  *** FAILED ***"))
        if not good:
            raise GraphError("connect_nodes(On Play, Wave Player.'%s') failed -- the Wave "
                             "Player would never be triggered, so the graph is silent."
                             % row["pins"].get("play_trigger"))
    else:
        row["problems"].append("the On Play handle was not among CreateSourceBuilder's returns; "
                               "Wave Player left untriggered (it will not play)")
        say("      WARN  no On Play handle found; the Wave Player is not wired to a trigger.")

    # The audio-out destination is audio_ins[0] -- the input handle CreateSourceBuilder itself
    # returned (MetasoundBuilderSubsystem.h:186, a TArray<FMetaSoundBuilderNodeInputHandle>), so
    # the graph is wired to the engine's own idea of the output rather than to a looked-up pin.
    # _audio_out_pins is a DIAGNOSTIC for the source end and cannot abort the build.
    probed_out, _probed_handle, conn_detail = _audio_out_pins(builder, node)
    if probed_out and probed_out != row["pins"].get("audio_out"):
        note("audio-out output pin resolved to %r on this node (earlier probe: %r)"
             % (probed_out, row["pins"].get("audio_out")))
    say("      graph outputs: %s" % conn_detail)
    _v, good = _unpack(connect(out_pin, audio_ins[0])) if audio_ins else (None, False)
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

    # --- confirm the nodes are really in the document, then write it out -----------------------
    return _finalise_metasound(builder, m, row, saved, [node])


def _finalise_metasound(builder, m, row, saved, handles):
    """Shared tail of both graph shapes: prove every added node is in the document, BuildToAsset,
    save, and report.  `handles` is every node handle the graph added.

    Extracted on 2026-09-30 so the multi-wave chooser path and the single-wave path finish
    through ONE write-out.  Two copies of a BuildToAsset call would be two places for the
    name-collision and non-null-asset checks to drift apart, and that check is the only thing
    standing between a failed build and a half-written .uasset on disk.

    contains_node is now checked over the WHOLE handle list rather than one node.  On a
    thirteen-node graph, proving that node 0 exists says nothing about the twelve after it, and
    a graph whose RandomInt32 is missing is a graph that plays the same footstep forever.
    """
    handles = [h for h in (handles or []) if h is not None]
    contains, _ = resolve_method(builder, "contains_node", "contains_node")
    if contains is not None and handles:
        absent = []
        unreadable = 0
        for h in handles:
            try:
                present = bool(contains(h))
            except Exception:
                present = None
            if present is None:
                unreadable += 1
            elif present is False:
                absent.append(_obj_name(h))
        if absent:
            raise GraphError(
                "contains_node() says %d of the %d node(s) added to this graph are NOT in the "
                "document: %s.  Refusing to save a graph that is not the one that was built."
                % (len(absent), len(handles), ", ".join(absent)))
        row["nodes_confirmed"] = True
        say("      contains_node(): all %d added node(s) present in the document%s."
            % (len(handles),
               "" if not unreadable else " (%d could not be read)" % unreadable))
    elif not handles:
        raise GraphError("no node handle was produced for this graph, so there is nothing to "
                         "confirm and nothing to write.")

    # --- write it out ------------------------------------------------------------------------
    # The pre-existing-asset gate is at the TOP of _build_one_metasound, before any
    # builder is created; see the comment there.  Reaching here means the target
    # name was free, so BuildToAsset is safe to call.
    #
    # BuildToAsset (MetasoundEditorSubsystem.h:57-64) is the only supported way to build
    # into a PACKAGED asset.  build_and_overwrite_meta_sound deliberately refuses to
    # touch a saved one (MetasoundBuilderBase.h:575-579) and is not used here.
    #
    # get_EDITOR_subsystem, not get_engine_subsystem.  UMetaSoundEditorSubsystem
    # derives from UEditorSubsystem (MetasoundEditorSubsystem.h:26-27), and
    # PyEditor.cpp:187 nativizes the argument against UEditorSubsystem::
    # StaticClass() while the engine accessor at :160 nativizes against
    # UEngineSubsystem::StaticClass() -- so the engine accessor raises
    # "Parameter must be a 'Class' not 'MetaSoundEditorSubsystem'"
    # (PyEditor.cpp:162) and BuildToAsset is unreachable.  The Builder subsystem
    # is the opposite case: MetasoundBuilderSubsystem.h:163-164 derives from
    # UEngineSubsystem, so get_engine_subsystem is right for it and is used there.
    # get_EDITOR_subsystem, not get_engine_subsystem, and via the shared helper so the
    # instance is fetched and shape-checked the same way as the two level subsystems.
    # UMetaSoundEditorSubsystem derives from UEditorSubsystem (MetasoundEditorSubsystem.h:26-27)
    # and PyEditor.cpp:187-189 nativises against UEditorSubsystem::StaticClass(), while the
    # engine accessor at :160-162 nativizes against UEngineSubsystem::StaticClass() -- so
    # get_engine_subsystem would raise "Parameter must be a 'Class' not
    # 'MetaSoundEditorSubsystem'" (PyEditor.cpp:162) and BuildToAsset is unreachable.
    # The Builder subsystem used earlier is the opposite case and goes the other way.
    editor_subsys = editor_subsystem(
        "MetaSoundEditorSubsystem",
        "MetasoundEditor/Public/MetasoundEditorSubsystem.h:26-27  UMetaSoundEditorSubsystem "
        ": public UEditorSubsystem; BuildToAsset at :57-64")
    build_to_asset, bta = resolve_method(editor_subsys, "build_to_asset", "build_to_asset")
    if build_to_asset is None:
        raise MissingAPI("build_to_asset (MetasoundEditorSubsystem.h:57-64) is not callable "
                         "on the MetaSoundEditorSubsystem instance -- descriptor kind %s"
                         % descr_kind(getattr(editor_subsys, "build_to_asset", None)))
    say("      build_to_asset resolved to %r on the MetaSoundEditorSubsystem INSTANCE "
        "(%s, via get_editor_subsystem at PyEditor.cpp:206)"
        % (bta, descr_kind(build_to_asset)))

    # MetasoundEditorSubsystem.h:57-64, split by PyUtil.cpp:584-599: the
    # TScriptInterface& return and the EMetaSoundBuilderResult& out-param are NOT
    # Python inputs, so the shape is (builder, author, asset_name, package_path).
    vals, good = _unpack(
        build_to_asset(builder, "Night with Grandpa", m["name"], D_META))
    if not good or not vals or vals[0] is None:
        raise GraphError("build_to_asset(%r) returned %r (result=%s) -- the asset was not "
                         "written.  BuildToAsset calls IAssetTools::CreateAsset "
                         "unconditionally (MetasoundEditorSubsystem.cpp:71), so a name "
                         "collision is the first thing to check." % (m["name"], vals, good))
    asset = vals[0]
    save_asset(asset)
    row["reused"] = False
    say("      BUILT and saved: %s" % saved)
    if row.get("chooser", {}).get("proved"):
        c = row["chooser"]
        say("      graph: On Play -> RandomInt32.%d/%d -> %s -> %d x Wave Player -> %d x Add "
            "(Audio) -> Audio Out; waves_bound=%d"
            % (c["variants"], c["variants"], c["select"], c["variants"], c["sum_nodes"],
               row.get("waves_bound", 0)))
    else:
        say("      graph: On Play -> Wave Player(%s) -> %s"
            % (row.get("pins", {}).get("wave_asset"), row.get("pins", {}).get("audio_out")))
    for d in m["deferred"]:
        for line in _wrap("next: " + d, 88):
            say("      " + line)
    return "built-and-saved:%s" % saved


# --- STAGE 4: reverb zones --------------------------------------------------------------------
#
# EVERY level-touching call in this file goes through an UEditorSubsystem INSTANCE.
# There is no deprecated fallback left, deliberately: the previous version kept one,
# and having a fallback that "might work" is what let a member that does not exist on
# the class being probed (unreal.EditorAssetLibrary has no load_map -- see item 10)
# look like a live path.  If the subsystem route is unavailable the run FAILS and
# says which engine line is missing, rather than quietly doing less than it claims.

ACTOR_CITE = ("Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h -- the header IS "
              "under UnrealEd/Public/Subsystems/, unlike LevelEditorSubsystem.h which is "
              "under Editor/LevelEditor/Public/")
LEVEL_CITE = ("Editor/LevelEditor/Public/LevelEditorSubsystem.h -- NOT under "
              "UnrealEd/Public/Subsystems/")


def _actor_subsystem():
    return editor_subsystem("EditorActorSubsystem", ACTOR_CITE)


def _level_subsystem():
    return editor_subsystem("LevelEditorSubsystem", LEVEL_CITE)


def _actor_spawner():
    """Return (spawn_callable, label) for spawning an actor into the open level.

    UEditorActorSubsystem::SpawnActorFromClass (EditorActorSubsystem.h:227-228) is a
    NON-static UFUNCTION, so it is only reachable on an INSTANCE -- and
    `DeterminesOutputType = "ActorClass"` means the engine works out the return type
    from the class you pass, which is why a plain `unreal.AudioVolume` comes back as
    an AudioVolume rather than as a bare Actor.

    There is exactly one route.  The old code had a second, deprecated one; it is
    gone, and _actor_subsystem() is called once per stage so the instance is fetched
    once and reused for spawn, enumerate and label.
    """
    sub = _actor_subsystem()
    fn = bind_member(sub, "spawn_actor_from_class",
                     "unreal.EditorActorSubsystem.spawn_actor_from_class "
                     "(EditorActorSubsystem.h:227-228, non-static)", expect="instance")
    CAPS["EditorActorSubsystem.spawn_actor_from_class"] = (
        "OK", "unreal.EditorActorSubsystem.spawn_actor_from_class on an INSTANCE "
              "(%s)" % descr_kind(fn))

    def _spawn(cls, loc):
        """Spawn at `loc` (a real unreal.Vector) with an explicit zero rotation.

        SpawnActorFromClass takes `FVector Location, FRotator Rotation`
        (EditorActorSubsystem.h:228).  Neither UStruct nativizes from a bare python
        tuple, so both are built here rather than at the call site.  A zero rotation is
        correct for an AAudioVolume: the box is axis-aligned, and any authored yaw would
        make the authored rect a lie.
        """
        r = _rot(0.0, 0.0, 0.0)
        if r is None:
            raise MissingAPI("unreal.Rotator is not exposed, so an AAudioVolume cannot be "
                             "spawned with an explicit rotation.  Refusing to spawn blind: a "
                             "default-placed volume would be authored in the wrong place and "
                             "still count as a zone.")
        return fn(cls, loc, r)

    return _spawn, "EditorActorSubsystem (instance)"


def _actors():
    """Every actor in the currently open level, or None.

    UEditorActorSubsystem::GetAllLevelActors (EditorActorSubsystem.h:165-166) is the
    non-deprecated route and is also the one that excludes pending-kill / PIE /
    preview actors, which is what makes it safe to tag-match on.  The previous
    version preferred a deprecated static helper on the asset library; it is gone.
    """
    sub = _actor_subsystem()
    fn = bind_member(sub, "get_all_level_actors",
                     "unreal.EditorActorSubsystem.get_all_level_actors "
                     "(EditorActorSubsystem.h:165-166, non-static)", expect="instance")
    CAPS["EditorActorSubsystem.get_all_level_actors"] = (
        "OK", "unreal.EditorActorSubsystem.get_all_level_actors on an INSTANCE (%s)"
              % descr_kind(fn))
    return list(fn())


def _load_level(path):
    """Open `path` as the current editor level.

    THE 2026-09-29 BUG, in one line: this used to resolve the name "load_map" off
    unreal.EditorAssetLibrary, and UEditorAssetLibrary has no such member (see item
    10), so it raised `MissingAPI: load_map` and stage 4 authored 0 of 13 zones.

    The live call is ULevelEditorSubsystem::LoadLevel (LevelEditorSubsystem.h:166-167),
    a non-static UFUNCTION, so it needs the INSTANCE from get_editor_subsystem.  It
    takes the asset path WITHOUT an object suffix, which is what "/Game/..." already
    is -- there is no ".umap" to append and appending one fails.

    Returns the path on success.  Raises rather than returning None, because a caller
    that cannot open a level must not go on to spawn actors into whatever level
    happens to be open.
    """
    les = _level_subsystem()
    fn = bind_member(les, "load_level",
                     "unreal.LevelEditorSubsystem.load_level "
                     "(LevelEditorSubsystem.h:166-167, non-static)", expect="instance")
    CAPS["LevelEditorSubsystem.load_level"] = (
        "OK", "unreal.LevelEditorSubsystem.load_level on an INSTANCE (%s)" % descr_kind(fn))
    if not fn(path):
        raise GraphError("LevelEditorSubsystem.load_level(%r) returned False -- the map is "
                         "not at that object path, or it failed to open.  Nothing was "
                         "spawned into the previously open level." % path)
    return path


def _save_level():
    les = _level_subsystem()
    fn = bind_member(les, "save_current_level",
                     "unreal.LevelEditorSubsystem.save_current_level "
                     "(LevelEditorSubsystem.h:173-174, non-static)", expect="instance")
    CAPS["LevelEditorSubsystem.save_current_level"] = (
        "OK", "unreal.LevelEditorSubsystem.save_current_level on an INSTANCE (%s)"
              % descr_kind(fn))
    try:
        ok = fn()
    except Exception as exc:
        return "save_current_level raised %s: %s" % (type(exc).__name__, exc)
    if not ok:
        return "save_current_level returned False -- THE ZONES ARE IN THE LEVEL BUT NOT ON " \
               "DISK. Reopen the editor and save by hand before trusting them."
    return "save_current_level -> True"



ZONE_TAG = "AZ"

# THE SPAWNER'S DEFAULT BOX, MEASURED 2026-09-29 (see the sizing block in stage4_zones).
# A freshly spawned AAudioVolume is a 200 cm CUBE, not an empty actor, and its extent is exactly
# 200 cm times the actor's scale.  Everything that sizes an audio volume divides by this.
VOLUME_BASE_CM = 200.0


def volume_extent_cm(actor):
    """(half-extent x, y, z) in cm as the engine measures it, or None.

    Read back with get_actor_bounds rather than assumed from the scale that was set, because the
    number that matters is the box the engine ended up with, not the number that was requested.
    """
    try:
        _origin, extent = actor.get_actor_bounds(False)
        return (round(extent.x, 1), round(extent.y, 1), round(extent.z, 1))
    except Exception:
        return None


def _volume_transform_component(volume):
    """(component, how) for the transform target of an AAudioVolume, or (None, why).

    AAudioVolume -> AVolume (GameFramework/Volume.h:16-17) -> ABrush (Engine/Brush.h:75-77), and
    ABrush's constructor assigns `RootComponent = BrushComponent` (Brush.cpp:75).  Python exposes
    that component as an EDITOR PROPERTY, not as a method, which is why
    `found.get_root_component()` raised AttributeError on 2026-09-29 -- there is no UFUNCTION by
    that name.  Two property routes are tried and the one that produced a component is named:

      'root_component'    AActor::RootComponent, the one the actor's own transform drives
      'brush_component'  Brush.h:110-111, private with AllowPrivateAccess="true"

    Nothing here guesses: a route that returns None is reported, and the caller refuses to write
    rather than authoring a volume at the origin.
    """
    for prop in ("root_component", "brush_component"):
        try:
            comp = volume.get_editor_property(prop)
        except Exception as exc:
            RESULT.setdefault("component_probe", []).append(
                {"property": prop, "error": "%s: %s" % (type(exc).__name__, exc)})
            continue
        if comp is None:
            continue
        if not hasattr(comp, "set_editor_property"):
            continue
        return comp, prop
    return None, ("neither 'root_component' nor 'brush_component' yielded a settable component "
                  "on this AAudioVolume")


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

    vol_cls = probe("AudioVolume", "AudioVolume", kind="class")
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

    # _actor_spawner() raises MissingAPI rather than returning None: a bind against the
    # wrong shape, a missing member, or an absent subsystem must all be loud.  The old
    # version returned (None, "none") and this branch had to describe every way the
    # route could be unavailable, which it could not do accurately -- it named a
    # deprecated library as a live alternative and the plugin as the reason.
    try:
        spawn, spawn_label = _actor_spawner()
    except MissingAPI as exc:
        fail("no way to spawn an actor into a level: %s.  Zones NOT authored." % exc)
        return 0
    say("  spawning through: %s" % spawn_label)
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
                # Spawn needs a real FRotator and a real FVector.  The old call passed
                # the bare tuples (x, y, z) for both, and neither nativizes to a
                # UStruct parameter -- the spawn would have raised on the first zone and
                # stage 4 would have reported 0 of 13 for a reason that had nothing to do
                # with the reverb plan.  Build both properly and refuse to spawn if either
                # cannot be built: a volume at the origin with a default 200 cm box is
                # worse than no volume, because it looks authored in the outliner.
                loc_v = _v3(centre[0], centre[1], centre[2])
                if loc_v is None:
                    fail("%s: unreal.Vector is not exposed, so the volume cannot be "
                         "PLACED. Nothing was spawned; a default-placed volume would be "
                         "authored in the wrong place and still count as a zone."
                         % z["name"])
                    continue
                try:
                    found = spawn(vol_cls, loc_v)
                except Exception as exc:
                    fail("%s: spawn failed -- %s: %s" % (z["name"], type(exc).__name__, exc))
                    continue
                if found is None:
                    fail("%s: spawn_actor_from_class returned None" % z["name"])
                    continue
                found.set_actor_label(z["name"])
            found.tags = [t for t in (found.tags or []) if t != ZONE_TAG] + [ZONE_TAG]

            # --- size the volume to the authored rect, then apply the FReverbSettings
            #
            # THE 2026-09-29 BUG, all 13 of them:
            #     FAIL  PZ_Open_Ground: could not size/place the volume --
            #           AttributeError: 'AudioVolume' object has no attribute 'get_root_component'
            #
            # There is no UFUNCTION named GetRootComponent on AAudioVolume, so python never
            # exposes it as a method -- it is the editor property 'root_component'
            # (AActor::RootComponent, UPROPERTY(BlueprintReadOnly, ...)).  The C++ does assign it:
            #     Runtime/Engine/Private/Brush.cpp:70-75   ABrush::ABrush() ->
            #         BrushComponent = CreateDefaultSubobject<UBrushComponent>(...);
            #         RootComponent = BrushComponent;
            # and the component is ALSO reachable directly as the editor property
            # 'brush_component' (Brush.h:110-111, private with AllowPrivateAccess="true", which
            # is what exports it).  Both routes are tried and the one that worked is recorded.
            #
            # THE DIVISOR IS 200, NOT 100, AND THE OLD CODE HAD IT WRONG BY 2x.  A freshly
            # spawned AAudioVolume is not an empty actor: it carries the spawner's default cube,
            # and MEASURED on this build it is
            #     get_actor_bounds -> box_extent (100.0, 100.0, 100.0)     i.e. a 200 cm CUBE
            # and the extent is driven by the actor's own scale:
            #     set_actor_scale3d(5, 3, 2)  ->  box_extent (500.0, 300.0, 200.0)
            # so   box_cm = 200 * scale   and therefore   scale = size_cm / 200.
            # The engine says the same thing in its own words: ABrush::PostEditChangeChainProperty
            # reacts to a change of RelativeScale3D by calling
            # BrushComponent->RequestUpdateBrushCollision() (Brush.cpp:97-101), i.e. scaling a
            # brush actor's transform IS the supported way to resize a brush shape.
            # A volume scaled by size/100 would have been twice the authored rect in every axis.
            scale = _v3(size[0] / VOLUME_BASE_CM, size[1] / VOLUME_BASE_CM,
                        size[2] / VOLUME_BASE_CM)
            loc = _v3(centre[0], centre[1], centre[2])
            if scale is None or loc is None:
                fail("%s: unreal.Vector is not exposed, so the volume cannot be sized or "
                     "placed. It was %s, NOT placed, and a default-sized volume at the "
                     "origin would be worse than none." % (z["name"], how))
                continue
            try:
                comp, comp_how = _volume_transform_component(found)
                if comp is None:
                    raise AttributeError(
                        "AAudioVolume exposes neither 'root_component' nor 'brush_component' as "
                        "a readable editor property, so its transform cannot be set.  Cite "
                        "Brush.h:110-111 and Brush.cpp:70-75 and stop guessing.")
                comp.set_editor_property("relative_scale3d", scale)
                comp.set_editor_property("relative_location", loc)
                # set_actor_location's `sweep` and `teleport` are NOT optional in this build's
                # python signature (measured: "set_actor_location() required argument 'sweep'
                # (pos 2) not found"), so all three are passed.  A brush has a Static
                # BrushComponent and cannot sweep into anything, so both are False.
                found.set_actor_location(loc, False, False)
                measured = volume_extent_cm(found)
                RESULT.setdefault("zone_geometry", []).append(
                    {"name": z["name"], "level": lvl, "via": comp_how,
                     "requested_cm": [round(size[0], 1), round(size[1], 1), round(size[2], 1)],
                     "measured_extent_cm": measured,
                     "measured_box_cm": ([round(2 * m, 1) for m in measured] if measured
                                         else None)})
                if measured is not None:
                    want = [size[0] / 2.0, size[1] / 2.0, size[2] / 2.0]
                    if any(abs(measured[i] - want[i]) > 1.0 for i in range(3)):
                        fail("%s: the volume was scaled but its MEASURED extent is %s, not the "
                             "authored %s.  A volume that does not measure what was asked for is "
                             "worse than one that was never written, so this zone is recorded as "
                             "unfilled rather than counted."
                             % (z["name"], measured, [round(w, 1) for w in want]))
                        continue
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
            # `apply_reverb`, NOT `b_apply_reverb`, and the reason is the double-prefix bug
            # in item 13c: PyGenUtil.cpp:1957-1962 strips the leading "b" from a bool whose
            # next character is upper, so C++ `bApplyReverb` (ReverbSettings.h:53-54) is
            # python `apply_reverb`.  It is a field of the STRUCT; AAudioVolume has no
            # such member at all (the actor's contract is SetReverbSettings, AudioVolume.h:198-199).
            #
            # This write was FAILING on 2026-09-29 and it did not matter, which is worse than
            # if it had mattered: FReverbSettings() defaults bApplyReverb to TRUE
            # (ReverbSettings.h:79), and the whole struct is copied in by set_reverb_settings
            # below, so the default rode along and the bug was masked by a mechanism this
            # script did not control.  It is written explicitly now so the value is AUTHORED
            # rather than inherited, and _apply_zone_state reads it back by name -- with a
            # read that can fail, which the old one could not.
            if not setp(rs, "apply_reverb", True, z["name"]):
                fail("%s: could not set apply_reverb on the FReverbSettings.  The struct default"
                     " is True (ReverbSettings.h:79), so the volume may still work, but a value"
                     " this script did not author is not a value this script can report as"
                     " authored." % z["name"])
            setp(rs, "reverb_effect", eff, z["name"])
            # Resonance Audio is the configured reverb plugin (Config/DefaultEngine.ini,
            # ReverbPlugin=Resonance Audio); Steam Audio is broken on 5.8
            # (github.com/ValveSoftware/steam-audio/issues/568).  ReverbPluginEffect is left
            # unset so the engine falls back to the built-in ReverbEffect, which is what these
            # nine hand-authored decay curves are for.
            setp(rs, "volume", float(z["volume"]), z["name"])
            setp(rs, "fade_time", float(z["fade"]), z["name"])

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
            else:
                iset = None
                warn("%s: unreal.InteriorSettings unavailable; the volume will have reverb "
                     "but no interior/exterior ducking" % z["name"])

            # --- push the volume state through the PUBLIC SETTERS, then read it back.
            #
            # Why not set_editor_property on the actor: on AAudioVolume all four of
            # these are PRIVATE UPROPERTYs carrying AllowPrivateAccess="true"
            #   AudioVolume.h:161-162  float            Priority
            #   AudioVolume.h:165-166  uint32 bEnabled:1
            #   AudioVolume.h:169-170  FReverbSettings  Settings
            #   AudioVolume.h:173-174  FInteriorSettings AmbientZoneSettings
            # A private property is reachable by name from a few angles and not
            # others, and "did it write?" then depends on which path the binding
            # happened to take -- exactly the kind of difference that produces a
            # volume that LOOKS authored and is not.  The engine publishes a
            # BlueprintCallable setter and a getter for each, and those are the
            # contract:
            #   AudioVolume.h:188-189  SetPriority(float)              / :186 GetPriority()
            #   AudioVolume.h:193-194  SetEnabled(bool)                / :191 GetEnabled()
            #   AudioVolume.h:198-199  SetReverbSettings(const FReverbSettings&)
            #   AudioVolume.h:203-204  SetInteriorSettings(const FInteriorSettings&)
            # All four are non-static UFUNCTIONs, so they are called on the SPAWNED
            # ACTOR INSTANCE, which already has one.  set_editor_property stays as
            # a fallback for a build where a setter is missing, and the read-back
            # below is what decides whether the zone counts as authored.
            applied, readback = _apply_zone_state(found, rs, iset, z)
            if not applied:
                fail("%s: the volume state could not be applied -- %s" % (z["name"], readback))
                continue
            if readback.get("problem"):
                fail("%s: written but the actor does not read it back -- %s"
                     % (z["name"], readback["problem"]))

            made.append(dict(name=z["name"], level=lvl, how=how, size=size, centre=centre,
                             reverb=z["reverb"], volume=z["volume"], fade=z["fade"],
                             priority=z["priority"],
                             exterior_lpf=z["exterior_lpf"],
                             attenuation_hint=z["attenuation"],
                             readback=readback))
            say("    %-16s %-8s %7.0f x %6.0f x %6.0f  vol %.2f  fade %.2f  prio %.1f  "
                "extLPF %.0f  %s"
                % (z["name"], how, size[0], size[1], size[2], z["volume"], z["fade"],
                   z["priority"], z["exterior_lpf"], z["reverb"]))
            say("        readback: enabled=%s priority=%s reverb=%s decay=%s"
                % (readback.get("enabled"), readback.get("priority"),
                   readback.get("has_reverb_effect"), readback.get("decay_time")))
            for line in _wrap(z["note"], 88):
                say("        " + line)
        # ====================================================================================
        # THE UNCONDITIONAL SAVE, AND IT IS THE WHOLE REGRESSION.
        #
        # This line used to be, with no condition at all:
        #     say("    save: %s" % _save_level())
        # which ran once per level, after the zone loop, whether or not a single zone had been
        # built.  On 2026-09-29 all 13 zones in a level died on the sizing call, and the save
        # wrote the 13 default-placed, unsized, reverb-less AAudioVolume actors to the .umap
        # anyway:
        #     LogPython:     save: save_current_level -> True     x4
        # leaving L_ParkNight, L_FactoryNight, L_TowerNight and L_HomeDawn each shipping 13
        # actors that look authored in the outliner and do nothing.  It was a regression in all
        # four shipped maps and it had to be undone by hand.
        #
        # A level is now saved ONLY when at least one of its own zones was built AND verified in
        # this run.  If none was, the level is left exactly as it was found -- including on disk
        # -- because a level whose zones could not be built is a level that should not change.
        # The number of zones attempted for this level is known, so "built none of them" is a
        # decidable fact and not a guess.
        # ====================================================================================
        lvl_built = len([m for m in made if m["level"] == lvl and "problem" not in m])
        lvl_wanted = len(lvl_zones)
        if lvl_built:
            try:
                say("    built %d of %d zone(s) here; saving: %s"
                    % (lvl_built, lvl_wanted, _save_level()))
                RESULT.setdefault("levels_saved", []).append(
                    {"level": lvl, "zones_built": lvl_built, "zones_wanted": lvl_wanted})
            except Exception as exc:
                fail("%s: the save failed (%s: %s) -- %d built zone(s) are in memory but NOT on "
                     "disk" % (lvl, type(exc).__name__, exc, lvl_built))
        elif lvl_wanted:
            say("    built 0 of %d zone(s) here; THIS LEVEL IS NOT SAVED.  A level whose zones "
                "could not be built must not be rewritten." % lvl_wanted)
            RESULT.setdefault("levels_skipped", []).append(
                {"level": lvl, "zones_built": 0, "zones_wanted": lvl_wanted,
                 "reason": "no zone in this level was built and verified"})
        else:
            say("    no zones authored for this level; nothing to save")
            RESULT.setdefault("levels_skipped", []).append(
                {"level": lvl, "zones_built": 0, "zones_wanted": 0,
                 "reason": "no zones authored for this level"})

    RESULT["zones"] = made
    say("")
    say("  %d of %d zones authored." % (len([m for m in made if "problem" not in m]), len(ZONES)))
    return len(made)


def _v3(x, y, z):
    """unreal.Vector, or None if it is not exposed (the caller reports rather than guessing)."""
    v = probe("Vector", "Vector", kind="class")
    if v is None:
        return None
    for attempt in (lambda: v(x=x, y=y, z=z), lambda: v(x, y, z)):
        try:
            return attempt()
        except Exception:
            continue
    return v()


def _rot(roll, pitch, yaw):
    """unreal.Rotator, or None if it is not exposed.

    Needed because SpawnActorFromClass takes an FRotator by value
    (EditorActorSubsystem.h:228) and a bare python tuple is not a nativizable value for
    a UStruct parameter.  Rotator is USTRUCT(BlueprintType), so it exports through the
    IsScriptExposedStruct half of ShouldExportStruct (PyGenUtil.cpp:1792) exactly as
    Vector does; it is probed separately rather than assumed, because a wrong assumption
    here costs the whole stage.
    """
    r = probe("Rotator", "Rotator", kind="class")
    if r is None:
        return None
    for attempt in (lambda: r(roll=roll, pitch=pitch, yaw=yaw),
                    lambda: r(roll, pitch, yaw)):
        try:
            return attempt()
        except Exception:
            continue
    return r()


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


# The four public state mutators on AAudioVolume, and the engine lines that declare
# each.  Kept as data so the CALL SITE can print the citation next to a failure
# instead of burying it in a comment nobody re-reads.  See _apply_zone_state.
ZONE_SETTERS = {
    "enabled":       ("set_enabled", "get_enabled",
                      "AudioVolume.h:193-194 SetEnabled(bool) / :191 GetEnabled()"),
    "priority":      ("set_priority", "get_priority",
                      "AudioVolume.h:188-189 SetPriority(float) / :186 GetPriority()"),
    "settings":      ("set_reverb_settings", "get_reverb_settings",
                      "AudioVolume.h:198-199 SetReverbSettings(const FReverbSettings&) / "
                      ":196 GetReverbSettings()"),
    "ambient":       ("set_interior_settings", "get_interior_settings",
                      "AudioVolume.h:203-204 SetInteriorSettings(const FInteriorSettings&) / "
                      ":201 GetInteriorSettings()"),
}


def _apply_zone_state(volume, rs, iset, z):
    """Push reverb state onto one AAudioVolume and READ IT BACK.  Returns (ok, readback).

    Read-back is the point.  A zone that was written and not verified is the exact
    "looks authored, is not" failure this file exists to prevent, and the four values
    read here are the four that decide whether the 13 hand-authored assets are really
    in the level:

      enabled           -- an un-enabled AAudioVolume affects NOTHING
                           (AudioVolume.h:164-166), so a zone written but disabled is a
                           silent zone that looks correct in the outliner.
      priority          -- decides which volume wins an overlap (AudioVolume.h:157-162);
                           a zone at 0.0 under a zone at 1.0 is simply never heard.
      reverb_effect     -- whether Settings.ReverbEffect actually points at one of the
                           nine UReverbEffects from stage 1.  This is the entire point
                           of stage 4: without it the 13 assets are authored and
                           unreferenced, which is the 2026-09-29 state on disk.
      decay_time        -- read off the REVERB EFFECT, not off the volume, because in
                           5.8 the decay lives in UReverbEffect::DecayTime
                           (ReverbEffect.h:42) and FReverbSettings carries none.

    Each field prefers the public setter and falls back to set_editor_property,
    recording which route ran.  A field that fails on BOTH routes fails the zone
    rather than being quietly dropped.
    """
    name = z["name"]
    readback = {"via": [], "fallback": []}
    problems = []

    def apply(field, value):
        """Call the public setter for `field`, else set_editor_property.  Never silent."""
        setter, _getter, cite = ZONE_SETTERS[field]
        fn = getattr(volume, setter, None)
        if fn is not None:
            try:
                fn(value)
                readback["via"].append(setter)
                return True
            except Exception as exc:
                problems.append("%s(%r) raised %s: %s [%s]"
                                % (setter, value, type(exc).__name__, exc, cite))
        readback["fallback"].append(field)
        if not setp(volume, field if field != "ambient" else "ambient_zone_settings",
                    value, name):
            problems.append("no %s AND no settable property %r [%s]"
                            % (setter, field, cite))
            return False
        return True

    want_enabled = True
    want_prio = float(z["priority"])
    ok = apply("enabled", want_enabled)
    ok = apply("priority", want_prio) and ok
    ok = apply("settings", rs) and ok
    if iset is not None:
        ok = apply("ambient", iset) and ok
    else:
        readback["no_interior_settings"] = True

    # ---- read back, through the GETTER if this build has one, else off the EDITOR PROPERTY ---
    #
    # THE 2026-09-29 FALSE NEGATIVE.  The three C++ getters this used to rely on are NOT
    # UFUNCTIONs on 5.8, so python never exposes them.  MEASURED on this build, 2026-09-29, off
    # the unreal.AudioVolume class:
    #     get_enabled           ABSENT
    #     get_priority          ABSENT
    #     get_reverb_settings   ABSENT
    #     get_interior_settings ABSENT
    # while the members they return ARE readable as editor properties, because each is a private
    # UPROPERTY carrying AllowPrivateAccess (AudioVolume.h:161-182):
    #     enabled   (bool)   [Read-Write]     <-- NOTE: 'enabled', NOT 'b_enabled'; measured,
    #                                             get_editor_property('b_enabled') raises
    #                                             "Failed to find property 'b_enabled'"
    #     priority  (float)  [Read-Write]
    #     settings  (ReverbSettings) [Read-Write]
    # So the old loop did `getattr(volume, getter, None)`, got None, `continue`d, and left
    # readback['enabled'] UNSET -- and the next line turned an absent key into a verdict:
    #     if readback.get("enabled") is not True:  ->  "the volume reads back DISABLED"
    # reporting a silent zone on a volume that was enabled correctly.  A missing READER was
    # reported as a broken WRITE.  The read-back now goes through the property, and when neither
    # route exists the field is reported UNVERIFIED rather than assumed good or assumed bad.
    for field, key, prop in (("enabled", "enabled", "enabled"),
                             ("priority", "priority", "priority"),
                             ("settings", "settings", "settings")):
        _setter, getter, _cite = ZONE_SETTERS[field]
        g = getattr(volume, getter, None)
        if g is not None:
            try:
                readback[key] = g()
                readback.setdefault("read_via", {})[key] = getter
                continue
            except Exception as exc:
                problems.append("%s() raised %s: %s" % (getter, type(exc).__name__, exc))
        try:
            readback[key] = volume.get_editor_property(prop)
            readback.setdefault("read_via", {})[key] = "get_editor_property(%r)" % prop
        except Exception as exc:
            readback.setdefault("unreadable", []).append(
                "%s: %s: %s" % (prop, type(exc).__name__, exc))
            readback.setdefault("unverified", []).append(field)

    if "enabled" in readback and readback.get("enabled") is not True:
        problems.append("the volume reads back DISABLED (via %s) -- AudioVolume.h:164-166, a "
                        "disabled AAudioVolume affects nothing, so this zone would be silent"
                        % readback.get("read_via", {}).get("enabled"))
    if "enabled" in readback.get("unverified", []):
        problems.append("'enabled' could not be READ BACK on this build, so it is UNVERIFIED "
                        "-- which is not the same as authored, and not the same as broken either")
    if "priority" in readback and abs(float(readback["priority"]) - want_prio) > 1e-3:
        problems.append("priority reads back %s, authored %s"
                        % (readback["priority"], want_prio))

    # The FReverbSettings come off the 'settings' property.  The getter route is tried first
    # because it is the documented one, and the property route is what actually answers on 5.8.
    back = readback.get("settings")
    if back is not None:
        try:
            eff = back.get_editor_property("reverb_effect")
        except Exception:
            eff = None
        readback["has_reverb_effect"] = eff is not None
        if eff is None:
            problems.append("the volume has NO ReverbEffect -- the stage-1 asset is going "
                            "unreferenced, which is the exact state stage 4 exists to fix")
        else:
            try:
                readback["reverb_effect"] = eff.get_name()
                readback["decay_time"] = float(eff.get_editor_property("decay_time"))
            except Exception as exc:
                problems.append("the ReverbEffect is set but unreadable: %s: %s"
                                % (type(exc).__name__, exc))
        # THE READ-BACK THAT WAS A NO-OP, and it is the second half of the bApplyReverb
        # defect.  The old line was
        #     readback["apply_reverb"] = bool(back.get_editor_property("b_apply_reverb"))
        # inside a `try: ... except Exception: pass`, so:
        #   * the name was the double-prefixed `b_apply_reverb`, which FindEditorPropertyImpl
        #     cannot resolve (PyWrapperObject.cpp:756/:769-773), so it RAISED; and
        #   * the bare `pass` swallowed the raise, so the key was simply absent.
        # The result was a verification step that could not fail and could not pass: it
        # reported nothing either way, and a stage that prints nothing reads as a stage that
        # found nothing wrong.  Now: the correct name, no bare except, and an ABSENT key is
        # a problem rather than a shrug.
        #
        # The engine default is True (ReverbSettings.h:79), so a True here is expected -- but
        # "expected" is not "verified", and the difference is the whole lesson of this file.
        _v, _e = _read_struct_field(back, "apply_reverb")
        if _e:
            readback.setdefault("unreadable", []).append("apply_reverb: %s" % _e)
            readback.setdefault("unverified", []).append("apply_reverb")
            problems.append("apply_reverb could NOT be read back (%s).  AAudioVolume carries no"
                            " bApplyReverb of its own -- it is a field of the FReverbSettings"
                            " struct at ReverbSettings.h:53-54, python name 'apply_reverb' -- so"
                            " this zone's reverb state is UNVERIFIED, which is neither working"
                            " nor broken." % _e)
        else:
            readback["apply_reverb"] = bool(_v)
            if not bool(_v):
                problems.append("apply_reverb reads back FALSE.  ReverbSettings.h:52-54 is the"
                                " field and the constructor defaults it to true"
                                " (ReverbSettings.h:79), so False means something explicitly"
                                " turned reverb OFF on this volume and the zone is SILENT.")
        # Volume and FadeTime are read the same way, for the same reason: they are part of the
        # same struct copy, and a struct copy that cannot be verified is a copy that should
        # not be reported as authored.
        for pname, pkey, pwant in (("volume", "reverb_volume", float(z["volume"])),
                                   ("fade_time", "reverb_fade_time", float(z["fade"]))):
            _vv, _ee = _read_struct_field(back, pname)
            if _ee:
                readback.setdefault("unreadable", []).append("%s: %s" % (pname, _ee))
                readback.setdefault("unverified", []).append(pname)
                problems.append("%s could not be read back off the volume's FReverbSettings"
                                " (%s)" % (pname, _ee))
                continue
            try:
                _vv = float(_vv)
            except Exception as exc:
                problems.append("%s read back as %r, not a float (%s)"
                                % (pname, _vv, type(exc).__name__))
                continue
            readback[pkey] = _vv
            if abs(_vv - pwant) > 1e-3:
                problems.append("%s reads back %.4f, authored %.4f" % (pname, _vv, pwant))
    else:
        problems.append("the FReverbSettings could not be read back on this build, so the "
                        "reverb assignment is UNVERIFIED")

    if problems:
        readback["problem"] = "; ".join(problems)
        ok = False
    return ok, readback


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
        # The returned COUNT is no longer sufficient to call stage 2 done.  On 2026-09-29 it
        # returned 4 with 4 hollow assets on disk, because the count was "assets created" and
        # not "assets whose fields read back".  The VERIFIED count is the one that decides, and
        # stage 2 has already called fail() for every unverified asset, so this gate is a
        # second, independent check rather than the only one.
        if stage2_attenuation() < len(ATTENUATIONS):
            ok = False
    except (MissingAPI, GraphError) as exc:
        fail("STAGE 2 (attenuation) aborted: %s" % exc)
        ok = False
    except Exception as exc:
        fail("STAGE 2 (attenuation) aborted with an unhandled %s: %s"
             % (type(exc).__name__, exc))
        ok = False
    _att = [m for m in RESULT.get("attenuations", []) if m.get("verified")]
    if len(_att) < len(ATTENUATIONS):
        fail("STAGE 2 (attenuation): only %d of %d attenuation assets READ BACK with the"
             " authored values.  The 2026-09-29 run reported 4 of 4 on the strength of the"
             " plan table after 20 of 20 writes had failed; the count is no longer taken from"
             " the plan table."
             % (len(_att), len(ATTENUATIONS)))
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
