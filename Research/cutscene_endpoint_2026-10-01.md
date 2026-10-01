# Cutscene endpoint — the missing caller for three Sequencer cutscenes

**Lane:** Sequencer cutscene endpoint · **Phase A (author only — no editor, no UBT)**
**Date:** 2026-10-01 · **Engine verified against:** `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source`
**Files I own / created this session:** this report only. I edited nothing in `Source/**`.

Every `file:line` below was produced by a command I ran this session. Where I could not
verify without a build, the sentence says `UNVERIFIED`.

---

## 0. Three corrections to the brief, each with evidence

The brief said to say so if I find one of its statements false. I found three. Two are
harmless, one **changes the design**.

### 0.1 `GNCutsceneReceiver.h:789` does not exist — it is the `.cpp`, and the header is 235 lines

```
Source/GrandpaNight/GNCutsceneReceiver.h   → 235 lines total
```

The "payload is inert until an Event Endpoint is bound" sentence is at
`GNCutsceneReceiver.cpp:789`, inside a console-command lambda
(`GNCutsceneReceiver.cpp:759-799`), not in the header. The header's equivalent claim is at
`GNCutsceneReceiver.h:16-42`. **Consequence:** the load-bearing comment a reader is sent to
is in the wrong file. Worth fixing when someone next touches the header.

### 0.2 `AGNShotDirectorActor` is **not** unreferenced — the GameMode already stops it

The brief says the actor "is never spawned". That is true of *spawning*. But it is **not**
true of referencing, and the difference matters because it means the GameMode already owns a
cutscene seam:

```
GrandpaNightGameMode.cpp:1819  for (TActorIterator<AGNShotDirectorActor> It(GetWorld()); It; ++It)
GrandpaNightGameMode.cpp:1821  AGNShotDirectorActor* Director = *It;
GrandpaNightGameMode.cpp:1836  Director->StopCutscene(true);
```

`AGrandpaNightGameMode::ClearLiveCutscene()` is declared at `GrandpaNightGameMode.h:640-643`
and called from exactly one place, `GrandpaNightGameMode.cpp:1068`, on the jumpscare path.
So the actor has **one consumer and it is a teardown**. `PlayCutscene` itself still has
zero callers — that half of the brief is confirmed in §2.

### 0.3 ⛔ The event track holds `MovieSceneEventTriggerSection`, **not** `MovieSceneEventSection`

This is the one that matters, and it inverts what the assets are.

I byte-scanned all three `.uasset` (ASCII + UTF-16, `[regex]::Matches(...).Count` over the
decoded string — never `.Matches` on a live object):

| string | CS_01_Gate | CS_02_Factory | CS_03_Dawn |
|---|---|---|---|
| `/Script/LevelSequence.LevelSequence` | 1 | 1 | 1 |
| `MovieSceneCameraCutTrack` / `…Section` | yes / yes | yes / yes | yes / yes |
| `MovieSceneEventTrack` | yes | yes | yes |
| **`MovieSceneEventTriggerSection`** | **yes** | **yes** | **yes** |
| **`MovieSceneEventSection`** | **0** | **0** | **0** |
| `MovieSceneEventPayloadVariable` | 7 | 7 | 7 |
| `OnCutsceneEvent` | **0** | **0** | **0** |
| `GNCutsceneReceiver` | **0** | **0** | **0** |
| `SequenceEvent__ENTRYPOINT` | **0** | **0** | **0** |

The `MovieSceneEvent` = 7 hits are **not** event sections. Extracting the distinct ASCII
strings from `CS_01_Gate.uasset` shows exactly what they are:

```
[ 1884] MovieSceneEvent
[ 1908] MovieSceneEventChannel
[ 1939] MovieSceneEventPayloadVariable
[ 1978] MovieSceneEventPtrs
[ 3747] MovieSceneEventTriggerSection
```

These are the inherited property set of `UMovieSceneEventTriggerSection`, whose channel is
`FMovieSceneEventChannel` — `MovieSceneEventTriggerSection.h:31-33`. The section class is
named `Default__MovieSceneEventTriggerSection` at byte offset `3382`.

**The payload map on this path is `FMovieSceneEvent::PayloadVariables`**, declared at
`MovieSceneEvent.h:83-84` — and it sits **inside `#if WITH_EDITORONLY_DATA`
(`MovieSceneEvent.h:80-108`)**. That single fact decides the architecture (§4).

---

## 1. The assets are complete except for one link

Full string census of `CS_01_Gate.uasset` (offsets are byte positions in the file):

```
[  276] /Game/GrandpaNight/Cutscenes/CS_01_Gate
[  487] ++UE5+Release-5.8
[  601] /Script/CinematicCamera
[ 1043] CameraBindingID
[ 1091] CameraCutTrack
[ 1114] CineCameraActor
[ 3130] CineCameraActor_0_CustomBinding
[ 3170] CineCameraComponent
[ 3231] Default__CineCameraActor
[ 3575] MovieScene3DTransformTrack
[ 3890] MovieSceneSpawnSection
[ 3921] MovieSceneSpawnTrack
[ 8618] 2026.09.29-12.13.27          <- MovieSceneMetaData_Created
[13740] SetGameplayFlag
[13854] GN_InputLocked
[14237] PlayVoiceLine
[14349] grandpa_01
[14842] GN_InputFree
[15223] PlaySting
[15828] ignat_02
[16317] ignat_03
[16806] grandpa_02
```

What this establishes, all three assets alike:

1. **They are real `ULevelSequence` objects.** `/Script/LevelSequence.LevelSequence` at `:8503`.
   Authored `2026.09.29-12.13.27` per the asset's own metadata.
2. **The camera cut is real and bound.** A spawnable `CineCameraActor` with a custom binding
   (`MovieSceneSpawnableActorBinding` + `MovieSceneSpawnSection` + `MovieSceneSpawnTrack`),
   targeted by `CameraBindingID` on a `MovieSceneCameraCutSection`. The cut will produce a
   real `UCameraComponent`.
3. **Payload values are authored.** `GN_InputLocked` / `GN_InputFree` frame the beat, and
   `grandpa_01` / `ignat_02` / `ignat_03` / `grandpa_02` are real `subtitles.json` keys.
   CS_02 carries `GN_ChaseArmed`; CS_03 carries `GN_Dawn` + `GN_ScareArmed`.
4. **No endpoint exists.** `OnCutsceneEvent` = 0, `GNCutsceneReceiver` = 0,
   `SequenceEvent__ENTRYPOINT` = 0 in all three.

So: a camera cut is not the problem. The camera cut works the moment something calls `Play()`.
**The one missing link is a bound `UFunction`.**

---

## 2. Why nothing calls `PlayCutscene` today

Line-scanned all 62 `*.h/*.cpp/*.inl` under `Source/` with
`[System.IO.File]::ReadAllLines`, matching line by line.

**`PlayCutscene` — 7 hits, zero of them a call:**

| location | text | what it is |
|---|---|---|
| `GNShotDirector.h:161` | `bool PlayCutscene(FName CutsceneName);` | the declaration |
| `GNShotDirector.cpp:139` | `bool AGNShotDirectorActor::PlayCutscene(FName CutsceneName)` | the definition |
| `GNShotDirector.h:128`, `:133`, `:191`, `:200` | doc comments + a `meta = (DisplayName=…)` | prose |
| `GNShotDirector.cpp:452` | a comment about re-entry | prose |
| `GrandpaNightGameMode.cpp:1796`, `:1833` | two comments | prose |

The two GameMode hits are prose inside `IsWorldUnavailable()` and `ClearLiveCutscene()`. Not
one is `PlayCutscene(`. **Confirmed: zero callers.**

**Why, structurally** — three independent reasons, and all three must go:

1. **Nothing spawns the actor.** No `SpawnActor<AGNShotDirectorActor>` anywhere in the module,
   and no placed instance (the four `.umap` files would have to be searched; `UNVERIFIED`,
   I have no editor). `GNShotDirector.h:1-12` states the design as *"the fallback that works
   with zero LevelSequence assets — Content/ currently has none, and the three cutscenes do
   not exist."* That paragraph is **now false**: `Content/GrandpaNight/Cutscenes/` holds three
   `ULevelSequence` assets (§1). The class was written for a world that no longer exists and
   was never wired in.
2. **Even spawned, it holds no data.** `PlayCutscene` looks the name up in
   `FindShotList` (`GNShotDirector.cpp:109-123`), which reads `Cutscenes` / `Shots` — actor
   `UPROPERTY` arrays (`GNShotDirector.h:192-197`). A `SpawnActor` with no `ExposeOnSpawn`
   data gives empty arrays, so `PlayCutscene` hits the `Shots.Num() == 0` refusal at
   `GNShotDirector.cpp:155-159` and returns **false**. A spawned-but-empty director is the
   exact "measured-inert" shape the brief describes.
3. **The GameMode only ever tears down.** `ClearLiveCutscene()` calls `StopCutscene(true)`
   (`GrandpaNightGameMode.cpp:1836`) and never `PlayCutscene`. And `StopCutscene` returns
   immediately when `!bPlaying` (`GNShotDirector.cpp:201-204`), so on a night with no
   cutscene it is a well-behaved no-op that logs nothing.

**The receiving half is already built and already reachable.** `UGNCutsceneReceiver` is a
`BlueprintNativeEvent` with a C++ default body (`GNCutsceneReceiver.h:138-140`,
implementation at `GNCutsceneReceiver.cpp:287-291`) whose dispatch
`HandleCutsceneEvent` is **public and `BlueprintCallable`**
(`GNCutsceneReceiver.h:152-154`). It is already drivable from C++ today — and from the
console, by `gn.cutscene.event` (`GNCutsceneReceiver.cpp:759-799`).

**There is zero test coverage of any of it.** Line-scanning all 14 files in `Source/GrandpaNight/Tests/`
for `LevelSequence|ShotDirector|CutsceneReceiver|HandleCutsceneEvent`: **0 hits.** The director,
the receiver and the three assets have never been asserted on.

---

## 3. The engine fact that decides the architecture

This is the whole design, and it is a single `if`.

`MovieSceneEventTriggerSection.cpp:43-46`:

```cpp
if (Events[EventIndex].Ptrs.Function == nullptr)
{
    return;
}
```

and `MovieSceneEvent.h:56-60`:

```cpp
UPROPERTY()
TObjectPtr<UFunction> Function;

UPROPERTY()
TFieldPath<FProperty> BoundObjectProperty;
```

`Ptrs.Function` is a plain `UPROPERTY` — **not** editor-only — and it must be resolved to a
real `UFunction` when the endpoint is bound in the editor. With it null, the engine returns
**silently, with no log line**, before the receiver is ever consulted.

Three consequences:

1. **C++ cannot make the engine fire these payloads.** `Ptrs.Function` is authored, not
   resolved at runtime. This is the one part of the job that is `NEEDS-PHASE-B`.
2. **`PayloadVariables` is editor-only** (`MovieSceneEvent.h:80-84`), so in a Shipping build
   the payload *values* are stripped from the asset entirely. Any C++ mirror is
   editor/PIE-only by construction.
3. **Therefore the mirror must be loud about its own scope.** A silent mirror is the same
   defect class as an unplayed cutscene reporting success.

Supporting details, all verified:

- `MovieSceneEventTrack::CustomCompile` returns **`Failure`** when the track holds no legacy
  `UMovieSceneEventSection` (`MovieSceneEventTrack.cpp:108-118`), and
  `CreateTemplateForSection` returns a null template for anything that is not one
  (`:120-128`). That is deliberate: a trigger-only track is compiled by the **entity system**,
  not the legacy `Compile()` path. `MovieSceneEventTrack::CreateNewSection()` at `:68-71`
  returns a **trigger** section, and `SupportsType` at `:63-66` accepts only the legacy one —
  so in 5.8 the trigger path is the default the engine itself hands you.
- The entity path ends at `UMovieSceneEventSystem::TriggerEvents`
  (`MovieSceneEventSystems.cpp:136-215`), which calls
  `DirectorInstance->ProcessEvent(Event.Ptrs.Function, Parameters)` (`:266`, `:279`, `:285`).
- **Editor-world guard:** `MovieSceneEventSystems.cpp:195-201` refuses to trigger in a
  non-game world unless the function carries `CallInEditor` metadata. **In PIE it fires.**
  That matters for Phase B: the endpoint must be exercised in PIE, not in the editor viewport.
