# ARCHITECTURE — Night with Grandpa (UE 5.8.3)

> **Owner:** Agent 7 (architecture lane), 2026-09-25. **Writes:** `Research/` only.
> **What was read:** all 17 files of `Source\GrandpaNight\`, the `.uproject`, all 5 live
> `Config\*.ini`, `BUILD_REPORT.md`, all 9 `Plugins\*\ *.uplugin` + their shipped `Source\`
> trees, and the file roster of `Art\`, `Audio\`, `Content\`.
> **What was NOT run:** UBT, UnrealEditor.exe, Blender, REAPER, llama-server, ask-eyes.ps1.
> `Source\`, `Config\`, `Content\`, `Audio\`, the `.uproject`, `README.md`, `AGENTS.md`,
> `GDD.md` and `BUILD_REPORT.md` were read, never written.
>
> **Citation rule.** Every architectural claim carries `file:line`. Claims I could not read
> off disk are marked `UNVERIFIED` — never inferred from a report. Claims inherited from a
> prior report were **re-verified against the code**; where the report was wrong, §4 says so.
>
> **Engine of record:** UE **5.8.3**, CL **58210709**, branch `++UE5+Release-5.8`,
> `C:\Users\Ignat\UE5.8\UE_5.8` (`Engine/Build/Build.version`, quoted in
> `BUILD_REPORT.md:15-29`). Every doc that says 5.8.2 is describing the *previous* engine.

---

## 1. Module map

One module: `GrandpaNight` (`Source/GrandpaNight/GrandpaNight.Build.cs:6`). Runtime,
`LoadingPhase: Default` (`NightWithGrandpa.uproject:6-15`). `bAllowLTCG = true` in both
`Target.cs` files → `/GL` compile + `/LTCG` link (`BUILD_REPORT.md:56`, `:177-217`).

### 1.1 The eight classes

| # | Class | File | Responsibility (one line) | Depends on |
|---|---|---|---|---|
| 1 | `AGrandpaNightGameMode` | `GrandpaNightGameMode.h/.cpp` | Owns the night clock, spawns the threat, brokers every player↔threat interaction, ends the night | `AGNCharacter`, `AGNThreat`, `UNavigationSystemV1`, `UGameplayStatics` |
| 2 | `AGNCharacter` | `Character/GNCharacter.h/.cpp` | The player: first-person camera, flashlight, listen, crouch, chase-only sprint, footstep noise emission | `UEnhancedInputComponent`, `UEnhancedInputLocalPlayerSubsystem`, `UAISense_Hearing`, `AGrandpaNightGameMode` |
| 3 | `AGNThreat` | `GNThreat.h/.cpp` | Grandpa: hearing-only AI perception, 5-state machine, flashlight dilemma, movement | `UAIPerceptionComponent`, `UAISenseConfig_Hearing`, `AAIController`, `AGrandpaNightGameMode`, `AGNCharacter` |
| 4 | `UGNVoiceSubsystem` | `GNVoiceSubsystem.h/.cpp` | `UTickableWorldSubsystem`: streams 44 XTTS WAVs off disk as procedural PCM, drives subtitle text/timing, RU/EN switching | `USoundWaveProcedural`, `UAudioComponent`, `FFileHelper`, `FJsonSerializer`, `AGNCharacter` |
| 5 | `UGNGameUserSettings` | `GNGameUserSettings.h/.cpp` | Persists + applies GI/reflection/shadow/AA/HDR choices through cvars; probes plugin cvars before writing | `UGameUserSettings`, `IConsoleManager` (runtime), `FPlatformMisc` HDR API |
| 6 | `FGNVoiceLine` / `EGNVoiceLineId` / `EGNAudioLanguage` | `GNVoiceSubsystem.h:18-65` | Data shapes for one dialogue line, its 22 trigger ids, and the language selector | — |
| 7 | `EGNThreatState` / `EGNSceneId` / `EGNProximity` | `GNGameTypes.h:9,20,30` | Three shared enums | — |
| 8 | `FGrandpaNight` module impl | `GrandpaNight.h/.cpp` (2 files, 80 B + 196 B) | Module boilerplate; carries the `IMPLEMENT_PRIMARY_GAME_MODULE` | — |

### 1.2 Module dependencies (`GrandpaNight.Build.cs:12-32`)

- **Public:** `Core`, `CoreUObject`, `Engine`, `InputCore`, `EnhancedInput`, `AIModule`,
  `NavigationSystem`, `UMG`, `Niagara`.
- **Private:** `AudioMixer`, `GameplayTasks`, `Json`.
- `UMG` is a **public** dependency but nothing in `Source\` includes a UMG header — the one
  UMG-shaped thing, `UGNSubtitleWidget`, has no definition at all (§4.6).

### 1.3 File inventory (17 files, all read)

| File | Bytes | Lines | Modified |
|---|---|---|---|
| `GrandpaNight.Build.cs` | 843 | 34 | 13.09 |
| `GrandpaNight.h` | 80 | 6 | 13.09 |
| `GrandpaNight.cpp` | 196 | 7 | 13.09 |
| `GrandpaNight.Target.cs` | 450 | — | 13.09 |
| `GrandpaNightEditor.Target.cs` | 510 | — | 13.09 |
| `GNGameTypes.h` | 1 178 | 35 | 25.09 22:04 |
| `GNVoiceSubsystem.h` | 5 135 | 167 | 13.09 18:10 |
| `GNVoiceSubsystem.cpp` | 12 254 | 391 | 13.09 18:13 |
| `GNGameUserSettings.h` | 14 274 | 322 | 25.09 21:54 |
| `GNGameUserSettings.cpp` | 27 460 | 678 | 25.09 22:55 |
| `GNCharacter.h` | 8 618 | 232 | 25.09 22:05 |
| `Character/GNCharacter.cpp` | 11 487 | 379 | 25.09 22:06 |
| `GNThreat.h` | 6 864 | 180 | 25.09 22:04 |
| `GNThreat.cpp` | 11 351 | 419 | 25.09 22:04 |
| `GrandpaNightGameMode.h` | 3 558 | 109 | 25.09 22:05 |
| `GrandpaNightGameMode.cpp` | 3 040 | 130 | 25.09 22:05 |

**✅ THE 25.09 EVENING SOURCE **IS** COMPILED AND **IS** RUNNING — corrected 23:57.**

`BUILD_REPORT.md:97-138` §1.1a says *"seven of ten source files are uncompiled, the DLL is
40 minutes stale."* **That was true at 22:07 and it stopped being true at 22:56.** A rebuild
ran and succeeded:

| Field | Value |
|---|---|
| `Binaries\Win64\UnrealEditor-GrandpaNight.dll` | **515 072 B** @ **25.09 22:56:36** (was 459 264 B @ 21:25:39) |
| `UnrealEditor-GrandpaNight.pdb` | 69 005 312 B @ 22:56:36 |
| `GrandpaNightEditor.target` | 994 284 B @ 22:56:50 (was 982 560 B) — UBT only writes this on success |
| `UnrealEditor.modules` | 102 B @ 22:56:50 |
| Newest source file | `GNGameUserSettings.cpp` @ **22:55:14** |
| Source files newer than the DLL | **none** — the DLL post-dates every file in `Source\` |
| The running editor loads it | `Saved\Logs\NightWithGrandpa.log:2031` — `LogModuleManager: InternalLoadLibrary: 'GrandpaNight' ('E:/GNight/Binaries/Win64/UnrealEditor-GrandpaNight.dll')` |
| PIE has run with it | **4 sessions** on the new module: `log:3468` (18:46:21), `:3782` (18:54:43), `:3874` (18:55:24), `:4021` (18:56:22), each `Creating play world package: /Game/GrandpaNight/Maps/UEDPIE_0_L_ParkNight` |

**So the controls, the chase-sprint block, the BUG-T1/T2/T3 AI fixes, the navmesh snap and
`UGNGameUserSettings` are all compiled, loaded and PIE-exercised.** `BUILD_REPORT.md:833`'s
"highest-value single check outstanding" is **closed** — the 22:0x snapshot compiles.

⚠ What the 4 PIE sessions do **not** establish: whether the controls moved the pawn, whether
the AI fixes fired, or whether `UGNGameUserSettings` applied. A PIE session that starts is
not a PIE session that was observed. `log:3342` and `:3383` do show
`GetObjectProperties on ...PersistentLevel.BP_Threat_C_` warnings, so `BP_Threat` was
touched, but nothing in the log records a gameplay assertion. Treat "it runs" as proven and
"it behaves" as `UNVERIFIED`.

---

## 2. Call graph at the level that matters

### 2.1 Who calls `SetState`

`AGNThreat::SetState` is **`private`** (`GNThreat.h:150`) — Blueprint cannot call it. All
seven call sites are in `GNThreat.cpp`:

| Caller | Line | Trigger |
|---|---|---|
| `BeginPlay` | `GNThreat.cpp:49` | initial `Wander` |
| `OnPerceptionUpdated` | `GNThreat.cpp:169` | a stimulus was sensed while `Wander` |
| `OnPerceptionUpdated` | `GNThreat.cpp:173` | sensed while `Retreat` past half the dormancy |
| `TransitionCheck` | `GNThreat.cpp:347` | **lethal** flashlight (in beam + inside lethal range) → `Attack` |
| `TransitionCheck` | `GNThreat.cpp:353` | beam held ≥ `FlashlightScareTime` → `Retreat` |
| `TransitionCheck` | `GNThreat.cpp:371` | proximity ≤ `AttackDistance` → `Attack` |
| `TransitionCheck` | `GNThreat.cpp:390,397,404,412` | duration timeouts: `Stalk`→`Wander`, `Stalk`→`Charge`, `Charge`→`Wander`, `Retreat`→`Wander` |

### 2.2 Who fires `OnStateChanged`

One place: `GNThreat.cpp:151`, at the **tail** of `SetState`, after the switch and after the
GameMode notification. `BlueprintImplementableEvent` (`GNThreat.h:132-133`), so the
implementation lives in `BP_Threat.uasset` (77 622 B, 25.09 23:00). **The 3 BP
`BlueprintImplementableEvent`s in this class — `OnStateChanged`, `OnAttackLunge`,
`OnScaredOff` — are the only animation/audio hook the AI has**, and all three are fired
unconditionally from C++ with no guard, so a `BP_Threat` that implements none of them
loses the entire attack and scare presentation.

Siblings fired the same way: `OnAttackLunge()` `GNThreat.cpp:133` (inside the `Attack` case,
*before* the GameMode is told), `OnScaredOff()` `GNThreat.cpp:142`.

### 2.3 How the GameMode drives the night clock and spawns the threat

```
AGameModeBase::BeginPlay
  └─ AGrandpaNightGameMode::BeginPlay            GrandpaNightGameMode.cpp:18
       ├─ PlayerCharacter = Cast<AGNCharacter>(UGameplayStatics::GetPlayerCharacter(this,0))   :22
       └─ SpawnThreat()                                                                             :23
            ├─ if (!ThreatClass) return;                        :28-32   ← silent night, no log
            ├─ NavSys->ProjectPointToNavigation(ThreatSpawnLocation, …, ThreatSpawnNavSnapRadius)  :39-46
            └─ GetWorld()->SpawnActor<AGNThreat>(ThreatClass, SpawnLocation, …)                    :50
                 └─ Threat->SetGameMode(this)                                                        :53
