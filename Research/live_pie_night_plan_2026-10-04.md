# Live PIE night: proving `listen` / `peek` / flashlight-battery, and the walk/charge anim cycles

**Date:** 2026-10-04 · **Lane:** READ-ONLY ANALYSIS · **Author:** analysis lane
**Scope:** one file written (this one). No build, no tests, no editor, no existing file modified.

**Method, and the rules I held to.** Every citation below is `file:LINE` plus the exact quoted
text, and **both halves were read in this session** — nothing is inherited from a brief, a
predecessor's note or another document. Line hits were counted with `[System.IO.File]::ReadAllLines`
(never `.Matches.Count`, which returns an empty array on a genuinely present string), and file
lengths came from `ReadAllLines(...).Count` rather than `Measure-Object -Line` (which skips blank
lines and under-counts). `rg` is not installed and was not used. Anything I could not check from
disk is marked `UNVERIFIED`.

---

## §0 The blocker, restated — and four of its line numbers are WRONG

The brief's diagnosis is **correct in substance** and **wrong in four of its pointers**. Both halves
matter, because a citation with a stale line number is the exact failure mode AGENTS.md §2.4 warns
about: the number is inherited, it reads as permission not to check, and the next reader inherits it
too. Measured 2026-10-04 against source on disk:

| Claim | Brief's line | **Measured line** | Status |
|---|---|---|---|
| `OnPerceptionUpdated` | `GNThreat.cpp:1266` | **`GNThreat.cpp:1393`** | ❌ **STALE.** `:1266` is a `break;` inside the anim `switch (NewState)` — it is 127 lines *after* the real function. |
| Stalk promotion gate | `GNThreat.cpp:1295` | **`GNThreat.cpp:1422`** | ❌ **STALE.** |
| Charge promotion gate | `GNThreat.cpp:1303` | **`GNThreat.cpp:1420-1421`** | ❌ **STALE.** |
| Flashlight-beam kill | `GNThreat.cpp:1608` | **`GNThreat.cpp:1734`** (cone) / **`:1744-1751`** (lethal → Attack) | ❌ **STALE.** `:1608` is a `break;` in the `case EGNThreatState::Attack:` arm of `UpdateMovement`. |
| `expectedState=Charge` is a logged field | `GrandpaNightGameMode.cpp:1500` | **`GrandpaNightGameMode.cpp:1525`** | ❌ **STALE** (by 25 lines). The *substance* is confirmed: it is a `UE_LOG` format field, not a command. |
| Only 2 `ReportNoiseEvent` sites, both player actions | `GNCharacter.cpp:1620` / `:1625` | **`GNCharacter.cpp:1646`** / **`:1651`** | ❌ **STALE**, and see §1 — the framing is also incomplete. |
| 9 input actions | `:181-188` | **`:181-188`** ✅ | ✅ **CORRECT** — re-verified, 9 `MakeAction` calls. |
| 13 `BindAction` | `:642-661` | **`:642-661`** ✅ | ✅ **CORRECT** — re-verified, 13 calls. |

**The blocker itself, correctly cited:**

`Source\GrandpaNight\GNThreat.cpp:1393` — the real function:

```
void AGNThreat::OnPerceptionUpdated(AActor* Actor, FAIStimulus Stimulus)
```

`GNThreat.cpp:1400-1422` — every promotion is loudness-gated, and the loudness is
`Stimulus.Strength` verbatim:

```cpp
	if (Stimulus.WasSuccessfullySensed())
	{
		// ...
		LastKnownNoiseLocation = Stimulus.StimulusLocation;
		LastNoiseLoudness = Stimulus.Strength;
		LastNoiseTime = GetWorld()->GetTimeSeconds();
		bHasNoiseLocation = true;
		...
		const bool bLoudEnoughToCharge = bChargeOnLoudNoise
			&& LastNoiseLoudness >= ChargeHearingThreshold;
		const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;
```

Thresholds, `GNThreat.h:51` and `GNThreat.h:67`:
- `float StalkHearingThreshold = 0.3f;`
- `float ChargeHearingThreshold = 0.75f;`

Promotions, `GNThreat.cpp:1424-1441` — three, all inside the `WasSuccessfullySensed()` arm:
`SetState(EGNThreatState::Charge)` at `:1430`, `SetState(EGNThreatState::Stalk)` at `:1434` and
`:1440`. There is no fourth path into Stalk or Charge from a noise.

`GNThreat.cpp:1815` — the **second**, time-based Charge commit in `TransitionCheck`, also gated:

```cpp
			&& (!bChargeOnLoudNoise || LastNoiseLoudness >= ChargeHearingThreshold))
```

so `bChargeOnLoudNoise = false` is the only way to open that one, and it is a deliberate tuning
switch, not the gate we are fighting.

**Why an unattended PIE night emits zero noise.** Two independent conditions must both hold for
the only movement-driven emitter, `GNCharacter.cpp:308-317`:

```cpp
	if (!bDead && GetVelocity().Size() > 40.0f)
	{
		const float DistSinceLastStep = FVector::Dist(GetActorLocation(), LastFootstepLocation);
		if (DistSinceLastStep >= FootstepIntervalDistance)
```

An unattended pawn does not move, so `GetVelocity().Size()` is `0.0f`, `> 40.0f` is false, and
`EmitFootstepNoise()` — the only caller of the footstep `ReportNoiseEvent` — is never reached.
`stamina=0.00/6.00` is a *consequence* of never sprinting, not an additional blocker; the
`sprint` gate (`SetChaseGateOpen`, sole writer `GrandpaNightGameMode.cpp:1517`) opens for 46 s of
the night and closes again.

`expectedState` is confirmed observational. `GrandpaNightGameMode.cpp:1524-1525`:

```cpp
	UE_LOG(LogGNLog, Log,
		TEXT("[GNLog] chase start beat=%s trigger=clock-%.2fh elapsed=%.1fs player=(%.0f,%.0f,%.0f) threat=(%.0f,%.0f,%.0f) contact=%.0fcm threatState=%s expectedState=%s pool=%.1fs recovery=%.1fs escape=%.0fcm/%.0fcm lose=%.0fcm/%.1fs gate=1"),
```

`threatState=%s` is `Threat->GetState()` (what he *is*) and `expectedState=%s` is
`Rule->ExpectedThreatState` (what the authored row *hopes* for). The row that supplies the latter is
`GrandpaNightGameMode.cpp:138` — `Yard.ExpectedThreatState = EGNThreatState::Charge;` — read at
dispatch time. **It is a field in a format string. It cannot set a state.**

**The ladder itself is already proven,** as the brief states: `WalkStalksAndSprintCharges` in
`Source\GrandpaNight\Tests\GNThreatPerceptionTests.cpp` drives the real private handler and reads
`after a walk (0.5500): state Stalk` / `after a sprint (1.6500): state Charge`. That test bypasses
`UAISense_Hearing` by design — `GNTestAccessors.h:132` says so: *"this bypasses UAISense_Hearing's
distance and occlusion pipeline and"* — so what is missing is **only** a live night. That is exactly
the gap this document closes.

---

## §1 The two `ReportNoiseEvent` call sites, exactly

A module-wide scan (every `.cpp`/`.h`/`.inl` under `Source\`, pattern `ReportNoiseEvent`) returns
**exactly two executable call sites**. Everything else is a comment. Measured:

| `file:LINE` | Enclosing function (definition site) | Arguments |
|---|---|---|
| `Source\GrandpaNight\Character\GNCharacter.cpp:1646` | `AGNCharacter::EmitFootstepNoise()` — defined `GNCharacter.cpp:1577` | `UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);` |
| `Source\GrandpaNight\Character\GNCharacter.cpp:1651` | `AGNCharacter::MakeNoiseForAI(float Loudness, FVector Location)` — defined `GNCharacter.cpp:1649` | `UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);` |

`GNCharacter.cpp:1646` verbatim, last line of `EmitFootstepNoise()`:

```cpp
	// Real hearing-sense event: registered by Grandpa's AI Perception.
	UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);
