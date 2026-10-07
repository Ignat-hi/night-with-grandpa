# Hiding mechanic — specification

**Lane W12-8, 2026-10-06. READ-ONLY lane; this file is its only output.**

Every `file:line` below was re-derived **in the authoring session** by reading the
source with `[System.IO.File]::ReadAllLines`. Where a widely-cited pointer disagrees,
both numbers are shown and the source is declared correct. Section 7 lists the
corrections, because this project's record is that **inherited pointers are the
dominant defect class**, not missing features.

---

## 0. The three constraints that shape this whole document

### 0.1 ⛔ There is no sight sense, so hiding cannot be a perception toggle

`AGNThreat` configures **one** sense. Measured this session:

- `GNThreat.cpp:906-910` — *"SIGHT IS DELIBERATELY UNTOUCHED. GDD.md:74 - he hunts by
  sound and is nearly blind (cataracts in both eyes). Nothing in this module configures
  `UAISenseConfig_Sight` at all (**zero references, measured**), so there is no sight
  channel for 'detect all' to accidentally open: this filter governs HEARING only."*
- `GNThreat.cpp:911-913` — the three `DetectionByAffiliation` flags are set on
  **`HearingConfig`**, not on a sight config.
- `GNThreat.cpp:918` — `Perception->SetDominantSense(UAISense_Hearing::StaticClass());`
  with the comment *"Hearing is Grandpa's world. Sight config intentionally absent."*
- A grep for `SightConfig|UAISenseConfig_Sight` across all of `Source/GrandpaNight`
  returns **zero matches**. Confirmed, not inherited.

**Consequence — this is the load-bearing design constraint of the document.**
A `UAISenseConfig_Sight` toggle is not an option, because there is nothing to toggle.
"Player is hidden" cannot be implemented as "Grandpa stopped seeing you". It must be
implemented through **geometry (a real occlusion trace), the loudness ladder, and the
proximity gate** — the three channels that actually exist.

This is a *feature* of the design, not a compromise: `GNThreat.h:2` states the design
intent outright — *"Hunts by SOUND (AI Perception / hearing). Sight is nearly useless to
him — old, wet eyes."* A hiding mechanic that made him suddenly able to see would
contradict the antagonist's own header comment.

### 0.2 ⛔ The proximity kill is LOS-blind, so occlusion alone cannot save you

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

`AttackDistance = 220.0f` (`GNThreat.h:102`). **There is no occlusion test in this
branch.** A player fully behind a planter, with a blocked trace, dies at 220 cm.
Therefore `DistToPlayer > AttackDistance` is a **necessary** condition of `Hidden`, not
an optional refinement — and any design that reports "you are hidden" while he is inside
220 cm is reporting a falsehood the game will punish one frame later.

### 0.3 ⛔ The park frame is unsettled, so the spec is position-free

Three mutually inconsistent accounts of where the park is (PIE pawn at
`(-2500, 4400, 100)`, 2900 cm north / 700 cm west of the wall ring; an authored plan at
`PLAYER_START=[2100,-2100]`; and the ring itself). **Settled in neither direction.**

Two measured facts make the correct response *cheap* rather than merely *cautious*:

1. **`_staging/park_census.json` records no positions at all.** Every `loc` and `scale`
   field is an empty array — `{"class":"StaticMeshActor","label":"StaticMeshActor_18",
   "loc":[],"mesh":"SM_fern_02","scale":[]}`. The census answers **what** exists and
   **how many**, and **never** **where**. So the geometry contract below is built on the
   census's actual product rather than working around a gap in it.
2. **A hiding spot does not need a position to be specified.** It needs a *mesh
   identity* and *a validity predicate*. Positions are a level-authoring consequence.

---

## 1. What exists today (measured, not assumed)

### 1.1 No hiding mechanic exists — confirmed by absence, not by not looking

| Searched for | Where | Result |
|---|---|---|
| `Hide`, `Hiding`, `HideSpot`, `EGNHide`, `Cover` | `Source/GrandpaNight/**` | **0 hits** |
| Hiding-spot actor/component/type | `Source/GrandpaNight/**` | **0 hits** |
| Test naming a hiding verb | `Source/GrandpaNight/Tests/**` | **0 hits** |

The mechanic has no C++, no authored geometry, and no test. `GNCharacter.h:1081`
carries the design intent in a comment and nothing else:

```cpp
/** Crouch halves emitted noise — hiding behind bushes and crates. */
UPROPERTY(EditAnywhere, Category = "Grandpa|Noise")
float CrouchedNoiseMultiplier = 0.45f;
```

That comment is the closest thing to a hiding design in the codebase, and it is a
comment. Note what it says: hiding is currently **crouching**, and it is described in
terms of *noise*, not *concealment*.

### 1.2 The loudness ladder, re-derived (every number measured this session)

