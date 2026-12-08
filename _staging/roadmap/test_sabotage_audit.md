# Test sabotage audit — 2026-12-07

Read-only audit of `Source/GrandpaNight/Tests/` for the defect class the project has shipped
repeatedly: **a test that cannot fail on broken code**. This is the target list for a later
sabotage-run wave.

## 0. Snapshot and scope

- Scope: **30 `.cpp` files + `GNTestAccessors.h`** (the brief said 11 — stale). 294
  `IMPLEMENT_SIMPLE_AUTOMATION_TEST` declarations.
- Snapshot hashes (the tree was being edited during this audit; these are the audited bytes):

| File | mtime | md5 |
|---|---|---|
| `Tests/GNMenuWidgetTests.cpp` | 2026-12-07 16:08:42 | `543b5a6d3eb1bc1fc553ce92f067632e` |
| `Tests/GameplayTowerTests.cpp` | 2026-12-07 03:49:18 | `a26af1e4cbaae8d68f7eea3abe0b555f` |
| `Tests/GameplayHomeTests.cpp` | 2026-12-07 03:39:47 | `f25d9c23d04548ec1a18ef8f0f210d29` |

  `GNMenuWidgetTests.cpp` gained 39 lines and `GNCharacter.cpp` 607 lines **during this audit**
  (another lane is writing). Line numbers below are re-read against the hashes above; re-read
  again before running the wave.

### Suite of record, re-counted (not inherited)

`_staging/testrun_w99e1_nullrhi.log.copy`:

- `:2850` `Found 270 automation tests based on 'GrandpaNight+NightWithGrandpa'`
- my own count of its `Test Completed` lines: **269 `Result={Success}`, 1 `Result={Fail}`**
  (`:4942` `EscapeAndLoseGatesResolveAgainstRealLevels`, red by design), 0 `{None}`.

⛔ **That receipt is not for the current tree.** 294 declared tests − 270 listed = **24 absent**:

- **17 new `GrandpaNight.Defend.*` tests** — `GNDefendTests.cpp` (15, untracked, mtime 15:57)
  and `GNHideThreatTests.cpp` (2, untracked, mtime 16:05). The log contains **0** occurrences
  of the string `Defend`; they have never been compiled or run in any receipt on disk.
- **7 render tests** — never listed under `-nullrhi` (expected, documented).

## 1. Method

Full reads of every flagged body, plus mechanical scans over all 30 files for:

1. `if (TestFalse(...))` / `if (TestTrue(...))` guards that skip assertions;
2. `TestFalse` where `TestTrue` was meant (sense checked against the comment);
3. hardcoded pixel/column/offset instead of a searched property;
4. hand-listed arrays compared to a reflective count, one direction only;
5. assertions contradicting their own comment;
6. vacuous waits / assertions inside `if (found)` that silently skip;
7. assertions in a branch that is never taken (dead code after `return true;`).

## 2. Top 10, ranked by risk

Ranking basis: proven-green-over-nothing first, then breadth of the defect, then whether the
value has any other gate in the suite.

