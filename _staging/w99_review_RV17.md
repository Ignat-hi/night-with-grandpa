# w99 / RV17 — fresh-eyes review of `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp`

Read-only lane. No source file was edited, no build or editor was run, nothing was committed.
The whole file (4652 lines) was read; every finding below was re-read at the cited lines this
session and cross-checked against the product source and the UE 5.9 engine source where a
contract was involved.

Lens: tests that assert the opposite of their own stated design; assertions that cannot fail;
destination-vs-non-destination checks; hardcoded layout constants derived from padding;
duplicated height formulas; missing language coverage. This project has shipped four tests of
this shape before (AGENTS.md §3 trap 8), so each finding names the product bug that would
still pass.

Verdict: **Found 21 issue(s).** 6 High, 6 Medium, 9 Low.

---

## HIGH

### H1 — The contrast test measures a field the row never paints, and omits the hover wash
- **Where:** `E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp:1197-1198` (re-read).
  `ContrastRatio(Look.Label, Look.Slab)` / `ContrastRatio(Look.Value, Look.Slab)`.
- **What it claims:** lines 1151-1157 — "this measures the EVALUATED appearance of a real built
  row ... the hover WASH sits between the slab and the text, so the real number is lower. A
  contrast test that reads the constants it is meant to be checking is a comment with a green
  line."
- **What it does:** it never composites the wash. Worse, `Look.Slab` is not the painted slab at
  all: `GNMenuButtonAnim.cpp:344-352` documents it as "REFERENCE ONLY. The slab is painted from
  a static FButtonStyle ... `UGNMenuRowWidget::ApplyAppearance` never reads this field. It is
  kept because it is the compositing base every contrast number in this file is measured
  against, and because removing it would break NightWithGrandpa.Menu.Widget.RowPaletteMeetsWCAAG."
  The real numbers exist as `LabelContrastOnScreen` / `ValueContrastOnScreen`
  (`GNMenuButtonAnim.cpp:515-531`), which compose `PaintedSlab` (hover uses
  `Palette.SlabHovered`, `:505-511`) with `Look.Wash` via `ComposeOver`.
- **Failure scenario:** change `WashBase` alpha or hue so that a hovered row's text composites
  below 4.5:1 — `RowPaletteMeetsWCAAG` stays green because its ratio is computed against an
  animated reference field with no wash in it. The test would also pass if the painted slab and
  the evaluated slab diverged, which they already do by construction.
- **Spec evidence:** `GNMenuButtonAnim.h:582-598` — "ALPHA IS IGNORED ... A hovered row's real
  background is its Slate slab COMPOSITED WITH the wash, and a caller that measures the wash and
  the slab separately will report a ratio the screen never shows - which is exactly what the
  existing cross-lane contrast test does at GNMenuWidgetTests.cpp:1102-1103". (That pointer is
  itself stale; the live lines are 1197-1198. Also
  `GNMenuButtonAnim.h:607-620`, `GNMenuButtonAnim.cpp:344-352`, `:515-531`.)
  AGENTS.md §3 trap 8 and §4.1: a render-invisible field assertion certifying the screen.
- **Confidence:** High. This is the test the API's own documentation names as the defect.

### H2 — "Distinguishable" is asserted backwards; identical colours pass
- **Where:** `GNMenuWidgetTests.cpp:1233-1234` (re-read).
  `TestTrue("the value colour is distinguishable from the label colour",
  ContrastRatio(Palette.Value, Palette.Label) < 4.0f);`
- **What it claims:** 1229-1232 — "a palette whose two text colours are indistinguishable is
  legible and useless. The value column is a cooler hue than the label on purpose."
- **What it does:** asserts the two text colours are NOT strongly contrasting. `ContrastRatio`
  returns **1.0 for identical colours** (`GNMenuButtonAnim.h:586`), so
  `Palette.Value = Palette.Label` satisfies `< 4.0f` and passes. A genuinely distinct,
  high-contrast pair is what would fail.
- **Failure scenario:** set `Palette.Value` equal to `Palette.Label` (the exact defect the
  comment names) and every assertion in this test stays green. Contrast ratio is also the wrong
  metric for "different role": two hues can be distinguishable at a ratio near 1.