| Quantity | Value | `file:line` |
|---|---|---|
| `FootstepNoiseLoudness` | **0.55** | `GNCharacter.h:1079` |
| `CrouchedNoiseMultiplier` | **0.45** | `GNCharacter.h:1083` |
| `SprintNoiseLoudnessMultiplier` | **3.0** | `GNCharacter.h:745` |
| `LandingNoiseLoudness` | **0.90** | `GNCharacter.h:1104` |
| `DyingFlashlightNoiseLoudness` | **0.35** | `GNCharacter.h:703` |
| `StalkHearingThreshold` | **0.30** | `GNThreat.h:51` |
| `ChargeHearingThreshold` | **0.75** | `GNThreat.h:67` |
| `HearingRange` | **4000.0** | `GNThreat.h:98` |
| `AttackDistance` | **220.0** | `GNThreat.h:102` |
| `StalkAcceptanceRadius` | **440.0** | `GNThreat.h:60` |
| `bChargeOnLoudNoise` | **true** | `GNThreat.h:76` |

Gait arithmetic is owned by one function, `AGNCharacter::GetGaitNoiseLoudness`
(`GNCharacter.cpp:1202-1217`), and its own comment (`:1204-1208`) states it is a
deliberate **read-only mirror** of `EmitFootstepNoise` (`:1624`), same three lines, same
order, same precedence. ⛔ **Any new hiding arithmetic must read this getter, never a
literal.** That is the module's own rule and `GNVerbDriver.h:47-49` repeats it: *"read
off the pawn's own getter, never a literal here."*

Audible radius is **`HearingRange * Loudness`**, linear, per `GNThreat.h:82-86`
(`AISense_Hearing.cpp:147` tests `DistToSoundSquared > HearingRangeSq * Square(Loudness)`).

| Emitter | Loudness | vs Stalk 0.30 | vs Charge 0.75 | Audible radius @4000 |
|---|---|---|---|---|
| **Standing still** | **0 — no emission** | never promotes | never promotes | **0 cm** |
| Crouch-walk | 0.55 × 0.45 = **0.2475** | **below** | below | **990 cm** |
| Dying flashlight | **0.35** | above | below | 1400 cm |
| Walk | **0.55** | above | below | 2200 cm |
| Landing | **0.90** | above | **crosses** | 3600 cm |
| Sprint | 0.55 × 3.0 = **1.65** | above | **crosses** | 6600 cm |

Two of these rows are the entire mechanic:

- **Standing still emits nothing.** `GNCharacter.cpp:355` gates the whole footstep
  block on `!bDead && GetVelocity().Size() > 40.0f`. A velocity of 0 does not reach
  `EmitFootstepNoise()` at `:361`. This is the *only* true silence in the game, and it
  is not a tunable — it is the emission gate.
- **A crouch is silent but not absent.** 0.2475 < 0.30, so a crouch **never promotes
  him out of Wander** (`GNThreat.cpp:1788`). But `GNThreat.cpp:1776-1779` runs
  **unconditionally on any successfully sensed stimulus**, before the promotion gates:

  ```cpp
  LastKnownNoiseLocation = Stimulus.StimulusLocation;   // :1776
  LastNoiseLoudness      = Stimulus.Strength;          // :1777
  LastNoiseTime          = GetWorld()->GetTimeSeconds(); // :1778
  bHasNoiseLocation      = true;                       // :1779
  ```

  The source says so at `:1781-1785`: *"A below-threshold noise still refreshes the
  tracking above — if he is already Stalk he does hear a crouch and will creep to it —
  it just does not promote him out of Wander."* ⛔ **So crouching within 990 cm of an
  already-Stalking Grandpa hands him your exact position.** Crouching is the *cheapest*
  noise, not zero noise, and that asymmetry is what makes hiding risky rather than free.

### 1.3 The patience window

Two timers define how long "hiding" can possibly last, both in `TransitionCheck`
(`GNThreat.cpp:2075`):

- **Wander forgets after 16 s** — `:2157-2162`: `if (StateTimer > 16.0f)` clears
  `LastKnownNoiseLocation` and `bHasNoiseLocation`.
- **Stalk goes cold after 14 s** — `:2166-2170`: `if (StateTimer > 14.0f) SetState(Wander)`.
- **Stalk → Charge needs 3 s of silence AND loudness** — `:2171-2184`, gated on
  `(!bChargeOnLoudNoise || LastNoiseLoudness >= ChargeHearingThreshold)`. The comment at
  `:2174-2177` records that this branch *"used to fire on silence alone"*.

⛔ **The consequence is a hard ceiling: a crouched, motionless player can never be
charged *from a crouch***, because 0.2475 < 0.75. The worst a hiding player can suffer is
a **Stalk**, which resolves to `Wander` after 14 s. **14 seconds is the hiding window**,
and it is a measured consequence of existing code, not a number this spec invents.

---

## 2. The three states

### 2.1 Architecture: a **derived** state, not a latched mode

⛔ **Do not add a stored `EGNHideState` that gameplay writes.** The codebase's own
idiom for a continuously-recomputed condition is a *derived* value: `bSprintActive`,
`bStaminaExhausted` (`GNCharacter.h:1049`), `PeekBlend` (`:601`), and `IsChoseSprintActive()`.
A latched mode would need invalidation logic for every way the world can change under
it — and the world changes constantly here, because **he walks**. He was inside your
cover's occlusion cone a second ago and is not now.

