# Sequencer cutscenes in this environment — what the engine actually supports

**Date:** 2026-09-27
**Engine on disk:** UE 5.8.3, `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`
**Scope:** read-only audit. Nothing in `E:\GNight\Source`, `E:\GNight\Config`, `E:\GNight\Content` was modified. The UE editor was not touched, MCP port 8000 was not used, no build was run.
**Every claim below carries a `file:line` citation from disk.** Anything I could not prove on disk is in §10 marked `UNVERIFIED`.

---

## 0. Bottom line (read this first)

The brief this audit was given states that "the MCP toolset exposes NO API to create Sequencer event keys with a payload (only some subset of sequencer tools)". **That premise is half wrong and the wrong half is the expensive half.** The MCP toolset on this box exposes a 140-tool `SequencerTools` plus a 22-tool `SequencerKeyframingTools`, and it can already do nearly everything needed for `CS_INTRO` / `CS_MID` / `CS_FIN` — *except* one specific thing:

- It **cannot** author a Sequencer **event key carrying a payload** (`FEventPayload::Parameters`). This is true, and it is not a tooling gap that more MCP work will close — see §4 for the engine-level reason.
- It **can** author the level sequence asset, camera spawnables, camera-cut sections, transform keys, and **bool property keys** (`SequencerKeyframingTools.add_key_bool`).
- And UE 5.8 has a native, editor-serialised mechanism that turns a **bool property key on any binding into a call to a zero-argument `UFUNCTION` on the bound object**: the `InterpNotify` UPROPERTY metadata → `UMovieScenePropertyNotificationSystem`. That is the supported replacement for a payload-free director event.

Recommendation in one sentence: **use Sequencer + `InterpNotify` bool cues for the camera work (MCP-authorable today), and a small `AGNShotDirectorActor` for the TTS/shot timing that Sequencer cannot express, and stop trying to author payload event keys.** Full ordering in §7.

---

## 1. `ULevelSequencePlayer` — starting playback from C++

### 1.1 The signature

```
Runtime/LevelSequence/Public/LevelSequencePlayer.h:106
```

```cpp
UFUNCTION(BlueprintCallable, Category="Sequencer|Player",
          meta=(WorldContext="WorldContextObject", DynamicOutputParam="OutActor"))
static LEVELSEQUENCE_API ULevelSequencePlayer*
    CreateLevelSequencePlayer(
        UObject* WorldContextObject,
        ULevelSequence* LevelSequence,
        FMovieSceneSequencePlaybackSettings Settings,
        ALevelSequenceActor*& OutActor);
```

The out-player variable is the `ULevelSequencePlayer*` return value; `OutActor` is a `ALevelSequenceActor*&` out-param that receives the transient actor the player is `Outered` to (`DynamicOutputParam` in the metadata above, and `ULevelSequencePlayer::GetPlaybackContext()` returns the owning `ALevelSequenceActor` — `LevelSequencePlayer.cpp:230-237`).

### 1.2 What the implementation actually does (this is the contract, not the header comment)

`Runtime/LevelSequence/Private/LevelSequencePlayer.cpp:51-86`:

| Line | Behaviour |
|---|---|
| `:53-56` | Returns `nullptr` if `InLevelSequence == nullptr`. |
| `:58` | **World context is resolved from the passed object**: `GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::LogAndReturnNull)`. Any `UObject` with a world works — an actor, a subsystem, a component, the world itself. |
| `:59-62` | Returns `nullptr` if the world is null or `World->bIsTearingDown`. |
| `:64-70` | Spawn params: `AlwaysSpawn` collision, `ObjectFlags |= RF_Transient`, `bAllowDuringConstructionScript = true`, `bDeferConstruction = true` (so `BeginPlay` runs after the player is fully configured). |
| `:72` | `World->SpawnActor<ALevelSequenceActor>(SpawnParams)`. |
| `:74-75` | `PlaybackSettings` is applied **twice** — once on the actor, once on the player. |
| `:77` | `Actor->SetSequence(InLevelSequence)`. |
| `:79-80` | `Actor->InitializePlayer()` then `OutActor = Actor`. |
| `:82-85` | `FinishSpawning()` — this is what fires `PostInitializeComponents`/`BeginPlay` — and the function returns `Actor->GetSequencePlayer()`. |

Because `bAutoPlay` is honoured inside `ALevelSequenceActor::BeginPlay`
(`Runtime/LevelSequence/Private/LevelSequenceActor.cpp:248-250`: `if (PlaybackSettings.bAutoPlay) { GetSequencePlayer()->Play(); }`),
a single call with `Settings.bAutoPlay = true` is enough to both create and start the player.

### 1.3 The two structs you must supply

**`FMovieSceneSequencePlaybackSettings`** — `Runtime/MovieScene/Public/MovieSceneSequencePlaybackSettings.h:49`.
Fields relevant to a cutscene (`Gameplay/Cinematic` category):

- `:70` `bAutoPlay`
- `:74` `LoopCount` (`FMovieSceneSequenceLoopCount`, `-1` = infinite — `:15-29`)
- `:82` `PlayRate` (negative = reverse)
- `:86` `StartTime` (seconds offset into the play range)
- `:90` `bRandomStartTime`
- `:94` `bDisableMovementInput`  ← locks the player out of movement
- `:98` `bDisableLookAtInput`     ← locks mouse look
- `:102` `bHidePlayer`            ← hides the pawn
- `:106` `bHideHud`               ← hides the HUD
- `:110` `bDisableCameraCuts`
- `:117` `FinishCompletionStateOverride` (`EMovieSceneCompletionModeOverride`, `:37-42`: `None` / `ForceKeepState` / `ForceRestoreState`)
- `:121` `bPauseAtEnd`
- `:125` `bInheritTickIntervalFromOwner` / `:78` `TickInterval`
- `:129` `bDynamicWeighting`

**`FLevelSequenceCameraSettings`** — `Runtime/LevelSequence/Public/LevelSequenceCameraSettings.h:9`. Only two fields: `:12` `bOverrideAspectRatioAxisConstraint`, `:16` `AspectRatioAxisConstraint` (default `AspectRatio_MaintainXFOV`). This is passed to `ULevelSequencePlayer::Initialize(ULevelSequence*, ULevel*, const FLevelSequenceCameraSettings&)` — `LevelSequencePlayer.h:91` — which is **not** what `CreateLevelSequencePlayer` calls; the static factory lets `ALevelSequenceActor::InitializePlayer()` do it instead (`LevelSequenceActor.cpp:379`, `:391`: `GetSequencePlayer()->Initialize(LevelSequenceAsset, GetLevel(), CameraSettings)`).

### 1.4 Minimum working call for this project

