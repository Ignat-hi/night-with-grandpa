# w89 — the controls legend (2026-11-04)

**The complaint, in two halves.** The owner's playtest note was *"где геймплей? и почему
зайти в парк нельзя?"*. The second half was answered by w77 (the park is enterable — spawn in
the doorway, gate court cleared, `Research/w77_gate_court_2026-11-03.md`) and the first by w81
(a clock and one objective line, `Research/w81_hud_2026-11-03.md`). What neither answered is the
part a player says out loud second: **the park is open, the night has started, and nothing on
any screen says that `Ctrl` listens, `Q` peeks or `C` crouches.** Nine verbs were bound in C++
and named in no UI at all. This lane ships that screen.

---

## 1. What shipped

A **controls legend on the Settings page**: a heading and nine lines, one per bound verb.

```
Управление
W A S D / стрелки  —  идти
мышь               —  смотреть
F                  —  фонарь
Ctrl               —  слушать
C                  —  присесть
Shift              —  бежать
Q                  —  выглянуть
Space              —  прыгнуть
Esc                —  меню
```

Rendered frame: `Research/evidence/w89d_settings_legend_ru.png`.

**⛔ Spec deviation, stated rather than hidden.** `Research/UI_SPEC.md` §7 asks for this on a
"Controls **tab**". **This menu has no tab mechanism**: one page, one `UScrollBox`, no tab
container, no page-within-a-page. Building one would be a second navigation model on top of the
row list, and the row list is what the keyboard path, the focus code and every settings test are
written against. So the legend is a **section of the Settings page** — the reachable honest form
of the same content. That is the deviation; nothing else about §7's intent is dropped.

---

## 2. The one decision that matters: the legend is not written in the widget

A help screen is the classic place for a second copy of a fact that already exists, and a second
copy is a copy that goes stale silently. The keys live in
`Source/GrandpaNight/Character/GNCharacter.cpp:250-306` (the `MapMoveKey` lambda and eight
`IMC->MapKey` calls). So the table is defined **twenty lines under them**, in the same file:

| What | Where |
|---|---|
| The table | `GNCharacter.cpp:311` `AGNCharacter::ControlLegend()` |
| Row builder (caps, Russian caps or `nullptr`, both verbs, `FKey`s) | `GNCharacter.cpp:335-346` |
| The nine rows | `GNCharacter.cpp:349-361` |
| The struct (file scope, above the `UCLASS`, like `EGNBatteryBand`) | `GNCharacter.h:84-97` |
| The accessor | `GNCharacter.h:206` |

and `NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings`
(`Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp:4204`) walks the mapping context the
constructor **actually built** (`GetDefault<AGNCharacter>()->DefaultMappingContext->GetMappings()`)
and compares it to `MappedKeys` in **both directions**:

- every key of every one of the nine `UInputAction`s is claimed by some legend line, and
- every key the legend claims is really bound.

A rebind, a new action, or a deleted legend line each turn that test red. It is the difference
between a help screen and a plausible-looking help screen.

**Load-bearing revert, measured.** Deleting the `Q` line alone
(`Add(TEXT("Q"), nullptr, TEXT("выглянуть"), …)` commented out), rebuilt, suite re-run:

```
_staging/testrun_w89_revert_nullrhi_nullrhi.log
  verdict : 255 (Success 253 + Fail 2)      <- one extra red, and it is the right one
  :6256   Error: Expected 'GNIA_Peek is bound to Q, and the legend names that key' to be true.
          [E:\GNight\Source\GrandpaNight\Tests\GNMenuWidgetTests.cpp(4279)]
```

Restored and re-run: **255 / 254 / 1** (`_staging/testrun_w89_restored_nullrhi_nullrhi.log`).
A test that cannot fail on the old code is not a test; this one names the missing verb.

---

## 3. Why text blocks and not rows

The obvious implementation is nine more `UGNMenuRowWidget`s with `bRowSelectable = false`. It was
rejected for a reason that is not taste: **a row is a button**. It carries a value column, a
click, a hover wash and a focus stop. A non-selectable row would put nine keyboard focus stops on
nine paragraphs — the arrow keys would walk through the help text — and it would change the
settings page's row count, which every settings test pins (`NonModelRows = 2`, i.e. calibration
then `Back`).

