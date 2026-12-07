# w99 review — RV23

**Lane:** read-only code review of two automation-test files.
**Files:** `Source/GrandpaNight/Tests/GNFearToolsTests.cpp` (1908 lines),
`Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp` (1818 lines).
**Engine authority:** `E:\fortnite\UE_5.9` — UE 5.9.0, CL 60738873, branch `++UE5+Release-5.9`.
The project `NightWithGrandpa.uproject` declares `"EngineAssociation": "5.9"`.
**Method:** both files read in full; every production value a test claims to assert was
cross-read in `GNCharacter.h/.cpp`, `GNThreat.h/.cpp`, `GNTestAccessors.h`, `GNChaseTests.cpp`;
every engine fact was cross-read in the 5.9 tree; current suite state read from
`_staging/testrun_w300final_nullrhi.log` (not re-run by this lane — no build/test was executed).
**Constraint honoured:** no source file was edited, no build, no editor, no commit. This report is
the only file written.

Suite state at review time (for context, not a claim of this lane):
`_staging/testrun_w300final_nullrhi.log` — 262 `Test Completed`, 261 `Success`, 1 `Fail`
(`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` at `:4606`,
red on purpose per `AGENTS.md` §4). The six tests reviewed here that matter most are all green:
`EveryVerbHasAKey` `:4967`, `DyingLightSitsBetweenStalkAndCharge` `:5000`,
`GrandpaMeshesCarryPhysics` `:5738`, `MeshKeepsCollisionBodies` `:5782`,
`AnimationsDoNotScaleBones` `:5817`, `RenderedHeightMatchesTheCapsule` `:5840`.

## Findings

| # | Sev | File:line | One line |
|---|---|---|---|
| F1 | High | `GNNThreatCollisionTests.cpp:1056-1107`, `:1112-1186` | Collision enablement is computed and printed, never asserted; the runtime substitute cannot fire for `BodyCollision_Disabled` |
| F2 | High | `GNNThreatCollisionTests.cpp:1634-1648`, `:1764-1772`, `:1809-1813` | Per-clip "real pose sampled" is a loop counter; per-clip decode metrics are report-only; cross-clip control allows 2 of 4 distinct |
| F3 | High | `GNFearToolsTests.cpp:1584-1595`, `:1600-1638`, `:1670-1671` | Input test is per-key over a hand-listed nine: a tenth verb is invisible and multi-key verbs are checked on one key |
| F4 | Medium | `GNFearToolsTests.cpp:144-166`, `:908-909`, `:933-934` | Battery-constant "tripwire" does not exist; the rearm==low claim compares two test literals |
| F5 | Medium | `GNFearToolsTests.cpp:1434-1445`, `:1459-1508` | Dying-light loudness hard-typed `0.35` against a protected production tunable; BP_Threat claim false (spawns bare `AGNThreat`) |
| F6 | Medium | `GNFearToolsTests.cpp:1065-1070`, `:1134-1137`, `:1188-1191`, `:1273-1276`, `:753-758` | Four unbounded `while (!IsBatteryExhausted())` loops can hang the whole suite |
| F7 | Medium | `GNFearToolsTests.cpp:1350-1359` | "Sustainable listening" assertion algebraically cancels `Recovery`; it is just `DrainRate < 1` again |
| F8 | Medium | `GNNThreatCollisionTests.cpp:1361-1375`, `:1112-1185` | Enabled and shaped are asserted on different bodies; an inert asset satisfies both |
| F9 | Medium | `GNNThreatCollisionTests.cpp:1002-1010`, `:1230-1234`, `:360-373` | The "SKIPPED … not a failure" branch is a hard failure; the file's two skip mechanisms disagree |
| F10 | Medium | `GNFearToolsTests.cpp:314-328`; `GNNThreatCollisionTests.cpp:360-373` | `SkipWithReason` returns true + warning, so ten tests can be green-not-run and the suite count is unchanged |
| F11 | Medium | `GNNThreatCollisionTests.cpp:5`, `:12`, `:19-28`, `:1230-1234` | File header contradicts the file's own tests and current `GNThreat.cpp` BeginPlay |
| F12 | Low | `GNFearToolsTests.cpp:5-18`, `:89-102`, `:37-53` | Header: 12 tests (file has 14), "NOT YET EXECUTED" (it runs), 5.8.3 quotes on a 5.9 engine |
| F13 | Low | `GNNThreatCollisionTests.cpp:401`, `:724`, `:864`, `:873`, `:621-641`, `:417-423` | Stale `file:line` pointers in comments — the class AGENTS.md's truth passes exist for |
| F14 | Low | `GNNThreatCollisionTests.cpp:1410-1418`, `:1474-1478` | Rendered-height test: stale "192 cm" comments and a hardcoded 180..205 band |
| F15 | Low | `GNFearToolsTests.cpp:1597-1598`, `:1618`, `:1623-1627`, `:1634`, `:1662-1669` | Input diagnostics misstate the key count (9 printed, 18 real); `bRequired` is dead |
| F16 | Low | `GNFearToolsTests.cpp:1823`, `:1846-1847` | Fixture/type inconsistencies: `World.World == nullptr` instead of `IsUsable()`; bool→int32 `TestEqual` |

