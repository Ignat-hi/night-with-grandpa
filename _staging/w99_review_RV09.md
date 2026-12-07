# w99 review — RV09 — `GNLoadingScreen.cpp` / `GNLoadingScreen.h`

Read-only review. No source file was modified. Reviewed at HEAD `fabf85f`; both lane files are
clean in git (`git status --porcelain` empty for them) and unchanged since `b57cef6`
(2026-10-01).

**Files read completely:** `Source/GrandpaNight/GNLoadingScreen.cpp` (2074 lines),
`Source/GrandpaNight/GNLoadingScreen.h` (875 lines). Key regions re-read this session; engine
sources and evidence re-opened this session.

**Evidence instruments used**

| Instrument | What it establishes |
|---|---|
| `E:/fortnite/UE_5.9/Engine/Source/Runtime/Slate/Private/Widgets/Layout/SConstraintCanvas.cpp:260-281` | The exact non-stretch arrange formula: `LocalPosition.Y = AnchorPixels.Top + Offset.Top - AlignmentOffset.Y`. |
| `E:/fortnite/UE_5.9/Engine/Source/Runtime/UMG/Private/Components/CanvasPanelSlot.cpp:159-169` | `SetPosition` writes `Offsets.Left/.Top`; `SetSize` writes `Offsets.Right/.Bottom`. |
| `Saved/shots/gn_loading_screen.png` (1280×720, mtime 2026-11-14 15:28:19) | Pixel ground truth rendered from the shipped widget by `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast`. Measured this session with PIL. |
| `_staging/testrun_w251_rhi_rhi.log:7009-7017` | The render test's own measurements for that PNG (100.0 % opaque, 10 939 light px, pool cluster 156 432 px at 2.44:1). |
| `Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp` (context only, not the lane) | What the suite does and does not assert. |

**PNG measurements taken this session** (exact commands' results):

- Lockup ink bands in the left column: `(561..576)` overline, `(598..645)` hero, `(669..688)`
  status, `(717..717)` divider. Rows 718–719 contain **zero** non-black pixels. The bar (3 px)
  and the percentage row (30 px) are **not in the image**.
- Rain: non-black rows in columns 0..5 = `[73, 68, 0, 0, 0, 0]`. The whole 15-streak field
  is inside x = 0..1.
- Pool region (x 940..1279, y 130..589): exactly **one** distinct RGB value, `(90, 86, 83)`,
  on both a horizontal and a vertical scan.
- Rendered text widths: hero `Black Pond` 303 px, status 341 px, divider exactly 460 px.

---

## Findings

### 1. HIGH — the lockup is pushed 48 px DOWN, not up; the bar and the percentage row are always off-screen

**Location (re-read this session):** `GNLoadingScreen.cpp:1103-1106` (the slot),
`GNLoadingScreen.cpp:1082-1083` (the comment it contradicts), `GNLoadingScreen.cpp:646-655`
(`GNLoadingLockupRect`), `GNLoadingScreen.cpp:264-265` (constants).

The slot anchors at the viewport bottom-left point `(0,1)` with alignment `(0,1)` and calls

```cpp
ContainerSlot->SetPosition(FVector2D(LockupInsetLeft, LockupInsetBottom)); // +48
```

With a point anchor and non-stretched vertical anchors, `SConstraintCanvas.cpp:277-281`
computes `LocalPosition.Y = AnchorPixels.Top + Offset.Top - AlignmentOffset.Y`, i.e.
`H + 48 - 210 = H - 162`. `GNLoadingLockupRect` (`:650-651`) declares the block at
`Y = H - 48 - 210 = H - 258`. The render is therefore **96 px lower than the rect the
disjointness proof uses**, and the bottom 48 px of the 210 px box are below the viewport edge.
The comment ten lines above says the box is "LockupInsetBottom pixels above it" — the intended
value is `-LockupInsetBottom`.

**Concrete failure scenario:** at every viewport size H, the percentage row's top is at
`H + 18` and the bar's top at `H + 5` under the declared arithmetic (and lower still because
the line boxes overrun — see finding 7). Both are entirely below the frame. The player sees
the overline, area, status and divider, and **never sees the bar or the number**. This is the
lane's "percentage row clipping" item and it is unconditional, not edge-case.

