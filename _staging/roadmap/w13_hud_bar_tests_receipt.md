# w13 — HUD stamina-bar test coverage

**Lane:** w13, EDIT-ONLY. Date 2026-12-07. No UBT build, no editor, no suite run, no
`Config/`/`Content/` edits, no git commit/push.
**File edited (the only one):** `E:\GNight\Source\GrandpaNight\Tests\GNHudWidgetTests.cpp`.

---

## 0. Inputs at the bytes this lane measured

| File | sha256 | mtime | lines |
|---|---|---|---|
| `Source/GrandpaNight/GNHudWidget.h` | `aaa3610e86d11523b7176bb3bdefcf02e2d9124b7e3acc284901e08328e8f9d2` | 17:19:08 | 293 |
| `Source/GrandpaNight/GNHudWidget.cpp` | `eedb09e64d65a6cd0b5faba9651bd67bb6a402a0fac7073e1376ada616a83c27` | 17:20:13 | 481 |
| `Tests/GNHudWidgetTests.cpp` **before** | `be6a22f57be661fc38f82be24b7e251e7bdc672eb6f21aead5675662461388ec` | 00:48:07 | 434 |
| `Tests/GNHudWidgetTests.cpp` **after** | `d3affc63c13bd6757f765d5ba0e2f334f7df95f6a8ddf09794b9094cd57b7b4a` | this lane | 724 |

