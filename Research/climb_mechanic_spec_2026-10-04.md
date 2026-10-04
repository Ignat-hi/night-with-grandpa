# Vertical movement — what exists, what the blocker actually is, and three costed routes

**Date:** 2026-10-04
**Lane:** READ-ONLY analysis. **One file created: this one.** No build, no tests, no editor, no
`.uasset`, no `.umap`, no `Config/` edit. Engine source **is** present on this machine at
`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source` (verified `Test-Path` = `True`, 5 subdirs), so every
engine claim below is read out of it this session rather than marked `UNVERIFIED` — which is a
deliberate break from `AGENTS.md` §2.4's standing claim that "the engine source tree is not on
this machine."

**Predecessor read first:** `Research/factory_second_floor_2026-10-04.md` (658 lines).

---

## HEADLINE — exactly what a player can do vertically today

**Four verbs, all of them authored in `GNCharacter.cpp`, and every number below is re-derived
from source in this session.**

| # | verb | key | what it actually does | the number |
|---|---|---|---|---|
| **1** | **Step up** | *none — automatic* | `UCharacterMovementComponent::MaxStepHeight`, never written by this project (0 hits across all 71 source files), so the engine default stands | **45.0 cm** free, no key |
| **2** | **Walk up a slope** | *none — automatic* | `SetWalkableFloorZ(0.71f)` (`CharacterMovementComponent.cpp:682`), never written by this project (0 hits) | **44.78°** (`acos 0.71`) |
| **3** | **Jump** | `SpaceBar` | `ACharacter::Jump()` at `GNCharacter.cpp:671`, gated only by `bDead` (`:667`) | apex **117.55 cm**, walk-jump reach **235.10 cm**, sprint-jump reach **391.84 cm** |
| **4** | **Crouch** | `C` | `ACharacter::Crouch()` / `UnCrouch()` toggle at `GNCharacter.cpp:1039`/`:1043`; capsule half-height 82 → **40 cm** | speed **110 cm/s**, noise **×0.45** |

And one non-verb that behaves like a ceiling:

| — | **Fall** | *none — automatic* | `bCanWalkOffLedges = true` (`GNCharacter.cpp:125`); `Landed()` at `:745-748` compares `FallStartZ - Z` against `FallDeathHeight = 150.0` (`GNCharacter.h:1092`) | **fall > 150 cm = `TriggerDeath()`** |

**That is the whole vertical vocabulary.** No climb, no mantle, no vault, no ladder, no swim, no
fly, no crouch-into-cover, no ledge-grab, no zipline. `SetMovementMode` appears **0** times in
`GNCharacter.h` and `GNCharacter.cpp`; `MOVE_Flying`, `MOVE_Custom`, `NavAgentProps`,
`SetNavAgentProperties`, `GetNavAgentPropertiesRef` are **0** across the entire module.

**So the brief's blocker is correct in substance and wrong in its mechanism, in three places.**
Those are §2, and they change the recommendation in §5.

---

## 1. Every vertical-movement verb that exists today, with citations

### 1.1 JUMP — fully implemented, and *not* what the ini says it is

The verb exists, end to end. Nine authored lines of C++:

| what | citation | exact text |
|---|---|---|
| input action | `GNCharacter.cpp:188` | `JumpAction = MakeAction(TEXT("GNIA_Jump"), EInputActionValueType::Boolean);` |
| key | `GNCharacter.cpp:217` | `IMC->MapKey(JumpAction, EKeys::SpaceBar);` |
| bind (press) | `GNCharacter.cpp:657` | `EIC->BindAction(JumpAction, ETriggerEvent::Started, this, &AGNCharacter::HandleJumpStart);` |
| bind (release) | `GNCharacter.cpp:658` | `EIC->BindAction(JumpAction, ETriggerEvent::Completed, this, &AGNCharacter::HandleJumpEnd);` |
| press handler | `GNCharacter.cpp:665-672` | `void AGNCharacter::HandleJumpStart()` … `if (bDead) { return; } Jump();` |
| release handler | `GNCharacter.cpp:674-680` | `void AGNCharacter::HandleJumpEnd()` … `StopJumping();` |
| launch speed | `GNCharacter.cpp:113` | `GetCharacterMovement()->JumpZVelocity = 480.0f;` |
| air control | `GNCharacter.cpp:121` | `GetCharacterMovement()->AirControl = 0.30f;` |
| ledge exit | `GNCharacter.cpp:125` | `GetCharacterMovement()->bCanWalkOffLedges = true;` |

**Is `ACharacter::Jump` reachable?** Yes, and the ini does not stop it. The chain, read in the
engine source this session:

1. `GNCharacter.cpp:671` calls `Jump()` unconditionally once `bDead` is false.
2. `ACharacter::Jump()` → `ACharacter::CanJump()` → `CanJumpInternal_Implementation()`
   (`Character.cpp:313-316`): `return !IsCrouched() && JumpIsAllowedInternal();`
3. `JumpIsAllowedInternal()` (`Character.cpp:318-321`): `bool bJumpIsAllowed = CharacterMovement->CanAttemptJump();`
4. `UCharacterMovementComponent::CanAttemptJump()` (`CharacterMovementComponent.cpp:1185-1190`):
   `return IsJumpAllowed() && !bWantsToCrouch && (IsMovingOnGround() || IsFalling());`
5. `IsJumpAllowed()` (`NavMovementComponent.h:162`): `return CanEverJump() && MovementState.bCanJump;`
6. `CanEverJump()` (`NavMovementInterface.h:152`): `return GetNavAgentPropertiesRef().bCanJump;`
7. `GetNavAgentPropertiesRef()` (`NavMovementComponent.h:151`) returns `NavAgentProps`, a member
   declared at `NavMovementComponent.h:61`.
8. **`NavAgentProps.bCanJump` is set to `true` in `UCharacterMovementComponent`'s own constructor** —
   `CharacterMovementComponent.cpp:800-801`:
   ```
   800: 	// default character can jump, walk, and swim
   801: 	NavAgentProps.bCanJump = true;
   ```

The async path used by 5.8 agrees: `FCharacterMovementComponentAsyncInput::IsJumpAllowed()`
(`CharacterMovementComponentAsync.cpp:4207-4210`) is
`return bNavAgentPropsCanJump && bMovementStateCanJump;`, and both fields are snapshotted from
`NavAgentProps`/`MovementState` at `CharacterMovementComponent.cpp:13697-13698`.

**Gravity is the one number everything else divides by.** `480²/(2g)` only equals 117.55 cm if
g = 980. Measured: the engine carries `BaseEngine.ini:3407  DefaultGravityZ=-980.0`. The project's
`Config\DefaultEngine.ini` has **zero** lines matching `Gravity` — and the same scanner finds one
line in the engine file, so the zero is on a proved instrument. `GNCharacter.cpp:78-82` asserts the
same thing in prose and `:84-90` writes out the same table.

| quantity | formula | value |
|---|---|---|
| apex | `v²/(2g)` = `480²/1960` | **117.55 cm** |
| airtime | `2v/g` = `960/980` | **0.9796 s** |
| walk-jump horizontal reach | `T × 240` (`GNCharacter.h:715 WalkSpeed = 240.0f`) | **235.10 cm** |
| sprint-jump horizontal reach | `T × 400` (`GNCharacter.h:727 SprintSpeed = 400.0f`) | **391.84 cm** |

### 1.2 The movement-mode transitions, quoted

There are exactly two authored movement-mode reactions and neither names a mode:

`GNCharacter.cpp:723-736` — the *entry* into falling, which is also the fall-death bookkeeping:

```
723: void AGNCharacter::OnMovementModeChanged(EMovementMode PreviousMovementMode, uint8 PreviousCustomMode)
725: 	Super::OnMovementModeChanged(PreviousMovementMode, PreviousCustomMode);
727: 	// IsFalling() is the public accessor for MOVE_Falling (and any custom falling
728: 	// mode); MovementMode itself is not exposed on the component.
729: 	if (GetCharacterMovement()->IsFalling())
731: 		// Every fall gets its reference height here, whether it began with a
732: 		// jump, a walk off a ledge or a stair. Landed() then measures the true
733: 		// drop against it.
734: 		FallStartZ = GetActorLocation().Z;
```

