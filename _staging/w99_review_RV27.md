# RV27 — read-only review: verb-driver, fall-guard, anim-hysteresis and perception tests

Lane: RV27. Read-only: no file under `Source/`, `Config/` or `Content/` was edited; no UBT run,
no editor launch, no test run. Everything below was measured by reading the current working
tree and, for engine behaviour, the engine source actually installed on this machine at
`E:\fortnite\UE_5.9\Engine\Source` (the path the fall-guard header cites,
`C:\Users\Ignat\UE5.8\UE_5.8\...`, exists but is EMPTY — measured this session).

Files reviewed line by line:

- `Source/GrandpaNight/Tests/GNVerbDriverTests.cpp` (1131 lines)
- `Source/GrandpaNight/Tests/GNVerbDriverFallGuardTests.cpp` (1175 lines)
- `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp` (1044 lines)
- `Source/GrandpaNight/Tests/GNThreatPerceptionTests.cpp` (728 lines)
- direct includes and exercised production: `GNVerbDriver.h/.cpp`, `GNThreat.h/.cpp`,
  `Character/GNCharacter.h/.cpp`, `Tests/GNTestAccessors.h`, `GrandpaNightGameMode.h/.cpp`

The two high-severity findings are both of the family this project has already been burned by:
an assertion that cannot fail, and a measurement that does not measure what its message says.

---

## RV27-01 [HIGH] The hold-closed assertion compares an array element with itself; it cannot fail

**Where:** `Source/GrandpaNight/Tests/GNVerbDriverTests.cpp:786` and `:813-815`

```cpp
786: const FGNVerbDriverBeatResult& Hold = Driver->GetBeatResults()[0];
...
813: Driver->AdvanceScriptTo(20.0f, Pawn);
814: TestEqual(TEXT("the hold closed on its own duration"),
815:     Driver->GetBeatResults()[0].HoldTicks, Hold.HoldTicks);
```

**Defect:** `Hold` is a reference into the live array. `GetBeatResults()` returns
`const TArray<FGNVerbDriverBeatResult>&` (`GNVerbDriver.h:598`), so line 815 compares
`BeatResults[0].HoldTicks` with `BeatResults[0].HoldTicks`. The assertion is true for every
possible implementation. The property it names — the one-second Walk hold stops reapplying once
script time leaves its window — is not tested anywhere in this file. A driver that kept
re-applying the closed hold forever would still pass.

This is exactly the class AGENTS.md §3 trap 8 records (tests that assert the opposite of their
own comment, or cannot fail). Here the comment is right and the assertion is empty.

**Fix:** take the element by value, so the second read has something independent to compare
against:

```cpp
const FGNVerbDriverBeatResult Hold = Driver->GetBeatResults()[0];
```

(drop the `&`). The later reads of `Hold.bStateReadBack` (`:809`) and `Hold.HoldTicks` (`:810`)
are unaffected — they already read the value before the second advance. With a copy, an
implementation that re-applies the stale hold increments the live `HoldTicks` and line 815 goes
red as intended.

---

## RV27-02 [HIGH] The retuned off-delay assertion is satisfied for every possible off-delay, including zero

**Where:** `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp:825` and `:856-861`

```cpp
825: const float SinceBlockStart = (Seconds < 1.0f) ? Seconds : (Seconds - 1.0f);
...
856: // The off-delay was retuned to 4.0 s and the leg is 8.0 s, so the walk must
857: // be held for at least the off-delay.
860:     TEXT("... (switch to idle at %.3f s into the leg)"), SwitchToIdleSeconds),
861: SwitchToIdleSeconds >= 4.0f);
```

