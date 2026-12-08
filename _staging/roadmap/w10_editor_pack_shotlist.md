# W10 editor-pack shot list

**Authored 2026-12-07** by the w10a-capture-reconcile lane (shot-list retask).
**This is a brief for the W10 editor wave, not a receipt.** Every row below is
`UNVERIFIED` until the wave produces its own log line or committed frame. No editor was
launched, no build or suite was run, and no file other than this one was written.

**Row counts: A 6 (5 required + 1 optional) · B 4 · C 2 · D 5 (4 required + 1 optional)
· E 12 measurements. Total: 17 shot rows (15 required + 2 optional) + 12 measurement rows.**

---

## 0. What the wave runs, and where the frames land

Two launches, one editor lane, in this order:

1. **The pack.** `pwsh -NoProfile -File E:\GNight\_staging\roadmap\w10a\run_w10a.ps1 -BuildLog <build.log>`
   boots the editor once, runs `w10a_master.py` (4 levels, navmesh, PIE renders, one night),
   copies the log, kills the editor, then runs `run_suite.ps1 -Tag w10a_rhi -Rhi` in a
   separate process (`w10a_prep_receipt.md` §8). Expect ~25–35 min, boot ~9 min; watch for
   `pump=YES` in the poll line.
2. **The cutscene harness**, only after launch 1's editor is dead:
   `pwsh -File E:\GNight\_staging\run_camcut_pie.ps1 -MapName L_HomeDawn` — one PIE night
   with a capture burst during `CS_03_Dawn` (row D4). It calls `Stop-Process UnrealEditor`
   at start (`run_camcut_pie.ps1:115`), so it must never overlap another editor lane.

