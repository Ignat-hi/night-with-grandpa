# w99 review — RV03 — `GNMenuWidget.cpp` / `GNMenuWidget.h`

**Lane:** READ-ONLY review. No source file was edited, renamed, deleted or created. No build, no editor launch, no commit.
**Files reviewed in full:** `E:\GNight\Source\GrandpaNight\GNMenuWidget.cpp` (3581 lines), `E:\GNight\Source\GrandpaNight\GNMenuWidget.h` (945 lines).
**Cross-read for evidence:** `GNMenuSystem.cpp`, `GrandpaNightGameMode.cpp`, `Tests\GNMenuWidgetTests.cpp`, `Tests\GNMenuWidgetRenderTests.cpp`.
**Engine authority:** `E:\fortnite\UE_5.9\Engine\Source` (UE 5.9 Preview 2), per the lane brief. Every engine-behaviour claim below was read from that tree in this session; none is from memory. Line numbers were re-read here, not inherited.
**Method:** full read; every cited project site re-opened in this session; every Slate/UMG behaviour traced to engine source. Findings are ordered by severity, not by file order.

Severity key: **High** = wrong player-visible behaviour now. **Medium** = a broken contract with a reachable visual/arithmetic consequence. **Low** = latent or doc-only, no current player-visible effect. **Info** = no behaviour change at all.

---

## Findings

### F1 — The Resolution Scale value is rendered 100× too small — HIGH

**Location:** `GNMenuWidget.cpp:1307-1310` (`GNMenuTextForOption`), model at `GNMenuSystem.cpp:1877-1896`, commit at `GNMenuSystem.cpp:2371-2373`.

```cpp
case EGNSettingKind::ResolutionScale:
    // A percentage. 100.0 is 100%, and the row is normalised 0..1 in the
    // settings class, so multiplying by 100 is arithmetic, not interpretation.
    return FText::AsNumber(static_cast<double>(Value) * 0.01);
```

**Mechanism.** The premise in the comment is false in both halves. `Value` here is `Row.OptionValues[OptionIndex]` (`GNMenuWidget.cpp:1295`), and for this kind those options are **percent integers**: `GetResolutionScaleInformationEx` returns `CurrentScaleValue = ScalabilityQuality.ResolutionQuality` with bounds `Scalability::MinResolutionScale = 0.0f` / `MaxResolutionScale = 100.0f` (`GameUserSettings.cpp:982-988`; `Scalability.h:242/245`), and the authored steps are 70/80/90/100 (`GNMenuSystem.cpp:1888-1896`, via `GNMenuPrivate::ScaleSteps`). The commit path also treats the same number as a percent: `Settings.SetResolutionScaleValueEx(static_cast<float>(Value))` (`GNMenuSystem.cpp:2371-2373`), and that setter divides by 100 only when computing `DesiredScreen*` (`GameUserSettings.cpp:998-1004`). So the value handed to the formatter is already 70…100, and the code multiplies it by `0.01` — the comment says "multiplying by 100" and the code multiplies by one hundredth.

**Failure scenario.** Open Settings. The "Resolution Scale" row reads `0.7`, `0.8`, `0.9`, `1`, or `0` (at the 0 minimum) instead of `70`, `80`, `90`, `100`, `0`. Every option on the row is wrong by exactly two decimal places, and the maximum reads as `1` — the value a player would most plausibly misread as "1 %" or as a broken row. The row still *acts* correctly (the option values and the setter are right), so only the number is a lie.

**Spec/evidence.** `GNMenuWidgetTests.cpp:3811-3822` states the intended display in its own prose: *"'100' at 3 (ResolutionScale)"* — the test comment expects `100` and the product renders `1`. The test never asserts that string (it only sizes the cap), which is why the suite is green.

**Fix direction.** `Value` is already a percentage; display it as such (`FText::AsNumber(Value)`, ideally with `%`). Do not renormalise.

**Confidence:** High (static trace through model → setter → formatter). Not photographed on screen in this lane; the trace is decisive.

---

### F2 — `SlotTopPaddingFor` is applied above **and below** every row — MEDIUM

**Location:** `GNMenuWidget.cpp:2951` (`RowSlot->SetPadding(FMargin(0.0f, GNMenuLayout::SlotTopPaddingFor(Band)))`), policy at `:368-398`, model callers at `:459-492`.

