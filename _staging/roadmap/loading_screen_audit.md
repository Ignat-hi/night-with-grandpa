# Loading screen audit — 2026-12-07

**Lane:** read-only audit. No project edits, no build, no editor, no commits.
**Tree:** HEAD `b0cb55e` + one uncommitted delta: `Tests/GNLoadingScreenTests.cpp` gains three
includes (`RHITypes.h`, `TextureResource.h`, `UObject/Package.h`, `git diff` = 3 insertions).
`GNLoadingScreen.cpp` and `.h` are clean at HEAD.
**Files read in full:** `Source/GrandpaNight/GNLoadingScreen.h` (941 lines),
`GNLoadingScreen.cpp` (2174), `Tests/GNLoadingScreenTests.cpp` (2458).
**Commit read:** `a4edfc3` (diff + build log).

---

## 1. The spec question — there is no loading-screen section to quote

Searched before concluding:

| Doc | Result |
|---|---|
| `Research/UI_SPEC.md` | **0 occurrences of "loading", case-insensitive** (`Grep -i` count = 0). Its headings run §0–§9: HUD, Listen vignette, subtitles, pause/main/settings menus, HDR calibration, controls — no loading screen. |
| `GDD.md` | **0 occurrences of "loading" or "загруз"** (case-insensitive). |
| `docs/ROADMAP.md` | One changelog row, `:122` — "Menu is bilingual RU/EN; loading-screen lockup seam shipped … `a4edfc3`". No requirement. |
| `README.md` / `AGENTS.md` §4 | The loading screen has no row in either status table. |

The requirements that exist are the implementation's own contract
(`GNLoadingScreen.h:27-267`, "THE POINT OF THIS SCREEN: IT MUST NOT LIE") plus the lane report
`Research/loading_screen_2026-09-30.md`. **That report is stale in two places:** its §4 lists
"8 tests" (the file now holds 13) and its §8 says "Strings are English-only" (bilingual landed
afterwards — `Tests/GNLoadingScreenTests.cpp:769-945`). It also describes the pre-AAA widget set
(40 pt title, 5 widgets) that the AAA pass replaced.

**Consequence:** requirement drift cannot be detected against a document, because the document
is a code comment. Every row below is sourced to the header or the lane report and marked as
such.

---

## 2. Requirement → implementation → test table