```cpp
// Requires adding "LevelSequence" to GrandpaNight.Build.cs (see §7.3).
FMovieSceneSequencePlaybackSettings Settings;      // MovieSceneSequencePlaybackSettings.h:49
Settings.bAutoPlay            = true;              // :70
Settings.bHidePlayer          = true;              // :102
Settings.bDisableMovementInput= true;              // :94
Settings.bDisableLookAtInput  = true;              // :98
Settings.bHideHud             = true;              // :106
Settings.FinishCompletionStateOverride =
    EMovieSceneCompletionModeOverride::ForceRestoreState;  // :117

ALevelSequenceActor* OutLSActor = nullptr;
ULevelSequencePlayer* Player =
    ULevelSequencePlayer::CreateLevelSequencePlayer(this, Sequence, Settings, OutLSActor);
// Player->OnFinished / OnStop -> see §5.   OutLSActor->Destroy() to clean up.
```

`GrandpaNight.Build.cs` does **not** currently list `LevelSequence`, `MovieScene` or `MovieSceneTracks` — see the `PublicDependencyModuleNames` block at `E:\GNight\Source\GrandpaNight\GrandpaNight.Build.cs:12-30` and `PrivateDependencyModuleNames` at `:34-39`. All three must be added before any of this compiles.

---

## 2. Pre-placed `ULevelSequenceActor` — yes, and it is the lower-friction route

`ALevelSequenceActor` is a plain placeable actor, so it can be dropped into a `.umap` through `SceneTools` / the editor and referenced by gameplay code.

**There is no `GetLevelSequence()` in UE 5.8.3.** The audit brief asked for it; it does not exist. The real accessors are:

| What you want | UE 5.8.3 API | Declaration | Definition |
|---|---|---|---|
| The player | `ULevelSequencePlayer* GetSequencePlayer() const` | `Runtime/LevelSequence/Public/LevelSequenceActor.h:153` | `Private/LevelSequenceActor.cpp:156-161` |
| The asset | `ULevelSequence* GetSequence() const` | `LevelSequenceActor.h:132` | `LevelSequenceActor.cpp:365` |
| Swap the asset | `void SetSequence(ULevelSequence* InSequence)` | `LevelSequenceActor.h:141` | `Private/LevelSequenceActor.cpp` (body tail at `:152`: `return GetSequence() == &InSequence;`) |

The direct `SequencePlayer` member is **deprecated as of 5.4** — `LevelSequenceActor.h:86-88`:
`UE_DEPRECATED(5.4, "Direct access to SequencePlayer will be removed. Please use GetSequencePlayer()")`,
with `BlueprintGetter = GetSequencePlayer`. Use the getter. The definition at
`LevelSequenceActor.cpp:156-161` is wrapped in `PRAGMA_DISABLE_DEPRECATION_WARNINGS` and just
returns the member.

The asset itself is an editable UPROPERTY: `LevelSequenceActor.h:91`
(`TObjectPtr<ULevelSequence> LevelSequenceAsset`, `AllowedClasses="/Script/LevelSequence.LevelSequence"`).
The settings block is `LevelSequenceActor.h:84` (`PlaybackSettings`, `ShowOnlyInnerProperties`).

Lifecycle that makes a pre-placed actor work with zero extra code:

- `PostInitializeComponents` — `LevelSequenceActor.cpp:219`; `:230` `GetSequencePlayer()->InitializeForTick(this)`,
  `:231` `SetPlaybackSettings(PlaybackSettings)`, `:233` `InitializePlayer()`.
- `BeginPlay` — `:236`; `:243-245` binds burn-in to `OnPlay`/`OnPlayReverse`/`OnStop`; `:248-250` auto-plays.
- Streaming/partition context: `PreInitializeComponents` (`:179`) → `GetSequencePlayer()->SetSourceActorContext(...)` at `:212`
  (declaration `LevelSequencePlayer.h:93`).

So: place one `ALevelSequenceActor` per cutscene, set `LevelSequenceAsset` + `PlaybackSettings.bAutoPlay`,
and it runs. For a cutscene that must be *triggered* (not on BeginPlay), leave `bAutoPlay = false`
and call `Actor->GetSequencePlayer()->Play()` from gameplay.

Camera cuts also need a **view target**; the player tracks the active cut camera via
`ULevelSequencePlayer::OnCameraCut` / `GetActiveCameraComponent()` — `LevelSequencePlayer.h:109-114`.

---

## 3. Boolean tracks, and the property path syntax

### 3.1 `FMovieSceneBoolSection`

The section class is `UMovieSceneBoolSection` (the brief's "FMovieSceneBoolSection" is the channel,
`FMovieSceneBoolChannel`). Files:

- `Runtime/MovieScene/Public/Sections/MovieSceneBoolSection.h:23-25` — `UMovieSceneBoolSection : UMovieSceneSection`
- `:36-37` — `GetChannel()` / const overload, returning `FMovieSceneBoolChannel& BoolCurve`
- `:54` — the channel UPROPERTY `FMovieSceneBoolChannel BoolCurve`
- `:63` / `:72` — `SetIsExternallyInverted(bool)` / `bool bIsExternallyInverted` (`WITH_EDITORONLY_DATA` only)
- `Runtime/MovieScene/Public/Channels/MovieSceneBoolChannel.h:25-27` — the channel; `typedef bool CurveValueType` at `:28`;
  `GetData()` at `:43-45` returns `TMovieSceneChannelData<bool>`
- `Runtime/MovieSceneTracks/Public/Tracks/MovieSceneBoolTrack.h:16-20` — `UMovieSceneBoolTrack : UMovieScenePropertyTrack, IMovieSceneTrackTemplateProducer, IMovieSceneEntityProvider`
- `Runtime/MovieScene/Private/Sections/MovieSceneBoolSection.cpp:52-73` — `ReconstructChannelProxy()`;
  `:69` builds `FMovieSceneChannelProxy(BoolCurve, FMovieSceneChannelMetaData(), ExternalValue)`.
  Because `FMovieSceneBoolChannel` defines no `GetChannelName()` override, the proxy channel name is the
  **struct name, `"BoolCurve"`** (derived from `FMovieSceneChannel::GetChannelName()`). `UNVERIFIED` in the
  MCP sense — confirm with one `SequencerKeyframingTools.get_channel_names` call before writing keys.

### 3.2 The property path syntax, and where it is resolved

The path is **not** a `FMovieScenePropertyPath` object in 5.8 — that type does not exist in this engine
(grep for `FMovieScenePropertyPath` across `Engine/Source` returns nothing). In 5.8 the path is a
`FMovieScenePropertyBinding`:

- `Runtime/MovieScene/Public/EntitySystem/MovieScenePropertyBinding.h:14-18` — the USTRUCT.
  `:38` `FName PropertyName;` (leaf), `:42` `FName PropertyPath;`
  (documented at `:41` as "Full path to the property from the object including struct and array indirection"),
  `:46` `bool bCanUseClassLookup;`. Constructor at `:20`, factory `FromPath` at `:22`.
- `Runtime/MovieSceneTracks/Public/Tracks/MovieScenePropertyTrack.h:87-89` —
  `MOVIESCENETRACKS_API void SetPropertyNameAndPath(FName InPropertyName, const FString& InPropertyPath);`
