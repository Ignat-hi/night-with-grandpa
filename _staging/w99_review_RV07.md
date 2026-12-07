# RV07 — Fresh-eyes review: `GNThreat.cpp` / `GNThreat.h`

- **Lane:** RV07 (read-only review; no source, config, asset or build changes were made)
- **Date:** 2026-12-06
- **Files read end-to-end this session:** `Source/GrandpaNight/GNThreat.cpp` (2264 lines), `Source/GrandpaNight/GNThreat.h` (410 lines)
- **Supporting files read:** `GNCharacter.cpp` / `GNCharacter.h` (flashlight, capsule, look input, noise emission), `GrandpaNightGameMode.cpp` (threat spawn, nav projection, flashlight notification, end-of-night), `Tests/GNThreatPerceptionTests.cpp`, `Tests/GNThreatAnimHysteresisTests.cpp`, `Tests/GNNThreatCollisionTests.cpp`, `Tests/GNChaseTests.cpp`, `Tests/GameplayParkTests.cpp`, `Research/GAMEPLAY_LOOP.md`, receipts `_staging/w95_mesh_cmp.json` and `_staging/build/eyes_flicker_gate_e4_result.json`
- **Engine authority:** `E:\fortnite\UE_5.9\Engine\Source` (`Pawn.cpp`, `AIController.cpp`, `PathFollowingComponent.cpp`, `AIPerceptionStimuliSourceComponent.cpp`, `AISense_Hearing.cpp`, `Actor.cpp`, `Character.cpp`)
- **Verdict:** the state machine, loudness ladder, hearing wiring, nav projection/accept-radius behaviour and the anim-hysteresis fix are correct. Twelve issues remain: 2 medium, 1 low-medium, 9 low. No high-severity defect and no crash-on-shipping-path defect was found.

---

## F1 — MEDIUM — the flashlight beam test ignores camera pitch, so the gameplay beam is not where the visible beam is

**Location (re-read this session):** `Source/GrandpaNight/GNThreat.cpp:2157-2159`, with the contradicting claim in the comment at `:2149-2156`.

```cpp
const FVector ToGrandpa = (MyLoc - PlayerLoc).GetSafeNormal();
const bool bInBeam = FVector::DotProduct(Player->GetActorForwardVector(), ToGrandpa) > FlashlightBeamDotThreshold
    && DistToPlayer < Player->GetFlashlightRange();
```

**What is wrong.** The test is documented as a "3D cone" (`:2149-2156`), but the first operand is the player *actor's* forward vector, which is yaw-only. The camera — and the flashlight spot attached to it — uses the full control rotation including pitch:

- `GNCharacter.cpp:52` — `FirstPersonCamera->bUsePawnControlRotation = true;`
- `GNCharacter.cpp:57` — `Flashlight->SetupAttachment(FirstPersonCamera);`
- `GNCharacter.cpp:169` — `bUseControllerRotationYaw = true;` and no `bUseControllerRotationPitch` anywhere in `Source/` (grep: 0 hits).
- `GNCharacter.cpp:1305-1309` — `HandleLook` feeds yaw and pitch to the controller; only yaw reaches the actor.
- Engine default: `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\Pawn.cpp:98` — `bUseControllerRotationPitch(false)`.