`GNCharacter.cpp:738-758` — the exit, which is a death:

```
745: 	const float DropHeight = FallStartZ - GetActorLocation().Z;
746: 	if (DropHeight > FallDeathHeight)
747: 	{
748: 		TriggerDeath();
749: 		return;
750: 	}
...
756: 		MakeNoiseForAI(LandingNoiseLoudness, GetActorLocation());
```

The launch itself is the engine's, not the project's: `FCharacterMovementComponentAsyncInput::DoJump`
(`CharacterMovementComponentAsync.cpp:4191-4205`) does
`Output.Velocity.Z = FMath::Max(Output.Velocity.Z, JumpZVelocity); SetMovementMode(MOVE_Falling, Output);`

**⛔ Two consequences of `Landed()` that decide route (a) in §5, both from these 34 lines:**

- A **pure vertical jump** sets `FallStartZ` to the launch Z (the jump changes velocity, not
  position) and lands at the same Z, so `DropHeight = 0` and it survives.
- Jumping **up** onto the deck: `FallStartZ` = 0, lands at 520, `DropHeight` = **−520**, survives.
- Jumping **down** off the deck: `FallStartZ` = 520, lands at 0, `DropHeight` = **520 > 150** →
  **`TriggerDeath()`**. **Every jump off a second floor is lethal.** In a horror game that is a
  feature; in a level where a player discovers it by accident it is a bug report.

### 1.3 CROUCH

| what | citation | exact text |
|---|---|---|
| key | `GNCharacter.cpp:210` | `IMC->MapKey(CrouchAction, EKeys::C);` |
| bind | `GNCharacter.cpp:654` | `EIC->BindAction(CrouchAction, ETriggerEvent::Started, this, &AGNCharacter::HandleCrouch);` |
| handler | `GNCharacter.cpp:1035-1045` | `if (IsCrouched()) { UnCrouch(); } else { Crouch(); }` |
| speed | `GNCharacter.cpp:69` | `GetCharacterMovement()->MaxWalkSpeedCrouched = 110.0f;` |
| noise | `GNCharacter.h:1083` | `float CrouchedNoiseMultiplier = 0.45f;` |

Crouch is a **toggle, not a hold** — `ETriggerEvent::Started` only, no `Completed`. Every
`CrouchedHalfHeight` writer in the engine is `CharacterMovementComponent.cpp:751  SetCrouchedHalfHeight(40.0f);`
(20 occurrences of the name engine-wide, that is the only default). So the capsule is 82 standing /
**40** crouched — it *narrows and shortens*, it does not let you under anything, and there is no
cover-volume system anywhere in the module.

### 1.4 STEP-UP and SLOPE — the two verbs nobody thinks of, and they are real

| what | citation | value | why it is not overridden |
|---|---|---|---|
| `MaxStepHeight` | `CharacterMovementComponent.cpp:689  MaxStepHeight = 45.0f;` | **45.0 cm** | project sweep for `MaxStepHeight` across all 71 source files: **0** |
| walkable floor | `CharacterMovementComponent.cpp:682  SetWalkableFloorZ(0.71f);` | **44.78°** | project sweep for `MaxWalkableFloorAngle` / `SetWalkableFloorZ`: **0** each |
| `GravityScale` | `CharacterMovementComponent.cpp:677  GravityScale = 1.f;` | 1.0 | project sweep: **0** |
| `PerchRadiusThreshold` | `CharacterMovementComponent.cpp:690  PerchRadiusThreshold = 0.0f;` | 0.0 | project sweep: **0** |

⛔ **This is the most useful number in the document.** A player walks up any ledge, kerb, machine
base or stair tread **up to 45 cm without pressing anything**. Route (a)'s "520 cm" and route (b)'s
"ladder" both have to be measured against 45, not against 0.

### 1.5 Sprint is not vertical, but it is the second axis of the jump

`Shift` at `GNCharacter.cpp:213`, `MaxWalkSpeed = WalkSpeed` at `:68`, `SprintSpeed = 400.0f` at
`GNCharacter.h:727`. `GNCharacter.cpp:62-67` states sprint is gated on `bChaseGateOpen`. So the
391.84 cm sprint-jump reach exists but is **only reachable during a chase** — which matters, because
`sprint ≥ 391.84 cm` and the factory's window band is 648–855 cm, so a jump *at* a window is
reachable during a chase and not otherwise.

### 1.6 The verb inventory, exhaustively

`GNVerbDriver.h:179-205` enumerates the entire player-facing verb vocabulary and it is
**11 verbs**: `Jump`, `Crouch`/`UnCrouch`, `Walk`/`StopWalk`, `Sprint`/`StopSprint`,
`Peek`/`StopPeek`, `Listen`/`StopListen`, `Flashlight`/`ToggleFlashlight`, `Wait`, `None`.
`GNVerbDriver.h:161-163` states the contract: *"Every row is one public `AGNCharacter` call; there
is no verb here that the player cannot also press."* **Not one of the 11 is a climb.**

---

## 2. `bCanJump=False` — traced, and it is **inert**

### 2.1 The ini line, re-derived (the brief's pointer was right; I checked anyway)

`Config\DefaultEngine.ini` is **898 lines** (counted with `[System.IO.File]::ReadAllLines`, never
`Measure-Object -Line`). Read directly:

- `:800` `[/Script/NavigationSystem.RecastNavMesh]`
- `:848` `bForceRebuildOnLoad=True`
- `:850` `[/Script/NavigationSystem.NavigationSystemV1]`
- `:895` `!SupportedAgents=ClearArray`
- `:896` — the enclosing section is **`[/Script/NavigationSystem.NavigationSystemV1]`**, so this is
  a **`UNavigationSystemV1::SupportedAgents[0]`** entry, i.e. an `FNavDataConfig`:

```
896: +SupportedAgents=(Name="Default",Color=(B=255,G=128,R=0,A=255),DefaultQueryExtent=(X=50.000000,Y=50.000000,Z=250.000000),NavDataClass="/Script/NavigationSystem.RecastNavMesh",AgentRadius=44.000000,AgentHeight=192.000000,AgentStepHeight=45.000000,NavWalkingSearchHeightScale=0.800000,PreferredNavData="/Script/NavigationSystem.RecastNavMesh",bCanCrouch=False,bCanJump=False,bCanWalk=True,bCanSwim=False,bCanFly=False)
```

### 2.2 ⛔ What it actually does: **nothing at all**