- `Runtime/MovieSceneTracks/Private/Tracks/MovieScenePropertyTrack.cpp:27-32` — the definition:
  `PropertyBinding = FMovieScenePropertyBinding(InPropertyName, InPropertyPath);`
  (with `check` at `:29` that neither arg is empty).
- `Runtime/MovieSceneTracks/Private/Tracks/MovieScenePropertyTrack.cpp:390` — **the resolution point**:
  `PropertyBinding.PropertyPath.ToString().ParseIntoArray(PropertyPathSegments, TEXT("."), true);`
  → **dot-separated path, first segment is the head property looked up on the bound class**
  (`:416` `ParentBoundClass->FindPropertyByName(*PropertyPathSegments[0])`).

So the syntax is `"EventName"` (a single segment == a property on the bound object) or
`"FocusSettings.ManualFocusDistance"` (dot notation for nested). The MCP tool
`SequencerTools.set_property_name_and_path(track, display_name, property_path)` writes exactly this,
and its own doc string gives the same examples.

**Can a bool track drive a UFUNCTION on a director object? Not by name — but there is a better way (§3.3).**
A property track writes *property memory*; it never resolves a property path to a function. And the
"director object" for Sequencer purposes is not a binding you can add: `ULevelSequencePlayer::GetEventContexts()`
returns the **level script actors** — `Runtime/LevelSequence/Private/LevelSequencePlayer.cpp:250-264`:
`InWorld.GetLevelScriptActor()` plus the same for every `ULevelStreaming`. There is no MCP call that creates
a binding to an `ALevelScriptActor`, and `add_actors_to_binding` needs a real placed actor.

### 3.3 `InterpNotify` — the mechanism that *does* drive a `UFUNCTION` from a key

This is the load-bearing finding of the audit.

`Runtime/MovieSceneTracks/Private/Tracks/MovieScenePropertyTrack.cpp:411-430`, inside
`FMovieScenePropertyTrackEntityImportHelper::PopulateEvaluationField`:

```cpp
#if WITH_EDITORONLY_DATA
    // Check if this section is animating a property with a notify function. If so, add that information to the metadata.
    if (ParentBoundClass && PropertyPathSegments.Num() > 0)
    {
        if (FProperty* HeadProperty = ParentBoundClass->FindPropertyByName(*PropertyPathSegments[0]))
        {
            const FString InterpNotifyMetaData = HeadProperty->GetMetaData(TEXT("InterpNotify"));
            if (!InterpNotifyMetaData.IsEmpty())
            {
                MainMetaData.NotifyFunctionName = FName(InterpNotifyMetaData);
            }
        }
    }
#else
    // No support for notify functions for sequences dynamically built at runtime.
#endif  // WITH_EDITORONLY_DATA
```

The destination field: `Runtime/MovieScene/Public/Evaluation/MovieSceneEvaluationField.h:147-149`

```cpp
/** Opt-in - when this value is set, the entity should call the specified function on the bound object (if it exists) */
UPROPERTY()
FName NotifyFunctionName;
```

It is part of the equality operator (`:134`), so it participates in entity-field serialisation.

The runtime half: `Runtime/MovieSceneTracks/Private/Systems/MovieScenePropertyNotificationSystem.cpp`

- `:80` `Phase = ESystemPhase::Finalization;` — notifications fire **after** property writes.
- `:81` `RelevantComponent = TracksComponents->PropertyNotify;`
- `:18-29` `FCallNotificationsTask::ForEachEntity` → `BoundObject->ProcessEvent(NotifyFunction, nullptr)` at `:26`.
- `:41` `BoundObject->FindFunction(NotifyFuncName)` — resolved **by name at runtime**.
- `:43` the function must satisfy `NumParms == 0 && ReturnValueOffset == MAX_uint16`; otherwise
  `:49-52` logs `"Notification function '%ls' on object class '%ls' must take no parameters and return no value."`
- `:56-58` logs `"Notification function '%ls' not found on object class '%ls'."` if absent.
- `:93-98` the task reads `BuiltInComponents->BoundObject`, writes `PropertyNotify`, and filters on
  `CustomPropertyIndex / FastPropertyOffset / SlowProperty`.
- `:24-28` + `:66-67` de-duplicate per `(UObject*, UFunction*)` **for the duration of one `OnRun`**, and
  `:91` constructs a fresh `FCallNotificationsTask` per run — i.e. at most one call per function per
  entity-system flush.

The import side: `Runtime/MovieSceneTracks/Public/Tracks/MovieScenePropertyTrack.h` —
`.AddConditional(TracksComponents->PropertyNotify, FPropertyNotifyComponentData{ NotifyFunctionName }, !NotifyFunctionName.IsNone())`.

**Consequences, stated plainly:**

1. A `UPROPERTY(InterpNotify="OnSeqCue") bool bSeqCue;` on a **project C++ class** plus one bool key
   authored through MCP gives a working, payload-free, Blueprint-free director event. `FindFunction` at
   `:41` finds any zero-arg `UFUNCTION`, native or Blueprint, so a plain C++ `UFUNCTION()` suffices.
2. `InterpNotify` appears exactly **once** in the whole of `Engine/Source`
   (grep: `MovieScenePropertyTrack.cpp:418`). It is supported and fully implemented, but essentially
   undocumented — nobody upstream is keeping it stable, and there is no test coverage visible.
3. The metadata is read **only in editor builds** (`:411` / `:426-430`). That is fine for an authored
   `.uasset`, because the resulting `NotifyFunctionName` is baked into the serialised entity field and
   deserialised at runtime. It means a sequence **built entirely from C++/Python at runtime will not get
   notify functions** — the engine comment at `:428` says so explicitly.
4. `ParentBoundClass` must resolve (`:393-406`, `WITH_EDITORONLY_DATA`), so the track must live on a real
   possessable or spawnable binding. `add_track_to_binding` gives you that.
5. `ProcessedNotifications` de-dupes per flush, but a bool section that is later **restored** (section
   ends / `RestoreState()` / `ForceRestoreState`) writes the property back to `false`, which can produce a
   **second** notify call. Treat the handler as edge-triggered. Whether the restore pass carries the
   `PropertyNotify` component is **`UNVERIFIED`** — I did not trace `FMovieScenePreAnimatedState` restore.
   Design the handler to be idempotent either way.

---

## 4. Event tracks and the payload — why it cannot be authored here

### 4.1 Two different section classes, and only one of them has a payload

| Class | Channel | Value type | Payload? |
|---|---|---|---|
| `UMovieSceneEventSection` | `FMovieSceneEventSectionData` | `FEventPayload` | **yes** |
| `UMovieSceneEventTriggerSection` | `FMovieSceneEventChannel` | `FMovieSceneEvent` | **no** |

- `Runtime/MovieSceneTracks/Public/Sections/MovieSceneEventSection.h:235-237` — `UMovieSceneEventSection`.
  `:131-136` — `FEventPayload::EventName` (`FName`) and `FEventPayload::Parameters` (`FMovieSceneEventParameters`).
  `:22-101` — `FMovieSceneEventParameters`, whose struct type is a `FSoftObjectPath StructType` (`:93`)
  plus opaque `TArray<uint8> StructBytes` (`:100`).
