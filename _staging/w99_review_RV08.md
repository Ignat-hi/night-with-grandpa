# w99 review — RV08, character controller (read-only lane)

Date: 2026-12-06
Lane: RV08, read-only. No source file was edited, renamed, deleted or created; this report is
the lane's only artefact. No build was run, the editor was not launched, nothing was committed.

Files read in full this session:

- `Source/GrandpaNight/Character/GNCharacter.cpp` (2240 lines)
- `Source/GrandpaNight/Character/GNCharacter.h` (1445 lines)

Cross-checked (not owned, read for evidence): `Tests/GNFearToolsTests.cpp`,
`Tests/GNMenuWidgetTests.cpp`, `GNThreat.h/.cpp`, `GrandpaNightGameMode.cpp`,
`GNVerbDriver.cpp`, `GNAudioDirector.cpp`, `GNUIStatics.cpp`, and engine source under
`E:\fortnite\UE_5.9\Engine\Source` (project association is 5.9; engine build CL 60738873).

Every `file:line` below was re-read this session. Where engine behaviour is asserted, the engine
file and line are given and were read this session, not recalled.

---

## Findings

### 1. HIGH — Look is mapped to Mouse2D *and* MouseX *and* MouseY, so vertical mouse motion also yaws the camera

**Location:** `Source/GrandpaNight/Character/GNCharacter.cpp:279-281` (mappings),
`:1305-1309` (`HandleLook`), `:352-354` (legend row).

```cpp
IMC->MapKey(LookAction, EKeys::Mouse2D);
IMC->MapKey(LookAction, EKeys::MouseX);
IMC->MapKey(LookAction, EKeys::MouseY);
```

```cpp
void AGNCharacter::HandleLook(const FInputActionValue& Value)
{
    AddControllerYawInput(Value.Get<FVector2D>().X);
    AddControllerPitchInput(Value.Get<FVector2D>().Y);
}
```

**Mechanism, from the engine source.** An `Axis2D` action receives every mapping's raw key value
reinterpreted as that action's value type (`EnhancedPlayerInput.cpp:472`,
`FInputActionValue(ValueType, RawKeyValue.Get<FVector>())`). `MouseX` and `MouseY` are `Axis1D`
keys (`InputCoreTypes.cpp:535-536`), and `UPlayerInput` stores a 1D key's delta in the **X**
component of its raw value (`PlayerInput.cpp:332`). `Mouse2D` is the `Axis2D` key paired to
`MouseX`/`MouseY` (`InputCoreTypes.cpp:537`); the paired-axis mirroring copies MouseX's X into
Mouse2D's X and MouseY's X into Mouse2D's **Y** (`PlayerInput.cpp:348-357`), and the paired key
then samples both axes (`PlayerInput.cpp:1347-1356`). Multiple mappings of one action are merged
per component with `TakeHighestAbsoluteValue` by default (`EnhancedPlayerInput.cpp:501-509`;
default at `InputAction.h:127`). The `FInputActionValue(ValueType, Axis3D)` constructor only
zeroes Z for `Axis2D` (`InputActionValue.h:49-65`), so a MouseY mapping contributes `(dy, 0)`.

**Failure scenario (shipped defaults, no triggers on the mappings).** Move the mouse purely
vertically by `dy`:

- Mouse2D mapping contributes `(0, dy)`.
- MouseX mapping contributes `(0, 0)` and is skipped (zero magnitude).
- MouseY mapping contributes `(dy, 0)` — its dy lands on the **X** component.

Merged value = `(dy, dy)`. `HandleLook` therefore adds `dy` to **yaw** as well as pitch. Looking
up or down turns the player horizontally by the same amount. On a mixed move `(dx, dy)` with
`|dy| > |dx|`, the merged X becomes `dy` instead of `dx` (for example `dx=2, dy=10` yaws by 10
instead of 2). Pure horizontal motion is correct, and a perfectly equal diagonal is correct,
which is why the defect can survive casual use and every automated assertion.

**Why the suite does not catch it.** `Tests/GNFearToolsTests.cpp:1587` requires only that
`GNIA_Look` carries `Mouse2D`; `:1670` asserts the number of *actions*, not the number of
mappings. `Tests/GNMenuWidgetTests.cpp` compares the legend's key set against the mapping
context, and the legend at `GNCharacter.cpp:352-354` lists all three keys, so the wrong mapping
is enshrined on both sides of the comparison.

