# w99 RV15 — fresh-eyes review: `GNMenuButtonAnim` and `GNMenuStyle`

Lane RV15. Read-only: no source file was edited, no build was run, the editor was not launched,
nothing was committed. Every `file:line` below was re-read in this session, on this working tree.

**Files read completely (the lane):**

- `Source/GrandpaNight/GNMenuButtonAnim.h` (621 lines)
- `Source/GrandpaNight/GNMenuButtonAnim.cpp` (532 lines)
- `Source/GrandpaNight/GNMenuStyle.h` (208 lines)
- `Source/GrandpaNight/GNMenuStyle.cpp` (149 lines)

**Read as the live context these files depend on:** `GNMenuWidget.h` (backdrop, type scale,
spacing, `GNMenuLayout`), `GNMenuWidget.cpp` (`MakeRowButtonStyle`, `ApplyAppearance`,
`SetVisualInput`, `AdvanceAppearance`, `NativeTick`, `AttachRow`, `BandsForPage`, `ApplyState`,
`ApplyReveal`, title-rule construction), `Tests/GNMenuButtonAnimTests.cpp`,
`Tests/GNMenuWidgetTests.cpp`, `Tests/GNMenuWidgetRenderTests.cpp`, `_staging/build/author_ui_style.py`.

**Engine authority read under `E:\fortnite\UE_5.9`:** `SlateColorBrush.h`,
`Slate/Private/Widgets/Input/SButton.cpp`, `SlateTypes.h` (FButtonStyle setters),
`Runtime/UMG/Public/Components/Button.h`, `Runtime/UMG/Private/Components/Button.cpp`,
`Runtime/UMG/Private/UserWidget.cpp`, `Core/Public/Math/Color.h`, `UMGCoreStyle.cpp`,
`DefaultStyleCache.cpp`.

**Method.** Static reading plus independent arithmetic (WCAG relative luminance re-derived in
Python from the sRGB transfer, not copied from the file's comments). No test or build was run, so
runtime claims below are marked as static conclusions; where a render exists it is named.

**Verdict summary**

| # | Severity | Finding |
|---|---|---|
| F1 | HIGH | The destructive band never reaches the row animation; `Anim.Band` is never set in production |
| F2 | HIGH | The refusal feature cannot fire, and its comment says it works today |
| F3 | MEDIUM | The entrance stagger is test-only; a second, different stagger runs the page |
| F4 | MEDIUM | The rule-contrast "retraction" is arithmetically impossible; 4.76:1 was correct |
| F5 | MEDIUM | The eyebrow measures 2.86:1 (below AA and below 3:1) and no test covers it |
| F6 | MEDIUM | `GNMenuButtonAnim.h` contains both a retracted contrast claim and its correction |
| F7 | MEDIUM | `FGNMenuStyle` is dead production code kept alive by a generator that would revert the rewrite |
| F8 | MEDIUM-LOW | `GNMenuStyle.h`'s evidence pointers for the live palette/style land on unrelated code |
| F9 | LOW-MEDIUM | The backdrop value exists three times; agreement is by comment only |
| F10 | LOW-MEDIUM | `FAppearance` has three fields no widget reads, and `Slab` feeds the WCAG test a phantom |
| F11 | LOW | Two button styles with divergent padding (18/8 vs 0/0) |
| F12 | LOW | The golden-ratio reciprocal is a second literal |
| F13 | LOW | Remaining pointer/test-name/comment-truth defects |

---

## F1 — HIGH — `EGNMenuRowBand::Destructive` is wired to spacing only; the bar and wash never turn red

**Evidence (re-read this session):**

- `GNMenuButtonAnim.h:408` — `EGNMenuButtonBand Band = EGNMenuButtonBand::Primary;` with the
  comment "Quit, Abandon Night. See EGNMenuButtonBand."
- `GNMenuButtonAnim.cpp:328` — `const bool bDestructive = (Anim.Band == EGNMenuButtonBand::Destructive);`
  is the only reader.
- The only writer of `Anim.Band` outside tests is `GNMenuButtonAnim.cpp:442`, inside
  `EvaluateSettled` — and `EvaluateSettled` has **zero production callers** (grep: only
  `Tests/GNMenuButtonAnimTests.cpp`).
- `GNMenuWidget.cpp:2922-2963` — `AttachRow(Row, Band)` uses `Band` for exactly two things:
  `SlotTopPaddingFor(Band)` at `:2951` and `RowBands.Add(Band)` at `:2961`. It never touches the
  row's animation state, and no `SetBand` exists (`GNMenuWidget.h:429` has `SetAnimPhase` right
  next to where it would be).
