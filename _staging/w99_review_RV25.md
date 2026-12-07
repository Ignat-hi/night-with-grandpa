# w99 / RV25 - fresh-eyes review: GNMenuButtonAnimTests.cpp + GNMenuWidgetRenderTests.cpp

Date: 2026-12-06
Lane: RV25 (read-only)
Contract: no source edits, no build, no editor, no commit. One report file (this one).

## Scope and method

Read in full this session:

- `Source/GrandpaNight/Tests/GNMenuButtonAnimTests.cpp` (1585 lines)
- `Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp` (1546 lines)

Supporting code read for every claim:

- `GNMenuButtonAnim.h` / `.cpp` (palette, Evaluate, ShimmerValue, ContrastRatio, ComposeOver)
- `GNMenuWidget.h` / `.cpp` (layout policy, row tree, ApplyAppearance, RebuildRows)
- `GNMenuStyle.h` / `.cpp` (Backdrop, Rule, RuleThickness)
- `GNMenuSystem.cpp` (the settings row lists)
- cross-lane `GNMenuWidgetTests.cpp` (the cited contrast and wash assertions)
- engine headers: `Engine/Source/Runtime/UMG/Public/Slate/WidgetRenderer.h`, `Engine/Source/Runtime/SlateCore/Public/Brushes/SlateColorBrush.h`

Measurements:

- Re-implemented `MeasureRuns`, `ReddestDelta` and `LocateAccentBar` exactly (same tolerance, same
  ascending scan, same `>` tie rule) and ran them over the committed capture
  `Saved/shots/gn_menu_main.png` (mtime 2026-11-14 15:28:19). The menu sources are unmodified since
  their last commits (render tests 2026-10-31, anim tests 2026-10-01, widget/style 2026-11-05) and
  `git status --porcelain` on every menu file is empty, so the PNG is a faithful capture of the code
  reviewed here.
- Contrast arithmetic from the project's own constants and from `ContrastRatio`'s formula
  (`GNMenuButtonAnim.cpp:460-471`, Rec.709 weights on linear values).

Not run: UBT, the editor, the automation suite. No source file was edited.

## Findings

### 1. HIGH - the accent-bar assertion passes on subtitle antialiasing, not on the bar; it cannot detect a missing bar

Where: `Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp:272-288` (the claim), `:297-313`
(`LocateAccentBar`), `:728-738` (the assertion). Capture written at `:571`.

What: replicating the scan exactly over the committed `gn_menu_main.png` gives:

| what | where | colour | R-B |
|---|---|---|---|
| `LocateAccentBar` winner | x=67, y=164..172 | #0A0200 | 10 |
| real bar, left column | x=72, y=241..287 | #1C121A | 2 |
| real bar, middle | x=73, y=241..287 | #1B1119 | 2 |
| real bar, right column | x=74, y=241..287 | #171017 | 0 |

The winner is 60+ px above the first row (rows begin at y=232; the subtitle band is y=148..186) and
is a red subpixel-antialiasing fringe of the subtitle "Ночь с Дедом" - the same fringe is visible at
x=99 and x=151 with the same delta, and the ascending scan keeps x=67 because it only replaces on a
strict `>`. The actual bar columns never reach the test's own `> 8` threshold.

Failure scenario: stop painting the accent - remove the `NewAccent` child from the row overlay, or
delete the `Accent->SetBrushColor(Look.Accent)` call at `GNMenuWidget.cpp:1951-1954`. The scan still
finds the subtitle fringe at x=67 with delta 10, so `Accent.X != INDEX_NONE && Accent.Delta > 8`
(`:734-738`) still passes. The only rest-frame render check that the bar exists stays green with no
bar. In the other direction, any text or antialiasing change that lowers the maximum to 8 fails the
test with the bar intact, and the failure message would name x=67 rather than a defect.

Spec evidence: the comment at `:286-288` claims the scan "cannot be satisfied by a page that lost the
bar"; the measurement refutes it. This is the same species the file itself records at `:274-280` and
`:723-727` (the old hardcoded `AccentX = 58` "named a column, not a defect"), and the project's render
gate rule: a passing assertion is a claim about a field; a render is the only claim about the screen
(`AGENTS.md` section 4.1).