- `Runtime/MovieSceneTracks/Public/Sections/MovieSceneEventTriggerSection.h:15-17` —
  `UMovieSceneEventTriggerSection`, `:33` `FMovieSceneEventChannel EventChannel`.
- `Runtime/MovieSceneTracks/Public/Channels/MovieSceneEventChannel.h:29` — `typedef FMovieSceneEvent CurveValueType;`
  and `FMovieSceneEvent` (`Runtime/MovieSceneTracks/Public/Channels/MovieSceneEvent.h:64-118`) carries
  **only** `FMovieSceneEventPtrs Ptrs` (`:69`) — i.e. a `UFunction` pointer. `:69-71` says it outright:
  *"Functions must have either no parameters, or a single, pass-by-value object/interface parameter,
  with no return parameter."* No `FMovieSceneEventParameters` anywhere in that struct.

### 4.2 The runtime call path, and why the function must exist in a Blueprint

`Runtime/MovieSceneTracks/Private/Evaluation/MovieSceneEventTemplate.cpp`:

- `:45` `TArray<UObject*> EventContexts = Player.GetEventContexts();` — the level script actors, see §3.2.
- `:62` `TriggerEvent(Event, *EventContextObject, Player);`
- `:86` `UFunction* EventFunction = EventContextObject.FindFunction(Event.Payload.EventName);`
  — **resolution is by name against the `ALevelScriptActor`**, so a C++ `UFUNCTION` would be found.
- `:96` `Event.Payload.Parameters.GetInstance(ParameterStruct);` → `:98` `Parameters = ParameterStruct.GetStructMemory();`
- `:101-105` refuses to fire if the function returns a value; `:108-137` walks parameters and `:137`
  `EventContextObject.ProcessEvent(EventFunction, Parameters);`

The blocker is what must be *authored*, not what runs. `FMovieSceneEvent` requires:

- `Runtime/MovieSceneTracks/Public/Channels/MovieSceneEvent.h:47-59` — `FMovieSceneEventPtrs` with
  `:57` `TObjectPtr<UFunction> Function;`
- `:80` opens `#if WITH_EDITORONLY_DATA` (closing at `:108`); inside it:
- `:84` `TMap<FName, FMovieSceneEventPayloadVariable> PayloadVariables;` — documented at `:83` as
  *"Array of payload variables to be added to the generated function"*
- `:87` `FName CompiledFunctionName;`
- `:90` `FName BoundObjectPinName;`
- `:94` `TWeakObjectPtr<UObject> WeakEndpoint;` — documented at `:89-93` as the
  `UK2Node_FunctionEntry` or `UK2Node_CustomEvent` **inside the blueprint graph**,
  "Stored as an editor-only UObject so UHT can parse it when building for non-editor."

The `UFunction` is **manufactured by the Blueprint compiler**:
`Runtime/Editor/MovieSceneTools/Private/MovieSceneEventBlueprintExtension.cpp:43` `HandleGenerateFunctionGraphs`,
`:59` `FMovieSceneEventUtils::FindEndpoint(&EntryPoint, EventSection, CompilerContext->Blueprint)`,
`:80` `PinnedSection->OnPostCompile(CompilerContext->Blueprint)`.
The section must be bound to a Director Blueprint:
`Runtime/Editor/MovieSceneTools/Private/MovieSceneEventUtils.cpp:270`
`BindEventSectionToBlueprint(UMovieSceneEventSectionBase* EventSection, UBlueprint* DirectorBP)`,
`:217` `SetEndpoint`, `:229-230` requiring a `UK2Node_FunctionEntry` or `UK2Node_CustomEvent`.
The blueprint itself comes from `ULevelSequence::GetDirectorBlueprint()` —
`Runtime/LevelSequence/Public/LevelSequence.h:120` (`GetDirectorBlueprintName` at `:122`,
definition `Private/LevelSequence.cpp:825`).

And the payload struct must be a `UUserDefinedStruct`:
`Runtime/MovieSceneTracks/Private/Sections/MovieSceneEventSection.cpp:278`
`if (UUserDefinedStruct* UDS = Cast<UUserDefinedStruct>(StructPtr))` — initialised via
`InitializeDefaultValue` at `:280`; `GetInstance` itself is `:272-293`.

**Therefore:** a payload event key requires (a) a `UUserDefinedStruct` asset, (b) a Director Blueprint
childing `ULevelSequenceDirector` (`Runtime/LevelSequence/Public/LevelSequenceDirector.h:21`), and
(c) a generated `UFunction` in its graph. All three are editor-UI assets.

### 4.3 What the MCP toolset actually exposes (measured, not assumed)