The audit pinned `GNHudWidget.h` at `cb24878b…` (15:16) and `.cpp` at `de053578…` (15:17).
Both moved before this lane started (the DEFEND lane's follow-up edits); **the three seam
bodies behave exactly as the audit describes, but every line moved.** All citations below
are at the measured hashes above, not the audit's snapshot. The test file itself matched
the audit's pin exactly until this lane touched it.

---

## 1. What changed

`GNHudWidgetTests.cpp`: 434 → 724 lines (**+290**). Three changes, all additive:

1. The file header's rule list now names the bar's gating/colour/pulse rules.
2. One fixture in `GNHudTestsPrivate`: `BarRed` = `#C8442F` (the bar's deliberate third band).
3. **Four new automation tests** (five pre-existing tests untouched).

No product code, header, config, content, docs or other test file was touched. No seam
needed changing: `ShouldShowStaminaBar` (`GNHudWidget.h:169`, impl `.cpp:447-453`),
`StaminaBarColour` (`:174`, impl `.cpp:455-466`) and `StaminaBarOpacity` (`:180`, impl
`.cpp:468-481`) all exist and answer exactly as the audit promises.

---

## 2. Tests and assertions

### 2.1 `GrandpaNight.Hud.StaminaBar.VisibleOnlyDuringAChaseOrAHide`
`GNHudWidgetTests.cpp:427-456`. Seam: `GNHudWidget.h:169`, impl `GNHudWidget.cpp:447-453`
(return at `:452`).

| Input | Expected |
|---|---|
| `ShouldShowStaminaBar(false, false)` | `false` — base loop, no bar |
| `(true, false)` | `true` — chase |
| `(false, true)` | `true` — hide (same one bar) |
| `(true, true)` | `true` — OR, not XOR |

### 2.2 `GrandpaNight.Hud.StaminaBar.ColourBandsFlipExactlyAtTheirEdges`
`GNHudWidgetTests.cpp:473-526`. Seam: `GNHudWidget.h:174`, impl `GNHudWidget.cpp:455-466`
(`<` at `:457`, `<=` at `:461`; returns `:459`/`:463`/`:465`); edges `:63-64`.

| Input | Expected band |
|---|---|
| `0.1` / `0.9` / `0.35` | three pairwise-distinct colours |
| `0.199` | low (red) |
| `0.2` | middle (amber) — the spec's `0.2..0.5` is inclusive at the low edge |
| `0.5` | middle (amber) — inclusive at the high edge |
| `0.501` | high (bone) |
| `0.0` | low; `1.0` high (extremes, clamps) |

### 2.3 `GrandpaNight.Hud.StaminaBar.PulsesAtTwoHertzOnlyWhenLowAndHeld`
`GNHudWidgetTests.cpp:544-618`. Seam: `GNHudWidget.h:180`, impl `GNHudWidget.cpp:468-481`
(gate `:474`, waveform `:479-480`); low edge `:63`.

| Input | Expected |
|---|---|
| `(0.1, not held, 0.375)` | exactly `1.0` (trough phase, still opaque) |
| `(0.5, held, 0.375)` | exactly `1.0` |
| `(0.2, held, 0.375)` | exactly `1.0` — `<0.2` is the pulse window |
| `(0.199, held, 0.375)` | `≈0.45` ±0.001 — the exact trough |
| `(0.199, held, 0.125)` | `≈1.0` ±0.001 — the exact peak |
| `(0.199, held, t)` vs `t+0.5` | equal ±0.001 for `t ∈ {0.05, 0.17, 0.31}` — the 2 Hz period |
| `(0.0 and 0.199, held, t)` sweep | inside `[0.45−1e-3, 1.0+1e-3]` for 100 timestamps each |

**25 named assertions + a 200-point range sweep.**

### 2.4 `GrandpaNight.Hud.StaminaBar.PaletteIsTheClockPairPlusOneDirtyRed`
`GNHudWidgetTests.cpp:637-684`. Characterisation of the **shipped, deliberate** palette
(`GNHudWidget.cpp:50-59`), cross-checked against `NightClockColour` (`:343-348`, palette
`:33-38`). G6 records the divergence from `UI_SPEC.md §3.3:144` as an open owner decision;
this test pins the current side so a change must be a decision, not a drift.

| Assertion |
|---|
| high band == `#C8C2B4` == `NightClockColour(0.0)` |
| middle band == `#D8C89A` == `NightClockColour(1.0)` |
| low band == `#C8442F` (fixture `BarRed`) |
| low band is **not** pure `#FF0000` (the debug-overlay look `UI_SPEC.md §1.4` bans) |

---

## 3. SABOTAGE RECIPES — not executed (lane rule)

Single product edit → the test that must go red. All line numbers are at the §0 hashes.

| # | Product edit (one, in `GNHudWidget.cpp`) | Test → red assertion |
|---|---|---|
| 1 | `:452` `return bChaseActive \|\| bHiding;` → `&&` | 2.1 → chase-only **and** hide-only assertions (both-true stays green) |
| 1b | `:452` → `return false;` | 2.1 → all three positive cases |
| 1c | `:452` → `return true;` | 2.1 → base-loop case |
| 2 | `:457` `<` → `<=` | 2.2 → "exactly 0.2 is the middle band" (0.2 returns the low colour) |
| 2b | `:461` `<=` → `<` | 2.2 → "exactly 0.5 is still the middle band" (0.5 returns bone) |
| 2c | swap the `:463` / `:465` returns | 2.2 → the distinct-bands assertion |
| 2d | move either edge constant (`:63` / `:64`) | 2.2 → the corresponding edge assertion (and 2.3's 0.2 gate if the low edge moves up) |
| 3 | `:474` drop `!bHoldingBreath \|\|` | 2.3 → not-held assertion |
| 3b | `:474` drop `Normalized >= GNHudPrivate::StaminaLowEdge` | 2.3 → the 0.5 and 0.2 assertions |
| 3c | `:479` rate `2.0f` → `1.0f` | 2.3 → peak (0.125) and trough (0.375) and the 0.5 s period all red |
| 3d | `:480` change either `Lerp` bound | 2.3 → trough / peak / range sweep |
| 4 | change any channel byte in `:55` / `:57` / `:59` | 2.4 → the matching hex assertion (one byte moves the linear value ≥ ~0.0046 vs the 0.002 tolerance) |
| 4b | swap `StaminaColourHigh` / `StaminaColourMid` (`:54-57`) | 2.4 → the `NightClockColour` cross-checks (both hexes are legal; only the clock pairing catches it) |

⛔ **The audit's own suggested sabotage for G1 is misdirected for this test shape.** G1 says
"delete the `Collapsed` branch → red". Deleting the branch (`GNHudWidget.cpp:428-432`) does
**not** turn any of these four tests red: the pure helper still answers `false`, and nothing
in a headless test reaches `UpdateStaminaBar`'s use of it. That branch owns the base-loop
absence at the *widget* level; catching it needs a live widget instance (PIE), which this
suite deliberately does not have (`GNHudWidget.h:93-95` — the statics exist so the rules are
testable without a world). Recorded here rather than papered over.

---

## 4. Existing coverage this complements — and one stale audit claim

The audit's §1 (R7/R8/R9) and §4 (G1) say these helpers have **"0 hits in `Tests/`"**. That
was true at the audit's 15:38 snapshot and is **stale as of 16:35**:
`Source/GrandpaNight/Tests/GNDefendTests.cpp:1125-1162` (untracked in git, mtime 16:35:31)
contains `GrandpaNight.Defend.Hud.OneBarTwoSkins`, which checks the three seams coarsely:

- visibility: the same three non-`(true,true)` cases;
- colour: distinctness and stability at `0.1/0.3/0.4/0.6/0.8` — **no edge value**;
- opacity: not-held = 1.0 and two phases inside range and unequal — **no exact extrema, no
  period, no `>=0.2`-while-held case**.

The four new tests are therefore complementary, not duplicates: they pin the exact
`0.199/0.2/0.5/0.501` edges, the exact 0.45/1.0 extrema, the 0.5 s period, the
held-at-0.2 boundary and the palette. Two assertions (`(false,false)==false` and the two
positive visibility cases) are intentionally repeated; both tests are cheap and the HUD
file is the one a future HUD edit will open.

---

## 5. G2 / G3 / G4 / G6 disposition

| Gap | Disposition |
|---|---|
| **G2** — bar never rendered (UI_SPEC §8 S4 frame) | **Out of scope.** Closing check is a PIE/packaged frame read with native vision and committed under `Research/evidence/`. Not hermetic; a headless test cannot produce or judge it. |
| **G3** — battery meter absent though the data source exists (`GNUIStatics.cpp:126-148`) | **Out of scope.** The widget does not exist; the closing check is "build the 5-cell widget **or** record an owner decision". A test asserting the getter exists would be vacuous about the missing UI, and the widget is outside this lane's file. |
| **G4** — per-level clock opacity | **Out of scope.** Not implemented (`GrandpaNightGameMode.h:657-665` records it); the closing check requires an override path plus a packaged run, not a pure-function test. |
| **G6** — visual divergence from UI_SPEC §3.3 | **Hermetic halves covered; rest out of scope.** Covered: the palette (test 2.4) and the animation-vs-tick choice (test 2.3 pins the pure-function 2 Hz waveform; there is no `UWidgetAnimation` to assert). Out of scope: `ProgressBar`-vs-`Border`, the 320×8 geometry and the subtitle-band anchoring (`GNHudWidget.h:76-83`) — all need a built widget/viewport; and the "reads as one bar" judgement, which is G2's frame. |

G5 (drawn clock colour), G7 (hide prompt) and G8 (doc drift) are outside this lane's brief
and untouched.

---

## 6. Verification (no build, per lane rules)

1. **Re-read after editing.** The full new region was read back (`GNHudWidgetTests.cpp`
   §2.1-2.4 and the unchanged tail): 10 `IMPLEMENT_SIMPLE_AUTOMATION_TEST` declarations,
   braces balanced, the pre-existing five tests byte-identical.
2. **clangd diagnostics against the project's real lint database.** Command (bounded,
   background, 6 s wall):
   `clangd --check=Source/GrandpaNight/Tests/GNHudWidgetTests.cpp --compile-commands-dir=_staging/lint`
   → `_staging/lint/w13_clangd_check.log` (99 lines), clangd 23.1.1. It loaded
   `_staging/lint/compile_commands.json` (the DB `.clangd:19-20` points at), read the real
   clang-cl command from `GNHudWidgetTests.cpp.obj.rsp`, **built the preamble (83 347 740 B)
   and the AST, and emitted zero diagnostics for the file**: `grep "GNHudWidgetTests.cpp:[0-9]"`
   → 0 hits, `grep "\[sema\]|\[drv\]|error:"` → 0 hits.
   `All checks completed, 3 errors` / `EXIT=3` is clangd's own self-test tally, not source
   diagnostics: the three `E[…]` lines are one `[builtin_definition]` index note
   (`_m_prefetch`, an included engine header) and two `tweak: ExtractFunction ==> FAIL`
   feature self-tests. None names a line in the edited file.
   ⚠ This is a **parse/type check, not a compile**: no object file, no link, no test run.

---

## 7. UNVERIFIED

1. **No UBT build.** Compile/link of the four new macro expansions is proven only by the
   clangd parse above, which uses the same flags but does not codegen.
2. **No suite run.** The tests' pass/fail at runtime is unproven; the expected values were
   derived from the seam bodies at the §0 hashes, not observed.
3. **`TestEqual` exactness on the `1.0f` gate assertions** relies on the product returning
   the literal `1.0f` (it does, `GNHudWidget.cpp:476`); not executed.
4. **Widget-level facts** — `GNStaminaBar` exists, is `Collapsed` at build, has no text
   child; the base-loop absence owned by `GNHudWidget.cpp:428-432` — not asserted (needs a
   live widget; see §3 note).
5. **G2/G3/G4/G6 non-hermetic halves** as listed in §5.
6. **Sabotage recipes are unexecuted**, per the lane brief. Each names one product edit;
   none was applied.
7. **Line numbers pin the §0 hashes.** `GNHudWidget.h/.cpp` are being edited by the DEFEND
   lane (their mtimes moved twice today); if they move again, re-locate the seams by name
   and re-derive the recipes, do not inherit these numbers.

---

## 8. Receipt

This file: `E:\GNight\_staging\roadmap\w13_hud_bar_tests_receipt.md`.
Lint evidence: `E:\GNight\_staging\lint\w13_clangd_check.log`.
Code change: `E:\GNight\Source\GrandpaNight\Tests\GNHudWidgetTests.cpp` (only file written).