- **Spec evidence:** `GNMenuButtonAnim.h:582-598` (ratio definition and the identical-colour
  rule); the test's own comment at 1229-1232; AGENTS.md §3 trap 8 (an assertion whose comment
  states the opposite).
- **Confidence:** High.

### H3 — The Russian scalar census covers 3 of 5 members
- **Where:** `GNMenuWidgetTests.cpp:2944-2951` (re-read): the loop walks only
  `HDRPaperWhiteNits`, `HDRPeakNits`, `HDRUILevel`.
- **What it claims:** the section is the per-family "every member" Russian census; the file's
  own blocker comment right below (2952-2958) records the cost of exactly this shape: "a census
  that skips the gap certifies the gap."
- **What it does:** `EGNScalarKind::MusicVolume` and `MasterVolume`
  (`GNMenuSystem.h:329`, `:335`) are never compared to English and never asserted non-empty.
  Their Russian arms exist at `GNMenuWidget.cpp:994-995`, but deleting either one leaves every
  test green. `SettingsPageEnumeratesEveryRow` cannot see it: it compares the rendered label to
  `GNMenuTextForScalar(Kind, PageLanguage)` (`:967`, `:1085-1093`) — the same function, so a
  missing arm degrades to English on both sides and the comparison passes. The English census is
  reflective and covers all five (`:2638-2642`); the Russian one is the hand list and covers
  three.
- **Failure scenario:** delete the `MasterVolume` Russian case at `GNMenuWidget.cpp:995`;
  a Russian player reads "Master Volume (dB)" and the suite is green.
- **Spec evidence:** `GNMenuSystem.h:313-336` (five members, two appended at ordinals 3-4);
  `GNMenuWidget.cpp:982-998`; the file's own blocker precedent at 2952-2958.
- **Confidence:** High.

### H4 — The "seven" census counts a local array, not the product
- **Where:** `GNMenuWidgetTests.cpp:3429-3430` and `:3698-3699` (both re-read).
  `TestEqual(..., UE_ARRAY_COUNT(EnumRows), 7)`.
- **What it claims:** 3426-3428 — "Seven, named explicitly, so that adding an eighth
  enum-backed row without extending this list is a red test rather than a row that quietly
  escapes coverage."
- **What it does:** `UE_ARRAY_COUNT(EnumRows)` is the length of a local literal. The assertion
  is a tautology about the test's own source; it cannot observe `EGNSettingKind`. Adding
  `EGNSettingKind::MotionBlur` + `EGN_MotionBlur`, wiring `OptionEnumFor`, and adding the row
  leaves both `== 7` assertions green, and the new enum's values are never walked in either
  language by `OptionColumnNamesEveryEnumRow` — which its own header calls "the only test that
  walks every member of every option enum rather than the values somebody remembered"
  (file header :67-72), while its table at :3408-3424 is exactly a hand-kept list.
- **Failure scenario:** a new enum-backed setting row ships with English-only option values in
  a Russian menu; both censuses pass, and the "seven" comment actively tells the next reader the
  case is covered.
- **Spec evidence:** the reflective settings census at `:2837-2875` shows the correct pattern in
  the same file (walk `StaticEnum<EGNSettingKind>()`, compare against the hand list, assert the
  counts agree). `GNMenuSystem.h` reflects every member. AGENTS.md §3 trap 8 / the project's
  repeated "hand-kept census" drift (the settings list at `:2803` carries its own admission of
  having gone stale twice).
- **Confidence:** High.

### H5 — The main page's eyebrow assertion never reads the main page
- **Where:** `GNMenuWidgetTests.cpp:1581-1583` (re-read).
  `TestNotEqual("and the main page's eyebrow does not say paused",
  GNMenuTextForPaused(English), "1979");`
- **What it claims:** 1576-1578 — "The pause page says 'paused' and the main page does not. A
  title screen that says 'paused' above Play / Settings / Quit is a lie."
- **What it does:** compares two copy constants. Nothing is built, shown, or read; the widget
  is not consulted. The surrounding loop asserts the eyebrow is merely non-empty for both pages
  (`:1493`, `:1540-1542`). The product's main-menu eyebrow is `FText::AsCultureInvariant("1979")`
  at `GNMenuWidget.cpp:3184`, and a repo-wide grep finds no other test asserting that rendered
  value (only this line mentions "1979" in the file).
