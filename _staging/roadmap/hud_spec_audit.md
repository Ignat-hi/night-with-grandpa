# HUD spec audit — 2026-12-07

**Lane:** read-only audit. No `Source/`, `Content/`, `Config/`, `docs/` or git writes; no build, no editor, no UBT. This file is the lane's only write.
**HEAD:** `b0cb55e`. Snapshot taken **2026-12-07 15:38 +0500**.
**Warning that governs this whole file:** `GNHudWidget.*`, `GrandpaNightGameMode.*`, `GNCharacter.*` and `GNUIStatics.*` are **uncommitted and being edited by the W9 DEFEND lane right now**. Every citation below was read from the working tree at the hashes in §0. Line numbers in those files may move again; the hash is the pin, not the line.

---

## 0. Pinned inputs

| File | mtime (2026-12-07) | sha256 prefix |
|---|---|---|
| `Source/GrandpaNight/GNHudWidget.h` | 15:16:03 | `cb24878b4cc3c441` |
| `Source/GrandpaNight/GNHudWidget.cpp` | 15:17:42 | `de0535785b86013a` |
| `Source/GrandpaNight/GrandpaNightGameMode.h` | 15:18:42 | `ac6639657df0a618` |
| `Source/GrandpaNight/GrandpaNightGameMode.cpp` | 15:19:06 | `d004296055d8a761` |
| `Source/GrandpaNight/Tests/GNHudWidgetTests.cpp` | 00:48:07 | `be6a22f57eb661fc` (unmodified by DEFEND) |

Authorities read in full or in the cited ranges: `Research/UI_SPEC.md` (§§1–5, §8), `GDD.md` (HUD lines re-derived, see §5), `docs/topic/horror-mechanics.md`, `_staging/roadmap/design_defend.md`, `Research/GAMEPLAY_LOOP.md` §5.3–5.4, `Research/w81_hud_2026-11-03.md`, `Research/w90_cold_launch_acceptance_2026-11-04.md`, `Research/w92_end_of_night_2026-11-05.md` §9.1.

---

## 1. Requirement-gap table

Legend: **Impl** = implemented in the working tree; **Test** = a `Source/GrandpaNight/Tests/*` assertion; **Render** = a committed frame. A row is only "done" when all three exist.

