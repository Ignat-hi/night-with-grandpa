# L7 — GAP-13 D2 audio world-cleanup + Q8 stale StandingWater comment audit (w24)

**Lane:** L7 (read-only audit; the only file written is this one).
**Tree:** `E:\GNight`, branch `main`, HEAD `b8efc36`, measured 2026-12-16.
**Measured file state this session:** `Source/GrandpaNight/GNAudioDirector.cpp` 4 597 lines,
`Source/GrandpaNight/GNAudioDirector.h` 1 884 lines, `Source/GrandpaNight/Tests/GNAudioWorldCleanupTests.cpp`
373 lines. `git status --porcelain -- GNAudioDirector.cpp GNAudioDirector.h GNAudioWorldCleanupTests.cpp`
returns only `M Source/GrandpaNight/GNAudioDirector.cpp`; its diff vs HEAD is **2 comment lines**
(`61` → `64` at `:3622` and `:3688`, the w24 clip-count comment fix), unrelated to D2. The test
file is tracked and unmodified (`git diff --stat` empty).

## 0. Verdict (read this first)

1. **Premise correction — D2 is NOT open at HEAD.** The fix described in the brief as the target
   was already implemented and committed in **`29ec890`** ("w20 wave 3: carousel cues + D2
   world-cleanup fix", 2026-12-08; `git log --oneline -- Source/GrandpaNight/GNAudioDirector.cpp`
   lists `29ec890`, and `git show --stat 29ec890` includes `GNAudioDirector.cpp`,
   `GNAudioDirector.h`, and the new `Tests/GNAudioWorldCleanupTests.cpp` at 373 lines).
   `docs/ROADMAP.md:705`, `:707` and `:792` still say "D2 OPEN … no fix attempted" — those
   three register lines are **stale** and need a docs update (suggested wording in §6.4).
2. **Root cause confirmed from source + UE 5.9 engine source** (§2). The `"20"` in the triage and
   ROADMAP is **20 ensure bundle events / 20 processes, not 20 components**: each event names
   6–50 `UAudioComponent`s (9 distinct ids total), all `L_ParkNight`, class (c) product
   (`_staging/roadmap/ensure_triage_2026-12-08.md:62`, `:125-145`).
3. **A real residual defect remains in the committed D2 fix:** `UGNAudioDirector::HandleWorldCleanup`
   (`GNAudioDirector.cpp:754-800`) sweeps `BedChannels`, `OneShots`, `MusicChannel` but **omits
   `CarouselVoice`**, a fourth `FGNDirectorVoice` member (`GNAudioDirector.h:1743`) added in the
   same commit `29ec890` and whose component is created with the same world-outered path
   (`PlayCarouselCue` `:2521` → `StartClipOnVoice` → `NewObject<UAudioComponent>(World)` `:3210`;
   the same `29ec890` commit adds the play-map rows that call it on named park beats,
   `_staging/roadmap/w20_wave3_receipt.md:13-16`).
   A carousel cue that played in a cleaned world can therefore still trip the engine's ensure
   (`World.cpp:6256`/`:6277`). Exact one-line patch draft + test extension in §6.1–§6.2.
4. **D2 tests exist, are in both suite populations, and are sabotage-proven** (§4): one test,
   `GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup`, `Tests/GNAudioWorldCleanupTests.cpp:218-371`,
   guarded only by `#if WITH_DEV_AUTOMATION_TESTS` (not `NonNullRHI`); green in both populations
   (`_staging/testrun_w23merged_nullrhi_nullrhi.log:3679`,
   `_staging/testrun_w23merged_rhi_rhi.log:4439`), red under the recorded sabotage
   (`_staging/testrun_w20sab_d2b_nullrhi.log:2877`, `_staging/testrun_w20sab_d2_rhi.log:3659`).
   Coverage gaps: one-shots only (no carousel/beds/music), no multi-world isolation case.
5. **Q8 verified stale** (§5): `GNAudioDirector.cpp:1455-1457` says "There is no StandingWater
   set … 18 footsteps on disk cover exactly WetConcrete / Gravel / MetalGrate", but six
   `Footstep_StandingWater_01..06.uasset` are on disk under `Content/Audio/SFX/` (imported by
   w19, 6 tracked files, 34 278–36 386 B) plus the six WAVs under
   `Audio/Generated/SFX_Batch2/`. What is true is that the set is **not wired**: `EGNSurface`
   has 3 enumerators (`GNAudioDirector.h:260-269`), `GClipTable` has only 18 footstep rows
   (`GNAudioDirector.cpp:350-359`), and no variant slot exists. Exact corrected comment text is
   in §5.4; sibling stale comments are listed in §5.5.

---

## 1. Sources and exact obligations (quoted with citations)

### 1.1 Ensure triage — D2 entry

`_staging/roadmap/ensure_triage_2026-12-08.md`:

- Table row, `:62`: `| **D2** | Audio components outered to the World survive `CleanupWorld` |
  **20** | 20 (each co-resident with a D3 bundle) | 2026-10-31 04:31 .. 2026-11-15 09:23 |
  `GrandpaNight` / Development | **(c) product** |`
- Verbatim error, `:130-136`:
  `Ensure condition failed: Errors.Len() == 0` / `[File:D:\build\++UE5\Sync\Engine\Source\Runtime\Engine\Private\World.cpp] [Line: 6275]`
  / `Found components to be incorrectly unregistered: Component AudioComponent
  /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight:AudioComponent_2147481835 (Outer: World
  /Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight) still registered and renderstate created
  after world cleanup. It was either re-registered during clean up or registered in the world
  without being owned by an actor and never unregistered.`
- Scale, `:139-145`: callstack empty; bracketed by `_staging\w92_runB.log:2312`
  `LogWorld: UWorld::CleanupWorld for L_ParkNight, bSessionEnded=true, bCleanupResources=true`
  then `:2314` the error; "All 20 are `L_ParkNight`; 9 distinct component ids
  (`AudioComponent_2147481835` … `_2147482286`); 6–50 components named per event, 20 events."
- Cause as stated by triage, `:147-165`: `UGNAudioDirector` is a `UGameInstanceSubsystem`
  (`GNAudioDirector.h:542` in the 2026-12-08 tree; **now `:624`**, re-measured this session);
  `Voice.Component = NewObject<UAudioComponent>(World);` (`:2213` then; **now `:3210`**,
  plus a second site `:2244`); `bAutoDestroy = false` (`:2216`; now `:3213`/`:2248`);
  ring torn down only in `Deinitialize()` (`:478-512`; now `:707-752`); `DestroyVoice`
  (`:2088-2105`; now `:3085-3102`); `FWorldDelegates::OnWorldCleanup` appears **0 times**
  in the file at triage time (`:159`). Class: "**(c) PRODUCT candidate, low severity.** It is
  log noise plus a stale component/renderstate across world teardown; the runs continue
  (w92 `runB`/`runE` both went on to finish) … **No fix has been attempted.**" (`:162-165`).
- Triage's own top-3 fix site, `:395`:
  `| 1 | **D2 — `UGNAudioDirector` pooled `UAudioComponent`s outered to the World survive `UWorld::CleanupWorld`** |
  20 bundles, all `L_ParkNight`; `_staging\w92_runB.log:2312-2333` | `GNAudioDirector.cpp:2213` + a
  world-cleanup hook calling `DestroyVoice` (`:2088`) |`
- Triage summary, `:380-381`: "The one genuinely undiagnosed pattern that is still live in
  source is D2 (audio components outered to the World) — a named product defect with a named
  fix location and no fix."
- D2 rows in the bundle table: lines 453–472; `rg -c '^\| D2 world' _staging/roadmap/ensure_triage_2026-12-08.md`
  measured **20** this session.
