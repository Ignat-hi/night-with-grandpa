# Test suite integrity audit — 2026-10-04

**Lane:** read-only forensic. No build, no test run, no editor, no existing file modified.
One file written: this one.

**Receipts used** (both re-derived in this session, not inherited):

| Population | File | `Found N` | line |
|---|---|---|---|
| RHI up | `_staging\testrun_v43final_rhi.log` (6386 lines) | **202** | `:3184` |
| `-nullrhi` | `_staging\testrun_v43final_nullrhi.log` (5768 lines) | **196** | `:2670` |

Both read with `[System.IO.File]::ReadAllLines`. `rg` is not installed and was not used.

> **Every log line number quoted in this report was re-read and confirmed against the file
> after the report was written** — the 6 fail lines, the 6 RHI-only success lines, the 12 new-test
> success lines, the 3 skip firings, and both `Found N` lines. One error was caught and fixed that
> way: `AssetHasSimulationData` is at `:3913`, not `:3924`. Nothing here is inherited from a brief.

---

## HEADLINE COUNTS

| Question | Answer |
|---|---|
| Test declarations in source | **202** (exact reconcile with `Found 202`) |
| **Tests that CANNOT FAIL** | **4** (3 strict zero-assertion + 1 self-defeating) |
| **Assertions that CONTRADICT their own comment** | **6** (2 TRAP · 2 STALE · 2 CHARACTERISATION-adjacent) |
| **Arithmetically IMPOSSIBLE assertions** | **0** — the historical one is fixed; two instruments I built for this were wrong before the third was right |
| New tests this session | **18** (derived by path-set diff, 18 added / 0 removed) |
| RHI-only tests | **6**, **absent** under `-nullrhi`, not skipped |

---

## 0. INSTRUMENT DISCIPLINE — three of my own instruments were wrong

This is first because two of them would have produced confident false findings, and the
project's own history says that is worse than no finding.

**Bug 1 — braces inside comments silently truncate a `RunTest` body.**
My first census brace-matched from `RunTest(` and reported `A=0` for
`GrandpaNight.Cloth.SimSheetProvenance` with body `578-578` (one line). That test obviously
has assertions. Cause, proved on the offending line:

```
CONTROL line 617 raw : [	//        "bounds_cm_predicted": {]
CONTROL line 617 strip: [	]
  raw braces on 617 = 1
  strip braces on 617 = 0
```

A `{` inside a `//` comment at `GNClothAssetTests.cpp:617` unbalances the count permanently, so
the matcher never finds a close brace and leaves `$end` at its initial value. **Fix:** a
comment/string/char-literal stripper before brace counting. Unclosed bodies after stripping:
**0**.

**Bug 2 — assertion census missed the project's own wrappers.** The first pass counted only
`Test\w+|AddError|AddExpectError` and reported `GNNit.Robustness.NaNContract` and
`NaNNotSilentlyMaximised` as assertion-free. They are 116 and 47 lines of assertions — they
call `ExpectFinite` / `ExpectTrueWithValue`. **Fix:** added the five real wrappers, all
re-derived from their definitions, not guessed:

- `GNNitMathTests.cpp:100` `static void ExpectFinite(FAutomationTestBase&, const TCHAR*, const float)`
- `GNNitMathTests.cpp:109` `static void ExpectTrueWithValue(FAutomationTestBase&, const TCHAR*, const bool, const float)`
- `GNChaseTests.cpp:291` `static void ExpectBeatTableRoundTrips(FAutomationTestBase&, const AGrandpaNightGameMode&)`
- `GNNThreatCollisionTests.cpp:371` `static void ExpectNarrowedEndoskeletonTable(FAutomationTestBase&, const USkeletalMeshComponent*)`
- `GNTerminalStateTests.cpp:1098` `bool RequireLogShape(const TCHAR*) const`

**Bug 3 — the impossible-bracket detector tested the wrong pair of numbers.** My first version
extracted the two *bounds* and asked whether `lo < hi`. Fed the historical offender
`340 > 400 && 340 < 420` it answered **SATISFIABLE**, because `400 < 420`. The impossible thing
is that the shared **value** `340` is not in `(400, 420)`. Corrected instrument, proved both
ways before I trusted its zero:

```
340 > 400 && 340 < 420   -> satisfiable = False
410 > 400 && 410 < 420   -> satisfiable = True
300 > 400 && 300 < 420   -> satisfiable = False
```

**Consequence for this report:** every count below comes from the corrected instrument.
Where a sweep produced only false positives I say so and give the manual verdict, rather than
reporting a number.

---

## 1. ENUMERATION — 202 in source, 202 found, 202 completed

Counted with `[System.IO.File]::ReadAllLines`, parsing
`IMPLEMENT_SIMPLE_AUTOMATION_TEST` **invocations** (the class name is on the invocation line,
the pretty path is a string literal on the next one or two — a `\w+,\s*\w+,` regex matches the
`#define` and returns 5, which is what my first attempt did).

| File | Tests | File lines |
|---|---:|---:|
| GameplayFactoryTests.cpp | 8 | 1061 |
| GameplayHomeTests.cpp | 9 | 1526 |
| GameplayParkTests.cpp | 12 | 1183 |
| GameplayTowerTests.cpp | 9 | 846 |
| GNAudioDirectorTests.cpp | 8 | 2688 |
| GNChaseTests.cpp | 10 | 2064 |
| GNClothAssetTests.cpp | 7 | 1074 |
| GNCutsceneEndpointTests.cpp | 10 | 1168 |
| GNFearToolsTests.cpp | 13 | 1697 |
| GNLoadingScreenTests.cpp | 13 | 2301 |
| GNMainMenuGateTests.cpp | 3 | 252 |
| GNMenuButtonAnimTests.cpp | 16 | 1585 |
| GNMenuWidgetRenderTests.cpp | 5 | 1342 |
| GNMenuWidgetTests.cpp | 18 | 2446 |
| GNNitCalibrationWidgetTests.cpp | 6 | 299 |
| GNNitMathTests.cpp | 21 | 1769 |
| GNNThreatCollisionTests.cpp | 6 | 1156 |
| GNSubtitleTests.cpp | 8 | 1076 |
| GNTerminalStateTests.cpp | 5 | 2343 |
| GNThreatAnimHysteresisTests.cpp | 5 | 1043 |
| GNThreatPerceptionTests.cpp | 2 | 384 |
| GNVerbDriverTests.cpp | 8 | 1131 |
| **TOTAL** | **202** | |