- `GNMenuWidget.cpp:2948-2950` states the design as shipped: "The padding IS the band."

**Failure scenario.** Quit, Abandon Night and the night-result Quit are banded
`EGNMenuRowBand::Destructive` (`GNMenuWidget.cpp:494-547`), but every shipped row evaluates with
`Band == Primary`, so `AccentDestructive` (`GNMenuButtonAnim.h:322`), `WashDestructive` (`:336`)
and `DestructiveRestWashAlpha` (`:214`) are never drawn. A player sees a destructive row that
differs from Play by an 8 px gap and nothing else. The render
`Research/evidence/w90_cold_launch_menu_over_park.png` shows Play / Settings / Quit with identical
grey slabs, which is consistent.

**Why the suite cannot catch it.** `GNMenuButtonAnimTests.cpp:71-86` sets the band by hand in its
`Settled()` helper; `GNMenuButtonAnimTests.cpp:589-649` proves a destructive row is
distinguishable — from a hand-built struct. The widget tests
(`GNMenuWidgetTests.cpp:1837-1976`) assert only the band *list* and the *gap*. No test reads
`Row->Anim.Band` after `AddRow(..., EGNMenuRowBand::Destructive)`.

**Remediation.** Add `SetBand(EGNMenuButtonBand)` (or extend `SetVisualInput`) and call it from
`AttachRow`, mapping `EGNMenuRowBand::Destructive -> EGNMenuButtonBand::Destructive` in one place.
Add a widget-level test that attaches a destructive row and asserts the evaluated accent hue
differs from a primary row's — the existing render/unit split would not notice a regression.

**Confidence:** high (call-graph is exhaustive; the only writers are tests).

---

## F2 — HIGH — the refusal animation is structurally unreachable, and the code asserts it runs today

**Evidence (re-read this session):**

- `GNMenuButtonAnim.cpp:145-156` arms the refusal on
  `const bool bRefusalNow = (!Anim.bEnabled) && Anim.bPressInput;` and the comment says:
  "This is why a refused row moves today without a line changed in any file this lane does not
  own."
- `bPressInput` is set true only by `UGNMenuRowWidget::HandlePressed` (`GNMenuWidget.cpp:2008`),
  bound to `UButton::OnPressed` (`:1922`).