- **Failure scenario:** `EyebrowTextForPage(MainMenu)` returns "Paused" (or "No", or any other
  non-empty wrong string): the loop passes (non-empty), this assertion passes (constants), and
  no other test reads the main menu's eyebrow.
- **Spec evidence:** `GNMenuWidget.cpp:3153-3185` (`EyebrowTextForPage`; Settings and
  NightResult empty, PauseMenu paused, MainMenu "1979"). AGENTS.md §4.1: the screen is the
  claim; the constants are not.
- **Confidence:** High.

### H6 — The scalar click-routing half has no test, and its comment points at tests that do not exist
- **Where:** `GNMenuWidgetTests.cpp:680-684` (re-read): "The label assertion is the cheap half;
  the routing half is in SettingsBackRowNavigatesInsteadOfCycling's siblings."
- **What it does:** there are no siblings. `HandleClickedForAutomation` has exactly one call
  site in the entire test tree — `:874`, the Back row. `ActivateSelectionForAutomation` has one
  call site, `:2371`, on a widget with no page shown. So no test ever clicks a scalar row, and
  the exact shipped defect recorded in the product — "a click on 'HDR Paper White (nits)'
  changed the display mode" (`GNMenuWidget.cpp:2197-2201`) — has no regression test at the row
  level. `SettingsPageEnumeratesEveryRow` asserts labels and model values, not dispatch.
- **Failure scenario:** reorder `UGNMenuRowWidget::HandleClicked` so the discrete branch
  (`GNMenuWidget.cpp:2202-2217`) runs before the `bIsScalarRow` gate; every scalar row again
  writes `DisplayMode` on click. All tests stay green: the Back test covers the action branch
  (which runs first, before either setting branch), and no test clicks a scalar row.
- **Spec evidence:** `GNMenuWidget.cpp:2194-2230` (the dispatch order and the recorded defect);
  `GNMenuWidget.h:481`, `:676` (the automation seams exist and are unused for this path).
- **Confidence:** High.

---

## MEDIUM

### M1 — A null row is silently skipped, and the sentinel makes the backstop invisible
- **Where:** `GNMenuWidgetTests.cpp:1011-1014` (re-read) — `if (Row == nullptr) { continue; }`
  in `SettingsPageEnumeratesEveryRow`.
- **Failure scenario:** a settings row fails to construct and is added to `Rows` as null. The
  counters (`SettingRows`, `WithValue`, `WithRenderedValue`) all exclude it, so
  `WithRenderedValue == SettingRows` still passes. The distinctness loop at `:1059-1065` calls
  `RenderedLabel(nullptr)`, which returns the non-empty sentinel `"<no tree>"`
  (`:209-218`) — so its `TestFalse(Label.IsEmpty())` does NOT fire either, and `Labels.Num() ==
  GetRows().Num()` can still pass. The page renders one fewer row and the test is green.
- **Spec evidence:** the file's own rule at :86-93 and the loud pattern in
  `MainAndPausePagesHaveTheirRows` (`:419-430`, which fails on a null row). This is the same
  "a guard that skips its own subject" shape the file's header forbids.
- **Confidence:** High on the code path; Medium on reachability (needs a product-side
  construction failure — which is what the test exists to catch).

### M2 — The action census omits `ReturnToMenu`, while claiming every member
- **Where:** `GNMenuWidgetTests.cpp:2787-2790` (re-read): `None, Play, OpenSettings, Quit,
  Resume, AbandonNight, Back, NitsCalibration` — 8 of 9.
- **What it claims:** 2782-2786 — "EVERY member is checked, including None and NitsCalibration
  which the main and pause pages never show and which are therefore exactly the two a reader
  would forget."
- **Failure scenario:** `EGNMenuAction` has nine members; `ReturnToMenu` (`GNMenuSystem.h:185`)
  is absent from the hand list. Its Russian happens to be pinned elsewhere
  (`:2131-2138`), so today there is no coverage hole — but a tenth action added to the enum
  escapes both this loop and, because there is no reflection over `EGNMenuAction` here, every
  other check. The English side is reflective and complete (`:2628-2632`), which makes the
  asymmetry worse: the Russian census is the hand-kept one.
- **Spec evidence:** `GNMenuSystem.h:164-186`; reflective pattern at `:2628-2632` and
  `:2837-2875`.