| # | Requirement (source) | Implemented (file:line) | Tested (test + line) | Gap |
|---|---|---|---|---|
| R0 | The screen is shown during a level load and removed when it may be dismissed (purpose of the class; `GNLoadingScreen.h:154-168` wiring recipe) | Class exists; **never instantiated anywhere**. Grep for `UGNLoadingScreen` / `BeginLoadForArea` / `CanDismissNow` across `Source/` hits only the class and its tests. No `Loading` asset under `Content/`; no loading-screen key in `Config/` (only `bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically`, `DefaultEngine.ini:918`); `GrandpaNightGameMode.cpp` has no `MoviePlayer`/loading reference | none | **G1** |
| R1 | Tree built in `Initialize()`, `EnsureTree()` self-heals a null `WidgetTree` (`H:12-25, 109-124`) | `cpp:803-820`, `BuildTree:835-864` | `LaysOutTheCanvas:558-578`; `SelfHealsWithoutInitialize:643-677` | none |
| R2 | No timer; progress only from `FStreamableHandle::GetProgress` / `HasLoadCompleted` (`H:35-94`) | `PollProgress:1608-1638` (completion checked first, `:1627`); `ApplyReportedProgress:1640-1653` (single writer) | `MakesNoNumberWithoutASource:1070-1084`; `ProgressIsMonotonicPerLoad:1157-1167`; `IsSafeWhenNothingCallsIt:1581-1609` | none |
| R3 | `NoSource`: empty track, **empty** percent readout, digit-free sentence (`H:77-94, 617-627`) | `GetBarPercent:1771-1775`; `GetPercentText:1792-1795`; `GNLoadingTextForStatus:605-612` | `MakesNoNumberWithoutASource:1019-1134`; `PercentIsTheOnlyNumber:1247-1272` | none |
| R4 | `Complete` only from `HasLoadCompleted`; 1.0 never shown before (`H:90-94`) | `cpp:1627-1632`; refusal in `SetProgressState:1662-1665` | `HoldsAtCompletion:1486-1505` drives a real resident load to Complete; `IsSafeWhenNothingCallsIt:1594-1597` | Complete frame still never **rendered** (lane doc §8, unchanged) |
| R5 | Monotonic within a load; a new load resets to zero (`H:491-500`) | `ApplyReportedProgress:1650-1651`; `BeginLoadForArea:1492`; `AdvancePhase:1589-1590` | `ProgressIsMonotonicPerLoad:1157-1195` | none |
| R6 | Phase names from the enum's `DisplayName`; GDD names exact (`H:399-429`) | `GNLoadingTextForPhase:533-554` | `LabelsComeFromTheEnums:956-977`; `PhasesAdvance:739-759` | none |
| R7 | RU/EN bilingual; the language argument is read, never a static (`H:407-421, 854-887`) | `Translate:396-400`; Russian tables `:406-434`; `ResolveLanguage:473-489` | `IsBilingual:808-944` | none |
| R8 | Lockup bottom-left, pool right, **zero** overlap at every shipping viewport; minimum width derived (`H:910-940`) | `GNLoadingLockupRect/GNLoadingPoolRect:677-698`; slot `BuildTree:1173-1189` | `LayoutSurvivesEveryViewport:1699-1881`; current receipt `testrun_w99e1_nullrhi.log.copy:6655-6658` (220 declared / 174 rows / 26.4%) | none in arithmetic; render confirmation absent (G7) |
| R9 | One row table read by the build and published for the test (the "lockup seam", `H:923-940`) | `LockupRow:268-284`; `GNLoadingLockupRows:700-736`; `BuildTree:1236-1241` | `AssertComposedLockupRows:269-324` | **G9** — the test checks the published table, not that `BuildTree` used it |
| R10 | Text ≥ 4.5:1, non-text ≥ 3:1, **measured from rendered pixels**; the light pool is deliberately the one sub-floor element (`cpp:61-161, 338-377`) | palette `cpp:106-161` | `RendersWithMeasuredContrast:2184-2348` | **G7** (no current-tree receipt), **G10** (per-row text floor not asserted) |
| R11 | Rain and pool are actually drawn, and the rain is in the empty upper frame (`cpp:918-1097`) | `BuildTree:934-1097`; `ApplyAtmosphere:1970-2065`; `NativeTick:2099-2166` | `:2372-2426` (rain), `:2435-2453` (pool) | **G4, G5** — both assertions measure the wrong element |
| R12 | Reduced motion stops the weather and changes **nothing** about progress (`H:676-735`) | `IsAtmosphereAnimated:1887-1917`; `ApplyAtmosphere:2015-2034`; tick gate `:2099` | `ReducedMotionStopsTheAtmosphere:1916-2089` | **G6** — visibility is not asserted; no reduced-motion render |
| R13 | Dwell holds a **true** 100%; `CanDismissNow` is the only supported teardown gate; the widget never removes itself (`H:634-674`) | `GNLoadingDwellRemaining:631-650`; entry reset `SetProgressState:1675-1679`; `CanDismissNow:1852-1872`; no `RemoveFromParent` anywhere (only the comment `:1866`) | `HoldsAtCompletion:1361-1515` | **G2, G3** |
| R14 | Safe to construct and never call; deleting the three files breaks nothing (`H:100-124`) | `:794-801`; every entry point guarded | `IsSafeWhenNothingCallsIt:1533-1669` | **G1** — "deletable" is true because nothing uses it at all |

---

## 3. The four specific checks

### 3.1 The loading-lockup seam — what `a4edfc3` actually fixed

