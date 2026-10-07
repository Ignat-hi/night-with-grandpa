# Boundary + PlayerStart — primary-source verification

**Lane:** W13-7 (WEB-VERIFICATION) · **Date:** 2026-10-06 · **Owner:** this file only.
**Repo edits:** none. `Source/**`, `Content/**`, `Config/**`, `_staging/**` were **read only**.

---

## 0. Method, and the instrument that made it possible

### 0.1 Both web backends were unusable this session — as the brief predicted

| Attempt | Client | Target | Result |
|---|---|---|---|
| 1 | `scrapling.stealthy_fetch` (`solve_cloudflare: true`) | `dev.epicgames.com/documentation/en-us/unreal-engine/playerstart-class-in-unreal-engine` | **`MCP error -32001: Request timed out`** |
| 2 | `ddg-search.search` | `GetPlayerStartRating APlayerStart Unreal Engine source ChoosePlayerStart deprecated removed` | **`MCP error -32001: Request timed out`** |
| 3 | `ddg-search.search` (retry, simpler query) | `unreal engine APlayerStart::GetPlayerStartRating source` | **`MCP error -32001: Request timed out`** |
| 4 | `webfetch` | same Epic URL | **HTTP 200 but no doc text** — body reduced to a bare `Table of Contents` heading and whitespace |
| 5 | `context7` (`/websites/dev_epicgames_unreal-engine`) | PlayerStart / FindPlayerStart algorithm | Returned **only a one-line gloss**, no algorithm |

⛔ **Epic's documentation SPA carries no SSR doc text**, independently reconfirmed here (attempt 4):
the response body was literally `Table of Contents` with empty content beneath it. Attempt 5's
indexed mirror confirms only that *"`APlayerStart` indicates a location where a player can spawn
when the game begins"* — and notably **does not mention any rating mechanism**.

⛔ **A DDG/DuckDuckGo query cannot corroborate a negative.** Four queries returned nothing; a
zero from a timing-out search engine is not evidence of absence. Every absence claim in this
document therefore comes from the local engine tree, where I could prove the instrument (§0.2).

### 0.2 Primary source: the installed UE 5.8.3 engine tree

`C:\Users\Ignat\UE5.8\UE_5.8` — present, and it is **Epic's own shipping source**, which outranks
any doc page for questions about engine behaviour. Every `file:line` below was **re-read in this
session** via `Select-String` and then independently re-verified by indexing
`[System.IO.File]::ReadAllLines` (§0.3). Nothing is inherited from a brief or a predecessor.

### 0.3 Counting discipline — every zero is paired with a positive control

Per `AGENTS.md` §2.4 ("Never report a zero without proving the instrument"), each absence claim
carries a control drawn from the **same file list in the same pass**:

| Claim | Corpus scanned | Control | Control result | Target result |
|---|---|---|---|---|
| `GetPlayerStartRating` absent | **117 369** `.h`/`.cpp` under `Engine\Source` + `Engine\Plugins` | `PlayerStartTag` | **3** | **0** |
| " (same pass) | " | `ChoosePlayerStart` | **13** | — |
| `PawnFallenThroughWorld` absent | same 117 369-file corpus | `FellOutOfWorld` | **10** | **0** |
| " (same pass) | " | `CheckStillInWorld` | **15** | — |
| cloth `bShouldTick` absent | `Engine\Source` + `Engine\Plugins`, 117 369 files | `ForceClothNextUpdateTeleportAndReset` | **16** | **0** bare `bShouldTick` |

⚠ **A scope error I caught and corrected mid-task, recorded because it nearly produced a false
finding.** My first cloth sweep was restricted to `Engine\Plugins\ChaosClothAsset` +
`Engine\Source\Runtime\Experimental` (1 450 files) and returned **2** hits for
`ForceClothNextUpdateTeleportAndReset`, which reads like "the function is nearly unused". The
real call chain lives in `Engine\Source\Runtime\ClothingSystemRuntimeInterface` — **outside that
scope**. The correct whole-engine sweep returned **16**. A too-narrow `grep` produced a number
that was not merely incomplete but pointed the wrong way. `AGENTS.md`'s rule is right for a
reason this session demonstrated twice.

⚠ **`Measure-Object -Line` under-reports.** It reported `GameModeBase.cpp` as **1247** lines; the
true count by `ReadAllLines` is **1467**. Consistent with the standing warning in `AGENTS.md` §2.4.

### 0.4 The headline

> ⛔ **Two of this lane's four questions rest on premises that are FALSE in UE 5.8, and both were
> falsified from primary source, not inferred.**
>
> 1. **`PlayerStart::GetPlayerStartRating` does not exist in UE 5.8.** Zero occurrences in 117 369
>    files. There is no rating, no Blueprint override to make, and no tie-break. `ChoosePlayerStart`
>    picks **uniformly at random**.
> 2. **Chaos Cloth has no `bShouldTick` property in UE 5.8**, and the function the prior lane
>    blamed — `ForceClothNextUpdateTeleportAndReset_AnyThread()` — is an **explicit no-op** in the
>    exact code path that would be involved.
>
> Additionally: **`KillZ` cannot address this project's defect at all** — not "would be a
> band-aid", but **arithmetically out of range** by a factor of ~2.4 (§3).