```

`GNCharacter.cpp:1649-1652` verbatim, the whole of `MakeNoiseForAI`:

```cpp
void AGNCharacter::MakeNoiseForAI(float Loudness, FVector Location)
{
	UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);
}
```

### ⛔ The brief's framing is incomplete, and the correction is the whole plan

The brief says the two sites "are PLAYER actions" and that therefore an unattended night emits zero
noise. True of the *call sites*. **But `MakeNoiseForAI` is a second-order emitter with two callers,
and neither needs the pawn to move.** A scan for `MakeNoiseForAI(` across the module returns exactly:

- `GNCharacter.cpp:756` — inside `AGNCharacter::Landed()` (defined `:738`):
  `MakeNoiseForAI(LandingNoiseLoudness, GetActorLocation());`
- `GNCharacter.cpp:1558` — inside `AGNCharacter::UpdateFlashlightBattery()` (defined `:1377`):
  `MakeNoiseForAI(DyingFlashlightNoiseLoudness, GetActorLocation());`

`GNCharacter.cpp:754-757`, and note it sits **after** the fall-death early-return, so it runs on
*every* landing:

```cpp
	if (!bDead)
	{
		MakeNoiseForAI(LandingNoiseLoudness, GetActorLocation());
	}
```

### The complete loudness table — all five emitters, all arithmetic shown

`HearingRange = 4000.0f` (`GNThreat.h:98`) and UE's hearing test is
`DistToSoundSquared > HearingRangeSq * Square(ClampedLoudness)` (`GNThreat.h:83`), so
**audible radius = `HearingRange` × loudness**, linear, no ceiling. Thresholds: Stalk `0.30`,
Charge `0.75`.

| # | Emitter | Loudness | vs Stalk 0.30 | vs Charge 0.75 | Audible radius | Needs the pawn to MOVE? | Source |
|---|---|---|---|---|---|---|---|
| 1 | crouch step | `0.55 × 0.45` = **0.2475** | below | below | 990 cm | **YES** | `:1646` |
| 2 | walk step | **0.55** | ✅ **→ Stalk** | below | 2 200 cm | **YES** | `:1646` |
| 3 | sprint step | `0.55 × 3.0` = **1.65** | ✅ | ✅ **→ Charge** | 6 600 cm | **YES** + chase gate | `:1646` |
| 4 | **landing** | **0.9** | ✅ | ✅ **→ CHARGE** | 3 600 cm | **NO — one `Jump()`** | `:1651` via `:756` |
| 5 | **dying torch** | **0.35** | ✅ **→ STALK** | below | 1 400 cm | **NO — hold `F`** | `:1651` via `:1558` |

Multiplier sources: `FootstepNoiseLoudness = 0.55f` (`GNCharacter.h:1079`),
`CrouchedNoiseMultiplier = 0.45f` (`GNCharacter.h:1083`),
`SprintNoiseLoudnessMultiplier = 3.0f` (`GNCharacter.h:745`),
`LandingNoiseLoudness = 0.9f` (`GNCharacter.h:1104`),
`DyingFlashlightNoiseLoudness = 0.35f` (`GNCharacter.h:703`).
Precedence is `GNCharacter.cpp:1579-1619` (emit) mirrored read-only at `:1165-1169`
(`GetGaitNoiseLoudness`).

### **Rows 4 and 5 change the shape of the task.**

**Row 4 — a single jump opens the Charge gate with no movement at all.**
`JumpZVelocity = 480.0f` (`GNCharacter.cpp:113`), so `Jump()` → `MOVE_Falling` → apex
`480²/(2×980)` = **117.6 cm** → landing → `Landed()` → `MakeNoiseForAI(0.9)`. Drop height back to
the origin is ~0 cm, comfortably under `FallDeathHeight = 150.0f` (`GNCharacter.h:1092`), so the
pawn survives. `0.9 ≥ 0.75` ⇒ **`Wander → Stalk → Charge` executes in a live night.**

The source comment at `GNCharacter.cpp:214-216` — *"the set was F / Ctrl / C / Shift with no jump key
at all, which was survivable only because JumpZVelocity was 0"* — is **stale**: `:113` sets 480.
`GameplayTowerTests.cpp:25-26` confirms the asymmetry is deliberate: player 480, threat 0
(`GNThreat.cpp:689`).

**Row 5 — holding the torch into the Low band opens the Stalk gate with no movement at all.**
`BatteryLowFraction = 0.20f` (`GNCharacter.h:660`) of `FlashlightBatteryCapacity = 480.0f`
(`GNCharacter.h:630`) = 96 s of lit time at `FlashlightBatteryDrainRate = 1.0f`
(`GNCharacter.h:638`). `bFlickering` (`GNCharacter.cpp:1508`) then emits 0.35 every
`DyingFlashlightNoiseInterval = 1.5f` (`GNCharacter.h:710`). `0.35 ≥ 0.30` ⇒ **`Wander → Stalk`.**
The code says so itself, `GNCharacter.cpp:1553-1554` verbatim:

```cpp
			// 0.35 is above StalkHearingThreshold 0.30 (GNThreat.h:51) and below
			// ChargeHearingThreshold 0.75 (GNThreat.h:67): a dying torch makes him
			// come, and never makes him charge.
```

> ⛔ The brief's own words — *"the same gate blocks the flashlight-beam kill and battery drain"* —
> are **half wrong, and the wrong half is the expensive one.** Battery drain is **not** gated on
> noise and **not** gated on movement. It is gated only on `bSpending`
> (`GNCharacter.cpp:1391`): `const bool bSpending = bFlashlightOn || bPeeking;`. One `SetFlashlight(true)`
> call drains 1.0 unit/s and emits `[GNLog] flashlight on …` at `:869`. Flashlight-battery is the
> **easiest** of the three outcomes to prove, not the hardest.

### Every player verb → the noise it makes

| Verb | Input | Loudness | Threshold crossed | Needs movement? |
|---|---|---|---|---|
| stand still | — | **none** | — | — |
| walk | `W`/`A`/`S`/`D`/arrows (`:190-196`) | 0.55 | **Stalk** | yes |
| crouch-walk | `C` (`:210`) + move | 0.2475 | none (tracked only) | yes |
| sprint | `LeftShift` (`:213`) + move | 1.65 | **Charge** | yes + chase gate |
| **jump** | `SpaceBar` (`:217`) | **0.9** | **Charge** | **NO** |
| **hold torch into Low** | `F` (`:200`), 96 s | **0.35** | **Stalk** | **NO** |
| **click the torch** | `F` | none | none (`OnPlayerFlashlight` carries no loudness by design, `GNThreat.cpp:1454`) | NO |
| peek | `Q` (`:209`) | none | none | NO |
| listen | `LeftControl` (`:201`) | none | none | NO |
| walk off a ledge | — | 0.9 + death > 150 cm | Charge, then `TriggerDeath` | yes |

---

## §2 The verb map — function, input action, handler line, battery

### The two counts, re-verified this session

`GNCharacter.cpp` is **1 713 lines**. Counting `= MakeAction(TEXT(` with `ReadAllLines`:

```
181: MoveAction       = MakeAction(TEXT("GNIA_Move"),       EInputActionValueType::Axis2D);
182: LookAction       = MakeAction(TEXT("GNIA_Look"),       EInputActionValueType::Axis2D);
183: FlashlightAction = MakeAction(TEXT("GNIA_Flashlight"), EInputActionValueType::Boolean);
184: ListenAction     = MakeAction(TEXT("GNIA_Listen"),     EInputActionValueType::Boolean);
185: PeekAction       = MakeAction(TEXT("GNIA_Peek"),       EInputActionValueType::Boolean);
186: CrouchAction     = MakeAction(TEXT("GNIA_Crouch"),     EInputActionValueType::Boolean);
187: SprintAction     = MakeAction(TEXT("GNIA_Sprint"),     EInputActionValueType::Boolean);
188: JumpAction       = MakeAction(TEXT("GNIA_Jump"),       EInputActionValueType::Boolean);
223: MenuAction       = MakeAction(TEXT("GNIA_Menu"),       EInputActionValueType::Boolean);
MakeAction COUNT = 9
```

✅ **9 input actions**, at `:181-188` plus `:223`. Exactly as AGENTS.md §1 claims.

Counting `EIC->BindAction(`:

```
642 Move      Triggered      HandleMove
643 Look      Triggered      HandleLook
644 Flashlight Started      HandleFlashlight
645 Listen    Started        HandleListenStart
646 Listen    Completed      HandleListenEnd
652 Peek      Started        HandlePeekStart
653 Peek      Completed      HandlePeekEnd
654 Crouch    Started        HandleCrouch
655 Sprint    Started        HandleSprintStart
656 Sprint    Completed      HandleSprintEnd
657 Jump      Started        HandleJumpStart
658 Jump      Completed      HandleJumpEnd
661 Menu      Started        HandleMenuToggle
BindAction COUNT = 13
```

✅ **13 `BindAction`**, spanning `:642-661`. The brief's span is right; the individual lines are
`:642-658` plus `:661`.

### The verb table

All handlers live in `AGNCharacter::SetupPlayerInputComponent` (`GNCharacter.cpp:636`).

| Verb | Input action | Key (`MapKey`) | `Handle*` | Bound at | Handler body | Real work | Log line |
|---|---|---|---|---|---|---|---|
| **listen** | `ListenAction` | `EKeys::LeftControl` `:201` | `HandleListenStart` `:1015` / `HandleListenEnd` `:1020` | **`:645` / `:646`** | `SetListening(true/false)` | `SetListening` `:899`; forces light off `:908-911`; ends a peek `:920-923`; `StopMovementImmediately` `:926-929` | **`:938`** `[GNLog] listen start stamina=%.2f/%.2f drain=%.2f/s poolBuys=%.1fs fov=%.0f` · **`:945`** `[GNLog] listen end stamina=%.2f/%.2f battery=%.2f (listening is free of the torch)` |
| **peek** | `PeekAction` | `EKeys::Q` `:209` | `HandlePeekStart` `:1025` / `HandlePeekEnd` `:1030` | **`:652` / `:653`** | `SetPeeking(true/false)` | `SetPeeking` `:952`; **three refusals** `:968-987`; `PeekElapsed=0` `:994`; `StopMovementImmediately` `:1007` | **`:995`** `[GNLog] peek start battery=%.2f/%.2f drain=%.2f/s max=%.1fs lean=%.0fcm` · **`:1001`** `[GNLog] peek end held=%.2fs battery=%.2f` · refusals **`:970`/`:976`/`:985`** |
| **flashlight** | `FlashlightAction` | `EKeys::F` `:200` | `HandleFlashlight` `:794` | **`:644`** (`Started`) | `SetFlashlight(!bFlashlightOn)` `:796` | `SetFlashlight` `:799`; exhausted refusal `:818-823`; ends a peek `:829-832`; writes `Flashlight->SetIntensity` **`:846`**; notifies GameMode `:862` | **`:869`** `[GNLog] flashlight %s battery=%.2f/%.2f (%.0f%%) band=%s drain=%.2f/s recover=%.2f/s` · refusal **`:820`** `[GNLog] flashlight refused battery=%.2f reason=exhausted rearmAt=%.2f` |
| **crouch** | `CrouchAction` | `EKeys::C` `:210` | `HandleCrouch` `:1035` | **`:654`** (`Started`) | `IsCrouched() ? UnCrouch() : Crouch()` `:1037-1044` | engine crouch; **no `[GNLog]` line of its own** — see ⚠ below | ⚠ **NONE** |
| **sprint** | `SprintAction` | `EKeys::LeftShift` `:213` | `HandleSprintStart` `:1047` / `HandleSprintEnd` `:1052` | **`:655` / `:656`** | `SetSprintHeld(true/false)` | `SetSprintHeld` `:1136`; arbitrated by `UpdateSprint` `:320`; gait applied by `ApplySprintGait` `:480` | **`:518`** `[GNLog] chase sprint engaged stamina=%.2f pool=%.2f speed=%.0f` · **`:530`** `[GNLog] chase sprint ended stamina=%.2f reason=%s` · **`:435`** exhausted · **`:347`** recovered |
| jump | `JumpAction` | `EKeys::SpaceBar` `:217` | `HandleJumpStart` `:665` / `HandleJumpEnd` `:674` | `:657` / `:658` | `Jump()` / `StopJumping()` | `Jump()` `:671`; landing noise `:756` | ⚠ **NONE of its own** — visible only via `threat state` |
| move | `MoveAction` | WASD+arrows `:190-196` | `HandleMove` `:760` | `:642` | `AddMovementInput` `:784-785` | **ends listen `:763-766` and peek `:773-776`** | ⚠ **NONE** |
| look | `LookAction` | `Mouse2D/X/Y` `:197-199` | `HandleLook` `:788` | `:643` | `AddControllerYaw/PitchInput` | — | ⚠ **NONE** |
| menu | `MenuAction` | `EKeys::Escape` `:224` | `HandleMenuToggle` `:682` | `:661` (`Started`) | `Menu->CloseMenu()` / `OpenPauseMenu()` | the whole pause path | **`:708`** `[GNLog] menu closed by player screen=%s` · **`:718`** `[GNLog] menu pause requested screen=%s blocker=%s` |

### Battery drain — the full chain

| What | `file:LINE` | Value / text |
|---|---|---|
| Drain function | `GNCharacter.cpp:1377` | `void AGNCharacter::UpdateFlashlightBattery(float DeltaSeconds)` |
| Called from Tick | `GNCharacter.cpp:294` | `UpdateFlashlightBattery(DeltaSeconds);` (2nd of 3, before `UpdateSprint` `:305` — order is load-bearing, `:296-304`) |
| **The spending predicate** | `GNCharacter.cpp:1391` | `const bool bSpending = bFlashlightOn \|\| bPeeking;` |
| Recovery predicate | `GNCharacter.cpp:1392` | `const bool bRecovering = !bSpending;` |
| The integrator | `GNCharacter.cpp:1394-1396` | `IntegrateBatteryCharge(…, bSpending, bRecovering, DeltaSeconds)` |
| Pure model | `GNCharacter.cpp:1176` | `float AGNCharacter::IntegrateBatteryCharge(...)` |
| NaN/zero-frame guard | `GNCharacter.cpp:1187` | `if (!FMath::IsFinite(DeltaSeconds) \|\| DeltaSeconds <= 0.0f)` |
| **THE SPENDING PREDICATE comment** | `GNCharacter.cpp:1386-1390` | *"a peek spends the battery even though the beam is a separate concern… The converse also holds and is the important half: a lit torch with no peek still spends."* |
| Capacity | `GNCharacter.h:630` | `float FlashlightBatteryCapacity = 480.0f;` |
| Drain rate | `GNCharacter.h:638` | `float FlashlightBatteryDrainRate = 1.0f;` |
| Recovery | `GNCharacter.h:654` | `float FlashlightBatteryRecovery = 240.0f;` (= 2.0 units/s) |
| Low band | `GNCharacter.h:660` | `float BatteryLowFraction = 0.20f;` (= 96 units ⇒ 96 s lit) |
| Critical band | `GNCharacter.h:665` | `float BatteryCriticalFraction = 0.05f;` |
| Re-arm | `GNCharacter.h:671` | `float BatteryRearmFraction = 0.20f;` |
| Exhaustion latch | `GNCharacter.cpp:1420-1435` | `else if (FlashlightBatterySeconds <= 0.0f)` → `bBatteryExhausted = true;` `:1435` |
| Latch consequence | `GNCharacter.cpp:1440-1448` | ends the peek first, then `ForceFlashlightOff()` |
| The one-shot sting | `GNCharacter.cpp:1466` | `[GNLog] battery exhausted darkFor=%.0fs (rearm at %.0f%%) listenIsStillAvailable=1` |
| Band crossing | `GNCharacter.cpp:1488` | `[GNLog] battery band %s -> %s charge=%.2f/%.2f (%.0f%%)` |
| Gauge push | `GNCharacter.cpp:1569-1574` | quantized to 20 steps: `FloorToInt(GetFlashlightBatteryNormalized() * 20.0f)` |
| Pickup | `GNCharacter.cpp:1338` / `:1370` | `AddFlashlightCharge(float Seconds)` / `[GNLog] battery pickup added=%.2f charge=%.2f/%.2f (%.0f%%) wasted=%.2f` |

**Night arithmetic for the plan** (all `UNVERIFIED` in the sense that they are arithmetic over
values I read, not measurements I took):
`480 / (6 × 60)` = 13.3 % of the night if the torch is held lit throughout;
Low band at `96 s`; exhaustion at `480 s` — i.e. **the torch cannot run out inside a 360 s night**
if lit continuously. To see the exhaustion line you need a `FlashlightBatteryDrainRate` above
`480/360 = 1.333`, or the pickup/exhaustion path exercised by a test. **The band line at `:1488`
and the toggle line at `:869` are both reachable inside one night; the exhaustion line at `:1466`
is not.** Plan §5 therefore asserts bands, not exhaustion.

### ⚠ Two verbs have no `[GNLog]` line of their own

**crouch** and **jump** log nothing. Crouch is observable only indirectly — through
`[GNLog] chase noise gait=crouch` (`:1639`), which requires a crouch *step*, which requires
movement. Jump is observable only through the `threat state` it causes.

**This matters for the plan and it is not fixable from the harness:** if the driver calls
`Pawn->Crouch()` and then fails to move the pawn, the log is *silent* and the night looks like a
crouch that never happened. §6 therefore gives crouch a **positive** assertion (a `gait=crouch` noise
line) rather than accepting absence-of-error, and I add the one-line
`[GNLog]` for crouch to the §7 diff as optional-but-recommended.

---

## §3 The existing PIE harness

### `_staging\run_level_pie.ps1` — 101 lines, 4 792 B, modified 01.10.2026 16:48

**How it launches PIE:**

1. `:26-27` — per-run log stamp, then dot-sources `E:\GNight\_staging\mcp.ps1`.
2. `:29-35` — paths. `:30` the editor:
   `C:\Users\Ignat\UE5.8\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe`. `:32` the receipt:
   `$log = "E:\GNight\_staging\pie_${MapName}_$stamp.log"`.
3. `:37-38` — **kill then wait 7 s** (the §2.3 Live Coding mutex discipline).
4. `:39-43` — disarm `PackageRestoreData.json` (`"RestoreEnabled": true` → `false`), read/written as
   **UTF-16 with a BOM stripped** — this is the documented editor-bridge fix.
5. `:46-49` — `Start-Process` with `-log`, `-abslog=$log`, **`-ExecCmds=gn.night.autoplay`**,
   `-ModelContextProtocolStartServer`, `-ModelContextProtocolPort=8000`, `-ResX=1280 -ResY=720 -windowed`.
6. `:51-56` — readiness poll: 45 × 10 s, requires **both** `Connect-Mcp` **and**
   `Select-String -Path $log -Pattern 'autoplay armed' -Quiet`. On failure:
   `'  EDITOR DID NOT COME UP'; exit 1`.
7. `:58` — `load_level` over MCP (`editor_toolset.toolsets.scene.SceneTools`).
8. `:60-62` — `get_current_level`, then:
   `if ($cur -notmatch [regex]::Escape($MapName)) { Write-Output '  WRONG MAP - refusing to run PIE'; exit 1 }`
9. `:65-67` — `StartPIE` on `EditorToolset.EditorAppToolset`:
   `@{ options = @{ playMode = 'PlayMode_InViewPort'; warmupSeconds = 3.0; bSimulate = $false } }`
10. `:71-78` — poll every 30 s for `night survived state=|night ended state=|OnNightSurvived|OnNightFailed`.
11. `:80` — `StopPIE`. `:83` — `Read-LiveLog $log`.
12. `:84-100` — the `Show` helper and nine evidence buckets: `MAP_CONFIRM`, `PAWN`, `CUTSCENE`,
    `VOICE`, `THREAT_NAV`, `CHASE`, `OUTCOME`, `ANIM`, `WARNINGS`.

**What it logs.** It logs **its own progress to stdout** (`=== $MapName ===`, `  get_current_level :`,
`  PIE started`, `  t=${el}s  lines=$($l.Count)  finished=$($done.Count)`, `  elapsed: …`) and the
engine's receipt goes to the `-abslog` file. **It writes no structured verdict file.** The nine
`Show` buckets are human-readable stdout; a missing bucket prints the literal `NONE`.

**Why the map must be loaded over MCP** — `:4-13`, and this is a measured trap worth keeping:

> *"both GameDefaultMap and EditorStartupMap in Config\DefaultEngine.ini are
> /Game/GrandpaNight/Maps/L_ParkNight, and EditorStartupMap wins for the editor world. Passing the map
> on the command line is silently ignored - the editor boots the park and no error is logged."*

### ⛔ The gap: there is NO PIE-world existence assertion after `StartPIE`

`get_current_level` at `:60` runs on the **editor** world, *before* `StartPIE` at `:65`. After
`StartPIE` the harness asserts **nothing**. The only thing resembling a PIE-world check is `:92`:

```powershell
Show 'MAP_CONFIRM' 'UEDPIE_0_|to /Game/GrandpaNight/Maps/'
```

…and `Show` is **display-only**. `run_level_pie.ps1:86`:

```powershell
    if ($h.Count -eq 0) { Write-Output "  $label : NONE"; return }
```

It prints `MAP_CONFIRM : NONE` and **carries on**. Worse, it runs at `:92`, *after* the
`StopPIE` at `:80` — so it is a post-mortem, not a gate. If `StartPIE` silently failed, the loop at
`:71-78` would spin the full `NightSeconds` (default **380**) printing `finished=0`, then report
`OUTCOME : NONE` and exit **0**. A failed run and a clean run differ only in stdout text, and nothing
in the exit code.

**No existing receipt is invalidated.** I counted line-hits for `UEDPIE_0_(L_\w+)` across every
`.log` in `_staging` with `ReadAllLines`:

```
FILES WITH UEDPIE_0 = 55
FILES WITHOUT       = 439
```

**55 receipts** independently contain a `UEDPIE_0_<Map>` line, across all four levels:

| Map | receipts with `UEDPIE_0` |
|---|---|
| `L_ParkNight` | 45 |
| `L_FactoryNight` | 1 (`pie_L_FactoryNight.log`) |
| `L_HomeDawn` | 2 (`pie_L_HomeDawn.log`, `homecol_pie1.log`) |
| `L_TowerNight` | 2 (`pie_L_TowerNight.log`, `pie_L_TowerNight_164811.log`) |

The brief's "21/21" is **understated but not wrong** — the true figure is higher, so the conclusion
holds: every receipt on disk was a real PIE night in the right map. **The gap is prospective only.**
(It is exactly the AGENTS.md §3 trap-7 disease — *assert the map three independent ways* — applied to
the PIE world instead of the editor world, and the editor world is the one that was already checked.)

### The exact assertion to add

Insert **after** `:67` (`StartPIE`), before `$start = Get-Date` at `:64`… in practice after the
`StartPIE` block and before the poll loop. It must (a) poll, because PIE world creation is not
instantaneous, (b) assert the map name, (c) **exit non-zero on failure**, and (d) read the live log
with the shared `Read-LiveLog` so a partially-written file cannot throw:

```powershell
# --- ⛔ THE MISSING GATE: prove the PIE world exists, in the RIGHT map, before the
# night starts. get_current_level at :60 only proves the EDITOR world. Show at :92 is
# display-only (run_level_pie.ps1:86 prints NONE and continues) and runs after StopPIE.
# Measured 2026-10-04: 55 receipts carry UEDPIE_0_<Map>, so no receipt is invalid - but
# a StartPIE that fails silently would otherwise spin NightSeconds and exit 0.
$pieUp = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 10
    $probe = @()
    try { $probe = Read-LiveLog $log } catch { $probe = @() }   # bounded: the file is held open
    if (@($probe | Where-Object { $_ -match "UEDPIE_0_$([regex]::Escape($MapName))" }).Count -gt 0) {
        $pieUp = $true
        Write-Output "  PIE WORLD CONFIRMED: UEDPIE_0_$MapName"
        break
    }
    if (@($probe | Where-Object { $_ -match 'night survived state=|night ended state=' }).Count -gt 0) {
        break   # a night resolved already - cannot be this run
    }
}
if (-not $pieUp) {
    Write-Output "  NO PIE WORLD for $MapName after 300 s - refusing to claim a night"
    try { Mcp-Call -Toolset $APP -Tool 'StopPIE' -Arguments @{} -Timeout 120 | Out-Null } catch {}
    exit 2
}
```

`exit 2` is deliberately distinct from the `:56` `exit 1` (editor never came up) and from `:62`'s
`exit 1` (wrong map), so a triage reader can tell the three apart from the code alone.

**Two supporting additions**, same reasoning:

```powershell
# The receipt's own name must reach the log, or the next reader cannot tell which run
# this was. 55 receipts exist; none of them says which script wrote it.
Show 'AUTOPLAY'   'autoplay armed|autoplay OK|autoplay REFUSED|GAVE UP'
Show 'VERBS'      '\[GNLog\] (listen|peek|flashlight|battery|chase noise)'
```

The second is the bucket this whole document exists to populate — `run_level_pie.ps1:84-100` has
**no bucket for any player verb**. That omission is why outcome #5 could not be closed from a
receipt: the harness was never looking for the lines.

### `_staging\soak_pie.ps1` — 324 lines, 18 415 B, 02.10.2026 — same gap, and two hard constraints

The elaborate sibling has the **identical** missing assertion: `:203-205` does `get_current_level`
(editor world), `:218` calls `StartPIE`, and the only `UEDPIE` reference is a **comment** at `:132`.

**Two measured constraints that shape any plan:**

`:126-136` — **`gn.night.autoplay` is ONE-SHOT BY DESIGN**:

> *"`gn.night.autoplay` is ONE-SHOT BY DESIGN. `GNNightAutoplayTick` returns false on success
> (`GNMenuSystem.cpp:1944`), which removes the ticker… Measured 2026-10-02 with 5 nights in one
> editor: PIE world created 5 times … but the whole log holds ONE "autoplay armed" line and ONE
> "autoplay OK" line. Nights 2-5 therefore booted with menu_open=1 paused=1, the world never
> ticked… Result: 1 night of real load out of 5 requested."*

`:138-142` — **it cannot be re-issued over MCP**:

> *"The MCP Toolsets plugin has NO console-exec capability (grepped
> `Engine\Plugins\Experimental\Toolsets` for `def *console` / `execute_console` /
> `console_command` / `execute_python`: zero hits), so autoplay cannot be re-issued over the
> bridge."*

`:152` — **one log per night, or each boot truncates the previous receipt**, because relaunching
with the same `-abslog` overwrites it.

> ⛔ **Consequence for §5: exactly ONE PIE session per editor launch.** The plan is a single night.

### `Read-LiveLog` — the file-locking discipline

`_staging\mcp.ps1:61-66`:

```powershell
function Read-LiveLog {
    param([Parameter(Mandatory)][string]$Path)
    $fs = [System.IO.File]::Open($Path,'Open','Read','ReadWrite')
    try { $sr = New-Object System.IO.StreamReader($fs); return ($sr.ReadToEnd() -split "`r?`n") }
    finally { $fs.Dispose() }
}
```

`ReadWrite` share mode — this is how the harness reads a file the engine still holds. **Any new
assertion MUST use this function**, not `Get-Content`, or it throws *"being used by another
process"*, and a swallowed throw makes every count zero from a null array (AGENTS.md §3 trap 5b).

---

## §4 `gn.night.autoplay` — what it does, and whether it can drive the pawn

⛔ **`Source\GrandpaNight\GNMenuSystem.cpp` is DIRTY and owned by another lane. I read it and wrote
nothing.** Verified: `git status --porcelain` → ` M Source/GrandpaNight/GNMenuSystem.cpp`, and
`git diff --stat` → `1 file changed, 171 insertions(+)`. The brief's "171 uncommitted lines" is
**exact**. File is 1 972 lines.

### What it does, exactly

| Element | `file:LINE` | Text / behaviour |
|---|---|---|
| World finder | `GNMenuSystem.cpp:1861-1875` | scans `GEngine->GetWorldContexts()`, **prefers `EWorldType::PIE`** (`:1863`), falls back to `Game`/`GamePreview` (`:1870`) |
| Menu resolver | `GNMenuSystem.cpp:1879-1887` | `World->GetGameInstance()->GetSubsystem<UGNMenuSystem>()` |
| Ticker handle | `GNMenuSystem.cpp:1889` | `FTSTicker::FDelegateHandle GNAutoplayHandle;` |
| Attempt counter | `GNMenuSystem.cpp:1890` | `int32 GNAutoplayAttempts = 0;` |
| The tick | `GNMenuSystem.cpp:1892-1945` | `bool GNNightAutoplayTick(float)` |
| Wait-and-retry | `:1897-1904` | `if (World == nullptr) { … return true; }` — **keeps waiting**, logs every 600 attempts |
| **The dismissal** | `:1918-1921` | `if (bMenuBefore) { Menu->CloseMenu(); }` — the *only* state change it makes |
| The receipt | `:1926-1930` | `[GNLog] autoplay world=%s map=%s menu_open=%d paused=%d -> menu_open=%d paused=%d attempt=%d` |
| Give-up path | `:1932-1940` | `[GNLog] autoplay GAVE UP after %d attempts: the world is still paused…` → `return false` |
| Success path | `:1942-1944` | `[GNLog] autoplay OK: front end dismissed, world unpaused. The lines below are the engine playing the night.` → **`return false`** |
| The command | `:1948-1972` | `static FAutoConsoleCommand GNNightAutoplayCmd(TEXT("gn.night.autoplay"), …)` |
| Arm | `:1964-1965` | `GNAutoplayHandle = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&GNNightAutoplayTick), 0.0f);` |
| Idempotence | `:1958` / `:1969-1971` | `if (!GNAutoplayHandle.IsValid())` … else `[GNLog] autoplay already armed, ignoring the repeat` |

**Why the core ticker** — `:1960-1963`, and it is the load-bearing design decision:

```cpp
			// The CORE ticker, not the world's: a paused world does not tick its
			// own tickers, so a world ticker could never perform the dismissal
			// that unpauses it. That ordering is the whole reason this command
			// needs a ticker at all.
```

**What it does NOT do:** it sets no game state, forges no outcome, and never touches the pawn. Its
own help text (`:1952-1954`) says so: *"It sets no game state and forges no outcome; it exists only
because a paused world cannot tick, so an unattended run cannot otherwise reach dawn."*

### Can it be extended to DRIVE the pawn? **Yes — and it is the cleanest route, but not in that file.**

**The blocking constraint is `:1944`: `return false` unsubscribes the ticker.** The command is a
one-shot by construction, and `soak_pie.ps1:126-136` measured the consequence across 5 nights.
Any driver must therefore **keep ticking** (`return true`) for the whole night and only return
`false` at the end — the opposite of the current shape.

**Everything it would need is already public.** `AGNCharacter.h`, access specifiers verified by scan:

| Member | `file:LINE` | Access |
|---|---|---|
| `void SetFlashlight(bool bOn)` | `GNCharacter.h:499` | **public** |
| `void SetListening(bool bActive)` | `GNCharacter.h:503` | **public** |
| `void SetPeeking(bool bActive)` | `GNCharacter.h:534` | **public** |
| `void SetChaseGateOpen(bool bOpen)` | `GNCharacter.h:471` | **public** |
| `void SetSprintHeld(bool bHeld)` | `GNCharacter.h:495` | **public** |
| `void RefillSprintStamina()` | `GNCharacter.h:489` | **public** |
| `void AddFlashlightCharge(float Seconds)` | `GNCharacter.h:262` | **public** |
| `bool IsListening() const` / `bool IsPeeking() const` | `GNCharacter.h:163` / `:166` | **public** |
| `float GetFlashlightBatteryNormalized() const` | `GNCharacter.h:193` | **public** |

`Crouch()` / `UnCrouch()` / `Jump()` / `AddMovementInput` are engine-public on `ACharacter`/`APawn`.

### ⛔ Recommended route: a NEW file, not a patch to `GNMenuSystem.cpp`

The brief says *"if extending it is the cleanest route, say so and give the patch as a DIFF"*. My
answer is **no — not in that file**, and for a reason stricter than taste: **AGENTS.md §2.1 rule 4
forbids two agents writing the same file, and `GNMenuSystem.cpp` is currently dirty.** A patch to
it would either collide with the owning lane or require me to write a file I have been told is not
mine. **A new `Source\GrandpaNight\GNNightAutoDrive.cpp` has zero overlap with anything.**

What the new file must re-implement (small, and every piece is quoted above):
`GNFindPlayableWorld` (`:1861-1875`), `GNResolvePlayableMenu` (`:1879-1887`), and one
`FAutoConsoleCommand` on the **core** ticker (`:1964`).

The diff below is therefore **illustrative, for the owning lane or a fresh lane — NOT applied.**

```diff
--- a/Source/GrandpaNight/GNNightAutoDrive.cpp        (NEW FILE - no existing file is touched)
+++ b/Source/GrandpaNight/GNNightAutoDrive.cpp
@@
+#include "CoreMinimal.h"
+#include "GNNightAutoDrive.h"
+#include "GNAudioDirector.h"          // LogGNLog, GNAudioDirector.h:146
+#include "GNCharacter.h"
+#include "GNThreat.h"
+#include "Containers/Ticker.h"
+#include "Engine/Engine.h"
+#include "Engine/World.h"
+#include "GameFramework/PlayerController.h"
+#include "HAL/IConsoleManager.h"
+
+namespace GNNightAutoDrive
+{
+    // IDENTICAL to GNMenuSystem.cpp:1861-1875. PIE first, then Game/GamePreview.
+    static UWorld* FindPlayableWorld()
+    {
+        for (const FWorldContext& C : GEngine->GetWorldContexts())
+            if (C.WorldType == EWorldType::PIE && C.World() != nullptr) return C.World();
+        for (const FWorldContext& C : GEngine->GetWorldContexts())
+            if ((C.WorldType == EWorldType::Game || C.WorldType == EWorldType::GamePreview)
+                && C.World() != nullptr) return C.World();
+        return nullptr;
+    }
+
+    static AGNCharacter* FindPawn(UWorld* W)
+    {
+        if (!W) return nullptr;
+        APlayerController* PC = W->GetFirstPlayerController();
+        return PC ? Cast<AGNCharacter>(PC->GetPawn()) : nullptr;
+    }
+
+    // THE ONE-LINE LOUDNESS-GATE OPENER. LandingNoiseLoudness 0.9 (GNCharacter.h:1104)
+    // >= ChargeHearingThreshold 0.75 (GNThreat.h:67), so a single jump promotes
+    // Wander -> Charge with NO movement input at all. See the plan doc, table row 4.
+    static void OpenTheLoudnessGate(AGNCharacter* P)
+    {
+        P->Jump();
+        UE_LOG(LogGNLog, Log, TEXT("[GNLog] autodrive JUMP gate-open (landing 0.9 >= charge 0.75)"));
+    }
+
+    static FTSTicker::FDelegateHandle Handle;
+    static bool Tick(float)
+    {
+        UWorld* W = FindPlayableWorld();
+        if (!W) return true;                       // keep waiting, like :1897-1904
+        AGNCharacter* P = FindPawn(W);
+        if (!P)
+        {
+            UE_LOG(LogGNLog, Warning, TEXT("[GNLog] autodrive REFUSED reason=no-AGNCharacter-pawn"));
+            return false;                           // retrying cannot fix a missing pawn
+        }
+        const float T = W->GetTimeSeconds();
+
+        // ---- the script. One beat per timestamp. ----
+        static bool bJumped = false, bLit = false, bListened = false,
+                    bCrouched = false, bPeeked = false, bDone = false;
+        if (!bJumped  && T >=  8.0f) { bJumped  = true; OpenTheLoudnessGate(P); }
+        if (!bLit     && T >= 10.0f) { bLit     = true; P->SetFlashlight(true);  }
+        if (!bCrouched&& T >= 12.0f) { bCrouched= true; P->Crouch();
+                                        P->AddMovementInput(FVector::ForwardVector, 1.0f); }
+        if (!bPeeked  && T >= 20.0f) { bPeeked  = true; P->SetPeeking(true);  }
+        if (!bDone    && T >= 23.0f) { bDone    = true; P->SetPeeking(false);
+                                        P->UnCrouch(); P->SetListening(true);  }
+        if (bDone && T >= 27.0f) { P->SetListening(false); P->SetFlashlight(false); }
+        if (bDone && T >= 30.0f) return false;      // hand the night back to the engine
+
+        return true;                                  // ⛔ THE ONE CHANGE THAT MATTERS:
+    }                                                 //    :1944 returns false. This must not.
+}
+
+static FAutoConsoleCommand GNNightAutoDriveCmd(
+    TEXT("gn.night.autodrive"),
+    TEXT("Dismiss the front end, then drive the pawn through listen / peek / flashlight-battery\n")
+    TEXT("on a fixed timestamp script for the length of one night. Every beat calls a PUBLIC\n")
+    TEXT("AGNCharacter verb, so nothing is forged: the log lines this produces are the same\n")
+    TEXT("lines a human keypress produces. ONE PIE SESSION PER EDITOR LAUNCH - this command\n")
+    TEXT("is one-shot by design (it returns false when the script ends)."),
+    FConsoleCommandDelegate::CreateLambda([]()
+    {
+        if (!GNNightAutoDrive::Handle.IsValid())
+        {
+            GNNightAutoDrive::Handle = FTSTicker::GetCoreTicker().AddTicker(
+                FTickerDelegate::CreateStatic(&GNNightAutoDrive::Tick), 0.0f);
+            UE_LOG(LogGNLog, Log, TEXT("[GNLog] autodrive armed on the core ticker"));
+        }
+        else
+        {
+            UE_LOG(LogGNLog, Log, TEXT("[GNLog] autodrive already armed, ignoring the repeat"));
+        }
+    }));
```

Two notes on the diff, both load-bearing:

1. **`AddMovementInput(FVector::ForwardVector, 1.0f)` on a one-shot is not enough for footsteps.**
   `Tick` runs every frame while the ticker lives, so the input must be re-applied **each tick** or
   the pawn accelerates once and coasts. The illustrative script above is therefore a *shape*, not a
   runnable body — the real one must hold movement for a window (see §5's script, which does).
2. **Autoplay still runs.** `-ExecCmds` takes `;`-separated commands, so
   `-ExecCmds="gn.night.autoplay; gn.night.autodrive"` dismisses the menu and then drives. Both
   register on the same core ticker; `autodrive` additionally refuses until it finds a pawn.

---

## §5 The proof plan

### Design constraints, all measured

| Constraint | Consequence |
|---|---|
| `gn.night.autoplay` is one-shot (`GNMenuSystem.cpp:1944`) | **one PIE session per editor launch** (`soak_pie.ps1:126-136`) |
| No console-exec over MCP (`soak_pie.ps1:138-142`) | every command must be on the `-ExecCmds` command line at launch |
| `-ExecCmds` unquoted gets truncated by PowerShell (AGENTS.md §3 trap 5b) | `"..."` must be passed **as one array element** — `run_level_pie.ps1:46-49` already does this correctly |
| One `-abslog` per boot (`soak_pie.ps1:152`) | a **fresh** log name per run |
| Menu dismissal happens on the **core** ticker (`GNMenuSystem.cpp:1960-1963`) | a paused world cannot be dismissed by a world ticker |
| `RealSecondsPerGameHour = 60.0f` | hour 1.0 → t≈60 s, hour 3.0 → t≈180 s, night = 360 s |
| CHASE_1 `DurationSeconds = 20.0f` @ hour 1.0 (`GrandpaNightGameMode.cpp:136-137`) | chase window ≈ t 60–80 s |
| CHASE_2 `DurationSeconds = 26.0f` @ hour 3.0 (`:147-148`) | chase window ≈ t 180–206 s |
| Sprint reachable 46 s / 360 s = **12.8 %** | sprint must be attempted **inside** a chase window |
| Footstep needs `velocity > 40` **and** ≥ 120 cm (`GNCharacter.cpp:308-311`, `GNCharacter.h:1076`) | movement must be *held*, not pulsed |

### The script — timestamps chosen against the numbers above

| t (s) | Beat | Call | Why here |
|---|---|---|---|
| — | dismiss front end | `gn.night.autoplay` | core ticker, before anything ticks |
| 8 | **jump** | `P->Jump()` | **0.9 ≥ 0.75 ⇒ Charge, no movement needed.** Opens the gate at the earliest safe moment. Apex 117.6 cm ≪ 150 cm fall-death, so the pawn survives. |
| 10 | **light the torch** | `P->SetFlashlight(true)` | battery starts draining at 1.0/s → `[GNLog] flashlight on …` at `:869` |
| 12 | **crouch-walk** | `P->Crouch()` + hold forward | 0.2475 — **no promotion**, which is the *correct* result and proves the threshold is real, not decorative |
| 12–20 | hold forward | `AddMovementInput` **every tick** | crosses 120 cm repeatedly → `[GNLog] chase noise gait=crouch loudness=0.2475` |
| 21 | **release crouch, walk** | `P->UnCrouch()` + hold forward | 0.55 ≥ 0.30 ⇒ **Stalk** |
| 24 | **peek** | `P->SetPeeking(true)` | requires the light (`:968`) — satisfied because t=10 lit it. `[GNLog] peek start …` at `:995` |
| 27 | end peek | `P->SetPeeking(false)` | `[GNLog] peek end held=…s` at `:1001` |
| 30 | **listen** | `P->SetListening(true)` | drains **stamina**, not battery (`:945`) — the two-verb asymmetry |
| 34 | end listen | `P->SetListening(false)` | `[GNLog] listen end …` at `:945` |
| 60–80 | **CHASE_1** (auto, hour 1.0) | GameMode calls `SetChaseGateOpen(true)` `:1517` | the **only** sprint window that matters |
| 62–78 | **sprint** | `P->SetSprintHeld(true)` + hold forward | 1.65 ≥ 0.75 ⇒ **Charge**. Must be inside the beat or `UpdateSprint` refuses. |
| 80 | stop sprint | `P->SetSprintHeld(false)` | |
| ~106 | **battery reaches Low band** | (nothing — 96 s of lit time from t=10) | `[GNLog] flashlight … band=Low` at `:869`, `[GNLog] battery band Full -> Low` at `:1488`, and 0.35 noise ⇒ **Stalk** |
| 360 | night ends | — | `[GNLog] … state=Win` at `GrandpaNightGameMode.cpp:2191` |

**Two beats the plan deliberately does NOT attempt:**

- **Battery exhaustion** (`:1466`). `480 / 360 s = 1.333` — at the shipped drain of `1.0` the torch
  cannot empty inside one night. Reaching it needs a `FlashlightBatteryDrainRate` change, which is a
  tuning decision, not a harness decision. **Assert the band line, not the exhaustion line.**
- **The flashlight lethal-beam kill** (`:1744-1751`). It needs the player within 900 cm **and** inside
  a 0.925 dot cone **and** facing him. That is an aiming problem, and the project has already decided
  the aiming problem is not solvable with the current beam
  (`GameplayParkTests.cpp:823`: *"converts the beam into a hitscan and deletes the aiming problem"*).
  It is proven in `GameplayFactoryTests.cpp:509`. **Do not attempt it in a night harness.**

### The exact log strings to grep, and where each lands

All land in **the `-abslog` file the run was given** — `E:\GNight\_staging\pie_<Map>_<HHmmss>.log`
(`run_level_pie.ps1:32`), or `soakpie_<tag>_<HHmmss>.log` under the soak naming. **Not** the rotating
`Saved\Logs\NightWithGrandpa.log` — cite the `-abslog` receipt, never the live log by line number
(AGENTS.md §2.4).

Category is `LogGNLog` (`GNAudioDirector.h:146`), verbosity `Log, All`.

| Outcome | Exact string to grep | Emitted at |
|---|---|---|
| menu dismissed | `[GNLog] autoplay armed on the core ticker` | `GNMenuSystem.cpp:1966` |
| menu dismissed | `[GNLog] autoplay OK: front end dismissed, world unpaused.` | `GNMenuSystem.cpp:1942` |
| **listen** | `[GNLog] listen start stamina=` | **`GNCharacter.cpp:938`** |
| **listen** | `[GNLog] listen end stamina=` | **`GNCharacter.cpp:945`** |
| **peek** | `[GNLog] peek start battery=` | **`GNCharacter.cpp:995`** |
| **peek** | `[GNLog] peek end held=` | **`GNCharacter.cpp:1001`** |
| peek refused (must NOT appear) | `[GNLog] peek refused reason=light-off` | `GNCharacter.cpp:970` |
| **flashlight** | `[GNLog] flashlight on battery=` | **`GNCharacter.cpp:869`** |
| **flashlight** | `[GNLog] flashlight off battery=` | **`GNCharacter.cpp:869`** |
| **battery band** | `[GNLog] battery band Full -> Low` | **`GNCharacter.cpp:1488`** |
| **battery** | `[GNLog] battery band High -> Critical` | `GNCharacter.cpp:1488` |
| battery exhausted (out of night) | `[GNLog] battery exhausted darkFor=` | `GNCharacter.cpp:1466` |
| **noise — crouch** | `[GNLog] chase noise gait=crouch loudness=0.2475` | **`GNCharacter.cpp:1639`** |
| **noise — walk** | `[GNLog] chase noise gait=walk loudness=0.5500` | **`GNCharacter.cpp:1639`** |
| **noise — sprint** | `[GNLog] chase noise gait=sprint loudness=1.6500 sprintMult=3.00` | **`GNCharacter.cpp:1639`** |
| **threat state** | `[GNLog] threat state -> Stalk` | **`GNThreat.cpp:1141`** |
| **threat state** | `[GNLog] threat state -> Charge` | **`GNThreat.cpp:1141`** |
| **anim cycle** | `[GNLog] threat anim play '` + `mode=1` + `live='` | **`GNThreat.cpp:1333`** |
| anim resolve | `[GNLog] threat anim resolve state=` | `GNThreat.cpp:1273` |
| anim failure (must NOT appear) | `[GNLog] threat anim resolve=None` | `GNThreat.cpp:1300` |
| **sprint** | `[GNLog] chase sprint engaged stamina=` | **`GNCharacter.cpp:518`** |
| **sprint** | `[GNLog] chase sprint ended stamina=` | **`GNCharacter.cpp:530`** |
| **chase** | `[GNLog] chase start beat=CHASE_1_YardSprint` | `GrandpaNightGameMode.cpp:1525` |
| **chase** | `[GNLog] chase end` | `GrandpaNightGameMode.cpp:1574` |
| night clock | `[GNLog] night clock hour=` | `GrandpaNightGameMode.cpp:2075` |
| **outcome** | `[GNLog] night survived state=` | **`GrandpaNightGameMode.cpp:2191`** |

> ⛔ **`gait=` and `loudness=` are exact-value assertions.** `GNCharacter.cpp:1639` prints
> `loudness=%.4f`, so the string is `loudness=0.2475` / `loudness=0.5500` / `loudness=1.6500` — **not**
> `0.55` or `1.65`. Match on the 4-decimal form or the grep silently returns zero on real evidence.
> This is AGENTS.md §3 trap 6 in a new costume.

Count them with `ReadAllLines`, never `.Matches.Count`:

```powershell
$L = [System.IO.File]::ReadAllLines($receipt)
foreach ($g in 'gait=crouch loudness=0.2475','gait=walk loudness=0.5500',
                'gait=sprint loudness=1.6500','threat state -> Stalk','threat state -> Charge',
                'listen start stamina=','listen end stamina=','peek start battery=',
                'peek end held=','flashlight on battery=','battery band Full -> Low') {
    $n = @($L | Where-Object { $_ -like "*$g*" }).Count
    "{0,-34} {1}" -f $g, $n
}
```

---

## §6 Acceptance criteria — and what a FAIL looks like

Each row: the exact line that must appear, the assertion, and **the signature that distinguishes a
real product defect from a harness bug.** The distinction matters more than the assertion: three of
these four failure modes have already produced false conclusions in this project.

### A. `listen`

| | |
|---|---|
| **Must appear** | `[GNLog] listen start stamina=` **and** `[GNLog] listen end stamina=` |
| **Assertion** | both present, `count(start) >= 1 ∧ count(end) >= 1`, **and** `count(start) == count(end)` |
| **Also assert** | the `start` line's `fov=74` (ListenFOV `GNCharacter.h:794`), and that **no** `[GNLog] flashlight on` appears between them — `SetListening` forces the light off (`:908-911`) |
| **FAIL = harness bug if** | zero lines **and** `[GNLog] menu_open=1` or `paused=1` in the `autoplay` receipt — the world never ticked. **The `autoplay GAVE UP` string at `GNMenuSystem.cpp:1937` is the tell.** |
| **FAIL = harness bug if** | zero lines and no `UEDPIE_0_<Map>` — the §3 gate I am adding would have caught this |
| **FAIL = real defect if** | `autoplay OK` **and** `UEDPIE_0_<Map>` present **and** the driver logged `[GNLog] autodrive …` at the t=30 beat **and still zero listen lines**. Then `SetListening` was not reached. |

### B. `peek`

| | |
|---|---|
| **Must appear** | `[GNLog] peek start battery=` **and** `[GNLog] peek end held=` |
| **Assertion** | `count(start) >= 1 ∧ count(end) >= 1 ∧ count(start) == count(end)`, **and** the `start` line shows `lean=40cm` (PeekLeanDistance `GNCharacter.h:830`), `max=2.5s` (PeekMaxDuration `:813`), and a **non-zero** `held=` on the `end` line |
| **Must NOT appear** | `[GNLog] peek refused reason=light-off` (`GNCharacter.cpp:970`) |
| **FAIL = harness bug, and this is the single most likely one** | `peek refused reason=light-off` — because the driver's script ran peek **before** `SetFlashlight(true)`, or `SetListening(true)` at t=30 killed the light (`:908-911`). **Ordering bug in the script, not a product defect.** Check the timestamps of `flashlight on` and `peek start` in the receipt before touching C++. |
| **FAIL = real defect if** | `[GNLog] flashlight on battery=` precedes `peek start` by > 0 s, **no** `refused` line, and still no `peek start` — then `SetPeeking` returned early on `bDead` or `bPeeking == bActive` (`:954-956`) |
| **Second refusal to expect** | `peek refused reason=battery-exhausted` (`:976`) — impossible in one night (§5), so its presence means the drain rate was retuned |

### C. flashlight-battery

| | |
|---|---|
| **Must appear** | `[GNLog] flashlight on battery=… (100%) band=Full drain=1.00/s recover=2.00/s` |
| **Must appear** | `[GNLog] flashlight off battery=` (the driver turns it off) |
| **Must appear** | `[GNLog] battery band Full -> Low charge=` — at ~t=106, i.e. **96 s after `flashlight on`** |
| **Assertion** | ≥ 1 `flashlight on` ∧ ≥ 1 `flashlight off` ∧ ≥ 1 `band Full -> Low`; and the `battery=` value on the `off` line is **strictly between 0 and 480** |
| **Also assert** | `band=Low` appears on the `flashlight` line, and `[GNLog] chase noise gait=walk loudness=0.5500` is **absent** before it — proving the Low band was reached by **drain**, not by movement |
| **Arithmetic to re-derive, not inherit** | `FlashlightBatteryCapacity 480` × `BatteryLowFraction 0.20` = 96 units ÷ `FlashlightBatteryDrainRate 1.0` = **96 s**. If the `off` line's `battery=` is 480.00, drain never ran and this is a defect at `GNCharacter.cpp:1391`. If it is ≈ 384.00 at t=106, **the model is proven.** |
| **FAIL = harness bug if** | `flashlight on` is absent but `autoplay OK` is present — the driver never reached t=10, or the night ended first |
| **FAIL = real defect if** | `flashlight on` present, `off` also present, `band Full -> Low` **absent**, and elapsed ≫ 96 s. Then `GetBatteryBand()` never crossed `:1488` — inspect `:1484` / `:1508` (`bFlickering`) |

### D. walk / charge anim cycles

| | |
|---|---|
| **Must appear** | `[GNLog] threat state -> Stalk` (`GNThreat.cpp:1141`) |
| **Must appear** | `[GNLog] threat state -> Charge` (`GNThreat.cpp:1141`) |
| **Must appear** | ≥ 2 distinct `[GNLog] threat anim play '…' looping=%d len=%.2fs mode=1 live='…'` lines (`GNThreat.cpp:1333`) whose `live='` names **differ** — that difference is the *only* field that proves playback rather than intent (`:1320-1338` says so) |
| **Assertion** | `count(threat state -> Charge) >= 1` ∧ `distinct(live='…') >= 2` ∧ **`mode=1` on every `anim play` line** ∧ **`live='None'` appears zero times** |
| **`mode=1` is not optional** | `EAnimationMode::AnimationSingleNode`. `GNThreat.cpp:1317` sets it, and `:1311-1316` records that leaving it at `AnimationBlueprint` with a null `animClass` is *exactly* the old defect. `mode=0` on any line means the mode write regressed. |
| **FAIL = harness bug if** | `threat state ->` lines exist but **no** `chase noise gait=` lines. Then he was promoted by the **jump** (0.9) or the **dying torch** (0.35), not by a gait — which is a *valid* promotion but **does not prove the gait ladder**. The distinction matters: §0's `WalkStalksAndSprintCharges` already covers the ladder in test, so a harness-only proof is about the **live pipeline**, not the ladder. |
| **FAIL = real defect if** | `anim play` present but every line reads `live='None'`. `GNThreat.cpp:1300` warns *"threat anim resolve=None, mesh keeps '%s'"* for the null case; `live='None'` with a non-null sequence means the `UAnimSingleNodeInstance` did not take the asset. That was a real, previously-fixed defect (`AGENTS.md` §4, `known-false-claims.md` §42) — **check it before blaming the harness.** |
| **FAIL = real defect if** | `anim play` present, `mode=1`, `live=` correct, but **every** line names the same sequence. Then `PlayStateAnim` (`:1273-1278`) is resolving one sequence for all states — and `AnimWander` being bound to the IDLE sequence is the year-long defect at `:1499-1512`. |

### The global FAIL discriminator — read this before blaming C++

> ⛔ **Three strings, in this order, tell you whether the harness ran at all:**
> `[GNLog] autoplay armed on the core ticker` → `[GNLog] autoplay OK: front end dismissed, world
> unpaused. The lines below are the engine playing the night.` → a `UEDPIE_0_<Map>` line.
>
> **If all three are present and the gameplay lines are still missing, the defect is in the product.**
> **If any one is absent, the "night" never ran and every downstream count is zero from no data.**
>
> This is AGENTS.md §3 trap 5b's exact disease — a run that passes by testing nothing, or a report
> built on a null array — wearing a different hat. The `autoplay GAVE UP` string
> (`GNMenuSystem.cpp:1937`) is the explicit self-report: *"Nothing below this line is gameplay."*

---

## §7 The single cheapest change that unblocks the loudness gate

### The answer: **one `Jump()`.**

Not a config change, not a threshold change, not an input-synthesis system.

`JumpZVelocity = 480.0f` (`GNCharacter.cpp:113`) ⇒ `Jump()` ⇒ `MOVE_Falling` ⇒ apex 117.6 cm ⇒
landing ⇒ `Landed()` (`GNCharacter.cpp:738`) ⇒ `GNCharacter.cpp:756`
`MakeNoiseForAI(LandingNoiseLoudness, GetActorLocation());` ⇒ `LandingNoiseLoudness = 0.9f`
(`GNCharacter.h:1104`) ⇒ `ReportNoiseEvent` at `GNCharacter.cpp:1651` ⇒
`0.9 >= ChargeHearingThreshold 0.75` (`GNThreat.h:67`) ⇒ **`Wander → Stalk → Charge` executes.**

| Property | Value | Why it is safe |
|---|---|---|
| Cost | **1 line of C++** (`P->Jump();`) | everything else already exists |
| Files touched | **0 existing** | §4's route is a new file, so `GNMenuSystem.cpp`'s 171 dirty lines are untouched |
| Movement needed | **none** | defeats the `velocity > 40` gate at `:308` by not using it |
| Tuning changed | **none** | no threshold, no multiplier, no `HearingRange` |
| Audible radius | 3 600 cm | `4000 × 0.9` — wide enough in all four levels |
| Fall-death risk | **none** | apex 117.6 cm ≪ `FallDeathHeight = 150.0f` (`GNCharacter.h:1092`); drop-to-origin ≈ 0 |
| Pipeline exercised | the **real** one | `UAISense_Hearing` with its real digest — not the `GNTestAccessors.h:132` bypass |

**The backup, if the jump is refused for any reason: hold the torch.** `SetFlashlight(true)` for
96 s ⇒ Low band ⇒ `bFlickering` (`GNCharacter.cpp:1508`) ⇒ `MakeNoiseForAI(0.35)` at `:1558` ⇒
`0.35 >= 0.30` ⇒ **`Wander → Stalk`**, also with zero movement. Slower (96 s vs one frame) and it
only reaches Stalk, but it is the same class of unblock.

### What is still genuinely missing, and cannot be one line

The jump proves the **gate opens**. It does not prove the **gait ladder runs live** — that needs the
pawn to actually walk, because `Tick`'s `velocity > 40` + 120 cm gate (`:308-311`) is the only thing
`chase noise gait=…` (`:1639`) depends on. So the minimum honest deliverable is:

1. **§4's new `GNNightAutoDrive.cpp`** — a core-ticker console command that keeps ticking (the
   `:1944` inversion) and calls only **public** verbs.