**Mechanism.** The two-argument `FMargin(Horizontal, Vertical)` sets Left/Right = Horizontal and **Top/Bottom = Vertical** (`Margin.h:58-64`). `SBoxPanel`'s desired height adds `GetPadding().GetTotalSpaceAlong<Orient_Vertical>()` for every non-collapsed child (`SBoxPanel.cpp:179`) and its arrange pass places the child at `MarginPre` (Top) inside that space; so each row receives the value **twice**, once above and once below. Everything else in the file says "above": the function name `SlotTopPaddingFor`, its header doc *"Vertical space above a row, in pixels"* (`GNMenuWidget.h:302-304`), the call-site comment *"The gap ABOVE this row"* (`GNMenuWidget.cpp:2948-2950`), and `PageContentHeight`'s loop, which adds the value only for `Index > 0` and explicitly states *"above the first row there is none"* (`GNMenuWidget.cpp:479-490`).

**Failure scenario (painted spacing).** Every inter-row gap is the bottom padding of one row plus the top padding of the next, so an ordinary pair of rows is **4 px** apart where the design says 2 (`GNMenuWidget.h:220-221`, `:254-257`). On the main/pause pages the destructive row sits `2 + 8 = 10 px` below the row above instead of 8, so the quarantine is **2.5×** an ordinary gap, not the stated **4×** (`GNMenuWidget.cpp:377-393`; `BandsForPage` at `:507-518`).

**Failure scenario (height arithmetic).** `GetContentHeight()` → `PageContentHeight` counts the padding 23 times on a 24-row page; the vertical box paints it 24 times on top and 24 times below. Delta = `24×2 (bottom) + 2 (first-row top)` = **+50 px** on the Settings page. The model reports **1148 px** (corroborated by `GNMenuWidgetTests.cpp:4489`, "rows alone at 1148") while the render test's own prose calls the page *"~1200 px of content"* (`GNMenuWidgetRenderTests.cpp:1143-1144`). `GetContentHeight` is used as the "does it fit" gate (`GNMenuWidgetRenderTests.cpp:1245-1266`), and this error is in the **unsafe** direction: the model under-reports the painted page.

**Why the suite cannot see it.** The pause-page "destructive gap" assertion is titled *"MEASURED … it is a property of PIXELS"* but only calls `GNMenuLayout::SlotTopPaddingFor(...)` (`GNMenuWidgetRenderTests.cpp:1399-1418`); it re-reads the policy, never the painted geometry, so a factor-of-two application error is invisible to it. `PageContentHeight`'s own comment claims the padding is the gap *above* a row, so the model and the paint disagree by exactly the bottom halves.

**Fix direction.** Either apply the policy as a top-only margin (`FMargin(0, P, 0, 0)`) so the contract, the model and the paint agree, or keep symmetric padding and change `PageContentHeight`, the docs and the render test to count every row twice plus the first row's top. Do not leave the two models different.

**Confidence:** High.

---

### F3 — The right-justified value column trims the **head** and keeps the tail, the opposite of the stated design — LOW (latent; fires only at the cap)

**Location:** `GNMenuWidget.cpp:1862-1879` (comment + `SetTextOverflowPolicy(ETextOverflowPolicy::Ellipsis)`), with `SetJustification(ETextJustify::Right)` at `:1832`.

The comment claims: *"Ellipsis trims the string's TAIL and then right-aligns what is left, so the head survives: 'Dynamic (scales to refresh r...)'"*, and adds that this is *"the one claim here that no document in this repo states … the engine source is not on this machine, so it is UNVERIFIED from here."* Both the claim and the provenance note are wrong, and the engine source **is** on this machine.

**Mechanism (engine).**
- Single-line overflow direction is derived from the visual justification: `ETextJustify::Right` → `ETextOverflowDirection::RightToLeft` (`SlateTextLayout.cpp:187-191`).
- For a right-justified block, the text block layout auto-scrolls to the **right**: `AutoScrollValue.X = (ActualWidth - VisibleWidth)` (`SlateTextBlockLayout.cpp:261-262`), and `GetLineViewHorizontalDisplayOffset` adds a positive offset for Right (`TextLayout.cpp:908-913`, returned at `:921`). The visible window is the **tail** of the string.
- The clipped head is what gets the ellipsis: `NeedLeftEllipsis` is true when `OverflowDirection == RightToLeft` and the left clip is inside the text (`ElementBatcher.cpp:1645`); `NeedRightEllipsis` is only for `LeftToRight` (`:1646`). The batcher then draws the ellipsis at the left of the surviving run (`ElementBatcher.cpp:3716-3745`) and drops glyphs left of the clip.