---

## 1. Sub-question 1 — How does UE 5.x choose a `PlayerStart`?

### 1.1 Answer

There is **no scoring whatsoever**. `AGameModeBase::ChoosePlayerStart_Implementation` partitions
all `APlayerStart` actors in the world into two buckets by a **collision-encroachment test** and
then picks **one uniformly at random** with `FMath::RandRange`.

```
FindPlayerStart_Implementation (GameModeBase.cpp:1149)
 ├─ if (IncomingName non-empty) → first PlayerStart whose PlayerStartTag == FName(*IncomingName)  :1157-1164
 ├─ if (ShouldSpawnAtStartSpot(Player)) → Player->StartSpot                                             :1168-1173
 └─ ChoosePlayerStart(Player)                                                                        :1180
      ├─ if (!ClothTickFunction... ) — n/a; the APlayerStartPIE special case:                          :1106-1111
      │     APlayerStartPIE found → take it immediately, BREAK
      ├─ else if (!World->EncroachingBlockingGeometry(PawnToFit, Loc, Rot)) → UnOccupiedStartPoints   :1116-1119
      ├─ else if (World->FindTeleportSpot(PawnToFit, Loc, Rot))              → OccupiedStartPoints     :1120-1123
      └─ FoundPlayerStart = <bucket>[FMath::RandRange(0, bucket.Num()-1)]   ← RANDOM, both branches  :1130, :1134
```

### 1.2 Primary sources and exact quotes

**(a) `ChoosePlayerStart` uses `FMath::RandRange` — the choice is random, per run.**
`Engine\Source\Runtime\Engine\Private\GameModeBase.cpp:1130`

```cpp
FoundPlayerStart = UnOccupiedStartPoints[FMath::RandRange(0, UnOccupiedStartPoints.Num() - 1)];
```

and identically at `:1134` for the occupied bucket.

**(b) The only filter is collision encroachment, evaluated against the GameMode's *default pawn
CDO*.** `GameModeBase.cpp:1097-1116`

```cpp
UClass* PawnClass = GetDefaultPawnClassForController(Player);
APawn* PawnToFit = PawnClass ? PawnClass->GetDefaultObject<APawn>() : nullptr;
...
if (!World->EncroachingBlockingGeometry(PawnToFit, ActorLocation, ActorRotation))
```

⛔ Note `PawnToFit` is the **CDO of the GameMode's default pawn class**, *not* the actual spawned
pawn and not the player's real collision. A GameMode whose `DefaultPawnClass` disagrees with the
pawn in use tests the wrong capsule.

**(c) `GetPlayerStartRating` does not exist.** `PlayerStart.h` (42 lines, read in full) declares
only `PlayerStartTag`; `PlayerStart.cpp` (76 lines, read in full) contains **no rating function**.
Corpus result: **0 hits / 117 369 files** with two positive controls.

**(d) The `PATHS NOT DEFINED or NO PLAYERSTART with positive rating` message is vestigial text
that describes a mechanism which no longer exists.** `GameModeBase.cpp:1181-1189`

```cpp
AActor* BestStart = ChoosePlayerStart(Player);
if (BestStart == nullptr)
{
    // No player start found
    UE_LOGF(LogGameMode, Log, "FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating");

    // This is a bit odd, but there was a complex chunk of code that in the end always resulted in this, so we may as well just 
    // short cut it down to this.  Basically we are saying spawn at 0,0,0 if we didn't find a proper player start
    BestStart = World->GetWorldSettings();
}
```

The word "Rating" occurs **exactly once in the entire 1467-line file — inside this log string.**
Epic's own comment calls the string "a bit odd" and explains it is a shortcut for a deleted code
path. **The message is a lie about its own cause**, which is precisely why it has been misread.

**(e) The header points you at the override as the intended extension point — and confirms the
rating is not a thing you configure.** `PlayerStart.h:24`

```cpp
/*~ To take more control over PlayerStart selection, you can override the virtual AGameModeBase::FindPlayerStart and AGameModeBase::ChoosePlayerStart functions. */
```

The documented remedy is a **GameMode override**, not a per-actor rating.

**(f) `TActorIterator` order — stable in editor, not guaranteed in cooked builds.**
`Engine\Source\Runtime\Engine\Public\EngineUtils.h:218-230` (editor path):

```cpp
if (InWorld->PersistentLevel)
{
    LocalWorldActors.Append(InWorld->PersistentLevel->Actors);
}
// Add streaming levels actors
for (ULevel* Level : InWorld->GetLevels())
```

…versus the **non-editor** path, `EngineUtils.h:256-258`:

```cpp
#else // WITH_EDITOR
    constexpr EObjectFlags ExcludeFlags = RF_ClassDefaultObject;
    GetObjectsOfClass(InClass, reinterpret_cast<TArray<UObject*>&>(ActorArray), true, ExcludeFlags, EInternalObjectFlags::Garbage);
#endif
```

Editor order = `ULevel::Actors` array order (package load order — deterministic per build, but
semantically arbitrary and re-ordered by any re-save). Shipping order = object-hash/registry walk,
which carries **no ordering guarantee at all**.

