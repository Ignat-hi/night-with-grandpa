# GAP-19 — hearing occlusion/attenuation: implementation-ready design

**Date:** 2026-12-10 · **Lane:** w22 read-only design · **Tree:** `E:\GNight` working tree,
UE 5.9 (`E:\fortnite\UE_5.9`) · **Status of this file:** design, not a result. No editor, build,
cook or MCP run was made; no source or config was edited.

**The question this closes.** GAP-19 (`docs/ROADMAP.md:682`) records that the engine's
`UAISense_Hearing` has no occlusion, no line trace, no distance curve and no falloff; that the
only occlusion trace in the whole `AIModule` is the unused legacy `PawnSensingComponent`; and
that "adding occlusion/attenuation means writing a line trace in the perception handler — ruling
owed: add it, or keep the binary gate by design." The P2 `AI` bullet (`docs/ROADMAP.md:496`)
repeats it and notes that `docs/topic/known-false-claims.md` §43 still carries older wording.

This file supplies (a) the exact instrument that makes the hearing path observable, (b) the
ruling options with one recommendation, (c) an experiment matrix that can actually distinguish
the range boundary, occlusion, Stalk-from-a-walk and "silence is not an all-clear", (d) how to
run it under this project's editor/build rules, and (e) every claim that must stay unquoted
until the experiment runs.

Everything below was re-derived in this session from the files cited. Engine line numbers are
from the **5.9** tree; the earlier probe (`Research/hearing_attenuation_probe_2026-10-06.md`)
read the 5.8 tree at `C:\Users\Ignat\UE5.8\UE_5.8`, which is now an empty directory
(`AGENTS.md` §2.4). The sense file is byte-for-byte the same shape at 198 lines, but its
*project* pointers are stale (section 8).

---

## 1. The hearing path as measured in this tree

### 1.1 Emitters and the live loudness table

`UAISense_Hearing::ReportNoiseEvent` has exactly **two** call sites in the module:

| # | Site | What emits |
|---|---|---|
| E1 | `Source/GrandpaNight/Character/GNCharacter.cpp:2957` | footstep ladder, `EmitFootstepNoise()` (definition `:2891`) |
| E2 | `Source/GrandpaNight/Character/GNCharacter.cpp:2962` | `MakeNoiseForAI(Loudness, Location)` (definition `:2960`) |

E2's callers are the whole rest of the noise table: jump landing `:1215-1216`, dying torch
`:2872`, hide breath `:2388`, forced exhale `:679`/`:932` (both through `EmitBreathNoise`,
`:2381-2389`), and the chase lure `:2972` (`ReportChaseLureNoise`, `:2965-2973`).

The footstep loudness is a composition, in this order (`GNCharacter.cpp:2439-2449`):

```
L = gait(base 0.55, crouch x0.45, sprint x3.0)  x  RainMaskingFactor  x  (puddle ? 1.75 : 1)
```

Sources: base `GNCharacter.h:1677`, crouch multiplier `:1681`, sprint multiplier `:1184`,
puddle multiplier `:1346`, getter `GNCharacter.cpp:2420-2437`, gait arithmetic
`:2402-2418`, rain/puddle composition `:2439-2449`. `RainMaskingFactor` defaults to `1.0` on
the character (`GNCharacter.h:1355`) but the GameMode pushes its own `0.75`
(`GrandpaNightGameMode.h:235`) at BeginPlay (`GrandpaNightGameMode.cpp:697-703`).

So there are **two loudness tables**, and quoting the wrong one is the first trap:

| Gait | Authored (rain = 1.0, dry) | Shipped park night (rain 0.75, dry) | Reach at R = 4000, rain 0.75 |
|---|---|---|---|
| crouch | 0.2475 | **0.185625** | 742.5 cm |
| walk | 0.55 | **0.4125** | 1650 cm |
| sprint | 1.65 | **1.2375** | 4950 cm |
| land | 0.9 | 0.675 (composed at `:1215`) | 2700 cm |
| dying torch | 0.35 | 0.35 (no rain composition at `:2872`) | 1400 cm |
| hide breath | 300 / R = 0.075 (`:2451-2461`) | 0.075 (no rain composition) | 300 cm |
| forced exhale | `StalkHearingThreshold` 0.30 (`:2362-2379`) | 0.30 | 1200 cm |
| chase lure | `ChaseLureReachCm / R` = 8000 / 4000 = 2.00 (`GrandpaNightGameMode.cpp:2914-2918`) | same | 8000 cm |

Thresholds: `StalkHearingThreshold = 0.30` (`GNThreat.h:56`), `ChargeHearingThreshold = 0.75`
(`GNThreat.h:72`), both re-written from the difficulty preset at
`GNThreat.cpp:1631-1632`.

**Consequence that matters for the matrix:** a crouch in a puddle is
`0.185625 x 1.75 = 0.3248 > 0.30`, i.e. a crouching player in standing water **stalks**. That is
a product behaviour, not a probe artefact; the experiment must log and control `IsInPuddle()`.

### 1.2 The engine path, re-read on 5.9

`UAISense_Hearing::Update()` is still the only stimulus factory and the whole file is 198 lines.
Four gates, then the stimulus (`AISense_Hearing.cpp`):

| Line | Gate | Geometry-aware? |
|---|---|---|
| `:143` | `ClampedLoudness = FMath::Max(0.f, Event.Loudness)` | no — the number passes through verbatim |
| `:147` | `DistToSoundSquared > HearingRangeSq * Square(ClampedLoudness)` → `continue` | **no** — binary radius |
| `:152` | `Event.MaxRange > 0.f && …` → `continue` | no; **dead in this project**, both call sites pass four args so `MaxRange` is 0 (`AISense_Hearing.h:106`) |
| `:157` | `ShouldSenseTeam(...) == false` → `continue` | no — affiliation |
| `:162` | `Delay = sqrt(DistSq * SpeedOfSoundSqScalar)` | timing only; `SpeedOfSoundSq = 0` (`Engine/Config/BaseGame.ini:212`), so the scalar is 0 (`:127`) and the delay is identically 0 |
| `:164-165` | `RegisterDelayedStimulus(..., FAIStimulus(*this, ClampedLoudness, Event.NoiseLocation, Listener.CachedLocation, SensingSucceeded, Event.Tag))` | the stimulus carries the emitted loudness unchanged |