- Pointer status, `:167-169`: bundle line `World.cpp:6275` is 5.8; in the 5.9 tree the ensure
  is at **`:6277`** (verified this session — see §2.3).

### 1.2 ROADMAP obligations

- `docs/ROADMAP.md:705` (GAP-13 row): `GAP-13 36 ensure bundles untriaged — ✅ **TRIAGED
  2026-12-08 and the "36" was the wrong denominator** … **7 distinct defects (D1–D7)** … 
  **D2 OPEN product defect — 20 audio components outered to the World survive `CleanupWorld`**
  (`GNAudioDirector.cpp:2213`, no fix attempted, `:162-165`); D3 procedural-wave width (14
  bundles) **fixed-in-source, unproven at runtime** …`
  — ⚠ the phrase "20 audio components" here is a misreading of the triage's 20 bundles; see §2.4.
- `docs/ROADMAP.md:707`: `GAP-13 is triaged with one open product defect (D2).`
- `docs/ROADMAP.md:792` (mining receipt table): `7 defects D1-D7**; D1 cloth (46 bundles)
  already diagnosed, fix 2026-11-08, packaged unverified; **D2 OPEN product defect**
  (`GNAudioDirector.cpp:2213` world-outered audio components, no fix); …`
- `docs/ROADMAP.md:544` (Q8 row): `| Q8 | **Footsteps import gap** | 18 `Footstep_*` imported
  + 6 `Footstep_StandingWater` **on disk and in the shipped mastered tree but NOT imported**
  (`Content/Audio/SFX` StandingWater = 0); … ✅ **IMPORT HALF CLOSED 2026-12-09 (w19 editor
  pack):** six `Footstep_StandingWater_01..06.uasset` now exist in `Content/Audio/SFX`
  (34 278–35 561 B); w19 measured `count_before=18 standingwater_before=0 → count_after=24
  standingwater_after=6`, fresh process `pre_existing_changed=0`. **The matrix half is
  unchanged:** w21's `InThreatState` is declared and deliberately unwired, the code still has
  3 surfaces (`WetConcrete`/`Gravel`/`MetalGrate`), and `GNAudioDirector.cpp:1455-1457` still
  calls StandingWater "missing" while the assets exist (stale comment). |`
- ⚠ Naming collision: `docs/ROADMAP.md:539` uses "D2–D7" for the **audio-chain audit**
  (`_staging/roadmap/audio_chain_audit.md`), whose D2 is "`GNSpatialDownmix` never executes a
  DSP sample". That is a different D2 and unrelated to GAP-13 D2. Do not conflate them.

---

## 2. Root cause — pre-fix mechanism, verified against UE 5.9 engine source

### 2.1 How the components are created, and who owns them

`UGNAudioDirector : public UGameInstanceSubsystem, public FTickableGameObject`
(`GNAudioDirector.h:624`). Every pooled voice is an `FGNDirectorVoice` (`GNAudioDirector.h:515`)
with `UPROPERTY(Transient)` `Component`/`Wave` members; the director's containers are:

| container | declaration | used by |
|---|---|---|
| `TArray<FGNAmbienceChannel> BedChannels` | `GNAudioDirector.h:1721` | rain/wind/room beds (`Incoming`/`Outgoing` pair) |
| `TArray<FGNDirectorVoice> OneShots` | `GNAudioDirector.h:1724` | 12-slot one-shot ring (`GOneShotPoolSize = 12`, `.cpp:441`) — footsteps, props, Endo, MetaSound one-shots |
| `FGNAmbienceChannel MusicChannel` | `GNAudioDirector.h:1733` | music crossfade pair (`Incoming`/`Outgoing`) |
| `FGNDirectorVoice CarouselVoice` | `GNAudioDirector.h:1743` | single positional carousel source (w20) |

Creation sites (`rg 'NewObject<UAudioComponent>' Source` this session — exactly two in the
director; the only other in the project is `GNVoiceSubsystem.cpp:664` outered to a `Pawn`, not
World, so it is not a D2 source):

- `GNAudioDirector.cpp:3210` in `StartClipOnVoice`: `Voice.Component = NewObject<UAudioComponent>(World);`
  then `:3213` `bAutoDestroy = false`, `:3214` `bStopWhenOwnerDestroyed = true`, `:3220`
  `Voice.Component->RegisterComponentWithWorld(World);`
- `GNAudioDirector.cpp:2244` in `StartMetaSoundOnVoice`: same four lines at `:2244`, `:2248`,
  `:2249`, `:2250`.

`World` comes from `ResolveWorld()` → `GameInstance->GetWorld()` (`GNAudioDirector.cpp:4066`)
or `SyncMixWorld()` (`:4069-4124`). So the component's **outer is the UWorld**, it is
registered directly into that world, and it has **no owning actor**.

### 2.2 Why the components survive `CleanupWorld`

- `UGNAudioDirector` is a `UGameInstanceSubsystem`, so it outlives any one `UWorld`.
- The pool is only explicitly torn down in `Deinitialize()` (`GNAudioDirector.cpp:707-752`,
  which calls `DestroyVoice` on beds `:719-723`, one-shots `:724-727`, music `:734-735`,
  carousel `:736`). `DestroyVoice` (`:3085-3102`) does `Stop()` + `DestroyComponent()` and
  nulls the references.
- `Deinitialize` runs only from `UGameInstance::Shutdown` → `SubsystemCollection.Deinitialize()`
  (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\GameInstance.cpp:167`, measured
  this session). The level-travel path `UEngine::LoadMap` calls
  `WorldContext.World()->CleanupWorld();` (`UnrealEngine.cpp:15674`, measured this session)
  **without** calling `UGameInstance::Shutdown`. So on travel the old world is torn down while
  every pooled component is still registered, outered to that world, and not owned by any
  actor.
- Pre-fix, nothing else unregistered them: `FWorldDelegates::OnWorldCleanup` had **0**
  occurrences in the audio director files (`ensure_triage_2026-12-08.md:159`).

### 2.3 Engine timeline that produces the ensure (UE 5.9 source measured this session)

In `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\World.cpp`:

| line | what |
|---|---|
| `:6225` | `void UWorld::CleanupWorld(bool bSessionEnded, bool bCleanupResources, UWorld* NewWorld)` |
| `:6292` | `void UWorld::CleanupWorldInternal(...)` — does the teardown |
| `:6326` | `FWorldDelegates::OnWorldCleanup.Broadcast(this, bSessionEnded, bCleanupResources);` — **first** thing the internal cleanup does (before `ReleaseScene`) |
| `:6246` | `void ValidateComponentsRegistration(UWorld* World)` |
| `:6248` | its body is compiled `#if !WITH_EDITOR` — so the engine ensure **cannot fire in the editor automation suite**, only in non-editor (packaged/Development) builds |
| `:6256` | predicate: `bool bComponentUnregisteredIncorrectly = Component->IsRegistered() && Component->IsRenderStateCreated();` for every `UActorComponent` with `Component->GetWorld() == World` |
| `:6277` | `ensureMsgf(Errors.Len() == 0, TEXT("Found components to be incorrectly unregistered: \n%s"), Errors.GetData());` (the bundle says 5.8 `:6275`) |
| `:6496` | `ValidateComponentsRegistration(this);` — **last** line of `CleanupWorldInternal`, 170 lines after the broadcast |

So the engine gives exactly one in-cleanup window — `OnWorldCleanup` at `:6326` — between the
world being still whole and the validator at `:6496`. That is why the applied fix is a
`OnWorldCleanup` handler (and not `Deinitialize`, which travel never runs, and not `EndPlay`,
which a subsystem does not have).

`UActorComponent::DestroyComponent` (`Components/ActorComponent.cpp:2156`, located this
session) calls `UnregisterComponent` (`:2127`) → `ExecuteUnregisterEvents` (`:2537`), which
clears `bRegistered` and destroys render state synchronously (`w20_d2_prep.md:47-55` verified
the interior lines against the same 5.9 tree); `ExecuteRegisterEvents` creates render state
only `if (FApp::CanEverRender() && …)` (`ActorComponent.cpp:2522`, measured this session) —
hence the test's split predicate under `-nullrhi`. `UnregisterComponent` nulls `WorldPrivate`
so `GetWorld()` becomes `nullptr` after unregister (`ActorComponent.cpp:2155` per
`GNAudioWorldCleanupTests.cpp:46-50` and `w20_d2_prep.md:52-54`).

The log evidence (`_staging/w92_runB.log:2310-2334`, measured this session): `BeginTearingDown`
`:2310`, `CleanupWorld for L_ParkNight` `:2312`, error header `:2314`, then ten
`Component AudioComponent … (Outer: World …) still registered and renderstate created after
world cleanup` lines `:2314-2323` (counted **10** this session), handled ensure `:2331-2333`.
This matches the `w20_d2_prep.md:68-71` measurement that each failing event names the whole
live ring (beds + one-shots + music), not a single leaked slot.

### 2.4 Quantifying the "20"

- **20 = D2 ensure bundle events across 20 processes**, per triage table `:62` ("20 | 20 (each
  co-resident with a D3 bundle)") and the 20 `D2 world` rows at `:453-472` (counted 20 this
  session).