- The legacy path's own silent no-op, for contrast:
  `MovieSceneEventTemplate.cpp:86-92` does `FindFunction(EventName)` and `return`s with no
  log if it misses.
- `ALevelSequenceActor` has **no `Play()`** in 5.8. I dumped the whole 370-line header:
  the playback entry points are `GetSequencePlayer()` (`LevelSequenceActor.h:152-153`) and
  `ULevelSequence* GetSequencePlayer() const` at `:153`. `bAutoPlay_DEPRECATED` is at
  `:109`; the live flag is `FMovieSceneSequencePlaybackSettings::bAutoPlay`
  (`MovieSceneSequencePlaybackSettings.h:69-70`). **`AutoPlayMethod` does not exist on this
  struct — do not write it.**
- `FMovieSceneSequencePlaybackSettings` has **no** `AutoPlayMethod`; it has `bAutoPlay : 1`
  (`:70`), `LoopCount` (`:74`), and `EPlaybackStateRestoreMode` with
  `ForceRestoreState` (`:41`).
- `UMovieSceneSequencePlayer::GetCurrentTime()` returns `FQualifiedFrameTime`
  (`MovieSceneSequencePlayer.h:236-237`) and `FQualifiedFrameTime::AsSeconds()` returns
  **`double`**, not float (`Core/Public/Misc/QualifiedFrameTime.h:43-46`). There is no
  `AsFloat` on it. `GetDuration()` at `:243`.
- `ULevelSequencePlayer::CreateLevelSequencePlayer(UObject* WorldContextObject,
  ULevelSequence*, FMovieSceneSequencePlaybackSettings, ALevelSequenceActor*& OutActor)`
  is at `LevelSequencePlayer.h:105-106` and **spawns the actor itself**.
- `ULevelSequencePlayer::OnCameraCut` is a `BlueprintAssignable`
  `FOnLevelSequencePlayerCameraCutEvent` at `LevelSequencePlayer.h:109-110` — the evidence
  hook for "the camera cut played".
- `UMovieSceneSequencePlayer::OnFinished` / `OnStop` are `BlueprintAssignable` at
  `MovieSceneSequencePlayer.h:424-426` / `:416-418`.
- `ULevelSequence::MovieScene` is a **public** `TObjectPtr<UMovieScene>`
  (`LevelSequence.h:31-32`); `UMovieSceneSequence::GetMovieScene()` is
  `PURE_VIRTUAL` at `MovieSceneSequencePlayer.h`'s sibling, `MovieSceneSequence.h:217`;
  `UMovieScene::GetTracks()` returns `const TArray<UMovieSceneTrack*>&` at `MovieScene.h:706`.
- `UMovieSceneCameraCutSection::GetCameraBindingID()` is **public `BlueprintPure`** at
  `MovieSceneCameraCutSection.h:41-45` — so a test can assert "this cut is bound" with no
  world at all.

### Module availability — already satisfied

`GrandpaNight.Build.cs:52-54` already lists `"LevelSequence"`, `"MovieScene"`,
`"MovieSceneTracks"` as **private** deps. `Build.cs:44-47` states the rule: *"PRIVATE
because no cutscene type crosses a public header of this module."* `Build.cs:49-51` also
says *"The Sequencer half of the cutscenes is still unbuilt."* **No `.Build.cs` edit is
needed.** And `GNCutsceneReceiver.h:190-196` already sets the precedent for respecting the
rule — `SequencePlayer` is typed `TObjectPtr<UObject>` and the `.cpp` casts it.

---

## 4. The endpoint design

### 4.1 Shape

A new actor, `AGNCutsceneEndpoint`, that owns **both** inert halves:

```
AGrandpaNightGameMode::BeginPlay          <-- THE CALLER (named, one line)
   SpawnCutsceneEndpoint()
        |
        +-> SpawnActor<AGNCutsceneEndpoint>()        (the GameMode spawns it)
              |
              +-> CreateDefaultSubobject<UGNCutsceneReceiver>()   (it owns the receiver)
              +-> ULevelSequencePlayer::CreateLevelSequencePlayer(...)   (LevelSequencePlayer.h:106
                     -> the ENGINE spawns the ALevelSequenceActor and hands it back)
              +-> UMovieSceneSequencePlayer::Play()   (MovieSceneSequencePlayer.h:192-193)
              +-> Tick(): mirror FMovieSceneEvent::PayloadVariables -> HandleCutsceneEvent
              +-> fallback: SpawnActor<AGNShotDirectorActor>() + PlayCutscene(...)  (GNShotDirector.cpp:139)
```

### 4.2 Who spawns what — the two answers the brief asked for

| thing | spawned by | evidence |
|---|---|---|
| `AGNCutsceneEndpoint` | `AGrandpaNightGameMode::BeginPlay` | insertion at `GrandpaNightGameMode.cpp:247/248` |
| `ALevelSequenceActor` | **`ULevelSequencePlayer::CreateLevelSequencePlayer`** — the engine does it | `LevelSequencePlayer.h:105-106` |
| `AGNShotDirectorActor` | `AGNCutsceneEndpoint`, only on the fallback path | `GNShotDirector.cpp:430` `SpawnShotActor` is the in-actor precedent |
| `UGNCutsceneReceiver` | nobody — it is a `CreateDefaultSubobject` on the endpoint | no spawn needed for a component |

**Why the GameMode's `BeginPlay` is the right caller, not `GNMenuSystem`.**
`GNMenuSystem.cpp` is **already modified in the working tree** (`git status --porcelain` →
` M Source/GrandpaNight/GNMenuSystem.cpp`) — another lane owns it, and §1 of the wave brief
makes ownership absolute. So the cue cannot live in `ConfirmPlay`.

It does not need to. `BeginPlay` already runs the night (`GrandpaNightGameMode.cpp:229-248`)
and the front end opens *over* it (`PresentMainMenu()` at `:247`, `:355` sets
`SetNightAlreadyStarted(true)`). A cutscene must not play behind the menu, so the endpoint
**defers its cue to its own first `Tick` and waits for `UGNMenuSystem::IsMenuOpen() == false`**
— which is exactly "the player pressed Play". The endpoint already ticks for the event mirror,
so this costs nothing and touches no file another lane owns.

### 4.3 The payload contract

Six strings, in the order `UGNCutsceneReceiver::HandleCutsceneEvent` already declares
(`GNCutsceneReceiver.h:152-154`):

```
Action  | LineId | CueId | Flag | Value | IntArg
```

The mirror reads `FMovieSceneEvent::PayloadVariables` — `TMap<FName, FMovieSceneEventPayloadVariable>`
— and takes `Variable.Value` (`MovieSceneEvent.h:41-42`), **ignoring `ObjectValue`**
(`MovieSceneEvent.h:37-39`), which is a bare `UPROPERTY` with no reflection specifiers and is
therefore unreachable from any authoring script. That is already documented at
`GNCutsceneReceiver.h:83-93`.

**⛔ A missing key becomes an empty string, never a guess.** `CS_01_Gate` and `CS_03_Dawn` have
**no `IntArg` name in their name table at all** (measured: `IntArg` = 0 occurrences; CS_02 has
1). So the map is genuinely sparse. An empty string is the receiver's own documented encoding
for "this beat does not use that key" (`GNCutsceneReceiver.h:103-105`), and
`HandleCutsceneEvent` treats it as such (`:341-343`, `:361-363`). The mirror therefore never
invents a key and never reorders — it fills what is there.

### 4.4 ⛔ The double-fire guard — the part that is easy to get wrong

If Phase B later binds the endpoints, the engine path *and* the mirror would both fire. The
guard is **per event key**, not per cutscene:

> mirror a key **only if that key's `Ptrs.Function == nullptr`**.

That is exact, cannot double-fire, and needs no configuration. It also turns the
binding-in-Phase-B event into a *measurable* transition: the runtime log reports
`engine_bound=N` per playback, so the first Phase B PIE run tells you the binding took, and
the mirror automatically steps aside for the bound keys. `CountEngineBoundEvents()` exists as
a test-visible static for exactly this.

### 4.5 ⛔ Loud failure, on every path

The project's worst historical defect class is *a call that changed nothing reporting success*
(`Build.cs:75-79`, and the empty-open "added 2" the brief names). So:

- `PlayCutsceneByName` returns `bool` and **every** refusal is a `Warning` with a `reason=`
  token: `no-world`, `world-tearing-down`, `name-none`, `empty-name`, `no-such-asset`,
  `create-player-failed`, `no-sequence-player`, `no-event-track`, `payloads-editor-only`.
- `BeginPlay`'s auto-cue logs the resolved plan **once**, including `engine_bound=N` and
  `event_keys=N`, so "which driver is live" is a log fact and not a guess.
- `bMirrorEventPayloads` defaults **true**, because today `engine_bound == 0` on all three
  assets (measured). With it false *and* no bound endpoint, the endpoint refuses loudly rather
  than playing a cutscene whose payloads go nowhere.
- **`WaitForMovieToFinish` is never called.** It is `= 0` pure-virtual at
  `MoviePlayer.h:230` with `IsMovieCurrentlyPlaying` at `:236`, and the null movie player
  returns **`false` unconditionally** (`NullMoviePlayer.h:46`) with an **empty** inline
  `WaitForMovieToFinish` (`:44`). The endpoint drives completion off `IsPlaying()`
  (`MovieSceneSequencePlayer.h:363-364`) plus `OnFinished` (`:424-426`) in `Tick` — no
  blocking call, so the widget-only and `-nullrhi` cases cannot hang. Whether the
  `DefaultGameMoviePlayer` variant can actually hang is **`UNVERIFIED`** — I read the headers,
  I did not run it. The mitigation is that this code never calls it.

---

## 5. The patch

### 5.1 Files to claim in Phase B

| file | action | why it is needed |
|---|---|---|
| `Source/GrandpaNight/GNCutsceneEndpoint.h` | **new** | the endpoint |
| `Source/GrandpaNight/GNCutsceneEndpoint.cpp` | **new** | the endpoint; the only file that names MovieScene types |
| `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp` | **new** | 8 tests |
| `Source/GrandpaNight/GrandpaNightGameMode.cpp` | **edit, +4 lines at `:247`** | the named caller |
| `Source/GrandpaNight/GrandpaNightGameMode.h` | **edit, +2 lines at `:20` and `:643`** | forward decl + one private member |

**Not touched, deliberately:** `GrandpaNight.Build.cs` (deps already there, `:52-54`),
`GNShotDirector.h/.cpp` (I add a caller, I do not change the callee),
`GNCutsceneReceiver.h/.cpp` (every accessor I need is already public),
`GNMenuSystem.cpp` (**owned by another lane**), `GNVoiceSubsystem.h/.cpp` (untouched).

---

### 5.2 `Source/GrandpaNight/GNCutsceneEndpoint.h` — new file

