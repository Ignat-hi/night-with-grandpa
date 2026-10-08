# Hiding mechanic — implementation-ready specification

**Lane W?-impl, 2026-10-07. READ-ONLY lane. `Research\hiding_mechanic_impl_spec_2026-10-07.md`
is this lane's only output.** No build, no editor, no PIE, no other file touched.

Every `file:line` below was **re-derived in this authoring session** by reading source with
`[System.IO.File]::ReadAllLines`. Where a widely-cited pointer disagrees, both numbers are shown
and **the source is declared correct**. §7 is the correction table, because this project's record
is that *inherited pointers* are the dominant defect class, not missing features — and §7 found
**nine stale pointers inside the project's own source and test files**, four of which are cited
by documents this lane was told to build on.

**What this document is.** The prior design spec (`Research/hiding_mechanic_spec_2026-10-06.md`,
635 lines) is *sound on states and geometry*. A sibling lane refuted its load-bearing premise:
occlusion never came from the engine. This document therefore does three things the prior spec
could not:

1. **specifies the product change that makes hiding mean anything at all** (§1) — a two-line
   reordering in `OnPerceptionUpdated`, plus the collision that reordering creates;
2. **specifies the predicate against this codebase's conventions**, including one convention the
   prior spec never checked and which forbids its most natural presentation (§3.5);
3. **states the receipt for each claim, and marks the top item UNVERIFIED** (§6).

---

## 0. The three re-derived facts this document is built on

### 0.1 ⛔ `UAISense_Hearing` does not attenuate through geometry — re-derived, engine source on this machine

`C:\Users\Ignat\UE5.8\UE_5.8\Engine\Source\Runtime\AIModule\Private\Perception\AISense_Hearing.cpp`,
**198 lines**. `UAISense_Hearing::Update()` is `:123-173`. Its four gates, verbatim:

| Gate | Line | Test |
|---|---|---|
| 1. radius × loudness | `:143` `:147` | `ClampedLoudness = Max(0, Event.Loudness)`; `DistToSoundSquared > PropDigest.HearingRangeSq * Square(ClampedLoudness)` → `continue` |
| 2. per-event `MaxRange` | `:152` | `else if (Event.MaxRange > 0 && DistToSoundSquared > Square(MaxRange * ClampedLoudness))` → `continue` |
| 3. affiliation | `:157` | `ShouldSenseTeam(...) == false` → `continue` |
| 4. delay | `:162` | `Delay = Sqrt(DistToSoundSquared * SpeedOfSoundSqScalar)` |

and `:164-165` hands the listener `FAIStimulus(*this, ClampedLoudness, ...)` —
**`ClampedLoudness` verbatim**. `:144` compares against `Listener.CachedLocation`, a point, not a
shape. **There is no line-of-sight test in the file.** ⛔ The mechanism is a
**loudness-multiplied hard radius**; audible distance is exactly `HearingRange × Loudness`,
which is what `GNThreat.h:78-86` already documents.

**`LoSHearingRange` is dead, measured this session.** `AISenseConfig_Hearing.h` is 45 lines;
`LoSHearingRange` is declared at `:31` under `UE_DEPRECATED(5.2, ...)` at `:29`, and
`bUseLoSHearing` at `:35` likewise. A sweep of `Engine/Source/Runtime/AIModule` for
`LoSHearingRange` returns **4** hits:

- `AISenseConfig_Hearing.h:29` and `:31` — the deprecation and the declaration themselves;
- `AISense.cpp:271` and `:278` — a debug-visualisation **colour variable** named
  `LoSHearingRangeColor`, a false-positive string match, not a read of the config property.

⇒ **zero functional reads.** Control proving the sweep is real: the same sweep for
`HearingRangeSq` returns **4** hits.

**`Delay` ≡ 0.** A sweep of all five `Config\*.ini`
(`DefaultDeviceProfiles.ini` 443, `DefaultEditor.ini` 6, `DefaultEngine.ini` 919,
`DefaultGame.ini` 64, `DefaultInput.ini` 92, `DefaultScalability.ini` 1008 lines = **2 442 lines**
scanned) for `SpeedOfSound` returns **0 hits**, so `SpeedOfSoundSq` keeps its C++ default and
`SpeedOfSoundSqScalar` is `0.f` at `:127`, making `:162` compute `Delay = 0`.

⛔ **Consequence for this lane: the prior spec's own occlusion trace (its `:33` and `:344-368`)
is the *only* occlusion in the design, and it never depended on the engine. That is not a
weakness — it means the hiding mechanic must be authored in full, in C++, as game code.**

### 0.2 ⛔ THE REAL DEFECT: four tracking writes 11 lines above the first gate, unconditionally

`AGNThreat::OnPerceptionUpdated` is `GNThreat.cpp:1759-1809`, declared **`private`** at
`GNThreat.h:317-319`. Its current body, in order:

| Line | Code |
|---|---|
| `:1761` | `if (!bEnabled \|\| !IsValid(Actor)) return;` |
| `:1766` | `if (Stimulus.WasSuccessfullySensed())` |
| **`:1776`** | `LastKnownNoiseLocation = Stimulus.StimulusLocation;` |
| **`:1777`** | `LastNoiseLoudness = Stimulus.Strength;` |
| **`:1778`** | `LastNoiseTime = GetWorld()->GetTimeSeconds();` |
| **`:1779`** | `bHasNoiseLocation = true;` |
| `:1786-1787` | `bLoudEnoughToCharge = bChargeOnLoudNoise && LastNoiseLoudness >= ChargeHearingThreshold` |
| `:1788` | `bLoudEnoughToStalk = LastNoiseLoudness >= StalkHearingThreshold` |
| `:1790-1807` | three promotion branches |

⛔ **`:1776-1779` run on every successfully-sensed stimulus, at any loudness, before either
gate.** The source says so in its own comment at `:1781-1785`: *"A below-threshold noise still
refreshes the tracking above — if he is already Stalk he does hear a crouch and will creep to
it — it just does not promote him out of Wander."*

And the consequence is a closed loop:

| Consumer | Line | Effect |
|---|---|---|
| Stalk movement guard | `GNThreat.cpp:1937` | `if (bMoveIdle && bHasNoiseLocation)` |
| Stalk goal | `:1942` | `GNProjectMoveDestination(*this, LastKnownNoiseLocation, Destination)` |
| Stalk acceptance radius | `:1944` | `MoveToLocation(Destination, StalkAcceptanceRadius)` = **440.0f** (`GNThreat.h:60`) |

⛔ **A crouch at 0.2475 (`GNCharacter.h:1196` 0.55 × `:1200` 0.45) is below
`StalkHearingThreshold` 0.30 (`GNThreat.h:51`) but audible to `HearingRange × 0.2475` =
`4000 × 0.2475` = **990 cm** (`GNThreat.h:98`). So a crouch within 990 cm hands an already-Stalking
Grandpa your exact position, and he walks to 440 cm of it.**

### 0.3 ⛔ The 220 cm kill is LOS-blind, so **distance is necessary**, not a refinement

`GNThreat.cpp:2141-2151`:

```cpp
const bool bCanKillByProximity =
    State == EGNThreatState::Wander
    || State == EGNThreatState::Stalk
    || State == EGNThreatState::Charge;

if (bCanKillByProximity && DistToPlayer <= AttackDistance)   // :2146
{
    SetState(EGNThreatState::Attack);                        // :2149
    return;
}
```

`AttackDistance = 220.0f` (`GNThreat.h:102`). **No occlusion test in this branch.** A player fully
behind a planter, trace blocked, dies at 220 cm. Therefore `DistToPlayer > AttackDistance` is a
**necessary** condition of any state the game calls "hidden".

⛔ **And in `Charge` the goal is the LIVE player, not the noise.**
`GNThreat.cpp:1950-1969`: `case EGNThreatState::Charge:` reads
`Player->GetActorLocation()` at `:1961` and issues `MoveToLocation(Destination, AttackDistance)`
at `:1965`. So once he is charging, **hiding behind geometry cannot help at all** — only the
220 cm stands between the player and the night ending. This is the single most important
gameplay fact for §3 and it is a direct consequence of `:1961`.

---

## 1. The exact C++ change to `OnPerceptionUpdated`

### 1.1 The gate order, stated before the diff

```
:1761  bEnabled && IsValid(Actor)            <- unchanged, first
:1766  Stimulus.WasSuccessfullySensed()      <- unchanged, second
:1786  bLoudEnoughToCharge  = bChargeOnLoudNoise && Stimulus.Strength >= ChargeHearingThreshold
:1788  bLoudEnoughToStalk   =                        Stimulus.Strength >= StalkHearingThreshold
        bShouldTrack = bLoudEnoughToCharge || bLoudEnoughToStalk || !bChargeOnLoudNoise
:1776  if (bShouldTrack) { LastKnownNoiseLocation / LastNoiseLoudness / LastNoiseTime / bHasNoiseLocation }
:1790  promotions, unchanged, on the same two booleans
```

