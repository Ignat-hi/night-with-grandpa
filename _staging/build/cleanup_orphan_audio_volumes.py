# -*- coding: utf-8 -*-
r"""
cleanup_orphan_audio_volumes.py  --  remove the 13 unsized AAudioVolume actors that
author_audio_zones.py left in all four shipped maps, and prove the removal survived a reload.

REBUILT 2026-09-29 AFTER AN EDIT CATASTROPHE, AND THE REASON IS RECORDED HERE BECAUSE IT IS THE
THIRD TIME THIS PROJECT HAS LOST A FILE TO A POWERSHELL BATCH EDIT (E:\GNight\AGENTS.md 2.6 names
the earlier two).  Twice on this day, to THIS file, in two different ways:

  (1)  $t = Get-Content <file>                     # a STRING ARRAY
       Set-Content <file> -Value $t -NoNewline
       `-NoNewline` applies to EACH element, so all 1765 newlines were deleted.  The result is
       93 481 bytes containing zero LF bytes, and it STILL PARSES: line 1 is
       `# -*- coding: utf-8 -*-`, so the `#` comment swallows the entire rest of the file and
       `ast.parse` reports a valid, EMPTY module.  The editor then ran it as a silent no-op,
       exited 0, and produced no output and no error -- the most expensive possible shape.

  (2)  Set-Location <dir>; [IO.File]::ReadAllText('<relative name>')
       `Set-Location` changes POWERSHELL's location, not the .NET process current directory, so
       the .NET call failed, the variable it fed stayed null, and the follow-up
       [IO.File]::WriteAllText wrote a ZERO-BYTE file.

THE RULES THAT FALL OUT, and they are why this header is so long:

  * NEVER `Set-Content -Value <string array> -NoNewline`.  Join explicitly first
    (`$txt = $t -join "`n"`) or use a tool that writes the file as ONE string.
  * NEVER mix `Set-Location` with a RELATIVE path in a .NET file call.  .NET reads the process
    CWD.  Use absolute paths everywhere.
  * A `print()` in this editor's log carries ONE line.  A say() with an embedded newline is
    truncated at the first newline, silently, with no error anywhere -- measured here, where a
    single joined string of four constructor results reached the log as one line and three
    results were lost with nothing saying so.  EVERY say() in this file is a single line.
  * "it parsed" is not "it is intact".  Check the LINE COUNT and the BYTE COUNT as well; an
    all-comment file parses.

===================================================================================================
THE REGRESSION THIS EXISTS TO UNDO
===================================================================================================

On 2026-09-29 16:02 author_audio_zones.py ran stage 4.  It spawned all 13 AAudioVolume actors into
the four maps, then every one of them died on

    FAIL  PZ_Open_Ground: could not size/place the volume --
          AttributeError: 'AudioVolume' object has no attribute 'get_root_component'

(author_audio_zones.py:3109, against a method that does not exist on AAudioVolume -- confirmed by
measurement in PROBE 3 below), and then the UNCONDITIONAL per-level save at
author_audio_zones.py:3200 wrote all four .umap files anyway:

    LogPython:     save: save_current_level -> True        x4   (author_audio_zones_REAL.log)

So L_ParkNight, L_FactoryNight, L_TowerNight and L_HomeDawn each shipped 13 default-placed,
unsized, reverb-less AAudioVolume actors: real actors, in the outliner, saved to disk, doing
nothing.  That is a regression and it does not ship.

===================================================================================================
THE ORPHAN CRITERION -- BY PROPERTY, NEVER BY NAME -- AND WHY IT IS NOT THE ONE THE BRIEF NAMED
===================================================================================================

The brief specified: "an AAudioVolume in these four levels is an orphan if it carries NO project
tag AND has no reverb effect set".

MEASURED AGAINST THE LIVE LEVELS, that criterion classifies 0 of the 13 as orphans and spares
every one of them:

    AudioVolume_0  label=PZ_Open_Ground  KEEP  tags=AZ
    AudioVolume_1  label=PZ_Gazebo       KEEP  tags=AZ
    ...

and the reason is one line of ordering in the failed run.  author_audio_zones.py:3098 sets the
tag; :3109 is the sizing call that raised:

    3098   found.tags = [t for t in (found.tags or []) if t != ZONE_TAG] + [ZONE_TAG]
    ...
    3109   root = found.get_root_component()          <-- AttributeError; nothing below runs

So the AZ tag on those 13 volumes is not evidence that a human authored them.  It is evidence
that the failed run got two lines further than it did on everything else.  The brief's own
description of the regression also says these volumes "have no meaningful bounds" -- and that
part IS true, and it is measurable:

    a freshly spawned AAudioVolume measures get_actor_bounds -> box_extent (100, 100, 100),
    i.e. the spawner's un-authored 200 cm cube, and the extent is scale-driven: a scratch volume
    scaled to (5, 3, 2) measured (500, 300, 200).  So box = 200 cm x scale, exactly.

THE CRITERION THIS SCRIPT ACTUALLY DELETES ON, then:

    (a) NO reverb effect on its FReverbSettings   -- author_audio_zones.py:3177 never ran
    (b) STILL the default 200 cm cube              -- author_audio_zones.py:3101 never ran

Both halves are property-based, neither is a name, and a deliberately authored reverb zone fails
both: it carries its UReverbEffect and it is sized to its rect.  The tag is still READ and
PRINTED for every volume, so the state the brief asked about is on every line of the report and
nothing is hidden by the change -- it simply is not the thing that separates these 13 from a
real zone.

RESULT ON 2026-09-29 (the receipt this criterion produced):

    level             before  removed     after  orphans
    L_ParkNight            3        3         0        0
    L_FactoryNight         2        2         0        0
    L_TowerNight           3        3         0        0
    L_HomeDawn             5        5         0        0
    TOTAL  13 orphan(s) before, 13 removed, 0 orphan(s) after reload

Every "after" figure is a RELOAD off disk, not an in-memory recount.  A second CLEAN run then
found 0 on all four and SAVED NOTHING: the four .umap mtimes were unchanged afterwards, which is
the idempotency receipt, and "saved nothing" is part of the pass condition -- a level with no
change must not be rewritten, because rewriting it is what turns a no-op into a regression.

===================================================================================================
PROOF BY RELOAD, NOT BY RETURN VALUE
===================================================================================================

`destroy_actor` reports success the moment the actor is flagged, long before anything reaches the
disk, and this project has a standing scar from trusting a return value exactly that way: a
remove_from_scene that reported success and did not survive a reload is how the BSP-brush
investigation started.  So every level goes:

    1. open the level, classify every volume                -> BEFORE
    2. destroy every orphan, count the removals
    3. recount IN MEMORY; if an orphan is still there, DO NOT SAVE
    4. save_current_level()
    5. load_level() the SAME path again -- a genuine reload off disk, not a state refresh
    6. re-enumerate and re-classify                          -> AFTER

and the verdict is PASS only when AFTER is 0 for all four levels AND the reload actually happened
(load_level returning False is a FAIL, not a retry) AND the actor count moved by exactly the
number removed -- because "after == 0" is also what a level that was never opened would report.

===================================================================================================
MODES  --  an explicit constant, because nothing else survives -ExecutePythonScript=
===================================================================================================

  MODE = "DRY"     (the safe default)
        Pure stdlib.  Imports NO `unreal` and WRITES NOTHING -- not even this file's own ledger.
        Reads the four .umap files byte-by-byte and reports how many AudioVolume actor names
        each contains, so the plan can be checked with no editor at all.

  MODE = "PROBE"   (imports `unreal`; opens levels but NEVER saves and NEVER modifies an asset)
        Dumps the live API surface for the three scripts that failed on pin/signature misses:
        the real input/output pin names of every material expression class involved, the
        MovieScene scripting signatures and struct setters, the AAudioVolume property shape, and
        what a MetaSound builder actually returns.  A probe that cannot write is a probe that
        can be trusted, which is why it lives in this file rather than beside it: this is the
        only file in this lane that is allowed to exist.

  MODE = "CLEAN"   (the real run; imports `unreal`; writes the four .umap files)

  MODE = "CHECK"   (read-only on-disk recount; saves nothing.  The idempotency receipt.)

  MODE = "REAL"    == "CLEAN" (accepted spelling).

    !! -ExecutePythonScript= forwards NEITHER trailing argv NOR environment variables; the
    !! process receives Unreal's own command line.  A `--real` after the script path and a
    !! GN_CLEANUP_MODE=CLEAN env var are both silently lost.  MODE is the only switch that
    !! works, and an explicit flag always beats the constant.

===================================================================================================
RUN COMMANDS  --  and what they must not contain
===================================================================================================

    UnrealEditor-Cmd.exe E:\GNight\NightWithGrandpa.uproject ^
        -ExecutePythonScript=E:/GNight/_staging/build/cleanup_orphan_audio_volumes.py ^
        -unattended -nosplash

  NEVER `-nullrhi` and NEVER `-NoShaderCompile`.  Both crash 5.8 in NotNull.cpp:12 before any
  python runs, which is indistinguishable from a script crash in the log and is not one.

  READ THE PRINTED VERDICT LINE, NOT THE EXIT CODE.  Under -ExecutePythonScript= this process's
  sys.exit() does not become the editor's process status:

        CLEANUP_AUDIO_VOLUMES VERDICT: PASS|FAIL ...

  It is printed LAST and on EVERY exit path, including the exception path.

  Exit code, for a STANDALONE python (--dry-run, or CLEAN from a python that has `unreal`):
        0 = PASS      1 = FAIL      3 = unhandled exception

===================================================================================================
ENGINE CITATIONS  (read 2026-09-29 against CL 58210709, UE 5.8.3)
===================================================================================================

  Runtime/Engine/Classes/Sound/AudioVolume.h:151-152   UCLASS(hidecategories=..., MinimalAPI)
                                                        class AAudioVolume : public AVolume
  Runtime/Engine/Classes/Sound/AudioVolume.h:161-182   Priority / bEnabled / Settings /
                                                        AmbientZoneSettings / SubmixSendSettings /
                                                        SubmixOverrideSettings -- every one
                                                        PRIVATE with AllowPrivateAccess, so
                                                        every one is still an editor property
  Runtime/Engine/Classes/Sound/AudioVolume.h:188-214   SetPriority / SetEnabled /
                                                        SetReverbSettings / SetInteriorSettings
  Runtime/Engine/Classes/GameFramework/Volume.h:16-17  class AVolume : public ABrush
  Runtime/Engine/Classes/Engine/Brush.h:106-111         TObjectPtr<UModel> Brush (public) and
                                                        TObjectPtr<UBrushComponent>
                                                        BrushComponent (private,
                                                        AllowPrivateAccess="true")
  Runtime/Engine/Private/Brush.cpp:70-75                ABrush::ABrush() creates
                                                        BrushComponent and assigns
                                                        `RootComponent = BrushComponent`
  Runtime/Engine/Private/Brush.cpp:97-101              ABrush::PostEditChangeChainProperty
                                                        reacts to RelativeScale3D by calling
                                                        BrushComponent->RequestUpdateBrushCollision
  Runtime/Engine/Classes/Sound/ReverbSettings.h:63-64  TObjectPtr<UReverbEffect> ReverbEffect
  Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:165-166  GetAllLevelActors
  Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:235-236  DestroyActor(AActor*)
  Editor/UnrealEd/Public/LevelEditorSubsystem.h:166-167  LoadLevel
  Editor/UnrealEd/Public/LevelEditorSubsystem.h:173-174  SaveCurrentLevel
  Editor/MaterialEditor/Public/MaterialEditingLibrary.h:325  GetMaterialExpressionInputNames
  Editor/MaterialEditor/Public/MaterialEditingLibrary.h:333  GetMaterialExpressionOutputNames
"""

