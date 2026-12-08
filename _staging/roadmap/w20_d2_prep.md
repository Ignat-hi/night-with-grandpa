# w20 D2 pre-verification — the fix shape, the live pointers, the test's code shape

Read-only lane, 2026-12-09. No build, no editor, no `Source/` write. Every line below was read
from the current tree in this session; nothing is inherited from the brief except where a quote
is re-verified against the file. Brief under test: `_staging/roadmap/w20_d2_fix_brief.md`.

## 1. Live-pointer verification

`git status --porcelain Source/GrandpaNight/GNAudioDirector.cpp Source/GrandpaNight/GNAudioDirector.h`
= **empty** (both clean at HEAD `58cd0f6`). Sizes/hashes measured this session:

| File | Bytes | mtime | Lines | sha256 |
|---|---|---|---|---|
| `Source/GrandpaNight/GNAudioDirector.cpp` | 155 703 | 2026-12-08 01:49 | 3 599 | `d8e7c80c65aac06a72286b259c6be50414e17da1e6981d89dfb2ed784538a80b` |
| `Source/GrandpaNight/GNAudioDirector.h` | 72 861 | 2026-12-07 20:58 | 1 499 | `ce993bdfc0b15c44727500424783fe2d2761e28835caf978efdcaa7f7bcd2a99` |

| Pin | Measured | Quote (verbatim, current tree) |
|---|---|---|
| subsystem base | `GNAudioDirector.h:542` | `class GRANDPANIGHT_API UGNAudioDirector : public UGameInstanceSubsystem, public FTickableGameObject` |
| component outer | `GNAudioDirector.cpp:2213` | `Voice.Component = NewObject<UAudioComponent>(World);` |
| auto-destroy | `:2216` | `Voice.Component->bAutoDestroy = false;` |
| registration | `:2223` | `Voice.Component->RegisterComponentWithWorld(World);` |
| `Deinitialize` | `:478-512` | opens `void UGNAudioDirector::Deinitialize()`; sweeps beds `:490-493`, one-shots `:495-498`, music `:505-506`; closes `Super::Deinitialize();` `:511` |
| `DestroyVoice` | `:2088-2105` | `if (UAudioComponent* Component = Voice.Component.Get())` `:2090` → `Component->Stop();` `:2092` → `Component->DestroyComponent();` `:2093` |
| `OnWorldCleanup` occurrences | **0** | grep over both files returns nothing; `FWorldDelegates` is also **0** in both files (its only project use is `GNMenuSystem.cpp:742`, `OnPostWorldInitialization`) |
| `ResolveWorld` | `:3060-3070` | `return GameInstance ? GameInstance->GetWorld() : nullptr;` `:3069` |
| `SyncMixWorld` | `:3072-3126` | see §2.4 — the class's own travel contract |

All brief pins hold exactly; no pointer drift this wave.

## 2. Shape decision: OPTION 2 (`FWorldDelegates::OnWorldCleanup`), and option 1 is refuted

### 2.1 The validator runs AFTER the broadcast — the fix has a window, but only there

- `UWorld::CleanupWorld` (`Private/World.cpp:6225`, defaults `bSessionEnded = true,
  bCleanupResources = true` at `Classes/Engine/World.h:3190`) calls `CleanupWorldInternal`
  (`:6292`).
- **First** `CleanupWorldInternal` does: `FWorldDelegates::OnWorldCleanup.Broadcast(this,
  bSessionEnded, bCleanupResources);` — `World.cpp:6326`.
- **Last**, 170 lines later: `ValidateComponentsRegistration(this);` — `World.cpp:6496`, whose
  predicate is `Component->IsRegistered() && Component->IsRenderStateCreated()`
  (`World.cpp:6256`) and whose ensure is `:6277`.

A handler on that broadcast runs while the world is still whole (`ReleaseScene()` comes later)
and before anything the validator can see.

### 2.2 `DestroyComponent` unregisters synchronously, so the predicate flips immediately

- `UActorComponent::DestroyComponent` (`Private/Components/ActorComponent.cpp:2156`) does
  `if(IsRegistered()) { UnregisterComponent(); }` (`:2180-2183`), then `MarkAsGarbage()`
  (`:2207`).