```

The clock is a pure accumulator, not a timer (`GrandpaNightGameMode.cpp:57-74`):

```
Tick  →  if (bNightOver || bNotifiedDeath) return;                        :61-64
      →  CurrentGameHour += DeltaSeconds / RealSecondsPerGameHour;         :67
      →  CheckHourBoundary();                                             :68  → OnGameHourPassed(Hour)   :82
      →  if (CurrentGameHour >= 6.0f) FinishNight(true);                  :70-73
```

`RealSecondsPerGameHour = 60.0` (`GrandpaNightGameMode.h:33`) → **a night is 6 real minutes.**
`FinishNight` (`:113-129`) sets `bNightOver`, calls `Threat->SetThreatEnabled(false)`
(`GNThreat.cpp:76-104` → hidden, collision off, **tick off**, perception deactivated, AI move
paused) and then fires exactly one of `OnNightSurvived()` / `OnNightFailed()`.

**Nothing in C++ ever calls `SetChaseActive`** — the chase gate is Blueprint-only
(`GNCharacter.h:93-94`, 1 hit in the whole module, the declaration). This is the seam the
Tower spec's CHASE_2 and the Level Blueprint have to reach.

### 2.4 How `GNVoiceSubsystem` gets pumped

It needs **no pump from anyone.** `UGNVoiceSubsystem` derives from
`UTickableWorldSubsystem` (`GNVoiceSubsystem.h:73`) and the engine ticks it:

```
Engine tickable-subsystem collector
  └─ UGNVoiceSubsystem::Tick          GNVoiceSubsystem.cpp:144
       └─ TickVoice(DeltaTime)        GNVoiceSubsystem.cpp:147 → :371
            ├─ if (ActiveIndex == INDEX_NONE) return;          :373-376
            ├─ LineTimer -= DeltaTime;                          :378
            ├─ if (LineTimer <= 0) { StopActive(); OnLineFinished.Broadcast(FinishedId); }   :379-384
            └─ if (ActiveAudio && !IsPlaying() && LineTimer < 0.05f) StopActive();           :387-390
```

`TickVoice` never calls `EnsureSubtitleWidget()` — that function is dead (§4.5).
**The only thing that can start voice is a Blueprint or C++ caller of `PlayVoiceLine`**, and
nothing in `Source\` calls it. It is `BlueprintCallable` (`GNVoiceSubsystem.h:102-103`), so
`BP_Threat`, the GameMode BP or a level BP is expected to.

`Initialize` (`:126-137`) reads the language from `Saved/GNVoice.ini` `[Audio] Language`;
`SetLanguage` (`:150-171`) writes it back and **restarts a mid-playback line in the new
language** rather than switching (`:163-170`).

---

## 3. The event/data flow of one night

Read top to bottom. `⚠ BROKEN` marks a link I verified is unwired in the current source.
Everything else is wired. (An earlier draft of this diagram carried a `⚠ STALE` marker for
"implemented but not in the loaded binary" — that marker is **retired**: a rebuild at
25.09 22:56:36 put all of it in the running editor. See §1.3.)

```
 ┌─ BOOT ─────────────────────────────────────────────────────────────────────────
 │ 1. Engine reads Config layer (§7) → cvar registry populated
 │ 2. [/Script/Engine.Engine] GameUserSettingsClassName
 │       = /Script/GrandpaNight.GNGameUserSettings      DefaultEngine.ini:384
 │    → engine instantiates UGNGameUserSettings          ✅ WIRED
 │       (was unregistered until 25.09; every UPROPERTY(Config) and
 │        ApplyNonResolutionSettings() was dead before that — BUILD_REPORT.md:456-464)
 │ 3. World subsystems construct → UGNVoiceSubsystem::Initialize  :126
 │       reads Saved/GNVoice.ini                            ✅ WIRED
 │
 ├─ LEVEL LOAD ─────────────────────────────────────────────────────────────────
 │ 4. GameDefaultMap = /Game/GrandpaNight/Maps/L_ParkNight   DefaultEngine.ini:2
 │    GlobalDefaultGameMode = GrandpaNightGameMode            DefaultEngine.ini:4
 │
 ├─ GameMode::BeginPlay ────────────────────────────────────────────────────────
 │ 5. AGrandpaNightGameMode::BeginPlay                  GameMode.cpp:18
 │    ├─ cache PlayerCharacter                                 :22   ✅
 │    └─ SpawnThreat()                                        :23   ✅
 │         └─ navmesh-project + SpawnActor + SetGameMode      :38-54
 │              ⚠ BROKEN-ish: if ThreatClass is null it returns SILENTLY (:28-32).
 │                 No log line, no BP event. A level with no BP_Threat set looks
 │                 identical to a working night from the outside.
 │         └─ AGNThreat::BeginPlay                      GNThreat.cpp:44
 │              ├─ SpawnAnchor = GetActorLocation()                 :48
 │              ├─ SetState(Wander)                                  :49
 │              └─ IsAlreadyBound-guarded OnTargetPerceptionUpdated  :54-57
 │
 ├─ CHARACTER::BeginPlay ──────────────────────────────────────────────────────
 │ 6. AGNCharacter::BeginPlay                       GNCharacter.cpp:55
 │    └─ if (!DefaultMappingContext) build a TRANSIENT IMC + 6 IAs :62-98
 │         Move/Look(Axis2D) Flashlight/Listen/Crouch/Sprint(Boolean)
 │         WASD+Arrows :80-86 | Mouse2D/X/Y :87-89 | F :90 | LCtrl :91 | C :92 | LShift :95
 │    └─ Subsystem->AddMappingContext(DefaultMappingContext, 0)          :105
 │       ✅ WIRED — controls work with ZERO IMC_*/IA_* assets.
 │       ✅ COMPILED AND PIE-RUN: DLL 22:56:36, newer than all source; 4 PIE sessions.
 │
 ├─ THREAT HUNT ───────────────────────────────────────────────────────────────
 │ 7. Player walks >40 cm/s, every 120 cm:
 │      EmitFootstepNoise()                          GNCharacter.cpp:327-349
 │        loudness = 0.55 (×0.45 crouched) × 3.0 if bSprintActive
 │        → UAISense_Hearing::ReportNoiseEvent(World, Loc, Loudness, this)     :348
 │        → OnFootstepTaken(IsCrouched())  [BP event]                          :125
 │ 8. AGNThreat::OnPerceptionUpdated                 GNThreat.cpp:154-176
 │      ✅ reads StimulusLocation → LastKnownNoiseLocation                    :163
 │      ⚠ BROKEN  LastNoiseLoudness = 1.0f  HARDCODED                          :164
 │         → StalkHearingThreshold / ChargeHearingThreshold are NEVER READ (§4.4)
 │      → Wander→Stalk  :169  |  Retreat(>half dormant)→Stalk  :173
 │ 9. Tick → UpdateMovement (per state) → TransitionCheck      :191-204
 │    UpdateMovement: Wander random point :232 | Stalk → LastKnownNoiseLocation
 │    with StalkAcceptanceRadius :238 | Charge → player, AttackDistance :244 |
 │    Retreat → FindRetreatDestination :260 → :272-304 (3-scale ladder, reject
 │    if projection travelled > RetreatNavSnapRadius :296)
 │10. TransitionCheck                       GNThreat.cpp:306-419
 │      ⚠ BROKEN  needs Player; returns if !Player || Player->IsDead()      :309
 │    flashlight ON:
 │      bInBeam = Dot(Forward, ToGrandpa_3D) > 0.925 && Dist < Range        :330-332
 │      bLethal  = Dist <= 900 && |ΔZ| <= 900                              :341-342
 │        bLethal        → Attack                                          :347
 │        exposure≥1.2s → Retreat                                         :353
 │    Dist <= AttackDistance(220) → Attack                                 :368-371
 │    state timeouts → Wander / Charge / Wander / Wander   :390,397,404,412
 │11. SetState tail  GNThreat.cpp:146-151
 │      GM->NotifyThreatStateChanged(NewState)                               :148
 │        → AGrandpaNightGameMode::NotifyThreatStateChanged  GameMode.cpp:108
 │          → OnThreatStateChanged(NewState)   [BP event, GameMode.h:58-59] :110
 │      OnStateChanged(NewState)              [BP event, GNThreat.h:132]     :151
 │
 ├─ DEATH ─────────────────────────────────────────────────────────────────────
 │12. SetState(Attack) case  GNThreat.cpp:130-138
 │      StopMovementImmediately()                                             :132
 │      OnAttackLunge()  [BP event]                                          :133
 │      GM->NotifyPlayerDied()                                                :136
 │        → NotifyPlayerDied  GameMode.cpp:99-106 → FinishNight(false) :105
 │          → Threat->SetThreatEnabled(false)                               :119
 │          → OnNightFailed()  [BP event]                              GameMode.h:61-62
 │      ⚠ BROKEN  the PLAYER is never told. See §4.1 — this is the worst
 │         unwired link in the module.
 │
 ├─ CLOCK WIN ────────────────────────────────────────────────────────────────
 │13. CurrentGameHour >= 6.0 → FinishNight(true)   GameMode.cpp:70-73
 │      → OnNightSurvived()  [BP event]                              GameMode.h:58-59
 │
 └─ VOICE LAYER ───────────────────────────────────────────────────────────────