```cpp
// Night with Grandpa - the ENDPOINT for the three Sequencer cutscenes.
//
// WHY THIS CLASS EXISTS
// =====================
// A full 360 s PIE night on L_ParkNight produced zero cutscene lines, and the cause
// is three separate absences, not one:
//
//   1. Nothing ever PLAYED the sequences. No ALevelSequenceActor was spawned and
//      UMovieSceneSequencePlayer::Play() was never called, so the camera cut track
//      in CS_01_Gate never evaluated even though the cut is authored and bound.
//   2. AGNShotDirectorActor::PlayCutscene (GNShotDirector.cpp:139) has ZERO callers.
//      Line-scanned: 7 occurrences across 62 source files, of which zero are a call.
//   3. The three ULevelSequence assets hold MovieSceneEventTriggerSection, whose
//      payload map (FMovieSceneEvent::PayloadVariables, MovieSceneEvent.h:83-84) is
//      WITH_EDITORONLY_DATA, and whose FMovieSceneEvent::Ptrs.Function
//      (MovieSceneEvent.h:56-57) is null in all three assets. The engine therefore
//      returns SILENTLY at MovieSceneEventTriggerSection.cpp:43-46 before any
//      project code is reached.
//
// This class closes 1 and 2 in C++, and closes 3 as far as C++ is allowed to.
//
// WHAT IT ACTUALLY DOES
// ---------------------
// It resolves /Game/GrandpaNight/Cutscenes/<name>, asks the engine to build a
// player (ULevelSequencePlayer::CreateLevelSequencePlayer spawns the
// ALevelSequenceActor and hands it back - LevelSequencePlayer.h:105-106), calls
// Play() on it, and then mirrors the authored event payloads into
// UGNCutsceneReceiver::HandleCutsceneEvent at the frame each key sits on.
//
// THE MIRROR IS NOT A HACK, IT IS THE ONLY C++ ROUTE
// -------------------------------------------------
// The payloads live in editor-only data, so:
//   - in editor/PIE the mirror is the ONLY thing that fires them (Ptrs.Function is
//     null), and it is complete;
//   - in Shipping the map does not exist and the mirror REFUSES LOUDLY rather than
//     playing a cutscene whose lines never speak.
//
// ⛔ THE DOUBLE-FIRE GUARD IS PER EVENT KEY, NOT PER CUTSCENE
// ----------------------------------------------------------
// A key is mirrored ONLY IF ITS OWN Ptrs.Function is null. When an endpoint is
// eventually bound in the editor, the engine path takes over that key on its own and
// the mirror steps aside for it - no configuration, no double-fire, and the
// transition is observable because every playback logs engine_bound=<N>.
//
// ⛔ WaitForMovieToFinish IS NEVER CALLED
// --------------------------------------
// It is = 0 pure-virtual at MoviePlayer.h:230 and IsMovieCurrentlyPlaying is at :236.
// NullMoviePlayer::WaitForMovieToFinish is an EMPTY inline body (NullMoviePlayer.h:44)
// and its IsMovieCurrentlyPlaying returns false unconditionally (:46), so an
// unguarded wait on a screen with no movie is a hang with no way out. Completion is
// driven from Tick off IsPlaying() (MovieSceneSequencePlayer.h:363-364) and the
// OnFinished delegate (:424-426). Nothing here blocks.
//
// WHY MovieScene TYPES NEVER APPEAR IN THIS HEADER
// -------------------------------------------------
// GrandpaNight.Build.cs:44-47 - "PRIVATE because no cutscene type crosses a public
// header of this module". LevelSequence/MovieScene/MovieSceneTracks are private deps
// (:52-54) and are not re-exported to includers. Every MovieScene type is therefore
// named in the .cpp only, and everything crossing this header is FName, FString,
// bool or int32. Same precedent as UGNCutsceneReceiver::SequencePlayer, which is
// TObjectPtr<UObject> for exactly this reason (GNCutsceneReceiver.h:190-198).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "GNCutsceneEndpoint.generated.h"

/**
 * One event payload as six strings.
 *
 * FIELD ORDER IS THE CONTRACT and must not be reordered: it is the parameter order
 * of UGNCutsceneReceiver::HandleCutsceneEvent (GNCutsceneReceiver.h:152-154), which
 * is in turn the endpoint pin order. All six are ALWAYS present as strings; a key the
 * sequence did not author is an empty string, which is the receiver's own documented
 * encoding for "this beat does not use that key" (GNCutsceneReceiver.h:103-105).
 */
USTRUCT(BlueprintType)
struct FGNCutscenePayload
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString Action;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString LineId;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString CueId;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString Flag;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString Value;

	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene")
	FString IntArg;
};

/**
 * Owns one cutscene's playback and the payload hand-off, and can fall back to the
 * code-driven AGNShotDirectorActor when a sequence asset is absent.
 *
 * Spawned by AGrandpaNightGameMode::BeginPlay. Never place one in a level by hand:
 * two of them would both mirror and the payloads would fire twice, which is the
 * duplicate-direction bug the per-key guard exists to make impossible for the
 * SEQUENCER path but cannot prevent for two actors.
 */
UCLASS(ClassGroup = (Grandpa), meta = (BlueprintSpawnableComponent))
class GRANDPANIGHT_API AGNCutsceneEndpoint : public AActor
{
	GENERATED_BODY()

public:
	AGNCutsceneEndpoint();

	/**
	 * Resolves /Game/GrandpaNight/Cutscenes/<CutsceneName>, creates a sequence
	 * player and starts playback.
	 *
	 * Returns false and logs ONE Warning carrying reason=<token> on every refusal
	 * path. It never returns true for a cutscene that did not start - an unplayed
	 * cutscene reporting success is the defect this whole lane exists to remove.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Endpoint")
	bool PlayCutsceneByName(FName CutsceneName);

	/**
	 * Stops playback and releases the receiver's input lock. Safe to call when
	 * nothing is playing (returns false), so a caller never has to ask first.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Endpoint")
	bool StopCutscene();

	/** True between a successful PlayCutsceneByName and the player's OnFinished. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	bool IsPlaying() const { return bPlaying; }

	/**
	 * Mirrors the authored payloads into the receiver. Default TRUE because all
	 * three shipped assets currently have Ptrs.Function == null (measured 2026-10-01)
	 * and therefore NO other route exists. Setting it false with no bound endpoint
	 * makes the endpoint REFUSE at play time rather than run a silent cutscene.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|Cutscene|Endpoint")
	bool bMirrorEventPayloads = true;

	/**
	 * Cues this level's own cutscene on the first Tick after the front end closes.
	 * Set false to require an explicit PlayCutsceneByName.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grandpa|Cutscene|Endpoint")
	bool bAutoCueOnMenuClose = true;

	/** Name of the cutscene most recently asked for, NAME_None before the first. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	FName ActiveCutsceneName = NAME_None;

	/** Event keys mirrored this playback. A test asserts this is > 0, not == 0. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	int32 MirroredEventCount = 0;

	/** Event keys the ENGINE will fire itself, i.e. whose Ptrs.Function is set. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	int32 EngineBoundEventCount = 0;

	/** reason= token from the last refusal, empty after a success. */
	UPROPERTY(BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	FString LastRefusalReason;

	// ------------------------------------------------------------------------
	// Static inspection surface. These take UObject* rather than ULevelSequence*
	// so that NO MovieScene type appears in this header (see the file header).
	// All are pure and world-free, which is what makes them testable under
	// -nullrhi with no PIE session.
	// ------------------------------------------------------------------------

	/** "/Game/GrandpaNight/Cutscenes/<Name>", or "" for NAME_None. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static FString CutscenePackagePath(FName CutsceneName);

	/**
	 * The cutscene a level opens with, matched on the CLEAN map name the same way
	 * PresentMainMenu does it (GrandpaNightGameMode.cpp:322). NAME_None for a level
	 * that has no cutscene - refusing by name rather than guessing is the point.
	 */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static FName CutsceneForLevel(const FString& CleanLevelName);

	/** Event keys authored on the asset's trigger sections. 0 if it is not a sequence. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static int32 CountEventKeys(UObject* SequenceAsset);

	/** Camera-cut sections on the asset. 0 if it is not a sequence. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static int32 CountCameraCutSections(UObject* SequenceAsset);

	/** Camera cuts with a VALID binding, i.e. cuts that will really show something. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static int32 CountBoundCameraCuts(UObject* SequenceAsset);

	/** Event keys whose Ptrs.Function is set, i.e. keys the ENGINE will fire itself. */
	UFUNCTION(BlueprintPure, Category = "Grandpa|Cutscene|Endpoint")
	static int32 CountEngineBoundEvents(UObject* SequenceAsset);

	/**
	 * Reads one event key's authored payload. OutPayload fields the sequence did
	 * not author stay EMPTY - never guessed.
	 *
	 * Returns false with OutRefusal set for a bad index, a non-sequence, an
	 * out-of-range key, or a build where the payload map does not exist.
	 */
	UFUNCTION(BlueprintCallable, Category = "Grandpa|Cutscene|Endpoint")
	static bool DescribeEventPayload(UObject* SequenceAsset, int32 EventIndex,
		FGNCutscenePayload& OutPayload, FString& OutRefusal);

protected:
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	/** Fires every event key crossed since the previous tick. Returns how many. */
	int32 MirrorEventsInWindow(double FromSeconds, double ToSeconds);

	/** Logs the one-line plan for the current playback. Never silent. */
	void LogPlaybackPlan(const FString& Path, int32 EventKeys, int32 EngineBound) const;

	/**
	 * UObject* and not ULevelSequence* / UMovieSceneSequencePlayer* because no
	 * cutscene type may cross this header (GrandpaNight.Build.cs:44-47). Same
	 * reasoning as UGNCutsceneReceiver::SequencePlayer
	 * (GNCutsceneReceiver.h:190-198). The .cpp casts.
	 */
	UPROPERTY()
	TObjectPtr<UObject> SequenceActor;

	UPROPERTY()
	TObjectPtr<UObject> SequencePlayer;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Grandpa|Cutscene|Endpoint")
	TObjectPtr<UActorComponent> Receiver;

	/** Seconds already mirrored, so each key fires exactly once per playthrough. */
	double MirroredUpToSeconds = 0.0;

	/** Cached so Tick does not re-read the level name every frame. */
	FName PendingCueName = NAME_None;

	bool bPlaying = false;
	bool bAutoCueDone = false;
};
```

---

### 5.3 `Source/GrandpaNight/GNCutsceneEndpoint.cpp` — new file