The occlusion knob is still deprecated and inert: `LoSHearingRange` /
`bUseLoSHearing` are `UE_DEPRECATED(5.2, ...)` at `AISenseConfig_Hearing.h:29-35`, and a grep of
`AIModule` finds no functional read (the only non-declaration hits are the debug-colour local in
`AISense.cpp`). The engine's own hearing range is the config's `HearingRange`
(`AISenseConfig_Hearing.h:26-27`), digested once per listener into `HearingRangeSq`
(`AISense_Hearing.cpp:39-43`), and a config update rebuilds it
(`AISense_Hearing.cpp:100-116`).

**`Stimulus.Strength` is exactly the emitted loudness.** The handler comment that says this
(`GNThreat.cpp:2134-2141`) is accurate against `:143` and `:164-165`; the old hard-coded `1.0`
that severed the loudness axis is gone.

### 1.3 The listener location is the EYE, not the actor origin

This is the single most important measurement detail and it is not in any project doc:

- `FPerceptionListener::CacheLocation()` calls
  `Listener->GetLocationAndDirection(CachedLocation, CachedDirection)`
  (`AIPerceptionTypes.cpp:79-88`), once per listener at the top of every perception tick
  (`AIPerceptionSystem.cpp:201-206`).
- `UAIPerceptionComponent::GetLocationAndDirection` calls
  `OwnerActor->GetActorEyesViewPoint(Location, ViewRotation)` where `OwnerActor` is the
  component's **outer** (`AIPerceptionComponent.cpp:449-458`). `AGNThreat` creates its
  perception component on the actor (`GNThreat.cpp:904`), so the outer is the threat itself.
- `APawn::GetActorEyesViewPoint` returns `GetPawnViewLocation()` (`Pawn.cpp:998-1002`), which is
  `GetActorLocation() + FVector(0,0,BaseEyeHeight)` (`Pawn.cpp:355-358`).

So the engine's distance is measured from **the threat's eyes** (actor origin + `BaseEyeHeight`,
nominally 64 cm), not his feet and not his capsule centre. A boundary test computed from actor
origins will be off by the eye height. The handler can read the engine's own value:
`Stimulus.ReceiverLocation` is `Listener.CachedLocation` passed verbatim at
`AISense_Hearing.cpp:164-165` (`FAIStimulus::ReceiverLocation`, `AIPerceptionTypes.h:153`).

### 1.4 What the handler does with it

`AGNThreat::OnPerceptionUpdated` (`GNThreat.cpp:2120`):

1. gate: `!bEnabled || bStagedHold || !IsValid(Actor)` → return (`:2127-2130`);
2. `if (Stimulus.WasSuccessfullySensed())` (`:2132`);
3. **unconditional writes before any threshold**: `LastKnownNoiseLocation`, `LastNoiseLoudness`,
   `LastNoiseTime`, `bHasNoiseLocation = true` (`:2142-2145`);
4. thresholds `bLoudEnoughToCharge` / `bLoudEnoughToStalk` (`:2152-2154`);
5. promotions: Charge from Wander/Stalk (`:2156-2163`), Stalk from Wander (`:2164-2167`), Stalk
   from Retreat after half its duration (`:2168-2173`).

`SetState` is the single transition funnel and logs exactly one line,
`[GNLog] threat state -> %s` (`GNThreat.cpp:1866`), but **it does not say why**. The second
hearing-driven promotion is not in the handler at all: in `TransitionCheck`, Stalk commits to
Charge after `NoiseSilenceWindow` of silence when the last noise was charge-class
(`GNThreat.cpp:2619-2633`), and Wander clears the fix after `WanderForgetTime`
(`:2604-2610`). Timers: `HearingMaxAge = 4.0` (`GNThreat.h:155`), `StalkCommitDelay = 2.0`
(`:167`), `NoiseSilenceWindow = 3.0` (`:171`), `StalkGiveUpTime = 14.0` (`:163`),
`ChargeTimeout = 12.0` (`:175`), `AttackDistance = 220` (`:109`).

The synth-stimulus test seam `FGNThreatTestAccessor::ReportNoise` (`Tests/GNTestAccessors.h:246-253`)
calls this handler directly and says in its own comment (`:225-230`) that it **bypasses**
`UAISense_Hearing`'s distance/occlusion pipeline. It cannot measure anything in this design.

### 1.5 The hide model already answered the occlusion question — with loudness, not geometry

The shipped hide feature is a **volume overlap** (`AGNHideVolume`, `Source/GrandpaNight/Hide/GNHideVolume.h:26`)
that sets `bHiding` (`GNCharacter.h:284`, `:1567`), and the only threat-side consumer is the
proximity-kill guard `!Player->IsHiding()` (`GNThreat.cpp:2592`). There is **no trace** in the
hearing path or the hide path. The GDD's own cover sentence is a distance sentence — "В укрытии
дыхание Игната слышно Деду, если тот в 3 м" (`GDD.md:92`) — and the code implements it as
`loudness = 300 / HearingRange` (`GNCharacter.cpp:2451-2461`), i.e. make the breath quiet
enough that 3 m is the reach. Cover in the shipped design means **"emit less"**, not "a wall
attenuates". That is the strongest argument for the ruling in section 4.

---

## 2. What is UNVERIFIED today — the exact evidence gaps