**Defect:** the script is three blocks — `0..1` idle, `1..9` moving, `9..14` idle (`:808-809`).
`SinceBlockStart` assumes the second block is the only one after the first, so for the switch
that lands in the third block it computes `Seconds - 1.0`, not `Seconds - 9.0`. With the
retuned 4.0 s off-delay the switch happens at t≈13.0 and the recorded value is **12.0**, not the
**4.0** the message claims (the same message says the leg was 8.0 s long). More importantly, the
bound is one-sided and the wrong baseline inflates it: an off-delay of **0** switches at t=9.0,
records `9 - 1 = 8.0`, and `8.0 >= 4.0` passes. The same is true of the original
wrong-accumulator bug: it fires at t=9.0 and records 8.0. This assertion cannot detect either
the absence of the off-delay or the bug this file exists to pin, and it passed only because the
value it records is wrong.

**Fix:** measure from the real block start and make the bound two-sided:

```cpp
const float BlockStart = (Seconds < 1.0f) ? 0.0f
                       : (Seconds < 9.0f) ? 1.0f
                       : 9.0f;
const float SinceBlockStart = Seconds - BlockStart;
...
TestTrue(FString::Printf(
        TEXT("with the off-delay retuned to 4.0 s the walk must be held for it "
             "(switch to idle %.3f s into the idle leg)"), SwitchToIdleSeconds),
    SwitchToIdleSeconds >= 4.0f - 2.0f * FrameDt
    && SwitchToIdleSeconds <= 4.0f + 2.0f * FrameDt);
```

With the correct baseline the measured value is ~4.0 (frame-quantised); with the off-delay
removed it is ~0.0 and the test goes red. `SwitchToWalkSeconds` is unaffected — its block start
really is 1.0.

---

## RV27-03 [MEDIUM] "must not change how many times the pose changes" counts nothing

**Where:** `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp:862-867`

```cpp
866: TestEqual(FString(TEXT("retuning the delays must not change how many times the pose changes, only when")),
867:     SwitchToWalkSeconds >= 0.0f && SwitchToIdleSeconds >= 0.0f, true);
```

**Defect:** the assertion compares two booleans and asserts they are both true. No switch count
is computed anywhere in this sub-run, so the message's claim ("how many") is untested. The two
earlier assertions (`:840-853`, `:860-861`) already require both timestamps to exist, so this
line adds no coverage at all. A gate that cycled Walk/Idle several times inside the 8 s moving
leg would still set both variables on their first occurrences and pass.

**Fix:** count the changes in the sampling loop and assert the script's expected count of two
(one Idle->Walk at t≈3, one Walk->Idle at t≈13):

```cpp
int32 SwitchCount = 0;
...
    ++SwitchCount;              // next to the existing ++/-attribution work
...
TestEqual(TEXT("retuning the delays changes only WHEN, not HOW OFTEN: the retuned run switches exactly twice"),
    SwitchCount, 2);
```

With the wrong-accumulator bug the count is 1 (there is no return to idle), so the corrected
assertion also pins the defect rather than merely restating it.

---

## RV27-04 [MEDIUM] "the earliest beat in the night" is only compared against the torch

**Where:** `Source/GrandpaNight/Tests/GNVerbDriverTests.cpp:931-936`

```cpp
933: TestTrue(TEXT("the jump opens the Charge gate and is the earliest beat in the night"),
934:     Jump->StartTimeSeconds <= Torch->StartTimeSeconds);
```

**Defect:** the default script has nine rows (`GNVerbDriver.cpp:233-292`); the assertion
compares two of them. Any future row placed before the jump (at t<8) would not fail this test
unless it happened to be the torch. The claim "earliest in the night" is a statement about the
whole table and is not tested as one.

**Fix:** compare against the minimum over the installed script:

```cpp
float EarliestStart = TNumericLimits<float>::Max();
for (const FGNVerbDriverBeat& Row : Driver->GetScript())
{
    EarliestStart = FMath::Min(EarliestStart, Row.StartTimeSeconds);
}
TestEqual(TEXT("the jump is the earliest beat in the night"),
    Jump->StartTimeSeconds, EarliestStart);
```

This passes on the current data (jump at t=8, the next row is the torch at t=10) and fails on
any reordering.