**Reconciliation — three independent counts, all 202:**

1. Source invocations parsed: **202**, distinct pretty paths: **202**.
2. Engine: `Found 202 automation tests based on 'GrandpaNight+NightWithGrandpa'` (`testrun_v43final_rhi.log:3184`).
3. Log `Path={…}` set: **202** distinct. Set difference both directions: **0**.

```
source paths=202  rhi-log paths=202
### In SOURCE but not run under RHI:   (none)
### Run under RHI but not in SOURCE:   (none)
```

**No second test macro exists.** A module-wide grep for
`IMPLEMENT_\w*AUTOMATION_TEST|BEGIN_DEFINE_SPEC|DEFINE_SPEC|IMPLEMENT_CUSTOM_SIMPLE|IMPLEMENT_COMPLEX_AUTOMATION`
returns 218 hits, of which **202** are invocations and **16** are prose inside comments (4
copies of the `#define`, plus sentences such as
`Misc/AutomationTest.h:4297  IMPLEMENT_SIMPLE_AUTOMATION_TEST    1`). **202 is the whole suite.**

### The 202-vs-201 discrepancy that is NOT a discrepancy

A short-name dictionary collapses to 201 RHI entries because `RendersPixels` and `LaysOutTheCanvas`
each exist twice under different classes. Keying on `Path={…}` instead gives 202. **There is no
lost test** — but a count keyed on `Name={…}` alone is wrong, and that is a third way to
mis-report this suite.

---

## 2. TESTS THAT CANNOT FAIL — 4

`SkipWithReason` is lexically inside a helper, so a body-level grep for it returns 0 across the
tests. Resolved by hand instead.

**What every helper does.** All eight definitions are the same shape — `AddWarning` then
`return true`:

- `GameplayHomeTests.cpp:138-143` → `AddWarning(TEXT("CONTRACT NOT EXERCISED (this is not a pass): %s"))`, `return true`
- `GameplayTowerTests.cpp:232-237` → same string, `return true`
- `GNChaseTests.cpp:246-251` → same string, `return true`
- `GNTerminalStateTests.cpp:919-925` → same string, `return true`
- `GNNThreatCollisionTests.cpp:354-361` → `AddWarning(TEXT("SKIPPED, NOT VERIFIED: %s…"))`, `return true`
- `GNFearToolsTests.cpp:318-326`, `GNThreatAnimHysteresisTests.cpp:348-355`, `GNVerbDriverTests.cpp:205-209` → same, `return true`

The helper's own docstring is honest about it — `GameplayHomeTests.cpp:131-136`:
> *"RunTest returning false reads as a failure and true reads as a pass, and both lie… This is
> a COMPROMISE, not a pass."*

**So the question is not whether the helper can lie — it declares that it does. The question is
which skips actually FIRED.** Measured on the logs:

```
=== testrun_v43final_rhi.log ===
  'CONTRACT NOT EXERCISED' lines = 6
  'SKIPPED, NOT VERIFIED'  lines = 0
  TOTAL skip firings          = 6
=== testrun_v43final_nullrhi.log ===
  'CONTRACT NOT EXERCISED' lines = 6
  'SKIPPED, NOT VERIFIED'  lines = 0
```

Both populations, same 6. `SKIPPED, NOT VERIFIED = 0` means **every `World.UnusableReason()`
fixture guard in `GNFearToolsTests`, `GNVerbDriverTests`, `GNNThreatCollisionTests`,
`GNThreatAnimHysteresisTests` and `GNTerminalStateTests` found a usable world** and did not fire.
Those guards are dead code on this machine, which is the correct outcome.

### 2a. The three strict zero-assertion tests (census `A == 0`)

After stripping comments/strings and brace-matching every `RunTest` body, exactly **3 of 202**
contain no assertion call of any kind. All three are `SkipWithReason` + `return true`, and all
three **actually fired**, so each reported `Result={Success}` having asserted nothing.

| # | Test | `file:LINE` | Fired at | Attributed source in the warning |
|---|---|---|---|---|
| 1 | `NightWithGrandpa.Tower.Audio.ShaftAttenuationIsOrphanedWhileReverbIsPlaced` | `GameplayTowerTests.cpp:641` (body 645-709) | `testrun_v43final_rhi.log:6327` | `GameplayTowerTests.cpp(693)` |
| 2 | `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` | `GNChaseTests.cpp:1707` (body 1711-1796) | `testrun_v43final_rhi.log:4590` | `GNChaseTests.cpp(1785)` |
| 3 | `NightWithGrandpa.GNChase.Stamina.FallDeathEndsCHASE_2` | `GNChaseTests.cpp:1802` (body 1806-1905) | `testrun_v43final_rhi.log:4653` | `GNChaseTests.cpp(1893)` |

All three bodies are 65-100 lines of **comment** followed by one `SkipWithReason` and
`return true`. Example, `GNChaseTests.cpp:1782-1795`:

> `// Asserting this against an invented origin would be the worst outcome: a`
> `// green test on fabricated geometry is worse than no test, because it looks`
> `// like evidence.`
> `return GNChaseTestPrivate::SkipWithReason(*this, TEXT("the chase escape/lose gates are …"));`