### 1.2 ⛔ The one thing a naive move gets wrong: the gates must read `Stimulus.Strength`

Today the gates read the **member** `LastNoiseLoudness`, which happens to equal
`Stimulus.Strength` only because `:1777` wrote it on the immediately preceding line. Once the
write is gated, that coincidence is gone. If the gates keep reading the member, the **first
stimulus after a skipped write compares against stale data** — a crouch arriving after a walk
would be tested against the walk's `0.55` and would **stalk him**. ⛔ Both gates must read
`Stimulus.Strength` directly. This is the load-bearing token of the whole change.

### 1.3 The diff, as it applies to `GNThreat.cpp:1786-1807`

Delete `:1776-1779` from its current position. Insert, immediately above the (unchanged) promotion
block:

```cpp
        // ⛔ THESE FOUR WRITES USED TO SIT ELEVEN LINES ABOVE THE GATES, at
        // :1776-1779, UNCONDITIONALLY on any successfully-sensed stimulus.
        // Their own comment said so ("A below-threshold noise still refreshes the
        // tracking above"), which made the behaviour deliberate-looking and
        // therefore unquestioned. What it actually bought: a crouch at 0.2475,
        // audible to HearingRange x 0.2475 = 990 cm, stamped an already-Stalking
        // Grandpa with your exact position, and UpdateMovement (:1937/:1942/:1944)
        // then walked him to it with StalkAcceptanceRadius 440. So the CHEAPEST
        // gait in the game was the one that gave away your position most reliably,
        // and GAMEPLAY_LOOP.md's 300 cm breath-hold band (:570) sat 3.3x inside
        // that radius. Below the gate is not the same as unheard, and this is the
        // place that stops pretending otherwise.
        //
        // bChargeOnLoudNoise == false STILL TRACKS EVERYTHING, deliberately. That
        // flag is documented at GNThreat.h:69-76 as the level's escape hatch that
        // "restores the pre-wire behaviour" - a loud noise wakes him into a Stalk
        // but does not escalate. Gating the write on the escalation flag would make
        // the escape hatch *narrower* than the behaviour it is supposed to restore,
        // which is the opposite of an escape hatch.
        const bool bLoudEnoughToCharge = bChargeOnLoudNoise
            && Stimulus.Strength >= ChargeHearingThreshold;
        const bool bLoudEnoughToStalk = Stimulus.Strength >= StalkHearingThreshold;
        const bool bShouldTrack =
            bLoudEnoughToCharge || bLoudEnoughToStalk || !bChargeOnLoudNoise;

        if (bShouldTrack)
        {
            LastKnownNoiseLocation = Stimulus.StimulusLocation;
            LastNoiseLoudness = Stimulus.Strength;
            LastNoiseTime = GetWorld()->GetTimeSeconds();
            bHasNoiseLocation = true;
        }
```

and delete the old `:1786-1788` definitions.

### 1.4 What still tracks, tabulated

| `bChargeOnLoudNoise` | Stimulus strength | Tracks? | Promotes? |
|---|---|---|---|
| `true` (shipped, `GNThreat.h:76`) | crouch **0.2475** | ⛔ **no** | no (below 0.30) |
| `true` | walk **0.55** | ✅ yes | → `Stalk` (`:1800`) |
| `true` | landing **0.90** | ✅ yes | → `Charge` (`:1796`) |
| `true` | sprint **1.65** | ✅ yes | → `Charge` (`:1796`) |
| `true` | dying flashlight **0.35** (`GNCharacter.h:820`) | ✅ yes | → `Stalk` |
| **`false`** | **anything, including 0.2475** | ✅ **yes — unconditionally** | ⛔ never escalates (`:1790`, `:1798`, `:1802` all read `bLoudEnoughTo*`) |

**Invariants the change must preserve, each with the line that proves it:**

1. `bChargeOnLoudNoise == false` ⇒ **every** stimulus still writes. Asserted in §5's probe as a
   table row, not as prose.
2. Silence is not an all-clear: **no promotion branch is demotion-capable.** `:1790`, `:1798`,
   `:1802` only ever call `SetState` *forward* or out of `Retreat`. A crouch while `Charge` leaves
   him in `Charge`. Existing coverage: `GNThreatPerceptionTests.cpp:379-385`.
3. `AttackDistance` and the proximity kill are untouched.

### 1.5 ⛔ The collision this change creates: `HeuristicLinger` 3.0 s == the charge commit 3.0 s

`GNThreat.cpp:2171-2182`, the Stalk→Charge time commit:

```cpp
else if (StateTimer > 2.0f
    && GetWorld()->GetTimeSeconds() - LastNoiseTime > 3.0f        // :2172
    && bHasNoiseLocation
    && (!bChargeOnLoudNoise || LastNoiseLoudness >= ChargeHearingThreshold))   // :2181
{
    SetState(EGNThreatState::Charge);                             // :2184
}
```

⛔ **Today this branch is unreachable for a crouched player**, and the reason is the bug being
fixed. Every crouch step refreshes `LastNoiseTime` at `:1778`, so `Now - LastNoiseTime > 3.0f`
can never be satisfied while the player keeps moving quietly. **Move the write below the gate and
that liveness disappears.**

Two distinct behaviour changes follow, and they are not the same one:

| # | Change | Why | Severity |
|---|---|---|---|
| **A** | **crouch no longer refreshes `LastNoiseTime`**, so `:2172`'s charge commit can now fire **3 s after a sprint** — from a noise you stopped making 3 s ago | that is the gate working: `LastNoiseTime` now means "last time he heard something LOUD ENOUGH to move" | ⛔ **intended, and it makes the `GDD` risk gradient real** |
| **B** | **crouch no longer overwrites `LastNoiseLoudness`.** Today a crouch while `Stalk` resets the member to 0.2475, which *suppresses* `:2181` — the crouch was actively **blocking** the charge. After the change the member holds the last loud value, so the commit is **more** available | same cause | ⛔ **this is the one that collides** |

⛔ **The collision.** The prior spec's `HeuristicLinger = 3.0f`
(`hiding_mechanic_spec_2026-10-06.md:320`, and it is a **proposed** UPROPERTY — 0 hits in
`GNThreat.h`, confirmed by sweep) is the window during which a `Partial` cover is considered
contaminated. `HeuristicLinger == 3.0f` and `:2172`'s `> 3.0f` are **the same number**, so the
hide predicate could declare `Hidden` on the *same frame* `SetState(Charge)` fires — while he is
running at the player's live position (`:1961`).

**Recommendation — two lines of product code, and it removes the bug class rather than the
instance.** Promote `:2172`'s `3.0f` to a named `UPROPERTY(EditAnywhere, Category="Grandpa|Tuning")`
on `GNThreat`:

```cpp
/** Seconds of silence after a tracked noise before Stalk commits to Charge
 *  (TransitionCheck). Named because the hiding contract's HeuristicLinger must
 *  be strictly greater than it, and a bare literal in the other file is how that
 *  relation silently stopped existing. */
UPROPERTY(EditAnywhere, Category = "Grandpa|Tuning")
float ChargeCommitSilenceSeconds = 3.0f;
```

with `:2172` reading `> ChargeCommitSilenceSeconds`, and `HeuristicLinger = 4.0f`. Then assert the
**relation**, not the value (§5.4). ⛔ Pinning `HeuristicLinger > 3.0f` against a literal would
re-enable exactly this bug the moment `ChargeCommitSilenceSeconds` is retuned.

---

## 2. What breaks — and the finding that nothing does

### 2.1 ⛔ `GameplayParkTests.cpp:414-415` — the brief's pointer is WRONG, the sibling is right

⛔ **`GameplayParkTests.cpp:414` is `}`** — the closing brace of the early-return guard. The
pointer is wrong; `GameplayParkTests.cpp` is 1 859 lines and the real anchors are:

| What | Line |
|---|---|
| `FGNParkCrouchIsLocalTest` / `NightWithGrandpa.GameplayPark.Acoustics.CrouchIsLocalNotSilent` | `:399-401` |
| CDO reads — `GetDefault<AGNThreat>()`, `GetDefault<AGNCharacter>()` | `:407-408` |
| the assertion | `:432-438` |
| the `ParkFinding` prose | `:449-459` |

⛔ **It cannot break.** `:407-408` reads two CDOs and `:416-418` computes
`AudibleRadiusCm(Threat->HearingRange, CrouchLoudness)` as pure float arithmetic. It touches no
actor, no world, no handler. **This change does not alter `HearingRange` or
`CrouchedNoiseMultiplier`.**