2. **`AddMovementInput` re-applied every tick** for each movement window — a one-shot call
   accelerates once and then coasts, which produces **zero** footsteps and a silent false FAIL.
3. **`run_level_pie.ps1`'s missing `UEDPIE_0_<Map>` gate** (§3) — without it a failed launch is
   indistinguishable from a clean night, and this document's own §6 discriminator cannot be trusted.
4. **A `VERBS` evidence bucket** (`run_level_pie.ps1:84-100`) — the harness has no bucket for any
   player verb, which is the mechanical reason outcome #5 has no receipt after this many nights.

**Recommended fifth, optional:** one `[GNLog]` line in `HandleCrouch` (`GNCharacter.cpp:1035`).
Crouch and jump are the only two verbs that log nothing about themselves, and crouch's §6 assertion
depends entirely on a downstream `gait=crouch` line that a movement failure would suppress.

---

## §8 What is `UNVERIFIED` in this document

Honest register, because a hole in the register is a hole in the evidence:

1. **Every predicted log line in §5 and §6 is predicted from source, not observed.** No PIE run was
   performed — this lane may not. The strings and their `file:LINE` are read from source; their
   *appearance in a live night* is the thing being proven and is by definition not yet known.
2. **The 96 s to Low band is arithmetic** over `480` × `0.20` ÷ `1.0`, not a measurement.
3. **`AddMovementInput` from a core ticker driving a possessed pawn in PIE** is expected to work but
   is `UNVERIFIED` — it depends on the pawn being possessed by a `PlayerController`, which the
   receipts show (`player=(-2500,4400,100)` in `H_runH_allgn.log`) but which I did not re-verify in
   source this session.
