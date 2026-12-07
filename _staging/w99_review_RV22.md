# w99 REVIEW — RV22 — GameplayParkTests.cpp + GameplayFactoryTests.cpp

Date: 2026-12-06. Lane: READ-ONLY review. No source file was edited, deleted, renamed or created.
This report is the only file this lane wrote.

Lane files, both read completely:

- `Source/GrandpaNight/Tests/GameplayParkTests.cpp` (2036 lines)
- `Source/GrandpaNight/Tests/GameplayFactoryTests.cpp` (1061 lines)

Method: every constant asserted by the two files was traced to its source of truth
(`GNThreat.h`, `GNCharacter.h/.cpp`, `GrandpaNightGameMode.h/.cpp`, `GDD.md`), to the
staging receipt that produced it, or to the engine header. Line numbers below were re-read
this session. Where a claim depends on UE API behaviour, the installed engine at
`E:\fortnite\UE_5.9` was read, not remembered. No build, no editor, no commit was run.

Severity scale: High = the file states or asserts something false about the shipped product,
or a "measured" result is numerically wrong. Medium = the test cannot catch the defect it
claims to catch, or an assertion is vacuous. Low = misleading prose, stale pointer, dead code.

Summary: 24 findings — 4 High, 11 Medium, 9 Low.

---

## A. GameplayParkTests.cpp

### A1 — High — The patrol-coverage figure is invalid now that the spawn is inside the ring, and it is printed as an "upper bound"

Where: `GameplayParkTests.cpp:252-273` (function and stale doc block), `:523-544` (dead model,
live use), `:591-602` (the message that calls it an upper bound).

Failure scenario: the live spawn constants are `ThreatSpawnX = 300`, `ThreatSpawnY = 900`
(`:171-172`), inside the walled rect X[-1760..1760] Y[-1110..1460]. The nearest-interior
clamp at `:531-533` therefore returns the spawn itself and `ToWall = 0`. `CoveredArea` is
then `CircularSegmentAreaCm2(1800, 0)` (`:542`), and the only branch that does not return
zero is the segment formula, which at `d = 0` evaluates to `R^2 * acos(0) = 5 089 380 cm^2`
— exactly half the disc. Against `InteriorArea = 3520 * 2570 = 9 046 400 cm^2` the message
prints **56.3 %**, and `ParkFinding` calls it "the upper bound" (`:596-600`).

That number is not a bound in either direction. The disc's own area is
`pi * 1800^2 = 10 178 760 cm^2` = **112.5 %** of the playable envelope, so the disc does not
fit inside the park and the true covered area is somewhere in (half-disc, envelope). The
function's doc block (`:258-260`) still describes the pre-fix geometry: "the park's west
wall is 741 cm from his spawn and the north wall is 40 cm" — both impossible for (300, 900),
whose nearest wall is the north face at 560 cm. The comment at `:523-533` repeats the same
dead model ("the spawn is outside the west face (X -2500 vs -1760)").

