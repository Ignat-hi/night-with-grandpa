# Render-test failure diagnosis — w9 RHI suite, 2026-12-07

Read-only diagnosis lane. No UnrealEditor, UBT, MCP, suite or capture was run. No file was
written except this receipt. Every number below comes from a command run in this session
(log reads, git objects, or a pixel measurement of the PNGs this run wrote).

## 0. The run under diagnosis

- Suite wrapper: `_staging/w9_suite_final_rhi.log` (5,296 B, mtime 2026-12-07 17:15).
  - `:1` `=== suite: rhi  ->  E:\GNight\_staging\testrun_rhi_w9_rhi.log ===`
  - `:37` `file : testrun_rhi_w9_rhi.log.copy`; `:38` `lines : 8661 [2026.12.07-12.14.35:805 .. 2026.12.07-12.15.54:267]`
  - `:43-46` `found : 294` / `verdict : 294 (Success 291 + Fail 3)` / `no verdict : 0` / `MISSING : 0`; `:46` `render : 10`
  - `:59-62` the three failed paths; `:63` `EXITCODE 1`
- Run log: `_staging/testrun_rhi_w9_rhi.log` (1,271,902 B, mtime 17:15; byte-identical size
  to the `.copy` the wrapper counted). `:3769`
  `Found 294 automation tests based on 'GrandpaNight+NightWithGrandpa'`.
- Last green RHI run for comparison: `_staging/testrun_w251_rhi_rhi.log` (1,149,037 B,
  mtime 2026-11-14 15:28), run against commit `d675e87` (2026-11-14 15:38). Both of the
  tests diagnosed here were **Success** there: `:7007` (loading) and `:7235` (menu).

The comparison is apples-to-apples: the working tree modifies the two test files only by
includes needed for 5.9 (`RHITypes.h`, `TextureResource.h`, `UObject/Package.h`) and by
`CompressImageArray` -> `PNGCompressImageArray` (lossless). No assertion text differs, and
the product files are at HEAD `a4edfc3` in the working tree.

---

## 1. NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast

### 1.1 Failure text (verbatim)

`_staging/testrun_rhi_w9_rhi.log:7991` (also `w9_suite_final_rhi.log:61`):

```
[2026.12.07-12.15.51:200][684]LogAutomationController: Error: Test Completed. Result={Fail} Name={RendersWithMeasuredContrast} Path={NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast}
```

The controller logs the failed assertions immediately AFTER that line, inside the event block:

`:8005`
```
[2026.12.07-12.15.51:201][684]LogAutomationController: Error: Expected 'the only significant element below the 3:1 non-text floor is the light pool: 3 sub-floor cluster(s), largest 55068 px (pool floor 50000 px), peak 1.72:1, floor 3.00:1' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNLoadingScreenTests.cpp(2281)]
```

`:8007`
```
[2026.12.07-12.15.51:201][684]LogAutomationController: Error: Expected 'the rain is drawn across the empty upper frame, not only over the lockup (0 px above, 1462 total)' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNLoadingScreenTests.cpp(2422)]
```

### 1.2 The assertions and the comments above them

`Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp:2281-2286`:

```cpp
TestTrue(FString::Printf(
        TEXT("the only significant element below the 3:1 non-text floor is the "
             "light pool: %d sub-floor cluster(s), largest %d px (pool floor "
             "%d px), peak %.2f:1, floor 3.00:1"),
        SubFloorClusters, SubFloorPixels, PoolMinimumPixels, SubFloorPeakContrast),
    SubFloorClusters == 1 && SubFloorPixels >= PoolMinimumPixels);
```
Constants: `PoolMinimumPixels = 50000` (`:2232`); `Buckets = 64` (`:423`);
significance floor `DrawW*DrawH/2000 = 460 px` (`:2240`).

Comment above it (`:2205-2231`), key sentences: the pool "is authored deliberately BELOW the
3:1 non-text floor"; "every significant cluster at or above 3:1 feeds WorstContrast; exactly
ONE significant cluster may sit below the floor, and it must be pool-sized (>= 50,000 px). A
faint rule, divider or icon added tomorrow is a SECOND sub-floor cluster and fails, naming
both counts". The comment is dated "re-cut 2026-12-06 (the band)".

