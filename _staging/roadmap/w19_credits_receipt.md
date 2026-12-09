# w19 credits-ui — receipt

Lane: `credits-ui` (source-only; no build, no editor, no MCP, no commit).
Date: 2026-12-09. Branch `main`, working tree (other lanes' edits present, untouched).

Job: P1-3 remainder — "credits screen or explicit skip still owed" (`docs/ROADMAP.md:394`).

## 1. What was built

A **Credits page** reachable from a row on the main menu, plus a Back row, in the existing
one-page / one-scroll-box menu. It is a SCREEN (`EGNMenuScreen::Credits`), a PAGE
(`EGNMenuPage::Credits`) and an ACTION (`EGNMenuAction::Credits`), following the
Settings/Controls pattern rather than a tab or a second widget class.

Files touched (all owned):

- `Source/GrandpaNight/GNMenuSystem.h` / `.cpp`
- `Source/GrandpaNight/GNMenuWidget.h` / `.cpp`
- `Source/GrandpaNight/Tests/GNMenuWidgetTests.cpp` (existing tests updated: 3 main-menu row
  counts + the band table; new tests appended)
- this receipt

## 2. The credits table — every line and the register row it traces to

`GNMenuCreditLines()` (`GNMenuWidget.cpp`, declaration `GNMenuWidget.h`) is the ONE table the
page renders and the ONE table the test compares the render to. Each entry is
`{ TextEn, TextRu, RegisterRow }`; the slug is unique across the table and is asserted
non-empty, so a line with no provenance fails the suite.

| # | slug | English | Russian | Register row / citation |
|---|---|---|---|---|
| 1 | `engine-ue59` | Unreal Engine 5.9 — Epic Games | Unreal Engine 5.9 — Epic Games | `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"`; `AGENTS.md` §1 engine row |
| 2 | `ambientcg-cc0` | Surfaces — ambientCG (CC0 1.0) | Текстуры — ambientCG (CC0 1.0) | `docs/topic/licensing-and-provenance.md` §1 ambientCG row; §6.1 shipped-tree verdict |
| 3 | `polyhaven-cc0` | Models and environment — Poly Haven (CC0 1.0) | Модели и окружение — Poly Haven (CC0 1.0) | same file, §1 Poly Haven row; §6.1 |
| 4 | `acestep-mit` | Music — ACE-Step 1.5 (MIT licence) | Музыка — ACE-Step 1.5 (лицензия MIT) | same file, §1 "12 music cues | ACE-Step 1.5 (MIT)" row |
| 5 | `own-sfx` | Sound effects — created for this game | Звуковые эффекты — созданы для этой игры | same file, §6.1 ("own/generated work (49 SFX …)") |
| 6 | `own-meshes` | Character, props and levels — original work | Персонаж, реквизит и уровни — оригинальная работа | same file, §1 Grandpa + hero-props rows; §6.1 ("Blender-authored meshes") |
| 7 | `voxcpm2-voice` | Voice — synthesised with VoxCPM2 | Голос — синтезирован в VoxCPM2 | same file, §1 "44 voice lines — VoxCPM2" row; §6.1 "VoxCPM2 voice pending its own row" |
| 8 | `antag-ai-face` | Grandpa's face — AI-generated image | Лицо Деда — изображение, созданное ИИ | same file, §4; owner ruling #4, 2026-12-08 (`_staging/roadmap/owner_rulings_2026-12-08.md`) |
| 9 | `no-store-content` | No asset-store content is included | Контент из магазинов ассетов не используется | same file, §6.1 verdict: "0 Fab assets, 0 third-party-seller assets, 0 attribution obligations, 0 DO-NOT-SHIP" |

Heading of the section: `Acknowledgements` / «Благодарности». Page title: `Credits` / «Титры»
(the word GDD §10/§11 uses for the finale's roll: `GDD.md:208`, `GDD.md:227`).

**Wording is a proposal for the owner.** No credit wording is specified anywhere in `GDD.md`
(§10 and §11 name "Титры" and stop), so every string above is written from the measured
register and is flagged here as a proposal, not as an owner-authored fact. Two choices the
owner may want to change without touching a test:

1. **The engine line.** Crediting Epic is customary, not required by the UE EULA. Removing it
   means deleting row 1 (and the test's pinned line count moves by one, deliberately — see §4).
2. **The VoxCPM2 line names the tool but claims no licence.** The 44 voice lines are
   **licence-UNVERIFIED** (`licensing-and-provenance.md:18-24`): the `coqui/XTTS-v2` CPML
   verdict does not apply to VoxCPM2, and the real VoxCPM2 licence has not been read. A credits
   line is not the place to resolve that; the distribution decision is the owner's, recorded
   there as "re-verify before distributing". This receipt repeats it so the credits screen
   cannot be mistaken for a licence clearance.

No author, studio, "special thanks", publisher or personal name is invented. The docs contain
none, and inventing one would be the single false string in a tree measured as
`0 third-party-seller assets, 0 attribution obligations` (§6.1).

## 3. Design constraints honoured

- **Text BLOCK, not rows.** `AddCreditsSection()` follows `AddControlsLegendSection()`
  (`GNMenuWidget.cpp`): `<heading TextBlock><body TextBlock>` children of `PageBox`, neither of
  them a focus stop. The page's row count is **1** (Back) and the test asserts it, so a
  block-as-rows regression turns the page into two focus stops and goes red.
- **One metric.** The section's whole height is `GNMenuLayout::TextSectionHeight(lineCount)`
  — the same single owner the legend and the objective use; `GetContentHeight()` adds it and
  the test compares.
- **Bilingual** through the same `GNMenuLocPrivate::Translate` / `EGNMenuLanguage` mechanism as
  every other string, plus the widget's `ResolveLanguage()`.
- **Leaveable, with the destination asserted.** `BackFromCredits()` calls `OpenMainMenu()` —
  **not** `CloseMenu()` — because the front end is layered over the running night and a close
  unpauses into it (the measured w72 defect, `Research/w73_settings_back_fix_2026-11-01.md`).
  The test asserts `EGNMenuScreen::MainMenu`, not `!= Credits`.
- **Escape policy updated in one place.** `ToggleMenuFromEscape` gains a `Credits` arm →
  `BackFromCredits()`, logged; the header's policy list states it.

## 4. Verification (to be filled by the gate lane — this lane runs no build)

`UNVERIFIED` at hand-off: this lane may not compile, open the editor or run the suite. The
claims below are source claims, checkable by grepping the diff.

- **Suite delta: +3 tests** (`CreditsPageIsReachableFromTheMainMenu`, `CreditsPageIsBilingual`,
  `CreditsComeFromTheProvenanceRegister`). Nothing was removed.
- Test edits forced by the product change (the main menu now has **four** rows:
  Play / Open Settings / Credits / Quit), not by a preference:
  - `MainAndPausePagesHaveTheirRows` — 3 → 4 on the main menu (twice).
  - `RowCarriesItsOwnAction` — "the main menu is still four rows".
  - `SelectionStartsOnAPrimaryRow` — the wrap walk went from 3 steps to 4 (0→1→2→3→wrap 0,
    and back 0→3→2→1); the comment's "leaves the selection on row 1" still holds.
  - `PagesGroupTheDestructiveRow` — `Bands[5]`, count 4, `Bands[3]` Destructive, plus a new
    assertion that `Bands[2]` (Credits) is Secondary, and that the Credits page declares one
    band.
  - The file's header index comment: "main menu is 3 rows" → 4.

### ✅ FORMER EXPECTED REDS — RESOLVED 2026-12-10 (the lead bounded this lane to that file)

`Source/GrandpaNight/Tests/GNMenuWidgetRenderTests.cpp` was **outside this lane's original
brief** (which owned `GNMenuSystem.*`, `GNMenuWidget.*`, `GNCreditsWidget.*` if needed,
`Tests/GNMenuWidgetTests.cpp` and this receipt), so the two row-count reds were someone
else's until the lead extended this lane to the file on 2026-12-10. Both are now fixed here.
The test is **`NightWithGrandpa.Menu.Widget.RendersPixels`** (`FGNMenuWidgetRendersPixels`,
`:475-476`).

- `:943-944` `TestEqual("and all four of them are built and opaque at capture time",
  Widget->GetRows().Num(), 4)` — was `3`, message "all three". The literal follows the
  product change; nothing was relaxed.
- `:954` `TestEqual("every row has finished arriving, so none is a transparent line",
  ArrivedRows, 4)` — was `3`.
- `:907` heading "THE MAIN MENU'S FOUR ROWS FIT" — was "THREE ROWS". The quoted historical
  assertion at `:912-913` and the prose at `:915` stay unchanged behind "This used to be:".
- `:1509-1520` the "A three-row page" comment now states the four-row menu and pins the
  arithmetic (fixed 2026-12-09): title block 139 px + four 43 px rows + 12 px of band gaps =
  323 px against a 720 px frame.

Unaffected and still passing: the fit assertion at `:933-935` (dynamic `ContentHeight <=
DrawH`, no literal); the pause-page checks at `:1612` and `:1616-1617` (the pause page is
still three rows). The accent probe inside `RendersPixels` — the INSTRUMENT diagnosed in
`_staging/roadmap/render_fail_diagnosis.md` — was not edited.

## 5. Sabotage recipes (one line each; NOT executed — no build in this lane)

See the test file's appended comments. Summary:

| Test | Sabotage | Expected |
|---|---|---|
| `CreditsPageIsReachableFromTheMainMenu` | delete the `AddRow(EGNMenuAction::Credits, …)` line | red: the main menu's row 3 is not Credits / screen stays MainMenu after the click |
| `CreditsPageIsReachableFromTheMainMenu` | `BackFromCredits` → `CloseMenu()` | red: destination is `Closed`, not `MainMenu` |
| `CreditsPageIsBilingual` | render `TextEn` under the Russian override (drop the `bRussian` select) | red: the RU body equals the EN body |
| `CreditsComeFromTheProvenanceRegister` | add a table line with `NAME_None` as its slug | red: "credit line N names the register row it derives from" |
| `CreditsComeFromTheProvenanceRegister` | build the body from a hand-typed literal instead of `GNMenuCreditLines()` | red: the rendered line no longer equals the table's line |
| `CreditsComeFromTheProvenanceRegister` | add a dummy `AddRow` on the Credits page | red: "the credits page has exactly one row" |
| `CreditsPageIsBilingual` | revert the page-title arm to return the raw enum name for both languages | red: the Russian title equals the English one |

## 6. Open items for the owner

1. Wording sign-off (§2) — flagged as a proposal.
2. The VoxCPM2 licence remains unread; the credits line credits the tool, not a licence.
3. A render gate (native `Read` of a credits-page capture) is still owed — this lane has no
   editor. The layout arithmetic says the page fits (see §4), but arithmetic is not a picture,
   and `AGENTS.md` §4.1's rule is that a feature is not done until both exist.