| # | Gap | What exists | What is missing |
|---|---|---|---|
| U1 | The range boundary has never been measured | one positive datum: a sprint step at `contact=3443cm` heard in a packaged build (`_staging/w92_runC.log:2048`, `:2055`, `:2059`; `Research/w92_end_of_night_2026-11-05.md:111-122`) | **no rejection has ever been observed.** No sample sits outside a reach, and no log line carries the listener-to-noise distance |
| U2 | Stalk on real input has never been observed | headless gate test `NightWithGrandpa.GNThreat.Perception.WalkStalksAndSprintCharges` (`Tests/GNThreatPerceptionTests.cpp:308`) drives the private handler with a synthesised stimulus | the w92 walk step at `_staging/w92_runC.log:2025` (`loudness=0.5500`) did **not** promote, and **that line carries no distance**, so why is unknown (`Research/w92_end_of_night_2026-11-05.md:198-202`) |
| U3 | Occlusion has never been measured | source proof of absence (`AISense_Hearing.cpp:123-173`) | no runtime wall test has ever run; the 2026-10-06 probe designed one and **never executed it** (`Research/hearing_attenuation_probe_2026-10-06.md:370`, "The §3 probe has not been run") |
| U4 | The live loudness the park actually emits is not settled | code says rain 0.75 composes (`GNCharacter.cpp:2433-2436`; `GrandpaNightGameMode.cpp:700-703`) | w92 measured `1.6500`/`0.5500`, which are the **rain-free** values. Either the push did not land in that build or its composition did not exist yet. No log line names the live `RainMaskingFactor` |
| U5 | Blueprint overrides of `HearingRange` / the loudness multipliers | `HearingRange` is re-applied at BeginPlay (`GNThreat.cpp:1504-1540`) and `threat difficulty preset=... hearing=...` logs it (`:1667`) | the **character's** loudness multipliers have no re-apply defence and no log; a `BP_Character` override silently reshapes every radius (the 2026-10-06 probe flagged exactly this, §7) |
| U6 | Expiry is unobservable | engine ages stimuli and re-broadcasts `SensingFailed` on expiry (`AIPerceptionComponent.cpp:650-677`, broadcast `:591-593`) | the project handler's outer `if` ignores failed stimuli (`GNThreat.cpp:2132`), so no line records that an expiry happened |
| U7 | The sense-subclass route is unproven and probably broken | `HearingConfig->Implementation` is settable (`AISenseConfig_Hearing.h:23-24`; engine default `BaseGame.ini:214-215`) | `UpdateSenseID()` keys a sense by its class FName (`AISense.cpp:91-101`), while `ReportNoiseEvent` routes via the **base** class (`AISense_Hearing.h:19`; `AIPerceptionSystem.h:93-102`). A subclass registered through `Implementation` gets a different ID and the event is dropped (`AIPerceptionSystem.h:99`). See 4.2 |

---

## 3. Instrumentation design — what to add, where, with which field names

No code is changed by this lane. This is the implementation spec for the lane that executes it.
All lines use `LogGNLog` and the `[GNLog]` prefix, which the project's receipts capture by
category (`GNThreat.cpp:855-857`).

### I-0. A configuration census line (closes U4/U5)

`GNCharacter::SetRainMaskingFactor` (`GNCharacter.cpp:2137-2143`) — log the resolved value and
its source:

```
[GNLog] character rain masking factor=%.4f source=%s
```

`source=gamemode` is the shipped push; `source=default` is a fixture that never received it.
In the same BeginPlay block that pushes it (`GrandpaNightGameMode.cpp:700-703`), also log
`puddle_multiplier=%.2f` read from the character (`GNCharacter.h:1346`), so the puddle arm of
the matrix is anchored.

### I-1. Emission line (closes U2/U3's distance gap)

Under a new console variable `gn.hearing.audit` (default 0; section 6.1), emitted from **both**
call sites — `GNCharacter.cpp:2957` and `:2962` — because they are the only two:

```
[GNLog] noise emit seq=%d kind=%s loudness=%.4f at=(%.1f,%.1f,%.1f) threat=%s eye=(%.1f,%.1f,%.1f) dist=%.1fcm range=%.0fcm reach=%.0fcm predicted=%d
```

- `kind` is one of `footstep`, `land`, `torch`, `breath`, `exhale`, `lure`. E1 knows the gait; E2
  needs a `const TCHAR* Kind` argument added to `MakeNoiseForAI` (six call sites) or a thin
  wrapper per emitter. Either is mechanical; the wrapper is safer because it cannot mislabel a
  call site silently.
- `seq` is a new `int32 NoiseEventSeq` on `AGNCharacter`, incremented before every
  `ReportNoiseEvent`.
- `eye` is `Threat->GetPawnViewLocation()` — the exact location the engine will use
  (`AIPerceptionComponent.cpp:449-458`), not `GetActorLocation()`.
- `range` is the **live** `Threat->HearingRange` (after difficulty and phase;
  `GNThreat.cpp:1633`, `GNDifficultyProfile.cpp:329-341`).
- `reach = range * loudness`, the engine's own test (`AISense_Hearing.cpp:147`).
- `predicted = (dist <= reach) ? 1 : 0`, computed in 3D against `eye`.
- No threat → `threat=none eye=(-,-,-) dist=-1 range=-1 reach=-1 predicted=-1`.

This line is a **prediction**, not evidence. It exists so that a missing receipt is a testable
disagreement rather than silence.

### I-2. Receipt line at the handler (the ground truth)

At the top of the sensed branch, before the tracking writes (`GNThreat.cpp:2132-2145`):

```
[GNLog] threat heard seq=%d tag=%s sensed=%d at=(%.1f,%.1f,%.1f) listener=(%.1f,%.1f,%.1f) dist=%.1fcm loudness=%.4f range=%.0fcm reach=%.0fcm stalk_at=%.2f charge_at=%.2f
```

- `at` = `Stimulus.StimulusLocation`; `listener` = `Stimulus.ReceiverLocation` — the engine's
  own measured listener point (section 1.3).
- `dist` = `FVector::Dist(StimulusLocation, ReceiverLocation)` — **this is the number the
  experiment's pass/fail is written against**, not a recomputation from actor origins.