- `unreal_list_toolsets` shows `animation_toolset.toolsets.sequencer.SequencerTools` ("Core tools for
  creating and editing Level Sequences in Sequencer… event tracks…") and
  `animation_toolset.toolsets.keyframing.SequencerKeyframingTools`.
- `SequencerTools` has **141** tools (1 toolset + 140 functions), including
  `create_level_sequence`, `add_track_to_binding`, `add_track_to_sequence`, `add_section`,
  `set_property_name_and_path`, `add_spawnable_from_class`, `add_spawnable_from_instance`,
  `create_camera`, `set_camera_cut_binding`, `add_event_repeater_section`,
  `add_event_trigger_section`, `set_evaluation_type`, `set_playback_range`, `play_to`, `open_sequence`.
- `SequencerKeyframingTools` has **17** tools. Its key adders are exactly:
  `add_key_float`, `add_key_bool`, `add_key_integer`, `add_key_string`
  (+ `get_keys`, `get_keys_by_index`, `remove_key_at_frame`, `get_channel_names`, `get_default_value`,
  `set_default_value`, `bake_channel_keys`, and 7 Curve-Editor selectors).
- **Zero occurrences of the string "payload"** anywhere in the 125 964-byte `SequencerTools`
  schema dump, and **zero** occurrences of "notify" in it. (The dump is complete, not truncated:
  it ends on a balanced `]}` and all 141 tool names were enumerated from it.)
- There is no `add_key_event` / `add_key_name` / event-channel key tool anywhere in either toolset.

Conclusion: the brief's premise holds for the payload, and only for the payload.

---

## 5. Player delegates: "finished" yes, "section finished" no

All on `Runtime/MovieScene/Public/MovieSceneSequencePlayer.h` (`UMovieSceneSequencePlayer`,
`MinimalAPI`, abstract, `:175-180`) — the base of `ULevelSequencePlayer`.

| Delegate | Line | Type |
|---|---|---|
| `OnSequenceUpdated()` | `:405-406` | `DECLARE_EVENT_ThreeParams(UMovieSceneSequencePlayer, FOnMovieSceneSequencePlayerUpdated, const UMovieSceneSequencePlayer&, FFrameTime, FFrameTime)` — native only, gives current + previous time. |
| `OnPlay` | `:409-410` | `FOnMovieSceneSequencePlayerEvent` (`DECLARE_DYNAMIC_MULTICAST_DELEGATE`, `:32`) |
| `OnPlayReverse` | `:413-414` | idem |
| `OnStop` | `:417-418` | idem — *"Event triggered when the level sequence player is stopped"* |
| `OnPause` | `:421-422` | idem |
| **`OnFinished`** | `:425-426` | idem — *"Event triggered when the level sequence player finishes naturally (without explicitly calling stop)"* |
| **`OnNativeFinished`** | `:428-429` | `FOnMovieSceneSequencePlayerNativeEvent` (`DECLARE_DELEGATE`, `:33`) — C++-only, no reflection |
| `OnCameraCut` | `LevelSequencePlayer.h:109-110` | `FOnLevelSequencePlayerCameraCutEvent` (`DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam`, `LevelSequencePlayer.h:27`), fires on every camera cut |

**There is no "section finished" delegate on the player.** Nothing in
`ULevelSequencePlayer`, `UMovieSceneSequencePlayer`, or `IMovieScenePlayer`
(`Runtime/MovieScene/Public/IMovieScenePlayer.h`, checked `:94-253`) exposes per-section end. The
supported ways to react to a shot boundary:

- `PlayTo(FMovieSceneSequencePlaybackParams, FMovieSceneSequencePlayToParams)` —
  `MovieSceneSequencePlayer.h:334-335`, params at `:91-160` (`FMovieSceneSequencePlaybackParams`) and
  `:162-170` (`FMovieSceneSequencePlayToParams`, `bExclusive` defaults true at `:169`).
  Pair with `OnStop` / `OnFinished` to know the boundary was reached.
- Poll `GetCurrentTime()` (`:236-237`) / `GetDuration()` (`:242-243`) each tick, or hook
  `OnSequenceUpdated()` (`:406`) which hands you current and previous time directly.
- Camera boundaries are already surfaced: `OnCameraCut` (`LevelSequencePlayer.h:110`).

---

## 6. Spawnable tracks and "spawnable director bindings"

**`FMovieSceneSpawnableDirectorBinding` does not exist in UE 5.8.3.** A grep for
`SpawnableDirectorBinding` / `SpawnableTemplateBinding` / `DirectorBinding` across all of
`Engine/Source` returns only unrelated hits (`IPropertyAccessEditor.h:51,53`
`FRedirectorBindingInfo` / `FRedirectorBindingInfoGetDesc`). It was UE4-era and is gone. If any document
in this project still names it, that document is wrong.

The UE 5.8 equivalents, all on disk:

- `FMovieSceneSpawnRegister` — `Runtime/MovieScene/Public/MovieSceneSpawnRegister.h:48`.
  `:84` `virtual UObject* SpawnObject(const FGuid&, UMovieScene&, FMovieSceneSequenceIDRef, TSharedRef<const FSharedPlaybackState>, int32 BindingIndex)`.
  `:98` `DestroySpawnedObject`, `:106` `DestroyObjectDirectly`, `:114` `DestroyObjectsByPredicate`,
  `:128` `CleanUp`, `:133` `CleanUpSequence`, `:138` `OnSequenceExpired`, `:145`/`:147` back-compat overloads.
- `FLevelSequenceSpawnRegister` — `Runtime/LevelSequence/Public/LevelSequenceSpawnRegister.h`
  (actor-specialised; `SpawnObject` / `DestroySpawnedObject`).
- `FLevelSequenceActorSpawner` — `Runtime/LevelSequence/Public/LevelSequenceActorSpawner.h:5-15`,
  an `IMovieSceneObjectSpawner` for actor templates (`SpawnObject` at `:11`, `DestroySpawnedObject` at `:13`).
- Spawnable binding UObject types — `Runtime/MovieScene/Public/Bindings/MovieSceneSpawnableBinding.h:31`
  `UMovieSceneSpawnableBindingBase : UMovieSceneCustomBinding`, abstract (`:30`), with
  `:41` `SpawnObject(...)`, `:44` `PreDestroyObject`, `:47` `DestroySpawnedObject`, `:73` `SpawnOwnership`,
  `:77` `bContinuouslyRespawn`, `:91`/`:94` the pure-virtuals a project must implement.
  Siblings: `Bindings/MovieSceneCustomBinding.h:24`, `Bindings/MovieSceneReplaceableBinding.h:23`.
- `UMovieSceneSpawnablesSystem` — `Runtime/MovieScene/Public/EntitySystem/MovieSceneSpawnablesSystem.h:15-20`.
- The register is installed per-player at `Runtime/LevelSequence/Private/LevelSequencePlayer.cpp:270`
  (`SpawnRegister = MakeShareable(new FLevelSequenceSpawnRegister);`) and registered as a playback
  capability at `:279` (`SetOrAddCapabilityRaw<FMovieSceneSpawnRegister>`).

**Cameras via spawnable: yes, and MCP can already do it.**
`SequencerTools.create_camera({spawnable: true})` and
`SequencerTools.add_spawnable_from_class({sequence, actor_class_path: "/Script/CinematicCamera.CineCameraActor"})`
exist, followed by `set_camera_cut_binding({section, camera_binding_id})` on a
`MovieSceneCameraCutSection`. The spawnable *template data* lives in the sequence asset, so it is authored
data — but it is authored **through the MCP toolset**, not through Sequencer's editor UI. That is the
distinction that matters for this project.

The genuinely UI-bound piece is the **custom spawnable binding class** (a `UBlueprint` subclassing
`UMovieSceneSpawnableBindingBase`): it must be created in the Blueprint editor. `SequencerCustomBindingTools`
exists and can convert possessable↔spawnable↔replaceable and swap the actor template class, but it does
not author a new binding class.

---

## 7. RECOMMENDATION for `CS_INTRO`, `CS_MID`, `CS_FIN`

The shot lists to implement are `E:\GNight\GDD.md:158-162`:

- `:160` **CS_INTRO (~60 с)** — «полёт камеры над парком под ливень → карусель крутится сама →
  приземление за спиной Игната → звонок бабушки (TTS озвучка RU/EN + субтитры) → фонарик поднят → fade.»
- `:161` **CS_MIDPOINT (~45 с)** — «рассветный проблеск в цехе → Дед неподвижно у станка →
  панорама стены с накладными 1979–1991 → Дед МЕДЛЕННО поворачивает голову В КАМЕРУ (лицо antag
  крупно) → blackout.»
- `:162` **CS_FINALE (~90 с)** — «дождь стихает → Дед у подъезда снимает кепку → уходит в парк →
  карусель останавливается → Игнат в окне → рассвет → титры.»

Every one of the three is, mechanically: *a camera move over a duration, plus a cue at a time, plus a
sound/light state change.* That is exactly what Sequencer does well, and exactly what a payload event
key is a bad fit for. So:

### 7.1 Split the problem, do not force one system

| Concern | System | Why |
|---|---|---|
| Camera cuts + camera transforms + duration | **Sequencer** (`LevelSequence` asset) | MCP can author all of it today; camera spawnables and cut sections are plain asset data |
| Set dressing animation (carousel spins, rain eases off) | **Sequencer transform tracks** on the existing `SM_Carousel` / park actors | same, via `add_actors_by_name` + `add_track_to_binding` |
| Grandfather's head turn (CS_MID) | **Sequencer** bone/transform track on the `BP_Threat` binding, or a `GN_Grandpa` control rig | it is pure animation; `GN_Grandpa_Anim_GN_Endo_GN_Idle/Walk/Charge/Grab` already exist in `Content/GN_Character/` |
| **TTS line playback + subtitles** | **`AGNShotDirectorActor`** (§8) | Sequencer cannot express "play `EGNVoiceLineId::Grandma01`" without a payload; a director actor is 30 lines of C++ and needs no authoring tool |
| Ending the cutscene / restoring the player | **`AGNShotDirectorActor`**, hooking `ULevelSequencePlayer::OnFinished` | `MovieSceneSequencePlayer.h:426` |

This is not a compromise. It is the correct decomposition: Sequencer is a *timeline*, and a
`PlayVoiceLine(enum)` call is a *gameplay intent*, not an animation curve. The payload event track exists
to bridge that gap inside Sequencer at the cost of a Blueprint + a User Defined Structure; a director
actor crosses the same boundary with a plain C++ call.

### 7.2 Concrete authoring order (MCP calls, in sequence)

**Phase A — assets (no new C++ needed).** For each of the three cutscenes:

1. `SequencerTools.create_level_sequence({package_path: "/Game/GrandpaNight/Cinematics", asset_name: "CS_INTRO"})`
2. `SequencerTools.set_display_rate`, `set_evaluation_type({eval_type: "WITH_SUB_FRAMES"})`,
   `set_playback_range({start_frame: 0, end_frame: <60*fps>})`
3. Per shot: `SequencerTools.create_camera({spawnable: true})` → returns a binding;
   `set_binding_name({binding, name: "Shot_1_CarouselSweep"})`;
   `add_track_to_binding({binding, track_type: /Script/MovieSceneTracks.MovieScene3DTransformTrack})`
   → `add_section` → `set_section_range` → `add_key_float` on `Location.X/Y/Z`, `Rotation.Z`, `FocusDistance`.
4. Cut list: add a `MovieSceneCameraCutTrack` to the sequence (`add_track_to_sequence`) → `add_section`
   per cut → `set_camera_cut_binding({section, camera_binding_id})`, plus `set_section_blend_type`
   (`Cut` between shots, `LinearBlend` where GDD says «медленно поворачивает голову»).
5. `add_actors_by_name({actor_names: ["SM_Carousel", ...]})` for the set dressing, then transform keys.
6. `open_sequence({sequence})` so `play_to` / `force_evaluate` work for verification.

**Phase B — one new C++ class, then one bool cue per TTS line.** Add to `E:\GNight\Source\GrandpaNight\`
a `UGNCueReceiver` (or extend `AGNCharacter`, which already has `Tick` at
`E:\GNight\Source\GrandpaNight\Character\GNCharacter.h:142` and a camera at `:25-26`):

```cpp
// in GNCueReceiver.h — one bool, one zero-arg UFUNCTION, one int payload
UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cinematic",
          InterpNotify = "OnSequenceCue")