`GNLoadingScreenTests.cpp:2422-2426`:

```cpp
TestTrue(FString::Printf(
        TEXT("the rain is drawn across the empty upper frame, not only over the "
             "lockup (%d px above, %d total)"),
        RainPixelsUpper, RainPixelsAnywhere),
    RainPixelsUpper > RainPixelsAnywhere / 4);
```
Constants: `RainBandLow = 75`, `RainBandHigh = 140`, `MinimumRainPixels = 500`
(`:2372-2374`); `UpperThirdEndRow = DrawH * 55 / 100 = 396` (`:2385`). The preceding
assertion, `RainPixelsAnywhere >= 500` (`:2410-2415`), **passed** with 1,462.

Comment above it (`:2417-2421`): "the streaks near the bottom of their travel legitimately
enter the lockup's rows - so this asserts the field is NOT CONFINED to the type area, which
is the failure (rain only drawn where the type is) rather than the cosmetic one."

The band's justification (`:2367-2371`): "The bands below are the rain's authored
luminances as sRGB 8-bit, computed from the palette: 0.100 -> ~89, 0.150 -> ~109,
0.230 -> ~127."

### 1.3 Product code path

- Pool declaration: `Source/GrandpaNight/GNLoadingScreen.cpp:140-161`, the value at `:161`
  `const FLinearColor Pool(0.0378f, 0.0335f, 0.0287f, 0.045f);`
- Pool construction: `GNLoadingScreen.cpp:918-987` - seven nested `USizeBox`/`UBorder`
  rings, shared colour, "the falloff is ALPHA ACCUMULATION, not a gradient in the brush".
- Pool brightness/visibility: `UGNLoadingScreen::ApplyAtmosphere()`,
  `GNLoadingScreen.cpp:2045-2064`.
- Rain palette: `GNLoadingScreen.cpp:137-139` (`RainFar 0.100/0.115/0.135`,
  `RainMid 0.150/0.170/0.200`, `RainNear 0.230/0.250/0.290`, all alpha 1).
- Rain construction: `GNLoadingScreen.cpp:1017-1097`; positions are written **only** in
  `UGNLoadingScreen::NativeTick`, `GNLoadingScreen.cpp:2161-2164`
  (`RainSlot->SetPosition(FVector2D(Position.X, Travel))`). `AdvanceAtmosphere`
  (`:1954-1968`) is clock-only; `ApplyAtmosphere` owns visibility and colour only (`:1970-2065`).
- Test camera: `GNLoadingScreenTests.cpp:486`
  `FWidgetRenderer Renderer(/*bUseGammaCorrection*/ true, /*bInClearTarget*/ true);`

### 1.4 Measured vs expected, same camera in both runs

| Measurement | w251 (green, 2026-11-14) | now (2026-12-07) |
|---|---|---|
| Test verdict | Success `testrun_w251_rhi_rhi.log:7007` | Fail `testrun_rhi_w9_rhi.log:7991` |
| light px | 10,939 (1.19%) `:7009` | 13,438 (1.46%) `:7993` |
| backdrop luminance | 0.01521 `:7010` | 0.01521 `:7994` |
| pool cluster | **156,432 px @ 2.44:1** `:7015` | no 2.44:1 cluster |
| sub-floor clusters | rule was `>= 1`, peak `< 3.0` | **3**: 28,842 @1.72, 39,560 @1.48, 55,068 @1.23 (`:8002-8004`) |
| rain band 75..140 | 157,258 anywhere, 90,440 "upper" `:7016` | 1,462 anywhere, **0** upper (`:8006`) |
| pool band 140..199 | 1,255 `:7017` | 1,820 `:8008` |

The w251 "rain in the upper frame" is arithmetically the pool: the pool rect is 340x460 at
y = (720-460)/2 = 130..590, and its rows above 396 are 130..395 = 266 rows; 340 x 266 =
**90,440**, exactly the reported upper count. The rain itself contributes ~826 px to that
157,258 (the pool is 156,432).

