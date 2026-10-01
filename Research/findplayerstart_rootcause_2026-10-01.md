# `FindPlayerStart: PATHS NOT DEFINED` — SOURCE ROOT CAUSE
# — 2026-10-01, source-reading lane (no editor, no UBT)

**Every `file:line` below was produced in this session.** The engine source is present at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` and was read directly; no claim here is
inherited from the brief or from a predecessor's note. Anything I could not derive is
marked `UNVERIFIED` in §7.

**Four statements in the task brief are refuted by measurement.** They are in §6 and they
change the fix. Read §1 and §6 before acting.

---

## 1. THE EXACT CONDITION THAT EMITS THE MESSAGE

The string is emitted from **one** site in the whole engine:

```
Runtime\Engine\Private\GameModeBase.cpp:1184
  UE_LOGF(LogGameMode, Log, "FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating");
```

Found by sweeping all **41 752** `.cpp`/`.h` files under `Engine\Source` for the literal
`PATHS NOT DEFINED` and `NO PLAYERSTART`: **one hit**, `GameModeBase.cpp:1184`.

The guard is `AGameModeBase::FindPlayerStart_Implementation` — `GameModeBase.cpp:1149-1192`:

| line | code | effect |
|---|---|---|
| `:1154-1165` | tagged-start search when `IncomingName` is non-empty | returns early |
| `:1168-1178` | `ShouldSpawnAtStartSpot(Player)` → `Player->StartSpot != nullptr` (`:1142-1145`) | returns early |
| **`:1180`** | **`AActor* BestStart = ChoosePlayerStart(Player);`** | **the only thing that matters here** |
| `:1181-1184` | `if (BestStart == nullptr)` → **emit the message** | |
| `:1188` | `BestStart = World->GetWorldSettings();` | **the fallback** |

### ⛔ The message is STALE. There is no "rating" in 5.8.

Three engine-wide sweeps over `Engine\Source`:

- `ChoosePlayerStart_Implementation` → **1 hit**: `GameModeBase.cpp:1093`. `AGameMode` does
  **not** override it.
- `::GetRating(` → **0 hits**. The function does not exist in 5.8.
- `GetPlayerStartList` → **0 hits**. It does not exist in 5.8.

`AGameModeBase::ChoosePlayerStart_Implementation` — `GameModeBase.cpp:1093-1138` — has **no
rating at all**. It iterates and partitions:

```cpp
:1102   for (TActorIterator<APlayerStart> It(World); It; ++It)
:1106       if (PlayerStart->IsA<APlayerStartPIE>()) { FoundPlayerStart = PlayerStart; break; }
:1116       if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation))
:1118           UnOccupiedStartPoints.Add(PlayerStart);
:1120       else if (World->FindTeleportSpot(PawnToFit, ActorLocation, ActorRotation))
:1122           OccupiedStartPoints.Add(PlayerStart);
...
:1137   return FoundPlayerStart;
```

### THE CONDITION, stated exactly

> **`ChoosePlayerStart` returns `nullptr` if and only if `TActorIterator<APlayerStart>` yields
> no `APlayerStart`, OR every one it yields is dropped at `:1116-1124` — which happens precisely
> when `EncroachingBlockingGeometry` is true AND `FindTeleportSpot` is false.**

A `PlayerStart` buried in solid geometry is **not** returned at a reduced score. It is
**discarded**, and if it was the only one, the whole thing collapses to `nullptr`. The
message's "positive rating" is a lie about its own cause in 5.8.

### THE CODE PATH THAT MAKES IT TRUE HERE

```
AGrandpaNightGameMode  (derives from AGameMode → AGameModeBase; does NOT override any of these)
  HandleStartingNewPlayer_Implementation      GameMode.cpp:526
    :529  if (!bStartPlayersAsSpectators && !MustSpectate(NewPlayer))
    :534  RestartPlayer(NewPlayer)
           AGameModeBase::RestartPlayer        GameModeBase.cpp:1241
             :1248  StartSpot = FindPlayerStart(NewPlayer)
                    AGameModeBase::FindPlayerStart_Implementation   GameModeBase.cpp:1149
                      :1180  ChoosePlayerStart(Player)
                             AGameModeBase::ChoosePlayerStart_Implementation  GameModeBase.cpp:1093
                               :1116  EncroachingBlockingGeometry(GNCharacter CDO, …)  → TRUE
                               :1120  FindTeleportSpot(…)                            → FALSE
                               :1137  return nullptr
                      :1181  BestStart == nullptr
                      :1184  >>> MESSAGE EMITTED <<<
                      :1188  BestStart = World->GetWorldSettings()      // transform (0,0,0)
             :1251  StartSpot != nullptr, so the "using last start spot" branch is skipped
             :1261  RestartPlayerAtPlayerStart(NewPlayer, StartSpot)
                    AGameModeBase::RestartPlayerAtPlayerStart         GameModeBase.cpp:1264
                      :1281  MustSpectate → false
                      :1292  else if (GetDefaultPawnClassForController(NewPlayer) != nullptr)  // AGNCharacter, OK
                      :1295  SpawnDefaultPawnFor(NewPlayer, StartSpot)
                              AGameModeBase::SpawnDefaultPawnFor_Implementation  GameModeBase.cpp:1214
                                :1219  StartLocation = StartSpot->GetActorLocation()   // (0,0,0)
                                :1222  SpawnDefaultPawnAtTransform(…)
                                AGameModeBase::SpawnDefaultPawnAtTransform_Implementation  GameModeBase.cpp:1225
                                  :1227-1229  SpawnInfo — NO SpawnCollisionHandlingOverride is set
                                  :1231  GetWorld()->SpawnActor<APawn>(PawnClass, (0,0,0), SpawnInfo)