- The refused rows' buttons are disabled: `GNMenuWidget.cpp:1933` `Button->SetIsEnabled(
  bRowSelectable)`, and `SetVisualInput` merges the same flag at `:1974`.
- `SButton::OnMouseButtonDown` requires `IsEnabled()` before it calls `OnPressed`
  (`SButton.cpp:351-355`); the keyboard handlers gate the same way (`:296`, `:326`).
  A disabled button therefore never emits the press that would arm the refusal.
- Even if it armed, `Look.ShakeOffsetPx` (`GNMenuButtonAnim.cpp:421`) is never read:
  `ApplyAppearance` (`GNMenuWidget.cpp:1948-1967`) reads only Accent / Wash / Label / Value. The
  only visible half would be the accent flash (`GNMenuButtonAnim.cpp:413-418`).
- `TriggerRefusal` has no production caller; `GNMenuUI`/`GNMenuSystem` never mention it.
- The suite's own "refused" coverage hand-feeds the impossible combination:
  `GNMenuWidgetTests.cpp:1186` and `:1292` call `SetVisualInput(..., bPress=true, bEnabled=false)`.

**Failure scenario.** A player selects a blocked settings row (the reason the refusal exists). The
button is disabled, so no press, no shake, no flash. Meanwhile anyone reading
`GNMenuButtonAnim.cpp:145-150` concludes the feature is wired and does not check. The header's own
comment at `GNMenuButtonAnim.h:395-397` ("a shake that restarts on every frame of a held button is
a vibration") describes a design that assumes the press is observable.

**Remediation (a real decision, not a patch).** Either:

1. keep the row Slate-enabled while it is blocked, let `HandleClicked` (which already early-returns
   for `!bRowSelectable` at `GNMenuWidget.cpp:2144`) call `TriggerRefusal` and/or a public
   `Refuse()` on the row, so the press lands and the row explains itself; or
2. delete the refusal from the animation system, its tests and its comments.

Keeping the current state is the one option that is not open: it is dead code whose comment claims
it is live.

**Confidence:** high on unreachability (exhaustive grep + engine gate); medium on which design was
intended — the file presents both.

---

## F3 — MEDIUM — the entrance stagger has never run; the page uses a different stagger

**Evidence (re-read this session):**

- `EntranceDelayFor` (`GNMenuButtonAnim.cpp:259-278`), `StaggerStep`
  (`GNMenuButtonAnim.h:137`), `MaxEntranceWindow` (`:167`) and the `EntranceCountdown` consumption
  (`GNMenuButtonAnim.cpp:186-199`) are exercised only by tests
  (`GNMenuButtonAnimTests.cpp:1234-1300`).
- Production never sets `EntranceDelay` or `EntranceCountdown` (grep: no writer outside tests), so
  every row's `Entrance` springs 0 -> 1 on its first tick with no delay.
- The page instead staggers with `RevealRowStagger = 0.035` (`GNMenuWidget.h:836`), consumed at
  `GNMenuWidget.cpp:3412`.

**Failure scenario.** Two entrance mechanisms for one gesture: 55 ms/item capped at 0.55 s in the
anim system (dead), 35 ms/item uncapped in the page (live). Someone tuning the stagger in
`GNMenuButtonAnim.h` — the obvious place, with the documented rationale — sees no change. If the
dead one is ever wired without deleting the other, rows stagger twice.

**Remediation.** One owner. If the page fade is the intended look, delete the row stagger and its
tests; if the row stagger is intended, feed `EntranceDelayFor(Rows.Num(), N)` from `AttachRow` and
remove `RevealRowStagger`. In either case the surviving mechanism needs a test that reads the
production wiring, not the anim struct in isolation.

**Confidence:** high.

---

## F4 — MEDIUM — the rule-contrast retraction retracts a correct number and asserts an impossible one

**Evidence (re-read this session):** `GNMenuStyle.h:162-173`.

It claims 4.76:1 "is not reproducible against any backdrop in this project", that against the old
opaque `#242830` the ratio is 1.73:1, and that against the live backdrop it is 12.18:1, and adopts
12.18:1 as the shipped figure (`:170-171`).

**Independent arithmetic (WCAG 2.x relative luminance on linear sRGB, sRGB transfer applied to the
bytes):**

| Pair | Luminance | Ratio |
|---|---|---|
| Rule `#8A93A0` | 0.28809 | — |
| old opaque backdrop `#242830` | 0.02106 | **4.758:1** |
| live backdrop `(0.02,0.02,0.03)` x 0.88 over black | 0.01824 | **4.955:1** |
| pure black | 0.0 | **6.762:1 — the maximum any backdrop can yield** |

The original 4.76:1 was right to two decimals against the backdrop the file actually returned.
12.18:1 cannot be produced by any backdrop: the floor of the denominator is 0.05, so a colour of
this luminance tops out at 6.76:1. 12.18 is consistent with a byte-domain luminance mistake
(0.57265 in bytes -> 12.45:1), and 1.73:1 is the double-linearisation error (decoding a value that
is already linear).

**Failure scenario.** The next person reads "12.18:1, four times the 3:1" and treats the rule as
having 4x headroom; it has 1.65x. Or they "fix" a correct figure elsewhere to agree with it. The
test that supposedly guards it (`GNMenuButtonAnimTests.cpp:1559-1572`) only asserts `>= 3.0`, so the
wrong number can never fail.

**Remediation.** Replace the block with the measured values above, name the two instrument errors,
and either assert the measured ratio within a tolerance or stop quoting a figure in the comment.
The same correction is needed in the test comment at `GNMenuButtonAnimTests.cpp:1559-1572`.

**Confidence:** high (re-derived twice, exact transfer functions).

---