**Suggested fix (implementer wave):** delete the `MouseX` and `MouseY` `MapKey` lines and remove
those two keys from the legend row; `Mouse2D` alone carries both axes through the engine's
paired-axis state. Then extend the movement test (or add a look-analogue) so a purely vertical
raw delta cannot produce X.

**Confidence:** High. This is engine behaviour observed in source, not inference from symptoms.

---

### 2. MEDIUM — Listen, light and peek are mutually exclusive in one direction only; all three can be true at once

**Location:** `GNCharacter.cpp:1422-1428` (`SetListening` forces the light off on entry),
`:1316-1340` (`SetFlashlight` has no listening guard), `:1479-1505` (`SetPeeking` has no
listening guard), `:1430-1436` (comment claiming the exclusion), `:1246-1262` (only movement
exits listen/peek).

**Failure scenario.**

1. Hold `Ctrl`: listening starts, and `SetListening` forces the torch off (`:1425-1428`).
2. While still holding `Ctrl`, press `F`: `HandleFlashlight` calls `SetFlashlight(true)`.
   Nothing in `SetFlashlight` checks `bListening`, so the torch turns on and the GameMode is
   notified (`:1375-1381`), i.e. Grandpa is told the light came on while the player listens.
3. Press `Q`: `SetPeeking(true)` checks only light-on, battery latch and charge (`:1479-1505`);
   it does not check `bListening`, so the peek engages.

Result: `bListening && bFlashlightOn && bPeeking` simultaneously. Both resources drain (stamina
at `:552-569`, battery at `:1908-1913`), the FOV narrows while the camera leans, and the stated
design — "While listening, the flashlight stays off: you need your ears, not eyes"
(`:1424`), and "Two verbs that both claim the body, the FOV and the lean cannot both be true"
(`:1430-1436`) — is false.