### 1.3 Corroboration

Two independent primary sources agree that no rating exists: the **corpus sweep** (0/117 369 with
positive controls) and the **header's own guidance** (`.h:24` names `FindPlayerStart`/
`ChoosePlayerStart` as the override points and offers no per-actor rating property). The indexed
Epic docs mirror (attempt 5) describes `APlayerStart` only as "a location where a player can spawn"
and mentions no rating.

### 1.4 Verdict

⛔ **The project's prior finding was wrong in its mechanism and right only by accident.**

- **"rejected with `PATHS NOT DEFINED or NO PLAYERSTART with positive rating`"** — the *rejection*
  reading is **possible** (see below), but the *"positive rating"* half is **meaningless in 5.8**.
  The message fires on exactly one condition: `ChoosePlayerStart` returned `nullptr`, which
  requires **both** buckets empty — i.e. **no unencroached start AND no start that `FindTeleportSpot`
  could rescue.** It does *not* distinguish "zero `PlayerStart` actors" from "every start encroach-
  ing geometry", and it never had a rating to report.
- **"adding a second `PlayerStart` was the fix"** — consistent with the source: a second start that
  is unencroached lands in `UnOccupiedStartPoints` and makes `ChoosePlayerStart` return non-null.
- ⛔ **"which then made the engine pick the wrong one" is the real defect, and it is not a
  selection heuristic going wrong — it is `:1130` throwing a die.** With ≥2 unencroached starts the
  choice is **uniformly random per spawn**, so the level will intermittently place the player at
  the other start and **no amount of re-running, re-baking or re-saving makes it deterministic.**
  The correct fix is a **GameMode override** (`ChoosePlayerStart`), which is what `PlayerStart.h:24`
  prescribes — not a third `PlayerStart`, and not a rating.

### 1.5 Project-side status — explicitly NOT measured

⛔ **UNVERIFIED in this project.** I read the source and found **no** override:

- `Source\GrandpaNight\GrandpaNightGameMode.cpp:180` is a **comment** mentioning `PlayerStart_0`.
- `Source\GrandpaNight\Tests\GameplayTowerTests.cpp:874` states: *"There is no ChoosePlayerStart /
  RestartPlayer override anywhere in"*.

This is a **source read**, not a runtime measurement. **No PIE session was run by this lane**, so
that the stock path is what actually executes in `L_ParkNight` remains **UNVERIFIED**. What *is*
established: if no override exists, the stock algorithm in §1.1 governs, and it is random.

⚠ One consistency note worth recording: `GameplayTowerTests.cpp:884-885` hardcodes **two**
`PlayerStart`s for `L_TowerNight` (`PlayerStart_0` at 300,350,0 and `PlayerStart_1` at 0,400,90).
By `:1130` that level's spawn is **non-deterministic**. Whether that is intended is **UNVERIFIED**.

---

## 2. Sub-question 2 — The correct UE 5.8 pattern for an uncrossable boundary

### 2.1 The candidates, each against primary source

#### (A) `NavMeshBoundsVolume` — ❌ **wrong tool: it does not block the player at all**

A `NavMeshBoundsVolume`'s brush is set to **no collision** and is used **only** to tell the
navigation system where to build. `NavMeshBoundsVolume.cpp:36`

```cpp
GetBrushComponent()->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
```

It contributes its own bounding box as the *generation area*:
`NavigationSystem.cpp:4163-4179`

```cpp
void UNavigationSystemV1::OnNavigationBoundsAdded(ANavMeshBoundsVolume* NavVolume)
{
    ...
    UpdateRequest.NavBounds.AreaBox = NavVolume->GetComponentsBoundingBox(true);
    UpdateRequest.NavBounds.Level = NavVolume->GetLevel();
    UpdateRequest.NavBounds.SupportedAgents = NavVolume->SupportedAgents;
    UpdateRequest.UpdateRequest = FNavigationBoundsUpdateRequest::Added;
```

…registered as `RegisteredNavBounds` (`NavigationSystem.cpp:4345-4346`) and propagated to the
generators as dirty areas (`NavigationSystem.cpp:4370`):

```cpp
AddDirtyAreas(UpdatedAreas, ENavigationDirtyFlag::All | ENavigationDirtyFlag::NavigationBounds, "Navigation bounds update");
```

⛔ **THE NAMED FAILURE MODE, from primary source.** Epic's own comment on this actor states that
being flush with a surface can prevent generation — `NavMeshBoundsVolume.cpp:104-105`:

```cpp
// For ANavMeshBoundsVolume, do not use placement extent so that the volume embeds into the surface.
// When flush with the surface, the collision might not be in the volume and the navmesh might not generate.
```

And the degenerate case is explicit — `RecastNavMeshGenerator.cpp:5808-5809`:

```cpp
// Nowhere to build — remove all existing tiles so the mesh is empty but structurally valid.
// This prevents stale tile data from persisting after all NavMeshBoundsVolumes are removed.
```

