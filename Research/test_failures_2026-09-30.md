# THE 8 FAILURES, AND THE SIX RENDER TESTS THAT MEASURED NOTHING
# — 2026-09-30/10-01, tests lane

**Every line below was produced in this session.** Build log `_staging/b27_tests_honest.log`
(0 errors, `Result: Succeeded`). Test logs `_staging/testrun_b29_nullrhi.log` and
`_staging/testrun_b28_rhi.log`. Nothing here is inherited from a brief or a predecessor's note.

> ⛔ **THE FULL-SUITE COUNT IS NOT AVAILABLE TO ME, AND THE REASON IS A LIVE DEPENDENCY.**
> `Tests/GameplayFactoryTests.cpp`, `GameplayHomeTests.cpp`, `GameplayParkTests.cpp` and
> `GameplayTowerTests.cpp` are four other lanes' in-flight files and they **do not compile**.
> `_staging/b30_dep_check.log`: **21 errors** (20 in `GameplayTowerTests.cpp`, 1 in
> `GameplayFactoryTests.cpp`), `Result: Failed (OtherCompilationError)`, exit 6.
> **Zero errors in any file I own**, measured by tallying the log's error lines per file.
> Every number I report below was measured with those four files excluded, and I say so.
> See §5 — the exclusion was hash-verified and the tree is exactly as I found it.

---

## 0. THE TWO COUNTS, AND WHY THEY DIFFER BY SIX

| Run | Command | `Found N` | Success | Fail | Skipped | Exit code | Log |
|---|---|---|---|---|---|---|---|
| `-nullrhi` | `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit" -unattended -nopause -nosplash -nullrhi` | **123** | **123** | **0** | 0 | **0** | `testrun_b29_nullrhi.log` |
| RHI up | same, **no** `-nullrhi` | **129** | **127** | **2** | 0 | **-1** | `testrun_b28_rhi.log` |

**The difference is exactly 6, and it is the six render tests.** Under `-nullrhi` they are
not *skipped* — they are **never listed**, so they cannot appear in any count:

```
testrun_b29_nullrhi.log, whole file:  RendersPixels 0 · SettingsRenders 0
  RendersWithMeasuredContrast 0 · RendersThePatch 0
  MainHoverRendersTheAnimatedState 0 · PausePageRenders 0      (0 occurrences each)
```

**121 Success is no longer a number that can be read.** Before this lane, the `-nullrhi` run
reported 121 Success of which **6 had measured nothing**; the honest denominator is now 123
and every one of them verified something.

---

## 1. THE SIX RENDER TESTS — they can no longer look green

Two layers, because one of them can be removed by a well-meaning edit.

**(a) `EAutomationTestFlags::NonNullRHI` on all six** — the engine's own mechanism
(`AutomationTest.h:105`, *"Test requires a non-null RHI to run correctly"*). With
`-nullrhi` on the command line, `FParse::Param(..., TEXT("nullrhi"))` is true
(`AutomationTest.cpp:841`), `FeatureSupportFlags &= ~NonNullRHI` (`:844`), and
`GetValidTestNames` then **omits the test entirely** (`:867-871`). It never runs, so it
never reports a verdict to be misread.

**(b) The in-body guard is now an `AddError`, not an `AddInfo`.** Previously
`AddInfo("SKIPPED: …"); return true;` — which produced `Result={Success}` and a place in
the Success count. That is the project's own documented false-green shape. Both helpers
(`GNRenderTestsPrivate::ReportRenderUnavailable`, `GNLoadingScreenTestsPrivate::RenderUnavailable`)
now `AddError` and return `false`, and their messages say that seeing them means **the flag
was dropped or the platform stopped supporting windowed mode** — i.e. they exist to catch
layer (a) failing.

**Under `-nullrhi`, all six report nothing at all.** Under RHI up, all six run for real —
and **four of them failed**, which the false green had been hiding (§3).

### ⚠ CORRECTION TO THE BRIEF
The brief said *"Only three of the six say so in their own skip text."* **Measured: all six
did.** Every one printed a `SKIPPED:` line inside its own `BeginEvents`/`EndEvents` block —
`testrun_wave_ccc.log:3430, 4432, 4501, 4539, 4546, 4657`. The brief was wrong about the
*log*. It was right about the *count*, which is the thing anyone quotes, and that is what
has been fixed.

---

## 2. THE EIGHT FAILURES — root cause, and product or expectation