- **Components named per event: 6–50**, with **9 distinct component ids** across the 20
  bundles (`ensure_triage_2026-12-08.md:144-145`). The single `w92_runB.log` event measured
  here names **10** components (`:2314-2323`).
- Therefore "20 audio components" in `docs/ROADMAP.md:705` is inaccurate shorthand; correct is
  "20 ensure events (20 processes), 6–50 components per event". The exact same-world ring
  size is consistent with the director's live pool: 3 beds × 2 + 12 one-shots + 2 music slots
  + 1 carousel = up to 21 `FGNDirectorVoice`s (only those that have been lazily created are
  registered). The 9 distinct ids are the lazily created subset across those runs.

### 2.5 Why "outer to the subsystem" was rejected (documented, not re-litigated)

`_staging/roadmap/w20_d2_prep.md:31-133` evaluated both shapes against the engine source:
re-outering to the subsystem would NOT change the validator timing (at `World.cpp:6496` the
components would still be registered against `World`), and it contradicts the class's written
travel contract at `GNAudioDirector.cpp:4088-4093` ("Destroying the components here would be
wrong twice: they are already being torn down with their outer … The pointers are DROPPED
instead"). The prep selected **shape 2: `FWorldDelegates::OnWorldCleanup`**, and that is what
`29ec890` implemented. (One nuance the prep's §2.4 sentence relies on is now superseded: with
the fix, the components are in fact destroyed by the new handler at cleanup, not by their outer;
`SyncMixWorld` still drops pointers without destroying — see risk table §7.)

---

## 3. Current implementation audit (HEAD `b8efc36`)

### 3.1 What is in the tree now

| piece | current lines (measured this session) | content |
|---|---|---|
| subscription in `Initialize` | `GNAudioDirector.cpp:681-692` | comment says D2; guarded `if (!WorldCleanupHandle.IsValid())` `:688`; `WorldCleanupHandle = FWorldDelegates::OnWorldCleanup.AddUObject(this, &UGNAudioDirector::HandleWorldCleanup);` `:690-691`. Comment `:682` cites old line `:2213` |
| `Deinitialize` | `GNAudioDirector.cpp:707-752` | sweeps beds `:719-723`, one-shots `:724-727`, music `:734-735`, **carousel `:736`**; removes the delegate `:745-749`; `Super::Deinitialize()` `:751` |
| `HandleWorldCleanup` | `GNAudioDirector.cpp:754-800` | null-world guard `:756-761`; rationale comment `:763-777`; `DestroyIfInWorld` lambda `:778-787` (filters `Component->GetWorld() == World`, `:782`); sweeps **`BedChannels` `:789-793`**, **`OneShots` `:794-797`**, **`MusicChannel` `:798-799`** |
| `DestroyVoice` | `GNAudioDirector.cpp:3085-3102` | `Stop()` `:3089`, `DestroyComponent()` `:3090`, nulls `Component` `:3092`, `Wave` `:3097`, resets fields `:3098-3101` |
| `SyncMixWorld` | `GNAudioDirector.cpp:4069-4124` | on world change drops every voice (`BedChannels` `:4094-4098`, `OneShots` `:4099-4102`, `MusicChannel` `:4103-4104`, `CarouselVoice` `:4105`), resets `bMixStarted`/`ThreatState`, adopts new `MixWorld` `:4109`; does not destroy |
| header declarations | `GNAudioDirector.h:1601-1620` (`HandleWorldCleanup`), `:1793-1798` (`WorldCleanupHandle`) | doc comment cites old `:2213/:2223` at `:1608`; `:1612` says "the ring is swept only in Deinitialize" (historical rationale) |
| create sites | `GNAudioDirector.cpp:2244-2250`, `:3210-3220` | both outer `World`; both `RegisterComponentWithWorld(World)` |

### 3.2 Finding A (residual D2 defect): `CarouselVoice` is not swept by `HandleWorldCleanup`

Compare `Deinitialize` (`GNAudioDirector.cpp:734-736`) with `HandleWorldCleanup`
(`:798-799`):

```cpp
// Deinitialize — GNAudioDirector.cpp:734-736
DestroyVoice(MusicChannel.Incoming);
DestroyVoice(MusicChannel.Outgoing);
DestroyVoice(CarouselVoice);

// HandleWorldCleanup — GNAudioDirector.cpp:798-800
DestroyIfInWorld(MusicChannel.Incoming);
DestroyIfInWorld(MusicChannel.Outgoing);
}
```

`CarouselVoice` is a `FGNDirectorVoice` (`GNAudioDirector.h:1743`) whose component is created
by `PlayCarouselCue` (`GNAudioDirector.cpp:2521` → `StartClipOnVoice(CarouselVoice, …)`) on
the same world-outered path at `:3210`/`:3220`. The four voice containers in the class are
`BedChannels` (`h:1721`), `OneShots` (`h:1724`), `MusicChannel` (`h:1733`), `CarouselVoice`
(`h:1743`) — so `CarouselVoice` is the **only** pooled voice omitted from the cleanup sweep.
If a carousel cue was started in a world (w20's play-map patch routes the three
`Carousel_*` cues on named beats — `_staging/roadmap/w20_wave3_receipt.md:13-16`;
registry rows at `GNAudioDirector.cpp:386-…`) and the world is cleaned while
that component exists, its `UAudioComponent` remains registered with render state created,
which is exactly the `ValidateComponentsRegistration` predicate (`World.cpp:6256`) → the same
ensure at `:6277`. This was introduced in the same commit `29ec890` that added the carousel
voice and the cleanup handler (`git show --stat 29ec890` lists both), so no pre-w20 run could
have shown it. Severity matches D2: product, low (handled ensure + stale component/render
state at teardown), but it is a real hole in the fix's own contract ("destroy every voice in
the cleaned world", test message `GNAudioWorldCleanupTests.cpp:344`).

### 3.3 Finding B (stale comments/pointers inside the D2 fix)

1. `GNAudioDirector.cpp:682` — `(StartClipOnVoice, :2213)`; after w21 added the MetaSound
   seam the `StartClipOnVoice` creation lines are `:3210`/`:3220` and the second creation site
   is `StartMetaSoundOnVoice` `:2244`/`:2250`.
2. `GNAudioDirector.h:1606-1614` — `(GNAudioDirector.cpp:2213/:2223)` same drift; "the ring is
   swept only in Deinitialize" is now historical (the handler sweeps it too).
3. `GNAudioDirector.cpp:3070-3075` — "Teardown is DestroyVoice's job, and Deinitialize is the
   only caller." and `GNAudioDirector.h:1371-1376` — "Only Deinitialize() calls this". Both
   false since `29ec890`: `HandleWorldCleanup` calls `DestroyVoice` at `:784`.
4. `GNAudioDirector.cpp:4088-4093` — `SyncMixWorld`'s "they are already being torn down with
   their outer" is now accurate only because `HandleWorldCleanup` destroys them at the
   `OnWorldCleanup` broadcast; `SyncMixWorld` itself still drops pointers without destroy. See
   §7 edge case.
5. `Tests/GNAudioWorldCleanupTests.cpp` comments cite the 2026-12-08 line numbers
   (`GNAudioDirector.cpp:2213`, `:2223`, `:2088-2105`, `:478-512`, `:162-165`) — documentation
   drift only, not functional; e.g. `:7`, `:22`, `:54`.

---

## 4. `Tests/GNAudioWorldCleanupTests.cpp` audit

### 4.1 What exists

One test in a new file added by `29ec890` (373 lines, tracked, unchanged in working tree):

- `FGNAudioPoolDoesNotSurviveWorldCleanupTest` — `"GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup"`
  (`:218-220`), body `:222-371`.
- Guard: `#if WITH_DEV_AUTOMATION_TESTS` (`:75`, close `:373`) — ordinary dev-test guard, not
  an exclusive gate.
- Flags (`:89-92`): `EAutomationTestFlags::EditorContext | ClientContext | ProductFilter`
  (deliberately **no `NonNullRHI`**; header `:65-73` records the removed NonNullRHI edit and
  why). So it runs in **both** `-nullrhi` and RHI populations.
- Fixture `FGNTestWorld` (`:111-180`): `NewObject<UGameInstance>(GEngine, … RF_Transient)`
  `:126`, `InitializeStandalone(TEXT("GNAudioWorldCleanupTestWorld"))` `:133`, resolve
  director via `GameInstance->GetSubsystem<UGNAudioDirector>()` `:149-152`; teardown
  `Shutdown()` first, then `DestroyWorldContext`, then `DestroyWorld(false)` `:154-170`.
- Census helper `CollectComponentsOuteredTo` (`:190-200`) filters by `Component->GetOuter() == World`
  (deliberately not `GetWorld()`, because `UnregisterComponent` nulls `WorldPrivate` —
  `:183-189`); uses `TWeakObjectPtr<UAudioComponent>` because `DestroyComponent` marks garbage
  (`:46-50`). `CountRegisteredOuteredTo` `:203-215`.

### 4.2 What it asserts (step by step)

1. **Premise — pool built through real entry points** (`:238-270`): calls
   `Director->PlayOneShot(FName(ClipId))` for `Metal_Creak_01`, `Door_Swing`, `Bucket_Drop`
   (`:247-261`), then requires `Pooled.Num() >= 1` (`:265-269`).
2. **Premise — every collected component starts registered** (`:279-306`): `IsRegistered()`
   for every pooled component (`:291-296`), and `IsRenderStateCreated()` demanded **only if
   `FApp::CanEverRender()`** (`:297-302`); canvas info line `:304-306`.
3. **Simulated engine cleanup broadcast** (`:308-316`):
   `FWorldDelegates::OnWorldCleanup.Broadcast(TestWorld.World, /*bSessionEnded*/ false, /*bCleanupResources*/ true);`
   — deliberately the delegate, not a direct handler call, so deleting the subscription line
   would turn the test red (`:310-315`).
4. **Decisive assertion** (`:318-354`): counts `StillRegistered` over the saved
   `TWeakObjectPtr`s; `TestEqual(..., StillRegistered, 0)` at `:342-346` with the named message
   "decisive: after the OnWorldCleanup broadcast, N pooled UAudioComponent(s) outered to the
   cleaned world are still REGISTERED — HandleWorldCleanup must destroy every voice in the
   cleaned world before ValidateComponentsRegistration runs later in the same cleanup
   (World.cpp:6496)"; plus `StillRenderState == 0` only when `FApp::CanEverRender()` (`:347-354`).
5. **Lazy rebuild** (`:356-368`): calls `Director->PlayOneShot(TEXT("Metal_Creak_01"))` after
   cleanup and requires it returns true and that `CountRegisteredOuteredTo(World)` increases
   (`:362-368`) — proves the pool is destroyed and rebuilt lazily (`StartClipOnVoice`'s
   `if (!Voice.Component)` branch, now `GNAudioDirector.cpp:3208-3221`).
6. **Why the predicate is duplicated**: notes that `ValidateComponentsRegistration`'s body is
   `#if !WITH_EDITOR` (`World.cpp:6248`) so the editor suite can never see the engine ensure;
   the test asserts the predicate itself on purpose (`:40-44`), and explains why
   `IsRenderStateCreated` is RHI-gated (`:27-38`).

### 4.3 Measured proof (this session)

- Shipped test green in both w20 final populations:
  `_staging/testrun_w20final_nullrhi_nullrhi.log.copy:3569` `Result={Success} Name={PoolDoesNotSurviveWorldCleanup}`;
  `_staging/testrun_w20final_rhi_rhi.log.copy:4337` `Result={Success} Name={PoolDoesNotSurviveWorldCleanup}`
  (also quoted in `_staging/roadmap/w20_wave3_receipt.md:150-163`).
- Still green in the current tree's merged run:
  `_staging/testrun_w23merged_nullrhi_nullrhi.log:3679` `Result={Success} Name={PoolDoesNotSurviveWorldCleanup}`
  (listed in roster at `:2863`); `_staging/testrun_w23merged_rhi_rhi.log:4439`
  `Result={Success} Name={PoolDoesNotSurviveWorldCleanup}` (line `:4427` RunTests dispatch).
- Sabotage-proven: receipt `w20_wave3_receipt.md:111-135` records the mutation
  `if (false && !WorldCleanupHandle.IsValid())` in `GNAudioDirector.cpp` (single-line, so it
  cannot straddle shifted lines), rebuilt, and run:
  - `-nullrhi`: `_staging/testrun_w20sab_d2b_nullrhi.log:2877` `Result={Fail} Name={PoolDoesNotSurviveWorldCleanup}`;
    `:2879` canvas line `FApp::CanEverRender()=0, 0 of 3 pooled component(s) have render state`;
    `:2880` named message "… 3 pooled UAudioComponent(s) outered to the cleaned world are still
    REGISTERED … to be 0, but it was 3."
  - RHI (pre-fixture-repair test): `_staging/testrun_w20sab_d2_rhi.log:3659`
    `Result={Fail} Name={PoolDoesNotSurviveWorldCleanup}`; `:3661` message "… 3 pooled
    UAudioComponent(s) … still registered with render state created".
  Restore verified byte-identical per receipt `:135`.

Answer to "whether any test covers D2": **yes** — this file is the D2 regression test, it is
not gated by `NonNullRHI`/nullrhi exclusion, and it is falsified by the one-line sabotage.

### 4.4 Coverage gaps (and what a regression test would need)

1. **No carousel voice coverage** — the test only calls `PlayOneShot` (three clips). It never
   calls `PlayCarouselCue`, never starts a bed/music voice, and never exercises
   `StartMetaSoundOnVoice`. Because `CarouselVoice` is omitted from `HandleWorldCleanup`
   (§3.2), the test is green while the residual defect exists. **Needed:** add a
   `PlayCarouselCue(FName(TEXT("Carousel_SpinUp")), FVector(1200.0, -800.0, 150.0))` call
   before the census (the carousel test `GNAudioCarouselTests.cpp:420-421` proves this call
   returns true headlessly with this clip; `Content/Audio/SFX/Carousel_SpinUp.uasset` and
   `Audio/Generated/Carousel_SpinUp.wav` exist, both tracked in `29ec890`). The existing
   census/premise/decisive assertions then automatically include the carousel component, and
   the test goes red with `StillRegistered == 1` if the sweep is missing. Optionally also
   start a bed/music voice (`SetThreatState`/`SetMusicBed`) to widen the census.
2. **No world-isolation coverage** — the fixture has one world, so the `Component->GetWorld() == World`
   filter (`GNAudioDirector.cpp:782`) is unobservable: replacing it with `true` would still
   pass this test (destroying the same single world's voices). **Needed:** a second case that
   creates a second `UWorld` (or a second standalone world), broadcasts `OnWorldCleanup` for
   it, and asserts the first world's pooled components are still registered/alive. Feasibility
   of a second world in the headless fixture is a design task (not attempted here; UNVERIFIED).
3. **Real `UWorld::CleanupWorld` path not exercised** — the test broadcasts the delegate
   directly (`:316`); it cannot observe the engine validator (compiled out in editor builds,
   `World.cpp:6248`). The direct broadcast is the correct choice for a suite that runs in
   `UnrealEditor.exe`; a packaged Development run is the only place the real ensure can be
   confirmed gone (UNVERIFIED after `29ec890`; see §7).
4. **Destroyed-vs-unregistered** — decisive assertion checks `IsRegistered()` (and render
   state where applicable), not `IsValid(Voice.Component)`; that matches the engine predicate
   (`World.cpp:6256`) and is sufficient, though the test cannot distinguish "DestroyComponent
   called" from "someone unregistered it". Fine for the defect.

---

## 5. Q8 — StandingWater stale comment audit

### 5.1 The cited comment (measured)

`Source/GrandpaNight/GNAudioDirector.cpp:1452-1468`:

```
1452	// ⚠ THE PUDDLE IS A SUBLIMATION, NOT A FILE SET, and this is the honest
1453	// version of GDD.md:46's "собственная лужь под ногами звенит".
1454	//
1455	// There is no StandingWater set. Audio/Generated/MANIFEST.md §7 lists
1456	// WetAsphalt, WoodPlank and StandingWater as still missing, and the 18
1457	// footsteps on disk cover exactly WetConcrete / Gravel / MetalGrate. The
1458	// GDD's Phase 1 ground is wet asphalt and puddles (GDD.md:33), and Phase 2
1459	// is "всё отражается в лужах" (GDD.md:34).
1460	//
1461	// So a puddle step is the WetConcrete set with a documented wet transform:
1462	// louder, brighter, and always logged as a substitution. The alternative
1463	// readings were both rejected on purpose: adding a StandingWater enumerator
1464	// with no files behind it would make PlaySurfaceStep return false for a
1465	// perfectly ordinary park step and the failure would look like a broken
1466	// gate; and silently routing a puddle to a plain concrete step would make
1467	// the mechanic inaudible while appearing to work. The log line is what keeps
1468	// the gap visible until the asset exists.
```

Related log lines in the same file: `:1478`
`TEXT("[GNLog] surface step PUDDLE strength=%.2f surface=WetConcrete gain_db=%+.2f pitch=%.3f reason=no-StandingWater-set (MANIFEST.md 7)")`
and `:1621`
`TEXT("[GNLog] puddle splash strength=%.2f clip='%s' gain_db=%+.2f reason=no-StandingWater-set (MANIFEST.md 7)")`.
No test in `Source/GrandpaNight/Tests` references the literal `no-StandingWater-set`
(`rg -n 'no-StandingWater-set' Source` returned only the three lines in `GNAudioDirector.cpp`
— the two log lines and comment `:1757`).

### 5.2 Verified asset state (measured this session)

- `Content/Audio/SFX/` contains **6** StandingWater assets:
  `Footstep_StandingWater_01.uasset` 34 278 B, `_02` 34 470, `_03` 35 561, `_04` 34 366,
  `_05` 35 080, `_06` 36 386 — all mtime 2026-12-10 03:00, all tracked
  (`git ls-files Content/Audio/SFX/Footstep_StandingWater_01.uasset` returns a path; `git
  status --porcelain -- Content/Audio/SFX` empty). Total `Content/Audio/SFX/Footstep_*.uasset`
  = **24** (18 previous + 6, counted `ls | wc -l`).
- WAVs exist on disk: 6 under `Audio/Generated/SFX_Batch2/` (61 474–73 396 B), 6 under
  `Audio/Generated/SFX_Batch2/_master24/` (92 189–110 072 B), and the mastered copies under
  `Audio/Mastered/Generated/SFX_Batch2/` (61 474–73 396 B). `Audio/Generated/` root holds
  **18** `Footstep_*.wav` (the registered 3 surfaces × 6) — the StandingWater WAVs live in the
  `SFX_Batch2` subdirectory.
- Import receipt: `_staging/roadmap/w19_editor_receipt.md:313-346` (§8–§9):
  `W19 FOOTSTEP_IMPORT VERDICT: PASS phase=import count_before=18 standingwater_before=0
  count_after=24 standingwater_after=6` (`logs/w19_footstep_import_20261209-220004Z.log.copy:3710`)
  and verify `count=24 standingwater=6 pre_existing_changed=0`
  (`logs/w19_footstep_verify_20261209-220115Z.log.copy:3569`). ROADMAP `:544` says the same:
  "IMPORT HALF CLOSED 2026-12-09 (w19 editor pack): six `Footstep_StandingWater_01..06.uasset`
  now exist in `Content/Audio/SFX` (34 278–35 561 B) …". (ROADMAP's byte range stops at
  35 561 but `_06` measures 36 386 B — minor ROADMAP number drift, not load-bearing here.)

### 5.3 Verified code state — the set is NOT wired (so only the "missing assets" half is stale)

- `EGNSurface` (`GNAudioDirector.h:260-269`) has exactly three enumerators: `WetConcrete`
  `:264`, `Gravel` `:266`, `MetalGrate` `:268` — **no `StandingWater`**. Header doc
  `:254-259` says "Exactly the three the generator produced … WetAsphalt, WoodPlank and
  StandingWater are called out as still missing in MANIFEST.md §7 and are therefore not
  invented here."
- `GClipTable` (`GNAudioDirector.cpp:350-359`) registers exactly **18** footstep rows
  ("18 footsteps: 3 surfaces x 6 variants (MANIFEST.md §2)"), none named `Footstep_StandingWater_*`.
- `SurfaceToPrefix` (`GNAudioDirector.cpp:444-453`) switches only `WetConcrete`/`Gravel`/
  `MetalGrate`, `default: NAME_None`.
- `SurfaceTypeToFootstepSurface` (`GNAudioDirector.cpp:1863-1869`) maps only `SurfaceType1/2/3`,
  default `WetConcrete`; comment `:1840-1846` says "Three slots for three generated sets …
  the 18 files on disk cover exactly these three surfaces."
- Puddle substitution still active: `PlaySurfaceStep` `:1469-1480` (`Surface = EGNSurface::WetConcrete`,
  log `reason=no-StandingWater-set`), `PlayPuddleSplash` `:1601-1626` (log at `:1621`),
  `MakeFootstepMetaSoundParams` `:1992-2003` (substitutes `WetConcrete`).
- Tests: `GNAudioMetaSoundTests.cpp:522-534` comment says "no StandingWater set exists" and
  asserts a puddle context maps to `static_cast<int32>(EGNSurface::WetConcrete)`. There is **0**
  mention of `StandingWater` or `Puddle` in `GNAudioVolumeTests.cpp` (measured `rg` — it is
  not the file that defines/handles StandingWater; the handling is all in `GNAudioDirector.{h,cpp}`
  as above, with the puddle volume actor in `Source/GrandpaNight/Hide/GNPuddleVolume.h` per
  `GNDefendTests.cpp:63`).
- **`Audio/Generated/MANIFEST.md` itself is stale**: §7 line 211 still reads "The footstep
  matrix is 18 of the required set… Three surfaces are also missing entirely: WetAsphalt,
  WoodPlank, StandingWater", and line 210 says "Nothing is imported. `Content/` still has zero
  audio assets…". Its header line 3 says `Engine: UE 5.8.3`. So the comment's citation of
  MANIFEST §7 as current truth is doubly stale; MANIFEST §7 was not regenerated after w19.

**Verdict:** Q8's claim is confirmed — `GNAudioDirector.cpp:1455-1457` is stale as written:
- FALSE: "There is no StandingWater set" — a complete 6-file set exists on disk and in
  `Content/Audio/SFX` as imported assets.
- FALSE: "the 18 footsteps on disk cover exactly WetConcrete / Gravel / MetalGrate" — 24
  footstep assets and 24 footstep WAV files exist; the **18 registered in `GClipTable`** cover
  those three surfaces.
- TRUE and still load-bearing: the puddle path currently plays the `WetConcrete` set with a
  wet transform and logs the substitution (`:1469-1480`, `:1621`), because the `StandingWater`
  set has no `EGNSurface` enumerator, no `GClipTable` rows and no `FootstepVariants` slot.

### 5.4 Recommended exact corrected comment text for Q8 (`GNAudioDirector.cpp:1452-1468`)

Replacement block (same indentation, ready to paste; the log lines `:1478`/`:1621` are left
untouched unless the owner wants their `(MANIFEST.md 7)` suffix dropped too — no test matches
that string, but it appears in archived receipts/logs):

```cpp
	// ⚠ THE PUDDLE IS A SUBLIMATION, NOT A WIRED FILE SET, and this is the honest
	// version of GDD.md:46's "собственная лужь под ногами звенит".
	//
	// A complete StandingWater set EXISTS on disk: six
	// Footstep_StandingWater_01..06.uasset in Content/Audio/SFX (imported by the
	// w19 editor pack, 2026-12-09) and the six WAVs under
	// Audio/Generated/SFX_Batch2/. It is NOT WIRED into the director: GClipTable
	// registers only the 18 Footstep_WetConcrete / Gravel / MetalGrate ids,
	// EGNSurface has no StandingWater enumerator, and FootstepVariants has no
	// slot for it. (Audio/Generated/MANIFEST.md §7 predates the w19 import and
	// still lists StandingWater as missing and Content/ as having no audio
	// assets; do not cite it as current asset state.) The GDD's Phase 1 ground
	// is wet asphalt and puddles (GDD.md:33), and Phase 2 is "всё отражается в
	// лужах" (GDD.md:34).
	//
	// So a puddle step is the WetConcrete set with a documented wet transform:
	// louder, brighter, and always logged as a substitution. The alternative
	// readings were both rejected on purpose: adding a StandingWater enumerator
	// with no registry rows or FootstepVariants slot behind it would make
	// PlaySurfaceStep return false for a perfectly ordinary park step and the
	// failure would look like a broken gate; and silently routing a puddle to a
	// plain concrete step would make the mechanic inaudible while appearing to
	// work. The log line is what keeps the gap visible until the set is wired.
```

### 5.5 Sibling stale comments found (same Q8 claim, other locations — recommendations, not applied)

| location | current stale wording | recommended replacement (minimal) |
|---|---|---|
| `GNAudioDirector.cpp:1755-1758` | "Audio/Generated/MANIFEST.md §7 still lists StandingWater as having no files, and the wet transform's own mandatory reason=no-StandingWater-set log keeps that content gap visible rather than silent." | "The six StandingWater assets imported in w19 are not wired into EGNSurface/GClipTable, and the wet transform's own mandatory reason=no-StandingWater-set log keeps that content gap visible rather than silent." |
| `GNAudioDirector.cpp:1840-1843` | "…NOTHING for WetAsphalt, WoodPlank or StandingWater — Audio/Generated/MANIFEST.md §7 lists all three as still missing and the 18 files on disk cover exactly these three surfaces." | "…NOTHING for WetAsphalt or WoodPlank; StandingWater assets exist on disk (six, imported w19) but have no registry rows here, so the 18 registered footstep clips cover exactly these three surfaces." |
| `GNAudioDirector.cpp:1992-1994` | "…and no StandingWater set exists (MANIFEST.md §7), so a puddle step IS a WetConcrete step…" | "…and no StandingWater surface is wired (no EGNSurface enumerator or GClipTable row), so a puddle step IS a WetConcrete step…" |
| `GNAudioDirector.h:254-259` | "…Exactly the three the generator produced … StandingWater are called out as still missing in MANIFEST.md §7 and are therefore not invented here." | "Exactly the three surface sets registered in GClipTable. WetAsphalt and WoodPlank have no files; six StandingWater assets exist in Content/Audio/SFX since w19 but are not wired here — no enumerator without registry rows and a FootstepVariants slot." |
| `GNAudioDirector.h:489-497` | "⚠ NO StandingWater FILE SET EXISTS. Audio/Generated/MANIFEST.md §7 lists WetAsphalt, WoodPlank and StandingWater as still missing, and the 18 footsteps on disk cover exactly 3 surfaces." | "⚠ NO StandingWater SET IS WIRED. Six Footstep_StandingWater_01..06 assets exist in Content/Audio/SFX since w19 (and six WAVs in Audio/Generated/SFX_Batch2), but EGNSurface/GClipTable/FootstepVariants have no slot for them, and the 18 registered footsteps cover 3 surfaces." |
| `GNAudioDirector.h:777-782` | "…Only the three surfaces with files behind them get slots: WetAsphalt, WoodPlank and StandingWater are listed as still missing in Audio/Generated/MANIFEST.md §7 and are NOT given enumerators…" | "…Only the three surfaces wired into GClipTable get slots: WetAsphalt and WoodPlank have no files, and StandingWater exists on disk (six w19 assets) but is NOT given an enumerator until registry rows and a variant slot exist…" |
| `Tests/GNAudioMetaSoundTests.cpp:522-526` | "…because no StandingWater set exists and PlaySurfaceStep's wet transform plays the concrete pool (MANIFEST.md §7)." | "…because no StandingWater surface is wired (no EGNSurface enumerator or GClipTable row) and PlaySurfaceStep's wet transform plays the concrete pool." |

Log strings `GNAudioDirector.cpp:1478`/`:1621` (`reason=no-StandingWater-set (MANIFEST.md 7)`):
the token `no-StandingWater-set` is still semantically accurate (the set is not wired); only
`(MANIFEST.md 7)` is stale. No test in `Source` matches either literal (measured), so changing
the suffix is safe for tests but would change log text used in earlier receipts — owner call;
minimal fix is comments only.

---

## 6. Exact patch draft (code snippets only — NOT applied)

### 6.1 Minimal residual fix — sweep `CarouselVoice` in `HandleWorldCleanup`

File `Source/GrandpaNight/GNAudioDirector.cpp`, function `HandleWorldCleanup`
(current `:778-800`). One line added at the end of the sweep:

```diff
@@ -796,6 +796,7 @@ void UGNAudioDirector::HandleWorldCleanup(UWorld* World, bool /*bSessionEnded*/, bool /*bCleanupResources*/)
 	for (FGNDirectorVoice& Voice : OneShots)
 	{
 		DestroyIfInWorld(Voice);
 	}
 	DestroyIfInWorld(MusicChannel.Incoming);
 	DestroyIfInWorld(MusicChannel.Outgoing);
+	DestroyIfInWorld(CarouselVoice);
 }
```

Why this is sufficient and minimal:
- All four voice containers (`BedChannels` `h:1721`, `OneShots` `h:1724`, `MusicChannel`
  `h:1733`, `CarouselVoice` `h:1743`) are then swept; the only two component-creating sites
  (`:2244`, `:3210`) assign to a voice passed from one of those containers.
- `DestroyIfInWorld` already filters by `Component->GetWorld() == World` (`:782`), so a PIE or
  multi-world cleanup does not touch another world's carousel voice.
- Idempotent: `DestroyVoice` nulls `Voice.Component` (`:3092`), so a second cleanup or
  `Deinitialize` after the handler is a no-op (and `Deinitialize` removes the handler `:745-749`).

Companion stale-comment fixes (same patch set, optional but recommended):

```diff
@@ GNAudioDirector.cpp:681-685 (comment above the subscription)
-	// D2: hook world cleanup before any voice exists. Pooled components are
-	// outered to the world they play in (StartClipOnVoice, :2213) and nothing
-	// else unregisters them on a LEVEL TRAVEL: UEngine::LoadMap tears the world
+	// D2: hook world cleanup before any voice exists. Pooled components are
+	// outered to the world they play in (StartClipOnVoice, :3210, and
+	// StartMetaSoundOnVoice, :2244) and nothing else unregisters them on a
+	// LEVEL TRAVEL: UEngine::LoadMap tears the world
@@ GNAudioDirector.cpp:3074
-		// per step. Teardown is DestroyVoice's job, and Deinitialize is the only
-		// caller.
+		// per step. Teardown is DestroyVoice's job: Deinitialize and
+		// HandleWorldCleanup are the only callers.
@@ GNAudioDirector.h:1371-1375
-	 * Full teardown: Stop, DestroyComponent, drop both UObject references.
-	 * Only Deinitialize() calls this — it is the one place where a pooled
-	 * component must actually go away.
+	 * Full teardown: Stop, DestroyComponent, drop both UObject references.
+	 * Called by Deinitialize() and by HandleWorldCleanup() (the world-cleanup
+	 * path for a level travel, which never runs Deinitialize).
@@ GNAudioDirector.h:1606-1614 (inside HandleWorldCleanup's doc comment)
-	 * WHY THIS EXISTS. A pooled UAudioComponent is outered to the world it was
-	 * created in and registered into that world, with no owning actor
-	 * (GNAudioDirector.cpp:2213/:2223), and the ring is swept only in
-	 * Deinitialize — which a LEVEL TRAVEL never runs: ...
+	 * WHY THIS EXISTS. A pooled UAudioComponent is outered to the world it was
+	 * created in and registered into that world, with no owning actor
+	 * (GNAudioDirector.cpp:3210/:3220; meta path :2244/:2250), and the ring is
+	 * swept only in Deinitialize — which a LEVEL TRAVEL never runs: ...
```

### 6.2 Test additions (exact shape, not applied)

File `Source/GrandpaNight/Tests/GNAudioWorldCleanupTests.cpp`, in
`FGNAudioPoolDoesNotSurviveWorldCleanupTest::RunTest`, after the three `PlayOneShot` calls and
before `CollectComponentsOuteredTo` (`:247-264`):

```cpp
	// A carousel cue lives on its own FGNDirectorVoice (CarouselVoice,
	// GNAudioDirector.h:1743), created lazily by StartClipOnVoice on the same
	// world-outered path (:3210). It is NOT in OneShots, and HandleWorldCleanup
	// must sweep it too (sabotage: delete the DestroyIfInWorld(CarouselVoice)
	// line -> this test's decisive count becomes 1).
	if (!TestTrue(
		TEXT("premise: PlayCarouselCue('Carousel_SpinUp') starts the carousel voice"),
		Director->PlayCarouselCue(FName(TEXT("Carousel_SpinUp")), FVector(1200.0, -800.0, 150.0))))
	{
		return false;
	}
```

- The existing census helper collects it by `GetOuter() == TestWorld.World` (`:190-200`); the
  existing premise loop (`:280-303`) requires it registered (and render-state where
  `CanEverRender()`); the decisive assertion (`:342-346`) then requires `StillRegistered == 0`.
  Under the current tree without §6.1 this addition makes `StillRegistered == 1` (the
  carousel component), so the sabotage is automatic and the message names the count.
- `GNAudioCarouselTests.cpp:420-421` calls the same `PlayCarouselCue` overload in the same
  headless `FGNTestWorld` fixture with defaults for the remaining parameters and expects
  `true`; `Audio/Generated/Carousel_SpinUp.wav` is tracked in `29ec890`.

Optional world-isolation regression (design sketch — needs a second world in the fixture;
feasibility UNVERIFIED in this audit):

```cpp
	// After the single-world assertions: a cleanup broadcast for a DIFFERENT
	// world must NOT unregister the director's components in TestWorld.World.
	// (Create/resolve a second UWorld; broadcast OnWorldCleanup.Broadcast(Other,
	// false, true); assert CountRegisteredOuteredTo(TestWorld.World) unchanged
	// and every saved weak ptr still IsRegistered()).
```

Also recommended: update the test header comment (`:1-15`) to say the fixture now covers both
one-shot and carousel voices; and optionally add a bed/music start before the census so the
handler's `BedChannels`/`MusicChannel` branches are exercised by the test too.

### 6.3 Alternative shapes considered (and why not recommended now)

- **Outer the components to the subsystem (`NewObject<UAudioComponent>(this)`)**: does not
  move the registration timeline — at `World.cpp:6496` the component would still be
  `IsRegistered()` against `World` if `RegisterComponentWithWorld(World)` was called; and it
  breaks `SyncMixWorld`'s documented lifetime contract (`GNAudioDirector.cpp:4088-4093`,
  `w20_d2_prep.md:73-87`). Rejected in `w20_d2_prep.md:117-122`.
