# Hiding spec correction — the hearing channel has no occlusion, and the tracking write is the real defect

**Lane W14-3, 2026-10-06. READ-ONLY correction lane. This file is its only output.**

Target: `Research/hiding_mechanic_spec_2026-10-06.md` (W12-8, **635 lines**).

Every `file:line` below was re-derived **in this session** with
`[System.IO.File]::ReadAllLines` on this machine, or — for engine lines — at the engine
tree this session located on disk. Nothing is inherited. Section 9 lists what I could
**not** verify, and that list is not short.

---

## 0. The verdict in nine lines

1. ✅ **CONFIRMED, and now independently re-derived by me from engine source:
   `UAISense_Hearing` does not attenuate through geometry.** No occlusion, no falloff
   curve, no absorption model. `AISense_Hearing.cpp` is **198 lines**; `Update()`
   (`:123-173`) is the only stimulus factory and has exactly four gates, none of them
   geometry-aware. `:164-165` passes `ClampedLoudness` verbatim. Mechanism: a
   **loudness-multiplied hard radius** — audible ⇔ `Distance ≤ HearingRange × Loudness`.
2. ⛔ **The spec is NOT wrong.** Its occlusion trace, its three states, its transitions and
   its loudness arithmetic **all survive this verdict intact**. Section 2 lists exactly
   what stands, because a correction that lists only refutations misleads.
3. ⛔ **But the spec under-says it, and §6.3 is now the wrong open question.**
   `hiding_mechanic_spec_2026-10-06.md:573` asks *"whether the hearing sense actually
   attenuates through cover in-game"* and calls it *"the largest open risk in the
   document"*, recommending one PIE night to settle it. **That question is answered —
   no** — and a reader who assumes an occlusion channel exists will misread the whole
   document. It has to be stated loudly, at the top, not in the blocked-on-a-frame table.
4. 🚨 **THE LOAD-BEARING DEFECT IS NOT THE ATTENUATION. IT IS `GNThreat.cpp:1776-1779`,
   which writes `LastKnownNoiseLocation` unconditionally, ELEVEN LINES before the first
   gate at `:1787`/`:1788`.** A crouch at **0.2475**, *below* the 0.30 Stalk threshold,
   still hands him your exact position; `:1937`/`:1942` then walk him to it, stopping at
   `StalkAcceptanceRadius` **440 cm**. Section 4 specifies the fix.
5. ⛔ **And there is a SECOND, worse write the spec does not mention at all:
   `GNThreat.cpp:1823-1825`** (`OnPlayerFlashlight`) writes `LastKnownNoiseLocation` and
   `LastNoiseTime` with **no loudness and no distance gate of any kind** — it is a direct
   C++ call, not a `ReportNoiseEvent`. Gating `:1776-1779` alone leaves a channel that
   tracks you **at any distance in the park**. Section 4.4.
6. 🚨 **`GNThreat.h:47` says a crouch is *"genuinely silent"* and this repo refutes it in
   two places.** `GNCharacter.cpp:1982-1985` and a whole named test,
   `NightWithGrandpa.GameplayPark.Acoustics.CrouchIsLocalNotSilent`
   (`GameplayParkTests.cpp:399-463`). **`GNThreat.h:47` is the wrong one.** Section 5.
7. ⚠ **The single largest UNVERIFIED item is `BP_Threat` property overrides**, because
   `AGENTS.md` itself records a Blueprint silently beating a C++ constructor write in this
   exact class. Section 8. I have a **positive** first measurement on it and a stated
   limit on what that measurement proves.
8. 🚨 **TWO findings I was not asked for, both of which relocate work in the spec.**
   ⛔ **The park frame is NOT unsettled** — `_staging\w13_park_census.json` (06.10) has
   334 records with full transforms and AABBs, and it **confirms the PIE pawn is 2 825 cm
   outside the park's own wall ring** (§7.6). ⛔ And **`GAMEPLAY_LOOP.md:574`'s authority
   for the 3 m cover figure is `GDD.md:92`, not the `GDD.md:42` it cites** — `:42` is an
   `AudioMaxChannels` line (§7.7).
9. ⛔ **The engine source tree IS on this machine** — `C:\Users\Ignat\UE5.8\UE_5.8` — so
   `AGENTS.md` §2.4's *"the engine source tree is not on this machine"* is **stale**, and
   every engine citation in this project marked `UNVERIFIED` is now re-derivable (§1.1).
   ✅ And the lesson of §6.5 applies to finding that out too: `C:\Program Files\Epic Games`
   exists, which is presumably why an earlier lane concluded the source was absent — **it
   contains only `FallGuys`.** A directory that exists is not a directory that holds the
   thing.

---

## 1. ✅ THE ATTENUATION VERDICT — confirmed, with receipts I took myself

The sibling lane (`Research/hearing_attenuation_probe_2026-10-06.md`) established this
from engine source. ⛔ **I re-derived every engine line independently**, because
inheriting a pointer is this project's dominant defect class and a pointer I did not
read is a claim with a file attached.

### 1.1 The engine tree is ON THIS MACHINE — `AGENTS.md` §2.4 is stale on this point

`AGENTS.md` §2.4 records, for the navmesh derivation:

> *"UNVERIFIED in this environment: **the engine source tree is not on this machine**, so
> the file/line cannot be re-derived here"*

**That is FALSE as of this session.** The tree is at:

```
C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\AIModule
```

⛔ **`C:\Program Files\Epic Games` exists but contains only `FallGuys`** — which is
presumably why the earlier lane concluded the source was absent. The engine is on `C:`,
just not where one looks for it. **Every engine citation previously marked `UNVERIFIED`
in this project is re-derivable now.** That is a higher-leverage fact than anything in
this document, and it belongs in `AGENTS.md` §2.4 — a file this lane does not own.

### 1.2 `Update()` — 198 lines, four gates, none geometry-aware

`...\Private\Perception\AISense_Hearing.cpp` — measured **`$L.Count` = 198**:

| Line | Gate, as read today | Geometry-aware? |
|---|---|---|
| `:127` | `const float SpeedOfSoundSqScalar = SpeedOfSoundSq > 0.f ? 1.f / SpeedOfSoundSq : 0.f;` | timing only — and **0** here, §1.4 |
| `:143` | `const float ClampedLoudness = FMath::Max(0.f, Event.Loudness);` | **no** — a clamp and nothing else |
| `:147` | `if (DistToSoundSquared > PropDigest.HearingRangeSq * FMath::Square(ClampedLoudness))` | **no** — pure distance × loudness |
| `:152` | `else if (Event.MaxRange > 0.f && DistToSoundSquared > FMath::Square(Event.MaxRange * ClampedLoudness))` | **no** — and **inactive**, §1.3 |
| `:157` | `if (FAISenseAffiliationFilter::ShouldSenseTeam(Listener.TeamIdentifier, Event.TeamIdentifier, …) == false)` | **no** — team filter |
| `:162` | `const float Delay = FloatCastChecked<float>(FMath::Sqrt(DistToSoundSquared * SpeedOfSoundSqScalar), …);` | **only timing**, and 0 |
| `:164-165` | `PerceptionSys->RegisterDelayedStimulus(…, FAIStimulus(*this, ClampedLoudness, Event.NoiseLocation, Listener.CachedLocation, FAIStimulus::SensingSucceeded, Event.Tag));` | — |
| `:173` | closing brace of `Update()` | — |

⛔ **`ClampedLoudness` reaches the handler verbatim.** Between `:143` and `:165` nothing
touches it. **There is no code path by which a wall changes the number the handler
receives**, because the number the handler receives *is* the number the player emitted.

And the range itself is built from `HearingRange` alone:

- `AISense_Hearing.cpp:41` — `HearingRangeSq = FMath::Square(SenseConfig.HearingRange);`

⛔ **No `LoSHearingRange`, no curve, no `bUseLoSHearing` term participates in it.**

### 1.3 The second cutoff is inert: `MaxRange` is never passed

`AISense_Hearing.h:106` — the declaration I read today:

```cpp
static AIMODULE_API void ReportNoiseEvent(UObject* WorldContextObject, FVector NoiseLocation, float Loudness = 1.f, …);
```

⛔ **BOTH project call sites pass four arguments** — verified, and ⛔ **at lines the
sibling lane got wrong** (see §7.2):

- `GNCharacter.cpp:2018` — `UAISense_Hearing::ReportNoiseEvent(GetWorld(), GetActorLocation(), Loudness, this);`
- `GNCharacter.cpp:2023` — `UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);`

So `Event.MaxRange` takes its `0.f` default and `:152` never fires. **There is exactly one
range gate in this project, and it is `:147`.**

### 1.4 The delay is identically 0, so even the timing channel is closed

`AISense_Hearing.h:74-75` — read today:

```cpp
UPROPERTY(config)
float SpeedOfSoundSq;
```

Two measurements, both run by me:

| Scan | Hits |
|---|---|
| `SpeedOfSound` across every file in `E:\GNight\Config\` | **0** |
| `SpeedOfSound` in `Engine\Config\BaseEngine.ini` | **0** |

With the config field at 0, `:127` yields `0`, so `:162`'s `Delay` is **0** and the
stimulus is delivered on the normal tick. **Distance has no effect on this project beyond
the `:147` cutoff** — no ramp, no delay tell, no wall.

### 1.5 The occlusion knob existed once and Epic deleted it

`AISenseConfig_Hearing.h` — **45 lines total**. Read today:

```cpp
26:  UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sense", meta = (UIMin = 0.0, ClampMin = 0.0, Units="Centimeters"))
27:  float HearingRange;
28:
29:  UE_DEPRECATED(5.2, "LoSHearingRange is deprecated. Use HearingRange instead.")
30:  UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sense", meta = (…, EditCondition = "bUseLoSHearing"))
31:  float LoSHearingRange;
32:
33:  UE_DEPRECATED(5.2, "bUseLoSHearing is deprecated.")
34:  UPROPERTY(EditAnywhere, Category = "Sense", meta = (InlineEditConditionToggle))
35:  uint32 bUseLoSHearing : 1;
```

⛔ **Zero functional reads.** Measured across every `.cpp`/`.h` in `Engine\Source\Runtime\AIModule`
— **`TOTAL_LineHITS=4`**, and all four are accounted for:

| Hit | What it is |
|---|---|
| `AISenseConfig_Hearing.h:29` | the `UE_DEPRECATED` string itself |
| `AISenseConfig_Hearing.h:31` | the declaration itself |
| `AISense.cpp:271` | `FColor LoSHearingRangeColor = FColorList::Cyan;` — **a debug `FColor`, not a read of the property** |
| `AISense.cpp:278` | `*LoSHearingRangeColor.ToString(), …` — the print of that same colour |

⛔ **This is the strongest form of the answer, and it is a stronger answer than "it is
off by default":** the occlusion axis was *removed* from the modern perception system.
It is not a switch someone left unset.

### 1.6 There is no bypass — the emission path really does reach the sense

The spec's alternative hypothesis (that `ReportNoiseEvent` might not reach
`UAISense_Hearing`) was **REFUTED**, and I confirmed the mechanism:

- `AIPerceptionSystem.h:99` — `((FSenseClass*)Senses[SenseID])->RegisterEvent(Event);`
  inside the `RegisterNoiseEvent` template — the dispatch.
- `AISense_Hearing.h:19` — `typedef class UAISense_Hearing FSenseClass;` — the sense
  specialises that template, so a hearing event lands on the hearing sense.

⛔ **So the attenuation channel exists and is simply empty.** The sense runs; there is
nothing in it to attenuate.

### 1.7 ✅ In-repo corroboration, before any of this was measured

⛔ **The project already knew the mechanism and wrote it down correctly**, in two places
this lane did not have to create:

- `GNThreat.h:81-86` — *"The engine's model is LINEAR in loudness, not a falloff curve —
  `AISense_Hearing.cpp:147` tests `DistToSoundSquared > HearingRangeSq *
  Square(ClampedLoudness)` … So audible distance is exactly `HearingRange * Loudness`"*
- `GNCharacter.cpp:1966-1969` — *"audible = HearingRange \* Loudness, linear, no ceiling:
  AISense_Hearing.cpp:147. The MaxRange clamp at :152 is INACTIVE here because
  ReportNoiseEvent is called with 4 args above"*

⛔ **Both of those engine citations are correct today** — I checked each against the file.
They were correct while the surrounding `GNThreat.cpp` pointers in the very same comment
block were off by ~1 570 lines (§7.1). A correct sentence and a wrong pointer inside one
comment is the single most dangerous shape in this project, and it recurs here.

---

## 2. ✅ WHAT SURVIVES — ⛔ a correction listing only refutations misleads

This section exists because the brief says so, and because it is right. **The overwhelming
majority of the 635-line spec is unaffected by the attenuation verdict, and none of it
needs re-authoring.**

| Spec section | Verdict | Why the attenuation verdict does not touch it |
|---|---|---|
| §0.1 no sight sense → hiding is not a perception toggle | ✅ **STANDS** | Orthogonal. Measured independently: `GNThreat.cpp:918` `SetDominantSense(UAISense_Hearing::StaticClass())` with *"Sight config intentionally absent"* at `:917`; the three affiliation flags are on `HearingConfig` at `:911-913`; `:906-910` states sight is untouched. |
| §0.2 the 220 cm proximity kill is LOS-blind | ✅ **STANDS, and is now *more* load-bearing** | `GNThreat.cpp:2141-2151` — `bCanKillByProximity` is Wander/Stalk/Charge, and `DistToPlayer <= AttackDistance` (`:2146`) has **no occlusion term**. With no engine occlusion anywhere, `DistToPlayer > 220` is the *only* geometric term in the entire hearing chain. |
| §0.3 position-free design | 🚨 **PREMISE REFUTED — §7.6** | The spec bases this on *"the census records no positions at all"*. ⛔ `_staging\w13_park_census.json` (06.10) has **334 records, all with `loc` + AABBs**, and the frame it implies matches `GameplayParkTests.cpp:142-153` to within one wall thickness. ⛔ **The design being position-free was the right call; the stated reason for it is no longer true, and §6.2's four blocked rows must be re-read.** |
| §1.2 the loudness ladder — **every value** | ✅ **STANDS** | §7.3 re-derives all six: 0.55 / 0.45 / 3.0 / 0.90 / 0.35, and 0.30 / 0.75 / 4000 / 220 / 440 / true. **Every number correct.** Only the `GNCharacter.h` line numbers moved. |
| §1.3 the patience window — 16 s / 14 s / 3 s | ✅ **STANDS** | `GNThreat.cpp:2157` (16 s forget), `:2166` (14 s Stalk cold), `:2172` (3 s). Re-read today; the spec's `:2157-2162`/`:2166-2170`/`:2171-2184` are accurate to within one line. |
| §2 the three states and §2.2 the transitions | ✅ **STANDS** | The `Hidden` predicate is **the game's own trace**, never the engine's — so it is unaffected by the engine having no trace. §4 makes this explicit, because it was implicit before. |
| §3.3 the occlusion trace idiom | ✅ **STANDS, and is the answer** | `GNAudioDirector.cpp:1343-1349` and `GNVerbDriver.cpp:1118-1139` are the two existing `ECC_Visibility` traces, including the mandatory ignore-the-pawn guard. **This is what replaces the engine channel the project does not have.** |
| §3.1 the prop census, §3.2 the geometry contract | ✅ **STANDS** | Level/asset facts; no engine dependency. |
| §4.2 tests 1, 2, 4, 5, 6, 7, 8, 9, 10, 11 | ✅ **STAND** | All Tier-1, all CDO/filesystem. |
| §5 the verb decision A/B, §4.3 its two mandatory test edits | ✅ **STANDS** | Input-layer facts. |
| §6.1 "implementable now" | ✅ **STANDS** | Unchanged. |

⛔ **What does NOT survive — five items, and only five:**

1. **§6.3's last row (`:573`)** — the open question *"whether the hearing sense actually
   attenuates through cover in-game"* is **answered: it does not**, and asking it as an
   open risk now reads as ignorance of engine source rather than caution. §7 of the spec
   must gain this as a **finding**, not lose it.
2. **§6.3's third row (`:572`)** — *"Perception-pipeline proof of hiding"* is listed as
   blocked. ⛔ **That row is now decidable** and Section 6 specifies the probe, including
   the positive control that makes it an instrument rather than a gesture.
3. **§3.4's `LastKnownNoiseLocation` accessor note** — the spec writes
   *"⚠ written `:1776`, read `:2173`, `:2160`"*. ⛔ **Two errors.** There is **no read at
   `:2173`** (that line reads `LastNoiseTime`), and the spec **omits the second write at
   `:1823`** entirely. The full measured consumer map is §4.5.
4. 🚨 **§0.3 and §6.2 — the park frame (§7.6).** ⛔ The premise *"the census records no
   positions"* is refuted by a census on disk that has every position and AABB. ⛔ **Three
   of §6.2's four blocked rows are answerable today.** And the answer surfaces a real level
   defect: the PIE pawn is **2 825 cm north of the ring's outer edge**, i.e. **outside the
   park's own enclosure**.
5. 🚨 **`GAMEPLAY_LOOP.md`'s `GDD.md` receipts (§7.7).** ⛔ `:574` cites `GDD.md:42` for
   the 3 m cover figure; **`GDD.md:42` is an `AudioMaxChannels` line.** The cover design
   is at **`GDD.md:92`**. ⛔ **The 3 m figure survives; its receipts do not** — and §5.3's
   verdict rests on a document whose citation layer is independently unreliable.

---

## 3. WHY THE VERDICT DOES NOT SIMPLY WEAKEN THE SPEC — it relocates the work

⛔ **The honest statement, which the spec does not currently make anywhere:**

> `Hidden` never depended on the engine. The spec's **own** occlusion trace is what makes
> hiding mean anything — and that trace lives in the **hiding predicate**, not in the
> hearing path.

Two consequences a reader will otherwise get backwards:

1. **Cover protects you from the PROXIMITY KILL (220 cm) and from PROMOTION, and from
   nothing else.** With no engine occlusion, a planter between you and Grandpa changes
   exactly one thing: whether `EvaluateHideState()` reports `Hidden`. It does **not**
   change whether he hears your crouch.
2. 🚨 **Therefore the spec is currently describing a mechanic that can report a
   falsehood** — the same failure it correctly refuses at `:60-62` for `AttackDistance`,
   **on the one channel it did not check.** A `Hidden` badge while `GNThreat.cpp:1776`
   is writing your exact position every step and `:1942` is pathing him to it is a
   statement the game is already contradicting. Section 4 is the fix; **the fix belongs in
   `Source/`, ahead of the hiding UI, not after it.**

---

## 4. 🚨 THE FIX SPEC FOR `GNThreat.cpp:1776-1779` — I own no source, so this is a spec

⛔ **Precondition, measured first: the handler's current shape.**

```
1759: void AGNThreat::OnPerceptionUpdated(AActor* Actor, FAIStimulus Stimulus)
1761:   if (!bEnabled || !IsValid(Actor)) return;
1766:   if (Stimulus.WasSuccessfullySensed())
1767:   {
1768-1775:   // 8-line comment; ends "a crouch step (0.2475) was indistinguishable
             //           from a sprint step (1.65)."
1776:       LastKnownNoiseLocation = Stimulus.StimulusLocation;   // <-- UNCONDITIONAL
1777:       LastNoiseLoudness      = Stimulus.Strength;
1778:       LastNoiseTime          = GetWorld()->GetTimeSeconds();
1779:       bHasNoiseLocation      = true;
1786:       const bool bLoudEnoughToCharge = bChargeOnLoudNoise
1787:           && LastNoiseLoudness >= ChargeHearingThreshold;
1788:       const bool bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold;
1790:       if (bLoudEnoughToCharge && (State == Wander || State == Stalk)) SetState(Charge);
1798:       else if (State == Wander && bLoudEnoughToStalk)               SetState(Stalk);
1802:       else if (State == Retreat && StateTimer > RetreatDuration * 0.5f
1804:                && bLoudEnoughToStalk)                              SetState(Stalk);
1808:   }
```

⛔ **The eleven-line distance is `:1776` → `:1787`.** And ⛔ **the comment at `:1781-1785`
is not neutral — it asserts the behaviour as intended:**

> *"A below-threshold noise still refreshes the tracking above - if he is already Stalk he
> does hear a crouch and will creep to it - it just does not promote him out of Wander.
> That is GAMEPLAY_LOOP.md §3.5's table: crouch is heard but not acted on."*

⛔ **That comment must be DELETED, not left.** It is the reason a future reader will treat
the write as load-bearing design and revert the fix. And its own cited authority does not
say what it claims — see §5.3.

### 4.1 The gate order that makes a below-threshold crouch write nothing

**Rule: the four writes move BELOW the gates, and the two gates read
`Stimulus.Strength` directly rather than the member they used to precede.**

```cpp
// GNThreat.cpp — inside OnPerceptionUpdated, replacing :1776-1808 wholesale.
// Single-owner rule: this file is owned by ONE lane; this document owns none of it.