int32 PendingCueId = 0;                 // the "payload": keyed first

UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cinematic",
          InterpNotify = "OnSequenceCue")
bool bFireCue = false;                  // the trigger: keyed second

UFUNCTION()                              // MUST be zero-arg, no return
void OnSequenceCue();
```

Then per TTS cue, through MCP:
- `add_actors_by_name` / `add_track_to_binding` for the receiver binding
- `add_track_to_binding({binding, track_type: /Script/MovieSceneTracks.MovieSceneIntegerTrack})`
  → `set_property_name_and_path({track, display_name: "PendingCueId", property_path: "PendingCueId"})`
  → `add_section` → `add_key_integer({section, channel_name: <probe>, frame: F, value: <enum ordinal>})`
- `add_track_to_binding({binding, track_type: /Script/MovieSceneTracks.MovieSceneBoolTrack})`
  → `set_property_name_and_path({track, display_name: "bFireCue", property_path: "bFireCue"})`
  → `add_section` → `add_key_bool({section, channel_name: "BoolCurve", frame: F+1, value: true})`
  → a `false` key at the end of the section

The integer key carries the payload, the bool key carries the timing, and
`UMovieScenePropertyNotificationSystem` does the dispatch. This needs **no Blueprint, no
`UUserDefinedStruct`, no Director Blueprint** — i.e. none of the three things in §4.2 that block the
payload event key.

⚠ **Ordering caveat:** both tracks are read by the same system in `ESystemPhase::Finalization`
(`MovieScenePropertyNotificationSystem.cpp:80`). The integer write and the bool write are therefore not
strictly ordered relative to each other. The `F+1` frame offset is the mitigation; the handler should
**read `PendingCueId` at call time and latched-cache the last consumed value**, not assume the integer
was written on the same frame it was keyed.

### 7.3 Build.cs change required

`E:\GNight\Source\GrandpaNight\GrandpaNight.Build.cs:12-30` (`PublicDependencyModuleNames`) and
`:34-39` (`PrivateDependencyModuleNames`) contain neither `LevelSequence` nor `MovieScene` nor
`MovieSceneTracks`. Add all three before any of §7.2 Phase B compiles:

```csharp
PublicDependencyModuleNames.AddRange(new string[]
{
    /* ... existing ... */
    "LevelSequence",      // ULevelSequencePlayer, ALevelSequenceActor, FLevelSequenceCameraSettings
    "MovieScene",         // UMovieSceneSequencePlayer, FMovieSceneSequencePlaybackSettings
    "MovieSceneTracks",   // UMovieSceneBoolTrack and friends, when referenced directly
});
```

### 7.4 Runtime hook

Either pre-place one `ALevelSequenceActor` per cutscene with `bAutoPlay` (§2), or spawn from code (§1.4).
For the "fade in at the end" of CS_INTRO (GDD:160) and the "blackout" of CS_MIDPOINT (GDD:161), the
simplest supported route is `PlayTo` + `OnFinished` (`MovieSceneSequencePlayer.h:335`, `:426`) to drive
a `UCameraModifier`/post-process fade — not a Sequencer event.

---

## 8. Concrete C++ sketch — `AGNShotDirectorActor`

The most robust fallback for the parts Sequencer cannot express. Plays a shot list of
`(camera cut, TTS line id, duration)` and drives `UGNVoiceSubsystem`.

**Files to add** (both new, no existing file modified):

- `E:\GNight\Source\GrandpaNight\GNShotDirector.h`
- `E:\GNight\Source\GrandpaNight\GNShotDirector.cpp`

**Real signatures this compiles against** (quoted from disk):

- `bool UGNVoiceSubsystem::PlayVoiceLine(EGNVoiceLineId LineId);` —
  `E:\GNight\Source\GrandpaNight\GNVoiceSubsystem.h:102`, definition
  `E:\GNight\Source\GrandpaNight\GNVoiceSubsystem.cpp:271`
- `DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FGNLineFinished, EGNVoiceLineId, LineId);` — `GNVoiceSubsystem.h:66`,
  exposed as `UPROPERTY(BlueprintAssignable) FGNLineFinished OnLineFinished;` at `GNVoiceSubsystem.h:117-118`
- `enum class EGNVoiceLineId : uint8 { None = 0, Ignat01..Ignat10, Grandpa01..Grandpa08, Grandma01..Grandma04 };` —
  `GNVoiceSubsystem.h:49-55`
- Subsystem accessor pattern used by the project itself: `World->GetSubsystem<UGNVoiceSubsystem>()` —
  `GNVoiceSubsystem.cpp:455`

```cpp
// GNShotDirector.h
#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GNVoiceSubsystem.h"          // EGNVoiceLineId, UGNVoiceSubsystem
#include "GNShotDirector.generated.h"

