# Cutscene camera binding — engine-source research, UE 5.8.3

**Date:** 2026-09-29 · **Lane:** read-only research + plan · **Owned output:** this file only.
**Engine source read:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` and `Engine\Plugins`.
**Discipline:** every `file:line` below comes from a command run in this session. Anything I did not
run is written `UNVERIFIED` in the sentence that needs it.

---

## 0. The four answers, up front

| # | Question | Answer |
|---|---|---|
| 1 | Is the camera cut scriptable from Python? | **YES.** `set_editor_property("camera_binding_id", …)` is the correct route and the property name was never wrong. The value handed to it was the wrong **type**. One-line fix. |
| 2 | Do three single-shot sequences need a cut at all? | **YES, unconditionally.** The cut track instance is the only thing that changes the player's view. "Author it with no cut" is not available in a first-person game with a player pawn. |
| 3 | Does the master-track transform drive the spawned camera? | **NO — provably not.** A master track has no object binding, so the transform section's entity never gets a `GenericObjectBinding` component and resolves no target. The keys serialise; nothing moves. |
| 4 | Can the Event Endpoint be bound from a C++ Director at runtime? | **No** (it is asset-level, editor-only data). **But it can be bound from a C++ *editor module*** in one call per key — which removes the fiddly half. The Director Blueprint itself is still required. |

**And a third defect the brief did not include, which gates everything else: there is no camera in
the saved assets at all.** See §5. Fixing the cut binding alone will not make a render show a shot.

---

## 1. Is the camera cut scriptable? Yes — the property name was right, the value type was wrong

### 1.1 The property

`UMovieSceneCameraCutSection` stores the binding in a member called **`CameraBindingID`**:

- `MovieSceneTracks/Public/Sections/MovieSceneCameraCutSection.h:95-96`
  ```
  /** The camera binding that this movie CameraCut uses */
  UPROPERTY(EditAnywhere, Category="Section")
  FMovieSceneObjectBindingID CameraBindingID;
  ```

So the prior lane's guess at the name `CameraBindingID` was **correct**, and the property **is**
`EditAnywhere`, hence script-visible. It is also script-reachable through two `UFUNCTION`s on the
same class:

- `MovieSceneCameraCutSection.h:41-42` — `UFUNCTION(BlueprintPure)` `GetCameraBindingID()`
- `MovieSceneCameraCutSection.h:48-49` — `UFUNCTION(BlueprintCallable)` `SetCameraBindingID(const FMovieSceneObjectBindingID&)`

There is also a plain C++ convenience setter that takes a `FGuid` and wraps it —
`MovieSceneCameraCutSection.h:35-38` `SetCameraGuid()` — but it is **not** a `UFUNCTION`, so it is
not callable from Python or Blueprint. That is a red herring for scripting, not a route.

### 1.2 Why the run failed

The error is a **type** error, not a name error:

```
Failed to convert type 'Guid' to property 'CameraBindingID' (StructProperty)
NativizeStructInstance: Cannot nativize 'Guid' as 'MovieSceneObjectBindingID'
```
— `Saved/Logs/NightWithGrandpa-backup-2026.09.29-12.15.38.log:3931-3933` (and `:4030-4032`,
`:4131-4133` for the other two sequences; the same error in the earlier run at
`_staging/build/author_cutscenes_REAL.log:3980-3982`).

The offending line is `_staging/build/author_cutscenes.py:1697-1698`:

```python
bid = binding.get_id()
section.set_editor_property("camera_binding_id", bid)
```

`binding.get_id()` is `UMovieSceneBindingExtensions::GetId`, declared at
`Plugins/MovieScene/SequencerScripting/Source/SequencerScripting/Public/ExtensionLibraries/MovieSceneBindingExtensions.h:43-44`
as returning **`FGuid`**, not the struct:

```cpp
UFUNCTION(BlueprintCallable, Category = "Sequencer|Sequence", meta=(ScriptMethod))
static UE_API FGuid GetId(const FMovieSceneBindingProxy& InBinding);
```

Its implementation returns a bare guid and nothing more —
`…/Private/ExtensionLibraries/MovieSceneBindingExtensions.cpp`:
`return InBinding.BindingID;`

So the script fed a `Guid` into a `StructProperty`. **The property name was right all along.**

### 1.3 The claim being retracted

The comment at `author_cutscenes.py:1693-1695` asserts:

> *"FMovieSceneObjectBindingID has no python-reachable constructor from a Guid
> (MovieSceneObjectBindingID.h:211-238)"*

**This is refuted.** The header lines cited are real — `MovieSceneObjectBindingID.h:211-241` does
show that the *constructors* take a `FRelativeObjectBindingID` or an `FFixedObjectBindingID`, not
a `FGuid`. But the conclusion drawn from that is wrong, because **you do not need a constructor at
all.** You do not build the ID from a `Guid`; you ask the engine for one.

### 1.4 The correct value producer

```
Plugins/MovieScene/SequencerScripting/Source/SequencerScripting/Public/ExtensionLibraries/
  MovieSceneSequenceExtensions.h:449-457