**Evidence:** the committed PNG's last ink band is the divider at y=717; rows 718–719 are
empty (`Saved/shots/gn_loading_screen.png`, measured this session). The render test reports
100 % opaque and 10 939 light pixels, with no bar/percent cluster
(`_staging/testrun_w251_rhi_rhi.log:7009-7015`). The suite cannot see it: the layout test
only calls `GNLoadingLockupRect` (`GNLoadingScreenTests.cpp:1563, 1646, 1658, 1712`), never
the built canvas slot.

**Fix direction:** `SetPosition(FVector2D(LockupInsetLeft, -LockupInsetBottom))`, then
re-render and re-measure the PNG.

**Confidence:** certain (code + engine formula + rendered pixels agree).

---

### 2. HIGH — rain X is a 0..1 fraction stored as an absolute pixel; the whole field collapses into a 1-px column

**Location:** `GNLoadingScreen.cpp:949` (`XJitter = Deterministic01(...)`),
`GNLoadingScreen.cpp:480-489` (`Deterministic01` returns `[0,1]`),
`GNLoadingScreen.cpp:1009-1013` (point anchor `(0,0,0,0)`, `SetPosition(XJitter, 0.0f)`),
`GNLoadingScreen.cpp:999-1001` (comment: "Position is the streak's x/y in absolute pixels"),
`GNLoadingScreen.cpp:928` (comment: streaks "spread across the upper 100% of the frame").
The tick computes `ViewportWidth` at `:2034` and never reads it — that unused local is the
missing scale.

**Concrete failure scenario:** all fifteen streaks are placed at x = 0.00..0.99 px at every
resolution, so the rain is a single bright column at the left edge instead of a field. The x
is deliberately never rewritten (`:1999-2001`), so this is permanent, not a first-frame state.