⛔ Its own comment at `:422-426` records the *division of labour* that this change must not
violate: *"`GNChaseTests.cpp:44-48` already owns the THRESHOLD half … This test is the
LEVEL-RELATIVE half, which the threshold test cannot see."* After the change the threshold half
(`GNChaseTests.cpp:913`, see §2.3) still holds at 0.2475 < 0.30; only the *tracking* half moves,
and this test does not assert tracking.

### 2.2 All four `GNThreatPerceptionTests.cpp` rows — pass, with the trace

| # | Test | Registration line | Verdict | Why |
|---|---|---|---|---|
| 1 | `NightWithGrandpa.GNThreat.Perception.LoudnessLadderEscalates` | `:237-239` | ✅ **passes** | CDO arithmetic only — `ReadLoudnessLadder()` (`:100-110`) reads three `AGNCharacter` getters; thresholds at `:246-247`. **No handler call anywhere in the file.** |
| 2 | `…Perception.WalkStalksAndSprintCharges` | `:294-296` | ✅ **passes** | the real handler; traced below |
| 3 | `…Perception.NavProbeRefusesAFloorChange` | `:501-503` | ✅ **passes** | `GNThreatNavProbe::AcceptsProjection` is a namespace-scope seam declared at `:69-74`; pure arithmetic |
| 4 | `…Perception.NavProbeVerticalBoundIsSane` | `:630-632` | ✅ **passes** | reads `RetreatNavSnapRadius` and `QueryExtent()`; no handler call |

**Row 2 in full, because it is the only test that touches the changed lines:**

| Stimulus | Line | `bShouldTrack` after the change | State | Assertion | Result |
|---|---|---|---|---|---|
| crouch 0.2475 | `:333` | ⛔ **false** | `Wander` | `:337-341` `== Wander` | ✅ |
| walk 0.55 | `:344` | ✅ true | `Stalk` | `:348-352` `== Stalk` | ✅ |
| (no stimulus) | — | — | `Stalk` | `:355-357` `== Stalk` | ✅ |
| sprint 1.65 | `:360` | ✅ true | `Charge` | `:364-369` `== Charge` | ✅ |
| (no stimulus) | — | — | `Charge` | `:372-373` `== Charge` | ✅ |
| crouch 0.2475 **while Charge** | `:379` | ⛔ **false** | `Charge` (unchanged) | `:383-385` `== Charge` | ✅ |

⛔ **Row 2's crouch-while-Charge case gets strictly stronger.** Today the crouch at `:379`
overwrites `LastNoiseLoudness` to 0.2475, so the assertion passes only because the *state* was
already `Charge` and nothing demotes. After the change nothing is written at all. Same verdict,
different reason — and the assertion at `:383-385` names the reason correctly
(*"silence is not an all-clear, or standing still would disarm the whole escalation"*), so its
comment survives.

### 2.3 ⛔ The Chases: unaffected — and one assertion **message** that becomes false

`GNChaseTests.cpp:875-941`, `FGNChaseTriggerNoiseLevelTest` /
`NightWithGrandpa.GNChase.Noise.ChaseTriggerFiresAtTheRightNoiseLevel`. The rungs at `:912-919`:

```cpp
const auto Charges = [ChargeThreshold](const float Loudness) { return Loudness >= ChargeThreshold; };  // :906
const auto Stalks  = [StalkThreshold](const float Loudness) { return Loudness >= StalkThreshold; };    // :907
```

⛔ **These are `float`-parameter lambdas over a captured threshold. They never touch the threat.**
They are pure arithmetic on the CDO ladder (`ReadNoiseLadder(Character)` at `:899`). So:

- `:918` landing **0.90** ≥ 0.75 → `Charges` true → **unaffected** ✓
- `:919` sprint **1.65** ≥ 0.75 → `Charges` true → **unaffected** ✓
- `:913` crouch **0.2475** < 0.30 → `Stalks` false → **unaffected** ✓

⛔ **BUT `:913`'s assertion MESSAGE becomes a lie:**

```cpp
TestFalse(TEXT("crouch 0.2475 does NOT stalk either — it is tracked but not acted on"),
    Stalks(Ladder.Crouch));
```

*"it is tracked but not acted on"* is the **load-bearing premise of the defect being fixed**.
After the change a crouch is **not tracked**. The assertion is a pure threshold comparison and
stays green; ⛔ **the sentence a human reads in the CI log becomes false.** Per `AGENTS.md` §3
trap 8, the comment/ prose is the specification and the assertion is what drifts — so this needs
a re-word, and `AGENTS.md` is explicit that reading the prose above an assertion comes *first*.

⛔ **Two stale pointers in that same block, which must be fixed in the same edit or the re-word
will cite nothing:**
- `:903` *"Transcribed from `GNThreat.cpp:699-701`"* — the transcription is at **`GNThreat.cpp:1786-1788`**.
- `:904-905` transcribe the gates **as written against the member `LastNoiseLoudness`** — which
  §1.2 changes to `Stimulus.Strength`. ⛔ **This comment is now a wrong transcription of the code
  it claims to copy, and it is the comment a future reader will trust.**

### 2.4 ⛔ THE FINDING: the entire tracking block has ZERO test coverage

Sweep of all **28** `.cpp` and 1 `.h` under `Source\GrandpaNight\Tests` (line counts measured
this session; `GameplayHomeTests.cpp` 2 240, `GNMenuWidgetTests.cpp` 3 494, `GNTerminalStateTests.cpp`
2 450, `GNNitMathTests.cpp` 1 769 … `GNMainMenuGateTests.cpp` 252):

| Symbol | Hits | In code? | Where |
|---|---|---|---|
| `LastKnownNoiseLocation` | **3** | ⛔ **0** | `GameplayFactoryTests.cpp:530`, `GameplayParkTests.cpp:658`, `GNThreatPerceptionTests.cpp:406` — **all three are `//` comment lines** |
| `LastNoiseLoudness` | **2** | ⛔ **0** | `GNChaseTests.cpp:904`, `:905` — both inside one `//` comment block |
| `LastNoiseTime` | **2** | ⛔ **0** | `GNThreatPerceptionTests.cpp:112` (inside a `/** … */` doc comment) and `:306` (inside an `AddError` string literal) |
| `bHasNoiseLocation` | **0** | ⛔ **0** | — |

⛔ **So: nothing breaks, and that IS the defect's shape.** Four members and four writes carry the
entire stealth contract — where he walks, whether he forgets at 16 s (`:2157-2162`), whether he
commits to a charge at 3 s (`:2172`) — and **not one assertion in 28 files names any of them.**
A suite that is green tells you nothing about whether the mechanic works, which is `AGENTS.md`
§3 trap 5's exact species: *a green run is a statement about the tests that were found.*

⛔ **What this costs in review terms.** A reviewer cannot evaluate this change by reading the diff
against the tests, because the tests do not cover the diff. §5 therefore specifies a probe whose
**positive control is the change's own positive case**.

---

## 3. The hide predicate, against this codebase's conventions

### 3.1 Shape — a **derived** value, never a latched mode

`EGNHideState EvaluateHideState() const` on `AGNCharacter`, evaluated per tick. The prior spec's
argument (`hiding_mechanic_spec_2026-10-06.md:186-194`) holds and is confirmed by this codebase's
own idiom: `bSprintActive` / `bStaminaExhausted` / `PeekBlend` are all continuously recomputed
flags, not modes. A latched mode needs invalidation for every way the world changes under it, and
⛔ **the world changes here because he walks** — `:1937-1947` re-issues a goal whenever he
arrives, so "he was in your cone a second ago" is not a stable fact.

⛔ **`Exposed` is the default and the honest one.** The predicate reports what the player can
actually verify; a mechanic that lies is worse than no mechanic, and `AGENTS.md` §2.6's "no
greyboxes, no dead code" reads the same way.

### 3.2 The three clauses, each with the line that makes it load-bearing

| Clause | Value | Anchor | What breaks without it |
|---|---|---|---|
| **trace blocked by a valid spot** | `ECC_Visibility`, `bTraceComplex=false`, `AddIgnoredActor(this)` **and** `AddIgnoredActor(Threat)`, `SCENE_QUERY_STAT(GNHideOcclusion)` | idiom at `GNCharacter.cpp:884` (the trace), `:906-907` / `:919-920` (the query params) | ⛔ the pawn's own capsule blocks `Visibility`, so an unignored trace finds the *player* and every spot looks solid. `GNVerbDriver.cpp:1124-1127` states this in its own comment: *"**a probe that cannot fail is not a probe**."* |
| **velocity ≤ 40** | `40.0f` | `GNCharacter.cpp:365` `if (!bDead && GetVelocity().Size() > 40.0f)` | the emission gate is the **only** true silence in the game — above 40 cm/s, a footstep goes out every `FootstepIntervalDistance` (120 cm, `GNCharacter.h:1193`). ⛔ **Reuse the literal's owner; do not restate 40.** |
| **`DistToPlayer > 220`** | `AttackDistance` | `GNThreat.cpp:2146`, `GNThreat.h:102` | ⛔ §0.3: the kill is LOS-blind **and** `Charge` aims at the live player (`:1961`). Occlusion alone does not save you. |