/**
 * Get the binding ID for a binding within a sequence.
 * @note: The resulting binding is only valid when applied to properties within the
 *        same sequence as this binding. ...
 */
UFUNCTION(BlueprintCallable, Category = "Sequencer|Sequence", meta = (ScriptMethod))
static UE_API FMovieSceneObjectBindingID GetBindingID(UMovieSceneSequence* Sequence, const FMovieSceneBindingProxy& InBinding);
```

Its implementation is a one-liner —
`…/Private/ExtensionLibraries/MovieSceneSequenceExtensions.cpp:901-904`:

```cpp
FMovieSceneObjectBindingID UMovieSceneSequenceExtensions::GetBindingID(UMovieSceneSequence* Sequence, const FMovieSceneBindingProxy& InBinding)
{
	return UE::MovieScene::FRelativeObjectBindingID(InBinding.BindingID);
}
```

**This is byte-for-byte the same construction the engine's own C++ uses** when it creates a cut:

- `Editor/MovieSceneTools/Private/TrackEditors/CameraCutTrackEditor.cpp:413`
  `CameraCutTrack->AddNewCameraCut(UE::MovieScene::FRelativeObjectBindingID(ObjectGuid), KeyTime);`
- `Editor/MovieSceneTools/Private/TrackEditors/CameraCutTrackEditor.cpp:576`
  `FindOrCreateCameraCutTrack()->AddNewCameraCut(InBindingID, KeyTime);`
- `Editor/MovieSceneTools/Private/MovieSceneToolHelpers.cpp:3651` (FBX import)
  `CameraCutTrack->AddNewCameraCut(UE::MovieScene::FRelativeObjectBindingID(CameraGuid), …);`

So the Python route is not a workaround; it is the same object the editor builds.

**Note on the Python name:** `GetBindingID` carries `meta=(ScriptMethod)` but its first parameter
is a `UMovieSceneSequence*`, not the owning struct type, so it is **not** hoisted onto a struct. It
stays a static. From Python:

```python
bid = unreal.MovieSceneSequenceExtensions.get_binding_id(seq, binding)
section.set_editor_property("camera_binding_id", bid)
```

`UNVERIFIED`: that the Python marshaller accepts the returned struct in `set_editor_property`. The
C++ side is proven by source (UFUNCTION + return type + implementation); the binding-layer hop is
not something I ran. It is the one thing to check on the next editor run.

### 1.5 The `HasNativeMake` red herring

`MovieSceneObjectBindingID.h:201` declares `USTRUCT(BlueprintType, meta=(HasNativeMake))`, which
reads like an invitation to `unreal.MovieSceneObjectBindingID.make_…`. There is **no such function**:

- `grep -r "MakeMovieSceneObjectBindingID"` over `Engine/Source` → **zero hits**
- `grep "ObjectBindingID.*HasNativeMake|HasNativeMake.*ObjectBindingID"` over `Engine/Source` → **zero hits**

The meta is stale. Do not write code against it. `GetBindingID` is the route.

### 1.6 Two other producers, both inferior

- **By tag:** `UMovieSceneSequence::FindBindingByTag` —
  `Runtime/MovieScene/Public/MovieSceneSequence.h:314-315`, `UFUNCTION(BlueprintCallable)`, returns
  the struct. Requires first tagging the binding, which
  `Plugins/…/Public/ExtensionLibraries/MovieSceneBindingTagExtensions.h:42-43`
  (`TagBinding`, `BlueprintCallable`, `ScriptMethod`) can do from Python. **Two steps instead of
  one; no benefit. Listed only so nobody re-derives it.**
- **Via the player actor:** `ALevelSequenceActor::FindNamedBinding` —
  `Runtime/LevelSequence/Public/LevelSequenceActor.h:243-244`. Requires a player in the world.
  Wrong tool for authoring.

### 1.7 Is there an `add_camera_cut`?

**No.** Two independent checks:

- The full list of `SequencerScripting/…/Public/ExtensionLibraries/*.h` contains **no**
  `MovieSceneCameraCutTrackExtensions.h`. (Enumerated this session; the 18 headers are
  `MovieSceneBindingExtensions`, `…BindingTagExtensions`, `…ConditionExtensions`,
  `…EventTrackExtensions`, `…FolderExtensions`, `…MaterialTrackExtensions`,
  `…PrimitiveMaterialTrackExtensions`, `…PropertyTrackExtensions`, `…SectionEasingExtensions`,
  `…SectionExtensions`, `…SequenceExtensions`, `…TimeWarpExtensions`, `…TrackExtensions`,
  `…VectorTrackExtensions`, `SequencerScriptingRangeExtensions`, plus `MovieSceneScriptingChannel.h`,
  `SequencerBindingProxy.h`, `SequencerScripting.h`, `SequencerScriptingRange.h`,
  `SequenceTimeUnit.h`.)
- `UMovieSceneCameraCutTrack::AddNewCameraCut` — `MovieSceneCameraCutTrack.h:44` — is declared
  **without** a `UFUNCTION` macro, so it is not reflected and not Python-callable.

**Therefore `set_editor_property` on the section IS the supported Python route.** The script's
instinct at `author_cutscenes.py:1690-1692` was right; only the comment above it was wrong.

### 1.8 Spawnable vs possessable as the cut target

Either is legal — the section doc says *"The camera possessable **or** spawnable**"* —
`MovieSceneCameraCutSection.h:90`. For this project a **spawnable** is the right kind (one camera per
sequence, no level actor to reference). But see §5: the spawnable is not actually in the asset.

---

## 2. Do three single-shot sequences need a cut? Yes — there is no cut-free route

The brief asked me to weigh "a cut is only needed to select between multiple shots". That is true of
the *sequencing* role of a cut, but a cut also has an *activation* role, and in a first-person game
with a player pawn the activation role cannot be dropped.

The camera cut track instance is the only thing that ever hands the sequence's camera to the player:

`Runtime/MovieSceneTracks/Private/TrackInstances/MovieSceneCameraCutTrackInstance.cpp:83`

```cpp
Player->UpdateCameraCut(Params.ViewTarget, nullptr, Params.bIsJumpCut);
```

and the plumbing around it — `FCameraCutPlaybackCapabilityCompatibilityWrapper::OnCameraCutUpdated`
at the same file `:73-86`, guarded by `ShouldUpdateCameraCut()` at `:47-60`. There is no other
writer of the player's view target on the sequence path. A sequence with a moving, bound camera and
**no cut** animates a camera that nobody is looking through; the player keeps their pawn camera and
sees the level.

So for THIS content:

- **A cut is required.** One `UMovieSceneCameraCutTrack` + one section spanning the whole shot is the
  minimum, and that is already what the script does (`author_cutscenes.py:1671-1689`).
- Three sequences × one cut each is the correct shape for three single-shot cutscenes. Multiple
  sections on one track would only be needed for multiple shots *inside* one sequence, which this
  content does not have.

**Fragility note (not a blocker):** `UMovieSceneCameraCutTrack`'s constructor sets
`bAutoArrangeSections(true)` — `Runtime/MovieSceneTracks/Private/Tracks/MovieSceneCameraCutTrack.cpp:22`
— so cut sections self-resize to fill gaps. With one section spanning `0..end_frame` and a matching
playback range this is harmless, but if the script is ever re-run against an asset with an existing
cut, `set_range` plus auto-arrange can leave the section extending past the intended shot. Also note
that `AddNewCameraCut` (`…/MovieSceneCameraCutTrack.cpp:34-54`) is idempotent — it reuses a section
whose range already matches instead of adding a second one — which the Python route does not
inherit.

---

## 3. Does the master-track transform drive the spawned camera? No — and this is provable in source

### 3.1 The mechanism

`Runtime/MovieSceneTracks/Private/Sections/MovieScene3DTransformSection.cpp:679-703` —
`UMovieScene3DTransformSection::ImportEntityImpl`, with the load-bearing line at `:700`:

```cpp
FGuid ObjectBindingID = Params.GetObjectBindingID();

auto BaseBuilder = FEntityBuilder()
    .Add(BuiltInComponentTypes->PropertyBinding, Track->GetPropertyBinding())
    .AddConditional(BuiltInComponentTypes->BoundObjectResolver,
                    MovieSceneHelpers::ResolveSceneComponentBoundObject,
                    Track->IsA<UMovieScene3DTransformTrack>())
    .AddConditional(BuiltInComponentTypes->GenericObjectBinding,
                    ObjectBindingID, ObjectBindingID.IsValid());
```

The `GenericObjectBinding` component — the thing that tells the evaluation field *which object* the
property template is bound to — is added **only if `ObjectBindingID.IsValid()`**.

And `ObjectBindingID` comes from the track:
`Runtime/MovieScene/Private/Evaluation/Instances/MovieSceneTrackEvaluator.cpp:260`
(and identically `:300`)

```cpp
Operand.ObjectBindingID = Track->GetObjectBindingID();
```

A **master** track is a member of `UMovieScene::Tracks` (added by
`Runtime/MovieScene/Private/MovieScene.cpp`, the guid-less `UMovieScene::AddTrack(TrackClass)`
overload, which does `Tracks.Add(CreatedType)` and never sets an `ObjectBindingID`). Therefore
`ObjectBindingID` is invalid → the `GenericObjectBinding` component is **absent** → the
`BoundObjectResolver` has no target → the property template entity resolves **no object** → the
transform is never applied to anything.

**A master-track 3D transform is inert.** The keys serialise, the asset saves, the script reports
success, and nothing moves.

`UNVERIFIED`: I have not rendered a sequence to observe the inertness directly. The source argument
above is complete and I consider it decisive, but a render is the confirming evidence and I did not
run one.

### 3.2 Why the spawnable binding's `add_track` returned None — correctly

The script's fallback logic at `author_cutscenes.py:1552-1553` tries
`binding.add_track(xform_cls)` then `seq.add_track(xform_cls)`. The first returns None on a
spawnable, and the reason is structural, not a spelling drift:

`UMovieSceneBindingExtensions::AddTrack` — `…/Private/ExtensionLibraries/MovieSceneBindingExtensions.cpp`:

```cpp
const bool bBindingExists = MovieScene->FindBinding(InBinding.BindingID) != nullptr;
if (bBindingExists) { … return NewTrack; }
```

and `UMovieScene::FindBinding` — `Runtime/MovieScene/Private/MovieScene.cpp` — searches **only**
`ObjectBindings`:

```cpp
FMovieSceneBinding* UMovieScene::FindBinding(const FGuid& ForGuid)
{
	int32 Index = IndexOfBinding(ForGuid);
	if (Index != INDEX_NONE) { return &ObjectBindings[Index]; }
	return nullptr;
}
```

Spawnables live in a separate `Spawnables` array, not `ObjectBindings`. So for a spawnable guid,
`FindBinding` returns null and the proxy `AddTrack` returns nothing. (`UMovieScene::AddTrack(TrackClass,
ObjectGuid)` is even stricter — it carries `check(ObjectGuid.IsValid())` and returns nullptr if
`FindBinding` misses.)

**The script's diagnosis at `author_cutscenes.py:1531-1534` was right; only its remedy was wrong.**

### 3.3 The correct structure, and it is scriptable

Every engine call site adds a 3D transform track **with an object binding**. I enumerated all
`UMovieScene3DTransformTrack` construction sites under `Editor/MovieSceneTools`; every one passes a
Guid, none uses the guid-less master overload — e.g.
`MovieSceneToolHelpers.cpp:3085-3089` (`FindTrack<…>(ObjectBinding)` then
`AddTrack<…>(ObjectBinding)`), `AttachTrackEditor.cpp:362`,
`ComponentConstraintChannelInterface.cpp:395-399`.

The canonical structure for an animated **spawned** camera is:

1. `MovieSceneSpawnTrack` (master) with one section spanning the shot — governs *when* the object exists.
2. A **spawnable** binding of `ACineCameraActor`.
3. A **child possessable** binding parented to that spawnable.
4. `MovieScene3DTransformTrack` on the **child possessable** — this is what actually drives the transform.
5. `MovieSceneCameraCutTrack` (master) with `CameraBindingID` = the **spawnable** binding.

Both steps 3 and 4 are reachable from Python today:

- `GetChildPossessables` — `MovieSceneBindingExtensions.h:162-163`, `BlueprintCallable`, `ScriptMethod`
- `SetParent` — `MovieSceneBindingExtensions.h:198-199`, `BlueprintCallable`, `ScriptMethod`
- `AddTrack` on that child — `MovieSceneBindingExtensions.h:153-154`

`UNVERIFIED`: that `get_child_possessables` on a spawnable returns a usable proxy on this build, and
that `binding.add_track(...)` on it returns a track. Both are `UFUNCTION`s so they are reflected, but
I did not run them.

**Simpler alternative if the shot is truly single and hand-placed:** author the camera as a
**possessable** bound to a `CineCameraActor` already sitting in the level. Then step 3 collapses —
the possessable *is* the binding, and `binding.add_track(xform_cls)` works on the first try, which is
exactly the route that failed here only because the binding was a spawnable. This costs one level
actor per cutscene and buys back the entire §3.3 complexity. For three static shots in three levels
this is the lower-risk option; for a camera that must exist only during the cutscene it is not.

---

## 4. The Event Endpoint

### 4.1 What it is, and why the keys are currently inert

The endpoint is a weak pointer to a Blueprint **graph node**:

`Runtime/MovieSceneTracks/Public/Channels/MovieSceneEvent.h:92-94`
```
/** Serialized weak pointer to the function entry (UK2Node_FunctionEntry) or custom event node
 *  (UK2Node_CustomEvent) within the blueprint graph for this event. Stored as an editor-only
 *  UObject so UHT can parse it when building for non-editor. */