**Consequence for this project:** a `NavMeshBoundsVolume` shrunk to the play area would **leave
the player with collision floor but Grandpa with no navmesh outside the volume** — he would path
nowhere beyond the boundary, while the player walks off the edge. This does not solve the reported
defect (the *player* leaving the world) and **creates a second, worse defect** at the same instant.
It also has zero effect on the player's own locomotion. **Do not use it as a boundary.**

#### (B) `SafeMoveUpdatedComponent` / `ComputeSlideVector` clamp — ✅ the correct mechanism

`Engine\Source\Runtime\Engine\Classes\GameFramework\MovementComponent.h:316`

```cpp
ENGINE_API virtual bool SafeMoveUpdatedComponent(const FVector& Delta, const FQuat& NewRotation, bool bSweep, FHitResult& OutHit, ETeleportType Teleport = ETeleportType::None);
```

`CharacterMovementComponent.h:2076`

```cpp
ENGINE_API virtual FVector ComputeSlideVector(const FVector& Delta, const float Time, const FVector& Normal, const FHitResult& Hit) const override;
```

Both are `virtual` on the movement component, which is **the documented override seam** and the
only candidate that clamps motion *before* the actor ever leaves the world. `SafeMoveUpdatedComponent`
is called from ~20 sites inside `CharacterMovementComponent.cpp` (`:4456, :4765, :4778, :5032,
:5142, :5201, :5218, :5241, :5563, :5587, :6064, :6328, :6930`), so an override is genuinely on the
hot path.

⚠ **Implementation trap, from the engine's own header** (`MovementComponent.h:313`):

```cpp
 * @note Also when overriding, make sure to include `using UMovementComponent::SafeMoveUpdatedComponent` next to the declaration. The FRotator version will be hidden otherwise and cause compilation issues when invoked.
```

There is an **`FRotator` overload** (`:317`, inline at `:484-486`). Overriding the `FQuat` form
without the `using` declaration **hides** the `FRotator` form and breaks compilation at call sites.

**Cost:** a per-move planar clamp — negligible. **Silently breaks:** if implemented as a hard
position snap rather than a delta clamp, you fight `SafeMoveUpdatedComponent`'s own penetration
resolution (`MovementComponent.h:64` lists `ResolvePenetration()` as its companion) and can
oscillate at the boundary. Clamp the **delta** and let the engine sweep.

#### (C) `APhysicsVolume` — ❌ **does not block movement; it retunes physics**

`PhysicsVolume.cpp` (read in full):

```cpp
APhysicsVolume::APhysicsVolume(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	static FName CollisionProfileName("OverlapAllDynamic");
	GetBrushComponent()->SetCollisionProfileName(CollisionProfileName);

	FluidFriction = UPhysicsSettings::Get()->DefaultFluidFriction;
	TerminalVelocity = UPhysicsSettings::Get()->DefaultTerminalVelocity;
```

```cpp
void APhysicsVolume::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	GetWorld()->AddPhysicsVolume(this);
}
```

The profile is **`OverlapAllDynamic`** — it *overlaps*, it never blocks. Its only effects are
`FluidFriction`, `TerminalVelocity` and fall damage (`PhysicsVolume.h:33-35`). Using it as a wall
is a category error.

#### (D) `bEnablePhysicsInteraction` — ❌ **irrelevant to boundaries**

`CharacterMovementComponent.h:558`

```cpp
uint8 bEnablePhysicsInteraction:1;
```

This governs **impulse exchange with simulated physics bodies** (`ApplyImpactPhysicsForces`,
`:2049-2053`). It concerns pushing crates, not stopping the player at a map edge. **No bearing.**

### 2.2 Verdict

**Primary mechanism: a delta clamp in an overridden `SafeMoveUpdatedComponent` (and, if visual
behaviour matters, `ComputeSlideVector`) on the `UCharacterMovementComponent`.** It is the only
candidate that acts *before* the actor leaves the world, it is on the documented `virtual` seam,
and it cannot desynchronise the AI.

⛔ **`NavMeshBoundsVolume` must not be used as the boundary** — with the reason stated in
`NavMeshBoundsVolume.cpp:36` (no collision) and the desync named above: volume smaller than the
walkable geometry ⇒ **the player has floor where the navmesh does not**, which is the exact
"AI has no floor where the player can walk" failure mode. Shrinking the existing volume to the play
area would, at the boundary, *both* fail to stop the player *and* remove Grandpa's floor.

---

## 3. Sub-question 3 — Is `KillZ` a legitimate fix, or a band-aid?

### 3.1 Answer: it addresses neither — for **this** defect it cannot fire at all

**What UE does below `KillZ`, from source.** `Engine\Source\Runtime\Engine\Private\Actor.cpp:2326-2331`

```cpp
if( GetActorLocation().Z < WorldSettings->KillZ )
{
    UDamageType const* const DmgType = WorldSettings->KillZDamageType ? WorldSettings->KillZDamageType->GetDefaultObject<UDamageType>() : GetDefault<UDamageType>();
    FellOutOfWorld(*DmgType);
    return false;
}
```

`Actor.cpp:3373-3383`