| # | Test | `file:line` | Class | Severity |
|---|---|---|---|---|
| 1 | `NightWithGrandpa.Tower.Nav.CoverageNeedsTheLevel` | `GameplayTowerTests.cpp:1152-1189` | only assertion is test-constant vs literal, then skip; **Success in the receipt** | **HIGH** |
| 2 | `SkipWithReason` early-return class (9 files, ~50 call sites) | `GNChaseTests.cpp:301-306` + helpers listed in §3.2 | fixture failure returned as `true` = Success | **HIGH (structural)** |
| 3 | `NightWithGrandpa.Tower.Traversal.FallDeathIsAsymmetricAndPinned` | `GameplayTowerTests.cpp:720-722` | self-copy `N.FallDeathHeightCm` vs `150.0f` | **HIGH** |
| 4 | `NightWithGrandpa.Home.Clock.BatteryOutlivesTheNightSoItIsNotASecondClock` | `GameplayHomeTests.cpp:1716-1717` | self-copy interval `1.5f` | **MED-HIGH** |
| 5 | same Home test | `GameplayHomeTests.cpp:1710-1715` | self-copy loudness `0.35f` | **MEDIUM** |
| 6 | `NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings` | `GNMenuWidgetTests.cpp:4709-4713`, `4815-4821` | hand-listed `Actions`; new action on an already-claimed key invisible | **MEDIUM** |
| 7 | `NightWithGrandpa.Tower.Traversal.ContractIsDeclaredNotAssumed` | `GameplayTowerTests.cpp:412-422` | warning says "not a pass", result is `Success`; named contract never exercised | **MEDIUM** |
| 8 | `NightWithGrandpa.Menu.Settings.AARowNamesAStoredDLSSAlias` and the AA-row-list test | `GNMenuWidgetTests.cpp:4531-4542`, `4584-4609` | assertions gated on the product probe `IsDLSSAvailable()` | **MEDIUM** |
| 9 | Home clock test, battery arithmetic | `GameplayHomeTests.cpp:1689`, `1696` | drain-rate copy feeds `BurnSeconds`; product retune invisible *here* | **LOW-MED** |
| 10 | `NightWithGrandpa.Menu.Widget.OptionColumnNamesEveryEnumRow` | `GNMenuWidgetTests.cpp:3652-3655`, `3863-3878` | five rows' Russian columns reported, never asserted (documented KNOWN GAP) | **LOW** |

---

## 3. Evidence per item

### 3.1 — Tower navmesh coverage: the purest "cannot fail" in the suite

`Source/GrandpaNight/Tests/GameplayTowerTests.cpp:1152-1189`, test
`NightWithGrandpa.Tower.Nav.CoverageNeedsTheLevel`.

```cpp
const FTowerNumbers N = ReadNumbers();
...
TestTrue(*FString::Printf(
        TEXT("PREDICTION for Phase B: the tower's navmesh will be MULTIPLE ISLANDS, not one. ..."),
        N.DeckPitchCm),
    N.DeckPitchCm > 45.0f);

SkipWithReason(*this,
    TEXT("L_TowerNight's live navmesh coverage cannot be read without a bake and a PIE "
         "session, and Phase A is author-only. ..."));

return true;
```

`ReadNumbers` assigns the only operand of the only assertion:

```cpp
// GameplayTowerTests.cpp:234
N.DeckPitchCm = 420.0f;
```

and `SkipWithReason` (`:248-253`) is `AddWarning(...)` + `return true`.

**Why it cannot fail.** `420 > 45` is a test-local constant. No product read enters the
assertion. Any product edit — including deleting `L_TowerNight`'s navmesh entirely — leaves it
green.

**Receipt.** `_staging/testrun_w99e1_nullrhi.log.copy:7201`
`Test Completed. Result={Success} Name={CoverageNeedsTheLevel}`, then `:7203` the warning
`CONTRACT NOT EXERCISED (this is not a pass): ...`.

**Minimal sabotage that WOULD turn it red.** None exists in product code. Demonstrate by
pointing `N.DeckPitchCm` at `0.0f` (test-side edit, expected red) or by deleting the tower's
navmesh and re-running (expected: still Success + same warning — that is the finding).

---

### 3.2 — `SkipWithReason` early-return class: a fixture regression is reported as Success

Helpers that all return `true` after a warning:

| File | Helper | Representative call site |
|---|---|---|
| `GNChaseTests.cpp` | `:301-306` | `:995` |
| `GNDefendTests.cpp` | `:177-182` | `:273` |
| `GNFearToolsTests.cpp` | `:340-348` | `:1138` |
| `GNNThreatCollisionTests.cpp` | `:369-376` | `:679` |
| `GNTerminalStateTests.cpp` | `:999-1005` | `:1478` |
| `GNThreatAnimHysteresisTests.cpp` | `:363-370` | `:536` |
| `GNVerbDriverTests.cpp` | `:205-209` | `:318` |
| `GNVerbDriverFallGuardTests.cpp` | `:387-391` | `:461` |
| `GNHideThreatTests.cpp` | `:145-149` | `:222` |
| `GameplayTowerTests.cpp` | `:248-253` | statement-style, §3.7 |

```cpp
// GNChaseTests.cpp:301-306
static bool SkipWithReason(FAutomationTestBase& Test, const TCHAR* Reason)
{
    Test.AddWarning(FString::Printf(
        TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s"), Reason));
    return true;
}
```

```cpp
// GNChaseTests.cpp:992-996
FScopedChaseWorld World(TEXT("footstep_real_tick"));
if (!World.IsUsable())
{
    return GNChaseTestPrivate::SkipWithReason(*this, *World.UnusableReason());
}
```

**Why it cannot fail.** `RunTest` returning `true` is `Result={Success}`. `AddWarning` is not a
failure. If `FScopedTestWorld` cannot build its world — an engine change, a fixture edit, a
machine without the required subsystem — every guarded test reports Success while checking
nothing.

**Current status: dormant, not proven harmless.** The suite of record contains **0**
`SKIPPED, NOT VERIFIED` lines; the only skip-family lines are three `CONTRACT NOT EXERCISED`
warnings from the Tower tests (§3.7), all `Success`. So this class is not currently firing — it
is one fixture regression away from converting ~50 product tests to Success.

**Minimal sabotage.** Force `World.IsUsable()` false (e.g. null `GEngine` before the fixture is
constructed). Expected: the guarded tests return Success with the warning. **Marked
`UNVERIFIED — needs sabotage run`; the exact fixture line depends on `FScopedTestWorld`'s
implementation, which this lane did not modify.**

---

### 3.3 — Tower FallDeathHeight is compared to its own copy

`GameplayTowerTests.cpp:720-722`, in `NightWithGrandpa.Tower.Traversal.FallDeathIsAsymmetricAndPinned`.

```cpp
TestEqual(TEXT("FallDeathHeight is 150 cm (GNCharacter.h:1325, copied -- see the "
              "private-field caveat in ReadNumbers)"),
    N.FallDeathHeightCm, 150.0f);
```

```cpp
// GameplayTowerTests.cpp:221
N.FallDeathHeightCm = 150.0f;   // private field, no getter -- see the caveat
```

The file admits it at `:163-178`: *"A literal in a test pins NOTHING about the product. ... every
assertion using FallDeathHeightCm compares a DESIGN RELATIONSHIP and would NOT catch someone
editing the field."* The related assertions at `:727-752` (ladder pitch > fall death, 2 rungs,
etc.) all use the same copy.