UPROPERTY(EditAnywhere, Category="Sequencer|Event")
TWeakObjectPtr<UObject> WeakEndpoint;
```

It is inside `#if WITH_EDITORONLY_DATA` (the block opens at `MovieSceneEvent.h:80`). With it null,
the event is a **silent no-op** — not a warning, not an assert:

`Runtime/MovieSceneTracks/Private/Sections/MovieSceneEventTriggerSection.cpp:43-46`
```cpp
if (Events[EventIndex].Ptrs.Function == nullptr)
{
	return;
}
```

This confirms `author_cutscenes.py:14-18`: the payload keys are authored and read back correctly, and
they are correct, and they do nothing.

### 4.2 Can a C++ Director class bind the endpoint in its constructor? **No.**

Three independent reasons:

1. **Wrong location.** The endpoint is stored per-event in the **sequence asset's** channel data
   (`FMovieSceneEvent::WeakEndpoint`), not in the Director. `UMovieSceneSequence::CreateDirectorInstance`
   — `Runtime/MovieScene/Public/MovieSceneSequence.h:301-304` — *instantiates* a director during
   evaluation; it never writes to the asset. A Director constructor runs per-playback and cannot
   reach the `FMovieSceneEvent` values.
2. **Editor-only field.** `MovieSceneEvent.h:80-108` — `WeakEndpoint`, `PayloadVariables`,
   `BoundObjectPinName` are all inside `WITH_EDITORONLY_DATA` and are not present in a cooked build.
   Nothing at runtime could bind them even in principle.