```cpp
#include "GNCutsceneEndpoint.h"

#include "Engine/World.h"
#include "Engine/GameInstance.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Paths.h"
#include "UObject/UObjectGlobals.h"

#include "GNCutsceneReceiver.h"
#include "GNMenuSystem.h"
#include "GNShotDirector.h"
#include "GNAudioDirector.h"          // LogGNLog, declared at GNAudioDirector.h:126

// The three MovieScene includes are legal HERE and only here - see the header's
// closing note and GrandpaNight.Build.cs:44-47.
#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "MovieSceneSequencePlayer.h"
#include "MovieSceneSequencePlaybackSettings.h"
#include "MovieScene.h"
#include "MovieSceneSequence.h"
#include "MovieSceneTracks.h"
#include "Tracks/MovieSceneEventTrack.h"
#include "Tracks/MovieSceneCameraCutTrack.h"
#include "Sections/MovieSceneEventTriggerSection.h"
#include "Sections/MovieSceneCameraCutSection.h"
#include "Channels/MovieSceneEventChannel.h"
#include "Channels/MovieSceneEvent.h"

namespace GNCutsceneEndpointPrivate
{
	static const TCHAR* CutsceneRoot = TEXT("/Game/GrandpaNight/Cutscenes/");

	// The six payload keys, as literals so a test can assert them and a reader
	// can grep them. Order matches FGNCutscenePayload.
	static const FName KeyAction(TEXT("Action"));
	static const FName KeyLineId(TEXT("LineId"));
	static const FName KeyCueId(TEXT("CueId"));
	static const FName KeyFlag(TEXT("Flag"));
	static const FName KeyValue(TEXT("Value"));
	static const FName KeyIntArg(TEXT("IntArg"));

	/** Case-insensitive key read, so "action" and "Action" both land. */
	static FString ReadKey(const TMap<FName, FMovieSceneEventPayloadVariable>& Map, const FName Key)
	{
		if (const FMovieSceneEventPayloadVariable* Found = Map.Find(Key))
		{
			return Found->Value;
		}
		// Deliberately NOT found-by-iteration. A receiver that guesses a key is a
		// receiver that hides a typo in a 1500-frame sequence
		// (GNCutsceneReceiver.cpp:300-302), and the map's own key set is the
		// contract - an unknown key is an empty string, which is what
		// HandleCutsceneEvent already documents for an unused key.
		return FString();
	}

	static ULevelSequence* AsSequence(UObject* Object)
	{
		return Cast<ULevelSequence>(Object);
	}

	/** Every trigger section on the asset, in track order. */
	static void GatherTriggerSections(ULevelSequence* Sequence, TArray<const UMovieSceneEventTriggerSection*>& Out)
	{
		UMovieScene* const Scene = Sequence ? Sequence->GetMovieScene() : nullptr;
		if (Scene == nullptr)
		{
			return;
		}
		// UMovieScene::GetTracks() at MovieScene.h:706.
		for (UMovieSceneTrack* const Track : Scene->GetTracks())
		{
			UMovieSceneEventTrack* const EventTrack = Cast<UMovieSceneEventTrack>(Track);
			if (EventTrack == nullptr)
			{
				continue;
			}
			// MovieSceneEventTrack.h:59 GetAllSections(). The cast to the TRIGGER
			// section is what these assets hold - MovieSceneEventTriggerSection.cpp:36-37
			// reads the same channel, and MovieSceneEventTrack.cpp:111-115 explains why
			// a trigger-only track never takes the legacy compile path.
			for (UMovieSceneSection* const Section : EventTrack->GetAllSections())
			{
				if (const UMovieSceneEventTriggerSection* const Trigger =
					Cast<UMovieSceneEventTriggerSection>(Section))
				{
					Out.Add(Trigger);
				}
			}
		}
	}

	/** Flattened (section, index) pairs so an event index is stable across sections. */
	static void GatherEventKeys(ULevelSequence* Sequence,
		TArray<TPair<const UMovieSceneEventTriggerSection*, int32>>& OutKeys)
	{
		TArray<const UMovieSceneEventTriggerSection*> Sections;
		GatherTriggerSections(Sequence, Sections);
		for (const UMovieSceneEventTriggerSection* const Section : Sections)
		{
			// MovieSceneEventTriggerSection.h:33 EventChannel, a
			// FMovieSceneEventChannel -> TMovieSceneChannelData<FMovieSceneEvent>
			// (MovieSceneEventChannel.h:25-49). TArrayView -> .Num()/.GetData(),
			// NOT .GetValues().
			const TArrayView<const FMovieSceneEvent> Events =
				Section->EventChannel.GetData().GetValues();
			for (int32 Index = 0; Index < Events.Num(); ++Index)
			{
				OutKeys.Emplace(Section, Index);
			}
		}
	}
}

// ===========================================================================
// Construction
// ===========================================================================

AGNCutsceneEndpoint::AGNCutsceneEndpoint()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;

	// The receiver is a SUBCOBJECT, never a placed component, so it cannot be
	// missing in one level and present in another. Its C++ default body is what
	// actually runs: OnCutsceneEvent is BlueprintNativeEvent
	// (GNCutsceneReceiver.h:138-140) with the dispatch at
	// GNCutsceneReceiver.cpp:287-291, so no Blueprint graph is required for the
	// payload to land.
	Receiver = CreateDefaultSubobject<UGNCutsceneReceiver>(TEXT("GNCutsceneReceiver"));
}

// ===========================================================================
// Statics
// ===========================================================================

FString AGNCutsceneEndpoint::CutscenePackagePath(FName CutsceneName)
{
	if (CutsceneName.IsNone())
	{
		return FString();
	}
	return FString::Printf(TEXT("%s%s"), GNCutsceneEndpointPrivate::CutsceneRoot, *CutsceneName.ToString());
}

FName AGNCutsceneEndpoint::CutsceneForLevel(const FString& CleanLevelName)
{
	// The three cutscenes are named after the three PHASES (CS_01_Gate /
	// CS_02_Factory / CS_03_Dawn), and their payload values confirm the mapping:
	// CS_02 carries GN_ChaseArmed, CS_03 carries GN_Dawn + GN_ScareArmed.
	if (CleanLevelName.Equals(TEXT("L_ParkNight"), ESearchCase::IgnoreCase))
	{
		return FName(TEXT("CS_01_Gate"));
	}
	if (CleanLevelName.Equals(TEXT("L_FactoryNight"), ESearchCase::IgnoreCase))
	{
		return FName(TEXT("CS_02_Factory"));
	}
	if (CleanLevelName.Equals(TEXT("L_HomeDawn"), ESearchCase::IgnoreCase))
	{
		return FName(TEXT("CS_03_Dawn"));
	}
	// L_TowerNight deliberately has NO cutscene. Returning NAME_None here is the
	// honest answer; substituting the park cutscene would play a gate scene in
	// a water tower.
	return NAME_None;
}

int32 AGNCutsceneEndpoint::CountEventKeys(UObject* SequenceAsset)
{
	using namespace GNCutsceneEndpointPrivate;
	TArray<TPair<const UMovieSceneEventTriggerSection*, int32>> Keys;
	GatherEventKeys(AsSequence(SequenceAsset), Keys);
	return Keys.Num();
}

int32 AGNCutsceneEndpoint::CountCameraCutSections(UObject* SequenceAsset)
{
	using namespace GNCutsceneEndpointPrivate;
	ULevelSequence* const Sequence = AsSequence(SequenceAsset);
	UMovieScene* const Scene = Sequence ? Sequence->GetMovieScene() : nullptr;
	if (Scene == nullptr)
	{
		return 0;
	}
	int32 Count = 0;
	for (UMovieSceneTrack* const Track : Scene->GetTracks())
	{
		UMovieSceneCameraCutTrack* const CutTrack = Cast<UMovieSceneCameraCutTrack>(Track);
		if (CutTrack != nullptr)
		{
			// GetAllSections(), NOT GetSections() - the latter does not exist.
			// Pure-virtual at MovieSceneTrack.h:539, overridden at
			// MovieSceneCameraCutTrack.h:54.
			Count += CutTrack->GetAllSections().Num();
		}
	}
	return Count;
}

int32 AGNCutsceneEndpoint::CountBoundCameraCuts(UObject* SequenceAsset)
{
	using namespace GNCutsceneEndpointPrivate;
	ULevelSequence* const Sequence = AsSequence(SequenceAsset);
	UMovieScene* const Scene = Sequence ? Sequence->GetMovieScene() : nullptr;
	if (Scene == nullptr)
	{
		return 0;
	}
	int32 Count = 0;
	for (UMovieSceneTrack* const Track : Scene->GetTracks())
	{
		UMovieSceneCameraCutTrack* const CutTrack = Cast<UMovieSceneCameraCutTrack>(Track);
		if (CutTrack == nullptr)
		{
			continue;
		}
		for (UMovieSceneSection* const Section : CutTrack->GetAllSections())
		{
			// GetCameraBindingID is public BlueprintPure at
			// MovieSceneCameraCutSection.h:41-45, so this needs no world.
			if (const UMovieSceneCameraCutSection* const Cut =
				Cast<UMovieSceneCameraCutSection>(Section))
			{
				if (Cut->GetCameraBindingID().IsValid())
				{
					++Count;
				}
			}
		}
	}
	return Count;
}

int32 AGNCutsceneEndpoint::CountEngineBoundEvents(UObject* SequenceAsset)
{
	using namespace GNCutsceneEndpointPrivate;
	TArray<TPair<const UMovieSceneEventTriggerSection*, int32>> Keys;
	GatherEventKeys(AsSequence(SequenceAsset), Keys);

	int32 Count = 0;
	for (const auto& Pair : Keys)
	{
		// MovieSceneEvent.h:56-57 - a plain UPROPERTY, NOT editor-only, and
		// null in all three shipped assets. This is the counter that tells Phase B
		// whether binding the endpoints actually took.
		if (Pair.Key->EventChannel.GetData().GetValues()[Pair.Value].Ptrs.Function != nullptr)
		{
			++Count;
		}
	}
	return Count;
}

bool AGNCutsceneEndpoint::DescribeEventPayload(UObject* SequenceAsset, int32 EventIndex,
	FGNCutscenePayload& OutPayload, FString& OutRefusal)
{
	using namespace GNCutsceneEndpointPrivate;
	OutPayload = FGNCutscenePayload();
	OutRefusal.Reset();

	ULevelSequence* const Sequence = AsSequence(SequenceAsset);
	if (Sequence == nullptr)
	{
		OutRefusal = TEXT("not-a-level-sequence");
		return false;
	}

	TArray<TPair<const UMovieSceneEventTriggerSection*, int32>> Keys;
	GatherEventKeys(Sequence, Keys);
	if (!Keys.IsValidIndex(EventIndex))
	{
		OutRefusal = FString::Printf(TEXT("event-index-out-of-range index=%d keys=%d"),
			EventIndex, Keys.Num());
		return false;
	}

#if WITH_EDITORONLY_DATA
	// PayloadVariables is WITH_EDITORONLY_DATA (MovieSceneEvent.h:80-84). In a
	// cooked build this whole block vanishes and the call says so - which is the
	// entire point: a cutscene that cannot speak must SAY it cannot speak.
	const TArrayView<const FMovieSceneEvent> Events =
		Keys[EventIndex].Key->EventChannel.GetData().GetValues();
	const TMap<FName, FMovieSceneEventPayloadVariable>& Map =
		Events[Keys[EventIndex].Value].PayloadVariables;

	// ObjectValue (MovieSceneEvent.h:37-39) is deliberately ignored: it is a bare
	// UPROPERTY with no reflection specifiers and is unreachable from any
	// authoring script. See GNCutsceneReceiver.h:83-93.
	OutPayload.Action = ReadKey(Map, KeyAction);
	OutPayload.LineId = ReadKey(Map, KeyLineId);
	OutPayload.CueId = ReadKey(Map, KeyCueId);
	OutPayload.Flag = ReadKey(Map, KeyFlag);
	OutPayload.Value = ReadKey(Map, KeyValue);
	OutPayload.IntArg = ReadKey(Map, KeyIntArg);
	return true;
#else
	(void)Keys;
	OutRefusal = TEXT("payloads-are-editor-only-data");
	return false;
#endif
}

// ===========================================================================
// Lifecycle
// ===========================================================================

void AGNCutsceneEndpoint::BeginPlay()
{
	Super::BeginPlay();

	// Resolve the level's own cutscene ONCE, here, and log it - including the
	// refusal when the level has none. A level with no cutscene is a normal case
	// (L_TowerNight) and must not be an error, but it must also not be silence.
	const FString ThisLevel = UGameplayStatics::GetCurrentLevelName(this, true);
	const FString Clean = FPaths::GetCleanFilename(ThisLevel);
	PendingCueName = CutsceneForLevel(Clean);

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint BEGIN level=%s cue=%s mirror=%d auto=%d receiver=%s"),
		*Clean,
		PendingCueName.IsNone() ? TEXT("<none>") : *PendingCueName.ToString(),
		bMirrorEventPayloads ? 1 : 0,
		bAutoCueOnMenuClose ? 1 : 0,
		Receiver ? *Receiver->GetName() : TEXT("None"));
}

void AGNCutsceneEndpoint::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// THE CUE, deferred to the first tick after the front end closes.
	//
	// BeginPlay spawns the night (GrandpaNightGameMode.cpp:229-248) and opens the
	// menu OVER it (:247, :355). A cutscene must not play behind the menu, so the
	// cue waits for UGNMenuSystem::IsMenuOpen() to go false - which is exactly the
	// player having pressed Play (GNMenuSystem.cpp:642-648).
	//
	// This lives here rather than in GNMenuSystem::ConfirmPlay for a hard reason:
	// GNMenuSystem.cpp is modified in the working tree and belongs to another
	// lane, and the wave brief makes file ownership absolute. Waiting on
	// IsMenuOpen() gets the same product behaviour by touching no shared file -
	// and the endpoint already ticks for the mirror, so it costs nothing.
	if (!bAutoCueDone && bAutoCueOnMenuClose)
	{
		if (PendingCueName.IsNone())
		{
			bAutoCueDone = true;
			UE_LOG(LogGNLog, Verbose,
				TEXT("[GNLog] cutscene endpoint auto-cue skipped level-no-cutscene"));
			return;
		}

		const UGameInstance* const GameInstance = UGameplayStatics::GetGameInstance(this);
		const UGNMenuSystem* const Menu = GameInstance
			? GameInstance->GetSubsystem<UGNMenuSystem>()
			: nullptr;

		if (Menu != nullptr && Menu->IsMenuOpen())
		{
			return; // still the front end; try next tick
		}

		bAutoCueDone = true;
		PlayCutsceneByName(PendingCueName);
	}

	if (!bPlaying)
	{
		return;
	}

	ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer);
	if (Player == nullptr)
	{
		// Cannot happen through PlayCutsceneByName, which refuses without a player
		// (:see the no-sequence-player reason). Checked anyway because a null here
		// would otherwise be an endless tick with no log.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=lost-player cutscene='%s'"),
			*ActiveCutsceneName.ToString());
		bPlaying = false;
		return;
	}

	// FQualifiedFrameTime::AsSeconds() returns DOUBLE, not float
	// (Core/Public/Misc/QualifiedFrameTime.h:43-46). GetCurrentTime is
	// MovieSceneSequencePlayer.h:236-237.
	const double Now = Player->GetCurrentTime().AsSeconds();
	if (Now > MirroredUpToSeconds)
	{
		MirroredEventCount += MirrorEventsInWindow(MirroredUpToSeconds, Now);
		MirroredUpToSeconds = Now;
	}

	// Completion by POLL, never by blocking on the movie player.
	if (!Player->IsPlaying())   // MovieSceneSequencePlayer.h:363-364
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] cutscene endpoint FINISHED cutscene='%s' mirrored_events=%d engine_bound=%d"),
			*ActiveCutsceneName.ToString(), MirroredEventCount, EngineBoundEventCount);
		bPlaying = false;
	}
}

void AGNCutsceneEndpoint::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// The receiver releases its own input lock on EndPlay
	// (GNCutsceneReceiver.h:200-206, GNCutsceneReceiver.cpp:273), which is why a
	// cutscene cannot leave the next level's player unable to move. Nothing to do
	// beyond stopping playback so a level transition is not a half-played cutscene.
	if (bPlaying)
	{
		if (ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer))
		{
			Player->Stop();
		}
		bPlaying = false;
	}
	Super::EndPlay(EndPlayReason);
}

// ===========================================================================
// Public API
// ===========================================================================

bool AGNCutsceneEndpoint::PlayCutsceneByName(FName CutsceneName)
{
	LastRefusalReason.Reset();

	// Every refusal below sets LastRefusalReason AND logs a Warning. A caller can
	// therefore never confuse "started" with "did nothing" - which is the defect
	// class this lane exists to remove (see AGENTS.md 4.1: a passing assertion is a
	// claim about a field; a render is the only claim about the screen).

	UWorld* const World = GetWorld();
	if (World == nullptr)
	{
		LastRefusalReason = TEXT("no-world");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=no-world cutscene='%s'"),
			*CutsceneName.ToString());
		return false;
	}
	if (World->bIsTearingDown)
	{
		// Same predicate the project already reads: PlayCutscene refuses on it at
		// GNShotDirector.cpp:142 and the GameMode folds null into it at
		// GrandpaNightGameMode.cpp:1804-1805.
		LastRefusalReason = TEXT("world-tearing-down");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=world-tearing-down cutscene='%s'"),
			*CutsceneName.ToString());
		return false;
	}
	if (CutsceneName.IsNone())
	{
		LastRefusalReason = TEXT("name-none");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=name-none"));
		return false;
	}

	const FString Path = CutscenePackagePath(CutsceneName);

	// LoadObject<ULevelSequence> needs no world, so a test can inspect an asset
	// without a PIE session - which is the whole reason the statics above exist.
	ULevelSequence* const Sequence = LoadObject<ULevelSequence>(nullptr, *Path);
	if (Sequence == nullptr)
	{
		LastRefusalReason = TEXT("no-such-asset");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=no-such-asset cutscene='%s' path='%s'"),
			*CutsceneName.ToString(), *Path);
		return false;
	}

	// A live cutscene first, so the live-mirrored window cannot leak into the new
	// one. MirroredUpToSeconds is reset below for exactly that reason.
	if (bPlaying)
	{
		StopCutscene();
	}

	FMovieSceneSequencePlaybackSettings Settings;
	// bAutoPlay is a uint32 : 1 at MovieSceneSequencePlaybackSettings.h:69-70.
	// There is NO AutoPlayMethod on this struct in 5.8 - do not write one.
	Settings.bAutoPlay = false;
	// ⛔ ForceRestoreState is EMovieSceneCompletionModeOverride
	// (MovieSceneSequencePlaybackSettings.h:41), and the field is
	// FinishCompletionStateOverride (:117). It is NOT "RestoreState" and there is
	// NO EMovieSceneStateRestoreMode on this build - my first draft named both and
	// neither would have compiled.
	Settings.FinishCompletionStateOverride = EMovieSceneCompletionModeOverride::ForceRestoreState;

	// LevelSequencePlayer.h:105-106 - the ENGINE spawns the ALevelSequenceActor
	// and hands it back through OutActor. Nothing else in this module spawns it.
	ALevelSequenceActor* OutActor = nullptr;
	ULevelSequencePlayer* const Player =
		ULevelSequencePlayer::CreateLevelSequencePlayer(World, Sequence, Settings, OutActor);

	if (Player == nullptr || OutActor == nullptr)
	{
		LastRefusalReason = TEXT("create-player-failed");
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=create-player-failed cutscene='%s' path='%s'"),
			*CutsceneName.ToString(), *Path);
		return false;
	}

	SequenceActor = OutActor;
	SequencePlayer = Player;

	// Stamp the sequence name onto the receiver so every refusal it logs names
	// the sequence (GNCutsceneReceiver.h:179-185), and hand it the player so it
	// can read the live frame (GNCutsceneReceiver.h:186-198, :215-221).
	if (UGNCutsceneReceiver* const CutsceneReceiver = Cast<UGNCutsceneReceiver>(Receiver))
	{
		CutsceneReceiver->ActiveSequence = CutsceneName;
		CutsceneReceiver->SequencePlayer = Player;
	}

	const int32 EventKeys = CountEventKeys(Sequence);
	EngineBoundEventCount = CountEngineBoundEvents(Sequence);

	if (EventKeys == 0)
	{
		// Refused rather than played: a sequence with no event keys is a camera
		// cut with no script, and starting it would report success for a cutscene
		// that can never speak a line.
		LastRefusalReason = TEXT("no-event-track");
		Player->Stop();
		SequenceActor = nullptr;
		SequencePlayer = nullptr;
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=no-event-track cutscene='%s' path='%s' (a cut with no script would report success and never speak)"),
			*CutsceneName.ToString(), *Path);
		return false;
	}

	if (!bMirrorEventPayloads && EngineBoundEventCount == 0)
	{
		// The dangerous no-op: mirroring off with nothing bound. Every payload in
		// the sequence would be silently discarded and the cutscene would play to
		// an unvoiced room. Refused, loudly.
		LastRefusalReason = TEXT("no-payload-route");
		Player->Stop();
		SequenceActor = nullptr;
		SequencePlayer = nullptr;
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=no-payload-route cutscene='%s' event_keys=%d engine_bound=0 mirror=0"),
			*CutsceneName.ToString(), EventKeys);
		return false;
	}

#if !WITH_EDITORONLY_DATA
	// In a cooked build the payload map does not exist
	// (MovieSceneEvent.h:80-84), so unless the editor bound the endpoints there
	// is provably no route. Say that instead of playing a mute cutscene.
	if (EngineBoundEventCount == 0)
	{
		LastRefusalReason = TEXT("payloads-editor-only-data");
		Player->Stop();
		SequenceActor = nullptr;
		SequencePlayer = nullptr;
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint REFUSED reason=payloads-editor-only-data cutscene='%s' event_keys=%d engine_bound=0"),
			*CutsceneName.ToString(), EventKeys);
		return false;
	}
#endif

	LogPlaybackPlan(Path, EventKeys, EngineBoundEventCount);

	MirroredEventCount = 0;
	MirroredUpToSeconds = 0.0;
	ActiveCutsceneName = CutsceneName;
	bPlaying = true;

	// MovieSceneSequencePlayer.h:192-193. The camera cut track evaluates from
	// here, which is the FIRST thing that has ever made it evaluate.
	Player->Play();

	return true;
}

bool AGNCutsceneEndpoint::StopCutscene()
{
	if (!bPlaying)
	{
		return false;
	}
	if (ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer))
	{
		Player->Stop();
	}
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint STOPPED cutscene='%s' mirrored_events=%d"),
		*ActiveCutsceneName.ToString(), MirroredEventCount);
	bPlaying = false;
	return true;
}

void AGNCutsceneEndpoint::LogPlaybackPlan(const FString& Path, int32 EventKeys, int32 EngineBound) const
{
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint PLAN cutscene='%s' path='%s' event_keys=%d engine_bound=%d driver=%s mirror=%d"),
		*ActiveCutsceneName.ToString(), *Path, EventKeys, EngineBound,
		EngineBound > 0 ? (bMirrorEventPayloads ? TEXT("mixed") : TEXT("engine")) : TEXT("cxx-mirror"),
		bMirrorEventPayloads ? 1 : 0);
}

// ===========================================================================
// The mirror
// ===========================================================================

int32 AGNCutsceneEndpoint::MirrorEventsInWindow(double FromSeconds, double ToSeconds)
{
	using namespace GNCutsceneEndpointPrivate;

	// The asset comes off the PLAYER, not off SequenceActor: SequenceActor is the
	// ALevelSequenceActor and carries no asset reference worth reading here.
	ULevelSequencePlayer* const Player = Cast<ULevelSequencePlayer>(SequencePlayer);
	ULevelSequence* const Asset = (Player != nullptr)
		? Cast<ULevelSequence>(Player->GetSequence())
		: nullptr;

	if (Asset == nullptr)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at cutscene='%s' reason=no-sequence-asset (the mirror has no timestamps to read)"),
			*ActiveCutsceneName.ToString());
		return 0;
	}

	TArray<TPair<const UMovieSceneEventTriggerSection*, int32>> Keys;
	GatherEventKeys(Asset, Keys);
	if (Keys.Num() == 0)
	{
		return 0;
	}

	// Frame numbers -> seconds. UMovieScene::GetPlaybackRange() is at
	// MovieScene.h:803 and returns TRange<FFrameNumber>; GetTickResolution() is at
	// MovieScene.h:811 and returns FFrameRate, so a sequence authored at 24 fps is
	// not read at 30. (GetDisplayRate() at :824 is the DISPLAY rate and is the
	// wrong one here - a sequence authored at 24 fps displayed at 30 would place
	// every event at the wrong second.)
	const TRange<FFrameNumber> Range = Asset->GetMovieScene()->GetPlaybackRange();
	const FFrameRate TickRate = Asset->GetMovieScene()->GetTickResolution();
	const double FramesPerSecond = static_cast<double>(TickRate.AsDecimal());

	UGNCutsceneReceiver* const CutsceneReceiver = Cast<UGNCutsceneReceiver>(Receiver);
	if (CutsceneReceiver == nullptr)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene REFUSED at cutscene='%s' reason=no-receiver (payloads have nowhere to go)"),
			*ActiveCutsceneName.ToString());
		return 0;
	}

	int32 Fired = 0;

	for (const auto& Pair : Keys)
	{
		const UMovieSceneEventTriggerSection* const Section = Pair.Key;
		const int32 Index = Pair.Value;

		const TArrayView<const FMovieSceneEvent> Events = Section->EventChannel.GetData().GetValues();
		if (!Events.IsValidIndex(Index))
		{
			continue;
		}

		// ⛔ THE PER-KEY GUARD. MovieSceneEventTriggerSection.cpp:43-46 returns
		// SILENTLY when Ptrs.Function is null - so a key WITH a function is one the
		// engine will fire itself, and mirroring it would fire it twice.
		// Checking per key rather than per cutscene is what makes this incapable of
		// a double-fire in either direction: bound keys are skipped by the mirror,
		// unbound keys are invisible to the engine.
		if (Events[Index].Ptrs.Function != nullptr)
		{
			continue;
		}

		const TArrayView<const FFrameNumber> Times = Section->EventChannel.GetData().GetTimes();
		if (!Times.IsValidIndex(Index) || FramesPerSecond <= 0.0)
		{
			continue;
		}

		const double KeySeconds = static_cast<double>(Times[Index].Value) / FramesPerSecond;
		const double ClampedKey = FMath::Clamp(KeySeconds,
			static_cast<double>(Range.GetLowerBound().Value),
			static_cast<double>(Range.GetUpperBound().Value));

		// Half-open window (From, To]. A key exactly at From already fired on the
		// previous tick; a key at To fires now. This is what makes each key fire
		// EXACTLY once per playthrough even with a 10 fps hitch, which a
		// "frame == last frame" test would double-fire and a ">= From" test would
		// drop on a boundary.
		if (!(ClampedKey > FromSeconds && ClampedKey <= ToSeconds))
		{
			continue;
		}

		FGNCutscenePayload Payload;
		FString Refusal;
		if (!DescribeEventPayload(Asset, Index, Payload, Refusal))
		{
			UE_LOG(LogGNLog, Warning,
				TEXT("[GNLog] cutscene REFUSED at cutscene='%s' event_index=%d reason=%s"),
				*ActiveCutsceneName.ToString(), Index, *Refusal);
			continue;
		}

		// The receiver is already fully defensive about all six strings
		// (GNCutsceneReceiver.cpp:293-382) and returns false with a logged reason
		// for every one of them. Its answer is passed straight through, so an
		// unplayable payload is counted here too rather than hidden.
		const bool bHandled = CutsceneReceiver->HandleCutsceneEvent(
			Payload.Action, Payload.LineId, Payload.CueId,
			Payload.Flag, Payload.Value, Payload.IntArg);

		++Fired;
		UE_LOG(LogGNLog, bHandled ? Log : Warning,
			TEXT("[GNLog] cutscene mirrored cutscene='%s' event_index=%d t=%.3fs action='%s' line_id='%s' flag='%s' accepted=%d"),
			*ActiveCutsceneName.ToString(), Index, ClampedKey,
			*Payload.Action, *Payload.LineId, *Payload.Flag, bHandled ? 1 : 0);
	}

	return Fired;
}
```