- `UnregisterComponent` (`:2127`) → `ExecuteUnregisterEvents()` (`:2537`) →
  `DestroyRenderState_Concurrent()` (`:2297`) sets `bRenderStateCreated = false` (`:2300`) and
  `WorldPrivate = nullptr` (`:2155`). Both halves of the validator predicate are false before
  the broadcast returns. There is no deferred-unregister trap here.

### 2.3 Travel is the measured failing path, and `Deinitialize` cannot cover it

- `UEngine::LoadMap` (`Private/UnrealEngine.cpp:15490`) tears the old world down at
  `:15674` `WorldContext.World()->CleanupWorld();` **without** calling
  `OwningGameInstance->Shutdown()`.
- `SubsystemCollection.Deinitialize()` — i.e. `UGNAudioDirector::Deinitialize` — runs only from
  `UGameInstance::Shutdown` (`Private/GameInstance.cpp:167`), which the quit path calls
  (`GameEngine.cpp:1394`, *before* its own `CleanupWorld`), the travel path does not.
- Measured: `_staging/w92_runB.log:2306` `menu leave action=ReturnToMenu level=L_ParkNight` →
  `:2308` `LoadMap: /Game/GrandpaNight/Maps/L_ParkNight` → `:2312`
  `UWorld::CleanupWorld for L_ParkNight, bSessionEnded=true, bCleanupResources=true` → `:2314`
  ten `Component AudioComponent … still registered and renderstate created after world cleanup`
  lines → handled ensure → the run continues (`:2394` `menu state=MainMenu paused=1`). Ten
  components per instance, two log instances (20 matching lines in the file) — the whole live
  ring (beds + one-shots + music), not one leaked slot.

### 2.4 Option 1 breaks the class's own travel contract — this is the decisive evidence

`GNAudioDirector.cpp:3091-3096`, inside `SyncMixWorld`:

> `// Destroying the components here would be wrong twice: they are already`
> `// being torn down with their outer, and touching a half-destroyed world`
> `// during travel is how a subsystem crashes a level transition. The pointers`
> `// are DROPPED instead — the UPROPERTYs null themselves once GC catches up,`
> `// and every play path already treats a stale Component as dead.`

Outer the components to the subsystem and that sentence stops being true: nothing destroys them
with the world, and `RegisterComponentWithWorld(World)` exists only on creation (`:2223`), so
they would stay registered against a released scene **forever** — the ensure's condition made
permanent. Shape 1 also does not move the timeline: at `World.cpp:6496` the components are still
registered to `World` whichever object is their outer.

### 2.5 The consumer audit (shape 1's stated risk) comes back clean — which is why the rejection must rest on lifetime

Every `Voice.Component->` / `Component.` use in the file is component-local: `SetVolumeMultiplier`,
`AdjustVolume`, `FadeOut`, `IsPlaying`, `SetSound`, `Play`, `Stop`, `SetPitchMultiplier`,
`FadeIn`, `SetLowPassFilterEnabled/Frequency`, `SetWorldLocation`, `AdjustAttenuation`,
`DestroyComponent`. **Zero** `Component->GetWorld()` / `Component.GetWorld()` calls; the only
`GetWorld()` calls in the director are on the game instance (`:539`, `:3069`). `ApplyEarModeTo`
(`:1907-1943`) reads and writes component properties only. So shape 1 would break no call site —
it breaks the lifetime model, which §2.4 shows is load-bearing.

### 2.6 Engine precedent for exactly this hook

- `FForceFeedbackManager` subscribes `FWorldDelegates::OnWorldCleanup.AddStatic(...)`
  (`Private/Components/ForceFeedbackComponent.cpp:40`) and its handler deletes the per-world
  manager whose `World == World` (`:50-64`).
- `ULevelInstanceSubsystem` subscribes `AddUObject` in `Initialize`
  (`Private/LevelInstance/LevelInstanceSubsystem.cpp:128`) and `RemoveAll` in `Deinitialize`
  (`:139`).

### 2.7 Delegate signature in THIS tree (the brief guessed EngineUtils.h — it is World.h)

`Engine/Classes/Engine/World.h:4484`:
`DECLARE_MULTICAST_DELEGATE_ThreeParams(FWorldCleanupEvent, UWorld* /*World*/, bool /*bSessionEnded*/, bool /*bCleanupResources*/);`
— static member `:4577` `static UE_API FWorldCleanupEvent OnWorldCleanup;`. So the handler is
`void(UWorld*, bool, bool)` and `Remove` takes the `FDelegateHandle`.