**Evidence:** PNG columns 0 and 1 contain 73 and 68 non-black rows; columns 2–5 contain zero.
The render test's "rain" band count of 157 258 px (`testrun_w251_rhi_rhi.log:7016`) is
**the pool** (pool pixels are sRGB 90, inside the test's 75..140 rain band), not the rain —
the instrument cannot see the difference.

**Fix direction:** either scale x by the viewport width in `NativeTick` (using the existing
`ViewportWidth`), or use a normalized anchor for x.

**Confidence:** certain.

---

### 3. HIGH — rain travel is missing the `* Span` on the speed term; rain never enters the frame during a real load

**Location:** `GNLoadingScreen.cpp:2060-2062`:

```cpp
const float Travel = FMath::Fmod(
    AtmospherePhase * RainSpeeds[Streak] + GNLoadingPrivate::RainTop * Span,
    Span);
```

against `GNLoadingScreen.cpp:286-293` ("RainSpeeds are viewport fractions"), the speed range
`:300-302, 968-969` (`[0.341, 0.837]`), and `RainTop = -0.15` (`:285`).

**Concrete failure scenario:** at 720p the effective speed is 0.34–0.84 **px/s** instead of
0.34–0.84 × 720 ≈ 245–603 px/s. Every streak starts at y = −108 px and needs
`108 / speed` = **129–317 s** to become visible; if the screen stayed up that long, the
streaks would then crawl across at under 1 px/s. Any loading screen measured in seconds
shows no rain at all.

**Evidence:** the render test never ticks the widget — it calls `AdvanceAtmosphere(2.5f)`
directly (`GNLoadingScreenTests.cpp:1998`) and renders. The PNG's rain sits at y = 0..73,
which is the **BuildTree** position (`GNLoadingScreen.cpp:1012`), proving the tick path that
would set `Travel = -107` never ran in the capture. So no test and no committed image
exercises this formula.

**Fix direction:** `AtmospherePhase * RainSpeeds[Streak] * Span + RainTop * Span`.

**Confidence:** high (formula vs its own comment; the only unticked alternative reading is
that the speeds are px/s, which the comments and `RainSpeedScale` deny).

---

### 4. HIGH — the dwell clock measures from the START OF THE LOAD, not from completion; the advertised hold is a no-op for every load longer than 0.75 s

**Location:** `GNLoadingScreen.cpp:1748-1758` passes `SecondsInState` as the
`SecondsInComplete` argument of `GNLoadingDwellRemaining` (`:600-618`, parameter name
`SecondsInComplete`). `SecondsInState` is reset only at `BeginLoadForArea`
(`:1399`) and `AdvancePhase` (`:1501`) — **never on entering Complete**: `SetProgressState`
(`:1558-1584`) resets only `bDwellRunning` when *leaving* Complete. `CanDismissNow` is
`:1778-1779`.

**Concrete failure scenario:** a level load takes 2.3 s. On the frame `HasLoadCompleted()` is
true (`:1530-1534`), `SecondsInState ≈ 2.3`, so `GetCompletionDwellRemaining()` returns
`max(0, 0.75 − 2.3) = 0`, and `CanDismissNow()` is true on the **completion frame**. The
screen is torn down the same frame the bar reaches 100 %, which `:1769-1771` calls the exact
AAA defect the dwell exists to prevent. The hold only ever runs for loads that complete
within 0.75 s of `BeginLoadForArea` — i.e. the one case that does not need it.

**Contradiction inside the file:** `:1574-1576` defends not resetting ("measured from when
the SCREEN started showing"), while `:1729-1734` states the opposite intent ("a dwell
measured from 'when we started being Complete' … is what makes it a hold on the COMPLETION").
The header (`GNLoadingScreen.h:774-776`) says "Seconds since the current state was entered.
The dwell is measured from THIS … which is why leaving Complete resets it" — false twice:
the clock is not per-state, and leaving Complete resets `bDwellRunning`, not the clock.

**Test gap:** `FGNLoadingHoldsAtCompletion` explicitly refuses to drive Complete
(`GNLoadingScreenTests.cpp:1245-1252`) and asserts only the pure function and the NoSource
widget path (`:1259-1379`). The one path where the caller's clock contract can be wrong is the
path with no test.

**Fix direction:** reset `SecondsInState = 0` when `SetProgressState` enters Complete (then
the header comment becomes true and `bDwellRunning` becomes unnecessary), or add an explicit
completion-timestamp seam and assert it. Reconcile the two comments.

**Confidence:** high on the behaviour; medium on intent only because `:1574-1576` argues for
the current behaviour — but that argument contradicts `CanDismissNow`'s own stated purpose
and the function's parameter contract.

---

### 5. MEDIUM — the pool renders as one flat opaque slab, not the documented seven-step alpha-accumulation falloff

**Location:** `GNLoadingScreen.cpp:167` — `Pool(0.0104f, 0.0092f, 0.0079f, 1.0f)`; alpha is
**1.0**. The build comment at `:849-853` says "7 layers of 0.045 linear is 0.045 → 0.088 → …
→ 0.267", and `:892-895` says "the falloff comes from alpha ACCUMULATION as the rings nest".
With alpha 1.0 every ring is opaque, and all seven rings use the same colour (`:896`), so the
innermost ring covers every other one and the visible result is a uniform rectangle.

**Concrete failure scenario:** the intended stepped radial light is a flat slab. The
"graduated wash" the design describes does not exist in the render.

**Evidence:** the committed PNG's pool region has exactly **one** distinct RGB value,
`(90, 86, 83)`, on both axes — no steps at all. The render test measures it as a
**156 432-px** cluster at **2.44:1** (`testrun_w251_rhi_rhi.log:7015`). That also refutes the
source comments at `:352-353` ("All of it is FPool below the render test's significance
threshold, so the wash does not register as an element") and `:336-350` (the 1.90:1 claim):
the pool is the largest significant cluster in the frame.

**Fix direction:** either set the ring alpha to ~0.045 (and a near-white base colour) to get
the documented accumulation, or delete the accumulation claim and the seven-ring loop if a
flat slab is the intended look. Do not leave the code and the comment disagreeing.

**Confidence:** certain on the flat render; the alpha=1.0 mechanism is in the code.

---

### 6. MEDIUM — the English Factory hero (~580 px) overflows the 460 px column and breaks the "pool can never sit on the type" proof at the declared minimum width

**Location:** `GNLoadingScreen.h:375` (`Factory UMETA(DisplayName = "Leather Factory No. 4")`),
`GNLoadingScreen.cpp:185` (`AreaSize = 46`), `:1128` (`SetFontSize`), `:1131`
(`SetAutoWrapText(false)`), `:1056` (`SetWidthOverride(ColumnWidth)` = 460), `:638-643`
(`GNLoadingMinimumViewportWidth = 56 + 460 + 340 = 856`), `:650-653` (the lockup rect used by
the overlap proof is only 460 wide).

**Measurement:** PIL with the engine's `Roboto-Bold.ttf` gives 444 px advance at 46 px;
Slate font sizes are points, so at 96 DPI that is 444 × 4/3 = **592 px**. The conversion is
calibrated against the render itself: `Black Pond` predicted 310.7 px, rendered 303 px;
status predicted 344 px, rendered 341 px (0.975–0.99). Scaled that way the Factory label is
**~577–592 px**, i.e. the lockup's real right edge is x ≈ 633–648 instead of 516.

**Concrete failure scenario:** in English, on the Factory phase, the hero runs ~120–130 px
past its own rule and bar. At the declared minimum viewport width of 856 px the pool's left
edge is 516 (`:662`), so the label runs ~120 px **under the light pool** — the one overlap
`GNLoadingLockupRect`/`GNLoadingMinimumViewportWidth` claims is impossible ("provably cannot
overlap", `GNLoadingScreen.h:873-875`; `GNLoadingScreen.cpp:625-636`). Any width below ~988 px
(56 + 592 + 340) is in overlap. The Russian `КОЖЗАВОД №4` measures 457 px — just inside 460,
with 3 px to spare.

**Evidence:** the committed PNG renders only the Park phase (`Black Pond`, 303 px), so the
overflow has never been seen; the test pins the Factory *string* (`GNLoadingScreenTests.cpp:874`)
but no width. `GNLoadingScreenTests.cpp:1563-1728` walks viewports using the 460 px rect, so
it passes.

**Fix direction:** either reduce `AreaSize` for the longest label, enable wrapping for the
hero, or widen `ColumnWidth` and `GNLoadingMinimumViewportWidth` to at least
`56 + 592 + 340 = 988` (then re-render the Factory phase).

**Confidence:** medium-high (width is calibrated and the mechanism is certain; no Factory
render exists to confirm the final pixel edge).

---

### 7. MEDIUM — the declared `ColumnHeight` (210) is ~7 px shorter than the rendered content (~217); fixing finding 1 alone would clip the percentage row

**Location:** `GNLoadingScreen.cpp:210-247` — the hand-sum is 174, the slack is 36, the
declared height is 210. The comment itself (`:227-232`) records that the font line boxes add
~43 px over the 174 arithmetic, leaving 7 px of real growth uncovered. The percentage row is
30 px (`:193`), and its absence is the exact failure the comment warns about (`:234-237`).

**Measurement:** under the current +48 bug the box top is at 720 − 162 = 558. The PNG's last
ink row (the divider) is at y = 717, i.e. **159 px** from the box top. The constants below the
divider are 14 (gap) + 1 (rule) + 3 (bar) + 10 (gap) + 30 (percent) = 58 → content height
**≈ 217 px** against the declared 210.

**Concrete failure scenario:** today the shortfall is masked because finding 1 pushes the
bottom off-screen anyway. The moment the offset is corrected, the last 7 px of the percentage
row are past the slot's declared height (and, with any clipping ancestor, cut). The comment's
own "over-estimate is only safe as a CLIP SIZE if something is added to it" is the lesson
applied with 7 px too little.

**Log/PNG caveat:** this is a rendered-line-box measurement, so it is font/DPI-dependent;
the PNG is the only direct evidence and it is from this exact build.

**Fix direction:** raise `ColumnHeight` to the measured content height (≥ 217 at this font),
or compute the percent row's position independently of the declared slack.

**Confidence:** medium-high (PNG arithmetic is direct; the exact value depends on the font).

---

### 8. LOW — the pool "sway" never animates: `ApplyAtmosphere` is never called from the tick

**Location:** `GNLoadingScreen.cpp:1878-1883` ("Called from BuildTree and from
SetReducedMotion — never from the tick"), call sites at `:1350` and `:1792`; the sway itself
is computed and written at `:1947-1971` (`ComputePoolSway`, `RingBorder->SetBrushColor`).
`NativeTick` (`:1984-2074`) calls `AdvanceDwell`, `AdvanceAtmosphere`, moves the rain, and
calls `PollProgress` — no `ApplyAtmosphere`.

**Concrete failure scenario:** the "slow, sub-pixel sway … on a 30-second cycle" described at
`:1947-1951` never happens. At BuildTree the phase is 0, so `ComputePoolSway(0) = 0`
(asserted at `GNLoadingScreenTests.cpp:1313`) and the brightness multiplier is exactly 1. The
only later application is a reduced-motion toggle, which applies one static sample. A player
watching the screen sees a frozen slab.

Also, the comment at `:1949-1951` says "the ring slots are moved by that much", but the code
changes the **brush colour** (`:1967-1968`) — the description and the mechanism disagree.

**Fix direction:** call `ApplyAtmosphere` from the tick's animated branch (or move the sway
write into `NativeTick`), or delete the sway and its comments.

**Confidence:** high.

---

### 9. LOW — `bDwellRunning` is dead state: four writes, zero reads

**Location:** writes at `GNLoadingScreen.cpp:1400`, `:1502`, `:1580`, `:1744`; declaration at
`GNLoadingScreen.h:791-795`; `GetCompletionDwellRemaining` deliberately reads
`ProgressState` instead (`:1750-1757`). A repo-wide grep for `bDwellRunning` finds only those
writes plus comments.

**Concrete failure scenario:** none at runtime, but the header describes it as live state
("True while the engine has reported completion and the dwell is running. Distinct from
`ProgressState == Complete`, which stays true after the dwell expires"). No code can observe
the distinction. It is dead code under the project's own "no dead code" rule
(`AGENTS.md` §2.6), and its claimed job ("the reset on leaving Complete", `:1750-1755`) is
actually performed by the `if` at `:1577-1581`, not by the flag.

**Fix direction:** delete the field and the comments, or make `GetCompletionDwellRemaining`
read it (which would then change the dismissal semantics — decide deliberately).

**Confidence:** certain.

---

### 10. LOW — comments in the two lane files name symbols that do not exist and state measurements the render contradicts

**Locations (all re-read this session):**

| Claim | Line | Ground truth |
|---|---|---|
| "Seconds since the current state was entered … leaving Complete resets it" | `GNLoadingScreen.h:774-776` | `SecondsInState` is reset by `BeginLoadForArea` and `AdvancePhase`, not on state entry; leaving Complete resets `bDwellRunning`. See finding 4. |
| `GNLoadingRectsOverlap()` and `NightWithGrandpa.Loading.Widget.TextNeverSitsOnTheLight` | `GNLoadingScreen.h:150-151`; `GNLoadingScreen.cpp:847` | Neither symbol exists anywhere in `Source/`. The real tests are `FGNLoadingLayoutSurvivesEveryViewport` (`Tests/GNLoadingScreenTests.cpp:1538`) and `FGNLoadingScreenRendersWithMeasuredContrast` (`:1949`); the overlap arithmetic is inline. |
| "Three parallel arrays" | `GNLoadingScreen.h:725` | Five arrays are appended together (`GNLoadingScreen.cpp:934-941`). |
| "Private and not a UFUNCTION" | `GNLoadingScreen.h:665-669` | `ApplyAtmosphere` is declared at `:670`, inside the `public:` section that starts at `:422` (`protected:` starts at `:694`). It is also said to be "called from three places (BuildTree, SetReducedMotion, and itself)" — there are two call sites (`:1350`, `:1792`), and "itself" is not one. |
| "All of it is FPool below the render test's significance threshold" | `GNLoadingScreen.cpp:352-353` | The test logs the pool as a **156 432-px** significant cluster at 2.44:1 (`testrun_w251_rhi_rhi.log:7015`). |
| "the ring slots are moved by that much" | `GNLoadingScreen.cpp:1949-1951` | The code changes the brush colour (`:1967-1968`); no slot is moved. |
| "it is 174 rather than the old fixed 200" | `GNLoadingScreen.cpp:1095` | The constant is 210 (`:247`); 174 is the row sum. The sentence reads as if `ColumnHeight` were 174. |

**Concrete failure scenario:** this project's own rule is that a claim not backed by a file,
a command or a log is `UNVERIFIED`, and these comments are the form in which future work
inherits false premises — the exact "a wrong pointer is worse than a wrong number" failure
`AGENTS.md`'s truth passes describe. The two non-existent test names are the sharpest: a
future reader will search for a passing assertion that never ran.

**Fix direction:** correct or delete each comment; do not add a second copy of the layout
arithmetic.

**Confidence:** certain (each claim checked against the file, the repo grep, or the log).

---

### 11. LOW — the Russian overline ignores the game-title argument

**Location:** `GNLoadingScreen.cpp:545-557`. `FText::Format` is called with the English
format `"{0} · 1979"` and the Russian literal `"Ночь с Дедом · 1979"`, which contains no
`{0}`. In Russian the `GNMenuTextForGameTitle(Language)` argument is silently unused, which
contradicts the function's stated purpose ("The name is the MENU'S string, not this file's",
`:547-549`).

**Concrete failure scenario:** today both titles are "Ночь с Дедом", so the output is correct
by coincidence. A future rename of the game title updates English only; Russian keeps the old
name baked into this file. Severity is low because no visible defect exists today.

**Fix direction:** give the Russian format string a `{0}` placeholder, or translate the title
and concatenate the invariant year.

**Confidence:** certain.

---

## Focus-item coverage

- **Lockup/row layout math:** findings 1, 6, 7.
- **Percentage row clipping:** finding 1 (unconditional, measured), with finding 7 as the
  follow-on once the offset is fixed.
- **Contrast/pool rendering:** findings 5, 8, and the false pool claims in 10.
- **Tick strip labels:** **no tick strip exists in either lane file.** A grep for
  `TickStrip|tick strip|StepLabel|PercentTick` returns no code; the only `0%`/`100%` strings
  are comments about the percentage readout's width (`GNLoadingScreen.cpp:189, 1270, 1325,
  1348`). The `AGENTS.md` §4.1 retraction attributing a light-grey `0% 20% … 100%` strip to
  the loading screen has no subject in the current implementation; that item is not
  actionable against these files.
- **Viewport-size assumptions:** findings 2 and 3 (rain), finding 6 (minimum-width proof);
  the lockup's fixed inset/width is otherwise correct.
- **Division/rounding producing a wrong declared height:** finding 7.
- **Not flagged as defects, after checking:** the async-loading API usage
  (`HasLoadCompleted` before `GetProgress`, monotonic clamp at `:1543-1555`), the
  `SetProgressState` refusal of `Complete` without a handle (`:1565-1568`), the visibility
  split between `RainWidgets` and `RainSlots` (`:1903-1941`), the reduced-motion OR with the
  cvar (`:1795-1814`), and the bilingual/translated string routing (`:369-373`, `:496-557`,
  `:559-598`). The percentage text itself is `FText::AsPercent` over the clamped value and is
  not a second source of truth.

**Not exercised by the render test (instrument note, test file not in lane):**
`GNLoadingScreenTests.cpp:1998-2002` advances the atmosphere clock but never ticks the
widget, so the PNG shows the BuildTree rain position (y=0) and the rain-band assertion is
satisfied by the pool (157 258 px, log `:7016`). The animated path — findings 2, 3 and 8 —
has no rendered evidence by construction.