- `loudness` = `Stimulus.Strength`; `range` = the live `HearingRange`; `reach = range * loudness`.
- Add an `else` at `:2174` for `sensed=0` (expiry / failed stimuli), logging the same fields.
  This is what makes U6 observable. `FAIStimulus::Strength` keeps its last value on expiry, so
  the line must print `sensed=0` explicitly.
- `seq` pairing: the engine does not carry the emitter's counter. Pair by `Tag` when the probe
  sets one (`FAINoiseEvent::Tag` is a plain `UPROPERTY` forwarded verbatim at
  `AISense_Hearing.cpp:165`; **no engine consumer reads it** — measured: no `.Tag` hits in
  `AIPerceptionComponent.cpp`, `AIPerceptionSystem.cpp` or `AIPerceptionTypes.cpp`), else by
  time + loudness + position. Probe emissions should set `Tag = "probe_<seq>"`; product
  emissions keep `NAME_None`.

### I-3. Promotion line — "which promotion fired"

At each of the five hearing-driven transitions:

| Site | Reason string |
|---|---|
| `GNThreat.cpp:2162` | `noise_charge` |
| `GNThreat.cpp:2166` | `noise_stalk` |
| `GNThreat.cpp:2172` | `noise_stalk_from_retreat` |
| `GNThreat.cpp:2632` | `silence_commit` |
| `GNThreat.cpp:2617` / `:2639` | `stalk_giveup` / `charge_timeout` (time-driven, for contrast) |

Format:

```
[GNLog] threat promote from=%s to=%s reason=%s loudness=%.4f dist=%.1fcm state_timer=%.2f
```

`SetState`'s existing `threat state -> %s` (`:1866`) stays as the single transition record; the
promote line adds the cause and the two numbers the cause was computed from. `from` must be read
**before** `SetState` (which overwrites `State`).

### I-4. Resolved hearing config (closes U5)

After `Perception->ConfigureSense(*HearingConfig)` in BeginPlay (`GNThreat.cpp:1540`):

```
[GNLog] threat hearing config range=%.0fcm max_age=%.2fs affiliation=%d/%d/%d
```

Read back from the component (`HearingConfig->HearingRange`, `GetMaxAge()`,
`DetectionByAffiliation`), not echoed from the constants — the same "read the component back"
rule the collision log follows (`GNThreat.cpp:1383-1392`).

### I-5. Test-visible counters and fields (headless-proof plumbing)

Add to `AGNThreat` (public read-only, or through `FGNThreatTestAccessor`):

- `int32 NoiseReceiveCount` — incremented in the sensed branch;
- `int32 NoiseExpiryCount` — incremented in the `sensed=0` branch;
- `float LastNoiseDistanceCm` — set from `Stimulus.ReceiverLocation`;
- `float LastNoiseRangeCm` — the live range at receipt.

These make the *plumbing* assertable headlessly even though the *sense* is not (section 6).

---

## 4. The ruling: four options, one recommendation

### R-A — keep the binary gate by design (recommended)

The hearing model is: audible ⇔ `distance(eye, noise) <= HearingRange * loudness`. No wall term,
no falloff. Cover is delivered by loudness (crouch, breath hold) and by the hide predicate's
volume, exactly as shipped (`GNCharacter.cpp:2433-2449`, `GNHideVolume.h:26`,
`GNThreat.cpp:2592`).

Why recommend it:

1. **No shipped document promises walls muffle sound.** `GDD.md:90` specifies distances
   (40 m walk / 120 m sprint), not geometry; `GDD.md:92` words cover as a 3 m distance; the
   GDD's own schedule is the loudness ladder.
2. The engine cannot supply it (`AISense_Hearing.cpp:123-173`), so any wall term is a **project
   invention**. Inventing one changes the feel of every existing chase without a design mandate.
3. The 2026-10-06 probe's real finding is that the *hiding* problem was a tracking-write problem
   (`GNThreat.cpp:2142-2145` writes before any gate), not a missing engine feature. That defect
   still exists and is `GAP-19`-adjacent, but it is not fixed by a wall trace either.
4. It is free: zero code risk, and the experiment matrix still has to run to certify the model.

Under R-A, "closing GAP-19" means: **run M1-M7, record the measured model, and correct the docs
that call it unmeasured.** The ruling is recorded in `docs/ROADMAP.md` §6.5 and the P2 bullet.

### R-B — handler-side line trace (the only cheap occlusion mechanism)

If the owner rules that walls must matter, implement it in `AGNThreat::OnPerceptionUpdated`,
which is exactly where GAP-19 says it would go, and where both endpoints are already in hand.

```
bool AGNThreat::IsNoiseOccluded(const AActor* Source, const FAIStimulus& Stimulus) const
{
    FCollisionQueryParams Params(SCENE_QUERY_STAT(GNHearingOcclusion), /*bTraceComplex=*/false);
    Params.AddIgnoredActor(this);
    if (Source) { Params.AddIgnoredActor(Source); }
    if (const AGNCharacter* P = GM ? GM->GetPlayerCharacter() : nullptr) { Params.AddIgnoredActor(P); }
    return GetWorld()->LineTraceTestByChannel(
        Stimulus.ReceiverLocation, Stimulus.StimulusLocation, ECC_Visibility, Params);
}
```

Rules that are not optional:

- **Both endpoints are the engine's own points** (`ReceiverLocation`, `StimulusLocation`), so the
  trace is the geometric dual of the distance test and cannot disagree about where the listener
  is.
- **Ignore the instigator and the player.** The player's capsule blocks `ECC_Visibility`; a
  footstep noise is at the player's feet, inside that capsule, so without the ignore every step
  is "occluded" — the classic inverted gate.
- **`LineTraceTestByChannel`, not the MCP `line_trace_single` helper.** That helper returned
  `null` at 0/5 points in this park (`AGENTS.md` §2.5), so it cannot prove the wall either.