```cpp
void AActor::FellOutOfWorld(const UDamageType& dmgType)
{
	// Only authority or non-networked actors should be destroyed, otherwise misprediction can destroy something the server is intending to keep alive.
	if (HasAuthority() || GetLocalRole() == ROLE_None)
	{
		DisableComponentsSimulatePhysics();
		SetActorHiddenInGame(true);
		SetActorEnableCollision(false);
		Destroy();
	}
}
```

**It destroys the actor. It does not teleport, and it does not leave it live.**

**Does it fire in PIE?** Yes — via the character movement tick,
`Engine\Source\Runtime\Engine\Private\Components\CharacterMovementComponent.cpp:1709-1714`

```cpp
	// See if we fell out of the world.
	const bool bIsSimulatingPhysics = UpdatedComponent->IsSimulatingPhysics();
	if (CharacterOwner->GetLocalRole() == ROLE_Authority && (!bCheatFlying || bIsSimulatingPhysics) && !CharacterOwner->CheckStillInWorld())
	{
		return;
	}
```

In single-player PIE the local pawn holds `ROLE_Authority`, so the check runs. ⚠ On a **network
client** it deliberately does **not** (`Actor.cpp:2312-2316`, the misprediction guard).

**Is it gated?** Yes, and silently. `Actor.cpp:2321-2324`

```cpp
if (!WorldSettings->AreWorldBoundsChecksEnabled())
{
	return true;
}
```

…backed by `WorldSettings.h:404-406` (`uint8 bEnableWorldBoundsChecks:1`). ⛔ If that flag is off,
`KillZ` is **inert** and logs nothing.

⚠ Also note `APlayerController::FellOutOfWorld` is an **empty no-op** —
`Engine\Source\Runtime\Engine\Private\PlayerController.cpp:1067`:

```cpp
void APlayerController::FellOutOfWorld(const UDamageType& dmgType) {}
```

So a fall below `KillZ` leaves the **PlayerController alive** and destroys the **pawn** — which
presents as a camera floating in an empty world unless something re-spawns.

### 3.2 ⛔ The decisive arithmetic: `KillZ` is out of range for this bug

`KillZ`'s CDO default — `Engine\Source\Runtime\Engine\Private\WorldSettings.cpp:116`

```cpp
	KillZ = -UE_OLD_HALF_WORLD_MAX1;		// LWC_TODO: HALF_WORLD_MAX1? Something else?
```

`Engine\Source\Runtime\Engine\Public\EngineDefines.h:37-39`

```c
#define UE_OLD_WORLD_MAX			2097152.0						/* UE4 maximum world size */
#define UE_OLD_HALF_WORLD_MAX		(UE_OLD_WORLD_MAX * 0.5)		/* UE4 half maximum world size */
#define UE_OLD_HALF_WORLD_MAX1		(UE_OLD_HALF_WORLD_MAX - 1)	/* UE4 half maximum world size minus one */
```

⇒ **`KillZ` = −1 048 575** by default.

⛔ And **`KillZ` is not authored in this project** — `Config\DefaultEngine.ini` contains **no**
`KillZ`, no `bEnableWorldBoundsChecks`, and no `WorldBounds` line (verified by direct search; the
navigation block at `:869-918` is unrelated).

**Therefore:** the measured fall to **z = −445 819** stops at **~42.5 %** of the way to a `KillZ`
that is **2.35× deeper**. `KillZ` **would never have fired.** Even if authored at a useful depth,
it would fire only *after* a ~2–3 second fall and would **destroy the pawn** rather than refuse the
move.

### 3.3 Verdict — root cause vs symptom

Against this project's own *root cause over symptom* rule:

- **It is not a band-aid here, because it is not a fix here.** It is **out of range** (§3.2).
- Even in-range, it is **symptomatic by construction**: it permits unbounded fall, then destroys.
  It leaves the root cause — *the player can walk off a floor that has no edge* — fully intact.
- It also carries two silent costs: `bEnableWorldBoundsChecks` can disable it **without a log**,
  and it **destroys the pawn while leaving the PlayerController alive** (`PlayerController.cpp:1067`).
- A robust belt-and-braces `KillZ` is still defensible as a **last-resort net** *alongside* a
  movement clamp — but it must be **authored** (it is a `config` property,
  `WorldSettings.h:598`) and it must not be mistaken for the boundary itself.

**Recommendation:** fix the cause with the `SafeMoveUpdatedComponent` clamp (§2.2). Add an authored
`KillZ` only as a backstop, and expect the pawn to be destroyed when it trips.

---

## 4. Sub-question 4 — Chaos Cloth `bShouldTick`

### 4.1 Answer: the property does not exist in 5.8, and the blamed function is a no-op

**`bShouldTick` is not an authorable Chaos Cloth property.** Corpus result: **0 bare `bShouldTick`**
across 117 369 files (control `ForceClothNextUpdateTeleportAndReset` = 16). The 57 textual
`bShouldTick*` hits decompose into unrelated engine-internal identifiers —
`bShouldTickTasks` (16), `bShouldTickAnimation` (10), `bShouldTickThisFrame` (7),
`bShouldTickForThisFrame` (5), `bShouldTickBeManaged` (4), `bShouldTickEditorWorld` (4),
`bShouldTickComponent` (3), `bShouldTickForTracking` (3), `bShouldTickGrass` (3),
`bShouldTickBasedOnVisibility` (2), `bShouldTickHeartBeat` (2), `bShouldTickNotifyState` (2), plus
five singletons — **none cloth-related**.