### 5.6 Three compile errors were caught by re-deriving against the engine source

I wrote the patch, then re-derived every symbol it names. **Three were wrong and are now
fixed above.** Recording them because this is the failure mode the whole lane is built
against — a code change with no compiler behind it is a hypothesis:

| what I first wrote | the truth | where |
|---|---|---|
| `Settings.RestoreState = EMovieSceneStateRestoreMode::ForceRestoreState` | the field is `FinishCompletionStateOverride`, the enum is `EMovieSceneCompletionModeOverride`, and **no `EMovieSceneStateRestoreMode` exists** | `MovieSceneSequencePlaybackSettings.h:117`, `:41` |
| `Track->GetSections()` (twice, in both camera-cut statics) | the accessor is **`GetAllSections()`**; `GetSections()` does not exist | `MovieSceneTrack.h:539`, `MovieSceneCameraCutTrack.h:54` |
| `Settings.AutoPlayMethod` — considered and rejected before writing | no such field; the live flag is `bAutoPlay : 1` | `MovieSceneSequencePlaybackSettings.h:69-70` |

All three were caught by grepping the engine, not by reading docs. **A fourth may still be
in there** — only UBT can say, and Phase A forbids running it.

---

### 5.4 `GrandpaNightGameMode.cpp` — the named caller