4. **`real_chrome` / browser / network state:** not applicable, no fetch was performed.
5. **The engine source tree is not on this machine.** Every `AISense_Hearing.h:147`,
   `AISense_Hearing.cpp:164-165`, `SkeletalMeshComponent.cpp:4278` citation **quoted inside project
   comments** is therefore `UNVERIFIED` here — I read the project's restatement of it, not Epic's
   file. This is the same caveat `AGENTS.md` §2.4 records for `RecastNavMesh.cpp:4246`.
6. **`GNNightAutoDrive.cpp` does not exist.** §4's diff is a design, not a receipt. It has never been
   compiled. The single-argument `FConsoleCommandDelegate::CreateLambda` form at `:1955` is copied
   from the working command, so that part is low-risk; the rest is unproven.

---

## §9 File-ownership note

This lane wrote **exactly one file**: `Research\live_pie_night_plan_2026-10-04.md`.

Read but **not** modified: `Source\GrandpaNight\Character\GNCharacter.cpp` / `.h`,
`Source\GrandpaNight\GNThreat.cpp` / `.h`, `Source\GrandpaNight\GrandpaNightGameMode.cpp`,
`Source\GrandpaNight\GNMenuSystem.cpp` **(dirty, 171 insertions, other lane)**,
`Source\GrandpaNight\Tests\GNThreatPerceptionTests.cpp`, `Source\GrandpaNight\GNTestAccessors.h`,
`_staging\run_level_pie.ps1`, `_staging\soak_pie.ps1`, `_staging\mcp.ps1`, and 494 `.log` files in
`_staging` (read-only counts).

**No build, no test run, no editor launch, no `Config\` edit, no commit.** The two changes this
document *proposes* — §3's PIE-world gate and §4's new command file — are both handed over as text
for a lane that owns them.