- **Confidence:** High.

### M3 — The label/value band arithmetic omits the value slot's right inset; the "disjoint" claim is false by 20 px
- **Where:** `GNMenuWidgetTests.cpp:3861-3871` (re-read). `LabelBand = RowContent -
  Space.RowLabelInsetX - Cap`, printed as label `[19 .. 488]`, value `[488 .. 1136]` at 1280.
  The only assertion is `LabelBand > 0.0f`.
- **What it claims:** 3851-3852 — "the label's overlay slot reserves the SAME number as right
  padding, which is what makes the two bands disjoint ... Asserted as arithmetic on the
  struct's own members".
- **What the product actually authors:** the label slot reserves `ValueColumnWidth()` on the
  right (`GNMenuWidget.cpp:1813-1815`), so label text may reach `W - 648`. The value box is 648
  wide (`:1855`) and its slot reserves `RowValueInsetX = 20` on the right
  (`:1900-1908`), so the box occupies `[W-668, W-20]`. The two regions overlap by exactly
  20 px. The product's own comment (`:1793-1797`) states a third partition
  (`[19, W-667]`) that the authored padding does not implement either. `RowValueInsetX` appears
  in this test only in the 4-px-module table (`:1718`), never in the band arithmetic.
- **Failure scenario:** any change to the insets leaves the assertion green as long as the
  band stays positive — a 469 px band can lose 20 px invisibly. A label that fills its band is
  allotted text into the value box's left edge. The "partition that cannot overlap at ANY frame
  width" is never tested.
- **Spec evidence:** `GNMenuWidget.h:278-280`, `GNMenuWidget.cpp:1623-..` (`ValueColumnWidth`),
  `:1813-1815`, `:1855`, `:1900-1908`, `:1788-1797`.
- **Confidence:** High on the arithmetic; Medium on visible impact (value text is
  right-aligned and typically shorter than its box, so overlap needs a long label).

### M4 — The legend verifies key sets, never which action a row's verb describes
- **Where:** `GNMenuWidgetTests.cpp:4227-4306` and `:4451-4461` (re-read).
- **What it does:** `Bound` and `Claimed` are `TSet<FKey>` built from the mapping context and
  from the legend's `MappedKeys`; the loops assert every action's keys are claimed, every
  claimed key is bound, and the two sets are the same size. The rendered-line check compares
  each row's text against the same row's fields. Nothing pairs a verb with the action it
  describes, and the row struct cannot express it: `FGNControlLegendRow`
  (`GNCharacter.h:88-101`) has `Keys`, `KeysRu`, `VerbRu`, `VerbEn`, `MappedKeys` — no action
  identity.
- **Failure scenario:** swap `MappedKeys` between the crouch and sprint rows in
  `AGNCharacter::ControlLegend()`. The key sets are unchanged, every action still has its keys
  claimed, every rendered line still starts with its own row's keys and contains its own row's
  verb. The help screen now says "Ctrl - sprint / Shift - crouch" and every assertion is green.
- **Spec evidence:** `GNCharacter.h:88-101`, `GNCharacter.cpp:311-366`;
  AGENTS.md §3 trap 8 and the w89 controls-legend history (the legend must match the real
  bindings, not the table it was built from).
- **Confidence:** High.

### M5 — The "two cardinalities close the tenth action" argument holds only for a new key
- **Where:** `GNMenuWidgetTests.cpp:4249-4257` (comment), `:4301-4303` (the two cardinality
  assertions), `:4258-4262` (the hand-kept `Actions` list of nine).
- **What it claims:** "Adding a verb is exactly how this project grows - peek was added as one
  MapKey call. The two cardinalities below close it."
- **Why it does not:** `Bound` is a set of KEYS, not of (action, key) pairs. A tenth action
  bound to a key that is already claimed passes `Claimed.Num() == Bound.Num()` (the set is
  unchanged) and passes `ControlLegend().Num() == Actions.Num()` (the never-updated `Actions`
  list still has nine, and no legend row was added). The tenth verb is invisible on the help
  screen and in the test.