| # | Requirement (authority) | Impl | Test | Render | Verdict |
|---|---|---|---|---|---|
| R1 | Night clock, top-centre, `%02d:%02d`, hand-formatted (not `FText::AsNumber`), floored minutes, clamps 0..6. `UI_SPEC.md:113-122`; `GDD.md:93` | ✅ `GNHudWidget.cpp:101-127` (tree), `:311-330` (`FormatNightClock`) | ✅ `GNHudWidgetTests.cpp:64-131` (`GrandpaNight.Hud.NightClock.FormatsEveryHourWithoutLocalisation`) | ✅ `Research/evidence/w90_cold_launch_clock_only.png` (00:47) and `w90_cold_launch_objective.png` (00:11) | **DONE** |
| R2 | Clock at 50 % opacity in `L_ParkNight` (Phase 1 is atmosphere, not a countdown). `UI_SPEC.md:126` | ✅ but **global**: one value for every map — `GrandpaNightGameMode.h:668` `HudClockOpacity = 0.5f`, pushed at `GrandpaNightGameMode.cpp:3185`; the per-level route is explicitly NOT implemented and recorded at `GrandpaNightGameMode.h:657-665` (RV16-F11) | ❌ no test touches `HudClockOpacity` or `SetClockOpacity` (0 hits in `Tests/`) | ✅ dim clock visible in the w90 frames; pixel-measured in w92 (§2) | **PARTIAL** — R4 is the missing half |
| R3 | Clock turns `#D8C89A` sodium amber at hour 5, `#C8C2B4` before, and only that one colour change. `UI_SPEC.md:127`; `GAMEPLAY_LOOP.md` §2.1 | ✅ `GNHudWidget.cpp:33-42` (colours, sRGB-decoded), `:48` (exact `5/6`), `:332-337` (`NightClockColour`) | ✅ `GNHudWidgetTests.cpp:137-187` (`TurnsAmberOnlyPastHourFive`) — asserts the **input float/colour**, not the drawn pixel | ✅ `Research/evidence/w92_dawn_amber_clock.png` (05:05) + measured glyph core, `Research/w92_end_of_night_2026-11-05.md:270-294` | **DONE as authored; player-legibility caveat open (§2)** |
| R4 | Per-level clock opacity: 50 % park, full on Phase 2 (`L_FactoryNight`). `UI_SPEC.md:126` | ❌ one GameMode-wide value; no data path without a GameMode subclass or an override actor (`GrandpaNightGameMode.h:657-665`) | ❌ | ❌ no Phase 2 packaged run exists | **GAP (documented)** |
| R5 | Objective line: one shot, top-centre 96 px, `#B0AA9C`, wrap 900 px, fade 0.6 / hold 2.8 / out 0.6, then gone. `UI_SPEC.md:242-248`; `GDD.md:27` | ✅ `GNHudWidget.cpp:129-154` (tree), `:240-300` (`UpdateObjective`/`ShowObjective`), `:339-363` (curve), `:365-377` (bilingual copy) | ✅ `GNHudWidgetTests.cpp:194-275` (`FadesInHoldsThenDisappears`), `:339-394` (`IsBilingualAndCarriesNoNumerals`) | ✅ `w87_hud_objective_visible.png`, `w87_hud_objective_gone.png`, `w90_cold_launch_objective.png`; defect frame `w84_hud_objective_over_cutscene.png` kept | **DONE** |
| R6 | Objective appears only **past the intro cutscene** — delay is a floor, cutscene is a veto. `UI_SPEC.md:244-248` | ✅ `GNHudWidget.cpp:379-395` (`ShouldRevealObjective`) + `GrandpaNightGameMode.cpp:1750-1774` (once per night, deferral logged once) | ✅ `GNHudWidgetTests.cpp:291-330` (`WaitsForTheCutsceneNotJustTheDelay`) | ✅ `w87_hud_deferred_during_cutscene.png` (no line), `w87_hud_objective_visible.png` (line one frame after FINISHED); log chain `Research/w81_hud_2026-11-03.md:243-264` | **DONE** |
| R7 | One shared stamina/breath bar, bottom-centre 320×8, two skins, one widget; `Collapsed` in the base loop; visible only `chase OR hide`. `UI_SPEC.md:131-151`; `GAMEPLAY_LOOP.md:585-593`; `design_defend.md:386-404` | ✅ **working tree only** — built `GNHudWidget.cpp:156-178`, updated `:406-434`, visibility `:436-442` (`ShouldShowStaminaBar`) | ❌ **zero tests** — `ShouldShowStaminaBar` / `StaminaBarColour` / `StaminaBarOpacity` have 0 hits in `Tests/`; `GNHudWidgetTests.cpp` predates the bar (mtime 00:48 vs 15:16) | ❌ no frame contains the bar | **GAP: code exists, unproven** |
| R8 | Bar colour bands `>0.5` / `0.2–0.5` / `<0.2`. `UI_SPEC.md:144-145`; `GAMEPLAY_LOOP.md:590` | ✅ `GNHudWidget.cpp:54-64` (edges `0.2`/`0.5`), `:444-455` (`StaminaBarColour`) — **palette deliberately differs from the spec hexes** (§3) | ❌ | ❌ | **GAP: untested, unrendered** |
| R9 | `<0.2` + breath held → 2 Hz pulse. `UI_SPEC.md:145,149`; `GAMEPLAY_LOOP.md:590` | ✅ `GNHudWidget.cpp:457-470` — **tick-driven sine**, opacity `0.45→1.0`, no scale; spec asks for a `UWidgetAnimation`, opacity `0.75→1.0`, scale `1.0→1.06` | ❌ | ❌ | **GAP + mechanism deviation** |
| R10 | No numerals / no value printed; digits only in the clock and settings. `UI_SPEC.md:52`; `GDD.md:92` («шкала») | ✅ the bar is a `UProgressBar` with no text child (`GNHudWidget.cpp:161-178`); objective copy is digit-free | ⚠ only the objective string is asserted digit-free (`GNHudWidgetTests.cpp:377-391`); nothing asserts the HUD tree carries no other numerals | ✅ by inspection of the frames (clock only) | **PARTIAL (weak assertion)** |
| R11 | Flashlight battery UI (5 cells + flicker strip). `UI_SPEC.md:153-168`; `GDD.md:91`, `GDD.md:189` | ❌ no widget anywhere; **but the data source now EXISTS** — `UGNUIStatics::GetBatteryNormalized` implemented at `GNUIStatics.cpp:126-141`, `IsBatteryDataAvailable` `:143-148`, character getter `GNCharacter.h:263` | ❌ | ❌ | **GAP; UI_SPEC §3.4/S5 "blocked" is STALE** |
| R12 | Crouch indicator, bottom-centre above the bar. `UI_SPEC.md:236-240` (`[PROPOSED]`) | ❌ 0 hits for `CrouchIndicator`/`CROUCH` in `Source/` outside comments | ❌ | ❌ | **NOT IMPLEMENTED (proposed only)** |
| R13 | Subtitle rendering (max 30 px, 1280 px wrap, 2 lines, shadow+outline, bottom-centre). `UI_SPEC.md:70-82,251-263` | ✅ separate `UGNSubtitleWidget` (delivered, by design not part of `UGNHudWidget`) | ✅ `GNSubtitleTests.cpp:707` (`SubtitleWindowWithinAudio`) plus manifest/format tests | ✅ `Research/evidence/subtitles_while_voice_ONSCREEN.png`, `..._second.png`, `..._b3.png` | **DONE (separate widget)** |
| R14 | Death card / result screen. `UI_SPEC.md:273-284`; GDD `GDD.md:45` bans score/retry | ✅ implemented in the **menu system** (`GNMenuSystem.h:136-164`, `OpenNightResult` `:607`) | ✅ menu tests (result pages) | ✅ `Saved/shots/gn_menu_result_caught.png`, `gn_menu_result_survived.png`; leaveable by click in w92 | **DONE (menu, not HUD)** |
| R15 | Interaction / hide prompt | ❌ no on-screen affordance for `E` hide or breath; `design_defend.md:301-302` requires a visible occluder per volume instead | ❌ | ❌ | **NOT SPECIFIED, NOT IMPLEMENTED** |
| R16 | Objective recall after the 4 s line expires (w90 finding: "no way to ask for the line again") | ✅ answered by the pause page: it repeats the HUD's own string | ✅ `GNMenuWidgetTests.cpp:5052` (`PausePageStatesTheObjective`; parity with `UGNHudWidget::ObjectiveTextForLanguage` at `:5101-5112`) | ✅ `Research/evidence/w91_pause_objective.png` | **DONE (design answer)** |

