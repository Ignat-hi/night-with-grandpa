# Hearing attenuation through geometry — does `UAISense_Hearing` do it, and can the hiding mechanic survive?

**Lane W13-4, READ-ONLY. 2026-10-06.** Owns this file and nothing else.

## 0. The verdict, in five lines

1. **⛔ `UAISense_Hearing` does NOT attenuate through geometry. It never has, in this engine version.** There is no occlusion, no line trace, no falloff curve, and no volume/absorption model anywhere in the sense. The only distance behaviour is a **binary radius cutoff at `HearingRange × Loudness`**, plus a speed-of-sound **delay that is 0 in this project**.
2. **✅ A `ReportNoiseEvent` DOES reach `UAISense_Hearing`, and the path that *would* contain the attenuation logic does run for it.** The brief's hypothesis — "if perception is updated directly rather than through the sense, occlusion never applies" — is **wrong in its mechanism and right in its conclusion.** There is no bypass; the sense really is in the chain. The sense simply has nothing in it to attenuate.
3. **⛔⛔ THE FEATURE COLLAPSES — but not the way the lane was told, and the reason is a defect the spec has not spotted.** `hiding_mechanic_spec_2026-10-06.md:33-34` plans `Hidden` as *geometry (its own occlusion trace) + loudness ladder + proximity gate*. That trace lives in the **hiding predicate, not in the hearing path** — so it can block the proximity kill and gate promotion while **`GNThreat.cpp:1776` keeps writing the player's exact position every step, and `:1942` keeps pathing him straight to it.** The spec's `:573` asks whether the *engine* attenuates; the answer is no, and the consequence is not "stand still" but **a `Hidden` state that reports a falsehood** — the same failure the spec itself correctly refuses at `:60-62` for `AttackDistance`, on the one channel it did not check.
4. **⚠️ CORRECTION, and it was my error.** I first checked `GAMEPLAY_LOOP.md` (1086 lines) and reported that the hiding spec never claims occlusion. **That was the wrong document.** The spec is `Research/hiding_mechanic_spec_2026-10-06.md` — **exactly 635 lines**, matching the brief — and `:573` states my brief's premise almost word for word, already filed as *"the largest open risk in the document"*. `GAMEPLAY_LOOP.md` does specify a *volume + distance + loudness* hiding model (`:570-579`); both documents exist and both are relevant. §6 records the correction rather than quietly dropping it.
5. **⛔ `990` is not a constant in the code** — it is derived, `4000 × 0.2475`, and appears as a literal exactly once in all of `Source/`, in a **comment** (`GameplayParkTests.cpp:417`).

Everything below is measured this session from files on disk. Commands are named so the run can be repeated. Engine source is present at `C:\Users\Ignat\UE5.8\UE_5.8` (§2 confirms).

---

## 1. Q1 — Does `UAISense_Hearing` attenuate through geometry?

### 1.1 No. And the absence is provable by exhaustion, not by inference.

`UAISense_Hearing::Update()` is the **only** function in the sense that ever constructs an `FAIStimulus`. I read the whole file — **198 lines total**, ending at the file's own `}`:

```
$ p = "C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\AIModule\Private\Perception\AISense_Hearing.cpp"
$ L = [System.IO.File]::ReadAllLines($p); $L.Count   # -> 198
```

Inside `Update()` (`:123-173`) there are exactly **four** gates, and I quote each with the line it lives on:

| Line | Gate | Geometry-aware? |
|---|---|---|
| `:147` | `if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness))` → `continue` | **No** — pure distance × loudness |
| `:152` | `else if (Event.MaxRange > 0.f && DistToSoundSquared > FMath::Square(Event.MaxRange * ClampedLoudness))` → `continue` | **No** — and **inactive here**, see §1.4 |
| `:157` | `if (FAISenseAffiliationFilter::ShouldSenseTeam(...) == false)` → `continue` | **No** — team filter |
| `:162` | `const float Delay = FloatCastChecked<float>(FMath::Sqrt(DistToSoundSquared * SpeedOfSoundSqScalar), …)` | **Only a TIMING value**, and it is `0` here — see §1.3 |

And the stimulus itself, `:164-165`:

```cpp
PerceptionSys->RegisterDelayedStimulus(Listener.GetListenerID(), Delay, Event.Instigator
    , FAIStimulus(*this, ClampedLoudness, Event.NoiseLocation, Listener.CachedLocation, FAIStimulus::SensingSucceeded, Event.Tag) );
```

⛔ **`ClampedLoudness` is passed through verbatim.** It is `FMath::Max(0.f, Event.Loudness)` from `:143` and nothing else touches it between the event and the stimulus. **There is no code path by which a wall could change the number the handler receives**, because the number the handler receives *is* the number the player emitted.

**Mechanism, stated exactly as it is:** `UAISense_Hearing` implements **neither occlusion, nor a distance curve, nor a volume/absorption model.** It implements a **loudness-multiplied hard radius** — audible ⇔ `Distance ≤ HearingRange × Loudness` — and nothing else. `GNThreat.h:81-86` already states this correctly and its two citations are the two I independently confirmed as accurate:

> "The engine's model is LINEAR in loudness, not a falloff curve — `AISense_Hearing.cpp:147` … So audible distance is exactly `HearingRange * Loudness`, and a per-event `MaxRange` can only ever narrow it further (it is tested second, in an `else if`)."

### 1.2 The occlusion knob existed once, and Epic deleted it in 5.2. This is the strongest form of the answer.