---

## RV27-05 [MEDIUM] "the loudest gate-opener in the script" is not asserted and is false on the CDO values

**Where:** `Source/GrandpaNight/Tests/GNVerbDriverTests.cpp:937-943`

```cpp
938: TEXT("the jump's landing noise (%.4f) clears ChargeHearingThreshold (%.2f), so "
939:      "the early beat is the loudest gate-opener in the script"),
942: GetDefault<AGNCharacter>()->GetLandingNoiseLoudness()
943:     >= GetDefault<AGNThreat>()->ChargeHearingThreshold);
```

**Defect:** the assertion checks only that the landing noise clears the Charge threshold. It
does not compare against any other gate-opening beat, and the superlative is contradicted by the
script's own sprint row: the sprint's footstep loudness is
`FootstepNoiseLoudness 0.55 * SprintNoiseLoudnessMultiplier 3.0 = 1.65`
(`GNCharacter.h:1298`, `:964`), which is louder than the landing's 0.9 and is itself well above
the Charge threshold of 0.75. `GNVerbDriver.cpp:351` says so in the production comment:
"0.55 * 3.0 = 1.65 >= 0.75, the loudest verb in the game." The test message therefore asserts a
falsehood about the product while its assertion proves a weaker, true one — the trap-8 shape
where a message and its assertion disagree.

**Fix:** reword the message to what is actually asserted, or assert the superlative against the
sprint's derived loudness (which would require changing the message to name the sprint). Minimal
correct fix:

```cpp
TEXT("the jump's landing noise (%.4f) clears ChargeHearingThreshold (%.2f), so the "
     "no-movement beat opens the Charge gate without the velocity gate")
```

If the "loudest" claim is wanted, compute `GetGaitNoiseLoudness(false, /*sprinting*/ true)` and
compare — but then the landing is not the loudest and the message must say so.

---

## RV27-06 [MEDIUM] Two "holds the state" assertions re-read the same field with nothing between them

**Where:** `Source/GrandpaNight/Tests/GNThreatPerceptionTests.cpp:353-357` and `:370-373`

```cpp
353: // --- and he must STAY stalked, not bounce back --------------------------
354: TestEqual(TEXT("he holds Stalk rather than reverting on the next tick, so the creep "
355:                "is a commitment and not a one-frame flicker"),
356:     Grandpa->GetThreatState(), EGNThreatState::Stalk);
```

**Defect:** the preceding assertion (`:349-351`) already required `Stalk`, and no tick, stimulus
or state update occurs between the two reads. The second read is the identical call on an
unchanged object, so it cannot fail independently, and the "on the next tick" mechanism it
names never happens in this fixture. The identical pattern follows the Charge promotion at
`:370-373`. The file's own scope note (`:342-347`) is honest about the synthesised stimulus;
these two assertions are not honest about what they observe.

**Fix (minimum):** delete both duplicate reads. **Fix (stronger, matches the file's own
design):** after the Stalk assertion, report a below-threshold crouch and require Stalk to
persist — a real transition that can fail, mirroring the crouch-after-Charge case at `:377-388`:

```cpp
FGNThreatTestAccessor::ReportNoise(*Grandpa, Player, Ladder.Crouch, Where);
TestEqual(TEXT("a below-threshold noise heard while stalking does not demote him"),
    Grandpa->GetThreatState(), EGNThreatState::Stalk);
```

Keep the Charge hold only if a real tick can be driven; otherwise state the commitment property
in the test that owns the chase transition.

---

## RV27-07 [MEDIUM] `GNVerbDriverTests.cpp` cites production lines that no longer exist at those numbers

**Where:** the whole file, in comments and assertion messages. AGENTS.md §2.4 states the rule
this violates: a citation is `file:line` plus the exact text, re-verified in the current
session. Every `GNCharacter.cpp`/`GNCharacter.h`/`GrandpaNightGameMode` pointer in this file is
a 5.8-era number; the file has grown since. Measured pairs (cited -> actual, all read from the
current tree):