## F5 — MEDIUM — the eyebrow is the one text element below WCAG AA, and it is untested

**Evidence (re-read this session):**

- `GNMenuButtonAnim.h:352` — `TitleRule = FLinearColor(0.640f, 0.145f, 0.120f, 0.55f)`.
- `GNMenuWidget.cpp:2539-2541` — the eyebrow is set to 13 px (`GNMenuWidget.h:181`) and tinted
  `Palette.TitleRule`.
- Marginal (2560x1440, composited over the live backdrop): linear
  `(0.3599, 0.0877, 0.0779)`, L = 0.14484, against backdrop L = 0.01824 -> **2.855:1**.
- Even at full opacity the same hue measures **4.373:1**, so alpha is not the only problem: the
  colour itself is darker than the 4.5:1 AA text floor at 13 px.
- Render: `Research/evidence/w90_cold_launch_menu_over_park.png` — the "1979" line is barely
  legible; the title above it measures 13.63:1.
- No test references the eyebrow colour: `GNMenuButtonAnimTests.cpp:453-512` and `:1369-1453`
  cover rows and the title; `GNMenuWidgetTests.cpp:1219-1227` covers the title only.

**Failure scenario.** The date/place line is authored to be read ("it must be readable and it must
not compete", `GNMenuWidget.h:179-181`), fails AA at 2.86:1, and a future palette change to fix it
would be unmeasured. Note the same file documents the identical failure mode for the accent bar and
"reports rather than dresses up" 1.77:1 (`GNMenuButtonAnim.h:169-177`) — but the eyebrow's 2.86:1 is
unreported, and the accent bar is explicitly decorative while the eyebrow is text.

**Remediation.** Give the eyebrow its own colour at >= 4.5:1 against the composited backdrop (a
lightened `TitleRule`, or `Palette.Label`), and add the assertion. If it is meant to be decorative,
that must be stated in the spec and the string reconsidered — 13 px text is not decorative.

**Confidence:** high (measured; render agrees).

---

## F6 — MEDIUM — `GNMenuButtonAnim.h` contains both the retracted accent claim and its correction

**Evidence (re-read this session):**

- `GNMenuButtonAnim.h:169-180`: "3:1 is in fact unreachable for this mark at ANY alpha, because
  Palette.Accent's own luminance only reaches 2.93:1 against Palette.Slab at full opacity", and the
  boundary work is delegated to "FGNMenuStyle::Rule, 4.76:1".
- `GNMenuButtonAnim.h:303-312` (same file, 130 lines later): the accent was "Brightened from
  (0.640, 0.145, 0.120): that value's own luminance reaches only 2.93:1 ... (0.720, 0.185, 0.145)
  reaches 3.39:1 at full opacity, so 3:1 IS reachable for this mark."

Recomputed: the old accent L = 0.2484 -> 2.929:1 against Slab (L = 0.05187); the shipped accent
L = 0.29585 -> 3.395:1. Both blocks quote a figure accurately — one quotes the accent that no
longer exists, and states as a present-tense fact ("is in fact unreachable") the opposite of the
shipped value.

**Failure scenario.** The stale block is the one a reader hits first, and it is the one that
justifies where boundary work lives. It also cross-references `FGNMenuStyle::Rule, 4.76:1`, which
`GNMenuStyle.h:162-173` calls unreproducible — so two lane files each cite the other for a contrast
claim and neither figure is trustworthy. This is the project's documented top failure mode ("a
figure in a comment is a figure nobody re-checks", `GNMenuStyle.h:168-169`), reproduced inside the
lane.

**Remediation.** Delete the stale block (the corrected one at `:303-312` supersedes it), and point
the boundary argument at the measured rule ratio from F4.

**Confidence:** high.

---

## F7 — MEDIUM — `FGNMenuStyle` is dead production code, and its generator would revert the rewrite

**Evidence (re-read this session):**

- `GNMenuStyle.h:7-12` states `FGNMenuStyle` has ZERO C++ consumers. Verified: every caller is in
  `Tests/GNMenuButtonAnimTests.cpp` (`:1492`, `:1507`, `:1518`, `:1544`, `:1551`, `:1570`, `:1582`);
  the only other mentions are comments (`GNMenuWidget.cpp:2455`, `GNMenuWidget.h:168-171`).
  `RuleBrush`, `ButtonStyle`, `ApplyToButton`, `ApplyToBorder`, `ApplyToText` have **zero** callers
  anywhere — not even tests.
- `GNMenuStyle.h:25-32` justifies keeping the file because "Deleting the file would break
  `_staging/build/author_ui_style.py`". But `emit_cpp` (`author_ui_style.py:604-641`) rewrites both
  files unconditionally (`open(path, "w")` at `:636`) with the **pre-rewrite template**: opaque
  `FromSRGB(0x24, 0x28, 0x30)` backdrop at `:480`, literal `RowFill`/`Text` at `:491-513`, and the
  deleted `FontSize`/`EGNMenuFontSize` API at `:469-470` and `:515-525`. The generated `.cpp`
  advertises itself: "Generated by ... edit the palette there, not here, then re-run with --emit"
  (`:614-616`). Following that instruction destroys every derived-palette fix this header exists to
  describe. There is no `--check`/refusal guard (compare the audio generator's guard added after the
  same class of defect, `AGENTS.md` section 4, Audio docs row).
- `GNMenuStyle.cpp:3-8` claims "NOT ONE COLOUR LITERAL APPEARS IN THIS FILE". It contains two:
  `:32` (backdrop) and `:41` (rule). `Rule()`'s `#8A93A0` appears in no palette.
- `GNMenuStyle.h:34-36` claims "There is exactly one set of numbers in the project, and this one is
  it." The live palette is `FGNMenuButtonPalette`; this struct restates one value (the backdrop) and
  derives the rest. The claim is rhetorical, not true.

**Failure scenario.** A future UI change runs the documented generator and silently reverts the
palette to the 2026-09-30 values, including the opaque backdrop and the literal row fills. At least
one test (`MenuStyleIsADerivationNotASecondPalette`) would go red — but the failure would present as
"the tests are wrong" while the generator's output looks authoritative.

**Remediation.** Delete `GNMenuStyle.{h,cpp}` and its emission from `author_ui_style.py` (or make
the generator refuse to overwrite, as the audio generator now does). Move the genuinely
load-bearing root-cause text (`GNMenuStyle.h:50-88`, the multiply-tint fact and the
`FSlateColorBrush(FColor)` warning) next to the live style factory at `GNMenuWidget.cpp:276-293`,
where the next person will actually read it. Drop the tests that measure the dead derivation.

**Confidence:** high.

---

## F8 — MEDIUM-LOW — `GNMenuStyle.h`'s evidence pointers for the live palette and style land on unrelated code

**Evidence (re-read this session):**

| Claim in `GNMenuStyle.h` | Cited | Actual content at the cited line |
|---|---|---|
| live palette is `FGNMenuButtonPalette` (`:14`) | `GNMenuButtonAnim.h:59` | the spring-vs-exponential rationale; the palette is at `:286-353` |
| row brushes (`:15`) | `GNMenuWidget.cpp:172-189` | `WindowModeText()`, a localisation switch |
| animated colours (`:15`) | `GNMenuWidget.cpp:1069-1088` | English-label comments and `GNMenuOptionEnglishLabel` |
| `FGNMenuTypeScale` (`:204`) | `GNMenuWidget.h:167` | the comment block above the struct; the struct is at `:177` (approximate, not false) |
| `Rule` test (`:171-172`, `:150-151`) | `NightWithGrandpa.Menu.ButtonAnim.*` | the tests are rooted `GrandpaNight.Menu.ButtonAnim.*` (`GNMenuButtonAnimTests.cpp:454`, `:1460`); the cited names do not exist |
| identifiers in the file (`:9`) | includes `EGNMenuFontSize` | deleted; `ApplyToText` (`:207`) takes no size |

The first three are the file's entire argument for existing ("the live palette is here, the live
style is there, therefore this file derives instead of owning"). A reader who checks them finds a
window-mode label table and an English-label table.

**Remediation.** If F7 is actioned, these disappear with the file. If the file is kept, correct the
pointers and the test roots.

**Confidence:** high on every line; the `GNMenuWidget.h:167` row is a nit, not a falsehood.

---

## F9 — LOW-MEDIUM — the backdrop value exists three times, and only a comment keeps them equal

**Evidence (re-read this session):**

- `GNMenuWidget.h:860` — `FLinearColor BackdropColor = FLinearColor(0.02f, 0.02f, 0.03f, 0.88f);`
  (the live one; the page reads it through `GetBackdropColor()`).
- `GNMenuStyle.cpp:32` — the same four numbers, restated.
- `Tests/GNMenuButtonAnimTests.cpp:504` — a third copy, used to decide the WCAG test's backdrop.
- `GNMenuStyle.h:143-153` acknowledges the duplication: "If the two ever diverge, the page is right
  and this function is a stale copy: fix it here, but believe the page."

**Failure scenario.** A change to the page backdrop (the only copy that paints) silently leaves the
style file and the test measuring the old colour. The tests then certify a screen that no longer
exists — the exact failure mode the project's render-gate section documents ("a passing assertion is
a claim about a field"). The test at `GNMenuWidgetTests.cpp:1219` already does the right thing (reads
`Widget->GetBackdropColor()`); the anim test does not.