`UChaosClothAsset` (`ChaosClothAsset.h`) declares **no `bShouldTick`**, and its `UPROPERTY` set
contains no tick gate at all.

**The blamed function is explicitly empty.**
`Engine\Plugins\ChaosClothAsset\Source\ChaosClothAssetEngine\Private\ChaosClothAsset\ClothAssetSKMClothingSimulation.cpp:200-203`

```cpp
void FSKMClothingSimulation::ForceClothNextUpdateTeleportAndReset_AnyThread()
{
	// Do nothing here. This is handled in FillContextAndPrepareTick
}
```

And the interface's default implementation is also empty —
`Engine\Source\Runtime\ClothingSystemRuntimeInterface\Public\ClothingSimulationInterface.h:281`:

```cpp
virtual void ForceClothNextUpdateTeleportAndReset_AnyThread() override {}
```

**The actual tick gate** — `Engine\Source\Runtime\Engine\Private\Components\SkeletalMeshComponent.cpp:848-865`

```cpp
bool USkeletalMeshComponent::ShouldRunClothTick() const
{
	if(bClothingSimulationSuspended)
	{
		return false;
	}

	if(!CanSimulateClothing())
	{
		return false;
	}

	if (GetSkeletalMeshAsset()->HasActiveClothingAssetsForLOD(GetPredictedLODLevel()))
	{
		return true;
	}

	return	false;
```

**The reset path — and its condition is the *opposite* of the prior lane's claim.**
`SkeletalMeshComponent.cpp:2049-2078`

```cpp
		UpdateClothTickRegisteredState();
		if(!ClothTickFunction.IsTickFunctionRegistered())
		{
			// Do any cloth work that needs to be done when it doesn't tick.
			...
			// If we are suspended, we will not simulate clothing, but as clothing is simulated in local space
			// relative to a root bone we need to extract simulation positions as this bone could be animated.
			if (!CVarEnableClothPhysics.GetValueOnGameThread() || bClothingSimulationSuspended)
			{
				for (FClothingSimulationInstance& ClothingSimulationInstance : ClothingSimulationInstances)
				{
					// First update the simulation context, since the simulation isn't ticking
					// and it is still required to get the correct simulation data and bounds.
					constexpr bool bIsInitialization = false;
					ClothingSimulationInstance.FillContextAndPrepareTick(this, DeltaTime, bIsInitialization);
				}

				WritebackClothingSimulationData();
			}
			else
			{
				// Since cloth isn't ticking, force a teleport and reset the next time it does.
				ForceClothNextUpdateTeleportAndReset();
			}
		}
```

### 4.2 The inversion — the prior lane's causal claim is backwards

| | Condition | Branch taken | Result |
|---|---|---|---|
| **"don't tick"** (CVar off **or** suspended) | tick not registered | `if` @ `:2059` | `FillContextAndPrepareTick` + `WritebackClothingSimulationData` — **holds the last sim pose, NO reset** |
| **"should tick but isn't registered"** | `p.ClothPhysics` **on** and not suspended, yet `ClothTickFunction` unregistered | `else` @ `:2075` | **`ForceClothNextUpdateTeleportAndReset()`** |

The reset fires when the engine believes cloth **ought** to be simulating but its tick is
unregistered — i.e. a *stale/inconsistent* state, **not** a deliberate "off" switch. Setting any
"disable" flag puts you in the branch that **preserves** the cloak.

And the flag it sets is a teleport mode, not a destroy —
`Engine\Source\Runtime\Engine\Private\SkeletalMeshComponentPhysics.cpp:4019-4022`:

```cpp
void USkeletalMeshComponent::ForceClothNextUpdateTeleportAndReset()
{
	ClothTeleportMode = EClothingTeleportMode::TeleportAndReset;
}
```

### 4.3 The real authorable properties, and the CDO default that matters

`Engine\Source\Runtime\Engine\Classes\Components\SkeletalMeshComponent.h:761-766`

```cpp
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = Clothing)
	uint8 bAllowClothActors:1;

	/** Disable cloth simulation and play original animation without simulation */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category=Clothing)
	uint8 bDisableClothSimulation:1;
```

**Both are `UPROPERTY(EditAnywhere, BlueprintReadWrite)` ⇒ authorable on a Blueprint-derived
skeletal mesh component.** Their doc comments are the distinction that matters:
`bAllowClothActors` — *"Toggles creation of cloth simulation. Distinct from the simulation toggle
below in that, if off, avoids allocating the actors entirely instead of just skipping the
simulation step."* (`.h:757-760`)

`suspended` is **not** authorable — `SkeletalMeshComponent.h:929-930`:

```cpp
	/** Whether the clothing simulation is suspended (not the same as disabled, we no longer run the sim but keep the last valid sim data around) */
	uint8 bClothingSimulationSuspended:1;
```

It is `protected` with **no `UPROPERTY`** — code-only.