The commit message ("`GNLoadingLockupRows()` publishes the composed lockup row table … BuildTree
reads the same table") **overstates the diff**. `git log -S "GNLoadingLockupRows"` returns only
`ce1fa9e` (the wave-5 working-tree snapshot): the seam already existed. What `a4edfc3` changed in
these files is:

1. **`GNLoadingScreen.cpp`** — three calls now cast the row height explicitly:
   `AddTypeRow(..., static_cast<int32>(OverlineRowDef.Height), ...)` at `:1244`, `:1255`,
   `:1267`. `AddTypeRow` takes `int32 FontSize` (`:1198`) while `FGNLoadingLockupRow::Height` is
   `float`; the casts are the compile-facing half of the commit. Build receipt:
   `_staging/w99_wave5_build3.log:60` `Result: Succeeded`.
2. **`Tests/GNLoadingScreenTests.cpp:298-323`** — the Top-chain assertion now compares the
   product's composed rows against **the design table's** running sum
   (`ExpectedLockupRows[Index].Height + GapBelow`, `:311-312`) instead of the product's own
   accumulation. Before this, a composition that forgot to advance a row would agree with
   itself. The expected table is `:238-246` (13/46/15/1/3/30 with gaps 10/6/26/14/10/0).

**Seam verdict:** the published side is genuinely two-sided now (product table vs design table vs
design running sum). The remaining hole is that no test reads back a built widget: a future edit
could hardcode `46` in `BuildTree` while `LockupRow` keeps returning 46 and the test stays green.
Gap **G9**; closing check: construct the screen and compare the six rows' actual values
(`UTextBlock` font size, `USizeBox::GetHeightOverride()` + override flag,
`UVerticalBoxSlot::GetPadding().Bottom`) against `GNLoadingLockupRows()`.

### 3.2 The tick strip — it is not in this screen, and the docs cannot be re-derived

**There are no tick labels in `GNLoadingScreen`.** Checked every revision of the file that exists
in this repo (`3b40ac2`, `c204719`, `8440b02`, `b57cef6`, `ce1fa9e`, `a4edfc3`): the only "tick"
strings are `NativeTick` and comments. HEAD has no step/percent tick widget; its only percentage
is the single right-aligned readout (`GNLoadingPercent`, `BuildTree:1404-1431`).

The project documents attribute a near-illegible `0% 20% … 100%` strip to **the loading screen**
(`AGENTS.md` §4.1 retraction at `:744-784`; `docs/topic/rendering-and-dlss.md:242-243`;
`docs/topic/known-false-claims.md:1163-1166`), while `GNLoadingScreen.cpp:80-83` still repeats the
**retracted** attribution to the calibration screen. Neither attribution is reproducible from
`Source/`: the only `%d%%` formatter is the settings Resolution-Scale row
(`GNMenuWidget.cpp:1335`), and `GNNitCalibrationWidget`'s `StepLabel`
(`GNNitCalibrationWidget.inl:50, 403, 517`) renders step titles, not percent ticks. **Which screen
ever drew the strip is UNVERIFIED** — recorded here so the next reader does not assume the loading
screen sources contain it.

**Is contrast asserted on measured pixels?** Yes, for this screen, but only in the RHI population.
`RendersWithMeasuredContrast` renders 1280×720 offscreen, reads `RCM_UNorm` pixels
(`:478-526`), converts sRGB→relative luminance itself (`:326-348`), finds the backdrop as the
modal bucket (`:443-452`), and scores each cluster at its peak (`:454-469`). The thresholds are
`:2281-2341`: all significant clusters ≥ 3:1 except exactly one sub-floor cluster ≥ 50,000 px
(the pool), and ≥ 2,000 px in clusters ≥ 4.5:1. A re-created near-illegible strip below 3:1 would
therefore fail as a **second** sub-floor cluster. But there is **no receipt for this on the current
tree**: see §3.4.

### 3.3 The transition out — nothing hides it, and the documented gate can soft-lock

- **Who hides it: nobody.** No `RemoveFromParent` in the class (only the comment at `cpp:1866`);
  no production caller anywhere in `Source/` (grep above); no `Content/` asset; no `Config/` key;
  no GameMode reference. The screen is never shown in the shipped game, so it cannot soft-lock a
  player today. It also cannot do its job today — **G1**.
- **The documented recipe is a trap for the future wiring.** `GNLoadingScreen.h:164-168` says the
  wiring recipe is to gate the remove on `CanDismissNow()`, and `:664-668` calls it "the only
  supported reason to remove this screen". But `CanDismissNow()` requires
  `ProgressState == Complete` (`cpp:1870-1871`), and `Complete` is refused without a valid handle
  (`cpp:1662-1665`). `NoSource` — the reachable state when `BeginLoadForArea` returns false
  (null path, or `UAssetManager` not initialised, `cpp:1508-1512`) — is **permanently
  non-dismissible**. The suite deliberately asserts that: "a screen with no load must never claim
  it can be dismissed" (`Tests:1433-1434`). So a future flow that shows the screen before a load
  exists and follows the header's recipe soft-locks. **G2.**
- **The positive direction of the gate is never asserted.** `CanDismissNow` appears in the tests
  only at `:1434` and `:1448`, both `TestFalse`. A gate stuck false forever would pass every
  loading test. **G3.** Closing check is cheap: in `HoldsAtCompletion`, after the real resident
  load reaches Complete (`:1496-1512`), advance the dwell to exactly `MinimumDwellSeconds` and
  assert true; one tick before, assert false.

### 3.4 `-nullrhi` vs RHI — which assertions are population-dependent

- The file holds **13** tests. Twelve carry `EditorContext | ProductFilter` only; the render test
  adds `NonNullRHI` (`Tests:2106-2107`).
- Under `-nullrhi` the engine strips `NonNullRHI` from the feature mask
  (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Private\Misc\AutomationTest.cpp:934-945`), so
  the render test is **not listed at all**, not skipped. Empirical: the current 5.9 suite of
  record lists **12** loading tests, all `Success`, and the string
  `RendersWithMeasuredContrast` appears **0 times**
  (`_staging/testrun_w99e1_nullrhi.log.copy`; `Found 270` at `:2850`; exemplars `:6655`,
  `:6664`).
- The render test's own tripwire is honest if it ever does run without a renderer:
  `CanRenderHere()` / `RenderUnavailable()` return an **AddError**, not an info
  (`Tests:362-396`).
- **The RHI population has no current-tree receipt for this screen.** The last RHI run that lists
  the loading tests is `_staging/testrun_w251_rhi_rhi.log`, whose engine is
  **`++UE5+Release-5.8-CL-58902052`** (`:575`) and whose timestamp is 2026-11-14 (`:7007`). It
  predates both 2026-12-06 changes: `ColumnHeight` 210 → 220 (`GNLoadingScreen.cpp:212-251`) and
  the pool alpha 1.0 → 0.045 (`:143-161`). The render assertions are therefore **UNVERIFIED on
  the 5.9 tree and on the current palette** — **G7**.

---

## 4. What the render receipt actually measures — two false greens

From `_staging/testrun_w251_rhi_rhi.log` (the last RHI run, 5.8):

| Line | Measurement |
|---|---|
| `:7011-7014` | text/bar clusters: 5,289 px @ 15.54:1; 1,220 px @ 14.37:1; 496 px @ 11.53:1; 649 px @ 11.28:1 |
| `:7015` | **156,432 px, peak luminance 0.10897, 2.44:1 — the light pool** |
| `:7016` | **157,258 px** in the "rain" band (sRGB 75..140); 90,440 of them in rows 0..396 |
| `:7017` | **1,255 px** in the "pool" band (sRGB 140..199) |

**4.1 The rain assertions count the pool.** 157,258 px in the rain band minus the pool's
156,432 px leaves **at most 826 px** of everything else (rain + text antialias). The assertion is
`RainPixelsAnywhere >= 500` (`Tests:2372-2374, 2410-2415`) — the pool alone supplies 300× the
threshold, so **removing every rain streak would still pass**. The composition half,
`RainPixelsUpper > RainPixelsAnywhere/4` (`:2422-2426`), passes for the same reason: 90,440 is
almost exactly the pool's area above row 396 (pool spans y=130..590 of 720; rows 130..395 ≈
90k px). The comment at `Tests:2350-2359` calls the pool "invisible to the contrast assertions";
true for the contrast cluster verdict, false for these two presence checks.

**4.2 The pool assertion counts text.** The pool band is `C.R > 140 && C.R < 200`
(`Tests:2438`). The pool's own measured peak is relative luminance 0.10897, which is sRGB ≈ 93 —
**below 141**, so no pool pixel can be in that band. The 1,255 px counted are the overline
(authored 0.40 linear ≈ sRGB 170), the divider (0.38 ≈ 166) and antialias. `PoolPixels > 0`
(`:2448-2453`) therefore stays green with the pool deleted. The comment at `:2428-2431` says the
pool centre is "sRGB ~0.56 (~143)" — the same log's cluster peak says ~93; the comment is stale
and is the reason the band is on the wrong side of the pool.

**4.3 A predicted red when the render test next runs (UNVERIFIED).** The 2026-12-06 pool change
made the wash seven real coverage steps (0.045 → 0.276, `cpp:143-161`). The render test allows
**exactly one** sub-floor cluster and requires it to be **≥ 50,000 px** (`Tests:2232-2286`).
Each ring's own annulus is at most ring 0's area minus ring 1's: 340×460 − 296×416 = **33,264 px**
(`cpp:303-306`). If each coverage step lands in its own luminance bucket — the point of the alpha
fix — the pool presents **up to seven sub-floor clusters, none ≥ 50,000 px**, and both conjuncts
of `SubFloorClusters == 1 && SubFloorPixels >= PoolMinimumPixels` fail. This has never been
measured, because the last RHI run is pre-change (G7). If it does fail, the carve-out should be
"every sub-floor cluster lies inside `GNLoadingPoolRect`", not "one big cluster".

Also note the frame currently yields **exactly five** significant clusters, the minimum the test
requires (`Tests:2328-2333`; `:7011-7015`). One element dropping below 461 px reddens the test
for a reason unrelated to design.

---

## 5. Gap list — severity and the check that closes each

| ID | Gap | Severity | Closing check |
|---|---|---|---|
| **G1** | **The screen is never shown.** No C++ caller, no `Content/` asset, no `Config/` key, no GameMode reference; no status row in README/AGENTS and no roadmap item. "Deletable by construction" is true because nothing uses it. | High (product coverage) | Decide explicitly: wire `BeginLoadForArea` + removal into the travel flow, or record the feature as library-only in `docs/ROADMAP.md`/README. Whichever is chosen, assert it: a caller-existence grep test (C++) or a roadmap row with a receipt. |
| **G2** | The documented teardown recipe (`gate on CanDismissNow`) soft-locks any `NoSource` flow; the suite pins the permanent-false behaviour (`Tests:1433`). | High (future wiring; zero user impact today) | Pick a rule and test it: either `CanDismissNow` gains a `NoSource` + minimum-display-time escape, or the header's recipe says a `NoSource` screen is removed by the flow owner without asking. Add the corresponding assertion in `HoldsAtCompletion`. |
| **G3** | `CanDismissNow()` is never asserted **true**; a gate stuck false passes every test. | Medium | In `HoldsAtCompletion` after the resident load reaches Complete: `AdvanceDwell(MinimumDwell - ε)` → false; `AdvanceDwell(ε)` → true. |
| **G4** | The rain-presence and rain-position assertions are satisfied by the pool (157,258 vs 156,432 px measured). | Medium (render-only false green) | Count rain-band pixels **outside** `GNLoadingPoolRect` and require ≥ 500 there; or render motion-on vs reduced and require a positive difference. |
| **G5** | The pool-presence assertion is satisfied by overline/divider pixels (1,255 px in a band the pool cannot reach). | Medium (render-only false green) | Sample the centre of `GNLoadingPoolRect(1280,720)` and assert it is brighter than the modal backdrop; and/or count only inside the pool rect. |
| **G6** | Reduced motion's visible effect is untested: `GetAtmosphereWidgetCount()` counts live pointers, not visibility (`cpp:1919-1952`), and the render gate captures a single state (motion on, phase 2.5, `Tests:2147`). | Medium | Render a second PNG with `SetReducedMotion(true)` and assert the rain-band count outside the pool is ~0 while the pool is still present. |
| **G7** | No current-tree render receipt: last RHI run is UE 5.8.4 (`w251:575`), pre-dating the 5.9 migration, the 220 px lockup and the 0.045 pool alpha; the 5.9 suite of record is `-nullrhi`, which does not list the test. | High (verification state) | Run `_staging\run_suite.ps1` with RHI up on the 5.9 build at HEAD and keep the log as the loading screen's render receipt. |
| **G8** | Predicted red on that run: the seven-step pool vs `SubFloorClusters == 1 && SubFloorPixels >= 50,000`; each annulus ≤ 33,264 px. **UNVERIFIED — needs G7.** | Medium (blocks green) | Covered by G7; if red, re-cut the pool carve-out to "all sub-floor clusters lie inside `GNLoadingPoolRect`". |
| **G9** | The lockup seam checks the published table, not `BuildTree`'s use of it; a hardcoded font size in `BuildTree` would stay green. | Low | Construct the screen; read back the six rows' font sizes / `USizeBox` height overrides / `UVerticalBoxSlot` bottom padding and compare to `GNLoadingLockupRows()`. |
| **G10** | The 4.5:1 text floor is enforced only in aggregate (≥2,000 px across all ≥4.5 clusters) and on the brightest cluster (`Tests:2254-2257, 2315-2319`). A dim text row at 3.1–4.4:1 passes — the exact "legible-looking but failing" class the tick strip was. | Low | For each of the four text rows' rects, compute the peak-luminance contrast inside that rect and assert ≥ 4.5:1 per row. |
| **G11** | Doc/comment rot: stale pointers in `Tests:1476-1477` (`cpp:600-615` → actual `1841-1850`), `:1479-1481` (`:1537-1542` → `1627-1632`), `:1483` (`:1440-1442` → `1530-1532`), `:1619` (`:516-521` → `590-629`), `:1967-1968` (`:1811` → `1978`); `GNLoadingScreen.cpp:80` repeats the retracted tick-label attribution; the lane report's "8 tests" and "English-only" are stale. | Low | Re-point on the next touch of the file; the project's own citation rule requires it. |

**Not gaps, verified:** the `NonNullRHI` guard and the `RenderUnavailable` AddError (the project's
old "SKIPPED + Success" false-green is fixed here, `Tests:367-396`); the no-timer/no-number rules
(R2/R3) are load-bearing against real async loads; the layout arithmetic and its current-tree
receipt are green (`testrun_w99e1_nullrhi.log.copy:6655-6658`).

---

## 6. Receipts used

- `_staging/testrun_w99e1_nullrhi.log.copy` — 5.9, `-nullrhi`, 2026-12-07 06:55. `:2850` Found
  270; 12 `NightWithGrandpa.Loading.*` tests Success (`:6655`, `:6664`, `:6657-6658` =
  220/174/26.4%); `RendersWithMeasuredContrast` **0 hits** (not listed).
- `_staging/testrun_w251_rhi_rhi.log` — UE 5.8.4 (`:575`), 2026-11-14. `:7007` render test
  Success; `:7011-7017` the measured clusters/bands quoted in §4. Pre-12-06 palette and layout.
- `_staging/testrun_w91e_rhi.log:6870-6878` — same numbers as w251; also 5.8-era.
- `_staging/w99_wave5_build3.log:60` — `Result: Succeeded` after `a4edfc3`.
- Engine source: `E:\fortnite\UE_5.9\Engine\Source\Runtime\Core\Private\Misc\AutomationTest.cpp:934-945`
  (`NonNullRHI` stripped when `-nullrhi`).
- Git: `git show a4edfc3 -- …GNLoadingScreen.cpp …GNLoadingScreenTests.cpp`;
  `git log -S "GNLoadingLockupRows"` → only `ce1fa9e`.