**Remediation.** One constant: a non-UObject `GNMenuPalette::Backdrop` in the anim header, used by
`UGNMenuWidget`'s default initialiser, by `FGNMenuStyle::Backdrop`, and by the tests. Delete the
restatements.

**Confidence:** high.

---

## F10 — LOW-MEDIUM — `FAppearance` has three fields no widget reads, and `Slab` feeds the WCAG test a colour that is never painted

**Evidence (re-read this session):**

- `GNMenuButtonAnim.h:421-442` — the comment says "Six colours plus three scalars"; the struct has
  five colours (`Slab`, `Accent`, `Wash`, `Label`, `Value`) and two scalars (`Entrance`,
  `ShakeOffsetPx`).
- `ApplyAppearance` (`GNMenuWidget.cpp:1948-1967`) reads `Accent`, `Wash`, `Label`, `Value` only.
  `Slab`, `Entrance` and `ShakeOffsetPx` are computed every tick and never read in production.
- `GNMenuButtonAnim.cpp:344-352` admits it for `Slab`: "REFERENCE ONLY ... never reads this field.
  It is kept because it is the compositing base every contrast number in this file is measured
  against, and because removing it would break `NightWithGrandpa.Menu.Widget.RowPaletteMeetsWCAAG`."
- That test (`GNMenuWidgetTests.cpp:1197-1198`) measures `Look.Label` against `Look.Slab`. At rest
  `Look.Slab` is `Palette.Slab`, but under hover it is `Lerp(Slab, SlabHovered, 0.55 + breath*0.12)`
  (`GNMenuButtonAnim.cpp:350-352`) — a colour neither Slate nor the eye ever shows, because Slate
  paints exactly `Palette.SlabHovered` (`GNMenuWidget.cpp:279`). The test is measuring an
  interpolated field, with a moving breath term, as if it were the screen.