- **Destroy in `Deinitialize`/`EndPlay`/`BeginDestroy`**: `UGameInstanceSubsystem` has no
  `EndPlay`; `Deinitialize` is only called from `UGameInstance::Shutdown`
  (`GameInstance.cpp:167`), not on travel; `BeginDestroy` is process/GC lifetime, far too late
  for `World.cpp:6496`. `FWorldDelegates::OnWorldCleanup` is the only hook with the required
  placement (`World.cpp:6326` before `:6496`).

### 6.4 Docs/register corrections suggested (not owned by this lane; NOT applied)

- `docs/ROADMAP.md:705`: replace `D2 OPEN product defect — 20 audio components outered to the
  World survive CleanupWorld (GNAudioDirector.cpp:2213, no fix attempted, :162-165)` with
  e.g. `D2 FIXED IN SOURCE 2026-12-08 (29ec890: FWorldDelegates::OnWorldCleanup handler
  HandleWorldCleanup destroys pooled voices before ValidateComponentsRegistration;
  test GrandpaNight.Audio.PoolDoesNotSurviveWorldCleanup green in both populations,
  sabotage-proven; packaged runtime closure UNVERIFIED). Residual: HandleWorldCleanup does
  not sweep CarouselVoice — see _staging/roadmap/w24/audits/gap13_d2_q8.md §3.2/§6.1. The
  triage's 20 are 20 ensure bundle events (6–50 components each), not 20 components.`