3. **The call is compiled, not resolved at runtime.** `Ptrs.Function` is populated by the Blueprint
   compiler via `FMovieSceneDirectorBlueprintUtils::GenerateEntryPoint`
   — `Editor/MovieSceneTools/Public/MovieSceneDirectorBlueprintUtils.h:202-210`. It is produced at
   Blueprint-compile time, from the endpoint node.

So: **the C++-Director-constructor idea is a dead end.** Say so plainly in the plan.

### 4.3 What *is* possible: bind from a C++ **editor module**, one call per key

There is a purpose-built API for exactly this, and it is a plain C++ struct (not a `UCLASS`, so
**not** reachable from Python, and **not** reachable from the runtime module):

`Editor/MovieSceneTools/Public/MovieSceneEventUtils.h:46-54`
```cpp
/**
 * As with CreateUserFacingEvent, but also binds the section to a UBlueprintExtension which
 * ensures that it will hook into the compilation process to generate its entry point function graph
 */
static UE_API UK2Node_CustomEvent* BindNewUserFacingEvent(
    FMovieSceneEvent* EntryPoint, UMovieSceneEventSectionBase* EventSection, UBlueprint* Blueprint);
```

Its implementation
(`Editor/MovieSceneTools/Private/MovieSceneEventUtils.cpp:129-154`) does the **whole** job in one
call:

- `:140` `BindEventSectionToBlueprint(EventSection, Blueprint)` — hooks the section to compile
- `:143` `GenerateEventDefinition(Track)` — builds the endpoint definition
- `:144` `CreateEventEndpoint(Blueprint, EndpointDefinition)` — creates a `UK2Node_CustomEvent`
- `:149` `FindCallTargetPin(...)` — locates the bound-object pin
- `:150` `SetEndpoint(EntryPoint, EventSection, NewEventNode, BoundObjectPin)` — writes
  `EntryPoint->WeakEndpoint` (`MovieSceneEventUtils.cpp:244`) and `BoundObjectPinName` (`:236`)

The custom-event node is created with the right name and pins:
`Editor/MovieSceneTools/Private/MovieSceneDirectorBlueprintUtils.cpp:55-85`
(`CreateEventEndpoint`; the event graph is named `"Sequencer Events"`,
`MovieSceneEventUtils.cpp:82`, and the default event name is `"SequenceEvent"`, `:81` / `:123`).

**So the per-key binding — the fiddly, silent-failure part — is fully scriptable in C++ editor code.**
One call per key, 7 keys per sequence, 21 total.

**Cost, stated honestly:** the project has exactly **one** module. From
`NightWithGrandpa.uproject:6-14`:
```json
{ "Name": "GrandpaNight", "Type": "Runtime", "LoadingPhase": "Default", … }
```
There is no editor module. Using `FMovieSceneEventUtils` requires **adding one** (a second
`Type: "Editor"` module with `MovieSceneTools` in its `PrivateDependencyModuleNames`). That is real
work — it is not a one-file change — but it is bounded, and it is strictly less fragile than 21
hand-made bindings in the Sequencer UI where one missed click is invisible until playback.

**What it does NOT remove:** the Director Blueprint asset itself. It still must exist, be assigned to
`ULevelSequence::DirectorBlueprint` (`Runtime/LevelSequence/Public/LevelSequence.h:165-166`), and its
generated custom event still has to be **wired** to the logic that calls the receiver.
`BindNewUserFacingEvent` creates the node and the pins; it writes no body. This is the honest limit
of the "C++ removes the blocker" claim: it removes the *binding*, not the *Blueprint*.

### 4.4 The Blueprint, specified precisely enough to build without re-deriving

**Asset:** a Blueprint with parent class **`LevelSequenceDirector`**.
`Runtime/LevelSequence/Private/LevelSequence.cpp:970-1005` — `ULevelSequence::CreateDirectorInstance`
only instantiates `DirectorClass` if `DirectorClass->IsChildOf(ULevelSequenceDirector::StaticClass())`,
so any other parent returns `nullptr` and every event silently dies.

**Assignment:** set it on each sequence asset's `DirectorBlueprint` property
(`LevelSequence.h:165-166`). `UNVERIFIED`: whether `seq.set_editor_property("director_blueprint", bp)`
works from Python — both `DirectorBlueprint` and `DirectorClass` (`LevelSequence.h:172`) are declared
plain `UPROPERTY()` with no `EditAnywhere`, so I have not confirmed the Python marshaller exposes
them. If it refuses, set it once in the editor and it is a per-asset, non-repeating operation anyway.

**Contents, in order:**

1. **Event Graph** named `Sequencer Events` (the engine creates this itself if absent —
   `MovieSceneDirectorBlueprintUtils.cpp:58` `FindOrCreateEventGraph`).