So when the value overflows its 648 px box, the rendered result is `"…(scales to refresh rate)"` — the word **"Dynamic"**, the word that names the mode, is exactly what is cut. That is the outcome the comment says the chosen shape prevents.

**Reachability.** The cap is 648 px, derived as `36 chars × 18 px` from the longest reachable value (the Russian Dynamic string), and the test asserts `Cap >= 36 × 18` (`GNMenuWidgetTests.cpp:3824-3847`). With current strings and real Roboto advances the text is roughly half the cap, so this does not fire today. It fires exactly in the case the cap+ellipsis exists for (a longer or wider string), and then it cuts the identifying word.

**Fix direction.** Keep the geometry, switch the policy to `ETextOverflowPolicy::MiddleEllipsis` (both ends survive; the enum exists in `SlateTypes.h` and the batcher handles it at `ElementBatcher.cpp:1647`), or fix the copy so the identifying token is at the tail. In all cases correct the comment — it is the reason a future reader will believe the wrong behaviour is guaranteed.

**Confidence:** High on the mechanism (engine source read). Latent today.

---

### F4 — Label and value bands cross by `RowValueInsetX` (20 px); the "cannot overlap" contract is false — LOW (latent at current copy)

**Location:** `GNMenuWidget.cpp:1788-1815` (band comment + label slot right padding), `:1855` (value box width), `:1900-1908` (value slot alignment/padding).

**Mechanism.** The comment states the partition:

```
label band   [19, W - 648 - 19] = [19, W - 667]
value band   [W - 648, W]
"They meet at W - 648 and do not cross, at ANY frame width"
```

The real geometry, from the code and from `LayoutUtils.h:653-666`:
- Label slot is `HAlign_Fill` with padding `(left = RowLabelInsetX = 19, right = ValueColumnWidth() = 648)`; `HAlign_Fill` gives `Offset = MarginPre` and `Size = Allotted - TotalMargin` (`LayoutUtils.h:653-654`), so the label band is `[19, W - 648]` — its **end** is `W - 648`; the comment's `W - 667` is the band's *width*, not its right edge, and the "`- 19`" is counted twice.
- Value slot is `HAlign_Right` with padding `(right = RowValueInsetX = 20, top/bottom = RowInsetY)`; `HAlign_Right` gives `Offset = Allotted - ChildSize - MarginPost` (`LayoutUtils.h:665-666`). The box is a fixed 648 px (`SetWidthOverride`, `:1855`), so the value band is `[W - 668, W - 20]`.

The two rectangles overlap in `[W - 668, W - 648]` — **20 px** — at every frame width. At the 1280 design width (`W = 1136`): label `[19, 488]`, value `[468, 1116]`, overlap `[468, 488]`.

**Failure scenario.** The overlap is a *band* overlap; glyph collision additionally needs the value text to fill its cap (so it reaches its left edge) while the label fills its band. Both texts at the project's own 1-em bound satisfy that; with today's Roboto advances neither does, so the shipped page does not visibly collide. The claim that it *cannot* is still false, and it is the claim a future copy change or a wider fallback font will rely on. The fix is one number (label right padding `ValueColumnWidth() + RowValueInsetX`) or one alignment decision (value box at the true right margin).

**Why the suite cannot see it.** `GNMenuWidgetTests.cpp:3861-3871` prints the value band as `[RowContent - Cap, RowContent]` — it omits `RowValueInsetX` from **both** ends and therefore models the value box as ending at `W`, not `W - 20`. The asserted partition is the wrong partition.

**Confidence:** High on geometry; the painted collision is conditional on content width, which is why this is Low rather than Medium.

---

### F5 — The selection API has no product caller, and its one focus request is a guaranteed no-op — LOW