**Spec evidence.** `GNCharacter.h:9-11` (the fear-kit table) says LISTEN "forces the light off"
and costs stamina while LIGHT costs battery; `GNCharacter.h:22-28` says peek "is refused outright
when the light is off", which is exactly the state listening is supposed to guarantee. The test
whose comment claims both directions — `Tests/GNFearToolsTests.cpp:1292-1293` ("in both
directions") — asserts only listening ending a peek (`:1294-1299`); there is no
peek-or-light-ends-listening assertion anywhere.

**Suggested fix:** make the exclusion symmetric. Either `SetFlashlight(true)` ends listening (with
its own `[GNLog]` line, matching how `SetListening(true)` ends a peek), or it refuses while
listening; and `SetPeeking(true)` should refuse while `bListening`. Extend
`PeekRefusalsAndCost` to drive the other direction so the comment at `:1292` becomes true.

**Confidence:** High on reachability (three public calls in the stated order produce the state).

---

### 3. MEDIUM — Footstep noise and footstep events fire in mid-air; a fall is announced one step at a time and then again on landing

**Location:** `GNCharacter.cpp:464-473` (Tick gate), `:2094-2164` (`EmitFootstepNoise`),
`:894-914` (`Landed`).

```cpp
if (!bDead && GetVelocity().Size() > 40.0f)
{
    const float DistSinceLastStep = FVector::Dist(GetActorLocation(), LastFootstepLocation);
    if (DistSinceLastStep >= FootstepIntervalDistance)
    {
        LastFootstepLocation = GetActorLocation();
        EmitFootstepNoise();
        OnFootstepTaken(IsCrouched());
    }
}
```

There is no `IsMovingOnGround()` / `IsFalling()` test, and the interval is measured in **3D**
distance. `JumpZVelocity` is `480` (`GNCharacter.h:155`), gravity is 980, so a standing jump has
about 0.98 s of airtime and a 3D path of roughly 350-400 cm; `FootstepIntervalDistance` is 120 cm
(`GNCharacter.h:1295`). A jump therefore emits 2-3 footstep noises while airborne, and walking
off a ledge emits one per 120 cm of fall. Each is at walk loudness 0.55 (`GNCharacter.h:1298`),
which is above `AGNThreat::StalkHearingThreshold` 0.30 (`GNThreat.h:51`), so the airborne steps
promote Grandpa to Stalk and refresh his target from the falling player's position. `Landed`
then adds the intended `LandingNoiseLoudness` 0.9 as well (`:910-913`), so the fall is priced
twice. `OnFootstepTaken` also drives the Blueprint/audio layer, i.e. audible footsteps in flight.

**Corroboration, out of lane:** `GNAudioDirector.cpp:1236-1260` runs the same distance-only
cadence for the actual footstep sounds with only an `IsDead()` guard, so the audio shares the
defect.

**Suggested fix:** require `GetCharacterMovement()->IsMovingOnGround()` in the Tick gate (the
engine accessor already used for `IsFalling()` at `:885`), and apply the same condition to the
audio cadence. `Landed` already owns the landing case.

**Confidence:** High on behaviour. Whether a jump should make *some* noise is a design question,
but regular footstep events at walk loudness while airborne are not the stated model — the
header documents `Landed` as the landing-noise owner (`GNCharacter.h:798-801`).

---

### 4. MEDIUM — The documented listen/sprint economy does not hold: listening at zero stamina is unlimited, and every chase refills the pool

**Location:** `GNCharacter.cpp:552-569` (listen drain), `:561-562` (pool-bound claim),
`GNCharacter.h:978-999` (rationing claim), `GrandpaNightGameMode.cpp:2481-2487` (refill at beat
start).

Two mechanical facts compose into a contradiction:

- The listen drain is `Stamina = FMath::Max(0.0f, Stamina - DeltaSeconds * ListenStaminaDrainRate)`
  (`:568`), and `SetListening` does not refuse at zero stamina. A player who has spent the pool
  can therefore listen indefinitely; the comment's "a listen session is bounded by the pool
  (6 / 0.35 = 17.1 s)" (`:561-562`) is false for an empty pool.
- `StartChaseBeat` calls `SetSprintStaminaProfile(...)` then `RefillSprintStamina()`
  (`GrandpaNightGameMode.cpp:2486-2487`), which sets `Stamina = SprintStaminaPool` and clears
  `bStaminaExhausted` (`GNCharacter.cpp:1647-1651`). The GameMode comment states this is
  deliberate ("starting a beat at full is correct", `:2481-2485`).

The character header states the opposite design: "listening in the base loop rations the chase
sprint. That tension is free" (`GNCharacter.h:978-982`). With the refill, base-loop listening
cannot affect any chase at all — whatever it drained is restored at the bell. The two comments
were written as deliberate decisions and cannot both be true.

**Suggested fix:** an owner decision, then make the loser's comment honest. If the beat-start
refill stays, delete the rationing claim from the character header and the pool-bound claim from
`:561-562`, and decide whether zero-stamina listening should remain the free floor (the header's
"always-available floor" language at `GNCharacter.h:14-19` suggests it might be intentional).
If the rationing is the design, do not refill at beat start — rescale only, as
`SetSprintStaminaProfile` already does.

**Confidence:** High on both mechanics; the finding is the contradiction, not a guess about
which side is wanted.

---

### 5. LOW — The chase stamina profile is never restored, so the base loop permanently inherits the last beat's pool and recovery

**Location:** `GrandpaNightGameMode.cpp:2486` (the only caller of `SetSprintStaminaProfile`),
`GNCharacter.cpp:1626-1645` (the profile setter), `GNCharacter.h:574-575` ("the pool is
per-chase"), `GNCharacter.h:948-959` (base 6 s pool / 12 s recovery; CHASE_1 6/12, CHASE_2
8/10).

`EndChaseBeat` does not restore the base profile, and no other code writes
`SprintStaminaPool`/`SprintStaminaRecovery` (grep over `Source/GrandpaNight` finds only the setter
and the one GameMode call). After CHASE_2 the character keeps the 8 s / 10 s profile for the
rest of the night: listening then buys 8 / 0.35 = 22.9 s instead of the documented 17.1 s, and
recovery is faster than the authored base 12 s. "Per-chase" describes a number that outlives the
chase.

Related, same call site: the rescale in `SetSprintStaminaProfile` is immediately overwritten by
`RefillSprintStamina`, so the scaling computation at `:1641-1644` has no observable effect at
this caller.

**Suggested fix:** restore the base profile in `EndChaseBeat` (or document that the last beat's
profile is intentionally permanent and update the header).

**Confidence:** High on the mechanism; Medium on intent.

---

### 6. LOW — A zero `FlashlightBatteryCapacity` makes the exhaustion state machine strobe and fires `OnBatteryExhausted` on a "full" gauge

**Location:** `GNCharacter.cpp:1834-1848` (`GetFlashlightBatteryNormalized` returns 1.0 for
capacity <= 0), `:1709-1714` (integration clamps charge to 0), `:1927-1985` (exhaustion/re-arm).

With capacity 0, charge is 0 from `BeginPlay` (`:414`). The exhaustion test at `:1937` does not
require spending, so the first `UpdateFlashlightBattery` sets `bBatteryExhausted = true`, fires
`OnBatteryExhausted()` and logs "battery exhausted" while the gauge reads Full (1.0). The next
frame the re-arm test `FlashlightBatterySeconds >= RearmAt` is `0 >= 0`, so it clears the latch and
logs "battery re-armed"; the frame after it exhausts again. At 60 fps that is ~30 cycles/s, each
firing `OnBatteryExhausted` and two `[GNLog]` lines, and the torch cannot stay lit because the
latch alternates every frame.

Zero capacity is explicitly defended in three other places — `GetStaminaNormalized` (`:1664`),
`GetFlashlightBatteryNormalized` (`:1842`), `SetSprintStaminaProfile` (`:1626-1635`) — so the
state machine's omission is a hole in the same "a designer typed zero" contract. The property is
`EditAnywhere` (`GNCharacter.h:848-849`).

**Suggested fix:** treat `capacity <= 0` as "no battery to model" before the exhaustion state
machine, or guard the exhaustion branch on `bSpending` (and the re-arm on `RearmAt > 0`).

**Confidence:** High on behaviour; Low likelihood of shipping with the default changed.

---

### 7. LOW (latent) — The mapping context is added only from `BeginPlay` behind a `GetController()` check; a mid-session respawn would lose all input silently

**Location:** `GNCharacter.cpp:387-403` (the only `AddMappingContext` call in the module),
`:792-818` (`SetupPlayerInputComponent`).

For the initial spawn the order is safe: `UEngine::LoadMap` calls `SpawnPlayActor` before
`World->BeginPlay()` (`UnrealEngine.cpp:16059` and `:16073`), and possession happens in
`FinishRestartPlayer` (`GameModeBase.cpp:1362-1364`). A pawn spawned after the world has begun
play, however, runs `BeginPlay` during `SpawnActor`, before `Possess`; `GetController()` is null,
the context is never added, and the later `PawnClientRestart`-driven
`SetupPlayerInputComponent` binds 13 actions that no mapping context maps. There is no retry and
no warning.

There is no respawn path in the project today (death is terminal, no seamless travel), so this is
latent rather than live.

**Suggested fix:** add the context from `SetupPlayerInputComponent` (where the controller is
available by construction) or override `PawnClientRestart`/`NotifyControllerChanged`; keep
`BeginPlay` for the initial case or drop it once the other path covers both.

**Confidence:** High on the code gap; Medium on impact.

---

### 8. LOW — The "Blueprint assigned real IMC assets" branch is unreachable, and the `BeginPlay` comment describing it is false

**Location:** `GNCharacter.cpp:207-212` (`if (DefaultMappingContext) return;`), `:381-386`
(BeginPlay comment), `GNCharacter.h:791-796`.

`InitializeInputBootstrap` is called only from the `AGNCharacter` constructor (`:173`). The
property cannot be non-null at that point: its native default is null, Blueprint class defaults
are applied after the native constructor, and no C++ subclass exists that sets it first. The
early-return branch is dead. There is also no Blueprint subclass of `AGNCharacter` in `Content/`
(a glob for `BP_*.uasset` under `Content` finds only `Content/GN_Character/BP_Threat.uasset`), so even the
scenario the comment describes has no asset today.

The comment at `:385-386` — "if a Blueprint assigned real IMC assets, step 1 did nothing and this
adds those instead" — describes a path that cannot occur. If a Blueprint IMC were assigned, it
would overwrite `DefaultMappingContext` after the constructor while `SetupPlayerInputComponent`
had already bound the runtime-created `GNIA_*` actions (`:798-817`), which that IMC does not map:
dead bindings rather than a working override.

**Suggested fix:** delete the dead branch and the comment, or make the override path real
(assign all eight action properties too, and bypass the runtime build before the bind).

**Confidence:** High that the branch is unreachable in the current module; Medium on the exact
Blueprint CDO property-order explanation (standard engine behaviour, not exercised here).

---

### 9. LOW — `GetGaitNoiseLoudness` duplicates the footstep formula, and the header's guarantee about it is false

**Location:** `GNCharacter.cpp:1672-1687` (getter), `:2096-2136` (emit path),
`GNCharacter.h:606-608` ("it is the SAME expression EmitFootstepNoise evaluates, so asserting
through it cannot pass while the shipped path computes something else").

The two are hand-copied, not shared:

```cpp
// getter
const float GaitLoudness = bCrouched ? FootstepNoiseLoudness * CrouchedNoiseMultiplier : FootstepNoiseLoudness;
return bSprinting ? GaitLoudness * SprintNoiseLoudnessMultiplier : GaitLoudness;
```

`EmitFootstepNoise` runs the same three lines against `IsCrouched()` and `bSprintActive`. If the
emit path's precedence or multipliers change, the getter keeps the old arithmetic, and every
assertion routed through it (`Tests/GNFearToolsTests.cpp:1501-1511`) stays green while the
shipped path emits a different number — exactly the failure the header claims is impossible. The
implementation comment (`:1674-1678`) admits it is "a read-only mirror rather than a refactor".

**Suggested fix:** one private static helper (`ComputeGaitLoudness(Base, CrouchMult, SprintMult,
bSprinting, bCrouched)`) called by both; the getter forwards to it.

**Confidence:** High.

---

### 10. LOW — `UpdateFloorContainment(float DeltaSeconds)` does not read its parameter

**Location:** `GNCharacter.cpp:1027-1029` (`(void)DeltaSeconds;`), `GNCharacter.h:390-395`
(documents it as unused "because every other Tick step in this class takes one and because a
future damping term should not silently change this call's signature; it is NOT read").

Both callers (`Tick` at `:441` and the test accessor) pass a value that is discarded. This is the
pattern the review was asked to flag: an unused parameter kept alive by a comment. A test passing
`0.0f` and a test passing `1e9f` behave identically, so the parameter also implies a time
dependence that does not exist.

**Suggested fix:** drop the parameter and update the two call sites and the tests; if the
Tick-family signature is wanted, the header should say it is a convention, not a future seam.

**Confidence:** High on the fact; Low severity.

---

### 11. LOW — Stale comments and pointers in the two lane files contradict the code they claim to describe

The project's own fourth truth pass is explicit that wrong pointers are worse than wrong numbers
because they read as evidence (`AGENTS.md`, "FOURTH TRUTH PASS"). Both lane files carry claims
that were true once and are now false. Each row was re-read this session.

| Where | Says | Actual, re-read |
|---|---|---|
| `GNCharacter.h:724-751` | "THERE IS NO KEY FOR THIS ... The seven real bindings ... there is no eighth MapKey ... WHY NO `PeekAction` MEMBER EITHER" | `PeekAction` exists at `h:154-155`; Q is mapped at `cpp:291`; there are nine actions and eighteen `MapKey` entries |
| `GNCharacter.h:10` | PEEK key "none" | Q (`cpp:291`) |
| `GNCharacter.h:791` | "Builds the runtime IMC + 7 UInputActions" | nine actions created (`cpp:223-230`, `:305`) |
| `GNCharacter.h:1076` | `HandlePeekStart` is "the only path in the module that calls `SetPeeking(true)`" | also `GNVerbDriver.cpp:781` |
| `GNCharacter.cpp:765` | "peek has no key" | Q (`cpp:291`) |
| `GNCharacter.cpp:1769-1774` | "With the shipped values (Low 0.05, Critical 0.20)" | shipped `BatteryLowFraction = 0.20`, `BatteryCriticalFraction = 0.05` (`h:879`, `h:884`); the sort swaps them, so the narrative's parenthetical is inverted |
| `GNCharacter.cpp:105-107` | cites `GNCharacter.h:139` for "the HideVolume does not exist" and `GNCharacter.h:508-518` for "binds no E / GNIA_Interact" | `h:135-147` is the peek-history comment; `h:503-525` documents `ClassifyBattery`/`ComputeFlashlightIntensity`. Neither says that |
| `GNCharacter.cpp:1041` | "for the reason `GNCharacter.cpp:776` already gives" (IsFalling vs MovementMode) | `cpp:776` is a comment about not rewriting camera values |
| `GNCharacter.h:854` | "GNCharacter.cpp:284-285" for one stamina unit = one second | `cpp:524-526` |
| `Tests/GNFearToolsTests.cpp:1667` | "eleven keys before peek, twelve after" | eighteen `MapKey` entries (8 move + 3 look + 1 each for F/Ctrl/Q/C/Shift/Space/Esc) |

Cross-file pointers that aim at these two files are equally stale: `GNVerbDriver.cpp:9-10` cites
`GNCharacter.cpp:1646`, `:1651`, `:756`, `:1558` for footstep/landing/dying-torch noise (actual
`:2163`, `:912`, `:2075`); `GNAudioDirector.cpp:1230` cites `GNCharacter.cpp:355` for the dead
guard (actual `:464`); `GrandpaNightGameMode.cpp:2753` cites `GNCharacter.cpp:601` for
`TriggerDeath` (actual `:2181`).

These are not cosmetic: the `h:724-751` block is a present-tense prohibition that would lead a
maintainer to reintroduce the exact defect the Q binding fixed, and the swapped battery values in
`cpp:1769-1774` make the sort's own justification unreadable.

**Suggested fix:** rewrite the stale blocks to current fact (keep the history, mark it as
history), and re-point the `file:line` citations. Do not simply delete the retraction narrative —
the project's policy is to preserve retractions as retractions.

**Confidence:** High (all rows re-read).

---

## Verified correct (coverage, so the list above is not over-read)

- Runtime input table: nine actions created (`GNCharacter.cpp:223-230`, `:305`), thirteen
  `BindAction` calls (`:798-817`), nine legend rows (`:311-366`); the legend/binding
  cross-check test is real and bidirectional (`Tests/GNMenuWidgetTests.cpp:4205+`).
- Move modifiers are correct: `UInputModifierSwizzleAxis` with `YXZ` then `UInputModifierNegate`,
  whose `bX/bY/bZ` default to true (`InputModifiers.h:252-265`), so S/A are negated and W/S
  swizzled onto Y (`GNCharacter.cpp:250-278`). The call-site test drives the real `HandleMove`
  (`Tests/GNFearToolsTests.cpp:1812-1879`).
- `ComputeCameraRelativeMove` drops pitch, clamps diagonals to 1, and uses the control yaw
  (`:1285-1303`).
- Crouch is enabled in the constructor and re-applied in `BeginPlay` (`:111`, `:379`).
- Jump/fall derivation is internally consistent: `JumpZVelocity 480`, `AirControl 0.30`,
  `bCanWalkOffLedges true` (`:155-167`); `FallDeathHeight 150` (`h:1311`) exceeds the ~117 cm
  jump apex, so a flat jump cannot self-kill.
- `TriggerDeath` is idempotent, clears both ability flags before the `bDead` setters can refuse,
  disables input, puts the torch out through the unguarded helper and fires `OnDeath` once
  (`:2181-2240`).
- Battery math: the integrator clamps, floors rates and handles non-finite/zero deltas
  (`:1693-1751`); the band classifier orders Low/Critical by value (`:1779-1796`); the re-arm
  and hard cutoff are one owner each (`:1927-1985`).
- Beam-kill inputs exist and are consumed: `GNThreat.cpp:2146-2176` reads `IsFlashlightOn()`,
  `GetActorForwardVector()` and `GetFlashlightRange()`; `FlashlightRange` is explicitly "the
  effective beam reach for Grandpa's beam-hit test" (`GNCharacter.h:813-815`), so the 2800 cm
  attenuation radius differing from 2400 is documented intent, not a bug.
- Noise sites: the direct footstep report (`:2163`) and the three `MakeNoiseForAI` callers —
  landing (`:912`), dying bulb (`:2075`), chase lure (`:2178`) — are the only `ReportNoiseEvent`
  paths in the character, matching `GNVerbDriver.cpp:7-11`'s "every noise is emitted by
  AGNCharacter" rule.
- Listening forces movement to stop on entry (`:1442-1446`), and `HandleMove` ends listen and
  peek on any movement (`:1246-1262`), so "anchored" is enforced on the next movement input.
- Menu toggle has no local copy of menu state and reports the result rather than the attempt
  (`:838-877`).
- Engine API citations checked this session: `SetIntensity`, cones, `UE_TWO_PI`,
  `FInterpConstantTo`, `ConsumeInputVector`, `ReportNoiseEvent`, `SetActorLocation` all exist as
  used; the project's own engine tree was used, not training memory.

## Out-of-lane observations (not counted)

- `GNUIStatics.cpp:126-147` still hard-codes `GetBatteryNormalized() == 0.0f` and
  `IsBatteryDataAvailable() == false`. The character's battery API therefore has no shipped HUD
  consumer, exactly as `GNCharacter.h:232-237` admits. This is a UI-lane two-line change, not a
  character defect.
- `GNAudioDirector.cpp:1198-1260` shares the mid-air cadence in finding 3 and carries the stale
  pointer noted in finding 11.
- `GNVerbDriver.cpp:781` is the second `SetPeeking(true)` caller that falsifies
  `GNCharacter.h:1076`.

---

Found 11 issue(s). Report: `E:\GNight\_staging\w99_review_RV08.md`.