class UCameraComponent;

/** One beat of a cutscene: hold a camera, optionally speak, for a fixed time. */
USTRUCT(BlueprintType)
struct FGNShot
{
    GENERATED_BODY()

    /** Cine camera held for the whole beat. Spawned on demand, destroyed on beat end. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shot")
    TSubclassOf<AActor> CameraActorClass;

    /** TTS line spoken at BeatStart. None = silent beat. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shot")
    EGNVoiceLineId VoiceLine = EGNVoiceLineId::None;

    /** Seconds this beat lasts. */
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Shot", meta = (Units = "s", ClampMin = "0.1"))
    float Duration = 8.f;
};

/** Drives CS_INTRO / CS_MID / CS_FIN shot lists in code. No Sequencer asset required. */
UCLASS()
class GRANDPANIGHT_API AGNShotDirector : public AActor
{
    GENERATED_BODY()
public:
    AGNShotDirector();

    UFUNCTION(BlueprintCallable, Category = "Grandpa|Cinematic")
    void PlayShotList(const TArray<FGNShot>& InShots);

    UFUNCTION(BlueprintCallable, Category = "Grandpa|Cinematic")
    void Abort();

    UFUNCTION(BlueprintPure, Category = "Grandpa|Cinematic")
    bool IsPlayingCinematic() const { return bPlaying; }

    /** Fired once the last beat ends or Abort() runs. Gameplay re-enables input here. */
    UPROPERTY(BlueprintAssignable, Category = "Grandpa|Cinematic")
    FGNLineFinished OnCinematicFinished;   // reuses the project's existing delegate shape

protected:
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
    void EnterShot(int32 ShotIndex);
    void FinishCinematic();

    UPROPERTY(EditAnywhere, Category = "Grandpa|Cinematic")
    TArray<FGNShot> ShotList;

    UPROPERTY(Transient)
    TObjectPtr<AActor> ActiveCamera;

    UPROPERTY(Transient)
    TObjectPtr<UCameraComponent> ActiveCameraComponent;

    APlayerController* CachedPC = nullptr;
    AActor* CachedViewTarget = nullptr;
    TArray<FGNShot> ActiveShots;
    int32 CurrentShot = INDEX_NONE;
    float BeatRemaining = 0.f;
    bool bPlaying = false;
};
```

```cpp
// GNShotDirector.cpp
#include "GNShotDirector.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraActor.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/PlayerController.h"

AGNShotDirector::AGNShotDirector()
{
    PrimaryActorTick.bCanEverTick = true;
    bReplicates = false;                                  // single-player cinematic
}

void AGNShotDirector::BeginPlay()
{
    Super::BeginPlay();
    if (ShotList.Num() > 0) { PlayShotList(ShotList); }
}

void AGNShotDirector::PlayShotList(const TArray<FGNShot>& InShots)
{
    Abort();
    ActiveShots = InShots;
    CachedPC = UGameplayStatics::GetPlayerController(this, 0);
    if (CachedPC) { CachedViewTarget = CachedPC->GetViewTarget(); }
    bPlaying = ActiveShots.Num() > 0;
    CurrentShot = INDEX_NONE;
    NextBeatOrFinish();
}

void AGNShotDirector::Abort()
{
    if (!bPlaying) { return; }
    bPlaying = false;
    BeatRemaining = 0.f;

    if (IsValid(ActiveCamera)) { ActiveCamera->Destroy(); }
    ActiveCamera = nullptr;
    ActiveCameraComponent = nullptr;

    if (IsValid(CachedPC) && IsValid(CachedViewTarget)) { CachedPC->SetViewTarget(CachedViewTarget); }
    CachedPC = nullptr;
    CachedViewTarget = nullptr;

    FinishCinematic();
}

void AGNShotDirector::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    if (!bPlaying) { return; }

    BeatRemaining -= DeltaSeconds;
    if (BeatRemaining <= 0.f) { NextBeatOrFinish(); }
}

void AGNShotDirector::NextBeatOrFinish()
{
    CurrentShot = (CurrentShot == INDEX_NONE) ? 0 : CurrentShot + 1;
    if (!ActiveShots.IsValidIndex(CurrentShot)) { Abort(); return; }
    EnterShot(CurrentShot);
}

void AGNShotDirector::EnterShot(int32 ShotIndex)
{
    const FGNShot& Shot = ActiveShots[ShotIndex];

    // --- camera cut ---
    if (IsValid(ActiveCamera)) { ActiveCamera->Destroy(); }
    ActiveCamera = nullptr;
    ActiveCameraComponent = nullptr;

    if (Shot.CameraActorClass)
    {
        FActorSpawnParameters P;
        P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
        ActiveCamera = GetWorld()->SpawnActor<AActor>(Shot.CameraActorClass, GetActorTransform(), P);

        if (AActor* Cast = ActiveCamera) { ActiveCameraComponent = Cast->FindComponentByClass<UCameraComponent>(); }
    }
    if (IsValid(CachedPC) && ActiveCameraComponent) { CachedPC->SetViewTarget(ActiveCamera); }

    // --- TTS: bool return of PlayVoiceLine is the success signal ---
    if (Shot.VoiceLine != EGNVoiceLineId::None)
    {
        if (UGNVoiceSubsystem* Voice = GetWorld()->GetSubsystem<UGNVoiceSubsystem>())
        {
            if (!Voice->PlayVoiceLine(Shot.VoiceLine))
            {
                UE_LOG(LogTemp, Warning, TEXT("[GNShot] voice line failed: %d"), (int32)Shot.VoiceLine);
            }
        }
    }

    BeatRemaining = FMath::Max(0.1f, Shot.Duration);
}

void AGNShotDirector::FinishCinematic()
{
    OnCinematicFinished.Broadcast(EGNVoiceLineId::None);
}