⛔ **The three must be read, not asserted.** Distance reads `GetActorLocation()` on the threat —
but ⛔ **`AGNThreat` has no public accessor for its location or its state other than
`GetThreatState()` (`GNThreat.h:173-174`).** The existing precedent for "the pawn side reaches the
threat" is `UGNUIStatics::GetThreatStateForHUD` (`GNUIStatics.cpp:224-243`), which finds the
threat by walking the level, because — per its own header at `GNUIStatics.h:209-215` —
*"There is NO public accessor for the threat actor itself. `AGrandpaNightGameMode` holds it as a
`private` UPROPERTY with no getter."* ⛔ **That header's citation is stale:** it says
`GrandpaNightGameMode.h:131-132`; the member is at **`GrandpaNightGameMode.h:995`**, and the
`TActorIterator<AGNThreat>` walk it cites as `GrandpaNightGameMode.cpp:43-45` is at
**`:860`** (a 2 847-line sweep returns 5 `TActorIterator` sites; `:860` is the only
`AGNThreat` one).

### 3.3 The one accessor `GNThreat` needs

⛔ **`LastKnownNoiseLocation` / `LastNoiseTime` / `LastNoiseLoudness` / `bHasNoiseLocation` are all
`private` at `GNThreat.h:374-383` with no accessor** — measured by sweep, 0 hits for any of these
names outside the private block. ⛔ **The prior spec's §2.1 claim that "`GNThreat` already exposes
everything the predicate needs without a new accessor" is half-wrong**: `GetThreatState()` exists,
the tracking members do not.

Add, in the **public** block beside `GetThreatState()` (`GNThreat.h:173-177`), following that
accessor's own shape:

```cpp
/** Seconds since the last noise loud enough to move him — i.e. the Stalk->Charge
 *  commit at GNThreat.cpp:2172 measures against THIS. Paired with
 *  HasNoiseLocation() so "nothing heard yet" is distinguishable from "heard long
 *  ago"; LastKnownNoiseLocation's own comment records that a FVector::IsZero() test
 *  made the world origin a safe spot, and the gazebo is at the world origin. */
UFUNCTION(BlueprintPure, Category = "Grandpa|State")
float GetSecondsSinceLastTrackedNoise() const;

UFUNCTION(BlueprintPure, Category = "Grandpa|State")
bool HasNoiseLocation() const { return bHasNoiseLocation; }
```

⛔ **Do not expose `LastKnownNoiseLocation` itself.** `GNUIStatics.h:217-224` puts *"a visible
threat readout"* on the **DO NOT BUILD list** and states the permitted form: *"If a future
revision wants a threat indicator it must be a directional **AUDIO** cue, never a pixel."*
The predicate needs the *age* of his belief (a timing input); it does not need its *position*
(a readout). ⛔ **This is the constraint the prior spec never checked, and it rules out the most
natural presentation of its `EGNHideState` enum.** See §3.5.

### 3.4 The spot predicate — mesh identity, never a placed actor

Keep the prior spec's `TArray<FName> HideSpotMeshes` + `TActorIterator<AStaticMeshActor>` filtered
on `StaticMesh->GetFName()`. Three reasons, all still valid:

1. ⛔ **`find_actors(name=…)` filters on LABEL, not actor name** (`AGENTS.md` §2.5, measured
   against `BP_Threat` in `_staging\commit_msg_three_levels.txt:59-63`). It reported
   "PlayerStart count 0" for a level with two. ⛔ **It fails toward manufacturing work** — its
   output is a `.umap` edit, not a null. Matching the **mesh asset name** is unambiguous and is
   assertable against a CDO with no world at all.
2. The park census carries **no positions** (`loc: []` for every actor) — the prior spec's §0.3.
   A spot does not need a position; it needs an identity and a predicate.
3. ⛔ It needs no `.uasset`, so it is authorable in a lane that may not open the editor.

⛔ **Its validity predicate's second clause is the one that matters and it is the engine's
contract, not a preference:** the blocking mesh must block **`ECC_Visibility`**. If it does not,
`Hidden` is **unfalsifiable** — the trace can never report blocked and the state can never be
reached, so the test at §5.4 that requires `Hidden` to be reachable would fail loudly rather
than pass vacuously. ⛔ **A predicate whose negative case cannot be produced is not a predicate**
— same rule as `GNVerbDriver.cpp:1124-1127`.

### 3.5 ⛔ Presentation: the hide state may **not** become a HUD label

| What | Where | Verdict |
|---|---|---|
| `GNUIStatics.h:217-224` | *"GDD.md:40 makes listening the core verb, and a visible 'he is Stalking' label hands the player the antagonist's internal state for free … a visible threat readout on the DO NOT BUILD list. … it must be a directional **AUDIO** cue, never a pixel."* | ⛔ **binding** |

⛔ So `EGNHideState` must be consumed **diegetically**: breath audio (the §5.3 `GAMEPLAY_LOOP.md`
breath skin), a camera/posture change, and a subtitle. ⛔ **Not** a HUD label, and ⛔ **not**
`GetThreatStateForHUD`'s extension — that function is marked *"⛔ DEVELOPER OVERLAY ONLY"* at
`GNUIStatics.h:202` and `GNUIStatics.cpp:240-241`.

⛔ **And there is no existing hiding widget to hang it on.** Sweep of `Source/GrandpaNight` for
`HideVolume|bInHideVolume|HideSpot|EGNHide|BreathHold|bBreathHeld` returns **3 hits, all in
comments**: `GNCharacter.cpp:104`, `GNCharacter.h:139`, `GNCharacter.h:631`. ⛔ **The verb has no
C++, no actor, no volume, and no widget.**

---

## 4. The input decision

### 4.1 ⛔ The brief's option set is wrong on the project's own record

⛔ **`GNCharacter.h:625-635` already decided this, and it decided neither option in the brief:**

> *"⛔⛔ THERE IS NO KEY FOR THIS AND NONE IS INVENTED HERE. … **E is NOT bound**: GDD.md:43
> reserves E for cover/hide («Укрытия (E)»), and ui_spec §2.5 item N-4 files that as a separate
> `GNIA_Interact` action plus a HideVolume actor. **Silently taking E here would collide with the
> GDD's own verb and pre-empt N-4.**"*

Re-derived this session:

| Claim | Measured |
|---|---|
| E is reserved for cover/hide | ✅ **CONFIRMED**, and ⛔ **the line is `GDD.md:92`, not `:43`** — `GDD.md` is 233 lines and `:43` is inside item 4, the **audio** item (`AudioMaxChannels=8` / `SPEAKER_Count`). A UTF-8 read of `GDD.md` locates the cover item at `:92`: `4. **Укрытие (E):**`. ⛔ **`GNCharacter.h:629`, `ui_spec_2026-09-27.md:445` and `:525` all carry the stale `:43`.** |
| N-4 exists and names the key | ✅ `Research/ui_spec_2026-09-27.md:525`: `\| **N-4** \| Cover / interact on \`E\` \| A new \`GNIA_Interact\` action + a \`HideVolume\` actor + \`bInHideVolume\` \|` |
| `UI_SPEC.md` is the live spec | ⛔ **it is not** — `hiding_mechanic_scope_2026-10-05.md:793` measured zero occurrences of `2.5` and zero of `N-4` in `Research/UI_SPEC.md`. The live N-4 source is `Research/ui_spec_2026-09-27.md`. |
| `V` is free | ✅ no `MapKey` uses `V` (`GNCharacter.cpp:234-235` WASD+arrows, `:237-239` Mouse2D/X/Y, `:240` F, `:241` LeftControl, `:249` Q, `:250` C, `:253` LeftShift, `:257` SpaceBar, `:264` Escape) — ⛔ but **irrelevant**, see below |

⛔ **Two further reservations**, both measured:
- ⛔ **`E` is reserved** (`GDD.md:92`) — as above.
- ⛔ **`Space` is reserved** for breath-hold: `GNCharacter.h:137-141` — *"SpaceBar, which
  GAMEPLAY_LOOP.md §6.5 reserves for breath-hold **inside a HideVolume**; that volume does not exist
  yet, so Space is free and a later breath-hold binding must defer to `bCanJump`."*
  (`GAMEPLAY_LOOP.md` is at **`Research\GAMEPLAY_LOOP.md`**, not the repo root.)