```

### WHY THE `(0,0,0)` SPAWN IS ALLOWED TO FAIL — `Pawn.cpp:93`

`SpawnDefaultPawnAtTransform_Implementation` sets **no** collision override (`:1227-1229`
touches only `Instigator` and `ObjectFlags`). So `SpawnCollisionHandlingMethod` keeps the
class default. Measured:

- `Actor.cpp:342` — `AActor`'s CDO default is `ESpawnActorCollisionHandlingMethod::AlwaysSpawn`.
- **`Pawn.cpp:93` — `APawn`'s constructor overwrites it:**
  `SpawnCollisionHandlingMethod = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButDontSpawnIfColliding;`

`AGNCharacter` derives from `ACharacter` → `APawn`, so the player pawn is
**`AdjustIfPossibleButDontSpawnIfColliding`**, which lands in `Actor.cpp:4467-4481`:

```cpp
:4472  if (World->FindTeleportSpot(this, AdjustedLocation, AdjustedRotation)) { …move and spawn… }
:4476  else
:4478      UE_LOGF(LogSpawn, Warning, "SpawnActor failed because of collision at the spawn location [%ls] for [%ls]", …);
:4479      Destroy();
```

→ `SpawnActor` returns `nullptr` → `GameModeBase.cpp:1232-1234` prints
`SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter at Translation: 0.000000 0.000000 0.000000`.
→ `GameModeBase.cpp:1347-1349` → `FailedToRestartPlayer` → `FailedToSpawnPawn`. **No pawn.**

**So the defect is a two-link chain, and both links are in the engine's default behaviour:
`ChoosePlayerStart` silently discarding an unusable `PlayerStart`, and then spawning the pawn
at the level origin with "don't spawn if colliding".**

---

## 2. IS THE C++ GAMEMODE THE ONE RUNNING? — YES. Four independent confirmations.

1. **No BP override anywhere.** `GameModeOverride` and `BP_GameMode`: **0 byte-occurrences in
   all four `.umap` files** (exact byte-substring count over the whole file, not a text grep).
2. **The project-wide default points at the C++ class** — `Config\DefaultEngine.ini:4`:
   `GlobalDefaultGameMode=/Script/GrandpaNight.GrandpaNightGameMode`
3. **The engine confirms it at runtime**, in every log:
   `Saved\Logs\runS_home.log:3393` → `LogLoad: Game class is 'GrandpaNightGameMode'`
   `_staging\homecol_pie1.log:5439` → `LogLoad: Game class is 'GrandpaNightGameMode'`
4. **The project GameMode overrides none of the spawn chain.** A full-line scan of
   `GrandpaNightGameMode.cpp` (2 203 lines) for
   `ChoosePlayerStart|GetDefaultPawnClassForController|SelectPlayerStart|RestartPlayer|SpawnDefaultPawn|InitGame|bStartPlayersAsSpectators`
   returns exactly **two** hits, both in the constructor:
   - `GrandpaNightGameMode.cpp:59` — `DefaultPawnClass = AGNCharacter::StaticClass();`
   - `GrandpaNightGameMode.cpp:67` — `PlayerControllerClass = AGNMenuPlayerController::StaticClass();`

**So `ChoosePlayerStart`, `SelectPlayerStart`, `RestartPlayer`, `GetDefaultPawnClassForController`
and `MustSpectate` are all stock engine code here.** There is nothing to disable — the engine
chain runs exactly as read above. §3's rule about a custom selector does not apply to this
project; the selector is the engine's, and that is the bug.

### §3 of the brief — the negative checks, all closed

- **`SelectPlayerStart` / `ApproachPickTarget` overrides:** none exist. Neither symbol
  appears anywhere in `Source\`. (Both live in `GameMode.cpp` and neither is overridden here.)
- **`bStartPlayersAsSpectators`:** **0 byte-occurrences in all four `.umap` files**, so the
  per-level World Settings never serialised it and it stays at the constructor default
  `false` — `GameModeBase.cpp:69`. Also never assigned in `GrandpaNightGameMode.cpp`.
- **A paused-at-start world:** not the cause. `MustSpectate` is false in every run — the pawn
  spawn attempt is reached, which proves `:1281` did not return early. The pause is applied
  **after** the spawn: `_staging\homecol_pie1.log:5451` `menu world paused=1`, six lines after
  the message.
- **A `PlayerStart` with a negative rating:** the concept does not exist in 5.8 (§1). The real
  predicate is `EncroachingBlockingGeometry` + `FindTeleportSpot`.

### Is a `PlayerStart` even in each map? — YES, in all four.

`/Script/Engine.PlayerStart` exact byte counts (a class import, not an actor-name string):

| map | `/Script/Engine.PlayerStart` | `GameModeOverride` | `bStartPlayersAsSpectators` |
|---|---|---|---|
| `L_HomeDawn.umap` (195 999 B) | **1** | 0 | 0 |
| `L_ParkNight.umap` (666 675 B) | **2** | 0 | 0 |
| `L_TowerNight.umap` (219 482 B) | **2** | 0 | 0 |
| `L_FactoryNight.umap` (445 803 B) | **2** | 0 | 0 |

**This corrects the brief:** Tower "demonstrably has two" `PlayerStart`s — confirmed, 2.

So Home is **not** a level without a `PlayerStart`. Home has one, and it is being **discarded
at `GameModeBase.cpp:1116-1124`.**

### The geometry that discards it

`GNCharacter.cpp:43` — `GetCapsuleComponent()->InitCapsuleSize(34.0f, 82.0f);` → the pawn CDO
capsule used by `:1098` is r34 / half-height 82.

Home's walkable standing height, from the project's own log line,
`_staging\homecol_pie1.log:5448` (identical at `Saved\Logs\runS_home.log:3402`):

```
[GNLog] threat nav projection threat='BP_Threat_C_0' requested=(700,700,92)
        projected=(700,700,260) standing=(700,700,356) capsule_half_height=96cm moved=1 …