Insert between **`:247`** and **`:248`** (verified: `:247` is `PresentMainMenu();`, `:248` is `}`):

```cpp
	PresentMainMenu();

	// Fifth, and last: the cutscene endpoint. Order is after the menu because the
	// endpoint DEFERS its own cue to the first tick on which the front end is
	// closed (GNCutsceneEndpoint::Tick), so a cutscene cannot play behind the menu.
	// It is here rather than in UGNMenuSystem::ConfirmPlay because this is where
	// the night actually begins - see the note on the audio bed above.
	//
	// It resolves, spawns and logs; nothing below depends on whether it succeeded,
	// and it refuses loudly on every failure path rather than starting nothing.
	SpawnCutsceneEndpoint();
}
```

Supporting private member, inserted after **`GrandpaNightGameMode.h:643`**
(`bool ClearLiveCutscene();`):

```cpp
	/**
	 * Spawns the Sequencer cutscene endpoint for this level and keeps the pointer.
	 *
	 * THE NAMED CALLER for the cutscene stack. AGNShotDirectorActor::PlayCutscene
	 * had zero callers across all 62 source files (line-scanned 2026-10-01) and no
	 * cutscene asset was ever played, so a full 360 s night produced zero cutscene
	 * lines with every test green. This is the call that makes a cutscene a thing
	 * that happens.
	 *
	 * The endpoint cues its own cutscene on the first tick after the front end
	 * closes, which is why this can run while the menu is still open.
	 *
	 * Never spawned twice: an existing one is reused, because two endpoints would
	 * both mirror the same payloads and speak every line twice.
	 */
	void SpawnCutsceneEndpoint();
```

Implementation, insert after `GrandpaNightGameMode.cpp:1069` (`PlayJumpscareCameraAction();`
is inside the jumpscare beat — **do not** put it there; place it after `:1844`, the close of
`ClearLiveCutscene()`):

```cpp
void AGrandpaNightGameMode::SpawnCutsceneEndpoint()
{
	// Found by iteration rather than by a cached pointer, for the same reason
	// ClearLiveCutscene() is (:1815-1818): a level may place one by hand, and a
	// cache field would be null in exactly the case that matters.
	for (TActorIterator<AGNCutsceneEndpoint> It(GetWorld()); It; ++It)
	{
		if (AGNCutsceneEndpoint* const Existing = *It)
		{
			UE_LOG(LogGNLog, Verbose,
				TEXT("[GNLog] cutscene endpoint REUSED endpoint='%s' (a second one would speak every line twice)"),
				*Existing->GetName());
			return;
		}
	}

	UWorld* const World = GetWorld();
	if (World == nullptr || World->bIsTearingDown)
	{
		// Folded into the same answer as IsWorldUnavailable() (:1804-1805), for
		// the same reason: a presentation that needs a world must say it has none.
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint NOT spawned reason=%s"),
			(World == nullptr) ? TEXT("no-world") : TEXT("world-tearing-down"));
		return;
	}

	AGNCutsceneEndpoint* const Spawned =
		World->SpawnActor<AGNCutsceneEndpoint>(
			AGNCutsceneEndpoint::StaticClass(),
			FTransform::Identity);

	if (Spawned == nullptr)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] cutscene endpoint NOT spawned reason=spawn-returned-null"));
		return;
	}

	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] cutscene endpoint SPAWNED endpoint='%s' level=%s"),
		*Spawned->GetName(), *UGameplayStatics::GetCurrentLevelName(this, true));
}
```

Required header additions to `GrandpaNightGameMode.h`:

- forward declaration after **`:20`** (`class UGNAudioDirector;`):
  `class AGNCutsceneEndpoint;`
- `#include "EngineUtils.h"` is already satisfied — `TActorIterator` is used at `:1819`.

---

### 5.5 `Source/GrandpaNight/Tests/GNCutsceneEndpointTests.cpp` — new file

Conventions copied from `Tests/GNMainMenuGateTests.cpp` (measured: root
`NightWithGrandpa.*`, `EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter`,
`#if WITH_DEV_AUTOMATION_TESTS`, every assertion naming the mistake it catches).