**Verdict: these are not defects in the "lying" sense — they are loudly-labelled tickets, and
the warning text names what would close each one.** But they are 3 of the 196 green results, and
a reader of the counts alone cannot tell. The prior sweep's figure of 3 `SkipWithReason` tests
returning `true` is therefore **unchanged in kind but the fired set is now 6 tests, of which
these 3 assert literally nothing.** The other 3 fired skips
(`GameplayTowerTests.cpp:297`, `:745`, `:836`) do assert real arithmetic *before* skipping —
`Tower.Traversal.ContractIsDeclaredNotAssumed` asserts at `:285-291`,
`Tower.Nav.CoverageNeedsTheLevel` at `:735-743`,
`Tower.Traversal.NoJumpVelocityCanFixTheFirstGap` at `:825-834`. Those can fail and are not
in this count.

### 2b. A fourth: a test that passes for a reason unrelated to its claim

`NightWithGrandpa.Cutscene.VoiceLinesResolve`, `GNCutsceneEndpointTests.cpp:821`. The test
declares at `:823`:

> `// CATCHES: a sequence naming a voice id that subtitles.json does not carry.`

It then builds the 8 authored keys at `:875-878` and loops them at `:880-897`:

```cpp
for (const FString& Key : AuthoredKeys)
{
    bool bResolved = false;
    for (int32 Index = 0; Index < GNNumVoiceLineIds(); ++Index) { … bResolved = true; }
    TestTrue(FString::Printf(TEXT("the manifest resolves at least one line")), bResolved);
    break; // one pass is enough; the per-key work is NEEDS-PHASE-B item 3
}
```

Three defects in six lines: **`Key` is never read**; the inner loop is over *all* voice ids, not
the authored key; and **`break` fires on the first iteration**, so 1 of 8 keys is examined. The
assertion is "at least one of the 22+ manifest lines resolves to a non-empty file" — a property
of `subtitles.json`, entirely independent of the cutscenes.

**Confirmed it ran and passed rather than taking the documented skip** — the `AddInfo` skip at
`:861-864` did not fire; the manifest loaded and the assertion executed:

```
:4386  Test Started. Name={VoiceLinesResolve} Path={NightWithGrandpa.Cutscene.VoiceLinesResolve}
:4388  [GNLog] voice manifest reading path=E:/GNight/Audio/Voice/subtitles.json
:4389  [GNLog] voice manifest reading path=E:/GNight/Audio/Voice/subtitles.json
:4390  Test Completed. Result={Success} Name={VoiceLinesResolve} Path=…
```

Proof the "skip" text would have been greppable if it had fired (I searched, 0 hits for
`manifest cannot be read`): the instrument works, the branch was not taken.

**Consequence: delete or rename any of the 8 authored voice keys and this test does not move.**
The comment at `:890-891` states the correct rule —

> `// A resolved file does not by itself prove the KEY matches; the key`
> `// check below is what the receiver actually does.`

— and then `:896 break` means **there is no key check below.** Classified **TRAP** in §3 as well.

### 2c. Conditional dead assertions — 33 tests, none currently fired

33 tests place a `return SkipWithReason(...)` guard **before** their assertions, e.g.
`GNTerminalStateTests.cpp:1382` (skip) then `:1385` (first assertion), with **61** assertions
after the guard. If the guard fires, all of them are dead code and the test is green.

**None of these 33 guards fired in either population** (only the 6 firings in §2a, 3 of which
are in this set). So this is a latent class, not a live defect. It is listed because the failure
mode is invisible: the guard is the project's own fixture, and its firing condition
(`World.UnusableReason()`) is a *product* fact — if a level stops loading, 33 tests silently
become green tickets.

### Section 2 verdict

**Cannot fail = 4.** Three are strict zero-assertion skips (loud, honestly labelled, ticket-shaped).
The fourth, `VoiceLinesResolve`, is **not** labelled as anything — it is a green result whose
assertion cannot detect the condition its own comment names. That is the one to fix first.

---

## 3. ASSERTIONS THAT CONTRADICT THEIR OWN COMMENT — 6

### 3.1 ⛔ TRAP — `GameplayHomeTests.cpp:1404-1406` — the name-table method, STILL UNFIXED

The known weakness, re-verified. The comment above it, `:1398-1403`:

> `// HZ_H2_Corridor, NOT "Zone_Corridor". … so the corridor`
> `// zone was never missing and the old expectation was simply a name this level`
> `// has never used. Asserting the real name is what makes this test load-bearing:`
> `// delete or rename the corridor's reverb and it goes red.`

The assertion, `:1404-1406`:

```cpp
TestTrue(TEXT("the level has an AudioVolume for the corridor, named to the spec's own zone "
              "id as HZ_H2_Corridor like its four siblings (HZ_H0/H4/H5/H7)"),
    BufferContainsAscii(MapBytes, "HZ_H2_Corridor"));
```

**The last comment sentence is false and the method cannot deliver it.** `MapBytes` is the raw
`.umap` (`GameplayHomeTests.cpp:1380-1386`), and a package's **NAME TABLE retains every name
ever referenced** — deleting the `AudioVolume` actor removes the object, not the string. This
project has already been bitten by exactly this and written it down: the cutscene camera-cut
investigation found `tracks=1 cut_tracks=0` while a byte scan still found the *strings*
`MovieSceneCameraCutTrack` / `CameraCutSection` purely in the name table. The conclusion
("the corridor zone exists") is **true**; the method is **unfalsifiable**.