---

### F1 — HIGH — Collision enablement is computed and thrown away, and the runtime check cannot catch the configuration it names

**Where:** `Source/GrandpaNight/Tests/GNNThreatCollisionTests.cpp:1056-1107` (the counts are
computed), `:1088-1107` (they only reach `AddInfo`), `:1112-1186` (the assertions),
`:1128-1133` (the comment claiming all three inert configurations are asserted).

`BodiesWithCollision` and `BodiesDisabled` are accumulated at `:1069-1077` and then never
compared to anything. The only runtime test that could stand in for them is at `:1156`:

```cpp
if (Body->GetCollisionEnabled() == ECollisionEnabled::NoCollision)
```

That state is unreachable for an authored `BodyCollision_Disabled` body. UE 5.9 maps the flag to
*all channels Ignore + `PhysicsOnly`*, never `NoCollision`:
`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\PhysicsEngine\BodyInstance.cpp:4827-4830`:

```cpp
else if(InSetup->CollisionReponse == EBodyCollisionResponse::BodyCollision_Disabled)
{
    UseResponse.SetAllChannels(ECR_Ignore);
    UseCollisionEnabled = ECollisionEnabled::PhysicsOnly;  // this will prevent object traces hitting this as well
}
```

**Failure scenario.** A PhysicsAsset whose every body is `CollisionReponse =
BodyCollision_Disabled` but carries a non-empty `AggGeom`, instantiated normally, passes every
assertion in this test: `BodyCount >= 1` (present), `NoInstance.Num() == 0` (instances exist),
`NoCollisionAtRuntime.Num() == 0` (`PhysicsOnly`, not `NoCollision`), `BodiesWithShapes >= 1`
(geometry exists), and every bone name resolves. The antagonist blocks nothing and the gate is
green. This is exactly the "present-and-inert" defect the block at `:1017-1055` says it closes;
it closes the geometry leg and the missing-instance leg, not the disablement leg.

**Scope limit, stated honestly:** `GrandpaMeshesCarryPhysics` (`:1361-1368`) does assert
`BodiesWithCollision >= 1` for the two known mesh paths, so today's `GN_Grandpa` and
`GN_Grandpa_v43` are covered there. F1 is about this test's own contract — the runtime gate for
whatever mesh a future swap or Blueprint assigns — and about a comment that claims coverage the
code does not have.

**Spec evidence.** `BodyInstance.cpp:4827-4830` above; the test's own quoted 5.8.3 block at
`:1022-1029` says the same thing (`SetAllChannels(ECR_Ignore)` + `PhysicsOnly`), so the file
already knows the runtime value is `PhysicsOnly` — the assertion at `:1156` contradicts its own
comment.

**Fix direction.** Assert `BodiesDisabled == 0` (or `BodiesWithCollision == BodyCount`), and/or
replace the runtime `NoCollision` check with `Body->GetCollisionResponseToChannel(ECC_Pawn) ==
ECR_Block`.

**Confidence:** high.

---

### F2 — HIGH — The animation test's per-clip control is a loop counter, and a single undecoded clip still passes