- `docs/ROADMAP.md:707`: `GAP-13 is triaged with one open product defect (D2).` → `GAP-13 is
  triaged; D2's fix landed in 29ec890, with a residual CarouselVoice sweep gap recorded in
  _staging/roadmap/w24/audits/gap13_d2_q8.md.`
- `docs/ROADMAP.md:792`: same correction of `D2 OPEN product defect (... no fix)`.
- `_staging/roadmap/ensure_triage_2026-12-08.md:162-165` ("No fix has been attempted") and
  `:380-381` ("still live in source … no fix") should get a dated addendum pointing to
  `29ec890` and the L7 audit; triage is a historical report so do not rewrite its body, append
  a status note.
- Q8 row `docs/ROADMAP.md:544` can note the corrected comment text once applied and that
  ROADMAP's byte range should include `_06` = 36 386 B if re-measured.

---

## 7. Risks / edge cases

| # | case | analysis (with citations) | status |
|---|---|---|---|
| 1 | **Packaged build** | `ValidateComponentsRegistration` body is `#if !WITH_EDITOR` (`World.cpp:6248`), so the ensure actually fires in packaged/Development builds (triage `:62` exe `GrandpaNight` / Development), while the editor suite can never see it. The fix (subscription + handler) is compiled into the subsystem for all builds and `OnWorldCleanup.Broadcast` (`World.cpp:6326`) precedes `ValidateComponentsRegistration` (`:6496`) in non-editor builds too. | Fix present at HEAD; **packaged run after `29ec890` UNVERIFIED** in this lane (no post-fix packaged Development cleanup log searched/found) |
| 2 | **PIE** | `OnWorldCleanup` fires when a PIE world cleans up; handler's `Component->GetWorld() == World` filter (`GNAudioDirector.cpp:782`) means a PIE world cleanup does not silence voices living in another world. Each PIE instance normally has its own `UGameInstance`/subsystem; a shared subsystem would still be safe by the filter. | Code-level sound; multi-PIE runtime not measured |
| 3 | **Multiple worlds** | Same filter. Caveat: the test fixture has a single world, so removing the filter would not turn the current test red — the isolation property is untested (§4.4 gap 2). `SyncMixWorld` resolves one world (`GameInstance->GetWorld()`), and no code path creates a component in a non-current world (`StartClipOnVoice` resolves `World` then `NewObject(World)` `:3108`/`:3210`). | Filter present; isolation test missing |
| 4 | **`SyncMixWorld` drops pointers without destroy** | `SyncMixWorld` (`:4069-4124`) resets every voice struct (including `CarouselVoice` `:4105`) when the resolved world changes, without calling `DestroyVoice`. Normal `UEngine::LoadMap` calls old-world `CleanupWorld()` (`UnrealEngine.cpp:15674`) before the new world exists, so `HandleWorldCleanup` runs first and nulls `Component`. If any path (e.g. PIE/seamless travel/world swap) lets a new-world tick or play reach `SyncMixWorld` **before** the old world's cleanup broadcast, the pointers would be forgotten while the components are still registered → the handler could not find them → ensure could still fire. | **UNVERIFIED** ordering hazard; leave `SyncMixWorld` behavior as-is unless measured (touching half-destroyed worlds during travel is the documented risk, `:4088-4093`) |
| 5 | **GC / dangling pointers** | `Voice.Component` is a `UPROPERTY(Transient)` inside `FGNDirectorVoice` (`GNAudioDirector.h:515`); `DestroyVoice` calls `DestroyComponent()` (marks garbage, `ActorComponent.cpp:2207` per `w20_d2_prep.md:52-53`) then sets `Component = nullptr` (`:3092`) and `Wave = nullptr` (`:3097`). The handler iterates voices by reference; after `DestroyComponent` it never touches the old component again. Tests hold `TWeakObjectPtr` for the same reason (`GNAudioWorldCleanupTests.cpp:46-50`). No raw component pointer is retained elsewhere in the director (`w20_d2_prep.md:91-97`). | Sound |
| 6 | **Carousel voice omission** | §3.2 — `HandleWorldCleanup` misses `CarouselVoice`; fix is one line (§6.1) plus test (§6.2). | **Concrete residual defect (open in source)** |
| 7 | **Double cleanup / Deinitialize after handler** | Handler sweeps and nulls voices; `Deinitialize` (`:707-752`) calls `DestroyVoice` on null components (no-op guard `if (UAudioComponent* Component = Voice.Component.Get())` `:3087`) and removes the delegate handle (`:745-749`). Subscription guarded by `WorldCleanupHandle.IsValid()` (`:688`) and done in `Initialize`, never constructor (CDO must register nothing, `:686-687`). | Sound |
| 8 | **`bSessionEnded` / `bCleanupResources` ignored** | Handler signature `void(UWorld*, bool, bool)` ignores the flags (`:754`); `OnWorldCleanup` fires in cleanup regardless. `bCleanupResources=false` cleanup still runs the validator (`World.cpp:6496` is unconditional), so destroying voices on any world cleanup is correct. | Sound |
| 9 | **Audio thread / live device during cleanup** | `DestroyVoice` calls `Stop()` then `DestroyComponent()` from the game thread inside the cleanup broadcast while the audio device may be live. The editor suite runs with audio and is green; the packaged live-device teardown is not separately instrumented. | Residual **UNVERIFIED** (matches `w20_d2_prep.md:212`) |
| 10 | **`HandleWorldCleanup` on unrelated/null world** | Null-world guard `:756-761`; unrelated world: lambda's `GetWorld() == World` misses all voices, nothing is destroyed. | Sound |
| 11 | **Lazy rebuild after cleanup** | Config comments on the fix: destroying the pool is safe because every play path treats a stale/null `Component` as dead and `StartClipOnVoice`/`StartMetaSoundOnVoice` create a new component on `if (!Voice.Component)` (`:3208-3221`, `:2242-2251`). Test asserts a post-cleanup `PlayOneShot` succeeds and creates a fresh registered component (`GNAudioWorldCleanupTests.cpp:356-368`). | Proven in suite |
| 12 | **Test cannot see engine validator** | `World.cpp:6248` compiles the validator body out under `WITH_EDITOR`, so the test duplicates the predicate (`GNAudioWorldCleanupTests.cpp:40-44`); a future "cleanup" that changes the engine predicate would not be caught automatically. | Accepted, documented in test |

---

## 8. UNVERIFIED / out of scope

- No packaged (non-editor) Development run after `29ec890` was measured in this lane to confirm
  the D2 ensure is absent from real world teardown — **UNVERIFIED**. The only evidence here is
  the editor-suite predicate test + sabotage logs, and the engine source timeline.
- Multi-world/PIE isolation of `HandleWorldCleanup` and the `SyncMixWorld`-before-cleanup
  ordering hazard are **UNVERIFIED** (code-read only).
- Whether a carousel cue is playing at the real park teardown moment (so the residual
  `CarouselVoice` leak would actually have fired in a packaged run) is **UNVERIFIED**; the
  code path is reachable via `PlayCarouselCue` (`GNAudioPlayMap` rows), but no post-w20
  packaged teardown log exists in this lane's measurement.
- No build, lint, editor, or test run was performed by this lane (read-only audit). Line
  numbers are as of HEAD `b8efc36`; w24's working-tree diff shifts only comments after
  `:3622`, so all cited code lines up to `:3210` are unaffected, and `:3690+` lines could
  shift by 0 (same line count).