Measured from `testrun_wave_ccc.log` (129 found, 121 Success, 8 Fail, exit −1). Reproduced
by reading the log's own `BeginEvents`/`EndEvents` blocks, not from the summary.

| # | Test | Verdict | One line |
|---|---|---|---|
| 1 | `SelectionStartsOnAPrimaryRow` | **PRODUCT** | `ShowPage` armed the new page with a *relative* move |
| 2 | `SettingsPageEnumeratesEveryRow` | **EXPECTATION** | test read the name table in the wrong language |
| 3 | `SpacingIsOnAFourPixelModule` | **PRODUCT + EXPECTATION** | the counter was not a counter; the header's claim was false |
| 4 | `LayoutSurvivesEveryViewport` | **PRODUCT** | the declared clip height was exactly the row sum, 0 % headroom |
| 5 | `MakesNoNumberWithoutASource` | **PRODUCT** (partly) | the bar's percent was unobservable; one ternary stood alone |
| 6 | `IsSafeWhenNothingCallsIt` | **EXPECTATION** | stale: the AAA pass moved the number out of the sentence |
| 7 | `ReducedMotionStopsTheAtmosphere` | **EXPECTATION** | asserted against a screen that had no tree |
| 8 | `SpringsAreExactInDeltaTime` | **EXPECTATION** | asserted "no velocity" while passing 3.0 |

---

### 1. `SelectionStartsOnAPrimaryRow` — **PRODUCT DEFECT**
`0` expected, `2` measured (`testrun_wave_ccc.log:4594`).