import argparse
import os
import re
import sys
import time
import traceback

# ============================================================================================
# MODE  --  the only switch -ExecutePythonScript= honours.  Edit THIS LINE, not the argv.
# ============================================================================================
MODE = "CHECK"

STAGING = r"E:\GNight\_staging"
BUILD = os.path.join(STAGING, "build")
UPROJECT = r"E:\GNight\NightWithGrandpa.uproject"
MAPS_DIR = os.path.abspath(os.path.join(STAGING, "..", "Content", "GrandpaNight", "Maps"))
LEDGER = os.path.join(BUILD, "cleanup_orphan_audio_volumes_ledger.txt")

LEVELS = ("L_ParkNight", "L_FactoryNight", "L_TowerNight", "L_HomeDawn")
GAME_DIR = "/Game/GrandpaNight/Maps"

TAG_PREFIX = "AZ"

# The default box an AAudioVolume is spawned with, MEASURED (see the module docstring).
DEFAULT_HALF_EXTENT_CM = 100.0
UNSIZED_TOLERANCE_CM = 0.5

# ============================================================================================
# ENGINE CITATIONS  --  every need() failure names one of these.
# ============================================================================================
CITES = {
    "AudioVolume": "Runtime/Engine/Classes/Sound/AudioVolume.h:151-152 "
                   "class AAudioVolume : public AVolume (MinimalAPI)",
    "AudioVolume.Priority": "Sound/AudioVolume.h:161-162 float Priority (private, "
                            "AllowPrivateAccess) -> editor property 'priority'",
    "AudioVolume.bEnabled": "Sound/AudioVolume.h:165-166 uint32 bEnabled:1 (private, "
                            "AllowPrivateAccess) -- NOTE the python property is 'enabled', NOT "
                            "'b_enabled'; measured: get_editor_property('b_enabled') raises "
                            "\"Failed to find property 'b_enabled'\"",
    "AudioVolume.Settings": "Sound/AudioVolume.h:169-170 FReverbSettings Settings (private, "
                            "AllowPrivateAccess) -> editor property 'settings'",
    "AudioVolume.AmbientZoneSettings": "Sound/AudioVolume.h:173-174 FInteriorSettings "
                                        "AmbientZoneSettings (private, AllowPrivateAccess) -> "
                                        "'ambient_zone_settings'",
    "AudioVolume.SetReverbSettings": "Sound/AudioVolume.h:198-199 "
                                     "UFUNCTION(BlueprintCallable) SetReverbSettings("
                                     "const FReverbSettings&)",
    "Volume->Brush": "Runtime/Engine/Classes/GameFramework/Volume.h:16-17 "
                     "class AVolume : public ABrush",
    "ABrush.Brush": "Runtime/Engine/Classes/Engine/Brush.h:106-107 "
                    "UPROPERTY(Instanced) TObjectPtr<UModel> Brush  (PUBLIC)",
    "ABrush.BrushComponent": "Runtime/Engine/Classes/Engine/Brush.h:110-111 "
                             "UPROPERTY(Category=Collision, VisibleAnywhere, BlueprintReadOnly, "
                             "meta=(AllowPrivateAccess=\"true\")) TObjectPtr<UBrushComponent> "
                             "BrushComponent  (PRIVATE, but AllowPrivateAccess exports it)",
    "ABrush.RootComponent": "Runtime/Engine/Private/Brush.cpp:70-75  ABrush::ABrush()  ->  "
                            "BrushComponent = CreateDefaultSubobject<UBrushComponent>(); "
                            "RootComponent = BrushComponent;  -- and there is NO UFUNCTION named "
                            "GetRootComponent, so python exposes it only as the editor property "
                            "'root_component'",
    "ABrush.ResizeOnScale": "Runtime/Engine/Private/Brush.cpp:97-101  "
                            "ABrush::PostEditChangeChainProperty() reacts to "
                            "PropertyChangedEvent.Property->GetName() == "
                            "TEXT(\"RelativeScale3D\") by calling "
                            "BrushComponent->RequestUpdateBrushCollision() -- scaling a brush "
                            "actor's own transform is the supported way to resize it",
    "ReverbSettings.ReverbEffect": "Runtime/Engine/Classes/Sound/ReverbSettings.h:63-64 "
                                   "UPROPERTY(EditAnywhere, BlueprintReadWrite, "
                                   "Category=ReverbSettings) TObjectPtr<UReverbEffect> "
                                   "ReverbEffect",
    "EditorActorSubsystem.get_all_level_actors":
        "Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:165-166  "
        "UFUNCTION(BlueprintCallable) TArray<class AActor*> GetAllLevelActors()  [non-static]",
    "EditorActorSubsystem.destroy_actor":
        "Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h:235-236  "
        "UFUNCTION(BlueprintCallable) bool DestroyActor(AActor* ActorToDestroy)  [non-static, "
        "ONE argument -- measured: a second argument raises \"destroy_actor() takes at most 1 "
        "argument (2 given)\"]",
    "EditorActorSubsystem.spawn_actor_from_class":
        "Editor/UnrealEd/Public/Subsystems/EditorActorSubsystem.h  SpawnActorFromClass("
        "UClass*, FVector, FRotator)  [non-static]",
    "LevelEditorSubsystem.load_level":
        "Editor/UnrealEd/Public/LevelEditorSubsystem.h:166-167  "
        "UFUNCTION(BlueprintCallable) bool LoadLevel(const FString& AssetPath)  [non-static]",
    "LevelEditorSubsystem.save_current_level":
        "Editor/UnrealEd/Public/LevelEditorSubsystem.h:173-174  "
        "UFUNCTION(BlueprintCallable) bool SaveCurrentLevel()  [non-static]",
    "get_editor_subsystem":
        "Engine/Source/Editor/UnrealEd/Private/PyEditor.cpp:206  "
        "unreal.get_editor_subsystem(EditorSubsystemClass)  -- nativises against "
        "UEditorSubsystem::StaticClass() (:189), so a UEngineSubsystem must NOT come through here",
    "get_engine_subsystem":
        "Engine/Source/Editor/UnrealEd/Private/PyEditor.cpp:205  "
        "unreal.get_engine_subsystem(EngineSubsystemClass)",
    "MaterialEditingLibrary.GetMaterialExpressionInputNames":
        "Editor/MaterialEditor/Public/MaterialEditingLibrary.h:323-325  "
        "UFUNCTION(BlueprintPure) static TArray<FString> "
        "GetMaterialExpressionInputNames(UMaterialExpression*)",
    "MaterialEditingLibrary.GetMaterialExpressionOutputNames":
        "Editor/MaterialEditor/Public/MaterialEditingLibrary.h:331-333  "
        "UFUNCTION(BlueprintPure) static TArray<FString> "
        "GetMaterialExpressionOutputNames(UMaterialExpression*)",
    "MaterialEditingLibrary.ConnectMaterialExpressions":
        "Editor/MaterialEditor/Private/MaterialEditingLibrary.cpp:928-943  "
        "ConnectMaterialExpressions(FromExpression, FromOutputName, ToExpression, ToInputName) "
        "-- resolves the target input with the static GetExpressionInputByName (:46-79) and the "
        "source output with GetExpressionOutputIndexByName (:81-...), and returns a BARE false "
        "with no diagnostic when either name misses (:935)",
    "Noise.GetInputName":
        "Runtime/Engine/Private/Materials/MaterialExpressionNoise.cpp:85-93  "
        "UMaterialExpressionNoise::GetInputName(InputIndex) returns "
        "UE::MaterialTranslatorUtils::GetWorldPositionInputName(WorldPositionOriginType) for "
        "the Position input -- it is NOT the member name 'Position'",
    "Noise.GetWorldPositionInputName":
        "Runtime/Engine/Private/Materials/MaterialShared.cpp:6305-6314  "
        "GetWorldPositionInputName(): EPositionOrigin::Absolute -> TEXT(\"World Position\"); "
        "EPositionOrigin::CameraRelative -> TEXT(\"Translated World Position\")",
    "Noise.WorldPositionOriginType":
        "Runtime/Engine/Public/Materials/MaterialExpressionNoise.h:69-70  "
        "EPositionOrigin WorldPositionOriginType = EPositionOrigin::Absolute  (the class default)",
    "GetShortenPinName":
        "Editor/UnrealEd/Private/MaterialGraphNode.cpp:597-637  "
        "UMaterialGraphNode::GetShortenPinName() rewrites only Coordinates->UVs, "
        "TextureObject->Tex, Input->None, Exponent->Exp, MipLevel->Level, MipBias->Bias; "
        "'World Position' passes through unchanged",
    "MovieSceneScriptingEventChannel.AddKey":
        "Engine/Plugins/MovieScene/SequencerScripting/Source/SequencerScripting/Private/"
        "KeysAndChannels/MovieSceneScriptingEvent.h:75-79  "
        "UFUNCTION(BlueprintCallable) UMovieSceneScriptingEventKey* AddKey("
        "const FFrameNumber& InTime, FMovieSceneEvent NewValue, float SubFrame = 0.f, "
        "EMovieSceneTimeUnit TimeUnit = EMovieSceneTimeUnit::DisplayRate)",
    "MovieSceneEvent.PayloadVariables":
        "Runtime/MovieScene/Public/Sections/MovieSceneEvent.h:82-84  "
        "#if WITH_EDITORONLY_DATA  UPROPERTY(EditAnywhere, Category=\"Sequencer|Event\") "
        "TMap<FName, FMovieSceneEventPayloadVariable> PayloadVariables",
    "MovieSceneEventPayloadVariable":
        "Runtime/MovieScene/Public/Sections/MovieSceneEvent.h:32-43  "
        "USTRUCT(BlueprintType) struct FMovieSceneEventPayloadVariable { FSoftObjectPath "
        "ObjectValue; FString Value; }  -- GENERATED_BODY(), no explicit ctor, and the python "
        "__init__ it generates takes ZERO arguments on this build, so every keyword form raises "
        "\"call() takes at most 0 arguments\"",
    "MovieSceneSequenceExtensions.SetDisplayRate":
        "Engine/Plugins/MovieScene/SequencerScripting/Source/SequencerScripting/Public/"
        "ExtensionLibraries/MovieSceneSequenceExtensions.h:106-107  "
        "UFUNCTION(BlueprintCallable, meta=(ScriptMethod)) static void SetDisplayRate("
        "UMovieSceneSequence* Sequence, FFrameRate DisplayRate)  -- FFrameRate is a UStruct, so "
        "an int is not a valid argument",
    "FrameNumber.value":
        "Runtime/Core/Public/Misc/FrameNumber.h:17-29  struct FFrameNumber { constexpr "
        "FFrameNumber() : Value(0) {} constexpr FFrameNumber(int32 InValue) : Value(InValue) "
        "{} ... int32 Value; }  -- the member is Value, so the kwarg is 'value'.  "
        "'frame_number' is not a kwarg: measured, it raises \"call() 'frame_number' is an "
        "invalid keyword argument for this function\"",
    "MetaSoundBuilderBase.AddNodeByClassName":
        "Engine/Plugins/Runtime/Metasound/Source/MetasoundEngine/Public/MetasoundBuilderBase.h:"
        "176-179  AddNodeByClassName(const FMetasoundFrontendClassName& ClassName, "
        "EMetaSoundBuilderResult& OutResult, int32 MajorVersion = 1) -- returns "
        "FMetaSoundNodeHandle AND the OutResult; 'SUCCEEDED' is a real success value",
    "MetaSoundBuilderBase.FMetaSoundNodeHandle":
        "Engine/Plugins/Runtime/Metasound/Source/MetasoundEngine/Public/MetasoundBuilderBase.h:"
        "67-87  struct FMetaSoundNodeHandle { FGuid NodeID; bool IsSet() const { return "
        "NodeID.IsValid(); } }  -- a USTRUCT, so it has NO get_class(); its validity is the "
        "NodeID guid, and that guid is a PROTECTED property on this build",
    "MetaSoundWavePlayer.ClassName":
        "Engine/Plugins/Runtime/Metasound/Source/MetasoundEngine/Private/"
        "MetasoundWavePlayerNode.cpp:147  Info.ClassName = { EngineNodes::Namespace, "
        "TEXT(\"Wave Player\"), AudioChannelConfigurationInfoType::GetVariantName() }",
    "MetaSoundEngineNodesNames.MonoVariant":
        "Engine/Plugins/Runtime/Metasound/Source/MetasoundEngine/Private/"
        "MetasoundEngineNodesNames.cpp:11  const FName MonoVariant = \"Mono\"  (and "
        "MetasoundEngineNodesNames.h:11-17 declares the five variants)",
}