Confidence: CERTAIN (pixel values are in the committed PNG; the logical consequence is direct).

### 2. MEDIUM - the hover render test does not compare anything; `White > 0` is satisfied by the header text

Where: `GNMenuWidgetRenderTests.cpp:851-853` (the claim), `:854` (rest appearance read, not rendered),
`:878` (one capture, hovered only), `:888` (the only pixel assertion).

What: the comment says the render is "a third, independent witness: it is the only one that says the
difference reached the screen". The test renders one frame (hovered), never captures the rest state
for comparison, and asserts only `White > 0`. `White` is `OutTextPixels`, which counts any pixel with
R, G and B all above 96 (`:477`); the title and eyebrow alone guarantee that on both the rest and the
hover frame. The rest frame measures > 0 light pixels in `RendersPixels` at `:589`.

Failure scenario: make `UGNMenuRowWidget::ApplyAppearance` (`GNMenuWidget.cpp:1948-1967`) skip the
`HoverWash->SetBrushColor(Look.Wash)` and `Accent->SetBrushColor(Look.Accent)` calls. The row's own
`Hovered.Wash.A - Rest.Wash.A > 0.15` assertion (`:872-873`) still passes because it reads the anim
struct, and `White > 0` still passes because the header text is still drawn - yet the hover no
longer reaches the screen at all. This is the exact regression the test says it exists to catch.

Spec evidence: same render-gate rule; the test's own comment at `:851-853`. The committed pair
`gn_menu_main.png` / `gn_menu_main_hover.png` proves the product currently does reach the screen
(1763 pixels differ, max delta 160 at (73,238)), so this is a test hole, not a current product
defect.

Confidence: CERTAIN (code path); the measured frame difference confirms the product is fine today.

### 3. MEDIUM - the WCAAG test types its own backdrop while claiming it reads the page's

Where: `GNMenuButtonAnimTests.cpp:500-509`.

What: `const FLinearColor Backdrop(0.02f, 0.02f, 0.03f, 0.88f);` is a literal, immediately under a
comment that says it is "Taken from the measured backdrop (UGNMenuWidget::BackdropColor,
GNMenuWidget.h:716) rather than from a constant typed here". Both halves of that sentence are wrong:
the value is a constant typed there, and `GNMenuWidget.h:716` is `GetObjectiveLineCount()`; the live
`BackdropColor` is at `GNMenuWidget.h:860`, restated by `FGNMenuStyle::Backdrop()`
(`GNMenuStyle.cpp:21-33`). Today all three agree, so the test passes honestly for now.

Failure scenario: change `UGNMenuWidget::BackdropColor` (for example to 0.06/0.06/0.08 at 0.88, a
plausible art change). The page is repainted from the new value, but the title assertion at `:507-509`
keeps measuring the old one. For small changes the AAA floor still passes and the test now certifies
a contrast the shipped page does not have; for a large change it fails while pointing at a backdrop
no code draws. This is exactly the "second palette" the file's sibling test
(`MenuStyleIsADerivationNotASecondPalette`, `:1546+`) exists to forbid.

Spec evidence: `GNMenuStyle.h:147-153` - "THE LIVE COPY IS `UGNMenuWidget::BackdropColor` ... believe
the page"; the test's own comment.

Confidence: CERTAIN.

### 4. LOW - the row probe column is still hardcoded at x=300, and `MeasureRuns` has no width parameter

Where: `GNMenuWidgetRenderTests.cpp:617-624` (`ProbeX = 300`), `:195-203` (`MeasureRuns`), `:375-380`
(`RenderWidgetToPng` accepts `Width`).

What: the file removed the hardcoded accent column and then kept a hardcoded row-probe column. At
today's 72 px backdrop inset, x=300 is inside the rows (the slab spans roughly x=72..1208), so every
row assertion at `:681-714` depends on that undocumented layout assumption. If `Spacing().BackdropX`
is ever increased past 300 (it has moved before: 56 to 72), the entire column becomes backdrop:
`Longest` is the backdrop run, `Brightest` is the same backdrop, and `:711-714` fails with "the slab
carries text brighter than itself (slab 5, brightest run 5)" - a red line that names a slab rather
than the probe, and the row checks no longer measure a row.