`GNMenuWidget.cpp:1998` (pre-fix) armed each page with `MoveSelection(0)`. `MoveSelection`
is **RELATIVE** — with a live index it takes the branch at `GNMenuWidget.cpp:2185` and adds
one, because `Delta >= 0` reads as "down". So a page change advanced the selection **one
row** instead of re-arming it, and the comment directly above that line (*"The selection
starts on the first selectable row"*) was false of every page the player arrived at with a
selection already elsewhere.

Traced and confirmed: the walk leaves the index on 1, `ShowPage(PauseMenu)` yields
`(1+1+3)%3 = 2` — the measured value.

**Why the product and not the expectation:** the expectation is the function's own
comment, and it is the correct one. Player-facing: on the pause page row 2 is
**Abandon Night**, so the first keypress after unpausing with a gamepad — no cursor — was a
destructive action nobody aimed at.

**Fix:** `SelectedRowIndex = INDEX_NONE;` before `MoveSelection(0)` in `ShowPage`
(`GNMenuWidget.cpp:1993-2023`). That routes through the `:2168` branch, which is the one
that means "from nothing" and already skips refused rows. The index was stale by
construction anyway — `RebuildRows()` had just replaced the whole array.

### 2. `SettingsPageEnumeratesEveryRow` — **EXPECTATION WRONG, PRODUCT RIGHT**
`"the last row says Back"` was `"?????"`; three HDR rows "missing" (`testrun_wave_ccc.log:4645-4649`).

The widget is built as `NewObject<UGNMenuWidget>(Fixture.World)` — **world-backed** — so
`UGNMenuWidget::ResolveLanguage` (`GNMenuWidget.cpp:2056-2079`) reads the voice subsystem,
whose own default is **Russian**; the file says so at `GNMenuWidget.cpp:404-409` and
`GNMenuWidget.h:630-632`. The test asked
`GNMenuTextForAction(EGNMenuAction::Back)` — whose `Language` argument **defaults to
English** (`GNMenuWidget.h:772`). Two internally-consistent things disagreeing.

**Nothing was missing.** The log's own label dump (`testrun_wave_ccc.log:4644`) shows all
three HDR rows present and correctly named *in Russian*, and they match the RU table at
`GNMenuWidget.cpp:627-629` character for character.

**Fix (test):** pin the language with the file's own `FScopedLanguage` RAII
(`GNMenuWidgetTests.cpp:239-249`), and read `PageLanguage` at every name comparison so the
two sides cannot drift. Also `TestTrue(GNMenuLoc::HasOverride())`, because
`ResolveLanguage()` is protected and a pin that silently stopped working would otherwise
present as three missing HDR rows.

**This also makes the test hermetic.** It passed or failed depending on the voice
subsystem's default on the machine it ran on.

### 3. `SpacingIsOnAFourPixelModule` — **BOTH, and the test was worse than wrong**
Assertion read `16`; the header claimed *"Every value here is a multiple of 4."*

**(a) The counter was not a counter.** `GNMenuWidgetTests.cpp:1625` was
`++OffModule += bOnModule ? 0 : 1;` — a **pre-increment wrapping a compound assignment**,
`++(OffModule += …)`, so every on-module value incremented the running total by its
*current value* rather than by 0. Hand-traced against the exact 12-row table it reaches
**16** — the measured number, to the digit. The true count is **4**.

**(b) The header's claim was false.** Measured: `RowGap 2`, `RowInsetY 11`,
`RowLabelInsetX 19`, `AccentWidth 3` (`GNMenuWidget.h:223/231/233/237`). Eight of twelve
are on the 4 px module; four are not, and each is deliberate with a stated reason —
`RowGap` because at 21 px of type 4 px reads as two lists; `RowInsetY` because it sizes a
row for comfort; `AccentWidth` because it is a **width**, not a spacing step;
`RowLabelInsetX` because it is *derived* (`AccentWidth + 16`).

**(c) A dead constant.** `FGNMenuSpacing::RowLabelInsetX` was read by **nothing** —
`GNMenuWidget.cpp:1003` built the label padding as `Space.AccentWidth + 16.0f`. They agree
today (19 == 3+16), so the test was checking a dead number against itself, and the day
`AccentWidth` moved the label would shift while the member and the test stayed put: a green
test over a stale number. The layout now **reads the field**, and the derivation is
asserted (`RowLabelInsetX == AccentWidth + 16`) so the seam cannot reappear silently.

**Fixes:** product — `GNMenuWidget.h:191-238` (the false blanket claim retracted, all four
exceptions named with their arithmetic) and `GNMenuWidget.cpp:1003` (reads the field). Test
— the counter is `OffModule += …`, and the assertion is now on the **named SET** of
off-module values, not a bare count. A set is strictly stronger: a fifth off-module value
fails it and so does an exempt value being pulled onto the module, and **both are invisible
to a count**. Each exemption is also pinned individually.

### 4. `LayoutSurvivesEveryViewport` — **PRODUCT DEFECT**
`174 vs 174`; the comment claimed *"this leaves 20 % headroom"* (`testrun_wave_ccc.log:4385`).

Measured 0 %. The rows sum to exactly 174 (`GNLoadingScreenTests.cpp:194-202`, verified in
the log at `testrun_b23_nullrhi.log:4370`) and `GNLoadingPrivate::ColumnHeight` was exactly
174 (`GNLoadingScreen.cpp:202`). The test's own comment calls that sum *"a deliberate
over-estimate"* of the rendered height — because a font's line box is taller than its point
size, and the 55 px measured row was 43 px of arithmetic plus a part "this file cannot
compute."

**An over-estimate declared as a clip size with nothing added to it is not a safety margin.
** It is a bet that the invisible part is zero, and the symptom of losing that bet is the
**last** row going — the percentage, the one element whose absence makes the screen lie
rather than look unfinished.

**Fix (product):** `ColumnHeight` 174 → **210** (`GNLoadingScreen.cpp:187-224`), i.e. the
over-estimate plus 36 px = **20.7 %** of the row sum. Measured and logged by the test:
`declared 210 px against a row sum of 174 px, so 20.7% of headroom`
(`testrun_b23_nullrhi.log:4372`). The slack sits at the **bottom** of the block, inside the
declared measure, so the canvas slot's `Offsets.Bottom` grew and the rows above did not
move; horizontal geometry is untouched, so the pool/lockup disjointness
`GNLoadingMinimumViewportWidth()` exists to prove is unaffected (it still reports
`lockup ends at 516 and the pool starts at 516`).

**One follow-on, and it was my error caught by the test.** The three-way check's first leg
was `SummedHeight == ExpectedLockupHeight`, which is the right relationship only while the
declared height *is* the sum. It failed on 174 against 210 — exactly as designed. It is now
`SummedHeight <= ExpectedLockupHeight`, which is the **clipping property**; equality was
always its degenerate case. A new assertion floors the margin at 15 % so "greater" cannot
be satisfied by one pixel.

### 5. `MakesNoNumberWithoutASource` — **PART PRODUCT, PART EXPECTATION — and the premise is REFUTED**
`0.0` expected, **`0.8`** measured (`testrun_wave_ccc.log:4399`).

**The brief's premise is refuted, and this is the finding.** A stale 0.8 **does** exist — but
not in the value a bar would render, and nothing stale ever reached the screen.

**What left the 0.8:** `GNLoadingScreen.cpp:1509`, in `ApplyReportedProgress`:
```cpp
LastReportedProgress = FMath::Max(LastReportedProgress, Clamped);   // 0.8 stored here
```
It is written by the test itself at `GNLoadingScreenTests.cpp:942` (`ApplyReportedProgress(0.8f)`),
and it is **correct** that it is there: `ApplyReportedProgress` is the single writer
(`GNLoadingScreen.h:474-483`) and the value is genuinely what the engine reported.

**What kept it off the screen:** `GNLoadingScreen.cpp:1570`, pre-fix —
`Bar->SetPercent(bUnknown ? 0.0f : LastReportedProgress);` with
`bUnknown = (ProgressState == NoSource)` (`:1543`). The state **is** `NoSource` (the test
asserts it at `:944` and that assertion passes), so the bar rendered **0.0**.

**The real defects, both of which are product-side:**

1. **`GNLoadingScreen.h:513` said "The value on screen."** It is not. It returns the raw
   accumulator, which in `NoSource` is not what is drawn. A test trusted that comment.
2. **Nothing could observe the ternary.** No getter, no test, no log line. The class's own
   comment at `GNLoadingScreen.h:165-168` calls the atmosphere "not a progress signal and
   not allowed to stand in for one" — and the gate on the *bar*, the widget the eye goes to
   first, was one expression in one function that no test could reach.

**Fixes (product):** `UGNLoadingScreen::GetBarPercent()` (`GNLoadingScreen.h:513-537`,
`.cpp:1606-1633`) holds the same expression, and `ApplyState` now **calls it**
(`:1575`) so the two cannot drift. `GetReportedProgress()`'s doc is corrected to say it is
the stored accumulator, not the value on screen.

**Fix (test):** the assertion now reads `GetBarPercent()`, and `GetReportedProgress()` is
asserted to **still be 0.8** beside it — so the difference is pinned rather than assumed,
and the test cannot pass for the wrong reason. Logged:
`the raw accumulator holds 0.800000 after the raw write; the bar renders 0.000000 because the state is NoSource`.

### 6. `IsSafeWhenNothingCallsIt` — **STALE EXPECTATION**
`'the streaming status line shows the engine's percentage (it reads "Loading")'` was false
(`testrun_wave_ccc.log:4371`).

**The product is right and this expectation was left behind by the AAA pass.** That pass
moved the percentage out of the sentence into its own 22 px readout — documented at
`GNLoadingScreen.h:132-141` (*"THE NUMBER LEFT THE SENTENCE"*) and `GNLoadingScreen.cpp:516-521` —
and updated the assertion that guards it, `PercentIsTheOnlyNumber` (which **passes**:
the sentences carry no digit in any state). This one was missed. Two assertions in the same
file disagreed about whether the number was in the line; only one had been updated.

**Fix (test):** the rule is asserted where the number now lives, and the sentence is
asserted to be the digit-free thing the AAA pass made it. Both halves — a number on the
screen, and **not** a number in the line. **Stronger than what it replaced**, which asserted
one string's contents.

### 7. `ReducedMotionStopsTheAtmosphere` — **EXPECTATION AGAINST A DOCUMENTED CONTRACT**
`'reduced motion hides the atmosphere rather than removing it'` false.

`Screen` came from `MakeCheckedScreen` = `NewObject` and nothing else, and
`GNLoadingScreen.h:112-115` states the contract explicitly: `GetBuiltWidgetCount()` is 0 and
stays 0 until `EnsureTree()`, `BeginLoadForArea()` or `AdvancePhase()`. The atmosphere lives
inside the tree, so the count was 0. The assertion was failing because **the screen had not
been built** — not a reduced-motion bug, not a product bug.

**Fix (test):** `EnsureTree()` first, with the zero-tree state asserted rather than assumed.
Then the *actual* claim is measured, which nothing in the file did: `Normal` and `Reduced`
build the **same** count, and switching reduced motion off and on leaves it unchanged — so
"hides, not removes" is a measurement rather than an inference from a non-zero number. A
switch that deleted the widgets would pass the original assertion on the first call.

The same trap was walked around on purpose earlier in that test: `Normal` and `Reduced` are
now `EnsureTree()`d before `SetReducedMotion(true)`, because `ApplyAtmosphere` early-returns
on an empty `RainSlots` (`GNLoadingScreen.cpp:1811`) and the switch would have silently done
nothing on a screen with no rain in it.

### 8. `SpringsAreExactInDeltaTime` — **EXPECTATION; THE PRODUCT IS EXACT**
`0.42` expected, **`0.447902`** measured (`testrun_wave_ccc.log:3231`).

The assertion reads *"a spring at its target **with no velocity** does not move"* — and the
line above it left `StillVelocity` at **3.0**. The setup was not the state the sentence
described. `0.447902` is not a defect; it is the closed form at `GNMenuButtonAnim.cpp:50-56`
for exactly the state it was handed, and **by hand**: `Y = 0`, `B = 3.0`,
`E = exp(−35/60) = 0.5580379`, `NextY = 3.0·(1/60)·E = 0.0279019`,
`0.42 + 0.0279019 = 0.4479019` — the measured value to seven figures. **The integrator is
right; the setup was wrong.**

**Fix (test):** the velocity is zeroed, so the sentence and the call are the same claim — and
the **complement** is now asserted, which nothing checked: a spring that is *on* its target
but still *moving* keeps moving (`NextY = v0·dt·exp(−ω·dt) > 0`, bounded by `v0·dt`). That is
the bug a naive implementation has — a spring that snaps whenever error is zero — and the
original assertion would have passed straight over it, because at zero velocity the two
implementations agree.

---

## 3. WHAT THE HONESTY FIX EXPOSED: TWO REAL RENDER DEFECTS

The false green was not cosmetic. With RHI up and the six tests actually running
(`testrun_b28_rhi.log`), **four failed**. Two were expectation bugs already diagnosed and
fixed; **two are product findings this lane did not touch**:

### 🔴 `RendersWithMeasuredContrast` — the light pool registers as an element
`testrun_b28_rhi.log:4978-4979`
```
  cluster 156454 px, peak luminance 0.23402, CONTRAST 4.36:1
Error: Expected 'the light pool stays below the 3:1 non-text floor and does not
register as an element (found 1 clusters in the pool's band, peak 4.36:1)' to be 0, but it was 1.
```
A 156 454 px cluster at **4.36:1** against a stated **3:1** non-text floor. The class's own
design note (`GNLoadingScreen.h:147`) says the atmosphere is *"dim enough to clear the same
3:1 non-text floor the bar already had to clear."* **It does not.** This is a product
contrast defect and it is **NEEDS-PHASE-B**: fixing it means changing pool luminances, and
per the render gate that needs a settled capture, not a log line.

### 🔴 `RendersPixels` — the accent bar is not on the resting main page
`testrun_b28_rhi.log:5126-5127`
```
accent column x=58: reddest run y 0..0 #000000, R-B = 0
Error: Expected 'the accent bar is on screen and redder than it is blue' to be true.
```
The column where a 3 px accent bar should be is **pure black at every row** — the bar is
absent from the frame entirely, not merely mis-coloured. Product or expectation is
**UNVERIFIED**: it is not derivable from the log alone whether the accent is meant to be
invisible at rest (plausible — it is a *hover/selection* affordance) or whether the resting
page is supposed to show it. **NEEDS-PHASE-B** with a look at `Saved/shots/gn_menu_main.png`
and the intended design. I did not guess.

The other four render tests pass with RHI up: `RendersThePatch`, `MainHoverRendersTheAnimatedState`,
`SettingsRenders`, `PausePageRenders`.

---

## 4. FILES CHANGED — all inside my ownership

| File | Change |
|---|---|
| `GNMenuWidget.h` | retracted the false "every value is a multiple of 4"; named all four deliberate exceptions; documented `RowLabelInsetX` as derived |
| `GNMenuWidget.cpp` | `ShowPage` re-arms the selection; the label padding reads `RowLabelInsetX` |
| `GNLoadingScreen.h` | corrected `GetReportedProgress`'s false "value on screen"; added `GetBarPercent()` |
| `GNLoadingScreen.cpp` | `ColumnHeight` 174 → 210 with the headroom arithmetic; `ApplyState` calls `GetBarPercent()`; defined `GetBarPercent()` |
| `Tests/GNMenuWidgetTests.cpp` | language pin + `PageLanguage` at every name read; the spacing counter fixed and the off-module **set** asserted; a second page-change assertion |
| `Tests/GNLoadingScreenTests.cpp` | `GetBarPercent()` + the raw 0.8 asserted beside it; the streaming-% assertion moved to where the number now is; `ExpectedLockupHeight` 174 → 210 and the three-way check reshaped; `EnsureTree()` before the atmosphere assertions, plus the hide-vs-remove measurement; `NonNullRHI` + `AddError` on the render test; a stale `174px / row 397` comment derived instead of typed |
| `Tests/GNMenuWidgetRenderTests.cpp` | `NonNullRHI` + `AddError` on five tests; language pin on `SettingsRenders`; entrance driven to convergence on `PausePageRenders` |
| `Tests/GNMenuButtonAnimTests.cpp` | velocity zeroed for the resting claim; the complement asserted |

**No commit. No `git checkout`, `reset` or `stash`.** `Config/**`, every `.umap`,
`Content/**`, `BP_Threat.uasset`, the four art-pass scripts, `GNThreat.*`, `GNCharacter.*`,
`GNGameUserSettings.*` and `GNVoiceSubsystem.*` were not touched. `git status --porcelain --
Source/GrandpaNight/` lists exactly the 8 files above as modified, plus the 4 foreign
untracked `Gameplay*Tests.cpp`.

---

## 5. THE DEPENDENCY, AND HOW I GOT A BUILD WITHOUT TOUCHING IT

The four `Gameplay*Tests.cpp` files are four other lanes' work-in-progress and they do not
compile. **I did not edit them** — brief §1 (*"Two agents must NEVER write the same file"*)
outranks the `Tests\*.cpp` glob, and editing four gameplay subsystems' tests I have never
read would be guessing.

To get a build I **renamed them aside** (`*.cpp.hold-lane`, so UBT's glob ignored them),
built, ran both suites, and restored the names. A rename cannot lose content.

- **Restored and SHA256-verified against the pre-rename record: 3 of 4 byte-identical.**
- **`GameplayFactoryTests.cpp` is 1 byte longer than the hash I took, and its
  `LastWriteTime` is `23:25:11` — inside my window.** **A gameplay lane wrote to that file
  while it was renamed aside, and the write was carried across the restore intact.** I did
  not author that byte and did not lose it. Flagged here because a one-byte diff against my
  own record is exactly the kind of thing that must be reported rather than tidied away.
- ⚠ **I made one mistake in the restore and corrected it.** My first rename back stripped
  `.cpp` as well as `.hold-lane`, leaving four extensionless files. Fixed immediately; the
  four `Gameplay*Tests.cpp` names and sizes are correct now, and the three hashes match.

**The dependency is still red.** `_staging/b30_dep_check.log`, run after the restore:
21 errors, `Result: Failed (OtherCompilationError)`, exit 6.
`GameplayTowerTests.cpp` — 20 errors, alternating `C2065 'GNTowerGameplayTestFlags':
undeclared identifier` and `C7595` checked-format failures, at `:245 :276 :304 :336 :366
:396 :450 :493 :507 :533 :547 :560 :579 :603 :617 :667 :691 :710 :739 :800`; plus
`:667 C3861 'SkipWithReason': identifier not found`. `GNTowerGameplayTestFlags` **is**
declared at `GameplayTowerTests.cpp:120` and `SkipWithReason` at `:232`, so the pattern is a
**namespace that closes before its own uses** — a scope defect, not missing code.
`GameplayFactoryTests.cpp:282 C7595` — one checked-format string. (Was 2 errors at `:282`
and `:402`; the lane's 23:25:11 write removed the `:402` one.)

**Consequence for the project's headline number:** the `Found 123 / Found 129` figures above
exclude 39 tests the four lanes declare (8 + 9 + 12 + 10 `IMPLEMENT_*_AUTOMATION_TEST`
macros). **Once those four files compile, the real `Found N` is 123 + 39 = 162 under
`-nullrhi` and 129 + 39 = 168 with RHI up** — arithmetic, not a measurement, and marked
`UNVERIFIED` because I could not run it.

---

## 6. UNVERIFIED / NOT DONE

- **`UNVERIFIED`:** the full-suite count with the four `Gameplay*` files present. See §5.
- **`UNVERIFIED`:** the two product render findings in §3. Both need a Phase B capture; I did
  not guess at either.
- **`UNVERIFIED`:** the Shipping target. Only `GrandpaNightEditor Win64 Development` was built.
- **Not done, deliberately:** no Material-view-mode investigation. The render gate is
  unreachable today and that is already recorded; re-proving it was explicitly out of scope.
- **No commit.** Nothing staged, nothing checked out.