`UAISenseConfig_Hearing.h:29-35` still declares it, **deprecated and inert**:

```cpp
UE_DEPRECATED(5.2, "LoSHearingRange is deprecated. Use HearingRange instead.")
UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sense", meta = (..., EditCondition = "bUseLoSHearing"))
float LoSHearingRange;

UE_DEPRECATED(5.2, "bUseLoSHearing is deprecated.")
UPROPERTY(EditAnywhere, Category = "Sense", meta = (InlineEditConditionToggle))
uint32 bUseLoSHearing : 1;
```

⛔ **`LoSHearingRange` is read NOWHERE.** Measured across every `.cpp`/`.h` in `Engine\Source\Runtime\AIModule`:

```
LoSHearingRange_total_line_hits=4
```

All four are the two deprecated declarations above (`:29`, `:31`) plus two debug-string lines in `AISense.cpp:271` and `:278` that are a local variable named `LoSHearingRangeColor` — **a cyan `FColor`, not a read of the property.** **Zero functional reads.**

So the answer is not "we forgot to enable it." **The occlusion axis was removed from the modern perception system**, and `HearingRangeSq` — built from `HearingRange` alone at `AISense_Hearing.cpp:41` — is the only range the sense has ever computed since.

### 1.3 The delay is 0 in this project, so even the timing channel is closed.

`AISense_Hearing.h:74-75` declares `UPROPERTY(config) float SpeedOfSoundSq;` with the comment at `:72-73` *"Defaults to 0 to have instant notification."* Two measurements confirm it is 0 here:

- **Zero occurrences in the project's `Config/`** for `SpeedOfSound` / `AISense_Hearing` / `LoSHearing`.
- **Zero occurrences in `Engine\Config\BaseEngine.ini`** for `SpeedOfSound` (`HITS=0`).

The constructor `AISense_Hearing.cpp:54-63` never initialises it, and `:127` guards it: `const float SpeedOfSoundSqScalar = SpeedOfSoundSq > 0.f ? 1.f / SpeedOfSoundSq : 0.f;`. With the config field at 0 this is `0`, so **`Delay` at `:162` is identically 0** and `AIPerceptionSystem.cpp:483` stores `DeliveryTimestamp = CurrentTime + 0`.

**Consequence:** distance has **no effect on this project at all** beyond the `:147` cutoff. A wall between you and Grandpa costs you nothing; being far away costs you nothing until you cross `HearingRange × Loudness`, and then you are dropped instantly with no ramp and no timing tell.

### 1.4 The second cutoff is inactive, because `MaxRange` is never passed.

`:152` only fires `if (Event.MaxRange > 0.f)`. `AISense_Hearing.h:106` gives `MaxRange = 0.f` as the default, and **both** project call sites pass four arguments:

- `GNCharacter.cpp:1693` — `UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);`
- `GNCharacter.cpp:1698` — `UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);`

⛔ So `MaxRange` is 0 on every event the project emits, the `:152` branch is dead, and **`:147` is the only range limit that ever runs.** (`:1643` of `GNCharacter.cpp` already notes this correctly.)

### 1.5 ⓘ The engine DOES model occlusion — in a component this project does not use. This is the finding most likely to be misread as "so it works."

Every occlusion trace in the entire `AIModule` sits in **`PawnSensingComponent`**, a different and legacy component:

`PawnSensingComponent.cpp:425-439`:

```cpp
FVector::FReal const LoudnessAdjustedDistSq = (HearingLocation - NoiseLoc).SizeSquared()/(Loudness*Loudness);
if (LoudnessAdjustedDistSq <= FMath::Square(HearingThreshold))
{
    // Hear even occluded sounds within HearingThreshold
    return true;
}

// check if sound close enough to do LOS check, and LOS hasn't already failed
if (bFailedLOS || (LoudnessAdjustedDistSq > FMath::Square(LOSHearingThreshold)))
{
    return false;
}

// check if sound is occluded
return !Owner->GetWorld()->LineTraceTestByChannel(HearingLocation, NoiseLoc, ECC_Visibility, FCollisionQueryParams(SCENE_QUERY_STAT(CanHear), true, Owner));
```

Its header even advertises the two-axis model — `PawnSensingComponent.h:29` *"Max distance at which a makenoise(1.0) loudness sound can be heard, **regardless of occlusion**"* (`HearingThreshold`) against `:33` *"...**if unoccluded** (LOSHearingThreshold should be > HearingThreshold)"* (`LOSHearingThreshold`).

⛔ **But the project uses none of it.** Measured across all of `Source/`, searching for `PawnSensing` **and** for any subclass of `UAISense_Hearing`:

```
=== any custom UAISense_Hearing subclass / PawnSensingComponent use in project ===
(no output — zero hits, both patterns)
```

So there is no `PawnSensingComponent` on Grandpa and **no project-supplied `UAISense_Hearing` subclass that could reintroduce an occlusion trace.** `AGNThreat` uses the stock `UAISenseConfig_Hearing` created at `GNThreat.cpp:862`, so `Update()` is the engine's own code, unmodified.

**A corollary that matters for any future "just enable it" plan:** `UPawnSensingComponent` is not a drop-in fix. It is a wholly separate sensing stack with its own timers, its own `HearingThreshold`/`SightRadius` and its own `bSeePawns` model — it is not the perception system, and swapping to it would discard `GNThreat`'s whole loudness/threshold design. Adding occlusion to the path the project actually uses means **writing it**, most cheaply as a line trace between the noise location and the listener inside the project's own handler (`GNThreat.cpp:1759`), where the stimulus and the geometry are both in hand. **UNVERIFIED** — no such trace exists in code and I did not build or run anything.