Separately, `MeasureRuns` computes its stride from the global `DrawW` and takes no `Width` argument,
although `RenderWidgetToPng` supports a custom canvas and the settings test uses a taller one
(`:1161+`). No current call walks a non-1280 capture, so this is latent, but the function cannot
measure one correctly.

Spec evidence: the file's own post-mortem of `AccentX = 58` at `:274-288`; `GNMenuWidget.h:306-310`
(RowHeight) shows the layout is expected to move.

Confidence: CERTAIN (logic); the trigger value is arithmetic.

### 5. LOW - the fixture leaks its GameInstance on the Create-failure path

Where: `GNMenuWidgetRenderTests.cpp:325-341` (`FStandaloneFixture::Create`), `:984-988` (the caller).

What: `Create` calls `GameInstance->InitializeStandalone(...)` (`:338`), then returns
`Test.TestNotNull("InitializeStandalone produced a world", World)` (`:340`). If a GameInstance is
created but `GetWorld()` is null, `Create` returns false and the caller returns false immediately
(`:985-988`) without `Fixture.Destroy()`. Every other failure path in the test calls `Destroy()`
(`:1016`, `:1067`, `:1074`, `:1124`, `:1177`, `:1188`), and the success path does too (`:1268`).

Failure scenario: a run where `InitializeStandalone` yields no World leaves an initialized
`UGameInstance` alive for the rest of the automation process. The fixture's own comment (`:318-319`)
says the teardown is not optional because the menu subsystem arms a pause-retry ticker on every
screen change; a leaked instance keeps that subsystem and its ticker alive and can perturb later
tests in the same run.

Confidence: CERTAIN.

### 6. LOW - the settings test's comments still describe an 18-row, 1120 px page; it is 24 rows

Where: `GNMenuWidgetRenderTests.cpp:1026`, `:1051-1058`, `:1135`, `:1144`.

What: the page's row count is derived correctly by the assertion at `:1063-1065` as
`2 + discrete + scalar`, and the model is 17 discrete (`GNMenuSystem.cpp:1717-1740`) + 5 scalar
(`:1748-1755`) + NitsCalibration + Back = 24 rows. The comments still say:

- `:1026` "18 rows at 55px is 1120px of content" - the page is 24 rows, and even at 18 rows
  18 x 55 = 990, not 1120 (the correct "plus the title" is present only in the later comment at
  `:1223-1224`).
- `:1057` "18 -> 19 here" - the model growth is not 18 to 19 and has not been for some time; the
  page carries 17 + 5 = 22 setting rows, not 17.
- `:1135` "18 rows and no value strings..." - hypothetical, but written against a page that no
  longer exists.
- `:1144` "~1200 px of content" - the legend section alone adds ~288 px (`GNMenuWidget.h:317-342`);
  the test's own AddInfo at `:1239-1244` prints the live figure.

Failure scenario: no behaviour change; a reader trusting `:1026` believes the page is 18 rows and
that the overflow arithmetic was 1120 px, while the test in the same function builds 24 rows and
prints a different height. This file's own header says a test whose comment and assertion say
different things "actively misinforms the next reader" (`:1043-1047`).

Confidence: CERTAIN.

### 7. NIT - "the row slab is dark" is asserted against the backdrop run

Where: `GNMenuWidgetRenderTests.cpp:640-643`, `:681-682`, `:688-702`.

What: `Longest` is the longest flat run at x=300, which the code's own comment at `:640-643`
identifies as "the one that runs from the last row to the bottom of the frame". Measured: y=412..719,
#05060A - the backdrop below the three rows, not a row slab. The assertion message at `:681` says
"the row slab is dark, not the engine's light grey", but the actual shipped-grey check is the
separate loop at `:688-702`, which is the one that can catch #A1A1AB. The `Longest` assertion cannot
fail for the row slab; it only re-checks that the backdrop is dark.

Failure scenario: none today (the real check exists); a future reader debugging a light row slab is
sent to the wrong assertion.

Confidence: CERTAIN (measured run).

### 8. LOW - the rule's "retraction" numbers are wrong, and one of them is impossible

Where: `GNMenuButtonAnimTests.cpp:1558-1570`; the same figures appear in `GNMenuStyle.h:162-173`.