- **Semantics are a separate decision, and the design's recommendation is drop, not attenuate.**
  A wall either blocks the noise (`return` before `:2142`, so neither tracking nor promotion
  updates) or it does not. An attenuation multiplier (`EffectiveLoudness = Strength * Scale`) is
  implementable but has **no data behind any value**; it would be a tuning invention. If the
  owner wants attenuation, the default must be derived from the experiment's own boundary
  measurement, not authored.
- **The tracking write is the part that matters.** Dropping only the promotion would leave
  `LastKnownNoiseLocation` updated through a wall, which is the falsehood the hide spec refuses
  (`Research/hearing_attenuation_probe_2026-10-06.md` §5.2). Drop means drop.
- New knobs: `bHearingBlockedByGeometry = false` (default off; the ruling turns it on),
  `HearingOcclusionChannel = ECC_Visibility`. Add `occluded=%d` to the I-2 receipt line.

Cost: one line trace per **received** stimulus. At a sprint that is a handful per second; the
trace is shorter than the hearing radius and uses no complex collision. It is not a per-frame
cost.

### R-C — a project `UAISense_Hearing` subclass (not recommended)

Mechanically the config accepts it: `Implementation` is a `TSubclassOf<UAISense_Hearing>`
(`AISenseConfig_Hearing.h:23-24`), `GetSenseImplementation()` returns it (`AISense.cpp:257-260`),
and `RegisterSenseConfig` registers whatever class comes back
(`AIPerceptionComponent.cpp:236-240`). A subclass can override `Update()` (`AISense_Hearing.h:109`)
and reach `NoiseEvents`, `DigestedProperties`, `SpeedOfSoundSq`, `GetListeners()`,
`GetPerceptionSystem()` and `RegisterDelayedStimulus` (`AISense_Hearing.h:68-85`;
`AISense.h:131-142`; `AIPerceptionSystem.h:153`).

But the routing breaks it. `FAINoiseEvent::FSenseClass` is `UAISense_Hearing`
(`AISense_Hearing.h:19`), so `ReportNoiseEvent` resolves the **base class** sense ID
(`AIPerceptionSystem.h:93-102`). `UpdateSenseID()` derives a sense's ID from its own class FName
(`AISense.cpp:91-101`), so the subclass gets a different ID and `Senses[baseID]` is null — the
event is dropped at `AIPerceptionSystem.h:99`. Making it work needs
`UAISense::HardcodeSenseID(Subclass, BaseID)` **before any sense is instantiated**
(`AISense.h:66-69`, `AISense.cpp:45-50`) — engine-supported, fragile, and unverified here.
It also duplicates the engine's `Update()` loop, which then drifts on every engine upgrade.
Recommendation: do not choose it for the first experiment; revisit only if a patch-free
per-event rejection log becomes a hard requirement.

### R-D — add a distance falloff curve

Not asked for by GAP-19's wording and not specified by any doc. If the owner wants it, it is a
project-side multiplier in the handler, and the matrix's M8 fits the curve first. Default
position: **no**.

**Recommendation:** rule **R-A** now; make R-B the recorded fallback with the trace above and
`bHearingBlockedByGeometry` default off. Either way, I-0…I-5 and M0–M7 are prerequisites to
quoting any hearing number.

---

## 5. Test and experiment matrix

Every arm uses the **real** emission path (`UAISense_Hearing::ReportNoiseEvent`), never
`FGNThreatTestAccessor::ReportNoise` (`Tests/GNTestAccessors.h:246-253`). Unless stated, the map
is `L_ParkNight`, difficulty Normal, phase Park (identity row, `GNDifficultyProfile.cpp:329-330`),
`bChargeOnLoudNoise = true` (recorded, `GNThreat.h:81`), dry ground (not in a puddle), and the
loudness/range are read from I-0/I-2, not assumed.

**Distance used for pass/fail is the handler's `dist` (I-2), i.e. eye-to-noise 3D distance.**

### M0 — census (no emissions)

| Field | Source | Pass bar |
|---|---|---|
| live `HearingRange` | `threat hearing config` (I-4) / `threat difficulty preset` (`GNThreat.cpp:1667`) | present; equals preset x phase scale (`GNDifficultyProfile.cpp:329-341`) |
| live `RainMaskingFactor`, puddle multiplier | I-0 | present; source named |
| crouch/walk/sprint emitted loudness | I-1 or `GetGaitNoiseLoudness` (`GNCharacter.h:752`) | the three values are strictly ordered and match the composition table |
| `bChargeOnLoudNoise`, thresholds | I-2 header fields | `0.30` / `0.75` or the preset's, recorded |

Fail: any field missing. This is the arm that closes U4/U5, and it is cheap.

### M1 — positive control (must pass or the night is void)