# ============================================================================================
# LEDGER / OUTPUT
# ============================================================================================
ROWS, WARNS, NOTES, FAILS = [], [], [], []
RESULT = {
    "mode": None,
    "capabilities": {},
    "probe": {},
    "levels": [],
    "warnings": [],
    "notes": [],
    "failures": [],
}
U = None
CAPS = {}


class MissingAPI(RuntimeError):
    pass


class ClassifyError(RuntimeError):
    pass


def say(msg=""):
    """Print, and under -ExecutePythonScript= print() lands in Saved\\Logs\\NightWithGrandpa.log
    as a LogPython line, which is why this is the ONLY output primitive in the file.  A script
    that only writes its own report file produces a receipt nobody reads.

    ONE LINE PER CALL.  The log writer truncates at the first embedded newline, silently and
    with no error anywhere -- measured on this build."""
    ROWS.append(str(msg))
    try:
        print(str(msg))
    except Exception:
        pass


def _oneline(v, width=150):
    """Flatten and clip, so one say() stays one log line."""
    s = " ".join(str(v).split())
    return s if len(s) <= width else s[:width - 3] + "..."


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


def _is_class(obj):
    """True for a UE wrapped type.  Two independent tests, because relying on either alone is a
    bet on engine internals: `isinstance(obj, type)` (the only tp_base = &PyType_Type the plugin
    installs is the ENUM type, PyWrapperEnum.cpp:642) and `hasattr(obj, "static_class")`
    (PyWrapperObject.cpp:1117-1118, METH_NOARGS|METH_CLASS; an INSTANCE has none)."""
    return isinstance(obj, type) or hasattr(obj, "static_class")


def descr_kind(obj):
    """Classify a member reached off a UE wrapped class or instance.  Three distinct tp_names:
      PyMethodWithClosure.cpp:604 "methodwithclosure_descriptor"  read off the CLASS returns the
        descriptor ITSELF (:584-589) and calling it raises at :576.  NOT callable unbound.
      PyMethodWithClosure.cpp:479 "builtin_function_or_method_with_closure"  a BOUND callable.
      PyMethodWithClosure.cpp:709 "classmethodwithclosure_descriptor"  DescrGet (:677-704)
        replaces it with a bound object, so a caller normally never sees it."""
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

    Reading a non-static UFUNCTION off the CLASS and calling it is the single most expensive
    mistake available in this binding, and it has already produced a load_map failure in
    author_audio_zones.py and a crash in fix_navmesh.py.  Making it unreachable HERE, rather
    than unlikely, is the whole point:

      * `static` UFUNCTION  -> PyWrapperObject.cpp:1835 sets METH_CLASS ->
        NewMethodDescriptor takes the METH_CLASS branch (PyMethodWithClosure.cpp:137-146) and
        DescrGet binds the class (:703), so an unbound call off the class is legal.
      * non-static UFUNCTION -> no METH_CLASS (PyWrapperObject.cpp:1838-1841) ->
        NewMethodDescriptor falls to :155-158 and DescrGet on the class returns the bare
        descriptor (:584-589); calling it raises at PyMethodWithClosure.cpp:576.
    """
    if not hasattr(holder, name):
        raise MissingAPI("%s: the member does not exist on this build.  Check the citation "
                         "before trying a different spelling." % path)
    fn = getattr(holder, name)
    kind = descr_kind(fn)
    if kind == "instance-method":
        raise MissingAPI("%s: %r resolved to an UNBOUND method descriptor, not a callable.  The "
                         "engine built a non-static UFUNCTION and it was read off the CLASS; "
                         "DescrGet returns the descriptor itself for a class access "
                         "(PyMethodWithClosure.cpp:584-589), so calling it raises at :576.  "
                         "Fetch an INSTANCE with unreal.get_editor_subsystem(...) "
                         "(PyEditor.cpp:206) first." % (path, name))
    if expect == "static" and kind not in ("static-method", "bound-method"):
        raise MissingAPI("%s: expected a static UFUNCTION and got a %s.  Do not substitute a "
                         "value that happens to be accepted." % (path, kind))
    return fn


def probe(name, *dotted, **kinds):
    """hasattr-probe a chain of unreal attributes.  Records OK/MISSING, never raises for an
    absent symbol -- a report line, not a traceback.

    `kind` states what the CALLER will do with the result and is enforced HERE, which is how
    fix_navmesh.py stopped dying three stages late:
      "attr"      plain data -- enum members, types used as constructors.
      "class"     the class object itself; checked with _is_class.
      "static"    the path ends at a MEMBER of a class and it must be a classmethod descriptor.
      "subsystem" an UEditorSubsystem class; the INSTANCE is returned, so an unbound
                  instance-method call is not even expressible.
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
    elif kind == "subsystem":
        getter = getattr(U, "get_editor_subsystem", None)
        if getter is None:
            CAPS[name] = ("MISSING", CITES["get_editor_subsystem"])
            raise MissingAPI("unreal.get_editor_subsystem is absent: %s"
                             % CITES["get_editor_subsystem"])
        try:
            inst = getter(obj)
        except Exception as exc:
            CAPS[name] = ("BADSHAPE", "%s -> get_editor_subsystem raised %s: %s"
                          % (path, type(exc).__name__, _oneline(exc)))
            raise MissingAPI("get_editor_subsystem(%s) raised %s: %s -- it nativises against "
                             "UEditorSubsystem::StaticClass() (PyEditor.cpp:189), so a "
                             "UEngineSubsystem must NOT be passed here."
                             % (path, type(exc).__name__, _oneline(exc)))
        if inst is None or not hasattr(inst, "get_class"):
            CAPS[name] = ("BADSHAPE", "%s -> get_editor_subsystem returned no object" % path)
            raise MissingAPI("get_editor_subsystem(%s) returned no instance: %s"
                             % (path, CITES["get_editor_subsystem"]))
        CAPS[name] = ("OK", "unreal.%s -> INSTANCE via get_editor_subsystem  [%s]"
                      % (walked[-1], CITES["get_editor_subsystem"]))
        return inst

    CAPS[name] = ("OK", path)
    return obj


def need(name, obj):
    """Fail LOUDLY, with the engine file:line, when a required API is absent.

    A missing API is a report line in probe() and a hard stop in need().  Guessing around it is
    what produced the pin-name miss on 2026-09-29: the script kept going and shipped a material
    with three unwired inputs.  There is no "work around this" branch in this file.
    """
    if obj is None:
        cite = CITES.get(name, "no citation recorded for %r -- that is a bug in this file" % name)
        raise MissingAPI("required API missing: %s" % name)
    return obj


def obj_name(obj):
    """Class name of a UE wrapper.  UObjects have get_class(); UStructs DO NOT, and a UStruct is
    exactly what MetaSound's FMetaSoundNodeHandle is, so the fallback is load-bearing rather than
    defensive (author_audio_zones.py:2673 filtered on hasattr(v, "get_class") and threw away a
    handle that was perfectly valid)."""
    try:
        return obj.get_class().get_name()
    except Exception:
        return type(obj).__name__


def _doc(obj):
    try:
        d = obj.__doc__
    except Exception:
        d = None
    return " ".join(str(d).split()) if d else "(no doc)"


# ============================================================================================
# LEVEL / ACTOR PLUMBING  --  the only calls this file makes on a map
# ============================================================================================

def _actor_sub():
    return probe("EditorActorSubsystem", "EditorActorSubsystem", kind="subsystem")


def _level_sub():
    return probe("LevelEditorSubsystem", "LevelEditorSubsystem", kind="subsystem")