`bCanJump` is declared on `FMovementProperties` (`NavigationTypes.h:388-390`, comment *"If true,
this Pawn is capable of jumping"*), and `FNavAgentProperties : public FMovementProperties`
(`NavigationTypes.h:445`). Its struct ctor default is `false` (`NavigationTypes.h:404-411`).

I swept **every** `.h`/`.cpp`/`.inl` under `Engine\Source\Runtime` — **18 681 files** — for the
literal `bCanJump`. **17 hits, all in `Runtime/Engine`, and not one of them in
`Runtime/NavigationSystem`:**

| file:line | text |
|---|---|
| `NavigationTypes.h:390` | `uint8 bCanJump:1;` — the declaration |
| `NavigationTypes.h:406` | `, bCanJump(false)` — the struct default |
| `NavMovementComponent.h:162` | `inline bool IsJumpAllowed() const { return CanEverJump() && MovementState.bCanJump; }` |
| `NavMovementComponent.h:165` | `inline void SetJumpAllowed(bool bAllowed) { MovementState.bCanJump = bAllowed; }` |
| `NavMovementInterface.h:152` | `inline virtual bool CanEverJump() const { return GetNavAgentPropertiesRef().bCanJump; }` |
| `CharacterMovementComponent.cpp:801` | `NavAgentProps.bCanJump = true;` ← **the constructor overwrites any config value** |
| `CharacterMovementComponent.cpp:13697` | `AsyncInput.bNavAgentPropsCanJump = NavAgentProps.bCanJump;` |
| `CharacterMovementComponent.cpp:13698` | `AsyncInput.bMovementStateCanJump = MovementState.bCanJump;` |
| `CharacterMovementComponentAsync.cpp:4493,4496,4498,4505,4509,4518,4523` | locals inside `FCharacterAsyncInput::CanJump` |

The ini value never reaches `NavAgentProps` because `SupportedAgents[0]` is copied onto the **nav
data**, not onto the movement component — `NavigationSystem.cpp:2920-2921`:

```
2920: 			NavData->SetConfig(SupportedAgents[AgentIndex]);
2921: 			AgentToNavDataMap.Add(SupportedAgents[AgentIndex], NavData);
```

`NavMovementComponent.h:61` declares `NavAgentProps` as its own member, initialised only by
`ResetMoveState()` (`:156  MovementState = NavAgentProps;`) and by the `UCharacterMovementComponent`
constructor at `:801`. **Nothing reads config into it.**

### 2.3 ⛔ Recast does not read it either — four files, three patterns, zero

| file | `CanJump` | `bCanJump` |
|---|---|---|
| `RecastNavMesh.cpp` | **0** | **0** |
| `RecastNavMeshGenerator.cpp` | **0** | **0** |
| `RecastNavMesh.h` | **0** | **0** |
| `RecastNavMeshGenerator.h` | **0** | **0** |

`Jump` matches 131 lines in those four files and **every single one is `NavLinkJump*`**
(`NavLinkJumpDownConfig`, `NavLinkJumpConfigs`, `FNavLinkGenerationJumpConfig`) — a completely
separate, first-class mechanism. §2.5.

### 2.4 ⛔ The project's own sources: 8 occurrences, **all comments, zero code**

| file:line | text | kind |
|---|---|---|
| `GNCharacter.h:140` | `and a later breath-hold binding must defer to bCanJump the way §6.5` | comment — a note about a *future* verb |
| `GameplayTowerTests.cpp:58` | `(DefaultEngine.ini:862 authors AgentStepHeight=45 and bCanJump=False, so` | comment — **and `:862` is the wrong line; it is `:896`** |
| `GameplayTowerTests.cpp:390` | `//   bCanWalk=True   bCanJump=False   bCanCrouch=False` | comment |
| `GameplayTowerTests.cpp:412` | `// And bCanJump=False removes the other escape hatch: Recast's off-mesh` | comment — **and the claim is false, §2.3** |
| `GameplayTowerTests.cpp:417` | `"bCanJump=False), so Recast will not emit an off-mesh link across the gap"),` | **string literal inside a `TestFalse` — a tautology, §2.6** |
| `GameplayTowerTests.cpp:441` | `agent's bCanJump=False, and the antagonist's 0 cm jump velocity. All` | comment |
| `GameplayTowerTests.cpp:737` | `"The decks are %.0f cm apart and the agent step is 45 cm with bCanJump=False, so "` | string literal, same tautology |
| `GNVerbDriver.cpp:607` | `enters. A refused jump - no floor, bCanJump false - reads false here,` | comment |

And these are **0** across all 71 project source files: `NavAgentProps`, `SetJumpAllowed`,
`IsJumpAllowed`, `CanEverJump`, `SetNavAgentProperties`, `GetNavAgentPropertiesRef`,
`GetNavAgentProperties`, `bCanCrouch`.

### 2.5 What *does* disable jumping — the project's own C++, deliberately

```
GNThreat.cpp:692 	GetCharacterMovement()->MaxWalkSpeed = WanderSpeed;
GNThreat.cpp:693 	GetCharacterMovement()->bCanWalkOffLedges = false;
GNThreat.cpp:694 	GetCharacterMovement()->JumpZVelocity = 0.0f;
```

`GNThreat.cpp:694` is the antagonist's jump death, and it is a line a human wrote. `GNThreat.h:24`
is `class GRANDPANIGHT_API AGNThreat : public ACharacter`, so his movement component is the same
class the player's is and gets `:801 bCanJump = true` — **he is *allowed* to jump and chooses a
velocity of zero.**

### 2.6 ⛔ A test that cannot fail, asserting a claim that is false

`GameplayTowerTests.cpp:398-399`:

```
398: 	const float AgentStepHeight = 45.0f;
399: 	const bool  bAgentCanJump = false;
```

and `:416-418`:

```
416: 	TestFalse(TEXT("the authored nav agent cannot jump either (DefaultEngine.ini:862 "
417: 				  "bCanJump=False), so Recast will not emit an off-mesh link across the gap"),
418: 		bAgentCanJump);
```

`bAgentCanJump` is a **`const bool` local initialised to `false`**. The assertion is
`TestFalse(false)` — arithmetic on a literal. It can never fail, in this build or any other, and it
proves nothing about the ini. Its comment at `:392-397` says this is deliberate ("This test
deliberately does NOT read the ini"), which is a defensible choice; what is **not** defensible is
`:412-413`'s mechanism claim — *"Recast's off-mesh connections and its ledge links both require it"* —
which the four-file sweep in §2.3 refutes with a zero. This is `AGENTS.md` §3 trap 8 in its purest
form: a characterisation test whose string asserts the opposite of what the code does.

### 2.7 ⛔ The real Recast vertical-link mechanism, which this project has never touched

`ARecastNavMesh` ships a **jump-link generator**, and it is a `config` property:

- `RecastNavMesh.h:837-840` — `/** Experimental: if set, navlinks will be automatically generated. @see FNavLinkGenerationJumpConfig */` `UPROPERTY(EditAnywhere, Category=Generation, config) uint32 bGenerateNavLinks : 1;`
- `RecastNavMesh.h:923-925` — `/** Experimental configurations to generate jump links. */` `UPROPERTY(EditAnywhere, Category=Generation, config) TArray<FNavLinkGenerationJumpConfig> NavLinkJumpConfigs;`
- `LinkGenerationConfig.h:26-85` — the struct and its C++ defaults:

| field | line | default | note |
|---|---|---|---|
| `bEnabled` | `:43` | **true** | per-config |
| `JumpLength` | `:52` | 150 | horizontal look-ahead for landing ground |
| `JumpDistanceFromEdge` | `:56` | 10 | from the navmesh edge |
| `JumpMaxDepth` | `:63` | 150 | *"A negative value can be used to generate a trajectory landing above the starting height"* (`:58-61`) |
| `JumpHeight` | `:67` | 50 | peak above the start |
| `JumpEndsHeightTolerance` | `:71` | 80 | |
| `SamplingSeparationFactor` | `:76` | 1 | |
| `FilterDistanceThreshold` | `:81` | 80 | |

- `LinkGenerationConfig.cpp:101-115  CopyToDetourConfig` — copies all of the above into
  `dtNavLinkBuilderJumpConfig`; `RecastNavMeshGenerator.cpp:5338-5340` and `:5728-5732` are the
  consumers.

⛔ **`JumpMaxDepth = 150` and `JumpHeight = 50` put a 520 cm rise far outside the default
generator envelope.** Reaching it would need `JumpMaxDepth ≈ −520` *and* `JumpHeight ≥ 570`, on a
property the engine labels **Experimental**, and the generator is a *ballistic sampler* — it models
a jump, not a ladder. **This is not the fix for a ladder, and it is a worse fix than `bCanJump` was
mistaken for.**

### 2.8 Verdict on "is flipping it to `True` the cheapest fix"

**No, and the question is void.** `bCanJump=False` at `DefaultEngine.ini:896` is a real line in a
real section and it is **inert** — nothing in `Engine\Source\Runtime\NavigationSystem` reads it and
nothing in this module reads it. Flipping it to `True` changes **no behaviour whatsoever**. It is
two of the most expensive words in the config (`AgentRadius` and `AgentHeight` sit on the same
line, and `!SupportedAgents=ClearArray` at `:895` exists precisely because a bare `+` appends and
leaves index 0 on the engine's 35/144 fallback — see `:888-894`), bought for a no-op.

**What actually costs a jump is `GNThreat.cpp:694`.** And a jump is the *last* thing this game
should give either of them — `GNCharacter.cpp:62-67`: *"Sprint is not part of this game's
vocabulary — that rule governs the base СЛУШАЙ → ДВИГАЙСЯ → ОБОРОНЯЙСЯ loop."*

---

## 3. Three routes, costed

### 3.1 (a) `bCanJump=True` plus a jump that reaches 520 cm

**First: `bCanJump=True` is a no-op (§2.8), so this route is really "retune `JumpZVelocity`".**

```
v0 = sqrt(2 · g · h) = sqrt(2 · 980 · 520) = sqrt(1 019 200) = 1009.55 cm/s
```

| quantity | at shipped 480 | at 1009.55 | ratio |
|---|---|---|---|
| apex | 117.55 cm | 520.00 cm | 4.42× |
| airtime | 0.9796 s | 2.0603 s | 2.10× |
| walk-jump reach @240 | 235.10 cm | **494.47 cm** | 2.10× |
| sprint-jump reach @400 | 391.84 cm | **824.12 cm** | 2.10× |
| `v0` | 480 | **1009.55** | **2.103×** |

**Does it change gameplay everywhere? Yes, catastrophically — and the project has already written
the proof down and shipped it as a test.**

`GameplayTowerTests.cpp:798-818` is a test named
`NightWithGrandpa.Tower.Traversal.NoJumpVelocityCanFixTheFirstGap`, and it establishes that
`JumpZVelocity` has a **floor and a ceiling and the window is empty**:

```
800: 	//   floor  = sqrt(2*980*126)               = 496.95
801: 	//   ceiling = 240*980 / (2*240)             = 490.00
802: 	// 496.95 > 490.00. There is no value of JumpZVelocity that satisfies both,
803: 	// so the first gap CANNOT be closed by tuning and must be closed in GEOMETRY
804: 	// - a stair run, a ramp, or the ladder verb.
...
812: 	TestTrue(*FString::Printf(
813: 			TEXT("the JumpZVelocity window is EMPTY: clearing the %.0f cm vertical gap needs "
...
818: 		FloorV0 > CeilingV0);
```

The ceiling is **490.00 cm/s**, derived from `LEVELS_TOWER_HOMEDAWN_SPEC.md:400` — *"make ONE gap
per route exceed standing jump range so the player **must find a ladder**"* — via
`GameplayTowerTests.cpp:792-796`. **Route (a) at 1009.55 is 2.06× over a ceiling that exists to
keep the ladder mandatory.** The Tower's two-route design collapses, `L_TowerNight`'s first
vertical gap (126 cm, `:781`) becomes a hop, and `CHASE_2_TowerClimb`'s entire premise — *"Дед лезет
следом по лестнице"* at `GrandpaNightGameMode.cpp:109-110` — loses the thing it measures.

**Plus a second, physical break nobody has costed:** the ceiling is 900 cm
(`factory_second_floor_2026-10-04.md:206`, from `SM_FactoryWall` being 900 tall and all 13
`SM_Ceiling_*` decoding to `z=900.00`). A **520 cm apex from the deck puts the player's head at
1040 cm — 140 cm through the soffit.** From the ground floor a 520 cm jump fits with 380 cm to
spare; **from the deck itself it does not exist.** And `:738-758` makes every jump *off* the deck a
death (§1.2).

**Cost.** C++: **one token** at `GNCharacter.cpp:113`. Tests: `GameplayTowerTests.cpp:825-834`
turns red (§6). Config: 0. Editor: 0. Re-tuning: the 220 cm and 240 cm gap work on
`L_TowerNight`, the 126 cm first gap, and every drop height that was sized against a 117 cm apex.
**Honest estimate: 0.5 h to type, 8–20 h to unpick, and a design decision to reverse.**
⛔ **Not recommended. It is the only route that is cheaper to write than to undo.**

### 3.2 (b) A ladder trigger volume + a vertical movement mode

#### 3.2.1 Which movement modes exist

`EngineTypes.h:1015-1045`, the whole `EMovementMode` block:

| mode | line | engine doc |
|---|---|---|
| `MOVE_None` | `:1020` | *"None (movement is disabled)."* |
| `MOVE_Walking` | `:1023` | *"Walking on a surface."* |
| `MOVE_NavWalking` | `:1030` | *"Simplified walking on navigation data (e.g. navmesh)."* |
| `MOVE_Falling` | `:1033` | *"Falling under the effects of gravity…"* |
| `MOVE_Swimming` | `:1036` | *"Swimming through a fluid volume, under the effects of gravity and buoyancy."* |
| `MOVE_Flying` | `:1039` | *"Flying, ignoring the effects of gravity."* |
| `MOVE_Custom` | `:1042` | *"User-defined custom movement mode, including many possible sub-modes."* |
| `MOVE_MAX` | `:1044` | hidden sentinel |

The switch is `UCharacterMovementComponent::SetMovementMode(EMovementMode NewMovementMode, uint8 NewCustomMode = 0)`
(`CharacterMovementComponent.h:1276`), and the second parameter is `CustomMovementMode`
(`:238  uint8 CustomMovementMode;`). ⛔ **There is no engine `CMOVE_*` enum** — `CMOVE_` has **0**
hits in `CharacterMovementComponent.h`. Custom modes are a user-defined `uint8`, so the project
would be inventing `CMOVE_Ladder` itself. Each mode has an overridable `Phys*`:

| what | citation |
|---|---|
| `PhysWalking` | `CharacterMovementComponent.h:1995` |
| `PhysNavWalking` | `:1998` |
| `PhysFalling` | `:1663` |
| `PhysCustom` | `:2007  ENGINE_API virtual void PhysCustom(float deltaTime, int32 Iterations);` |
| `MaxCustomMovementSpeed` | `:291` |

#### 3.2.2 What a ladder actually needs, and which mode

**`MOVE_Custom` + a `PhysCustom` override is the only correct choice**, and the reason is in
`EngineTypes.h:1039`: `MOVE_Flying` is *"ignoring the effects of gravity"* — but a flying
`ACharacter` still runs the full 3D collision sweep, so on a ladder with rungs and side rails the
pawn collides with the rungs and stalls. It also leaves nothing clean to suppress horizontal input
in, because `MOVE_Flying` is a legitimate mode a player could be put into by something else.
`MOVE_Swimming` needs a `UPhysicsVolume` and buys buoyancy you would then have to fight.
`MOVE_NavWalking` is irrelevant — there is no ladder navmesh.

What `PhysCustom` must do, minimally: take vertical input (forward axis) as climb rate, zero
gravity for the duration, **suppress `FindFloor` and the step-up logic** so the pawn does not
stutter against the rungs, and on exit write a launch velocity and
`SetMovementMode(MOVE_Falling)`.

#### 3.2.3 The seam — three questions, answered

**Where does the trigger live?** As its own actor, not as a component on the ladder mesh. Seven
ladder actors already exist (`factory_second_floor_2026-10-04.md:108-114`); each gets one
`ATriggerVolume`-derived `AGNLadderVolume` with a `UBoxComponent`, sized to the ladder's own height
once that is measured — ⛔ **ladder mesh heights are `UNVERIFIED`** (imported assets, and the prior
lane had no editor either). This lane has the same limit. Precedent for the number is
`GrandpaNightGameMode.cpp:174-179` (`SM_TowerLadder` placed 420 cm each on a 400 cm pitch), which is
precedent and not proof.

**Who owns the pawn during the climb?** `AGNCharacter`, unchanged, for the same reason the menu
does: `GNCharacter.cpp:146-150` — *"that is why it lives on the PAWN and not on the
PlayerController … adding a second owner for input here would mean two mapping contexts and two
places to forget."* The volume raises `Enter`/`Exit`; the pawn keeps the verb, the input mapping, the
`bDead` gate, the fall-death bookkeeping and the noise emission. **`GNVerbDriver.h:161-163`'s
contract — *"there is no verb here that the player cannot also press"* — means a climb must be a
`HandleClimb` on `Space` or `W` next to `GNCharacter.cpp:671`, not a hidden state the driver
cannot see.**

**How does the navmesh treat it?** It must not, for the player. Recast does not walk a 90° surface
and `bCanJump` is irrelevant (§2.3). For the **antagonist** a ladder is worse than useless: his
`JumpZVelocity` is `0.0f` (`GNThreat.cpp:694`), so even a perfectly linked polygon pair leaves
`UPathFollowingComponent` trying to walk him vertically up a surface
`UCharacterMovementComponent::PhysWalking` will refuse. **A NavLink makes a destination reachable
for pathing; it does not animate a climb.** This is exactly what
`GameplayTowerTests.cpp:442-450` already concluded, and it is right:

```
442: 	// Therefore: three independent mechanisms each independently prevent the
443: 	// decks from being connected for pathing - the agent's 45 cm step, the
444: 	// agent's bCanJump=False, and the antagonist's 0 cm jump velocity. All
445: 	// three are asserted above. The consequence is that L_TowerNight's
446: 	// navmesh question is NOT "why does the bake look wrong" - it is "a
447: 	// vertical level needs stairs or a climb verb before Recast has anything to
448: 	// link".
```

⛔ **Correction to that comment: mechanism 1 and 2 are wrong** (§2.2, §2.3 — `AgentStepHeight` does
block a 420 cm deck, but `bCanJump` blocks nothing), and **the conclusion survives anyway on
mechanism 3 alone**, which is real and measured.

#### 3.2.4 Cost

| item | estimate |
|---|---|
| `UCharacterMovementComponent` subclass, `PhysCustom` + `CanAttemptJump` override | 4–6 h |
| `AGNLadderVolume` actor + 7 placements | 2–3 h |
| `AGNCharacter` climb state, input, mode transitions, `GNVerbDriver` verb | 4–6 h |
| `FallStartZ` interaction (a ladder is not a fall; `OnMovementModeChanged` at `:729` keys on `IsFalling()` and a custom mode is **not** falling — this needs an explicit decision, not an omission) | 1–2 h |
| `UNavLinkCustomComponent` ×7 for the AI **plus** an antagonist climb verb, or 7 stairs | 3–8 h |
| tests (automation, both verb-driver and unit) | 3–5 h |
| editor lane: import, place, place volumes, bake, PIE | 2–4 h |
| **total** | **19–34 h** |

### 3.3 (c) Move the win location to the ground floor and drop the deck

**The single cheapest fact in this document:** the win is on the clock and the location is not
load-bearing. `GrandpaNightGameMode.cpp:975-986`:

```
975: 	if (CurrentGameHour >= 6.0f)
976: 	{
...
985: 		ResolveWin(FName(TEXT("dawn_timer")));
986: 	}
```

There is no win zone, no arrival volume, no per-level win location, and `ResolveWin`'s only caller
is that clock test (`GameplayParkTests.cpp:96-97`: *"with no per-level test, and that line is
ResolveWin's only caller"*). **Cost of moving the win to the ground floor: zero C++.**

**What `GDD.md:78` loses, quoted verbatim** (`GDD.md` is 233 lines):

> **Фаза 2 — «Кожзавод №4» (заброшенный завод).** Игнат бежит внутрь, потому что дверь
> подъезда не открывается, а дождь стал ливнем. Завод — где дед работал половека сапожником.
> Внутри: станки, кожа, сушка, бочки, цеха. Дед меняет тактику: меньше ходит, больше
> **слушает стоя** — и рывками. Укрытия: под столами, в шкафах, за стеллажами. Фонарик тут
> почти бесполезен (всё отражается в лужах и маскирует) — приходится идти на слух. **Дожить до
> рассвета 6:00 на втором этаже сушильного цеха.**

The lost clause is the last six words: **«на втором этаже сушильного цеха»**.

**And `GDD.md:79` loses more than the GDD clause**, because the window band is measured:

> **Фаза 3 — «Утро» (финал).** **Рассвет сквозь окна цеха.**

The factory's window band is `height*0.72 … height*0.95` of the 900 cm wall =
**648 … 855 cm** (`gen_factory.py:262-264`, per
`factory_second_floor_2026-10-04.md:229-230`). At 520 the player's eye is at 680 cm — *inside* the
band, and `factory_second_floor_2026-10-04.md:227` establishes that 460 already fails this test.
**On the ground floor the eye is at 96 + 58 = 154 cm** (capsule half 82 at `GNCharacter.cpp:43`,
camera +58 at `:47`), so the sunrise is **494 cm above the sightline** — a bright wall, not a dawn
through glass. Route (c) does not just change where the player stands, it removes the *final image
of the game*.

**And it leaves eight props explaining nothing:** 7 ladder actors + 1 fire escape
(`factory_second_floor_2026-10-04.md:108-114`), which is the exact defect
`factory_audit_2026-10-04.md:493-506` names.

**Cost.** C++ **0** (plus 2–4 h if you delete the 8 actors, 1 editor lane). Editor 1 lane. Tests 0.

---

## 4. The antagonist's side — why this is a GAME defect and not a cosmetic one

### 4.1 Does a `NavMeshBoundsVolume` exist in the factory, and does it cover 520 cm

**Yes to both.** Measured by my own byte read of
`Content\GrandpaNight\Maps\L_FactoryNight.umap`, **445 803 B, mtime 10/01/2026 05:32:48**:

| string | hits | byte offset |
|---|---|---|
| `NavMeshBounds_Factory` | 1 | **290 338** |
| `NavMeshBoundsVolume` | 4 | 9 839 / 10 472 / **113 463** / 113 510 |
| `NavMeshBoundsVolume_0,/Script/NavigationSystem.NavMeshBoundsVolume` | — | **113 463** |
| `PlayerStart` | **5** (control) | … |
| `RecastNavMesh` | **5** (control) | … |
| `NavLinkProxy` | **0** | — |
| `NavLinkCustom` | **0** | — |

The two zero rows are on a proved instrument (the two control rows returned 5 and 5, so the
scanner works), so **the factory contains exactly one nav bounds volume and ZERO nav links.**

Its transform is recorded at `_staging\build\fix_navmesh.py:918`:

```
918:         "volume_now": ((0.0, 0.0, 100.0), (6200.0, 6200.0, 1000.0)),
```

Centre `(0, 0, 100)` with half-extents `(6200, 6200, 1000)` ⇒ **z ∈ [−900, +1100]**. A 520 cm deck
plate at 512–520 is inside with **580 cm to spare**, and the beam soffit at 430 with 670.

⛔ **But the better number is the bake itself, and the project already wrote it down.**
`Config\DefaultEngine.ini:808-812`, inside the `[/Script/NavigationSystem.RecastNavMesh]` section
that starts at `:800`:

```
809: ;   L_ParkNight    Recast bounds z[20,560]     bakes on load   (3 build lines)
810: ;   L_FactoryNight Recast bounds z[10,940]     bakes on load   (2 build lines)
811: ;   L_TowerNight   Recast bounds z[-20,2210]   does NOT bake   (0 build lines)
812: ;   L_HomeDawn     Recast bounds [0,0,0,0,0,0] does NOT bake  (0 build lines)
```

**`L_FactoryNight` bakes on load and its Recast bounds reach z = 940.** 520 is inside that with
**420 cm of slack** — tighter than the volume and therefore the number that matters. ⛔ That figure
is a comment dated 2026-09-29, not a live measurement. The live bake is **`UNVERIFIED`**: this lane
has no editor and §3 of the acceptance criteria is the only way to settle it.

### 4.2 The factory's own vertical extent, my own byte read

```
264079: .LevelBoundsExtent.#...V(X=9481.25, Y=6573.83, Z=1532.43)
264140: .LevelBoundsLocation.$...V(X=-2953.75, Y=-279.29, Z=1167.57)
```

⇒ z ∈ **[−364.86, 2700.00]**, which is the crane at 1400 / air duct 1500 / pipe run 1502.81 all
inside the level's declared bounds, and which independently corroborates `fix_navmesh.py:919`'s
`geom … 2700.00`. `GameplayFactoryTests.cpp:157-159` carries the same three numbers as
`LevelHalfExtentX/Y/Z` and its `:168 LevelHeightCm` gives 3064.86 — consistent.

### 4.3 How the antagonist moves, and the specific way a deck breaks him

`AGNThreat : public ACharacter` (`GNThreat.h:24`), driven by an `AAIController`. Every state issues
a request through one helper:

| call site | citation |
|---|---|
| Wander | `GNThreat.cpp:1680  GNLogNavRequest(*this, State, AIC->MoveToLocation(Destination, -1.0f),` |
| Stalk | `GNThreat.cpp:1700  … MoveToLocation(Destination, StalkAcceptanceRadius),` |
| Charge | `GNThreat.cpp:1721  … MoveToLocation(Destination, AttackDistance),` |
| Retreat | `GNThreat.cpp:1747  GNLogNavRequest(*this, State, AIC->MoveToLocation(Destination, -1.0f),` |

and every one of them is preceded by `GNProjectMoveDestination` (`GNThreat.cpp:562-580`), which
projects the goal **with an explicit extent of 200 cm**:

```
168: static constexpr float GNNavProbeExtentCm = 200.0f;
...
572: 	if (!NavSys->ProjectPointToNavigation(Desired, Projected,
573: 		FVector(GNNavProbeExtentCm, GNNavProbeExtentCm, GNNavProbeExtentCm)))
```

⛔ **Three independent vertical blockers, and the first one is the dangerous one:**

1. **200 cm of vertical reach.** `ProjectPointToNavigation` is a *box query*. A goal on the deck at
   z = 520 queried with a ±200 cm box reaches **down to z = 320** — which contains the floor at
   z ≈ 10–20. **So an unprojected deck goal silently projects DOWN 500 cm onto the ground floor**,
   and the antagonist walks to the point directly below the player and stops. The receipt is a
   *successful* request (`result=RequestSuccessful`, `goal_nav=on-mesh`,
   `goal_nav_travel≈500cm`) — which is why this class of bug has survived: the log line that proves
   it looks like the AI working. `GDD.md:78`'s *"Дед меняет тактику: меньше ходит, больше слушает
   стоя"* becomes literally true and functionally broken.
2. `JumpZVelocity = 0.0f` (`GNThreat.cpp:694`) — he cannot follow the player up **any** rise,
   whatever the navmesh says.
3. His capsule is `InitCapsuleSize(44.0f, 96.0f)` (`GNThreat.cpp:666`) = 44 r / 192 h, matching
   `AgentRadius=44 / AgentHeight=192` at `DefaultEngine.ini:896`. That pairing is **correct** and
   is asserted as a pairing at `GameplayTowerTests.cpp:427-437`. The 380 cm headroom over the deck
   clears 192 cm with 188 cm to spare.

### 4.4 The factory has no chase beat at all

`GrandpaNightGameMode.cpp:133` authors **two** rows: `Yard` (hour 1, Charge) and `Tower` (hour 3,
Stalk, `EscapeHeightCm = 1960.0f` at `:226`). And `:1437-1439`:

```
1437: 		const int32 BeatValue = Index + 1;
1438: 		if (BeatValue < static_cast<int32>(EGNChaseBeat::YardSprint) || BeatValue > static_cast<int32>(EGNChaseBeat::TowerClimb))
1439: 		{
```

**Any row beyond index 2 is `REFUSED` with `reason=no-enumerator`.** So the factory's Phase 2 has no
pursuit pressure authored for it, and `GameplayFactoryTests.cpp:1044` says so in its own
assertion text: *"A factory beat therefore needs a THIRD row"*. A second floor therefore has
nothing to chase the player *up*, and the six minutes a deck spends are unwatched by design.

### 4.5 So: is it a GAME defect?

**Yes, but not the one the brief describes.** Not "the win location is unreachable by the
antagonist" — the win is `CurrentGameHour >= 6.0f` on a clock and **has no location at all**
(`GrandpaNightGameMode.cpp:975-986`). It is:

1. **`ProjectPointToNavigation` with a 200 cm extent silently teleports any deck target 500 cm
   down.** A 200 cm probe is right for a wander point on a flat floor and *catastrophically* wrong
   for a multi-storey level. Every state in `GNThreat` goes through it
   (`GNThreat.cpp:572-573`).
2. **The antagonist cannot climb anything**, by `GNThreat.cpp:694`, so even a perfect navmesh
   connection leaves him 520 cm below and *reporting success*.
3. **The deck has no chase beat** (§4.4), so climbing it buys the player six minutes of being
   unwatched — which is the opposite of what `GDD.md:78` wants from a phase whose whole point is
   *"Дед меняет тактику: меньше ходит, больше слушает стоя."*

Point 1 is a **live defect today** and it does not need a deck: `GNNavProbeExtentCm` is 200 cm
(`GNThreat.cpp:168`) and `L_TowerNight` has decks at `z 240 … 1721`
(`factory_second_floor_2026-10-04.md` / `GrandpaNightGameMode.cpp:180`), so the **tower already
has this bug** and `GrandpaNightGameMode.cpp:707` is a log line about exactly that symptom:
`"no-polygon-within-max-ladder-extent - the NavMeshBoundsVolume does not cover this point, or the
navmesh was never built there"`.

---

## 5. Recommendation, costed, and what is LO's call

### 5.1 The scores

| | C++ | config | editor | tests | total | pacing |
|---|---|---|---|---|---|---|
| **(a) jump to 520** | 0.5 h | 0 | 0 | 2 h to fix 2 red assertions | **0.5 h typed, 8–20 h unpicked** | **destroys it.** A 4.9 m walk-jump and an 8.2 m sprint-jump in a game about not being able to run (`GNCharacter.cpp:62-67`). Opens the 240 cm Z7 gate that exists to force a ladder (`GameplayTowerTests.cpp:798-818`). Breaks `L_TowerNight`'s two-route design and guts `CHASE_2_TowerClimb`'s premise. And from the deck the apex hits the 900 cm soffit. |
| **(b) ladder verb** | 13–22 h | 0 | 2–4 h | 3–5 h | **19–34 h** | **best ceiling, worst floor.** The only route that makes the seven placed ladders mean something. But the factory does not need it: the 14-riser flight already exists as authored geometry (`factory_second_floor_2026-10-04.md:389`, 2 652 verts / 884 tris) at **42.0° ≤ 44** and **riser 37.143 ≤ `AgentStepHeight` 45** — verified by construction by that lane's own `verify()`. |
| **(c) win on the ground floor** | 0 | 0 | 1 lane | 0 | **0–4 h** | **removes the game's last image.** `GDD.md:78` verbatim, and `GDD.md:79`'s «Рассвет сквозь окна цеха» becomes a bright wall 494 cm above a 154 cm eye. Leaves 8 props unexplained. |

### 5.2 Recommendation

**Ship the deck and route the player up it with the stair that is already modelled. Not (a), not
(c), and not (b) *for the factory*.**

The reasoning, in order of how much it should move LO:

1. **(a) is disqualified by the project's own test, not by my opinion.**
   `GameplayTowerTests.cpp:812-818` already asserts that no `JumpZVelocity` can clear a 126 cm
   vertical gap without opening a 240 cm ladder gate, because `496.95 > 490.00`. A 520 cm gap needs
   **1009.55**, which is 2.06× over a ceiling authored *specifically so the player must find a
   ladder*. Choosing (a) means deleting a design constraint the project wrote down on purpose.
2. **The stair removes the blocker entirely, and it exists.**
   `factory_second_floor_2026-10-04.md:276-278` measures the flight at rise 520 / run 577.5 /
   **pitch 42.0°** against `agent_max_slope 44` (2° margin) and **riser 37.143 against
   `AgentStepHeight` 45` (7.857 cm margin)**. A 42° stair is **walkable by both** the player and a
   192 cm capsule. **It needs no climb verb, no `NavLink`, no `NavLinkJumpConfigs`, and no config
   change at all.** Recast generates it on the next bake; the antagonist walks it.
3. **(c) is not a cost saving, it is a different game.** The win costs nothing to move because it
   is already `CurrentGameHour >= 6.0f` on a clock. So route (c) is free *only* in the sense that
   deleting a requirement is always free — and what it deletes is «Рассвет сквозь окна цеха».
4. **(b) is right, and wrong, in two different places.** It is right for `L_TowerNight`, whose
   `CHASE_2_TowerClimb` is **already authored and already unsatisfiable** —
   `GrandpaNightGameMode.cpp:199-220` records that the old 2400 cm gate was *"NEVER SATISFIABLE"*
   and was retuned to 1960, and `:217-220` records the live symptom:
   `outcome=Timeout` at `escape=0cm/2400cm`. A tower with no ladder verb has a chase beat that can
   only end three ways, none of them the escape. It is wrong for the factory, where a stair is
   cheaper, faster, and more legible than a ladder — and where `GDD.md:78`'s cover list (under
   tables, in cabinets, behind racks) is a *room* list, not a *vertical* list.

### 5.3 ⛔ What is LO's call, not mine

Three things, and I am not deciding them:

- **Whether this game has a ladder verb at all.** It is the single largest unbuilt mechanic in the
  project and two separate systems already assume it: `GDD.md:167` «прыгает по настилам» (via
  `GameplayTowerTests.cpp:792-796`'s citation) and
  `GrandpaNightGameMode.cpp:109-110` «Дед лезет следом по лестнице». **A horror game where you
  cannot climb has a completely different feel from one where you can, and that is a design
  question about the whole product, not about the factory.** I have costed it (19–34 h) and
  sited the seam (§3.2.3); I am not ruling on it.
- **Whether `CHASE_2_TowerClimb`'s 1960 cm gate stays at 1960 or the tower gets a ladder.**
  `GrandpaNightGameMode.cpp:154-226` is a long, careful derivation I have no standing to overturn.
  Adding a climb verb makes it satisfiable *more* easily, not less, and `GrandpaNightGameMode.cpp:222`
  (*"NOT WEAKENED INTO TRIVIALITY"*) is the constraint to honour.
- **Whether a factory chase beat gets a third row.** §4.4 shows `:1438` refuses it and
  `EGNChaseBeat` has no enumerator past `TowerClimb` (`GameplayFactoryTests.cpp:916-918` pins that
  it is currently the LAST). A deck with no pursuit on it is a deck the player uses as a safe room,
  and `GDD.md:78` is explicitly a phase about being hunted by ear. **Adding it is an `EGNChaseBeat`
  edit + a `ChaseBeatRules` row + a test update**, and whether Phase 2 *should* have a chase beat
  is LO's.

---

## 6. Acceptance criteria, and what a FAIL looks like versus a harness bug

⛔ **Banned instruments for all of it, restated because each has already produced a false reading in
this project:** `line_trace_single` (returns `null` 0/5 in the park),
`find_path_to_location_synchronously` (links 0/840 — every island count from it is an artefact),
`project_point_to_navigation` **without an explicit `query_extent`** (defaults to `(0,0,0)`,
matches nothing, and produced 1 681 false "no floor" readings). `find_actors(name=…)` filters on
LABEL, not actor name. Every projection in this spec must pass an extent **≥ (50, 50, 250)** —
which is what `DefaultEngine.ini:896`'s own `DefaultQueryExtent` is.

### 6.1 Route (a) — and its acceptance signal is INVERTED

| | |
|---|---|
| **PASS** | `v0 ≥ 1009.55` on the CDO, i.e. `GetDefault<AGNCharacter>()->GetCharacterMovement()->JumpZVelocity` reads ≥ 1009.55. **And** `apex ≥ 520`, i.e. `JumpApexCm(v0) ≥ 520`. |
| **FAIL (real)** | `NightWithGrandpa.Tower.Traversal.NoJumpVelocityCanFixTheFirstGap` reports `Result={Fail}`, and the failing assertion is the one at `GameplayTowerTests.cpp:825-829` — *"the shipped v0 %.0f is below the floor %.2f"*, `N.PlayerJumpZVelocity < FloorV0`. **A red test here is the SUCCESS signal for route (a).** |
| **FAIL (also real, and worse)** | `:830-834` reports *"its walk-jump reach %.1f cm is under the 240 cm Z7 ladder gate"* failing. That means the Z7 ladder gate opened and `L_TowerNight` lost its two-route design. |
| **HARNESS BUG (not a result)** | ⛔ `GameplayTowerTests.cpp:205  N.FallDeathHeightCm = 150.0f;   // private field, no getter -- see the caveat` and `:218  N.DeckPitchCm = 420.0f;`. **Both are hardcoded duplicates of class/level measurements.** If route (a) or a deck change raises `FallDeathHeight`, **this test file cannot see it.** A green run from this file is *not* evidence about fall height. Separately, `ReadNumbers()` at `:197-198` uses `GetDefault<AGNCharacter>()` / `GetDefault<AGNThreat>()`, which always exist in an automation run — so a `0.0` read is *not* a null-pawn artefact here, unlike most of this project's harnesses. |

### 6.2 Route (b) / the stair — bake artefacts only, because all three banned instruments are banned

| | |
|---|---|
| **PASS** | In one PIE session on `L_FactoryNight`: (1) `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class /Script/NavigationSystem.RecastNavMesh agent radius 44.0` present; (2) a player standing on the deck at z = 520 projects **on-mesh** with extent `(50, 50, 250)` — queried from **z = 520**, not from the floor; (3) a grid spanning floor **and** deck through the stair reports `ISLANDS=1`, the park's control being 840/840 adjacency; (4) `[GNLog] threat move request … goal_nav=on-mesh goal_nav_travel=<60 dest=(…,…,5xx)` — **`goal_nav=on-mesh` with a `dest` z above 500 is the exact receipt the deck is reachable.** |
| **FAIL (real: deck is an island)** | `goal_nav=off-mesh` while `threat_nav=on-mesh` — the cause token will read `goal-off-mesh`. |
| **FAIL (real, and the one that masquerades as success)** | `goal_nav=on-mesh` with `goal_nav_travel` ≈ **400–600 cm**. That is §4.3 blocker 1: the 200 cm probe grabbed a floor polygon 500 cm below and the antagonist is about to stand under the player and report success. **`goal_nav=on-mesh` is only a pass when `goal_nav_travel` is small.** |
| **FAIL (real: he got there but cannot move)** | `result=RequestSuccessful` with the diagnostic tail `move=Idle partial=0 … capsule_bottom_z=… bottom_vs_mesh=…cm walkable=0 floor_normal_z=-1.00`. The tail is built **unconditionally** (`GNThreat.cpp:366-374`: *"A diagnostic that only fires on the failure it is meant to explain is not a diagnostic"*), so its absence means the log was folded, not that the numbers are unavailable. |
| **HARNESS BUG** | ⛔ **A zero read.** `NavLinkProxy` = 0 and `NavLinkCustom` = 0 in the `.umap` are only meaningful beside their controls — I ran `PlayerStart` = 5 and `RecastNavMesh` = 5 in the same sweep. A `0` from a sweep that returns 0 for the controls too is an instrument failure, not a fact. ⛔ `find_path_to_location_synchronously` reporting `ISLANDS=418` for `L_HomeDawn` was an artefact of every query failing; do not derive any island count from it. ⛔ `night survived` must be **lower case with a single space** — `GrandpaNightGameMode.cpp:2156-2164` spells out that `OnNightSurvived` alone does not satisfy `verify_loop.py`'s second needle, because `"onnightsurvived"` contains no space. |
| **Static, no editor needed** | `python _staging\build\gen_factory_floor2.py --check` — the prior lane's own verifier, which recomputes every §2 number from the geometry and checks all 7 ladders against the deck (6 `ON DECK`, 1 `DEVIATION`). `--check` re-audits the written files without rebuilding, exit 0. |

### 6.3 Route (c) — one log line, and its needle

| | |
|---|---|
| **PASS** | `[GNLog] night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.00x elapsed_s=360.0xx event=OnNightSurvived` — format string at `GrandpaNightGameMode.cpp:2191`, prose at `:2183-2184`, event name at `:2187-2189`. ⛔ **Note what this line does NOT contain: a position.** There is no win location in it because there is no win location in the game. A pass here proves the clock, not the floor. |
| **FAIL (real)** | `[GNLog] night terminal refused call=ResolveWin reason=…` (`GrandpaNightGameMode.cpp:2252`) — either `night_already_has_a_result` or `a_death_beat_is_in_progress`. ⛔ That line deliberately prints `current_state=`, never `state=`, and prints neither `trigger=` nor `outcome=` nor `event=` (`:2239-2251`), so a counter reading `state=Win` **cannot** be satisfied by a refusal. If your counter reports a win, it read the real line. |
| **HARNESS BUG** | ⛔ `verify_loop.py`'s S21 stage **returns FAIL unconditionally** (`GrandpaNightGameMode.cpp:2179-2182`: *"it is a hard-coded FAIL today, not a conditional one"*) and it runs in the `jumpscare_and_death` session where **the player is killed and a win cannot occur** (`:2174-2178`). A `survived_lines` count of 0 there is the harness, not the game. The win line is only observable in the later `dawn_and_win` session. |

### 6.4 The defect that should be fixed regardless of which route is chosen

`GNNavProbeExtentCm = 200.0f` (`GNThreat.cpp:168`) is a **uniform cube**, and a uniform cube is the
wrong shape for a multi-storey level: it projects a deck goal 520 cm up onto a floor polygon 520 cm
down. The proof that it fails is already in the file's own comment (`GNThreat.cpp:542-547`): the
agent erodes the walkable surface by `ceil(44/38) = 2` voxels = **76 cm**, and the default
`(50, 50, 250)` extent is why `bProjectDestinationToNavigation` "is NOT sufficient". **A
z-aware extent — wide in XY, tall in Z, or a two-step project-then-verify — is a smaller change
than any of the three routes and it is a bug on `L_TowerNight` today.**

---

## 7. Method, and everything marked `UNVERIFIED`

**Created:** this file, and nothing else. `L_FactoryNight.umap` read as bytes only, 445 803 B,
mtime 10/01/2026 05:32:48. No build, no test run, no editor, no MCP call, no `Config/` edit.

**Counting rules honoured:** `rg` never invoked; every line count via
`[System.IO.File]::ReadAllLines`, never `Measure-Object -Line`; **every `file:line` in this document
was re-derived in this session by reading that line**, and none was inherited from the brief, from
`factory_second_floor_2026-10-04.md`, or from `AGENTS.md`. **Zeroes were proved on a control
before being trusted:**

| claim | control run in the same sweep | result |
|---|---|---|
| "no climb mechanic in `GNCharacter.*`" | `Ladder\|Climb\|Mantle\|Vault` = **3 in .h, 3 in .cpp**; `Sprint\|Crouch\|Jump` = **121 / 170** | **the brief's ZERO and its 86/121 are both wrong — see below. 3/3 are enumerated and all are English prose in comments.** |
| "`bCanJump` is inert" | `bCanJump` = **17** engine-wide over 18 681 files; `NavAgentProps` / `SetJumpAllowed` / `IsJumpAllowed` / `CanEverJump` = **0** in all 71 project sources | ✅ the 17 are all `Runtime/Engine`, none in `Runtime/NavigationSystem` |
| "Recast does not read `bCanJump`" | `Jump` = **131** hits in the four Recast files, `CanJump` = **0**, `bCanJump` = **0** | ✅ all 131 are `NavLinkJump*` |
| "zero nav links in the factory" | `NavLinkProxy` = 0, `NavLinkCustom` = 0 vs `PlayerStart` = 5, `RecastNavMesh` = 5, `NavMeshBoundsVolume` = 4 | ✅ instrument works |
| "no project gravity override" | project ini `Gravity` = 0 vs engine `BaseEngine.ini` `DefaultGravityZ=-980.0` = 1 | ✅ |
| "no step/slope override" | `MaxStepHeight`, `MaxWalkableFloorAngle`, `SetWalkableFloorZ`, `GravityScale`, `PerchAdditionalHeight` = **0** each in all 71 sources | ✅ |
| factory nav volume exists and covers 520 | `NavMeshBounds_Factory` = 1 hit @ 290338; `NavMeshBoundsVolume_0` @ 113463 | ✅ |
| `!SupportedAgents=ClearArray` at `:895`, header `:850`, agents `:896`, `bForceRebuildOnLoad` `:848`, RecastNavMesh section `:800` | read directly, 898 lines | ✅ all five, and the brief's corrections are right |
| 9 input actions, 13 `BindAction` | `MakeAction` at `GNCharacter.cpp:181-188` + `:223`; `BindAction` at `:642-661` | ✅ 9 and 13, re-counted |

### ⛔ Corrections to the brief

1. **"`Ladder|Climb|Mantle|Vault` — ZERO" is false as written.** It is **3 in `GNCharacter.h` and 3
   in `GNCharacter.cpp`**, and all six are English prose in comments: `GNCharacter.h:71` *"climbs
   back to the low threshold"*, `:409` `// --- Noise ladder, read side ---`, `:667` *"The charge must
   climb back to this"*; `GNCharacter.cpp:97` *"must find a ladder"*, `:101` *"collapses the ladder
   gate"*, `:1081` *"tick is a state that is briefly a lie"*. `Mantle` and `Vault` **are** a proved
   zero (`GNCharacter.h` 0, `GNCharacter.cpp` 0). **The conclusion — no climb mechanic — survives and
   is stronger for the enumeration**, because a reader can now see that all six hits are English.
2. **"86 and 121 hits for `Sprint|Crouch|Jump`" is not reproducible.** Measured: `Sprint|Crouch|Jump`
   = **121 / 170**; `Sprint|Crouch|JumpZVelocity` = 114 / 148; `Sprint|Crouch` = 113 / 144;
   `Crouch|Jump` = 18 / 47. Control: **`Sprint` alone = 107 in `.h`.** Since every candidate pattern
   contains `Sprint`, **no line-count of any of them can be 86 in `GNCharacter.h`** — 86 is below the
   floor. Likely a `.Matches.Count` artefact.
3. ⛔ **`bCanJump=False` at `DefaultEngine.ini:896` does not disable jumping for the player or the
   antagonist, and flipping it to `True` changes nothing.** §2, with 17 engine-wide hits, four
   Recast files at zero, and zero project readers.
4. ⛔ **"a jump may be exactly what makes a stalker reachable" is not the mechanism.**
   `GNThreat.cpp:694 JumpZVelocity = 0.0f` is, and it is a deliberate project line.
5. ⛔ **`GameplayTowerTests.cpp:416-418` is a tautology** — `TestFalse` on a hardcoded
   `const bool bAgentCanJump = false;` at `:399` — **and its comment's mechanism claim about Recast
   is refuted** by the four-file zero. `GameplayTowerTests.cpp:58` also cites
   `DefaultEngine.ini:862` for a line that is at **`:896`**.
6. ⛔ **The win location is not unreachable by the antagonist, because there is no win location.**
   `GrandpaNightGameMode.cpp:975-986` resolves the win on the clock, full stop. The real antagonist
   defect is the 200 cm uniform projection cube (`GNThreat.cpp:168`), which is a bug on
   `L_TowerNight` today and does not need a deck to exist.

### Marked `UNVERIFIED` rather than guessed

- **The live factory navmesh.** `DefaultEngine.ini:810`'s `Recast bounds z[10,940] / bakes on load`
  is a comment dated 2026-09-29. On-mesh %, island count and whether the deck bakes are all
  `UNVERIFIED`. §6.2 is the only way to settle them.
- **Ladder and fire-escape mesh heights**, so whether a 520 cm deck is ladder-reachable at all. The
  `SM_TowerLadder` 420 cm placements (`GrandpaNightGameMode.cpp:174-179`) are precedent, not proof.
- **Whether `SM_FactoryFloor2_Deck` carries collision**, which decides whether Recast can rasterise
  it. The only valid check is the bake itself — `get_simple_collision_count` and
  `get_convex_collision_count` contradict each other and their negative control was non-empty.
- **`BP_Threat`'s nav/agent overrides.** A Blueprint re-initialises its components after the native
  constructor (`GNThreat.cpp:670-675` proves this for the face yaw), so any movement value authored
  on `BP_Threat` would not appear in `AGNThreat`'s CDO and this lane could not see it.
- **Whether `bGenerateNavLinks` is currently true.** `RecastNavMesh.h:839` gives no C++ default in
  the header; it is set in `RecastNavMesh.cpp`'s constructor, which this lane did not read. It
  matters only to §2.7, which is not a recommendation.
- **The factory's chase-beat gap is a design question, not a measurement.** §4.4's mechanical facts
  (two rows, `:1438` refuses a third, `EGNChaseBeat` has no enumerator past `TowerClimb`) are
  measured; whether Phase 2 *should* have a chase beat is `AGENTS.md`'s "LO's call".