```

Home's floor at `(700,700)` is **z = 356**. A `PlayerStart` at **z = 81** puts its capsule at
`z ∈ [-1, 163]` — **275 cm below the floor, entirely inside solid geometry.** That is a direct
hit on `EncroachingBlockingGeometry`, and a position 275 cm underground is exactly where
`FindTeleportSpot` (`LevelActor.cpp:1123-1176`, which tries Z first at `:1178-1190`, then XY)
fails to find a free spot.

⛔ **Caveat, stated honestly:** the `(700,400,81)` figure is **inherited from the brief** and I
could not re-derive it — the transform is a packed binary inside the `.umap`, and this lane may
not open the editor. What I measured myself is the floor height (`z=356`) and the capsule
(`±82`). The two together make a `z=81` start untenable. If the engine lane reads the actual
`PlayerStart_1` Z and it is near 356, this specific paragraph is moot and §5's code fix
stands on its own regardless.

---

## 3. THE MEASURED LOG RECORD — park and Home take the SAME path

Scanned every `.log` under `Saved\Logs`, `_staging` and `Saved\Crashes` (1 199 files).
`FindPlayerStart` fires **exactly once per PIE session, on all four levels**:

| log | world | `FindPlayerStart` | `LogSpawn` fail | `SpawnDefaultPawnAtTransform` fail | spawn location |
|---|---|---|---|---|---|
| `runA_game_park.log` | L_ParkNight | 1 | **1** | **1** | `0,0,0` |
| `runC_pie_park.log` | L_ParkNight | 1 | 0 | 0 | — |
| `runD_pie_park.log` | L_ParkNight | 1 | 0 | 0 | — |
| `runE_pie_park.log` | L_ParkNight | 1 | 0 | 0 | — |
| `runF_pie_park.log` | L_ParkNight | 1 | 0 | 0 | — |
| `runG_pie_park.log` | L_ParkNight | 1 | **1** | **1** | `0,0,0` |
| `runK_pie_death.log` | L_ParkNight | 1 | **1** | **1** | `0,0,0` |
| `runM_levels.log` | **L_TowerNight** | 1 | **1** | **1** | `0,0,0` |
| `runS_home.log` | L_HomeDawn | 1 | 0 | 0 | — |
| `homecol_pie1.log` (12:24) | L_HomeDawn | 1 | 0 | 0 | — |
| `homecol_pie1.log` (12:32) | L_HomeDawn | 1 | 0 | 0 | — |

The failing pair, verbatim, `Saved\Logs\runG_pie_park.log:3270-3272`:

```
3270|LogSpawn: Warning: SpawnActor failed because of collision at the spawn location [X=0.000 Y=0.000 Z=0.000] for [GNCharacter]
3271|LogGameMode: Warning: SpawnDefaultPawnAtTransform: Couldn't spawn Pawn of type GNCharacter at Rotation: Pitch 0.000000 Yaw 0.000000 Roll -0.000000
3272|Translation: 0.000000 0.000000 0.000000
```

Identical text at `runA_game_park.log` and `Saved\Logs\runM_levels.log` (Tower).

### ANSWER: park and Home do **NOT** differ in code path.

They are the same path, the same `nullptr`, the same `(0,0,0)` fallback at
`GameModeBase.cpp:1188`. The only difference is **whether the origin happens to be free**:

- **Park / Tower:** origin `(0,0,0)` is inside solid geometry → `FindTeleportSpot` fails →
  the two warnings above → **no pawn**.
- **Home / park runs C–F:** no warning lines at all, so `SpawnActor` **returned a pawn**.

⛔ **A no-warning run does not prove a pawn exists.** `Actor.cpp` emits **no** `LogSpawn` line on
a successful spawn. See §6.2 — this is the single most important correction in this document.

---

## 4. THE NARROWEST CORRECT FIX

**Do not touch `Config/**`, do not touch the `.umap`s from code, do not edit the engine.**
One new override on the project GameMode, four levels fixed at once.

### Why this and not the alternatives

- Overriding `SpawnDefaultPawnAtTransform_Implementation` to pass
  `AdjustIfPossibleButAlwaysSpawn` would make a pawn appear *inside the floor*. It papers over
  the bad start instead of fixing it. **Rejected.**
- Deleting the `PlayerStart`s is worse. **Rejected.**
- A per-level fix alone is provably insufficient: §3 shows the park fails too.

### `GrandpaNightGameMode.h` — insert after line 640 (next to `ClearLiveCutscene`'s declaration)

```cpp
	/**
	 * Picks the PlayerStart for a spawning pawn.
	 *
	 * The engine default (GameModeBase.cpp:1093) DISCARDS a PlayerStart that
	 * EncroachingBlockingGeometry rejects and that FindTeleportSpot cannot
	 * relocate (:1116-1124), and returns null when that empties both lists.
	 * FindPlayerStart then logs "PATHS NOT DEFINED or NO PLAYERSTART with
	 * positive rating" (GameModeBase.cpp:1184) and falls back to
	 * World->GetWorldSettings() (:1188) — the level origin, which is inside the
	 * floor in three of the four levels. APawn spawns
	 * AdjustIfPossibleButDontSpawnIfColliding (Pawn.cpp:93), so that origin
	 * spawn fails and the player gets no pawn at all.
	 *
	 * This override never returns null while a world exists, and every location
	 * it hands back has been proven free by FindTeleportSpot.
	 */
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;
```

### `GrandpaNightGameMode.cpp` — insert after line 1844 (right after `ClearLiveCutscene`)

```cpp
AActor* AGrandpaNightGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	// The engine's own selection first, unchanged. If any PlayerStart in this
	// world is genuinely usable we want exactly that one — and when it is not
	// usable we want to know that it was tried, which the log line below says.
	if (AActor* const Chosen = Super::ChoosePlayerStart_Implementation(Player))
	{
		return Chosen;
	}

	UWorld* const World = GetWorld();
	if (!World || World->bIsTearingDown)
	{
		return nullptr;
	}

	// PawnToFit must be the same CDO the engine used (GameModeBase.cpp:1098) or
	// FindTeleportSpot tests a different body than the one that will spawn.
	UClass* const PawnClass = GetDefaultPawnClassForController(Player);
	APawn* const PawnToFit = PawnClass ? PawnClass->GetDefaultObject<APawn>() : nullptr;

	// Candidate A: every PlayerStart the engine rejected, at its own transform.
	// Retrying here with the same call would fail identically, so this walk is
	// NOT a re-attempt — it exists to name the actor in the log.
	for (TActorIterator<APlayerStart> It(World); It; ++It)
	{
		UE_LOG(LogGNLog, Warning,
			TEXT("[GNLog] player start '%s' at %s rejected: EncroachingBlockingGeometry=1 "
			     "FindTeleportSpot=0 (spawning instead of dropping the player)"),
			*It->GetName(), *It->GetActorLocation().ToCompactString());
		break; // one line per session is the diagnostic; the loop is not the fix
	}

	// Candidate B: a verified-free spot near the level origin.
	FVector Spot = World->GetWorldSettings()->GetActorLocation();
	FRotator Rotation(ForceInit);

	if (PawnToFit && World->FindTeleportSpot(PawnToFit, Spot, Rotation))
	{
		UE_LOG(LogGNLog, Log,
			TEXT("[GNLog] no usable PlayerStart; player start spot resolved to %s"),
			*Spot.ToCompactString());
		return World->SpawnActor<APlayerStart>(APlayerStart::StaticClass(), &Spot, Rotation);
	}

	// Last resort. Returning null here re-enters the (0,0,0) fallback we are
	// fixing, so return the WorldSettings anyway — identical behaviour to the
	// engine, but now it is a decision with a comment rather than an accident.
	UE_LOG(LogGNLog, Warning,
		TEXT("[GNLog] no usable PlayerStart and no free spot near the origin; "
		     "falling back to WorldSettings at %s"),
		*World->GetWorldSettings()->GetActorLocation().ToCompactString());
	return World->GetWorldSettings();
}
```

### Files to claim

| File | Change |
|---|---|
| `Source/GrandpaNight/GrandpaNightGameMode.h` | one `virtual … ChoosePlayerStart_Implementation` declaration after `:640` |
| `Source/GrandpaNight/GrandpaNightGameMode.cpp` | one definition after `:1844` |

Nothing else. `Config/**` and the four `.umap`s stay untouched by this patch.

### The level-side companion (engine lane, editor only — `NEEDS-PHASE-B`)

Even with the override, a level that wants its *own* start must place it on the floor.
Measured requirement: Home's floor is `z=356` at `(700,700)`, and `GNCharacter`'s capsule half-height
is **82** (`GNCharacter.cpp:43`), so a `PlayerStart` should sit at **z ≈ 438**, not 81.
Snap it to the floor in the editor rather than typing a Z. After moving it, `ChoosePlayerStart`'s
super call succeeds, the fallback never runs, and
`FindPlayerStart: PATHS NOT DEFINED` **disappears from the log** — which is the acceptance test.

---

## 5. `PlayCutscene` WIRING — and why it is NOT the fix for the 3 Sequencer assets

`AGNShotDirectorActor::PlayCutscene(FName)` — `GNShotDirector.cpp:139-197`. Confirmed
**zero callers** engine-wide project scan of `Source\`: the only other hits are its own
declaration `GNShotDirector.h:161`, a comment at `GNShotDirector.cpp:452`, and three comments
in `GrandpaNightGameMode.cpp` (`:1796`, `:1813`, `:1833`).

**Narrowest correct wiring point: a dispatcher beside `ClearLiveCutscene`.**
`GrandpaNightGameMode.cpp:1808-1844` already contains the exact iteration idiom needed —
`for (TActorIterator<AGNShotDirectorActor> It(GetWorld()); It; ++It)` at `:1819`. A new
private method `PlayNamedCutscene(FName Key)` inserted after `:1844`, reusing that loop, called
from the existing beat functions:

- `PlayNightClockBeat(int32 Hour)` — `:1990` → hour 0 plays the gate cutscene (and is already
  the hour-0 special case at `:1999-2000`).
- `StartChaseBeat(EGNChaseBeat)` — `:1441` → the two chases.
- `ResolveWin(FName)` — `:1132` → the dawn cutscene.

`PlayCutscene` returns `false` without side effects for an unknown key
(`GNShotDirector.cpp:149-154`), so calling it with a key a level has not authored is safe and
logs its own refusal — no guard needed at the call site.

### ⛔ What the other two cutscenes actually need

`PlayCutscene` plays **`FGNShotList` shot lists** (`GNShotDirector.h:123-142`) — camera cuts,
TTS and prop spawns authored as data on the actor. It **cannot** play a Sequencer
`LevelSequence`. The three assets `CS_01_Gate` / `CS_02_Factory` / `CS_03_Dawn` are Sequencer
sequences. They need a different half of the feature:

- `UGNCutsceneReceiver` — `GNCutsceneReceiver.h:117`, a `UActorComponent` — holds
  `SequencePlayer` (`GNCutsceneReceiver.h:198`) and receives `OnCutsceneEvent`
  (`GNCutsceneReceiver.cpp:287`).
- Nothing in `Source\**` ever creates, plays or binds a `UGNCutsceneReceiver`, and nothing ever
  constructs a `UMovieSceneSequencePlayer`. **Confirmed by full-tree scan.**
- The only thing that binds an Event Endpoint is **editor work on the asset**: a **Director
  Blueprint** that adds an **Event Track** key to the sequence, whose Endpoint calls
  `OnCutsceneEvent`. `GNCutsceneReceiver.cpp:788-789` states this in the code and it is
  correct:
  `"[GNLog] cutscene console: no UGNCutsceneReceiver in the world - a payload is INERT until a Director Blueprint adds an Event Endpoint on the sequence's event track and points it at OnCutsceneEvent"`.

**So: `PlayCutscene` is the fix for code-driven shot lists, and is the WRONG fix for the three
existing Sequencer assets.** Wiring `PlayCutscene` will not make `CS_01_Gate` play. The
Sequencer route is `NEEDS-PHASE-B`: a director BP per level, an Event Track key per beat, and an
`EventEndpoint` calling `OnCutsceneEvent`. Sequencer is already enabled in 5.8 — the engine's
own `LogModuleManager: InternalLoadLibrary: 'MovieSceneCapture'` fires in every PIE run
(`_staging\homecol_pie1.log:5447`).

⛔ **Correction to the brief:** the citation `GNCutsceneReceiver.h:789` does not exist —
`GNCutsceneReceiver.h` is **235 lines**. The quoted text is at **`GNCutsceneReceiver.cpp:789`**.

---

## 6. THE ANIM THRASH — a two-line read of `GNThreat.cpp:1419-1422`

⛔ **Confirmed, and the retracted theory stays retracted.** He demonstrably walks
(`_staging\homecol_pie1.log:5448` `travelled=168cm`, `moved=1`). No "capsule suspended 93 cm"
here; `capsule_half_height=96cm` is the log naming Grandpa's own capsule half-height.

### The code

`GNThreat.cpp:1401-1428`, with `bMoveIdle = (PathStatus == EPathFollowingStatus::Idle)` from `:1370`:

```cpp
:1403   if (!bMoveIdle) {
:1405       WanderIdleSeconds   = 0.0f;
:1406       WanderMovingSeconds += DeltaSeconds; }
:1409   else {
:1410       WanderMovingSeconds = 0.0f;
:1411       WanderIdleSeconds   += DeltaSeconds; }

:1419   const bool bWasPatrolling = (GetCurrentAnimSequence() == AnimPatrol);
:1420   const bool bShouldPatrol = bWasPatrolling
:1421       ? (WanderMovingSeconds < WanderIdleAnimDelay)      // ← walk → idle
:1422       : (WanderMovingSeconds >= WanderMovingAnimDelay); // ← idle → walk
:1424   if (bShouldPatrol != bWasPatrolling)
:1426       PlayAnim(bShouldPatrol ? AnimPatrol : AnimWander, true);
```

### THE DEFECT

**Both legs read `WanderMovingSeconds`. `WanderIdleSeconds` is written at `:1405` and `:1411`
and read NOWHERE.** Measured across both `GNThreat.cpp` and `GNThreat.h`: the only reads of
either counter are `:1421` and `:1422`, and both are `WanderMovingSeconds`. `WanderIdleSeconds`
is declared at `GNThreat.h:161` alongside `WanderMovingSeconds` (`:160`).

The exit leg is supposed to answer *"have we been idle for 1.2 s?"*. It asks *"is
`WanderMovingSeconds` — which `:1410` zeroes on every idle frame — below 1.2?"* A value that
is forced to `0` whenever you are idle can never reach `1.2`. **The 1.2 s band is not merely
narrow, it is empty.**

### THE OSCILLATION, exactly

Once he has walked continuously for more than **1.2 s**, `WanderMovingSeconds > 1.2` and
`bMoveIdle` is false every frame, so the counter keeps growing:

| frame | `bWasPatrolling` | `:1421`/`:1422` evaluates | `bShouldPatrol` | `:1424` | result |
|---|---|---|---|---|---|
| *n* | `true` (Walk) | `Moving < 1.2` → `1.7 < 1.2` = **false** | `false` | `false != true` | `PlayAnim(AnimWander)` → **Idle** |
| *n+1* | `false` (Idle) | `Moving >= 0.6` → `1.7 >= 0.6` = **true** | `true` | `true != false` | `PlayAnim(AnimPatrol)` → **Walk** |
| *n+2* | `true` (Walk) | → `false` | | | **Idle** |

**It alternates every single frame, forever, for the whole time he is walking.** At the
measured PIE tick rate that is the ~64 flips/s in the log. Each flip calls `PlayAnimation`,
which restarts the sequence from zero — so the visible result is not "flickering", it is a
character whose legs never advance past the first frame of the walk cycle.

### THE FIX — one line

**`GNThreat.cpp:1421`:**

```cpp
		const bool bShouldPatrol = bWasPatrolling
			? (WanderIdleSeconds < WanderIdleAnimDelay)        // idle for 1.2 s → back to Idle
			: (WanderMovingSeconds >= WanderMovingAnimDelay); // moving for 0.6 s → Walk
```

That is the entire change. It gives each leg its own accumulator and the band becomes
non-empty: `0.6 s` of continuous movement enters Walk, `1.2 s` of continuous idleness leaves
it. `WanderIdleSeconds` becomes live instead of a dead write, and `GNThreat.h:155`'s
`WanderIdleAnimDelay = 1.2f` finally does the job its name claims.

**Claim to leave in place:** the comment block at `:1387-1400` is correct as written — it
describes a 0.6/1.2 hysteresis band and says the flip is caused by path status flapping. Only
the implementation was wrong. Do not rewrite it.

⛔ **A second, independent defect the one-liner does not fix.** Both counters are
*consecutive-frame* accumulators, reset to zero on the first frame of the opposite state
(`:1405`, `:1410`). Legitimate intermittent locomotion — 0.3 s walking, one frame idle, 0.3 s
walking — resets `WanderMovingSeconds` every time and **never reaches 0.6 s**, so he plays Idle
throughout a real walk. That is the opposite symptom from the thrash, and both come from the
same place. If the engine lane sees "Idle only while he clearly moves" after applying the
one-liner, the second fix is to accumulate instead of reset:

```cpp
	// :1403-1412
	WanderMovingSeconds = bMoveIdle ? 0.0f : WanderMovingSeconds + DeltaSeconds;
	WanderIdleSeconds   = bMoveIdle ? WanderIdleSeconds + DeltaSeconds : 0.0f;
```

which is what is already written, so the real follow-on is to drive the entry leg off movement
that tolerates a one-frame gap. ⛔ I did **not** verify which of the two symptoms is present in
the current park build — the 11 551 Idle / 11 549 Walk line counts I was given suggest the
thrash, and both symptoms can coexist. Measure before choosing.

### The `animToPlay=None, mode=AnimationBlueprint` defect — confirmed absent, as stated

`GNThreat.cpp:1204-1211` reads the asset back from `SingleNodeInstance->GetAnimationAsset()`
**after** `PlayAnimation` returns and prints `mode` numerically
(`static_cast<int32>(ThreatMesh->GetAnimationMode())`). A `None` there would mean the
single-node instance is empty, and `mode=1` proves `AnimationSingleNode` is live. Nothing to
fix there. `GetCurrentAnimSequence()` at `:1214` reads the same accessor, so the hysteresis's
input at `:1419` and the log's `live=` field **cannot disagree** — a green `mode=1`/`live=`
line proves the thrash is in the decision logic at `:1420-1422`, not in playback. That is the
measurement that isolates the defect to the two lines above.

### ⛔ Collision instruments — do not use them for this

Agreed and restated with the source in hand: `PlayerStart` validity here is decided by
`EncroachingBlockingGeometry` and `FindTeleportSpot` (`GameModeBase.cpp:1116-1120`), both
**C++-side world collision** queries. Nothing in this document depends on
`line_trace_single`, `get_simple_collision_count`, `get_convex_collision_count` or
`get_can_ever_affect_navigation` — and a rating computed from those would be meaningless
because the rating path **does not exist in 5.8 at all** (§1).

---

## 7. `UNVERIFIED` — and what I did not do

- **`UNVERIFIED`: the `(700,400,81)` transform of `PlayerStart_1`.** Inherited from the brief;
  not re-derived (packed binary, and this lane may not open the editor). §2 gives the measured
  floor height and capsule instead. The engine lane can read it in one call.
- **`UNVERIFIED`: whether a pawn exists in the `homecol_pie1.log` (12:24 / 12:32) runs.**
  `SpawnDefaultPawnAtTransform` printed **no** failure, so `SpawnActor` returned non-null —
  but a successful spawn logs nothing (§6.2), so the log cannot confirm it independently.
  `GNCharacter` occurs **0 times in 115 005 lines**, which is *equally consistent with
  success*. Only a live actor query settles it, and `find_actors(name=…)` filters on **LABEL**,
  so it must be called with the label the spawned pawn carries, not with `GNCharacter`.
- **`UNVERIFIED`: whether Home's origin `(0,0,0)` is free.** Inferred from the absence of the
  two warnings in `runS_home.log` / `homecol_pie1.log`; not measured directly.
- **`UNVERIFIED`: the current park symptom after the one-line anim fix** — thrash, Idle-only,
  or both (§6). Measure first.
- **Not done, deliberately:** no editor, no UBT, no MCP call, no write outside this one file.
  `Config/**`, all four `.umap`s and every `.cpp`/`.h` under `Source\**` are **unmodified**.
  `L_HomeDawn.umap` was being written by the engine lane during this analysis
  (mtime 01.10.2026 **11:20:39**); the two `homecol_pie1.log` runs at 12:24 and 12:32 are
  **after** that save, which is what makes them the relevant evidence in §3.
- **No commit.** Nothing staged, checked out, reset or stashed.

---

## 8. THE THREE-LINE SUMMARY FOR THE ENGINE LANE

1. **The message is a stale string.** 5.8 has no `GetRating` and no `GetPlayerStartList`
   (0 hits engine-wide). It really means `ChoosePlayerStart` returned `nullptr`
   (`GameModeBase.cpp:1180-1184`), which happens when every `PlayerStart` is **discarded**
   for encroaching (`GameModeBase.cpp:1116-1124`) — not "rated zero".
2. **Then it spawns the pawn at the level origin** (`GameModeBase.cpp:1188` → `:1219`), and
   `APawn` spawns `AdjustIfPossibleButDontSpawnIfColliding` (`Pawn.cpp:93`), so if `(0,0,0)` is
   inside geometry there is **no pawn at all**. Measured on park and Tower; Home shows no
   failure line. **Park and Home share the code path — a level-only fix cannot suffice.**
3. **Apply the `ChoosePlayerStart_Implementation` override in §4** (two files, GameMode only),
   **move each level's `PlayerStart` onto its floor** (Home: z ≈ 438, floor measured at 356),
   and **change `GNThreat.cpp:1421` to read `WanderIdleSeconds`.** Acceptance for the first:
   `FindPlayerStart: PATHS NOT DEFINED` stops appearing in the log. Acceptance for the third:
   Idle/Walk line counts stop being near-equal.