2. One **Custom Event** node per event key. Name: `SequenceEvent` by default
   (`MovieSceneEventUtils.cpp:81`); `BindNewUserFacingEvent` appends a unique suffix via
   `FBlueprintEditorUtils::FindUniqueKismetName` (`MovieSceneDirectorBlueprintUtils.cpp:63`).
3. That custom event's **input pins must be exactly the six payload key names, as `String` inputs**:
   `Action`, `LineId`, `CueId`, `Flag`, `Value`, `IntArg`.
   This is not a style choice — it is forced by
   `Source/GrandpaNight/GNCutsceneReceiver.h:138-140`:
   ```cpp
   UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Grandpa|Cutscene|Event")
   void OnCutsceneEvent(const FString& Action, const FString& LineId, const FString& CueId,
                        const FString& Flag, const FString& Value, const FString& IntArg);
   ```
   The endpoint must be the **override of this event** (a `BlueprintNativeEvent` override is a
   `UK2Node_CustomEvent`, which is exactly what `SetEndpoint` accepts —
   `MovieSceneEventUtils.cpp:229-232`:
   `checkf(bIsFunction || bIsCustomEvent, TEXT("Only functions and custom events are supported as event endpoints"))`).
   **A payload key with no matching pin is silently dropped** and reported only as a Message Log
   Note — `MovieSceneDirectorBlueprintUtils.cpp:337-347`:
   `"Stale Sequencer endpoint payload parameter {0} has been removed."`. Six pins, no more, no
   fewer; all `String`, because the payload carries no other type
   (`MovieSceneEvent.h:37-42` — only `Value` is `EditAnywhere`; `ObjectValue` is not exposed).
4. **Event Exec → Call `On Cutscene Event` on the receiver component.** The receiver is
   `UGNCutsceneReceiver`, a `UActorComponent` with `meta=(BlueprintSpawnableComponent)`
   (`GNCutsceneReceiver.h:116`). Get a reference however the level already provides it (a component
   on the cutscene trigger actor, or `Get Actor` → `Get Component`).
   The override does the dispatch; no extra logic is needed —
   `GNCutsceneReceiver.h:130-137` documents that the generated endpoint function's pin shape is
   exactly what a `BlueprintNativeEvent` override wants.
5. **Compile the Blueprint.** `Ptrs.Function` is produced by the Blueprint compiler
   (`MovieSceneDirectorBlueprintUtils.h:202-210`). A stale Blueprint means inert keys.

**Alternative that skips the custom-event body entirely:** make the endpoint a **function** endpoint
instead (`FMovieSceneDirectorBlueprintEndpointDefinition::EndpointType = Function`,
`MovieSceneDirectorBlueprintUtils.h:36-41`, `CreateFunctionEndpoint` at `:200`) whose
`EndpointSignature` is a `UFunction` with the same six `FString` parameters. Then a C++ class can
own the body and the Blueprint only supplies the node. `UNVERIFIED` — I did not verify that a
function endpoint accepts an arbitrary `UFunction` signature through this path; it is the shape the
API suggests, not something I ran.

---

## 5. ⛔ The third defect: there is no camera in the saved assets

This is not in the brief and it gates the whole outcome. I dumped the string/name table of all three
`.uasset` files this session.

**Every one of the three assets contains no object bindings of any kind.** The only script imports
present are:

```
CS_01_Gate    : /Script/CoreUObject, /Script/LevelSequence, /Script/MovieScene, /Script/MovieSceneTracks
CS_02_Factory : (identical)
CS_03_Dawn    : (identical)
```

There is **no `/Script/CinematicCamera`**, **no `CineCameraActor` token**, and **no
`ObjectBindings` / `Spawnables` / `Possessables` property name** in any of the three name tables.
The `MovieScene` object has `Tracks` and `MetaDataObjects`, and that is all.

What *is* present in `CS_01_Gate`:
`MovieSceneCameraCutTrack`, `MovieSceneCameraCutSection`, `MovieScene3DTransformTrack`,
`MovieScene3DTransformSection` (×2), `MovieSceneEventTrack`, `MovieSceneEventTriggerSection`,
`MovieSceneEventChannel`, `MovieSceneEvent`, `MovieSceneEventPayloadVariable`,
`MovieSceneDoubleChannel`, plus the payload strings `Action`, `CueId`, `LineId`, `Value`,
`GN_InputFree`, `GN_InputLocked`, `grandpa_01`, `grandpa_02`, `ignat_02`, `ignat_03`,
`CS_INTRO_Arrival`, `PlaySting`, `PlayVoiceLine`, `SetGameplayFlag`.

That is a **master-track-only** sequence: three master tracks, zero bindings. The event-key work the
brief calls DONE is genuinely done and correctly serialised. But:

- The `CameraBindingID` would point at a binding that **does not exist** even once the type bug is
  fixed. `UMovieSceneCameraCutSection::GetFirstCamera`
  (`MovieSceneCameraCutSection.h:61-69`) resolves the binding through the player; with no binding
  there is nothing to resolve.
- The master-track transform drives nothing (§3).

**The log claims the spawnable was added, and it was not saved:**