So the visible spot points along `ControlRotation` (yaw + pitch), while the gameplay test points along a horizontal bearing. The two disagree exactly where the game is designed to be played vertically (`GNThreat.h:116-123` names the tower's 420 cm deck pitch as the reason `FlashlightVerticalLethalRange` exists).

**Concrete failure scenario.** On `L_TowerNight`'s deck the player stands 6 m from Grandpa, yaw aligned with him, and pitches *down* to look over the deck edge. The visible spot has left him entirely, but the gameplay dot still reads the horizontal bearing and the exposure timer keeps running — `FlashlightScareTime` (1.2 s) elapses and he flees from a beam that is visibly pointed at the floor. The inverse also holds: on a stairwell/shaft, pitching the camera *up* onto him with ~25° of yaw error puts the visible spot on him (13.5° outer cone about the camera axis), while the horizontal dot fails and the light visibly does nothing. Both are the "aiming lies to the player" failure the design explicitly set out to avoid.

**Spec evidence.** `GNThreat.h:108-112`: *"It is generous on purpose: the visible spot is a 13.5 deg cone (GNCharacter.cpp), so the gameplay cone has to be wider than the visual one or aiming feels like it lies to the player."* `GNThreat.h:116-123` (vertical lethal bound, tower deck). `Research/GAMEPLAY_LOOP.md:106`: the flashlight is *"the only lever against him"* and the player must *"hold it on him"* — the test must follow where the light is held.

**Confidence.** High on the mechanism (source + engine default). The width of the cone (22.33° vs 13.5°) is **not** reported as a defect: `GNThreat.h:108-112` documents it as deliberate. Only the missing pitch component is the issue.

**Suggested direction (implementer wave, not applied):** use the camera/control-rotation forward (e.g. the player's `GetControlRotation().Vector()` or the camera's forward vector) as the beam direction, or use the already-passed-but-unused `PlayerForward` parameter of `OnPlayerFlashlight` (F6) to carry the aim direction.

---

## F2 — MEDIUM — the mesh scale derivation matches height but ignores the bounds origin, so the v43 body floats ~7.7 cm and its head sits ~7.7 cm above the capsule

**Location (re-read this session):** `GNThreat.cpp:1235-1252`, in particular:

```cpp
const double MeshHeightCm = 2.0 * MeshAsset->GetBounds().BoxExtent.Z;
const double TargetHeightCm = 2.0 * Capsule->GetScaledCapsuleHalfHeight();
const double Scale = TargetHeightCm / MeshHeightCm;
MeshComp->SetRelativeScale3D(FVector(Scale));
```

The v43 swap immediately above it (`GNThreat.cpp:1144-1209`) calls only `SetSkeletalMesh` — it never writes the mesh component's relative location. The capsule is now `InitCapsuleSize(44.0f, 98.0f)` at `:865` (196 cm, commit `fabf85f`).

**Measured inputs.**

- `_staging/w95_mesh_cmp.json`:
  - `/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43` — `origin [0.0, 18.68, 172.03]`, `extent [49.22, 66.17, 162.55]`, `height_cm 325.1`
  - `/Game/GN_Character/GN_Grandpa.GN_Grandpa` — `origin [0.19, 0.29, 93.34]`, `extent [35.12, 26.07, 95.83]`, `height_cm 191.7`
- `_staging/build/eyes_flicker_gate_e4_result.json` (level `L_ParkNight`, actor class `BP_Threat_C`, `started_utc 2026-10-03T05:26:01Z`): the mesh component's `_component_relative_location` is `[0.0, 0.0, -96.0]`.

**The arithmetic.**

- Scale = 196 / 325.1 = 0.602891.
- Scaled bounds origin Z = 172.03 × 0.602891 = 103.715 cm; scaled extent Z = 98.0 cm.
- With the component at z = −96 relative to the actor (capsule centre), the mesh's rendered Z span is
  `[-96 + 103.715 − 98, -96 + 103.715 + 98] = [-90.28, +105.72]` cm.
- The capsule spans `[-98, +98]` cm.

So the body's lowest rendered point is **7.72 cm above the capsule bottom** (it floats above the floor) and its highest is **7.72 cm above the capsule top**. The old mesh was nearly correct under the same formula (`[-98.49, +93.17]` against a then-192 cm capsule) because its bounds origin (93.34) was almost exactly its half-height (95.83) — the block silently assumed "pivot at the feet". v43's origin (172.03) is 9.48 cm above its bottom before scaling, i.e. 5.71 cm after, and the −96 offset was never updated.

**Why the test cannot see it.** `GNNThreatCollisionTests.cpp:1464-1485` (`NightWithGrandpa.GNThreat.Mesh.RenderedHeightMatchesTheCapsule`) computes `2 * BoxExtent.Z * ScaleZ` and asserts it is in `[180, 205]` and within 1.0 cm of `CapsuleCm`. It never reads `GetBounds().Origin`, `GetRelativeLocation()`, or the world-space Z of the mesh. Grep for `Origin|RelativeLocation|GetRelativeLocation` in that test file: **0 hits**.

**Concrete failure scenario.** In every map and every PIE run, the antagonist's whole rendered body is 7.7 cm higher than the collision capsule that the game moves and aims at: the feet do not touch the ground, and a jumpscare framed on the capsule's top is 7.7 cm low relative to the visible head. Purely visual, but constant and in the primary subject of the game.

**Spec evidence.** The block's own contract is that the correction is *derived, never typed* (`:1224-1230`) and "the factor is recomputed from the asset's own bounds" — the derivation currently uses half of the bounds. `AGENTS.md` §4 records the v43 import at 325.1 cm as an asset defect and the scale derivation as its fix; a fix that leaves the mesh off the floor is half-applied. The render gate (§4.1) is the instrument that would have caught it, and the suite's own assertion cannot.

**Confidence.** High on the arithmetic and on the code path. **Medium** on the −96 value still being current: the receipt is from 2026-10-03, before the v43 swap, but no later code or receipt changes the relative location, and `BP_Threat_C`'s mesh reference is overridden at runtime rather than re-authored. If a designer has since re-authored the mesh component's location, this item collapses to "verify the placement" — the test gap stands either way.

**Suggested direction (not applied):** derive the location from the origin as well, e.g. `RelZ = -(GetBounds().Origin.Z * Scale)` after the uniform scale, which lands the scaled bottom on the capsule bottom; and extend the test to assert the world-space bottom of the mesh against the capsule bottom.

---

## F3 — LOW-MEDIUM — Retreat still re-issues `MoveToLocation` every tick; the `bMoveIdle` guard the comment says all four moving states share is absent from exactly that branch

**Location (re-read this session):** `GNThreat.cpp:1913-1921` (the hoisted guard and its comment), `:1962` (Wander guard), `:1995` (Stalk guard), `:2014` (Charge guard), and `:2033-2056` (Retreat — no guard; `MoveToLocation` at `:2049`).

The comment at `:1913-1919` states the mechanism and claims the fix: *"handing it a fresh one every frame at 60 Hz restarts the move each time, so the agent never actually arrives… That is the same mechanism as the retreat bug already fixed below… this is that same guard, hoisted so all four moving states share it."* The Retreat case does not use `bMoveIdle`. The comment at `:2052-2054` compounds it: *"Otherwise issue nothing: the path following component keeps whatever request it already had"* — but the code path above it has just issued a fresh request unconditionally.

**Engine evidence.** `E:\fortnite\UE_5.9\Engine\Source\Runtime\AIModule\Private\Navigation\PathFollowingComponent.cpp:385-390`: when `RequestMove` is called and the component is not `Idle`, it calls `OnPathFinished(EPathFollowingResult::Aborted, FPathFollowingResultFlags::NewRequest)`, then `Reset()` and installs the new path (`:396-404`). The only re-use branch (`:379-382`) requires `Status == Paused`, the *same* path object and the same goal actor — not this call pattern. There is no "same goal" early-out.

**Concrete failure scenario.** Any flashlight scare: during the 8 s Retreat, `FindRetreatDestination` uses the player's live position each frame (`:2036-2041`), so the goal moves and the request is rebuilt every tick; the PFC aborts and replans on every one. The flee stutters and covers far less than `RetreatDistance` (2400 cm), and the player sees him stand/shuffle in the beam. This is the failure mode the file's own comment describes and believes it has fixed.

**Spec evidence.** The file's own contract at `:1913-1919` and `:2052-2054`; the engine behaviour above. No design document is needed — the code and its comment disagree.

**Confidence.** High. Fix is a one-line `if (bMoveIdle)` wrapper (or `if (!bMoveIdle) break;` at the top of the Retreat case), matching Stalk/Charge.

---

## F4 — LOW — two dead flashlight members

**Location (re-read this session):** `GNThreat.h:389-390`:

```cpp
bool bPlayerLitThisFrame = false;
bool bPlayerWasInBeam = false;
```

**What is wrong.** Zero reads, zero writes, zero references anywhere in `Source/` (grep count across the tree = 2, the declarations themselves). The live state is `FlashlightExposureTimer` (`GNThreat.h:387`), which is what `TransitionCheck` actually uses (`:2163`, `:2186`, `:2191`).

**Failure scenario.** No runtime effect. It is a false signal to the next reader: the names imply a per-frame beam flag is maintained and could be consumed elsewhere.

**Spec evidence.** `AGENTS.md` §2.6: *"No greyboxes, no TODO stubs, no dead code in shipped content."*

**Confidence.** High.

---

## F5 — LOW — unused include and unused forward declaration

**Location (re-read this session):** `GNThreat.cpp:6` — `#include "GNAudioDirector.h"`; `GNThreat.h:20` — `class UAudioComponent;`.

**What is wrong.** No `GNAudioDirector`/`UGNAudioDirector` symbol appears anywhere else in `GNThreat.cpp` (grep: 1 hit, the include). No `UAudioComponent` use appears in either file. The voice path is driven through `GNVoiceSubsystem` and the Blueprint, not the audio director.

**Failure scenario.** None at runtime; compile-time coupling that makes the module look audio-director-dependent and slows rebuilds marginally.

**Spec evidence.** Same dead-code rule as F4; the project's include discipline is visible in the rest of the file, where every include has a live use.

**Confidence.** High.

---

## F6 — LOW — `OnPlayerFlashlight`'s `PlayerForward` parameter is unused

**Location (re-read this session):** declaration `GNThreat.h:184`; definition `GNThreat.cpp:1869-1885`.

**What is wrong.** The definition names `PlayerForward` and never reads it. The body only primes `LastKnownNoiseLocation`/`LastNoiseTime` from `PlayerLocation`. This is the one value a caller can supply that would let the beam test follow the camera aim (F1), and it is discarded.

**Failure scenario.** A caller (`GrandpaNightGameMode.cpp`'s flashlight notification) passes the player's aim direction believing it is used; the beam continues to use the yaw-only actor forward. If the parameter is meant to be dead, it should not exist; if it is meant to be used, F1 is the bug.

**Spec evidence.** The header's own beam rationale (`GNThreat.h:108-112`) requires the gameplay beam to track the visible beam.

**Confidence.** High that it is unused; Medium on whether the intended fix is to use it or delete it.

---

## F7 — LOW — the `StimuliSource` component is inert scaffolding

**Location (re-read this session):** `GNThreat.cpp:935` (creation), `GNThreat.h:34-36` (member and comment). Grep for `StimuliSource|RegisterWithPerceptionSystem|RegisterForSense|bAutoRegisterAsSource|RegisterAsSourceForSenses` in the file: only the include and the creation.

**What is wrong.** `UAIPerceptionStimuliSourceComponent` registers its owner as a *source for senses that consume registered sources* (sight). This actor only has a hearing sense, which consumes reported noises, not registered sources. The component also defaults to not registering: `bAutoRegisterAsSource(false)` at `E:\fortnite\UE_5.9\Engine\Source\Runtime\AIModule\Private\Perception\AIPerceptionStimuliSourceComponent.cpp:12`, and an empty `RegisterAsSourceForSenses` short-circuits registration at `:44-48`. No C++ path configures either. The header comment is honest about it — *"Makes Grandpa himself audible to nothing, but lets him register as a stimuli source for future sight"* — but there is no sight sense and no caller.

**Failure scenario.** No runtime effect today. The cost is reader confusion: the component's presence says a sight pipeline exists when it does not, and the "audible to nothing" phrasing reads as a joke rather than a design status.

**Spec evidence.** Dead-code rule (`AGENTS.md` §2.6). Do not remove blindly: a Blueprint could configure the component's own properties (it is a default subobject visible in the Blueprint's component tree; the C++ member is `VisibleAnywhere, BlueprintReadOnly` but the component's internals are `EditAnywhere`). That is **UNVERIFIED** — the asset is binary and was not opened in this read-only lane.

**Confidence.** High that it is inert from C++; Medium overall because of the Blueprint caveat.

---

## F8 — LOW — the nav-snap refusal throttle uses process-wide statics that are not keyed by world, unlike its sibling gate

**Location (re-read this session):** `GNThreat.cpp:705-706`:

```cpp
static float LastLogTime = -1.0f;
static uint32 Folded = 0;
```

Compare `FGNNavRequestGate` at `:258-266`, which deliberately carries `const AActor* Threat` and `const UWorld* World` per gate (`:260-261`).

**What is wrong.** The refusal throttle's state survives world teardown. In an editor session both the editor world and the PIE world exist; in the test suite many transient worlds are created. A refusal in one world within `GNMoveRequestLogPeriod` of another world's refusal is counted as `folded` and never printed for the second world.

**Failure scenario.** A lane is diagnosing a new level (the exact situation the line exists for) and the first `nav snap refused` line in that level is silently swallowed because a different world logged one 2 s earlier. The instrument reports silence where there was a refusal. It cannot change movement — diagnostic-only.

**Spec evidence.** `AGENTS.md` §3 trap 6 (*"Never report a zero without proving the instrument"*) and the pattern the file itself established in `FGNNavRequestGate`.

**Confidence.** High on the mechanism; impact confined to diagnostics.

---

## F9 — LOW — `GetPathFollowingComponent()` is dereferenced unguarded in `UpdateMovement` while the same file null-checks it elsewhere

**Location (re-read this session):** `GNThreat.cpp:1920`:

```cpp
const EPathFollowingStatus::Type PathStatus = AIC->GetPathFollowingComponent()->GetStatus();
```

The same file treats the result as nullable at `:456` (`AIC ? GNPathFollowingStatusName(AIC->GetMoveStatus()) : ...`) and at `:1492` (`if (AIC->GetPathFollowingComponent())`).

**What is wrong.** A controller that has no path-following component (a custom/test `AAIController` subclass that suppresses the optional subobject) crashes in `Tick` with a null dereference instead of no-opping the movement update.

**Failure scenario.** A future test fixture or a Blueprint controller with the PFC removed crashes on the first threat tick. The stock `AAIController` creates one (`AIController.cpp:44`, `CreateOptionalDefaultSubobject<UPathFollowingComponent>`), so the shipping risk is low.

**Spec evidence.** The file's own null-safety at `:456` and `:1492`; `AGENTS.md` §2.6's "never suppress, fix the root cause" is not in play — this is a missing guard, not a suppression.

**Confidence.** High on the inconsistency; Low on reachability in shipping.

---

## F10 — LOW — a held beam suspends the Retreat duration; releasing the light returns him to the hunt with no dormancy

**Location (re-read this session):** `GNThreat.cpp:2161-2182` (beam branch; `return` at `:2181`), `:2212-2263` (state durations; Retreat at `:2254-2258`), `:1549-1556` (same-state early return), `:1896` (`StateTimer` accrual).

**What is wrong.** Once `FlashlightExposureTimer >= FlashlightScareTime`, a beamed frame calls `SetState(Retreat)` — which is a no-op because the state already is Retreat, so the timer is **not** reset by `:1560` — and then `return`s before the duration switch. Every subsequent beamed frame repeats that return. `StateTimer` keeps growing. When the player finally releases the light, `bInBeam` is false, the duration switch runs, sees `StateTimer >= RetreatDuration` (8 s), and returns him to Wander on that same frame.

**Concrete failure scenario.** The player holds F on Grandpa from >9 m for 20 s. He stays in Retreat for the whole 20 s (not the 8 s `RetreatDuration` promises), and the instant the beam goes off he is back in Wander and free to re-hunt — the "dormant this long before hunting again" window is zero, not 8 s. With F3, the same 20 s is also spent re-issuing his flee path every tick, so he may barely have moved.

**Spec evidence.** `GNThreat.h:129-131`: *"After a retreat, Grandpa is dormant this long before hunting again."* The observable contradicts the documented meaning of the value; whether "holding the light keeps him pinned" is desirable is a design decision, but the current coupling of the dormancy clock to the hold is not stated anywhere.

**Confidence.** High on the mechanism (verified line by line); Medium on intent (the pinning may be intended, the zero-dormancy on release less so).

---

## F11 — LOW — stale self-referential line pointers and one stale value, in comments that exist to be evidence

**Locations (all re-read this session):**

- `GNThreat.cpp:469` — *"the 96 half-height InitCapsuleSize set at GNThreat.cpp:383"*. The call is `InitCapsuleSize(44.0f, 98.0f)` at `:865`; `:383` is inside the nav observability tables, not the constructor.
- `GNThreat.cpp:1219` — *"THIS ACTOR InitCapsuleSize(44, 96) -> 192 cm (GNThreat.cpp:850)"*. Now 44/98 → 196 at `:865`; the test asserts 98/196 (`GNNThreatCollisionTests.cpp:700`, `:707`). This is the comment block that justifies the scale derivation of F2, so the wrong height is expensive.
- `GNThreat.cpp:1573-1576` — cites `GNThreat.cpp:148` for `SetActorHiddenInGame(true)`; the call is `:1474`.
- `GNThreat.cpp:1612-1613` — *"the lethal beam at :737 and the proximity check at :770"*; they are `:2174` and `:2204-2207`.
- `GNThreat.cpp:2085-2086` — says `WanderIdleSeconds` *"was written at :1405 and :1411"*; the writes are `:2074` and `:2080`.

**Failure scenario.** The project's own fourth truth pass records that wrong pointers are its most persistent documentation defect: *"A wrong pointer is worse than a wrong number, because it looks like evidence — the sentence reads as verified and the reader never re-opens it"* (`AGENTS.md`, fourth truth pass). Here the first two are not historical retractions but live claims about the current capsule, in the block a maintainer must read before touching the scale derivation.

**Spec evidence.** `AGENTS.md` fourth truth pass (pointer table), §3 trap 5 (citation rule: `file:line` must be re-read in the session).

**Confidence.** High — each pointer was checked against the current file.

---

## F12 — LOW — one log line uses `LogTemp` where every other line in the file uses `LogGNLog`

**Location (re-read this session):** `GNThreat.cpp:833`:

```cpp
UE_LOG(LogTemp, Warning, TEXT("[GNLog] threat face yaw SKIPPED: no USkeletalMeshComponent on %s"), ...);
```

**What is wrong.** It is the only `LogTemp` line in the file (grep: 1 hit). The project's log audits and receipts filter on the `LogGNLog` category. A category-filtered capture would miss the "the face is 90° off" warning — the one diagnostic that says the compensation did not run. The message text still begins with `[GNLog]`, so a raw text grep finds it, but category-based tooling does not.

**Failure scenario.** A PIE/test run that captures only `LogGNLog` loses the face-yaw skip line and the face-orientation defect reads as "no warning was emitted".

**Spec evidence.** The file's uniform category convention; `AGENTS.md`'s evidence rules (the log line must be capturable by the instrument the project uses).

**Confidence.** High.

---

## Examined and cleared (no issue)

These were traced and checked against source/engine/tests and are **not** findings:

1. **State machine and loudness ladder.** `OnPerceptionUpdated` (`GNThreat.cpp:1817-1867`) reads `Stimulus.Strength` as loudness (`:1835`), gates Charge at `>= ChargeHearingThreshold` 0.75 (`:1844-1845`, `GNThreat.h:67`) and Stalk at `>= StalkHearingThreshold` 0.3 (`:1846`, `GNThreat.h:51`), matching the emitted values (crouch 0.55 × 0.45 = 0.2475, walk 0.55, sprint 1.65 — `GNCharacter.h:1298`, `:1302`, `:964`). `bChargeOnLoudNoise` ships `true` (`GNThreat.h:76`; asserted by `GNChaseTests.cpp:896-897`). The `Retreat → Stalk` branch (`:1860-1865`) correctly requires a fresh above-threshold stimulus, and the `Charge` branch correctly excludes Retreat.
2. **Hearing model.** `HearingRange` is re-applied in `BeginPlay` (`:1429`) with `ConfigureSense` (`:1444`), and the affiliation filter is re-applied for the Blueprint-override reason (`:1440-1442`). The linear audible-distance model (`AISense_Hearing.cpp:143-165`) and `Stimulus.Strength == ClampedLoudness` (`:164-165`) match the code's comments.
3. **Nav acceptance radius.** `-1.0f` in Wander/Retreat resolves to `AgentRadius * 0.1` (`PathFollowingComponent.cpp:125`, `:705`), while Stalk passes 440 cm and Charge passes `AttackDistance` 220 cm explicitly — consistent with `GNThreat.h:54-60` and `:100-102`. The proximity kill (`:2204`) fires at the same 220 cm the Charge acceptance uses.
4. **Nav projection ladder.** `GNProjectMoveDestination` (`:725-764`) uses split extents and a two-verdict refusal; `FindRetreatDestination` (`:2099-2131`) walks 1.0/0.5/0.25 of 2400 cm and rejects a projection that travelled further than the 200 cm snap. Coherent with the 420 cm tower deck pitch the header cites.
5. **`SetState` semantics.** The first call always runs the switch (`:1551-1557`), the state timer and exposure timer reset on a real transition (`:1559-1560`), the voice cue and animation are played before the terminal Attack path (`:1569-1589`), and `OnAttackLunge`/`TriggerDeath`/`NotifyPlayerDied` are ordered so the death beat reaches the player before the night ends (`:1605-1633`).
6. **Anim hysteresis.** `bWasPatrolling` is derived from the live single-node sequence (`:2083`), not a stale member; the accumulator branch that is read is the branch that is reset (`:2072-2081`); the documented "same asset for both slots" hazard is covered by `NightWithGrandpa.GNThreat.Anim.PatrolAndStandstillAreDistinctAssets` (`GNThreatAnimHysteresisTests.cpp:872-907`). The historical WanderMovingSeconds/WanderIdleSeconds bug is genuinely fixed in the current logic.
7. **Face-yaw compensation.** `GNApplyFaceYawCompensation` (`:818-843`) assigns an absolute yaw, keeping pitch/roll, so re-entry is a no-op; the BeginPlay call at `:1329` is after the scale block and after the Blueprint archetype has been applied. The measured rationale is documented at `:792-816`.
8. **Collision.** `ApplyEndoskeletonCollision` (`:994-1088`) sets `PhysicsActor` on the mesh and `CharacterMesh` on the capsule, both of which exist in `Engine/Config/BaseEngine.ini:3115`/`:3114` (the file's own comment cites `:3113`/`:3112`, a two-line engine-version drift, not a behavioural defect), and the project adds no profile overrides (grep of `Config/DefaultEngine.ini`: no `CollisionProfile`/`Profiles` sections). `SetThreatEnabled` restores both collision and visibility (`:1474-1475`), and `SetActorEnableCollision` re-runs the actor's collision setup (`Actor.cpp:5359-5377`).
9. **Possession.** `PossessedBy` (`:1455-1464`) sets the capsule to ignore `ECC_Pawn` so the antagonist does not block the player; the mesh's `PhysicsActor` profile can still block/query on its own channels. Intentional and consistent with the comment.
10. **Delegate binding.** `OnTargetPerceptionUpdated` is bound under `IsAlreadyBound` (`:1449-1452`), so a reinstanced Blueprint cannot double-fire `OnPerceptionUpdated`.
11. **No lifetime hazards.** The class sets no timers; all durations are float state. `SetThreatEnabled(false)` at end of night stops the tick (`:1891-1894`) and hides the actor; the actor is not destroyed from within its own tick. `OnPerceptionUpdated` checks `bEnabled` and `IsValid(Actor)`.
12. **`OnPlayerFlashlight` world use.** It runs only on a live actor; `GetWorld()->GetTimeSeconds()` (`:1882`) cannot be null there.
13. **Random wander.** `RandStream` is an unseeded `FRandomStream` — deterministic per run. With one threat this is reproducibility, not a bug; noted, not flagged.
14. **Tests reviewed for coverage.** The perception tests exercise the ladder through the real private handler; the anim tests exercise hysteresis; the collision tests cover profiles and the height band. The two gaps found are F2 (placement never asserted) and F1 (the beam test's cone math in `GameplayParkTests.cpp` assumes the actor forward is the aim direction, which is the same wrong model as the code — so the test certifies the defect rather than catching it).

---

## Not verified in this lane

- Whether `BP_Threat` currently overrides the mesh component's relative location (binary asset; the receipt used is 2026-10-03, pre-v43; the C++ swap path never writes it).
- Whether a Blueprint configures `StimuliSource` (binary asset; the component is visible in the BP component tree).
- Any runtime/render judgement of F2: the arithmetic is from asset bounds + a measured component offset, not from a fresh frame. The render gate (§4.1) should confirm the 7.7 cm float in one `read` of a PIE frame before the fix is called done.

---

**Total: 12 issues — 2 MEDIUM, 1 LOW-MEDIUM, 9 LOW.**