So the legend is two `UTextBlock`s in `PageBox`: a heading at `TypeScale().Row` (21 px, label
colour) and one block at `TypeScale().Value` (18 px, value colour) holding all nine lines.
Consequences, all intended:

- **no new focus stops** — navigation skips non-rows by construction;
- **no change to the row count** — the packaged log says `rows=24` before this change and
  `rows=24` after (`_staging/w73_packaged_run.log:1881` vs the w89 log `:1882`);
- **the height arithmetic had to grow a term** — see §4.

`Back` stays the last row, which is what makes the page leaveable.

---

## 4. `GetContentHeight` now counts a thing that is not a row

`GetContentHeight()` is the page's own layout policy (`GNMenuWidget.cpp:3386`), and it computed
`PageContentHeight(Rows.Num(), …)`. A text block is invisible to that: no row, no band, no slot
padding. Left alone, the one function whose job is the honest page height would have
under-reported the settings page by the whole block.

So the legend contributes its own term, and the *same* expression is used by the widget and by
the test (`GNMenuWidgetTests.cpp:4449`), so the two cannot disagree:

```
LegendLineHeight() = 24 px   (18 px face + 6 px leading, on the 4 px module)
legend height      = 4 * GroupGap (8) = 32   above the heading
                   + 10 lines * 24    = 240
                   + 16                    (8 under the heading, 8 under the block)
                   = 288 px
```

Measured by the product's own render test in the RHI population:

```
_staging/testrun_w89d_rhi_rhi.log
  :7241  settings page content: 1436 px for 24 rows in a 1280x720 frame. It EXCEEDS the frame,
         which is what the scroll box is for …
```

1436 − 288 = **1148 px of rows**, i.e. the block is counted exactly once and nothing else moved.

**A defect this lane found in its own first frame.** The first version used
`SlotTopPaddingFor(Secondary) * 4` for the gap above the heading. `Secondary` is `RowGap = 2`, so
the "section break" was **8 px** and the shipped frame put «Управление» close enough under
«Калибровка нитс» to read as part of that row. Fixed to `Spacing().GroupGap * 4` = 32 px — the
same unit the destructive band uses to say "this row is not like the others", multiplied because
a section is the bigger claim. This is §4.1 of AGENTS.md doing its job: an assertion cannot see
that two things are 8 px apart.

---

## 5. The second defect the frame found: English words on a Russian page

The first packaged frame (`Research/evidence/w89_settings_legend_before_ru.png`) read:

```
Управление
W A S D / arrows  —  идти
mouse             —  смотреть
```

Two English words in an otherwise translated screen. The menu is RU/EN
(`GNMenuTextForAction(…, EGNMenuLanguage)`), and the key caps are language-neutral — `F` is `F` —
but `arrows` and `mouse` are **words**, and they were left untranslated because the first version
stored one label per row.

Fix: `FGNControlLegendRow::KeysRu`, empty for every row whose label is a key cap and filled only
where the label is a word (`GNCharacter.h:88-92`). The widget prints `KeysRu` when the menu is
Russian and it is non-empty, `Keys` otherwise (`GNMenuWidget.cpp:2736`). The test asserts that
where `KeysRu` exists it differs from `Keys` and is written in Cyrillic
(`GNMenuWidgetTests.cpp:4326-4342`) — a field filled in twice would look fixed and not be.

Re-shot: `Research/evidence/w89d_settings_legend_ru.png` — «W A S D / стрелки», «мышь».

---

## 6. Verification

| Gate | Result | Receipt |
|---|---|---|
| Build, 3 targets | **`EXITCODE=0 Result: Succeeded`** ×3, `ALL BUILDS OK` | `_staging/w63_build_run.log` (w89d, 18:59–19:01) |
| Suite, `-nullrhi` | **255 found / 254 Success / 1 Fail / MISSING 0** | `_staging/testrun_w89d_nullrhi_nullrhi.log` |
| Suite, RHI | **262 / 261 / 1 / MISSING 0**, render 9 | `_staging/testrun_w89d_rhi_rhi.log` |
| The one red, both populations | `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` — **deliberate, pre-existing** | same logs |
| Load-bearing revert | 253 / **2**, extra red names the missing `Q` line | `_staging/testrun_w89_revert_nullrhi_nullrhi.log:6256` |
| Cooks | `DEV_EXIT=0`, `SHIP_EXIT=0`, `ALL COOKS OK` | `_staging/w63_cook.ps1` output, 19:01–19:03 |
| Archive = built binary | Dev `DAE4ECAF55B044ED…` 360 374 272 B / Ship `846B4E0E70D463C3…` 180 867 072 B — **identical=True** on both | `Get-FileHash` on both pairs, re-run against the w89d binaries |