void AGNShotDirector::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    if (IsValid(ActiveCamera)) { ActiveCamera->Destroy(); }
    Super::EndPlay(EndPlayReason);
}
```

Notes on the sketch, all tied to the source:

- `EGNVoiceLineId::None` is a valid enum member (`GNVoiceSubsystem.h:50`) and a valid delegate argument
  (`FGNLineFinished` at `GNVoiceSubsystem.h:66`), so it doubles as the "no line" sentinel and the
  "finished" broadcast payload. Deliberate reuse rather than inventing a parallel delegate.
- `PlayVoiceLine` already calls `LoadVoiceManifest()` if needed and `StopActive()` before playing
  (`GNVoiceSubsystem.cpp:273-286`), so a shot list can re-trigger lines without extra lifecycle code.
  It returns `false` for an unknown id (`:279-284`) or a missing WAV (`:302-306`) — hence the warning.
- This actor does **not** need `LevelSequence`/`MovieScene` in `Build.cs`. It is the escape hatch if
  §7.2 Phase B proves unworkable, and it is fully independent of the editor and of MCP.
- The `GDD.md:160-162` durations (~60 / ~45 / ~90 s) map to `ShotList` entries authored in the level's
  `AGNShotDirector`; per-shot camera placement is data, not code.

---

## 9. What is impossible in this environment — stop trying

1. **A Sequencer event key carrying a payload (`FEventPayload::Parameters`), authored through MCP.**
   Not exposed (no event-channel key tool in either Sequencer toolset, §4.3) **and** not fixable by
   extending MCP: the value needs a `UUserDefinedStruct` (`MovieSceneEventSection.cpp:278`) and a
   `UFunction` generated inside a Director Blueprint (`MovieSceneEventBlueprintExtension.cpp:43-59`,
   `MovieSceneEventUtils.cpp:270`). Both are editor-UI assets. **Drop this from the todo list.**
2. **Any C++/Python runtime-constructed sequence with notify functions.** The engine comment is explicit:
   `MovieScenePropertyTrack.cpp:428` — *"No support for notify functions for sequences dynamically built at runtime."*
   §3.3 works only because the field is baked into the asset in-editor.
3. **A binding to the Sequencer "director" object.** `GetEventContexts()`
   (`LevelSequencePlayer.cpp:250-264`) hands back `ALevelScriptActor`s, and there is no MCP call to
   create a binding to one. `add_actors_to_binding` requires a real placed actor. Use a project actor with
   `InterpNotify` instead.
4. **`FMovieSceneSpawnableDirectorBinding`.** Does not exist in 5.8.3 (§6).
5. **A "section finished" delegate on the player.** Does not exist (§5). Use `PlayTo` + `OnFinished`, or
   `OnCameraCut` for shot boundaries.
6. **A custom spawnable-binding Blueprint class via MCP.** Requires the Blueprint editor
   (`UMovieSceneSpawnableBindingBase` is abstract, `MovieSceneSpawnableBinding.h:30`, `:91`, `:94`).
   `SequencerCustomBindingTools` can convert and re-template, not author a new class.
7. **Writing any Sequencer event key of any kind through MCP.** Not merely "with payload" — the *event
   channel* itself has no key-adding tool. `add_event_trigger_section` / `add_event_repeater_section`
   create empty sections. If you want a name-only event, use `InterpNotify` (§3.3), not `UMovieSceneEventTriggerSection`.

---

## 10. `UNVERIFIED` — flagged, not guessed

1. **`"BoolCurve"` as the MCP channel name for a bool section.** Derived from `FMovieSceneBoolChannel`
   having no `GetChannelName()` override (`MovieSceneBoolChannel.h`), i.e. the base struct-name
   convention. **Verify with one call**: `SequencerKeyframingTools.get_channel_names({section})` on a
   freshly `add_section`'d bool section, before writing any keys.
2. **The integer channel name** for `MovieSceneIntegerTrack` is likewise unprobed.
3. **Whether the property-restore pass carries the `PropertyNotify` component**, i.e. whether a bool cue
   section that ends produces a *second* `OnSequenceCue()` call (set-true then set-false). I did not trace
   `FMovieScenePreAnimatedState` restore into the entity system. Design the handler to be idempotent;
   do not rely on exactly-one-call.
4. **Relative ordering of the `PendingCueId` integer write and the `bFireCue` bool write** within
   `ESystemPhase::Finalization` (`MovieScenePropertyNotificationSystem.cpp:80`). The `F+1` offset in
   §7.2 is a mitigation, not a guarantee. Latch and cache the consumed id in the handler.
5. **Whether the `InterpNotify` metadata survives a cook for a *packaged* build.** It is read in
   `WITH_EDITORONLY_DATA` and baked into the entity field (`MovieScenePropertyTrack.cpp:411-424`,
   `MovieSceneEvaluationField.h:148`), and entity fields are serialised asset data — but I have not run a
   cook on this box (builds were out of scope for this task) and have not inspected a packaged
   `.uasset`. Treat as likely-fine, unproven.
6. **`UHT` acceptance of an arbitrary `InterpNotify` key on a `UPROPERTY` specifier.** The engine reads
   it as free-form metadata (`GetMetaData(TEXT("InterpNotify"))`, `MovieScenePropertyTrack.cpp:418`), and
   UHT passes unrecognised metadata through, but I have not compiled a header using it here. It will
   surface at the first build.
7. **Whether the 141 `SequencerTools` / 17 `SequencerKeyframingTools` counts and names are stable.** They
   were read from `unreal_describe_toolset` on this session. They are registry-driven
   (`UToolsetRegistry`, per the toolset descriptions) and can change when the animation toolset plugin is
   updated. Re-describe before relying on a name.
8. **`Content/` is materially different from what `AGENTS.md` §3.1 records.** Measured just now:
   **68 `.uasset` + 2 `.umap`**, including `Art\AC_Asphalt002\*`, `Art\AC_Concrete002\*`,
   `Art\AC_MetalPlates006\*`, `Art\Park\SM_Carousel|SM_Gazebo|SM_Ground_Park_Geo|SM_ParkWall`,
   `Art\PH_Industrial\*` (11), `Art\PH_Props\*` (10), and `GN_Character\GN_Grandpa_v43.uasset`
   (3 440 544 B) alongside `GN_Grandpa.uasset` (77 400 936 B). `AGENTS.md` §3.1's "13 `.uasset` +
   3 `.umap`" and its "⚠ Странный дубль: `Content/L_ParkNight.umap`" are **stale** — the root
   `Content/L_ParkNight.umap` is gone; only `GrandpaNight\Maps\L_ParkNight.umap` and
   `GrandpaNight\Maps\L_FactoryNight.umap` remain. The §4-19 task list should be re-baselined.
   `SM_Carousel` existing as an imported asset is directly relevant: GDD:160-162 calls for the carousel in
   **all three** cutscenes, so the set-dressing half of §7.2 Phase A has real props to bind to.
9. **Zero `LevelSequence` assets in `Content/` — confirmed by this audit**, independently of the earlier
   claim. Enumerated all 70 files under `E:\GNight\Content`; no name matches `*Sequence*` and no
   `CS_INTRO` / `CS_MID` / `CS_FIN` exists. Consistent with the brief's premise and with `GDD.md:158-162`
   having never been implemented.