**Where:** `GNNThreatCollisionTests.cpp:1634-1648`, `:1662-1667`, `:1748-1759`, `:1764-1772`,
`:1809-1813`.

`Samples` is incremented once per loop iteration at `:1648`, after a call to the **void**
`UAnimSequence::GetBoneTransform`. It therefore always equals `NumBones * 3`. The assertion at
`:1771-1772` —

```cpp
TestTrue(..., "a real pose was sampled (%d transforms)", Samples,
    Samples >= NumBones * UE_ARRAY_COUNT(Times));
```

— cannot fail once `NumBones > 0` (already asserted at `:1549`). It counts work performed, not
data decoded. The comment at `:1764-1768` says *"the largest translation is asserted non-zero
below on the Idle clip only"* — **no such assertion exists.** `MaxTranslationCm` (`:1662-1667`)
is only printed at `:1748-1759`. The same is true of `PoseDeltaCm`, `RotDeltaDeg`,
`RotatingBones`, and `BindPoseDeltaCm/AngleDeg`: all report-only.

The cross-clip control at `:1809-1813` requires `DistinctFingerprints >= 2` of four. A single
sequence falling back to the reference pose returns identity scale, so `WorstScaleDeviation ==
0.0000` and its scale gate passes vacuously; as long as the other three differ, the fingerprint
count stays at ≥ 2 and the whole test stays green. A re-compressed clip that loses its stream —
the exact failure the control was written for — is invisible if only one clip loses it.

**Measured today:** fingerprints are four distinct values, `1771.14 / 1771.53 / 1771.92 /
1772.22`, and every clip demonstrably moves (Idle 31.9°, 2/25 bones; Walk / Charge / Grab 43.8 /
33.8 / 77.0°, 9/25 bones) — `_staging/testrun_w300final_nullrhi.log:5819-5822`. So tightening is
safe now: assert per clip `PoseDeltaCm > 0.0 || RotDeltaDeg > 1.0` (the rotation half is the one
that survives constant translations), and assert `DistinctFingerprints == Fingerprints.Num()`.

**Confidence:** high.

---

### F3 — HIGH — The input test is per-key over a hand-listed nine, not per-verb: the peek defect can recur for the next verb

**Where:** `GNFearToolsTests.cpp:1584-1595` (the hand-written `Expected[]`), `:1600-1638`
(`NumMapped` counts table hits), `:1670-1671` (`TestEqual("the character declares exactly nine
input actions", NumMapped, 9)`), `:1586-1587` (Move→`W`, Look→`Mouse2D` only), `:1623-1627`
(`break` at the first matching key).

Two distinct blindnesses, both in the file whose stated purpose is to make an unreachable verb
impossible (`:1522-1534`):

1. **Per-verb.** `NumMapped` is the number of *table rows* whose key was found. A tenth
   `TObjectPtr<UInputAction>` added to `GNCharacter.h` (the class declares nine at `:124-184`)
   is not in `Expected`, so `NumMapped` remains 9 and the equality passes whether the new action
   is mapped or not. The test cannot notice the next peek.
2. **Per-key.** The loop breaks at the first matching key, so only one key per action is
   checked. Production maps Look to `Mouse2D + MouseX + MouseY` (`GNCharacter.cpp:279-281`) and
   Move to eight keys (`GNCharacter.cpp:232-252`). Deleting `MapKey(LookAction, EKeys::MouseX)`
   or MouseY leaves `Mouse2D` present → `bFound` true → green, while camera look dies. Same for
   A/S/D/arrows on Move.

No other test covers this table: `FGNMovementFollowsCameraTest` bypasses bindings and calls
`HandleMove` directly, and says so (`:1815-1819`).

**Spec evidence / precedent.** The project has already shipped and fixed this exact shape once:
`AGENTS.md` §4 (settings-menu row) records *"A tenth verb was invisible (the key check was
per-key over a hand-listed nine…)"* and *"two verbs merged into one line were invisible"*,
closed by a two-directional comparison against the CDO's real mapping context —
`NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings`
(`Tests\GNMenuWidgetTests.cpp:4204`), described in commit `295ee16`. This file should use the
same shape: enumerate `AGNCharacter`'s `UInputAction`-typed UPROPERTYs with a `TFieldIterator`
and compare the set against the table in both directions, and list every required key per
action rather than one representative.