---

## 2. Q2 — Does a `ReportNoiseEvent` reach the sense at all, and does the attenuation path run?

**Yes to both, established from source.** The brief asked for this explicitly rather than by inference, so here is the whole chain, every hop re-derived this session:

| # | Hop | `file:line` |
|---|---|---|
| 1 | Footstep / landing / dying-torch emission | `GNCharacter.cpp:1693`, `GNCharacter.cpp:1698` |
| 2 | `ReportNoiseEvent` builds `FAINoiseEvent`, hands to the perception system | `AISense_Hearing.cpp:80-88` (`:86` `PerceptionSystem->OnEvent(Event);`) |
| 3 | Static `OnEvent` resolves the system | `AIPerceptionSystem.h:119-126` |
| 4 | Member template routes to the sense by `FSenseClass` | `AIPerceptionSystem.h:93-102` |
| 5 | `FSenseClass` *is* `UAISense_Hearing` | `AISense_Hearing.h:19` — `typedef class UAISense_Hearing FSenseClass;` |
| 6 | → `Senses[SenseID]->RegisterEvent(Event)` | `AIPerceptionSystem.h:99` |
| 7 | Queued + immediate update requested | `AISense_Hearing.cpp:175-180` |
| 8 | **⭐ `Update()` runs — the only stimulus factory, the only distance logic** | `AISense_Hearing.cpp:123-173`; gates `:147` `:152` `:157`; stimulus `:164-165` |
| 9 | Queued with the delay | `AIPerceptionSystem.cpp:480-488` |
| 10 | Delivered (delay 0, so this frame) | `AIPerceptionSystem.cpp:490-531`, delivery at `:522` |
| 11 | Landed in the component's pending set | `AIPerceptionComponent.cpp:476-480` |
| 12 | Broadcast on the delegate the project bound | `AIPerceptionComponent.cpp:593` |
| 13 | → the project's handler | `GNThreat.cpp:1759` |
| 14 | Writes the tracking fields | `GNThreat.cpp:1776-1779` |

The step that the brief specifically doubted is **hop 4**, so it is worth quoting in full — `AIPerceptionSystem.h:93-102`:

```cpp
template<typename FEventClass, typename FSenseClass = typename FEventClass::FSenseClass>
void OnEvent(const FEventClass& Event)
{
    const FAISenseID SenseID = UAISense::GetSenseID<FSenseClass>();
    if (Senses.IsValidIndex(SenseID) && Senses[SenseID] != nullptr)
    {
        ((FSenseClass*)Senses[SenseID])->RegisterEvent(Event);
    }
    // otherwise there's no one interested in this event, skip it.
}
```

**So: the sense is in the path, and hop 8 — the attenuation path — does execute for `ReportNoiseEvent`.** The brief's fallback hypothesis is therefore **refuted**: perception is *not* updated directly, and no bypass exists. The conclusion survives on different grounds.

ⓘ **Two corrections to the picture a reader would otherwise carry, both measured here because they change how hop 13 is reached:**

- **`OnPerceptionUpdated` is no longer a virtual on `AAIController`.** A module-wide search for the identifier returns only a one-argument delegate, `AIPerceptionComponent.h:396` (`FPerceptionUpdatedDelegate OnPerceptionUpdated`, declared `:22` with a single `const TArray<AActor*>&` parameter, broadcast `:611`). There is **no `AAIController::OnPerceptionUpdated(AActor*, FAIStimulus)`** to override in 5.8. The project's handler has that signature because it binds the *other* delegate.
- **The project binds `OnTargetPerceptionUpdated`, at `GNThreat.cpp:1391-1393`:**

  ```cpp
  if (!Perception->OnTargetPerceptionUpdated.IsAlreadyBound(this, &AGNThreat::OnPerceptionUpdated))
  {
      Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated);
  }
  ```

  That is `AIPerceptionComponent.h:423`, broadcast at `:593` as `OnTargetPerceptionUpdated.Broadcast(SourceActor, StimulusStore);`. Worth noting that `:492` reads `const bool bBroadcastEveryTargetUpdate = OnTargetPerceptionUpdated.IsBound();` — i.e. **binding this delegate is what makes it fire on every stimulus**, so hop 12 depends on `:1393` having actually run.

---

## 3. Q3 — The decisive measurement

> **Read §4 first.** The decision rule is declared *before* the result, on purpose: a spec must not be re-readable after the fact.

### 3.1 What the probe is actually testing

Not "is `LastKnownNoiseLocation` set" — `GameplayParkTests.cpp:405-427` already pins that arithmetically and honestly ("crouching is not 'silent', it is 'local'"). The probe tests **one** thing: **does interposing `SM_Park_Planter` change anything the handler observes?**

The prediction from §1 is specific and falsifiable: **it will change nothing.** Not the loudness, not the acceptance, not the delay. The only thing that can change the outcome is **distance crossing the `:147` radius**, and the probe holds distance fixed.

### 3.2 The one measurement that matters most, and it is not the planter test