### 4.2 ⛔ Recommendation: **`E` → a NEW `GNIA_Interact` action. Not `V`. Not `CrouchAction`.**

**Reject `CrouchAction` — three reasons, all from source:**

1. ⛔ **Different verb class.** Crouch is bound `Started` only (`GNCharacter.cpp:711`), i.e. a
   **toggle posture**. Cover is a **commitment to a spot** — it has an entry and an exit and both
   are loud. Folding them makes crouching secretly *worse* in cover and *better* nowhere, and the
   player cannot name what they pressed.
2. ⛔ **`GNCharacter.h:1198` describes crouch in terms of noise only** — *"Crouch halves emitted
   noise — hiding behind bushes and crates."* Reusing the action would leave that comment
   **describing concealment the key does not deliver**, which is the same failure mode as
   `GNChaseTests.cpp:913` (§2.3): stale prose that reads as verified.
3. ⛔ **Crouch is already load-bearing.** `GNCharacter.cpp:103-108` records that with
   `bCanCrouch` false the crouch rung (0.2475) was *unreachable* and *"the whole loudness
   gradient collapsed to walk-or-get-seen."* Adding a second responsibility to a verb that has
   already broken once is the wrong direction.

**Reject `V` — it spends a fresh key on a verb the GDD has already named.** ⛔ `GDD.md:92` says
`Укрытие (E)`. Binding the game's core stealth verb to `V` means the help text, the README
controls table, and the GDD disagree, and the GDD is the document §1 of `AGENTS.md` marks
*"Story and lore — do not rewrite."* ⛔ `AGENTS.md` §2.6: *"do not break working code"* — the
GDD is working.

⛔ **`E` + `GNIA_Interact` is also the only option that makes this lane's output a drop-in for the
filed item** rather than a competing design. `ui_spec_2026-09-27.md:525` already asks for exactly
`GNIA_Interact` + a hide volume + `bInHideVolume`; ⛔ three other lanes' docs already cite that
row (`hiding_mechanic_gap_2026-10-04.md:80`, `:237`; `park_props_and_lamps_2026-10-04.md:770`,
`:792`, `:816`, `:820`). **Naming it N-4 avoids a fourth.**

### 4.3 ⛔ The exact cost, and the trap in it

⛔ **The file is `GNFearToolsTests.cpp`, not `GNFarToolsTests.cpp`.** `E:\GNight\...\GNFarToolsTests.cpp`
**does not exist**; `Get-ChildItem -Recurse -Filter "GNFarTools*"` returns nothing, and a
`NumMapped` sweep names `GNFearToolsTests.cpp` (1 697 lines / 84 643 bytes). ⚠ Three documents
spell it `GNFarTools`.

Anchors, re-derived:

| What | Line |
|---|---|
| the "what this CANNOT see" note — *"the BindAction half"* | `:1543-1548` |
| `struct FExpected` | `:1574-1580` |
| `const FExpected Expected[]` — **9 rows** | `:1582-1593` |
| the count loop | `:1598-1636` |
| `TestEqual(..., "every declared action is mapped to at least one key", Unmapped.Num(), 0)` | `:1638-1639` |
| peek-is-Q assertion | `:1650-1656` |
| `AddInfo` count line | `:1660-1662` |
| ⛔ **`TestEqual(TEXT("the character declares exactly nine input actions"), NumMapped, 9)`** | **`:1667-1668`** |
| the count-vs-key-count rationale comment | `:1664-1666` |

**Required edits for a tenth action:**

| Edit | Line | New text |
|---|---|---|
| add the row | insert after `:1592` | `{ CDO->InteractAction,  TEXT("GNIA_Interact"), TEXT("E"), true },` |
| ⛔ bump the hard-coded count | `:1668` | `NumMapped, 10` |
| update the rationale comment | `:1664-1666` | *"Ten actions …"* — it currently reads *"Nine actions, eleven keys before peek, twelve after"* and will read as a lie in one line |
| the `MakeAction` call | `GNCharacter.cpp`, after `:228` | `InteractAction = MakeAction(TEXT("GNIA_Interact"), EInputActionValueType::Boolean);` |
| the `MapKey` | `GNCharacter.cpp`, after `:257` | `IMC->MapKey(InteractAction, EKeys::E);` — ⛔ with the `E`-is-reserved citation fixed to **`GDD.md:92`** |
| the `BindAction` | `GNCharacter.cpp`, inside `:699-718` | `EIC->BindAction(InteractAction, ETriggerEvent::Started, this, &AGNCharacter::HandleInteract);` |

⛔ **THE TRAP, and it is the reason this is item 4 and not a footnote.** Per
`GNFearToolsTests.cpp:1543-1548`, verbatim:

> *"The one thing this CANNOT see … the **BindAction half**. `SetupPlayerInputComponent` only runs
> on a possessed pawn with a real `UEnhancedInputComponent`, so this asserts that every action is
> MAPPED TO A KEY and that the key is the intended one. It does not assert that each mapping is
> bound to a handler."*

⛔ **So an action that is `MapKey`'d and never `BindAction`'d stays GREEN.** The new verb would
ship unreachable — **the exact defect this test was created to prevent**, recorded in its own
header at `:1516-1532`: *"Peek had been fully built and fully tested … and SIX tests drove it …
**None of them could have noticed that no player could ever reach it** … the suite was green."*

⛔ **So the tenth action requires one new assertion that this test class currently cannot express.**
Cheapest honest form: a `BindAction` count as a **source-level** fact is not testable; a
runtime one needs a possessed pawn. Recommendation: add a **CDO-reachable** assertion that the
handler exists and is reachable — `TestNotNull` on the CDO's `InteractAction` plus a
`static_assert`-style guard is not enough. ⛔ **The real fix is a second assertion in the
`FScopedChaseWorld`-style tier-2 tests** (spawn + possess + `SetupPlayerInputComponent`), and
⛔ **it will be a Tier-2 test, so per `AGENTS.md` §3 trap 5 it must be counted explicitly** — a
`-nullrhi` run does not list Tier-2 render/PIE tests, so the count will differ between
populations and **the two must never be paired**.

**Count consequences, stated so nothing is inherited later:**

| Population | Before | After | Source |
|---|---|---|---|
| `MakeAction` calls (`GNCharacter.cpp`) | **9** (`:221-228` ×8 + `:263` ×1) | 10 | measured |
| `IMC->MapKey` **call sites** | **12** — `:234`,`:235` (both inside the `for` at `:232`, run **4× each** = **8 runtime calls**), + `:237`,`:238`,`:239`,`:240`,`:241`,`:249`,`:250`,`:253`,`:257`,`:264` (10 singles) | 13 | measured |
| `MapKey` **runtime calls** | **8 + 10 = 18** | 19 | measured, and re-counted — see §7.3 |
| `EIC->BindAction` calls | **13** — `:699`,`:700`,`:701`,`:702`,`:703`,`:709`,`:710`,`:711`,`:712`,`:713`,`:714`,`:715`,`:718` | 14 | measured |

⚠ **`GNFearToolsTests.cpp:1664-1666` is stale on this and must move with the edit.** It reads
*"Nine actions, eleven keys before peek, twelve after: the guard is on ACTION count rather than
key count because Move and Look are multi-key by design."* ⛔ The *reason* is still exactly right —
**keep it** — but **both numbers are wrong today** (9→10 actions, 18 keys), and `:1658-1659`'s own
rationale is that *"a drop in either count is a visible change rather than a silently smaller
table."* ⛔ **A comment that states the reason correctly and the numbers incorrectly is the
`GNChaseTests.cpp:913` failure mode in a second file.**

---

## 5. The probe

### 5.1 ⛔ Drive the REAL emission path — and it is two private functions

`AGNCharacter` access specifiers, measured: **`public:` `:80`**, **`protected:` `:675`**,
**`private:` `:968`**. So:

| Function | Declared | Access |
|---|---|---|
| `EmitFootstepNoise()` | `GNCharacter.h:993` | ⛔ **private** |
| `MakeNoiseForAI(float Loudness, FVector Location)` | `GNCharacter.h:1066` | ⛔ **private** |

The shipping path, end to end:

```
AGNCharacter::Tick                      GNCharacter.cpp:332
  └─ if (!bDead && GetVelocity().Size() > 40.0f)          :365   ⛔ the only true silence
       └─ if (Dist >= FootstepIntervalDistance)           :368
            └─ EmitFootstepNoise()                        :371
                 └─ UAISense_Hearing::ReportNoiseEvent(   :2018  ⛔ THE REAL EMISSION
                        GetWorld(), GetActorLocation(), Loudness, this)
```