14. [BP calls] PlayVoiceLine(EGNVoiceLineId)             GNVoiceSubsystem.cpp:252
      if (!bManifestLoaded) LoadVoiceManifest()  ← lazy                        :254  ✅ WIRED
      Load <proj>/Audio/Voice/<key>_ru|_en.wav off disk                        :277-287
      NewObject<USoundWaveProcedural>, QueueAudio(PCM)                        :291-298
      UAudioComponent on the Pawn, 2D, bIsUISound, Play(0)              :301-314
      LineTimer = DurationRu|DurationEn from subtitles.json                    :316
15. Tick → TickVoice decrements LineTimer, broadcasts OnLineFinished  :378-384
    ⚠ BROKEN  OnLineFinished has NO subscriber in Source\.  The manifest is loaded
       lazily, so nothing about subtitles/UI has ever been driven by this chain.
```

### 3.1 What the AI actually has to work with

Grandpa is **hearing-only by construction**: `Perception->ConfigureSense(*HearingConfig)`
then `SetDominantSense(UAISense_Hearing::StaticClass())` with the comment *"Hearing is
Grandpa's world. Sight config intentionally absent."* (`GNThreat.cpp:26-29`). Hearing range
4000 cm, stimulus max-age 4.0 s (`:24-25`).

The dilemma is one `Tick` branch (`GNThreat.cpp:319-365`): a 3D cone test (dot > 0.925 ≈ 22°
half-angle, deliberately wider than the visible 13.5° spot cone at
`GNCharacter.cpp:39`) plus a range test. Inside `FlashlightLethalRange` and inside
`FlashlightVerticalLethalRange` → instant `Attack`. Outside it, but held for
`FlashlightScareTime` → `Retreat`. That is the whole FNAF4 dilemma and it is 40 lines.

---

## 4. Broken / unwired links — re-verified by reading the code

The brief named seven suspects. **I re-verified all seven myself rather than inheriting any
of them**, because one of the seven was already known to be wrong. Method: a
`Select-String` sweep over all 16 `.h`/`.cpp` files in `Source\GrandpaNight\`, counting
non-comment hits per symbol, then reading each hit.

| # | Symbol | Declared | Verdict | Evidence |
|---|---|---|---|---|
| 1 | `TriggerDeath()` | `GNCharacter.h:111` | ⚠ **BROKEN — and the worst one. Not in the brief.** | Decl + def only (`GNCharacter.h:111`, `GNCharacter.cpp:356-379`). **Zero callers.** `AGNThreat::SetState(Attack)` calls `GM->NotifyPlayerDied()` (`GNThreat.cpp:136`) and **never** `Player->TriggerDeath()`. Consequences: `bDead` never latches → `GNCharacter::Tick:118` keeps emitting footstep noise for a dead player; `IsDead()` stays false → the `Player->IsDead()` early-out at `GNThreat.cpp:309` never fires; `DisableInput` (`:366`) never runs so **the player keeps walking after death**; `OnDeath()` (`:378`) never fires so the BP death presentation never plays. The GameMode *does* correctly fire `OnNightFailed()` — so the game-over beat works and the player death does not. |
| 2 | `LoadVoiceManifest()` | `GNVoiceSubsystem.h:99` | ✅ **WIRED — the brief's claim was WRONG** | Called at `GNVoiceSubsystem.cpp:254`, lazily, from `PlayVoiceLine`. The **comment** is what is wrong: `GNVoiceSubsystem.h:96-97` says *"Called once on world begin play (from the GameMode)"* and `GrandpaNightGameMode::BeginPlay` (`GrandpaNightGameMode.cpp:18-24`) does not call it. The code is fine; the doc-comment lies. |
| 3 | `EnsureSubtitleWidget()` | `GNVoiceSubsystem.h:135` | ⚠ **BROKEN twice over** | Def at `GNVoiceSubsystem.cpp:364-369` is **comment-only** — zero statements. And it has **no caller**: `TickVoice` (`:371-391`) never calls it. Declared, defined, empty, and unreferenced. |
| 4 | `UGNSubtitleWidget` | forward-declared `GNVoiceSubsystem.h:14` | ⚠ **BROKEN — class does not exist** | Exactly **1** hit in the whole module: the forward declaration `class UGNSubtitleWidget;` at `GNVoiceSubsystem.h:14`. No `.h`, no `.cpp`, no `UCLASS()`. Nothing in `Source\` can instantiate it. Subtitles are exposed as `GetActiveSubtitle()` / `GetSubtitleFade()` (`GNVoiceSubsystem.h:110-115`) for someone else to draw. |
| 5 | `CloseProximityDistance` / `NearProximityDistance` | `GrandpaNightGameMode.h:89` / `:92` | ⚠ **BROKEN — confirmed** | Exactly **1** hit each, both the declaration. No reader in C++. `EGNProximity` (`GNGameTypes.h:30-35`) is the intended consumer and it has exactly **1** hit in the entire module — its own declaration. **Two dead properties and a dead enum that were built for an audio-tier mixer that was never written.** `AUDIO_SOURCES.md` / `audio_execution_plan.md` are where that mixer is specced. |
| 6 | `StalkHearingThreshold` / `ChargeHearingThreshold` | `GNThreat.h:45` / `:58` | ⚠ **BROKEN — confirmed, with the root cause** | Exactly **1** hit each, both the declaration. The root cause is `GNThreat.cpp:164`: `LastNoiseLoudness = 1.0f;` — the stimulus loudness is discarded and replaced with a constant, so there is nothing to compare a threshold against. `GNCharacter.cpp:336-342` already documents this as a known gap for the sprint multiplier. |
| 7 | `MakeNoiseForAI()` | `GNCharacter.h:187` | ⚠ **BROKEN — confirmed, and redundant** | Decl `GNCharacter.h:187`, def `GNCharacter.cpp:351-354`, **zero callers**. Redundant rather than merely unused: footsteps call `UAISense_Hearing::ReportNoiseEvent` directly at `GNCharacter.cpp:348`, which is the one line inside the helper's body. |

### 4.0b Two more I found that were not on the list

| # | Symbol | Declared | Verdict | Evidence |
|---|---|---|---|---|
| 8 | `LastNoiseLoudness` | `GNThreat.h:168` | ⚠ **DEAD MEMBER — the cause of #6** | 3 hits total: the declaration `GNThreat.h:168`, the write `GNThreat.cpp:164`, and a *comment* at `GNCharacter.cpp:337`. **Never read.** Write-only. |
| 9 | `EGNSceneId` | `GNGameTypes.h:20-26` | ⚠ **DEAD ENUM — including the two values added this session** | Exactly **1** hit in the module: its own declaration. `TowerNight` (`:24`) and `HomeDawn` (`:25`) were added on 25.09 22:04 and **nothing reads them**. The Tower spec's Phase 1.1 ("apply the `EGNSceneId` extension, one edit") is done in source and still goes nowhere. |

### 4.1 A note on the three "BP events" that ARE wired

`OnStateChanged`, `OnAttackLunge`, `OnScaredOff`, `OnFlashlightToggled`, `OnListeningChanged`,
`OnFootstepTaken`, `OnDeath`, `OnStaminaChanged`, `OnGameHourPassed`, `OnThreatStateChanged`,
`OnNightSurvived`, `OnNightFailed` are all `BlueprintImplementableEvent`. They are **not
broken** — a `BlueprintImplementableEvent` is dispatched by the engine even with no
implementation. They are, however, **unimplemented** in every shipped asset, because the only
BP in `Content\GN_Character\BP_Threat.uasset` (77 622 B, 25.09 23:00) is the threat, and no
`BP_GrandpaNightGameMode*` or `BP_GNCharacter*` exists at all (`Content\` holds 16 assets
total, all listed in §6.1). So: mechanically wired, behaviourally empty.

---

## 5. Plugin and external dependency graph

### 5.1 Engine-bundled plugins enabled in the `.uproject` (`NightWithGrandpa.uproject:16-80`)

Twelve entries, `Enabled: true`. Five are Epic/engine-side, seven are NVIDIA — five of those
NVIDIA ones ship with the engine, four were installed into `E:\GNight\Plugins\` on 25.09
22:49–22:50.

| Plugin | .uproject line | Ships with engine? | What it is for here |
|---|---|---|---|
| `ModelContextProtocol` | `:17-20` | yes | The editor's MCP server at `http://127.0.0.1:8000/mcp`. **Infrastructure only** — no gameplay effect. Requires `-ModelContextProtocolStartServer -ModelContextProtocolPort=8000`. |
| `AllToolsets` | `:21-24` | yes | Exposes the MCP toolset surface (`SearchCVars` among it, §8). It is what pulls `GameFeatures` in at engine level — which is why `DefaultGame.ini:5` needs the `GameFeatureData` scan rule. **Infrastructure only.** |
| `NVDECElectra` | `:25-28` | yes | HW video decode for Electra player. **Unused — the game has no video.** |
| `NVCodecs` | `:29-36` | yes | NVENC/NVDEC codec plugins. **Unused.** |
| `RivermaxMedia` | `:37-44` | yes | The media framework those two plug into. **Unused.** |
| `OptiXDenoise` | `:45-48` | yes | OptiX denoiser for path tracing. Dormant: `r.PathTracing=False`. |
| `RivermaxSync` | `:49-56` | yes | Frame sync for media. **Unused.** |
| `ExternalGPUStatistics` | `:73-80` | yes | GPU telemetry. Diagnostic. |