Baseline before this lane: **252 / 251 / 1** (nullrhi). Three tests were added, so 255 is the
expected count and nothing regressed.

### 6.1 The packaged render gate — three questions, three frames

**1. Does it render?** `Research/evidence/w89d_settings_legend_ru.png` — heading, nine lines,
`Back` below, scrollbar at the right. The page was reached by **real mouse clicks** in a packaged
Development build (`_staging/w73_back_fix_proof.ps1 -Phase 1`, 1920×1080 client), and the wheel
scrolled it to the bottom.

**2. Can the player leave it?** Clicked «Назад» at client y=1017:

```
log: ... menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом' rows=3
     ... menu state=MainMenu paused=1 origin=MainMenu
     menu world paused=0 lines: 0
VERDICT: BACK RETURNS TO THE MAIN MENU - state=MainMenu, widget visible, still paused.
```

The zero is the negative control: "started the night" is what the pre-`w73` defect looked like.
Frame: `Research/evidence/w89d_back_returns_mainmenu.png`. **The w73 fix does not regress with a
taller page.**

**3. Can the player read it?** Native-vision read of the PNG: every line legible against the
backdrop, the heading distinguishable from the row above it (the 32 px gap of §4), no clipping at
either edge, `Back` fully on screen. The body is the value-column blue
(`FGNMenuButtonPalette::Value`), the same "data beside a name" colour the settings rows use.

**And the menu still works afterwards** — clicked «Играть» at y=225:
`menu play RESUMED a night already in progress (no level travel)` → `menu state=Closed paused=0`,
frame `Research/evidence/w89d_play_resumes_night.png` shows the park at **00:03** with the w81
clock running. A legend that soft-locked the page would have shown here.

---

## 7. What this does NOT prove

- **The legend is not on the HUD.** It is on Settings, which the player reaches with `Esc`. A
  first-time player who never opens the menu still learns nothing — the objective line says what
  to do, not which keys do it. A first-run "press `F` for the flashlight" beat is a design
  decision nobody has taken.
- **No rebind screen.** The legend reflects the compiled bindings; there is no in-game remap, so
  it cannot go stale *for a player*, only for a developer — which the test covers.
- **No gamepad labels.** Nine actions are keyboard+mouse only. If a pad is ever bound, this
  screen is a keyboard screen and would need a second column.
- **Nothing about legibility is asserted.** The three questions of §6.1 are answered by looking at
  a PNG. `ContentHeightFitsTheFrame`-style arithmetic is in place for the height; contrast, line
  spacing and clipping are eyes-only.
- **The amber clock** (05:00+) is still unit-tested only — an input-free night is caught at
  ~143 s, so the clock never reaches hour 5 in a packaged run.

---

## 8. Files

| File | Change |
|---|---|
| `Source/GrandpaNight/Character/GNCharacter.h` | `#include "InputCoreTypes.h"`; file-scope `FGNControlLegendRow` (with `KeysRu`); `static … ControlLegend()` |
| `Source/GrandpaNight/Character/GNCharacter.cpp` | the nine-row table, 20 lines under the `MapKey` calls |
| `Source/GrandpaNight/GNMenuWidget.h` | `GNMenuLayout::LegendLineHeight()`; `AddControlsLegendSection()`; `GetControlsLegendBody()` / `GetControlsLegendLineCount()`; `ControlsLegendBody` / `ControlsLegendLineCount` |
| `Source/GrandpaNight/GNMenuWidget.cpp` | `LegendLineHeight()` (24 px); the section (heading + block); `GetContentHeight()` counts it; include `Character/GNCharacter.h` |
| `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` | three tests: legend-vs-bindings, bilingual/no-numerals, and the page carrying it |
| `Research/evidence/w89_settings_legend_before_ru.png` | **the defect frame** — "arrows", "mouse" on a Russian page, and the 8 px gap |
| `Research/evidence/w89d_settings_legend_ru.png` | the shipped legend |
| `Research/evidence/w89d_back_returns_mainmenu.png` | Back still returns to the main menu |
| `Research/evidence/w89d_play_resumes_night.png` | the menu still starts the night (clock 00:03) |