**Location:** `GNMenuWidget.h:655-669` (docs), `GNMenuWidget.cpp:3262-3309` (`ApplySlateFocus`), `:3311-3384` (`MoveSelection` / `ActivateSelection`), `:3126-3127` (`ShowPage` call), `GrandpaNightGameMode.cpp:852` vs `:863`.

**Mechanism.**
1. `MoveSelection` has exactly **one** product call site: `ShowPage`'s re-arm (`GNMenuWidget.cpp:3127`). `ActivateSelection` has **zero** product call sites (only `ActivateSelectionForAutomation`, `GNMenuWidget.h:676`, used by tests). Neither is a `UFUNCTION`, so no Blueprint can call them either. The header nonetheless says: *"This is what Up and Down do, and what a gamepad's stick does, and it is the whole of the menu's keyboard support"* (`GNMenuWidget.h:660-663`). That sentence describes a wiring that does not exist; the packaged menu's keyboard navigation works through Slate's own button focus instead.
2. The one `ApplySlateFocus` call that the product does make is made **before the widget is in the Slate tree**: the GameMode calls `Widget->ShowPage(MainMenu)` at `GrandpaNightGameMode.cpp:852` and only then `AddToPlayerScreen` at `:863`. `ShowPage` → `MoveSelection(0)` → `ApplySlateFocus` → `RowButton->SetUserFocus(OwningPlayer)`. `UWidget::SetUserFocus` runs its whole body only when `GetCachedWidget()` is valid (`Widget.cpp:713-714`, no else — a silent return), and `MyGCWidget` is assigned only inside `UWidget::TakeWidget_Private` (`Widget.cpp:1011-1025`). Before `AddToPlayerScreen` the cached widget is null, so the focus request is dropped without an error. Nothing re-issues it.

**Failure scenario.** No crash and no soft-lock: Slate's navigation still moves focus between buttons, which is what the packaged runs exercise. What breaks is the contract: `GetSelectedRowIndex()` reports a selection that no input moves, the row the API calls "selected" is not the Slate-focused row (the row's own visuals read `Button->HasAnyUserFocus()` in `NativeTick`, `GNMenuWidget.cpp:2000-2001`), and a future caller that wires Up/Down to `MoveSelection` — as the header advertises — would get an initial selection that was never focused. The correct initial-focus point is after `AddToPlayerScreen`, or on the first tick.

**Confidence:** High (call-site grep + engine source). Player impact today: Low.

---

### F6 — The Settings furniture branch of `BuildTree` is unreachable in the shipped route; the "torn down and rebuilt" doc is false — LOW