### 5.2 The four NVIDIA plugins installed 25.09 (the `E:\GNight\Plugins\` set)

Nine plugin directories exist; **only four are enabled in the `.uproject`** — `DLSS`,
`Streamline`, `DLSSMoviePipelineSupport`, `Reflex`. The other five are dependency
implementation-detail plugins that ship in the same NVIDIA package and are pulled in by the
enabled four.

| Directory | In `.uproject`? | uplugin `Version` | EngineVersion | Purpose |
|---|---|---|---|---|
| `DLSS` | ✅ `:61-64` | **68** | 5.8.0 | DLSS Super Resolution / Ray Reconstruction / DLAA. Modules: `DLSSUtility`, `DLSS`, `DLSSBlueprint`, `NGXRHI`, `NGXD3D11RHI`, `NGXD3D12RHI`, `NGXVulkanRHI*`, `DLSSEditor`. |
| `Streamline` | ✅ `:65-68` | **139** | 5.8.0 | *"NVIDIA Streamline (deprecated)"* per its own `FriendlyName`. Empty `Modules` list — a marker plugin. **Its presence is what makes the older Streamline path resolvable at all; the modern one is `StreamlineCore`.** |
| `StreamlineCore` | ➖ dependency | 141 | 5.8.0 | **The real implementation.** 9 modules incl. `StreamlineCore`, `StreamlineRHI`, `StreamlineD3D12RHI`, `StreamlineShaders`, `StreamlineBlueprint`. |
| `StreamlineNGXCommon` | ➖ dependency | 134 | 5.8.0 | `StreamlineNGXCommon` runtime. |
| `StreamlineDLSSG` | ➖ dependency | 141 | 5.8.0 | DLSS Frame Generation + Multi Frame Generation, Blueprint surface. |
| `StreamlineDeepDVC` | ➖ dependency | 141 | 5.8.0 | RTX Dynamic Vibrance. Blueprint surface only. |
| `StreamlineReflex` | ➖ dependency | 141 | 5.8.0 | Reflex, Streamline-side. Blueprint surface. |
| `DLSSMoviePipelineSupport` | ✅ `:69-72` | **40** | 5.8.0 | DLSS/DLAA in Movie Render Queue captures. Relevant to how a human will actually look at frames. |
| `Reflex` | ✅ `:57-60` | Epic's, v1.6 | — | **The working Reflex path** — NVAPI, not Streamline. Needs no cvar. |
| `NIS` | ❌ **not enabled** | **22** | 5.8.0 | NVIDIA Image Scaling — the no-RT upscaler for the Low floor. **Installed and compiled, not switched on.** `r.NIS.Enable=0` at `DefaultEngine.ini:282`. This is the one installed capability the project has not turned on. |