---

## 2. The clock, specifically

**What it is now.** `HudClockOpacity = 0.5f` (`GrandpaNightGameMode.h:668`, doc block `:645-666`), applied once at widget creation (`GrandpaNightGameMode.cpp:3185`, inside `EnsureHudWidget` `:3154-3204`), pushed to the text block every frame (`GNHudWidget.cpp:235-237`). One value for every map; the spec's per-level parameter is not implemented and that is written down in the GameMode header itself.

**The amber rule.** The switch condition is the exact fraction `5/6` (`GNHudWidget.cpp:48`, `:332-337`), not the spec's rounded `0.833`; at exactly 05:00 the clock is amber, a hair before it is bone. Tests pin both sides of the boundary (`GNHudWidgetTests.cpp:163-172`).

**Does any test measure the drawn colour?** **No.** The suite asserts the *return value of `NightClockColour`* (`FLinearColor` compared against sRGB-decoded spec bytes, tolerance 0.002 — `GNHudWidgetTests.cpp:44-54`). Nothing asserts `SetRenderOpacity(0.5)` is applied, and nothing reads a pixel. The only drawn-colour measurement in the project is the **w92 packaged-run receipt** (`Research/w92_end_of_night_2026-11-05.md:266-294`): glyph core at 01:09 `116,115,112` (R−B 4) vs 05:05 `119,115,102` (R−B **17**), against an authored 42-unit R−B gap. That is the "amber reads as pale khaki" finding: the colour drawn is exactly `#D8C89A`; the compression is the 50 % render opacity, not the palette. The receipt calls it a product decision, not a bug.