| Cited | Claim in the test | Actual location |
|---|---|---|
| `GNCharacter.cpp:308` (`:10`, `:303`) | `GetVelocity().Size() > 40.0f` movement gate | `GNCharacter.cpp:464` |
| `GNCharacter.cpp:266` (`:126`, `:707`, `:985`) | BeginPlay fills the battery to capacity | `GNCharacter.cpp:414` |
| `GNCharacter.cpp:1333-1335` (`:54`) | `GetBatteryBand()` tests fraction < 0.20 | `GNCharacter.cpp:1850-1853` (delegates to `ClassifyBattery`, `:1753-1797`) |
| `GNCharacter.cpp:1508` (`:59`, `:1020`) | `bFlickering` | `GNCharacter.cpp:2025` |
| `GNCharacter.cpp:1558` (`:60`) | dying-torch noise | `GNCharacter.cpp:2075` |
| `GNCharacter.cpp:908-911` (`:64`, `:828`, `:895`) | `SetListening(true)` forces the torch off | `GNCharacter.cpp:1425-1428` (inside `SetListening`, `:1416`) |
| `GNCharacter.cpp:920-923` (`:65`) | listening ends any peek | `GNCharacter.cpp:1430-1441` |
| `GNCharacter.cpp:1391` (`:68`, `:1004`) | `bSpending = bFlashlightOn \|\| bPeeking` | `GNCharacter.cpp:1908` |
| `GNCharacter.cpp:970` (`:904`) | `peek refused reason=light-off` | `GNCharacter.cpp:1487` |
| `GNCharacter.cpp:1035` (`:574`) | `HandleCrouch` has no log line | `GNCharacter.cpp:1552` |
| `GNCharacter.cpp:1466` (`:952`, `:1012`) | `battery exhausted darkFor=` | `GNCharacter.cpp:1983` |
| `GNCharacter.cpp:1488` (`:1020`) | `battery band %s -> %s` | `GNCharacter.cpp:2005` |
| `GNCharacter.cpp:1639` (`:677`) | `chase noise gait=` | `GNCharacter.cpp:2156` |
| `GNCharacter.cpp:1649-1652` (`:395`) | `MakeNoiseForAI` has no log | `GNCharacter.cpp:2166-2169` |
| `GNCharacter.cpp:310-311` (`:743`, `:1123`) | the 120 cm footstep gate | `GNCharacter.cpp:466-467`; constant `GNCharacter.h:1295` |
| `GNCharacter.h:638` (`:57`) | `FlashlightBatteryDrainRate` 1.0/s | `GNCharacter.h:857` |
| `GrandpaNightGameMode.cpp:136` + `.h:328` (`:273`) | `TriggerGameHour * RealSecondsPerGameHour` | `.h:405`; beat setup `.cpp:152-172` |

**Fix:** replace each pointer with the measured one above. These are comments, not code — but a
wrong pointer is worse than a wrong number because it reads as verified evidence, and this file
is the specification the live-night harness is built on.

---

## RV27-08 [MEDIUM] `GNThreatAnimHysteresisTests.cpp` cites the pre-fix `GNThreat.cpp` (and one wrong `GNThreat.h`) line numbers

**Where:** the whole file. The gate and the anim resolution moved a long way when the file grew;
every cited `GNThreat.cpp` number below is stale, and one cited header number contradicts the
current header outright. Measured pairs:

| Cited | Claim in the test | Actual location |
|---|---|---|
| `GNThreat.cpp:1421` (`:19`, `:703`) | the off-delay arm read `WanderMovingSeconds` (the bug) | gate `:2070-2098`; the off-delay arm is `:2088`, the moving arm `:2089` |
| `GNThreat.cpp:1410` (`:26`, `:720`) | accumulator zeroed by the opposite transition | `:2072-2081` (`:2074` idle, `:2079` moving) |
| `GNThreat.cpp:841-853` (`:241`, `:363`) | `AnimWander`/`AnimPatrol` resolved in BeginPlay | `:1373-1410` (`ResolveDefault` lambda `:1373`; `AnimWander` `:1383`; `AnimPatrol` `:1390`) |
| `GNThreat.cpp:846` (`:390`) | `AnimWander` resolved | `:1383` |
| `GNThreat.cpp:853` (`:394`) | `AnimPatrol` resolved | `:1390` |
| `GNThreat.cpp:1370` (`:438`) | `bMoveIdle` mirror (false = moving) | `:1921` |
| `GNThreat.cpp:1401` (`:363`, `:620`, `:635`) | "the gate's own guard" / "whose guard" | there is no such guard inside the gate; the guard is the call site's `State == Wander && AnimWander && AnimPatrol` at `:1953` |
| `GNThreat.cpp:1405` (`:720`) | accumulator reset | `:2074`/`:2079` |
| `GNThreat.cpp:1424` (`:720`) | guard that does real work | `:2091` (`if (bShouldPatrol == bWasPatrolling) return false;`) |
| `GNThreat.cpp:1419` (`:875`, `:904`) | `bWasPatrolling` pointer comparison | `:2083` |
| `GNThreat.cpp:1190` (`:998`) | mesh is in `AnimationSingleNode` | `:1741` (`SetAnimationMode(EAnimationMode::AnimationSingleNode)`) |
| `GNThreat.cpp:1214-1264` (`:1023`) | the `AnimationData` correction | `:1789-1806` (the correction comment in `GetCurrentAnimSequence`; the `PlayAnim` rationale is `:1718-1744`) |
| `GNThreat.cpp:1204-1211` (`:1035`) | the `live=` field is read from `GetCurrentAnimSequence` | the log that prints `live=` is `:1762-1767`; the accessor starts `:1769` |
| `GNThreat.h:295` (`:175`) | `UpdateMovement` is private "since" this line | `private:` at `:320`, `UpdateMovement` at `:322` |
| `GNThreat.h:232` / `:246` / `:272` (`:177-179`) | `AnimWander` / `AnimPatrol` / `GetCurrentAnimSequence` | `:259` / `:273` / `:299` |
| `GNThreat.h:226` (`:177`) | `PlayAnim` | correct (`:226`) |
| `GNThreat.h:151` / `:155` / `:157-158` / `:160` / `:161` (`:772-792`) | delays, accumulators | all correct |

**Fix:** replace the stale numbers with the measured ones. Note the `:1401` claim is not merely
stale but structurally wrong: `UpdateWanderAnimHysteresis` has no null guard of its own; the null
check is the caller's condition at `:1953`. Rewrite that sentence rather than re-pointing it.

---

## RV27-09 [MEDIUM] `GNThreatPerceptionTests.cpp` and `GNTestAccessors.h` cite the pre-fix perception lines

**Where:** four pointers, all measured against the current tree:

| Cited | Claim | Actual location |
|---|---|---|
| `GNThreatPerceptionTests.cpp:15` — `GNThreat.cpp:1293-1314` | "the gate is correct" | `:1844-1865` (`bLoudEnoughToCharge` `:1844-1845`, `bLoudEnoughToStalk` `:1846`, branches `:1848-1865`) |
| `GNThreatPerceptionTests.cpp:113` — `GNThreat.cpp:1285` | `GetWorld()->GetTimeSeconds()` | `:1836` |
| `GNThreatPerceptionTests.cpp:193` — `GNThreat.cpp:26-29` and `:30` | the `StaticEnum` "does not link" note and the file-static `GNThreatStateName` | note `:31-34`; function `:35` |
| `GNTestAccessors.h:169` — `GNThreat.cpp:1266` | `OnPerceptionUpdated` | `:1817` |

**Verified correct, no change:** `GNThreat.h:137-141` (the `RetreatNavSnapRadius` doc block and
value) is accurate at `:137-141`.