What: the comment retracts the header's old "4.76:1" and replaces it with 1.73:1 (old opaque
#242830) and 12.18:1 (live composited backdrop). Recomputing with the project's own functions:

- `FGNMenuStyle::Rule()` = `FromSRGBColor(#8A93A0)` = (0.2542, 0.2918, 0.3515) linear, luminance
  0.2881 (`GNMenuStyle.cpp:35-42`).
- Live backdrop composited over black = (0.0176, 0.0176, 0.0264), luminance 0.0182: **4.96:1**, which
  is what the test's own AddInfo line prints.
- Old opaque #242830 decoded = (0.0176, 0.0212, 0.0296), luminance 0.0211: **4.76:1** - the exact
  number the comment declares "not reproducible against any backdrop".
- 12.18:1 is impossible for this colour against any backdrop: the maximum is against pure black,
  (0.2881 + 0.05) / 0.05 = **6.76:1**. 12.18 would require a backdrop luminance of -0.022.
- 1.73:1 would require a backdrop luminance of 0.1454; no colour in this palette has it. (The closest
  figure in the project is 1.77:1, which is the accent at rest over the slab - a different pair.)

So the retraction retracts a correct number and replaces it with a misattributed one and an
impossible one. The assertion below it (`:1571-1572`, `>= 3.0`) is sound and passes at 4.96, and the
design conclusion (the rule carries the boundary) survives.

Failure scenario: a future darkening of the rule to a live contrast of 3.1:1 still passes the floor
while the comment claims "12.18:1, four times the 3:1" headroom, so the change ships with the file
asserting headroom it does not have. A wrong pointer is worse than a wrong number; a wrong
"measured" number that has replaced a right one is worse still.