- `GNMenuButtonAnim.h:588-597` already names this defect and points at the test — "its hovered
  7.05:1 is a number about an unpainted field" — but the fix was to add
  `LabelContrastOnScreen`/`PaintedSlab` (`GNMenuButtonAnim.cpp:496-531`) beside it, not to repair
  the test. `PaintedSlab` exists three times: Slate's brushes
  (`GNMenuWidget.cpp:278-281`), `Private::PaintedSlab` (`GNMenuButtonAnim.cpp:496-512`), and a
  test-local copy (`GNMenuButtonAnimTests.cpp:102-115`).

**Failure scenario.** If the Slate brush set and `PaintedSlab` ever diverge (a new state gets a new
slab, or hover changes to a different brush), the tests keep passing against a colour that is not
painted. And a future `Slab`-consuming change would have to discover that the field is dead.

**Remediation.** Delete `Out.Slab` (and `Out.Entrance`, if no widget will apply it) from the
production output; change `RowPaletteMeetsWCAAG` to call `LabelContrastOnScreen` /
`ValueContrastOnScreen`; delete the duplicated `PaintedSlab` in the test file and export the
production one. The measured state of the shipped palette is fine — label vs `SlabHovered` is
5.42:1, disabled label vs `SlabDisabled` 5.88:1 — so this is removing a wrong instrument, not
chasing a failure.