**The same method is used twice more in the same test**, both sold as positive proof:
- `:1390-1392` — `"the level ships a TargetPoint called TP_Stairwell, so the flight is a destination the AI and the player can actually be sent to"`
- `:1394-1396` — `"the level lights the stairwell (Lamp_Stairwell), so the shaft is a real space and not a hole in the floor"`

Neither can fail on deletion either. **Classification: TRAP. Status: NOT FIXED since the prior
sweep** — the comment was rewritten to argue the method is load-bearing, which makes it *more*
misleading than before, because it now actively claims falsifiability it does not have.

### 3.2 ⛔ TRAP — `GameplayTowerTests.cpp:699-701` — the same method, moved into a green result

The prior weakness said this test "admits" the name-table problem in a comment. It now states
the name-table claim **inside the warning text of a passing test**, at `:699-701`:

> `"The REVERB half is NOT orphaned - RE_GN_Tower_Shaft and RE_GN_Tower_Hall are placed on "
>  "AudioVolume_0/1/2, which this test verified from the L_TowerNight.umap name table. …"`

and the same claim is asserted as measured fact in the body comment at `:667-673`:

> `// WHAT IS ALREADY WIRED, measured from the level's own name table this`
> `// session (L_TowerNight.umap, 168 023 B):`
> `//   /Game/Audio/Reverb/RE_GN_Tower_Hall …`

**Status: NOT FIXED in substance.** The test still asserts nothing (`A == 0`), and the
unfalsifiable method is now *further* from the assertion, buried in prose a reader of the log
will take as a receipt. The warning text is where a ticket belongs; a measurement claim is not.

### 3.3 ⛔ CONTRADICTION — `GNCutsceneEndpointTests.cpp:890-891` vs `:896`

Quoted in full in §2b. The comment promises "the key check below"; `:896` is `break`. The
comment describes a check that does not exist, immediately before a `Success`. **TRAP.**

### 3.4 ⚠️ STALE — `GNNThreatCollisionTests.cpp:1064-1066` — a premise the product has moved past

The comment justifying the *second*, world-free collision gate:

> `// The one above runs on a spawned AGNThreat, and a BARE C++ actor ships no USkeletalMesh --`
> `// BP_Threat assigns that -- so with no mesh asset it takes the SKIP branch and reports nothing.`
> `// That is honest but it is not a gate: a test that skips on the very configuration it is`
> `// guarding cannot fail, and the configuration being guarded is "which mesh asset does the`
> `// antagonist resolve to".`

**The premise is now false.** The log shows `BeginPlay` *does* assign the mesh on a bare
`AGNThreat`:

```
:5605  [GNLog] threat mesh swapped <none> -> GN_Grandpa_v43; physics bodies now 2
:5616  mesh=GN_Grandpa_v43 physics_asset=GN_Grandpa_PhysicsAsset bodies=2
```

So `MeshKeepsCollisionBodies` did **not** take its skip branch — `'SKIPPED the body count'`
appears **0 times** in the log. The comment at `:1064-1066`, and the whole "why a second test"
rationale above it (`:1062-1074`), describe a configuration that no longer occurs. **STALE** —
harmless today, but it will mislead the next person deciding whether the second gate is
redundant. The second gate is still worth keeping; the *reason* given for it is wrong.

### 3.5 ⚠️ CONTRADICTION (safe direction) — `GNNThreatCollisionTests.cpp:986-989` vs `:990`

> `:986-989`  `// there is nothing to assert a body count ON. That is a skip with a reason, not a pass and`
> `//           not a failure: the claim under test is about the MESH …`
> `:990-997`  `if (!TestNotNull(TEXT("the threat has a USkeletalMesh asset …"), MeshAsset))`
> `//           {  AddInfo(TEXT("SKIPPED the body count: …"));  Grandpa->Destroy();  return true;  }`

If `MeshAsset` is null, `TestNotNull` at `:990` **records an error** — so the test goes
**red**, not green. The comment's "not a failure" is wrong. This errs in the safe direction
(the path is stricter than advertised), which is why it is a documentation defect rather than a
harness hole. It is listed because the same comment shape, if ever copied to a real assertion,
inverts.

### 3.6 ⚠️ TRAP-adjacent — `GNMenuWidgetTests.cpp:1084-1086` — label claims a semantic, assertion counts widgets

```cpp
TestEqual(FString::Printf(TEXT("main-menu row '%s' has no value column"), *RenderedLabel(RowPtr.Get())),
    RowPtr.Get() != nullptr ? RowPtr->GetBuiltWidgetCount() : 0, 6);
```

The label asserts a **semantic property** ("has no value column"); the assertion pins a
**widget count of 6**. Adding a value column *and* removing another widget keeps the count at 6
and the test passes. Mitigating fact, checked rather than assumed: the sibling assertion at
`:664` pins the same proxy to **7** for a scalar row —
`TestEqual(TEXT("and it still carries a value column"), Row->GetBuiltWidgetCount(), 7)` — so the
*pair* does pin the delta even though neither statement is about value columns. **Classification:
TRAP-shaped but currently sound.** Noted so the next edit does not treat `:1086` as a semantic gate.

### 3.7 ✅ CHARACTERISATION (legitimate) — `GNMenuWidgetTests.cpp:1081`

The brief's item 5. **Its line number was stale: the assertion is at `:1081`, not `:1068`.**
Re-derived:

```cpp
TestEqual(TEXT("the main menu is still three rows"), Widget->GetRows().Num(), 3);
```

The literal word "still" in the label is the tell: this **pins current UI on purpose** so that
`SettingsPageEnumeratesEveryRow` (which adds rows to the *settings* page) cannot quietly change
the *main* page. The comment at `:1078-1079` says exactly that. **Legitimate characterisation,
not a bug.** Contrast with §3.6, three lines below it, which *is* proxy-shaped.

### Section 3 verdict