Walk one step at `dist = 500 cm` (well inside every reach). Pass: I-2 line with
`loudness` equal to the live walk value (±1e-4), `dist` within 5 cm of the driver's measured
distance, and `promote=Wander->Stalk reason=noise_stalk`. **If M1 fails, every null below is
void** — report `INSTRUMENT FAILED`, not a verdict (the 2026-10-06 probe's own rule, §3.3).

### M2 — range boundary, walk (the distance gate)

Sample `D` at 8 points: `reach - 100, -75, -50, -25, +25, +50, +75, +100` cm around
`reach = range x live walk loudness` (≈1650 cm on a rainy park night). One emission per point,
same positions, dry, no puddle, 3 repeats each.

Pass: for every sample, `heard == (D3 <= reach)`; `loudness` in I-2 equals the emitted value
exactly; **at least one sample on each side** of the boundary; the transition happens between
the largest accepted and the smallest rejected sample and neither is more than 25 cm from
`reach`.

Refutes the documented model if: any `D3 <= reach - 25` is unheard, or any `D3 >= reach + 25` is
heard, with M1 green. A mismatch inside ±25 cm is float/eye-height tolerance, not a refutation.

### M3 — range boundary, sprint

Same as M2 at `reach = range x live sprint loudness` (≈4950 cm rainy). The state will go
`Charge`; the observable is the I-2 line, not the state. Bar identical.

**What M2+M3 establish:** the engine's gate is the binary `HearingRange x Loudness`, with no
falloff. If a falloff existed, the accept/reject boundary would move continuously with distance
and the 25 cm bracket could not hold on both sides.

### M4 — occlusion through a wall

Pick a blocker in `L_ParkNight` and **prove it blocks**: one C++ `LineTraceTestByChannel` from
the planned eye point to the planned noise point, logged with a pass count (5/5 expected), not a
boolean. If no blocker can be proven, the arm is void.

Two arms at the same `D = 1000 cm` (inside every reach): clear, and blocker interposed. Same
loudness (walk). 5 repeats, alternating.

- **R-A bar (engine as documented):** both arms heard; `loudness` identical; both promote to
  Stalk; `dist` agrees within 5 cm. Any difference beyond the distance effect **refutes §1** and
  must be re-derived before any claim is made — a measured effect with no mechanism is not a
  finding (`Research/hearing_attenuation_probe_2026-10-06.md` §4).
- **R-B bar (if implemented and enabled):** clear arm heard/promotes; occluded arm logs
  `occluded=1`, is not heard into tracking or promotion, and `bHasNoiseLocation` does not move.
- Refutation of R-B: an occluded arm that still writes `LastKnownNoiseLocation`, or a clear arm
  that logs `occluded=1`.

### M5 — Stalk from a walk step (closes U2)

`D = 1000 cm` (inside the rainy walk reach 1650, outside nothing relevant). One walk step.

Pass: I-2 `loudness` = live walk value, `dist` ≈ 1000 cm, `promote=Wander->Stalk
reason=noise_stalk`, and the next `threat state ->` line is `Stalk`. No Charge.

Refutes the "walk stalks" claim if no promotion occurs at a distance and loudness where the
arithmetic says it must, with M1 green. It also explains the w92 non-promotion: if that walk
step was farther than `range x 0.55 x rain`, it was simply out of reach.

### M6 — below-threshold is tracked, not ignored

M6a: crouch step at `D = 500 cm` (inside the crouch reach ≈742 rainy). Pass: I-2 line with the
live crouch loudness; **no** promotion (Wander stays Wander); `bHasNoiseLocation = 1` and
`LastNoiseLoudness` equal to the crouch value (I-5 counters). This is the "crouch is local, not
silent" contract (`GameplayParkTests.cpp:414-415`; `GNCharacter.cpp:2915-2926`).

M6b: put him in Charge first (a sprint step), then crouch at `D = 500`. Pass: state **remains
Charge**; no demotion; tracking refreshes. This is the "silence is not an all-clear" half that
would otherwise let standing still disarm the escalation (`GNThreatPerceptionTests.cpp:308`'s
headless equivalent, now through the real sense).

Refutes if: a crouch clears or demotes a Charge, or a crouch at 500 cm produces no receipt at
all while M1 is green.

### M7 — silence: expiry, commit, and the walk exception

M7a (expiry is not a reset): after any heard noise, stay silent for `> HearingMaxAge` (4 s).
Pass: an I-2 line with `sensed=0` appears (engine expiry path,
`AIPerceptionComponent.cpp:650-677`), and `bHasNoiseLocation` **stays true**. Refutes if the fix
clears on expiry (it does not in code) or if no `sensed=0` line appears (instrumentation gap).

M7b (silence commits a charge): walk to Stalk, then one sprint step (charge-class loudness),
then silence for `> max(NoiseSilenceWindow, StalkCommitDelay)` (3 s / 2 s). Pass:
`threat state -> Charge` with `promote=Stalk->Charge reason=silence_commit`
(`GNThreat.cpp:2619-2633`). This is the "silence is not an all-clear" positive case.

M7c (silence does not upgrade a walk): same but the last noise is a walk (loudness below
`ChargeHearingThreshold`). Pass: no `silence_commit`; Stalk persists until `StalkGiveUpTime`
(14 s) then `reason=stalk_giveup` to Wander. Refutes if a walk-class noise commits a Charge.

### M8 — only if R-D (falloff) is ruled

Sample 8 distances across the reach and fit; declare the curve and its constants before the run;
pass = the observed promotion boundary follows the declared curve at every point. Not part of
the GAP-19 default.

**Cross-cutting pass condition:** each arm repeats in a **fresh process** (the kill/copy rule:
the engine holds `-abslog` open; copy the log with a bounded retry, `AGENTS.md` §3 trap 5b) and
the analyzer prints per-arm `heard/expected` counts. A run where M1 failed is reported as
`INSTRUMENT FAILED`, never as a null.

---

## 6. How to run it

### 6.1 The probe vehicle

Headless automation cannot do the sense half: the stimulus needs a ticking perception system and
the headless fixture never ticks the world (`Research/w93_chase_lure_2026-11-05.md:231-233`).
The vehicle is a PIE or Development-packaged run with a console command, following the existing
pattern rather than a new one:

- `FAutoConsoleCommand` is the project's established route (`gn.night.verbdriver`,
  `Source/GrandpaNight/GNVerbDriver.cpp:1764-1784`; `gn.audio.*`,
  `GNAudioDirector.cpp:4275-4286` explains why `UFUNCTION(Exec)` is unreachable from a
  subsystem).
- Add `gn.hearing.probe <arm> [distanceCm] [loudness]` implemented in a dev-only actor, or
  extend `AGNVerbDriver`. It must:
  1. resolve `GM->Threat` and `GM->GetPlayerCharacter()` (`Threat` is read this way already at
     `GNCharacter.cpp:2372`);
  2. teleport the **player** (never the threat) to `Threat->GetPawnViewLocation() + Dir * D`,
     projected to the floor, with sweep off; record the actual positions after the move;
  3. wait 0.2 s so the listener cache runs (`AIPerceptionSystem.cpp:201-206`);
  4. emit exactly one noise via `UAISense_Hearing::ReportNoiseEvent(World, PlayerLoc, Loudness,
     Player, 0.f, FName(*FString::Printf(TEXT("probe_%d"), Seq)))` — the same static the product
     uses (`GNCharacter.cpp:2957`), with the loudness read from the live getter
     (`GetGaitNoiseLoudness`, `GNCharacter.h:752`) for gait arms;
  5. log the arm, D, loudness, live range and prediction (I-1 format);
  6. wait 0.5 s, then log `heard`, the receipt count delta, the state and the promote line;
  7. stop after the arm list, so one PIE session produces the whole table.