### Decision

**Shape 2.** It is the only shape that both meets the validator's timing (`:6326` before
`:6496`, with synchronous unregister §2.2) and preserves the travel contract the class already
depends on (§2.4). Shape 1 changes the lifetime model against a written expectation, fixes no
timeline, and would leave registered components in a released scene permanently. The behavioural
cost of shape 2 is only that the pool dies at cleanup instead of at world GC — and the pool is
already rebuilt lazily by the existing `if (!Voice.Component)` branch (`:2211-2224`).

Fix outline for the lane (not implemented here):
- Header: `FDelegateHandle WorldCleanupHandle;` beside `MixWorld` (`GNAudioDirector.h:1413`);
  declare `void HandleWorldCleanup(UWorld* World, bool bSessionEnded, bool bCleanupResources);`
- Subscribe in `Initialize` (`:396-463`) — never the constructor: the file's own CDO discipline
  is stated at `GNAudioDirector.h:525-531` (`Initialize is never called on a CDO`).
- Handler: sweep the same three containers `Deinitialize` sweeps (`:490-506`) and call
  `DestroyVoice(Voice)` only when `Voice.Component && Voice.Component->GetWorld() == World`.
- `Deinitialize`: `FWorldDelegates::OnWorldCleanup.Remove(WorldCleanupHandle)` (guarded by
  `IsValid()`), keeping its own sweep as the final net.
- Leave `SyncMixWorld` untouched; it remains the belt-and-braces reset for the next tick.

## 3. The headless test — code shape, not prose

**Name:** `GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup`
**File:** a NEW `Source/GrandpaNight/Tests/GNAudioWorldCleanupTests.cpp` (brief's allowed new
file). **Flags:** `EditorContext | ClientContext | ProductFilter` — copied from
`GNAudioDirectorTests.cpp:146-149`.

**What it constructs.** A `UGNAudioDirector` cannot be `NewObject`ed standalone: every play path
funnels through `ResolveWorld()` → `GameInstance->GetWorld()` (`:3060-3070`). It does not need to
be — the existing fixture already solves this headlessly: `FGNTestWorld`
(`GNAudioDirectorTests.cpp:899-973`) does `NewObject<UGameInstance>(GEngine, …)` (`:919`) then
`InitializeStandalone(TEXT("GNAudioTestWorld"))` (`:926`), which runs `SubsystemCollection.
Initialize` (`GameInstance.cpp:129`) and yields a live director from
`GameInstance->GetSubsystem<UGNAudioDirector>()` (`:944`). `FGNTestWorld` is **file-local**, so
the new test file must carry its own copy of that ~70-line fixture; do not edit
`GNAudioDirectorTests.cpp`.

**Shape (exact calls):**

```cpp
FGNTestWorld W; if (!W.Create(*this)) return false;
UGNAudioDirector* D = W.GetDirector();
D->PlayOneShot(TEXT("Metal_Creak_01"));   // :1524-1566 -> AcquireOneShotVoice -> StartClipOnVoice
D->PlayOneShot(TEXT("Door_Swing"));       // each creates a UAudioComponent outered to W.World
D->PlayOneShot(TEXT("Bucket_Drop"));

TArray<TWeakObjectPtr<UAudioComponent>> Pooled;   // filter GetOuter() == W.World, see trap below
// PREMISE (must pass or the test proves nothing):
//   Pooled.Num() > 0 AND every entry IsRegistered() && IsRenderStateCreated()
FWorldDelegates::OnWorldCleanup.Broadcast(W.World, /*bSessionEnded*/ false, /*bCleanupResources*/ true);
// DECISIVE: StillRegistered == 0, using the engine's own predicate
int32 StillRegistered = 0;
for (const TWeakObjectPtr<UAudioComponent>& Weak : Pooled) {
    UAudioComponent* C = Weak.Get();
    if (C && C->IsRegistered() && C->IsRenderStateCreated()) ++StillRegistered;
}
TestEqual(TEXT("after a world-cleanup broadcast, no pooled UAudioComponent outered to the cleaned "
               "world is still registered with render state created (World.cpp:6256 predicate)"),
          StillRegistered, 0);

// STILL SERVES: the pool is rebuilt lazily (:2211-2224)
TestTrue(TEXT("the director still serves a voice after cleanup"),
         D->PlayOneShot(TEXT("Metal_Creak_01")));
// and exactly one fresh registered component exists in that world
```