**Contradicts its own comment = 6** — **2 TRAP that can produce false green**
(`GameplayHomeTests.cpp:1406` family, `GNCutsceneEndpointTests.cpp:896`), **1 TRAP that cannot
currently fire** (`GNMenuWidgetTests.cpp:1086`), **2 STALE** (`GNNThreatCollisionTests.cpp:1064-1066`,
`:986-989`), **1 honest characterisation** (`:1081`). The two that matter are the name-table
method and the dropped-key loop.

---

## 4. ARITHMETICALLY IMPOSSIBLE ASSERTIONS — 0

**The historical offender is FIXED, with a dated changelog.**

`GameplayTowerTests.cpp:500-510`, verbatim:

> `// VALUE CORRECTED 2026-10-01: 340 -> 410. The previous value sat BELOW the`
> `// ladder pitch, so it failed the author's own first criterion … The assertion demanded`
> `// \`340 > 400 && 340 < 420\`, which is unsatisfiable by construction; the`
> `// research note that proposed 340 had already noticed this in prose`
> `// (Research\gameplay_tower_2026-09-30.md:345, "340 > 400? No:") without`
> `// reconciling it against the bracket.`

The live assertion, `GameplayTowerTests.cpp:522`:

```cpp
410.0f > N.LadderPitchCm && 410.0f < N.DeckPitchCm);
```

The requirement is stated at `:496-498`: *"a spot one full ladder pitch directly overhead
(400 cm) must stay LETHAL, and the deck one pitch up (420 cm) must become safe. Any value in the
open interval (400, 420) satisfies both."* `410` satisfies it. **Verified satisfiable against
the corrected instrument.**

**Sweep result: 0 statically-impossible brackets remain** across all 24 files — no bracket whose
shared value is a numeric literal and whose two bounds are both numeric literals can hold.

**Two live-state brackets remain**, both with identifier bounds, both satisfiable against measured
geometry, both with the dependency stated in the comment:

| `file:LINE` | Assertion | Bounds come from |
|---|---|---|
| `GameplayTowerTests.cpp:522` | `410.0f > N.LadderPitchCm && 410.0f < N.DeckPitchCm` | `:512-515` — *"Neither pitch is authored in code - 420 is a UPROPERTY comment (GNThreat.h:120) and 400 is measured from the ladder placements … so both are read through FTowerNumbers and the bracket moves if the level's geometry does."* |
| `GameplayTowerTests.cpp:575` | `120.0f < N.DeckPitchCm && 120.0f < N.AttackDistance` | `:564-569` — *"`~120` is the knob's own comment's figure (GNThreat.h:57-58). Two constraints pin it."* |

**Risk on `:522`, stated plainly:** the window is **20 cm wide** and the comment at `:509-510`
says so. A geometry measurement drifting more than ±10 cm turns this red for a *level* reason
under a *code* test. That is a defensible trade, not a defect, and the comment discloses it.

**Bonus — the historical `if (TestFalse(...))` inversion has NOT regressed.** That defect
(`MixerStateDump`, where `TestFalse` returns true *on pass*, so the guard skipped assertions
exactly when the line was found) is the sharpest instance of this project's "assertion written
backwards" disease. Swept for it precisely — `if (TestFalse(` / `if (TestTrue(` with **no**
leading `!` — with the regex proved on both a positive and a negative control:

```
control 'if (TestFalse(TEXT("x"), bIsEmpty))'    matched = True  -> TestFalse
control 'if (!TestFalse(TEXT("x"), bIsEmpty))'  matched = False (the '!' is present)
```

Result: **2 hits, both `if (TestTrue(...))`** at `GNNThreatCollisionTests.cpp:615` and `:631`.
`TestTrue` returns true on pass, so entering the block on success is **correct**. **Zero
`if (TestFalse(` without `!` remain.** For contrast, the suite contains 138 `if (Test…)` guard
uses in total; the rest are `if (!TestNotNull(...)) return false;` fail-fast patterns where the
error is already recorded — correct practice, and the opposite of the `MixerStateDump` bug.

---

## 5. THE 18 NEW TESTS — can each fail on the pre-fix code?

**Derived, not inherited.** I diffed the `Path={…}` set of the 184-baseline
(`_staging\testrun_peek_rhi.log`, 02.10) against the current 202
(`_staging\testrun_v43final_rhi.log`, 04.10):

```
OLD(testrun_peek_rhi.log) = 184   NEW(testrun_v43final_rhi.log) = 202
count added = 18        REMOVED: (none)
```

**+18, −0.** The brief's guesses (8 verb-driver, 2 mesh gates, rewritten cutscene) are all
confirmed, plus 7 cloth tests and 1 more cutscene test the brief did not enumerate.