**Fix:** re-point the four numbers above.

---

## RV27-10 [LOW] The anim test's accessor rationale is false in the current header, and the wrapper it justifies is unnecessary

**Where:** `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp:173-181`;
`Source/GrandpaNight/Tests/GNTestAccessors.h:162-165`

```
174: // Only ONE member was unreachable here: `UpdateWanderAnimHysteresis` is
175: // private (declared next to UpdateMovement, itself private since GNThreat.h:295).
176: // Everything else this file touches is PUBLIC - GNThreat.h:28 opens `public:`
177: // and it holds to :285, so AnimWander (:232), AnimPatrol (:246), ...
```

**Defect:** `UpdateWanderAnimHysteresis` is **public** — `GNThreat.h:253`, under a doc comment
that says so ("Public so the gate is testable, not because a Blueprint should call it"). The
`private:` section starts at `:320` and the public section ends at `:314`, not `:285`. The test
routes the call through `FGNThreatTestAccessor::UpdateWanderAnimHysteresis`
(`GNTestAccessors.h:162-165`), which exists only because the comment says the member is private;
`StepGate` (`:439-442`) could call the public method directly. This is dead indirection plus a
documented false premise — the operator's own "does each line need to exist" question.

**Fix (either):**

- delete `FGNThreatTestAccessor::UpdateWanderAnimHysteresis` and have `StepGate` call
  `Threat.UpdateWanderAnimHysteresis(DeltaSeconds, bMoveIdle)` directly, correcting the header
  paragraph to say the gate is public at `GNThreat.h:253`; the friend declaration is still
  needed for `ReportNoise` (private `OnPerceptionUpdated`), so do not remove it; **or**
- keep the wrapper but rewrite `:174-179` to state the measured truth (public at `:253`; the
  wrapper is convenience, not necessity) and re-point `:295`/`:232`/`:246`/`:272` per RV27-08.

---

## RV27-11 [LOW] Fall-guard file: a dead include and two stale fall-death pointers

**Where:** `Source/GrandpaNight/Tests/GNVerbDriverFallGuardTests.cpp:281`, `:1005`, `:1126`

**Defect (a):** `#include "GrandpaNightGameMode.h"` at `:281` is the only occurrence of the game
mode in the file — no `AGrandpaNightGameMode`, no `RealSecondsPerGameHour`, no chase rule is
used. It is a dead dependency that slows every build of this unit.

**Fix (a):** delete line 281.

**Defect (b):** both `:1005` and `:1126` cite `GNCharacter.cpp:793` for the fall-death rule
("kills a drop only on `DropHeight > FallDeathHeight`"). The check is at
`GNCharacter.cpp:901-902` (`const float DropHeight = FallStartZ - GetActorLocation().Z;` then
`if (DropHeight > FallDeathHeight)`); `:793` is now `{` inside an unrelated block.

**Fix (b):** re-point both to `GNCharacter.cpp:901-902`.

**Verified correct, no change:** this file's `GNVerbDriver.cpp` pointers — `:428`/`:466` (entry
and exit calls), `:1299` (the `<=`), `:1337` (the Error log), `:1315-1318` (the trip format
string) and `:1026-1035` (the NOT-ARMED warning, now `:1028-1037`; the cited range still covers
it) all land on the intended code. The `AddExpectedErrorPlain(..., Contains, 0)` calls at `:528`,
`:765`, `:957`, `:1061` match the 5.9 signature (`AutomationTest.h:2005`), and `Occurrences=0`
still means "one or more, no upper limit" (`AutomationTest.cpp:1964-1967`).

---

## RV27-12 [LOW] Phantom filename: `GNFarToolsTests.cpp` does not exist

**Where:** `Source/GrandpaNight/Tests/GNVerbDriverTests.cpp:114` and `:213`