`Saved/Logs/NightWithGrandpa-backup-2026.09.29-12.15.38.log:3923` (and `:4022`, `:4123`)
```
binding added via LevelSequenceEditorSubsystem.add_spawnable_from_class
transform track via seq.add_track (master track)
transform section channels: Location.X, Location.Y, Location.Z, Rotation.X, Rotation.Y,
                            Rotation.Z, Scale.X, Scale.Y, Scale.Z
transform keys written: 24 of 12 requested
WARN  CS_01_Gate: could not bind the camera cut to the camera (… 'Guid' … 'MovieSceneObjectBindingID')
```

`AddSpawnableFromClass` is
`Plugins/MovieScene/LevelSequenceEditor/Source/LevelSequenceEditor/Public/LevelSequenceEditorSubsystem.h:156-158`
— `UFUNCTION(BlueprintCallable)`, so it is a real API and the returned proxy is not fabricated. But
its result is absent from all three saved packages. `UNVERIFIED`: **why**. Candidate causes I did
not distinguish between: the spawnable was added to a different `UMovieSceneSequence` object than the
one saved; the package was saved without the spawnable marked dirty; or the binding proxy was
created and then discarded. The script should assert the binding survives a save-and-reload before
trusting the return value — right now it trusts a transient.

**Second, smaller defect in the same receipts:** `transform keys written: 24 of 12 requested`
(`:3929`, `:4028`, `:4129`). Twelve keys were requested and **twenty-four** were written. The master
`UMovieScene3DTransformTrack` accumulated **two** sections — the name table confirms
`MovieScene3DTransformSection` ×2 — and every key was written into both. That is a re-run artifact
(the script is meant to be idempotent, `author_cutscenes.py:97-98`: *"an existing asset is REUSED,
not deleted and recreated"*), and it means the sections' ranges may not match. Anything that reads
those channels will see doubled keys.

---

## 6. Minimal change list, in dependency order

Each step is independently verifiable and none requires the next.

1. **Fix the camera-cut binding type.** One line at `author_cutscenes.py:1697`:
   ```python
   bid = unreal.MovieSceneSequenceExtensions.get_binding_id(seq, binding)
   ```
   replaces `binding.get_id()`. Delete the false comment at `:1690-1695` — it will otherwise be
   inherited by the next reader as this project has already retracted one research note for exactly
   that. **Verify:** the section's `camera_binding_id` reads back equal to the spawnable proxy's id.
   `UNVERIFIED` until run.

2. **Make the spawnable survive the save.** Assert it: after `add_spawnable_from_class`, re-read
   `seq.get_bindings()` (or `locate_bound_objects`) and hard-fail if empty, and re-assert **after**
   save-and-reload. Until this passes, step 1 binds to nothing. **Verify:** the saved `.uasset`
   imports `/Script/CinematicCamera` and its name table contains `ObjectBindings`.

3. **Move the transform onto a real binding.** Add a child possessable under the spawnable
   (`get_child_possessables` → `set_parent`) and `add_track` the 3D transform there; drop the
   master-track track. **Verify:** `MovieScene3DTransformSection` count is 1 (not 2) and the
   transform track's owning binding is the child, not the master. `UNVERIFIED` until run.
   *Cheaper alternative:* author the three cameras as level `CineCameraActor` **possessables**, which
   removes this step entirely — see §3.3.

4. **Compile the Director Blueprint** with `LevelSequenceDirector` as parent, the six `String` pins,
   and a body calling `On Cutscene Event` — §4.4. Or add an editor module and call
   `FMovieSceneEventUtils::BindNewUserFacingEvent` per key — §4.3. The endpoint is inert until this
   lands; nothing about it is visible without a render.
5. **Render one cutscene and look.** Every claim above about what is and is not visible is
   source-level. Only a render settles it. Per AGENTS.md §2.6 the gate is the orchestrator's own
   vision via `read` on the capture, with MATERIAL shading before judging.

---

## 7. Citation index — commands run this session

| Claim | Source |
|---|---|
| `CameraBindingID` is `EditAnywhere` | `MovieSceneCameraCutSection.h:95-96` |
| `GetCameraBindingID` / `SetCameraBindingID` are UFUNCTIONs | `MovieSceneCameraCutSection.h:41-42`, `:48-49` |
| `SetCameraGuid(FGuid)` exists but is not a UFUNCTION | `MovieSceneCameraCutSection.h:35-38` |
| Section accepts possessable *or* spawnable | `MovieSceneCameraCutSection.h:90` |
| `AddNewCameraCut` is not a UFUNCTION | `MovieSceneCameraCutTrack.h:44` |
| No camera-cut extension library in SequencerScripting | enumerated `…/Public/ExtensionLibraries/*.h` |
| `GetId` returns `FGuid` | `MovieSceneBindingExtensions.h:43-44`; impl `…Extensions.cpp` `return InBinding.BindingID;` |
| **The route:** `GetBindingID` returns the struct | `MovieSceneSequenceExtensions.h:449-457`; impl `:901-904` `return UE::MovieScene::FRelativeObjectBindingID(InBinding.BindingID);` |
| Engine C++ builds cut IDs identically | `CameraCutTrackEditor.cpp:413`, `:576`; `MovieSceneToolHelpers.cpp:3651` |
| `HasNativeMake` has no implementation | two greps over `Engine/Source`, zero hits |
| Tag route exists (inferior) | `MovieSceneSequence.h:314-315`; `MovieSceneBindingTagExtensions.h:42-43` |
| Player-side route exists (inferior) | `LevelSequenceActor.h:243-244` |
| Struct constructors take relative/fixed, not Guid | `MovieSceneObjectBindingID.h:211-241` |
| `Guid` field is `EditAnywhere` | `MovieSceneObjectBindingID.h:404-405` |
| Camera cut is the only view-target writer | `MovieSceneCameraCutTrackInstance.cpp:73-86` (`:83`) |
| Master-track transform is inert | `MovieScene3DTransformSection.cpp:679-703` (`:700`); `MovieSceneTrackEvaluator.cpp:260` |
| Spawnable `add_track` → None is structural | `MovieSceneBindingExtensions.cpp` `AddTrack`; `MovieScene.cpp` `FindBinding` (searches `ObjectBindings` only) |
| `AddTrack(…, Guid)` has `check(ObjectGuid.IsValid())` | `MovieScene.cpp` `UMovieScene::AddTrack` |
| All engine transform-track sites pass a binding | enumerated `UMovieScene3DTransformTrack` sites under `Editor/MovieSceneTools` |
| Child possessable + parent are scriptable | `MovieSceneBindingExtensions.h:162-163`, `:198-199` |
| Endpoint is an editor-only Blueprint graph node | `MovieSceneEvent.h:80-94` |
| Unbound events are a silent no-op | `MovieSceneEventTriggerSection.cpp:43-46` |
| `CreateDirectorInstance` cannot bind endpoints | `MovieSceneSequence.h:301-304`; `LevelSequence.cpp:970-1005` |
| `BindNewUserFacingEvent` does the whole binding | `MovieSceneEventUtils.h:46-54`; impl `:129-154` |
| `SetEndpoint` writes `WeakEndpoint` | `MovieSceneEventUtils.cpp:236`, `:244` |
| `checkf` limits endpoints to function/custom-event | `MovieSceneEventUtils.cpp:229-232` |
| Custom event graph name / event name | `MovieSceneEventUtils.cpp:81-82`, `:123` |
| Stale payload pins dropped as a Note | `MovieSceneDirectorBlueprintUtils.cpp:337-347` |
| `Ptrs.Function` is compiler-generated | `MovieSceneDirectorBlueprintUtils.h:202-210` |
| Project has one Runtime module only | `NightWithGrandpa.uproject:6-14` |
| Receiver signature / 6 pins | `GNCutsceneReceiver.h:116`, `:138-140` |
| `bAutoArrangeSections` default true | `MovieSceneCameraCutTrack.cpp:22` |
| `AddNewCameraCut` is idempotent | `MovieSceneCameraCutTrack.cpp:34-54` |
| Assets contain no bindings | string-table dump of all three `.uasset` (§5) |
| 17:15 run receipts | `Saved/Logs/NightWithGrandpa-backup-2026.09.29-12.15.38.log:3923-3933`, `:4022-4032`, `:4123-4133` |

**Explicitly UNVERIFIED, in one place:**

- The Python marshaller accepts `get_binding_id`'s struct in `set_editor_property` (§1.4).
- That `get_child_possessables` / `set_parent` on a spawnable behave as expected on this build (§3.3).
- Whether `DirectorBlueprint` / `DirectorClass` are settable from Python (§4.4).
- That a function endpoint accepts an arbitrary `UFunction` signature (§4.4, alternative).
- The root cause of the non-persisting spawnable (§5).
- Every runtime claim — that the master-track transform does not move, that the cut shows the shot,
  that the payload reaches the receiver. All are source-level arguments. **No render was run.**

---

## 8. Retractions this note makes

1. **`author_cutscenes.py:1693-1695` — "FMovieSceneObjectBindingID has no python-reachable
   constructor from a Guid."** REFUTED. `UMovieSceneSequenceExtensions::GetBindingID`
   (`MovieSceneSequenceExtensions.h:456-457`) is a reflected, `BlueprintCallable` producer of exactly
   that struct, and its body is the same `FRelativeObjectBindingID(Guid)` the engine's own C++ uses.
   The struct genuinely has no `Guid` *constructor*; that is irrelevant, because the correct move is
   to obtain the ID, not build one.
2. **"The camera cut is unbound, and that is the remaining half of outcome 5."** INCOMPLETE. The cut
   is unbound, and so is the camera — the three assets contain no object bindings at all (§5). A
   correctly-typed `CameraBindingID` would point at nothing.
3. **"The transform track had to be moved to the sequence's MASTER track … whether the transform
   animates the spawned camera is UNVERIFIED without a render."** Not merely unverified — it is
   **false**. A master track has no `ObjectBindingID`, so
   `UMovieScene3DTransformSection::ImportEntityImpl` omits the `GenericObjectBinding` component and
   the transform resolves no target (§3.1). No render is needed to know this; the source says so.