### 1.5 Independent measurement of this run's PNG

`Saved/shots/gn_loading_screen.png` (34,574 B, mtime 17:15), measured pixel by pixel with
System.Drawing (no engine):

- Band 75..140: 1,462 px, **all in rows >= 397** - e.g. `x=83 y=455 rgb(81,83,86)`,
  `x=86 y=455 rgb(123,126,129)`. These are text antialiasing edges of the lower lockup.
- Rows 0..89, bright classes: `(190,194,200) x259`, `(160,164,170) x250`,
  `(174,179,185) x197` - the three rain depths, drawn **only at the top of the frame**
  (all 15 streaks sit at the BuildTree position because nothing ticks).
- Pool plateaus, left to right into the wash: `(39,37,35)` outer, `(47,45,43)`,
  `(54,52,49)`, `(60,58,54)` centre.

### 1.6 What changed since w251

1. **The pool was rewritten in `ce1fa9e`.** At `d675e87` it was one opaque colour:
   `d675e87:Source/GrandpaNight/GNLoadingScreen.cpp:167`
   `const FLinearColor Pool(0.0104f, 0.0092f, 0.0079f, 1.0f);` - seven opaque nested rings,
   so the whole 340x460 area rendered one flat value (the w251 cluster).
   At HEAD it is `GNLoadingScreen.cpp:161` `Pool(0.0378f, 0.0335f, 0.0287f, 0.045f)` and
   the rings accumulate alpha. The added declaration comment
   (`GNLoadingScreen.cpp:143-160`) says: "THE ALPHA IS THE MECHANISM, AND IT WAS 1.0 UNTIL
   2026-12-06 ... coverage 0.045 -> 0.088 -> ... -> 0.276 by the centre. The RGB is divided
   by that 0.276 centre coverage, so the centre keeps the brightness the 2026-10-01 dim
   approved (0.0104 linear)". The `ce1fa9e` hunk itself adds: "Measured on the shipped
   render: the pool is a 156 432-px cluster at 2.44:1 (testrun_w251_rhi_rhi.log:7015) ...
   Pool's RGB is divided by that 0.276 so the centre keeps the approved peak."