- **Failure scenario:** add `WhistleAction` mapped to `E` (already the flashlight's key):
  every legend assertion stays green; a player never learns the verb exists.
- **Spec evidence:** `GNCharacter.h:99-100` (the set is of keys); `GNMenuWidgetTests.cpp`
  `:4258-4262` (the hand list is the other unbackstopped census — no reflection over
  `AGNCharacter`'s action members exists).
- **Confidence:** High on the logic; Medium on likelihood (a shared key across verbs is
  plausible in a gamepad context).

### M6 — The promised anti-drift spacing assertion does not exist
- **Where:** `GNMenuWidgetTests.cpp:1815-1827` (re-read). The comment: "This is the
  anti-drift assertion: if AttachRow ever stops asking SlotTopPaddingFor, this is what
  notices." The code that follows: `TestEqual("... has a content height", GetContentHeight() >
  0.0f ? 1 : 0, 1);`
- **What it does not do:** read the authored row-slot padding. Nothing in either test file
  does. `GetContentHeight` adds `SlotTopPaddingFor(Band)` independently
  (`GNMenuWidget.cpp:488`), so a page that never applied the padding still reports the height.
  The render test that calls itself "THE DESTRUCTIVE ROW'S GAP, MEASURED ... a property of
  PIXELS" computes the gap from the same policy function and asserts
  `Destructive >= 4 * Secondary` (`GNMenuWidgetRenderTests.cpp:1399-1418`) — no pixel is
  measured for this claim.
- **Failure scenario:** `AttachRow` (`GNMenuWidget.cpp:2951`) drops
  `RowSlot->SetPadding(...)` or passes 0. The destructive row loses its visual separation on
  screen; `GetContentHeight` still counts it, both tests' arithmetic still agrees, and every
  assertion is green.
- **Spec evidence:** `GNMenuWidget.cpp:368` (`SlotTopPaddingFor`), `:488`, `:2951`;
  AGENTS.md §4.1 ("a passing assertion is a claim about a field; a render is the only claim
  about the screen").
- **Confidence:** High.

---

## LOW

### L1 — The language scope guard in `TextComesFromTheEnums` is inert
- **Where:** `GNMenuWidgetTests.cpp:1362` (`FScopedLanguage English(...)`) and every call at
  `:1368-1386` (re-read), none of which passes a language.
- **Why:** the copy functions take `EGNMenuLanguage Language = EGNMenuLanguage::English`
  (`GNMenuWidget.h:920-921`) and never consult `GNMenuLoc`'s override; the file itself explains
  this at `:2099-2111`. The comment at 1354-1361 claims "THE LANGUAGE IS NOW STATED"; nothing
  is stated. `Cases` pins "whatever the default happens to be".
- **Failure scenario:** none today (the default is English and a change to it fails the pinned
  literals at 1396-1408). The risk is a future editor trusting the guard and leaving bare calls
  in a test that means to pin a word — exactly the failure the comment says it prevents.
- **Confidence:** High.

### L2 — On leaving the settings page, the legend is checked in the member, not the tree
- **Where:** `GNMenuWidgetTests.cpp:4497-4500` (re-read) — after `ShowPage(MainMenu)` it asserts
  `GetControlsLegendBody().IsEmpty()` and `GetControlsLegendLineCount() == 0`.
- **Why:** the entry block at `:4430-4442` insists the member is the weak half and that the tree
  is the claim ("GetControlsLegendBody() is assigned BEFORE the UTextBlock is constructed ...
  an assertion on it passes even if the block was never built"). The leave check then uses the
  weak half. The pause-page test does it correctly on leave (`:4642-4643` reads
  `GetRenderedText("GNMenuObjectiveLine")`).
- **Failure scenario:** a page switch clears the members but leaves the legend block in the
  page box; the legend renders under Play and the test is green.
- **Confidence:** High (product clears both today — `GNMenuWidget.cpp:2610-2618` — so this is
  asymmetry, not a live bug).

### L3 — The three-row distinctness assertion omits one of its three pairs
- **Where:** `GNMenuWidgetTests.cpp:509-511` (re-read): `Row0 != Row1 && Row1 != Row2`.
  Row0 vs Row2 is not compared, though the message says "the three rows carry three different
  actions".
- **Failure scenario:** none today, because `:502-504` pin each row to an exact distinct enum
  value, which makes the pairwise check fully redundant. The defect is the comment (506-508)
  calling this "the assertion that actually catches a shared-selection regression" — the exact
  values already catch it, and as written the pair check cannot.
- **Confidence:** High.

### L4 — The compound assertion repeats the equality already asserted above it
- **Where:** `GNMenuWidgetTests.cpp:3976-3978` (re-read): `CarriedValue.Len() ==
  AbsurdValue.Len() && GetTextOverflowPolicy() == Ellipsis`, where `:3974-3975` already
  asserted `TestEqual(CarriedValue.Len(), AbsurdValue.Len())` with no mutation between them.
- **Failure scenario:** none — the first conjunct cannot fail once the previous assertion has
  been evaluated, so the compound adds only the overflow policy. It reads as a stronger claim
  than it is.
- **Confidence:** High.

### L5 — Three stale self-referential line pointers
- **Where (all re-read):**
  - `:244-246` cites "this file's own header forbids at :69-74"; the rule block is at
    `:86-93`, and :69-74 is an `OptionColumnNamesEveryEnumRow` summary.
  - `:966` cites ":2167-2220" as where "both languages are still covered elsewhere"; that
    range is `NightResultOwnsTheInputMode` (`:2154`), and the scalar gap in H3 is precisely
    what the claim misses.
  - `:1410-1411` cites the distinctness assertion at ":1032"; it is at `:1059-1071`, and
    :1032 is the tail of an `AddError` call.
- **Failure scenario:** a reader follows the pointer and lands on an unrelated line — the
  failure mode this repo's fourth truth pass documented ("a wrong pointer is worse than a wrong
  number, because it looks like evidence"). The file states the rule itself at `:2106-2109`
  ("A line number inside the file it sits in is a pointer that drifts on the next edit").
- **Confidence:** High.

### L6 — The file header lists tests that do not exist and names that do not match
- **Where:** `GNMenuWidgetTests.cpp:17-84` (re-read). Entries include
  `EGNMenuWidget_LaysOutTheCanvas`, `EGNMenuWidget_MainAndPausePagesHaveTheirRows`,
  `EGNMenuWidget_RowCarriesItsOwnAction`, `GNMenuText_ComesFromTheEnums` — the real automation
  names are `NightWithGrandpa.Menu.Widget.LaysOutTheCanvas`, `...MainAndPausePagesHaveTheirRows`,
  `...RowCarriesItsOwnAction`, `...TextComesFromTheEnums`.
- **And one test is gone:** `EGNMenuWidget_EveryRowIsOpaque` is described at `:25-26` as "a row
  that built 0 widgets is an invisible line, so every row must carry at least a button and a
  label." A grep for `EveryRowIsOpaque` finds only that comment; no test with that name (or
  that assertion) exists anywhere in the file.
- **Failure scenario:** the header is the file's map; a reader trusting it believes an
  opacity/0-widget tripwire runs, and it does not. The `GetBuiltWidgetCount() >= 7` checks
  elsewhere partly cover the same ground, but the named test is fiction.
- **Confidence:** High.

### L7 — Six dead preprocessor guards inside a file-level guard
- **Where:** `:788-790`, `:942-944`, `:2161-2163`, `:4211-4213`, `:4318-4320`, `:4402-4404`
  (all re-read). The whole file is inside `#if WITH_DEV_AUTOMATION_TESTS` at `:118`, closed at
  `:4652`, so the `#if !WITH_DEV_AUTOMATION_TESTS return true;` arms can never be compiled.
- **Failure scenario:** none functional; the pattern misleads a reader into thinking each test
  has an independent guard, and it duplicates the file-level contract six times. It is dead
  code in a file whose header forbids dead code dressed up.
- **Confidence:** High.

### L8 — The 288 px pin is a fourth expression of the owner function's arithmetic
- **Where:** `GNMenuWidgetTests.cpp:4491-4493` (re-read): `IsNearlyEqual(LegendHeight,
  288.0f, 1.0f)`.
- **Assessment:** deliberate and documented (the 1436-vs-1148 px measurement is cited at
  4486-4490), so this is not a false green. But `GNMenuWidget.cpp:440-457` exists specifically
  because that formula was once written three times and a restyle moved the painted page while
  every assertion stayed green. The literal `288` is a fourth copy of
  `LegendSectionGap + 10*LegendLineHeight + 2*LegendBlockPad`; any legitimate spacing change now
  requires editing the product and the test in lockstep, which the comment intends — flag it so
  the decision stays visible, not to remove it.
- **Failure scenario:** none (the pin fails loudly on a restyle). The hazard is the opposite:
  it can force a test edit on a change that is not a defect, and the comment's claim that a
  restyle "has to move this line too, deliberately" is the mitigation.
- **Confidence:** High on the facts; this is a judgement call, rated Low.

### L9 — Product-side dead condition in `UGNMenuRowWidget::Configure`
- **Where:** `E:\GNight\Source\GrandpaNight\GNMenuWidget.cpp:1406` and `:1411` (re-read):
  `Page = InPage;` then `const bool bShapeChanged = (Page != InPage) || (...)`.
- **Why:** after the assignment, `Page != InPage` is always false, so the first term is dead.
  The comment at 1399-1404 says "The SHAPE is decided by two things, not one: the page and
  whether this row draws a value column" — the page term cannot fire. Harmless today (the
  value-column term covers the real transition), but it hides the intended check: capture
  `const bool bPageChanged = (Page != InPage);` before the assignment if the page term matters,
  or delete it and state the single real condition.