**Confidence:** high that the fields are unread; high that the test measures an interpolant.

---

## F11 — LOW — two button styles with divergent padding in one project

**Evidence (re-read this session):**

- Live: `GNMenuWidget.cpp:276-293` — `MakeRowButtonStyle`, `SetNormalPadding(FMargin(0.0f))`,
  `SetPressedPadding(FMargin(0.0f))`; the row's padding lives on the inner slots (`:288-291`).
- Dead: `GNMenuStyle.cpp:87-109` — `ButtonStyle()`, same four brushes and white foregrounds, but
  `FMargin Pad(18.0f, 8.0f, 18.0f, 8.0f)` at `:105-107`, and it derives RowFill through the
  struct rather than taking the palette. Zero call sites.

**Failure scenario.** If `FGNMenuStyle::ButtonStyle` is ever wired (it is the "complete button
style, built from scratch" advertised at `GNMenuStyle.h:196-197`), rows gain 18/8 padding and the
layout constants in `GNMenuLayout` stop describing the screen.

**Remediation.** Delete with F7; if kept, it must call the same factory.

**Confidence:** high.

---

## F12 — LOW — the golden-ratio reciprocal is a second literal

**Evidence (re-read this session):**

- `GNMenuButtonAnim.h:130` — `inline constexpr double Golden = 1.6180339887498949;`
- `GNMenuWidget.cpp:307` — `FMath::Frac(static_cast<float>(Index) * 0.6180339887498949f);` — the
  reciprocal, hardcoded, in a file that includes the header.

**Failure scenario.** Changing `Golden` does not move the row phase; the two values drift silently,
which is precisely the "second source" class this project keeps paying for.

**Remediation.** `static_cast<float>(1.0 / GNMenuButtonAnim::Golden)`, defined once next to
`Golden` and used by `AnimPhaseForRow`.

**Confidence:** high.

---

## F13 — LOW — remaining pointer / test-name / comment-truth defects

Each is a claim with a file attached that a reader will not re-open. Re-read this session:

| Where | Claim | Reality |
|---|---|---|
| `GNMenuStyle.h:143`, `GNMenuStyle.cpp:23` | `BackdropColor` at `GNMenuWidget.h:716` | `:860` |
| `GNMenuButtonAnim.h:83-85` | the render test photographs `AdvanceAppearance(0.6f, 30)` | `GNMenuWidgetRenderTests.cpp:862` calls `AdvanceAppearance(0.5f, 30)` |
| `GNMenuButtonAnim.h:459-460` | `SmoothAlpha` called at `GNMenuWidget.cpp:2275`, `:2290` | `:3488`, `:3503` |
| `GNMenuButtonAnim.h:594-595` | the cross-lane contrast test at `GNMenuWidgetTests.cpp:1102-1103` | `:1197-1198` |
| `GNMenuButtonAnim.h:349` | slab painted from `GNMenuWidget.cpp:172-189` | `:276-293` |
| `GNMenuButtonAnimTests.cpp:25`, `:1376-1380` | same `:1102-1103` pointer | `:1197-1198` |
| `GNMenuWidget.cpp:1998-1999` | native tick at `UserWidget.cpp:2347-2361` | `:2388-2393` (claim true, pointer stale) |
| `GNMenuWidgetTests.cpp:1192-1193` | "every rate in the palette is under 0.25 s" | there are no rates in the palette; the channels are springs (omega 16-78) |
| `GNMenuButtonAnim.cpp:141-143` | "Time advances even on a zero step ... a paused frame still gets a monotone clock" | `Time += Max(0, Dt)` adds zero for `Dt = 0`; the property is "never goes backwards", not "advances" |
| `GNMenuWidget.h:168-171` | `FGNMenuStyle::FontSize (GNMenuStyle.h:90)`; "FGNMenuStyle's COLOURS are a different palette" | the size API was deleted (`GNMenuStyle.h:203-207`); the colours are derived from the palette (`:38-41`). Cross-file, reported not edited |

The last row is in a file this lane does not own; every other row is in a lane file or a test that
asserts against one.

**Remediation.** Mechanical, but worth one pass: this project's truth audit found that inherited
pointers, not wrong values, were the recurring defect (`AGENTS.md`, fourth truth pass).

---

## What was verified correct (and is not a finding)

- **Spring math.** `SpringStep` (`GNMenuButtonAnim.cpp:28-58`) is the closed form for zeta = 1,
  `y(t) = (y0 + (v0 + w*y0)t)e^(-wt)`, `y'(t) = (v0 - w(v0 + w*y0)t)e^(-wt)`. Re-derived by hand:
  exact for constant omega, so 1 x 0.5 s and 30 x (0.5/30) agree in value and velocity. Zero `dt`
  returns the current value; `Omega <= 0` snaps and zeroes velocity. No statics, no globals, no
  rand: given `(Anim, Palette, Dt)` the output is deterministic.
- **Frame-rate independence.** Direction is chosen per step by `OmegaToward`
  (`GNMenuButtonAnim.cpp:66-69`); the only divergence between one large step and many small ones is
  a reversal inside a single step, which is inherent to the model and not a defect.
- **Tick lifetime.** A native `UUserWidget` with no WidgetBlueprint does tick:
  `UserWidget.cpp:2388-2393` (`bCanTick |= !WidgetBPClass || ClassRequiresNativeTick()`), so
  `UGNMenuRowWidget::NativeTick` is live. Rows removed from the tree stop ticking; there is no
  timer, no latch that survives removal, and `RefusalAge`/`Time` are clamped or monotone.
- **Palette arithmetic.** Independently recomputed and consistent with the file where the file is
  current: accent at full alpha vs Slab 3.395:1; at rest 1.766:1; label vs all four slabs >= 5.4:1;
  disabled label vs disabled slab 5.88:1; title vs composited backdrop 13.63:1; destructive hover
  wash above its stated floor.
- **Slate API conformance.** `FSlateColorBrush(FLinearColor)` builds a flat `Image`/`NoImage` brush
  with the colour as `TintColor` (`SlateColorBrush.h:20-22`); the `FColor` overload does call
  `ReinterpretAsLinear()` (`:29-30`), so the file's warning at `GNMenuStyle.h:85-88` is right.
  `FButtonStyle` has all the setters used (`SlateTypes.h:527-580`); `UButton::SetStyle` is
  `Button.cpp:140-147`; `SButton::OnPaint` multiplies tints (`SButton.cpp:171-193`, `:188`), so
  white foregrounds in the row style are required and correct.
- **Style derivation (where it still derives).** `RowFill` maps to exactly
  `Slab/SlabHovered/SlabPressed/SlabDisabled` (`GNMenuStyle.cpp:44-55`); `Text` maps to
  `Title/Value/LabelDisabled/Label` (`:57-68`); `RuleThickness = 1.0f` matches the live
  `SetHeightOverride(1.0f)` (`GNMenuWidget.cpp:2491`); `ApplyToBorder`'s zero padding matches the
  live construction. `Backdrop()` equals `BackdropColor` today.
- **Reduced motion** is documented as an unwired Phase B item (`GNMenuButtonAnim.h:415-419`), and
  `Anim.bReducedMotion` has no production writer. That is a stated dependency, not a hidden defect —
  unlike F2, where the comment claims the feature is live.
- **Evaluate's refusal/priority ordering** is coherent (`Refused > Press > Focus > Hover > Rest`,
  `GNMenuButtonAnim.cpp:284-312`), and the flash is deliberately applied after the refused dimming
  (`:410-418`).
- **No UB found** in the lane: every field has a default, all alphas are clamped, no computed float
  is compared for equality, and no pointer is dereferenced without a null check in the row paths.

## Not verified (stated, not guessed)

- No build, test run or editor session (lane contract), so the suite's current pass/fail state
  against these files is not re-measured here; conclusions are static plus arithmetic plus engine
  source.
- Whether `EGNMenuRowBand` was *intended* to drive colour or only spacing is a design question. F1
  reports that the animation system's documented contract and the wiring disagree; it does not
  claim the spacing-only reading was never intended.
- The 2026-12-06 state of `Research/ui_style_assets_2026-09-30.md` was not audited; F7 only reports
  that it is cited as a reason to keep dead code.

---

Found 13 issue(s). Report: `E:\GNight\_staging\w99_review_RV15.md`