| # | Test | New result | Can it fail on pre-fix code? |
|---|---|---|---|
| 1 | `GrandpaNight.Cloth.SimMeshIsSkinnedToRealBones` | **Fail** `:3964` | **Yes — and it is red now.** `CA_GN_Cloak` does not exist. |
| 2 | `GrandpaNight.Cloth.AssetHasSimulationData` | **Fail** `:3913` | **Yes**, same missing prerequisite. |
| 3 | `GrandpaNight.Cloth.AssetIsAClothAssetNotAMaterial` | **Fail** `:3924` | **Yes.** `GN_Cloth.uasset` is a `UMaterial`, not a cloth asset. |
| 4 | `GrandpaNight.Cloth.CensusFailsLoudlyOnAMaterial` | **Fail** `:3938` | **Yes**, and its own name asserts it *must* fail loudly on a material. |
| 5 | `GrandpaNight.Cloth.PinMaskRoundTrips` | **Fail** `:3953` | **Yes.** |
| 6 | `GrandpaNight.Cloth.SuspensionFlagRoundTrips` | **Fail** `:3985` | **Yes.** |
| 7 | `GrandpaNight.Cloth.SimSheetProvenance` | Success `:3973` | **No, not on this fix.** It reads `_staging\geo\GN_CloakCloth_sim.pin.json` (`:600-602`), which exists, and JSON-parses real bounds with a 0.5 cm tolerance (`:657-696`). Its own comment `:585-592` records that the *previous* path was broken and made 5 assertions unreachable — **that defect is genuinely fixed.** Weakness: the sidecar is a generator artifact, so it pins the *generator*, not the imported asset. |
| 8 | `NightWithGrandpa.Cutscene.MirrorWindowAdmitsTheFrameZeroKey` | Success `:4348` | **YES — verified, two independent ways.** See below. |
| 9 | `NightWithGrandpa.GNThreat.Collision.GrandpaMeshesCarryPhysics` | Success `:5574` | **YES — and it is the clearest gate in the set.** See below. |
| 10 | `NightWithGrandpa.GNThreat.Collision.MeshKeepsCollisionBodies` | Success `:5614` | **YES.** See below. |
| 11 | `NightWithGrandpa.GNVerbDriver.BatteryBandStaysFullAcrossANight` | Success `:5694` | **N/A — new feature.** See below. |
| 12 | `…GNVerbDriver.BeatPastNightEndIsRejected` | Success `:5712` | **N/A** |
| 13 | `…GNVerbDriver.CrouchIsAssertedPositively` | Success `:5734` | **N/A** |
| 14 | `…GNVerbDriver.DefaultScriptRespectsItsConstraints` | Success `:5749` | **N/A** |
| 15 | `…GNVerbDriver.EmptyScriptProducesNothing` | Success `:5765` | **N/A** — and the weakest of the eight. |
| 16 | `…GNVerbDriver.HoldReappliesMovementEveryTick` | Success `:5782` | **N/A** |
| 17 | `…GNVerbDriver.JumpProducesNoiseAboveChargeThreshold` | Success `:5798` | **N/A** |
| 18 | `…GNVerbDriver.TerminalLineIsAPollableContract` | Success `:5838` | **N/A** |

### 5.1 The rewritten cutscene assertions — the brief's item 4 is VERIFIED FIXED

The prior lane replaced `N MUST BE > 0` (which was green over the dropped frame-zero key) with an
equality, an index-set check, and boundary rows. **The replacement is real and would fail on the
old behaviour.** Proof, by reasoning from the fix (`0db585f`, 2026-10-04 07:41, changed
`FirstWindowOpenBoundSeconds` from `0.0` to a negative seed):

`GNCutsceneEndpointTests.cpp:602-604`:
```cpp
TestTrue(TEXT("the first window's open bound is NEGATIVE - seeded 0.0 the first window was "
              "(0.0, Now] and a t=0 key could never fire in any window"),
    Window::FirstWindowOpenBoundSeconds < 0.0);
```
On pre-fix code this constant is `0.0`; `0.0 < 0.0` is **false → RED.**

`:716-720` — the count is an **equality**, and the comment says exactly why:
```cpp
TestEqual(FString::Printf(TEXT("a %d-key night dispatches every key exactly once over "
                              "240 ticks (dispatched %d) - the count is an EQUALITY, "
                              "not `> 0`: `> 0` is green over a dropped key, which is "
                              "how the input lock shipped"), NumKeys, Dispatched.Num()), Dispatched.Num(), NumKeys);
```
Pre-fix, 6 ≠ 7 → **RED.**

`:730-739` — per-index `Times == 1`, which additionally catches a `>= From` regression that a
tally alone would miss.

`:624-670` — **15 boundary rows**, including the shared-boundary case at `:657-661` whose comment
records that `>= From` *"is the WRONG fix"*, and degenerate/inverted windows at `:666-669`.

`:745-769` — the old seed re-derived, asserting `DispatchedWithOldSeed == NumKeys - 1`. It
calls the **real** `Window::KeyFallsInMirrorWindow` at `:760`, so the predicate is exercised.
*Caveat:* the tick walk at `:752-766` is hand-written in the test rather than driven through
`Tick`, so if production's window shape changes again this block will not notice. It is honestly
labelled as a model (`double From = 0.0;   // the seed this change removed`, `:751`).

### 5.2 The two mesh/physics gates — both genuinely load-bearing

**`GrandpaMeshesCarryPhysics`** (`GNNThreatCollisionTests.cpp:1081`) is world-free and asserts on
the mesh asset itself, at `:1117-1122`. Its comment states the gate property at `:1071-1072`:

> `// It is written to be RED on v43 as it shipped and GREEN only once GN_Grandpa_PhysicsAsset is`
> `// assigned to it, which is the ordering the swap depends on`