So: one pure function, evaluated per tick, returning an enum, plus one small amount of
latched state only where hysteresis is genuinely wanted.

```cpp
// GNCharacter.h — new, mirroring the existing accessor shape at :426
UENUM(BlueprintType)
enum class EGNHideState : uint8
{
    Exposed,   // trace clear to Grandpa's eye position
    Partial,   // trace blocked, but he holds a noise position inside this spot
    Hidden     // trace blocked AND no fresh noise AND he is outside AttackDistance
};

/** Pure. Reads geometry + the threat's own public state; writes nothing on the pawn
 *  except the returned value. The single place "am I hidden" is decided. */
EGNHideState EvaluateHideState() const;
```

**Why this shape.** `GNThreat` already exposes everything the predicate needs without a
new accessor: `GetThreatState()` (`GNThreat.h:174`) and the two thresholds. The one
thing it does *not* expose is `LastKnownNoiseLocation`, which is why §3.4 names a
single accessor addition rather than reaching in.

### 2.2 The transitions

```
                 ┌──────────────────────────────────────────────┐
                 │                                              │
   (any state) ──► HIDDEN ──[trace clears]──► PARTIAL ──[noise   │
        ▲          │   ▲                     │   ▲          inside │
        │          │   │                     │   │           spot] │
        │          │   │  [noise goes cold   │   │              ▼   │
        └──────────┘   └── > HeuristicLinger]┘   └────────► EXPOSED
           [dist > AttackDistance                   
            and trace blocked]                      
```

| From → To | Condition | Source of truth |
|---|---|---|
| *→* **Hidden** | `ECC_Visibility` trace blocked by a valid hiding-spot mesh **AND** `GetVelocity().Size() <= 40.0f` **AND** `DistToPlayer > 220.0f` | §0.2, §1.2, §3.2 |
| **Hidden → Partial** | trace clears (he stepped out of your cone) | geometry |
| **Hidden → Exposed** | `DistToPlayer <= 220.0f` — **immediate, no grace** | `GNThreat.cpp:2146` |
| **Partial → Hidden** | trace blocks again **AND** `Now - LastNoiseTime > HeuristicLinger` | §3.4 |
| *→* **Exposed** | trace clear | geometry |

⛔ **`Hidden → Exposed` on proximity must have zero hysteresis.** The proximity kill
(`GNThreat.cpp:2146`) has no grace period of its own; a hiding UI that lingers one tick
in `Hidden` while he is at 220 cm would be reporting a state the game has already ended.

### 2.3 Costs — and why the transition is the dangerous part

| | Cost |
|---|---|
| **Entering** a spot | ⛔ **the loudest moment of the mechanic.** Any drop, hop or scramble emits `LandingNoiseLoudness` **0.90**, which **crosses `ChargeHearingThreshold` 0.75** and charges him outright. Walking in emits 0.55 and stalks. |
| **Staying** | **0 emitted noise**, provided velocity stays ≤ 40. But see `HeuristicLinger` — below the 0.30 gate is not the same as unheard. |
| **Leaving** | stand-up emits at walk **0.55** ≥ 0.30, so **leaving always re-tells him where you are**, even if he had already lost you. |
| **Time** | bounded at ~**14 s** (§1.3). No stamina cost — hiding is the one safe place to stand still, and the pool is shared with listen (0.35/s, `GNCharacter.h:788`) and sprint. |

**The risk gradient, stated plainly:** the *quietest* state is also the one whose
**entry and exit are both audible**, the loudest of which (a 0.90 landing) escalates
straight to Charge. A player who hides well is a player who plans the approach *before*
committing. That is the intended shape — it matches `GDD.md:40`'s «Тихо двигайся» being
made real by the ladder rather than by a stealth flag.

---

## 3. Geometry contract

### 3.1 Props that demonstrably exist — two corrections to the lane brief

⛔ **The brief listed four prop families as "exist as actors". Two of them do not
appear in any level.** Measured by ASCII byte-scan of the `.umap` name tables (the
technique `AGENTS.md` §4 endorses for `CA_GN_Cloak`), cross-checked against a recursive
`Content/` asset search:

| Prop | `.uasset` on disk | `L_ParkNight` | `Factory` | `Tower` | `Home` | Verdict |
|---|---|---|---|---|---|---|
| `SM_Park_PlanterA/B/C`, `SM_Park_PlanterClay` | ✅ 4 base | **16** | 0 | 0 | 0 | ✅ **placed** |
| `SM_Park_BenchWood` | ✅ | **2** | 0 | 0 | 0 | ✅ **placed** |
| `SM_Park_Planter__*` / `SM_Park_Bench__*` sub-meshes | ✅ 8 / 18 | (import sources) | | | | not placed |
| `ParkWall_E0-E3, N0-N4, S0-S3, W0-W3` | ❌ none | **17** | 0 | 0 | 0 | ✅ 17 names, **no asset on disk** |
| `SM_large_iron_gate` | ✅ `Art/PH_Props/` | **2** | 0 | 0 | 0 | ✅ **placed** |
| `AAA_Chain_01`…`_06` | ❌ **none anywhere** | **6** | 0 | 0 | 0 | ⛔ **names only** |
| `SM_Park_Bin` | ✅ 10 files | **0** | 0 | 0 | 0 | ⛔ **asset exists, NOT placed** |
| `SM_Park_Boulder` | ✅ 5 files (base 1 606 138 B) | **0** | 0 | 0 | 0 | ⛔ **asset exists, NOT placed** |
| `SM_IndCatwalk` | ❌ none | 0 | 0 | 0 | 0 | ⛔ **confirmed phantom** |
| `ParkWallLamp` | ❌ none | 0 | 0 | 0 | 0 | ⛔ **confirmed phantom** |