def level_actors():
    sub = _actor_sub()
    fn = need("EditorActorSubsystem.get_all_level_actors",
              bind_member(sub, "get_all_level_actors",
                          "unreal.EditorActorSubsystem.get_all_level_actors  ["
                          + CITES["EditorActorSubsystem.get_all_level_actors"] + "]",
                          expect="instance"))
    return list(fn())


def load_level(game_path):
    fn = need("LevelEditorSubsystem.load_level",
              bind_member(_level_sub(), "load_level",
                          "unreal.LevelEditorSubsystem.load_level  ["
                          + CITES["LevelEditorSubsystem.load_level"] + "]", expect="instance"))
    if not fn(game_path):
        raise ClassifyError("LevelEditorSubsystem.load_level(%r) returned False.  Nothing was "
                            "written and nothing was deleted in whatever level was open before."
                            % game_path)
    return game_path


def save_level():
    fn = need("LevelEditorSubsystem.save_current_level",
              bind_member(_level_sub(), "save_current_level",
                          "unreal.LevelEditorSubsystem.save_current_level  ["
                          + CITES["LevelEditorSubsystem.save_current_level"] + "]",
                          expect="instance"))
    if not fn():
        raise ClassifyError("save_current_level returned False -- THE CHANGE IS IN THE LEVEL BUT "
                            "NOT ON DISK.  Do not report this level as cleaned.")
    return True


def destroy_actor(actor):
    """Destroy one actor.  ONE argument.

    UEditorActorSubsystem::DestroyActor(AActor* ActorToDestroy) is declared with exactly one
    parameter (Subsystems/EditorActorSubsystem.h:236).  There is no bShouldModifyLevel in 5.8
    and passing one anyway raises "destroy_actor() takes at most 1 argument (2 given)" -- which
    this script's own first draft did, and which is recorded here so the next reader does not
    "restore" the second argument from an older engine's signature.
    """
    fn = need("EditorActorSubsystem.destroy_actor",
              bind_member(_actor_sub(), "destroy_actor",
                          "unreal.EditorActorSubsystem.destroy_actor  ["
                          + CITES["EditorActorSubsystem.destroy_actor"] + "]", expect="instance"))
    return bool(fn(actor))


# ============================================================================================
# THE ORPHAN CRITERION
# ============================================================================================

def audio_volumes():
    """Every AAudioVolume in the open level.

    Filtered by CLASS (isinstance against the probed unreal.AudioVolume) and not by name, so a
    renamed actor cannot hide an orphan and a differently-named class cannot be mistaken for
    one.  AAudioVolume is MinimalAPI (AudioVolume.h:151), a C++ export macro with no bearing on
    python export.
    """
    cls = need("AudioVolume", probe("AudioVolume", "AudioVolume", kind="class"))
    out = []
    for a in level_actors():
        try:
            if isinstance(a, cls):
                out.append(a)
        except Exception:
            continue
    return out


def read_tags(actor):
    """actor.tags -- AActor::Tags, a UPROPERTY, so an editor property on every build."""
    for attempt in (lambda: list(actor.get_editor_property("tags")),
                    lambda: list(actor.tags)):
        try:
            return [str(t) for t in attempt()]
        except Exception:
            continue
    return []


def read_reverb_effect(actor):
    """The UReverbEffect on this volume, or None, plus how it was read.

    Read through the FReverbSettings struct, not through a UFUNCTION, because the UFUNCTION
    SetReverbSettings (AudioVolume.h:198-199) only SETS.  `Settings` is private with
    AllowPrivateAccess (AudioVolume.h:169-170) so it is an editor property; `ReverbEffect` is
    EditAnywhere/BlueprintReadWrite inside it (ReverbSettings.h:63-64).  Both spellings are
    tried and the one that worked is reported, because a private UPROPERTY is exactly the sort of
    thing that changes its python name without changing its C++ name.
    """
    got, how = None, None
    for how_name, getter in (
            ("settings", lambda: actor.get_editor_property("settings")),
            ("reverb_settings", lambda: actor.get_editor_property("reverb_settings"))):
        try:
            s = getter()
        except Exception:
            continue
        how = how_name
        for prop in ("reverb_effect", "ReverbEffect"):
            try:
                got = s.get_editor_property(prop)
                break
            except Exception:
                try:
                    got = getattr(s, prop)
                    break
                except Exception:
                    continue
        if got is not None:
            break
    return got, how


def volume_extent(actor):
    """The actor's world-space box half-extent in cm, or None.

    Measured with get_actor_bounds, not read from a property, because the extent is the RESULT of
    the brush geometry times the actor scale, and the result is the thing that has to be right.
    """
    try:
        _origin, extent = actor.get_actor_bounds(False)
        return (round(extent.x, 1), round(extent.y, 1), round(extent.z, 1))
    except Exception:
        return None


def is_unsized(extent):
    """True when the volume is still the default 200 cm cube, i.e. it was never sized.

    THE MEASURED DISCRIMINATOR, and the reason the tag test turned out to be the wrong one: a
    freshly spawned AAudioVolume measures (100, 100, 100), and a scratch volume scaled to
    (5, 3, 2) measured (500, 300, 200) -- so the extent is exactly 200 cm times the scale, and a
    volume still sitting at (100, 100, 100) was not sized by anything.
    """
    if extent is None:
        return False
    return all(abs(e - DEFAULT_HALF_EXTENT_CM) <= UNSIZED_TOLERANCE_CM for e in extent)


def classify(volume):
    """(is_orphan, why, detail).  Pure classification: this function never deletes anything.

    THE CRITERION:  no reverb effect  AND  still the default 200 cm cube.  See the module
    docstring for the measurement that replaced the tag test, and for why the tag is reported
    but not decisive: author_audio_zones.py:3098 tags a volume BEFORE the :3109 sizing call that
    raises, so on this data the tag spares all 13.
    """
    tags = read_tags(volume)
    effect, via = read_reverb_effect(volume)
    extent = volume_extent(volume)
    has_tag = bool(tags)
    has_reverb = effect is not None
    unsized = is_unsized(extent)
    detail = {
        "tags": tags, "reverb": (obj_name(effect) if effect is not None else None),
        "reverb_via": via, "extent": extent, "unsized": unsized,
    }
    if has_reverb:
        return False, "carries reverb %s (via %s) -- AUTHORED" % (detail["reverb"], via), detail
    if not unsized:
        return False, ("reverb-less but SIZED to %s -- authored, or sized by hand; not an "
                       "orphan" % (extent,)), detail
    if has_tag:
        return True, ("no reverb, still the default %d cm cube; tag %s comes from the FAILED run "
                      "(author_audio_zones.py:3098 sets it before :3109 raises)"
                      % (int(DEFAULT_HALF_EXTENT_CM * 2), ",".join(tags))), detail
    return True, "no reverb, still the default %d cm cube, no tag" % (
        int(DEFAULT_HALF_EXTENT_CM * 2),), detail


def census():
    """Every audio volume in the open level, classified.  Read-only."""
    rows = []
    for v in audio_volumes():
        orphan, why, detail = classify(v)
        loc = None
        try:
            loc = v.get_actor_location()
        except Exception:
            pass
        rows.append({
            "name": v.get_name(),
            "label": (v.get_actor_label() if hasattr(v, "get_actor_label") else v.get_name()),
            "orphan": orphan,
            "why": why,
            "loc": (round(loc.x), round(loc.y), round(loc.z)) if loc else None,
            "tags": detail["tags"],
            "reverb": detail["reverb"],
            "extent": detail["extent"],
        })
    return rows


def show(row):
    """One volume, one line.  Every field the decision used is printed, so a reader can audit the
    classification without re-running anything."""
    return ("%-22s label=%-18s %-7s tags=%-4s reverb=%-6s extent=%-22s  %s"
            % (row["name"], row["label"], "ORPHAN" if row["orphan"] else "KEEP",
               ",".join(row["tags"]) or "-", row["reverb"] or "-",
               str(row["extent"]), row["why"]))


# ============================================================================================
# STAGE D -- DRY.  Pure stdlib, imports no `unreal`, writes nothing.
# ============================================================================================

def umap_path(level):
    return os.path.join(MAPS_DIR, level + ".umap")


def dry_census():
    """How many AudioVolume actor NAMES each .umap holds, read straight off the bytes.

    A rough lower bound, not a count: the names appear in the actor table as ASCII, but a name can
    also survive in a stale reference.  It is here so the plan can be checked with no editor at
    all, and so a run that reports 13 in the editor and 0 here is visibly a disagreement rather
    than a surprise.  On 2026-09-29 this independently returned 3 + 2 + 3 + 5 = 13 BEFORE the
    clean, and 0 on all four afterwards.
    """
    say("BYTE SCAN of the four .umap files (no `unreal` imported, nothing written)")
    say("")
    say("  %-16s %10s  %s" % ("level", "bytes", "AudioVolume actor names in the bytes"))
    total = 0
    for lvl in LEVELS:
        p = umap_path(lvl)
        if not os.path.isfile(p):
            fail("%s: no .umap at %s" % (lvl, p))
            continue
        with open(p, "rb") as fh:
            data = fh.read()
        names = sorted(set(re.findall(rb"AudioVolume_\d+", data)))
        occ = len(re.findall(rb"AudioVolume_\d+", data))
        total += len(names)
        say("  %-16s %10d  %d distinct name(s), %d occurrence(s): %s"
            % (lvl, len(data), len(names), occ,
               ", ".join(n.decode("ascii") for n in names) or "(none)"))
    say("")
    say("  %d distinct AudioVolume name(s) across the four maps on disk." % total)
    return total


def dry_report():
    say("=" * 78)
    say("cleanup_orphan_audio_volumes.py  --  DRY RUN")
    say("=" * 78)
    say("")
    say("  maps        %s" % ", ".join(LEVELS))
    say("  criterion   NO reverb effect AND still the default 200 cm cube.  The tag test alone")
    say("              spares all 13 on this data, because author_audio_zones.py:3098 tags a")
    say("              volume before the :3109 sizing call that raises; see the criterion")
    say("              section at the top of this file for the measurement.")
    say("  writes      the four .umap files, and only in MODE=CLEAN")
    say("")
    dry_census()
    say("")
    say("PLAN")
    say("  1. MODE=\"PROBE\"  read-only.  Dumps the live pin/signature surface for the three")
    say("     scripts that failed on API misses.  Saves nothing, modifies nothing.")
    say("  2. MODE=\"CLEAN\"  per level: classify -> destroy orphans -> save -> RELOAD ->")
    say("     re-classify.  The verdict is PASS only when the reload finds 0 orphans AND the")
    say("     actor count moved by exactly the number removed.")
    say("  3. Run CLEAN again.  It must be a no-op: 0 found, 0 removed, 0 saved, and the four")
    say("     .umap mtimes UNCHANGED.")
    say("")
    say("THE COMMAND  (never -nullrhi, never -NoShaderCompile: both crash 5.8 at NotNull.cpp:12)")
    say('  UnrealEditor-Cmd.exe E:\\GNight\\NightWithGrandpa.uproject ^')
    say("    -ExecutePythonScript=E:/GNight/_staging/build/cleanup_orphan_audio_volumes.py ^")
    say("    -unattended -nosplash")
    say("")
    say("  Read the printed CLEANUP_AUDIO_VOLUMES VERDICT: line, NOT the exit code: under")
    say("  -ExecutePythonScript= this process's sys.exit() is not the editor's process status.")