and `:939-942` records the measured pre-swap state: *"measured pre-swap: `GN_Grandpa.mesh_physics_asset =
GN_Grandpa_PhysicsAsset`, `GN_Grandpa_v43.mesh_physics_asset = None`"*. On pre-fix v43,
`SkeletalBodySetups.Num()` is 0 → the assertion is **RED**. It also asserts every body bone
resolves against the mesh's own skeleton (`:1126-1150`), which catches a body naming an absent bone.

**`MeshKeepsCollisionBodies`** (`:949`) does the same through a spawned actor, with a guard
deliberately **not** deferring BeginPlay (`:957-959`): *"a deferred world would withhold the very
call under test and this would pass vacuously on a mesh that never got swapped."* The log proves
it was not vacuous:

```
:5605  threat mesh swapped <none> -> GN_Grandpa_v43; physics bodies now 2
:5616  mesh=GN_Grandpa_v43 physics_asset=GN_Grandpa_PhysicsAsset bodies=2
```

Both also carry a second, sharper assertion: `Missing.Num() == 0` over
`SkeletalBodySetups[*].BoneName` against `Skeleton->GetReferenceSkeleton()` (`:1046-1051`) —
*"a PhysicsAsset whose body bones are absent from this mesh's skeleton creates nothing at runtime
while reporting a non-zero count here."* **These are the two best new tests in the suite.**

### 5.3 The 8 verb-driver tests — the question does not apply, and that is the finding

`GNVerbDriver.h` (30 009 B, mtime 04.10 07:23) and `GNVerbDriver.cpp` (41 213 B, mtime 04.10
07:37) are **new product files**; `GNVerbDriverTests.cpp` is mtime 04.10 07:20. On pre-fix code
the class does not exist, so the suite **would not compile** — "can it fail on the old code" is
not a meaningful question for a new feature. They are characterisation-and-gate tests for
something just built, and that is the correct status.

Judged on their own terms they are dense and real. Full assertion inventory extracted; the
per-test counts are 13, 11, 15, 8, 15, 7, 12, 11 — **91 assertions**, against live product state
(beat counts, `GetRejections()`, `GetMovementHoldTicks()`, `IsCrouched()`, `IsPeeking()`,
`IsListening()`, `HasFinished()`, and terminal-line token strings). Representative, `:1103-1110`:

```cpp
TestTrue(TEXT("the terminal line carries the exact token the harness polls for"), …);
TestTrue(TEXT("...the number of beats applied"),  Line.Contains(TEXT("beats_applied=")));
TestTrue(TEXT("...the number of beats refused"),  Line.Contains(TEXT("beats_rejected=")));
```

Two of them are explicitly **negative controls**, which is good practice and worth naming so they
are not mistaken for tautologies later: `EmptyScriptProducesNothing` (`:443-454`, asserts an
empty script applies 0 beats, rejects 0, requests no movement, and moves no state) and
`:394` `TestFalse(TEXT("a landing makes NO [GNLog] line of its own …"))`.

**One is weaker than the rest:** `EmptyScriptProducesNothing` asserts that an empty input
produces an empty output, for a driver whose entire job is to apply a script. It would only fail
if the driver spontaneously invented beats. It is a legitimate smoke check, not a gate, and
`:861` shows the authors knew it — *"the default script is not empty - an empty table would
satisfy every …"* — which is precisely why they wrote a second test.

---

## 6. THE POPULATION ASYMMETRY — 6 tests absent, not skipped

**Both populations, re-derived:**

| | RHI (`testrun_v43final_rhi.log`) | `-nullrhi` (`testrun_v43final_nullrhi.log`) |
|---|---|---|
| `Found N` | **202** at `:3184` | **196** at `:2670` |
| `Test Completed` lines | **202** | **196** |
| Success / Fail | 196 / 6 | 190 / 6 |

**The 6 tests present under RHI and absent under `-nullrhi`:**

| Test path | Source | RHI `Test Started` | nullrhi `Test Started` | RHI verdict |
|---|---|---|---|---|
| `NightWithGrandpa.Calibration.Widget.RendersThePatch` | `GNMenuWidgetRenderTests.cpp:879` | `:4258` | **ABSENT** | Success `:4262` |
| `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast` | `GNLoadingScreenTests.cpp:1949` | `:6003` | **ABSENT** | Success `:6005` |
| `NightWithGrandpa.Menu.Widget.MainHoverRendersTheAnimatedState` | `GNMenuWidgetRenderTests.cpp:800` | `:6080` | **ABSENT** | Success `:6083` |
| `NightWithGrandpa.Menu.Widget.PausePageRenders` | `GNMenuWidgetRenderTests.cpp:1184` | `:6121` | **ABSENT** | Success `:6124` |
| `NightWithGrandpa.Menu.Widget.RendersPixels` | `GNMenuWidgetRenderTests.cpp:505` | `:6141` | **ABSENT** | Success `:6144` |
| `NightWithGrandpa.Menu.Widget.SettingsRenders` | `GNMenuWidgetRenderTests.cpp:947` | `:6256` | **ABSENT** | Success `:6267` |

**Absent, not unreported — and instrument proved on both sides:**

1. There is **no `Test Started` line at all** for any of the 6 in the `-nullrhi` log, so the
   engine never selected them. They are not selected-then-hidden.
2. **`Result={Skipped}` count = 0 in BOTH logs.** If they were skipping they would appear with a
   `Skipped` verdict and be countable. They appear in neither count.
3. **Control proving the "Started" parser works on a path present in both populations:**
   ```
   both present: nullrhi Started :5322  NightWithGrandpa.Home.Audio.Phase4BeatRowsArePinnedByName
   both present: nullrhi Started :3308  GrandpaNight.Audio.SurfaceVariants
   ```
   So the zero is a property of the render tests, not of the parser.

**These are exactly the pixel tests.** 5 of the 6 live in `GNMenuWidgetRenderTests.cpp`, 1 in
`GNLoadingScreenTests.cpp`. None is a logic test.

### What a `-nullrhi`-only count silently omits

**It omits the entire render gate — the only instrument in this project that can see contrast,
clipping, and soft-locks.** `AGENTS.md` §4.1 calls the render gate "the highest
yield-per-minute verification in the project, and it is not a substitute for tests — it is the
only thing that sees what the assertions cannot", and records that a settings page shipped as
one row with no way back out while every field assertion was green. All six omitted tests are
pixel reads. A `-nullrhi` run reports `190/196 Success` and is **silent** about the fact that it
never looked at a single rendered pixel.

Two further consequences of the asymmetry, both of which have bitten this project before:

- **Never pair a count from one population with a delta from the other.** `202-196 = 6` and
  `196-190 = 6` is a coincidence: the *same six* cloth tests fail in both, while a *different*
  six are missing from one. Reading "the delta is 6, so the RHI-only tests must be the failing
  ones" is wrong, and it is the natural mistake to make with these two numbers.
- **`GrandpaNight.Cloth.*` failing in both populations** means the 6 expected-red are **not**
  RHI-only, so they do count under `-nullrhi`. The brief's framing holds: the RHI-only set is the
  render six, and they are a subset of the *passing* 196.

### The `mirrored_events` claim (weakness 6) — fixed, and proven on 1 of 3 cutscenes

The brief noted that *"every one of the 41 PIE logs read `mirrored_events=6`. Nothing caught
it."* Swept every log over 100 KB in `_staging`:

```
total 'cutscene endpoint FINISHED' matches across all logs = 39
  CS_01_Gate=6     x36    e.g. pie_cutscene.log:3368
  CS_01_Gate=7      x1    e.g. pie_L_ParkNight_104439.log:3357
  CS_02_Factory=6  x1    e.g. pie_L_FactoryNight.log:3373
  CS_03_Dawn=6     x1    e.g. pie_L_HomeDawn.log:3420