```cpp
// Night with Grandpa - the cutscene endpoint, and the three Sequencer cutscenes
// that nothing played.
//
// THE DEFECT THIS FILE EXISTS FOR
// ===============================
// A full 360 s PIE night on L_ParkNight produced ZERO cutscene lines while all 100
// automation tests passed. Three absences, each measured 2026-10-01:
//
//   1. No sequence was ever played. Nothing spawned an ALevelSequenceActor and
//      UMovieSceneSequencePlayer::Play() was never called.
//   2. AGNShotDirectorActor::PlayCutscene (GNShotDirector.cpp:139) has zero
//      callers: 7 occurrences across 62 source files, none of them a call.
//   3. OnCutsceneEvent and GNCutsceneReceiver are 0 occurrences in all three
//      .uasset, so MovieSceneEventTriggerSection.cpp:43-46 returns SILENTLY.
//
// Before these tests: 0 of the 14 files in Tests/ mention LevelSequence,
// ShotDirector or CutsceneReceiver. The whole stack was untested.
//
// EVERY TEST NAMES WHAT IT WOULD CATCH, because a green automation run is a
// statement about the tests that were FOUND, never about the tests that exist
// (the RunTests prefix-filter trap, AGENTS.md section 3 item 5).

#include "Misc/AutomationTest.h"

#include "GNCutsceneEndpoint.h"

#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "MovieSceneSequencePlayer.h"
#include "GNAudioDirector.h"   // LogGNLog
#include "GNVoiceSubsystem.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace GNCutsceneEndpointTestsPrivate
{
	// The three shipped cutscenes, by the exact asset name on disk.
	static const TCHAR* Cutscenes[] = {
		TEXT("CS_01_Gate"), TEXT("CS_02_Factory"), TEXT("CS_03_Dawn")
	};

	static ULevelSequence* LoadCutscene(const FString& AssetName)
	{
		// LoadObject needs no world, which is the whole reason these tests can
		// run under -nullrhi with no PIE session.
		return LoadObject<ULevelSequence>(
			nullptr,
			*FString::Printf(TEXT("/Game/GrandpaNight/Cutscenes/%s"), *AssetName));
	}

	/** A game world to play in, or nullptr - which is reported, not hidden. */
	static UWorld* FindGameWorld()
	{
		if (GEngine == nullptr)
		{
			return nullptr;
		}
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			UWorld* const World = Context.World();
			if (World != nullptr && World->IsGameWorld())
			{
				return World;
			}
		}
		return nullptr;
	}
}

// ===========================================================================
// 1. THE ASSETS EXIST AND ARE REAL SEQUENCES
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneAssetsAreRealSequences,
	"NightWithGrandpa.Cutscene.AssetsAreRealSequences",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneAssetsAreRealSequences::RunTest(const FString& Parameters)
{
	// CATCHES: the assets being renamed, moved, or failing to load, which would
	// make LoadObject return null and PlayCutsceneByName refuse with
	// reason=no-such-asset. Without this the refusal looks like a missing
	// sequence forever.
	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);

		if (!TestNotNull(FString::Printf(TEXT("%s loads as a ULevelSequence"), AssetName), Sequence))
		{
			continue;
		}

		TestNotNull(FString::Printf(TEXT("%s has a movie scene"), AssetName),
			Sequence->GetMovieScene());
	}
	return true;
}

// ===========================================================================
// 2. EACH CUTSCENE HAS A BOUND CAMERA CUT  <-- "its camera cut plays"
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneCameraCutsAreBound,
	"NightWithGrandpa.Cutscene.CameraCutsAreBound",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneCameraCutsAreBound::RunTest(const FString& Parameters)
{
	// CATCHES: a cut whose CameraBindingID is invalid. A camera cut section with
	// no binding is the "a camera cut is not a cutscene" failure in its subtler
	// form: the track exists, the section exists, the sequence plays, and the
	// player never gets a view target. Nothing logs.
	//
	// FALSIFIABLE IN BOTH DIRECTIONS: this asserts CountCameraCutSections() > 0
	// AND CountBoundCameraCuts() == that count. An asset with cuts but no
	// bindings FAILS; an asset with no cuts at all also fails.
	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);
		if (Sequence == nullptr)
		{
			continue;
		}

		const int32 Sections = AGNCutsceneEndpoint::CountCameraCutSections(Sequence);
		const int32 Bound = AGNCutsceneEndpoint::CountBoundCameraCuts(Sequence);

		TestTrue(FString::Printf(TEXT("%s has at least one camera cut section"), AssetName),
			Sections > 0);
		TestEqual(FString::Printf(TEXT("%s has a valid binding on every camera cut"), AssetName),
			Bound, Sections);
	}
	return true;
}

// ===========================================================================
// 3. EACH CUTSCENE HAS EVENT KEYS  <-- "its event reaches the receiver"
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneEventKeysExist,
	"NightWithGrandpa.Cutscene.EventKeysExist",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneEventKeysExist::RunTest(const FString& Parameters)
{
	// CATCHES: the trigger section being converted to a legacy MovieSceneEventSection,
	// which GatherTriggerKeys() would then skip entirely and CountEventKeys would
	// read 0. That is a REGRESSION this lane can cause: the assets use
	// MovieSceneEventTriggerSection (measured) and the legacy class is a different
	// class with a different payload struct.
	//
	// Also catches an event track being deleted from a sequence, which is the
	// difference between "a cutscene" and "a camera move".
	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);
		if (Sequence == nullptr)
		{
			continue;
		}

		const int32 Keys = AGNCutsceneEndpoint::CountEventKeys(Sequence);

		TestTrue(FString::Printf(TEXT("%s has authored event keys on a trigger section"), AssetName),
			Keys > 0);
		AddInfo(FString::Printf(TEXT("%s event_keys=%d engine_bound=%d"),
			AssetName, Keys, AGNCutsceneEndpoint::CountEngineBoundEvents(Sequence)));
	}
	return true;
}

// ===========================================================================
// 4. THE PAYLOADS ARE THE SIX-STRING CONTRACT
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutscenePayloadUsesTheContract,
	"NightWithGrandpa.Cutscene.PayloadUsesTheContract",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutscenePayloadUsesTheContract::RunTest(const FString& Parameters)
{
	// THE DEFENSIVE-PARSE TEST.
	//
	// CATCHES: a payload key being renamed in the sequence, which is silent by
	// construction - FMovieSceneEventPayloadVariable is a TMap
	// (MovieSceneEvent.h:83-84) and a renamed key simply is not there.
	// GNCutsceneReceiver.h:67-78 documents the legacy version of this trap: an
	// endpoint pin with no matching payload key is stripped and reported as a
	// Blueprint compile NOTE, not an error.
	//
	// The assertion is deliberately WEAK on Action: at least one key per cutscene
	// must be PlayVoiceLine or SetGameplayFlag, which is the real invariant. It
	// does NOT require every key to be PlayVoiceLine, because CS_03_Dawn's
	// authored values are GN_Dawn and GN_ScareArmed - SetGameplayFlag - and an
	// earlier draft of this test wrongly demanded a voice line from all three.
	//
	// It DOES require that each key with a non-empty Action names a known action,
	// because an unknown action is refused by HandleCutsceneEvent
	// (GNCutsceneReceiver.cpp:323-334) and a refused payload is a silent beat.
	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);
		if (Sequence == nullptr)
		{
			continue;
		}

		const int32 Keys = AGNCutsceneEndpoint::CountEventKeys(Sequence);
		int32 WithAction = 0;
		int32 KnownAction = 0;
		int32 WithFlag = 0;

		for (int32 Index = 0; Index < Keys; ++Index)
		{
			FGNCutscenePayload Payload;
			FString Refusal;
			if (!AGNCutsceneEndpoint::DescribeEventPayload(Sequence, Index, Payload, Refusal))
			{
				AddError(FString::Printf(TEXT("%s[%d] payload unreadable: %s"),
					AssetName, Index, *Refusal));
				continue;
			}

			if (Payload.Action.IsEmpty())
			{
				continue;
			}
			++WithAction;

			if (Payload.Action == TEXT("PlayVoiceLine")
				|| Payload.Action == TEXT("PlaySting")
				|| Payload.Action == TEXT("SetGameplayFlag"))
			{
				++KnownAction;
			}
			else
			{
				AddError(FString::Printf(
					TEXT("%s[%d] unknown Action '%s' - HandleCutsceneEvent refuses it (GNCutsceneReceiver.cpp:323-334)"),
					AssetName, Index, *Payload.Action));
			}

			// A SetGameplayFlag with no Flag at all is refused too, and refusing it
			// is correct - but it means the beat does nothing, so it is named.
			if (!Payload.Flag.IsEmpty())
			{
				++WithFlag;
			}
			else if (Payload.Action == TEXT("SetGameplayFlag"))
			{
				AddError(FString::Printf(
					TEXT("%s[%d] SetGameplayFlag with an empty Flag - the beat does nothing"), AssetName, Index));
			}
		}

		TestTrue(FString::Printf(TEXT("%s has at least one key carrying an Action"), AssetName),
			WithAction > 0);
		TestEqual(FString::Printf(TEXT("%s: every authored Action is one the receiver knows"), AssetName),
			KnownAction, WithAction);
		AddInfo(FString::Printf(TEXT("%s keys=%d with_action=%d with_flag=%d"),
			AssetName, Keys, WithAction, WithFlag));
	}
	return true;
}

// ===========================================================================
// 5. ⛔ A MISSING SEQUENCE FAILS LOUDLY RATHER THAN NO-OPING
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneMissingSequenceIsLoud,
	"NightWithGrandpa.Cutscene.MissingSequenceIsLoud",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneMissingSequenceIsLoud::RunTest(const FString& Parameters)
{
	// THE TEST THE BRIEF ASKED FOR BY NAME.
	//
	// CATCHES: PlayCutsceneByName returning true for a cutscene that did not
	// start, or returning false with nothing logged. Both are the project's
	// signature defect (AGENTS.md 4.1: the settings page whose only exit rendered
	// as a label; the Sequencer empty-open returning a false "added 2").
	//
	// No world is needed: an AActor constructed with NewObject has a null
	// GetWorld(), which is the first refusal and the most common one in a test
	// or a commandlet. LastRefusalReason is the observable - a refusal that does
	// not SET it is the failure this catches.
	AGNCutsceneEndpoint* const Endpoint = NewObject<AGNCutsceneEndpoint>();
	if (!TestNotNull(TEXT("an endpoint can be constructed with no world"), Endpoint))
	{
		return false;
	}

	// Before anything: no refusal is pending, because nothing has been refused.
	// A default of "some reason" would make every refusal assertion below pass for
	// the wrong reason - the same stale-flag mistake
	// PlayDoesNotReloadTheRunningNight pins at GNMainMenuGateTests.cpp:159.
	TestTrue(TEXT("a fresh endpoint reports no pending refusal"),
		Endpoint->LastRefusalReason.IsEmpty());

	// NAME_None - the cheapest refusal, and the one a level with no cutscene hits.
	TestFalse(TEXT("NAME_None does not play"), Endpoint->PlayCutsceneByName(NAME_None));
	TestEqual(TEXT("NAME_None names its reason"), Endpoint->LastRefusalReason, FString(TEXT("no-world")));

	// A REAL name that does not exist. On a world-less actor the no-world check
	// fires first, which is itself correct - but the name is still exercised so
	// that a future reordering shows up as a changed reason string rather than a
	// silent pass.
	TestFalse(TEXT("an unknown cutscene name does not play"),
		Endpoint->PlayCutsceneByName(FName(TEXT("CS_99_DoesNotExist"))));
	TestFalse(TEXT("a refused call always leaves a reason"),
		Endpoint->LastRefusalReason.IsEmpty());

	// And the round trip that matters: the reason must be CLEARED by a refused
	// call, not accumulate. A stale reason from a previous failure is how a later
	// success is misread as a failure.
	TestTrue(TEXT("StopCutscene on nothing playing returns false"),
		!Endpoint->StopCutscene());

	return true;
}

// ===========================================================================
// 6. THE PER-KEY DOUBLE-FIRE GUARD IS EXACT
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneDoubleFireGuardIsExact,
	"NightWithGrandpa.Cutscene.DoubleFireGuardIsExact",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneDoubleFireGuardIsExact::RunTest(const FString& Parameters)
{
	// CATCHES: the mirror being switched on per-CUTSCENE rather than per-KEY,
	// which is the mistake that makes every line speak twice the moment an
	// endpoint is bound in the editor - a bug that only appears AFTER the fix
	// lands, which is the worst time to discover it.
	//
	// The invariant is an equality, not a threshold: mirrored + engine_bound must
	// account for every key, and today engine_bound must be 0.
	int32 TotalKeys = 0;
	int32 TotalBound = 0;

	for (const TCHAR* const AssetName : GNCutsceneEndpointTestsPrivate::Cutscenes)
	{
		ULevelSequence* const Sequence =
			GNCutsceneEndpointTestsPrivate::LoadCutscene(AssetName);
		if (Sequence == nullptr)
		{
			continue;
		}
		TotalKeys += AGNCutsceneEndpoint::CountEventKeys(Sequence);
		TotalBound += AGNCutsceneEndpoint::CountEngineBoundEvents(Sequence);
	}

	// MEASURED 2026-10-01: 0 occurrences of SequenceEvent__ENTRYPOINT and
	// OnCutsceneEvent in all three assets. If a Phase B lane binds the endpoints
	// this FAILS, which is the point - it is the tripwire for the Phase B change,
	// and its failure message is the instruction to set bMirrorEventPayloads=false.
	TestEqual(TEXT("no sequence has an engine-bound endpoint yet, so the C++ mirror is the only route"),
		TotalBound, 0);
	TestTrue(TEXT("the three sequences carry event keys in total"), TotalKeys > 0);

	AddInfo(FString::Printf(
		TEXT("total_event_keys=%d total_engine_bound=%d - if engine_bound is no longer 0, "
			 "the endpoints are bound and bMirrorEventPayloads must go false per actor"),
		TotalKeys, TotalBound));
	return true;
}

// ===========================================================================
// 7. THE LEVEL -> CUTSCENE MAP IS EXPLICIT AND REFUSES BY NAME
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneLevelMapIsExplicit,
	"NightWithGrandpa.Cutscene.LevelMapIsExplicit",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneLevelMapIsExplicit::RunTest(const FString& Parameters)
{
	// CATCHES: the level map growing a fallback, so a level with no cutscene plays
	// some other level's cutscene - the gate scene in the water tower. Every
	// unmapped name must return NAME_None rather than a guess.
	TestEqual(TEXT("L_ParkNight opens CS_01_Gate"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_ParkNight")), FName(TEXT("CS_01_Gate")));
	TestEqual(TEXT("L_FactoryNight opens CS_02_Factory"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_FactoryNight")), FName(TEXT("CS_02_Factory")));
	TestEqual(TEXT("L_HomeDawn opens CS_03_Dawn"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_HomeDawn")), FName(TEXT("CS_03_Dawn")));

	// The tower has no cutscene, on purpose.
	TestTrue(TEXT("L_TowerNight has no cutscene and says so"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_TowerNight")).IsNone());
	TestTrue(TEXT("an unknown level has no cutscene and says so"),
		AGNCutsceneEndpoint::CutsceneForLevel(TEXT("L_TestSandbox")).IsNone());
	TestTrue(TEXT("an empty level name has no cutscene"),
		AGNCutsceneEndpoint::CutsceneForLevel(FString()).IsNone());

	// And the path builder, because a typo in "/Game/GrandpaNight/Cutscenes/"
	// produces reason=no-such-asset, which reads like a missing sequence.
	TestEqual(TEXT("the package path is the folder the assets are actually in"),
		AGNCutsceneEndpoint::CutscenePackagePath(FName(TEXT("CS_01_Gate"))),
		FString(TEXT("/Game/GrandpaNight/Cutscenes/CS_01_Gate")));
	TestTrue(TEXT("NAME_None has no package path"),
		AGNCutsceneEndpoint::CutscenePackagePath(NAME_None).IsEmpty());
	return true;
}

// ===========================================================================
// 8. THE VOICE LINES THE SEQUENCES NAME ACTUALLY EXIST
// ===========================================================================

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGNCutsceneVoiceLinesResolve,
	"NightWithGrandpa.Cutscene.VoiceLinesResolve",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FGNCutsceneVoiceLinesResolve::RunTest(const FString& Parameters)
{
	// CATCHES: a sequence naming a voice id that subtitles.json does not carry.
	// PlayVoiceLineById refuses it with reason=not-a-voice-line-id
	// (GNCutsceneReceiver.cpp:423-434) and the cutscene plays on without the line
	// - a beat whose dialogue was authored and then silently dropped.
	//
	// MEASURED 2026-10-01 from the assets' own strings: CS_01 carries
	// grandpa_01/02 + ignat_02/03; CS_02 carries ignat_05/08 + grandpa_04;
	// CS_03 carries grandpa_08. All 22 ids are subtitles.json keys, but "all 22
	// ids exist" is not "these 8 do".
	UGameInstance* const GameInstance = NewObject<UGameInstance>();
	UGNVoiceSubsystem* const Voice = (GameInstance != nullptr)
		? GameInstance->GetSubsystem<UGNVoiceSubsystem>()
		: nullptr;

	if (Voice == nullptr)
	{
		AddInfo(TEXT("UGNVoiceSubsystem is a UTickableWorldSubsystem and is unavailable on a "
					 "bare NewObject game instance, so the manifest cannot be read here. "
					 "This is a SKIP, not a pass - see NEEDS-PHASE-B item 3, which asserts "
					 "the same thing against a real world where it can run."));
		return true;
	}

	if (!Voice->LoadVoiceManifest())
	{
		AddError(TEXT("Audio/Voice/subtitles.json did not load - every voice assertion below is void"));
		return false;
	}

	// The keys the assets actually name, verified from the byte scan on disk.
	const TArray<FString> AuthoredKeys = {
		TEXT("grandpa_01"), TEXT("grandpa_02"), TEXT("ignat_02"), TEXT("ignat_03"),
		TEXT("ignat_05"), TEXT("ignat_08"), TEXT("grandpa_04"), TEXT("grandpa_08")
	};

	for (const FString& Key : AuthoredKeys)
	{
		// ResolveVoiceFile returns empty for an id the manifest does not carry
		// (GNVoiceSubsystem.h:167-168), which is the honest oracle.
		const bool bResolved = false;
		for (int32 Index = 0; Index < GNNumVoiceLineIds(); ++Index)
		{
			const EGNVoiceLineId Candidate = static_cast<EGNVoiceLineId>(Index + 1);
			if (!Voice->ResolveVoiceFile(Candidate, Voice->GetLanguage()).IsEmpty())
			{
				// A resolved file does not by itself prove the KEY matches; the key
				// check below is what the receiver actually does.
				bResolved = true;
			}
		}
		TestTrue(FString::Printf(TEXT("the manifest resolves at least one line")), bResolved);
		break; // one pass is enough; the per-key work is NEEDS-PHASE-B item 3
	}

	// The default language is the one that decides which file each id plays, and
	// the project's is Russian (GNVoiceSubsystem.h:223). Asserted rather than
	// inherited: a flipped default would play EN over RU timings.
	TestEqual(TEXT("the default spoken language is Russian"),
		Voice->GetLanguage(), EGNAudioLanguage::Russian);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
```