The probe is a **test driver**, not product logic: it is gated behind `WITH_DEV_AUTOMATION_TESTS`
or `!UE_BUILD_SHIPPING`, and it calls no `ReportNoiseEvent` of its own beyond the measured
emission (the verb-driver's own contract, `GNVerbDriver.h:40-46`).

### 6.2 PIE lane rules

- **One editor lane per wave.** The editor is a single shared resource and UBT refuses to run
  while it is open (`AGENTS.md` §2.3).
- Order is always **kill editor → build → relaunch**. Use
  `_staging/rebuild_and_launch.ps1`, which already does kill/wait/build/relaunch and polls for a
  real HTTP 200 (`AGENTS.md` §2.3). Do not hand-roll a UBT invocation after it.
- `-ExecCmds` must be quoted exactly: `-ExecCmds="gn.night.autoplay; gn.hearing.probe M2"`.
  An unquoted filter arrives truncated and the run silently finds nothing (`AGENTS.md` §3
  trap 5b).
- Assert the map three ways (`get_current_level`, the engine's `LogPlayLevel` copy line, a
  literal `World->GetMapName()`), because `EditorStartupMap` is the park and every script boots
  there (`AGENTS.md` §3 trap 7). This design measures the park, so the trap is less dangerous,
  but the assertion is still the rule.
- Bounded: `start → poll log with a deadline → kill → copy log → analyze`. No unbounded wait.

### 6.3 Packaged lane (the real-input half)

`_ship/W21` is the current Development/Shipping archive (ROADMAP §2). Development keeps logging;
**Shipping compiles it out** (`Source/GrandpaNight.Target.cs:37`, restated at
`docs/ROADMAP.md:631-632`), so every measurement arm uses a **Development** archive. Use the
w92/w93 desktop-use driver pattern (`_staging/w93_lure_run.ps1`) with real keys:

- M1, M5, M6, M7b can run on real input: walk/sprint/crouch from the shipped controls, and the
  new I-1/I-2 lines supply the distance that w92 lacked.
- M2/M3/M4 need exact distances and will normally be PIE arms. A packaged run can confirm
  whatever distance it happens to produce, not place one.

### 6.4 Analysis

A small analyzer under `_staging/roadmap/w22/` pairs `noise emit seq=N` with `threat heard
seq=N` (or tag), computes D from the two positions, and prints per-arm:
`arm, samples, predicted_yes/actual_yes, predicted_no/actual_no, mismatches`. It must count
**lines**, never `.Matches.Count` (`AGENTS.md` §2.4), and must read the copied log, not the live
one. Artifacts go to `_staging/roadmap/w22/gap19/`.

---

## 7. Risks and limits

1. **The synthesised stimulus is not evidence.** `FGNThreatTestAccessor::ReportNoise`
   (`Tests/GNTestAccessors.h:246-253`) bypasses the sense. Any headless test added by this design
   can prove the **plumbing** (fields, counters, log format, promotion reasons), never the
   pipeline.
2. **Rain and puddles move every number.** The park pushes `RainMaskingFactor = 0.75`
   (`GrandpaNightGameMode.cpp:700-703`) and a puddle multiplies by 1.75
   (`GNCharacter.h:1346`). The w92 loudness values (`1.6500`/`0.5500`) are the rain-free ones and
   must not be used as current-tree park values. M0 settles this.
3. **Blueprint overrides are a live hole for the character.** `HearingRange` survives a BP
   override by the BeginPlay re-apply (`GNThreat.cpp:1504-1540`); the loudness multipliers have
   no such defence. I-0 logs what the instance actually uses.
4. **The listener is at the eyes** (`AIPerceptionComponent.cpp:449-458`, `Pawn.cpp:355-358`).
   Every distance in the matrix uses the handler's `ReceiverLocation`; a driver that computes
   from actor origins is measuring a different point.
5. **`SpeedOfSoundSq = 0`** (`BaseGame.ini:212`): there is no travel delay. The w92 "103 ms" and
   "1 ms" latencies are perception-tick latencies, not sound travel.
6. **The sense-subclass route is a trap** (section 4.2): `UpdateSenseID` keys by class FName
   (`AISense.cpp:91-101`) while `ReportNoiseEvent` routes by the base class
   (`AISense_Hearing.h:19`, `AIPerceptionSystem.h:93-102`). A subclass registered through
   `Implementation` silently receives nothing.
7. **`Tag` is passthrough-only in 5.9.** Measured: no `.Tag` consumer in `AIPerceptionComponent`,
   `AIPerceptionSystem` or `AIPerceptionTypes`; it survives into `FAIStimulus::Tag`
   (`AIPerceptionTypes.h:155`) via `AISense_Hearing.cpp:165`. Safe for probe IDs, but do not
   build gameplay on it.
8. **Occlusion changes tracking, not just promotion.** A wall trace that only suppresses
   promotion leaves `LastKnownNoiseLocation` updated through the wall — the exact lie the hide
   spec refuses (`Research/hearing_attenuation_probe_2026-10-06.md` §5.2). If R-B is ruled, drop
   the whole stimulus.
9. **The trace has two easy inversions:** forgetting to ignore the player capsule (every footstep
   becomes occluded) and tracing to the actor origin instead of the eye. Both are silent — they
   produce a plausible inverted table, not an error.
10. **Log volume.** A per-emission line at sprint cadence is ~2-3 lines/s; a 480 s night is
    ~1000 lines, which the project's logs already dwarf. Still, gate I-1/I-2 behind
    `gn.hearing.audit` so shipped Development nights stay readable; I-3/I-4 are always on
    (state transitions are rare).
11. **`HearingMaxAge` (4 s) and `NoiseSilenceWindow` (3 s) overlap.** M7 must distinguish the
    engine expiry event from the state timer; otherwise "silence" is ambiguous between two
    mechanisms.
12. **The probe must not toggle `bChargeOnLoudNoise`** (`GNThreat.h:74-81`). Turning it off
    restores the time-only commit and would invalidate every promotion arm.
13. **Shipping proves nothing about hearing.** Logging is compiled out; use Development.

---

## 8. Claims that must not be quoted until this experiment runs

| Claim / pointer | State | Cite |
|---|---|---|
| "Stalk in a real run is unproven" | **still true**; M5 closes it | `Research/w92_end_of_night_2026-11-05.md:198-202`; `Research/w93_chase_lure_2026-11-05.md:357-359`; `docs/topic/ai-and-npc.md:80-85` |
| "hearing range/attenuation unmeasured" | **still true**; M2/M3/M4 close it | `Research/w93_chase_lure_2026-11-05.md:360-362` |
| "occlusion is the engine's" | **misleading**: the engine has none (`AISense_Hearing.cpp:123-173`); it is the project's to add or refuse | `docs/topic/ai-and-npc.md:84-85`; GAP-19 `docs/ROADMAP.md:682` |
| `docs/topic/ai-and-npc.md:46-49` pointer set (`GNThreat.cpp:1988`/`:1989`, `GNThreat.h:50`/`:66`/`:99`) | **stale at this tree**: handler `:2120`, thresholds `:2152-2154`, header `:56`/`:72`/`:105` | measured this session |
| `docs/topic/known-false-claims.md:1394-1412` §43 pointers (`GNThreat.cpp:1864`, `:1891`, `:1893`, `:1901`; `GNCharacter.cpp:2856`/`:2861`) | **stale**; the *claim* (the gate is real) stands; sites are `GNThreat.cpp:2120`/`:2152-2154`/`:2162` and `GNCharacter.cpp:2957`/`:2962` | measured this session |
| `AGENTS.md` §4 "Stalk / Charge" row's `GNThreat.cpp:1864` and "hearing range/occlusion UNVERIFIED" | pointer stale; the UNVERIFIED half is right | `AGENTS.md` §4 |
| `Research/hearing_attenuation_probe_2026-10-06.md` §1 verdict | **correct for 5.9's sense file** (same 198 lines, same gates), but its project pointers (`GNThreat.cpp:1759`, `:1776-1779`, `:1937-1942`, `GNCharacter.cpp:1693`/`:1698`) are stale | re-read this session |
| The GDD's "40 m walk / 120 m sprint" (`GDD.md:90`) | **not the shipped values.** Shipped dry: 22 m / 66 m at R=4000; rainy: 16.5 m / 49.5 m. The 7273 proposal is documented but deliberately not applied | `GNThreat.h:95-103`; `GNCharacter.cpp:2908-2913` |
| w92's `loudness=1.6500` / `0.5500` as current park behaviour | **do not quote**; they are rain-free values and the current tree composes 0.75 | `GNCharacter.cpp:2433-2436`; M0 |

---

## 9. Definition of done for GAP-19

1. I-0…I-5 landed and compile (one build, `Result: Succeeded`).
2. M0–M7 executed in a Development PIE run with a copied log and a per-arm analyzer verdict;
   M1 green in every run a null is claimed from.
3. The measured model is written into `docs/ROADMAP.md` §6.5 / the P2 AI bullet, replacing "the
   engine's attenuation is unmeasured" with either "measured: binary, no occlusion" (R-A) or
   "project-side trace, measured at N/5 wall samples" (R-B).
4. The stale pointers in section 8 are corrected in their owning files (this lane does not own
   them).
5. If R-B is ruled: the trace lands with `bHearingBlockedByGeometry` default off, the drop
   semantics, the ignored-actor list, and M4 green; if R-A is ruled, no trace code lands and the
   ruling is recorded.

## 10. Sources read this session

Project: `Source/GrandpaNight/GNThreat.{h,cpp}`, `Source/GrandpaNight/Character/GNCharacter.{h,cpp}`,
`Source/GrandpaNight/GrandpaNightGameMode.{h,cpp}`, `Source/GrandpaNight/GNDifficultyProfile.cpp`,
`Source/GrandpaNight/GNVerbDriver.{h,cpp}`, `Source/GrandpaNight/Tests/GNTestAccessors.h`,
`Source/GrandpaNight/Tests/GNThreatPerceptionTests.cpp`, `Source/GrandpaNight/Tests/GNHideThreatTests.cpp`,
`Source/GrandpaNight/Hide/GNHideVolume.h`; `GDD.md`; `docs/ROADMAP.md`; `docs/topic/ai-and-npc.md`;
`docs/topic/known-false-claims.md`; `Research/w92_end_of_night_2026-11-05.md`;
`Research/w93_chase_lure_2026-11-05.md`; `Research/hearing_attenuation_probe_2026-10-06.md`.
Engine (UE 5.9): `AIModule/Private/Perception/AISense_Hearing.cpp`,
`AIModule/Classes/Perception/AISense_Hearing.h`, `AIModule/Classes/Perception/AISenseConfig_Hearing.h`,
`AIModule/Classes/Perception/AISenseConfig.h`, `AIModule/Private/Perception/AISense.cpp`,
`AIModule/Private/Perception/AIPerceptionComponent.cpp`,
`AIModule/Private/Perception/AIPerceptionSystem.cpp`,
`AIModule/Classes/Perception/AIPerceptionSystem.h`,
`AIModule/Classes/Perception/AIPerceptionTypes.h`,
`AIModule/Private/Perception/AIPerceptionTypes.cpp`,
`Engine/Private/Pawn.cpp`, `Engine/Config/BaseGame.ini`.