**Defect:** `:114` cites the duplicated fixture as
"`GNNThreatCollisionTests.cpp:233-307` and `GNFarToolsTests.cpp:225-310`", and `:213` cites
"Same call as `GNFarToolsTests.cpp:337`". The file on disk is **`GNFearToolsTests.cpp`** — there
is no `GNFarToolsTests.cpp` in `Source/GrandpaNight/Tests/`. A reader following the pointer
finds nothing, which is the failure mode a citation is supposed to prevent.

**Fix:** correct the name and the ranges: the `FScopedTestWorld` in `GNFearToolsTests.cpp` spans
`:227-312`; `SpawnPlayer` is `:335-341` (the "same call" is at `:335`, not `:337`); the fixture
in `GNNThreatCollisionTests.cpp` starts at `:252`, not `:233` (destructor `:296`, copy/assign
deleted `:328-329`). The same `GNNThreatCollisionTests.cpp:233-307` range is repeated at
`GNThreatPerceptionTests.cpp:115` and needs the same correction.

---

## RV27-13 [LOW] Engine citations are 5.8.3-era; one engine-behaviour claim no longer holds in 5.9

**Where:** all four files. This is expected mid-migration, but the numbers are now wrong and one
claim about overload resolution has been fixed by the engine itself. Measured against
`E:\fortnite\UE_5.9`:

| Cited (5.8.3) | File:line in this lane | 5.9 location |
|---|---|---|
| `AutomationTest.h:2034` | anim `:113`, `:202` | `:2173` (FString float overload); `:2127` is the TCHAR* form |
| `AutomationTest.h:2185` | anim `:113`, `:121` | `:2325` (generic `TestEqual` template) |
| `AutomationTest.h:2530` / `:2532` | anim `:129-130` | `:2669` / `:2671` (`TestNull`) |
| `AutomationTest.h:2449` | anim `:130` | `:2588` (`TestNotNull`) |
| `AutomationTest.h:1866` | fallguard `:120` | `:2005` (`AddExpectedErrorPlain`) |
| `AutomationTest.h:1862-1864` | fallguard `:131` | `:1993-2001` (`Occurrences` doc) |
| `AutomationTest.cpp:1215` | fallguard `:95` | `:1347` (`AddOutputDevice`) |
| `AutomationTest.cpp:1376` | fallguard `:99` | `:1508` (`bTestSuccessful = ... && HasMetExpectedMessages()`) |
| `AutomationTest.cpp:1796-1800` | fallguard `:98`, `:124` | `:1920` (the expected-message guard in `AddEvent`) |
| `AutomationTest.cpp:1843-1852` | fallguard `:126` | `:1932-1975` (`HasMetExpectedMessages`, "did not occur") |
| `AutomationTest.cpp:1826` | fallguard `:147` | `:1964-1967` (`Occurrences == 0`) |
| `C:\Users\Ignat\UE5.8\UE_5.8\...` | fallguard `:88` | path exists but is EMPTY; live source is `E:\fortnite\UE_5.9\Engine\Source` |