```

**39 matches, not 41** — two of the cited logs no longer carry the line. Reporting 41 would have
been inheriting a brief.

The fix works, end to end in a real PIE run:

```
_staging\pie_L_ParkNight_104439.log:3320  cutscene endpoint PLAN cutscene='None'
    path='/Game/GrandpaNight/Cutscenes/CS_01_Gate' event_keys=7 engine_bound=0
    driver=cxx-mirror mirror=1
_staging\pie_L_ParkNight_104439.log:3357  cutscene endpoint FINISHED cutscene='CS_01_Gate'
    mirrored_events=7 engine_bound=0
```

`event_keys=7` authored, `mirrored_events=7` dispatched — the dropped key is gone.

**⚠️ But only `CS_01_Gate` has been re-run.** The fix commit is
`0db585f "Fire the frame-zero cutscene key so the player is actually locked"`, dated
**2026-10-04 07:41:15 +0500**. Log mtimes:

| Log | mtime | vs fix | `mirrored_events` |
|---|---|---|---|
| `pie_L_ParkNight_104439.log` | 2026-10-04 10:51:23 | **after** | **7** ✅ |
| `pie_L_FactoryNight.log` | 2026-10-01 16:31:01 | **3 days before** | 6 |
| `pie_L_HomeDawn.log` | 2026-10-01 16:42:24 | **3 days before** | 6 |

**`CS_02_Factory` and `CS_03_Dawn` are `UNVERIFIED` since the fix.** They are not failing — their
logs simply predate it. The honest claim is *"the frame-zero fix is proven on 1 of 3 cutscenes"*,
not *"all three are fixed."* The predicate is shared (`KeyFallsInMirrorWindow`) and the other two
sequences show `event_keys=6`… **UNVERIFIED — I did not read their PLAN lines**, so I cannot
state their authored key counts from this session.

---

## 7. WHAT I DID NOT VERIFY

- **`AGENTS.md` §4's `178/178` and `184/184` are stale.** Current receipts are **196/190/6** and
  **202/196/6**. The §4 table still describes the 02.10 state.
- **No build, no test run, no editor.** Every count is from existing logs and source. Nothing here
  is a fresh execution.
- **`_staging\run_suite.ps1` was not run.** I read the two most recent logs it produced
  (`testrun_v43final_*`, 04.10 10:53/10:54) rather than re-deriving the command line. The
  `-ExecCmds` quoting contract is therefore **taken from the log's own text**, which reads
  `Found 202 automation tests based on 'GrandpaNight+NightWithGrandpa'` — the `+` is present, so
  the filter arrived intact in these two runs.
- **The `authored key count` for `CS_02` / `CS_03`** — not read (see §6).
- **Whether `SimSheetProvenance`'s bounds tolerance is still right.** Its sidecar parses and the
  test passes, but the expected bounds at `:657-661` are 3-sign-fig roundings of a
  4-decimal-emitted JSON — the exact mismatch its own comment at `:625-628` describes. It passes
  today at 0.5 cm; I did not recompute the deltas.
- **`GNAudioDirectorTests.cpp` has 8 tests and `GNSubtitleTests.cpp` has 8**, both down from the
  11/11 and 11/11 a naive `Test\w+` count would suggest — because several call shared wrappers.
  I did not audit those two files' internals for comment contradictions.

---

## 8. RECOMMENDED ORDER (highest yield first)

1. **`GNCutsceneEndpointTests.cpp:880-897`** — delete the `break`, iterate all 8 keys, resolve the
   *specific* key. It is the only green test in the suite whose assertion cannot see the
   condition its own comment names. One-line-ish change, and §3.3's dangling "the key check
   below" becomes true.
2. **`GameplayHomeTests.cpp:1390-1406`** — three name-table assertions sold as positive proof.
   Either resolve them editor-backed, or relabel them honestly as *"the string is present in the
   package"*, which is all they can show. ⛔ Do not leave `:1402-1403`'s falsifiability claim in
   place; it is the specific sentence that will be trusted.
3. **`GameplayTowerTests.cpp:645-709`** — move the `:667-673` name-table "measurement" out of a
   passing test's body and `:699-701` out of its warning text, or convert the test to assert
   something. It currently contributes 65 lines of comment and 0 assertions.
4. **`GNNThreatCollisionTests.cpp:1062-1074`** — delete or correct the stale "a bare C++ actor
   ships no USkeletalMesh" premise. The gate it justifies is good; the reason is wrong.
5. **Re-run `CS_02_Factory` and `CS_03_Dawn` in PIE** — the only way to close the frame-zero fix on
   all three cutscenes. Two log files, no code change.
6. **Report counts as a pair, always.** `202/196/6` (RHI) with `196/190/6` (`-nullrhi`), from the
   same build, never one without the other and never a delta across them.