**Location:** `GNMenuWidget.cpp:2291-2294` (`Initialize` → `BuildTree`), `:2315-2318` (guard), `:2523-2549` (Settings branch), `:3057` (ShowPage's `BuildTree`), `GNMenuWidget.h:579-581` (doc).

**Mechanism.** `CreateWidget` runs `UUserWidget::Initialize`, which builds the tree while `Page` is still its default (`MainMenu`). Every later `BuildTree()` — including the one inside `ShowPage` at `:3057` — returns at `:2315` because `bTreeBuilt` is true. Therefore the `if (Page == EGNMenuPage::Settings)` furniture branch at `:2523-2549` **never runs on the shipped path**; the tree always takes the `else` branch, puts the eyebrow and subtitle into the `Column`, and `ShowPage` collapses them (`:3087`, `:3094`). A test that `NewObject`s a widget and calls `ShowPage(Settings)` *without* `CreateWidget` takes the other branch, producing a structurally different tree (those two widgets orphaned in the `WidgetTree` instead of collapsed in the column). `GetBuiltWidgetCount`'s comment *"On the settings page they are in the column with collapsed visibility"* (`:3566-3570`) is true only for the shipped route.

**Failure scenario.** No visible defect today: a `Collapsed` child contributes zero to the box's desired size (`SBoxPanel.cpp:150`), so the two trees look identical. The defects are (a) `GNMenuWidget.h:579-581`'s claim that `ShowPage` *"rebuilds … the tree"* — it rebuilds only the rows — and (b) two entry points that produce different widget trees from the same public API, which is exactly the test-vs-product divergence this project keeps paying for. If the `Collapsed` fallback were ever removed, the shipped Settings page would gain an eyebrow and subtitle that the branch was written to omit.

**Confidence:** High.

---

### F7 — `Configure`'s page-change term is dead — LOW

**Location:** `GNMenuWidget.cpp:1405-1411`.

```cpp
const bool bWantedValueBefore = RowWantsValueColumn();
Page = InPage; Action = InAction; ...
const bool bShapeChanged = (Page != InPage) || (RowWantsValueColumn() != bWantedValueBefore);
```

`Page` is assigned on the line before, so `Page != InPage` is always false; only the value-column comparison can fire. The comment above advertises the page as one of the two shape inputs ("The SHAPE is decided by two things, not one: the page and whether this row draws a value column"), and the guard's comment says the teardown exists for shape changes. It happens to be functionally covered — `RowWantsValueColumn()` depends on `Page` (`:1535`) — so there is no wrong behaviour, but the explicit page trigger the code and comment claim to have does not exist. A future shape input keyed on the page (anything other than the value column) would be silently ignored.

**Confidence:** High. No current player impact.

---

### F8 — `ApplyReveal` does not animate the controls-legend or objective sections — LOW

**Location:** `GNMenuWidget.cpp:3386-3472` (`ApplyReveal`) vs `:2741-2821` (`AddControlsLegendSection`) and `:2824-2881` (`AddObjectiveSection`).

`ApplyReveal` walks `Rows`, `TitleText`, `EyebrowText`, `SubtitleText`, `TitleRule` — it never touches the legend heading/body or the objective heading/line. `ShowPage` sets `Reveal = 0` and applies it (`:3132-3133`), and the sections are built as plain `UVerticalBox` children with default render opacity 1. On the pause page the objective block is inside a 720p frame (~330 px total), so it is on screen during the entrance: the three rows fade and slide in while the objective is already fully painted. On Settings the legend behaves the same way (below the fold). The entrance's stated rule — *"the furniture arrives as one lockup"* (`:3449-3451`) — is not true of the two pieces of furniture added after that paragraph was written.

**Failure scenario.** Cosmetic pop-in inconsistent with the page entrance; no interaction defect. The settings page's legend is below the fold at 720p, so the pause page's objective is the visible case.

**Confidence:** High on the code; the visual magnitude was not photographed in this lane.

---

### F9 — Stale row-count / row-height claims across source, header and tests — LOW

The Settings page has **24** rows: 17 discrete (`GNMenuSystem.cpp:1715-1746`) + 5 scalar (`:1748-1761`) + NitsCalibration (`GNMenuWidget.cpp:2708`) + Back (`:2725`). The test's own log string says *"settings page content: 1436 px for 24 rows"* (`GNMenuWidgetTests.cpp:4489`). The following still claim 18 rows / 55 px / 1120 px:

- `GNMenuWidget.cpp:2380` (*"The settings page is 18 rows: 17 settings plus the one row that lets the player leave"* — the arithmetic itself is 17+1, but the real page is 17+5+1+1), `:2385`, `:2388` (*"18 rows at 55px plus the title is 1120px"*), `:2402`, `:2475`, `:2526`, `:3521`, `:3523`.
- `GNMenuWidget.h:691-694` (*"the settings page's 1120px overflow"*).
- `GNMenuWidgetRenderTests.cpp:1026`, `:1135`, `:1223-1225`; `GNMenuWidgetTests.cpp:51`, `:1553`, `:1853` (the last three also repeat "128 widgets", which the 24-row page no longer matches).

The height arithmetic is stale too: `RowHeight()` is `21 + 2×11 = 43` (`GNMenuWidget.cpp:400-407`), yet its own comment says *"The 55px … came from 21px of type and 11px above and below"* (21+22 = 43, not 55), and `GNMenuWidget.h:262-266` repeats that wrong sum, while `GNMenuWidget.h:220-226` correctly explains that 55 was the *measured line box* and that 21+22 = 43. Two of the three statements contradict the one that is right.

Minor pointer rot in the same class: `GNMenuWidget.cpp:3110-3111` says MoveSelection *"takes the branch at :2185"* and `:3121` says *"routes through the :3105 branch"*; the live branch is `:3332` and the live relative walk is `:3349-3354`.

**Why it matters.** These are the numbers a future lane will quote to justify a layout change (this project has a documented history of inherited numbers surviving four truth passes). The 1120 figure is exactly wrong for the shipped 24-row page (1148 rows-only, 1436 with the legend), so a "fix" sized against it would be sized against a page that no longer exists.

**Confidence:** High (all lines re-read; counts re-derived from the model).

---

### F10 — The accent slot's 16 px right padding is inert — INFO

**Location:** `GNMenuWidget.cpp:1750-1752` (`AccentSlot->SetPadding(FMargin(0.0f, 0.0f, 16.0f, 0.0f))`), comment *"The bar plus this gap is the row's left inset, which is why the label's own padding below does not repeat it."*

The slot is `HAlign_Left`; `AlignChild` places a left-aligned child at `MarginPre` (left = 0) and caps its size at `Allotted - TotalMargin` (`LayoutUtils.h:661-662`). The accent is a `USizeBox` with a 3 px width override, so the right padding neither moves it nor changes its width. The gutter the comment attributes to this padding is actually produced by the label's own left padding, `RowLabelInsetX` (19 = 3 + 16), read at `:1813-1815`. No visual defect; the line is dead and its comment misattributes the derivation, so a future change to `AccentWidth` would not move the label through this padding as the comment implies.

**Confidence:** High.

---

### F11 — `PageContentHeight` omits the title's bottom padding and the 1 px rule — LOW

**Location:** `GNMenuWidget.cpp:459-492`; widget chain at `:2510-2519`, `:2532-2545`, `:2551-2559`; rule height at `:2491`.

The model adds `TypeScale().Title + RuleToRows` (plus eyebrow/subtitle terms) and claims *"The rule itself is 1px and lives inside the SubtitleToRule / RuleToRows intervals, so it is not added again"* (`:476-477`). The intervals are the **slot paddings around** the rule, not the rule; `RuleBox->SetHeightOverride(1.0f)` (`:2491`) is a real child of the column and adds its own pixel. The model also omits the title's own bottom padding: `EyebrowToTitle` (8) on Settings (`:2532`) and `TitleToSubtitle` (4) on the other pages (`:2544`).

Under-count: Settings ≈ 8 + 1; other pages ≈ 4 + 1 (plus the acknowledged font-line-box floor at `:462-464`). The error is again in the unsafe direction for the "does it fit" gate. It compounds F2's +50 px on Settings (model 1148 vs the render test's own "~1200 px" prose).