if (Stimulus.WasSuccessfullySensed())
{
    // ...the :1768-1775 comment stays, and its last three lines must be
    // REWRITTEN — see the deletion note above...

    // GATES FIRST. Read Stimulus.Strength, not the member: the member is
    // assigned inside the branches below, so at this point it still holds the
    // PREVIOUS noise's loudness. Reading it here is the same shape of bug the
    // :1772-1775 comment describes, one level down.
    const bool bLoudEnoughToCharge = bChargeOnLoudNoise
        && Stimulus.Strength >= ChargeHearingThreshold;
    const bool bLoudEnoughToStalk = Stimulus.Strength >= StalkHearingThreshold;

    if (bLoudEnoughToCharge)
    {
        LastKnownNoiseLocation = Stimulus.StimulusLocation;
        LastNoiseLoudness      = Stimulus.Strength;
        LastNoiseTime          = GetWorld()->GetTimeSeconds();
        bHasNoiseLocation      = true;

        if (State == EGNThreatState::Wander || State == EGNThreatState::Stalk)
        {
            SetState(EGNThreatState::Charge);
        }
    }
    else if (bLoudEnoughToStalk)
    {
        LastKnownNoiseLocation = Stimulus.StimulusLocation;
        LastNoiseLoudness      = Stimulus.Strength;
        LastNoiseTime          = GetWorld()->GetTimeSeconds();
        bHasNoiseLocation      = true;

        if (State == EGNThreatState::Wander)
        {
            SetState(EGNThreatState::Stalk);
        }
        else if (State == EGNThreatState::Retreat
            && StateTimer > RetreatDuration * 0.5f)
        {
            SetState(EGNThreatState::Stalk);
        }
    }
    // BELOW StalkHearingThreshold: nothing is written and nothing is promoted.
    // A crouch is now silent to him in the only sense that matters. It is still
    // audible to the ENGINE (990 cm) — this changes what he does with it, not
    // whether the sense delivers it.
}
```

**Why this exact shape, and not a smaller one:**

| Requirement | How the shape satisfies it |
|---|---|
| below-Stalk crouch writes nothing | no branch taken; the four writes live **only** inside branches |
| the state machine is bit-for-bit unchanged | the three `SetState` calls keep their exact predicates; the `:1790`/`:1798`/`:1802` chain is flattened into `if/else if` with the same three tests in the same order |
| `bChargeOnLoudNoise == false` still tracks | `bLoudEnoughToCharge` false ⇒ falls to the Stalk branch ⇒ **writes and tracks**, promoting to Stalk only. Matches the documented escape hatch at `GNThreat.h:69-74` |
| no stale-member read | gates read `Stimulus.Strength`; the member is written inside the branch that uses it |
| one owner, one diff | the whole replacement is contiguous `:1776-1808`, so it cannot half-apply |

⛔ **Do NOT "fix" this by clearing instead of gating** (`if (below) bHasNoiseLocation = false;`).
That converts *not heard* into *actively forgot*, which would make a crouch **clear a
tracking he legitimately earned from a walk 2 s earlier** — strictly worse, and it breaks
the `:2166` Stalk-cold timer into a different timer.

### 4.2 🚨 What breaks — measured, not guessed

⛔ **The single most important finding: essentially nothing breaks, and that is the
defect's shape, not its clearance.**

| Consumer | Breaks? | Measured evidence |
|---|---|---|
| `GameplayParkTests.cpp:414-415` | ❌ **the pointer is wrong, and the test does not break** | `:414` is `}` and `:415` is blank — the tail of `FGNParkCrouchIsLocalTest`'s null-guard `return false`. The relevant lines are `:399` (the test name) and `:432-438` (the assertion). That test reads only `Threat->HearingRange`, `GetFootstepNoiseLoudness()`, `GetCrouchedNoiseMultiplier()` and does the radius **arithmetically** (`:416-418`). **It never calls the handler.** It passes unchanged. ⚠ But its name becomes *half* wrong after the fix — "CrouchIsLocal**NotSilent**" must be qualified to "not silent **to the engine**; below Stalk to **him**". §5.2. |
| `GNThreatPerceptionTests.cpp:333` (crouch → Wander) | ✅ **passes** | asserts state only (`:337-341`); the fix writes less, not differently. |
| `GNThreatPerceptionTests.cpp:344` (walk → Stalk) | ✅ **passes** | 0.55 ≥ 0.30 ⇒ the Stalk branch writes and promotes, identically. |
| `GNThreatPerceptionTests.cpp:360` (sprint → Charge) | ✅ **passes** | 1.65 ≥ 0.75 ⇒ the Charge branch, identically. |
| `GNThreatPerceptionTests.cpp:379` (crouch while Charge) | ✅ **passes** | asserts `Charge` at `:383-385`; unaffected. ⛔ **And it is the test that should have caught this defect.** It drives a crouch and looks only at the state. `FGNThreatTestAccessor` exposes **no** way to read the location (§4.6). |
| **every other test in the repo** | ✅ **passes** | ⛔ **Measured: `LastKnownNoiseLocation` and `bHasNoiseLocation` appear ZERO times in any assertion across all 30 files of `Tests/`.** The only two hits are prose comments: `GameplayFactoryTests.cpp:530` and `GameplayParkTests.cpp:658`, both of the form *"Stalk issues `MoveToLocation(LastKnownNoiseLocation, StalkAcceptanceRadius)`"*. |
| `CHASE_1` / `CHASE_2` | ✅ **unaffected by construction** | Both fire on `LandingNoiseLoudness` 0.90 and sprint 1.65 — **both ≥ `StalkHearingThreshold` 0.30**, so both take a writing branch. Separating them from the below-Stalk path is *precisely* what the loudness wire exists to do. ⛔ **This is the fix working as designed: the chases need a last-known location and they still get one.** |
| `GAMEPLAY_LOOP.md:574` / `:570` | 🚨 **does not break today — and that is the point** | ⛔ **The 300 cm breath-hold band is `[PROPOSED]` and `NOT IN CODE`**, stated twice: `:722` (*"Hide (E) … **NOT IN CODE**"*) and `:724` (*"Breath-hold (Space) … **NOT IN CODE**"*). The rule itself is at `:570` (`DistToGrandpa <= 300 cm`); `:574` is its rationale (*"300 cm = GDD.md:42's «3 м», verbatim"*). ⛔ **So the brief's framing needs one word changed: today it does not *guarantee* being tracked — it *will*.** 300 cm sits **3.3× inside** the 990 cm the engine delivers at 0.2475, and **the fix must land before the hide volume does, or the mechanic ships self-defeating.** |
| `GNThreat.cpp:1823-1825` | 🚨 **NOT TOUCHED by this fix, and it is a bigger hole** | §4.4. |

### 4.3 🚨 Behaviour changes a reviewer must sign off on — three, all real

⛔ **A correction that lists no behaviour delta is not a spec. These are the three.**

1. **A crouch no longer refreshes `LastNoiseTime`.** Measured consequence at `:2172`:
   `GetWorld()->GetTimeSeconds() - LastNoiseTime > 3.0f` now becomes true 3 s after the
   last **stalk-worthy** noise, where today a crouching player holds it false
   indefinitely. ⛔ **Intended** — that hold-off *is* the defect. ⚠ **But it widens this
   path:** sprint (Charge) → lose him (Stalk) → crouch ⇒ `:2171-2181` may now commit to
   **Charge** at the last sprint location 3 s later, where today the crouch would have
   pushed that out by another 3 s. **Review this one specifically.**
2. **`bHasNoiseLocation` can now read `false` at `:1937`, so the Stalk creep stops and his
   goal goes stale rather than tracking your crouch position.** ✅ Intended. ⛔ **But the
   fix gates the WRITE; it does not clear the VALUE.** So `LastKnownNoiseLocation` keeps
   the last **stalk-worthy** value. ⛔ **The player-facing consequence: he walks to where
   you *were* and stands there.** That is correct hiding behaviour and should be stated
   in the hiding UI, or the player will read a frozen Grandpa as a bug.
3. 🚨 **`HeuristicLinger` (spec §3.2, **3.0 s**) becomes numerically identical to the
   charge-commit window at `:2172` (also **3.0 s**).** ⛔ A coincidence, and an
   uncomfortable one: `Partial → Hidden` and the Stalk→Charge commit now fire on the
   **same frame**, because both key off the same `LastNoiseTime` with the same 3.0. The
   spec never designed this coupling because it assumed crouch noise refreshed the clock.
   **Give `HeuristicLinger` a distinct value (2.0 s recommended) or state the coupling
   deliberately.**

### 4.4 🚨 The second write the spec never mentions — `GNThreat.cpp:1823-1825`

```cpp
1811: void AGNThreat::OnPlayerFlashlight(bool bOn, FVector PlayerLocation, FVector PlayerForward)
1816:   if (bOn && State == EGNThreatState::Wander && bEnabled)
1823:     LastKnownNoiseLocation = PlayerLocation;
1824:     LastNoiseTime          = GetWorld()->GetTimeSeconds();
1825:     bHasNoiseLocation      = true;
```

⛔ **This is worse than `:1776-1779` on every axis:**

| | `:1776-1779` (the handler) | `:1823-1825` (flashlight) |
|---|---|---|
| passes the sense? | ✅ yes — `ReportNoiseEvent` → `:164` | ❌ **no** — a direct C++ call. It never touches `UAISense_Hearing` at all. |
| distance gate? | ✅ yes — `:147`, 990 cm at 0.2475 | ❌ **NONE.** Any distance in the level. |
| loudness recorded? | ✅ yes | ❌ **no** — `:1821` says so deliberately: *"it deliberately carries no loudness, because it is not a ReportNoiseEvent"*. `LastNoiseLoudness` is left **stale**. |
| gated on `bLoudEnough*`? | ⛔ no — the defect | ❌ never was |

⛔ **So a player hiding behind a planter who toggles the flashlight — a completely
natural action while checking a hiding spot — hands over his exact position from any
distance, and a subsequent fix to `:1776-1779` does nothing about it.** ⛔ **It must be in
scope of the same change**, and the spec's §3.4 accessor list must include it.

🚨 **And it carries a genuine second-order bug, which the fix above makes *more*
reachable.** `:1824` refreshes `LastNoiseTime` but leaves `LastNoiseLoudness` holding an
**older, louder** event; `:2181` then reads that stale value:

```cpp
2181:  && (!bChargeOnLoudNoise || LastNoiseLoudness >= ChargeHearingThreshold))
```

**Reachable path (narrow, and stated as narrow):** sprint at 1.65 while in `Retreat` —
`:1790` does not fire because the state is `Retreat`, and `:1802-1807` promotes to
`Stalk`. Three seconds later the player clicks the flashlight: `:1824` refreshes
`LastNoiseTime`, `LastNoiseLoudness` is still **1.65**, so `:2171-2181` commits to
**`Charge`** — off a flashlight click that carried **no noise whatsoever**, at a location
that click alone would never have been allowed to set. ⚠ **Uniqueness:** `State == Stalk`
at that moment excludes the `:1790` path, and `Attack` is a terminal state, so this is the
only route. ⛔ **Fix alongside:** `:1816` must either record a real loudness or the `:2181`
read must be gated on the time the loudness was written, not the time the location was.

### 4.5 The measured consumer map — every read and write, so the diff can be reviewed

| Symbol | Write | Read |
|---|---|---|
| `bHasNoiseLocation` | **`:1779`** (handler), **`:1825`** (flashlight), `:2161` = `false` (Wander forget) | `:1937` (Stalk creep gate), `:2173` (Stalk→Charge) |
| `LastKnownNoiseLocation` | **`:1776`**, **`:1823`**, `:2160` = `ZeroVector` | `:1942` (Stalk `MoveToLocation`), and **that is all** |
| `LastNoiseLoudness` | **`:1777`** only | `:1787`, `:1788`, `:2181` |
| `LastNoiseTime` | **`:1778`**, **`:1824`** | `:2172` only |

⛔ **Four writes, five reads, twenty-six lines total.** That is the entire blast radius,
and it is why §4.2's "nothing breaks" is a *measurement* and not a shrug.

### 4.6 The accessor the fix requires — and which the test suite lacks today

`GNThreat.h:374-383` are **`private`** (`private:` at `:317`, and the members sit below
it). The only friend is `FGNThreatTestAccessor` (`GNThreat.h:395-409`), and that struct's
entire surface (`GNTestAccessors.h:113-159`) is `UpdateWanderAnimHysteresis` and
`ReportNoise`. ⛔ **There is no way for any test to read `LastKnownNoiseLocation` today.**
That is why `GNThreatPerceptionTests.cpp:379` drives a crouch and sees nothing.

⛔ **So the fix is not reviewable without one addition**, and it is the *same* one the
spec already asks for at §3.4 — `GetLastKnownNoiseLocation()` /
`GetLastNoiseTime()` as public `BlueprintPure` getters. **Two additions, not zero**, and
the spec's §3.4 is right about needing them; it is only wrong that it says they are
sufficient.

---

## 5. 🚨 THE "GENUINELY SILENT" CONTRADICTION — the verdict is unambiguous

### 5.1 The two sides

⛔ **`GNThreat.h:46-47`** — inside the `StalkHearingThreshold` comment:

> *"The three gaits straddle it - crouch 0.2475 is **below it and is therefore genuinely
> silent**, walk 0.55 is above it."*

That phrase is **false**, and it is false in the only sense a player experiences.

⛔ **Side A — `GNCharacter.cpp:1982-1985`**, which contradicts it explicitly and in detail:

> *"the word 'inaudible' that used to sit against crouch here was false … OnPerceptionUpdated
> refreshes LastKnownNoiseLocation for EVERY successfully sensed noise … and only the
> PROMOTION is threshold-gated. So a crouch step at 0.2475 is **tracked** - if he is
> already Stalking he will creep to it - it just does not pull him out of Wander."*

⛔ **Side B — an entire named test**,
`NightWithGrandpa.GameplayPark.Acoustics.CrouchIsLocalNotSilent` (`:400`), whose whole
point is the refutation, at `:422-438`:

> *"GNChaseTests.cpp:44-48 already owns the THRESHOLD half … This test is the LEVEL-RELATIVE
> half, which the threshold test cannot see, and it is the one a level designer needs:
> **crouching is not 'silent', it is 'local'**."*
>
> *"A crouch reaches 990 cm in a park whose short axis is 2570 cm. So 'am I safe if I
> crouch?' has a level-specific answer of NO - he is one corner away."*

and the assertion at `:432-438` is `CrouchRadius > 0.0f && CrouchRadius < ParkShortAxisCm`.

### 5.2 ✅ WHICH IS RIGHT: `GNCharacter.cpp` and the test. `GNThreat.h:47` is wrong.

**Measured basis:** the engine delivers a 0.2475 stimulus to **990 cm**
(`4000 × 0.2475`, and `:147` is a hard cutoff with no wall term), `GNThreat.cpp:1776`
writes the location, `:1937`/`:1942` path him to it at `StalkAcceptanceRadius` **440 cm**.
⛔ **`GNThreat.h:47` describes the promotion gate and then names the gate's domain, which
is the whole error.** Below `StalkHearingThreshold` means *"does not promote him"*, and
`GNThreat.h:47` promotes that to *"silent"* — a two-word overreach that has now been
believed in three files across at least four document generations.

⚠ **And after the §4 fix the phrase becomes *worse*, not better** — see §5.3.

### 5.3 🚨 The fix's own comment citation is ALSO wrong — and it must be deleted, not kept

`GNThreat.cpp:1784-1785` justifies the current unconditional write:

> *"That is **GAMEPLAY_LOOP.md §3.5's table: crouch is heard but not acted on**, walk stalks,
> sprint charges."*

⛔ **I read `GAMEPLAY_LOOP.md`'s §5.3 (`Research\GAMEPLAY_LOOP.md`, 1086 lines) and there
is no table saying that.** What §5.3 actually specifies is the **opposite**: inside a
hide volume, *"he hears you"* at loudness **0.5** — *"just under ChargeHearingThreshold
0.75, over StalkHearingThreshold 0.3 - i.e. **it stalks you**, it does not charge you"* —
plus a forced exhale at **1.0**, which **crosses Charge 0.75 outright** (`:578`, `:579`).

⛔ **So the design document's own hide-volume model is *louder* than the crouch-walk it
would sit beside, and it explicitly *intends* the player to be stalked for breathing.**
The comment at `:1784` cites a table that does not exist to authorise a behaviour the
real document does not describe. **Delete `:1781-1785` as part of the fix** — leaving it
is how this defect gets reverted by the next reader who trusts it.

⚠ **Note the path:** the file is **`Research\GAMEPLAY_LOOP.md`**, not the repo root. The
635-line spec, `GNThreat.cpp:1784` and this brief all cite it as bare `GAMEPLAY_LOOP.md`.

---

## 6. THE PROBE — real emission path only, and the accessor is a trap

### 6.1 ⛔ `GNTestAccessors.h:151` `ReportNoise()` proves NOTHING about the engine

The accessor's own comment is honest, at `:131-136`:

> *"The stimulus is SYNTHESISED … this **bypasses `UAISense_Hearing`'s distance and
> occlusion pipeline** and delivers the handler exactly what the hearing sense would have
> handed it. What it proves is the **LOUDNESS GATE** … and not the perception pipeline."*

⛔ **Read the implementation and the scope is worse than the comment admits.**
`GNTestAccessors.h:151-158`:

```cpp
static void ReportNoise(AGNThreat& Threat, AActor* Source, float Loudness, const FVector& Location)
{
    UAISense_Hearing* const Sense = NewObject<UAISense_Hearing>(GetTransientPackage());
    FAIStimulus Stimulus(*Sense, Loudness, Location, Threat.GetActorLocation(),
        FAIStimulus::SensingSucceeded, NAME_None);
    Threat.OnPerceptionUpdated(Source, Stimulus);
}
```

⛔ **That `UAISense_Hearing` is `NewObject`'d into the transient package and registered
with nothing.** It bypasses the sense, the `:147` radius gate, the `:157` affiliation
gate, the `:162` delay, `RegisterDelayedStimulus`, `AIPerceptionComponent`, the
`StimuliSource` component, and the `OnTargetPerceptionUpdated` delegate. **A probe built
on it cannot observe occlusion, distance, delay, or delivery — and §1 has just shown all
four are exactly the channels in question.** ⛔ Its one legitimate use is unchanged and
already documented: the loudness gate.

### 6.2 The path a real probe must drive — every link, so the review can check it

```
AGNCharacter::Tick                      GNCharacter.cpp:365   GetVelocity().Size() > 40.0f  (the ONLY true silence)
  └─ ::371                              EmitFootstepNoise()          <-- real, not synthesised
       └─ ::1951-1953, ::1989-1991      GaitLoudness / * 3.0 if sprinting
            └─ ::2018                  UAISense_Hearing::ReportNoiseEvent(World, Loc, Loudness, this)
                 └─ AIPerceptionSystem.h:99   ((FSenseClass*)Senses[SenseID])->RegisterEvent(Event)
                      └─ AISense_Hearing.cpp:41    HearingRangeSq = Square(SenseConfig.HearingRange)
                      └─ ::143   ClampedLoudness = Max(0, Event.Loudness)
                      └─ :147  ── THE RADIUS GATE ──   DistSq > HearingRangeSq * Square(Loud)  -> continue
                      └─ :157  affiliation
                      └─ :162  Delay = 0  (SpeedOfSoundSq absent from Config/ AND BaseEngine.ini)
                      └─ :164-165  RegisterDelayedStimulus(..., FAIStimulus(*this, ClampedLoudness, ...))
                           └─ GNThreat.cpp:1393  Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated)
                                └─ GNThreat.cpp:1759  AGNThreat::OnPerceptionUpdated
                                     └─ :1776-1779 / :1823-1825   THE WRITES UNDER TEST