The brief's two warnings are **confirmed exactly**: `SM_IndCatwalk` has 0 hits in all
four maps **and** no `.uasset`; `ParkWallLamp` has 0 hits in all four maps **and** no
`.uasset`. A third instance of the same species was found that the brief did not flag:
**`AAA_Chain_01..06` has 6 name-table hits in `L_ParkNight` and zero `.uasset` files
anywhere on `E:\GNight`** — byte-scanned as `AAA_Chain_*` against the whole tree. Per
`AGENTS.md` §4, *"a package's NAME TABLE keeps every name ever referenced"*, so these six
are references **without assets** and must not be treated as hiding-spot geometry.

⛔ **`SM_Park_Bin` and `SM_Park_Boulder` are the useful ones to call out.** Both are
fully imported and sitting on disk, and neither is in any level. They are the
*pre-staged raw material* for hiding spots, and §3.2's contract is built so that adding
them is a data change, not a code change.

### 3.2 The contract

**A hiding spot is not a new asset and not a new actor class.** It is a *derived
predicate over props that already exist*, enumerated by **mesh identity at runtime**.
This is the only design that survives §0.3, and it is also the cheapest.

```cpp
// GNCharacter.h — new, category "Grandpa|Hide"
/** Mesh names that may act as cover. Populated from the MEASURED set in §3.1 and
 *  deliberately position-free. A prop becomes cover by being named here, not by
 *  being placed anywhere in particular. */
UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
TArray<FName> HideSpotMeshes = {
    TEXT("SM_Park_PlanterA"), TEXT("SM_Park_PlanterB"),
    TEXT("SM_Park_PlanterC"), TEXT("SM_Park_PlanterClay"),
    TEXT("SM_Park_BenchWood"), TEXT("SM_large_iron_gate"),
};

UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
float HideSpotMinTopCm = 60.0f;   // below this you are not concealed
UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
float HideSpotMaxTopCm = 200.0f;  // above this you can see over it crouched

/** Seconds after his last noise during which a PARTIAL cover is still considered
 *  CONTAMINATED. Below the Stalk gate is not the same as unheard (§1.2). */
UPROPERTY(EditAnywhere, Category = "Grandpa|Hide")
float HeuristicLinger = 3.0f;     // == the same 3 s Stalk->Charge uses, GNThreat.cpp:2171
```

**Enumeration.** `TActorIterator<AStaticMeshActor>` filtered on
`StaticMesh->GetFName()` ∈ `HideSpotMeshes`. Three reasons this shape and not a placed
`AGNHideSpot` actor:

1. **The census cannot supply positions** (§0.3) — `loc` is empty for all 314 actors.
2. ⛔ **`find_actors(name=…)` filters on LABEL, not actor name** (`AGENTS.md` §2.5). An
   enumeration keyed on *labels* would silently return the wrong set, and it fails
   toward manufacturing work. Matching the **mesh asset name** is unambiguous and is
   what a test can assert against a CDO with no world at all.
3. It needs no `.uasset`, so it is authorable in a lane that may not open the editor —
   the same constraint that decided `AGNVerbDriver` is an `AActor` spawned from C++
   (`GNVerbDriver.h:70-73`).

**Validity predicate** (all three, each load-bearing):

| Check | Why |
|---|---|
| world-bounds `Max.Z − Min.Z` within `[HideSpotMinTopCm, HideSpotMaxTopCm]` | a kerb (too low) does not conceal; a wall you cannot see over at crouch height does, but neither must be assumed |
| `StaticMesh` blocks `ECC_Visibility` | the spot must be able to block the very trace that defines the state, or `Hidden` is unfalsifiable |
| bounds contain the crouched player capsule top | *"behind"* is not the same as *"near"* |

### 3.3 The occlusion trace — reusing a proven idiom, not inventing one

⛔ **There is already a correct LOS-trace idiom in this module, twice.** Following
`AGENTS.md` §2.6 ("do not invent an architecture"), the hiding trace copies it:

- `GNAudioDirector.cpp:1343-1349` — footstep surface probe on `ECC_Visibility`, with the
  comment at `:1347-1348`: *"ECC_Visibility because it is the channel a footstep cares
  about: it answers 'what is under the boot', not 'what can the player's body hit'."*
- `GNVerbDriver.cpp:1118-1139` — floor probe, same channel, and the **critical guard** at
  `:1124-1127`: *"The pawn itself must not be its own floor. A character capsule blocks
  Visibility, so without this the trace started just above the pawn would find the pawn
  and every level would look like solid ground — **a probe that cannot fail is not a
  probe**."*