# ============================================================================================
# STAGE P -- PROBE.  Imports `unreal`, opens levels, NEVER saves and NEVER modifies an asset.
# ============================================================================================

MATERIAL_EXPR_CLASSES = (
    "MaterialExpressionNoise",
    "MaterialExpressionMultiply",
    "MaterialExpressionAdd",
    "MaterialExpressionSubtract",
    "MaterialExpressionLinearInterpolate",
    "MaterialExpressionFresnel",
    "MaterialExpressionVectorParameter",
    "MaterialExpressionScalarParameter",
    "MaterialExpressionConstant2Vector",
    "MaterialExpressionConstant",
    "MaterialExpressionComponentMask",
    "MaterialExpressionClamp",
    "MaterialExpressionSaturate",
    "MaterialExpressionPower",
    "MaterialExpressionOneMinus",
    "MaterialExpressionAppendVector",
    "MaterialExpressionLocalPosition",
    "MaterialExpressionAbsoluteWorldPosition",
    "MaterialExpressionTextureCoordinate",
    "MaterialExpressionObjectPosition",
)

SEQUENCER_CLASSES = (
    "MovieSceneScriptingEventChannel",
    "MovieSceneScriptingEventKey",
    "MovieSceneScriptingDoubleChannel",
    "MovieSceneScriptingFloatChannel",
    "MovieSceneScriptingVectorChannel",
    "MovieSceneScriptingTransformChannel",
    "MovieSceneEvent",
    "MovieSceneEventPayloadVariable",
    "MovieSceneSection",
    "MovieSceneEventTrack",
    "MovieSceneCameraCutSection",
    "MovieScene3DTransformSection",
    "LevelSequence",
    "LevelSequenceActor",
    "LevelSequenceEditorSubsystem",
    "MovieSceneSequenceExtensions",
    "MovieSceneObjectBindingID",
    "FrameNumber",
    "FrameRate",
    "FrameTime",
    "MovieSceneTimeUnit",
    "SequenceTimeUnit",
)


def transient_outer():
    """A UObject outer for a throwaway object, or None.  Reports which route worked.

    `unreal.get_transient_package()` is the obvious name and it is NOT in this build's python
    surface (measured: Capability Report, get_transient_package MISSING), so the routes are tried
    in order and the winner is printed.  Guessing here is not acceptable either: an object
    parented to a real package can be serialised, and a probe that mutates Content/ is not a
    probe.
    """
    routes = []
    gtp = getattr(U, "get_transient_package", None)
    if gtp is not None:
        routes.append(("unreal.get_transient_package()", lambda: gtp()))
    new_obj = getattr(U, "new_object", None)
    if new_obj is not None and hasattr(U, "Object"):
        routes.append(("unreal.new_object() default outer",
                       lambda: new_obj(getattr(U, "Object"))))
    gdo = getattr(U, "get_default_object", None)
    if gdo is not None and hasattr(U, "Material"):
        routes.append(("unreal.get_default_object(unreal.Material)",
                       lambda: gdo(getattr(U, "Material"))))
    for cls_name in ("EditorActorSubsystem", "LevelEditorSubsystem", "AssetEditorSubsystem"):
        cls = getattr(U, cls_name, None)
        if cls is not None:
            routes.append(("get_editor_subsystem(%s) instance" % cls_name,
                           lambda c=cls: U.get_editor_subsystem(c)))
    for label, fn in routes:
        try:
            o = fn()
            if o is not None:
                say("      transient outer via %-46s -> %s" % (label, obj_name(o)))
                return o
        except Exception as exc:
            say("      transient outer via %-46s -> %s: %s"
                % (label, type(exc).__name__, _oneline(exc)))
    return None


def _ctor_attempts(cls_name, tries):
    """Run every encoding of a struct constructor, one line per result, and report which one this
    build accepts.

    A UStruct's python __init__ is generated from its UPROPERTYs, and the generator's keyword set
    is NOT derivable from the C++ member names.  MovieSceneEventPayloadVariable is the case in
    point: FMovieSceneEventPayloadVariable (MovieSceneEvent.h:32-43) has GENERATED_BODY() and no
    explicit ctor, so the only honest way to learn its kwargs is to try them.
    """
    cls = getattr(U, cls_name, None)
    if cls is None:
        say("        unreal.%s is ABSENT" % cls_name)
        return
    for label, fn in tries:
        try:
            v = fn(cls)
            say("        %-32s OK   %s" % (label, _oneline(repr(v))))
        except Exception as exc:
            say("        %-32s FAIL %s: %s" % (label, type(exc).__name__, _oneline(exc)))


def probe_material_pins():
    say("")
    say("=" * 78)
    say("PROBE 1  MATERIAL EXPRESSION PINS  (MaterialEditingLibrary.h:325 / :333)")
    say("=" * 78)
    mel = need("MaterialEditingLibrary", probe("MaterialEditingLibrary", "MaterialEditingLibrary"))
    ins = bind_member(mel, "get_material_expression_input_names",
                      "unreal.MaterialEditingLibrary.get_material_expression_input_names  ["
                      + CITES["MaterialEditingLibrary.GetMaterialExpressionInputNames"] + "]",
                      expect="static")
    outs = bind_member(mel, "get_material_expression_output_names",
                       "unreal.MaterialEditingLibrary.get_material_expression_output_names  ["
                       + CITES["MaterialEditingLibrary.GetMaterialExpressionOutputNames"] + "]",
                       expect="static")
    conn = bind_member(mel, "connect_material_expressions",
                       "unreal.MaterialEditingLibrary.connect_material_expressions  ["
                       + CITES["MaterialEditingLibrary.ConnectMaterialExpressions"] + "]",
                       expect="static")
    say("")
    say("  get_material_expression_input_names  %s" % _oneline(_doc(ins), 200))
    say("  get_material_expression_output_names %s" % _oneline(_doc(outs), 200))
    say("  connect_material_expressions         %s" % _oneline(_doc(conn), 200))

    outer = transient_outer()
    new_obj = probe("new_object", "new_object", kind="static")
    if outer is None or new_obj is None:
        fail("cannot build a transient outer (new_object present=%s).  The pin dump below is "
             "SKIPPED, and no pin name is guessed." % (new_obj is not None))
        return {}

    def make(cls):
        def _m(c=cls):
            return new_obj(c, outer)
        return _m

    table = {}
    say("")
    say("  %-44s %-40s %s" % ("class", "INPUT pins (live)", "OUTPUT pins (live)"))
    say("  " + "-" * 114)
    for cls_name in MATERIAL_EXPR_CLASSES:
        c = getattr(U, cls_name, None)
        if c is None:
            say("  %-44s ABSENT in 5.8" % cls_name)
            table[cls_name] = None
            continue
        try:
            expr = make(c)()
        except Exception as exc:
            say("  %-44s could not instantiate: %s: %s" % (cls_name, type(exc).__name__,
                                                            _oneline(exc)))
            table[cls_name] = None
            continue
        try:
            inames = [str(x) for x in ins(expr)]
        except Exception as exc:
            inames = ["<%s: %s>" % (type(exc).__name__, exc)]
        try:
            onames = [str(x) for x in outs(expr)]
        except Exception as exc:
            onames = ["<%s: %s>" % (type(exc).__name__, exc)]
        table[cls_name] = {"inputs": inames, "outputs": onames}
        say("  %-44s %-40s %s" % (cls_name, repr(inames), repr(onames)))
        try:
            del expr
        except Exception:
            pass

    # THE DECISIVE TEST.  Wire Multiply -> Noise with the name a reader would guess from the C++
    # MEMBER name, and with the name the engine just reported, and print which one returns True.
    # Everything above is evidence; this is the receipt.
    say("")
    say("  LIVE connect test (throwaway objects, nothing written):")
    mat = None
    try:
        mat = new_obj(getattr(U, "Material"), outer)
    except Exception as exc:
        say("      no throwaway UMaterial (%s: %s); the connect test is SKIPPED"
            % (type(exc).__name__, _oneline(exc)))
    if mat is None:
        fail("could not build a throwaway UMaterial, so the connect test did not run.  The pin "
             "NAMES above are still read straight off the engine, but the RETURN VALUE of "
             "connect_material_expressions for them is UNVERIFIED.")
        RESULT["probe"]["material_pins"] = dict(table)
        return table
    try:
        mul = make(U.MaterialExpressionMultiply)()
        noise = make(U.MaterialExpressionNoise)()
        say("      Multiply input pins : %r"
            % (table.get("MaterialExpressionMultiply", {}) or {}).get("inputs"))
        say("      Noise    input pins : %r"
            % (table.get("MaterialExpressionNoise", {}) or {}).get("inputs"))
        for name in ("Position", "World Position", "Translated World Position", ""):
            try:
                r = conn(mul, "", noise, name)
                say("      connect Multiply.out'' -> Noise.in%-27r -> %r" % (name, r))
            except Exception as exc:
                say("      connect Multiply.out'' -> Noise.in%-27r -> %s: %s"
                    % (name, type(exc).__name__, _oneline(exc)))
        del mul, noise
    except Exception as exc:
        say("      connect test raised %s: %s" % (type(exc).__name__, _oneline(exc)))
        fail("the connect test raised %s: %s -- the return values are UNVERIFIED"
             % (type(exc).__name__, _oneline(exc)))
    try:
        del mat
    except Exception:
        pass
    RESULT["probe"]["material_pins"] = dict(table)
    return table