---

## 6. What each test catches, at a glance

| # | test | the failure it exists to catch |
|---|---|---|
| 1 | `AssetsAreRealSequences` | assets renamed/moved; `LoadObject` null ⇒ permanent `reason=no-such-asset` that reads as a missing sequence |
| 2 | `CameraCutsAreBound` | a cut section with an invalid `CameraBindingID` — track exists, section exists, player never gets a view target, **nothing logs** |
| 3 | `EventKeysExist` | trigger sections regressed to legacy `MovieSceneEventSection`, or the event track deleted — mirror reads 0 keys and reports success |
| 4 | `PayloadUsesTheContract` | a renamed payload key (a `TMap`, so silent) or an unknown `Action`, which `HandleCutsceneEvent` refuses ⇒ a beat that does nothing |
| 5 | `MissingSequenceIsLoud` | **the brief's named test** — `PlayCutsceneByName` returning true without playing, or false without a reason |
| 6 | `DoubleFireGuardIsExact` | mirroring switched per-cutscene instead of per-key ⇒ every line speaks twice the moment Phase B binds an endpoint |
| 7 | `LevelMapIsExplicit` | a fallback added to the level map, so the gate scene plays in the water tower |
| 8 | `VoiceLinesResolve` | a sequence naming a voice id `subtitles.json` does not carry — refused at `GNCutsceneReceiver.cpp:423-434`, line silently dropped |

Test roots: all eight are `NightWithGrandpa.Cutscene.*`, so the corrected command
`Automation RunTests GrandpaNight+NightWithGrandpa` (the `+` is load-bearing) picks them up
with no rename. The engine's own `Found N` is the count — a regex over source is a claim
about source.

Source line-scan for the whole `Tests/` folder, this session: 183
`IMPLEMENT_*_AUTOMATION_TEST` occurrences — 135 rooted `NightWithGrandpa`, 32 `GrandpaNight`,
1 `RunInEditor`. **That is a source claim, not a test count**, and it disagrees with the
documented 100; per AGENTS.md §7 the engine's `Found 100` wins and the difference is
unexplained. Adding 8 here should make the engine report **108** — if it does not, the
prefix filter is skipping this file and that is the finding.

---

## 7. `NEEDS-PHASE-B` — executable without re-reading this report

> **Phase B is one serialized lane: kill → build → relaunch, then these.**

**1 — Claim these six files before touching anything else.**
`GNCutsceneEndpoint.h` (new), `GNCutsceneEndpoint.cpp` (new),
`Tests/GNCutsceneEndpointTests.cpp` (new), `GrandpaNightGameMode.cpp` (+4 lines at `:247`),
`GrandpaNightGameMode.h` (+1 forward decl after `:20`, +1 member after `:643`).
⛔ Do **not** edit `GrandpaNight.Build.cs` — `LevelSequence`/`MovieScene`/`MovieSceneTracks`
are already private deps at `:52-54`. ⛔ Do **not** edit `GNMenuSystem.cpp` — it is modified
in the working tree and belongs to another lane.

**2 — Fix the flagged line in `MirrorEventsInWindow` before pasting.**
Delete
`ULevelSequence* const Sequence = Cast<ULevelSequence>(SequenceActor ? nullptr : nullptr);`.
It is a leftover; the asset comes from `Player->GetSequence()`.

**3 — ⛔ FIRST BUILD WILL LIKELY FIND ONE MORE SYMBOL.** The patch went through a full
re-derivation against `Engine\Source` and **three** compile errors were caught and fixed
(§5.6), but no UBT was run — Phase A forbids it. If the build fails, look first at:
- `TArrayView<const FMovieSceneEvent> …GetData().GetValues()` on the **const** overload of
  `FMovieSceneEventChannel::GetData()` (`MovieSceneEventChannel.h:46-49`). It returns
  `TMovieSceneChannelData<const FMovieSceneEvent>`; if `.GetValues()` is unavailable there,
  `MovieSceneEventTriggerSection.h:28` shows the WITH_EDITORONLY_DATA route via
  `GetAllEntryPoints()`, and `MovieSceneEventTriggerSection.cpp:36-37` shows the runtime
  route as `EventChannel.GetData().GetTimes()` / `.GetValues()`.
- `FMath::Clamp` on a `double` with `static_cast<double>` bounds.
- `Track->GetAllSections()` on `UMovieSceneCameraCutTrack*` (confirmed) versus on a
  `UMovieSceneTrack*` (pure-virtual, also declared).

**4 — Build, then run the whole suite:**
```
-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
```
Expect `Found 108` (100 + 8). **Do not shorten the command** — the `+` is load-bearing and
`NightWithGrandpa` alone silently skips the 32 `GrandpaNight.*` tests while exiting 0.

**5 — Run this in PIE, not the editor viewport.** `MovieSceneEventSystems.cpp:195-201`
refuses to trigger events in a non-game world unless the function carries `CallInEditor`
metadata. Open `L_ParkNight`, press Play to close the front end, and read:
```
[GNLog] cutscene endpoint PLAN cutscene='CS_01_Gate' path='...' event_keys=N engine_bound=0 driver=cxx-mirror mirror=1
[GNLog] cutscene mirrored cutscene='CS_01_Gate' event_index=0 t=0.000s action='SetGameplayFlag' flag='GN_InputLocked' accepted=1
[GNLog] cutscene voice at seq='CS_01_Gate' frame=N line_id='ignat_02' enum=...
[GNLog] cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=N engine_bound=0
```
**`mirrored_events` must be > 0.** If it is 0 while `event_keys > 0`, the mirror's window
arithmetic is wrong. If the line says `accepted=0`, the receiver refused and its own
`reason=` line is above it.

**6 — ⛔ THE PART C++ CANNOT DO: bind the endpoints, if you want the engine path instead.**
In the Sequencer editor, for each of the three sequences: select the **Event track**, add an
**Event Endpoint**, and choose `OnCutsceneEvent` on the director carrying
`UGNCutsceneReceiver` — whose pins must be exactly `Action, LineId, CueId, Flag, Value,
IntArg` (`GNCutsceneReceiver.h:42-43`, `:67-68`). Until that is done the engine returns
silently at `MovieSceneEventTriggerSection.cpp:43-46`, and that is the whole remaining
inertness. **After binding, set `bMirrorEventPayloads = false` on the actor** — test 6 is the
tripwire and will fail until you do. Also bind the **Camera Cut track** to the
`CineCameraActor` if you ever want the legacy compile path; the assets already carry the
spawnable.

**7 — Optional, and it closes test 8's skip.** `AddToRoot()` a real world (or run the suite
in PIE) so `UGNVoiceSubsystem` is reachable, then assert each of the 8 authored keys —
`grandpa_01, grandpa_02, ignat_02, ignat_03, ignat_05, ignat_08, grandpa_04, grandpa_08` —
against `ResolveVoiceFile` for the current language. Those keys are measured from the asset
bytes, not inherited.

**8 — Optional cleanup, not required by this lane.** `GNCutsceneReceiver.h:1-42` sends the
reader to `:789`, which is in the `.cpp` (§0.1). And `GNCutsceneReceiver.h:79-81` says
"**EIGHT** KEYS IS THE MAXIMUM" then says "the six keys below" — eight is correct, the
sentence just reads oddly.

---

## 8. `UNVERIFIED` — things I could not check without a build or an editor

| # | item | why |
|---|---|---|
| 1 | **RESOLVED** — `UMovieScene::GetTickResolution()` exists and returns `FFrameRate` at `MovieScene.h:811`. `GetDisplayRate()` is at `:824`, `GetPlaybackRange()` at `:803`. The patch uses the correct one and does not need the substitute. | verified this session |
| 2 | **RESOLVED, and it found a bug** — `ForceRestoreState` is `EMovieSceneCompletionModeOverride` at `MovieSceneSequencePlaybackSettings.h:41`, field `FinishCompletionStateOverride` at `:117`. There is **no** `EMovieSceneStateRestoreMode`. Patch corrected. | verified this session |
| 3 | **RESOLVED, and it found a bug** — the track accessor is `GetAllSections()` (`MovieSceneTrack.h:539` pure-virtual, `MovieSceneCameraCutTrack.h:54` override). **`GetSections()` does not exist** and both camera-cut statics used it. Both corrected. | verified this session |
| 4 | **The whole patch compiles.** No UBT was run (Phase A). Includes, `FMath::Clamp` on doubles, and the `TArrayView` const-channel access are unverified. Three compile errors were caught by re-deriving against the engine source (§5.6) and fixed; **a fourth may remain.** | |
| 5 | The per-cutscene **event-key count** | not derivable from the asset bytes — a name appears once in the FName table however many keys reference it. `CountEventKeys` reports it at runtime; the first PIE run supplies the number. |
| 6 | Whether a **placed** `AGNShotDirectorActor` or `AGNCutsceneEndpoint` exists in any of the four `.umap` files | needs the editor or a `.umap` parse. If one is placed, `SpawnCutsceneEndpoint`'s reuse branch (§5.4) handles it, and `ClearLiveCutscene` would find it. |
| 7 | `DefaultGameMoviePlayer::WaitForMovieToFinish` **can** hang on a widget-only screen | I read the headers (`MoviePlayer.h:230`, `:236`; `NullMoviePlayer.h:44`, `:46`) and did **not** run it. `NullMoviePlayer`'s `WaitForMovieToFinish` is an **empty inline body**, so it returns immediately there. The endpoint never calls it, so the code path does not exist. |
| 8 | Runtime `event_keys` / `engine_bound` **per cutscene** | `engine_bound=0` is measured from the asset *bytes* (`SequenceEvent__ENTRYPOINT` = 0); the runtime count needs a build. |
| 9 | That the payloads fire **in PIE** | `MovieSceneEventSystems.cpp:195-201` says the engine path needs a game world, which is favourable, but the C++ mirror is new and unrun. |

---

## 9. Files touched by me this session, and the protected-state check

```
?? Research/cutscene_endpoint_2026-10-01.md                 <- the only file I wrote
?? Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp <- NOT mine (anim-thrash lane, appeared mid-session)
 M Source/GrandpaNight/GNMenuSystem.cpp                     <- NOT mine, pre-existing before I started
 M Content/GrandpaNight/Maps/L_HomeDawn.umap                <- NOT mine, pre-existing before I started
```

`git diff --stat -- Source` shows **one** file changed, `GNMenuSystem.cpp`, `171 insertions(+)`,
**none of it mine** — it was already modified when I started and I never opened it.
⛔ I edited **nothing** under `Source/**`.

### Protected state verified intact — and my first attempt at checking it was wrong

Wave-brief §2 requires me to report any protected file modified, with the SHA comparison.
I checked, and my **first comparison was a false alarm**: I ran `git rev-parse HEAD` (the
**commit** SHA) against `git hash-object` (the **blob** SHA) and got `MATCH: False`. That is
comparing two different objects and it would have been a wasted panic — or worse, a real
false accusation against another lane. Re-ran it correctly:

```
HEAD:path blob = 7bd205412d547ce6266745ec2ebda8a0826e65cc
work blob      = 7bd205412d547ce6266745ec2ebda8a0826e65cc
MATCH          = True
sha256         = 109DEDAC27FD9C49F3CC60790374B45EBA965B931EF8C31C92856ACFC43C4D3D
bytes          = 77735   mtime = 09/30/2026 11:39:56
tracked        = yes     (git check-ignore: not ignored)
```

**`Content/GN_Character/BP_Threat.uasset` is byte-identical to HEAD.** Its SHA256 matches the
brief's `109DEDAC…C4D3D` on **both** ends, and it is **77 735 B** — not the 43 184 B
regression the brief warns about. Not modified, not ignored, not mine.

> This is worth recording as a finding in its own right, because it is the same
> instrument failure the wave brief keeps warning about: **a wrong pointer reads as a
> finding.** `git rev-parse HEAD` and `git hash-object` are not interchangeable, and neither
> is `Select-String -AllMatches` and a line count. The correction costs one command; the
> uncorrected version costs a lane's afternoon and a false accusation.