⛔ **Before any of this runs, measure the derived radii once, in a fixture, with no PIE at all.** Every radius in this mechanic is a pure function of two constants, and both are `UPROPERTY`s already reachable from a CDO — `HearingRange` (`GNThreat.h:98`) and the loudness multipliers (`GNCharacter.h:745` `= 3.0f`, `:1079` `= 0.55f`, `:1083` `= 0.45f`, `:1104` `= 0.9f`):

| Emitted noise | Loudness | Audible radius = `HearingRange × Loudness` |
|---|---|---|
| crouch footstep `0.55 × 0.45` | **0.2475** | **990 cm** |
| walk footstep | 0.55 | 2 200 cm |
| landing `LandingNoiseLoudness` | 0.9 | 3 600 cm |
| forced exhale `[PROPOSED]` | 1.0 | 4 000 cm |
| sprint footstep `0.55 × 3.0` | **1.65** | **6 600 cm** |

This is the project's own model and it is already encoded in a test helper — `GameplayFactoryTests.cpp:202` / `GameplayParkTests.cpp:201`, both `static float AudibleRadiusCm(float HearingRange, float Loudness)`, used at `GameplayParkTests.cpp:407`.

⛔ **So `990 cm` — the figure in my brief — is derived, not authored.** It appears as a literal **exactly once in the whole of `Source/`**, and it is in a *comment*: `GameplayParkTests.cpp:417` *"A crouch reaches 990 cm in a park whose short axis is 2570 cm."* The 2570 is likewise derived, from `ParkWallNorthY - ParkWallSouthY` (`GameplayParkTests.cpp:139`, `:136`, `:135` = 1460, −1110). **No constant named 990 exists in shipped code.** Anyone grepping for `990` expecting to find the mechanic will find a test comment and may reasonably conclude the mechanic is absent — which, at the level of *implementation*, is nearly true.

### 3.3 The probe, as one PIE night

**Instrument.** Observe `AGNThreat` from outside via the existing public read seams. `LastKnownNoiseLocation` / `LastNoiseLoudness` / `bHasNoiseLocation` are already readable through the accessor surface that `GNTestAccessors.h:123-157` exists to provide (`:157` is the live `Threat.OnPerceptionUpdated(Source, Stimulus);` drive). ⛔ **I did not confirm a public getter for all three fields by name** — re-derive the exact accessor before wiring the probe; if one is missing, the honest move is to add a getter, not to reach into privates from the test.

**Level:** `L_ParkNight`. ⛔ Per `AGENTS.md` §3 trap 7, `EditorStartupMap` is the park, so this one needs no override — but **assert the map name three independent ways anyway** (the rule exists precisely because scripts have silently measured the wrong level).

**Fixed geometry.** One threat position, one player position, **distance pinned and logged** — call it `D`. Choose `D` = **700 cm**: comfortably inside the 990 cm crouch radius so the crouch *must* be heard if it is heard at all, and well outside any plausible planter-induced delay change. **Log `D` on every sample**; a probe whose distance drifted is a probe that measured its own movement.

**Arms — four, in one night, alternating, not in blocks:**

| Arm | Player | Interposed | Expected loudness | Expected radius | Purpose |
|---|---|---|---|---|---|
| **P** | walk | **nothing** | 0.55 | 2 200 cm | ⭐ **POSITIVE CONTROL — must register** |
| **C1** | crouch | nothing | 0.2475 | 990 cm | test |
| **C2** | crouch | `SM_Park_Planter` | 0.2475 | 990 cm | test |
| **W1** | walk | `SM_Park_Planter` | 0.55 | 2 200 cm | test — the **decisive** arm |

⛔ **The decisive arm is W1, not C2.** The brief nominated the crouch as the subject, and the crouch is the *wrong* arm: it is the case where the most excuse exists for a difference, so a null result there is weakly informative. **W1 is the falsifier.** Walk is well clear of both thresholds (`0.55` vs `StalkHearingThreshold` 0.3 and `ChargeHearingThreshold` 0.75 — `GNThreat.h:51`, `:67`), so it both *registers* and *promotes*, giving three independent observables instead of one: `LastKnownNoiseLocation`, `LastNoiseLoudness`, and `State`. **If occlusion exists anywhere in this path, W1 shows it. If W1 is flat, nothing below it needs running.**

**Per sample, record:** arm · `D` · loudness emitted (from the existing `[GNLog] chase noise gait=… loudness=…` line, `GNCharacter.cpp:1686`) · loudness recorded by the handler · `LastKnownNoiseLocation` · `State` after settle · delay if observable.

**Positive control, and it is not optional.** Arm **P must register before any null is admissible.** Concretely, all must hold or the night is void:

1. `LastKnownNoiseLocation` moved to the player's position, and
2. `LastNoiseLoudness` read `0.5500`, and
3. `State` left `Wander` for `Stalk`.

⛔ **A run reporting "no difference" is a result about the planter only if P registered.** If P did not register, the correct output is `INSTRUMENT FAILED — no conclusion`, and the first thing to suspect is the affiliation gate documented at `GNThreat.cpp:870-913`, which has killed this exact signal once already (all three `DetectionByAffiliation` flags must be set, `:911-913`). **Do not report a null from a night whose control failed. That is trap 5 in `AGENTS.md` wearing a different hat: a green run is a statement about what was found, never about what exists.**

**Negative control for the planter itself.** `SM_Park_Planter` must be verified to actually block the sight-line between the two sample points, or W1's null means "the planter missed". One line trace, logged, at the fixed positions. ⛔ Note `AGENTS.md` §2.5 records `line_trace_single` returning `null` at **0/5** points in this very park, so **the trace result must be shown as a pass count, not a boolean** — a `null` and a `no-hit` look identical in a log and mean opposite things.