**Why the test asserts the predicate itself.** `ValidateComponentsRegistration`'s body is
`#if !WITH_EDITOR` (`World.cpp:6248`) and the project's suite runs against `UnrealEditor.exe`, so
the engine's own Error/ensure can never fire in-suite, editor or `-nullrhi`. The test duplicates
the predicate on purpose and must say so in its comment, or a later reader will "simplify" it
into a log scrape that is green in every build it runs in.

**Trap to name in the test.** The existing helper `CountAudioComponentsInWorld`
(`GNAudioDirectorTests.cpp:1021-1033`) filters on `Component->GetWorld() == World`; after
`UnregisterComponent` the component's `WorldPrivate` is null (`ActorComponent.cpp:2155`), so that
filter cannot see post-cleanup survivors *or* fresh components. Census by `GetOuter() == World`
(stable across destroy) and hold `TWeakObjectPtr`s, because `DestroyComponent` calls
`MarkAsGarbage` (`ActorComponent.cpp:2207`).

**Sabotage (the one decisive line).** Comment out
`WorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddUObject(this, &UGNAudioDirector::
HandleWorldCleanup);` and rebuild. Expected red, its own message:
`after a world-cleanup broadcast, 3 pooled UAudioComponent(s) outered to the cleaned world are
still registered with render state created (World.cpp:6256 predicate)`. Restore → green.
(Sabotaging the handler's world filter to `true` also goes red; the subscription is the line to
revert because it *is* the fix.)

## 4. Blockers and risks

| Item | Status | Evidence |
|---|---|---|
| `FWorldDelegates::OnWorldCleanup` availability | **OK** — 5.9 has it; it lives in `Engine/Classes/Engine/World.h:4484`/`:4577`, not `EngineUtils.h` | read this session |
| `UGNAudioDirector` `NewObject` without a GameInstance | **Not possible and not needed** — `ResolveWorld` requires `GameInstance->GetWorld()`; `InitializeStandalone` fixture provides it and is proven by 12 existing audio tests | `GNAudioDirector.cpp:3060-3070`, `GNAudioDirectorTests.cpp:919-944` |
| Engine validator observable in-suite | **No** — body compiled `#if !WITH_EDITOR` (`World.cpp:6248`); the test must assert the predicate itself | read this session |
| Fixture reuse | **Wall, cheap** — `FGNTestWorld` is file-local (`GNAudioDirectorTests.cpp:899-973`); the new file duplicates it (~70 lines) or the lane adds a shared header (touches an extra existing file) | read this session |
| Broadcast side effects on other engine subscribers | **Risk, mitigated** — every enumerated subscriber guards on its own world (`LevelInstanceSubsystem.cpp:130` `if (InWorld == GetWorld() …)`; `ActorDeferredScriptManager.cpp:56-60`; `FForceFeedbackManager` only deletes its own manager). A bare `InitializeStandalone` world has none of their objects. If a future engine subscriber assumes a real teardown, the fallback is calling a public `HandleWorldCleanup` directly — at the cost of losing sabotage coverage of the subscription line | engine sources read this session |
| Audio device in the headless suite | **No new wall** — existing tests already create and play components in automation (`FootstepRateLimit` `:1478-1525`; `ClipInventory` drives all 49 ids) | `GNAudioDirectorTests.cpp` |
| Audio-thread behaviour of `Stop()`+`DestroyComponent()` during a real cleanup broadcast with a live device | **UNVERIFIED** — the suite runs with the editor's audio; the packaged-night teardown is the residual acceptance the brief already names | — |
| A cleanup with voices living in a *different* world (PIE multi-world) | **UNVERIFIED, conservative** — no code path creates a component in a non-current world (`StartClipOnVoice` resolves `ResolveWorld()` `:2111` then `NewObject(World)` `:2213`); the handler's world filter is safe either way | read this session |

Severity note carried from the triage: class (c), low — the ensure is handled and the run
continues (`_staging/w92_runB.log:2394`); the cost is a stale component/render state across
teardown, not a crash.