Evidence: live constants `:171-172`; wall rect `:150-153` and
`_staging/build/art_pass_park_v2_plan.txt:115` ("walled park inner rect X[-1760..1760]
Y[-1110..1460]"); arithmetic above.

Confidence: High.

### A2 — High — The "three ranges" comment inverts the flashlight mechanic: the 220-900 cm band is instant death, not "the beam does nothing at all"

Where: `GameplayParkTests.cpp:748-757`.

Failure scenario: the comment says "inside AttackDistance he has you whatever the light is
doing; between AttackDistance and FlashlightLethalRange the beam does nothing at all;
between FlashlightLethalRange and FlashlightRange the beam scares him". The product does
the opposite in exactly that middle band:

- `GNThreat.cpp:2147-2159` — the whole branch runs only when the flashlight is on, and
  `bInBeam = dot > 0.925 && Dist < GetFlashlightRange()`.
- `GNThreat.cpp:2161-2176` — inside `if (bInBeam)`,
  `bLethalRange = DistToPlayer <= FlashlightLethalRange (900) && VerticalDelta <= 900`,
  and that branch does `SetState(Attack); return;` — the instant-death lunge.

So with the beam on, a distance of 220-900 cm is not a no-op: it is the strongest kill in
the game. The file contradicts itself two lines later in spirit and the sibling factory
file states the correct version (`GameplayFactoryTests.cpp:558-563`: "Aiming the beam at
him once he arrives is a guaranteed death"). A designer reading this comment would design
a safe band that kills the player.

Evidence: `GNThreat.cpp:2158-2159`, `:2168-2176`, `:2204`; `GNThreat.h:106`, `:114`, `:123`;
`GDD.md:91` ("ближний (< 9 м) в лицо → мгновенный рывок и джампскейр").

Confidence: High.

### A3 — Medium — The sprint-local finding prints the HearingRange threshold where the diagonal belongs, and the geometric condition is backwards

Where: `GameplayParkTests.cpp:406-421`.

Failure scenario: `SprintLocalThreshold = ParkDiagonal / SprintLoudness` = 4358.4 / 1.65 =
**2641** (`:412`). The message uses that same value for both slots: "the walled interior's
diagonal fell below %.0f cm" (slot 4) and "HearingRange dropped below %.0f" (slot 5). Slot 4
should be the sprint's reach, `SprintRadius` = 6600 cm; as written the sentence says the
diagonal (4358 cm) would have to fall below 2641 cm, which is a different and already-false
statement. The direction is also inverted: sprint is heard to 6600 cm, 1.51x the park's
diagonal, so it is already park-wide; it is *widening* the park past 6600 cm that would make
sprinting a positional decision, while narrowing keeps the whole level inside one earshot.
The comment at `:406-411` says the opposite ("narrowing ... would silently make sprinting
local").

Evidence: values at `:412-421`; `SprintRadius` derivation at `:1000-1002`; park diagonals
from `ParkLongAxisCm`/`ParkShortAxisCm` (`:150-153`).

Confidence: High on the wrong argument; High on the inverted condition as written.

### A4 — Medium — The sprint-window assertion cannot fail on the defect its comment promises to catch

Where: `GameplayParkTests.cpp:1041-1045` (claim), `:1049-1058` (assertions).

Failure scenario: the comment says "a table authored with a zero-length row fails loudly".
The loop (`:1009-1020`) adds `Rule.DurationSeconds` for every live row, and the assertion is
`SprintWindowSeconds > 0.0f`. A single zero-length live row therefore still passes because
the other row contributes 20 or 26 s; only a table where *every* live row is zero fails.
There is no per-row `Rule.DurationSeconds > 0` assertion. Nothing in the test would notice
CHASE_1 shipping with `DurationSeconds = 0`.

Confidence: High.

### A5 — Medium — Two compile-time tautologies are reported as live tests

Where: `GameplayParkTests.cpp:1958-1960`; `:2028-2031`.

Failure scenario: `PlayerStartX` (`:192`) and `DesignSpawnX` (`:1946`) are both
`static constexpr float` in the same translation unit with the same initializer; `:1958-1960`
compares one to the other. Likewise `AccidentSpawnX = -2500.0f` and `AccidentSpawnY =
4400.0f` (`:1948-1949`) are compared to those same literals at `:2028-2031`. Both assertions
are decided by the compiler. A level edit that moves the real `PlayerStart_0`, or that
restores the accident spawn on the disk map, cannot make either one red — which is the
opposite of what their messages claim. The real evidence for these claims lives in
`_staging/w77_gate_court.json:91` and `_staging/w76_park_fix.json`, neither of which the
test reads.

Confidence: High.

### A6 — Medium — Five containment tests can report Success with no verdict, contradicting the file's own "cannot skip" contract

Where: header `:55-63` ("cannot skip - there is no UWorld to fail to build"),
`SkipContainment` at `:1461-1472`, call sites `:1486`, `:1556`, `:1582`, `:1676`, `:1688`,
`:1742`, `:1757`, `:1822`, `:1833`; tests at `:1475`, `:1545`, `:1665`, `:1731`, `:1799`.

Failure scenario: `SkipContainment` calls `Test.AddWarning(...)` and then `return true` from
`RunTest`, so a missing headless world or a failed `/Engine/BasicShapes/Cube` load produces
a **green** test whose warning says "SKIPPED, NOT VERIFIED". Five tests can therefore pass
without asserting anything, while the file header explicitly promises the opposite. The
later block at `:1223-1232` acknowledges the contradiction but calls the group "these four
tests" when there are five.

This is deliberate ("Skips LOUDLY", `:1461-1464`), but the project's own instrumentation rule
is that a green count is a statement about tests that were *found*, never about assertions
that *ran* (AGENTS.md §3 trap 5), and §4.1's rule is that a passing assertion is a claim about
a field. A warning in the log does not rescue the pass verdict.

Confidence: High that the mechanism is as described; Medium on whether the lane owner accepts
the trade.

### A7 — Medium — The "StaticEnum does not link in this module" premise is false, and it cost the test a real assertion

Where: `GameplayParkTests.cpp:1112-1116`, `:1144-1145`.

Failure scenario: the comment says `StaticEnum<T>()` "does not link in this module" and cites
`GrandpaNightGameMode.cpp:25-27`. Those lines are `#include "Engine/OverlapResult.h"` and
`#include "Misc/Parse.h"` (`:25-26`) — they say nothing about StaticEnum. The same module's
`GameplayFactoryTests.cpp:958` calls `StaticEnum<EGNChaseBeat>()`, and
`GameplayHomeTests.cpp:608-651` calls `StaticEnum<EGNSceneId>()` and asserts the exact
"no fifth enumerator" property this file says cannot be proven. So the stated limit is
wrong and the test leaves a hole that reflection in this build demonstrably closes.

Evidence: `GameplayHomeTests.cpp:608`, `:650`; `GameplayFactoryTests.cpp:958`;
`GrandpaNightGameMode.cpp:25-27`.

Confidence: High.

### A8 — Low — The "grep returns exactly one hit" claim about EGNSceneId is false as written

Where: `GameplayParkTests.cpp:1096-1099`, repeated at `:1139-1141`.

Failure scenario: the claim is "a grep for `EGNSceneId` over every .h and .cpp in
Source/GrandpaNight returns exactly one hit, and that hit is the declaration itself." This
file alone contains more than ten literal references (`:1095-1146`), and
`GameplayHomeTests.cpp:608-694` references it too. The underlying dead-code observation
(no *gameplay* reader) may still be true; the sentence as written is not, and it is presented
as a measurement.

Confidence: High.

### A9 — Low — The "CONTROL" for the containment injection cannot detect a failed injection

Where: `GameplayParkTests.cpp:1647-1652`; injection at `:1622`; datum read at `:1598`.

Failure scenario: the control evaluates
`LatchedZ - (-427516.0f) > 400000.0f`, where `LatchedZ` is the pre-injection datum. If the
teleport at `:1622` silently failed (or were deleted), the control would still pass; it never
reads the pawn's post-injection Z. The trip-count assertion at `:1639-1640` does catch a
deleted teleport, but the control's stated job — "the pawn really was 4.3 km below the datum
before the step" — is untested.

Confidence: High.

### A10 — Low — The file header describes a level and an assertion style that no longer exist

Where: `GameplayParkTests.cpp:32-53`, `:65-74`, `:88-108`.

Failure scenario:

- The header constants block says threat spawn `(-2500, 1500)` and `PlayerStart_0 (2100, -2100)`;
  the live constants are `(300, 900)` (`:171-172`) and `(0, -1000)` (`:192-193`). It also
  presents `art_pass_park_v2.py:253` as the spawn source — the file's own history says that
  value was superseded by w76.
- The header says "`TestTrue(What, bool)` and `TestEqual(What, int32, int32)` only" and that
  the float `TestEqual` overload is not used. The file uses `TestFalse` at `:574` and float
  `TestEqual` at `:1636-1637` and `:1958-1960`.
- The header says the file does not test the win condition and cites `GDD.md:34`/`:50`; the
  actual "park is won by reaching the entrance" lines are `GDD.md:93` and `:97`, and
  `GDD.md:24-29` is the amendment that says the opposite (win by clock).

Evidence: constants above; `GDD.md:24-29`, `:93`, `:97`.

Confidence: High.

### A11 — Low — The threat-move history misattributes the before-state to the wrong pass

Where: `GameplayParkTests.cpp:159-164`, `:592-594`.

Failure scenario: both passages say `w76_park_fix.py` moved the threat from `(-2500, 1500)`
to `(300, 900)`. The w76 receipt's own before-state is `(-300, -900, 103.1)`
(`_staging/w76_park_fix.json`, `before.threats[0].loc`, and note lines: "PHASE4 threat at
[-300.0, -900.0, 103.1] outside_park=False dist_to_player=162 too_close=True"). w76 moved
him from `(-300, -900)`; `(-2500, 1500)` is the earlier authored value at
`_staging/build/art_pass_park_v2.py:261`, which the header itself cites as `:253`.
The live `(300, 900)` result is correct; the history attached to it is not.

Confidence: High.

### A12 — Low — Dead code and a stale comment in the containment fixture

Where: `GameplayParkTests.cpp:125`, `:1256-1263`.

Failure scenario:

- `#include "Engine/StaticMeshActor.h"` (`:125`) is unused. The fixture deliberately spawns a
  plain `AActor` plus component (`:1398`) and the comment at `:1380-1383` records why
  `AStaticMeshActor` was abandoned (`mesh=none`).
- `SlabCentreForTopFace(float TopZ, float HalfSpan = 2000.0f)` (`:1261`) never uses
  `HalfSpan` (`:1263`); the default parameter is dead.
- The comment above the constant says "A 200 cm half-thickness" (`:1256-1257`) while
  `SlabHalfThicknessCm = 100.0f` (`:1258`) — the slab is 200 cm total, 100 cm half.

Confidence: High.

### A13 — Low — Six assertion messages are truncated mid-sentence

Where: `GameplayParkTests.cpp:1607-1608`, `:1614`, `:1783`, `:1790`, `:2028-2029`,
`:2030-2031`.

Failure scenario: e.g. `"the latched datum (%.1f) is the pawn's own origin height (%.1f), "`
and `"the datum stepped DOWN to the lower deck, because a grounded sample with a "` — the
sentences end at a comma. `:2028-2031` is worse: one sentence ("the two starts are genuinely
different actors at genuinely different positions") is split across two independent
`TestEqual` calls, each carrying half the text.

Confidence: High.

### A14 — Medium — Systemic stale source pointers throughout the file

Where / cited vs actual, each re-read this session:

| Site in park file | Cites | Actual today |
|---|---|---|
| `:296` | GDD.md:31 (wet air hearing) | GDD.md:74 |
| `:394`, `:401`, `:416`, `:457`, `:461` | GDD.md:47 (120 m, «почти самоубийство», «тихо двигайся») | GDD.md:90 |
| `:920`, `:937`, `:100` | GDD.md:50 / :34 (win by entrance) | GDD.md:93 and :97 |
| `:966` | GDD.md:166 (Shift scoped to a chase) | GDD.md:231 (:166 is a Sangam audio row) |
| `:599` | GNThreat.cpp:1440-1456 (wander sampling) | GNThreat.cpp:1967-1977 |
| `:750-752` | GNThreat.cpp:1592-1593 / :1602-1603 / :1638 | :2158-2159 / :2168-2169 / :2204 |
| `:1061-1064` | GNCharacter.h:432-449; GrandpaNightGameMode.cpp:1492/:1542; GNCharacter.cpp:473-478 | GNCharacter.h:659 (impl GNCharacter.cpp:1574); GNMode:2492/:2588; GNCharacter.cpp:636-643 |
| `:1212-1213` | GNThreat.cpp:984-986 (Wander silent) | GNThreat.cpp:1535-1537 |
| `:1271` | GNCharacter.cpp:43 (InitCapsuleSize) | GNCharacter.cpp:47 |
| `:1113`, `:1144` | GrandpaNightGameMode.cpp:25-27 (StaticEnum) | :25-27 are includes; see A7 |

Failure scenario: AGENTS.md §2.4 records the rule and the reason — a wrong pointer reads as
evidence because the sentence around it is right. This file quotes correct values next to
wrong line numbers at scale, and at least one of those pointers (`:1144`) supports a false
premise.

Correct citations verified in the same file, do not "fix": `:1029` → GDD.md:57,
`:1036`/`:1050` → GDD.md:231-232, `:1068` → GDD.md:90, `:1095` → GNGameTypes.h:27-33,
`:593-594` → `art_pass_park_v2_plan.txt:115`.

Confidence: High for every row above.

---

## B. GameplayFactoryTests.cpp

### B1 — High — The HearingRange test's central model is dimensionally wrong: it treats HearingRange as a loudness multiplier

Where: `GameplayFactoryTests.cpp:642-665`, especially `:646-647`, `:652-653`, `:665`.

Failure scenario: the test's stated goal is to find a HearingRange at which "a SPRINT no
longer charges him while a WALK still stalks him", and it models that as
`H * 1.65 < 0.75` and `H * 0.55 >= 0.30`. That is not the product's model and not the
engine's:

- `GNThreat.cpp:1835` stores `LastNoiseLoudness = Stimulus.Strength` — the raw emitted
  loudness (0.55 walk, 1.65 sprint).
- `GNThreat.cpp:1844-1846` compares that raw loudness against `ChargeHearingThreshold` (0.75)
  and `StalkHearingThreshold` (0.30). HearingRange never enters the promotion.
- HearingRange is only the engine's audibility gate: `UAISense_Hearing` reports the stimulus
  when `distance <= HearingRange * Loudness` (documented in this project at
  `GNThreat.h:81-86`, and the file's own `AudibleRadiusCm = H * L` helper at `:202-205`).

So the correct argument is: every position within a walk's audible radius is also within a
sprint's (since 1.65 > 0.55), and any sprint that is heard at all arrives at strength 1.65,
which is always >= 0.75 and charges. No H can separate the regimes — but the file's
`0.4545 < 0.5455` division is arithmetic on two dimensionless ratios and proves nothing
about H, which it calls a distance in cm. `HearingRangeToUnchargeSprint = Charge /
SprintLoudness` is not a range at all. The assertion at `:665` compares 0.4545 to 0.5455 and
can never fail; the test never reads `Threat->HearingRange`.

The file contains the correct model in its own earlier test (`:280-285`: SprintRadius >
HearingRange) and quotes the engine's floor-not-ceiling clamp at `:282-283`, so this is an
internal contradiction, not a change in the underlying code.

Evidence: `GNThreat.cpp:1824-1846`; `GNThreat.h:66-98`; `GameplayFactoryTests.cpp:202-205`.

Confidence: High.

### B2 — High — The bChargeOnLoudNoise=false conclusion is inverted: with the flag off he DOES commit to Charge, on the time-only path

Where: `GameplayFactoryTests.cpp:679-683` and `:690-694`.

Failure scenario: the test says that with the flag off a sprint "is merely a LOUD WALK ... it
wakes him into a Stalk and never promotes him past it", and that he "never commits". The
code says the opposite:

`GNThreat.cpp:2229-2243` fires the Stalk -> Charge commit when
`StateTimer > 2.0 && now - LastNoiseTime > 3.0 && bHasNoiseLocation && (!bChargeOnLoudNoise
|| LastNoiseLoudness >= ChargeHearingThreshold)`. With `bChargeOnLoudNoise = false`, the
`!bChargeOnLoudNoise` term is TRUE, so the commit passes for **any** loudness, including a
walk (0.55) or a crouch (0.2475). The source comment says exactly this at `:2238`
("bChargeOnLoudNoise = false restores the old time-only commit"), and `GNThreat.h:69-74`
documents it ("False restores the pre-wire behaviour ... Stalk -> Charge falls back to the
time-only commit").

So turning the flag off does not produce the factory's stated "comes but does not commit"
behaviour. The test passes anyway because it only asserts the flag's default value
(`:671-677`), not the resulting state machine. The design conclusion printed in the finding
is a false description of the mechanism.

Confidence: High.

### B3 — Medium — The sprint/walk ratio assertion is a self-canceling algebraic identity

Where: `GameplayFactoryTests.cpp:268-269`, `:296-307`.

Failure scenario: `WalkRadius = HearingRange * WalkLoudness` and
`SprintRadius = HearingRange * WalkLoudness * M`, where `M` is the very multiplier the
assertion compares against. `SprintRadius / WalkRadius` is therefore identically `M` up to
float rounding, and `IsNearlyEqual(ratio, M, 0.001)` cannot fail for any positive range or
loudness. It is not a check that the multiplier is 3.0; the test at `:315-321` (GDD pair,
40 m -> 120 m) is the one with teeth. The earlier `SprintRadius > HearingRange` at `:280-285`
is also a real check.

Confidence: High.

### B4 — Medium — The LevelBounds provenance claim cites an instrument that does not produce those values

Where: `GameplayFactoryTests.cpp:141-153`.

Failure scenario: the comment says `_staging/build/gameplay_factory.py` "decodes and re-prints
both every run (report PART 1/2), which is what makes them citable rather than inherited."
A grep of `_staging/build/gameplay_factory.py` for `LevelBounds|WorldSettings|9481|6573`
returns **zero** matches, and `_staging/build/gameplay_factory_report.txt` contains no
LevelBounds block (its only "bounds" hit is `NavMeshBoundsVolume`, line 90). The constants
are real — they appear in `L_FactoryNight.umap` as asset-registry tag strings
`V(X=9481.25, Y=6573.83, Z=1532.43)` / `V(X=-2953.75, Y=-279.29, Z=1167.57)` — but the
cited tool never extracted them, so the sentence that turns them from inherited into
measured is false.

Confidence: High.

### B5 — Medium — The header's level-bounds diagonal is 10x too large

Where: `GameplayFactoryTests.cpp:12-14`.

Failure scenario: "9.5 % of this level's authored 230 745 cm bounds diagonal". The real
corner-to-corner diagonal is `2 * sqrt(9481.25^2 + 6573.83^2) = 23 074.6 cm`. `230 745` is
exactly `10 x 23 074.5`. The same header's 9.5 % corroborates the small value
(`2200 / 23 074.6 = 9.53 %`), so the prose contradicts itself. A reader will quote a 2.3 km
diagonal for a level whose bounds footprint is 230 m across.

Confidence: High.

### B6 — Medium — The reverb folder assertion cannot test the folder claim

Where: `GameplayFactoryTests.cpp:396-404`.

Failure scenario: the message says "both assets live under /Game/Audio/Reverb/", but the
assertion is `Hall->GetOutermost() != nullptr && Bay->GetOutermost() != nullptr`, which is
true for every loaded `UObject` in existence. It does not read the package name, compare a
folder, or inspect the level's name table. The evidence the message describes lives in the
byte-level dump discussed at `:406+`, not in this assertion.

Confidence: High.

### B7 — Low — The "neither beat belongs to the factory" condition does not check what its message claims

Where: `GameplayFactoryTests.cpp:1029-1037`.

Failure scenario: the message reports trigger hours, durations and shapes, but the assertion
is only `Yard->EscapeHeightCm == 0.0f && Tower->EscapeRadiusCm == 0.0f`. Two all-zero rows
would satisfy it while the printed hours and durations are nonsense. The real table lives at
`GrandpaNightGameMode.cpp:152-172`, and it is correct today; the test simply does not pin it.

Confidence: High.

### B8 — Low — Sentinel arithmetic overflows in the failure path

Where: `GameplayFactoryTests.cpp:967-968`, `:998-1008`.

Failure scenario: `FirstRealBeat = MAX_int64; LastRealBeat = MIN_int64;`. If the enum scan
finds no real beats, `ExpectedRowCount = LastRealBeat - FirstRealBeat + 1` is signed
overflow before the `TestEqual` runs, and the assertion message prints a garbage count. The
test has already failed at `:989-991`, so impact is cosmetic; an early return or a
post-loop initialisation would remove it.

Confidence: Medium (overflow is certain; severity low).

### B9 — Low — The stand-off finding assumes the player has not moved since the footstep

Where: `GameplayFactoryTests.cpp:530-534`, `:558-564`.

Failure scenario: "a completed stalk puts him StandOff cm from the player". The stalk move
targets `LastKnownNoiseLocation` (`GNThreat.cpp:2000-2003`), which is where the player stood
when the footstep was reported, not where the player is when the stalk completes. The
numeric assertion (`StandOff 440 < Lethal 900`) is correct and correctly directed; the
mechanism sentence overstates it. The same paragraph cites `GNThreat.cpp:1451`, which is
~550 lines off (actual `:2000-2003`).

Confidence: High.

### B10 — Medium — Systemic stale source pointers, including the file's most-quoted GDD promise

Where / cited vs actual, each re-read this session:

| Site in factory file | Cites | Actual today |
|---|---|---|
| `:47`, `:170`, `:173`, `:287`, `:289`, `:297`, `:316`, `:328` | GDD.md:47 (40 m / 120 m) | GDD.md:90 |
| `:694` | GDD.md:29 («приходится идти на слух») | GDD.md:78 |
| `:686` | GNCharacter.h:1054 (walk loudness 0.55) | GNCharacter.h:1298; getter :617 |
| `:687`, `:328` | GNCharacter.h:723 (sprint multiplier) | GNCharacter.h:964; getter :620 |
| `:679-680`, `:692-693` | GNThreat.cpp:1293-1294 / :1673 | GNThreat.cpp:1844-1845 / :2239 |
| `:593-594` | GNThreat.cpp:1475 (stalk stop) | GNThreat.cpp:2000-2003 |
| `:595` | GNCharacter.h:574 (beam range) | GNCharacter.h:226 (getter) |
| `:956`, `:1046` | GrandpaNightGameMode.cpp:1413-1420 (no-enumerator guard) | :2396-2413 (refusal text :2413) |
| `:1031-1033` | GrandpaNightGameMode.cpp:133-142 / :144-226 (beat table) | :152-172 |
| `:530-531` | GNThreat.cpp:1451 (stalk move) | GNThreat.cpp:2000-2003 |

The GDD mis-citation is the one that matters most: the 40 m / 120 m promise is the file's
central design claim and it is attributed to the wrong line eight times. `GDD.md:47` is an
audio-licence bullet, not the hearing promise.

Correct citations verified, do not "fix": `:541` → GDD.md:78, `:551` → GDD.md:91,
`:310-319` → GNThreat.h:88-96 (the "do not fold the two" text is `:93-96`).

Confidence: High for every row.

---

## C. Verified correct — do not churn these while fixing the above

- Live park constants are right and match the receipts: threat `(300, 900)` against
  `_staging/w76_park_fix.json` after-state; `PlayerStart_0 (0, -1000)` against
  `_staging/w77_gate_court.json:91`; walled rect against
  `_staging/build/art_pass_park_v2_plan.txt:115`.
- Chase table values: `GrandpaNightGameMode.cpp:152-172` — CHASE_1 hour 1.0 / 20 s / radial
  6000 / height 0; CHASE_2 hour 3.0 / 26 s / radius 0 / height 1960. The park file's
  46 s = 12.8 % arithmetic and its refusal to assert an unsourced sprint fraction are right.
- The stand-off direction in the factory file is right (`StandOff < Lethal`, `:558-564`);
  do not revert it to `TestFalse`.
- GDD citations that are correct: park `:1029` (GDD.md:57), `:1036`/`:1050`
  (GDD.md:231-232), `:1068` (GDD.md:90); factory `:541` (GDD.md:78), `:551` (GDD.md:91).
- `TestEqual` with an `FString` message and with pointer operands compiles: verified against
  `E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Public\Misc\AutomationTest.h:2168`,
  `:2324-2339`, and `ReportError` at `:2297-2313`. No compile defect found in either file.

## D. Coverage of the requested focus areas

- Level-geometry assumptions: A1, A10, A11, A12; live constants verified against receipts.
- Lethal-beam / stand-off characterisation: A2, B9; factory stand-off direction verified good.
- Unsatisfiable brackets: A1 (segment formula at d=0), B1 (`H*L < threshold` model),
  B8 (sentinel overflow); no `340 > 400 && 340 < 420`-style impossible bracket found in
  these two files.
- Sprint-fraction assertions with no spec source: already addressed in-file; the fraction is
  reported, not asserted, and `LiveBeats == 2` is pinned to GDD.md:231-232. Residual defect
  is A4.
- Tests that pass because a level failed to load: A6 (headless-world skip path). The rest of
  both files read class defaults and are level-free by design.
- Dead code / unused parameters / unnecessary complexity: A12 (unused include, unused
  parameter, stale constant comment), A13 (truncated messages), B3 (identity assertion),
  B7 (weak condition).

## E. Not checked

- Cross-file pointers inside `GNChaseTests.cpp`, `GNFearToolsTests.cpp`,
  `GNAudioDirectorTests.cpp` and `GNLoadingScreen.cpp` quoted by these two files were not
  re-derived; they are `UNVERIFIED` in this report.
- The automation suite was not run and neither file was compiled (lane forbids builds); all
  compile-validity statements above are from the engine headers, not from a build.
- The editor was not launched (its MCP bridge is down: ECONNREFUSED).