Confidence: CERTAIN (arithmetic is reproducible from the constants and the code's own formula).

### 9. LOW - six classes of stale cross-file pointers in the anim test file

Where: `GNMenuButtonAnimTests.cpp:25`, `:38`, `:501-502`, `:525`, `:527`, `:530`, `:697`, `:1377`;
also `GNMenuButtonAnim.h:194` and `:594`.

What (every target re-read this session):

| cited | actually contains | the real location |
|---|---|---|
| GNMenuWidgetTests.cpp:1102-1103 | moved | :1197-1198 (`ContrastRatio(Look.Label, Look.Slab)`) |
| GNMenuWidgetTests.cpp:1177 | moved | :1272 (`Hovered.Wash.A > 0.2f`) |
| GNMenuWidget.h:716 | `GetObjectiveLineCount()` | :860 (`BackdropColor`) |
| GNMenuWidget.cpp:1069-1088 | `GNMenuOptionEnglishLabel` | :1948-1967 (`ApplyAppearance`) |
| GNMenuWidget.cpp:172-189, :894 | `WindowModeText`, a `ReturnToMenu` case | the button style builder |
| GNMenuWidget.cpp:906-910 | `GNMenuTextForSetting` | :1740-1745 (wash added first) |

Failure scenario: a reader following `:501` to `GNMenuWidget.h:716` finds `GetObjectiveLineCount()`
and must guess whether the backdrop moved or was deleted; a reader following `:525` reads
`WindowModeText` and not `ApplyAppearance`. No runtime effect, but it breaks the project's citation
rule (`AGENTS.md` section 2.4: "a citation is full-filename:LINE plus the exact text, and BOTH halves
must come from a command you ran in the current session") and it is the same failure mode the
project has already paid for once.

Confidence: CERTAIN.

### 10. LOW - the "all three partials" breath assertions do not test the product's partials

Where: `GNMenuButtonAnimTests.cpp:1168-1193` (`MovingPartials`), `:1195-1209` (composite swing).

What: the test's comment says the three partials must each be present and that the composite must
swing further than one partial could. Neither block establishes that:

- The `MovingPartials` loop never calls `GNMenuButtonAnim::ShimmerValue`. It synthesises its own
  `0.5 + 0.5*sin(2*pi*t/period)` at the three periods and counts swings above 0.5. Over 30 s with
  periods 3.6 / 5.83 / 9.42 s every sine swings ~1.0, so the count is 3 for any plausible
  `BreathPeriod` - it checks the period is not absurd, not that the product uses three partials.
- The composite assertion is `(CompositeHigh - CompositeLow) > 0.5`. A single sine swings 1.0 and
  passes, so it does not show "the other two are genuinely present" as the message claims.
- The repeat check at `:1136-1149` does catch a return to one sine (a single sine repeats exactly at
  `BreathPeriod`).

Concrete regression: zero the weight of the third partial in `ShimmerValue`. The remaining two are
incommensurate, so `:1148` still passes; the composite still swings above 0.5; `MovingPartials` is
still 3 because it never looked at the product. The test stays green with one partial gone.

Confidence: CERTAIN for the logic; the "zero the third weight stays green" follows from the formulas.

### 11. NIT - dead helper

Where: `GNMenuWidgetRenderTests.cpp:226-246` (`FindRunNearLuminance`).

What: defined and never called anywhere in the file (the only occurrence is the definition). The run
report at `:628-638` does the same job inline. Dead code in a test file is still dead code.

Confidence: CERTAIN.

### 12. NIT - two assertions that cannot fail as intended

Where: `GNMenuButtonAnimTests.cpp:161`, `:198`, `:200-202`; and `:1347` with
`GNMenuButtonAnim.h:181` and `:229`.

What:

- `Compared` is incremented once inside a fixed `{ 1, 2, 8, 30, 240 }` loop, so
  `TestTrue(Compared >= 5)` and `TestEqual(Compared, 5)` are tautologies. The real subdivision
  assertions (`:183-197`) are fine; the counter assertions are noise.
- The ramp assertion `Late.Accent.A > Early.Accent.A + 0.2f` has a margin of 0.008 at the authored
  values: `0.32 - 0.32*0.35 = 0.208`. Retuning `EntranceFloor` to 0.40 (still a legal floor) gives
  0.192 and fails the test, while the property its name states - text is never hidden - still holds
  (the label/value loop at `:1323-1334` is the real check and would still pass).

Failure scenario: none for the product; a future tuning change fails a green-by-design test and the
red line is about an accent-alpha delta, not about text.

Confidence: CERTAIN.

## Checked and cleared (not findings)

- `FWidgetRenderer Renderer(false, true)`, `DrawWidget(TakeWidget(), FVector2D(Width, Height))` and
  `FSlateColorBrush(FLinearColor)` all match the engine headers
  (`WidgetRenderer.h:31,51`; `SlateColorBrush.h`). Passing `bUseGammaCorrection = false` is correct
  for a faithful capture and is the documented fix at `:412-435`.
- The `White > 0` checks in `RendersPixels` (`:589`) and `NightResultPageRenders` (`:1535`) are real
  content checks: `White` is the text population (R, G, B > 96), and a blank panel would read 0.
- `TestEqual(Row->GetRenderOpacity(), 1.0f)` after the converge loop (`:1358-1359`): the loop's last
  `AdvanceReveal` clamps `Reveal` to exactly 1.0 before the break condition is seen, so the strict
  equality holds; `:1365-1367` correctly keeps a tolerance for the per-row residue.
- `TheEntranceNeverHidesText`'s label/value opacity loop (`:1323-1334`) is the correct form of the
  named property and does gate both text channels.
- The calibration patch band (`:947-951`): expected 13.7 percent, measured 13.74 percent on the
  committed PNG; the 0.6x..1.4x window separates the failure modes named in its comment (0, a
  column, a doubled patch).
- `SettingsRenders`' row identity (`:1063-1065`) is derived from the model, not hardcoded, and
  matches the 24 rows that exist today.
- The language pin uses `ON_SCOPE_EXIT` in `SettingsRenders` (`:1009-1010`). `NightResultPageRenders`
  clears its override only at the end (`:1476`, `:1542`); it has no early return today, so this is
  latent only and is not counted.

## Summary

12 findings: 1 HIGH, 2 MEDIUM, 6 LOW, 3 NIT.

The single finding worth acting on before anything else is #1: the only rest-frame render assertion
that the accent bar exists is currently satisfied by a text antialiasing fringe, so the bar could
disappear and the suite would stay green.

Found 12 issue(s). Report: `E:\GNight\_staging\w99_review_RV25.md`