```cpp
FCollisionQueryParams Query(SCENE_QUERY_STAT(GNHideOcclusion), /*bTraceComplex=*/false);
Query.AddIgnoredActor(this);                       // the player — mandatory, per above
Query.AddIgnoredActor(GrandpaThreat);              // his capsule is not his own cover
FHitResult Hit;
const bool bBlocked = World->LineTraceSingleByChannel(
    Hit, ThreatEyeLocation, CrouchedHeadLocation, ECC_Visibility, Query)
    && Hit.GetActor() != nullptr
    && HideSpotMeshes.Contains(Hit.GetActor()->GetClass() == AStaticMeshActor::StaticClass()
        ? Cast<AStaticMeshActor>(Hit.GetActor())->GetStaticMesh()->GetFName() : NAME_None);
```

⛔ **A negotiable point of honesty.** `AGENTS.md` §2.5 records that the editor MCP's
`line_trace_single` *"returns `null` at 0/5 points in the PARK"* and is therefore
broken. **That is the MCP Python tool, not C++.** It is not evidence about
`UWorld::LineTraceSingleByChannel`, which the shipping code already calls twice
(`GNAudioDirector.cpp:1349`, `GNVerbDriver.cpp:1139`). But it does mean **no part of
this mechanic can be verified through the editor MCP**, and §4.6 carries that as a
stated gap rather than pretending otherwise.

### 3.4 The one accessor this needs on `GNThreat`

`Partial` requires knowing whether he holds a *fresh* noise position inside the spot.
`GNThreat` exposes `GetThreatState()` (`GNThreat.h:174`) but not `LastKnownNoiseLocation`
(⚠ written `:1776`, read `:2173`, `:2160`). Add exactly one public getter, following the
existing tuning-getter shape (`GNCharacter.h:429-438`):

```cpp
UFUNCTION(BlueprintPure, Category = "Grandpa|State")
FVector GetLastKnownNoiseLocation() const { return LastKnownNoiseLocation; }

UFUNCTION(BlueprintPure, Category = "Grandpa|State")
float GetLastNoiseTime() const { return LastNoiseTime; }
```

⛔ **Do not reach into the private member from a test.** `GNTestAccessors.h:14-27`
documents the three rejected alternatives (make public / 25 friends / one friended
struct per class) and adopts the third. If a *test* needs anything beyond these two
getters, it goes through `FGNThreatTestAccessor` (`GNTestAccessors.h:113-159`), never a
new friend.

### 3.5 What the geometry contract deliberately does NOT contain

- **No positions.** §0.3. The `ParkWall_*` ring, the gate and the planters are named;
  none is placed by this document.
- **No `AGNHideSpot` actor, no `.uasset`.** Same reason as `AGNVerbDriver.h:70-73`.
- **No `SM_Park_Bin` / `SM_Park_Boulder` placement.** They are §3.1-correct as *assets*;
  adding them to the level is a separate editor-lane decision that this spec enables but
  does not make.

---

## 4. Tests

⛔ **The two project-wide rules this list is written against.**

**(a) Read the comment above the assertion.** Four tests asserted the opposite of their
own stated design (`AGENTS.md` §3 trap 8), including one whose comment read
*"CHARACTERISATION, and it is TRUE at the shipped values"* while the assertion said
`TestFalse(StandOff < Lethal)`. Every assertion below therefore carries its own design
claim in the message string, in the style the module already uses.

**(b) An assertion impossible for any input is a typo.** `GameplayTower…VerticalBound…`
asked for `340 > 400 && 340 < 420` — unsatisfiable, and `gameplay_tower_2026-09-30.md:345`
had already written *"340 > 400? No:"*. Every inequality below is checked to be
satisfiable **before** being proposed.

### 4.1 ⛔ The load-bearing claim

> **A hiding mechanic with no key is unplayable and green.** Peek was "fully built and
> fully tested since 26.09 — `SetPeeking`, `OnPeekingChanged`, `PeekMaxDuration` 2.5 s,
> the FOV offset, the camera move, the battery cost, the listen-interlock — and SIX tests
> drove it. **None of them could have noticed that no player could ever reach it**,
> because all six call `SetPeeking(true)` DIRECTLY, bypassing the input layer entirely.
> The verb was unreachable and the suite was green."
> — `GNFearToolsTests.cpp:1522-1527`, verbatim, above the test it describes.

**So the load-bearing claim of this document is: *the test that protects hiding is the
one that must fail when the binding is removed*, and that test is
`NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey`** — **provided the design takes
recommendation A in §5. If recommendation A is taken, that test is untouched and
proves nothing about hiding**, which is why A is stated as a choice with a cost, not
smuggled in as free.

### 4.2 The test list

All Tier-1 (CDO / no world / no PIE) unless marked. This matters: `GNFearToolsTests.cpp:1538-1541`
— *"Reading the CDO means the assertion needs no world, no spawn, and no PIE — so it
cannot be one of the Tier-2 tests that silently does not run headless."*