```

⛔ **Step 1 is the one an agent gets wrong.** `AGNCharacter::Tick` is a **`protected`
override** — `GNChaseTests.cpp:29-32` records that calling it directly *"would not
compile"* and that *"Every manual step goes through `FGNCharacterTestAccessor::Tick`
instead."* ⛔ **Use that accessor; do not hand-roll a velocity write.** A probe that
teleports velocity and calls `EmitFootstepNoise()` skips the `:365` gate that is the
*only* true silence in the game, and would let a "silent while still" claim pass on a rig
that cannot express stillness.

### 6.3 The three assertions, and the positive control is mandatory

⛔ **A probe without a positive control proves nothing** — the exact discipline of
`AGENTS.md` §2.4 (*"Never report a zero without proving the instrument"*), applied to a
moving target instead of a file. **All three rows must pass in one run.**

| # | Rig | Assertion | What it alone proves |
|---|---|---|---|
| **P** ⛔ **CONTROL** | real pawn, **walk** (0.55), **no wall**, `LastKnownNoiseLocation` clear, **at 2 000 cm** | ⛔ **MUST MOVE.** 2000 ≤ `4000 × 0.55` = 2200, so `:147` must pass it through. | ⛔ **That the whole engine chain is live.** If P fails, rows N and F are uninformative and the run is void — **this is the row that licenses every other number in the document.** |
| **N** | same rig, **crouch** (0.2475), no wall, at **500 cm** | after the §4 fix, ⛔ **MUST NOT MOVE**; state unchanged. Before the fix it **does** move — so **this row is red on the shipped code and green only after the fix.** | The gate. Tier-2, needs a real world. |
| **F** | same rig, **crouch** (0.2475), no wall, at **2 000 cm** | ⛔ **MUST NOT ARRIVE AT ALL** — beyond `4000 × 0.2475` = **990**, so `:147` drops it and `:1759` never runs. Log `WasSuccessfullySensed == false`. | ⛔ **That `:147` is the radius and that the engine delivers at all.** This is the row that makes "990 cm" a *measured* number instead of an arithmetic one. |

⛔ **What the probe cannot settle, stated so nobody claims it later:** §1 has already
answered occlusion **from engine source**, and F confirms the radius **at runtime**. What
remains `UNVERIFIED` is only whether a *specific level's* props stand where the design
thinks they do — which is the park frame, and it is blocked on an editor-lane census, not
on hearing.

### 6.4 Tier and cost

**Tier-2 / PIE.** It needs a real `UWorld` (`:2172`'s `GetWorld()->GetTimeSeconds()` and
`LastNoiseTime` come from it — `GNThreatPerceptionTests.cpp:305-308` shows what happens
without one), a real `AIPerceptionComponent` with the sense registered (`GNThreat.cpp:915`
/ `:918` / `:920` already do this in the constructor, so a spawned `AGNThreat` suffices),
and **ticks pumped** so `RegisterDelayedStimulus`'s delivery is consumed. ⛔ Per
**`GNFearToolsTests.cpp:1536-1541`** (measured today — note the **"e"** in `GNFear`), Tier-2
tests are *"the ones that silently do not run headless"* — **so P/N/F must be counted in
the `-nullrhi` run too, and if they are absent from it, the count is a statement about the
tests that were *found*, never about the tests that exist** (`AGENTS.md` §3 trap 5).

### 6.5 ⛔ I made this lane's own defect class TWICE in one session, and both times the tools agreed with me

I hand-typed `GNFarToolsTests.cpp` into four verification commands. ⛔ **The real file is
`GNFearToolsTests.cpp`** — `47 4E 46 65 61 72 54 6F 6F 6C 73` spells `GN**Fear**Tools`.
`Test-Path`, `FileInfo.Exists`, `File.OpenRead` and `StreamReader` all returned *"could not
find file"*, and I had already drafted a finding saying **a concurrent lane had deleted the
most load-bearing test file in the project.** ⛔ **That finding would have been entirely
false, and every one of its four "confirmations" was a symptom of my one wrong character.**
`Get-ChildItem` had listed the correct name all along; I did not read the listing I had
already taken.

**And then I made it again, twenty minutes later, in the same document.** I ran
`git ls-files -- Source/GrandpaNight/Tests/ | Select-String "Far"` and read its empty output
as *"the file is not tracked"*. ⛔ **It is tracked, with three commits**, the newest being
`8479b1c` *"Bind peek to Q, and add the test whose absence let it stay unbound for six
days"* — which is precisely the file. A later query with `-SimpleMatch "ear"` matched it in
one try. ⛔ **So a filter I did not verify produced a confident negative, and I nearly
published a "recoverable only from this working tree" warning about a file that has been in
git since Wave 2.**

⛔ **This is §7's mechanism, run twice in opposite directions, and it is the strongest
argument in this document for its own thesis:**

| Attempt | What I did wrong | What "confirmed" it | Reality |
|---|---|---|---|
| 1 | retyped `GNFear…` as `GNFar…` | **four** independent .NET APIs | tracked, 3 commits, never deleted |
| 2 | trusted an unverified `Select-String` filter's empty result | the empty output itself | tracked, 3 commits |

⛔ **The rule this session actually applied, and it should be a standing one: never publish
a negative that rests on a string I typed.** Copy paths out of the listing; and **every zero
gets a positive control on the same instrument** — which is exactly the discipline §8.3
applies to the `BP_Threat` byte-scan, and which I applied there and skipped here. ✅ **The
one place I did apply it, it worked: the `BP_Threat` scan's control found
`CapsuleComponent`/`CharacterMovement`/`SkeletalMesh` and made the eight zeros readable.**

✅ **And the good news that survives all of this:** `NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey`
is at `GNFearToolsTests.cpp:1551` in a file of **1 697 lines**, **tracked, newest commit
`8479b1c`**. ⛔ `AGENTS.md` §3 trap 5's *"proven load-bearing"* claim is safe, and its
`:1667-1668` `TestEqual(…, NumMapped, 9)` — the hard-coded action count the 635-line spec's
§4.3 says a tenth verb would break — is verified present today.

---

## 7. THE STALE POINTERS — all nine confirmed stale, and the brief's own list is wrong too

### 7.1 The nine, each re-derived

| # | Claimed pointer | What is **actually** at that line today | Correct pointer |
|---|---|---|---|
| 1 | `GNCharacter.cpp:1639` | `if (Normalized <= 0.0f)` — inside `ComputeBatteryBand` (`:1629-1652`). **Not noise-related at all.** | no noise site; `EmitFootstepNoise` is `:1949` |
| 2 | `GNCharacter.cpp:1645` | `return EGNBatteryBand::Critical;` — same battery function | same |
| 3 | `GNCharacter.cpp:1656` | `if (!FMath::IsFinite(BaseIntensity) \|\| BaseIntensity <= 0.0f)` — the null-guard of `ComputeFlashlightIntensity` (`:1654-1687`) | same |
| 4 | `GNCharacter.cpp:1657` | `{` — the opening brace of that same guard | same |
| 5 | `GNCharacter.cpp:1676` | a *comment* line: `writing \`2.0f * PI\` would be a compile error rather than a style note.` | same |
| 6 | `GNThreat.h:89-90` | cites `GNCharacter.h:225` and `GNCharacter.h:172`. `GNCharacter.h:225` = *"it recovers past BatteryRearmFraction"* (a **battery** comment). `GNCharacter.h:172` = `float GetFlashlightRange() const` — ⚠ **especially misleading, it reads like a noise getter and is a flashlight one.** | **`GNCharacter.h:1196`** (`FootstepNoiseLoudness = 0.55f`) and **`:862`** (`SprintNoiseLoudnessMultiplier = 3.0f`) |
| 7 | `GNTestAccessors.h:123` | reads *"WHY THIS EXISTS. OnPerceptionUpdated (**GNThreat.cpp:1266**) is where every escalation in the game happens"* | **`:1759`** |
| 8 | `GNThreat.cpp:1393` | ⚠ **the brief's framing needs correcting.** `:1393` reads `Perception->**OnTargetPerceptionUpdated**.AddDynamic(this, &**AGNThreat::OnPerceptionUpdated**);` — the line contains **both** names: the *delegate* on the left, the *handler* as the payload. So `:1393` is a legitimate pointer to the **binding site**; what is wrong is citing it as where the *promotions* happen. | handler **`:1759`**; bindings **`:1391`** and **`:1393`**; promotions **`:1790-1807`**; the `IsAlreadyBound` guard **`:1391`** |
| 9 | `GNCharacter.cpp:1653-1658` (the "genuinely silent" pointer) | the **declaration line and null-guard of `ComputeFlashlightIntensity`** — **not a noise emitter.** | **`GNCharacter.cpp:1982-1985`** (Side A) and **`GameplayParkTests.cpp:422-438`** (Side B) |

⛔ **Items 1–5 and 9 are all one failure: the brief's `GNCharacter.cpp` pointers were taken
from a region of the file that is not about noise.** They cluster in `:1629-1687`, which
is battery and flashlight code. ⛔ **`GNCharacter.cpp` is 2 085 lines**, not the 1 760 that
`AGENTS.md` §4 states and not the 1 760 the 635-line spec §7 states. **Three documents,
one wrong file length.** Any pointer into this file inherited from before the file grew
past ~1 700 is suspect by default.

### 7.2 And the sibling lane repeats the same drift on the very pointers it measured

⛔ `Research/hearing_attenuation_probe_2026-10-06.md:89-90` cites the two emission sites
as **`GNCharacter.cpp:1693`** and **`:1698`**. **Measured today: `:2018` and `:2023`.**

⛔ **This is the FOURTH generation of drift on this exact pair, and the sequence is the
finding:**

| Generation | Pointer | Source |
|---|---|---|
| 1 | `:1620` / `:1625` | `AGENTS.md` §4, 2026-09-29 |
| 2 | `:1693` / `:1698` | `AGENTS.md` 4th truth pass, 2026-10-05 — *"the counts were all correct, only the lines were wrong"* |
| 3 | `:1693` / `:1698` | `hiding_mechanic_spec_2026-10-06.md` §7 — copied forward **without re-reading**, despite that spec opening with *"Every `file:line` below was re-derived **in the authoring session**"* |
| 4 | **`:2018` / `:2023`** | **measured in this session** |

⛔ **Generation 3 is the instructive one: a document that promises to re-derive everything
inherited the two numbers anyway.** A promise in a preamble is not a receipt. The *count*
(2 sites) was correct through all four — which is why it survived.

### 7.3 What survives, and what does not — the spec's own correction table

⛔ **Every `GNThreat.h` pointer in the 635-line spec is CORRECT.** All six, verified today:
`:51` (0.30), `:67` (0.75), `:76` (true), `:98` (4000), `:102` (220), `:60` (440). The
spec's §7 "✅" marks on those were earned.

⛔ **Every `GNCharacter.h` pointer in its §1.2 loudness table is WRONG, and every value is
right.** ⛔ **This is the drift's exact shape: the numbers never moved, the pointers did.**

| Quantity | Value | Spec's pointer | **Measured** |
|---|---|---|---|
| `FootstepNoiseLoudness` | **0.55** | `:1079` | **`:1196`** |
| `CrouchedNoiseMultiplier` | **0.45** | `:1083` | **`:1200`** |
| `SprintNoiseLoudnessMultiplier` | **3.0** | `:745` | **`:862`** |
| `LandingNoiseLoudness` | **0.90** | `:1104` | **`:1221`** |
| `DyingFlashlightNoiseLoudness` | **0.35** | `:703` | **`:820`** |
| `GetGaitNoiseLoudness` impl | — | `GNCharacter.cpp:1202-1217` | **`:1527-1542`** |
| `EmitFootstepNoise` | — | `:1624` | **`:1949`** |
| velocity gate `> 40.0f` | — | `:355` | **`:365`** |
| `EmitFootstepNoise()` call | — | `:361` | **`:371`** |
| `ReportNoiseEvent` sites | 2 ✅ | `:1693` / `:1698` | **`:2018` / `:2023`** |
| file length | — | *"GNCharacter.cpp 1760, GNCharacter.h 1120"* | **2085 / 1325** |

### 7.4 Additional stale pointers in source comments — not in either lane's list

Found while verifying; **all are in files no lane currently owns**, so they are reported
here and not fixed:

| File:line | Claims | Actual |
|---|---|---|
| `GNCharacter.cpp:1964-1965` | `GNThreat.cpp:211`, `:221/222/238/504` | `:1777`; `:1786-1807` — **~1 570 lines off** |
| `GNCharacter.cpp:1982` | `GNThreat.cpp:689-692` and `:699-701` | **`:1776-1779`** and **`:1787-1788`** — the **same two facts**, fourth generation |
| `GNCharacter.cpp:2001-2002` | `GNThreat.cpp:700` and `:983` | `:1790-1807`; `:2171-2185` |
| `GNTestAccessors.h:150` | *"which is exactly the 'successfully sensed' the handler gates on first at **:1273**"* | **`:1766`** |
| `GNVerbDriver.h:12` | `GNCharacter.cpp:308` | **`:365`** |
| `GNVerbDriver.h:14-15` | `GNCharacter.cpp:310-311`, `:1646` | **`:368`**, **`:2018`** |
| `GNVerbDriver.h:36-37` | `GNCharacter.cpp:1651` (twice) | **`:813`** and **`:1930`** |
| `GNVerbDriver.h:16-19` | `GNThreat.cpp:1393`; gates `:1420-1421`/`:1422` | `:1393` ✅ (binding); gates **`:1787`/`:1788`** |
| `GameplayParkTests.cpp:422` | `GNChaseTests.cpp:44-48` | **`:46-50`** (`:44` is *"see 8 and 9 below…"*) |
| `GameplayParkTests.cpp:443` | `GNCharacter.h` `WalkSpeed :693`, `SprintSpeed :705`, `CrouchedNoiseMultiplier :1058` | `CrouchedNoiseMultiplier` is **`:1200`** |
| `GAMEPLAY_LOOP.md:106` | `GNCharacter.h:229`, `:172`; `GNThreat.cpp:236-239`, `:392-398`, `:368-373`, `:350-355`, `:341-349` | **all stale** (the threat ones are ~1 500 off) |
| `GAMEPLAY_LOOP.md:588` | `GNCharacter.h:87-88`, `GNCharacter.cpp:316-325` | **unverified by me** — not measured, listed so it is not assumed |

### 7.5 ✅ `AAIController::OnPerceptionUpdated` — confirmed absent, and the repo already agrees

⛔ **`AAIController.h` in this engine tree contains ZERO occurrences of
`OnPerceptionUpdated`** — measured today. The modern delegate is
`UAIPerceptionComponent::OnTargetPerceptionUpdated`.

⛔ **And the repo has never used the old one:** every `AAIController` reference across
`Source/` (12 hits) is either `::MoveToLocation` (`GNThreat.cpp:268`, `:448-449`,
`:1432`, `:1846`), `::StaticClass()` (`:972`), or prose. ⛔ **Zero
`AAIController::OnPerceptionUpdated`.** So no source change is implied — but **every
document that names it should stop**, and `hiding_mechanic_spec_2026-10-06.md`'s
`GNTestAccessors.h` / `GNVerbDriver.h` citations inherit the mistake through them.

### 7.6 🚨 THE PARK-FRAME PREMISE IS REFUTED — a census with positions already exists

⛔ **The brief did not ask me to check this, and neither did the spec. I checked because
§9 needed a number, and the number was wrong. Two of the spec's four §6.2 "blocked" rows
rest on a premise that is no longer true.**

The spec's §0.3 says:

> *"`_staging/park_census.json` records no positions at all. Every `loc` and `scale` field
> is an empty array … So the geometry contract below is built on the census's actual
> product rather than working around a gap in it."*

**Measured, this session, two files:**

| File | Bytes | mtime | records | **empty `loc`** | **populated `loc`** |
|---|---|---|---|---|---|
| `_staging\park_census.json` | 23 617 | **01.10 18:08** | **164** | **164** | 0 |
| `_staging\w13_park_census.json` | 171 644 | **06.10 11:08** | 334 | **0** | **334** |

⛔ **`park_census.json` contains 164 records, not the 314 the spec quotes** — and
`w13_park_census.json` carries `actor_count: 314`, 334 records, and **every one of them with
`loc`, `rot`, `bounds_origin`, `bounds_extent`, `aabb_min` and `aabb_max` filled in.** So
⛔ **the spec read "314" from one file and "no positions" from the other, and both halves
are individually true and jointly false.**

⛔ **`w13_park_census.json` also carries the three-way map assertion `AGENTS.md` §3 trap 7
demands** — `map_requested`, `assert_1_loaded_world_name` and `assert_2_editor_world_name`
all resolve to **`L_ParkNight`**. ⛔ **This is not a stale artefact that happens to have
positions; it is a properly asserted census, taken today.**

**And it settles the frame the spec called unsettled.** From the **34** `ParkWall_*` records:

```
RING outer AABB   x = -1846 .. 1846   (3692 cm)
                  y = -1224.7 .. 1574.7  (2799.4 cm)
                  z_max = 220
```

Cross-checked against the constants the code already trusts
(`GameplayParkTests.cpp:142-153`), and ⛔ **the two sources agree to within one wall
thickness**, which is the test:

| | code constant | measured AABB (outer) | relation |
|---|---|---|---|
| `ParkWallNorthY` `:147` | **1460** | 1574.7 | inner face; centreline 1500, half-thickness 40 ⇒ inner ≈ 1535…**1460** ✓ |
| `ParkWallSouthY` `:146` | **−1110** | −1224.7 | same 40 cm half-thickness ✓ |
| `ParkWallWestX` `:142` | **−1760** | −1846 | same ✓ |
| `ParkWallEastX` `:143` | **1760** | 1846 | same ✓ |
| `ParkShortAxisCm` `:150` = `1460 − (−1110)` | **2570** | 2799.4 outer | **✓ the spec's "2570 cm" is arithmetically correct** |

⛔ **So the ring is real, rectangular, ~3.7 × 2.8 m-per-100, and 220 cm tall — and the
spec's `HideSpotMaxTopCm = 200.0f` (§3.2) excludes it by 20 cm.** Nothing changes today
(`SM_ParkWall` is not in `HideSpotMeshes`), but a lane that later adds the ring as cover
will find its own validity predicate rejects it. Worth knowing before that lane exists.

🚨 **And the one finding that IS a level defect, not a hiding-spec defect:** the ring's
outer north edge is **y = 1574.7**, and the PIE pawn sits at **y = 4400** (`AGENTS.md` §4's
`player=(-2500,4400,100)`). ⛔ **That is 2 825 cm north of the enclosure — the pawn spawns
OUTSIDE the park's own wall ring.** The spec §0.3 listed this as one of *"three mutually
inconsistent accounts"* and refused to settle it; ⛔ **the census settles the direction, and
it is the direction nobody wanted.** Either the `PlayerStart` sits outside the play space,
or it was moved after the ring was built. ⛔ **I own no level and no source, so this is
reported, not fixed** — but it is a real `PlayerStart`/enclosure contradiction and it
belongs to whoever owns `L_ParkNight`.

⛔ **Net effect on the spec's §6.2:** of its four "blocked on the park frame" rows, **three
are now answerable from a file on disk** (how many spots, whether the ring is in play
space, which prop is first) and the fourth (`SM_Park_Bin` / `SM_Park_Boulder` placement) was
always an editor decision rather than a frame question. ⛔ **§6.2 should be re-read, not
trusted.**

### 7.7 ⛔ `GAMEPLAY_LOOP.md`'s `GDD.md` citations point at a document that no longer says it

⛔ **`E:\GNight\GDD.md` is 233 lines, 44 927 B, mtime 01.10.2026 13:44:07 — and it appears
to have been REWRITTEN around audio.** Measured today:

| Citation | What `GDD.md` actually holds at that line |
|---|---|
| `GAMEPLAY_LOOP.md:574` → *"`GDD.md:42`'s «3 м», verbatim"* | **`:42` = `SPEAKER_Count = 8` / `AudioMaxChannels=8`** — an **audio** line |
| `GAMEPLAY_LOOP.md:573` → `GDD.md:27` for the park's hide names | **`:27` = a line about `AwardNightSurvived()`** and a score |
| `GAMEPLAY_LOOP.md:513-514`, `:518` → `GDD.md:42` for cover/breath | same audio line |
| `GAMEPLAY_LOOP.md:430-434` → `GDD.md:47` for the crouch multiply | **`:47` = a VoxCPM2 licence line** |

⛔ **The design text those citations quote is at `GDD.md:92`**, which I read today and which
*does* say it: *"**Укрытие (E):** кусты/шкаф/под столом … если он ближе чем **3 м**"* —
cover, bushes/locker/under a table, audible within 3 m. ⛔ **That is the authority
`GAMEPLAY_LOOP.md:574` means to invoke, and it is at `:92`, not `:42`.**

⛔ **This is the same class as §7.6: a correct claim pointing at the wrong line of a file
that has since been rewritten.** It matters here beyond bookkeeping — §5.3's verdict rests
on `GAMEPLAY_LOOP.md` §5.3 not saying what `GNThreat.cpp:1784` claims, and **the
`GAMEPLAY_LOOP.md` → `GDD.md` citation layer beneath it is independently unreliable.** The
3 m figure survives; its receipts do not.

---

## 8. ⚠ TOP UNVERIFIED ITEM — `BP_Threat` overrides, and what would reshape every number

⛔ **This is item 6 of the brief and it is correctly ranked first**, because it is the one
that can invalidate §4, §6 and the whole loudness ladder at once.

### 8.1 The structural exposure — every tunable is `EditAnywhere` on the actor

All six, verified today, all in `GNThreat.h`'s **`public`** section (`public:` at `:28`):

| Property | `UPROPERTY` line | Value line |
|---|---|---|
| `StalkHearingThreshold` | `:50` | `:51` |
| `StalkAcceptanceRadius` | `:59` | `:60` |
| `ChargeHearingThreshold` | `:66` | `:67` |
| `bChargeOnLoudNoise` | `:75` | `:76` |
| `HearingRange` | `:97` | `:98` |
| `AttackDistance` | `:101` | `:102` |

⛔ **Every one is `UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")`, i.e.
Blueprint-overridable per `BP_Threat` instance, and the C++ in-class initialiser is only a
default.** If `BP_Threat` overrides `HearingRange`, **every audible radius in this document
— 990, 2200, 3600, 6600 cm — scales, and `GNThreat.h:97-98`'s own note that *"Raising it
changes L_ParkNight's feel by +82 %"* becomes the live value instead of the proposal.**

### 8.2 The precedent is already in this file, and it was MEASURED

`GNThreat.cpp:854-859`, on the face-yaw compensation:

> *"That used to be [in the constructor], and that was the defect: **a Blueprint instance
> re-initialises its components from the Blueprint archetype after the native constructor
> runs, so this write was discarded on `BP_Threat_C` — measured 180.0 on the Blueprint
> instance against 90.0 on a bare `AGNThreat`.** It is applied in BeginPlay instead."*

⛔ **So this project has already been bitten by exactly this, on this exact class, on this
exact actor — and the failure was silent.** ⚠ **And it is structurally *worse* for the six
hearing tunables than for a component transform: a BP child serializes only properties
that **differ from the parent CDO**, so an override is a deliberate designer edit that
leaves no trace in the C++ at all.**

### 8.3 ✅ My measurement — positive, with the instrument proven

`Content\GN_Character\BP_Threat.uasset` — **77 735 B**, mtime **30.09.2026 11:39:56**.
ASCII byte-scan of the whole package (`[System.Text.Encoding]::Latin1`, regex over the
decoded string):

| Name | Hits |
|---|---|
| `HearingRange` | **0** |
| `StalkHearingThreshold` | **0** |
| `ChargeHearingThreshold` | **0** |
| `StalkAcceptanceRadius` | **0** |
| `AttackDistance` | **0** |
| `bChargeOnLoudNoise` | **0** |
| `WanderRadius` | **0** |
| `FlashlightLethalRange` | **0** |

⛔ **A zero is worthless unproven** (`AGENTS.md` §2.4). ⛔ **So here is the control, run on
the same file with the same technique:**

| Control name | Hits | Why it proves the scan works |
|---|---|---|
| `GN_Grandpa` | **8** | the mesh asset this actor carries |
| `GNThreat` | **20** | its own parent class |
| `Blueprint` | **26** | BP-generated properties |
| `DefaultSceneRoot` | **3** | an inherited component name |
| `CharacterMovement` | **2** | an inherited component name — **the same category as a C++ default** |
| `SkeletalMesh` | **2** | inherited |
| `CapsuleComponent` | **1** | inherited, and the subject of the `:854-859` defect |

Plus: package magic **`C1 83 2A 9E`** (a real UE package), and the decoded string contains
NUL runs, so the file is binary and the scan is reading real structure rather than
coincidentally matching text.

⛔ **The control is the point: `CapsuleComponent`, `CharacterMovement` and `SkeletalMesh`
are exactly the class of name a C++-declared default would have, and all three are found —
while all eight tunables are absent.**

### 8.4 ⚠⛔ What that does and does not prove — the honest limit

**It is consistent with:** `BP_Threat` does **not** override any of the eight, and the
native CDO values in §8.1 are the values in play. ⛔ **This is the first positive evidence
in the project on this question, and it lowers the risk from "unknown" to "probably fine".

**It does NOT prove it, for two reasons I will not paper over:**

1. ⛔ **A BP child serializes only properties that differ from the parent CDO — so 0 hits
   is the *expected* result for an un-overridden property.** The scan cannot distinguish
   "inherited, default" from "not a tracked property", and `AGENTS.md` §4 warns that a
   name table *"keeps every name ever referenced"* — so a hit would not have been proof of
   a *different value* either. **The instrument is symmetrically unable to answer the
   question it was pointed at.** ⛔ The definitive read is the loaded CDO's property values,
   and that needs the editor, which this lane may not open.
2. 🚨 **Even a clean result today is not a clean result tomorrow.** These are
   `EditAnywhere` in a shipped BP. Any designer edit — a per-level "make him hear further"
   — silently reshapes §4, §6 and every radius in the 635-line spec, with **zero** C++
   change and **zero** test failure.

⛔ **Therefore: the top UNVERIFIED item, and the one action that closes it is an
editor-lane CDO dump of those eight properties on `BP_Threat` and `BP_GNCharacter`, plus a
guard test that fails if any of them differs from the C++ default.**

### 8.5 A second override surface the brief did not name

`AISenseConfig_Hearing.h:37-38` — read today:

```cpp
37:  UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sense", config)
38:  FAISenseAffiliationFilter DetectionByAffiliation;
```

⛔ **`DetectionByAffiliation` is `UPROPERTY(config)`, so it is ini-serialisable**, and
`GNThreat.cpp:911-913` sets its three flags in the **constructor**. ⛔ **If any `.ini`
carried a `DetectionByAffiliation` entry it would be a second override surface that could
make him entirely deaf — with no compile error and no log line.**

✅ **Measured clean:** scanning every file in `E:\GNight\Config\` for
`DetectionByAffiliation|HearingRange|AISense|bDetectEnemies|bDetectFriendlies` returns
**zero rows**. ⚠ **And note the asymmetry — `AISenseConfig_Hearing.h:26-27`'s
`HearingRange` is *not* `config`**, so the sense's own range has no ini surface at all;
only the affiliation filter does. Both halves of this row are measurements, not
assumptions.

---

## 9. THE FULL `UNVERIFIED` REGISTER — everything I could not settle

⛔ Per `AGENTS.md` §2.6, a hole in the register is recorded as a hole, not rounded away.

| # | Item | Status | Why |
|---|---|---|---|
| 1 | 🚨 **`BP_Threat` / `BP_GNCharacter` property overrides** | **UNVERIFIED — top item** | §8. A byte-scan is symmetrically unable to answer it (§8.4). Needs a CDO dump. |
| 2 | **Does the §4 fix break `CHASE_1`/`CHASE_2` in a live night?** | **UNVERIFIED by construction** | §4.2 argues it cannot — both chases fire at ≥0.90, above Stalk 0.30. **Arithmetic, not a PIE run.** |
| 3 | **Behaviour delta #1** (§4.3-1: sprint→Stalk→crouch may now commit to Charge) | **UNVERIFIED** | Reachable only via `:1802-1807`; needs a night to observe. |
| 4 | **`HeuristicLinger` vs the 3.0 s charge window coupling** (§4.3-3) | **UNVERIFIED by design** | Both numbers are real; that they collide is arithmetic. The *taste* call is LO's. |
| 5 | 🚨 **`:1823-1825`'s stale-`LastNoiseLoudness` Charge** (§4.4) | **UNVERIFIED — reasoned from source, never observed** | Reachability derived from reading; no log line exists. |
| 6 | **Probe rows P/N/F** (§6.3) | **UNVERIFIED — specified, never run** | This lane may not build, edit `Source/`, or open the editor. All three need the §4 fix to exist. |
| 7 | **Are P/N/F present in the `-nullrhi` population?** | **UNVERIFIED** | `AGENTS.md` §3 trap 5b: a filter that finds nothing reports green. Must be counted, not assumed. |
| 8 | **`GAMEPLAY_LOOP.md:588`'s `GNCharacter.h:87-88` / `GNCharacter.cpp:316-325`** | **UNVERIFIED — listed, not measured** | Out of scope; recorded so it is not mistaken for a verified pointer. |
| 9 | **`GAMEPLAY_LOOP.md` §3.5, cited by `GNThreat.cpp:1784` and `GNThreat.h:382`** | ⛔ **NOT FOUND** | §5.3. I read §5.3 (`:550-600`) and found no such table. The section numbering this file uses is **not** what the citations assume. |
| 10 | 🚨 **The park frame** | ⛔ **NO LONGER UNVERIFIED — §7.6 refutes the premise** | A census with full transforms and AABBs exists on disk (`_staging\w13_park_census.json`, 06.10 11:08). Ring outer AABB `x -1846..1846`, `y -1224.7..1574.7`, `z 220`. ⚠ **But the pawn at `y = 4400` is 2 825 cm north of it — outside the enclosure.** That specific contradiction is a real open defect, and it belongs to `L_ParkNight`'s owner, not to hiding. |
| 11 | **`HideSpotMeshes` names resolve to placed actors** | **now ANSWERABLE** | §7.6 — the census carries `loc` and `mesh` per actor. ⚠ Note `HideSpotMaxTopCm = 200` (§3.2) **excludes** the 220 cm ring by 20 cm. |
| 12 | ⚠ **Any part of this document that concerns level geometry** | **UNVERIFIED** | My own geometry statements are derived from a JSON census, not from opening the map. |

✅ **And the things I am *not* leaving open, because I measured them:** the attenuation
verdict (§1, every engine line re-read); all six loudness values and both thresholds
(§7.3); every line number in §4.5's consumer map; the 22-line blast radius of §4.2; the
absent `AAIController::OnPerceptionUpdated` (§7.5); the engine tree's existence (§1.1);
and the instrument capability behind §8.3's zeros.

---

## 10. WHAT THE OWNING LANE SHOULD DO, IN ORDER

1. 🚨 **Fix `GNThreat.cpp:1776-1808` per §4.1, and `:1816-1826` per §4.4.** One file, one
   owner, one contiguous diff. Delete the `:1781-1785` comment with it (§5.3).
2. **Add the two getters from spec §3.4** (`GetLastKnownNoiseLocation`,
   `GetLastNoiseTime`) — §4.6. Without them the fix is unreviewable and no test can see it.
3. **Fix `GNThreat.h:46-47`** — replace *"genuinely silent"* with the promotion/tracking
   distinction §5.2 states. One line, and it is the sentence that has been believed for
   four document generations.
4. **Dump the eight `BP_Threat` / `BP_GNCharacter` property values** (§8.4) and add a
   guard test. 🚨 **This can invalidate everything above, so it is cheap and early for a
   reason.**
5. **Then** the probe rows P/N/F (§6.3), P first, and F before trusting "990 cm".
6. **Only then** the hiding UI — because per §3 a `Hidden` badge is a falsehood until
   step 1 lands.
7. **Hand the §7.4 comment fixes to whoever owns each file.** They are one-line edits in
   files no lane currently holds, and each one is a number the next reader will trust.
8. ⛔ **Adopt the one-line rule §6.5 earned the hard way: never publish a negative that
   rests on a string you typed.** I did it twice in this lane — a mistyped filename that
   four .NET APIs "confirmed", and an unverified `Select-String` filter that turned a
   tracked file into an "untracked, unrecoverable" warning. ✅ **The fix is the one §8.3
   already uses: a positive control on the same instrument.** Every zero in this document
   has one except the two I caught late.
9. ⚠ **Correct `AGENTS.md` §2.4's *"engine source tree is not on this machine"*** (§1.1).
   ⛔ It is at `C:\Users\Ignat\UE5.8\UE_5.8`. That sentence is currently costing the project
   `UNVERIFIED` marks on claims that are re-derivable in one command.
10. ⚠ **Route §7.6's pawn-outside-the-ring contradiction to `L_ParkNight`'s owner.** ⛔ The
   PIE pawn sits **2 825 cm north of the ring's outer edge**. It is not a hiding defect and
   I own nothing here — but the hiding spec's §6.2 rests on the ring being the safety
   envelope, so it needs an owner today.