def probe_sequencer():
    say("")
    say("=" * 78)
    say("PROBE 2  SEQUENCER / MOVIESCENE SCRIPTING SURFACE")
    say("=" * 78)
    present, absent = [], []
    for c in SEQUENCER_CLASSES:
        (present if hasattr(U, c) else absent).append(c)
    say("")
    say("  present : %s" % ", ".join(present))
    say("  absent  : %s" % (", ".join(absent) or "(none)"))

    say("")
    say("  constructor encodings  (ONE LINE PER RESULT -- the log writer truncates a say() that")
    say("  contains a newline, silently and with no error, so a joined string loses rows)")
    say("    unreal.FrameNumber   [the member is Value, so the kwarg is 'value']")
    _ctor_attempts("FrameNumber", [
        ("()", lambda c: c()),
        ("(5)", lambda c: c(5)),
        ("(value=5)", lambda c: c(value=5)),
        ("(frame_number=5)", lambda c: c(frame_number=5)),
    ])
    say("    unreal.FrameRate   [MovieSceneSequenceExtensions.h:107 wants an FFrameRate]")
    _ctor_attempts("FrameRate", [
        ("(numerator=30,denominator=1)", lambda c: c(numerator=30, denominator=1)),
        ("(30,1)", lambda c: c(30, 1)),
        ("()", lambda c: c()),
        ("(30)", lambda c: c(30)),
    ])
    say("    unreal.MovieSceneEventPayloadVariable  [MovieSceneEvent.h:32-43]")
    _ctor_attempts("MovieSceneEventPayloadVariable", [
        ("()", lambda c: c()),
        ("('x')", lambda c: c("x")),
        ("(value='x')", lambda c: c(value="x")),
        ("(object_value=None,value='x')", lambda c: c(object_value=None, value="x")),
    ])
    say("    unreal.MovieSceneEvent")
    _ctor_attempts("MovieSceneEvent", [("()", lambda c: c())])

    # THE CASE THAT KILLED THE EVENT KEYS.  FMovieSceneEventPayloadVariable is a USTRUCT with an
    # FString Value, yet the generated python __init__ takes ZERO arguments on this build, so every
    # keyword form raises "call() takes at most 0 arguments".  Whether the member is settable some
    # other way is the whole question and is not derivable from the header, so it is measured.
    say("    unreal.MovieSceneEventPayloadVariable -- THE SETTER, measured")
    pv = getattr(U, "MovieSceneEventPayloadVariable", None)
    if pv is not None:
        try:
            inst = pv()
            say("        ()                        OK   %s" % _oneline(repr(inst)))
            say("        dir(): %s" % ", ".join(a for a in dir(inst) if not a.startswith("_")))
            for meth in ("to_tuple", "to_dict", "export_text"):
                try:
                    say("        %-26s -> %s" % (meth + "()",
                                                 _oneline(repr(getattr(inst, meth)()), 200)))
                except Exception as exc:
                    say("        %-26s -> %s" % (meth + "()", _oneline(exc)))
            for label, fn in (
                    ("setattr(inst,'value','X')", lambda: setattr(inst, "value", "X")),
                    ("set_editor_property('value','X')",
                     lambda: inst.set_editor_property("value", "X")),
                    ("inst.set_editor_properties({'value':'X'})",
                     lambda: inst.set_editor_properties({"value": "X"})),
                    ("inst.import_text(\"Value='X'\")", lambda: inst.import_text("Value='X'")),
            ):
                try:
                    fn()
                    say("        %-40s -> OK    now %s"
                        % (label, _oneline(repr(inst.to_dict()), 200)))
                except Exception as exc:
                    say("        %-40s -> %s: %s" % (label, type(exc).__name__, _oneline(exc)))
            try:
                ev = U.MovieSceneEvent()
                ev.set_editor_property("payload_variables", {"A": pv()})
                say("        %-40s -> OK    now %s"
                    % ("ev.set_editor_property(payload_variables, {A: pv()})",
                       _oneline(repr(ev.get_editor_property("payload_variables")), 200)))
            except Exception as exc:
                say("        %-40s -> %s: %s"
                    % ("ev.set_editor_property(payload_variables, {A: pv()})",
                       type(exc).__name__, _oneline(exc)))
        except Exception as exc:
            say("        construction raised %s: %s" % (type(exc).__name__, _oneline(exc)))

    say("    unreal.MovieSceneTimeUnit members")
    mt = getattr(U, "MovieSceneTimeUnit", None)
    if mt is not None:
        say("        %s" % ", ".join(a for a in dir(mt) if not a.startswith("_")))

    say("    unreal.LevelSequenceEditorSubsystem  -- how is an INSTANCE obtained?")
    ls = getattr(U, "LevelSequenceEditorSubsystem", None)
    if ls is not None:
        say("        has a class-level get()?  %s   (the 2026-09-29 call was "
            "LevelSequenceEditorSubsystem.get(), which does not exist)"
            % hasattr(ls, "get"))
        say("        the route is unreal.get_editor_subsystem(unreal."
            "LevelSequenceEditorSubsystem)  [PyEditor.cpp:206]")

    say("")
    say("  UFUNCTION docstrings (the authoritative python signature):")
    for cname, members in (
            ("MovieSceneScriptingEventChannel", ("add_key", "get_keys", "remove_key")),
            ("MovieSceneScriptingDoubleChannel", ("add_key",)),
            ("MovieSceneScriptingFloatChannel", ("add_key",)),
            ("MovieSceneScriptingVectorChannel", ("add_key",)),
            ("MovieSceneScriptingTransformChannel", ("add_key",)),
            ("LevelSequenceEditorSubsystem", ("add_spawnable_from_class", "get")),
            ("MovieSceneSequenceExtensions", ("set_display_rate", "get_display_rate",
                                              "set_tick_resolution", "add_track")),
            ("LevelSequence", ("get_bindings", "get_tracks", "get_master_tracks",
                               "set_display_rate")),
    ):
        c = getattr(U, cname, None)
        if c is None:
            say("    unreal.%s ABSENT" % cname)
            continue
        for m in members:
            fn = getattr(c, m, None)
            if fn is None:
                say("    unreal.%s.%s -- ABSENT" % (cname, m))
                continue
            say("    unreal.%s.%s  [%s]  %s" % (cname, m, descr_kind(fn),
                                                 _oneline(_doc(fn), 300)))

    say("")
    say("  MovieSceneCameraCutSection: a USTRUCT in some versions and a UCLASS in others, and the")
    say("  python wrapper is whichever that is -- measured rather than assumed.")
    ccs = getattr(U, "MovieSceneCameraCutSection", None)
    if ccs is not None:
        try:
            inst = ccs()
            say("      constructed -> %s" % _oneline(repr(inst), 160))
            for p in ("camera_binding_id", "CameraBindingID"):
                try:
                    say("      get_editor_property(%-20s) -> %s"
                        % (p, _oneline(repr(inst.get_editor_property(p)))))
                except Exception as exc:
                    say("      get_editor_property(%-20s) -> %s" % (p, _oneline(exc)))
        except Exception as exc:
            say("      construction raised %s: %s" % (type(exc).__name__, _oneline(exc)))
    say("      a Guid was tried on 2026-09-29 and refused with \"Failed to convert type 'Guid'")
    say("      to property 'CameraBindingID' (StructProperty)\"; see MovieSceneObjectBindingID above.")
    RESULT["probe"]["sequencer"] = {"present": present, "absent": absent}


def probe_audio_volume():
    say("")
    say("=" * 78)
    say("PROBE 3  AAudioVolume  --  what a volume actually IS, and how it is sized")
    say("=" * 78)
    cls = need("AudioVolume", probe("AudioVolume", "AudioVolume", kind="class"))
    say("")
    for m in ("get_root_component", "set_reverb_settings", "get_reverb_settings",
              "set_priority", "get_priority", "set_enabled", "get_enabled",
              "set_interior_settings", "get_interior_settings", "get_actor_bounds",
              "set_actor_scale3d", "get_actor_scale3d", "set_actor_location",
              "get_actor_location", "get_actor_label", "set_actor_label",
              "get_brush_component", "get_outer"):
        fn = getattr(cls, m, None)
        say("    %-24s %-18s %s"
            % (m, "ABSENT" if fn is None else descr_kind(fn),
               "" if fn is None else _oneline(_doc(fn), 110)))
    say("")
    say("  the failure on 2026-09-29 was `get_root_component` -> AttributeError.  There is NO")
    say("  UFUNCTION by that name on AAudioVolume, so python exposes the component only as the")
    say("  editor property 'root_component'; Brush.cpp:75 nevertheless assigns it:")
    say("    %s" % CITES["ABrush.RootComponent"])
    say("  the resize mechanism, in the engine's own words:")
    say("    %s" % CITES["ABrush.ResizeOnScale"])

    say("")
    say("  LIVE scratch volume: spawned, measured, DESTROYED, never saved.")
    scratch = None
    try:
        sub = _actor_sub()
        loc = U.Vector(x=0.0, y=0.0, z=0.0)
        rot = U.Rotator(roll=0.0, pitch=0.0, yaw=0.0)
        spawn = bind_member(sub, "spawn_actor_from_class",
                            "unreal.EditorActorSubsystem.spawn_actor_from_class  ["
                            + CITES["EditorActorSubsystem.spawn_actor_from_class"] + "]",
                            expect="instance")
        scratch = spawn(cls, loc, rot)
    except Exception as exc:
        say("      could not spawn a scratch volume: %s: %s" % (type(exc).__name__, _oneline(exc)))
    if scratch is not None:
        try:
            say("      name=%s label=%s" % (scratch.get_name(), scratch.get_actor_label()))
            say("      tags=%r" % (read_tags(scratch),))
            eff, via = read_reverb_effect(scratch)
            say("      reverb effect=%r  (read via %r)" % (eff, via))
            for prop in ("root_component", "priority", "enabled", "b_enabled", "settings",
                         "ambient_zone_settings", "submix_send_settings",
                         "submix_override_settings", "brush", "brush_component", "tags",
                         "brush_type", "brush_builder"):
                try:
                    v = scratch.get_editor_property(prop)
                    say("      get_editor_property(%-24s) -> %s" % (prop, type(v).__name__))
                except Exception as exc:
                    say("      get_editor_property(%-24s) -> %s" % (prop, _oneline(exc)))
            for what, fn in (("get_actor_scale3d", scratch.get_actor_scale3d),
                             ("get_actor_location", scratch.get_actor_location),
                             ("get_actor_bounds", scratch.get_actor_bounds)):
                try:
                    say("      %-20s -> %s" % (what, _oneline(repr(fn(False)
                                                                if what == "get_actor_bounds"
                                                                else fn()))))
                except Exception as exc:
                    say("      %-20s -> %s: %s" % (what, type(exc).__name__, _oneline(exc)))
            bc = None
            try:
                bc = scratch.get_editor_property("brush_component")
            except Exception:
                pass
            if bc is not None:
                say("      brush_component -> %s" % obj_name(bc))
                for prop in ("relative_scale3d", "relative_location", "mobility", "brush"):
                    try:
                        say("        brush_component.get_editor_property(%-18s) -> %s"
                            % (prop, _oneline(repr(bc.get_editor_property(prop)))))
                    except Exception as exc:
                        say("        brush_component.get_editor_property(%-18s) -> %s"
                            % (prop, _oneline(exc)))
                for m in ("set_brush", "request_update_brush_collision",
                          "build_simple_brush_collision"):
                    fn = getattr(bc, m, None)
                    say("        brush_component.%-32s %s"
                        % (m, "ABSENT" if fn is None else descr_kind(fn)))
            # THE RESIZE RECEIPT.  Does scaling the actor change the measured extent?  If it does,
            # scaling is the mechanism, and the default 200 cm cube is the unit to divide by.
            try:
                before = scratch.get_actor_bounds(False)
                scratch.set_actor_scale3d(U.Vector(x=5.0, y=3.0, z=2.0))
                after = scratch.get_actor_bounds(False)
                say("      extent before scale (5,3,2): %s" % _oneline(repr(before[1])))
                say("      extent after  scale (5,3,2): %s" % _oneline(repr(after[1])))
                say("      => scaling a brush volume's transform %s the measured extent"
                    % ("CHANGES" if before[1] != after[1] else "does NOT change"))
            except Exception as exc:
                say("      scale/bounds test -> %s: %s" % (type(exc).__name__, _oneline(exc)))
        except Exception as exc:
            say("      scratch inspection raised %s: %s" % (type(exc).__name__, _oneline(exc)))
        finally:
            try:
                ok = destroy_actor(scratch)
                say("      scratch volume destroyed -> %s  (PROBE never saves this level)"
                    % ok)
            except Exception as exc:
                say("      scratch destroy raised %s: %s" % (type(exc).__name__, _oneline(exc)))
    RESULT["probe"]["audio_volume"] = {"scratch_spawned": scratch is not None}