and the second emitter, `:2021-2024`:
```cpp
void AGNCharacter::MakeNoiseForAI(float Loudness, FVector Location)
{
    UAISense_Hearing::ReportNoiseEvent(GetWorld(), Location, Loudness, this);   // :2023
}
```

⛔ **`FGNThreatTestAccessor::ReportNoise` (`GNTestAccessors.h:151-158`) is EXCLUDED by the
brief's own instruction, and the file excludes itself**, `:131-136`:

> *"The stimulus is SYNTHESISED … this **bypasses `UAISense_Hearing`'s distance and occlusion
> pipeline** and delivers the handler exactly what the hearing sense would have handed it. What it
> proves is the LOUDNESS GATE … and not the perception pipeline, which is the engine's and not
> ours."*

⛔ **And that is now a stronger exclusion than it was on 06-10, because §0.1 established the
pipeline has no occlusion step to bypass.** `ReportNoise` bypasses a *radius×loudness* gate and a
*delay*. Driving it would re-prove the loudness ladder — already covered four times — and would
still say **nothing** about whether the real emitter reaches the real handler.

### 5.2 The fixture, and the one thing it must not reuse

⛔ **It cannot reuse `FScopedPerceptionWorld` (`GNThreatPerceptionTests.cpp:122-186`) as-is.**
That fixture creates a `UWorld` (`:136`), roots it, makes a context (`:144`), and calls
`InitializeActorsForPlay` + `SetBegunPlay` (`:146-147`). ⛔ **It never creates a
`UAIPerceptionSystem`.** `ReportNoiseEvent` is a static that reaches
`UAISense_Hearing::RegisterEvent` (`AISense_Hearing.cpp:175-180`) via
`UAIPerceptionSystem::GetCurrent(World)`; **with no perception system the event goes nowhere**, so
the probe would report "crouch did not move `LastKnownNoiseLocation`" — a **FALSE PASS on the
product** caused by a broken instrument.

⛔ That is `AGENTS.md` §2.5's rule stated exactly: *"Never report a zero without proving the
instrument."*

So the probe needs, in this order:

1. ⛔ **a world with an active `UAIPerceptionSystem`** — created before any actor, since
   `AIPerceptionComponent::RegisterListener` binds on activate;
2. an `AGNThreat` spawned with a **controller**, so `GNThreat.cpp:1391-1393`'s
   `Perception->OnTargetPerceptionUpdated.AddDynamic(this, &AGNThreat::OnPerceptionUpdated)` has
   run — ⛔ **that is the bind, and the brief's correction is confirmed:**
   `AAIController::OnPerceptionUpdated` **does not exist in 5.8**; the project binds
   `UAIPerceptionComponent::OnTargetPerceptionUpdated`. ⛔ **A probe that spawns the threat without
   a controller never binds the delegate and can never observe anything.**
3. an `AGNCharacter` at a known distance inside `HearingRange × Loudness` for **both** rungs —
   `4000 × 0.55` = 2 200 cm for the walk control, `4000 × 0.2475` = 990 cm for the crouch;
4. ⛔ **`FGNCharacterTestAccessor::EmitFootstepNoise(AGNCharacter&)`** — one new static forwarding
   to the private member, in the file whose header (`:14-27`) already states the rule: *"Make them
   public. Then any gameplay code can call `Character->Tick(0.1f)` … That is a real encapsulation
   regression"* and *"One friended accessor struct, per class."* ⛔ **Do not make
   `EmitFootstepNoise` public, and do not call `Tick(0.1f)`** — `Tick` also runs
   `UpdateFloorContainment` (`:342`) whose world-geometry ensure is recorded as fatal at
   `GameplayParkTests.cpp:1214`.

### 5.3 The positive control — and it is the change's own positive case

⛔ **The control is: a walk at 0.55 MUST move `LastKnownNoiseLocation`.** Not "should", not
"may". ⛔ **If the walk does not move it, the probe is broken and must not report a verdict on
the crouch.** This is the same discipline as the 06-10 suite's *"found N tests is a statement
about the tests that were found"* (`AGENTS.md` §3 trap 5), and it is why the control must be an
**assertion, not an `AddInfo`**.

Ordering matters: **run the walk FIRST**, before any crouch, because `LastKnownNoiseLocation` is
`FVector::ZeroVector` and `bHasNoiseLocation = false` at construction (`GNThreat.h:374`, `:383`),
so a crouch-first probe would compare against a sentinel. ⛔ The members' own comment at
`GNThreat.h:378-382` records that a `FVector::IsZero()` test *"silently made the world origin a
safe spot … and the world origin of `L_ParkNight` is the gazebo."* **Use `bHasNoiseLocation` as
the precondition, never `IsZero`.**

### 5.4 ⛔ The pre-declared decision rule, fixed before the run

| # | Walk@0.55 moved it? | Crouch@0.2475 moved it? | Verdict |
|---|---|---|---|
| 1 | ❌ no | — | ⛔ **INSTRUMENT BROKEN.** Report `UNVERIFIED`, name the missing step (perception system? controller? possess?), and **do not** publish a product verdict. |
| 2 | ✅ yes | ✅ **yes** | ⛔ **CHANGE INCOMPLETE** — the gate is not below the write. |
| 3 | ✅ yes | ❌ **no** | ✅ **PASS.** This is the designed outcome. |
| 4 | ✅ yes | ❌ no, **but** `bHasNoiseLocation` was already `true` from the walk | ✅ **PASS, weaker.** The crouch assertion is then proven by `LastNoiseTime` advancing **not**, not by the location being unchanged — so **assert `GetSecondsSinceLastTrackedNoise()` is unchanged** and say so. ⛔ Otherwise the test is satisfied by a location that happened not to move. |

⛔ **Row 4 is the case a lazy implementation produces**, and it is why §3.3's
`GetSecondsSinceLastTrackedNoise()` accessor exists: `LastKnownNoiseLocation` alone cannot
distinguish "not tracked" from "tracked to the same place", and the player standing still produces
the second.

**Second assertion, non-optional: the `bChargeOnLoudNoise == false` row.**

```cpp
// The escape hatch must stay an ESCAPE HATCH, not a narrower game.
Threat->bChargeOnLoudNoise = false;   // via a setter or a spawned CDO variant
// crouch 0.2475 ... expect: LastKnownNoiseLocation IS updated
```

⛔ Per `GNThreat.h:69-76` the flag *"restores the pre-wire behaviour."* Gating the write on the
escalation flag would make the escape hatch **narrower than the behaviour it restores**. If row 2
of this table is not tested, that regression ships silently.

**Third assertion, and it is the one that kills the §1.5 collision class:**

```cpp
TestTrue(FString::Printf(
    TEXT("HeuristicLinger (%.2f) is STRICTLY GREATER than ChargeCommitSilenceSeconds (%.2f), "
         "so 'hidden' cannot be declared on the same frame he commits to a charge"),
    HideLinger, CommitSilence),
    HideLinger > CommitSilence);
```

⛔ **Assert the relation, never the two literals.** Pinning `> 3.0f` re-opens the bug the moment
`ChargeCommitSilenceSeconds` is retuned — which is precisely how it appeared.

### 5.5 ⛔ What this probe still cannot cover — say so in the test body

The project's own convention (`GNThreatPerceptionTests.cpp:387-392`) is to state the scope *before*
the assertions. ⛔ **Copy that shape.** The probe covers:

- ✅ that the real emitter reaches the real handler through the real sense;
- ✅ that `bShouldTrack` discriminates.

⛔ It does **not** cover, and no unit test in this project can:

- **the navmesh consequences** — `GNThreatPerceptionTests.cpp:442-451` records that every route to
  a baked `ARecastNavMesh` runs through world construction this project *"has already been billed
  for"*, citing `AGENTS.md` §3 trap 7 and `EditorServer.cpp:1951 "World Memory Leaks"`;
- ⛔ **any headless claim about a trace.** `AGENTS.md` §2.5 records the editor MCP's
  `line_trace_single` *"returns `null` at 0/5 points in the PARK"* and is therefore broken.
  ⛔ **That is the MCP tool, not C++** — `GNCharacter.cpp:884` already ships the same call — but it
  means **the §3.2 trace cannot be verified through the editor MCP either.**
- ⛔ **the "hidden" player's felt experience**, which is a **render/PIE** question
  (`AGENTS.md` §4.1: *"a render is the only claim about the screen"*).

---

## 6. ⛔ TOP `UNVERIFIED`: the Blueprint-override risk

### 6.1 The risk, and the precedent