**Provenance caveat.** The w92 pixel receipt is a **5.8-era** packaged run (2026-11-05, before the 5.9 migration `ce1fa9e`). The 5.9 runtime verification of the clock has not been run.

**Stale pointers in the in-flux file.** The new `GNHudWidget.h:176-177` cites `GrandpaNightGameMode.h:637-638` and `.cpp:3140`; at this snapshot the property is `:668` and the push is `:3185` (DEFEND's additions shifted the file). The same header at `:54` cites "UI_SPEC.md §4.4's rule" — **UI_SPEC has no §4.4**; the "no second bar, no second widget" rule lives at `UI_SPEC.md:133` (§3.3).

---

## 3. The DEFEND lane's HUD edits — what is in flux

**What the bar replaced.** At HEAD (`b0cb55e`) `UGNHudWidget` was clock + objective only, with an explicit "no stamina bar" stance (`git show HEAD:Source/GrandpaNight/GNHudWidget.h` doc block). There was never a shipped two-bar widget, so **no test asserts an old two-bar shape** — the stale side is the opposite: `GNHudWidgetTests.cpp` has *no* bar coverage at all. The "old split" that exists is documentary: `Research/DIFFICULTY_MODEL.md:190-204` proposed two separate meters (6 s stamina / 8 s breath); `design_defend.md` D1 (`:22-25`) resolved it to the one shared pool, matching `UI_SPEC.md:133` and `GDD.md:233` («Стамина связана с дыханием»). The working tree implements the shared one.

**What the working tree adds** (diff `cb24878b`/`de053578` vs HEAD):

| Element | Where | Notes |
|---|---|---|
| One `UProgressBar`, 320×8, bottom-centre, `StaminaBarBottomOffset = 64` | `GNHudWidget.cpp:156-178`; `GNHudWidget.h:225-237` | `Collapsed` at build; no text child |
| Visibility rule `chase OR hiding` | `GNHudWidget.cpp:410-421`, `:436-442` | reads `AGNCharacter::IsChaseActive()` / `IsHiding()` |
| Three-band colour + low-breath pulse | `GNHudWidget.cpp:444-470` | thresholds `0.2`/`0.5` |
| Value via `UGNUIStatics::GetStaminaNormalized` | `GNHudWidget.cpp:423`; getter zero-safe at `GNCharacter.cpp` (`GetStaminaNormalized`, pool ≤ 0 → 1.0) | visibility and value resolve the pawn through **two different paths** (`GetOwningPlayerPawn()` in the widget vs `UGameplayStatics::GetPlayerCharacter(WorldContext, 0)` in `GNUIStatics.cpp:57-66`); identical in normal play, worth knowing when debugging |
| Character-side prerequisites `IsHiding` / `IsHoldingBreath` / `ComputeHideBreathLoudness` / `SetRainMaskingFactor`, new `Source/GrandpaNight/Hide/GNHideVolume.*` | `GNCharacter.h:255-272` etc.; `Source/GrandpaNight/Hide/` (mtime 14:46-14:47) | also uncommitted; the HUD depends on them |
| GameMode pushes: `RainMaskingFactor`, `GetHideBreathLoudness` | `GrandpaNightGameMode.h` (+30 lines), `.cpp:690-698`, `:730-742` | not HUD, same working tree |

**Spec divergences in the new bar** (all in-flux, none rendered yet):

| Spec says (`UI_SPEC.md` §3.3) | Working tree does | Documented? |
|---|---|---|
| bottom offset **120 px** (`:138`) | **64 px** (`GNHudWidget.h:231`) | ❌ no reason recorded |
| **No `ProgressBar`**; a `Border` is "the honest shape" (`:138`) | `UProgressBar` (`GNHudWidget.cpp:161`) | ❌ |
| sprint skin `#D8D4CC` / amber `#C89A3C` / red `#A32B1E` (`:144`) | `#C8C2B4` / `#D8C89A` / `#C8442F` — the clock's palette plus one (`GNHudWidget.cpp:54-59`) | ✅ reason in code (`:50-53`) |
| pulse as `UWidgetAnimation`, opacity `0.75→1.0`, scale `1.0→1.06` (`:145,149`) | tick-driven sine in `NativeTick`, opacity `0.45→1.0`, no scale (`GNHudWidget.cpp:457-470`) | ❌ mechanism choice not recorded |

**Tests the DEFEND design itself requires and that do not exist yet** (`design_defend.md:547-589`): nothing for `ShouldShowStaminaBar` (the "single most important assertion" per `UI_SPEC.md:523`), nothing for the colour bands, nothing for the pulse, nothing for the widget tree (`GNStaminaBar` exists, is collapsed, has no text). `GNHudWidgetTests.cpp` still builds its whole case on the six pre-DEFEND tests.

---

## 4. Gaps with severity and the check that closes each

| # | Gap | Severity | Closing check |
|---|---|---|---|
| G1 | One-bar rules untested: visibility (collapsed in base loop), colour bands, 2 Hz pulse | **MEDIUM** | Add tests calling the three pure helpers: `ShouldShowStaminaBar(false,false)==false`, `(true,false)`/`(false,true)==true`; `StaminaBarColour(0.199/0.2/0.5/0.501)`; `StaminaBarOpacity` = 1.0 when not holding or `>=0.2`, and within `[0.45,1.0]` with a 0.5 s period when holding `<0.2`. Sabotage: delete the `Collapsed` branch → red |
| G2 | Bar never rendered; `UI_SPEC.md` §8 S4 mandatory frame missing | **MEDIUM** | Packaged/PIE frame in a chase with the bar visible, plus a base-loop frame proving it absent; read with native vision; commit under `Research/evidence/` |
| G3 | Battery meter (GDD `GDD.md:91`,`:189`; `UI_SPEC.md:153-168`) not implemented, though the data source now exists | **MEDIUM** | Either build the 5-cell widget against `UGNUIStatics::GetBatteryNormalized`/`IsBatteryDataAvailable`, or record an owner decision that the beam flicker is the only battery communication. Then update `UI_SPEC.md:156` and §9 item S5, which still say "blocked — no battery variable" |
| G4 | Per-level clock opacity (`UI_SPEC.md:126`) not implemented | **LOW** (documented at `GrandpaNightGameMode.h:657-665`) | Add a per-level override path (GameMode subclass or level-placed actor) and a test that `L_FactoryNight` renders at 1.0; or record the owner decision that Phase 1 ships one value |
| G5 | No test reads the drawn clock colour/opacity; only the pure colour is asserted | **LOW-MEDIUM** | A render/pixel test (or a packaged measurement script) sampling the glyph core at 04:59 vs 05:00 and at 50 % vs 100 % opacity, asserting R−B grows in the authored direction. Baseline: w92's R−B 4 → 17 |
| G6 | Bar visuals diverge from `UI_SPEC.md` §3.3 (ProgressBar vs Border, 64 vs 120 px, palette, animation vs tick) | **LOW** | Either amend §3.3 to the shipped values (one owner) or change the implementation; the G2 frame then confirms it reads as one bar |
| G7 | No interaction/hide prompt; `E` is only explained in the settings legend | **LOW** (not in the GDD/UI_SPEC) | Product decision, then spec it (text only, no numerals) and test its visibility gating |
| G8 | Documentation drift, all confirmed this session (§5) | **LOW** | Docs lane: re-point after the DEFEND commit |

---

## 5. Documentation drift found by this audit

| Claim | Where | Measured now |
|---|---|---|
| "`HideVolume` / `bInHideVolume` does not exist anywhere in `Source/`" | `UI_SPEC.md:151`, §9 item 5 `:546` | **Stale in the working tree**: `Source/GrandpaNight/Hide/GNHideVolume.{h,cpp}` exist (14:46), `AGNCharacter::IsHiding()` at `GNCharacter.h:260`, `SetHiding` `:882`, `E` bound at `GNCharacter.cpp:317`/`:988`. Uncommitted, so HEAD still matches the old text |
| "Battery UI is BLOCKED — no battery variable exists" | `UI_SPEC.md:156`, §9 item 5, S5 `:525` | **Stale**: `GetFlashlightBatteryNormalized` (`GNCharacter.h:263`), `GetBatteryBand`, `UGNUIStatics::GetBatteryNormalized` (`GNUIStatics.cpp:126`), `IsBatteryDataAvailable` (`:143`) all exist. Only the widget is missing |
| "❌ … the clock widget" | `docs/topic/horror-mechanics.md:182` | **Stale**: clock shipped 2026-11-03 (`03eafa9`), rendered in w87/w90 frames |
| "UI: часы ночи, шкала дыхания, батарея фонаря — **не построены**" | `GDD.md:189` | **Stale in 2 of 3**: clock built; breath scale in the working tree; battery still absent |
| "UI_SPEC.md §4.4's rule is 'no second bar, no second widget'" | `GNHudWidget.h:54` (DEFEND edit) | **No §4.4 exists**; the rule is `UI_SPEC.md:133` (§3.3) |
| `HudClockOpacity` at `GrandpaNightGameMode.h:637-638`, pushed at `.cpp:3140` | `GNHudWidget.h:176-177` (DEFEND edit) | Current: `.h:668`, `.cpp:3185` |
| `UI_SPEC.md` GDD pointers (`GDD.md:43` clock, `:137` UI list, `:166` sprint, `:168` stamina) | `UI_SPEC.md:113,68,53,133` | Current GDD: clock `:93`, UI list `:189`, sprint/chase `:166` region (re-check at the quote), stamina-breath `:233`. The UI_SPEC's GDD line numbers have drifted — do not inherit them |
| w92 receipt points `HudClockOpacity` at `.h:544` / `.cpp:2661` | `Research/w92_end_of_night_2026-11-05.md:284-285` | Pre-5.9 pointers (the file grew in the migration); the finding stands, the pointers are historical |

---

## 6. UNVERIFIED — requires a build or a packaged/PIE run

1. **The working tree compiles with the new bar.** No build was run in this lane. The symbols the bar calls (`IsHiding`, `IsHoldingBreath`, `GetStaminaNormalized`, `UProgressBar`) all exist in the working tree, but compile/link is UNVERIFIED.
2. **The bar renders, is absent in the base loop, and reads as one bar.** No frame exists; needs the `UI_SPEC.md` §8 S4 sequence.
3. **The breath skin in a real hide.** Headless overlap events are untested by the design's own admission (`design_defend.md:591-597`); a real walk into a placed `AGNHideVolume` is required.
4. **All HUD frames and the amber pixel measurement are 5.8-era** (w87/w90 11-03/11-04, w92 11-05; migration `ce1fa9e` is later). 5.9 runtime re-verification is open (roadmap W10).
5. **Phase 2 full-opacity clock** — no Phase 2 level run exists, and the per-level route is missing (G4).
6. **The w92 amber read at 100 % opacity** — never measured; the receipt measures 50 % only.

---

## 7. Receipt

This file: `E:\GNight\_staging\roadmap\hud_spec_audit.md`.

Read-only lane. Nothing outside this file was written; no build, editor, UBT or git action was taken. The DEFEND lane's working tree was read at the hashes in §0 and must be re-read after it commits — the line numbers, and the `GNHudWidget.h` §4.4/GameMode pointers among them, are expected to move.