2. **The test rule was tightened after w251.** At `d675e87` the rule was
   `d675e87:Source/GrandpaNight/Tests/GNLoadingScreenTests.cpp:2143`
   `PoolClusters >= 1 && PoolPeakContrast < 3.0f`. At HEAD it is
   `SubFloorClusters == 1 && SubFloorPixels >= 50000` (`:2281-2286`). Both the pool rewrite
   and the tightened rule are dated 2026-12-06 (product comment: "IT WAS 1.0 UNTIL
   2026-12-06"; test comment: "re-cut 2026-12-06 (the band)").
3. **The camera did not change.** `bUseGammaCorrection=true` in both eras
   (`d675e87` test `:405`; HEAD `:486`). The menu test used `false` in both eras
   (`d675e87` `:435`; HEAD `:371`), and the menu's rendered bytes are identical across the
   two runs (14,419 white px; same column runs) - so the 5.8 -> 5.9 migration did not
   change what this instrument sees.

### 1.7 Verdicts

**Assertion `:2281` (`SubFloorClusters == 1 && ... >= 50000`): STALE-TEST against the
product's new design, plus a measured PRODUCT shortfall against the product's own stated
brightness target.**

- Stale rule: the product now renders a seven-step alpha falloff by design ("the falloff is
  ALPHA ACCUMULATION"); the test clusters a frame into 64 luminance buckets
  (`GNLoadingScreenTests.cpp:423`), so a stepped gradient necessarily spans more than one
  bucket. The observed three sub-floor plateaus (1.23/1.48/1.72:1) are exactly the rings'
  plateaus, and the PNG shows them. `SubFloorClusters == 1` is structurally unsatisfiable
  for the current design - the 55,068 px largest cluster is the outer ring and passes the
  size half.
- Product shortfall: the pool comment claims the centre "keeps the brightness the
  2026-10-01 dim approved (0.0104 linear)" and cites the 2.44:1 measurement. Measured now
  through the **same** camera: no cluster at 2.44, brightest sub-floor plateau 1.72:1.
  The centre did not keep the approved brightness; the claim is refuted by the measurement
  that motivated it.

**Assertion `:2422` (`RainPixelsUpper > RainPixelsAnywhere/4`): INSTRUMENT. It has never
measured rain.**

- The band 75..140 is calibrated for a single sRGB encode (comment `:2367-2371`). The
  loading test's camera applies a gamma-0.5 lift **on top of** the sRGB encode - a defect
  the menu test file documents and fixed on itself:
  `GNMenuWidgetRenderTests.cpp:355` "the pre-fix tinted slab 0.1000 linear -> PNG byte 161
  (0xA1)", `:357-361` "sRGB_encode(pow(x, 0.5)) does, for all three ... the offscreen
  target applied a gamma 0.5 lift on top of the sRGB encode", and the fix at `:371`
  (`bUseGammaCorrection=false`). The loading test still uses `true`.
- Under that camera the rain renders at the top rows as `(160,164,170)`, `(174,179,185)`,
  `(190,194,200)` (PNG), i.e. ~160/174/190 bytes - the same classes the menu file measured
  for 0.1/0.15/0.23 linear. None is inside 75..140.
- Positions are written only in `NativeTick` (`GNLoadingScreen.cpp:2161-2164`); the
  `FWidgetRenderer` path never ticks, so all 15 streaks remain at the BuildTree position
  (top, y=0). The upper/lower split is meaningless in this harness.
- In w251 the assertion passed because the opaque pool supplied the band pixels and
  supplied exactly 90,440 "upper" pixels (340 x 266). It was a false green then; it is a
  truthful failure now only about the instrument, not about the rain.

### 1.8 Minimal fix plan (no code written)

Decision first: which pool look is approved.

- **If the approved look is the 2026-10-01 flat dim:** `GNLoadingScreen.cpp:161` ->
  `const FLinearColor Pool(0.0104f, 0.0092f, 0.0079f, 1.0f);` and restore the declaration's
  measurement paragraph to the flat-pool truth. This restores 2.44:1 and a single cluster;
  assertion `:2281` passes unchanged. It also puts the pool back inside 75..140, so `:2422`
  must be fixed in the same change or it returns to a false green.
- **If the stepped falloff is kept:** re-derive the ring RGB against the real transfer (the
  camera blends in byte space; dividing the linear colour by 0.276 does not preserve the
  centre) so the centre lands at the approved contrast; and change `:2281-2286` to census
  sub-floor elements **outside** the pool rect. `GNLoadingPoolRect(ViewportWidth,
  ViewportHeight)` is already published (`GNLoadingScreen.cpp:688-697`) and is the product's
  own owner of that rectangle; the rule can assert (a) the pool's peak < 3:1, (b) the pool
  drawn and pool-sized, (c) no significant sub-floor cluster outside the pool rect. That
  preserves the "a faint rule added tomorrow fails" intent without forbidding the designed
  falloff. `SubFloorPeakContrast` is already measured and printed; assert it.
- **The rain block (`:2350-2453`):** switch the loading camera to
  `FWidgetRenderer Renderer(/*bUseGammaCorrection*/ false, true)` as the menu did
  (`GNMenuWidgetRenderTests.cpp:371`) and re-derive every threshold in this test from the
  linear capture (rain becomes ~26/38/59 bytes; the 140..199 "pool band" becomes
  meaningless), **or** keep the camera and correct the band to the measured classes
  (~160/174/190) with a per-depth presence check. Then make positions measurable: expose
  the NativeTick position application as a seam the test can call (the only writer today is
  `GNLoadingScreen.cpp:2161-2164`), or drive a ticked window. Add a negative control so the
  pool can never satisfy the rain assertion again - today's failure is exactly the moment
  the proxy broke.

---

## 2. NightWithGrandpa.Menu.Widget.RendersPixels

### 2.1 Failure text (verbatim)

`_staging/testrun_rhi_w9_rhi.log:8237` (also `w9_suite_final_rhi.log:62`):

```
[2026.12.07-12.15.51:892][726]LogAutomationController: Error: Test Completed. Result={Fail} Name={RendersPixels} Path={NightWithGrandpa.Menu.Widget.RendersPixels}
```

`:8253`
```
[2026.12.07-12.15.51:892][726]LogAutomationController: Error: Expected 'the accent bar has real geometry (0.0,0.0 0.0x0.0), one Spacing().AccentWidth = 3 px wide' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetRenderTests.cpp(727)]
```

`:8254`
```
[2026.12.07-12.15.51:892][726]LogAutomationController: accent bar from its own geometry: x 0, y 0 (0.0x0.0). Bar #040407, R-B = -3; slab at x=4 #040407, R-B = -3
```

`:8255`
```
[2026.12.07-12.15.51:892][726]LogAutomationController: Error: Expected 'the accent bar's own pixel is redder than the slab beside it (bar R-B -3 at x=0 vs slab R-B -3 at x=4)' to be true. [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetRenderTests.cpp(750)]
```

### 2.2 The assertions and the comment above them

`GNMenuWidgetRenderTests.cpp:719-732`:

```cpp
if (!TestNotNull(TEXT("row 0 built the GNMenuRowAccent border - the bar itself, not its "
                       "antialiasing"), AccentWidget))
{
    return false;
}
const FGeometry AccentGeometry = AccentWidget->GetCachedGeometry();
const FVector2D AccentPos = AccentGeometry.GetAbsolutePosition();
const FVector2D AccentSize = AccentGeometry.GetAbsoluteSize();
TestTrue(FString::Printf(
        TEXT("the accent bar has real geometry (%.1f,%.1f %.1fx%.1f), one "
             "Spacing().AccentWidth = %.0f px wide"),
        AccentPos.X, AccentPos.Y, AccentSize.X, AccentSize.Y, ProbeSpace.AccentWidth),
    AccentSize.X >= 1.0f && AccentSize.X <= ProbeSpace.AccentWidth + 1.0f
        && AccentSize.Y >= 10.0f && AccentPos.X >= 0.0f && AccentPos.Y >= 0.0f);
```

`:750-754`:

```cpp
TestTrue(FString::Printf(
        TEXT("the accent bar's own pixel is redder than the slab beside it "
             "(bar R-B %d at x=%d vs slab R-B %d at x=%d)"),
        BarDelta, BarX, SlabDelta, SlabX),
    BarDelta > SlabDelta && BarDelta > 0);
```

Comment above the block (`:692-714`), key sentence: "So the bar is located the only way a
pixel test can locate it without hardcoding a coordinate: through the BORDER'S OWN cached
geometry, read after the draw that produced this framebuffer." The same comment records why
the previous approaches failed: `constexpr int32 AccentX = 58` measured one black pixel at
y=0, and the scan that replaced it was re-run by RV25 "and its winner was x=67,
y=164..172, #0A0200, R-B=10 - which is 60 px ABOVE the first row, a red subpixel fringe of
the subtitle."

### 2.3 Product code path

- Row tree: `Source/GrandpaNight/GNMenuWidget.cpp:1690-1788`. The accent is
  `GNMenuRowAccentBox` (`USizeBox`, width override at `:1758`
  `GNMenuLayout::Spacing().AccentWidth`) wrapping `GNMenuRowAccent` (`UBorder`, `:1732-1749`).
- Layout constants: `GNMenuWidget.h:241` `float BackdropX = 72.0f;`, `:286`
  `float AccentWidth = 3.0f;`.
- No product change since w251 touches the row/accent path: the menu render is byte-for-byte
  the same as the last green run (14,419 white px and the same column runs at
  `testrun_w251_rhi_rhi.log:7238`/`:7240-7248` and
  `testrun_rhi_w9_rhi.log:8241`/`:8242-8252`).

### 2.4 Measured vs expected

- What the test read: `AccentGeometry = (0.0,0.0 0.0x0.0)` (`:8254`), so both assertions
  fail before any real pixel is sampled.
- What the framebuffer actually contains (`Saved/shots/gn_menu_main.png`, 40,600 B,
  mtime 17:15; measured with System.Drawing):
  - The accent bar **is drawn**, at **x = 72..74** - exactly
    `[BackdropX, BackdropX + AccentWidth)` - colour `(31,17,18)`, **R-B = +13**, at every
    sampled row: `y=250`, `y=260` (row 1), `y=308` (row 2), `y=370` (row 3).
  - The slab immediately to its right, `x=75..80`, is `(12,13,16)`, **R-B = -4**.
  - The relational assertion at `:750` would therefore pass at the true geometry: bar
    R-B +13 at x=73 vs slab R-B -4 at x = 72+3+4 = 79.
  - (The other strongly red element in the frame is the rule under the title:
    `y=207`, `x=742..784`, `(90,22,19)`, R-B 71.)
- The previous green was a different assertion. In w251 the accent was located by the
  column scan, `testrun_w251_rhi_rhi.log:7250`: "accent bar located at x=77 (the old
  hardcoded column was 58): reddest run y 52..63, #5A1613, R-B = 71". y 52..63 is 170+ px
  **above** the first row (rows begin at y=232 in the same log, `:7244-7248`), i.e. the text
  fringe the RV25 note describes. The geometry-based check is new since w251: there is no
  "accent bar from its own geometry" or "has real geometry" line anywhere in the w251 log
  (grep returned none).

### 2.5 Why the geometry reads zero

Engine facts (UE 5.9 source on disk, `E:\fortnite\UE_5.9\Engine\Source\Runtime`):

- `UWidget::GetCachedGeometry()` returns `GetTickSpaceGeometry()`
  (`UMG/Private/Components/Widget.cpp:924-927`).
- `SWidget::GetTickSpaceGeometry()` returns `PersistentState.DesktopGeometry`
  (`SlateCore/Private/Widgets/SWidget.cpp:1170-1173`).
- `PersistentState.DesktopGeometry` is written **only** in `SWidget::Paint`
  (`SWidget.cpp:1548-1549`, beside `AllottedGeometry`).

Therefore a `(0,0 0x0)` result means: the particular `UWidget` the test resolved has a
cached `SWidget` that never painted in this process. It is not a statement about the bar in
the framebuffer. `UWidgetTree::FindWidget(Name)` walks the current tree
(`UMG/Private/WidgetTree.cpp:40-54`), so the resolved border **is** in the row's tree; the
mismatch is between that UWidget's `GetCachedWidget()` and the SWidget the renderer painted.

UNVERIFIED: the exact rebuild/alias that leaves the resolved border's cached SWidget on an
unpainted instance. The experiment that would settle it: log the SWidget pointer from
`AccentWidget->GetCachedWidget()` before and after `RenderWidgetToPng`, and compare it with
the SWidget found in the painted row's Slate hierarchy. This lane did not run the engine.

### 2.6 Verdict

**INSTRUMENT (test-side). The product is correct.** The bar is on screen at the exact
product-defined rectangle (x 72..74, 3 px), is redder than the slab beside it, and the menu
render is byte-identical to the last green run. The new geometry probe reads an unpainted
widget instance and the failure message then reports "the accent bar has no geometry",
sending the reader after a product defect the framebuffer disproves.

### 2.7 Minimal fix plan (no code written)

File: `Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp`, the accent block `:685-754`.

- Option A (keeps the "own geometry" principle): resolve the **painted** instance. Walk the
  Slate hierarchy rooted at `Widget->GetCachedWidget()` and map the live SWidget back to its
  UWidget with `UWidgetTree::FindWidget(TSharedRef<SWidget>)`
  (`UMG/Private/WidgetTree.cpp:56-70`, matches on `GetCachedWrappedWidget()`); assert on
  that widget's geometry. Add a guard: if `AccentWidget->GetCachedWidget()` is invalid or is
  not the SWidget present in the painted tree, fail with "the probe did not resolve the
  painted widget" rather than treating 0x0 as product geometry.
- Option B (simplest; uses the same product numbers the test already trusts at
  `:570-578`): locate the bar from `GNMenuLayout::Spacing()` -
  `BarX = RoundToInt(BackdropX + AccentWidth*0.5) = 73`,
  `SlabX = BarX + AccentWidth + 4 = 80` - and keep the relational check. This run's
  framebuffer passes it (bar `(31,17,18)` R-B +13 vs slab `(12,13,16)` R-B -4). Keep the
  geometry assertion only as a diagnostic, with a message that names the instrument.
- Do **not** change the product for this failure; nothing in it is wrong.

---

## 3. Cross-cutting finding: the loading test's camera is the menu test's old bug

`GNMenuWidgetRenderTests.cpp:351-375` documents the offscreen target applying "a gamma 0.5
lift on top of the sRGB encode" and measured it: "authored backdrop composite 0.0176 linear
-> PNG byte 103 (0x67); authored row slab 0.0480 linear -> PNG byte 135 (0x87); the pre-fix
tinted slab 0.1000 linear -> PNG byte 161 (0xA1) ... sRGB_encode(pow(x, 0.5)) does, for all
three: 0.401, 0.508, 0.600 against measured 0.404, 0.529, 0.631." The menu fixed itself by
switching to `bUseGammaCorrection=false` (`:371`). The loading test still uses `true`
(`GNLoadingScreenTests.cpp:486`), so every "authored sRGB byte" threshold in it - the rain
band 75..140, the pool band 140..199, the `Light > 90` diagnostic - is calibrated against a
transfer the camera does not apply. The rain's measured classes (160/174/190) match the
menu's measured 0.1 -> 161 anchor, not the 89/109/127 the loading test predicts.

This does not invalidate the w251-vs-now pool comparison (same camera both times), but it
does mean the loading test's band-based assertions are measuring the camera wherever they
happen to pass.

---

## 4. Evidence on disk (mtimes)

- `Saved/shots/`, all written by this run at **2026-12-07 17:15**: `gn_loading_screen.png`
  (34,574 B), `gn_menu_main.png` (40,600 B), `gn_menu_main_rest.png` (40,600 B),
  `gn_menu_main_hover.png` (40,611 B), `gn_menu_pause.png` (53,525 B),
  `gn_menu_result_caught.png` (35,358 B), `gn_menu_result_survived.png` (37,604 B).
- `Research/evidence/gn_menu_main.png`: **2026-09-30 00:24**, 27,976 B (commit `36f8a76`,
  "Wave 29b: the two PNGs") - pre-AAA, not a current capture. There is **no** loading-screen
  capture under `Research/evidence/`.
- Prior receipts used for comparison: `_staging/testrun_w251_rhi_rhi.log` (1,149,037 B,
  2026-11-14 15:28), `_staging/testrun_w91e_rhi.log` (1,130,468 B, 2026-11-05 16:04).

---

## 5. UNVERIFIED register

- The exact instance mismatch behind the zero `GetCachedGeometry()` (see 2.5). The required
  experiment is named but was not run (read-only lane, no engine).
- Whether the pool's current 1.72:1 maximum is acceptable art. That is a design decision;
  this receipt only establishes that the product comment's own target (2.44:1) is not met.
- Whether the rain distributes correctly in the real game. `NativeTick`
  (`GNLoadingScreen.cpp:2161-2164`) is not exercised by the render harness; a PIE capture
  is needed.
- The exact engine implementation of the gamma-0.5 lift. This receipt relies on the menu
  test's measured table, not on engine source.
- The behaviour of the loading screen outside these two captures (other viewports, other
  phases).

## 6. What this lane did not do

No UnrealEditor, UBT, MCP, automation suite, or capture was run; the build/packaging slot
belongs to another lane. No `Source/`, `Config/` or `Content/` file was modified. The only
file written is this receipt.