**Why it cannot fail.** Both sides are test-side. The product value is
`Source/GrandpaNight/Character/GNCharacter.h:1624 float FallDeathHeight = 150.0f;` (the test
comment's `:1325` is stale). There is **no accessor**: `GNTestAccessors.h` has no `FallDeath`
member (0 matches). `GNVerbDriverFallGuardTests.cpp:688-702` explicitly refuses to type the
number, so nothing else gates it.

**Minimal sabotage.** Change `GNCharacter.h:1624` `150.0f` → `300.0f`. Expected: this test stays
green (and all Tower fall arithmetic stays green); no other test catches it. To turn it red you
must edit the test's own `150.0f` at `:221`.

---

### 3.4 + 3.5 — Home dying-torch values are their own copies

`GameplayHomeTests.cpp:1671-1736`, test
`NightWithGrandpa.Home.Clock.BatteryOutlivesTheNightSoItIsNotASecondClock`.

```cpp
// :1710-1717
TestEqual(TEXT("a dying torch emits at 0.35 loudness"),
    GNDyingNoiseLoudnessFromSource, 0.35f);
TestTrue(TEXT("a dying torch is loud enough to start a Stalk"),
    GNDyingNoiseLoudnessFromSource > ThreatCDO->StalkHearingThreshold);
TestTrue(TEXT("a dying torch is never loud enough to start a Charge"),
    GNDyingNoiseLoudnessFromSource < ThreatCDO->ChargeHearingThreshold);
TestEqual(TEXT("it repeats every 1.5 s, so it is a rhythm rather than a single cue"),
    GNDyingNoiseIntervalFromSource, 1.5f);
```

```cpp
// :385-388
// Copied, not read - see the header block on why, with source lines.
static constexpr float GNBatteryDrainRateFromSource = 1.0f;   // GNCharacter.h:864
static constexpr float GNDyingNoiseLoudnessFromSource = 0.35f; // GNCharacter.h:929
static constexpr float GNDyingNoiseIntervalFromSource = 1.5f;  // GNCharacter.h:936
```

Product lines are now `GNCharacter.h:1091` (`0.35f`), `:1098` (`1.5f`), `:1026` (`1.0f`) — the
comments' line numbers are stale, which is itself the copy-rot the test warns about.

**Why they cannot fail.** Both operands are test-side; the two threshold comparisons compare the
copy, not the product. A designer retune is invisible here.

**What still gates loudness elsewhere:** `GNTestAccessors.h:113`
`GetDyingFlashlightNoiseLoudness` exists, and `GNFearToolsTests.cpp:1597` reads it, with the band
asserted at `:1603-1610`. So retuning `0.35` → `0.8` **does** turn `GNFearTools` red — the
project's loudness claim survives at suite level, but this file's local claim does not.

**Interval has no other gate:** no accessor exists for `DyingFlashlightNoiseInterval`
(`GNTestAccessors.h` 0 matches; only `GNVerbDriver.cpp:694` mentions the value in a comment). A
retune of the rhythm is caught nowhere.

**Minimal sabotage.**
- loudness: `GNCharacter.h:1091` → `0.8f`. Expected: Home green, `GNFearTools` red.
- interval: `GNCharacter.h:1098` → `0.2f`. Expected: Home green, everything green.
- to make Home red: replace the copy with `FGNCharacterTestAccessor::GetDyingFlashlightNoiseLoudness(*CharacterCDO)`
  (loudness; accessor exists) and add an interval accessor (does not exist yet).

---

### 3.6 — Controls legend: the hand list is the one-directional part

`Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp:4709-4713` and `:4815-4821`, test
`NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings`.

```cpp
const TArray<UInputAction*> Actions = {
    CDO->MoveAction, CDO->LookAction, CDO->FlashlightAction, CDO->ListenAction,
    CDO->PeekAction, CDO->CrouchAction, CDO->SprintAction, CDO->HideAction,
    CDO->JumpAction, CDO->MenuAction
};
```

```cpp
bOk &= TestEqual(
    TEXT("the legend claims exactly the keys the pawn binds (subset is asserted above, so equal size is equal sets)"),
    Claimed.Num(), Bound.Num());
bOk &= TestEqual(
    TEXT("the legend's row count equals the hand-listed action count (the pairing "
         "itself is asserted per row above)"),
    AGNCharacter::ControlLegend().Num(), Actions.Num());
```

The comment at `:4698-4707` says the count is "the cheap roster check it always was"; the real
pairing loop walks `ControlLegend()` rows only.

**Why it cannot fail (concrete broken input).** Add an 11th `UInputAction` to `AGNCharacter`
bound to **`EKeys::Q`**, which the Peek row already claims. `Bound` gains nothing (Q already
present), `Claimed` gains nothing (the legend omits the verb), and `ControlLegend().Num() ==
Actions.Num()` stays `10 == 10`. Every set assertion, the pairing loop and both counts are green
while the settings legend omits a bound verb — the exact "tenth verb" shape recorded in
`AGENTS.md` §4.

Caveat: the new action lands in `GNFearToolsTests.cpp:1781-1842`'s reflective census
(`Declared.Num() == 10` at `:1918`), so the developer must add it to that table too for the
suite to be green. The legend test then remains the only test that would notice the missing
legend row — and it does not.

**Minimal sabotage that WOULD turn it red.** Add the 11th action + map it to Q + add it to
`GNFearToolsTests`' expected table, but do **not** add a legend row. Expected: legend test green
(the hole). To get red, add the legend row without the hand-list entry (then `11 != 10`).
**`UNVERIFIED — needs sabotage run` (two-file edit).**

---

### 3.7 — Tower "contract declared, not assumed": a warning where the project's rule says red

`GameplayTowerTests.cpp:412-422`, test
`NightWithGrandpa.Tower.Traversal.ContractIsDeclaredNotAssumed`.

```cpp
SkipWithReason(*this,
    TEXT("L_TowerNight has no ladder movement. The player owns Jump (JumpZVelocity 480, "
         "apex 117.6 cm) and Walk (240) and Crouch and Sprint and nothing else - no "
         "climb verb exists in GNCharacter, so the six SM_TowerLadder placements are "
         "geometry neither pawn can enter. Closing this needs a vertical movement mode "
         "on GNCharacter ..."));

return true;
```

The test does assert real jump arithmetic before this (`:382-406`: apex, reach, apex < deck
pitch), so it is not wholly vacuous. What it does not do is exercise the contract in its name.

**Receipt.** `testrun_w99e1_nullrhi.log.copy:7208`
`Test Completed. Result={Success} Name={ContractIsDeclaredNotAssumed}`, `:7210` the
`CONTRACT NOT EXERCISED (this is not a pass)` warning.

**Why it cannot fail on its named subject.** The ladder contract is never asserted; if the
product gained a ladder verb tomorrow, this test would not notice, and if the level lost its
ladders it would not notice. Compare the project's own rule in
`GNCutsceneEndpointTests.cpp:370-371`: *"A red for missing CONTENT is the suite working. A green
for it is the suite lying."*

**Minimal sabotage.** No product line exists to revert. To demonstrate the shape, replace the
skip with `TestTrue(TEXT("a ladder contract exists"), false)` — red. The log above already proves
the green.

---

### 3.8 — DLSS assertions gated on the product's own probe

`GNMenuWidgetTests.cpp:4531-4542` and `:4584-4609`.

```cpp
if (Settings->IsDLSSAvailable())
{
    TestTrue(TEXT("the DLSS representative is one of the offered rows"), ...);
    TestFalse(TEXT("and the alias itself is not - the list is still one row per behaviour"), ...);
}
else
{
    AddInfo(TEXT("DLSS probe failed on this machine, so the DLSS arm of the row list "
        "is absent and its two assertions cannot run"));
}
```

```cpp
if (Settings->IsDLSSAvailable())
{
    Settings->SetAAMode(EGN_AAMode::DLSSUltraPerf);
    ...
    bOk &= TestEqual(TEXT("and the row it selects is the DLSS representative"), ...);
    bOk &= TestFalse(TEXT("the value column no longer says 'not set' over a running mode"), ...);
    bOk &= TestTrue(TEXT("it names DLSS instead"), ...);
}
else
{
    AddInfo(TEXT("DLSS probe failed on this machine: the alias case cannot be exercised here."));
}
```

**Why it cannot fail.** The condition is the product function under test's own availability
probe. If `UGNGameUserSettings::IsDLSSAvailable()` regresses to `false`, both bodies vanish and
both tests stay green; no other test calls `IsDLSSAvailable()` (only these two sites in the whole
test tree). The suite then reports green on a menu that has silently dropped its DLSS rows.

**Current status.** The arm **did** run in the receipt: `:4199`
`config holds DLSSUltraPerf (6), row shows 'DLSS Super Resolution'`, test Success at `:4197`. So
this is a latent hole on non-DLSS machines and under a probe regression, not a current false
green.

**Minimal sabotage.** Make `IsDLSSAvailable()` return `false`. Expected: the two tests green with
only the AddInfo lines. Check §3.8's neighbours (`:4089-4097` assert `Selectable.Num() <
NumEnums`) — they may still pass with the shrunken list. **`UNVERIFIED — needs sabotage run`.**

---

### 3.9 — Home battery arithmetic is computed from the copy

`GameplayHomeTests.cpp:1688-1696`.

```cpp
const float Capacity = CharacterCDO->GetFlashlightBatteryCapacity();
const float DrainRate = FMath::Max(GNBatteryDrainRateFromSource, KINDA_SMALL_NUMBER);
...
const float BurnSeconds = Capacity / DrainRate;
...
TestEqual(TEXT("so a full torch burns for 480 s"), BurnSeconds, 480.0f);
```

**Why it cannot fail on a drain retune.** `Capacity` is a real product read; `DrainRate` is the
test's `1.0f`. Change the product drain to `2.0f` and `BurnSeconds` is still `480`, so the
claim "a full torch burns for 480 s" stays green while the real torch burns 240 s.

**What still gates it:** `GNTestAccessors.h:82 GetFlashlightBatteryDrainRate` and
`GNFearToolsTests.cpp:394-395` compare the product value to `ShippedDrainRate` — that test goes
red on the retune.

**Minimal sabotage.** `GNCharacter.h:1026` → `2.0f`. Expected: Home green, `GNFearTools` red.
To get Home red: read the drain through the existing accessor.

---

### 3.10 — Five enum rows' Russian columns are reported, never asserted

`GNMenuWidgetTests.cpp:3652-3655` and `:3863-3878`, test
`NightWithGrandpa.Menu.Widget.OptionColumnNamesEveryEnumRow`.

```cpp
/** True for the two rows GNMenuOptionEnumText translates. The five false
 *  ones are a KNOWN GAP, and the flag is what forces a reader to decide
 *  rather than inherit. */
bool bHasRussianColumn;
```

```cpp
if (Row.bHasRussianColumn)
{
    const int32 Expected = (Row.Kind == EGNSettingKind::FrameGeneration) ? 3 : 2;
    TestEqual(FString::Printf(
        TEXT("%s has a Russian option column for every value except its named product names"),
        Row.EnumName), RussianDifferences, Expected);
}
else
{
    // Reported, not asserted. This is the honest form: the gap is real, it is
    // five rows wide ...
    AddInfo(FString::Printf(TEXT("%s is a KNOWN GAP: %d of %d option values render "
        "English in a Russian menu"), Row.EnumName, ...));
}
```

**Why it cannot fail for those five rows.** There is no assertion to fail; a half-finished
translation table there degrades to English (the per-value "English is the enum DisplayName"
assertions at `:3806-3829` still run). The gap is documented deliberately, not discovered — but
it means "every string has a Russian translation" is not what this test proves.

**Minimal sabotage.** Flip one row's `bHasRussianColumn` to `true`; expected red, which is the
intended friction when the gap is closed.

---

## 4. Not defects — checked and ruled out (so the wave does not spend time here)

- **The historical `if (TestFalse(...)) { continue; }` guard is gone.** The only occurrence is
  an explanatory comment at `GNAudioDirectorTests.cpp:2490`; the fixed form at `:2496`
  (`if (!TestFalse(...))`) records a failure before skipping and prints the captured lines.
- **No literal-vs-literal assertions** and no identical-argument `TestEqual` (comment-aware
  scan of every call). The two identical-call candidates are purity checks that fail on a
  stateful/random implementation: `GNFearToolsTests.cpp:1084-1086` and
  `GNLoadingScreenTests.cpp:1402-1414`.
- **No dead assertions after an unconditional `return true;`** — brace/comment-aware scan of
  all 277 parsed `RunTest` bodies: 0 hits.
- `if (!TestNotNull(...))` / `if (!TestTrue(...))` guards all record the failure before
  returning — safe (`GNAudioDirectorTests.cpp:1271`, `GNClothAssetTests.cpp:2632`, ...).
- `GNLoadingScreenTests.cpp:2335 if (Significant > 0)` is preceded by `Significant >= 5` and
  has `AddError` in the `else` — safe.
- `GameplayHomeTests.cpp:2260 if (Covering == 1)` is preceded by `TestEqual(Covering, 1)` —
  safe.
- `GNMenuWidgetTests.cpp:2673 if (Row != nullptr)` is preceded by a per-row `TestNotNull` in
  the same test (`:2606` area) — safe.
- `GameplayParkTests.cpp:1670 if (bHit)` is preceded by `TestTrue(bHit)` — safe.
- `GNFearToolsTests.cpp:1777-1842` (every `UInputAction` UPROPERTY vs a table) and
  `GNReflexRowTests.cpp:493-529` (every `EGNSettingKind`) are **both-directional with a
  cardinality check** — the model to copy, not a target.
- `GNMenuWidgetTests.cpp:3061-3097` walks the reflected `EGNSettingKind` and requires every
  member in the hand census — both directions, safe.
- The 7 render tests are absent from `-nullrhi` by design; they are not "skipped".

## 5. Below the top 10 (worth fixing, lower risk)

- `GNMenuButtonAnimTests.cpp:1287-1297` — `if (Count > 2)` excludes the **2-row page** from
  "staggers, does not group". A product change that collapses only the two-row stagger would
  pass; `StaggerStep = 0` would still be caught at 4/9/19/30. Low.
- `GNChaseTests.cpp:2725-2737` — reach assertions skipped when `LoseDistanceCm`/`EscapeRadiusCm`
  is `0`. Necessary for Tower's zero escape radius; the zero lose distance is separately
  asserted at `:1369-1371`. Low.
- `GameplayTowerTests.cpp:1276-1281` — `NoJumpVelocityCanFixTheFirstGap` also ends in a
  `SkipWithReason` "not a pass" warning but has substantive arithmetic assertions before it.
  Low.
- `GNMenuWidgetTests.cpp:4013-4042` — the second hand-listed enum table (seven rows) is checked
  only for distinctness; the roster is reflectively checked elsewhere (`:3061-3097`). Low.
- `GNNitCalibrationWidgetTests.cpp:380-395` — the project-blocked HDR copy is asserted only
  when `bProjectBlocks` is true (machine property, with AddInfo otherwise). Low.

## 6. UNVERIFIED — needs a sabotage run (do not guess)

| Item | Sabotage to run | Expected |
|---|---|---|
| §3.2 SkipWithReason class | force `FScopedTestWorld` unusable (null `GEngine` / fail world creation) | guarded tests Success + warning |
| §3.6 legend | add 11th action bound to Q, add to `GNFearTools` table, omit legend row | legend test green (hole) |
| §3.8 DLSS | make `IsDLSSAvailable()` return false | both AA tests green with AddInfo only |
| §3.1 coverage | delete tower navmesh (or set test constant 0) | still Success (hole) / red on test edit |
| 17 Defend tests | build + run `GrandpaNight.Defend.*` first | never executed; current suite does not include them |

## 7. Files that must be rebuilt before any sabotage result is meaningful

`GNDefendTests.cpp` and `GNHideThreatTests.cpp` are untracked and absent from every receipt on
disk. `GNMenuWidgetTests.cpp` and `GNCharacter.cpp` were modified during this audit. The 06:55
suite of record (270/269/1) is a receipt for an **older tree**; the sabotage wave must build the
current tree and capture its own baseline before reverting product lines.