All six tunables are **`UPROPERTY(EditAnywhere)` on a public actor**, re-derived:

| Property | `UPROPERTY` line | Value line | Value |
|---|---|---|---|
| `StalkHearingThreshold` | `GNThreat.h:50` | `:51` | `0.3f` |
| `StalkAcceptanceRadius` | `GNThreat.h:59` | `:60` | `440.0f` |
| `ChargeHearingThreshold` | `GNThreat.h:66` | `:67` | `0.75f` |
| `bChargeOnLoudNoise` | `GNThreat.h:75` | `:76` | `true` |
| `HearingRange` | `GNThreat.h:97` | `:98` | `4000.0f` |
| `AttackDistance` | `GNThreat.h:101` | `:102` | `220.0f` |

⛔ **`GNThreat.cpp:854-859` records the project being bitten by exactly this, on
`BP_Threat_C`** — verbatim: *"a Blueprint instance re-initialises its components from the
Blueprint archetype after the native constructor runs, so this write was discarded on
`BP_Threat_C` — **measured 180.0 on the Blueprint instance against 90.0** on a bare `AGNThreat`."*
⛔ The same mechanism is live for `HearingConfig->HearingRange`, whose assignment at `:867`
carries `:863-866`: *"at constructor time this is still the C++ default — a Blueprint's override
does not exist yet. That is why BeginPlay re-applies it."*

### 6.2 The byte-scan, run this session — and why it is **not** proof

`E:\GNight\Content\GN_Character\BP_Threat.uasset`, Latin1 byte-scan:

| Name | Hits |
|---|---|
| `StalkHearingThreshold` | **0** |
| `StalkAcceptanceRadius` | **0** |
| `ChargeHearingThreshold` | **0** |
| `bChargeOnLoudNoise` | **0** |
| `HearingRange` | **0** |
| `AttackDistance` | **0** |
| `GNFaceYawCompensationDeg` | ⛔ **0** |
| `DetectionByAffiliation` | **0** |
| `RetreatNavSnapRadius` | **0** |
| `HearingConfig` | **1** |
| **`GNThreat` (control)** | ✅ **20** |

⚠ **`BP_Threat.uasset` is 77 735 bytes** — ⛔ **not the "214 KB, 26.09 00:38" that
`GNThreat.h:193-194` states.** The Blueprint has been re-authored far smaller, so that
measurement's subject no longer exists in that form.

⛔ **The control proves the instrument works** (`GNThreat` = 20, `HearingConfig` = 1 — a real
component-template reference). ⛔ **And `WanderSpeed` / `StalkSpeed` / `ChargeSpeed` also return
0**, which is the expected shape for un-overridden properties.

⛔ **BUT — and this is the whole point — 0 hits is `CONSISTENT WITH` un-overridden, not proof of
it.** A Blueprint serialises **only differing** properties: an un-overridden property contributes
no name to the export at all, so its absence is **indistinguishable** from never having been
touched. ⛔ **And the sharpest evidence is against us:** `GNFaceYawCompensationDeg` = **0 hits**,
yet `GNThreat.cpp:856` documents it as *measured at 180.0 on the Blueprint instance*. So the one
override this project has **documented being bitten by** is **no longer present in the asset**.
That is consistent with "it was reverted" — and equally consistent with "the asset was re-authored
and the measurement no longer describes it."

⇒ **VERDICT: `UNVERIFIED`.** It needs a **CDO dump** — `GetDefault<AGNThreat>()` compared
property-by-property against `BP_Threat`'s CDO — which requires the editor. ⛔ **Out of this
lane's scope by construction** (READ-ONLY, no editor), and ⛔ **this must be the FIRST thing the
implementing lane does**, because if `BP_Threat` overrides any of the six, then §1's entire
numeric argument is being computed against values that never ran. ⛔ Note that the project has
already been bitten twice on this axis (`GNThreat.cpp:854-859`, `GNCharacter.cpp:273-280`'s
`bCanCrouch`), so it is a live hazard, not a theoretical one.

### 6.3 The full `UNVERIFIED` register for this change

| # | Item | Why it cannot be closed here | Closes by |
|---|---|---|---|
| 1 | ⛔ **BP override of the six tunables** | byte-scan is consistent-not-proof (§6.2); needs a CDO dump | editor, `GetDefault` vs BP CDO |
| 2 | **`bChargeOnLoudNoise == false` still tracks** | needs the §5.4 second assertion run | one editor-less test — **cheap, do it first** |
| 3 | **`ChargeCommitSilenceSeconds` named extraction** | is a change, not a measurement | §1.5's two lines |
| 4 | **Whether the crouch→track removal is *wanted*** | the comment at `GNThreat.cpp:1781-1785` states the opposite intent in plain words. ⛔ **This is an LO decision, not an agent's.** | ⛔ **ask** |
| 5 | **Any trace-based claim** | `AGENTS.md` §2.5: the editor MCP `line_trace_single` is broken (0/5 in the park) | PIE + `read` |
| 6 | **Whether cover props actually block `ECC_Visibility`** | needs geometry + a bake | §3.4's validity clause, in PIE |
| 7 | **`MapKey` count baseline** | ⛔ **§7 records my own count here as self-contradictory** — recount before quoting | one command |
| 8 | **`GAMEPLAY_LOOP.md`'s 300 cm band vs 990** | ⛔ the *arithmetic* is sound (990/300 = 3.3); the **`bInHideVolume` box it depends on does not exist** (3 comment hits, 0 code) | after a hide volume lands |

---

## 7. ⛔ Pointer corrections — including three in this lane's own brief

**Every row was re-derived this session. The source is correct in all 29 cases.**

### 7.1 The brief's pointers

| Brief said | Measured | Note |
|---|---|---|
| `GNCharacter.cpp` is 2 085 lines | ✅ **2 085** | brief correct |
| `GNCharacter.h` is 1 325 | ✅ **1 325** | brief correct; ⛔ three docs say 1 760 / 1 120 |
| `GNCharacter.h:1081` calls crouch *"hiding behind bushes and crates"* | ⛔ **`:1198`**; `:1081` is `}` | value `CrouchedNoiseMultiplier = 0.45f` at **`:1200`** |
| `GNFearToolsTests.cpp` … `GNFarToolsTests.cpp` | ⛔ the file is **`GNFearToolsTests.cpp`** | `GNFarTools*` matches **nothing** on disk |
| `GameplayParkTests.cpp:414-415` | ⛔ `:414` is `}` — **the sibling is right** | real anchors `:399-401`, `:432-438` |
| `GAMEPLAY_LOOP.md:574`'s 300 cm band | ⛔ `:570` is the drain condition; **`:574`** only says *"300 cm = `GDD.md:42`'s «3 м», verbatim"* | the file is at **`Research\GAMEPLAY_LOOP.md`**, not the repo root |
| `AAIController::OnPerceptionUpdated` does not exist in 5.8 | ✅ **CONFIRMED** | the project binds `UAIPerceptionComponent::OnTargetPerceptionUpdated` at `GNThreat.cpp:1391-1393` |
| `GNThreat.cpp:1776-1779`, `:1787`/`:1788`, `:1811`-ish, `:1937`/`:1942`, `:2146`, `:2172`, `:854-859`, `:850` | ✅ **all nine confirmed** | see §0.2, §1.5, §6.1 |

### 7.2 Stale pointers **inside the project's own source and tests** — nine found