**Confidence:** High on the arithmetic; the font-metric part is explicitly a floor and is out of scope.

---

## Verified clean — what was examined and found sound

1. **Localisation coverage.** All 17 `EGNSettingKind` display branches, all 5 `EGNScalarKind` formatters, all 9 `EGNMenuAction` labels, all 5 `EGNSettingBlocker` sentences, all 4 pages and all 3 results were walked for RU/EN non-empty output; no fall-through to English on a Russian page except the documented degradation paths.
2. **Unavailable rows.** `PathTracing` and the HDR-gated rows mask to `"—"` / `"not set"` via `OptionValues.Num() == 0` and `bSelectable`; no out-of-range option read.
3. **`Configure` teardown/lifetime.** `RemoveWidget(RootWidget)` + null `RootWidget` + null all seven members + `bTreeBuilt = false` (`:1439-1452`) is complete; the rebuild allocates fresh same-named subobjects, and `UObjectGlobals.cpp:3522-3548` reuse semantics make that safe (no stale Slate widget, no dangling `Rows` entry — `RebuildRows` resets the arrays after `ClearChildren`).
4. **`GetContentHeight` inputs.** It uses the real `RowBands` (`:3534`), not a zeroed array; legend and objective blocks are added through the same `TextSectionHeight` the widget's slots read (`:3546-3554`), so there is one owner for that formula (F11 is a different term).
5. **Collapsed children.** Excluded from box desired size (`SBoxPanel.cpp:150`); the Settings eyebrow/subtitle collapse is genuinely zero-height.
6. **Value-column gating.** `RowWantsValueColumn()` (`:1513-1535`) keys on Action as well as Page, so `Back` and `NitsCalibration` never draw a value column (call sites `:2708`, `:2725`).
7. **Refused rows.** `MoveSelection` skips `!IsRowEnabled()` in both the from-nothing scan and the relative walk, and `ApplyState` disables the button (`:1931-1934`); a page whose every row is refused leaves the selection where it was, as documented.
8. **Reveal default.** `Reveal = 1.0f` in the header (`GNMenuWidget.h:828`) so a tree built and never shown is fully visible; `ShowPage` arms 0 only after rows exist (`:3132-3133`).
9. **Canvas/backdrop.** Anchors (0,0)-(1,1), alignment (0,0), `AutoSize=false`, explicit zero position/size (`:2574-2582`).
10. **Scroll box.** `SetScrollBarVisibility(ESlateVisibility::Visible)` (`:2408`), slot `Fill` (`:2560-2568`), row box `HAlign_Fill/VAlign_Top`.
11. **Overlay paint order.** Wash added first, label before the value box, so the value paints over the label if F4 ever fires (`:1740-1745`, `:1776`, `:1900`).
12. **Cap derivation.** `36 × 18 = 648`; the longest reachable value is the Russian Dynamic string; the cap test at `GNMenuWidgetTests.cpp:3824-3847` asserts `Cap >= bound` without a font service.
13. **Null guards.** `NativeTick` guards `Button` (`:2000-2001`); `ApplyReveal`, `MoveSelection`, `ActivateSelection`, `ApplySlateFocus` all bounds-check and null-check `Rows[...]`; `GetRowBand` bounds-checks.
14. **Band/row parallelism.** `AttachRow` appends to `Rows` and `RowBands` together (`:2955-2965`); `BandsForPage` and `RebuildRows` use the same reading order (the file's own `MenuPagesGroupTheDestructiveRow` contract).
15. **Stale-state reset.** `RebuildRows` resets legend/objective state **before** the `PageBox == nullptr` guard (`:2610-2617`), so a failed rebuild cannot leave previous-page text in the height counter.

## Not covered / limitations

- **No build, no editor, no PIE, no packaged run, no suite execution** (read-only lane). All findings are static; the render-dependent consequences (painted gaps, pop-in, band collision) are arithmetic/engine-derived, not photographed.
- **No font measurement.** Under `-nullrhi` there is no font service; every glyph-width statement uses the project's own 1-em bound.
- **`unreal` MCP was unavailable** (`ECONNREFUSED`), so no editor-side property dump was possible; `blend-ai` was also down (not needed here). The connection failures did not block the review.
- **Engine version.** The lane's authority is `E:\fortnite\UE_5.9\Engine\Source` (UE 5.9 Preview 2), while parts of the project's comments cite 5.8. The behaviours used here (`FMargin` two-arg, `AlignChild`, overflow direction, `SetUserFocus` guarded on the cached widget) are long-stable Slate/UMG semantics, and each was read from the 5.9 tree this session.
- **Not audited:** the palette's actual contrast values (a different lane), the localisation tables' linguistic quality, `GNMenuSystem`'s setting semantics beyond the Resolution Scale path and the row census, and the `UGNMenuRowWidget` animation kernel's frame-rate behaviour (rides a public seam owned elsewhere).

---

## Summary table

| # | Finding | Severity | Confidence |
|---|---|---|---|
| F1 | Resolution Scale displays `Value × 0.01` (0.7…1) instead of 70…100 | High | High |
| F2 | `FMargin(0, P)` applies `SlotTopPaddingFor` above **and** below; gaps double; `PageContentHeight` under-reports by 50 px on Settings | Medium | High |
| F3 | Right-justified Ellipsis trims the head; comment claims the opposite and calls the engine source unavailable | Low (latent) | High |
| F4 | Label/value bands cross by `RowValueInsetX` = 20 px; test models the value band without the inset | Low (latent) | High on geometry |
| F5 | Selection API has no product caller; the one `SetUserFocus` runs before `AddToPlayerScreen` and silently no-ops | Low | High |
| F6 | Settings furniture branch of `BuildTree` unreachable on the shipped route; "tree torn down and rebuilt" doc false | Low | High |
| F7 | `Configure`'s `Page != InPage` term is dead (assigned first) | Low | High |
| F8 | `ApplyReveal` excludes the legend/objective sections | Low | High |
| F9 | Stale 18-row / 55 px / 1120 px claims across source, header and tests; 24 rows is the real page | Low | High |
| F10 | Accent slot's 16 px right padding is inert; comment misattributes the gutter | Info | High |
| F11 | `PageContentHeight` omits the title's bottom padding and the 1 px rule | Low | High |

**Found 11 issue(s).**