**Confidence:** high.

---

### F4 — MEDIUM — The battery "tripwire" does not trip: the constants are test-local, and the rearm==low claim is literal-vs-literal

**Where:** `GNFearToolsTests.cpp:144-166` (*"They are transcribed here so that changing a tunable
in GNCharacter.h BREAKS this file"*), `:908-909`, `:933-934`.

None of `ShippedCapacity / ShippedRecovery / ShippedDrainRate / ShippedLowFraction /
ShippedCritical / ShippedRearm` (`:161-166`), nor `BaseIntensity = 26000` / `FlickerFloor =
0.25` (`:933-934`), is read from production. They are passed as arguments to the static model
functions (`IntegrateBatteryCharge`, `ClassifyBattery`, `ComputeFlashlightIntensity`) or compared
to each other. The production members are `GNCharacter.h:849` (capacity 480), `:857` (drain 1.0),
`:873` (recovery 240), `:879` (low 0.20), `:884` (critical 0.05), `:890` (rearm 0.20),
`:908` (flicker floor 0.25).

Two consequences:

- Retuning `BatteryLowFraction` to 0.10 and `BatteryCriticalFraction` to 0.02 in the header
  leaves every assertion green while the shipped HUD bands change. The band test even says it
  deliberately bypasses the instance accessors (`:836-846`), which is right for testing the
  ordering fix but leaves the shipped pair unverified anywhere.
- `:908-909` is the sharpest case:
  `TestEqual("BatteryRearmFraction equals BatteryLowFraction: one line, two meanings",
  ShippedRearm, ShippedLowFraction)` compares two test literals. If a designer decouples
  `BatteryRearmFraction` from `BatteryLowFraction` in `GNCharacter.h` (both 0.20 today at `:890`
  and `:879`), this test still passes because neither literal moved.

**Nuance, so the finding is not overstated:** drain rate is coupled behaviourally (`:1342`,
`:1262-1268` read applied spend), and a recovery/rearm retune is caught indirectly by the
measured 48 s dark window (`:1176-1178`). Capacity cancels out of that derivation. The stated
contract — "a header retune breaks this file" — is what is false, not every coupling.

**Fix direction:** read the six values from `GetDefault<AGNCharacter>()` or a spawned pawn via
public getters (add the missing getters; `GNChaseTests.cpp:741-760` asks for the same for the
dying-bulb loudness).

**Confidence:** high.

---

### F5 — MEDIUM — Dying-light loudness is a hard-typed 0.35, and the test does not read BP_Threat as its comment claims

**Where:** `GNFearToolsTests.cpp:1434-1438` (comment: *"the thresholds being checked against are
the ones the SHIPPED BP_Threat will actually carry — and BP_Threat overrides them"*), `:1441`
(spawns a bare `AGNThreat`), `:1459-1462`, `:1486`, `:1505-1508` (`0.35f` on both sides of the
comparison).

Two problems:

1. The production value is `DyingFlashlightNoiseLoudness = 0.35f` at `GNCharacter.h:922`, a
   protected `UPROPERTY` with **no getter** (`GetDyingFlashlightNoiseLoudness` has zero hits in
   `Source/`). Retuning it to 0.8 (above `ChargeHearingThreshold`) makes a dying bulb charge the
   player, while every assertion here still compares the typed 0.35 to the live thresholds and
   stays green. The sibling file already names this an OPEN ITEM and prescribes the one-line fix:
   `GNChaseTests.cpp:741-760` — *"a designer retuning DyingFlashlightNoiseLoudness in C++ would
   not be caught by either file … add GetDyingFlashlightNoiseLoudness()"*.
2. A bare `AGNThreat` reads the C++ class defaults (`GNThreat.h:51` 0.3, `:67` 0.75). BP_Threat's
   per-instance overrides are invisible to this test, and they are the project's top UNVERIFIED
   item (`Research/hiding_spec_correction_2026-10-06.md:897-1027`). The comment's justification —
   that these are "the ones the SHIPPED BP_Threat will actually carry" — is not what the code
   reads.

**Confidence:** high.

---

### F6 — MEDIUM — Four unbounded drain loops can hang the entire automation run

**Where:** `GNFearToolsTests.cpp:1065-1070`, `:1134-1137`, `:1188-1191`, `:1273-1276`; the second
monotonic loop `:753-758` is also unguarded while the first has `Steps < 200000` at `:718`.

Every one is `while (!Player->IsBatteryExhausted()) { Player->UpdateFlashlightBattery(1.0f); }`.
If a regression stops the step from reaching the latch — spending predicate changed, latch never
set, a retune that makes the step non-integral with the remaining charge — the loop never
terminates. There is no assertion, no iteration cap, and no progress output; the wrapper timeout
kills the process and the entire 262-test run is lost, which is the failure mode
`AGENTS.md`'s command hygiene names in one line: *"A verification that can hang is a verification
that never runs."* The rearm test's recovery loop is correctly bounded
(`for (int32 Second = 0; Second < 200; ++Second)`, `:1148`), so the fix pattern already exists in
the same function.

**Fix:** bound each drain with a cap well above the expected step count (480 one-second steps,
28 800 at 1/60) and assert the cap was not hit.

**Confidence:** high.

---

### F7 — MEDIUM — The "sustainable listening" assertion is independent of `Recovery`

**Where:** `GNFearToolsTests.cpp:1350-1359`.

```cpp
TestTrue(..., Pool * DrainRate < Recovery * (Pool / Recovery));
```

`Recovery * (Pool / Recovery)` is exactly `Pool`, so the assertion reduces to
`Pool * DrainRate < Pool`, i.e. `DrainRate < 1` — already asserted at `:1364-1365` and pinned at
`:1342`. `Recovery` cancels out entirely. The comment says the assertion restates the design
derivation "the pool is 6 s and the recovery is 12 s, so listening is sustainable"; a production
recovery of 0.1 s would still pass. This is a test that cannot fail for the reason it claims to
exist.

**Fix:** compare against the production recovery without the cancelling factor, e.g.
`Pool * DrainRate < Recovery`, and keep `DrainRate < 1.0f` as the separate second claim.

**Confidence:** high.

---

### F8 — MEDIUM — Enabled and shaped are asserted on different bodies

**Where:** `GNNThreatCollisionTests.cpp:1361-1375` (test 6); the same shape at `:1112-1185`
(test 5).

`BodiesWithCollision >= 1` and `BodiesWithShapes >= 1` are independent counts over all bodies.
One body that is enabled but has an empty `AggGeom`, plus one body that is disabled but carries
shapes, satisfies both while nothing in the asset can block: the enabled body generates no
shapes, and the shaped body is demoted to `PhysicsOnly` + all-channels-Ignore
(`BodyInstance.cpp:4827-4830`). Both messages describe a conjunction ("at least one body is
authored with collision ENABLED", "at least one body carries collision geometry") that the code
does not assert.

**Fix:** assert at least one body satisfying `CollisionReponse != BodyCollision_Disabled &&
AggGeom.GetElementCount() > 0`, plus, in test 5, `GetBodyInstance(bone)->GetCollisionResponseToChannel(ECC_Pawn)
== ECR_Block` on that same body.

**Confidence:** high.

---

### F9 — MEDIUM — The "SKIPPED … not a pass and not a failure" branch is a hard failure, and the two skip mechanisms disagree

**Where:** `GNNThreatCollisionTests.cpp:1002-1010` — `TestNotNull` (which calls `AddError` on
null), then `AddInfo("SKIPPED the body count… This test gates the MESH…")`, then `return true`.
Comment at `:1230-1234` claims *"a test that skips on the very configuration it is guarding
cannot fail"*. Helper `SkipWithReason` at `:360-373` uses `AddWarning` + `return true`.

UE 5.9 computes the verdict as
`bTestSuccessful = bTestSuccessful && !CurrentTest->HasAnyErrors() && …`
(`E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Private\Misc\AutomationTest.cpp:1508`), so the
`TestNotNull` branch is a **failure**, not a skip — the opposite of what its own text and test
6's rationale say. Meanwhile the helper's warning-only skip is a **Success**. The same file uses
both policies for "the fixture/asset is not there".

**Failure scenario.** A reader trusts "not a failure" and treats the red run as environmental, or
copies the `AddWarning` pattern into this branch and converts the ghost-asset gate into a green
skip. (The `TestNotNull` behaviour is arguably the right one; the wording and the inconsistency
are the defect.)

**Confidence:** high.

---

### F10 — MEDIUM — `SkipWithReason` makes "the fixture was not there" indistinguishable from a pass in the verdict

**Where:** `GNFearToolsTests.cpp:314-328`; `GNNThreatCollisionTests.cpp:360-373`. Used by five
Tier-2 fear tests (`GNFearToolsTests.cpp:1044-1047`, `:1118-1121`, `:1230-1233`, `:1327-1330`,
`:1429-1432`) and the collision world tests.

`SkipWithReason` calls `AddWarning` and returns `true`. Warnings do not fail a UE automation
test, and `_staging/run_suite.ps1` counts only `Test Completed. Result={Success}` lines
(`:167-178`) — it has no warning check. A fixture regression (GEngine null, or a world with no
physics scene) therefore turns ten tests green-not-run, the suite still reports 262/261/1, and
the only trace is a warning line in a multi-thousand-line log. The header defends this as "a
skipped run is visibly different from a passing one" (`GNFearToolsTests.cpp:101-102`); it is
visibly different only to a reader who greps warnings.

**Failure scenario.** A future commandlet configuration where `GetPhysicsScene()` is null
silently drops the five collision world tests and the five fear Tier-2 tests to `Success`; the
green count is unchanged and no gate fires. This is the brief's "assertion that cannot fail if
the fixture is empty" in its purest form.

**Fix direction:** have `run_suite.ps1` treat `SKIPPED, NOT VERIFIED` as a non-green outcome, or
accumulate a skip counter and fail the suite if any test skipped in a full run.

**Confidence:** high.

---

### F11 — MEDIUM — The collision file's header contradicts the file's own tests and today's `GNThreat.cpp`

**Where:** `GNNThreatCollisionTests.cpp:5` (*"Four contracts"*), `:12` (*"R 44 / half-height
96"*), `:19-20` (*"This file does not test the Physics Asset. It asserts the PROFILE, never the
number of bodies"*), `:25-28` (*"The C++ class never assigns a USkeletalMesh to GetMesh().
BP_Threat does. A spawned AGNThreat therefore has a mesh with NO PhysicsAsset … ZERO collision
bodies"*), repeated at `:1230-1234`.

Against the file itself and production:

- There are **eight** tests (`:575`, `:660`, `:747`, `:812`, `:961`, `:1247`, `:1420`, `:1528`),
  not four contracts.
- The same file asserts half-height **98** and total **196** (`:700-707`), not 96. Production is
  `GNThreat.cpp:865` `InitCapsuleSize(44.0f, 98.0f)`.
- Tests 5 and 6 are entirely body-count and enablement gates, contradicting "never the number of
  bodies".
- `GNThreat.cpp:1144-1209` unconditionally loads `/Game/GN_Character/GN_Grandpa_v43` and calls
  `SetSkeletalMesh` in `BeginPlay` (`:1145-1146`, `:1161`, `:1165`); the only guard is the
  already-v43 case (`:1153-1159`). The latest run proves the spawn does get the mesh:
  `MeshKeepsCollisionBodies` is `Success` (`testrun_w300final_nullrhi.log:5782`), which is only
  possible if the asset is non-null and its body count passes, and
  `RenderedHeightMatchesTheCapsule` is `Success` (`:5840`) on a bare spawned actor while
  requiring a non-null mesh.

**Failure scenario.** The next reader trusts the header, believes the skip branch is the normal
path, and either deletes the body-count gate as untestable or misreads a red skip as
environmental. This is the "a wrong pointer is worse than a wrong number" class the fourth truth
pass in `AGENTS.md` is built around.

**Confidence:** high.

---

### F12 — LOW — `GNFearToolsTests.cpp` header is stale on count, execution status and engine version

**Where:** `:5-18` (*"Twelve tests in two tiers"*, "TIER 1 — SEVEN", "TIER 2 — FIVE"), `:89-102`
(*"NOT YET EXECUTED … compiled by nothing and run by nothing … UNVERIFIED: that this file
compiles"*), `:37-53` and `:80-81` (quotes of the "installed 5.8.3 header",
`AutomationTest.h:4297-4302`, `:4121`, `:4127-4134`, `:1674`, `:1681`).

- The file has **14** `IMPLEMENT_SIMPLE_AUTOMATION_TEST` macros: the twelve described plus
  `FGNInputBindingsTest` (`:1552`) and `FGNMovementFollowsCameraTest` (`:1697`).
- The suite runs them and they pass (suite log above), so "compiled by nothing and run by
  nothing" and the compile UNVERIFIED are false.
- The project is UE **5.9**; in the installed tree `IMPLEMENT_SIMPLE_AUTOMATION_TEST` is
  `AutomationTest.h:4773-4774`, the private macro `:4595`, and the application-context
  `static_assert` `:4601`. The quoted 5.8.3 numbers are all stale.

**Confidence:** high.

---

### F13 — LOW — Stale `file:line` pointers in comments (values right, pointers wrong)

All re-read this session:

| Comment says | Actually |
|---|---|
| `GNNThreatCollisionTests.cpp:401` — `ApplyEndoskeletonCollision (GNThreat.cpp:110)` | definition at `GNThreat.cpp:994` |
| `:724` — `GNCharacter.cpp:23 — InitCapsuleSize(34.0f, 82.0f)` | call at `GNCharacter.cpp:47` |
| `:864` — constructor calls `ApplyEndoskeletonCollision (GNThreat.cpp:46)` | call at `GNThreat.cpp:867` |
| `:873`, `:895-899` — `GNThreat.cpp:177-183` for the PostInitProperties claim | `:177-183` now holds the nav-probe comment; the explanation is `GNThreat.cpp:1254-1268` |
| `:621-641` — `BaseEngine.ini:3110/3112/3113` for Pawn/CharacterMesh/PhysicsActor | 5.9 has them at `:3112/:3114/:3115` (`E:\fortnite\UE_5.9\Engine\Config\BaseEngine.ini`) |
| `:417-423` — `AutomationTest.h:1985-2003` lists the `TestEqual` overloads | 5.9 `int32` overload at `:2124` |
| `:395-399`, `:1022-1029`, `:1131-1132` — `BodyInstance.cpp:571-574`, `:4789-4804` (5.8.3) | 5.9 `InvalidateCollisionProfileName` `:565`, `SetResponseToChannel` `:572` (invalidation `:576`), Disabled mapping `:4827-4830` |

The values quoted are still correct; only the pointers moved. A pointer that lands in a plausible
region is exactly how the 2026-10-05 pass's eleven wrong citations survived one review, so these
are worth a mechanical re-point rather than a silent pass.

**Confidence:** high.

---

### F14 — LOW — Rendered-height test: stale 192 cm comments and a hardcoded 180..205 band

**Where:** `GNNThreatCollisionTests.cpp:1410-1418` (*"the capsule is asserted at 192 cm above"*,
*"against a 192 cm capsule"*), `:1474-1478` (`RenderedCm >= 180.0 && RenderedCm <= 205.0`).

The capsule is **196 cm** since `fabf85f` (2026-11-23; `GNThreat.cpp:850-865`), and this file's
own capsule test asserts 98/196 (`:700-707`). The second assertion — `|RenderedCm - CapsuleCm|
<= 1.0` (`:1482-1485`) — is the real gate and tracks the capsule correctly. The band is a layout
constant: retune the capsule to 210 and the derivation keeps the delta at 0 while the band
falsely fails. `AGENTS.md` §4.1 records this anti-pattern ("a test that pins a layout constant is
a test that will point at nothing").

**Confidence:** high.

---

### F15 — LOW — Input diagnostics misstate the key count, and `bRequired` is dead

**Where:** `GNFearToolsTests.cpp:1597-1598`, `:1618`, `:1623-1627`, `:1634`, `:1662-1669`.

The IMC carries **18** `MapKey` registrations — 8 Move keys via `MapKey` in
`GNCharacter.cpp:250-252` (the source comment at `:232` says eight), 3 Look (`:279-281`), and 7
single-key verbs (`:282-283`, `:291-292`, `:295`, `:299`, `:306`). `NumKeys` is incremented
before the match check and the loop `break`s at the first hit, so it counts at most one per
action: nine. The AddInfo at `:1662-1665` prints that as *"MapKey entries"*, and the comment at
`:1667-1669` says *"eleven keys before peek, twelve after"* — both wrong. `bRequired` is `true`
on every row (`:1586-1594`), so the `else if (E.bRequired)` branch never executes.

**Failure scenario.** The diagnostic a future reviewer would use to confirm binding coverage
under-reports by half and hides exactly the key deletions F3 describes.

**Confidence:** high.

---

### F16 — LOW — Two fixture/type inconsistencies

**Where:** `GNFearToolsTests.cpp:1823` (`if (World.World == nullptr)`), `:1846-1847`
(`TestEqual(..., Pawn->GetController() == PC, true)`).

The movement test bypasses the fixture's own `IsUsable()` predicate (used by the other five
world tests, e.g. `:1044`) and duplicates a different check/message. `IsUsable()` currently only
checks `World != nullptr` (`:302`), so behaviour is identical today; when the predicate grows a
condition, this test will silently diverge. The bool comparison relies on the implicit
bool→int32 conversion because 5.9 has no `bool` `TestEqual` overload (verified by search); it
compiles and passes, but reads as a mixed-type equality.

**Confidence:** high.

---

## Verified sound (so the coverage is not one-sided)

- **Profile assertions match UE 5.9's `BaseEngine.ini`**: Pawn `:3112`, CharacterMesh `:3114`,
  PhysicsActor `:3115`; `PhysicsActor` is QueryAndPhysics/PhysicsBody, blocks Pawn and
  WorldStatic; `CharacterMesh` is QueryOnly and ignores Pawn; the `Custom`-name rationale matches
  `BodyInstance.cpp:565/572-576`. The test comments' line numbers are stale (F13), the values are
  not.
- **Capsule assertions match production**: `GNThreat.cpp:865` 44/98 (196 total);
  `GNCharacter.cpp:47` 34/82 (164 total). The "not a half-height of 196" test at `:702-707` is a
  good guard against the earlier 2x reading.
- **Deferred-BeginPlay fixture**: the `HasActorBegunPlay()` assertions before and after
  `DispatchBeginPlay` (`:838-839`, `:921-923`) genuinely distinguish the two states, so the
  re-apply test is not vacuous.
- **Movement test expectations** match `ComputeCameraRelativeMove` and the modifier chain
  (`Swizzle YXZ` + `Negate` for S/A), including the yaw-90 case that reproduces the playtest
  symptom.
- **Animation extraction instrument**: `FAnimExtractContext`'s default constructor initialises
  all fields (`AnimationAsset.h:303-316`), and sampling the compressed stream with
  `bUseRawData=false` is the correct instrument for these assets; the measured fingerprints and
  per-clip rotation (`testrun_w300final_nullrhi.log:5819-5822`) are genuine, distinct data.
- **Battery model assertions** (clamps, monotonicity, band ordering by value) are correct for the
  model functions; the findings above concern what is *not* tied to production, not the model
  arithmetic itself.
- **`TestEqual`/`TestNotNull` semantics** used by the files match 5.9: no enum/bool overload
  (`AutomationTest.h:2124` is the int32 one), `TestNotNull` adds an error (`:2588-2596`), and the
  enum casts are the right way to call it.

## Not verified by this lane

- The actual `BP_Threat` property overrides (thresholds, hearing range). A byte scan cannot
  settle it; the project records it as the top UNVERIFIED item. F5's point is that neither test
  reads them, not what their values are.
- The RHI test population. The latest measured receipt is `-nullrhi` only; no RHI run was made
  for this review, and none was required.

---

**Found 16 issue(s).**

Report: `E:\GNight\_staging\w99_review_RV23.md`