Binaries: 47 `UnrealEditor-*.dll` across the set, all timestamped **25.09 22:55–22:56**
(plus the `nvngx_*` / `sl.*` third-party payloads dated 15.09 from NVIDIA's package).
**The plugin binaries are NEWER than the game module's DLL (21:25) — they were compiled into
a *different* module set entirely and the editor has never loaded the game module together
with them.**

Config surface: `[/Script/DLSS.DLSSSettings]` at `DefaultEngine.ini:292-296` and
`[/Script/StreamlineRHI.StreamlineSettings]` at `:298-299` (`bLoadDebugOverlay=False`).

### 5.3 The toolchain (not plugins — no UE dependency)

| Tool | Where | Used for | Constraint on me |
|---|---|---|---|
| **REAPER 7** | `C:\Program Files\REAPER (x64)\reaper.exe` | 13 `.rpp` projects, 47 `.reapeaks` under `Audio\REAPER\`. Voice + ambience processing. | must stay 48 kHz / 16-bit / mono — the WAV parser hard-rejects anything else (`GNVoiceSubsystem.cpp:69-72`) |
| **Blender 5.2** | MCP TCP `127.0.0.1:9876` | All 15 `Art\WIP\GN_Endo_v*.blend` + `Art\GN_Grandpa.fbx`. Sandbox blocks `os`/`subprocess`/`open()` — bpy/bmesh/mathutils only. | do not launch |
| **llama.cpp b10950** | `E:\GNight\.tools\llamacpp\`, `Qwen3-VL-8B` on `:8081` | **Retired as the image gate.** Orchestrator native vision is the gate (`GRANDPA_VISUAL_QA.md:3-9`). | do not launch |
| **MediaPipe venv** | `E:\GNight\.tools\mp-venv\` | 478 face landmarks → `Art\WIP\antag_landmarks.txt` → the `GN_FaceMask` grid. | — |
| **MediaPipe face task** | `E:\GNight\.tools\face_landmarker.task` | same | — |
| **MSVC 14.44.35207** | VS2022 Community | **The only working compiler.** Both clangs (19.1.5 bundled, 23.1.1 at `E:\!projects\clang`) compile and fail at link (`BUILD_REPORT.md:322-374`). | do not build |
| **HTTP proxy** | `127.0.0.1:4444` | every external fetch (GitHub/HF/PyPI/Fab/NVIDIA) | — |

### 5.4 `ECVF_ReadOnly` — the launch-flag split

A cvar registered with `ECVF_ReadOnly` **cannot be set from any ini file**, including
`[SystemSettings]` and including `DefaultDeviceProfiles.ini`. It is read once at startup and
afterwards only a command line or a `SetBy` with sufficient priority can move it.

Multiline scan of all 297 plugin source files for the `ECVF_ReadOnly` flag yields **7**:

| CVar | Registration site | Default | In this project's ini? |
|---|---|---|---|
| **`r.NGX.Enable`** | `Plugins/DLSS/Source/DLSS/Private/DLSS.cpp:66-70` | 1 | **YES — `DefaultEngine.ini:268` `[SystemSettings]`. Silently ignored.** Has dedicated CLI switches `-ngxenable` / `-ngxdisable`, themselves gated by `r.NGX.Enable.AllowCommandLine` (default 0). |
| `r.NGX.Enable.AllowCommandLine` | `DLSS.cpp:72-75` | 0 | no |
| `r.NGX.LogLevel` | `DLSS/Source/NGXRHI/Private/NGXRHI.cpp` | — | no |
| `r.NGX.ProjectIdentifier` | `DLSS.cpp` | 0 | no |
| `r.Streamline.InitializePlugin` | `StreamlineCore/Source/StreamlineRHI/Private/StreamlineRHI.cpp` | — | no |
| `r.Streamline.DLSSGIsVsyncSupportAvailable` | `StreamlineCore/Source/StreamlineCore/Private/StreamlineDLSSG.cpp` | — | no |
| `t.Streamline.Reflex.EnableLatencyMarkers` | `StreamlineCore/.../StreamlineReflex.cpp` | — | no |
| **`r.Streamline.UnregisterReflexPlugin`** | `StreamlineCore/Source/StreamlineCore/Private/StreamlineReflex.cpp:34-39` | **true** | **YES — `DefaultEngine.ini:287` `[SystemSettings]`. Silently ignored.** This is the second trap. The cvar's *default* is `true` (= unregister the Epic Reflex plugin), and the ini's `=0` (= keep it) is exactly the value the project wants — and it is the one line that cannot take effect. |

Everything else the project writes is settable from ini:

| CVar | Flag | Registration site | ini line |
|---|---|---|---|
| `r.NGX.DLSS.Enable` | `ECVF_RenderThreadSafe` | `DLSSUpscaler.cpp:40-45` | `DefaultEngine.ini:267` |
| `r.NGX.DLSS.Preset` | `ECVF_RenderThreadSafe` | `DLSSUpscaler.cpp:48-66` | `:273` |
| `r.NGX.DLSSRR.Preset` | `ECVF_RenderThreadSafe` | `DLSSUpscaler.cpp:69-70` | `:274` |
| `r.NGX.DLSS.DenoiserMode` | — | `DLSSDenoiser.cpp:50` | `:276` |
| `r.NGX.DLSS.BuiltInDenoiserOverride` | `ECVF_RenderThreadSafe` | `DLSSDenoiser.cpp:37-46` | `:277` |
| `r.Streamline.DLSSG.Enable` | **`ECVF_Default`** | `StreamlineDLSSG.cpp:45-52` | `:279` |
| `r.Streamline.DLSSG.FramesToGenerate` | — | `StreamlineDLSSG.cpp:120` | `:280` |
| `r.NIS.Enable` | — | `NIS/Source/NISBlueprint/Private/NISLibrary.cpp:129` | `:282` |
| `r.NIS.Sharpness` | — | `NISLibrary.cpp:196` | `:283` |

**⚠ Type bug found while verifying:** `DefaultEngine.ini:273-274` write
`r.NGX.DLSS.Preset=Default` and `r.NGX.DLSSRR.Preset=Default`. Both cvars are
`TAutoConsoleVariable<int32>` (`DLSSUpscaler.cpp:48`, `:69`) with `0` meaning *"Use default
preset or ini value"* and `1..15` forcing presets A..O. The string `Default` parses to `0`
with a config warning, so it is **functionally** the default — but it is a type error in the
file and it should be `=0`. The ini comment at `:269-272` says the numeric mapping "is
resolved at boot from the cvar's own help text" — it is not, and the help text at
`DLSSUpscaler.cpp:50-65` already prints the whole map.

---

## 6. Asset data flow

### 6.1 Everything in `Content\` — 16 files, the whole inventory

| Path (under `Content\`) | Bytes | Modified |
|---|---|---|
| `GN_Character\GN_Grandpa.uasset` | 77 400 936 | 09-14 **23:04** |
| `GN_Character\antag_face_4k.uasset` | 12 448 667 | 09-14 23:04 |
| `GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Walk.uasset` | 49 734 | 09-14 23:04 |
| `GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Charge.uasset` | 58 788 | 09-14 23:04 |
| `GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Idle.uasset` | 47 113 | 09-14 23:04 |
| `GN_Character\GN_Grandpa_Anim_GN_Endo_GN_Grab.uasset` | 46 518 | 09-14 23:04 |
| `GN_Character\BP_Threat.uasset` | 77 622 | 09-25 23:00 |
| `GN_Character\GN_Face.uasset` | 20 113 | 09-15 09:40 |
| `GN_Character\antag_eye_mask_4k.uasset` | 31 375 | 09-15 09:40 |
| `GN_Character\GN_Metal.uasset` | 4 963 | 09-14 23:04 |
| `GN_Character\GN_Cloth.uasset` | 4 963 | 09-14 23:04 |
| `GN_Character\GN_Grandpa_PhysicsAsset.uasset` | 5 248 | 09-14 23:04 |
| `GN_Character\GN_Grandpa_Skeleton.uasset` | 6 794 | 09-14 23:04 |
| `GrandpaNight\Maps\L_ParkNight.umap` | 103 678 | 09-25 20:01 |
| `GrandpaNight\Maps\L_FactoryNight.umap` | 75 180 | 09-13 08:39 |
| `L_ParkNight.umap` ⚠ **stray duplicate** | 41 103 | 09-13 08:29 |

**No `L_TowerNight.umap`. No `L_HomeDawn.umap`. No `IMC_*`. No `IA_*`. No `BP_GNCharacter*`.
No `BP_GrandpaNightGameMode*`. No UMG widget. No `MS_*` MetaSound. No material instance.**
16 files, 15 of them one character. `Content\L_ParkNight.umap` is an orphan — `GameDefaultMap`
points at the `GrandpaNight\Maps\` one (`DefaultEngine.ini:2`); deletion is LO's call
(`BUILD_REPORT.md:627-638`).

### 6.2 The 44 voice lines — streamed from disk, never imported

```
E:\GNight\Audio\Voice\
  44 × *.wav        48 kHz / 16-bit / mono PCM  (XTTS-v2 output)
   subtitles.json   22 entries, keys ignat_01…grandma_04
   _durations.json  _asr_audit.json  _sweep.json  _xtts_log.json
   2 × *.srt        3 × *.bak-20260925-213738
```

Runtime path, all four hops verified in code:

1. `UGNVoiceSubsystem::PlayVoiceLine` → `GNVoiceSubsystem.cpp:277-278`
   `FPaths::ConvertRelativePathToFull(FPaths::ProjectDir()) / TEXT("Audio/Voice") / <file>`
2. `LoadPcmFromDisk` → `GNVoiceSubsystem.cpp:235-250` → `FFileHelper::LoadFileToArray` + a
   hand-rolled `ParseWav` (`:26-80`) that walks RIFF chunks and **rejects anything that is
   not 16-bit** (`:69-72`).
3. `USoundWaveProcedural::QueueAudio` → `:291-298`, with `Duration` computed from the real
   byte count so it never loops (`:295`).
4. `UAudioComponent` on the pawn, 2-D, `bIsUISound=true` → `:301-314`.

**Consequences of "never imported":**
- The 44 WAVs are **not** in any `.uasset`, not in a pak, not cooked. `PlayVoiceLine` is a
  *filesystem* read of `<ProjectDir>/Audio/Voice/`, and `GNVoiceSubsystem.cpp:275-276` says so
  outright: *"this project ships WAVs as loose files (no cooking) for now, so the same relative
  path works."* A packaged build that does not stage `Audio\Voice\` next to the executable
  will have **silent** voice failure — `LoadPcmFromDisk` returns false and logs
  `[GNVoice] WAV missing:` (`:284`).
- `ParseWav` hard-codes mono (`:64` reads channels and discards it) and 16-bit. Any REAPER
  deliverable that is stereo, float, or 24-bit breaks voice. `audio_execution_plan.md`
  §0 names this as integration constraint #1.
- `subtitles.json` is read for **text and nominal durations only**; the actual end-of-line
  comes from `LineTimer` counting down (`:316`, `:378`). Per `audio_execution_plan.md` §0
  constraint #2, any trim in REAPER desyncs subtitles unless the JSON durations are
  regenerated — because `Duration` is used for the **subtitle fade curve**
  (`GetSubtitleFade`, `:349-362`) even though the audio length is computed correctly at `:295`.
- Language persists in `Saved/GNVoice.ini` `[Audio] Language` (`:131-136`, `:159-161`), **not**
  in `GameUserSettings.ini`, despite the header comment at `GNVoiceSubsystem.h:87` implying
  otherwise.
- 13 more `.wav` exist outside `Voice\` (under `Audio\SFX\`) and are **not** reachable through
  this subsystem at all.

### 6.3 The 7 FLAC ambience files

| File | Bytes | Verdict |
|---|---|---|
| `Audio\Raw\RainOnBlinds_16min.flac` | 279 259 091 | rain bed — provenance **not established** |
| `Audio\Raw\PuddleSplash_60s.flac` | 11 341 284 | footstep/puddle bed — provenance **not established** |
| `Audio\Raw\RainStorm_Night_Poland.flac` | 30 530 216 | rain bed — provenance **not established** |
| `Audio\QUARANTINE_NONSHIPPABLE\Sangam — … — 01 Inclement (Intro).flac` | 8 928 044 | ⛔ quarantined |
| `… 02 Broken Town.flac` | 24 472 109 | ⛔ quarantined |
| `… 05 Motorway Mist.flac` | 20 143 169 | ⛔ quarantined |
| `… 06 Signals Over Town.flac` | 12 513 296 | ⛔ quarantined |

The four Sangam tracks have already been **moved out of the shippable tree** into
`QUARANTINE_NONSHIPPABLE\`. Their licence is **not** a verified determination —
`CLAIMS_LEDGER.md` row 15 is `UNVERIFIABLE` (Bandcamp terms were never retrieved) and
explicitly says *"Do not let anyone cite row 15 as a verified licence determination."*
The registry of record is `E:\GNight\AUDIO_SOURCES.md`.

### 6.4 Where textures are supposed to come from

`Research\megascans_asset_list.md` — 239 rows of Fab/Quixel Megascans, with the authoritative
`UNVERIFIED` gap list in §11 and per-family provenance rows in §9. **Nothing is downloaded.**
`Content\` contains three material *assets* (`GN_Face` 20 KB, `GN_Metal` 4 963 B, `GN_Cloth`
4 963 B) and zero textures.

Licensing status of that list is **narrower than the list itself claims** — see
`ASSET_LICENSING_DECISION.md` (23 listings read, licence strings quoted) and
`CLAIMS_LEDGER.md` row 8: Fab Standard Licence content may ship inside a commercial game but
**only object-code-only in the distributed build**, Personal tier carries a **$100k/12-month
gross-revenue ceiling**, and **CC-BY listings require attribution**. `CLAIMS_LEDGER.md` row 8
also records a new conflict: Fab EULA §6(a) forbids combining Standard-Licence content with
GPL/LGPL or **CC BY-SA** content, and the project's `silero_backup\` TTS fallback is
*believed* CC BY-NC-SA (ShareAlike) — unverified, row 13.

### 6.5 Blender → FBX → UE, and the ordering constraint that bites

```
Art\WIP\GN_Endo_v43.blend    1 242 976 B   2026-09-25 23:41   ← LIVE SCENE
Art\WIP\GN_Endo_v42.blend    2 806 680 B   2026-09-25 22:36
Art\WIP\GN_Endo_v41.blend    8 373 059 B   2026-09-25 22:10
Art\WIP\GN_Endo_v40.blend    9 846 382 B   2026-09-15 04:46
Art\WIP\GN_Endo_v39.blend    9 854 122 B   2026-09-14 23:01   ← FBX IS FROM HERE
        │  (15 .blend revisions behind the live scene, and v41→v43 are ~7 MB smaller,
        │   i.e. the mesh was rebuilt, not just tweaked)
        ▼
Art\GN_Grandpa.fbx           11 941 484 B   2026-09-14 23:01   ← v39-era export
        │  FBX mtime is IDENTICAL to GN_Endo_v39.blend's — that is the export provenance.
        ▼
Content\GN_Character\GN_Grandpa.uasset  77 400 936 B   2026-09-14 23:04  (+3 min)
        + GN_Grandpa_Skeleton  GN_Grandpa_PhysicsAsset  4× AnimSequence  3× Material
```

**⚠ THE CONSTRAINT — re-export + re-import must precede Chaos Cloth weight painting.**

The live Blender scene is **v43** (25.09 23:41). The FBX in the project is **v39-era**
(14.09 23:01) and the SkeletalMesh in UE was imported from that FBX (+3 min). **The mesh in
`Content\` is three days stale and fifteen revisions behind, and it is not the mesh the art
lane is currently working on.**

The reason this ordering is a hard edge and not a nicety: Chaos Cloth stiffness weights live
on the **SkeletalMesh asset**, so they are bound to the import that was current when they
were painted. `aaa_detail_execution_plan.md:323-325` states it: *"Cloth paint binds to the
current SkeletalMesh import. Any re-import of GN_Grandpa (Option B bevel re-export in M1)
invalidates the Chaos Cloth painted weights → re-paint from scratch."* Same at
`aaa_detail_execution_plan.md:103` (*"Chaos Cloth (see §5) — after that, never re-import
without redoing cloth paint"*) and `CAP_HOOD_RULING.md:106-108`, which adds the crucial
second half: *"Today that costs nothing — #15 has not been done, so there are no weights to
lose."*

**So today the re-export is free, and after the first cloth paint it is not.** The correct
order is: **re-export v43 → re-import → re-verify 24 bones + 21 skin groups + 4 AnimSequences
→ only then paint Chaos Cloth.** Anything that reorders these two steps throws away the
weights, or paints them onto a mesh that is about to be replaced. `CAP_HOOD_RULING.md:115-117`
adds a second landmine on the same edge: the hood has **no bone** and is **not a separate
object in UE**, so any hood-specific motion needs a new bone, which needs a re-export, which
re-opens todo #15.

The Tower spec's fix for BUG-T1 (§4.4) also warns that its own re-verification step
(`:434`) — *"RE-VERIFY: 24 bones + 21 skin groups"* — has never been run, because the mesh
has not moved since 14.09.

---

## 7. The config precedence chain

> ### ⚠ THIS HAS ALREADY BITTEN THIS PROJECT FIVE TIMES. READ THIS BEFORE EDITING ANY INI.

The effective value of a cvar is decided by **which layer wrote last**, and the winning
layer is *not* the one the file order suggests.

```
  ①  Engine/Config/Base*.ini                    engine defaults
        ↑  lower priority
  ②  Project Config/Default*.ini   sections     [/Script/Engine.RendererSettings],
                                                [/script/Engine.AudioSettings], …
                                                applied IN FILE ORDER, later wins
        ↑  higher priority
  ③  [SystemSettings]  in DefaultEngine.ini      late-loaded; wins over ② in the same file
        ↑  higher priority
  ④  Config/DefaultScalability.ini              the sg.*@0..3 groups
        ↑  selected per quality level
  ⑤  Config/DefaultDeviceProfiles.ini           ***APPLIED LAST. SILENTLY OVERRIDES ②③④.***

  ✖  NEGATIVE precedence: a `-CVar=…` line REMOVES a key. It does not set it to 0.
     `DefaultEngine.ini:15`  -D3D12TargetedShaderFormats=PCD3D_SM5
     `DefaultEngine.ini:18`  -D3D11TargetedShaderFormats=PCD3D_SM5   ← kills D3D11 SM5
     `DefaultEngine.ini:15` is immediately re-added on :16, then SM6 is added on :17.
```

### 7.1 The `DefaultDeviceProfiles.ini` override — the specific proof

`Config/DefaultDeviceProfiles.ini` registers two profiles (`:93-95`):

```
+DeviceProfileNameAndTypes=Windows_D3D12,Windows
+DeviceProfileNameAndTypes=WindowsEditor_D3D12,Windows
```

`[WindowsEditor_D3D12 DeviceProfile]` (`:188-191`) sets `BaseProfileName=Windows_D3D12`, so
**the editor/PIE profile inherits every `+CVars` line from the game profile** and adds one of
its own. The inheritance is the trap: editing the game stanza silently changes PIE too.

`[Windows_D3D12 DeviceProfile]` `:127-173` writes, among others:

| Line | `+CVars` | Overrides |
|---|---|---|
| `:127` | `r.RayTracing=1` | `DefaultEngine.ini:100` (same value) and `:259` (same) |
| `:128` | `r.RayTracing.Shadows=1` | `DefaultEngine.ini:98` (same) |
| **`:140`** | **`r.Lumen.HardwareRayTracing=1`** | **`DefaultEngine.ini:90` (RendererSettings) and `:260` (`[SystemSettings]`)** |
| `:149` | `r.Nanite.ProjectEnabled=1` | `DefaultEngine.ini:111` (same) |
| `:157` | `r.Shadow.Virtual.Enable=1` | `DefaultEngine.ini:99` (same) |
| `:172` | `r.AntiAliasingMethod=4` | `DefaultEngine.ini:138` and `:258` (same) |
| `:191` | `AsyncTraceDelegateHitchThresholdMS=0.75` | editor-only, no conflict |

**`DefaultDeviceProfiles.ini:140` is the named culprit.** A prior agent set
`r.Lumen.HardwareRayTracing=0` in `[SystemSettings]` and it did not take, because
`DefaultDeviceProfiles.ini:140` is applied after `[SystemSettings]` and re-set it to 1.
The file's own comment at `:131-140` documents the current intent: the profile owns the
**capability** flag (RT available), and `DefaultScalability.ini`
`[GlobalIlluminationQuality@N]` owns the **cost** flag
(`r.Lumen.HardwareRayTracing.HitLighting.Allowed`, 0 at levels 0/1/2, 1 at level 3).

⚠ **Note for whoever tests this again:** as the files stand *right now*, both layers say `1`
(`DefaultEngine.ini:260` and `DefaultDeviceProfiles.ini:140`), so the override is
**invisible** until someone writes a `0` into `[SystemSettings]`. The trap is live; the
demonstration is not currently armed. Any doc that says "the device profile forces it to 1"
is describing a state that only exists while the two files disagree.

### 7.2 The `r.PathTracing` duplicate — the same failure family

| Line | Section | Value |
|---|---|---|
| `DefaultEngine.ini:108` | `[/Script/Engine.RendererSettings]` (section opens `:45`) | `r.PathTracing=False` |
| `DefaultEngine.ini:261` | `[SystemSettings]` (section opens `:257`) | `r.PathTracing=False` |

**This duplicate was already resolved on 25.09** and both lines now read `False`; the
comment at `:103-107` records the history: it used to read `True` at the RendererSettings
line, `[SystemSettings]` won because it is later in the file, the boot log showed
`Set CVar [[r.PathTracing:0]]`, and a live `SearchCVars` query returned
`"value": 0` (`Research\.cvar_results.txt`, `=== r.PathTracing ===` block). The lesson is
retained, not the defect.

**Live duplicate in the same family:** `r.RayTracing=True` appears at
`DefaultEngine.ini:100` **and** `:259` — same value, so harmless, but the habit is the
hazard. And `r.AntiAliasingMethod=4` appears at `:138`, `:258`,
`DefaultDeviceProfiles.ini:172`, **and** `GNGameUserSettings.h:293` (`EGN_AAMode::TSR`) —
four authorities for one value.

### 7.3 Two config defects still live on disk (not mine to fix — `Config/` is another lane)

1. **`gc.AssetClusteringEnabled` is a dead cvar and it turned asset clustering OFF.**
   `DefaultEngine.ini:366` writes `gc.AssetClusteringEnabled=True`. I scanned all 41 752
   `.cpp`/`.h` files under `Engine/Source\`: **0 hits.** The engine's real cvar is
   **`gc.AssetClustreringEnabled`** — Epic ships it with that spelling, confirmed at
   `Engine/Source/Runtime/CoreUObject/Private/UObject/UObjectClusters.cpp:34-40`
   (`int32 GAssetClustreringEnabled = 1; static FAutoConsoleVariableRef CVarAssetClustreringEnabled(TEXT("gc.AssetClustreringEnabled"), …)`).
   The UPROPERTY key is `AssetClusteringEnabled`
   (`Engine/Classes/Engine/CoreSettings.h:208-211`) but the cvar is the typo'd one. The
   correct fix is to revert `:366` to `gc.AssetClustreringEnabled=True` and confirm with
   `Set CVar [[gc.AssetClustreringEnabled:1]]`. Full analysis: `BUILD_REPORT.md:558-625`.
2. **`r.Shadow.Virtual.ResolutionLevel` does not exist.** `DefaultEngine.ini:262` writes
   `=2`. **0 hits in all 41 752 engine source files** (my scan) — and the project's own
   `DefaultDeviceProfiles.ini:75-78` already says so: *"no such cvar (VSM uses
   r.Shadow.Virtual.DynamicRes.*). NOTE: this one is ALREADY in DefaultEngine.ini line 244
   as =2, and it is inert there too."* VSM has **no working resolution override**;
   `r.Shadow.Virtual.Enable=1` is on with the engine default resolution.

---

## 8. The cvar-liveness test — CORRECTED

### 8.1 The old doctrine, and why it is wrong

> **Old doctrine** (still printed in `BUILD_REPORT.md:466-476` and
> `DefaultDeviceProfiles.ini:249-250`): *"`Set CVar [[name:value]]` = live;
> `CVar [[name:value]] deferred - dummy variable created` = dead. The second string is the
> only signal that a setting is doing nothing."*

**That is disproven, and the project has already paid for believing it.**

The line literally says the write was **deferred** — i.e. the value was stashed because the
cvar **was not yet registered at the moment the ini was parsed**. It does not say the cvar
will never register. A plugin cvars are not registered until the plugin's module loads, and
plugin module load happens *after* the `[SystemSettings]` pass, so **every plugin cvar in this
project would have logged `deferred - dummy variable created` and then worked fine.**

The concrete damage: on 25.09 the DLSS/Streamline/NIS plugins were installed at **22:49-22:50**,
and the reference boot log is from **21:35:41** (`BUILD_REPORT.md:478-480`) — 74 minutes
*before* the plugins existed. That log's five "dead" cvars were measured against a build with
no DLSS plugin in it. `CLAIMS_LEDGER.md`'s recommended-corrections block still carries the
line *"The `r.NGX.DLSS.*` cvars are still confirmed inert by the bootlog — keep that."*
**That recommendation is stale and should not be applied.**

### 8.1b ⭐ THE LIVE BOOT LOG ALREADY REFUTES THE OLD DOCTRINE — 23:56, tonight

While writing this file I found a boot log newer than every document that quotes one:
`Saved\Logs\NightWithGrandpa.log`, 559 821 B, last write **25.09 23:56:23**, engine
`++UE5+Release-5.8-CL-58210709` (`log:574`). It is the **first log in this project that was
produced with the DLSS/Streamline/NIS plugins installed.** Its tallies:

| | Count |
|---|---|
| `Set CVar` lines | **410** |
| `deferred - dummy variable created` lines | **79** |

**And the 79 break down like this — most of them are not console variables at all:**

| Deferred key | What it actually is |
|---|---|
| `WorkingColorSpaceChoice:sRGB`, `bEnableVirtualTextureOpacityMask:1`, `bNaniteStreamableBulkDataOptional:(...)`, `DefaultBoneInfluenceLimit:(...)`, `TranslucentSortAxis:(...)` | **ini properties**, not cvars. Never will be. |
| `ClassesExcludedOnDedicatedServer:*` (14 of them), `ClassesExcludedOnDedicatedClient:*` (5) | package-filter lists |
| `VersionedIntRValues:*` (14 of them) | renderer-versioning bookkeeping keys |
| `FixedBootOrder:*` (3), `NetworkEmulationProfiles:*` (3), `DefaultASTCQualityBy*` (3) | platform/mobile bookkeeping |
| `pcg.Quality:3`, `con.DebugLateDefault:1`, `LogNamedEventFilters:Frame *`, `framepro.ScopeMinTimeMicroseconds:10`, `QualityLevelMapping:high`, `r.Occlusion.SingleRHIThreadStall:1` | misc engine keys |
| **`r.Streamline.DLSSG.Enable`**, `r.Streamline.DLSSG.FramesToGenerate`, **`r.NIS.Enable`**, **`r.Streamline.UnregisterReflexPlugin`** | **real plugin cvars that are demonstrably LIVE** |
| **`r.Shadow.Virtual.ResolutionLevel`** | the one genuinely dead cvar here (0 hits in 41 752 engine source files) |

**The refutation is at `log:659-663` vs `log:1513-1515` and `log:2984`:**

```
659: LogConfig: CVar [[r.Streamline.DLSSG.Enable:0]] deferred - dummy variable created
661: LogConfig: CVar [[r.NIS.Enable:0]] deferred - dummy variable created
663: LogConfig: CVar [[r.Streamline.UnregisterReflexPlugin:0]] deferred - dummy variable created
     …
1513: LogStreamlineRHI: Loading Streamline Reflex since the corresponding cvar
                       r.Streamline.Load.Reflex is set to true
1515: LogStreamlineRHI: Loading Streamline DLSS-FG since the corresponding cvar
                       r.Streamline.Load.DLSSG is set to true
2984: LogStreamline: It is recommended to either disable the Reflex plugin or set
      r.Streamline.UnregisterReflexPlugin to disable the incompatible parts of the Reflex plugin.
```

`r.Streamline.UnregisterReflexPlugin` is logged as a **dummy** at line 663 and then
**actively read by Streamline at line 2984, 1 321 lines later.** It is alive. The old
doctrine would have deleted it from the ini and broken the one setting the project's own
plugin is asking for.

**And the cvars the old docs called dead now log `Set CVar`** (`log:653-658`):
`r.NGX.DLSS.Enable:1`, `r.NGX.Enable:1`, `r.NGX.DLSS.Preset:Default`,
`r.NGX.DLSSRR.Preset:Default`, `r.NGX.DLSS.DenoiserMode:1`,
`r.NGX.DLSS.BuiltInDenoiserOverride:0`, `r.NIS.Sharpness:0.5`. **Seven of seven live.**
The DLSS module loads early enough to be registered before the `[SystemSettings]` pass;
StreamlineCore and NIS load after it, which is exactly why they defer.

⚠ **One live type bug the log confirms:** `log:655` and `:656` are
`Set CVar [[r.NGX.DLSS.Preset:Default]]` — the literal string `Default` accepted into an
`int32` cvar. It resolves to 0, which is the intent, but the file is wrong (§5.4).

⚠ **`r.Streamline.UnregisterReflexPlugin` is the one I still cannot resolve.** Its
`ECVF_ReadOnly` flag (`StreamlineReflex.cpp:34-39`) says ini cannot set it, and its default
is `true`. But `log:2984` shows Streamline still warning about the conflict, which is
consistent with the Reflex plugin *not* having been unregistered. **The resolved value needs
`SearchCVars`; the log cannot tell me.** Do not assume either way.

### 8.1c The `gc` regression now has a boot-log receipt

```
888: LogConfig: Set CVar [[gc.AssetClustreringEnabled:0]]     ← the REAL cvar, resolving to 0
889: LogConfig: Set CVar [[gc.ActorClusteringEnabled:1]]
891: LogConfig: CVar [[gc.AssetClusteringEnabled:1]] deferred - dummy variable created
```

The ini writes the wrong name at `DefaultEngine.ini:366`, so the real cvar is never set from
the project and falls back to `BaseEngine.ini` `False` → **0**, as predicted by
`BUILD_REPORT.md:608-610`. **Asset clustering is off right now.** The fix is the one line
described in §7.3, and the acceptance test is `Set CVar [[gc.AssetClustreringEnabled:1]]` in
the *next* boot log.



Method: scan the cvar registration sites. Two passes, both on 25.09 after 22:56.

**Pass A — engine source** (41 752 `.cpp`/`.h` under `Engine\Source\`). Every cvar the project
writes in `[SystemSettings]` is present except one:

| cvar | in `Engine/Source` |
|---|---|
| `r.Lumen.HardwareRayTracing` | ✅ `Editor/DetailCustomizations/Private/PostProcessSettingsCustomization.cpp:178` |
| `r.AntiAliasingMethod` | ✅ `Developer/FunctionalTesting/Private/AutomationBlueprintFunctionLibrary.cpp:238` |
| `r.Shadow.Virtual.ResolutionLevel` | ❌ **absent** |

**Pass B — plugin source** (297 `.cpp`/`.h` under `E:\GNight\Plugins\`, matched
`r\.(NGX|Streamline|NIS|Shadow)\.[A-Za-z0-9_.]*` → **76 distinct tokens**). All 11 NVIDIA
cvars the project writes have a real `TAutoConsoleVariable` site, five of which I cite in
§5.4. **None of the four names the old docs called dead exists in the new plugin set:**
`r.NGX.DLSSAA.Mode`, `r.Streamline.DLSS.Enable`, `r.Streamline.DLSSRR.Enable`,
`r.Streamline.Reflex.Enable` — **all four are absent**, and the real replacements are
`r.NGX.DLSS.Preset` / `r.NGX.DLSSRR.Preset` (two separate cvars, which dissolves the old
"preset L vs preset F" ambiguity — see `CLAIMS_LEDGER.md` standing fact 7) and
`r.Streamline.UnregisterReflexPlugin` respectively. `DefaultEngine.ini:252-255` already
documents that correction and it is **correct**.

**Pass C — plugin DLLs** (47 `UnrealEditor-*.dll`): a raw ASCII scan finds only 5
`r.NGX`/`r.Streamline`/`r.NIS` tokens, and `r.NIS.Enable` is the only one of the project's
11. **This is the same trap in the opposite direction** — the strings are in the *source*,
compiled into *statics* whose names the linker is free to fold, and `TAutoConsoleVariable`
registers by ctor so the literal may or may not survive into the `.rdata`. **A binary string
scan is not a valid liveness test either.** Use the source scan or the live registry; never
`strings` alone.

### 8.3 The correct procedure

```
STEP 1 — STATIC EXISTENCE (cheap, do this BEFORE writing the cvar anywhere)
  Search the registration site, not the docs and not memory:
    Engine cvars  : Select-String -Recurse over Engine/Source  (name as a quoted literal)
    Plugin cvars  : Select-String -Recurse over Plugins/<Plugin>/Source
  A hit is a line that contains  TEXT("<your.cvar.name>")  inside a TAutoConsoleVariable /
  FAutoConsoleVariableRef / IConsoleManager::FindConsoleVariable call.
  If there is no hit, the name is invented. Delete it. (This is how
  r.Shadow.Virtual.ResolutionLevel and gc.AssetClusteringEnabled were caught.)

STEP 2 — FLAGS (decides ini vs launch flag)
  Read the same registration line and look at its last argument:
    ECVF_ReadOnly  → CANNOT be set from any ini. Must be a command line
                     (-dpcvars / -ExecCmds) or a runtime Set with matching priority.
    ECVF_Default / ECVF_RenderThreadSafe → settable from ini.
  This is how r.NGX.Enable and r.Streamline.UnregisterReflexPlugin were caught: both are
  ECVF_ReadOnly, and the project writes both into [SystemSettings] where they do nothing.

STEP 3 — TYPE (the step everyone forgets)
  Read the declared type. TAutoConsoleVariable<int32> with a "0 = default" help string will
  silently accept the string "Default" as 0 with a config warning. r.NGX.DLSS.Preset is
  exactly this case (DLSSUpscaler.cpp:48-66).

STEP 4 — LIVE REGISTRY (authoritative, and the only boot-time verdict)
  The MCP `SearchCVars` tool queries the live console-variable registry and returns
  {name, help, value} for a prefix. Evidence it works: Research/.cvar_results.txt holds five
  captured SearchCVars responses for r.RayTracing, r.RayTracing.Shadows,
  r.Lumen.HardwareRayTracing, r.PathTracing and r.Nanite.ProjectEnabled, each a JSON object of
  matched cvars with their help text and live value. r.PathTracing returned "value": 0,
  which independently confirms §7.2.
  A cvar that appears in SearchCVars output with a live value IS registered. Full stop.
  A cvar that does not appear is dead.

STEP 5 — BOOT LOG (necessary, never sufficient)
  Read Saved/Logs/<Project>.log for the cvar's own name:
    "Set CVar [[name:value]]"                     → it was registered when ini applied. GOOD.
    "CVar [[name:value]] deferred - dummy ..."    → NOT YET registered when ini applied.
                                                     INCONCLUSIVE. Only Step 4 decides.
    (no line at all)                              → the ini never asked for it.
  Log line alone can never establish death. The 74-minute gap between the 21:35 log and the
  22:49 plugin install is what turned a correct test into a false negative on all four
  r.NGX.*/r.Streamline.* names.
```

**The one-line version:** *a cvar is live iff `SearchCVars` returns it with a value.
`deferred - dummy variable created` means "not yet", not "never".*

---

## 9. `UNVERIFIED` register for this document

| Claim | Status | Why |
|---|---|---|
| Whether the 25.09 22:0x source snapshot compiles | **`UNVERIFIED`** | No UBT run (out of lane). Nine of sixteen files are newer than the DLL. `BUILD_REPORT.md:833` lists this as "highest-value single check outstanding" and it is still outstanding. |
| Whether any `BlueprintImplementableEvent` listed in §4.1 is implemented in a BP | **`UNVERIFIED`** | Reading `.uasset` bytecode needs the editor. I know no `BP_GrandpaNightGameMode*` and no `BP_GNCharacter*` exists as a file; I cannot prove what is inside `BP_Threat.uasset` (77 622 B, 25.09 23:00). |
| Whether `r.NGX.Enable` / `r.Streamline.UnregisterReflexPlugin` are *inert* in practice | **INFERRED, not observed** | §5.4 is a source reading. No boot has happened since the plugin install. A `SetBy` priority high enough to beat `ECVF_ReadOnly` from ini is possible in principle; nobody has tested it. |
| That `DefaultDeviceProfiles.ini` really wins over `[SystemSettings]` **today** | **NOT CURRENTLY DEMONSTRABLE** | §7.1. Both layers currently say `1`. The precedence is documented in the files and is standard UE behaviour, but the specific 0-vs-1 demonstration requires writing a `0` into `[SystemSettings]` first — not done, and `Config/` is not my lane. |
| The two 14.09 `GPUCrash` bundles | **`UNVERIFIED`** | `.nv-gpudmp` never opened. `gpu_crash_rt_stability_audit.md:41-45` is `Outcome-2-CONDITIONAL`, not "fixed". |
| Anything about REAPER project state or the 47 `.reapeaks` | **`UNVERIFIED`** | I read a file roster and did not open REAPER or parse the `.rpp` files. |
| `Art\WIP\GN_Endo_v43.blend` contents | **`UNVERIFIED`** | I read the filename, size and mtime. Blender was not launched, so "v43 is the live scene" is an inference from recency — a strong one, since v41→v43 are ~7 MB smaller than v40, but an inference. |
| The `L_ParkNight` "placeholder sector" question | **CONFLICTED, see `RESEARCH_INDEX.md`** | LO states it is a hand-built park; `rt_evidence.md:152-160` says template leftovers. The only roster artifact (`.actors_raw.txt`) is dated **15.09 03:45**, ten days before the live map was re-saved (25.09 20:01), so it is not evidence about the current file either way. |

## 10. Companion documents

- **`RESEARCH_INDEX.md`** — every file in `Research\`, with status and a read-if shortlist.
- **`BUILD_ORDER.md`** — the dependency order, the critical path, and the parallel work.
- **`CLAIMS_LEDGER.md`** — the standing external-fact ledger. Where this document and the
  ledger disagree, §5.4/§8.2 of this file carries the newer evidence (plugin source, read
  after 22:56) against the ledger's stale 21:35 boot-log basis.