- **Failure scenario:** a future row shape that depends on the page but not on
  `RowWantsValueColumn()` will not rebuild, and the comment will say it should have.
- **Confidence:** High.

---

## Verified clean (no finding) — coverage list

Read and checked; the following held up under the same lens:

- Fixture lifecycle and helpers (`:120-276`): `FStandaloneMenuFixture::Create/Destroy`,
  `RenderedLabel`/`RenderedValue`, `PageText`, `FScopedLanguage`. `UGameInstance::Shutdown()`
  was checked against `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\GameInstance.cpp:147-178`:
  it nulls `WorldContext`, removes local players and deinitializes subsystems but does NOT
  destroy the world, so the fixture's subsequent `World->DestroyWorld(false)` is safe.
- Canvas/tree assertions (`:278-379`), main/pause row counts (`:381-457`), row action identity
  (`:459-529`), settings-row shape switches (`:531-708`), the Back-row click test's
  destination assertions (`:892-901` — the correct pattern: `GetActiveScreen() == MainMenu`,
  named, not `!= Settings`) and its hazard tripwire (`:915-920`).
- `SettingsPageEnumeratesEveryRow`'s value-column counts and distinct-label check
  (`:1040-1071`) apart from the null skip (M1).
- `RowAppearanceFollowsItsState` (`:1239-1344`), the type scale (`:1594-1693`), the spacing
  module table and its named exemptions (`:1695-1799`), the destructive-row policy assertions
  (`:1899-1912`), the night-result page and its Russian ReturnToMenu pin (`:2100-2139`),
  selection keyboard walk and refused-row skipping (`:2325-2358`), entrance reveal
  (`:2383-2562`).