---

## 4. Q4 — Decision rule, declared in advance

Written before any run. Three outcomes, no fourth, no reinterpretation.

### ⚠️ **VIABLE-IN-PART — a difference was detected, and §1 must be treated as wrong**
Obstructed and clear arms differ **beyond** the `:147` radius effect, at equal distance.

This **contradicts §1**, which read all 198 lines of the sense. So the priority is **re-deriving §1**, not celebrating the result: a genuine occlusion term would have to live somewhere I did not read (a project subclass — and there is **none**, measured — or an `AudioComponent` → `MakeNoise` route I did not trace). **Do not report "hiding works" on this branch until the mechanism has a `file:line`.** A measured effect with no identified mechanism is exactly the "measured number attached to an unverified claim" shape this lane exists to prevent.

### ✅ **AS SPECIFIED — flat, and it is the predicted outcome**
`LastKnownNoiseLocation`, `LastNoiseLoudness` and `State` are **identical** in C1 vs C2 **and** in P vs W1, within one frame of delivery, at equal distance, **and P registered.**

This confirms §1 exactly, and its consequence is the **COLLAPSED** reading above, applied to the *right* document: the sense contributes no occlusion, so the spec's own trace at `:344-368` carries the entire mechanic — and that trace does not cover the tracking channel (§5). **The correct output of this night is not "hiding works" and not "hiding is impossible". It is: the engine channel is empty, the project channel is load-bearing, and §5 is the defect to fix before building.**

### ⛔ **COLLAPSED — and this is the expected result, and it means the spec must change**
**Either** (a) C2/W1 register **nothing at all** where the control registers normally, **or** (b) `LastNoiseLoudness` differs between obstructed and clear at equal distance.

**Per §1 this is what should happen, and §1 predicts it before the probe runs.** What it licenses is a *precise* statement, not the vague one in the spec:

> `UAISense_Hearing` does not attenuate a `ReportNoiseEvent` through geometry. `Hidden` therefore **cannot** be delivered by the hearing sense. It must be delivered by the project's own trace (spec `:344-368`), and that trace governs only the **predicate** — it does not stop `GNThreat.cpp:1776` writing `LastKnownNoiseLocation`, nor `:1942` pathing to it. **A `Hidden` state with the trace satisfied still yields a moving target.**

⛔ **Before accepting even this, diff the two arms' `D`.** A collapse verdict on a drifted distance is a finding about the probe, not about the sense.

⚠️ If the result is (b) instead, the *speed-of-sound* channel is live, which **contradicts my `HITS=0` measurement in §1.3** — re-run that measurement before believing it, and treat §1.3 as wrong rather than the log.

### ⚠️ **STILL OPEN — the probe did not decide it**
Any of: control P failed to register; distance drifted between arms; the planter trace returned `null` on all 5 points; `State` had not settled at read time. **Report the night as inconclusive and name which condition broke.** Publishing a verdict from a void night is the exact failure this lane exists to prevent.

⛔ **A fourth possibility this lane must name, because it would void the whole probe.** The spec states at `:572` that the existing synthesised-stimulus accessor *"deliberately bypasses `UAISense_Hearing`'s distance and occlusion pipeline"* — verified accurate at `GNTestAccessors.h:131-133`. **A probe built on that accessor cannot measure this question**, because it bypasses the very code §1 is about. The probe must drive the **real** emission path (`GNCharacter.cpp:1693`) in PIE. A probe built on `ReportNoise(…)` would report "no difference" while proving nothing.

---

## 5. Q5 — The unconditional write, and what it does to the hide predicate

### 5.1 The write, re-read this session

`GNThreat.cpp:1766-1788`, inside `if (Stimulus.WasSuccessfullySensed())`:

```cpp
LastKnownNoiseLocation = Stimulus.StimulusLocation;   // :1776
LastNoiseLoudness = Stimulus.Strength;                 // :1777
LastNoiseTime = GetWorld()->GetTimeSeconds();          // :1778
bHasNoiseLocation = true;                              // :1779

const bool bLoudEnoughToCharge = bChargeOnLoudNoise
    && LastNoiseLoudness >= ChargeHearingThreshold;    // :1786-1787
const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;  // :1788
```

⛔ **`LastKnownNoiseLocation` is written at `:1776` — eleven lines before the first gate, and four lines before any threshold is even read.** The gates at `:1787`/`:1788` govern **promotion only**. They are not a filter on tracking. `bHasNoiseLocation` becomes `true` at `:1779` for a crouch.

The source comment at `:1781-1785` is accurate and states the consequence plainly — *"A below-threshold noise still refreshes the tracking above — if he is already Stalk he does hear a crouch and will creep to it — it just does not promote him out of Wander."*

### 5.2 ⛔ THE ACTUAL DEFECT — the spec's own occlusion trace cannot cover this channel

The spec (`hiding_mechanic_spec_2026-10-06.md:33-34`) defines `Hidden` as **geometry + loudness ladder + proximity gate**, and `:344-368` supplies the geometry as **the project's own `LineTraceSingleByChannel` on `ECC_Visibility`**. I verified that trace is not written yet — §7's greps found zero `Hidden`/`HideSpot` implementation.

⛔ **But that trace lives in the hiding *predicate*. The tracking write lives in the *perception handler*. They are different code, and the trace is not in the path of `:1776`.** So the sequence below is uninterrupted by cover:

| Step | Where | What happens |
|---|---|---|
| 1 | `GNCharacter.cpp:1693` | crouch step emits `0.2475` |
| 2 | `AISense_Hearing.cpp:147` | `0.2475 × 4000 = 990 cm` radius — **cover is not a term** |
| 3 | `GNThreat.cpp:1776`–`:1779` | `LastKnownNoiseLocation` + `bHasNoiseLocation = true` — **unconditional, before every gate** |
| 4 | `GNThreat.cpp:1788` | promotion skipped (0.2475 < 0.30) — **the only thing cover currently buys** |
| 5 | `GNThreat.cpp:1937` | `if (bMoveIdle && bHasNoiseLocation)` |
| 6 | `GNThreat.cpp:1942` | `GNProjectMoveDestination(*this, LastKnownNoiseLocation, Destination)` → `MoveToLocation(Destination, StalkAcceptanceRadius)` |

ⓔ **Steps 5-6 are the Stalk arm, and they fire on the crouch.** So: **if he is already `Stalk`, a crouched "hidden" player 990 cm away hands him their position and he creeps to within `StalkAcceptanceRadius = 440.0f` (`GNThreat.h:60`).** The project's own comment says so — `GNThreat.cpp:1781-1785`: *"if he is already Stalk he does hear a crouch and will creep to it — it just does not promote him out of Wander."*

**And that is precisely the falsehood the spec refuses to tolerate one section earlier.** At `:60-62` it states that `DistToPlayer > AttackDistance` is a **necessary** condition of `Hidden` — *"any design that reports 'you are hidden' while he is inside 220 cm is reporting a falsehood the game will punish one frame later"* (`AttackDistance = 220.0f`, `GNThreat.h:102` — verified). ⛔ **The spec reasons correctly about the 220 cm kill and never asks the same question of the 990 cm tracking channel.** A `Hidden` predicate satisfied behind a planter, at 300 cm, with him in `Stalk`, is that same falsehood at a different radius.

ⓔ **Its test list closes the 220 cm case and not this one.** Spec `:455` lists `.Hide.ProximityBeatsOcclusion`, which asserts the predicate *"must contain a `DistToPlayer > AttackDistance` conjunct."* **There is no planned test for `LastKnownNoiseLocation` under cover**, and §1 says the engine will not supply one.

### 5.3 Consequences, in the order they should be decided

1. **The engine channel is empty; the project channel is load-bearing.** Cover must come from the spec's own trace (`:344-368`), which is the right call and reuses two proven in-module idioms (`:349-356`). Nothing here is wasted work — **but it stops being optional**, which is what the spec's `:573` still assumes.
2. **The trace must also gate the tracking write, or the state lies.** Either gate `:1776`/`:1779` on the same conditions as promotion, or add a distinct lower `TrackingHearingThreshold`, or have `Hidden` suppress emission. **⛔ This is a design decision for the owner, not a defect for an agent to patch silently** — it changes what "hears" means for every state, not just hiding.
3. **`300 cm` is inside `990 cm` by 3.3×.** The spec's own breath-hold distance (`GAMEPLAY_LOOP.md:574`, *"`GDD.md:42`'s «3 м», verbatim"*) sits well inside the crouch audible radius. **A player who obeys the breath-hold guidance is, by construction, still being tracked.** Any hide predicate keyed on "inside the volume and he is far" must clear 990 cm to mean anything, and even then per (2) it needs the write gated.
4. **The only lever that shrinks the radius is loudness, and it is expensive.** Radius is strictly `4000 × loudness`. To get under 300 cm a crouch needs `loudness ≤ 0.075`, i.e. **`CrouchedNoiseMultiplier ≤ 0.136`** against today's `0.45` (`GNCharacter.h:1083`) — a 3.3× cut to a tuned value. Real option, not free.
5. **Silence is currently the whole mechanic.** Because the engine attenuates nothing, `Hidden` today reduces to *"emit nothing"* — which is exactly the reduction the brief predicted, arriving by a different route than the brief expected. **The spec's trace is what makes `Hidden` mean more than silence, and §5.2 is what stops that meaning from being cosmetic.**

---

## 6. Stale pointers found — re-derived, not inherited

Per this lane's rule, every pointer in my brief was re-read from disk. Results:

| Claimed | Actual | Verdict |
|---|---|---|
| `GNThreat.cpp:918` `SetDominantSense(Hearing)` | **`:918`** `Perception->SetDominantSense(UAISense_Hearing::StaticClass());` | ✅ |
| `:906-910` sight "deliberately untouched" | **`:906` `:907` `:908` `:909` `:910`** — "SIGHT IS DELIBERATELY UNTOUCHED. GDD.md:74 …" / `UAISenseConfig_Sight` / zero references / hearing only | ✅ |
| `:1776-1779` unconditional write | **`:1776`–`:1779`** | ✅ |
| `:1787` / `:1788` gates | **`:1787`** (Charge) / **`:1788`** (Stalk); Charge's `bChargeOnLoudNoise &&` is at **`:1786`** | ✅ |
| `GNCharacter.cpp:1693` footsteps | **`:1693`** | ✅ |
| `GNCharacter.cpp:1698` "MakeNoiseForAI" | **`:1698`** is the **body**; the function is defined at **`:1696`**. Callers are **`:803`** (jump landing) and **`:1605`** (dying flashlight) | ⚠️ minor mislabel — both sites are the same static call, so the conclusion is unaffected |
| `GNCharacter.cpp:355` velocity > 40 | **`:355`** `if (!bDead && GetVelocity().Size() > 40.0f)` | ✅ |
| `HearingRange 4000`, radius = `4000 × loudness` | `GNThreat.h:98` `= 4000.0f`; `AISense_Hearing.cpp:147` | ✅ |
| ⛔ "his **990 cm** radius" | **not a constant.** Derived `4000 × 0.2475`; the only literal is a *comment* at `GameplayParkTests.cpp:417` | ❌ stale |
| ✅ "**635 lines** of spec" | `Research/hiding_mechanic_spec_2026-10-06.md` is **exactly 635 lines** | ✅ **correct** — and §0.4 records that I first checked the wrong document |
| ⛔ "the spec rests on *an occluded sound is attenuated*" | **TRUE of the 635-line spec.** `hiding_mechanic_spec_2026-10-06.md:33` *"(a real occlusion trace)"*, `:573` states the risk verbatim, `:634-635` names it as *"the unmeasured assumption that `UAISense_Hearing` attenuates a `ReportNoiseEvent` through geometry, which if false collapses this mechanic to 'stand still'"*. ⛔ **But my brief omitted the spec's own mitigation**: `:344-368` authors a project-side occlusion trace, so `Hidden` never depended on the engine's behaviour — only on what the engine *fails* to do (§5.2) | ⚠️ **half true — my error, corrected** |

**Stale pointers found *inside the project*, reported because they are the same failure class.** `GNCharacter.cpp` cites `GNThreat` lines that have all moved:

| Cited at | Says | Actual |
|---|---|---|
| `GNCharacter.cpp:1639` | `GNThreat.cpp:211` | `:1777` |
| `GNCharacter.cpp:1656` | `GNThreat.cpp:689-692` | **`:1776-1779`** |
| `GNCharacter.cpp:1657` | `GNThreat.cpp:699-701` | **`:1786-1788`** |
| `GNCharacter.cpp:1676` | `GNThreat.cpp:700`, `:983` | `:1787`; `:983` **UNVERIFIED** |
| `GNCharacter.cpp:1645` | `GNCharacter.h:97` (`HearingRange`) | `GNThreat.h:98` — wrong file *and* line |
| `GNCharacter.cpp:1649` | `GNThreat.h:90-95` | **`UNVERIFIED`** |
| `GNThreat.h:89-90` | `GNCharacter.h:225` (0.55), `:172` (3.0) | **`GNCharacter.h:1079`**, **`:745`** |
| `GNTestAccessors.h:123` | `GNThreat.cpp:1266` | **`:1759`** |
| `GNVerbDriver.h:16` | `GNThreat.cpp:1393` | **`:1393`** ✅ (this one is correct) |

ⓘ **`GNThreat.h:46-47` is wrong and self-contradicted.** It reads *"crouch 0.2475 is below it and is therefore **genuinely silent**"*. ⛔ That is false, and **the project has already corrected it elsewhere**: `GNCharacter.cpp:1653-1658` says *"the word 'inaudible' that used to sit against crouch here was false, and believed it would misdescribe the stealth contract … a crouch step at 0.2475 is **tracked**"*, and `GameplayParkTests.cpp:414-415` says *"crouching is not 'silent', it is **'local'**"*. **Two files in this repo state the opposite of each other about the same number.** Per `AGENTS.md` §3 trap 8, the fix is to read the comment above the assertion: the majority position, and the one backed by a test, is "local", not "silent".

ⓘ Also stale in `GameplayParkTests.cpp:431-433`: it cites `GNCharacter.h` `WalkSpeed (:693)`, `SprintSpeed (:705)`, `CrouchedNoiseMultiplier (:1058)`. Only the multiplier is cited correctly against the current file's numbering convention (`:1083`); the two speed lines are **UNVERIFIED**.

---

## 7. What this lane did **not** do, and what remains `UNVERIFIED`

**Not done, by rule (read-only lane):** no build, no editor, no PIE run, no config edit, no `Source/` edit. **The §3 probe has not been run — §3 is a design, not a result.** Every figure in this file is either read from source or derived arithmetically from source constants.

`UNVERIFIED`, explicitly:

- **No live PIE evidence for any part of §3.** No arm has been run. The crouch/walk/sprint *emission* values (0.2475 / 0.55 / 1.65) are read from `UPROPERTY` defaults and the multiplication at `GNCharacter.cpp:1664-1666`; their **runtime** values are not confirmed here.
- ⛔ **BP overrides are unverified.** `GNCharacter.h:1076`, `:1079`, `:1083` are C++ defaults. `AGENTS.md` documents that a Blueprint re-initialises components from its archetype after the native constructor — the exact defect recorded at `GNThreat.cpp:855-859` for `InitCapsuleSize`. **If `BP_Character` or `BP_Threat` overrides `HearingRange`, `FootstepNoiseLoudness`, `CrouchedNoiseMultiplier` or `SprintNoiseLoudnessMultiplier`, every radius in §3.2 changes** — and the `HearingRange` re-application defence that `GNThreat.cpp:1358-1373` provides for the *threat* does **not** exist for the *character's* loudness multipliers. **Read the Blueprint values before trusting 990 cm.**
- Whether a crouch actually clears the `> 40.0f` velocity gate. `MaxWalkSpeedCrouched = 110.0f` is written at `GNCharacter.cpp:69`, comfortably above 40 — but `GameplayParkTests.cpp:429-437` records that **there is no crouch-speed `UPROPERTY`**, that 110 is an **engine default**, and that the figure is deliberately not asserted. **A crouched player slower than 40 cm/s would emit no footsteps at all**, which would make crouching trivially silent and invalidate §5 entirely. **UNVERIFIED — cheap to settle, and it should be settled before §5 is acted on.**
- The `OnTargetPerceptionUpdated` binding at `GNThreat.cpp:1393` executing at runtime (`BeginPlay` path not traced this session).
- `GNThreat.cpp:983`, cited by `GNCharacter.cpp:1676` as the Stalk commit.
- Whether `SM_Park_Planter` blocks a sight-line at all, and whether it has collision at the planned sample points. ⛔ Per `AGENTS.md` §4, the 39-slot material repoint ended in `FAIL stage 5 had 3 failures`, and `line_trace_single` is recorded as returning `null` 0/5 in this park. **Assume nothing about the planter's collision until a trace with a shown pass count says otherwise.**
- ⛔ **Whether the occlusion premise exists in a doc I did not read.** I searched `GAMEPLAY_LOOP.md` (1086 lines) and found no sound-occlusion claim, then found and searched the actual spec, `hiding_mechanic_spec_2026-10-06.md` (635 lines), which **does** carry it (`:33`, `:573`, `:634`). I did **not** search `GDD.md`, `README.md`, `CHASE_SPECS.md`, `LEVELS_TOWER_HOMEDAWN_SPEC.md`, or the `docs/topic/` set. If `GDD.md` states an occluded sound is quieter, that is a second statement of the assumption this lane just refuted, and it should be corrected in the same pass as the spec.
- ⛔ **The spec's two reused-idiom citations are unverified by me** — `GNAudioDirector.cpp:1343-1349` (footstep surface probe) and `GNVerbDriver.cpp:1118-1139` (floor probe, with the self-trace guard at `:1124-1127`). The spec's copy of that trace at `:358-368` depends on both being real, and I did not read either. **If the guard at `:1124-1127` is as described — a capsule blocks `ECC_Visibility`, so the pawn must be ignored — the same rule applies to the hiding trace, and the spec's `Query.AddIgnoredActor(this)` at `:360` already handles it.** Verify before copying.
- The spec's `GNThreat.cpp:2141-2151` proximity-kill block and `GNThreat.h:102` (`AttackDistance = 220.0f`) — **I re-derived both and they are ACCURATE**, including the `bCanKillByProximity` arms and `:2149` `SetState(EGNThreatState::Attack)`. Recorded because a document that is right here is worth knowing before its other citations are assumed wrong.
- `GNTestAccessors.h:144` cites `AIPerceptionTypes.h:178` for the protected-`bSuccessfullySensed` fact. **`UNVERIFIED`** — plausible and not load-bearing for this lane, but it is the reason the synthesised accessor takes the 5-arg constructor.

## 8. Net

**The engine cannot attenuate through geometry, and it never could in 5.8.** Proven three independent ways: by exhaustion over `UAISense_Hearing::Update()` — the only stimulus factory in a 198-line file — by `LoSHearingRange` having **zero** functional reads after Epic's `UE_DEPRECATED(5.2)` at `AISenseConfig_Hearing.h:29`, and by `SpeedOfSoundSq` being **0** in both `Config/` and `BaseEngine.ini`, which closes even the timing channel. A `ReportNoiseEvent` *does* traverse the sense — the full 14-hop chain in §2, with `AIPerceptionSystem.h:99` as the load-bearing hop — so the brief's bypass hypothesis is **refuted even though its conclusion holds**.

**The spec was right to flag it, and wrong about the consequence.** `hiding_mechanic_spec_2026-10-06.md:573` asks the right question and `:634-635` names the failure mode. But `:33-34` and `:344-368` already put an occlusion trace on the project's side of the line, so the mechanic was never going to reduce to "stand still" the way `:634` fears. **The real consequence is narrower and worse:** an empty engine channel means the project's trace carries the whole feature alone — and the trace lives in the **predicate**, while the defect in §5.2 lives in the **handler**.

**That defect, stated once.** `GNThreat.cpp:1776` writes `LastKnownNoiseLocation` and `:1779` sets `bHasNoiseLocation` **eleven lines before the first gate**, so a `0.2475` crouch is tracked to **990 cm** with cover contributing nothing; `:1937`–`:1942` then walks him to it, stopping at `StalkAcceptanceRadius = 440`. The spec refuses exactly this class of lie for the 220 cm kill (`:60-62`) and never asks it of the 990 cm channel — and `:455`'s `ProximityBeatsOcclusion` test covers only the kill. **`GAMEPLAY_LOOP.md:574`'s 300 cm breath-hold band sits 3.3× inside the crouch radius, so the behaviour the spec advises is the behaviour that guarantees tracking.**

**Net for the owner, in one line:** the hiding feature is **implementable now** and **was never blocked by the engine** — it is blocked by §5.2, which is a design decision about when "he heard you" should update, not a missing capability.

**⛔ What this lane did not do.** No PIE run, no build, no editor. **§3 is a design, not a result** — the probe has not been executed, and the verdict in §0 is derived from engine source, not measured at runtime. The one thing a reader should take as provisional: §1 describes stock engine behaviour, and it is airtight for the *code*; only a live night can confirm that no Blueprint override on `HearingRange` or the loudness multipliers reshapes the radii in §3.2 (see §7).