| Pointer | Says | Actually | Note |
|---|---|---|---|
| `GNTestAccessors.h:123` | `GNThreat.cpp:1266` for `OnPerceptionUpdated` | **`:1759`** | and `:148` cites `:172`, `:150` cites `:1273` |
| `GNThreatPerceptionTests.cpp:113` | `GNThreat.cpp:1285` for the `LastNoiseTime` stamp | **`:1778`** | |
| `GNThreatPerceptionTests.cpp:15` | the gate is at `GNThreat.cpp:1293-1314` | **`:1786-1807`** | |
| `GNChaseTests.cpp:903` | *"Transcribed from `GNThreat.cpp:699-701`"* | **`:1786-1788`** | ⛔ and the transcription is of the **pre-change** form — see §2.3 |
| `GNChaseTests.cpp:2251` | `GNThreat.cpp:283` for `BeginPlay`'s `SetState(Wander)` | **`:1356`** | `SetState` is defined at `:1491` |
| `GNChaseTests.cpp:693` | `AISense_Hearing.cpp:144-149` | **`:143-150`** | off by one at the start |
| `GrandpaNightGameMode.h:227` | `GNThreat.cpp:700` for `AGNThreat::SetState` | **`:1491`** | |
| `GNUIStatics.h:205`/`.cpp:238` | `GNThreat.h:157` for `GetThreatState()` | **`:174`** | `:206` also stale for `IsThreatEnabled()` (actual `:177`) |
| `GNUIStatics.h:211-213` | `GrandpaNightGameMode.h:131-132`, `.cpp:43-45` | **`.h:995`**, **`.cpp:860`** | a 817-line miss |
| `GNCharacter.cpp:104` | `GNCharacter.h:508-518` for "binds no E / GNIA_Interact" | **`:625-635`** | `:103`'s citation of `:139` ✅ correct |
| `GNCharacter.cpp:2001-2002` | `GNThreat.cpp:700` and `:983` | **`:1787`** and **`:2172`** | `:2000`'s `GNThreat.h:67` ✅ correct |
| `GNCharacter.cpp:1515` | `TriggerDeath (GNCharacter.cpp:564)` | **`:2026`** | |
| `GNThreat.cpp:1519` | `GrandpaNightGameMode.cpp:138` / `:189` / `GNThreat.cpp:148` | ⛔ **not re-verified this session — `UNVERIFIED`** | flagged, not quoted |
| `GNThreat.h:193-194` | `BP_Threat.uasset` is *"214 KB, 26.09 00:38"* | **77 735 bytes** | see §6.2 |
| `GNThreatPerceptionTests.cpp:190`/`:193` | `GNThreat.cpp:30` / `:26-29` for `GNThreatStateName` | **`:35-46`** / **`:31-34`** | off by 5 |
| `GNThreat.h:169-170` / `GNCharacter.cpp:245-249` | the cover verb is at `GDD.md:43` | **`GDD.md:92`** | ⛔ `:43` is the **audio** item |

⛔ **The pattern is the finding.** Every stale `GNThreat.cpp` pointer clusters around `:283`,
`:700`, `:983`, `:1266`, `:1285`, `:1293-1314` — a **single pre-`2018c69` snapshot**. ⛔ That is
exactly how the brief's `:1776-1779` could be right while everything around it is wrong: **one
pointer was re-read from source, and the other thirty were inherited.** ⛔ It also means the
project's test files are **already** carrying pre-fix citations, so §7 is not a list of typos to
sweep later — it is evidence that **the tests' comments are not a reliable index to the code.**

### 7.3 Two self-corrections in this document

| I wrote | Correction |
|---|---|
| "`MapKey` calls: 12 … 8 + 11 = 19" | ⛔ **self-contradictory in the same cell.** The `for` loops at `:234-235` issue **8** calls; the singles are `:237`,`:238`,`:239`,`:240`,`:241`,`:249`,`:250`,`:253`,`:257`,`:264` = **10**. **Total = 18**, and with `InteractAction` = **19**. The `9` and the `8+11` were both wrong. **Recount before quoting this number.** |
| "`GNThreatStateName` at `:30`" | ⛔ **`:35-46`** — see §7.2 |

### 7.4 What was NOT done, stated plainly

- ⛔ **No build, no editor, no PIE** — the lane is READ-ONLY and the C++ change in §1.3 is
  **specified, not applied.** Every compile-level claim (`C2666` float/double `TestEqual`
  ambiguity, `bSuccessfullySensed` being `protected` at `AIPerceptionTypes.h:178`) is inherited
  from `GNThreatPerceptionTests.cpp:690-694` and `:141-150` and is **not re-verified here.**
- ⛔ **No geometry work.** The prior spec's prop table (§3.1 of that document) rests on `.umap`
  byte-scans that **this lane did not re-run**. ⛔ Its `SM_Park_Bin` / `SM_Park_Boulder`
  "on disk, not placed" rows are **carried forward as `UNVERIFIED`.**
- ⛔ **The `EGNHideState` enum is specified but its presentation is deliberately left to
  §3.5's constraint**, and no widget work was done because ⛔ no hiding widget exists (3 comment
  hits, 0 code — §3.5).
- ⛔ **`ChargeCommitSilenceSeconds` is proposed, not added.** It is a product change disguised as
  a refactor, and §1.5 says why it is needed rather than merely nice.

---

## 8. One-paragraph summary

The hiding mechanic has nothing to stand on, and the reason is a **four-line block sitting eleven
lines above a gate**: `GNThreat.cpp:1776-1779` writes `LastKnownNoiseLocation` / `LastNoiseLoudness`
/ `LastNoiseTime` / `bHasNoiseLocation` **unconditionally** on any successfully-sensed stimulus,
while the gates that decide what he *does* about it sit at `:1786-1788`. ⛔ A crouch at 0.2475 —
the cheapest gesture in the game, audible to `4000 × 0.2475` = **990 cm** — therefore stamps an
already-Stalking Grandpa with your exact position, and `:1937`/`:1942`/`:1944` walks him to it
with `StalkAcceptanceRadius` 440. The fix is two lines: **move the writes below the gates and make
both gates read `Stimulus.Strength`** (`:1777` currently makes them read the member by accident,
so a naive move makes a crouch stalk him against stale data) **and keep
`bChargeOnLoudNoise == false` tracking unconditionally** so the level's escape hatch stays an
escape hatch. ⛔ **The change is survived by nothing and breaks nothing, and that is the finding:**
across 28 test files, `LastKnownNoiseLocation` appears **3 times, all three inside `//` comments**,
`LastNoiseLoudness` **2 times, both in one comment**, `LastNoiseTime` **2 times, both inside
message strings**, and `bHasNoiseLocation` **not at all** — so §5 must supply its own positive
control (a walk at 0.55 **must** move the location, or the probe reports `UNVERIFIED` rather than
a verdict). ⛔ Two consequences need naming: crouch no longer refreshes `LastNoiseTime`, so
`GNThreat.cpp:2172`'s 3 s charge commit can fire 3 s after a sprint — and the prior spec's proposed
`HeuristicLinger = 3.0f` is **that same number**, so the fix is to name the commit's 3.0 s as
`ChargeCommitSilenceSeconds` and assert `HeuristicLinger > ChargeCommitSilenceSeconds` as a
**relation**; and crouch no longer overwrites `LastNoiseLoudness`, so the commit becomes *more*
available. The hide predicate must be a **derived** per-tick value (crouch is a toggle, cover is a
commitment) reading a **`ECC_Visibility` trace with both actors ignored** (the pawn's own capsule
blocks `Visibility` — `GNVerbDriver.cpp:1124-1127`: *"a probe that cannot fail is not a probe"*),
**velocity ≤ 40** (`GNCharacter.cpp:365`, the only true silence), and **`DistToPlayer > 220`**
(`:2146` is LOS-blind **and** `:1961` aims `Charge` at the *live* player, so occlusion alone saves
nobody) — and ⛔ it may **not** become a HUD label, because `GNUIStatics.h:217-224` puts a visible
threat readout on the DO NOT BUILD list and demands *"a directional AUDIO cue, never a pixel."*
⛔ **On input, reject both options in the brief:** not `CrouchAction` (a toggle posture against a
commitment, and crouch already broke once — `GNCharacter.cpp:103-108`) and ⛔ **not `V`**, because
`GDD.md:92` already names `Укрытие (E)` and `Research/ui_spec_2026-09-27.md:525` already files
**N-4** as *"Cover / interact on `E` — a new `GNIA_Interact` action + a `HideVolume` actor"*. Use
**`E` → `GNIA_Interact`**, which makes this a drop-in for N-4 rather than a fourth competing design.
⛔ And if a key is added at all, `GNFearToolsTests.cpp:1667-1668`'s hard-coded
`TestEqual(…, NumMapped, 9)` and its `Expected[]` at `:1582-1593` must both change — **and that
test cannot see the `BindAction` half (`:1543-1548`), so a mapped-but-unbound verb stays green**,
which is the exact defect the test was written to prevent (`:1516-1532`, peek: six tests, zero
reachability). ⛔ **Finally, the top `UNVERIFIED`:** all six tunables are
`UPROPERTY(EditAnywhere)` on a public actor and `GNThreat.cpp:854-859` records the project already
being bitten ("measured 180.0 on the Blueprint instance against 90.0") — and this session's
byte-scan of `BP_Threat.uasset` (77 735 bytes, ⛔ not the 214 KB `GNThreat.h:193` claims) returns
**0 hits** for all six *including* `GNFaceYawCompensationDeg`, with the control `GNThreat` at 20
proving the instrument works. ⛔ **0 hits is consistent with un-overridden, not proof of it** — a
BP serialises only *differing* properties, and the one override this project has *documented*
being bitten by is **no longer in the asset**, which is equally consistent with "reverted" and with
"re-authored". It needs a **CDO dump**, it is the first thing the implementing lane must do, and
if `BP_Threat` overrides any of the six then **every number in this document was computed against
values that never ran.**