- `EnglishLabelsAgreeWithTheEnumMetadata` (`:2588-2703`): genuinely reflective over all four
  label families plus the seven option enums, with a dropped-family floor. This is the pattern
  H3/H4/M2 should adopt for the Russian side.
- The settings Russian census (`:2802-2875`) with its reflected backstop and sentinel-by-suffix
  rule; the blocker loop (`:2952-2966`), which is complete and carries its own gap history.
- The option-column per-value metadata comparison (`:3439-3525`) and its honest "known gap"
  reporting (`:3526-3552`).
- `SettingsPageCarriesTheControlsLegend`'s entry tree read and line-wise parsing
  (`:4430-4465`), the row-count invariant (`:4470-4474`), the self-consistent height
  (`:4476-4484`), and the bilingual label assertions (`:4509-4530`).
- `PausePageStatesTheObjective` (`:4537-4650`), including the correct tree-level leave check
  at `:4642-4643`.

### Scope limits of this review
- Engine citations are UE 5.9 (`E:\fortnite\UE_5.9`); the checked-in AGENTS.md still says
  5.8.3, so anything engine-version-sensitive was re-read at the engine path above.
- No build, editor launch, or packagaged run was performed (lane contract), so all product
  behaviour claims are source-reading, not executed evidence.
- The conversion of `GetAppearance()`-based contrast to `LabelContrastOnScreen` would require
  the palette and anim the row holds; both are reachable in the test, so the H1 fix is
  mechanical.

---

**Found 21 issue(s).** Report: `E:\GNight\_staging\w99_review_RV17.md`