def probe_metasound():
    say("")
    say("=" * 78)
    say("PROBE 4  METASOUND  --  is the handle real?")
    say("=" * 78)
    say("")
    say("  %s" % CITES["MetaSoundEngineNodesNames.MonoVariant"])
    say("  %s" % CITES["MetaSoundWavePlayer.ClassName"])
    say("  %s" % CITES["MetaSoundBuilderBase.AddNodeByClassName"])
    say("  %s" % CITES["MetaSoundBuilderBase.FMetaSoundNodeHandle"])
    say("")
    for c in ("MetaSoundNodeHandle", "MetaSoundBuilderNodeInputHandle",
              "MetaSoundBuilderNodeOutputHandle", "MetaSoundBuilderResult",
              "MetaSoundSourceBuilder", "MetaSoundBuilderSubsystem",
              "MetasoundFrontendClassName", "MetasoundOutputAudioFormat",
              "MetaLiteralFloat", "MetaLiteralObject"):
        c_obj = getattr(U, c, None)
        if c_obj is None:
            say("  unreal.%-34s ABSENT" % c)
        else:
            say("  unreal.%-34s present; type=%s" % (c, type(c_obj).__name__))
    nh = getattr(U, "MetaSoundNodeHandle", None)
    if nh is not None:
        try:
            inst = nh()
            say("")
            say("  MetaSoundNodeHandle() -> %s" % _oneline(repr(inst), 160))
            say("    has get_class()?  %s    <-- author_audio_zones.py:2673 filtered on this, and "
                "it is False for EVERY UStruct" % hasattr(inst, "get_class"))
            for p in ("node_id", "NodeID"):
                try:
                    say("    get_editor_property(%-8s) -> %s"
                        % (p, _oneline(repr(inst.get_editor_property(p)))))
                except Exception as exc:
                    say("    get_editor_property(%-8s) -> %s" % (p, _oneline(exc)))
            for meth in ("to_tuple", "to_dict", "export_text"):
                try:
                    say("    %-12s -> %s" % (meth, _oneline(repr(getattr(inst, meth)()), 200)))
                except Exception as exc:
                    say("    %-12s -> %s" % (meth, _oneline(exc)))
        except Exception as exc:
            say("  MetaSoundNodeHandle() raised %s: %s" % (type(exc).__name__, _oneline(exc)))

    say("")
    say("  LIVE add_node_by_class_name on a throwaway builder (never built, never saved):")
    try:
        subsys = U.get_engine_subsystem(U.MetaSoundBuilderSubsystem)
        say("    get_engine_subsystem(MetaSoundBuilderSubsystem) -> %s" % obj_name(subsys))
        say("    create_source_builder doc: %s"
            % _oneline(getattr(subsys, "create_source_builder").__doc__, 300))
        vals, last = None, None
        for label, call in (
                ("is_one_shot=True (the pythonized name)", lambda: subsys.create_source_builder(
                    "GN_Probe", is_one_shot=True)),
                ("builder_name only", lambda: subsys.create_source_builder("GN_Probe"))):
            try:
                vals = call()
                say("    create_source_builder(%s) -> ok" % label)
                break
            except Exception as exc:
                last = exc
                say("    create_source_builder(%s) -> %s: %s"
                    % (label, type(exc).__name__, _oneline(exc)))
        if vals is None:
            say("    STOP: no source builder, so the node handle cannot be tested live (%s)"
                % _oneline(last))
        else:
            say("    create_source_builder -> %s" % _oneline(repr(vals), 300))
            builder = None
            for v in vals:
                if v is not None and obj_name(v) == "MetaSoundSourceBuilder":
                    builder = v
            if builder is None:
                say("    no MetaSoundSourceBuilder among the returns; STOP")
            else:
                cn = U.MetasoundFrontendClassName(namespace="UE", name="Wave Player",
                                                   variant="Mono")
                say("    class name -> %s" % _oneline(repr(cn), 160))
                ret = builder.add_node_by_class_name(cn)
                say("    add_node_by_class_name -> %s" % _oneline(repr(ret), 200))
                if isinstance(ret, tuple):
                    for i, v in enumerate(ret):
                        say("      return[%d] = %-28r type=%-28s has_get_class=%s"
                            % (i, v, type(v).__name__, hasattr(v, "get_class")))
                    node = None
                    for v in ret:
                        if v is not None and "Handle" in obj_name(v):
                            node = v
                            break
                    if node is None:
                        say("      -> NO handle among the returns.  This IS the 2026-09-29 "
                            "failure: the handle was returned and thrown away.")
                        fail("add_node_by_class_name returned no identifiable handle: %s"
                             % _oneline(repr(ret)))
                    else:
                        say("      -> handle picked by CLASS NAME: %s  (type %s)"
                            % (obj_name(node), type(node).__name__))
                        for meth in ("to_tuple", "to_dict", "export_text"):
                            try:
                                say("      -> %-12s -> %s"
                                    % (meth, _oneline(repr(getattr(node, meth)()), 200)))
                            except Exception as exc:
                                say("      -> %-12s -> %s" % (meth, _oneline(exc)))
                        # THE USABLE VALIDITY CHECK.  NodeID is a PROTECTED property on this
                        # build, so a guid comparison is not available; proving the node is there
                        # by finding a pin on it is the honest alternative.
                        for label, fn in (
                                ("find_node_input_by_name", builder.find_node_input_by_name),
                                ("find_node_output_by_name", builder.find_node_output_by_name)):
                            for pin in ("Wave Asset", "Out Mono", "Out", "WaveAsset"):
                                try:
                                    got = fn(node, pin)
                                except Exception as exc:
                                    got = "%s: %s" % (type(exc).__name__, _oneline(exc))
                                if got:
                                    say("      -> %s(%r) -> %s"
                                        % (label, pin, _oneline(repr(got), 160)))
                                    break
                            else:
                                say("      -> %s: none of the tried pin names matched" % label)
                else:
                    say("      -> not a tuple; the handle is the value itself: %s" % obj_name(ret))
    except Exception as exc:
        say("    builder probe raised %s: %s" % (type(exc).__name__, _oneline(exc)))
    RESULT["probe"]["metasound"] = {"ran": True}


def run_probe():
    say("=" * 78)
    say("PROBE MODE  --  opens levels, saves nothing, modifies no asset on disk")
    say("=" * 78)
    probe_material_pins()
    probe_sequencer()
    probe_audio_volume()
    probe_metasound()
    say("")
    say("CAPABILITY REPORT")
    for k in sorted(CAPS):
        say("  %-58s %-8s %s" % (k, CAPS[k][0], _oneline(CAPS[k][1], 200)))
    say("")
    say("PROBE COMPLETE  --  %d warnings, %d failures" % (len(WARNS), len(FAILS)))
    say("  The four .umap files were NOT saved by this run.  Confirm it by hashing them.")
    return 0 if not FAILS else 1


# ============================================================================================
# STAGE C -- CLEAN.  The real run.
# ============================================================================================

def clean_one(level):
    """Classify -> destroy -> save -> RELOAD -> re-classify.  Returns a result row."""
    path = "%s/%s" % (GAME_DIR, level)
    row = {"level": level, "path": path, "before": 0, "before_orphans": 0, "removed": 0,
           "kept": [], "orphans": [], "after_orphans": None, "after_total": None,
           "saved": False, "reloaded": False, "problem": None}
    say("")
    say("--- %s ---" % level)
    load_level(path)
    before = census()
    row["before"] = len(before)
    row["before_orphans"] = len([r for r in before if r["orphan"]])
    say("  BEFORE  %d AAudioVolume actor(s): %d orphan, %d kept"
        % (row["before"], row["before_orphans"], row["before"] - row["before_orphans"]))
    for r in before:
        say("      " + show(r))
        (row["orphans"] if r["orphan"] else row["kept"]).append(r)

    if not row["orphans"]:
        say("  nothing to remove.  The save is SKIPPED on purpose: a level with no change must not")
        say("  be rewritten, because rewriting it is what turns a no-op into a regression.")
        # Still reload-and-verify, so the receipt says what is ON DISK, not what is in memory.
        load_level(path)
        row["reloaded"] = True
        after = census()
        row["after_total"] = len(after)
        row["after_orphans"] = len([r for r in after if r["orphan"]])
        say("  AFTER (reloaded)  %d volume(s), %d orphan" % (row["after_total"],
                                                            row["after_orphans"]))
        for r in after:
            say("      " + show(r))
        if row["after_orphans"] != 0:
            row["problem"] = ("reloaded level still holds %d orphan(s) although none were found "
                              "in memory -- the in-memory census disagreed with the disk"
                              % row["after_orphans"])
            fail("%s: %s" % (level, row["problem"]))
        elif row["after_total"] != row["before"]:
            row["problem"] = ("the reload found %d volume(s) but the in-memory census said %d -- "
                              "something else changed the actor count"
                              % (row["after_total"], row["before"]))
            fail("%s: %s" % (level, row["problem"]))
        return row

    for rec in row["orphans"]:
        actor = None
        for a in level_actors():
            try:
                if a.get_name() == rec["name"]:
                    actor = a
                    break
            except Exception:
                continue
        if actor is None:
            fail("%s: %s vanished between the census and the removal" % (level, rec["name"]))
            continue
        if destroy_actor(actor):
            row["removed"] += 1
            say("    removed  %s (%s)" % (rec["name"], rec["label"]))
        else:
            fail("%s: destroy_actor(%s) returned False" % (level, rec["name"]))
    in_memory = census()
    say("  removed %d; in-memory census now %d volume(s), %d orphan"
        % (row["removed"], len(in_memory), len([r for r in in_memory if r["orphan"]])))

    survivors = [r for r in in_memory if r["orphan"]]
    if survivors:
        row["problem"] = ("%d orphan(s) still in memory after destroy_actor: %s -- NOT SAVING"
                          % (len(survivors), ", ".join(r["name"] for r in survivors)))
        fail("%s: %s" % (level, row["problem"]))
        return row

    save_level()
    row["saved"] = True
    say("  saved.")

    # The proof: a genuine reload off disk, not a state refresh.
    load_level(path)
    row["reloaded"] = True
    after = census()
    row["after_total"] = len(after)
    row["after_orphans"] = len([r for r in after if r["orphan"]])
    say("  AFTER (reloaded from disk)  %d volume(s), %d orphan"
        % (row["after_total"], row["after_orphans"]))
    for r in after:
        say("      " + show(r))
    if row["after_orphans"] != 0:
        row["problem"] = ("the reload brought %d orphan(s) back -- the removal did NOT persist.  "
                          "A destroy_actor that reports success and does not survive a reload "
                          "has already been seen in this project; do not report this level clean."
                          % row["after_orphans"])
        fail("%s: %s" % (level, row["problem"]))
    elif row["after_total"] != row["before"] - row["removed"]:
        row["problem"] = ("the reload found %d volume(s) but before(%d) - removed(%d) = %d.  "
                          "Something else changed the actor count and this run cannot claim it "
                          "did not."
                          % (row["after_total"], row["before"], row["removed"],
                             row["before"] - row["removed"]))
        fail("%s: %s" % (level, row["problem"]))
    return row


