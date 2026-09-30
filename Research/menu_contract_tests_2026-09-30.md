# Menu-contract tests — findings report

**Date:** 2026-09-30 · **Lane:** menu-contract tests · **Scope:** `_staging/build/menu_contract_spec_2026-09-30.md` (my
spec) + this file. Read-only w.r.t. `Source\`; no editor, no `UnrealEditor-Cmd`, no build, no C++ written.
**Companion:** `_staging\build\menu_contract_spec_2026-09-30.md` — the prescription. This file is what I
found, and the three things in it that were not in my brief.

---

## 1. What I was asked, and what I actually did

I was handed three defects that a render audit found and the test suite called green:

- **A** — the settings page's only row reads "Display Mode" and cannot be left.
- **B** — the value column does not exist; all 18 setting rows would render label-only.
- **C** — the test that missed it asserts something weaker than its own comment claims.

I re-derived every line in the brief from source before writing a word, because AGENTS.md §2.4 is
explicit that a citation inherited from a brief is a claim with a file attached, not evidence. **All
three defects confirmed. Three of the brief's numbers did not survive.** I also found **three further
defects the brief did not mention**, one of which is the same false-green species as C and is sitting
in the file whose job is to prevent it.

The engine source tree **is** present on this machine (`C:\Users\Ignat\UE5.8\UE_5.8\Engine`), so
engine-side claims are cited from source read this session rather than marked UNVERIFIED. This changed
the most important conclusion in the report — see §4.

---

## 2. Evidence that each defect is real

Full chain-by-chain derivation is in the spec §1.1, §2.1, §3.1. The load-bearing receipts:

| Defect | Receipt | Where |
|---|---|---|
| **A** — wrong label | The row's label is chosen by page, and a Settings row prints its *kind*: `GNMenuWidget.cpp:391` `GNMenuTextForSetting(SettingKind)`. The Back row is handed `EGNSettingKind::DisplayMode` at `:765`. | `GNMenuWidget.cpp:385-405`, `:765` |
| **A** — cannot leave | Dispatch is keyed on **page** (`:482`), so a Settings row never reaches `TriggerAction`; `GetDiscreteSettingRows()` contains `DisplayMode` (`GNMenuSystem.cpp:1137`), so the click calls `SelectSetting` (`:500`) and returns. The escape exists at `GNMenuSystem.cpp:528-537` and is unreachable. | `GNMenuWidget.cpp:482-503`, `GNMenuSystem.cpp:469-496`, `:528-537` |
| **B** — no value | `ValueText` is created only under a build-time page gate (`:339`). The tree is built before `Configure` runs, so the gate saw the default page. `GetBuiltWidgetCount` returning **4** for 1 row is the arithmetic admitting it: Title + PageBox + Button + Label, no fifth widget. | `GNMenuWidget.cpp:339`, `:747`, `:765`, `:842-855` |
| **B** — measured | `1 rows, 4 widgets` | `_staging\testrun_settings_render.log:3088` |
| **A + B** — measured | The PNG: title "Settings", one row, label `Display Mode`, right half empty, 1280×720 | `Saved\shots\gn_settings.png`, read this session |
| **C** | Comment claims Back is offered so the player can always get out; the assertion is `Rows >= 1` | `GNMenuWidgetRenderTests.cpp:299-302` |

---

## 3. Three numbers in the brief that are wrong

| Brief said | Measured | Source |
|---|---|---|
| "63-test suite" | **68** completed / 68 success / 0 fail | `_staging\testrun_pc.log` — 3 772 lines, 68 `Test Completed`, 68 `Result={Success}`, 0 fail. Second run: 67 (`testrun_playloop.log`). |
| `BackFromSettings()` at `GNMenuSystem.cpp:528-537` | body at **`GNMenuSystem.cpp:469-496`** | `528-537` is the `case EGNMenuAction::Back:` block in `TriggerAction` that *calls* it, at `:531`. |
| "all 18 settings rows" | **17** setting rows + 1 Back = 18 rows | 14 discrete (`GNMenuSystem.cpp:1131-1152`) + 3 scalar (`:1154-1162`). |

**On "63":** it is not invented — it traces to a **comment** in the render test's own header,
`GNMenuWidgetRenderTests.cpp:22` ("The project's 63-test suite runs with -nullrhi") and `:64`
("65 completed, 63 Success, 2 Fail"). So the project carries a stale suite size in a comment the way it
carries stale line numbers. Two of three numbers were pointers, and one of those pointed at a comment
rather than at a measurement. This is the pattern AGENTS.md §2.4 calls "a correct value inherited with
a stale pointer."

**On "18 rows":** the count is 18 rows *including* the Back row, so "all 18 settings rows would render
label-only" over-counts by one — the Back row is not a settings row. The real in-game blast radius of
B is 17 setting rows with no value, which is worse than the brief stated, not better.

---

## 4. ⛔ The finding that changes the fix: the prescribed patch is not sufficient

**This is the single most important thing in this report, and it contradicts the brief.**

The brief prescribes: *"MakeRow must not call EnsureTree, and each of AddRow / AddDiscreteRow / AddScalarRow
must call it AFTER Configure."* **That is necessary and not sufficient.** Two verified reasons:

**Reason 1 — in the game, the tree is already built before `Configure`.** The brief's premise is that
`MakeRow`'s `EnsureTree()` at `GNMenuWidget.cpp:747` is the early build. It is not, in game.
`UserWidget.cpp:2816` — inside `CreateInstanceInternal` — calls `NewWidget->Initialize();`, and
`UGNMenuRowWidget::Initialize()` calls `BuildTree()` at `GNMenuWidget.cpp:259`. So the first build
happens **inside the `CreateWidget` call at `:738`**, one line before the `EnsureTree` the brief is
about, and long before `Configure` at `:765`. The project's own comment at `:745-746` says so — "this is
the same self-heal CreateWidget would have done anyway" — the author knew, and the line was still there.

**Reason 2 — a second build cannot add the value.** `BuildTree` returns early at
`GNMenuWidget.cpp:290-293` whenever `WidgetTree->RootWidget != nullptr`. The existing
`bTreeBuilt = false` at `:249` clears the *first* guard (`:282`) and then hits the *second* one. So
`Configure` cannot be made to work by re-flagging alone; the existing tree has to be **torn down**.

**Why this matters more than a wrong fix.** In the **test** path `CreateWidget` returns null (the widget
is a bare `NewObject`, so `GetOwningPlayer()` is null — `UserWidget.cpp:1487-1490`) and `MakeRow` falls
through to `NewObject` at `:741`, where `WidgetTree` is genuinely null and a later build *does* work. So:

> **A lane that applies only the ordering move gets a green contract test and a still-broken game.**

That is the project's seventh instance of the family `GNMenuWidget.cpp:571-573` names — a no-op that
reports success — reproduced by the fix itself. It is why the spec requires the teardown in `Configure`
(§1.3) and why **T1 is written to drive the row through the game's construction order** (build first,
page second) rather than through today's symptom. T1 is the only test in the spec that fails on a
test-only fix.

**Bonus finding, free from the same trace:** `BuildTree`'s early-return at `:290` is *load-bearing
deference* — it is what lets a future WBP child win (`:587-592`). The teardown in `Configure` must call
`RemoveWidget` + null `RootWidget` explicitly rather than relaxing that guard, or it will break the
deference the comment describes.

---

## 5. Three further defects the brief did not mention

### 5.1 Defect C is three defects, and the worst is in the wrong file

The brief located C in `GNMenuWidgetRenderTests.cpp:302`. It is also in `GNMenuWidgetTests.cpp`, twice,
in the file whose header promises to be the menu's contract suite:

- **`GNMenuWidgetTests.cpp:215`** — the same `Rows >= 1` under the same claim. Same false green.
- **`GNMenuWidgetTests.cpp:193`** — the test is **named `SettingsRowsCarryValues`**, and its header at
  `:32-34` promises *"a settings row has a value widget and a menu row does not. A settings screen
  whose rows show no values is a list of labels that cannot be set."* **The body never checks a value
  widget.** It checks a row count and an action enum. A test named after the exact thing it does not
  check is worse than no test: it makes the gap *look* covered in a suite summary.
- **`GNMenuWidgetTests.cpp:218` — a guard that deletes the one assertion that matters.** The Back check
  is wrapped in `if (Rows.Num() >= 1 && Rows[Rows.Num()-1] != nullptr)`. If the settings page ever went
  **empty** — the catastrophic case, the "menu with no way out" this test was written to prevent — the
  condition is false, the assertion **never runs**, and the test reports green.

**That last one is a test that reports success about a menu that does not exist.** It is the same family
as the defect it was commissioned to catch, living in the defence against it. Spec §3 T4b.

### 5.2 The contract file binds a dangling reference — twice

`GNMenuWidgetTests.cpp:169` and `:214` both write:

```cpp
const TArray<UGNMenuRowWidget*>& Rows = Widget->GetRows();
```

`GetRows()` returns `const TArray<TObjectPtr<UGNMenuRowWidget>>&` (`GNMenuWidget.h:209`), and that
header documents the exact hazard at `:194-201` — the raw-pointer form "SILENTLY COPIES into a
temporary and then binds a const reference to it. The caller gets a dangling reference and reads freed
memory, which in practice reads as a row count that is occasionally one too small."

**The file's own header is the documentation for a bug living in the file.** T2's assertions read rows
through those two lines, so it should be fixed in the same edit. Not mine to touch — `Source\`. Spec §6.2.

### 5.3 A `CreateWidget` call on a null receiver on the test path

`GNMenuWidget.cpp:738` passes `GetOwningPlayer()`, which is null without a `PlayerContext`
(`UserWidget.cpp:1487-1490`). The `APlayerController` overload then evaluates
`OwnerPC.IsLocalPlayerController()` (`UserWidget.cpp:2736`) — on a null receiver — and that is
`IsPlayerController() && IsLocalController()` (`Controller.h:420-423`).

Today's tests demonstrably survive it (`testrun_settings_render.log:3088` shows a row was built), so
something in the path tolerates it. **I did not trace where, and I am not going to guess.** Flagged for
the fixing lane to confirm on first build; a `GetOwningPlayer() != nullptr` guard costs one line. Spec §6.1.

---

## 6. Honest assessment: which defects are headlessly testable

The brief asked me to say this plainly rather than produce a test that cannot run. Here it is.

| Defect | Headless? | With what |
|---|---|---|
| **B** — no value column | ✅ **Fully.** | T1. `NewObject` + `Configure` + `EnsureTree` + `GetBuiltWidgetCount` + `FindWidget("GNMenuRowValue")`. Pure object work: no world, no RHI. Proven runnable under `-nullrhi` — `testrun_nullrhi_final.log:3699-3701` shows `RowCarriesItsOwnAction` completing `Result={Success}` in that run. |
| **A (label)** | ✅ **Fully.** | T2. Reads the built `UTextBlock` out of the public `WidgetTree` (`UserWidget.h:1521/:1524`) by the name `BuildTree` gives it (`GNMenuWidget.cpp:318-319`). No world, no RHI. |
| **A (routing)** | ⚠ **Partly, and this is the honest limit.** | `HandleClicked` is `protected` (`GNMenuWidget.h:144-145`) and opens with `ResolveMenu()` → `GetWorld()->GetGameInstance()` (`GNMenuWidget.cpp:269-274`), which is null for a widget built outside a world. So **the click cannot be driven as this suite is built.** Three substitutes, ranked: **T3b** (needs a transient `UWorld` with `SetGameInstance`, plus a way to invoke a protected handler) is the only faithful one and **I did not run it — I make no claim that it compiles or passes**; attempt it once, and if it does not come up green, drop it and say so rather than iterating at the cost of T1/T2. **T3a** runs headlessly but **passes on today's code** — the subsystem half is already correct — so it is insurance against a future break, *not* coverage for A, and must be labelled that way. **T3c** is a brake on the latent hazard (the Back row carries a *live, selectable* `DisplayMode` kind, `GNMenuSystem.cpp:1137`), not a detector. |
| **C** | ✅ **Fully — and this is the whole point.** | T4a/T4b are assertion hygiene. No fixture, no world, no GPU. |

**One-line summary:** two of the three defects are fully and cheaply headless. The third's *observable*
half is headless; its *causal* half needs a world, and the closest honest substitute is a test that is
green today and must be reported as such rather than counted as coverage.

**One thing I deliberately did not specify as a fix:** making the hazard structurally impossible means
adding `EGNSettingKind::None` and threading it through `DescribeSetting`, `SelectSetting` and every
`switch` on the enum. `EGNSettingKind` has 14 members and no sentinel (`GNMenuSystem.h:194-223`). That
is a real change with a real blast radius, it is outside my two files, and the guard in §2 already
makes the hazard unreachable. I recommended a comment over the enum, and said so (spec §2.4) rather
than quietly expanding the scope.

---

## 7. What caught what — the complementarity argument, with numbers

| | caught | missed |
|---|---|---|
| **`testrun_pc.log` — 68 tests, 68 success, 0 fail** | nothing | **A, B, C** |
| **`testrun_settings_render.log` — 1 test, 1 success** (the run that produced the PNG) | nothing | **A, B, C** |
| **A human reading the PNG** | **A and B** | C |

The second row is worth dwelling on: the log that produced the broken screenshot ran **one** test and
it passed. `SettingsRenders` logged `1 rows, 4 widgets` and `921600 opaque (100.0%), 3107 light pixels`
(`:3088-3089`), then asserted three things — `Rows >= 1`, `Built > 0`, `White > 0` — and all three are
satisfied by a page that is 100% backdrop with one wrong word on it. **It had the number that proves
defect B and asserted around it.** `4` is not a passing widget count for a settings page; the arithmetic
admits no other reading. The information was *in the log* and the assertions did not look at it.

**Why a contract test finds A and B without a GPU.** Both are decidable in memory, before a pixel
exists. **A** is a data defect — a label derived from the wrong enum, provable by string comparison
against `GNMenuTextForAction(Back)` on an object that exists the moment `BuildTree` returns. **B** is a
structural defect — a null child in a `WidgetTree`, provable by `FindWidget`, and already provable by
the count the test itself printed. Neither needs rasterisation.

**Why they are complementary, not redundant — three disjoint classes, each with a case on record here:**

1. **A render sees pixels; it cannot see dispatch.** A wrong dispatch leaves identical pixels. Today's
   click both **silently changes the player's display mode** and **fails to leave the page** — a
   soft-lock plus a data write, on a screen that looks exactly as broken as it did before you clicked.
   A still frame cannot distinguish "clicked and nothing happened" from "never clicked."
2. **A contract test sees fields; it cannot see the screen.** `gn_calib_screen.png` is the proof in this
   project: it renders, it is functional, and its only two defects — an illegible light-grey tick strip
   and title text clipped at the left viewport edge — are invisible to every assertion in the suite and
   obvious in one `read`.
3. **Neither can see the game.** §4 is the proof: a contract test that constructs rows the *test* way
   goes green under a fix that leaves the *game* broken, because the game builds them through
   `CreateWidget` → `Initialize` → `BuildTree`. T1 is written to close exactly this gap.

> *A passing assertion is a claim about a field. A render is the only claim about the screen. And only a
> test that reproduces the production construction order is a claim about the game.* All three are
> needed; no two substitute for each other.

---

## 8. Four asks for the orchestrator

1. **⛔ Do not split this across two lanes.** Every file involved — `GNMenuWidget.cpp` (fixes 1 and 2)
   and both test files (T1-T4) — is under `Source\`, which the other lane owns. A "fix lane" and a
   "test lane" on this defect collide by construction, which is the failure AGENTS.md §2.1 rule 4
   records from a previous wave. **One lane must do spec §1, §2 and §3 together.**
2. **The fix is bigger than two lines, and the reason is not a style opinion.** The lane must implement
   the `Configure` teardown (spec §1.3), not just reorder `MakeRow`. The receipt that it did: **T1 fails
   on the pre-fix tree and passes on the post-fix tree.** A green T1 on a tree where the only change was
   reordering is the signal that the teardown was skipped.
3. **Two pre-existing tests must be replaced, not supplemented** — `GNMenuWidgetRenderTests.cpp:302` and
   the body of `GNMenuWidgetTests.cpp:193-225`, including deleting the vacuous guard at `:218`. Adding
   new assertions beside the weak ones leaves the suite reporting coverage it does not have.
4. **Three read-only findings are routed, not fixed by me:** §5.2 (dangling reference at `:169`/`:214` —
   same edit, because T2 reads through it), §5.3 (null `CreateWidget` receiver), §6.3 below.

### 8.1 One observation with an undetermined cause — §6.3 of the spec

Sampled from `Saved\shots\gn_settings.png` this session: the row interior is `#A1A1AB`, while
`GNMenuWidget.cpp:309` specifies `FLinearColor(0.10, 0.11, 0.13)` — about `#595D64` through the
renderer's gamma. The **backdrop matches exactly**: `:612`'s `(0.02, 0.02, 0.03)` at alpha `0.88` over a
white clear gives `0.02·0.88 + 0.12 = 0.1376 → sRGB 0.407 → 104 = 0x68`, which is the sampled `#686872`.
So the backdrop tint is landing and the button style is not.

**I am not naming a cause.** I could not separate read-only between (a) the test's
`FWidgetRenderer` path not honouring per-instance `UButton` styles, and (b) a real styling defect that
ships. It matters because `GNMenuWidget.cpp:304-307` records that the *first* screenshot of this screen
showed light-grey slabs and that the dark style was the fix — and the current PNG still shows a light
slab. **If the game is also light grey, `SetStyle` is not reaching Slate and that outranks all three
defects in my brief.** Route to the render/art lane: open the editor on this page and look.

---

## 9. Files I own and wrote

| File | What |
|---|---|
| `_staging\build\menu_contract_spec_2026-09-30.md` | The prescription: two fixes with exact before/after and line citations, the action-vs-page precedence argument, seven tests with the value each produces on today's code, and the complementarity argument. |
| `Research\menu_contract_tests_2026-09-30.md` | This report. |

**Not touched:** everything under `Source\`, `Config\`, and every other document. **Not run:** the
editor, `UnrealEditor-Cmd`, UBT. Every measurement quoted here comes from a command run in this session
against a file on disk, a source file, or the PNG.