**The CDO default that is actually consulted:** a **console variable**, not a property —
`SkeletalMeshComponentPhysics.cpp:59`

```cpp
	TAutoConsoleVariable<int32> CVarEnableClothPhysics(TEXT("p.ClothPhysics"), 1, TEXT("If 1, physics cloth will be used for simulation."), ECVF_Scalability);
```

**`p.ClothPhysics` default = 1 (enabled), and it is `ECVF_Scalability`** — i.e. a scalability
system may override it per quality tier. `CanSimulateClothing()` (`SkeletalMeshComponent.cpp:871-889`)
additionally requires `bAllowClothActors`, `HasActiveClothingAssets()`, a LOD within
`p.ClothPhysics.LODThreshold`, and `!IsNetMode(NM_DedicatedServer)`.

### 4.4 Verdict

- ⛔ **`bShouldTick` is not a real 5.8 property.** There is nothing to author and no Blueprint
  override to inspect. Any UI, note or test referring to it is describing a pre-5.0 API.
- ⛔ **The "when false, the engine resets the cloak" mechanism is refuted.** The only caller path
  to `ForceClothNextUpdateTeleportAndReset()` (`:2075`) requires cloth to be **enabled** and its
  tick **unregistered**; the disabled path (`:2059`) *preserves* the pose.
- ⛔ **The one function the prior lane named is a literal no-op** in the SKM asset path, and its
  interface default is empty too.
- ✅ **The safe default is real but it is a CVar, not a CDO property**: `p.ClothPhysics = 1`.
  Being `ECVF_Scalability`, it is not fully under content control.
- ⛔ **UNVERIFIED, and stated as such: `BP_Threat` is a Blueprint, so the *authored* value of
  `bAllowClothActors` / `bDisableClothSimulation` on it was not read by this lane and is not
  reported here.** The CDO default is safe; the authored value is a separate, unmeasured fact.

---

## 5. UNVERIFIED register — explicit, complete

| # | Item | Why unresolved | What was searched |
|---|---|---|---|
| U1 | **Whether stock `ChoosePlayerStart` is what actually runs in `L_ParkNight`.** | Source read shows **no** override (`GrandpaNightGameMode.cpp:180` is a comment; `GameplayTowerTests.cpp:874` asserts none), but this lane ran **no PIE**. | `Source/**` read-only grep for `FindPlayerStart|ChoosePlayerStart|SpawnDefaultPawnFor|PlayerStart` |
| U2 | **`GetPlayerStartRating`'s removal history.** "Removed" is inferred from total absence in 5.8; the version it left is **not** established. | `Engine\Documentation` contains **0 files** (docs stripped from this install) — no shipped changelog/API notes to check. Both search backends timed out (4 attempts). | `Engine\Documentation` (0 files); 4 × DDG/search; 1 × `webfetch`; 1 × `context7` |
| U3 | **`TActorIterator` order stability in a *cooked Shipping* build of this project.** | Requires an actual cooked build + instrumented run. Editor-path source read only. | `EngineUtils.h:218-230` (editor), `:256-258` (non-editor) |
| U4 | **The authored value of `bAllowClothActors` / `bDisableClothSimulation` on `BP_Threat`.** | Requires loading the Blueprint; `Content/**` out of scope for this lane. | `SkeletalMeshComponent.h:761-766` (declarations only) |
| U5 | **Whether any scalability tier sets `p.ClothPhysics = 0`** at runtime. | `ECVF_Scalability` means a device profile or quality level may override it; no device-profile ini was read. | `SkeletalMeshComponentPhysics.cpp:59` |
| U6 | **Whether the park's `NavMeshBoundsVolume` currently matches the ground mesh extent.** | Level/actor measurement; out of scope (read-only lane, no editor). | `NavMeshBoundsVolume.cpp`, `NavigationSystem.cpp` (mechanism only) |
| U7 | **Whether `GNVerbDriver`'s existing floor guard is the right seam to clamp in.** | Named in the brief as pre-existing; not located or read by this lane. | not searched |
| U8 | **Epic's *intended* 5.8 guidance for player boundaries.** | The doc SPA returns no SSR text (attempt 4) and the indexed mirror has no such page (attempt 5). | 2 × Epic docs, 1 × context7 |

⚠ **One inherited-pointer correction.** The brief's `AGENTS.md` §2.4 navmesh table was itself
re-pointed on 2026-10-06 (lane W13-5). I re-read `Config\DefaultEngine.ini` in this session and
confirm `:869 bForceRebuildOnLoad=True`, `:871` the `NavigationSystemV1` header, `:916`
`!SupportedAgents=ClearArray`, `:917` `AgentRadius=44.000000,AgentHeight=192.000000` — the current
values, matching that lane. I did **not** audit the `.cpp` line numbers in that table; they are
**out of this lane's scope** and are **not** re-verified here.

---

## 6. Corrections this lane makes to premises it was given

Recorded explicitly, because in this project an inherited claim that reads as verified is worse
than one that is absent.

1. ⛔ **"`PlayerStart::GetPlayerStartRating` … whether a Blueprint override is typical"** — the
   method **does not exist in UE 5.8** (0/117 369, controls 3 and 13). There is nothing to
   override; the extension seam is the **GameMode**. *(Sub-Q1)*