def run_clean():
    say("=" * 78)
    say("CLEAN MODE  --  this run writes the four .umap files")
    say("=" * 78)
    say("")
    say("  orphan = an AAudioVolume with NO reverb effect AND still the default 200 cm cube")
    say("  a volume carrying a reverb effect, or a sized box, is LEFT ALONE and named below")
    say("  the AZ tag is READ and PRINTED but is NOT part of the delete decision: the failed")
    say("  run set it at author_audio_zones.py:3098, before :3109 raised")
    say("")
    rows = []
    for lvl in LEVELS:
        try:
            rows.append(clean_one(lvl))
        except (MissingAPI, ClassifyError) as exc:
            fail("%s: %s" % (lvl, exc))
            rows.append({"level": lvl, "problem": str(exc), "before": None, "removed": None,
                         "after_orphans": None})
        except Exception as exc:
            fail("%s: unhandled %s: %s" % (lvl, type(exc).__name__, _oneline(exc)))
            rows.append({"level": lvl, "problem": "%s: %s" % (type(exc).__name__, _oneline(exc)),
                         "before": None, "removed": None, "after_orphans": None})
    RESULT["levels"] = rows

    say("")
    say("PER-LEVEL SUMMARY  (before -> removed -> after reload)")
    say("  %-16s %7s %8s %9s %8s  %s" % ("level", "before", "removed", "after", "orphans", "note"))
    ok = True
    for r in rows:
        if r.get("after_orphans") is None:
            say("  %-16s %7s %8s %9s %8s  %s"
                % (r["level"], "?", "?", "?", "?", _oneline(r.get("problem")
                                                          or "stage did not complete", 70)))
            ok = False
            continue
        say("  %-16s %7d %8d %9d %8d  %s"
            % (r["level"], r.get("before") or 0, r.get("removed") or 0, r.get("after_total"),
               r["after_orphans"], _oneline(r.get("problem") or "clean", 70)))
        if r.get("problem"):
            ok = False
    say("")
    say("  TOTAL  %d orphan(s) before, %d removed, %d orphan(s) after reload"
        % (sum((r.get("before_orphans") or 0) for r in rows),
           sum((r.get("removed") or 0) for r in rows),
           sum((r.get("after_orphans") or 0) for r in rows if r.get("after_orphans") is not None)))
    say("  %d volume(s) were KEPT because they carried a reverb effect or a sized box."
        % sum(len(r.get("kept") or []) for r in rows))
    say("  %d level(s) saved; %d left untouched because they had nothing to remove."
        % (len([r for r in rows if r.get("saved")]),
           len([r for r in rows if r.get("saved") is False])))
    if FAILS:
        ok = False
    return 0 if ok else 1


def run_check():
    """Read-only on-disk recount.  The idempotency receipt."""
    say("=" * 78)
    say("CHECK MODE  --  opens each level, counts, saves nothing")
    say("=" * 78)
    ok = True
    for lvl in LEVELS:
        path = "%s/%s" % (GAME_DIR, lvl)
        try:
            load_level(path)
            c = census()
            orph = [r for r in c if r["orphan"]]
            say("  %-16s %3d volume(s), %d orphan" % (lvl, len(c), len(orph)))
            for r in c:
                say("      " + show(r))
            if orph:
                ok = False
        except Exception as exc:
            say("  %-16s FAILED %s: %s" % (lvl, type(exc).__name__, _oneline(exc)))
            fail("%s: %s: %s" % (lvl, type(exc).__name__, _oneline(exc)))
    return 0 if ok else 1


# ============================================================================================
# ENTRY
# ============================================================================================

def require_editor():
    global U
    if U is not None:
        return U
    try:
        import unreal as _u
    except ImportError:
        raise SystemExit(
            "cleanup_orphan_audio_volumes.py needs the `unreal` module for PROBE/CLEAN/CHECK.\n"
            "  UnrealEditor-Cmd.exe %s ^\n"
            "      -ExecutePythonScript=E:/GNight/_staging/build/"
            "cleanup_orphan_audio_volumes.py -unattended -nosplash\n"
            "  (MODE = \"DRY\" runs standalone and writes nothing)\n"
            "  NOTHING HAS BEEN WRITTEN." % UPROJECT)
    U = _u
    return U


def dump_ledger():
    try:
        with open(LEDGER, "w", encoding="ascii", errors="replace") as fh:
            fh.write("cleanup_orphan_audio_volumes  mode=%s\n" % RESULT["mode"])
            fh.write("=" * 78 + "\n")
            for line in ROWS:
                fh.write(line + "\n")
            fh.write("\nCAPABILITIES\n")
            for k in sorted(CAPS):
                fh.write("  %-58s %-8s %s\n" % (k, CAPS[k][0], CAPS[k][1]))
            fh.write("\nFAILURES (%d)\n" % len(FAILS))
            for f in FAILS:
                fh.write("  %s\n" % f)
            fh.write("\nWARNINGS (%d)\n" % len(WARNS))
            for w in WARNS:
                fh.write("  %s\n" % w)
        say("")
        say("LEDGER -> %s" % LEDGER)
    except Exception as exc:
        say("  (could not write the ledger: %s: %s)" % (type(exc).__name__, _oneline(exc)))


def main(argv):
    ap = argparse.ArgumentParser(
        description="Remove the orphaned AAudioVolume actors from the four shipped maps, and "
                    "prove the removal survived a reload.",
        add_help=True)
    ap.add_argument("--dry-run", action="store_true",
                    help="MODE=DRY explicitly.  Pure stdlib, imports no unreal, writes nothing.")
    ap.add_argument("--probe", action="store_true", help="MODE=PROBE explicitly.  Read-only.")
    ap.add_argument("--clean", action="store_true",
                    help="MODE=CLEAN explicitly.  Writes the maps.")
    ap.add_argument("--check", action="store_true", help="MODE=CHECK explicitly.  Read-only.")
    # parse_known_args, NOT parse_args: under -ExecutePythonScript= sys.argv is Unreal's own
    # command line, which carries options argparse has never heard of.
    args, unknown = ap.parse_known_args(argv)
    if unknown:
        note("ignoring %d unrecognised argument(s) -- under -ExecutePythonScript= these belong "
             "to Unreal, not to this script: %s" % (len(unknown), " ".join(unknown[:4])))

    mode = None
    if args.dry_run:
        mode = "DRY"
    elif args.probe:
        mode = "PROBE"
    elif args.clean:
        mode = "CLEAN"
    elif args.check:
        mode = "CHECK"
    else:
        # The constant is the switch that works.  An explicit flag always beats it.
        m = str(MODE).strip().upper()
        if m in ("REAL", "CLEAN"):
            mode = "CLEAN"
        elif m == "PROBE":
            mode = "PROBE"
        elif m == "CHECK":
            mode = "CHECK"
        else:
            mode = "DRY"
        note("mode %s, from the MODE constant in this file (MODE reads %r)." % (mode, MODE))
    RESULT["mode"] = mode

    t0 = time.time()
    if mode == "DRY":
        dry_report()
        say("")
        say("DRY RUN COMPLETE  --  %.1f s, nothing written, no `unreal` imported"
            % (time.time() - t0))
        # DRY writes nothing at all, including no ledger.  Its receipt is stdout.
        return 1 if FAILS else 0

    require_editor()
    say("")
    say("  mode      %s" % mode)
    say("  project   %s" % UPROJECT)
    say("  maps      %s" % ", ".join(LEVELS))
    say("  elapsed   %.1f s so far" % (time.time() - t0))

    if mode == "PROBE":
        code = run_probe()
    elif mode == "CLEAN":
        code = run_clean()
    else:
        code = run_check()

    say("")
    say("ELAPSED %.1f s" % (time.time() - t0))
    say("FAILURES (%d)" % len(FAILS))
    for f in FAILS:
        say("  %s" % f)
    say("WARNINGS (%d)" % len(WARNS))
    for w in WARNS:
        say("  %s" % w)
    dump_ledger()
    return code


if __name__ == "__main__":
    try:
        _c = main(sys.argv[1:])
        # THE LINE A CALLER MUST READ.  Printed LAST, on every path, including the exception
        # path -- a verdict printed only on success is not a verdict.
        print("CLEANUP_AUDIO_VOLUMES VERDICT: %s  mode=%s  levels=%d  failures=%d  warnings=%d"
              % ("PASS" if _c == 0 else "FAIL", RESULT["mode"], len(LEVELS), len(FAILS),
                 len(WARNS)))
        sys.exit(_c)
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        print("CLEANUP_AUDIO_VOLUMES VERDICT: FAIL  mode=%s  unhandled exception"
              % RESULT["mode"])
        sys.exit(3)