**Frame paths.** `render_capture.shot()` writes the probed-route image to
`E:\GNight\_staging\shots\w10a\<tag>.png` via `C.save_png` (`w10a_common.py:705-713`); the
native 3D companion is `<tag>_native.png` (`render_capture.py:816`); the window-route
candidate is `<tag>_win.png`. `Saved/` is gitignored and `_staging/shots/` is scratch — **a
frame survives only when the orchestrator copies it to `Research\evidence\` and commits it.**
The native route's intermediate PNGs are engine-named `w10a_<tag>_<HHMMSS>_a<attempt>_f<i>.png`
under `E:\GNight\Saved\Screenshots` and harvested by prefix (`render_capture.py:713-740, 779`).

**The render gate is native `Read` vision** (ROADMAP §1, owner decision 2026-12-07), not
`ask-eyes`. §4.1 of `AGENTS.md` is the procedure this list implements: *a passing assertion
is a claim about a field; a render is the only claim about the screen.*

---

## 1. Premise corrections (the brief's wording vs the measured pack)

1. **`World->GetMapName()` is not Python-callable.** `UWorld::GetMapName` is
   `UE_API const FString GetMapName() const;` at `World.h:3014` with **no UFUNCTION**, so it
   has no Python binding. The pack's way 2 is the documented wrapper
   `GameplayStatics.get_current_level_name(world, False)` (`GameplayStatics.cpp:1014-1026`,
   called at `level_probe.py:130-134`); the literal `world.get_map_name` is **probed** and its
   absence recorded (`level_probe.py:136-147`, field `world_has_get_map_name`). Way 3 is the
   world object's own name **plus** the engine's load line from the live log
   (`level_probe.py:149-161`). Do not quote the literal call as a reachable third way.

2. **`LogPlayLevel … UEDPIE_0_<Name>` is a PIE-session marker, not an editor-load marker.**
   Loading a map into the editor world does not print it. It is asserted where it belongs:
   `pie_night.py`'s `map_load` pattern (`pie_night.py:69`) capturing
   `data.pie_map_load_lines` in the master (`w10a_master.py:143`). The 4-map 3-way assertion
   (row D1) and the UEDPIE line (inside row D3) are two different measurements.

3. **`CaptureViewport` does not exist in UE 5.9** and the successor is not a script route.
   Byte scan of `UnrealEditor-EditorToolset.dll`: `CaptureViewport` 0 hits (ascii and utf16),
   positive controls `CaptureEditorImage` 1/2, `CaptureAssetImage` 1/4, `SetCameraTransform`
   1/1. `USceneCaptureToolset::CaptureEditorViewport` (`SceneCaptureToolset.h:575-580`) and
   `CaptureGameViewport` (`:478-479`) are `AICallable`/`AIRuntimeCallable`-only; Python
   exposure requires `BlueprintCallable|BlueprintEvent` or `PythonCallable`
   (`PyGenUtil.cpp:2154-2160`). Consequence: a UMG frame's `path` is set **only** from the
   probed route-1 image. If route 1 produces nothing, the frame is
   `UMG_CAPTURE_UNVERIFIED` with the exact error/reason (`render_capture.py:918-925`), the
   native 3D companion is under `native_3d.path`, and **a 3D-only frame must never be
   judged as a UI screen.** The window route (`<tag>_win.png`) is the last UMG-inclusive
   candidate. Headless widget-pixel evidence comes from the suite's `FWidgetRenderer`
   tests, not from this pack.

4. **The calibration screen and the result pages have no owner function in the pack today.**
   The earlier pack brief did not include them; `render_capture.py` has no
   `capture_calibration()` and no `capture_result()` (functions present: `capture_menu`,
   `capture_settings`, `capture_loading`, `capture_hud`, `capture_hires` — `:996, :1017,
   :1075, :1155, :962`). Rows A4/C1/C2 name the proposed functions and the already-exposed
   `BlueprintCallable` entry points that make them implementable; §8 lists the additions the
   wave must make **before** the run.

5. **The HUD's fixed capture times are not a chase gate.** `pie_night.HUD_AT` is
   90 s and 300 s (`pie_night.py:53`) and `play_night` breaks the loop on the first
   `outcome` line (`:200-202`). A caught night can end at ~90 s (w93 run A: `Caught` at
   `elapsed_s=90.506`), and neither fixed time is guaranteed to land inside a chase. The
   stamina-bar frame (B3) and the early objective frame (B1) need **event-gated** captures;
   B2/B4 are only valid on a night that survives long enough.

6. **`GNMenuLayout::LegendBlockHeight` does not exist.** The one function that prices a text
   section is `GNMenuLayout::TextSectionHeight(int32 LineCount)`
   (`GNMenuWidget.cpp:455-472`), built from `LegendSectionGap()` (`:441`) and
   `LegendBlockPad()` (`:449`). The AGENTS name is stale; the measured block is 288 px for
   ten lines.

7. **The master measures navmesh on park, tower and home only.** There is no `nav_factory`
   phase (`w10a_master.py:120-188`); Factory gets identity only. If the wave wants a live
   agent reading on Factory, add the phase or read it during identity.

---

## 2. How to read a row

- **Q1 renders?** The weak question: does the thing draw at all, or is it a healthy widget
  tree over a blank panel?
- **Q2 leaveable?** Can the player get out, and is the destination measured rather than
  eyeballed? Soft-locks are invisible to assertions and were this project's shipped defect
  twice (`w72_settings_back_finding_2026-11-01.md`, the calibration screen's first render).
- **Q3 readable?** Contrast, clipping, font/glyph coverage, and no numerals the spec bans
  (`Research/UI_SPEC.md` §1: the only HUD numerals are the clock; §1.4 bans debug-overlay
  looks).
- `n/a` means the question does not apply to that artefact (a HUD frame is not a screen you
  leave; a JSON measurement is not a frame).
- A frame is accepted only when the wave has looked at it with `Read` and recorded
  **image path + verdict per question**. A green suite test is not a substitute.

---

## 3. Category A — UI screens (PIE)

| ID | Owner (module:line) | What must be on screen | Q1 renders? | Q2 leaveable? | Q3 readable? | Spec source | Commit to |
|---|---|---|---|---|---|---|---|
| **A1** | `RC.capture_menu()` — `render_capture.py:996` | Main menu over the running night: eyebrow «1979», title «Ночь с Дедом», rows Играть / Настройки / Выход with their accent bars, focus visible | The page draws; not a blank panel; accent bars visible | «Настройки» opens the settings page (A2/A3) and Back returns here; Play dismisses the front end (the product logs `menu play …`) | Cyrillic title and rows legible; no clipping | `Research/UI_SPEC.md` §5.6 + §8 S11; product rows `GNMenuWidget.cpp:2723-2725`; log `[GNLog] menu page=… rows=3` (`GNMenuWidget.cpp:3226`) | `Research/evidence/w10_menu_main.png` |
| **A2** | `RC.capture_settings()` (`shot_top`) — `render_capture.py:1036` | Settings page at the top: title «Настройки», the first rows of the list, scrollbar visible at the right | Rows draw; scrollbar present | `scroll_offset` / `scroll_end` / `at_end` recorded in the same call; Back reachable at the bottom (proven by A3) | RU row labels legible; no overlap or clipping | `UI_SPEC` §6 + §8 S9; product log `menu page=… rows=24` (`GNMenuWidget.cpp:3226`); measured 24 rows at w73 | `Research/evidence/w10_settings_top.png` |
| **A3** | `RC.capture_settings()` (`shot_bottom`, `back_returns_to_main_menu`) — `render_capture.py:1057-1071` | Settings scrolled to the **bottom**: the controls-legend section (heading + one line per bound verb — 9 at HEAD, `AGNCharacter::ControlLegend().Num()`; RU) and the «Назад» row | Legend text is drawn, not clipped; the block prices at 288 px for ten lines | `back_returns_to_main_menu` is **true**; `state_after_back.screen` is MainMenu; **no** `menu world paused=0` (the w72 defect: Back started the night) | Keys column and RU labels legible; no `arrows`/`mouse` English leakage on the RU page | `UI_SPEC` §7; `Research/w89_controls_legend_2026-11-04.md`; `GNMenuWidget.cpp:2795, :2813`; `GNMenuLayout::TextSectionHeight` `:455-472` | `Research/evidence/w10_settings_bottom.png` |
| **A4** | **None — add `RC.capture_calibration()`**; open via `m.open_settings()` then `m.open_nits_calibration()` (`GNMenuSystem.h:746`); the widget class is set by `GrandpaNightGameMode.cpp:862` | Calibration wizard page 1: title/status, step text `SDR 1/4 — Scene Level (black point)`, the SDR fallback notice, the black canvas + grey patch, Apply, Back | Page draws; the patch draws; the step text reflects `CurrentStep` (it used to be written once at tree-build time — `GNNitCalibrationWidget.inl:509-517`) | `CloseNitsCalibration()` returns to Settings; the 15 s auto-revert is the HDR branch, not this one | **Left-clip check:** first inked column > 0 and no glyph cut at the left edge (the known defect in `gn_calib_screen.png`); `SDR 1/4 —` renders (em dash); no right-edge clip | `UI_SPEC` §6.6 + §6.8 + §8 S10; step DisplayName `GNNitCalibration.h:549`; first step `GNNitCalibration.cpp:647-649` | `Research/evidence/w10_calib_sdr1.png` |
| **A5** | `RC.capture_loading()` — `render_capture.py:1075` | The loading screen, built synthetically in PIE (nothing references it in production — its own header; audit G1): lockup, percent, progress bar, rain streaks, light pool | Lockup and percent drawn; **rain above the light pool** (the RHI red at HEAD is `rain 0 px above the lockup`); pool present | Not a menu: the gate is `CanDismissNow`, and audit G2 records that the documented recipe soft-locks in `NoSource`. The frame cannot prove dismissal; record it as an audit item | Lockup and percent legible; **no tick strip is in this screen's tree** — the loading audit's §3.2 checked every revision and found none; the strip's origin is `UNVERIFIED`, and `render_capture.capture_loading()`'s old note expecting one is stale; no left clipping | `_staging/roadmap/loading_screen_audit.md` §1 (there is no loading-screen section in `UI_SPEC` to quote) + §4; suite `NightWithGrandpa.Loading.Widget.RendersWithMeasuredContrast` | `Research/evidence/w10_loading.png` |
| **A6** *(optional)* | **None — add `RC.capture_pause()`**; `m.open_pause_menu()` (`GNMenuSystem.h:565`) | Pause over the night: game title, rows Продолжить / Настройки / Покинуть ночь, scrim | Page draws; scrim dims the world | `TriggerAction(RESUME)` → `menu world paused=0` (recorded) | Rows legible; focus visible | `UI_SPEC` §5.5 + §8 S8 — **deviation recorded:** the product page has 3 rows (`GNMenuWidget.cpp:2729-2731`), not the spec's 5 | `Research/evidence/w10_pause.png` |

---

## 4. Category B — HUD frames (PIE, `L_ParkNight`)

| ID | Owner (module:line) | What must be on screen | Q1 renders? | Q2 leaveable? | Q3 readable? | Spec source | Commit to |
|---|---|---|---|---|---|---|---|
| **B1** | `RC.capture_hud("night_hud_objective")` — `render_capture.py:1155`; **trigger to be added** right after the `[GNLog] autoplay OK` line | HUD early in the night: clock ~00:0x and the objective line «Дождись рассвета. Не дай Деду найти тебя.» inside its fade window | HUD draws (clock + objective) | n/a | Clock and objective legible at 1080p; only the clock carries numerals | `UI_SPEC` §5.2 + §8 S6; measured frames `Research/evidence/w87_hud_objective_visible.png` / `w87_hud_objective_gone.png` | `Research/evidence/w10_hud_objective.png` |
| **B2** | `RC.capture_hud("night_hud_t90")` — `pie_night.py:53` (90 s) | Base-loop HUD: **clock only**, objective gone, **no stamina bar** (collapsed) | HUD draws | n/a | Clock legible at `HudClockOpacity = 0.5f` (`GrandpaNightGameMode.h:736`); bar absent | `UI_SPEC` §1.3 (empty base loop), §3.3 hidden state, §8 S3/S4 — "bar is `Collapsed` in the base loop" is the single most important assertion | `Research/evidence/w10_hud_base.png` |
| **B3** | `RC.capture_hud("night_hud_chase")` — **event-gated on the live `chase start` line, +~2 s** (trigger to be added in `pie_night.play_night`) | Clock + the stamina bar visible during an active chase: 320×8, bottom-centre, 3-band colour, no numerals, no pulse unless <0.2 and held | Bar draws; not a blank strip | n/a | Bar reads as one gauge; current colour band legible; no numbers on it | `UI_SPEC` §3.3 + §8 S4; seams `GNHudWidget.h:169/174/180`, impl `GNHudWidget.cpp:447-453/455-466/468-481`; tests `GNHudWidgetTests.cpp:427-456/473-526/544-618/637-684`; ROADMAP Q10 | `Research/evidence/w10_hud_chase.png` |
| **B4** *(time-dependent)* | `RC.capture_hud("night_hud_t300")` — `pie_night.py:53` (300 s), **only if the night survives that long** | Clock at hour ≥5, amber direction; HUD otherwise empty | HUD draws | n/a | Clock legible; glyph core measured (w92: `119,115,102` at 05:05 vs `116,115,112` at 01:09 — amber direction compressed by the 0.5 opacity) | `UI_SPEC` §3.2 last-hour colour; AGENTS §4 clock row | `Research/evidence/w10_hud_clock_amber.png` |

**Operational note for B2/B4 and D3.** A surviving 360 s night is not guaranteed by
`gn.night.autoplay` alone: w93 run A was `Caught` at `elapsed_s=90.506`, run B was still alive
at 01:47 but the beat timed out. The w92 runE recipe — hold `S` for ~8 s from spawn, then
stand still — ended `night survived … elapsed_s=359.939 event=OnNightSurvived`. The pack has
no input automation, so either the operator holds `S` in the first seconds of the PIE night,
or the first run records a caught night (still evidence for chases/audio, not the 360 s
receipt) and a second attempt is scheduled. **Do not report a caught night as the 360 s
receipt.**

---

## 5. Category C — Result pages (PIE)

Both pages are deterministic to capture: `OpenNightResult(EGNMenuResult)` is
`BlueprintCallable` (`GNMenuSystem.h:606`). Capture it as a **page-state** frame; the
end-of-night **wiring** is proven separately by the real outcome line in D3
(`night survived … event=OnNightSurvived` / `night failed … outcome=Caught`) and by the
header's statement that `FinishNight` is the only caller (`GNMenuSystem.h:601-605`).

| ID | Owner (module:line) | What must be on screen | Q1 renders? | Q2 leaveable? | Q3 readable? | Spec source | Commit to |
|---|---|---|---|---|---|---|---|
| **C1** | **None — add `RC.capture_result("survived")`**; `m.open_night_result(unreal.EGNMenuResult.SURVIVED)` | Win page: title «Ночь пережита», subtitle «Вы дожили до шести утра.», rows «В главное меню» / «Выход» | Page draws; both rows present | Rows present; `TriggerAction(RETURN_TO_MENU)` outcome **recorded, not assumed** (it travels to `DestinationLevelName`, which may end PIE); packaged proof already exists (`w92_dawn_win_screen.png`, `w92_after_win_back_to_menu.png`) | Title/subtitle/rows legible; **no stats, score or retry** (GDD.md:45) | `GNMenuWidget.cpp:736-749` (title), `:3288-3295` (subtitle), `:2741-2742` (rows); GDD.md:45 | `Research/evidence/w10_result_survived.png` |
| **C2** | Same, `RC.capture_result("caught")`; `open_night_result(CAUGHT)` | Caught page: «Вас поймали», «Дед догнал вас.», same two rows | Page draws | Same as C1; packaged proof `w8b_packaged_caught.png` + `w8b_packaged_back_to_menu.png` | Legible; no stats/retry | Same lines; `w8b_packaged_caught.png` | `Research/evidence/w10_result_caught.png` |

---

## 6. Category D — Levels, navmesh, night, cutscene (measurements, not frames)

| ID | Owner (module:line) | What must be measured | Acceptance | Spec source | Evidence destination |
|---|---|---|---|---|---|
| **D1** | `LP.check_identity(short)` / `LP.run_all()` — `level_probe.py:89, :201` | Each of the 4 maps: way 1 `get_current_level().get_path_name()`; way 2 `GameplayStatics.get_current_level_name(world, False)`; way 2b literal `world.get_map_name` probed (expected absent, `world_has_get_map_name=false`); way 3 `world.get_name()` + the engine load line; actor census + map fingerprint | `pass = way1_pass and way2_pass and way3_pass` for **4/4**; `map_before` / `reloaded` recorded (park is the startup map and must not be reloaded — `Config/DefaultEngine.ini:3`); the raw strings for all three ways quoted, not just the booleans | AGENTS §3 trap 7 (assert three ways, load once); §2.4 | `w10a_master.json` → `data.levels`; quoted in the runtime receipt |
| **D2** | `NVP.agent_measure(w)` — `navmesh_probe.py:229-265`; visual: `execute_console_command(world, "showdebug navigation")` then `RC.shot("nav_showdebug_<map>")` during PIE | Live navmesh actor's `agent_radius` / `agent_height` per measured map (park, tower, home), expected **44 / 196**; the authored config line `Config/DefaultEngine.ini:936` re-read this session (`cfg_lines()`, `AGENT_CFG_LINE = 936`); the `showdebug navigation` overlay as corroboration | Numbers: 44/196 on every measured map, matching `authored_agent == [44.0, 196.0]`. Frame: only an R1/R3 image can show the debug canvas (R2 is 3D-only); if no route sees it, mark `UMG_CAPTURE_UNVERIFIED` and keep the numeric evidence — do not fake a frame | AGENTS §2.4 (verify with `showdebug navigation`) and §4 navmesh row | Numbers in `navmesh_probe.json` / `w10a_master.json`; frame `Research/evidence/w10_nav_showdebug_<map>.png` only if a route produced it |
| **D3** | `PN.play_night(watcher, identity)` + `PN.summarise` — `pie_night.py:151, :231` | One 360 s PIE night on `L_ParkNight` with a real pawn: `[GNLog] autoplay OK: front end dismissed…`; `playerstart SELECTED name=PlayerStart_0 loc=(2100.0,-2100.0,200.0)` (or the measured pick); `chase start` / `chase end` lines; `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events>0`; `night survived state=Win … elapsed_s≈360 event=OnNightSurvived`; `threat state ->` / `threat move request`; `music bed … started=1`; `voice play … played=1`; `voice manifest ok pairs=22 files=44 rejected=0`; `subtitle` lines; the `UEDPIE_0_L_ParkNight` line from the PIE session | `pawn_exists`, `pawn_not_at_origin`, `pawn_at_playerstart_xy` ≤200 cm, `night_survived`, `night_elapsed_s` ≈360, `chase_starts`/`chase_ends` ≥2, `cutscene_mirrored_gt0`, `playerstart_warnings_zero`; every check quoted as a field of `pie_night.json`, not paraphrased | ROADMAP §5 W10 row; AGENTS §4 PIE row | `pie_night.json` + the timestamped `.log.copy` line numbers in the runtime receipt |
| **D4** | `pwsh -File _staging\run_camcut_pie.ps1 -MapName L_HomeDawn` + `_staging/build/cutscene_camcut_pie.py` (per-sample `[GNCAM] t=` lines with `cine_rot`/`cine_loc`/`threat_loc`; verdict in `result_L_HomeDawn.json`) | `CS_03_Dawn` framing at **≥2 stations**. **Station A = the current authored station** `cine_loc = (1550, 60, 415)`, aim `(-4.19, 135.44)` — exists, shootable now. **Station B = the 500 cm pullback** `(1890, -305, 443)`, yaw `133.19` — **must be authored first** (cutscene-authoring lane). The 250 cm station `(1720, -123, 429)` is the thin bound, not the pick | Per station over the cut's samples: worst off-axis angle **≤ 17.7° half-FOV** with a positive margin; count of samples over; min/max; camera-static proof (`cine_loc` constant across samples); nearest-figure px. The AFTER2 measurement (6/55 over, worst **22.39°**, margin −2.21° at a re-aim) is why no single night certifies this shot — report the station's numbers, and a FAIL is a valid result | GDD.md:225-227 (CS_FINALE framing); `_staging/w23_CS03_FRAMING.md`; `_staging/w24_HOLD_SOLVE.md` (dolly table) | `Research/evidence/cutscene_camcut_pie/L_HomeDawn_*.png` + `result_L_HomeDawn.json`; verdict table in the receipt. **Preserve station A's frames before the station-B re-run — the harness overwrites `${MapName}_*.png`** |
| **D5** *(optional)* | Same harness, `-MapName L_ParkNight` / `L_FactoryNight` | `CS_01_Gate` / `CS_02_Factory` framing | Same arithmetic bar; CS_01 runtime playback is already proven (`mirrored_events=6`) | GDD.md:225-227 | `Research/evidence/cutscene_camcut_pie/` |

---

## 7. Category E — measurements the receipt must carry (not PNGs)

Every row here is a number or an exact string the runtime receipt must quote; a claim
without one is `UNVERIFIED`. Line numbers below are **re-derived in the wave's own session**
from the `.log.copy` — never inherited from this file.

| ID | Measurement | Source / owner | Acceptance — what the receipt must state |
|---|---|---|---|
| **E1** | **Map sizes** (4 `.umap`) | `Get-Item Content\GrandpaNight\Maps\L_*.umap \| Select-Object Name,Length,LastWriteTime` in the wave session | Four byte sizes **and** mtimes, measured now. Last-known values are history only: Park 674 835 B, Factory 449 064 B, Tower 246 340 B, Home 201 263 B (AGENTS §4, 2026-12-07) — do not re-quote them as current |
| **E2** | **Live navmesh agent values** | `navmesh_probe.agent_measure`: `agent_radius`, `agent_height`, `source`, per measured map; plus `level_probe.cfg_lines()`'s `supported_agents_936` line and `authored_agent` | `44 / 196` on every measured map; the config line re-read this session; a mismatch is a red, not a rounding |
| **E3** | **Navmesh coverage / islands / adjacency** | `navmesh_probe.measure`: `summary.primary_grid`, `on_mesh`/`tested`, `islands_geometric` at the three z tolerances; park `adjacency.links`/`tested` | Coverage per map; islands reported as a **geometric upper bound**, never as the navmesh graph; path adjacency valid **only** if the park control returned links > 0 — otherwise "skipped, instrument broken", exactly as `navmesh_probe.py:404-409` records |
| **E4** | **Identity strings** (per map) | `level_probe.check_identity`: `way1_current_level`, `way2_get_current_level_name`, `way2b_note`, `way3_world_name`, `way3_log_count`, `pass` | All four `pass: true`; the raw path/name strings quoted; `world_has_get_map_name` value stated |
| **E5** | **Night log line IDs** | `pie_night.Watcher` counts + `lines` (`pie_night.py:55-71, :231-285`); the `.log.copy` | Exact strings with counts and line numbers, including: `[GNLog] autoplay OK: front end dismissed, world unpaused.`; `playerstart SELECTED name=…`; `chase start …` / `chase end … outcome=…`; `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=…`; `night survived state=Win … event=OnNightSurvived` (or `night failed … outcome=Caught`); `threat state -> …`; `threat move request …`; `music bed clip=… started=1`; `voice play id=… played=1`; `voice manifest ok pairs=22 files=44 rejected=0`; `subtitle …`; `[GNLog] menu page=… rows=…`; `menu state=MainMenu paused=1` |
| **E6** | **Settings numbers** | `capture_settings()` fields: `scroll_offset`, `scroll_end`, `at_end`, `back_returns_to_main_menu`, `state_after_back`; product log `menu page=… rows=…` | `at_end` true; `back_returns_to_main_menu` true; measured row count (expected 24 at HEAD) and the legend line count = `AGNCharacter::ControlLegend().Num() + 1` (10 at HEAD; the DEFEND worktree adds a verb, so read the number, do not hardcode 9 — `GNMenuWidgetTests.cpp:4970-4972`) |
| **E7** | **HUD numbers** | The HUD frames' pixels (`C.png_metrics`, `w10a_common.py:615`) + the clock-glyph core sample | Clock glyph core RGB at base and at hour ≥5; per-frame mean/crush so "dark scene" is distinguishable from "nothing rendered" (`Research/CAPTURE_EXPOSURE_ARTIFACT.md`); bar presence recorded as a boolean from the frame |
| **E8** | **Calibration numbers** | `capture_calibration()` (to be added): `GetCurrentStep()`, its DisplayName text, `IsHDRAvailable()`, the SDR fallback notice visibility; the frame's first-inked-column x and right-edge fit | `CurrentStep == SDR_SetBlackPoint` (`GNNitCalibration.cpp:647-649`), text `SDR 1/4 — Scene Level (black point)`; HDR unavailable; left-clip numbers, not an opinion |
| **E9** | **Result numbers** | `capture_result()` (to be added): `GetNightResult()`, title/subtitle strings, `rows=`, post-`TriggerAction(RETURN_TO_MENU)` state | Both outcomes captured; strings match the product (`GNMenuWidget.cpp:736-749`, `:3286-3301`); the leave row's destination recorded, not assumed |
| **E10** | **CS_03 numbers** | `result_L_HomeDawn.json` `verdict` + the `[GNCAM] t=` samples | Per station: samples, worst off-axis deg, count > 17.7°, min/max, `cine_loc` static check, nearest-figure px; station B's authoring state named if it could not be shot |
| **E11** | **Suite counts per population** | `run_w10a.ps1`'s `run_suite.ps1 -Tag w10a_rhi -Rhi`; the nullrhi population from the same build | Found / Success / Fail / **MISSING** for each population, counted from the run's own `Test Completed` lines; never pair a count from one population with a delta from the other (AGENTS §3 trap 5). **Receipts at 2026-12-07 23:14:** nullrhi **302/301/1** (`_staging/testrun_gate_baseline_nullrhi.log.copy`, Found 302, only red the by-design chase test — this is the gate lane's baseline, the newest nullrhi run); RHI **309/308/1** (`_staging/testrun_renderfix3_rhi.log.copy`, banner `:3608`, only red `:6152` the by-design chase test). The older 287/286/1 (nullrhi) and 294/291/3 (RHI, two render reds) are history — the render reds were fixed and verified by w12 |
| **E12** | **Build / cook receipts** (wave gate, not a frame) | `_staging\w8b_build*.log` style: `Result: Succeeded`; `w8b_cook.log` style: `BUILD SUCCESSFUL` + `EXITCODE=0`; archived exe sha256 vs built | Exact log lines quoted with file:line; archive byte-compare if the wave carries the release step |

---

## 8. Required pack additions before the wave runs

These do not exist today. Each is small; without them the corresponding row cannot be
produced, and a faked frame is worse than an `UNVERIFIED` row.

| # | Addition | Where | Serves |
|---|---|---|---|
| 1 | `capture_calibration()` — open Settings, `open_nits_calibration()`, shot, `close_nits_calibration()` | `render_capture.py` (new; mirror `capture_loading`'s build/verify shape) | A4 |
| 2 | `capture_result(result)` — `open_night_result(EGNMenuResult)` + shot + recorded `TriggerAction` | `render_capture.py` (new) | C1, C2 |
| 3 | `capture_pause()` — `open_pause_menu()` + shot + `TriggerAction(RESUME)` | `render_capture.py` (new) | A6 (optional) |
| 4 | Event-gated HUD: capture on `autoplay`/`chase start` lines, not only at 90/300 s | `pie_night.play_night` (`:191-215`) | B1, B3 |
| 5 | `showdebug navigation` capture during PIE | `navmesh_probe.py` or the PIE phase | D2's visual corroboration |
| 6 | `nav_factory` phase (or an agent read inside Factory identity) | `w10a_master.py` | D2 on Factory |
| 7 | Correct the stale SUMMARY line "UMG in CaptureViewport" | `w10a_master.py:226-228` | the receipt's honesty |
| 8 | Preserve CS_03 station-A frames before any rerun | operator step, before D4's second station | D4's ≥2-station evidence |
| 9 | Correct `capture_loading()`'s stale shot note ("the 0%..100% tick strip must be legible") — the audit's §3.2 measured no tick widget in the screen | `render_capture.py:1146-1148` | A5's acceptance wording |

Also record, for the receipt: the probed route verdict from `probe_summary()` /
`umg_unverified_reason()` (`render_capture.py:548, :568`) — `UMG_ROUTE_FOUND`,
`UMG_ROUTE_UNAVAILABLE` or `NO_MCP` — for every UI row. If the verdict is not
`UMG_ROUTE_FOUND`, the frame that gets judged is the `_win.png` window candidate, and it must
be labelled as such.

---

## 9. Run order and the receipt

1. Preconditions: lint `PASS` with 0 findings, one gated Editor build `Result: Succeeded`,
   no other lane writing `Source/`/`Config/`/`Content/`, no `UnrealEditor` running.
2. Launch 1: `run_w10a.ps1 -BuildLog <build.log>`. Watch `pump=YES`, then the phase line.
3. During PIE: if a surviving 360 s night is required, apply the w92 runE input recipe
   (hold `S` ~8 s); otherwise record the caught night and schedule a second attempt.
4. After launch 1: read `w10a_master.json`; triage frames; copy the survivors into
   `Research\evidence\` with the filenames in this list.
5. Launch 2: `run_camcut_pie.ps1 -MapName L_HomeDawn` for station A; preserve the frames;
   author station B (cutscene lane); re-run and preserve both stations.
6. Render gate: open every committed frame with native `Read`; answer Q1/Q2/Q3; record
   `image path + verdict` per row.
7. Suite: the wrapper already ran the RHI population; report both populations counted from
   their own `Test Completed` lines (E11).
8. Write the runtime receipt citing **only** fields/lines this wave measured. Anything that
   could not run is marked `UNVERIFIED` with the reason, not omitted.

---

## 10. Row counts

| Category | Required | Optional | Rows |
|---|---|---|---|
| A — UI screens | 5 (A1–A5) | 1 (A6) | 6 |
| B — HUD frames | 4 (B1–B4; B4 time-dependent) | 0 | 4 |
| C — Result pages | 2 (C1–C2) | 0 | 2 |
| D — Levels / navmesh / night / CS_03 | 4 (D1–D4) | 1 (D5) | 5 |
| **Shot rows total** | **15** | **2** | **17** |
| E — Receipt measurements (not PNGs) | 12 (E1–E12) | 0 | 12 |
| **All rows** | **27** | **2** | **29** |