2. ⛔ **"adding a second `PlayerStart` … made the engine pick the wrong one"** — the engine does
   not *prefer wrongly*; `GameModeBase.cpp:1130` selects **uniformly at random** among unencroached
   starts. With ≥2 starts the spawn is non-deterministic. *(Sub-Q1)*
3. ⛔ **"the message says a PlayerStart was 'rejected' … positive rating"** — the "rating" half is
   **vestigial text**; `GameModeBase.cpp:1186-1187` is Epic calling the string "a bit odd". The
   message reports only `ChoosePlayerStart == nullptr`. *(Sub-Q1)*
4. ⛔ **"`bShouldTick` exists as an authorable property, and its CDO default in 5.8"** — it **does
   not exist** (0/117 369, control 16). The real gate is the CVar `p.ClothPhysics` (default **1**)
   plus the authorable `bAllowClothActors` / `bDisableClothSimulation`. *(Sub-Q4)*
5. ⛔ **"when it is false the engine calls `ForceClothNextUpdateTeleportAndReset()` which resets
   the cloak"** — **inverted**. The disabled branch *preserves* the pose; the reset fires on the
   *enabled-but-unregistered* branch (`:2075`). And the named function is a **no-op**
   (`ClothAssetSKMClothingSimulation.cpp:200-203`). *(Sub-Q4)*
6. ✅ **Carried forward as given** (not re-derived, per brief): park authored in **metres at actor
   scale 100**; ground mesh `SM_Ground_Park_Geo`; half-extent ≈6000 cm; a floor guard already
   exists in `GNVerbDriver` and did not catch the fall; **17 hits / 5 logs** of
   `z → −445 819`. ⛔ The **cause** of that fall remains **UNVERIFIED** — this lane researched the
   available mechanisms, and did not reproduce or diagnose it.

---

## 7. Evidence index — 16 distinct primary sources, all re-read this session

| # | Source (all under `C:\Users\Ignat\UE5.8\UE_5.8\Engine\`) | Lines cited |
|---|---|---|
| 1 | `Source\Runtime\Engine\Private\GameModeBase.cpp` | 1097-1138, 1149-1192, 1467 (len) |
| 2 | `Source\Runtime\Engine\Classes\GameFramework\PlayerStart.h` | 24, 27-28 (42 lines, full) |
| 3 | `Source\Runtime\Engine\Private\PlayerStart.cpp` | 76 lines, full |
| 4 | `Source\Runtime\Engine\Public\EngineUtils.h` | 64, 218-230, 256-258 |
| 5 | `Source\Runtime\Engine\Private\Actor.cpp` | 2300-2344, 3373-3383 |
| 6 | `Source\Runtime\Engine\Classes\GameFramework\WorldSettings.h` | 404-406, 598-603, 904 |
| 7 | `Source\Runtime\Engine\Private\WorldSettings.cpp` | 116 |
| 8 | `Source\Runtime\Engine\Public\EngineDefines.h` | 37-39, 41-43, 51-53 |
| 9 | `Source\Runtime\Engine\Private\Components\CharacterMovementComponent.cpp` | 1709-1714 |
| 10 | `Source\Runtime\Engine\Classes\GameFramework\CharacterMovementComponent.h` | 558, 2049-2061, 2076 |
| 11 | `Source\Runtime\Engine\Classes\GameFramework\MovementComponent.h` | 64, 313-317, 484-486 |
| 12 | `Source\Runtime\Engine\Private\PlayerController.cpp` | 1067 |
| 13 | `Source\Runtime\NavigationSystem\Private\NavMesh\NavMeshBoundsVolume.cpp` | 36, 104-105, 117-128 |
| 14 | `Source\Runtime\NavigationSystem\Private\NavigationSystem.cpp` | 4163-4180, 4345-4346, 4370 |
| 15 | `Source\Runtime\NavigationSystem\Private\NavMesh\RecastNavMeshGenerator.cpp` | 5806-5817 |
| 16 | `Source\Runtime\Engine\Private\PhysicsVolume.cpp` + `Classes\GameFramework\PhysicsVolume.h` | full / 33-35 |
| 17 | `Plugins\ChaosClothAsset\...\ClothAsset.h` | 41, full UPROPERTY set |
| 18 | `Engine\Source\Runtime\Engine\Classes\Components\SkeletalMeshComponent.h` | 757-766, 929-930 |
| 19 | `Engine\Source\Runtime\Engine\Private\Components\SkeletalMeshComponent.cpp` | 848-865, 891-898, 2045-2078 |
| 20 | `Engine\Source\Runtime\Engine\Private\SkeletalMeshComponentPhysics.cpp` | 59, 4019-4022 |
| 21 | `Engine\Source\Runtime\ClothingSystemRuntimeInterface\Public\ClothingSimulationInterface.h` | 64, 79, 97, 281 |
| 22 | `Plugins\ChaosClothAsset\...\ClothAssetSKMClothingSimulation.cpp` | 200-203 |

**Web sources fetched successfully: 0 of 5 attempts.** See §0.1 for the per-attempt log.

*End of W13-7.*