| # | Test | Asserts | Tier |
|---|---|---|---|
| 1 | `…GNFearTools.Hide.NoVerbIsAdded` | `UE_ARRAY_COUNT` of mapped actions is unchanged **and** no `HideAction` subobject exists on the CDO. **Guards recommendation A as a decision, so a future lane cannot quietly add a key.** | 1 |
| 2 | `…Hide.CrouchIsBelowStalkButNotZero` | `GetGaitNoiseLoudness(false,true)` **> 0** && **< StalkHearingThreshold` | 1 |
| 3 | `…Hide.CrouchStillFeedsHisTracking` | 0.2475 < 0.30 **AND** `bHasNoiseLocation` would be written — asserted by driving `FGNThreatTestAccessor::ReportNoise` and checking the state does **not** promote, while documenting that the location write is unconditional (`GNThreat.cpp:1776-1779`). **This is the test that stops hiding being free.** | 1 |
| 4 | `…Hide.LandingCrossesCharge` | `GetLandingNoiseLoudness()` **>= `ChargeHearingThreshold`** — entry is the dangerous moment (§2.3) | 1 |
| 5 | `…Hide.StillnessEmitsNothing` | The `GetVelocity().Size() > 40.0f` gate at `GNCharacter.cpp:355` is the only silence; assert `EvaluateHideState()` requires it. Reads the source constant, not a duplicated literal. | 1 |
| 6 | `…Hide.ProximityBeatsOcclusion` | `AttackDistance` (220) is compared with **no** occlusion term — asserted as a *negative*: the hiding predicate must contain a `DistToPlayer > AttackDistance` conjunct. Models §0.2 directly. | 1 |
| 7 | `…Hide.PatienceWindowIsFourteenSeconds` | `Stalk` → `Wander` at 14 s (`GNThreat.cpp:2166`) and `Wander` forget at 16 s (`:2157`). Asserts the hiding window is bounded, so "hide forever" is not a claim this spec makes. | 1 |
| 8 | `…Hide.SpotMeshesAreAllResolvable` | Every name in `HideSpotMeshes` matches a real `.uasset` basename under `Content/Art/`. **This is the `SM_IndCatwalk` / `AAA_Chain_01..06` guard** — the failure mode this project actually has. | 1 (filesystem) |
| 9 | `…Hide.NoNameableSpotIsPhantom` | Asserts `HideSpotMeshes` contains **neither** `SM_IndCatwalk` **nor** `AAA_Chain_01`, the two measured phantom classes (§3.1). Cheapest possible regression against the known defect. | 1 |
| 10 | `…Hide.PartialNeedsTheLingerThreshold` | `Partial` ⇔ trace blocked **AND** `Now − LastNoiseTime <= HeuristicLinger`; `Hidden` requires the strict `>`. Asserts the asymmetry — the two states differ by a timer, not by a flag. | 2 |
| 11 | `…Hide.ProximityKillIsStateGuarded` | `bCanKillByProximity` is true only in Wander/Stalk/Charge — so **Retreat is a safe state to be near him in**, and hiding should not fight it. Regression on the `:2137-2140` fix. | 1 |
| 12 | PIE | A real night logs `hide state=Hidden` with a blocked trace and `dist > 220`. **Not a unit test** — mirrors `GNFearToolsTests.cpp:1689-1692`: *"A dying flashlight actually makes Grandpa stalk. Needs a running UAIPerceptionSystem, i.e. a game."* | PIE |

⛔ **Test 8 and 9 exist because this project's real failure mode is a name that looks
right.** Four instances in this document alone: `SM_IndCatwalk`, `AAA_Chain_01..06`,
`SM_Park_Bin`/`SM_Park_Boulder` (asset-but-unplaced), and `ParkWallLamp`.

### 4.3 ⛔ If a key IS added (recommendation B), two test edits are mandatory

`GNFearToolsTests.cpp:1667-1668` contains a **hard-coded count**:

```cpp
TestEqual(TEXT("the character declares exactly nine input actions"), NumMapped, 9);
```

Adding a 10th verb fails this **and** the per-row `Unmapped` check at `:1638-1647`. So
recommendation B requires, at minimum:

1. a 10th row in the `Expected[]` table (`:1582-1593`) — its comment at `:1570-1573` is
   an explicit instruction: *"add a verb here, and the test starts checking it. Do not add
   a verb to the character and forget this table — that is precisely the omission that
   left peek unbound for six days."*
2. **the literal `9` → `10` at `:1668`**, and the prose at `:1664-1666` updated.

⛔ **And the test still cannot see the `BindAction` half.** `GNFearToolsTests.cpp:1543-1548`
states it plainly: *"The one thing this CANNOT see … the `BindAction` half.
`SetupPlayerInputComponent` only runs on a possessed pawn."* So a verb can be **mapped
but unbound** and stay green. Recommendation B therefore needs a **13th `BindAction`
count** assertion (currently 13 bindings at `GNCharacter.cpp:689-708`) that does not
exist today. That gap is independent of hiding and is worth closing on its own.

---

## 5. The verb decision, stated as a choice

### Recommendation A — ⛔ **no new key. No new verb.** (recommended)

Reuse `CrouchAction` (`GNCharacter.cpp:224`, key `C` at `:248`, one `BindAction` at
`:701`). Hiding is a *state of crouching near cover*, not an input.

**Grounds, all measured:** the codebase already has 9 actions and a test that hard-codes
that number; `GNCharacter.h:1081` already describes crouch as *"hiding behind bushes and
crates"*; and `CrouchedNoiseMultiplier` already exists solely to serve it.

**Costs, stated honestly rather than hidden:**
- The player gets no explicit "I am hiding" affordance — they must read the cover from
  geometry. That is a **real UX cost** and arguably the wrong call for a horror game
  where legibility is the whole point.
- **The occlusion trace runs every tick for every player near cover.** Cheap, but it is
  per-frame work on a shipping path.
- ⛔ **`EveryVerbHasAKey` proves nothing about hiding under A** (§4.1). The regression
  guard becomes test #1 instead.

### Recommendation B — new verb, key `V`

`V` is the first free letter: `W A S D` + arrows (`:232-233`), `Mouse2D/X/Y` (`:235-237`),
`F` (`:238`), `LeftControl` (`:239`), `Q` (`:247`), `C` (`:248`), `LeftShift` (`:251`),
`SpaceBar` (`:255`), `Escape` (`:262`). The test's own note at `:1655-1656` records that
`E` is reserved by README 3 for hold-breath.

The three calls B needs, in the exact idiom and at the exact positions:

```cpp
// GNCharacter.cpp, beside :226 (8 actions -> 9)
HideAction = MakeAction(TEXT("GNIA_Hide"), EInputActionValueType::Boolean);
// GNCharacter.cpp, beside :255
IMC->MapKey(HideAction, EKeys::V);
// GNCharacter.cpp, inside SetupPlayerInputComponent's :689-708 block
EIC->BindAction(HideAction, ETriggerEvent::Started,  this, &AGNCharacter::HandleHideStart);
EIC->BindAction(HideAction, ETriggerEvent::Completed, this, &AGNCharacter::HandleHideEnd);
```

**`Started`+`Completed` (hold), not `Started` alone.** That is the `Listen`/`Peek`
pattern (`:692-693`, `:699-700`), and `Peek`'s own comment at `:694-698` says why:
*"peek is a held posture with a `PeekMaxDuration` timer."* A hiding spot is a held
posture too. **Not `Started` alone** — that is `Crouch`'s toggle shape (`:701`, impl
`:1082-1092`) and would make hiding a mode needing the invalidation logic §2.1 rejects.

⛔ Plus the two mandatory test edits in §4.3, plus the missing `BindAction`-count test.

**Either way: the §4.2 tests are identical.** The verb decision affects §5 and §4.3 only.

---

## 6. What is blocked, and on what

### 6.1 ✅ Implementable **now**, before the park frame is settled

| Item | Why it is unblocked |
|---|---|
| `EGNHideState` enum + `EvaluateHideState()` | Pure function over the pawn and the threat. No positions. |
| The three states and their transitions (§2.2) | Derived from code already read |
| `HeuristicLinger` + the two `GNThreat` getters (§3.4) | Two one-line accessors |
| Loudness contract (§1.2) | All five numbers re-derived from source this session |
| The `Hidden → Exposed` proximity rule (§0.2) | `AttackDistance` is a `GNThreat.h` constant, not a map fact |
| Tests 1-11 (§4.2) | All Tier-1; none reads a `.umap` |
| Test 8/9's phantom guard | Reads `Content/` filenames, not level contents |

### 6.2 ⛔ Blocked **on the park frame** (three inconsistent accounts, §0.3)

| Blocked item | Blocked on |
|---|---|
| **How many hiding spots the park actually has** | Needs actor positions. The census has **none** — all 314 `loc` fields are empty. Requires an editor-lane census that reads *transforms*. |
| **Whether the ring is even in play space** | If the pawn at `(-2500, 4400, 100)` is genuinely outside the `ParkWall_*` ring, the ring is not cover and the level's whole safety envelope is a different question. |
| **Which prop is the *first* authored spot** | Needs a walkable position. Cannot be specified here without inventing a frame. |
| **Whether `SM_Park_Bin` / `SM_Park_Boulder` get placed** | They are assets, not actors (§3.1). An editor decision, and it may be moot if the ring moves. |

### 6.3 ⛔ Blocked on something *other* than the frame

| Blocked item | Blocked on |
|---|---|
| **Any verification through the editor MCP** | `line_trace_single` returns `null` at 0/5 points in the park (`AGENTS.md` §2.5). The C++ trace is a different instrument, but the MCP cannot check it. |
| **Perception-pipeline proof of hiding** | Same limit as `GNThreatPerceptionTests`: a synthesised stimulus **deliberately bypasses** `UAISense_Hearing`'s distance **and occlusion** (`GNTestAccessors.h:131-136`). So the honest coverage claim is **"the state machine and the occlusion predicate"**, never "the hearing occlusion". Occlusion-by-hearing is the engine's, and only a live night settles it. |
| **Whether the hearing sense actually attenuates through cover in-game** | ⛔ **This is the largest open risk in the document and I am not going to paper over it.** The entire "hidden" premise assumes an occluded sound is quieter or shorter-ranged. `UAISense_Hearing` does distance attenuation and honours a per-event `MaxRange`, but **whether a wall between them attenuates a `ReportNoiseEvent` at all is an engine behaviour this project has never measured.** If it does not, then `Hidden` protects the player from nothing except *their own silence* — which reduces this mechanic to "stand still", and §2.3's risk gradient is the only thing left. **Recommendation: measure this before building anything else.** It is one PIE night: emit a crouch at 0.2475 with and without a `Planter` between the pawn and `BP_Threat`, and read whether `LastKnownNoiseLocation` moves. |

---

## 7. Corrections to inherited pointers, made in this session

Recorded because the pattern is the finding. Each was measured with
`[System.IO.File]::ReadAllLines` today, not read from a brief.

| Claim | Inherited | **Measured** |
|---|---|---|
| `OnPerceptionUpdated` | `:1266` / `:1393` | **`:1759`** |
| Charge gate | `:1295` / `:1420-1421` | **`:1787`** |
| Stalk gate | `:1303` / `:1422` | **`:1788`** |
| `GNThreat.cpp` length | (unstated) | **2206 lines** (`GNCharacter.cpp` 1760, `GNCharacter.h` 1120, `GNThreat.h` 410) |
| footstep velocity gate | `:308` | **`:355`** |
| `EmitFootstepNoise()` call | `:310-311`, `:1646` | **`:361`**, ReportNoiseEvent **`:1693`** |
| `ReportNoiseEvent` sites | `:1620`/`:1625` | **`:1693`** and **`:1698`** (2 sites — the count was right) |
| input actions | 9 | **9** ✅ — `:219-226` (8) + `:261` |
| `BindAction` | 13 | **13** ✅ — `:689-708` |
| `StalkHearingThreshold` 0.30 | `GNThreat.h:51` | **`:51`** ✅ |
| `ChargeHearingThreshold` 0.75 | `GNThreat.h:67` | **`:67`** ✅ |

⛔ **The stale pointers are not only in the docs — they are in the source comments.**
`GNTestAccessors.h:123` cites `OnPerceptionUpdated` at **`GNThreat.cpp:1266`**, and
`GNVerbDriver.h:16-19` cites it at **`:1393`** with gates at **`:1420-1421`**/`:1422`,
`GNCharacter.cpp:308`, `:1646` and `:1651`. **All six are wrong; all are off by ~47-93
lines.** A reader who trusts a source comment is trusting a number that has not been
re-measured since the loudness wire landed. Per `AGENTS.md` §2.4, that is a hole in the
register, not a rounding error. **This spec cites no line it did not read today**, and
the two corrections above are flagged for a lane that owns those files — this lane does
not.

---

## 8. One-paragraph summary

There is no sight sense to switch off (`GNThreat.cpp:906-918`, zero `UAISenseConfig_Sight`
references), so hiding is implemented as a **derived three-state predicate** — Hidden /
Partial / Exposed — over three channels that genuinely exist: a real `ECC_Visibility`
occlusion trace (reusing the proven idiom at `GNAudioDirector.cpp:1349` and
`GNVerbDriver.cpp:1139`, including its mandatory ignore-the-pawn guard), the measured
loudness ladder (**stillness 0 → crouch 0.2475 < Stalk 0.30 → walk 0.55 → land 0.90 >
Charge 0.75 → sprint 1.65**), and the LOS-blind 220 cm proximity kill at
`GNThreat.cpp:2146` that makes distance a *necessary* condition rather than a nicety.
Hiding is risky rather than free because a crouch is silent to the **promotion** gate but
still writes `LastKnownNoiseLocation` unconditionally (`GNThreat.cpp:1776-1779`) inside
its 990 cm audible radius, because entering a spot emits a **0.90 landing that charges
him outright**, and because the whole window is capped at ~**14 s** by the Stalk go-cold
timer. The geometry contract names only props that demonstrably exist and places nothing:
`SM_Park_PlanterA/B/C`, `SM_Park_PlanterClay`, `SM_Park_BenchWood`,
`SM_large_iron_gate` (all placed), while **excluding** `SM_Park_Bin`/`SM_Park_Boulder`
(assets on disk, **0** name-table hits in all four maps), `AAA_Chain_01..06` (**6** hits,
**no `.uasset` anywhere**), and `SM_IndCatwalk`/`ParkWallLamp` (**0** and **0** — both
brief warnings confirmed). The load-bearing claim is `GNFearToolsTests.cpp:1522-1527`:
*peek was fully built, fully tested, unreachable, and green* — which is why recommendation
A adds **no key** (reusing `CrouchAction`) and, if B is chosen instead, why the
hard-coded `NumMapped == 9` at `GNFearToolsTests.cpp:1668` **and** the `Expected[]` table
at `:1582-1593` are both mandatory edits. The mechanic is implementable now; what the
unsettled park frame blocks is **only** the count and placement of spots — and the larger
open risk is not the frame at all but the unmeasured assumption that
`UAISense_Hearing` attenuates a `ReportNoiseEvent` through geometry, which if false
collapses this mechanic to "stand still".