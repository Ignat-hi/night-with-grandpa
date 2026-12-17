# AGENTS.md — Night with Grandpa (Ночь с Дедом)

> ---
>
> **📌 STATUS OF RECORD — 2026-12-17.** The status and plan of record is
> **`docs/ROADMAP.md`** (truth-folded 2026-12-17). This file is orientation and rules; where a
> number below disagrees with ROADMAP §2/§3.2, ROADMAP wins.
>
> **w28 wave — folded 2026-12-17 (read-only probes: NO `Source/`/`Config/`/`Content/` change — the build
> and suite counts of record stay the w25 numbers **407 / 406 / 1** and **414 / 413 / 1**, MISSING 0;
> nothing was rebuilt).** Receipt `_staging/roadmap/w28/w28_wave_receipt.md`. ✅ **Factory rotator census
> PASS** (`_staging/roadmap/factory_rotator_probe.json` 106 557 B sha256 `08e0f31e…`, pid 6648, nullrhi;
> first run through `w28/run_w28_nullrhi.ps1`): actors 227, StaticMeshActor 196, SpotLight 6, `AAA_Task_00..05`
> 6/6 at (roll −0.0, pitch −62, yaw 18) z 1502.808, 109/109 `AAA_*` StaticMeshActors yaw-only, bounds fit
> 196/196 (max resid 0.001 cm), 1 suspect `SM_FactoryFloor` roll 90 = the w27 floor flip, errors 0.
> ✅ **Tower 13-rotator post-5.9 liveness PASS** (`w28/w28_tower_rot_probe.json` 11 816 B sha256 `3b278247…`,
> pid 15748): 13/13 plan labels match `_staging/w42_tower_fix_plan.json` `new` at drot 0.0000 / dloc 0.0000,
> 77 StaticMeshActors, 0 non-plan tilt, 0 labels removed/added, errors 0 (run 1 compared against the pre-fix
> w42 census `rot` and gave 13 false FAILs — kept as `w28_tower_rot_probe_run1_wrongexpect.json`).
> ✅ **Mining R2/R3/R4/R9 resolved as already fixed** (`6899209`, `7203739`, `47e974c`; AGENTS §2.5 carries
> the `a2c685c` resolution). ✅ **Docs truth:** `docs/topic/known-false-claims.md` §43 and the ROADMAP P2 AI
> bullet rewritten to the w26 GAP-19 attempt-16 certified state (walk reach 1650 cm bracket 1625/1675, sprint
> 4950 bracket 4925/4975, crouch 742.5 Wander, blocked 5/5 across 35/123 bearings, R-A confirmed); the Tower
> 13-rotator and Factory rotator P2 bullets closed.
>
> **w27 wave — folded 2026-12-17 (content-only: NO `Source/`/`Config/` change — the build and suite
> counts of record stay the w25 numbers **407 / 406 / 1** and **414 / 413 / 1**, MISSING 0; nothing
> was rebuilt).** Six Content files changed (2 meshes, 4 maps); receipt
> `_staging/roadmap/w27/w27_wave_receipt.md`. ✅ **w27_fix PASS** (`w27_fix_result.json` 129 048 B
> sha256 `645c9a8e…`, pid 28204, nullrhi): the five w26 GAP-17 findings fixed — Nanite disabled on
> `SM_industrial_wall_lamp` + `SM_modular_factory_facade` (grime slots kept), park 198 `AAA_*`
> scatter props → roll 0 / pitch 0 / yaw = plan yaw (post-scan nonzero pitch/roll = 1, Moonlight),
> Factory `AAA_Task_00..03` z −60 → 1502.808 + `AAA_Task_00` props 900/1400/22/46/2400/true/true,
> HomeDawn `BP_Threat_C_0` → roll 0 / pitch 0 / yaw −50.8. ✅ **Factory floor root cause + fix:**
> `SM_FactoryFloor_v2` roll −90 → +90 (Y-up mesh was face-down; single-sided `M_Concrete002_Ground`
> culled → SkyAtmosphere ground); ablation 8/8 only `floor_flip` restores it; `w27_floor_fix` PASS
> (reload readback roll 90, bounds z [−4.480, 1.082]). ✅ **"Preview" watermark = engine Preview
> Shadows Indicator** (`LightRendering.cpp:1948`, `LightFunctionRendering.cpp:291`,
> `ShowFlagsValues.inl:343`; texture `/Engine/EditorMaterials/PreviewShadowIndicator`); all lights
> STATIONARY with no built lighting (0 `MapBuildData` bytes in 4 maps) → `w27_mobility_fix` PASS
> changed **52** direct lights → MOVABLE (Factory 19, Park 12, Home 10, Tower 11; skylights stay
> STATIONARY; reload readback all maps). ✅ **RHI re-captures 4/4 maps PASS** (Factory 3/3, Park 4/4,
> Home 1/1, Tower 1/1) + native-`Read` PASS (watermark gone); final verify probe (pid 7816)
> `GAP17PROBE VERDICT PASS ok=1 errors=0 all_maps_identity_ok=True`.
>
> **w26 wave — folded 2026-12-17 (NO `Source/` change: the build and suite counts of record
> stay the w25 numbers **407 / 406 / 1** and **414 / 413 / 1**, MISSING 0; nothing was rebuilt).**
> ✅ **GAP-19 PIE certification PASS — attempt 16: `GAP19 VERDICT: PASS arms=11 passed=11
> failed=0 void=0 heard_mode=sense mismatches=0`** (`gap19_pie_result.json` 31 763 B sha256
> `f8c60ca5…`, log copy `gap19_pie_20261217-104716.log.copy`, wrapper
> `_staging/roadmap/w25/w25_gap19_wrapper5.log:81`; receipt
> `_staging/roadmap/w26/w26_gap19_receipt.md`). Measured through the real
> `UAISense_Hearing::ReportNoiseEvent` path in PIE on `L_ParkNight`: walk reach 1650 cm (1625
> heard / 1675 not), sprint reach 4950 cm (4925/4975), crouch 742.5 keeps Wander, walk→Stalk
> only, sprint→Charge, give-up 14.0096 s, blocked noise heard 5/5 across 35 of 123 blocked
> bearings (no occlusion — ruling R-A confirmed). Driver edits in w26: M6A w1 ladder, 20 s
> plan wait, session-A order `M0, M6A, M7C, M1`, M4 ring + actor-ray probe (123 bearings).
> ✅ **GAP-17 residual editor probe PASS** (read-only; `verdict=PASS errors=0
> all_maps_identity_ok=True`, editor pid 5580, engine `5.9.0-60738873+++UE5+Release-5.9`,
> result `_staging/roadmap/w26/gap17_probe/gap17_probe_result.json` 88 124 B; receipt
> `_staging/roadmap/w26/w26_gap17_probe_receipt.md`): (1) `M_Tower_Glass_Grime` is
> `BLEND_TRANSLUCENT` on two Nanite-enabled meshes (`SM_industrial_wall_lamp` slot 1,
> `SM_modular_factory_facade` slot 3) → a real incompatibility, fix owed; (2) the Factory
> floor IS bound to `/Game/Art/AC_Concrete002/M_Concrete002_Ground` (component_override +
> mesh slot) — the unbound-slot attribution is refuted; (3) the six Factory spotlights'
> pitch −62 is the authored aim, but `AAA_Task_00..03` sit at z = −60 (below the floor slab;
> 04/05 at 1502.81) and `AAA_Task_00`'s properties are deviant (14.11/1000/0/44/6500/false vs
> 900/1400/22/46/2400/true); (4) HomeDawn `BP_Threat_C_0` live rotation roll 180 / yaw 180 at
> (624,1197,348), delta −129.2° vs intent −50.8°; (5) park rotators non-vacuous: 314 scanned,
> 199 nonzero = 198 `AAA_*` scatter props + Moonlight; all 198 props are pure-pitch forms =
> plan yaw written into pitch by the pre-`a2c685c` positional
> `unreal.Rotator(entry["pitch"], entry["yaw"], entry["roll"])` in `art_pass_park_v2.py`
> (180/180 v2-plan actors quaternion-equal to pitch = plan yaw) — rotation fix + park
> re-Read owed.
>
> **w25 merged gate — folded 2026-12-17.** The merged w25 tree measures
> **407 / 406 / 1** (`-nullrhi`) and **414 / 413 / 1** (RHI), both MISSING 0, one by-design red each;
> the roster is **+2 added / 0 removed** against w24 (`GrandpaNight.Difficulty.RainMaskingFactorWiring`,
> `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws`, green in both populations); lint
> **PASS 0/77**; build `Result: Succeeded` (UBA 253.04 s). Delivered: difficulty selection row
> (`EGNSettingKind::Difficulty` after `SubtitleScale`, ordinal 18; EN «Difficulty» / RU «Сложность»)
> + rain-masking consumption wired (`ResolveRainMaskingFactor`, `GrandpaNightGameMode.cpp:692-704`);
> GAP-13 D2 residual closed (`DestroyIfInWorld(CarouselVoice);`, `GNAudioDirector.cpp:801`);
> Q8/HUD-clock/D2 comment sweep; byte-level language test guards; 21 stale docs claims applied per
> `_staging/roadmap/w24/audits/docs_stale_claims_plan.md`; GAP-18 provenance tooling
> (`_staging/roadmap/render_provenance.py`, `scripts/check_render_provenance.py`, 246 legacy
> waivers, 26 tests OK); GAP-17 native-`Read` verdicts (Tower/Home AFTER PASS, Factory floor flat
> grey FAIL). Gate receipt `_staging/roadmap/w25/w25_gate_receipt.md`.
>
> **History — earlier folded trees:** w24 **405 / 404 / 1** and **412 / 411 / 1** (+1
> `GrandpaNight.Voice.LanguagePersistsToAnIniFile`; gate receipt `_staging/roadmap/w24/w24_gate_receipt.md`);
> w23 **404 / 403 / 1** and **411 / 410 / 1** (+3
> `NightWithGrandpa.Cutscene.PlayAnim*`); w22 **401 / 400 / 1** and **408 / 407 / 1** (+5: 2
> `GrandpaNight.SpatialDownmix.Kernel*` + 3 `NightWithGrandpa.Cutscene.Skip*`); w21
> **396 / 395 / 1** and **403 / 402 / 1** (+5 `GrandpaNight.MetaSound.*`); w18 **356 / 355 / 1**
> and **363 / 362 / 1**. The suite numbers in the w18/w19/w21/w24 blocks below describe those trees;
> they are not superseded facts about w25. **W12 delivered 2026-12-10:** cook inclusion at
> `Config/DefaultGame.ini:209`, both MetaSound seam branches proven in packaged Development
> archives, **`_ship\W21` is the current release archive**
> (`_staging/roadmap/w12/w12_release_receipt.md`). ⛔ Still owed: no human listen.
>
> **The merged w18 tree is compiled and suite-green in both populations:**
> - `-nullrhi`: **356 found / 355 Success / 1 Fail, MISSING 0** — `Found 356 automation tests`
>   at `_staging/testrun_w18merged_nullrhi.log.copy:2842`; 356 `Test Completed.` = 355
>   `Result={Success}` + 1 `Result={Fail}` (red `:5792`, the by-design chase-geometry test);
>   runner `_staging/w18merged_nullrhi_runner2.log:27-34` (`found 356 / verdict 356 / MISSING 0`).
> - RHI: **363 found / 362 Success / 1 Fail, MISSING 0** — `Found 363 automation tests` at
>   `_staging/testrun_w18merged_rhi.log.copy:3646`; 363 `Test Completed.` = 362
>   `Result={Success}` + 1 `Result={Fail}` (red `:6637`, the same by-design test); runner
>   `_staging/w18merged_rhi_runner2.log:43-50`. ⚠ The populations are never paired; the 7-test
>   gap is the render roster, which `-nullrhi` never lists.
> - **Equal to HEAD `29ec890`'s counts exactly** — independently re-counted this session:
>   `_staging/testrun_w20final_nullrhi_nullrhi.log.copy` = 356/355/1 and
>   `_staging/testrun_w20final_rhi_rhi.log.copy` = 363/362/1 — so the w18 wave is suite-neutral.
>   **The 2026-12-07 banner below (287/286/1, 309/308/1, gate baseline 302/301/1) is history, not
>   the current state.** Its "none of it has been compiled, run or rendered" sentence about w17
>   is likewise superseded — both waves are compiled and certified.
>
> **The w19 tree is compiled and suite-green in both populations (2026-12-10):**
> - `-nullrhi`: **391 found / 390 Success / 1 Fail, MISSING 0** — banner at
>   `_staging/testrun_w19gate2_nullrhi.log.copy:2835`; 391 `Test Completed.` = 390
>   `Result={Success}` + 1 `Result={Fail}` (only red `:6125`, the by-design chase-geometry test);
>   wrapper `_staging/w19gate2_suite_nullrhi.log:21-29`.
> - RHI: **398 / 397 / 1, MISSING 0** — banner `_staging/testrun_w19gate2_rhi_rhi.log.copy:3605`;
>   398 = 397 + 1 (only red `:6929`, the same by-design test); wrapper
>   `_staging/w19gate2_suite_rhi.log:36-44`. ⚠ Never pair the two populations; the 7-test gap is
>   the render roster.
> - Roster vs the w18 baseline: **+35 added / 0 removed in both populations, all 35 green.**
> - Gate: build `Result: Succeeded`, fully gated (`_staging/roadmap/w19_gate_build3.log:201`);
>   lint **PASS 0/76, exit 0** (`_staging/lint/lint_report.txt`, GeneratedUtc 2026-12-09T21:23:28Z).
>   Receipt `_staging/roadmap/w19_gate_receipt.md` — its stale-UHT misdiagnosis is preserved as a
>   retraction; a §10 lead correction records the real defect (a class-case typo,
>   `UGNSPatialDownmixLibrary` vs the product's `UGNSpatialDownmixLibrary`, byte-proven).
>   The w18 numbers above remain that wave's receipts — **ROADMAP §2 carries the current counts.**
>
> **w19 editor pack + the material defect it exposed:** ten bounded editor stages ran (9 PASS /
> 1 UNVERIFIED — `credits_capture`: page reached and Back works, but the MCP UMG route returned no
> image payload, so no `menu_credits.png` exists and the screen is unjudged). The pack also found
> a **real product defect: 14 `LevelMats` fail `PCD3D_SM6` compile because every
> `TextureSampleParameter2D` kept its Color sampler type** — UE substitutes Default Material, and
> the lead's native-`Read` gate sees the default-texture checker on Tower/Home walls and a flat
> grey Factory floor (park is the one fully-textured frame). ✅ **Fixed and verified the same
> night:** `sampler_type_for()` added to `_staging/build/ingest_level_materials.py` (+21 lines);
> the 14 live assets repaired and saved (`W20 LMATS VERDICT: PASS fixed_materials=14
> nodes_changed=39 saved=14 compiled_failures=0`); a fresh process reads back `nodes=53 bad=0`;
> the four after-fix frames PASS with **0** `Failed to compile Material` lines (was
> **15/23/29/73**), and the lead's eyes gate now shows planks/plaster on Home and
> concrete/metal on Tower — the checkerboard is gone. Receipts
> `_staging/roadmap/w19_editor_receipt.md`, `_staging/roadmap/w20/w20_levelmats_receipt.md`.
> The same pack closed two other open items: its `pie_carousel` stage PASSed with
> `Carousel_Running` played at the anchor, and its `cs03_reshoot` frames plus the lead's
> by-eye labels over all **44 unique frames** give **`EYES_COUNT VERDICT: PASS
> eyes_clearly=43 eyes_incl_slivers=43 N_unique=44`** against the unchanged 17/20 bar —
> P1-4's CS_03 verdict exists (`_staging/roadmap/w19_cs03_eyes_receipt.md`).
>
> ✅ **Release recook landed — `_ship\W21` is the current archive (2026-12-10, W12).**
> `_staging/roadmap/w12/cook_w12_Shipping.log`: `BUILD SUCCESSFUL`, `EXITCODE=0`, 211.24 s;
> artifacts `PRESENT` (launcher 174 080 B, sha256 `DAFBE108…`; Shipping exe **191 028 224 B**,
> sha256 `93E4CF7A…`, byte-identical to the built binary; `pakchunk0-Windows.pak` **12 565 019 B**,
> sha256 `17AC4833…`), and the utoc audit reads **8** `/Game/Audio/MetaSound` + **46**
> `/Game/Audio/SFX` file entries where W18 had **0/0** (+7 616 146 B, bounded). Both seam branches
> are proven in packaged Development builds (A `usable=1` + 4 `metasound play`; B one-shot
> `missing … falling back` + WAV `surface step`); receipt `_staging/roadmap/w12/w12_release_receipt.md`; ROADMAP §2.
> **History — the 2026-12-09 W18 recook, kept as the state it described:** `_staging/w18_cook_w3.log`
> tail: `cook EXITCODE=0`, artifacts `PRESENT` (launcher 174 080 B, sha256 `DAFBE108…`;
> `pakchunk0-Windows.pak` 12 544 539 B, sha256 `236F06D3…`), `RESULT cook=ok artifacts=ok
> smoke_alive=True menu_lines=0`; ROADMAP §2 recorded the staged exe byte-identical to the built
> binary. ✅ **The packaged NIGHT over `_ship\W18` was DELIVERED after that recook (2026-12-09,
> packaged-night lane):** full loop menu → «Играть» → night → clock 06:00 on the «Ночь
> пережита» page → «В главное меню», pacing ≈79.5 s/game-hour, artifacts re-hashed before
> launch — **screen-proven only** (Shipping compiles logging out), player stood still through
> both chase windows, so evasive play is not proven. Receipt
> `_staging/roadmap/w19_packaged_night_receipt.md`; ROADMAP §2/§6.4.
> The 2026-12-07 waypoint `_ship\Roadmap` must not ship.

> ---
>
> **Lean entry point.** Orientation, rules, and pointers. Everything else lives in
> `docs/topic/`. If a fact is not here, it is in a topic file — do not re-derive it.
>
> Rewrite 2026-09-28, truth pass 2026-09-29, **second truth pass 2026-09-30**, **third truth
> pass 2026-10-01**. The previous AGENTS.md was 320 lines mixing rules, current state, per-topic
> reference and retracted claims. It is now a lean entry point of orientation; the detail moved to
> `docs/topic/` (9 files) with its evidence intact. Nothing was deleted — including the
> retractions, which are preserved as retractions, not as silence.
> **Truth audit:** `Research/DOCS_TRUTH_AUDIT.md` · **Retractions:** `docs/topic/known-false-claims.md`
> · **Pass 2:** `Research/docs_update_2026-09-30.md` · **Pass 3:** `Research/truth_pass_2026-10-01.md`
>
> ⛔ **If you are here to check whether a number is safe to quote, this is the state as of
> 2026-10-01 night.** **The suite is GREEN in both populations** — 178/178 under `-nullrhi`,
> 184/184 with RHI up. Six of the defects the 10-01 pass found are **fixed and committed**:
> the anim thrash (`2018c69`), the fall-death contract (`3771bca`), `L_HomeDawn`'s missing
> stairwell destination (`d220efd`), the last two render failures (`b57cef6`), the
> unobserved escalation ladder (`ff6c9c1` — Stalk and Charge are now SEEN running), and the
> uncalled cutscenes (`8bd1597` — the three Sequencers now have a caller and a payload
> mirror, `mirrored_events=6` proven in PIE at `79c43d0`). ✅ **A full 360 s PIE night on
> `L_ParkNight` now passes with every system live** — real pawn at the authored PlayerStart,
> threat navigating on-mesh, both chases to full duration, dawn and a win, four TTS lines with
> sub-0.2 ms subtitle drift, and **one** `threat anim play` against 24,829 before the fix.
> Receipt: `Research/evidence/pi_parknight_cutscene_2026-10-01.md`. Still open: the cutscenes
> now **have** camera cuts (bound, §4 — corrected 2026-12-07), but their **framing quality** is
> unproven, and the other three levels have no PIE run this session. Read §4
> before quoting §4.

> ---
>
> **📌 TRUTH PASS — 2026-12-07, HEAD `b0cb55e`.** Status/plan of record: **`docs/ROADMAP.md`**.
> Suite of record: **287 found / 286 Success / 1 Fail**, `-nullrhi`, **MISSING 0**
> (`_staging/testrun_w9_final2_nullrhi.log.copy` — the DEFEND final tree; banner `:2844`,
> the only red `:5287` is the by-design chase-geometry test). **RHI at the render-fix wave
> (2026-12-07 evening, w12): 309 found / 308 Success / 1 Fail, MISSING 0**
> (`_staging/testrun_renderfix3_rhi.log.copy`; banner `:3608`, the only red `:6152` is the
> by-design chase-geometry test; both former render reds are **Success** at `:7930`/`:8179`,
> receipt `_staging/roadmap/w12_render_fix_receipt.md`). **The earlier w9 wave measured 294
> found / 291 Success / 3 Fail, MISSING 0, and was NOT green — but its two render reds are
> DIAGNOSED, not undiagnosed product regressions**
> (`_staging/roadmap/render_fail_diagnosis.md`): `Menu.Widget.RendersPixels` was **INSTRUMENT** —
> the accent bar WAS drawn at x=72..74, 3 px, `(31,17,18)` R-B +13 against the slab's −4, and the
> menu render was byte-identical to the last green run; the probe read an unpainted widget's
> `GetCachedGeometry()` = `0.0×0.0`. `Loading.Widget.RendersWithMeasuredContrast` was
> **STALE-TEST + INSTRUMENT plus ONE measured product shortfall** — `:2281` demanded one
> sub-floor cluster against the seven-ring alpha falloff designed 2026-12-06, `:2422`'s rain
> band was calibrated for a transfer the loading camera does not apply
> (`bUseGammaCorrection=true`), and the pool centre really measured **1.72:1** where the
> product's own comment claimed **2.44:1**. w12 fixed both — the pool now measures **2.50:1**
> (`:7948`) and the pool assertion is sabotage-proven
> (`_staging/testrun_sab1_rhi.log.copy:7952-7953`). The 294/291/3 source is kept as history:
> `_staging/testrun_rhi_w9_rhi.log.copy` (`:6230`/`:7991`/`:8237`), wrapper VERDICT
> `_staging/w9_suite_final_rhi.log:36-63`, independently re-counted in
> `_staging/roadmap/suite_rhi_parity.md` §2/§4. **Newest `-nullrhi` run (gate lane baseline —
> not a final gate result): 302 found / 301 Success / 1 Fail, MISSING 0**
> (`_staging/testrun_gate_baseline_nullrhi.log.copy`; banner `:2833`, only red `:5359` = the
> by-design chase-geometry test).
> **Previous receipt, kept as history:** 270 / 269 / 1 (`_staging/testrun_w99e1_nullrhi.log.copy:2850`);
> pre-E1: 270 / 268 / 2, cloth red (`_staging/testrun_w99w5_nullrhi.log:2862`, `:3876`);
> the pre-HUD `_staging/testrun_w9_final_nullrhi.log.copy` gives the same 287/286/1 (banner
> `:2891`, red `:5336`).
> Engine: **UE 5.9** (`NightWithGrandpa.uproject:3`,
> `ce1fa9e`, CL 60738873); ⛔ **"5.9 runtime verification has NOT been run" was true when this block
> was written and is SUPERSEDED by the P0-2 banner directly below (2026-12-08)** — the 5.8-era
> runtime receipts above remain history.
>
> ✅ **P0-2 RUNTIME ACCEPTANCE — DELIVERED 2026-12-08 (editor wave, night run 2).** A **360.010 s**
> PIE night on `L_ParkNight` reached `OnNightSurvived` with the **authored pawn** and a genuinely
> evasive player — **not** the degenerate run 1, whose outcome line existed while the threat never
> moved (kept as history). Receipts: JSON `_staging/roadmap/w10a/w10a_night2.json` (93 769 B,
> finished 2026-12-08 05:35:02), log copy
> `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy` (665 429 B), wrapper
> `_staging/roadmap/w10a/w10a_night2_wrapper_run2.log:150` `driver_finished=True night_ok=True`;
> full receipt `_staging/roadmap/editor_wave_receipt.md` §A3 follow-up. Measured: outcome `:4607`
> `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.010
> event=OnNightSurvived`; pawn `GNCharacter_0` at `(0.0,-1000.0,101.3)`
> (`:3729` `PIE pawn GNCharacter_0 at [0.0, -1000.0, 101.3] (dist_xy=0.0 cm from PlayerStart_0,
> dz=-1.8)`), GameMode census `:3678` `playerstart SELECTED label=PS_Ignat
> name=PlayerStart_0 … engine_would_have_picked=PlayerStart_1`; nav readiness **logged before PIE** —
> `:3563` `attempt=1 … ok=False (point is off the navmesh)` → `:3612` `attempt=2 t=5.0s ok=True` →
> `:3728` PIE-world `ok=True` (the pre-PIE navmesh race is now caught, not inherited); evasion
> `ticks=28465 move_ticks=28465 walk_ticks=19939 sprint_ticks=8526 idle_ticks=0 min_dist_cm=336.3`;
> both beats resolved against a **moving** threat — CHASE_1 `:3864`→`:3941` (contact 4007→1588 cm,
> `threatState=Wander`→`Charge`, threat travelled **4 628.8 cm**), CHASE_2 `:4251`→`:4324` (contact
> 5227→7490 cm, threat travelled **3 124.4 cm**), `threat_moved_in_a_chase=true`; **first live PIE
> observation of the escalation ladder** — Charge at **58.1 s** (`:3885`), Stalk at **82.4 s**
> (`:3965`; the 97.6 s `:4135` line is the *second* Stalk onset, not the first); cutscene `:3801`
> `mirrored_events=7`; audio log fields `voice_play=15 music_bed=2 subtitle=18` — a human listen is
> still owed. A4 renders: menu and settings-top window frames **PASS** by native `Read`,
> settings-bottom **NOT PROVEN** (`scroller_found=false`), loading screen not captured.

> ---
>
> 🔧 **W17 IMPLEMENTATION WAVE — 2026-12-08 (folded by the docs pass).** Nine source lanes landed in
> the **working tree**: P1-2 night retune (EIGHT — `RealSecondsPerGameHour = 80.0f`, 480 s), P1-3
> CS_03 staged hold, G-2 HUD widgets (battery / listen vignette / crouch / stamina scale), G-5
> narrative notes + phone beats, G-4 difficulty data layer, P1-9 PhysicsAsset Plan B-C++
> (`UGNPhysicsAssetLibrary`), cloth-test hardening (Q1-Q4), **P1-7 real materials ingest PASS 47/47**,
> and the G-10 ensure triage (84 bundles / 58 processes / 7 defects; D2 open product). The GDD lane
> closed **G-1** and applied the **P1-3 HOOD** wording. ⛔ **None of it has been compiled, run or
> rendered.** The suite numbers in this file (302/301/1 and 309/308/1) were measured by the gate lane
> **before** this wave; `Source/` has changed since, so **they do not certify the current tree**. The
> merged build+suite lane must re-count from its own `Test Completed` lines. **History (this w17 paragraph is kept as history — all three items closed later):** P2-10 MetaSound wiring — WIRED in w21 (`_staging/roadmap/w21/w21_wave_receipt.md`) and cooked in W12 (`_ship\W21`, `_staging/roadmap/w12/w12_release_receipt.md`); V5.5 HUD/menu render gates — PASS in w18 E2 (4/4 each); CS_03 re-shoot — w19 (`eyes_clearly=43 eyes_incl_slivers=43 N_unique=44`, `_staging/roadmap/w19_cs03_eyes_receipt.md:14`) plus the w23 head-turn bake (CS_03_Dawn keys 7→8, commit `2340989`, `_staging/roadmap/w23/w23_editor_receipt.md:21`). **G-3 controls rebind +
> subtitle scale LANDED in the working tree 2026-12-08 (w-ui2 lane; uncompiled, unrendered — merged
> build+suite pending)** (`_staging/roadmap/w17_ui2_receipt.md`). Per-lane receipts: `docs/ROADMAP.md`
> §7. The w-ui2 lane also absorbed the narrative lane's legend handoff on disk — `CDO->InteractAction`
> is in the test roster (`Tests/GNMenuWidgetTests.cpp:4735`, 11 actions) and the section metric
> asserts 336 px for twelve lines (`:5031-5033`) — so the w17 wave leaves **no expected reds**.
> ✅ **SUPERSEDED 2026-12-09:** the merged build+suite lane ran — both waves are compiled and
> suite-green at `820b5bf` (356/355/1 and 363/362/1, MISSING 0; top banner). The "uncompiled"
> statuses above and in the w17 lane receipts are the state they described, kept as history.
>
> ---
>
> 🔧 **W18 EDITOR + RELEASE WAVE — 2026-12-09 (folded by the docs pass).** The E2-E9 stage lanes
> ran through one bounded editor process each (`_staging/roadmap/w18/w18_run.ps1`), then the
> merged build+suite lane and the final Shipping recook. **Delivered and verified:** E2 render
> gates PASS (UMG front-end 4/4 with `scroll_proof=True`, HUD 4/4 each on its own beat line);
> E3 HOOD author + play PASS (`GN_TurnHeadBack`, a live `head` track with 3 authored keys, played
> on the real mesh path and judged against a neutral control); E4 PhysicsAsset PASS
> (`GN_Grandpa_v43_PhysicsAsset`, 18 bodies / 17 constraints, read back in a fresh process — the
> design's 17-body premise was refuted by measurement and the hands re-derived via Plan B); E5
> four stinger MetaSounds PASS; E6 physmat slot dump PASS (4/4 after an instrument fix); E7
> probes PASS (tower rotators 13/13); E8 carousel audio PASS (64 clips × 2 tiers, 128 saves,
> fresh-process verify); E9 park carousel anchor tag PASS (saved, re-read in a new process).
> Checkpoints `6950778`, then `820b5bf`. **Merged suite 356/355/1 (`-nullrhi`) and 363/362/1
> (RHI), both MISSING 0, equal to HEAD `29ec890` exactly** — the honest reading is "the merged
> tree measures the same suite as its parent", not "+45 tests". **Release recook `BUILD
> SUCCESSFUL` / `EXITCODE=0` into `_ship\W18`.**
> ⛔ **Owed items, exactly as `docs/ROADMAP.md` §5 W18 lists them:** a packaged night over
> `_ship\W18` (needs the w92 desktop-use automation); a PIE night resolving `Carousel_Running`
> with the anchor live; the CS_03 eyes count (E3P shot one frame, not the 11 s cut); the
> footstep MetaSound input contract (recorded NOT delivered); the loading-screen `Read` verdict
> (captured, not judged). ✅ **Since CLOSED, each measured elsewhere:** the packaged night (w19,
> `_staging/roadmap/w19_packaged_night_receipt.md`); the carousel PIE night (w19,
> `pie_carousel_result.json`); the CS_03 eyes count (w19, 43/43/44); the loading-screen `Read`
> verdict (2026-12-10, PASS); the footstep MetaSound input contract (w21 graph + W12 packaged
> branch A `declared_by_graph=3 present=[InSurface InThreatState InIntensity ] usable=1`).
> Receipts: `_staging/roadmap/w18/w18_wave_receipt.md` (927 lines,
> measured this session), ROADMAP §7.
>
> ---
>
> ## 🚨 FOURTH TRUTH PASS — 2026-10-05 (lane W7-2). The pointers were the defect.
>
> **Every wrong value in this pass was inherited, not measured. That is the whole finding, and it
> has a shape: the prose claims were mostly right and the `file:line` citations were wrong.** A
> wrong pointer is worse than a wrong number, because it *looks* like evidence — the sentence reads
> as verified and the reader never re-opens it.
>
> | # | Claim | Was | Now (measured 2026-10-05) |
> |---|---|---|---|
> | 1 | Over-ceiling audio | a lane brief's "44 of 61 breach −4 dBTP and 5 clip" | **7 of 61 over ceiling, 0 clipped**, worst **−0.08 dBTP** (`MUS_Ambient_Factory`). **44 is the *voice-line* count — a different asset class.** Shipped tree now **61/61 PASS**, worst **−4.04 dBTP**. Receipt `_staging\W6_RECEIPT.md:74-80` |
> | 2 | `Content/` size | **306** `.uasset` | **643** — Art 479 · Audio 78 · `Audio_Lossy` 61 · `GN_Character` 22 · Cutscenes 3 |
> | 3 | Map sizes | `L_TowerNight` 219 482 B · `L_HomeDawn` 147 135 B | `L_TowerNight` **219 867 B** · `L_HomeDawn` **147 622 B** (disk 10-05 21:27:33). Park 666 675 B and Factory 445 803 B re-measured and **unchanged** |
> | 4 | Mastered audio tree | (not stated in these files) | **`Mastered_714` is 155/155 MONO** — it mono-folds all 12 stereo music cues. **`Mastered_dcfix` is the shipped tree.** `_staging\W6_RECEIPT.md:28-30` |
> | 5 | Cloth binding node | "bind the cloth asset" / "PhysicsAsset" | **The node is `TransferSkinWeights`, not `BindToRootBone`** — Epic's own warning is that `BindToRootBone` binds an entire mesh to the single root bone, i.e. it is the operation to **avoid**. Binding goes on the **skeletal-mesh LOD section**, never the `PhysicsAsset`. ⛔ **No edit needed in these four files: see "did NOT do" below** |
> | 6 | Why 7.1.4 is unreachable | "the engine refuses it / the enum caps `SPEAKER_Count`" | **UE 5.8 supports 7.1 *output*.** 7.1.4 = 12 channels is unreachable **because the platform mixer downmixes**, not because the engine lacks a speaker. |
> | 7 | Why stereo | "7.1.4 is impossible" | **Steam Audio binaural REQUIRES 2-channel output**, and multichannel sources are **2D-only** — so HRTF stereo is the only mode where a sound is *both* placed *and* spatialized. A **stronger** reason than 6. |
> | 8 | NVIDIA audio | "RTX Audio" was a live candidate | **NVIDIA RTX Audio does not exist** — `developer.nvidia.com/rtx-audio` returns **404**. Maxine Audio SDK is broadcast/voice scope. |
> | 9 | Pro-L 2 chain | "we avoided compressing" | **Pro-L 2 "Gentle and Musical" contains NO compressor** — it is a limiter preset, so the project's "do not compress" constraint was satisfied **for free**. FabFilter permits 16x/32x oversampling **for offline rendering only**, which is exactly this pipeline |
> | 10 | Navmesh config lines | header `:816`, entries `:861`/`:862`, `bForceRebuildOnLoad` `:814`, wrong-pair `:767-768` | header **`:871`**, `!SupportedAgents=ClearArray` **`:916`**, `+SupportedAgents=(…44/192…)` **`:917`**, `bForceRebuildOnLoad` **`:869`**, wrong-pair **`:822-823`**. File is **919 lines**. ⛔ **RE-POINTED AGAIN 2026-10-06 (lane W13-5): the 10-05 column above was already wrong.** `fb47eef` added **21** lines to this ini (`git show --stat fb47eef` = "1 file changed, 21 insertions(+)"), so **every line at or below 785 moved +21**; `:848` was additionally a quoted engine *comment*, not the setting |
> | 11 | `GNThreat.cpp` pointers | `InitCapsuleSize :582` · `PlayAnim :1151`/`:1426` · `OnPerceptionUpdated :1266` · loudness gates `:1295`/`:1303` · `:1537` = the anim-thrash fix | `InitCapsuleSize` **`:850`** · `PlayAnim(` calls **`:1644`**/**`:2038`** · `OnPerceptionUpdated` **`:1759`** · gates **`:1787`** Charge / **`:1788`** Stalk · **`JumpZVelocity` is `:924`** · **`:1537` is a bare `break;`** |
> | — | `GNCharacter.cpp` pointers | `GNThreat`-adjacent claims: actions `:181-188`+`:223`, `BindAction :642-661`, `ReportNoiseEvent :1620`/`:1625`, `JumpZVelocity :113`, `AirControl :121` | actions **`:219-226`+`:261`**, **`BindAction` `:689-708`**, `ReportNoiseEvent` **`:1693`**/**`:1698`**, `JumpZVelocity` **`:151`**, `AirControl` **`:159`**. **The counts (9 actions, 13 `BindAction`, 2 noise sites) were all correct — only the lines were wrong.** |
>
> **Two claims in this file were refuted outright, not just re-pointed:**
> - **§4 Chaos Cloth: "no `UChaosClothAsset` exists anywhere" is FALSE.** `Content\GN_Character\CA_GN_Cloak.uasset` (1 241 042 B) byte-scans as `ChaosClothAsset` ×4. `GN_Cloth.uasset` *is* a `UMaterial` (×31) — that sub-claim holds.
> - **§4 Stalk/Charge "the only two `ReportNoiseEvent` call sites … `:1620`/`:1625`"** — two sites is right, the lines are **`:1693`**/**`:1698`**.
>
> ⛔ **What this pass did NOT do.** `BindToRootBone` and `TransferSkinWeights` appear **0 times** in
> this file, `README.md` and both topic files I own (control: `Chaos Cloth` = 1 hit in this file).
> Item 5 of the brief is therefore **already correct here**; the wording lives only in
> `Research\cloth_d4_spec_2026-10-04.md`, `cloth_asset_creation_plan_2026-10-04.md` and
> `web_verification_round3/5_2026-10-0*.md`, which this lane does not own.
>
> ⚠ **One number in §3 trap 5 / §4 I did NOT rewrite, and it is now stale.** This file still says
> **178/178** and **184/184**. `_staging\W6_RECEIPT.md:225-230` reports **219 found / 218 Success /
> 1 Fail** (`-nullrhi`) and **225 / 224 / 1** (RHI), naming the single red test
> `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` as
> red-on-purpose. **I did not re-run the suite, so I am not replacing one inherited number with
> another.** `BUILD_REPORT.md` is the test receipt of record and this lane does not own it.

---

## 1. The project

Original first-person survival-horror game on **UE 5.9** (C++ + Blueprints), inspired by
FNAF 4's night-survival loop only — the story is entirely original and nothing from FNAF is used.
Setting: a rain-soaked Soviet-styled park and leather factory, 1979. The antagonist is
**Дед / Grandpa**: a Stitchwraith-style thin metal endoskeleton in a black hood, with his own
grandfather's face (`antag.png`) stretched over the metal skull. Wet face, white eyes without
pupils, an over-long jaw, a "тс-с-с" whisper.

| | |
|---|---|
| Project | `E:\GNight\NightWithGrandpa.uproject` |
| Engine | **UE 5.9**, `++UE5+Release-5.9`, CL **60738873** (`E:\fortnite\UE_5.9\Engine\Build\Build.version`); migrated from 5.8.3 in `ce1fa9e` — `NightWithGrandpa.uproject:3` reads `"EngineAssociation": "5.9"` |
| Toolchain | MSVC 14.44.35207, `/Ox /Ot /GL` + `/LTCG` — **the only working path** (clang is a dead end) |
| Assets | `E:\GNight` — **this is a git repo** (recovery of authored work, see `.gitignore`'s own header) |
| Languages | RU/EN bilingual, 44 voice lines + synchronised subtitles. ⛔ **They are VoxCPM2, not XTTS-v2** (SHA256) — see §4 and `known-false-claims.md` §33 |
| Distribution | **For friends, not commercially shipped** (owner, 2026-09-28) — see `docs/topic/licensing-and-provenance.md` |
| Quality bar | "офигеть круто" per LO. No silver bullets — iterate to result. |

**C++ classes — do not break, only extend:** `GNCharacter` (FP controller, in
`Source/GrandpaNight/Character/`), `GNThreat` (AI), `GNGameUserSettings`, `GNVoiceSubsystem`,
`GrandpaNightGameMode`, plus `GNShotDirector`, `GNAudioDirector`, `GNNitCalibration`,
`GNUIStatics`, `GNSubtitleWidget`, `GNMenuWidget` / `GNMenuSystem` / `GNMenuPlayerController`,
`GNNitCalibrationWidget` (`GNNitCalibrationWidget.inl`), and **11** test files under
`Source/GrandpaNight/Tests/`.

Re-derived in source **2026-12-07 at HEAD `b0cb55e`**, for the two counts that keep drifting:
`GNCharacter.cpp:226-233` (8 `MakeAction`) + `:318` (`GNIA_Menu`) create **9** input actions;
`:861-880` hold **13** `BindAction`. ⛔ **The counts have been right every time; the line
numbers keep drifting** — 2026-10-05 read `:219-226`+`:261`/`:689-708`, and `:181-188`/`:223`/
`:642-661` before that were inherited and wrong. The file is **2 368 lines** at HEAD.
⚠ **Worktree (`GNCharacter.cpp` 2 943 lines, 2026-12-07, DEFEND lane's hide verb): 10 actions —
`MakeAction` `:233-241` (9 calls) + `MenuAction` `:331` — and 14 `BindAction` at `:972-996`.
Do not quote the HEAD pair as a worktree fact.**

---

## 2. Hard rules

### 2.1 🚀 RUN 10 AGENTS IN PARALLEL, EVERY WAVE — AND DELEGATE THE MAIN-THREAD WORK

> **Owner rule, permanent. Revised 2026-09-29.** Supersedes the earlier "max 2 subagents",
> then "8 in one turn", then the "main thread continues its own task" wording. The main
> thread is now an ORCHESTRATOR, not a worker.

1. **All 10 launch in a single wave, together.** Not staggered, not "4 then 4". One wave,
   one batch.
2. **The main thread DELEGATES work; it does not do the work itself.** This is the change
   that matters. The orchestrator's own job is: read the state, decide the lanes, write the
   briefs, enforce file ownership, verify the returned evidence, and commit. If the
   orchestrator catches itself editing a source file, writing a research note, or running a
   long command inline, that work belongs in a lane. **The main thread must never be the
   thing that blocks while agents sit idle.**
3. **No long blocking command on the main thread.** Anything over ~30 s (an editor launch, a
   UBT build, a REAPER render, an ingest run) is a lane's job, or is launched detached via
   `Start-Process` and polled later. The turn must stay responsive.
4. **STRICT single-owner file paths per agent. Two agents must NEVER write the same file.**
   Ownership is not ceremony — it is the whole rule. This has already failed twice in this
   project:
   - two agents concurrently edited `GNCharacter.*` and `GrandpaNightGameMode.*`;
   - a PowerShell batch edit collapsed a nested array and destroyed two test files.
   Each agent's brief must name the exact paths it owns, and the orchestrator must reject any
   brief with an overlapping path before launching. Read-only lanes (research, audit,
   web-verification) are the default; a write lane must justify its file list.
5. **Exactly ONE editor lane per wave.** The Unreal editor is a single shared resource and
   **UBT refuses to run while it is open**. The editor lane therefore owns **the build OR the
   editor, never both in the same wave.** No second agent may touch the editor, MCP `:8000`,
   UBT, or `Config/`.
6. **Build-green gates the editor.** Do not open the editor on a broken build. Order is
   always **kill → build → relaunch** (see §2.3). A failed build ends the editor lane; it does
   not escalate into "let me try it in the editor anyway".
7. **No agent abandons a lane.** If a provider fails (429, empty cold-start, connection
   error), revive it through resume/steering, or **serialise** the remaining work. Silently
   dropping the lane is a failure; finishing the work serially is a legitimate fallback.
8. **One web-verification agent per wave, mandatory.** Not "search the internet a bit" — each
   claim gets a link to a primary source, confirming or refuting the other agents' findings.
9. **Read-only by default.** Agents do not touch the editor, MCP, the build, or project files
   unless their brief says so.
10. **Every agent returns `file:line` / log-line citations** and marks anything it cannot
    check as `UNVERIFIED` rather than guessing.
11. **Update the todo list after EACH agent finishes**, not at the end of the wave.
12. **The wave's output is not done until verified.** An agent's claim is a hypothesis until
    the orchestrator has seen the log line, the file diff, or the render itself.


### 2.2 📏 Units and actor scale

1. **1 UE unit = 1 cm. Always.** `2.2 m` → `220`, never `2.2`.
2. **Park meshes are authored in METRES and must sit at actor scale 100**: `SM_Ground_Park_Geo`,
   `SM_ParkWall`, `SM_Gazebo`, `SM_Carousel`. Do not "normalise" them to 1.
3. **Everything else is authored in CENTIMETRES at scale 1**: factory, tower, house, all
   `gap_props`, all imported Poly Haven and ambientCG meshes.
4. **Mesh bounds do not check scale.** The error exists only *relative to actor scale* and is
   only visible next to an object of known size. Acceptance step: place the new mesh beside
   the player capsule (164 cm) or a factory wall (9 m) and look.
5. **Never "fix" scale by reading bounds and dividing.** That mistake is already documented
   at `Research/ground_checkerboard_root_cause.md:9-12`: ground read as 120 was treated as
   120 m, "fixed" to 1, and collapsed to 1.2 m.

Full detail: `docs/topic/levels-and-art.md`.

### 2.3 🔨 Build order is not optional

A live `UnrealEditor.exe` holds the Live Coding mutex. Any UBT run after it **fails in under
a second** with `Unable to build while Live Coding is active`, `Failed (OtherCompilationError)`,
and **zero compile errors**. Nothing is wrong with the code.

**Order: kill → build → relaunch.** `E:\GNight\_staging\rebuild_and_launch.ps1` already does
exactly this (`:9-10` kills and waits 6 s, `:14` builds, `:24-32` re-arms
`PackageRestoreData.json`, `:35-51` relaunches and polls for a real HTTP 200).
**Run the script. Do not hand-roll a UBT invocation after it.**

Full detail and the log evidence: `docs/topic/build-and-toolchain.md`.

### 2.4 🧭 Navmesh agent — corrected rule

> ⛔ **RE-POINTED FOUR TIMES. 2026-10-05 (W7-2), 2026-10-06 (W13-5), re-read 2026-12-07
> at HEAD `b0cb55e`, and re-measured again 2026-12-07 by the docs-drift lane.
> `Config\DefaultEngine.ini` is now **979 lines**; the 10-06
> table below is kept as HISTORY, and its `+21`/`fb47eef` arithmetic is stale.** The measured
> set at HEAD: header `[/Script/NavigationSystem.NavigationSystemV1]` **`:931`**;
> `!SupportedAgents=ClearArray` **`:976`**; `+SupportedAgents=(… AgentRadius=44.000000,
> AgentHeight=196.000000 …)` **`:977`**; `bForceRebuildOnLoad=True` **`:929`**;
> `[/Script/NavigationSystem.RecastNavMesh]` header **`:872`**, its `AgentRadius=44` /
> `AgentHeight=196` pair **`:873-874`**; the "THE FIX LIVES IN THE NavigationSystemV1 SECTION
> BELOW" comment is **`:864`**. Do not redo the authoring — re-read the lines, and keep
> `showdebug navigation` as the acceptance step.**
>
> | What (HISTORY) | Line, re-read 2026-10-06 | (10-05 said) | (pre-10-05 said) |
> |---|---|---|---|
> | `[/Script/NavigationSystem.NavigationSystemV1]` header | **`:871`** | `:850` | `:816` |
> | `!SupportedAgents=ClearArray` | **`:916`** | `:895` | `:861` |
> | `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)` (192 then; **196 since `fabf85f`**) | **`:917`** | `:896` | `:862` |
> | `bForceRebuildOnLoad=True` | **`:869`** | `:848` | `:814` |
> | `[/Script/NavigationSystem.RecastNavMesh]` header | **`:821`** | `:800` | `:766` |
> | …its `AgentRadius=44`/`AgentHeight=192` (192 then; **196 since `fabf85f`**) — the WRONG lines | **`:822-823`** | `:801-802` | `:767-768` |
>
> …as the comment at **`:816`** (the 10-06 reading; **`:864` at HEAD**) warns: *"THE FIX LIVES IN
> THE NavigationSystemV1 SECTION BELOW, not here."*
>
> ⛔ **`:848` was never the setting.** Re-measured 2026-10-06 (pointers have since shifted):
> `:848` was a quoted **engine comment** (`;       { return bForceRebuildOnLoad ||
> bRequiresInitialRebuild; }`); the setting was `:869` then and is **`:929`** at HEAD. A pointer
> that lands on a comment in a file you are about to argue about reads as confirmation — that is
> how it survived one round.

**CORRECTED 2026-10-07 (`Research/navmesh_agent_cause_2026-10-07.md`): the live values were SWAPPED.**
The engine defaults are `FallbackAgentRadius = 35.f`, `FallbackAgentHeight = 144.f`
(`Engine\Private\AI\Navigation\NavigationTypes.cpp:26-27`; both values re-confirmed 2026-12-07
at `E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Private\AI\Navigation\NavigationTypes.cpp:26-27`
— the engine source is at `E:\fortnite\UE_5.9`; `C:\Users\Ignat\UE5.8` exists only as an
**empty directory**, 0 entries measured 2026-12-07). The
`.ini` carried them the other way, and `+SupportedAgents=(…)` sat in the WRONG
`[/Script/NavigationSystem.RecastNavMesh]` section (which has no such member), while the
live `NavigationSystemV1` section had none — so no agent value was ever serialised where
the engine reads it. **It ran shorter than the player's 164 cm capsule** — a silent AI
blocker that presents as "the AI is dumb": no error, no log line, no assert.

**The correct authored value is 44 / 196**, matched to `BP_Threat`'s collision capsule
(`Source/GrandpaNight/GNThreat.cpp:891` `InitCapsuleSize(44.0f, 98.0f)` → 44 r / 196 h;
commit `fabf85f` moved Grandpa 192 → 196 cm, and `Config\DefaultEngine.ini` already carries
196 at `:977` and `:873-874`). ⛔ That line was previously cited as `:44`, `:563`, `:582` and
`:850`; the first three were wrong, and `:850`/`96.0f`/192 was right only until `fabf85f`.

**The correct config location is `[/Script/NavigationSystem.NavigationSystemV1] SupportedAgents`.**
`ARecastNavMesh` has **no `SupportedAgents` property at all** — writing one there produces two
lines of silent no-op that read like a fix. The only nearby `SupportedAgents` is an
agent-*index selector* on `ANavMeshBoundsVolume` (`NavMeshBoundsVolume.h:22`, measured
2026-10-07 — an agent-index mask, a different thing entirely). And `RecastNavMesh.cpp:4782`
says outright *(re-measured 2026-12-07 in `E:\fortnite\UE_5.9`; the 5.8 tree had it at
`:4246`; the ini's own comment block restates it at `Config\DefaultEngine.ini:852`)*: *"Changing
AgentRadius directly on RecastNavMesh instance is unsupported. Please use Project Settings >
NavigationSystem > SupportedAgents to change AgentRadius."*

**Rule:** author agent values in `NavigationSystemV1 > SupportedAgents`, re-bake after any
art pass, and verify with `showdebug navigation` in PIE.
Full derivation: `docs/topic/ai-and-npc.md`.

> ✅ **DONE, 2026-09-29.** Authored as `!SupportedAgents=ClearArray` then
> `+SupportedAgents=(… AgentRadius=44.000000,AgentHeight=192.000000 …)` under the
> `[/Script/NavigationSystem.NavigationSystemV1]` header. ⚠ **The height later moved to
> 196** (`fabf85f`, 2026-11-23) — this block is a 09-29 receipt, not the current value.
>
> **Bake receipt, re-derived 2026-09-29:**
> `Saved\Logs\NightWithGrandpa.log:3024` —
> `LogNavigationDataBuild: Display:    RebuildAll building NavData:  Name Default class
> /Script/NavigationSystem.RecastNavMesh agent radius 44.0.`
> Also `NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:2941` (stable, 10 424 lines).
> **Do not redo the authoring.** `bForceRebuildOnLoad=True` (`:929` at HEAD; `:869` when this
> receipt was written) now forces a re-bake on load, so the bake follows the geometry instead of
> going stale.
>
> ### ⛔ There is no stable anchor. Name the full filename, then re-verify the line.
>
> ~~"`NightWithGrandpa_2.log` is the only stable anchor: it is not the live file and it holds
> every gameplay line cited anywhere in this project."~~
> **→ RETRACTED 2026-09-29. That file has ROTATED and holds no gameplay lines at all.** It is now
> 3 211 lines, opens `Log file open, 09/29/26 07:55:53`, and returns **0** matches for
> `LogGNLog`. Its `:3335`, `:3342`, `:3373` and `:3402` are **empty lines**, and its `:2941`
> is not the bake any more — that line moved to `:2997` and belongs to a *different session*.
>
> **The rules, which are the important part:**
>
> > **A citation is `full-filename.log:LINE` plus the exact text, and BOTH halves must come from
> > a command you ran in the current session.** Never inherit a line number from a brief, a
> > predecessor's notes, or another document. If you cannot re-verify it, write `UNVERIFIED` in
> > the sentence. **A permanent anchor in a rotating log is a fiction — and it is worse than no
> > rule, because it reads as permission not to check.**
> >
> > **A citation inherited from a brief, a predecessor's notes, or another document is not
> > evidence.** It is a claim with a file attached. On 2026-09-29 an audit of this very
> > section found **8 PAST-EOF, 4 WRONG-LINE, 1 PHANTOM-STRING and only 8 VALID** — every
> > failure was a wrong *pointer*, never a missing file.
> >
> > **Never report a zero without proving the instrument.** `rg` is not installed here, and
> > `Select-String -AllMatches` returns an **empty `.Matches`** on a string that is genuinely
> > present — a sweep using either reports "0 hits" for real evidence. Count line hits, never
> > `.Matches.Count`. Count lines with `[System.IO.File]::ReadAllLines`, never
> > `Measure-Object -Line` (it skips blank lines and under-counts).
>
> Two live hazards make this structural, not cosmetic:
> - **The editor deletes backup logs mid-session.** On 29.09 all ten of the 23.x backups carrying
>   the bake at `:2981` were removed, roughly one file per 90 s. A citation verified minutes ago
>   can die unannounced.
> - **`NightWithGrandpa.log` is truncated to a new session on every editor launch.** The
>   instance this section used to cite (its `:3836`–`:3970` band) is **gone from disk** — no
>   log on disk opens before `09/29/26 17:51:05`. The current instance is **3 631 lines**. The
>   same filename cited two hours apart gives two different answers. It is the best *current*
>   evidence, never a stable one. (Log-internal timestamps run ~5 h behind the `Log file open`
>   stamp, so an in-log `12.51` is wall-clock ~17.51 — do not read the two as one clock.)
>
> ### ⛔ RETRACTED 2026-09-30 — the "DISCONNECTION" diagnosis
>
> ~~"All three move requests log `threat_nav=on-mesh goal_nav=on-mesh … cause=both-on-navmesh-but-no-path`
> (`NightWithGrandpa.log:3920`, `:3955`, `:3959`); the fix must target **navmesh island
> disconnection**, a `TargetPoint` inside geometry, a `NavModifierVolume`, or a stale bake."~~
>
> **Three independent errors, each measured:**
> 1. `both-on-navmesh-but-no-path` occurs **zero times in all 14 logs on disk.** It is a
>    phantom string. The real line says **`cause=ok`**.
> 2. Those line numbers are **past EOF** — the live log is 3 631 lines. The quoted projection
>    text *is* real, but it lives at `NightWithGrandpa.log:3526`, not `:3907`, and there is
>    **one** move-request line in the log, not three.
> 3. **There is no disconnection.** `ISLANDS=1` with 840/840 adjacency links (§4). One island
>    holds all 441 samples and contains the threat.
>
> ### ⛔ RETRACTED 2026-09-30 — "he does not move, and it is not navigation"
>
> ~~"The open defect is a capsule suspended ~93 cm above its own navmesh that never falls and
> never walks. The fix must target that — not the agent values, not coverage, not islands."~~
>
> **The premise is refuted: the antagonist now demonstrably moves.** He was frozen for one
> 90-second PIE sample on 29.09 (`_staging\nav_patrol_report.txt`, 15:43 —
> `max distance from start = 0 cm`, `VERDICT patrols=NO`, `loc` pinned at
> `(53.2, -106.4, 113.3)`). A single frozen window is a **symptom report, not a diagnosis**, and
> it was read as a permanent mechanical fault. Later runs walk. **A 90 s sample cannot
> distinguish "he is stuck" from "he had not started yet" or "he was in a state that does not
> path"** — the report never recorded which. Do not rebuild a theory on a window this short.
>
> What survives from the block above, and is still true: `cause=ok` is the real string, the
> `both-on-navmesh-but-no-path` diagnosis is a phantom, and `ISLANDS=1` with 840/840 adjacency
> means **there is no disconnection in `L_ParkNight`**.
>
> ### The real open navmesh items, 2026-10-01
>
> 1. ⛔ **`L_HomeDawn` DOES bake — "Home has no floor" is RETRACTED.** It measures
>    **418/441 on-mesh at z=0.0** (`_staging\homecol_final4.json:10`) with a 441/441 park control
>    licensing the instrument, and its authored `PlayerStart_0` projects at z=0.0
>    (`_staging\homecol_pie.json`). The old `tested=1681 histogram={"no-floor":1681}` came from
>    `project_point_to_navigation`'s **`query_extent` defaulting to `(0,0,0)` — a zero extent
>    matches nothing.** The engine's own docstring, quoted at `_staging\homecol_final2.json:5`,
>    spells the default out. Recast cannot generate without collision geometry, so the meshes DO
>    carry collision. `known-false-claims.md` §40.
> 2. ✅ **`L_TowerNight` DOES bake — corrected 2026-12-07.** `_staging/pie_L_TowerNight.log:3218`
>    `RebuildAll building NavData: Name Default class /Script/NavigationSystem.RecastNavMesh
>    agent radius 44.0.`, in a world the log registers two lines earlier as `L_TowerNight`
>    (`:3215`; ⚠ the `:2907` bake a 2026-12 audit cited belongs to **`L_ParkNight`**, registered
>    at `:2903` — same session, different world). **What remains `UNVERIFIED` is coverage and
>    island count** — the recorded bake band (`z 280..2210`) still disagrees with the ground
>    floor (`z 0`), and the tower lane's own flood is "a geometric upper bound on the navmesh,
>    not the navmesh." **NEEDS-EDITOR; do not replace one unverified claim with another.**
> 3. **A true island count for `L_HomeDawn` is `UNVERIFIED`** — `find_path_to_location_synchronously`
>    links 0/840 even in the park, so `ISLANDS=418` was an artefact of every query failing.
>
> ⛔ **`round4_nav_logpython.txt` is STALE, not contradictory.** Its `0/44` at `:168` and
> "the navmesh is still empty" at `:163` are accurate quotes of a file written at
> **07:56:18** — 5 h 50 min before the 441-sample grid that refutes it, and its own `:189-191`
> warns `>>> THIS RUN BAKED OVER WHATEVER GEOMETRY WAS ON DISK AT THIS MOMENT.` It also
> measured 44 points on a rung ladder, a method that cannot see islands at all.
> When two measurements disagree, compare the *method* before the number. Detail:
> `known-false-claims.md` §28. Full evidence table:
> `Research/ai_log_evidence_audit_2026-09-29.md`.


### 2.5 🔌 MCP tool contracts — six shapes that break the editor bridge

Each cost hours. Each is a class, not a one-off. Full detail and log evidence:
`docs/topic/tooling-contracts.md`.

| # | Contract |
|---|---|
| **0** | ⛔ **`EditorStartupMap` is the park. Every script boots there and five rounds of "floor" work were aimed at the wrong map.** See §3 trap 7 |
| 1 | `set_properties` `values` is a **JSON string**, and the call is **all-or-nothing** |
| 2 | Array arguments are mangled on direct calls — use the programmatic toolset |
| 3 | `CaptureViewport` requires **all six** `annotations` keys |
| 4 | Light properties live on the **component**, not the actor |
| 5 | Both `PostProcessVolume`s are `bUnbound`; brush size is irrelevant |

Plus six that behave like contracts, **four of them measured on 2026-10-01**:

- **`find_actors(name=…)` filters on LABEL, not actor name.** It reported "PlayerStart count 0"
  for `L_TowerNight`, a level with two. **This is the most dangerous one on the list, because it
  fails toward manufacturing work** — its output is a `.umap` edit, not a null. Any actor count
  that will justify a level edit must come from a **full census** with the actor's own name
  enumerated, and the two must be compared on purpose. `_staging\commit_msg_three_levels.txt:59-63`.
- ⛔ **`line_trace_single` returns `null` at 0/5 points in the PARK**, whose navmesh is measured
  441/441 and whose floor is at z=20. It is broken, so **`impact_normal.z` is currently
  unverifiable and §2.2's acceptance step cannot be run at all.**
  `_staging\homecol_truth.json`.
- ⛔ **`find_path_to_location_synchronously` links 0/840 grid-adjacent pairs in the PARK**, where
  adjacency is documented 840/840. **Any island count derived from it is an artefact** — which is
  what `ISLANDS=418` was. `homecol_close.py:31-36`.
- ⛔ **`get_simple_collision_count` and `get_convex_collision_count` contradict each other, and
  the negative control came back non-empty**: a mesh built deliberately collision-free reports
  `convex=1`. **Neither is evidence of anything.** Use Recast's own bake instead — if it
  generated a navmesh, the geometry has collision. `_staging\homecol_apply.json`.
- **`get_can_ever_affect_navigation` does not exist in 5.8 Python.** All 19 Home meshes:
  `'StaticMeshComponent' object has no attribute 'get_can_ever_affect_navigation'`.
- ⛔ **`unreal.StaticMesh` has no `bounds` via `get_editor_property`; `get_bounds()` returns one
  `BoxSphereBounds`, not a 2-tuple. And a bare `except: return None` around it turns a crash into
  a silent "bounds unreadable"** 80 lines later — **never swallow an exception silently.**

**Four more, verified 2026-10-07 against engine source** (all pointers re-read this pass;
`Research/standing_rule_corrections_2026-10-07.md`):
- ⛔ **`AActor::EncroachingBlockingGeometry` does not exist — it is `UWorld::`**
  (`World.h:3942`, impl `LevelActor.cpp:1443`). It queries the pawn's **own** object channel
  (`PrimComp->GetCollisionObjectType()`, `LevelActor.cpp:1271`), **blocking-only**, with the shape
  **shrunk by `p.EncroachEpsilon` = 0.15 cm** (`LevelActor.cpp:37-42`). And
  `GameModeBase.cpp:1116-1123` shows `pawn_fits=0` **only demotes a start into
  `OccupiedStartPoints`** — a **preference flag, not a spawn block**. ⛔ **A lone `pawn_fits=0`
  cannot explain a fallback spawn**, and any level fix justified by it is fixing the wrong thing.
- ⛔ **`unreal.Rotator` Python argument order is `(roll, pitch, yaw)`**, even though the reflected
  `UPROPERTY` order is `Pitch, Yaw, Roll` (`NoExportTypes.h:851` USTRUCT, UPROPERTY lines
  `:855-864` in UE 5.9; the old `:835-844`/`:831` pair was 5.8) — because that USTRUCT line
  carries `HasNativeMake=KismetMathLibrary.MakeRotator` and `PyWrapperStruct.cpp:471-474`
  short-circuits onto the native make **before** the reflection-order path. **Keywords are accepted** (`PyGenUtil.cpp:1525-1597` — `ParseMethodParameters`, keyword loop `:1541`, invalid-keyword raise `:1597`; the `:1087-1096` this line carried was the pre-5.9 pointer) and are the safe
  form. ⛔ **Do not "fix" call sites by transposing to `(pitch, yaw, roll)`** — that swaps one real
  bug for another. A sweep found **27 bugged construction sites**.
- **`unreal.Transform` keywords are `location`/`scale` — NOT `translation`/`scale3d`.** The
  reflected fields are `Translation`/`Scale3D` (`NoExportTypes.h:2145`/`:2149` in UE 5.9; the
  old `:2105`/`:2109` pair lands on `FTransform3f` there), but `HasNativeMake=MakeTransform`
  (`:2136`) routes through the same native-make short-circuit, and `MakeTransform`'s parameters
  are `Location`/`Rotation`/`Scale` (`KismetMathLibrary.h:3945`).
- ⛔ **`bShouldTick` does NOT exist in UE 5.9 Chaos Cloth** (0 hits re-measured 2026-12-07 across the whole
  `ChaosClothAsset` plugin — and a non-existent search path returns 0 hits *silently*, so that
  zero was proven with a control). The real tick gate is the CVar **`p.ClothPhysics`** (default 1,
  `SkeletalMeshComponentPhysics.cpp:59`). Separately, the finite-check guard is
  **`bSimulationDataCheckFinite`** (CVar `p.ChaosClothAsset.SimulationDataCheckFinite`, default
  `true`, `ClothSimulationProxy.cpp:55`) — **off ⇒ silent**, because the warning *and* the
  `ensure` both sit inside `if (bSimulationDataCheckFinite)` (`ClothSimulationProxy.cpp:1003-1006`
  in UE 5.9; `:986-992` was the 5.8 pointer).
  And `NumSubsteps` is a **solver property key** set via `SolverPropertyFacade->SetValue(…)`
  (`ClothAssetSKMClothingSimulation.cpp:276`) and populated by a Dataflow node
  (`SimulationSolverConfigNode.cpp:23`) — **not a Project Settings field**.

And five that behave like contracts:
- ⛔ **REFUTED 2026-10-07 — "`set_actor_transform` treats OMITTED fields as IDENTITY" is FALSE,
  and the "27 factory actors zeroed" incident has no primary evidence of any zeroing behind it.**
  The signature
  is `(actor, xform, worldspace=True)` with **no per-component parameters at all**
  (`Engine\Plugins\Experimental\Toolsets\EditorToolset\Content\Python\editor_toolset\toolsets\actor.py:122-123`),
  so there is no omitted field to omit; and an omitted scale cannot become `(0,0,0)` because
  `PyGenUtil::ApplyParamDefaults` (`PyWrapperStruct.cpp:641` in UE 5.9; `:476` was the 5.8
  pointer) pre-seeds every argument from the declared C++ default and `MakeTransform`'s `scale`
  default is **`FVector(1,1,1)`** (`KismetMathLibrary.h:3945`).
  ⛔ **Do not cite this as the cause of the zeroing** — and do not invent a replacement cause.
  ✅ **The "zeroed" wording is itself superseded — commit `a2c685c` (2026-10-08), research
  `Research/investigate_27_actor_zeroing_2026-10-07.md` §0/§6:** the earliest record (`2857d31`,
  2026-09-28 03:36) is marked `UNVERIFIED` at birth and says **"27 factory actors set to scale 1"**
  — scale **1**, the project's own correct factory value — and the word "zeroed", with a mechanism
  that contradicts itself on which field was lost, arrived **six hours later** (`b010e56`, 09:23).
  **No census and no log survive, so what actually happened is unrecoverable — but zero evidence
  of any zeroing exists anywhere.** Same item retracted at `docs/topic/known-false-claims.md` §4.
  ✅ **The part that survives: the parameter is `xform`, not `transform`.** Keep sending the
  complete transform. Receipt: `Research/standing_rule_corrections_2026-10-07.md`.
- **Actor paths must use the world's real outer name**, or the tool returns `null`, not an error.
- **`AssetTools.create_asset` wants a factory INSTANCE, not the class.** Passing
  `unreal.MaterialFactoryNew` raises `Cannot nativize 'MaterialFactoryNew' as 'Factory'
  (ObjectProperty)`; passing `unreal.MaterialFactoryNew()` works.
  (`_staging/build/ingest_level_materials.py:1846-1849`)
- **ambientCG zip members are named `<Set>_1K-JPG_<Map>.jpg` — the separator before the
  resolution block is an UNDERSCORE.** Matching `-1K-JPG_` finds **0 of 5** entries in
  `Asphalt002_1K-JPG.zip`; `_1K-JPG_` finds all 5. A wrong-looking glob that matches nothing
  looks exactly like a failed download.
- **`TextureSampleParameter2D`'s coordinate input is `UVs` in UE 5.8 (not re-checked on 5.9), not the 4.x/5.0
  `Coordinates`** — measured on this build, not assumed: `in='Coordinates'` returns `False`,
  `in='UVs'` returns `True` (`ingest_level_materials.py:1339-1343`). And
  **`connect_material_expressions` returns a bare `False` on a pin-name miss with no
  diagnostic** (`:1227`, `:1293`) — it never says which names it looked for. That silence is
  what blocked 14 PBR materials, and it reads exactly like "the build did not apply". Probe the
  pin names once per session, print them, then use them.

### 2.6 Other standing rules

- **Do not break working code.** GNCharacter, GNThreat, GNGameUserSettings, GNVoiceSubsystem,
  all four levels, the 44 voice lines, the `DefaultGame.ini` fixes, the ProjectID —
  extend, never discard.
- **Purchases are forbidden.** Free/repack sources only (fmhy.net, Reddit megathreads), with
  provenance recorded. A free giveaway under a marketplace EULA is still a licence: read it
  *before* inserting the asset (`Research/megascans_asset_list.md` §11).
- **No logins without the owner's say-so.** Sketchfab returns `HTTP 401` anonymously; one free
  account would unblock the birches. **That decision is LO's, not an agent's.**
  ✅ **MOOT, measured 2026-10-01: there is no birch** — no asset under `Content\`, no actor in
  `L_ParkNight` (`_staging/park_census.json`, `anything_named_birch` empty). The park's trees are
  Poly Haven + ambientCG, which are free. The rule stands for any *future* login need; nothing in
  the park currently requires one.
- **Truth in docs beats convenience.** Any claim not backed by a file, a command, or a boot
  log is marked `UNVERIFIED`. It is a hole in the register, not a rounding error.
- **No greyboxes, no TODO stubs, no dead code** in shipped content.
- **Eyes after every iteration.** Every geometry/material iteration on Grandpa ends with a
  verdict on a render. Since 2026-09-25 the gate is the orchestrator's **native vision** via
  `read`, not `ask-eyes.ps1`. Before judging: `view_selected` + MATERIAL shading.
- **No silver bullets.** Build/smoke/inspect after every step; fix the root cause on failure,
  never suppress.
- **HDR/fmhy/repacks** are asset sources only, never config.

---

## 3. The traps that cannot be learned from the code

1. **Mesh scale** — park in metres, everything else in centimetres. Invisible to bounds
   checks. Rule — §2.2, detail — `docs/topic/levels-and-art.md`.
2. **Navmesh agent** — ran at 144 against a 164 cm capsule. Silent AI blocker. Rule — §2.4,
   detail — `docs/topic/ai-and-npc.md`. **Closed 29.09; do not redo.**
3. **Build after launching the editor** — fails in 0.95 s with zero compile errors. Rule — §2.3.

Plus a fourth that is not a defect but a measurement trap:

4. **Auto-exposure makes single-frame screenshots unmeasurable.** `CaptureViewport` renders one
   frame before the eye adapts, so a dark scene reads as pure black. The 26.09 "park sky is
   86.7-89% pure black" and factory "95% black" figures were **measurement artifacts, not
   defects**. Rule and measured table: `Research/CAPTURE_EXPOSURE_ARTIFACT.md`.

And a fifth, found 2026-09-30, which is the same species and is the reason the test count keeps
being wrong:

5. **`RunTests` is a prefix filter, and a typo'd prefix is a silent skip.** The project's own
   command was `Automation RunTests NightWithGrandpa`, which **cannot select** the 16 tests rooted
   at `GrandpaNight.*`. They did not fail, did not warn, and did not appear in any count — the suite
   reported green. **A green automation run is a statement about the tests that were *found*, never
   about the tests that exist.**

   > ✅ **CLOSED 2026-09-30 16:00.** The command now carries the separator and the whole suite runs:
   > `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"`
   > → `Found 100 automation tests based on 'GrandpaNight+NightWithGrandpa'`,
   > **100 completed, 100 Success, 0 Fail, 0 without a verdict**, `EXIT CODE: 0`
   > (`_staging\testrun_full_100.log`). The 16 audio/voice tests now execute.
   > **Use this command. Do not shorten it.** Detail: `BUILD_REPORT.md` §0.1.6 / §0.1.6a.
   >
   > ⛔ **AND THE `100/100` IS NOW SUPERSEDED TWICE — 2026-10-01. The command is still right;
   > the number is not.** The suite is now **green in both populations**:
   >
   > | Population | Found | Success | Fail | Receipt |
   > |---|---|---|---|---|
>   | `-nullrhi` | **178** | **178** | **0** | `_staging\testrun_peek_nullrhi.log` |
 >   | RHI up | **184** | **184** | **0** | `_staging\testrun_peek_rhi.log` |
 >
 >   Both from the same build, each counted from its own `Test Completed` lines by
 >   `_staging\run_suite.ps1`, which also prints the filter **as the engine received it** — see
 >   §3 trap 5b, which is the reason that script exists. The +1 on each row is
 >   `NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey`, and it is **proven load-bearing**:
 >   reverting the one `IMC->MapKey(PeekAction, …)` line gives 177/178 with exactly
 >   `Result={Fail} Name={EveryVerbHasAKey}` and no other test moving
 >   (`_staging\testrun_peekrevert_nullrhi.log`).
   >
   > Both from the same build, each counted from its own `Test Completed` lines. Getting here
   > meant fixing **four real product defects** and **six tests that asserted the opposite of
   > their own stated design** — nothing was silenced or skipped to reach it. What changed:
   >
   > - **The anim thrash is FIXED** (was 68.97 Idle↔Walk switches/s). `GNThreat.cpp:1537` read
   >   `WanderMovingSeconds` in the off-delay arm, so the idle accumulator was written and read
   >   nowhere. One token, plus a public seam `UpdateWanderAnimHysteresis` and 5 tests. Proven
   >   load-bearing by reverting the token: `2018c69`.
   > - **The fall-death contract now actually runs** — it was a phantom failure from an engine
   >   `ensure` in the fixture, not a product defect. `3771bca`.
   > - **`L_HomeDawn` has a real stairwell destination** (`TP_Stairwell`) — see §4.
   > - **The last two render failures are fixed** — `b57cef6`.
> - **The escalation ladder is now OBSERVED** — `ff6c9c1`. Stalk and Charge had never once
>   been seen executing. `GNThreat.Perception.WalkStalksAndSprintCharges` drives the real
>   private handler and reads `after a walk (0.5500): state Stalk` /
>   `after a sprint (1.6500): state Charge`. Load-bearing: reverting the threshold to 0.60
>   gives 162/6 and the log reads `state Wander`.
   >
   > **The 6-test RHI delta is the render tests, and under `-nullrhi` they are not skipped —
   > they are never listed**, so they cannot appear in any count. ⛔ **Never pair a count from
   > one run with a delta from another**; both rows above are from the same build.
   > Detail: `known-false-claims.md` §33 and §46.
   >
   > The two that went green last were **wrong, not the product**: `MixerStateDump` had
   > `if (TestFalse(...)) { continue; }` — `TestFalse` returns true on *pass*, so the guard skipped
   > every real assertion exactly when the line was found — plus a genuine **data race** on an
   > unsynchronised `TArray` read from the async log redirector, and then an **async-sink ordering**
   > problem that needed a bounded wait, not a lock. `SpatialToggle` asserted arithmetic that cannot
   > hold and demanded that an explicit toggle call *not* write. In both cases the product was right
   > and the test was corrected. **Check the code before you make a test agree with it.**

5b. ⛔ **A truncated `-ExecCmds` is a silent skip wearing the costume of a hung editor.**
   Found 2026-10-02, and it is trap 5's twin: same disease (a run that passes by testing
   nothing), different mechanism (not a wrong prefix — a mangled command line).

   Passing the filter unquoted makes PowerShell split it on spaces, and Unreal rebuilds a
   **truncated** command line:

   ```
   BROKEN  -ExecCmds=Automation RunTests GrandpaNight+N
   WORKING -ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"
   ```

   `GrandpaNight+N` is not a typo, it is what arrived. It matches no test, so the run
   **found zero, printed nothing, and sat there for 60 minutes** before a timeout killed it.
   There is no error, no warning, and no count — the run looks exactly like a slow machine.

   **Use `_staging\run_suite.ps1 -Tag <name>` and never hand-roll this invocation.** The
   script carries the quoting, and it fails loudly on a zero-found filter instead of waiting.
   It also prints the line **as the engine received it**, so the next truncation is visible
   in one glance: look for `GrandpaNight+N` with nothing after it.

   > **And the counting rule that came with it:** the engine holds `-abslog` open until it is
   > fully dead, so reading the log immediately after `Kill()` throws *"being used by another
   > process"*. If that throw is swallowed, every count becomes **0 from a null array** — a
   > verdict that looks like a clean run and is built on no data at all. Copy the log with a
   > bounded retry, then read the copy. A count of 0 that came from an exception is not a
   > result.

6. **A default-valued instrument parameter read as a property of the world.** Found 2026-10-01,
   and it is the highest-yield trap in the list because it feels like a finding.

   `project_point_to_navigation`'s `query_extent` **defaults to `(0,0,0)`, and a zero extent
   matches nothing.** Every "no floor" probe in this project passed the default, so the function
   returned `None` 1 681 times and three separate lanes read that as "Home's meshes carry no
   collision data". **The instrument's docstring spells the default out** at
   `_staging\homecol_final2.json:5`. With an explicit extent Home measures **418/441 on-mesh at
   z=0.0**, and the authored `PlayerStart_0` projects at z=0.0.

   **Rule: a default that is a zero, an empty string, or `None` is a value you must pass
   explicitly, every time — because "matches nothing" and "nothing is there" are the same
   sentence.** `known-false-claims.md` §40.

7. ⛔ **`EditorStartupMap` is the park, and every script boots there.**
   `Config\DefaultEngine.ini:3` sets
   `EditorStartupMap=/Game/GrandpaNight/Maps/L_ParkNight.L_ParkNight`, so under
   `-ExecutePythonScript` the editor **boots the park regardless of what the script believes.**
   Five rounds of "floor" work were aimed at the wrong map. `known-false-claims.md` §45.

   **Any script that measures a level must `load_level` explicitly and then assert the map name
   THREE independent ways:** `get_current_level()`, the engine's own
   `LogPlayLevel: … to /Game/…/UEDPIE_0_<Name>` copy line, and a literal `World->GetMapName()`
   print. The working pattern is in every `_staging\levelL_*.json`:
   `"editor_world_name": "L_HomeDawn", "map_name_assert": "L_HomeDawn"`.

   **And load ONCE.** `homecol_pie.py:9-14` records the cost of swapping worlds back and forth
   inside a slate post-tick callback: `EditorServer.cpp:1951 "World Memory Leaks: 1 leaks objects
   and packages"`, which killed the run meant to verify the fix.

**This is the single highest-value entry in the 10-01 pass.** `GameDefaultMap` is what a
    player gets. `EditorStartupMap` is what **every measurement in the project** gets unless it
    overrides it — and nothing did, for a week.

8. ⛔ **A test that asserts the opposite of its own author's stated design.** Found 2026-10-01
   late, and it is the second time this project has been burned by its own tests rather than by
   its own code. **Four instances, all in one session, all with the contradiction written into
   the comment directly above the assertion:**

   | Test | What it asserted | What its own comment said |
   |---|---|---|
   | `GameplayFactory…InsideTheBeamIsAlwaysLethal` | `TestFalse(StandOff < Lethal)` | *"CHARACTERISATION, and it is TRUE at the shipped values"* |
   | `GameplayTower…VerticalBoundDoesNotExempt…` | `340 > 400 && 340 < 420` | asks for 340; 400 is the ladder pitch — **unsatisfiable**, and `gameplay_tower_2026-09-30.md:345` had already written *"340 > 400? No:"* |
   | `GNLoadingScreen…RendersWithMeasuredContrast` | the pool is not a significant cluster | *"below the render test's significance threshold"* — but it is a **156 432 px** gradient against a **461 px** threshold |
   | `GameplayPark…SprintIsReachableOnly…` | sprint ≤ 10 % of the night | no document specifies a fraction; `GDD.md:57`'s own "20 s of 360" is **stale** against the code's 46 s |

   **Rule: read the comment above an assertion before you change the code to satisfy it.** A
   characterisation test whose comment says "this is TRUE at the shipped values" and which fails
   anyway is telling you the *assertion* was written backwards, not that the product is wrong.
   And **an assertion that is arithmetically impossible for any input is a typo, not a finding** —
   check whether the bracket can be satisfied before believing the number it reports. §3 trap 5's
   greens are worth exactly this much: five of the six that were fixed were fixed by *reading*,
   and only one was a product change that should have been made first.

---

## 4. Current state (short — details in the topic files)

> ⛔ **Read this section with §3 trap 5 and this banner open.** The numbers below were true when
> written and several are now wrong. **The list of what is wrong is longer than the list of what
> is right, and that is the finding, not a reason to stop reading.**

**Works, verified on disk or in a log:** C++ builds green on **both** targets — Editor and
Shipping, each `Result: Succeeded`; ✅ **re-measured today (w8b, 2026-12-07):** the Shipping link
produced `Binaries\Win64\GrandpaNight-Win64-Shipping.exe`, **190 890 496 B**, mtime 2026-12-07
20:00, sha256 `EF5596A4C4E22CFD3F4F4CC7B72E85FFCC5D1B58F894B08DAD61EA4384C84137`;
cook/pak/stage/archive `BUILD SUCCESSFUL` (exit 0, 123.04 s) into `_ship\Roadmap` (395 files /
1 845 358 436 B, exe archived byte-identical, all four maps in the utoc), and the packaged smoke
reaches the menu and a running night (`00:03` → `00:15`) — but ⛔ **`_ship\Roadmap` is a
WAYPOINT, not the release: w12 is about to change `GNLoadingScreen.cpp` again, so the final
recook must follow all write lanes** (`_staging\roadmap\w8b_release_receipt.md`; smoke
`_staging\roadmap\w8c_packaged_smoke_receipt.md`) · **history:** **180 968 960 B** (rebuilt 2026-11-22 18:54:26 by the w299 cook, sha256 `13349323FCE2330044060889C881481FA25409FCFD63B6FCDCCF468FEECED259`, archived byte-identical to the built binary -- the 180 829 184 B / 2026-10-26 figure was inherited; the on-disk archives are stamped 08.11.2026, so the target broke between 08.11 and the function's 14.11 arrival, not on 26.10) ·
controls bound in C++ (**9** actions, **13** `BindAction` at HEAD, including a new `Esc` → pause menu and
a new `Q` → peek; re-derived from source this session, `GNCharacter.cpp:226-233` + `:318` and
`:861-880` at HEAD — worktree `:233-241` + `:331` (10 actions) and `:972-996` (14 binds);
⛔ **the `:219-226`/`:261`/`:689-708` and `:181-188`/`:642-661` this row carried were inherited and wrong**) ·
night GameMode and Grandpa's AI (state machine `Wander→Stalk→Charge→Attack/Retreat` is in the
source and compiles; ⛔ **only `Wander` is reachable at runtime** — see below) · Grandpa imported
as a SkeletalMesh with 4 AnimSequences and `BP_Threat` — ⛔ **CORRECTED 2026-10-06: the claim that
v43 is UNUSED is REFUTED from C++, not from a log.** `GNThreat.cpp:1172` hard-codes
`/Game/GN_Character/GN_Grandpa_v43.GN_Grandpa_v43` and `:1191` calls `SetSkeletalMesh(V43)`
(⛔ the `:1131`/`:1150` this row carried were the pre-5.9 tree at `b7f214f`). There
is **no branch choosing between two meshes and no fallback**: `:1179-1186` is an idempotency guard
("already v43 — either the Blueprint set it, or BeginPlay ran twice") and a failed `LoadObject` at
`:1187` simply leaves the mesh as-is rather than reverting to the old one. **The `BP_Threat` editor
reference is irrelevant to what runs.** So the mesh on screen is v43 and the two defects it fixes
(the jaw rod bisecting the face; the mask reading as a flat photo card) are addressed — though
whether they *look* right is a render-gate question (§4.1), not a C++ one. ⚠ **The cited size/date was stale twice:** `GN_Grandpa_v43.uasset` measured **8 135 357 B**, mtime **2026-12-06 19:56:49** — the 5.9 migration resave, and it is committed (`git cat-file -s HEAD:Content/GN_Character/GN_Grandpa_v43.uasset` = 8 135 357 B, `git status` clean); the **7 475 717 B** / **06.10.2026 5:57:45** this row carried was the pre-5.9 reading, and the "6 410 524 B, 26.09" was the one before it · his Idle animation demonstrably plays
in PIE, **24 831 `mode=1` lines with 0 `mode=2` and 0 `live='None'`** in a 360 s park run
(`H_runH_allgn.log:3302`→`:28264`) · DLSS SR/RR and Reflex working — ⛔ **but "working" concealed a false
claim until `2249ad2`: SR was NOT on preset L.** All **239** preserved observations read
`Default(0)`, because `GNGameUserSettings.cpp` wrote **0** over the ini's **12**. ✅ **Preset L is
NOW applied** — receipt `_staging\dlss_game_preset12.log:2534` reads
`NGXDLSSPreset=Preset L(12), NGXDLSSRRPreset=Preset F(6)` · **all 4 levels exist**,
`Content/` at **672** `.uasset` (re-measured 2026-12-08 by the w17-licences lane — Art 482 · Audio 78 · `Audio_Lossy` 61 · `GN_Character` 27 · `GrandpaNight` 7 incl. Cutscenes 3 · `GN_Debug` 6 · `TempW35*` 11; the 2026-12-07 reading of **669** and the 10-05 badge below are history) · 49 synthesised SFX, 12 music cues, 44 voice lines on disk
**and imported** · **PIE runs and the park now has a real pawn** —
`_staging\H_runH_allgn.log` logs `player=(-2500,4400,100)` on a 360 s night with both chase
beats resolving against real geometry.

> **Everything in the old "100 tests, 100 pass" line is superseded.** See §3 trap 5:
> the nullrhi suite is green apart from one by-design red, and **the RHI population is green at
> the render-fix wave (309/308/1, w12) — the earlier w9 wave's 294/291/3 had two render reds,
> both DIAGNOSED, not undiagnosed product regressions**: menu = **INSTRUMENT** (the bar is drawn;
> the probe reads an unpainted widget), loading = **STALE-TEST + INSTRUMENT plus one measured
> product-brightness shortfall at 1.72:1 against the claimed 2.44:1** — both fixed and verified
> by w12 (§4 Tests row, `_staging\roadmap\render_fail_diagnosis.md`);
> the numbers that were wrong are now measured rather than inherited.

**Does not work, or unverified:**

| Area | State |
|---|---|
| Levels | **4 of 4 exist.** ⛔ **RE-MEASURED 2026-12-07 (docs-verify lane):** `L_ParkNight` **674 835 B**, `L_FactoryNight` **449 064 B**, `L_TowerNight` **246 340 B**, `L_HomeDawn` **201 263 B** — every figure after this note is the 2026-10-05 reading, kept as history. **2026-10-05 reading:** `L_ParkNight` **669 675 B** (re-saved + committed at HEAD `bd0f3e7`, blob `c45b863`; the 10-05 figure 666 675 B is stale), `L_FactoryNight` **445 803 B**, `L_TowerNight` **219 867 B**, `L_HomeDawn` **200 583 B** — ✅ committed clean (the rim-light `0ada07f` grew it from 147 622 B; all four maps verified clean on disk this session, so the old "Home is dirty" warning is retired, not deleted: a size for a live `.umap` stays a moving target, §2.4). Park re-saved at HEAD `bd0f3e7` (666 675 → 669 675 B); Factory re-measured and unchanged; `L_TowerNight` **219 867 B** matches its committed blob exactly. (Was 219 482 / 147 135 — both wrong.) `L_TowerNight` and `L_HomeDawn` still lack an enclosing shell. The real gap is **partially built**, not missing. Audit: `Research/level_reality_audit_2026-09-29.md` |
| `L_HomeDawn` spine | ✅ **The stairwell is real and the test was wrong about it.** The flight is inside `SM_Home_Floor`, not a separate mesh: 160 verts in the shaft footprint across 30 distinct Z heights, 17.857 cm rise / 20.571 cm going = **40.9°, inside the 44° `agent_max_slope`**. All 8 spec zones are authored (`gen_home.py:261-267`); the H2 corridor is 593 wall verts. `TP_Stairwell` added at (140, 200, 0). The corridor reverb zone was **never missing** — it is `HZ_H2_Corridor`, named to the spec's own zone ids like its four siblings. Test renamed `StairwellSpineIsAuthored`. `d220efd` |
| **`L_ParkNight` pawn** | ⛔ **WAS SHIPPED WITH NONE — now fixed, and the old receipt was void.** `FindPlayerStart: PATHS NOT DEFINED or NO PLAYERSTART with positive rating` + `Couldn't spawn Pawn of type GNCharacter`; player at `(0,0,0)`; both chases `outcome=Captured elapsed=0.33s contact=0cm`. **The 360 s `OnNightSurvived` receipt this file carried for two days was a night with no player** — the win resolves on the clock (`GrandpaNightGameMode.cpp:1812` `ResolveWin(FName(TEXT("dawn_timer")))`, worktree; the `:950-961` this row carried was the `GetAudioDirector` helper) and an empty world satisfies it. ✅ **A second, independent receipt (`79c43d0`):** the same night logs `player=(-2500,4400,100)` in both `chase end` lines, so the pawn is at the authored PlayerStart and not a fallback. ⚠ The header banner used to still list this as OPEN; it is not. ✅ **Fixed in two steps, and the operative start changed again.** (a) `d0fe322` added `PlayerStart_1` at (−2500, 4400, 124). (b) **W18 then found `PlayerStart_0` was encumbered by exactly one actor, `AAA_Treeline_05`** (`pawn_fits=0`); moving that tree flipped `pawn_fits` 0→1, and a **fresh relaunch at HEAD** proves `PlayerStart_0` is now the operative ship pick: `_staging\w21_pie_L_ParkNight_140611.log:3315` `pawn_fits=1`, `:3317` `playerstart SELECTED name=PlayerStart_0 loc=(2100.0,-2100.0,200.0) … engine_would_have_picked=PlayerStart_1`, `:3593` `night survived … elapsed_s=360.009 event=OnNightSurvived`. So the centroid rule now selects the **authored apron start `PlayerStart_0`** and `PlayerStart_1` is only the fallback. Receipt `_staging\w18_RECEIPT.md` §JOB 3 (⛔ its `:3171`/`:3317`/`:3593` pointers in the W19 brief were wrong — `pawn_fits=1` is `:3315`, `PlayerStart_1` fits too at `:3316`, and `loc=(2100,-2100,101.3)` is the pawn floor datum at `:3386`, not the start); map re-saved and committed at HEAD `bd0f3e7` (`L_ParkNight.umap` blob `c45b863`, **669 675 B**). `known-false-claims.md` §39 |
| Other levels' pawns | ⛔ **NOT park-only, and the three levels are three different cases.** `L_FactoryNight` **was never affected** — "pawn spawns, no fix needed", zero warnings, `Win … elapsed_s=360.000`. `L_TowerNight` **had a `PlayerStart_0` that the GameMode rejected**; a second was placed at (0, 400, 90) and persisted 217 507 → 219 482 B, and that figure has since moved again to **219 867 B** (10-05). `L_HomeDawn` **spawns a pawn at the engine's fallback (−94, −10, 80), not at its own authored start**, and still carries only **one** `PlayerStart`. Whether the GameMode now accepts it is `UNVERIFIED` — UPDATE 2026-10-13: a live `GNCharacter_0` pawn spawns on HomeDawn with zero warnings in two full committed nights (AFTER2 `20e8e3e`, NOTHREAT2 `e407be4`), both ending `OnNightSurvived`; whether that pawn is the authored start or the fallback is still UNVERIFIED. Source: `_staging\commit_msg_three_levels.txt`. **Do not write "the park" as though it were the only level** |
| Park art | `UNVERIFIED` **in both directions.** The only artefact that settled "greybox" is 20 h stale; the actor roster is 12 days stale. Cite neither verdict |
| Park lamps | ✅ **SETTLED — the "all 11 lamp housings are toppled" claim is REFUTED for the shipped map.** W18 measured, live, transform + bounds on the same object (`_staging\w18_RECEIPT.md` §JOB 1): **4 upright `SM_Park_Lamp` plaza housings** — local box 70.4336 × 38.6493 × 387.0555 cm × actor scale 1.808318 ⇒ world z-span **699.920 cm = UPRIGHT**, residual against upright **0.000 cm** (against toppled 572.554 cm) — plus **7 `SM_industrial_wall_lamp` wall sconces** (correctly horizontal, **never toppled**). That is **11 lamp actors but only 4 housings**, and all 4 are upright. The "toppled" reading was an **untracked, stale census** whose AABB fit only lands as **pitch** (`w13_park_census.py:70-71`, `r3(v)=[pitch,yaw,roll]`); as yaw it misses by 618.5 cm, as roll by 630.6 cm. The `Rotator` arg-order bug it names (`unreal.Rotator(pitch…,yaw…,roll…)` positional into `(roll,pitch,yaw)`) was **real and latent, and is now FIXED to keyword form at HEAD** (`a2c685c`; current `art_pass_park_v2.py:1716` uses `roll=`/`pitch=`/`yaw=` keywords). ⛔ Commit `a284cc8`'s message ("all 11 lamp housings are toppled by a Rotator argument-order bug") states a defect **that is not in the shipped map** — w18 records that it needs a correcting record; this row and `w18_RECEIPT.md` are that record. Rule: **never trust a commit message over the receipt it cites.** |
| AAA art detail | 🚧 **~5 % — measured 0 of 27 checklist items, and 0 of 4 acceptance gates executed** (`_staging/roadmap/w22/w22_status_audit.md:45`, correcting the earlier "1 of 27"). Both earlier "structural" blockers were premise errors: `GN_Face` is `MSM_DefaultLit`, but that does not block Normal input — the normal-map asset is simply absent; `GN_Cloth` is `BLEND_Opaque` and the masked tatter pass is missing because the `T_Cloth_Tatter` mask asset does not exist. Still OPEN — design ready (`_staging/roadmap/design_aaa_gates.md:24-33, :112-116`), no owner ruling |
| Chaos Cloth | ⛔ **NOT STARTED as a *simulation*, and any wording implying the asset is missing is RETRACTED.** ⛔ **CORRECTED 2026-10-05: "no `UChaosClothAsset` exists anywhere" is FALSE.** `Content\GN_Character\CA_GN_Cloak.uasset` (**1 241 042 B**) byte-scans as **`ChaosClothAsset` ×4** (`PhysicsAsset` ×5, `SkeletalMesh` ×2) — it IS a cloth asset, authored for `GN_Grandpa`'s skeleton (`W6_RECEIPT.md:97-105`). The separate `GN_Cloth.uasset` (13 797 B) **is** a `UMaterial` (×31) — that sub-claim holds. ⛔ **What is still blocked is the BINDING, not the asset:** `USkeletalMesh::MeshClothingAssets` is **read-only in this build**, so it cannot be set from Python and needs the Cloth panel or C++ (`W6_RECEIPT.md:109-124`). Binding goes on the **skeletal mesh**, never the `PhysicsAsset`. ⛔ **CORRECTED 2026-12-07 — "there is no hood geometry" is FALSE; the hood is in the character mesh, not the sim asset.** `CA_GN_Cloak` simulates a cape-only sheet (5 198 verts, z ends 144.002 cm; head/jaw banned from the sim), but `GN_Grandpa_v43`'s `GN_Cloth` material slot carries the garment **hood included** (32 449 faces, z 12.73–181.87 cm; z ≥ 170 cm is 100 % `head`-weighted; headless Blender measurement in `_staging/roadmap/p1_3_cap_ruling_brief.md` §3) and it renders in `Research/evidence/w300_ship_front_196cm.png`. So the garment is delivered; cape-only is a limitation of the *simulation*, not an absence of geometry. UPDATE 2026-10-13: this row's "NOT STARTED as a simulation" and "still blocked is the BINDING" are both SUPERSEDED — the cloak IS bound (section 2, `GetSectionClothingAsset(0,2)` non-null) and IS simulating, and what it does wrong is render GIANT near-lens chrome, proven pawn-attached by threat-hidden elimination (`e407be4`) with the body arithmetically excluded. Static audit is exhausted (clean sheet, green maps); the divergence is runtime-only and cut-independent (`3324d89`). UPDATE 2026-10-16: MECHANISM FOUND — the Grandpa bind chain carries a 100x bone scale (metre->cm baked as bone scale at FBX import; composed rows 100/100/100 both meshes, runtime `spine02 s=(100,100,100)`, `ClothGeometryScale=1.0`) while Chaos strips refbone scale to 1 (`ChaosClothingSimulationCloth.cpp:1005-1006`, `FRigidTransform3`), freezing the 128 infinite-mass pins 100x off-seat (predicted (0,-24.55,-5.08), measured (0,-23,-5)) and dragging the sheet apart 216->5934cm. FIX = reimport `Art/GN_Grandpa_v43.fbx` with correct units + re-bind cloak (own eyes-gated lane; anims/physics likely share the 100). Test 9 `GrandpaNight.Cloth.SimStaysFiniteAndBounded` reproduces it in-suite and stays RED until then. Receipt `_staging/w30_CLOTH_NARROW.md`. **UPDATE 2026-11-08 (w98): the light-show half is measured and FIXED, and it was a THIRD defect - the asset had NO distance constraints at all.** `CA_GN_Cloak` measured `0/1 lod(s) had MaxDistance enabled` and `512 tethers of which 512 were self-attachments` - a tether from a vertex to itself, i.e. zero length and zero effect - so nothing held the dynamic vertices near their animated position and the sheet left the body. `GNClothCollectionAuthor::ApplySimulationConstraints()` now authors them: `tethers=4330 untethered_dynamic=0 bad_anchor=0 max_tether_cm=139.891 maxdistance_high=100 maxdistance_hem_cm=60`, asset 1 244 571 -> **1 275 734 B**, second run byte-idempotent, in-suite span 627.7 -> **227.2 cm** (still a non-gating diagnostic). Load-bearing by revert: the pre-fix backup gives `tethers=512 untethered=4074 bad_anchor=256` and `Cloth.SimConstraintsAreAuthored` red. ⛔ **The mesh is no longer 1.7x oversized, and the 325.1 cm / 0.5906 pair below is history.** The live asset measures **181.9 cm** against a **196 cm** capsule (44 r / 98 half-height), so `GNThreat.cpp:1275-1296` derives the component scale from the two bounds: **196 / 181.9 = 1.0777**, logged `threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm, origin_z 90.93 -> rel_z -98.00` (`_staging/testrun_w9_final2_nullrhi.log.copy:4027`, 19 occurrences; the pre-HUD final copy has the same line at `:4074`, 2026-12-07). ⛔ **"A correct reimport yields 1.0" is REFUTED for this file**: `_staging/roadmap/blender_grandpa_units.md:79` measures the FBX at 181.865133 cm, so a correct reimport lands near 1.0775 and still hits 196 cm exactly — do not chase 1.0. The earlier `192/325.1 = 0.5906` / `threat mesh scale 0.5906: mesh 325.1 cm -> capsule 192.0 cm` was the pre-v4-cloak import, kept as history. ⛔ **And the animation is CLEARED as the carrier**: all four clips carry **no bone scale** (worst deviation 0.0000 over 25 bones x 3 times x 4 clips) and **no bone translation** away from the bind pose (0.0 cm), with a cross-clip fingerprint control (1771.14/1771.53/1771.92/1772.22) proving the compressed stream is really decoded. ⚠ **Later the same session rotation over each clip's own timeline was measured too, so the user's animation hypothesis is refuted by measurement and not by assertion: no clip is static** - Idle moves **2/25** bones (31.9 deg on `head`), Walk / Charge / Grab each move **9/25** (43.8 / 33.8 / 77.0 deg). Residual: three sampled times per clip, so it is "the clip demonstrably moves", not a per-frame curve. Receipt `Research\w98_grandpa_artifacts_2026-11-08.md`. **UPDATE 2026-12-07 (E1): the v4 cloak re-import (`b7f214f`) WIPED those w98 constraints** — at HEAD `b0cb55e` the asset was 1 401 344 B with `tethers=3023 untethered=693 bad_anchor=3023` and `Cloth.SimConstraintsAreAuthored` **red** (`_staging/testrun_w99w5_nullrhi.log:3876`, `:3878`). **E1 repaired it 2026-12-07:** both repair calls `passed: True`, saved; working-tree asset **1 406 888 B**, sha256 `d4dfdbc7b629…`, gates `kinematic=1482 tethers=3716 untethered_dynamic=0 bad_anchor=0 max_tether_cm=124.668 hem=7.2` (`_staging/roadmap/e1_cloth_receipt.md:12-50`), and a fresh process re-opened it green (`SimConstraintsAreAuthored` **Success**, `_staging/testrun_w99e1_nullrhi.log.copy:3864`/`:3866`). ⚠ **The committed blob is still the pre-E1 1 401 344 B until a commit lands** — the repair exists only in the working tree. Residual: `IDEMPOTENT_BYTES=False` (equal sizes, differing bytes; logical idempotence held). ✅ **CLOTH-TEST HARDENING — 2026-12-08 (w17 clothfix lane, working tree, uncompiled): Q1-Q4 closed.** The layout tripwire is anchored to the `bounds_cm_predicted` object instead of scanning the whole sidecar file (a compact reformat of `bounds_m` used to turn it red with a message that called the change harmless), the JSON presence checks parse instead of substring-match, the counts assertion reads the live `counts.verts/tris`, and a wrong `#endif` label is corrected; **S1-S7 sabotage recipes recorded** (not executed — the lane ran no build). Receipt `_staging/roadmap/w17_clothfix_receipt.md`. |
| **Stalk / Charge** | ✅ **THE LADDER IS OBSERVED (`ff6c9c1`) — it was never broken, only unobserved.** `GNThreat.Perception.WalkStalksAndSprintCharges` drives the real private handler and logs `crouch 0.2475 → Wander`, `walk 0.5500 → Stalk`, `sprint 1.6500 → Charge`, `crouch-while-Charge → Charge` (silence is not an all-clear, or standing still would disarm the whole escalation). Proven load-bearing: reverting `StalkHearingThreshold` 0.3→0.60 gives 162/6 and the log reads `state Wander`. ⛔ **The mechanism claim is still true and still the reason nothing was ever observed:** every promotion in `OnPerceptionUpdated` (`GNThreat.cpp:1864`, worktree; was cited as `:1759`, `:1266`) is loudness-gated (`:1891-1892` Charge, `:1893` Stalk, worktree; was cited as `:1787`/`:1788`, `:1295`/`:1303`) and **the only two `ReportNoiseEvent` call sites in the module are player actions** (`GNCharacter.cpp:2856`/`:2861`, worktree; was cited as `:2291`/`:2296` at HEAD, and `:1693`/`:1698`, `:1620`/`:1625` before that — two sites is right, every one of those pointers was wrong), so an unattended PIE run with a player at `(0,0,0)` and `stamina=0.00/6.00` emits nothing. **The same gate blocks the flashlight-beam kill (`GNThreat.cpp:2264`, worktree; was cited as `:1608`) and battery drain.** `expectedState=Charge` in the chase log (`GrandpaNightGameMode.cpp:2626`, worktree; was cited as `:1500`) is **a logged field, not a command**. ⛔ **Still unproven: the perception PIPELINE** — the synthesised stimulus deliberately does not run `UAISense_Hearing`'s distance/occlusion, which is the engine's. The honest coverage claim is "the gate", not "the hearing". ✅ **AND 2026-11-05 (w92) OBSERVED THE HEARING ITSELF, IN A PACKAGED BUILD, DRIVEN BY REAL INPUT** — one sprint footstep (`_staging\w92_runC.log:2055` `chase noise gait=sprint loudness=1.6500`) put him into `Charge` on the same tick (`:2059` `threat state -> Charge`) and he committed a `2951cm` move to the noise location (`:2071` `threat move request state=Charge … accept=220.0cm`), then gave up after a measured 12.014 s (`:2089`, matching `GNThreat.cpp:2363`, worktree; was cited as `:2189`). So the synthesised-stimulus caveat is closed for the *noise → Charge* leg: `UAISense_Hearing` is live with a real player's footsteps. ⛔ Still unproven: `Stalk` in a real run (the walk step at `_staging\w92_runC.log:2025` `loudness=0.5500` did not promote him, and that line carries no distance, so *why* is `UNVERIFIED`), and the hearing range/attenuation (a sprint at `3 443 cm` was heard; the walk's distance is not logged). `known-false-claims.md` §43 |
| Animation | ✅ **The `animToPlay=None / mode=AnimationBlueprint` defect does not exist** — 24 831 `mode=1`, 0 `mode=2`, 0 `live='None'` over a full 360 s park PIE night. There is **no `BlueprintAssignable` anim delegate and no BP event node**; `PlayAnim` is C++-only (`GNThreat.h:226-227`, call sites `GNThreat.cpp:1749`/`:2170`, worktree; was cited as `:1644`/`:2038`, and `:1151`/`:1426` before that), so the delegate hypothesis is **moot**. ✅ **And the real defect that replaced it — the 68.97 Idle↔Walk switches/s thrash — is FIXED** (`2018c69`): `GNThreat.cpp:1537` read `WanderMovingSeconds` in the off-delay arm, so the idle accumulator was written and read nowhere. ⛔ **Re-measured 2026-10-05: `:1537` is now a bare `break;` inside the `case EGNThreatState::Wander:` arm** — the fix moved, so this line number is now *evidence of a moved fix*, not of the fix itself. The gate is a public seam with 5 tests, proven load-bearing by reverting the token. `known-false-claims.md` §42 |
| Audio in `Content/` | ✅ **61 imported and PLAYING.** `Content\Audio\SFX\` 49 + `Content\Audio\Music\` 12, matching `registry=61 clips` (`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3252`). **The per-beat gap is CLOSED**: beds start (`NightWithGrandpa.log:3569` `music bed clip='MUS_Chase_1' … started=1`), stingers play and **voice lines play** (`:3574` `voice=EGNVoiceLineId::Grandpa01 played=1`). `no-UGNAudioDirector` is now **0** in the live log (it survives only in the 28.09 log, 9 hits). ✅ **And the 61 were re-imported from `Audio\Mastered_dcfix` on 10-05** — of the originals **7 were over ceiling and 0 clipped** (worst `MUS_Ambient_Factory` at **−0.08 dBTP**), and the shipped tree is **61/61 PASS**, worst **−4.04 dBTP**. ⛔ **"44 of 61 breach −4 dBTP and 5 clip" is RETRACTED: 44 is the *voice-line* count, a different asset class.** `_staging\W6_RECEIPT.md:74-80`. ⚠ `played=1` is the log's own claim — **a human has still not listened**; do not call audio "verified" on a log field alone |
| MetaSounds | ✅ **WIRED — 2026-12-10 (w21 wave).** `MS_GN_Footstep` authored in place — `UE.Source.OnPlay` + **3 user inputs** (`InSurface` Int32, `InThreatState` Int32, `InIntensity` Float), **18 waves** (6 per surface) via per-surface Trigger Select banks, **52 nodes**, sha256 `459851a7…`, fresh-process verified (`_staging/roadmap/w21/w21_ms_verify.json`); four `MS_GN_Stinger_*` per-stinger assets verified (5 nodes, 1 wave, zero user inputs); C++ seam in `GNAudioDirector.{h,cpp}` — family table (`Footstep`/`Ambience` contract-gated, `Whisper`/`Stinger` asset-gated) `cpp:523-529`, route table `:554-560`, `ResolveMetaSoundAsset` / `GetUsableMetaSound` / `StartMetaSoundOnVoice`, `MakeFootstepMetaSoundParams` (`h:875-876`); **5** `GrandpaNight.MetaSound.*` tests (`Tests/GNAudioMetaSoundTests.cpp`, incl. the positive-path `FootstepPlaysThroughTheSeam` added by the review pass and sabotage-proven); legacy `MS_GN_Stinger` / `MS_GN_Whisper` stay on disk **byte-identical to HEAD** (`2743916a…` / `e03a4930…`) with **no code path**. Gate at the w21 fold (history; current counts are in the status block above and `docs/ROADMAP.md` banner — w25: 407/406/1 and 414/413/1): suites **396/395/1** and **403/402/1** (MISSING 0), lint PASS 0/77. ✅ **The cook half was DELIVERED by W12 (2026-12-10):** `Config/DefaultGame.ini:209` cooks `/Game/Audio/MetaSound`; the shipped `_ship\W21` pak carries **8** graphs + **46** graph-bound `/Game/Audio/SFX` file entries where W18 carried **0/0** (+7 616 146 B total, bounded — design §5.3 predicted the wave pulls), and both seam branches are proven in packaged Development archives with real input — branch A `metasound … declared_by_graph=3 present=[InSurface InThreatState InIntensity ] usable=1` + 4 `metasound play` against 4 real footsteps; branch B (asset absent from the pak) exactly one `metasound missing … falling back` + 4 WAV `surface step` lines (`_staging/roadmap/w12/w12_release_receipt.md`). ⛔ **Still not delivered: a human listen** (suite audio device is null — audible verification `UNVERIFIED`). Receipts: `_staging/roadmap/w21/w21_wave_receipt.md`, `w21_metasound_receipt.md`, `w21_metasound_seam_receipt.md`, `_staging/roadmap/w12/w12_release_receipt.md`. **Pre-w21 state, kept as history:** 4 assets as one-input passthroughs, ZERO of the 8 contract slots bound, 1 of 6 footstep waves, ZERO C++ references; the header's invented "MetaSound families" consumer was CUT (`GNAudioDirector.h:35-41`); design `_staging/roadmap/design_metasound.md` |
| Audio layout | ⛔ **7.1.4 is IMPOSSIBLE, not merely "unconfigured"** — and ⛔ **the reason was wrong until 2026-10-05.** It is **not** that the engine refuses 7.1: **UE 5.8 supports 7.1 *output*** (`EAudioSpeakers` has 8 members, no height, which is exactly 7.1). The **real** cause is the endpoint and the mixer: the Windows render endpoint is **2 channels** (`Wasapi render stream hardware supports num channels: 2`, `NumDirectOutChannels=0`) and **the platform mixer downmixes**, so 7.1.4 = 12 channels can never reach this machine's output. ✅ **And the deliverable is unchanged — for a stronger reason:** **Steam Audio binaural REQUIRES a 2-channel output**, and **multichannel sources are 2D-only**, so HRTF stereo is the *only* mode where a sound is **both placed and spatialized**. The **44** real 12-channel WAVs exist and are **ARCHIVE-ONLY** — they cannot reach this machine's output. ⛔ **And "fix `AudioMaxChannels=8`" is a misunderstanding to be removed, not applied**: it is a **concurrent voice limit**, not a speaker count; the value at `DefaultEngine.ini:26` is `32`, and the quality level's own `MaxChannels=32` at **`:654`** is a *voice* limit too — ⛔ **and it was already `32` at `:654` in `2249ad2`; the `:620` this row cited never held that value**, so this pointer is a pre-`fb47eef` staleness and is NOT part of the +21 shift. ⛔ **The config's own comment now says the OPPOSITE of what this row claimed:** `:621` reads *"THE TWO 8s ARE UNRELATED, AND SAYING THEY "AGREE" WAS THE BUG"*, and `:618-619` reads *"MaxChannels here is a SIMULTANEOUS-VOICE cap, NOT a speaker count. 32, and the previous 8 was a speaker count pasted into a voice field."* ✅ **And the historical `MaxChannels=8` was NOT inert: it DID override the platform's 32, causing silent voice culling against a director that plans 20 voices. Fixed in `2249ad2`.** `web_verify_wave_2026-09-30.md:38`/`:40`. ⛔ `Config/**` was not owned at audit time — reported, not edited |
| Audio docs | ✅ **The generator defect is FIXED (2026-10-01 ~13:06, audio lane).** `E:\GNight\.tools\audio\build_audio_sources.py` is now 383 lines: `_VOXCPM2_LICENCE` cites the HF card **plus a revision hash**, `_VOICE_PROV` asserts **no CPML on the playback path**, the archived pack is `SUPERSEDED, does not ship`, and the script **refuses to overwrite** (`--check` / `--force`). ⚠ **Residual: `--force` is LOSSY** — it emits the 51-row skeleton and would delete the hand-authored corrections, the audibility section and the addendum. **Prefer editing `AUDIO_SOURCES.md` by hand.** `known-false-claims.md` §32 |
| Settings menu | 🚧 **BUILT and RENDERED - and the settings page's soft-lock is FIXED.** The menu, pause menu and calibration screen all exist in C++ with real widget trees and were captured to PNG. ✅ **The calibration screen IS reachable, and the "zero callers" claim that used to sit here is REFUTED (section 6 item 3)** - `GrandpaNightGameMode.cpp:884` sets the class (worktree; HEAD `:862`), `GNMenuWidget.cpp:2780` adds the row, `GNMenuSystem.cpp:1149-1152` dispatches it (re-measured 2026-12-07; the `:736`/`:2639`/`:929-932` this row carried were the pre-5.9 pointers). What IS still true: `r.AllowHDR` is `ECVF_ReadOnly` default 0, so its HDR branch has no runtime coverage on this machine. `gn_menu_main.png` shows a working main page (Play / Open Settings / Quit). ⛔ `gn_settings.png` had shown a single row labelled "Display Mode" and no Back button - enter Settings, you could not leave; the page is now a `UScrollBox` with `SetScrollBarVisibility(Visible)` and `Back` is reachable. ✅ **The scrollbar IS visible, measured in a packaged window (2026-11-01)** - 440 of 440 px above L>55 at x=1233, thumb `R120 G120 B124` against track `R62 G64 B70` (~4.9:1). Still untested: a click at the bottom of the scrolled list leaving the page. **→ NOW TESTED BY INPUT, 2026-11-01, and it found a defect.** A real wheel scrolls the list to its bottom and `Назад` is on screen (`_staging\w72_b_settings_bottom.png`), so the page IS leaveable — but clicking `Назад` does **not** return to the main menu: it closes the menu and **starts the night** (`menu world paused=0`, `menu widget visible=0 screen=Closed`, then the `CS_01_Gate` cutscene). `BackFromSettings` (`GNMenuSystem.cpp:898`) routes the main-menu origin through `CloseMenu()` — the same call `Play` makes at `:1113` — defended by a comment claiming the main menu and a close are "the same end state", which the product's own log contradicts (`paused=1` vs `paused=0`). The suite missed it because `GNMenuWidgetTests.cpp:889-890` asserts only `!= Settings`, never the destination. ⛔ **NOT FIXED — the behaviour is documented, not changed.** → ✅ **FIXED 2026-11-01, and proven by input.** `BackFromSettings`'s main-menu arm now calls `OpenMainMenu()` (`GNMenuSystem.cpp:1053`, definition `:1010`; `:913` was the pre-5.9 pointer) instead of `CloseMenu()`, the false "same end state" comment is replaced by the measured before-state, and both suite assertions now name the destination (`TestEqual(..., EGNMenuScreen::MainMenu)`, `GNMenuWidgetTests.cpp:908`/`:916`; `:888`/`:896` were the pre-5.9 pointers). Load-bearing: reverting the product call alone gives **242/2** with `SettingsBackRowNavigatesInsteadOfCycling` as the extra red. Proven in a **fresh packaged process** by real mouse clicks — `_staging\w73_packaged_run.log:1886` `menu state=MainMenu paused=1 origin=MainMenu` after one click on `Назад`, with **0** `menu world paused=0` lines at that moment (the same instrument later counts 1 at `:1887`, so the 0 is absence, not a dead probe); clicking `Играть` then gives `:1892` `menu play RESUMED a night already in progress (no level travel)`, so no soft-lock. Suite unchanged at **244/243/1** `-nullrhi` and **251/250/1** RHI; both cooks exit 0 and both archive exes are byte-identical to the built binaries. Receipt: `Research\w73_settings_back_fix_2026-11-01.md`; frames `Research\evidence\w73_back_returns_mainmenu.png`, `w73_play_resumes_night.png`. The original finding remains at `Research\w72_settings_back_finding_2026-11-01.md` ✅ **A CONTROLS LEGEND SHIPPED (`6ce7e02`) — as a SECTION of this page, not the "Controls tab" `UI_SPEC.md` §7 asks for, because this menu has no tab mechanism (one page, one scroll box).** Nine verbs, RU/EN, keys then verb. It is drawn from **`AGNCharacter::ControlLegend()` (`GNCharacter.cpp:324` at HEAD; table `:346-390`), defined just below the `MapKey` calls it describes (`:255-319` at HEAD; was `:250-306`)** — a second hand-written copy is the "the help screen lies" defect, so the table that binds IS the table that prints, and `NightWithGrandpa.Menu.Widget.ControlsLegendMatchesTheRealBindings` (`Tests\GNMenuWidgetTests.cpp:4646`; the `:4204` this row carried was wrong — re-located 2026-12-07) compares it against the CDO's real mapping context **in both directions**. Proven load-bearing: deleting the `Q` line alone → **253/2**, the extra red reading `Expected 'GNIA_Peek is bound to Q, and the legend names that key' to be true` (`_staging\testrun_w89_revert_nullrhi_nullrhi.log:6256`); restored → **255/254/1**. ⛔ **And `295ee16` found that three of those assertions could not fail** — the shape this project keeps rediscovering. A **tenth** verb was invisible (the key check was per-key over a hand-listed nine, so a new action's key sat in `Bound` and was never looked at); **two verbs merged into one line** were invisible (nothing compared rows to verbs, so every key stayed claimed and a verb vanished); and the **Russian label had no test at all** — reverting the label selection in `AddControlsLegendSection` to `Row.Keys` re-shipped "arrows"/"mouse" on a Russian page and left every assertion green. Closed and proven by reverting the product: **255 found / 252 Success / 3 Fail** (`_staging\testrun_w89e_revert_nullrhi_nullrhi.log`), `:6256` `'one legend line per bound verb … to be 9, but it was 8'` and `:6499`/`:6501` the two language assertions; restored → **255/254/1**. The height formula also existed **three times** (the section, `GetContentHeight`, and the test), so restyling the heading moved the painted page and left the assertions green — it is now one function, `GNMenuLayout::LegendBlockHeight`, and the test pins the measured **288 px** for ten lines. **Text blocks, NOT rows**: a row is a button with a value column, a click and a focus stop, so nine legend rows would be nine focus stops on nine paragraphs and would move the row count every settings test pins — the packaged log says `rows=24` before and `rows=24` after (`_staging\w73_packaged_run.log:1881` vs the w89 run `:1882`). `GetContentHeight()` counts the block (+288 px → `settings page content: 1436 px for 24 rows`, `_staging\testrun_w89d_rhi_rhi.log:7241`). ⛔ **Two defects the FRAME caught and assertions could not:** an 8 px "section break" (`SlotTopPaddingFor(Secondary) * 4`, and `Secondary` is `RowGap = 2`) that made the heading read as part of the row above → `Spacing().GroupGap * 4`; and `arrows`/`mouse` in English on a Russian page → `FGNControlLegendRow::KeysRu`, filled only where the label is a word. Defect frame kept: `Research\evidence\w89_settings_legend_before_ru.png`. Proven by real mouse clicks in a packaged build: Settings → wheel → legend legible (`Research\evidence\w89d_settings_legend_ru.png`) → «Назад» → `menu state=MainMenu paused=1` with **0** `menu world paused=0` → «Играть» → `menu play RESUMED …` and the clock at **00:03**. ⚠ Not on the HUD, so a player who never opens the menu still learns nothing from it; no gamepad labels; no rebind screen. Receipt: `Research\w89_controls_legend_2026-11-04.md`. The toggle scoreboard behind the settings is **14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED** of 22 player-visible rows, re-derived from source 2026-12-07 (`_staging/roadmap/ui_recount_receipt.md`) — the old 14/1/4 was an API-toggle table, not a settings-page count; GI/Reflections/Shadows/Nanite/Music/Master now have runtime before/after receipts in the suite log. Renders: `Research\evidence\gn_menu_main.png`, `gn_calib_screen.png`, `Saved\shots\gn_settings.png` |
| Cutscenes / chases | 🚧 **THE THREE SEQUENCERS NOW HAVE A CALLER (`8bd1597`), and the camera-cut contradiction is RESOLVED.** `AGrandpaNightGameMode::SpawnCutsceneEndpoint()` runs from `BeginPlay` after `PresentMainMenu()`, so the cue cannot play behind the front end. The endpoint resolves the asset, spawns a `ULevelSequencePlayer`, and **mirrors** the event payloads itself (C++ cannot bind a Sequencer endpoint — that is editor work), dispatching each key to `UGNCutsceneReceiver` exactly once via a half-open `(From, To]` window. ⚠ **`PlayCutscene(FName)` on `AGNShotDirectorActor` still has zero callers** and that is now deliberate: it is a separate C++ shot-list system with its own camera beats, and the Sequencer path does not use it. ✅ **RESOLVED, and the GDD's standing contradiction at `GDD.md:215-216` is explained — then SUPERSEDED 2026-12-07: the cuts now EXIST and are BOUND.** The 2026-10-01 reading was true of the then-current assets: all three loaded as `tracks=1 cut_tracks=0 event_tracks=1 \| MovieSceneEventTrack(1)`, and a byte scan's `MovieSceneCameraCutTrack` strings were only the package NAME TABLE (`bindings=1`); the loaded track list had no camera cut track (`binding_count 0`). ⛔ **At HEAD `b0cb55e` the assets carry camera cuts.** ✅ **Re-confirmed at HEAD `820b5bf` (2026-12-09): `CameraCutsAreBound` is Success in the merged RHI run (`_staging/testrun_w18merged_rhi.log.copy:6069`), and the framing half of the question is answered by the w18 E3P staged-hold PIE frame (see the W18 block and ROADMAP §4 P1-4); the CS_03 eyes count was delivered in w19 (43/43/44, `_staging/roadmap/w19_cs03_eyes_receipt.md:14`) and the CS_03 head-turn beat was baked in w23 (keys 7→8, commit `2340989`, `_staging/roadmap/w23/w23_editor_receipt.md:21`).** Receipt `_staging/testrun_w99w5_nullrhi.log:4481` `CameraCutsAreBound` **Success**, `:4483-4485` each asset `cut_tracks=1 (root-list only=0) counted_cuts=1`, `:4486` `camera cuts across the three assets: sections=3 bound=3`; the assertions are non-vacuous (`Tests/GNCutsceneEndpointTests.cpp:389-407`: `Sections > 0`, `CutTrackCount >= 1`, `TestEqual(Bound, Sections)`), and the cut track lives in `Scene->GetCameraCutTrack()`, not `GetTracks()` (`:327-333`). **Framing quality is measured (w19: 43/43/44)**; what remains open is evasive play in a packaged night (the packaged-night receipt stood still through both chase windows) and the w23 head-turn reception in a packaged run. `GDD.md:225-227` specifies the framing in prose for all three. ⛔ **Runtime playback is PROVEN, in PIE (`79c43d0`)**: a full 360 s night on `L_ParkNight` logs `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6` with six events, all `accepted=1` — four voice lines, the `CS_INTRO_Arrival` music sting, and the input flag. **N was 6, and the bar is > 0.** Receipt: `Research/evidence/pi_parknight_cutscene_2026-10-01.md`. (Headless it cannot be shown: a synthesized `UWorld` does not drive a sequence player even with a `GameInstance`, so `mirrored_events=0` there is the fixture and not the product.) `known-false-claims.md` §44. UPDATE 2026-10-13 (CS_03): rim spotlight `Rim_CS03_Dawn` shipped in `L_HomeDawn` (`0ada07f`) and confirmed live in a fresh process, but the eyes bar is BEHAVIOR-SENSITIVE (AFTER1 passed 24 clearly, AFTER2 failed ~5): the static camera loses his wander (22.39° max, 6/55 out vs 17.7°), re-aim alone cannot contain it (best −2.21°), 500 cm pullback priced at +3.17° for 26 px. Order: cloth fix, then author station, then re-measure. `w23_AFTER2_RECEIPT.md`, `w23_CS03_FRAMING.md`, `w24_HOLD_SOLVE.md`. ⛔ **THE LOOP'S END WAS DRIVEN IN THE PACKAGED BUILD (w92), AND IT FOUND TWO CHASE DEFECTS.** The arc closes: menu → night → `CHASE_1` → `CHASE_2` → capture → jumpscare (`dist_to_threat=216.3cm` vs `attack_distance=220.0cm`) → `DeathSilence` → `EGNMenuPage::NightResult` → main menu by a real click (`_staging\w92_runB.log:2306` `menu leave action=ReturnToMenu`, `:2394` `menu state=MainMenu paused=1`); the death page takes keyboard (one `Down` moves the ring to «Выход») and mouse, and its `InputMode:UIOnly … Non-Focusable widget` error (`:2294`) is benign. **1 — a scheduled chase does not command the threat, and that is a WRITTEN CONTRACT:** `StartChaseBeat` (`GrandpaNightGameMode.cpp:2536` at HEAD; `:2170-2303` was the pre-5.9 range) sets the stamina profile, refills, opens the gate and logs; since w93 it ALSO reads `Threat->HearingRange` (`:2645` at HEAD; was `:2277`) to derive one lure's loudness and reports that noise at the player's position (a beat with no threat emits nothing - no `4000.0f` fallback, so the range has one owner) - but it still writes **no AI state**, `Rule->ExpectedThreatState` only picks the log string at `:2611` (was `:2243`), and `Tests\GNChaseTests.cpp:90` states the design (was `:81-82`) — *"The threat-state mapping is DATA, not forced: StartChaseBeat declares what the beat expects and does not drag the AI into it."* Measured: CHASE_1 ran its full 20 s with `contact=3172 → 3173 cm` and `threatState=Wander expectedState=Charge` (`_staging\w92_runA.log:2039`, `:2068`; wander dest 4 798 cm from the player at `:2054`). ✅ **AND THE LADDER IS REAL — the first real-input observation in a shipped build:** one sprint footstep (`chase noise gait=sprint loudness=1.6500`, `_staging\w92_runC.log:2055`) put him into `Charge` on the same tick (`:2059`), with a `2951cm` commit to the noise location (`:2071`) and a 12.014 s charge that matches `GNThreat.cpp:2189`. So the AI is noise-driven and it does answer a running player — `UAISense_Hearing` is proven live with real footsteps, and `known-false-claims.md` §43's "the honest claim is the gate, not the hearing" now has a shipped-build counter-example. ⛔ `Stalk` in a real run, and the hearing range/occlusion, are still unproven. **2 — a gate can open already satisfied, so the outcome is decided at the bell:** run B's CHASE_2 began at `contact=3182cm` against its own `lose=3000cm/2.0s` and resolved `LosesHim elapsed=2.01s of 26.0s` with the player standing still (`_staging\w92_runB.log:2186`, `:2196`); run D's CHASE_1 began at `contact=7030cm` against `lose=4500cm/3.0s` after the player merely walked 19 m back from spawn and resolved `LosesHim elapsed=3.00s of 20.0s` (`_staging\w92_runD.log:2042`, `:2056`). Inside the radius the beat runs its full length and the result depends on where the wanderer is (run A's CHASE_2 opened at `1817cm` → captured in 10.18 s; CHASE_1 at `3172`/`3443cm` → `Timeout` at 20 s). He **does** kill an idle player at the spawn (two runs, `190.189 s`/`03:10` and `254.440 s`/`04:14`) - but **the night is WINNABLE BY DOING NOTHING, and that is the sharper finding:** holding `S` for 8 s from spawn (to `(0,-2912)`) and then standing still for 352 s ends `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=359.939 event=OnNightSurvived` (`_staging\w92_runE.log:2381`) with `[GNHud] clock 06:00` (`:2391`), both chases resolving without contact (`CHASE_1` `Timeout` `contact=2386->2553cm`, `:2039`/`:2068`; `CHASE_2` `LosesHim 2.00s` `contact=5071->5208cm`, `:2178`/`:2189`). **So the amber clock IS reachable and was observed for the first time at 05:05** - glyph core measured `119,115,102` (R-B 17) against `116,115,112` (R-B 4) at 01:09 and 02:49 - but at `HudClockOpacity = 0.5f` (`GrandpaNightGameMode.h:544`, a documented Phase 1 choice at `:536-542`) it reads as faint khaki, not gold; the colour drawn is exactly the authored `#D8C89A`, the compression is the half-opacity. Both outcome pages are leaveable by a real click (`menu leave action=ReturnToMenu` -> `menu state=MainMenu paused=1`). This replaces the old "amber clock stays unreachable for an idle night" wording. ✅ **AND THE FIX LANDED THE SAME DAY (`w93`), with both halves measured in the packaged build.** (a) **The beat now makes itself heard**: `bChaseEmitsLure` (`GrandpaNightGameMode.h:268`) reports a noise at the player's position through the real hearing sense, `ChaseLureReachCm = 8000` (`:296`) with the loudness DERIVED from that reach (`2.00 x HearingRange 4000`) because the first version authored the loudness at 1.65 and carried 6 600 cm - 76 cm short of the 6 676 cm opening it had to cross (`_staging/w93_lure_run1.log:2048` `contact=6676cm`, `:2049` `reach=6600cm`, `:2060` the beat ends with him still in `threatState=Wander`), i.e. silent in practice while looking correct in the table. (b) **A beat can no longer lose a gap it never had - outside its own lose radius**: `bChaseContactEstablished` gates the out-of-contact clock, because a beat that opened at `contact=6676cm` against `lose=4500cm/3.0s` used to resolve `LosesHim` at exactly 3.00 s - a SUCCESS outcome awarded for standing still - and the same run's CHASE_2 shows the sharper version, where he DID hear (`_staging/w93_lure_run1.log:2186` contact=3641cm, `:2195` `threat state -> Charge`) and the beat still scored a charging antagonist as lost at `elapsed=2.02s ... contact=3901cm threatState=Charge` (`:2209`). **Scope, because the heading overstates it if it says "a player":** the latch arms on each beat's own `LoseDistanceCm` (45 m for CHASE_1, 30 m for CHASE_2), not on contact, so an opening INSIDE that radius is by design live contact and can still resolve `LosesHim` after the grace; what is gone is the multi-kilometre case (3 182 / 4 825 / 5 071 / 6 676 / 6 883 / 7 030 cm openings). Packaged proof, same input as run E (8 s of `S`, then hands off): `chase start ... contact=4825cm threatState=Wander` -> `chase lure ... loudness=2.00 reach=8000cm count=1` -> **`threat state -> Charge` 103 ms later** -> `threat move request state=Charge ... dest=(-0,-2916,20) dist=4747cm accept=220.0cm` -> 12.0 s charge -> `chase end ... outcome=Timeout elapsed=20.01s ... contact=1951cm outOfContact=0.00s` (NOT `LosesHim`) -> `threat state -> Attack` -> `night failed state=Lose ... outcome=Caught night_hours=1.508 elapsed_s=90.506` (`_staging/w93_lure_run.log`; frames `w93_lure_chase1_open.png`, `w93_lure_chase1_late.png`). **Two runs of that same input, and the claim is narrower than "standing still now dies".** Run A (above) ended `Caught` at 90.5 s. Run B opened **2 058 cm wider** at `contact=6883cm` (`_staging/w93_lure_run2.log:2050`), heard the lure the same way and promoted to `Charge` in the same 103 ms (`:2059`), committed a `6862cm` move to the player's position (`:2071`), and then got only **3 118 cm** of the 6 883 closed by the 12 s charge (`:2084`), so the beat ended `outcome=Timeout elapsed=20.00s ... contact=3765cm outOfContact=0.00s` (`:2096`) with contact never made - player still alive at clock `01:47` (`:2125`). So: **a silent player is now HUNTED in both runs and the free win / free `LosesHim` is gone in both, but whether he arrives within one beat depends on the opening distance** - a 12 s charge buys roughly 2.9-3.1 km, and run B's bell rang 6 883 cm away. Reporting only run A would repeat the w92 error of quoting an outcome the product does not reliably produce. All four halves are load-bearing by revert, each measured this session: reach 2 000 -> `reach 2000 cm >= escape 6000 cm` red (`_staging/testrun_w93_reach_revert.log:2629-2634`); `bChaseContactEstablished` reset to true -> `nothing has been recorded as LosesHim' to be 0, but it was 2` (`testrun_w93_latch_revert.log:2663-2665`); the latch's null branch restored to latching -> `'a missing threat does not latch contact' to be false` (`testrun_w93_nothreat_revert.log:2695`); and the emission replaced by a hardcoded `ReportChaseLureNoise(0.1f)` -> `'the emitted loudness is the derived one, not a literal at the call site'` (`testrun_w93_loudness_revert.log:2632`), which is the test that reads what the character was actually asked to report rather than recomputing the formula; and a literal equal to today's derived value (`ReportChaseLureNoise(2.0f)`) -> `'the loudness follows the hearing range it is derived from, so a literal cannot pass'` (`testrun_w93_chase6_const.log:2637`), which is why `[GNLog] chase lure loudness=` is NOT evidence: under that revert it printed `4.00` while the character had been told `2.0`. The `declared, not forced` contract is untouched and still green. Receipts `Research/w93_chase_lure_2026-11-05.md`, `Research/w92_end_of_night_2026-11-05.md` |
| Trees in the park | ✅ **REFUTED AND CORRECTED — there are 153 vegetation actors, 67 of them trees** (`SM_ParkTree_Decid` 15, `SM_ParkTree_Broad` 14, `SM_ParkFir` 14, spruce 7+7, pine 3+3, dead trunks 4). Census: `Research/evidence/park_census_2026-10-01.md`, `_staging/park_census.json`. **There is no birch anywhere** — no asset, no actor — so the `HTTP 401` blocker **never gated anything**: the trees are Poly Haven + ambientCG, both free. The decision that was being held for LO does not need taking; recording that provenance in README.md does |
| Navmesh | 🔁 **2026-12-09 (w19 docs pass): the tower coverage question is now measured twice, and the "bake band" is explained.** P0-2 Stage A (2026-12-08) projected all four tower ground planes (z=0/100/200/280) onto the navmesh at **441/441, islands 1** — so the recorded z 280..2210 band was the **upper islands only**, not a broken bake — and the park was re-measured on 5.9 at **441/441, islands 1, adjacency 840/840**, satisfying this row's own "re-measure on 5.9" caveat. 🔁 **2026-12-10 (w23 editor stage 3, PASS): the tower grid at z=1050 reads `z=1050: 2/441`, band 690–1150, with ground controls 441/441** (`_staging/roadmap/w23/w23_editor_receipt.md:23`); the earlier w18 E7 `on_mesh=0` reading at z=1050 is superseded. Tower coverage is a band-limited bake (band 690–1150) over a 441/441 ground plane. Sources: `docs/ROADMAP.md` §2 5.9-runtime row, §4 P0-2, §6.4; `_staging/roadmap/editor_wave_receipt.md`. **Everything below is the 2026-12-07 state, kept as history.** ✅ **Agent values are authored AND baked: 44/196** under the `NavigationSystemV1` header (`Config\DefaultEngine.ini:931`, entries at `:976-977`; ⛔ the `:873-874` pair is the *wrong* section's lines; the `:871`/`:916-917` this row carried were the pre-5.9 pointers — re-read 2026-12-07, §2.4). Bake receipt: `RebuildAll building NavData … agent radius 44.0.`, quoted from the then-live log on 2026-09-29 (`:3024` — **that instance is gone**; the live log rotates on every launch, so cite the text, never the line — §2.4). **The park navmesh is healthy and this is closed:** `_staging\nav_island_report.txt` (13:46) reports `on-mesh=441/441 (100%)`, `840/840` adjacency, `ISLANDS=1`, `agent_radius=44.0; agent_height=192.0` (5.8-era measurement; the authored height is **196** since `fabf85f`), every `FAILED_DEST path=Y`, in both the editor and PIE worlds, and he now demonstrably walks. ⚠ This park measurement is 5.8-era — re-measure on 5.9 (`docs/ROADMAP.md` P0-2). ⛔ **"Tower and Home bake no navmesh" is RETRACTED for Home** — **418/441 on-mesh at z=0.0** with a 441/441 park control (`_staging\homecol_final4.json:10`); the old `no-floor: 1681` was `query_extent=(0,0,0)`. ✅ **Tower DOES bake** — `_staging/pie_L_TowerNight.log:3218` `RebuildAll building NavData … agent radius 44.0.` (world `L_TowerNight` registered at `:3215`; the audit's `:2907` is the PARK's bake) — **coverage and island count remain `UNVERIFIED` / NEEDS-EDITOR**: the recorded bake band (z 280..2210) disagrees with the ground floor (z 0). ⛔ **And a true island count for Home is `UNVERIFIED`**: `ISLANDS=418` was an artefact of a broken pathfinder (§2.4, `known-false-claims.md` §40) |
| PhysicsAsset | ⛔ **SUPERSEDED 2026-12-10 — the v43 asset exists (18 bodies / 17 constraints, 32 699 B) and `GN_Endoskeleton` is declared at `Config/DefaultEngine.ini:980-984`; ROADMAP §4 P1-9 is the current state. The row below is the 2026-12-08 state, kept as history.** ❌ **Still 2 bodies on 24 bones** — `Content\GN_Character\GN_Grandpa_PhysicsAsset.uasset` **5 183 B**, `SkeletalBodySetup` ×2, only `pelvis` + `spine_03`, `PreviewSkeletalMesh` = the **old** `GN_Grandpa`, and `Config/DefaultEngine.ini` has **no `[/Script/Engine.CollisionProfile]` section at all** (0 `+Profiles`). ✅ **The rebuild is DESIGNED and file-level unblocked, awaiting an editor lane:** target is a NEW asset `Content\GN_Character\GN_Grandpa_v43_PhysicsAsset.uasset` owned by v43 (**not** regenerate in place — the two meshes no longer share a size), **17 QAP bodies** in phase 1 (18 designed; `neck` is welded away by `MinBoneSize=20` and needs the `FPhysicsAssetUtils::CreateNewBody` Plan B), with a per-bone `R_asset`/`L_asset` table and the scale chain **body scale = bone scale 1.0 × component 1.077722** (`_staging\roadmap\design_physicsasset.md` §2.2/§2.3). The **unitsfix FBX candidate is verified at the file level**: `Art\GN_Grandpa_v43_unitsfix.fbx`, **2 422 588 B**, sha256 `6adc7b5ee0cfa9dc742133b4cc94570fb2a0b232fb36c6e4c72adb4b6393fd0a`, byte-identical rebuild, 0 failed convention checks, 0.000029 cm agreement on unposed bones (`_staging\roadmap\blender_grandpa_unitsfix_receipt.md`). Both await an editor lane; the UE-side import result is `UNVERIFIED` (engine-source reasoning + raw-file measurement only). ⛔ And even 11 ideal bodies would not stop the player: `CharacterMesh` is `QueryOnly` and ignores `Pawn`; the missing named profile `GN_Endoskeleton` is a `Config/` edit. ⛔ **2026-12-08 editor attempt: BLOCKED at rc=4, nothing written.** The script created the asset in memory, then aborted **before** `SAVED asset=`: `ABORT post-create read failed: skeletal_body_setups unreadable` (`_staging/roadmap/editor_wave_receipt.md:360`) — `get_editor_property` cannot see it because `UPhysicsAsset::SkeletalBodySetups` is **`UPROPERTY(instanced)` with no editor specifier** (`E:\fortnite\UE_5.9\Engine\Source\Runtime\Engine\Classes\PhysicsEngine\PhysicsAsset.h:212-213`, re-read this session: `:212` `UPROPERTY(instanced)`, `:213` `TArray<TObjectPtr<USkeletalBodySetup>> SkeletalBodySetups;`). On disk after the run: `Content\GN_Character\GN_Grandpa_v43_PhysicsAsset.uasset` **absent** (re-checked this session), both live assets byte-identical to their backups, `_staging/roadmap/physicsasset_probe.json` not written. **The 5.9 Python write channel is dead; Plan B-C++ is pending research** — the warranted next step is the prepared ~2-minute **read-only** probe on a freshly created asset, not an importer rewrite by guesswork. Receipt `_staging/roadmap/editor_wave_receipt.md` §Stage B. ✅ **PLAN B-C++ LANDED 2026-12-08 (w17 physlib lane, working tree; uncompiled and never run in an editor).** `Source/GrandpaNight/GNPhysicsAssetLibrary.{h,cpp}` with `ApplyBodyTable` / `ApplyOneBody` / `CensusBodySet` / `EnsureBodyForBone` / `EnsureConstraintForBone` (real bodies under `#if WITH_EDITOR`, refusal stubs otherwise), `_staging/build/rebuild_physics_v3.py` as the editor driver, and **17 headless tests** (`Tests/GNPhysicsAssetLibraryTests.cpp`). The 5.9 Python path stays dead for the reason the editor stage measured — `PhysicsAsset.h:212-213` `UPROPERTY(instanced)` with **no specifier** means `IsScriptExposedProperty` rejects it (`PyGenUtil.cpp:2083-2087`); the library avoids the forbidden `PhysicsUtilities` dependency (`Tests/GNModuleBoundaryTests.cpp:368-371`). ⛔ **The real-asset rebuild (`GN_Grandpa_v43_PhysicsAsset`, 17 QAP bodies) still needs an editor lane** — nothing was created or saved. Receipt `_staging/roadmap/w17_physlib_receipt.md`. |
| Units (FBX reimport) | ⛔ **2026-12-08: the reimport was STOPPED at its own positive control, and the premise is refuted — the unitsfix import is NOT owed.** The runbook's §3.1 probe expected the live `GN_Grandpa_v43` root local scale ≈ `(100,100,100)`; the measured value is `(1,1,1)`, and **all 25 bones** read local scale 1.0 (`_staging/unitsfix_probe_before.json`: `bone_count=25`, every `local_scale` entry `[1.0,1.0,1.0]`, mesh height **181.8651 cm**, origin_z **90.9326**; re-read this session). The runtime gates agree: `_staging/testrun_gate_final_rhi.log.copy:4752` `runtime spine02: s=(1.00,1.00,1.00)`; `:4755` `refbone scale gate: max_abs_scale_minus_one=2.384e-07 bones_not_one=0 of 25`; `:4832` `threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm, origin_z 90.93 -> rel_z -98.00`. Nothing was imported, deleted or rebound (§0 stop condition 1); the backup manifest re-hashes `bad=0`, `git status Content/GN_Character/` shows only the pre-existing `M CA_GN_Cloak.uasset`. ⛔ **What removed the 100× between 2026-10-16 and 2026-11-07 stays `UNVERIFIED`** — `s=(1.00,1.00,1.00)` reads back to 2026-11-07, so the 2026-10-16 reading has no on-disk suite receipt after that date, and the candidate's own in-editor import result was deliberately not measured. Receipt `_staging/roadmap/editor_wave_receipt.md` §Stage C. |
| PIE | ✅ **Has run, and succeeded — with a pawn.** 28.09 10:22, 7 PIE markers, `UEDPIE_0_L_ParkNight`, full night `event=OnNightSurvived` after 360.214 s (`NightWithGrandpa_2-backup-2026.09.28-11.10.03.log:3373`). **Re-verified 29.09 12:58**: full night at `NightWithGrandpa.log:3601` `night survived state=Win … night_hours=6.006 elapsed_s=360.330 event=OnNightSurvived`. ⛔ **But that 29.09 receipt is void as gameplay evidence — see the `L_ParkNight` pawn row.** A *current* receipt with a real pawn is `_staging\H_runH_allgn.log` (01-10 07:22, 360 s, `player=(-2500,4400,100)`). "Has never run" is retracted — `known-false-claims.md` §12, §31, §39. ✅ **2026-12-08 — 5.9 PIE ACCEPTANCE DELIVERED (run 2).** A **360.010 s** night on `L_ParkNight` reached `OnNightSurvived` with the authored pawn (`GNCharacter_0` at `(0.0,-1000.0,101.3)`, `dist_xy_from_playerstart=0.0`) and a genuinely evasive driver (`move_ticks=28465 sprint_ticks=8526 idle_ticks=0`); both chase beats resolved against a **moving** threat (4 628.8 / 3 124.4 cm of threat travel), and Stalk/Charge were observed live for the first time in a PIE night (82.4 s / 58.1 s). Paths and full evidence: header banner, `_staging/roadmap/w10a/w10a_night2.json`, `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy`, receipt `_staging/roadmap/editor_wave_receipt.md` §A3 follow-up. The degenerate run 1 (outcome line, inert threat) stays history. |
| Tests | ✅ **2026-12-17 (w25 merged gate): the CURRENT counts are 407 found / 406 Success / 1 Fail (`-nullrhi`) and 414 / 413 / 1 (RHI), both MISSING 0, on the merged w25 tree.** One by-design red each (`NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`); roster +2/0 vs w24 (`GrandpaNight.Difficulty.RainMaskingFactorWiring`, `NightWithGrandpa.Menu.Widget.DifficultyPersistsAndDraws`, each sabotage-proven red); lint PASS 0/77; build `Result: Succeeded` (UBA 253.04 s). Sources: `docs/ROADMAP.md:3-15`; `_staging/roadmap/w25/w25_gate_receipt.md`; `_staging/testrun_w25merged_nullrhi_nullrhi.log.copy:2833` (red `:6455`); `_staging/testrun_w25merged_rhi_rhi.log.copy:3583` (red `:7213`). **History:** w24 405/404/1 and 412/411/1 (+1 `GrandpaNight.Voice.LanguagePersistsToAnIniFile`); w23 404/403/1 and 411/410/1; w22 401/400/1 and 408/407/1; w21 396/395/1 and 403/402/1; w19 391/390/1 and 398/397/1; w18 356/355/1 and 363/362/1. Measured this session from each log copy's own lines: `Found 356 automation tests` (`_staging/testrun_w18merged_nullrhi.log.copy:2842`), 356 `Test Completed.` = 355 Success + 1 Fail (red `:5792`); `Found 363 automation tests` (`_staging/testrun_w18merged_rhi.log.copy:3646`), 363 = 362 + 1 (red `:6637`, the same by-design chase-geometry test); runners `_staging/w18merged_nullrhi_runner2.log:27-34` and `_staging/w18merged_rhi_runner2.log:43-50`, both `MISSING 0`. Both equal HEAD `29ec890`'s counts exactly — re-counted this session from `_staging/testrun_w20final_nullrhi_nullrhi.log.copy` (356/355/1) and `_staging/testrun_w20final_rhi_rhi.log.copy` (363/362/1). **Everything below this sentence is the 2026-12-08 state, kept as history.** ✅ **2026-12-08: the counts stand — the editor wave compiled no test code (no `Source/` change), so nothing moved and nothing is re-quoted from memory.** `-nullrhi` **302 found / 301 Success / 1 Fail, MISSING 0** (`_staging/testrun_gate_baseline_nullrhi.log.copy`; banner `:2833`, 302 `Test Completed.` = 301 `Result={Success}` + 1 `Result={Fail}`, re-counted this session; only red `:5359`) and RHI **309 found / 308 Success / 1 Fail, MISSING 0** (`_staging/testrun_gate_final_rhi.log.copy`; banner `:3587`, only red `:6131`; runner `_staging/gate_final_suite_runner_post_followups.log:43-46` `found 309 / verdict 309 (Success 308 + Fail 1) / no verdict 0 / MISSING 0`) are **separate populations and never paired**. The 2026-12-07 history below is kept in place. ⛔ **287 found / 286 Success / 1 Fail under `-nullrhi` was the receipt of record before the gate lane re-ran the population, re-counted 2026-12-07 from the run's own `Test Completed` lines** (`_staging/testrun_w9_final2_nullrhi.log.copy`, the DEFEND final tree: banner `:2844` `Found 287 automation tests based on 'GrandpaNight+NightWithGrandpa'`; 287 `Test Completed` lines = 286 `Result={Success}` + 1 `Result={Fail}`, 0 `Result={None}`; the one red `:5287`). ✅ **The newest `-nullrhi` run is the gate lane's baseline: 302 found / 301 Success / 1 Fail, MISSING 0** (`_staging/testrun_gate_baseline_nullrhi.log.copy`; banner `:2833` `Found 302 automation tests`, 302 `Test Completed` = 301 `Result={Success}` + 1 `Result={Fail}`, only red `:5359` = the by-design chase test) — **a baseline, not a final gate result**; 287/286/1 remains the earlier receipt of record. The only red is the by-design `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` (runner VERDICT for this run: `_staging/w9_suite_final2.log:21-46` — `found 287 / verdict 287 / missing 0`, `STATE COMPLETE-FAILED`, `EXITCODE 1`). ⚠ The earlier `_staging/testrun_w9_final_nullrhi.log.copy` is the pre-HUD run — same arithmetic (banner `:2891`, red `:5336`), kept as history. ✅ **The +17 over the previous receipt (`_staging/testrun_w99e1_nullrhi.log.copy`, 270/269/1) are all new `GrandpaNight.Defend.*` tests**, added by the DEFEND lane (0 removed; re-verified this session by a `Path=` roster diff — 287 vs 270 unique paths, 17 added, 0 removed, and `final2` vs `final` rosters are identical): **Breath 5** (`ForcedExhaleIsExactlyTheStalkThreshold`, `LoudnessIsDerivedFromTheThreatRange`, `PoolIsTheStaminaPool`, `QuietBreathingDoesNotPromoteAWanderer`, `ReleaseIsSilentAndRecoveryStarts`), **Hide 7** (`AnchorsMovement`, `ChaseForcesExit`, `DeathClearsTheState`, `EnterForcesTheTorchOffAndRefusesItBackOn`, `LeftVolumeEndsHide`, `RefusedWithNoVolume`, `SpaceHoldsBreathInsteadOfJumping`), **Hud 1** (`OneBarTwoSkins`), **Puddle 1** (`LadderOnDryRainAndPuddle`), **Rain 1** (`MaskingKeepsWalkAudible`), **Threat 2** (`HiddenPlayerIsNotKilledByProximity`, `HiddenPlayerIsStillHeardAtTheExhaleLoudness`). ⛔ **The RHI population is now 309 found / 308 Success / 1 Fail, MISSING 0 — the render-fix wave after w12** (`_staging/testrun_renderfix3_rhi.log.copy`, its own `Test Completed` lines, 2026-12-07 evening: banner `:3608`, 309 `Test Completed` = 308 `Result={Success}` + 1 `Result={Fail}`, only red `:6152` = the same by-design chase test; both former render reds are **Success** at `:7930`/`:8179`, the pool measures **2.50:1** at `:7948`, and the pool assertion is sabotage-proven at `_staging/testrun_sab1_rhi.log.copy:7952-7953`; receipt `_staging/roadmap/w12_render_fix_receipt.md`). **The earlier w9 wave measured 294 found / 291 Success / 3 Fail (`_staging/testrun_rhi_w9_rhi.log.copy`, its own `Test Completed` lines, 2026-12-07: banner `:3769`, reds `:6230`/`:7991`/`:8237`) — it was NOT green at that HEAD, but BOTH render reds were DIAGNOSED and neither was an undiagnosed product regression (`_staging/roadmap/render_fail_diagnosis.md`, read-only lane; every number from a command run in that session); both are now fixed, so that receipt is kept as history.** `Menu.Widget.RendersPixels` was **INSTRUMENT**: the bar WAS in the framebuffer at **x=72..74**, 3 px, `(31,17,18)`, R-B **+13**, against the slab at x=75..80 `(12,13,16)` R-B **−4**, and the menu render was byte-identical to the last green run (14 419 white px, same column runs); the probe's `AccentWidget->GetCachedGeometry()` read `0.0x0.0` because `SWidget::Paint` is the only writer of `DesktopGeometry` (`SWidget.cpp:1548-1549`) and that UWidget's cached SWidget never painted — the fix was the probe, not the product (§2.6/§2.7). `Loading.Widget.RendersWithMeasuredContrast` was **STALE-TEST + INSTRUMENT plus ONE measured product shortfall**: `:2281` demanded `SubFloorClusters == 1`, structurally unsatisfiable against the seven-ring alpha-falloff pool designed 2026-12-06 (three sub-floor plateaus at 1.23/1.48/1.72:1; the 55 068 px largest passes the size half), while `:2422` had never measured rain — the loading camera applies a gamma-0.5 lift on top of the sRGB encode (`GNLoadingScreenTests.cpp:486` `bUseGammaCorrection=true`; the menu test documents and fixed the same bug at `GNMenuWidgetRenderTests.cpp:355-371`), and w251's green was the opaque pool supplying exactly 90 440 "upper" px (340 × 266). The one real product shortfall was narrow: the pool centre measured **1.72:1** through the same camera that measured **2.44:1** at w251, refuting the `GNLoadingScreen.cpp:143-160` claim that the centre keeps the approved brightness — w12 re-derived the pool to **2.50:1**. The runner wrapper `_staging/w9_suite_final_rhi.log` carries the 294/291/3 VERDICT block at `:36-63` (`found 294`, `verdict 294`, `missing 0`, `STATE COMPLETE-FAILED`, `EXITCODE 1`), and `_staging/roadmap/suite_rhi_parity.md` §2/§4 independently re-counts that same 294 / 291 / 3 from the copy; the 7 RHI-only tests are enumerated in its §5, and its §7 root-cause `UNVERIFIED` is now SUPERSEDED by the diagnosis. Never pair a nullrhi count with an RHI count — the 7-test delta is the render roster, which `-nullrhi` never lists (287 vs 294 at the w9 wave; 302 vs 309 at the newest runs). ⛔ **+4 tests exist in the working tree but are NOT in the 287**: `GrandpaNight.Hud.StaminaBar.{VisibleOnlyDuringAChaseOrAHide, ColourBandsFlipExactlyAtTheirEdges, PulsesAtTwoHertzOnlyWhenLowAndHeld, PaletteIsTheClockPairPlusOneDirtyRed}` in `Tests/GNHudWidgetTests.cpp` (434 → 724 lines, edit-only; five pre-existing tests untouched, 25 named assertions + a 200-point sweep, sabotage recipes recorded but NOT executed because an edit-only lane runs no build). **No Editor build or suite run has happened since (the w8b Shipping build compiles zero `Tests\` actions — see its V8 proof), so the count of record does not move** — `_staging/roadmap/w13_hud_bar_tests_receipt.md`. ⛔ **History, kept as history:** the E1 receipt was **270 / 269 / 1** (`_staging/testrun_w99e1_nullrhi.log.copy:2850` Found 270; `:4942` the chase red; cloth `SimConstraintsAreAuthored` Success at `:3864`/`:3866` `tethers=3716 untethered=0 bad_anchor=0`), and the pre-E1 was **270 / 268 / 2** with the cloth red at `_staging/testrun_w99w5_nullrhi.log:3876`. The E1 log is untracked in git and measures the **uncommitted working-tree** cloth asset (`BUILD_REPORT.md:2633`). ⛔ **Everything from here to the end of this row is the SUPERSEDED 2026-11-08 receipt, kept as history.** It read **262 / 261 / 1** and was re-counted 2026-11-08 after the w98 cloth and mesh-scale fixes from the run's own `Test Completed` lines by `_staging\run_suite.ps1` (`_staging\testrun_w98b_nullrhi.log`, the re-run after the rotation measurement was added; the earlier `_staging\testrun_bindpose_nullrhi.log` gives the same 262/261/1 arithmetic; **MISSING 0**, i.e. found == verdict == completed, so the run was not abandoned part-way). The **+3** counted in this row is `Cloth.SimConstraintsAreAuthored` (`Tests\GNClothAssetTests.cpp`), `GNThreat.Mesh.RenderedHeightMatchesTheCapsule` and `GNThreat.Mesh.AnimationsDoNotScaleBones` (`Tests\GNNThreatCollisionTests.cpp`) - the two defects and the animation question of w98 (`Research\w98_grandpa_artifacts_2026-11-08.md`). The `+3` this row used to credit (`ChaseLureReachesItsOwnGates`, `ContactMustBeEstablishedBeforeItCanBeLost`, `NoThreatIsNotContact`, all in `Tests\GNChaseTests.cpp`) landed in the 2026-11-05 measurement. ⛔ **The RHI population was NOT re-run this pass** - its last measurement is **263 / 262 / 1** (`_staging\testrun_w91e_rhi.log`), so never pair 262 with 263 as one build: the +3 lands there too, but that is arithmetic, not a receipt. The +12 over the 2026-11-01 row below is the tests added since (the HUD frames, the controls legend, its review pass, and the pause page's `PausePageStatesTheObjective`); the roster is the authority, not this row. The red is `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels`. ⛔ **This row has been stale four times and every time for the same reason — it was inherited instead of re-run.** `234/240` (W29) is superseded, and so is its "TWO reds": `GrandpaNight.Cloth.SimStaysFiniteAndBounded` is **green because its span assertion was demoted to a non-gating diagnostic**, not because the cloak was fixed — its own log still prints `span diagnostic (NOT a gate) … worst_span=627.7cm` (`Research\beta1_receipt_2026-10-26.md` §6.8; the 5 934.4 cm figure was an earlier configuration). **A green test that says "NOT a gate" in its own output is not evidence of a fix.** The +1 per population against the 10-31 row is `NightWithGrandpa.Menu.Widget.EnglishLabelsAgreeWithTheEnumMetadata`, added with the English-copy fix (`Research\w68_english_menu_receipt_2026-11-01.md`). The 7-test gap between the populations is the **render** tests, which `-nullrhi` never lists — they cannot appear in any count at all, so never pair a count from one population with a delta from the other. Detail: §3 trap 5 and 5b. ⛔ **W17 SCOPE — 2026-12-08: the 302/301/1 and 309/308/1 above were measured BEFORE the w17 wave and do NOT certify the current tree** (`Source/` has changed; no compiler and no suite have run since). Expected **+45 tests** in the merged run — **arithmetic, not a receipt**: +4 staged hold · +8 HUD · +11 narrative · +5 difficulty · +17 physics. ✅ **The narrative lane's legend handoff was absorbed by w-ui2 on disk** — `CDO->InteractAction` is in the roster (`Tests/GNMenuWidgetTests.cpp:4735`, 11 actions) and the section metric asserts 336 px for twelve lines (`:5031-5033`), so **no expected reds remain**; the third named test, `NightWithGrandpa.GNFearTools.Input.EveryVerbHasAKey`, was **landed by the narrative lane** (`11` actions). The merged suite must still prove it (`_staging/roadmap/w17_ui2_receipt.md` §8; `_staging/roadmap/w17_narr_receipt.md` §6-§7). Count only from the merged run's own lines. |
| Build / LTO | `_staging\b20.log` `Result: Succeeded`, 0 errors, 10-01 06:14. ⛔ **"Full LTO" is REFUTED, not merely unproven** — the earlier wording here ("**UNPROVEN** — **no log line shows LTCG running**") is retracted. ✅ **`/GL` IS on the project's compile line and `/LTCG` IS on its link line — keep both.** MEASURED 2026-12-07 from the persisted Shipping link response file (`Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`, 150 427 B, sha256 `659f7709…`, 1 475 lines, tied to `_staging\w99_build_shipping_1.log:133` `[82/83] Link` / `:141` `Result: Succeeded`): **1 254 unique `.obj`** enter the link, all present on disk (1 180 engine-relative + 74 project-absolute); **`/LTCG` is marked once at rsp `:15`** with no per-object marker. Of the 1 254, **74 have a surviving compile rsp and all 74 carry `/GL`** (57 project-plugin + 14 project-module + 3 SharedPCH); the **1 180 engine-tree objects are UNKNOWN, not proven non-LTCG**. ⛔ The old **1 126 NON-LTCG / 35 LTCG** split sums to the retired **1 161** — a 2026-10-04 snapshot of this same file (1 162 and 1 165 are two more same-day snapshots); do not repair it by arithmetic. The honest claim stands: **the project module is whole-program optimised and LTO does not cross the engine boundary.** ⛔ **And the "22 prebuilt engine import libraries" figure was attributed to the WRONG link — RETRACTED.** Shipping links **129 lib tokens (105 unique) of which ZERO are engine modules**: engine code arrives as those **1 254** `.obj`. The **"22" is the Editor population** (`UnrealEditor-*.lib`; its 2026-12-07 snapshot is 31 obj / 59 libs / 34 `UnrealEditor-*`, a moving target — never pair it with a Shipping count). Receipt: `_staging/roadmap/lto_count_receipt.md`. ⚠ **And `/O2` never appears anywhere** — the optimisation flags are **`/Ox /Ot`**, so "whole-program optimised" does not mean `/O2` and must not be quoted as if it did. `known-false-claims.md` §36 |
| Lint gate | ✅ **HARDENED TODAY (2026-12-07) — and the 17:43 red was a BROKEN INSTRUMENT, not code.** `.buildfix\lint.ps1` sha256 `131adfe5a4c8f515833c338d0e3b16cdc8a68b948817ec7eca47d8bb477fda88` (frozen 2026-12-07T15:10:33Z; `.clang-tidy` NOT touched), now carrying: **path-scoped verdict** (only `Source/GrandpaNight` diagnostics gate; `OutOfScope:` is recorded, not gated); **rsp-staleness** (walks every `@"..."` in the DB and recursively inside each rsp — real DB `roots=145 expanded=171`); **BROKEN-DB guard, exit 5** (engine-header flood ≥ `-EngineNoiseLimit` 10, or a mid-run DB rewrite, prints `Verdict: BROKEN-DB` / `BrokenDb: True` and never `PASS`; a kernel mutex `Local\NightWithGrandpa.LintGate` makes concurrent regeneration impossible); and fail-closed `INCOMPLETE-DATABASE` exit 2. Exit codes: 0 clean · 1 real findings · 2 no/incomplete DB · 3 runner error · 4 toolchain · **5 broken DB/locked — never a statement about the code.** Real tree, final gate: **PASS, 0 findings, `OutOfScope: 0`, `FilesLinted: 60/60`, `BrokenDb: False`, exit 0** (`_staging/roadmap/lintfix/guard_final.report.txt`, 20:13:49); load-bearing on temp copies — injected null deref → exit 1 naming `clang-analyzer-core.NullDereference`, restored → exit 0, engine-header flood → exit 5 (`_staging\roadmap\lint_gate_fix_receipt.md`). ⛔ **The 17:43 45-finding run was the MSVC build rewriting the shared `*.obj.rsp` files under a stale DB** — all 145 DB entries are `clang-cl.exe @"<TU>.obj.rsp"`, and the flags live in those rsp files; `-RefreshDb` before every lint remains mandatory. |
| GPU crashes | ✅ **DECODED — the decoder was installed all along; it had simply never been run.** Both `.nv-gpudmp` files carry an **identical** signature, 23 minutes apart on driver **616.92**: `Device state = Error_DMA_PageFault`, `Access Type = WRITE`, `Client = Graphics Processing Cluster`, `Fault Type = Failed to translate the virtual address`, **`GPU virtual address = 0`**, `Engine reset = true`, `Adapter reset = false`, `Adapter = GA104-A` (the RTX 3070 die). A write to GPU VA 0 that fails to translate is a **null-pointer write on the GPU**, and two identical signatures is one code path, not hardware flakiness. The live boot log carries `Bindless is enabled (Configuration=RayTracing)` with 32768 resource / 2048 sampler descriptors, and `DefaultEngine.ini` has `r.RayTracing=True` plus `bEnableNaniteBindlessShading`/`Rasterization=True`. `Research/gpu_crash_decode_2026-10-01.md`, decoded JSON in `_staging\aftermath\`. ⚠ The count of bundles keeps drifting and `build-and-toolchain.md` §3 says **7** — count them, inherit neither number |
| Sustained RT | 🚧 **First real evidence, and it is not a longer session.** `_staging\soak_pie.ps1 -Arm 1`: **4/4 full nights** on `L_ParkNight`, 364 s each, **~24.3 min GPU-active**, 27 min wall-clock, **0 `RHIInterruptThread`, 0 GPU-crash markers** across all 13 802 lines of four preserved logs (4 outcome lines = 4 nights), 122 threat move requests, 16 chase beats, with SM6 + Agility + bindless + RT all verified **from the log**. `Research/rt_soak_arm1_2026-10-02.md`. ⛔ **It is NOT a longer session than the previous best of 27 min** — it is four complete nights with receipts preserved, which catches a fault a single window cannot. ⛔ **And it says nothing about the crashes' own driver:** both dumps are **616.92**, this is **617.14**. ⛔ **Arms 2/3 (`-d3d12.Bindless=0`, `r.RayTracing=0`) are NOT yet warranted** — they separate bindless from the RT configuration and only earn their keep if arm 1 crashes. `docs/topic/build-and-toolchain.md` §3 |
| BSP builder brush | **Leave it alone.** `RepairDefaultBrush()` re-spawns the 256 cm cube on every world init and `SetNotForClientOrServer()` keeps it out of every cook. It is also named `Brush`, not `Brush_0`. `known-false-claims.md` §27 |
| HDR | 🔁 **2026-12-09 (w19 docs pass): the reachability claim stands, and the pointers have moved — re-measured at HEAD `820b5bf` from the source itself: caller `Source/GrandpaNight/GrandpaNightGameMode.cpp:893` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass())`; menu row `Source/GrandpaNight/GNMenuWidget.cpp:3049` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary)`; dispatch `Source/GrandpaNight/GNMenuSystem.cpp:1240` `case EGNMenuAction::NitsCalibration:`. The `:862`/`:2780`/`:1149-1152` below were the `b0cb55e`-era pointers, kept as history.** Never calibrated. ✅ **CORRECTED 2026-12-07: the calibration screen IS reachable — the "ZERO callers / no menu row" claim that used to sit here is REFUTED** (and §6 item 3 below retracts the same zero). Caller `Source/GrandpaNight/GrandpaNightGameMode.cpp:862` `Menu->SetCalibrationWidgetClass(UGNNitCalibrationWidget::StaticClass())`; menu row `Source/GrandpaNight/GNMenuWidget.cpp:2780` `AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary)`; dispatch `Source/GrandpaNight/GNMenuSystem.cpp:1149-1152` `case EGNMenuAction::NitsCalibration: … OpenNitsCalibration();`. ✅ It exists in C++ and renders, and it *would* say *"HDR is switched off in this build's configuration, so the game is calibrating in SDR"* — the text itself still has no packaged-run receipt. ⛔ **And `r.AllowHDR` is `ECVF_ReadOnly` default 0, so the HDR branch has ZERO runtime coverage.** ⛔ **MEASURED 2026-12-07: neither attached display is HDR-capable** — both EDIDs lack the CEA-861 HDR Static Metadata Data Block (no ST 2084/HLG) and Windows DisplayConfig reports `highDynamicRangeSupported=0` / `activeColorMode=SDR` on both (`_staging/roadmap/hdr_edid_receipt.md`). So `r.AllowHDR`'s ReadOnly 0 costs nothing for calibration on this host: there is no HDR target to measure. `docs/topic/rendering-and-dlss.md` §4 |
| `antag.png` | ✅ **CLOSED 2026-12-08 — owner ruling #4: the face image is AI-GENERATED**, not a photo of a real person; no consent/ownership question remains, it ships as-is (`_staging/roadmap/owner_rulings_2026-12-08.md`). Retracted record, kept as history: ~~Unresolved. Unattributed photograph of an identifiable person, sole source of the antagonist's face~~ |
| Level materials | 🚧 **The 39-slot repoint did NOT run clean.** The only editor-driven `--real` run on disk ended **`build_round4_logpython.txt:906` `FAIL stage 5 had 3 failures`**, `:941` `REAL RUN COMPLETE -- 19.9 s, 0 warnings, 4 failures`, then `SystemExit: 1`. What it achieved: `:843` `stage 3: 18 built`, `:905` `stage 5: 31/34 meshes repointed`. The 3 failures are **the importer's, not missing assets** — `SM_Tower_Ground`, `SM_Tower_ShaftShell`, `SM_Home_Ground` all exist at HEAD (re-listed 2026-12-07: `Content/Art/Tower/SM_Tower_Ground.uasset` 76 793 B, `SM_Tower_ShaftShell.uasset` 79 854 B, `Content/Art/Home/SM_Home_Ground.uasset` 76 612 B); the log's `:871`/`:874`/`:886` `no .uasset found in /Game/Art/Tower or /Game/Art/Home` records what the failed run could not resolve, not what is on disk. The newest artefact, `_staging\build\level_materials_report.txt` (10:38), is a **`mode=DRY` PASS and carries no slot verdict at all**. There is **no foliage recipe and no foliage material in the project** (grep: 0), so a "three vegetation meshes remain" framing is not what the log says. Re-run the `--real` importer against the existing assets before calling this done. ⛔ **2026-12-08: the first real slot run is BLOCKED at its own dry preflight — nothing written.** `copy_reports.ps1` PASS (two preserved reports, the 2026-10-17 `PASS mode=DRY` one); `dry_preflight.ps1` then fails: **`47 SM_*.obj on disk, 34 in the tables above`** and **13 live `SM_Tower_*` meshes have no material row** — `SM_Tower_AntennaMast`, `SM_Tower_CableDrum`, `SM_Tower_CableTray`, `SM_Tower_ConduitRun`, `SM_Tower_Gauge`, `SM_Tower_Insulator`, `SM_Tower_Plinth`, `SM_Tower_ServicesBracket`, `SM_Tower_SignPlate`, `SM_Tower_ValveWheel`, `SM_Tower_VentCap`, `SM_Tower_VentLouvre`, `SM_Tower_Winch` (log `_staging/roadmap/materials/logs/dry_preflight_20261208-055534Z.log:155-168`, each `MISSING FROM THE TABLES … would have been left on WorldGridMaterial`); `:681` `PREFLIGHT COMPLETE -- 0 warnings, 13 failures`; `:699` `INGEST_LEVEL_MATERIALS VERDICT: FAIL mode=DRY exit=1 failures=13 unfilled=0 engine_slots=0`; `:693` `It wrote no .uasset, no .umap and no Config.` `run_real.ps1` deliberately NOT run. All 13 `.uasset` files exist in `Content/Art/Tower/` (13/13 re-checked this session) and are committed (`0970ff9`, `8b3597f`). **The contradiction that makes this a finding:** the preserved 2026-10-17 report ran the same check and read `34 SM_*.obj on disk, 34 in the tables … 0 on disk uncovered`; how the 13 `.obj` re-entered the untracked `_staging/geo/out` with original timestamps is `UNVERIFIED`. Per-prop material choice is a design decision this lane must not invent. Receipt `_staging/roadmap/editor_wave_receipt.md` §Stage D. ✅ **CLOSED 2026-12-08 (w17 materials lane — the only editor lane of the wave): the real ingest ran PASS.** The 13 `SM_Tower_*` rows were added to the ASSIGN tables (47 meshes / 69 actor-slots, denominators now derive), the dry preflight re-read `47 SM_*.obj on disk, 47 in the tables above` (`_staging/roadmap/materials/logs/dry_preflight_20261208-091213Z.log:168`) and `INGEST_LEVEL_MATERIALS VERDICT: PASS mode=DRY exit=0 failures=0 unfilled=0 engine_slots=0` (`:715`); the real run: `logs/ingest_real_20261208-091211Z.log.copy:7232` `VERDICT: PASS mode=REAL exit=0 failures=0 unfilled=0 engine_slots=0` (`:6483` `stage 5: 47/47 meshes repointed, 0 left unfilled`, `:6597` `slots on a /Engine/ material : 0 (none)`), and a fresh read-only slot dump `logs/slot_dump_20261208-091211Z.log.copy:4525` `SLOT_DUMP VERDICT: PASS … mismatch=0 unreadable=0 problems=0`, all 13 tabled meshes `OK`. ⚠ **Two residuals stay open and render-gated** (a look decision reserved to the owner): `affected_mismatch=3` (three actor-level overrides predating the run — `StaticMeshActor_37/55/56`, the shipped look) and `affected_engine=6` (six non-inventory Poly Haven kit-prop slots still on `WorldGridMaterial`), so `run_real.ps1` itself exits 1 with `ingest=PASS dump=PASS conformance=NOT-YET`. Owner ruling #10 folds the three ambiguous rows onto the live mesh family. ⚠ The **V5.5 eyes gate was not run** — no before/after captures. Receipt `_staging/roadmap/w17_materials_receipt.md` §3-§7. |

### 4.1 👁 The render gate — the project's most productive quality check, and it is unwritten

**This had no written procedure anywhere until 2026-09-30. It is the highest yield-per-minute
verification in the project, and it is not a substitute for tests — it is the only thing that
sees what the assertions cannot.**

**Why it exists.** The test suite is a set of assertions about *fields*: a row exists, a tree is
built, a label comes from the right enum, a button greys until active. All 63 of them were green
while the settings page shipped as **one row with no way back out**, the calibration screen
printed its HDR banner flush against the left viewport edge, and the **LOADING** screen's
step-tick labels were light-grey on light-grey. **Every one of those three is invisible to a field
assertion and obvious in a single `read` of the PNG.** The tests certified the widget tree; the
render showed the screen. Those are different claims and conflating them is how the settings
soft-lock shipped.

> ⛔ **RETRACTED, 2026-10-02 — the tick strip was MIS-ATTRIBUTED to the wrong screen.** This
> paragraph used to say *the calibration screen's* step-tick labels. The near-illegible
> light-grey `0% 20% … 100%` strip belongs to the **LOADING** screen. **The calibration screen
> never had tick labels.** Its only render-only defect is the left-edge clipping below. The rule
> below is unaffected — only the subject of one example moved.

**The procedure.**
1. Build the widget/feature in C++ — a real tree, not a stub.
2. Capture to PNG: `Research\evidence\` for anything that should survive, `Saved\shots\` for
   scratch. ⚠ `Saved/` is gitignored; **a render nobody committed is a render that did not
   happen.** Two of the three menu images are committed; `gn_settings.png` is not.
3. **Open it with the `read` tool and look.** Native vision is the gate — `ask-eyes.ps1` /
   Qwen3-VL is a fallback, not the gate (`build-and-toolchain.md` §5).
4. Judge on **three** questions, because the first two pass on a broken screen:
   - *Does the thing render at all?* (the weak test — the settings page passes this)
   - *Can the player leave it?* (**soft-locks are invisible to assertions**)
   - *Can the player read it?* (contrast and clipping — the calibration screen's worst defects)
5. Record the verdict with the image path, and **commit the image** alongside the claim.

**Rulings from the three renders captured 2026-09-30 00:24** (`read` tool, that session) — and
a fourth render from 2026-10-01 that is worth more than all three, because it is the same
instrument:
- `gn_menu_main.png` — ✅ **works.** Three rows, `Play` / `Open Settings` / `Quit`, legible.
  The "menu strings are **English-only**" note that used to sit here is RETRACTED (section 6 item 5):
  the menu is RU/EN bilingual and a packaged run logs `menu page=EGNMenuPage::MainMenu lang=1`.
  `TEXT("Play")` in `GNMenuActionName` is a log identifier, not a player label.
- `Saved\shots\gn_settings.png` — ⛔ **one row, `Display Mode`, and no Back button.** A label, not
  a control, plus a soft-lock. This is the defect. **Since fixed** — the page is a `UScrollBox`
  with `SetScrollBarVisibility(Visible)`, and `Back` is reachable; the scrollbar is now VERIFIED in a
  packaged window (2026-11-01): 440/440 px above L>55 at x=1233, thumb `R120 G120 B124` vs track `R62 G64 B70`.
- `gn_calib_screen.png` — 🚧 **renders and is functional** (4-step wizard, `Apply` correctly
  greyed with no measurement), and it has **ONE** render-only defect: the title / status text is
  **clipped at the left viewport edge** (`SDR 1/4` and `no measurement yet` both start at x≈0).
  ⛔ **RETRACTED — the second defect was mis-attributed here too.** The near-illegible
  light-grey `0% 20% … 100%` tick strip belongs to the **LOADING** screen, not this one: the
  calibration screen never had tick labels.
- ✅ **The two render TEST failures are closed (`b57cef6`), and the accent one is the argument
  for this whole section.** `Menu.Widget.RendersPixels` had been failing on "the accent bar is
  on screen and redder than it is blue" — and scanning every column found the bar immediately at
  **x=77**, `#5A1613`, R−B=71. It had been drawn correctly the whole time; the test was probing a
  **hardcoded column 58** derived from a padding value, and the failure named a column instead of
  a defect. So the second half of this section's rule is now measured rather than asserted:
  *a test that pins a layout constant is a test that will point at nothing.* The loading screen's
  light pool was the other failure, and that one was a **real** defect — 4.36:1 against a 3:1
  floor, because the design note computed its ratio against pure black and the backdrop renders
  at 0.015. Dimmed to 2.44:1 (`b57cef6`).
  ⛔ **UPDATE 2026-12-07: both tests are RED AGAIN at HEAD `b0cb55e` in the w9 RHI run — and
  BOTH are DIAGNOSED (`_staging/roadmap/render_fail_diagnosis.md`).** `Menu.Widget.RendersPixels`
  is **INSTRUMENT**: the accent bar is drawn in the frame at x=72..74, 3 px, `(31,17,18)` R-B +13
  against the slab's −4, and the menu render is byte-identical to the last green run — the probe
  reads an unpainted widget's cached geometry `0.0x0.0` (`SWidget::Paint` is the only writer of
  `DesktopGeometry`), so this is a test-side fix. `Loading.Widget.RendersWithMeasuredContrast` is
  **STALE-TEST + INSTRUMENT plus ONE measured product shortfall**: `:2281`'s one-sub-floor-cluster
  rule is unsatisfiable against the seven-ring alpha falloff designed 2026-12-06, `:2422`'s rain
  band is calibrated for a transfer the loading camera does not apply, and the pool centre measures
  **1.72:1** where the product comment claims **2.44:1** — that one number is a real defect. The
  `b57cef6` fixes certified the 2026-10-01 build; they do not certify this one. Receipts
  `_staging/testrun_rhi_w9_rhi.log.copy:7991`/`:8237`, `_staging/roadmap/render_fail_diagnosis.md`,
  §4 Tests row.

**Rule:** *a passing assertion is a claim about a field; a render is the only claim about the
screen. A feature is not done until both exist.*

**Highest-value unblocked next steps** (no build, no editor, no config):
1. Decode the two `.nv-gpudmp` bundles — the decoder is installed and this is the only
   undiagnosed hardware fault left. Commands: `docs/topic/build-and-toolchain.md`.
2. Take a fresh `list_actors` roster of `L_ParkNight` after a save, or open
   `_staging/shots/park_scale100.png` and `park_D_sky.png` with your eyes.
3. ~~**Settle the navmesh contradiction** — §2.4's `on-mesh` vs `round4_nav_logpython.txt:168`
   `0/44`.~~ **SETTLED 2026-10-01, and not in the way it looked.** For the park: 441/441 on-mesh,
   840/840 adjacency, `ISLANDS=1`. For **Home**: 418/441 on-mesh at z=0.0, with the old
   `no-floor: 1681` traced to `query_extent=(0,0,0)`. **Tower is still `UNVERIFIED`** — the
   recorded bake band disagrees with the ground floor and the live bake is unmeasured. §2.4.
4. ✅ **DONE 2026-10-01, `2018c69`.** The anim thrash — `GNThreat.cpp:1537` read
   `WanderMovingSeconds` in the off-delay arm, so the idle accumulator was written and read
   nowhere and the gate ran at frame rate. **One token.** Backed by a public seam
   `UpdateWanderAnimHysteresis(float,bool)` and 5 tests, and **proven load-bearing by
   reverting the single token**: 159/7 on the shipped code, 161/5 on the fix, with exactly
   `IdleAccumulatorDrivesTheOffDelay` and `WanderHysteresisDoesNotFlipPerFrame` flipping.
   A test that cannot fail on the old code is not a test. `known-false-claims.md` §42.
5. ✅ **The ladder is OBSERVED (`ff6c9c1`); the pipeline is not.** Stalk and Charge execute
   against the real handler — `crouch → Wander`, `walk → Stalk`, `sprint → Charge`,
   `crouch-while-Charge → Charge`. Sprint is reachable for **12.8 %** of the night, not 5.6 %
   (`CHASE_1` 20 s + `CHASE_2` 26 s = 46 s of 360 — the 5.6 % figure predates `CHASE_2`
   being given a duration). What remains is that the synthesised stimulus bypasses
   `UAISense_Hearing`'s distance and occlusion, so the honest claim is **the gate**, not the
   hearing. Closing the rest needs a PIE run with a moving player. `known-false-claims.md` §43.
6. ~~**Fix `.tools\audio\build_audio_sources.py`** before anyone regenerates `AUDIO_SOURCES.md`.~~
   **DONE, 2026-10-01 ~13:06, by the audio lane.** `_VOXCPM2_LICENCE` now cites the HF card *and*
   a revision hash, `_VOICE_PROV` asserts no CPML on the playback path, the archived pack is
   `SUPERSEDED, does not ship`, and the script **refuses to overwrite** the file (`--check` /
   `--force`). ⚠ **Residual, and it is the other half:** `--force` is **lossy** — it emits the
   51-row skeleton and would delete the hand-authored corrections, the audibility section and the
   addendum. **Prefer editing `AUDIO_SOURCES.md` by hand.** `known-false-claims.md` §32.
7. ~~**Rename the 16 `GrandpaNight.*` tests.**~~ **DONE, and unnecessary** - the corrected command
   `GrandpaNight+NightWithGrandpa` selects both roots with no source edit, which is the better fix:
   a rename would have churned 16 test names to work around a missing `+`.

**Full per-outcome state with a blocker for each incomplete item:** `README.md` §1.3.
**`UNVERIFIED` register:** `BUILD_REPORT.md` §0.13.9 (restored 2026-12-07 at `BUILD_REPORT.md:2349`, twelve rows) and `docs/ROADMAP.md` §6.4. ⚠ This line briefly read that §0.13.9 **did not exist at HEAD** — a 2026-12-07 re-measurement found 0 matches; the section was restored the same day, after that measurement, so both copies now exist.

---

## 5. Topic file index

| File | What it holds |
|---|---|
| [`docs/topic/build-and-toolchain.md`](docs/topic/build-and-toolchain.md) | Engine version, MSVC build (and why full LTO is **refuted**, not merely unproven), the Live Coding mutex, editor MCP and its `PackageRestoreData` fix, the git recovery repo, crash inventory, decode commands |
| [`docs/topic/levels-and-art.md`](docs/topic/levels-and-art.md) | The scale defect in full, `Content/` inventory, which levels exist, art pipeline, ambientCG/Poly Haven ingest, trees, puddles, exposure rule |
| [`docs/topic/audio-and-music.md`](docs/topic/audio-and-music.md) | What UE 5.8.3 can and cannot do, format contract, 49 SFX + 12 music + 44 voice, REAPER fold-down, the zero-playback-calls finding, the 4 MetaSound orphans |
| [`docs/topic/ai-and-npc.md`](docs/topic/ai-and-npc.md) | `GNThreat` state machine, the corrected navmesh-agent derivation, Grandpa's Blender rig, physics asset, cloth prep, animation-in-PIE diagnosis |
| [`docs/topic/rendering-and-dlss.md`](docs/topic/rendering-and-dlss.md) | Hardware targets and quality tiers, the NVIDIA feature-by-feature verdict with log lines, TSR vs DLSS, cvar precedence traps, HDR |
| [`docs/topic/horror-mechanics.md`](docs/topic/horror-mechanics.md) | The core loop, player parameters, chase and cutscene specs, difficulty, movement verbs, what exists in code |
| [`docs/topic/licensing-and-provenance.md`](docs/topic/licensing-and-provenance.md) | Every licence verdict with its primary source, the "for friends" distribution decision, `antag.png`, the Sangam exclusion, asset credits |
| [`docs/topic/tooling-contracts.md`](docs/topic/tooling-contracts.md) | The five MCP contracts plus the identity-transform and null-return traps, Blender sandbox limits, VLM gate status, proxy and tooling inventory |
| [`docs/topic/known-false-claims.md`](docs/topic/known-false-claims.md) | **Retractions and known-false claims, preserved as retractions.** Read before citing anything that sounds authoritative |

### Project documents (not owned by this restructure)

| File | What |
|---|---|
| [`GDD.md`](GDD.md) | Design document. Story and lore — do not rewrite. §3 partially superseded by §8 |
| [`README.md`](README.md) | Honest status report, per-outcome state table, controls table, asset provenance |
| [`BUILD_REPORT.md`](BUILD_REPORT.md) | Build receipt and the session-by-session record. §0.13 is the latest pass |
| [`AUDIO_SOURCES.md`](AUDIO_SOURCES.md) | 51-source audio provenance registry: 44 YES / 4 NO / 3 REPLACE |
| [`Research/DOCS_TRUTH_AUDIT.md`](Research/DOCS_TRUTH_AUDIT.md) | Claim → verdict → evidence → what changed. The source of truth about the docs |
| [`Research/CAPTURE_EXPOSURE_ARTIFACT.md`](Research/CAPTURE_EXPOSURE_ARTIFACT.md) | Why single-frame brightness readings are meaningless, with the measured proof |
| `Research/*.md` (60 files) | Research briefs. Index: `Research/RESEARCH_INDEX.md` |
| `_staging/` | Build logs, validation reports, capture evidence, scripts |

---

## 6. Beta 1 audio pass — 2026-10-26

Receipt: `Research/beta1_receipt_2026-10-26.md`. Audit and corrections:
`Research/beta1_gap_audit_2026-10-26.md`. Nothing in `Source/`, `Config/` or `Content/` was
changed by this pass; the shipped executable and `pakchunk0-Windows.pak` are still Beta 0's bytes.

1. ⛔ **The voice container is MONO 16-bit, and it is not a taste choice.** The voice path refuses
   anything else — `USoundWaveProcedural::NumChannels` is hardcoded 1 — and the packaged build says
   so: `voice refuse … err=channels=2, the streaming path is mono-only`
   (`_staging\w48_beta1dev_drive2.log:1873`). **One render format for both lanes silently killed all
   44 voice lines** while music, which is stereo anyway, kept working. Delivered: voice
   **48000/16/1**, music **48000/24/2**. Proven playing in a packaged process:
   `voice manifest ok pairs=22 files=44 rejected=0` → `voice play id=grandpa_01 … audio_s=0.8700`.
2. **−4 dBTP is a CEILING, not a normalise-to target** — the project's own contract says
   `ceiling_dbtp: -4.0` (`Audio\Music\_build\_delivery.json`). 9 of 12 music cues and 44 of 44 voice
   lines were over it; offenders were attenuated to it, quieter cues left alone. Now **12/12** and
   **44/44 PASS**, worst **−4.000 / −4.002 dBTP**, zero clipped samples.
3. ⛔ **§4's "`SetCalibrationWidgetClass` has ZERO callers repo-wide" is WRONG — and so was the
   replacement claim I first wrote here, caught by a review pass the same day.** The caller is
   `GrandpaNightGameMode.cpp:736`, and a packaged run logs `menu calibration class set valid=1`.
   But the screen is **reachable**, and my "no settings row dispatches
   `EGNMenuAction::NitsCalibration`" was **false**: `GNMenuWidget.cpp:2639` adds the row
   (`AddRow(EGNMenuAction::NitsCalibration, EGNMenuRowBand::Secondary)`, inside the `if (Menu)`
   guard and before `Back` at `:2641`), `GNMenuSystem.cpp:929-932` dispatches it to
   `OpenNitsCalibration()`, and `Tests/GNMenuWidgetTests.cpp:841` pins `NonModelRows = 2;
   // NitsCalibration, then Back`. **Pointers re-measured 2026-12-07:** caller `:862`, menu row
   `:2780`, dispatch `:1149-1152`, `NonModelRows` comment `Tests/GNMenuWidgetTests.cpp:860`.
   I produced that zero with `grep '\.Action ='`, an instrument that
   **cannot** match an `AddRow(Action, Band)` call — §3 trap 6, committed while writing a document
   about not inheriting claims, and it contradicted a test that was green in **both** of this
   session's suite runs. What is actually still open is narrower: `r.AllowHDR` is `ECVF_ReadOnly`
   default 0, so the screen's HDR branch has no runtime coverage on this machine.
4. ⛔ **The three meshes §4 calls "missing geometry" all exist** (re-measured 2026-10-26):
   `SM_Tower_Ground.uasset` 77 727 B, `SM_Tower_ShaftShell.uasset` 80 788 B,
   `SM_Home_Ground.uasset` 77 546 B. What failed was the importer run, not the assets.
5. **The menu is bilingual (RU/EN), not English-only.** `GNMenuTextForAction(…, EGNMenuLanguage)`
   with `Translate(English, TEXT("Играть"), Language)`; a packaged run logs
   `menu page=EGNMenuPage::MainMenu lang=1 title='Ночь с Дедом'`. `GNMenuActionName`'s `TEXT("Play")`
   is a **log identifier**, not a player label — do not read it as the UI language.
6. ⚠ **Development archives open a TCP control listener on port 1985** (Unreal Insights;
   `Runtime\TraceLog\Private\Trace\Control.cpp:135`). Windows Firewall prompts on first launch, the
   prompt owns the foreground, and **every automated click gate silently lands on the prompt instead
   of the game** — this cost hours and reads exactly like "the packaged build is frozen". `-notrace`
   does **not** remove the listener. Whether the Shipping exe opens it is `UNVERIFIED` (Shipping
   writes no log at all).
7. ⛔ **An offline render does not preserve sample counts, and 1 ms is enough to turn the suite
   red.** The REAPER gate's renders moved **21 of 22** files by **−38…+43 samples** against their
   sources, landing each exactly ±48 samples (**±1 ms**) off the duration `Audio\Voice\subtitles.json`
   declares. `GrandpaNight.Voice.SubtitleWindowWithinAudio` compares that three-decimal declared
   duration against the real sample count within **1 ms** (`GNSubtitleTests.cpp:747-748`, assert at
   `:801`), so the delta hit the bound and failed — while the *originals* sat at exactly 0.500 ms,
   which is the manifest's own rounding. Fix: conform every delivered file to
   `round(dur × 48000)` frames — ≤48 samples, loudest discarded sample **−73.4 dBFS**, **0** measured
   true peaks changed, `|file − manifest|` 1.000 ms → **0.000 ms**. Never assume a render round-trips
   a length; measure it. `_staging\w49_voice_conform.py`, `_staging\w49_voice_duration_audit.py`.
8. ⛔ **§4's Tests row is stale in two ways, and the second one is a trap.** The suite is now
   **234 found / 233 Success / 1 Fail** under `-nullrhi` (`_staging\testrun_beta1b_nullrhi.log`), and
   the only red is the intentional `EscapeAndLoseGatesResolveAgainstRealLevels`.
   `GrandpaNight.Cloth.SimStaysFiniteAndBounded` is **green — because its span assertion was demoted
   to a non-gating diagnostic**, not because the cloak was fixed. Its own output: `span diagnostic
   (NOT a gate): BadBounds=21/60 worst_span=627.7cm … bar=400cm`, `nonfinite=0`. The defect is
   unchanged (the 5 934.4 cm / 58-of-60 figure in §4 is from a different, earlier configuration);
   what changed is that the test stopped gating on it. **A green test that says "NOT a gate" in its
   own log is not evidence of a fix.**
9. ⛔ **The −4 dBTP gate measured the wrong axis, and a human listening was the only instrument
   that could see it.** The owner's report was one sentence — "some music is still very loud" — and
   it was right. A true-peak ceiling bounds the tallest sample and says nothing about loudness:
   measured integrated loudness across the 12 cues spans **8.2 LU** (−26.2…−18.0), and the cue that
   opens the game (`CS_INTRO_Arrival`, **−18.2 LUFS**, LRA 22.4 LU) played **louder than the median
   dialogue line** (**−20.4 LUFS** across all 44 delivered voice files). It also played **3 dB hotter
   than its own play-map row specifies**: `PlayMusicOneShot` defaults to `0.0f` and the cutscene path
   used that default, while the play map passes `GMusicStingerTrimDb = −3.0f`. Both halves are in one
   pre-fix log — `_staging\w49_beta1dev_drive1.log:1888` `music one-shot clip='CS_INTRO_Arrival'
   gain_db=0.00` against `:2036` `music one-shot clip='STG_Win_Dawn' gain_db=-3.00`.
   Fixed in code (`UGNAudioDirector::MusicStingerTrimDb` is now the one value both callers use) and in
   the files (three cutscene cues regraded to −23.0 LUFS file / −26.0 effective, i.e. 5.6 dB under
   dialogue). Everything already inside its target was left **exactly** as it was, so this stays a
   ceiling and not a normalise-to. **The acceptance test is now EFFECTIVE loudness** — file LUFS plus
   the gain of the path that started the clip (bed −8, music one-shot −3, jumpscare 0) — and it passes
   **12 of 12** with true peaks still ≤ **−4.000 dBTP** and 0 clipped samples, frame counts byte-identical
   to `HEAD`: `_staging\w50_music_loudness_after.json`, reference `_staging\w50_voice_lufs.json`.
   ⛔ **Two traps on the way, both instrument.** A gate that walks `Audio\Music` recursively silently
   mixes the `PCM16\` and `LOSSY_TIER_OGG\` delivery lanes into the shipped 12 and reports "12 of 24
   FAIL" (`_staging\w47_verify.py` now defaults to top level and prints which lane it skipped); and
   **the runtime opens the top-level 24-bit master, not those lanes**
   (`_staging\w49_beta1dev_drive1.log:1887` `loaded …/Audio/Music/CS_INTRO_Arrival.wav: 2 ch, 48000 Hz,
   60.00 s, 5625 KB, source 24-bit -> 16-bit`; **zero** log references to `PCM16` across the whole
   packaged run), so regrading only `PCM16\` would have been a silent no-op that measured fine.