**The behaviour claim that changed:** the anim header (`:112-118`) says that with a `TEXT("...")`
first argument the generic template wins over the float overload and compares with `!=` (no
tolerance). In 5.9 that is no longer true: `TestEqual(const TCHAR*, float, float, float
Tolerance = UE_KINDA_SMALL_NUMBER)` exists at `:2127`, so a `TEXT(...)` + two floats call
resolves to the tolerance overload, not the template. **Do not change the call sites** — passing
an `FString` and an explicit tolerance (the file's practice) still forces the intended overload
at `:2173` and is the safest form. Only the rationale text needs updating, or it will mislead
the next reader into "fixing" working calls.

**Not verified:** `UnrealType.h:7418` (`FindFProperty`) and `TestNotEqual`'s 5.9 template line —
UNVERIFIED; do not re-point them from this report without re-measuring.

**Fix:** update the citation table above, and rewrite the anim header's overload paragraph to
describe 5.9 (TCHAR* tolerance overload exists; the file still uses FString + tolerance for
explicitness).

---

## RV27-14 [LOW] Test 1 says its end-state assertions pin "both poses"; they pin only the walk pose

**Where:** `Source/GrandpaNight/Tests/GNThreatAnimHysteresisTests.cpp:634-637`

```
634: // --- the two end states, so a gate that never switched at all also fails --
635: // A gate that returned early, or whose guard (:1401) silently no-op'd, would
636: // score 0 switches and PASS the two assertions above. These pin that it
637: // actually reached both poses.
```

**Defect:** the assertions that follow check `GetCurrentAnimSequence() == AnimPatrol` and that
60 further moving frames keep it there. Nothing in test 1 asserts the idle pose; a gate that
always played `AnimPatrol` would pass every assertion in this test. (The idle direction is
covered in test 2 at `:716`/`:725` and in test 5 at `:927-928`, so this is a documentation
mismatch, not a coverage hole for the file as a whole.) The `(:1401)` pointer is also wrong —
see RV27-08; the guard is at `:1953`.

**Fix:** reword to "These pin the moving end state" and add, if the comment's claim is wanted,
one `TestEqual` on the standstill segment (e.g. after `ResetToStandstill`, assert
`GetCurrentAnimSequence() == AnimWander`), which is what "both poses" means.

---

## Adjacent findings, outside this lane's file ownership (reported, not counted)

`Source/GrandpaNight/GNVerbDriver.cpp`, read only to verify the tests, carries the same
5.8-era pointers inside `MakeDefaultParkNightScript` and `SetListening`-adjacent comments:
`GNCharacter.cpp:908-911` (actual `:1425-1428`), `:970` (actual `:1487`), `:945` (listening
free of the torch — the comment now sits in the listen block around `:1452-1465`; exact line
UNVERIFIED), `GNCharacter.h:1104`/`:1092` (actual `LandingNoiseLoudness :1323`,
`FallDeathHeight :1311`), `GNCharacter.cpp:113` (`JumpZVelocity`, actual `:151`), and
`GNThreat.h:67` (`ChargeHearingThreshold` — actual line UNVERIFIED). Not edited; route to
whoever owns `GNVerbDriver.cpp`.

---

## What was checked and found correct (no finding)

- All nine `GNVerbDriver` tests' arithmetic against the implementation: the 10-tick hold count,
  the one-second close, the rejected/refused beat accounting, the terminal-line tokens, the
  battery capacity/drain arithmetic (480 - 360 = 120, band stays Full because the low edge is
  96), and the CHASE_1 window (60-80 s) containing the 62-78 s sprint.
- `AdvanceScriptTo` ordering (entry guard, onsets, clock, hold-close, re-apply, exit guard,
  finish latch) against the assertions that depend on it.
- `EnforceFloorGuard`'s `Depth <= 0.0` early-return, the trip counter's non-reset by `ResetRun`,
  and the `bLoggedProbeUnarmed` once-per-run warning — every fall-guard assertion traces to the
  intended branch.
- The perception loudness ladder: crouch 0.2475 < 0.3 (no promotion), walk 0.55 -> Stalk,
  sprint 1.65 -> Charge, crouch-while-Charge stays Charge — all read live off the CDO where the
  test says they are.
- The nav-probe truth table: the inclusive `<=` bound, 274.4 cm refused, 105/199 cm horizontal
  accepted, the configured-step case accepted, and the honest in-test caveat that the Z-vs-XY
  decoupling assertion cannot detect re-coupling while both constants are 200.
- `GNThreat.h:137-141` and `:151`/`:155`/`:157-161` citations (correct as written).
- The `AddExpectedErrorPlain(..., Contains, 0)` usage: `Occurrences=0` still means "at least
  once" in 5.9 (`AutomationTest.cpp:1964-1967`), and the short-circuit still makes a missing
  Error a red test (`:1932-1975`), so the fall-guard suppression cannot mask a removed guard.

---

Found 14 issue(s). Ready for implementer.
