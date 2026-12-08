# ROADMAP — Night with Grandpa (Ночь с Дедом)

> **2026-12-07 · HEAD `b0cb55e` · UE 5.9 (CL 60738873, `E:\fortnite\UE_5.9`)**
>
> The consolidated answer to: *what is implemented/fixed already, and what is not.* Built from
> three mining lanes — **pi sessions** (3 reports), **opencode DB** (3 reports), **repo docs**
> (4 reports) — plus a host audit, all read-only, and adjudicated by **four verification lanes**
> (`v_todos`, `v_conflicts`, `v_59`, `v_pointers`). Every report lives in `_staging/roadmap/`.
>
> **Truth rules in force:** a citation must come from a measurement in the session that wrote it;
> an inherited `file:line` is a claim, not evidence; anything not measured is marked `UNVERIFIED`;
> test counts are population-scoped and never paired across populations. Where this file quotes a
> 5.8-era runtime receipt, it says so — on 5.9 those receipts are hypotheses until re-run.
>
> **2026-12-07 · wave receipts integrated (same day, later).** Seventeen lane receipts from
> `_staging/roadmap/` are folded in below: the measured P1-3 premise (the hood **exists**), the
> P1-6 findings, the corrected P1-10 coverage (11 of 22), the W11 ready queue (§5.1), the
> audio-chain defects D1-D7, HDR/EDID (settled: no HDR display attached), the MetaSound /
> materials / park-census / W10a packs, the test roster, and the voice/subtitle audit. Every row
> names its receipt; where a receipt says `UNVERIFIED`, the row says it too.
>
> **2026-12-07 · EVENING lanes integrated (release · lint · render diagnosis · design).** Eleven
> further receipts are folded in: the **Shipping build + cook/pak/archive + packaged smoke**
> (`_ship\Roadmap`, a **WAYPOINT pending the recook**), the **lint gate fixed and frozen**,
> the **render-red diagnosis**, the **HUD bar tests (w13)**, the **PhysicsAsset rebuild design**,
> the **FBX unitsfix re-verification**, the **RHI suite parity** receipt, the **w14/w15**
> voice-trigger and audio-D1 receipts, and the **w12 render-fix receipt**. Every number below
> names its receipt.
>
> ✅ **SUPERSEDED — the DEFEND "not the receipt of record" warning that stood here.** The final
> tree's run is now the **receipt of record**: **287 found / 286 Success / 1 Fail, MISSING 0**
> (`_staging/testrun_w9_final2_nullrhi.log.copy`, banner `:2844`; 286/1 counted from
> `Test Completed`; the only red `:5287` is the by-design chase-geometry test; wrapper VERDICT
> `_staging/w9_suite_final2.log:26-33`, `STATE COMPLETE-FAILED`, exit 1). The DEFEND red the old
> warning flagged (`GrandpaNight.Defend.Breath.PoolIsTheStaminaPool`,
> `_staging/testrun_w9_nullrhi.log:4068`) is **Success** on this tree (`final2:4064`); the
> intermediate 287/285/2 run and the E1 **270/269/1** receipt are kept below as history.
> **RHI on 5.9 — now GREEN apart from the by-design red.** The pre-fix run measured
> **294 / 291 / 3** (`_staging/testrun_rhi_w9_rhi.log.copy`, banner `:3769`; reds
> `:6230`/`:7991`/`:8237`; re-counted in `_staging/roadmap/suite_rhi_parity.md` §2/§4) and its
> two render reds were diagnosed as instruments/stale rules plus one real pool shortfall
> (`_staging/roadmap/render_fail_diagnosis.md` §1.7/§2.6). **w12 fixed both and re-ran the RHI
> population: the final run of record is 309 found / 308 Success / 1 Fail, MISSING 0**
> (`_staging/testrun_renderfix3_rhi.log.copy`, banner `:3608`; the only red `:6152` is the
> by-design chase test; wrapper VERDICT `_staging/w12_final_suite.log:43-49`), with **both**
> render tests Success (`:7930` `RendersWithMeasuredContrast`, `:8179` `RendersPixels`) and the
> pool now measuring **2.50:1** inside its 2.40..3.00 band (`:7948`). The intermediate
> `testrun_renderfix2_rhi.log.copy` run (banner `:3619`) measured the same arithmetic before the
> final build. w12 proved the loading assertion load-bearing by sabotage: pool reverted →
> `RendersWithMeasuredContrast` red with `pool peak 1.63:1 … asked for >= 2.40:1`
> (`_staging/testrun_sab1_rhi.log.copy:7952-7953`; sabotaged build `_staging/w12_sab1_build.log`
> `Result: Succeeded`). **Fixed and verified — receipt `_staging/roadmap/w12_render_fix_receipt.md`;
> final gated build `_staging/w12_final_build.log:212` `Result: Succeeded`.** Never pair the
> 287 `-nullrhi` and 309 RHI populations as one count.

---

## 0. The one-sentence state

**The project is build-green, `-nullrhi`-suite-green on UE 5.9 (302 / 301 / 1, MISSING 0 — the
only red is red-on-purpose; 287/286/1 is the earlier receipt of record), RHI-suite-green apart
from the same by-design red (309 / 308 / 1, MISSING 0 — both render reds fixed and verified,
`w12_render_fix_receipt.md`) and release-green as a WAYPOINT: a Shipping build of the gated tree
was cooked, packed, archived to `_ship\Roadmap` and smoke-tested in a packaged process, pending
the recook now in progress. ✅ **P0-2's runtime acceptance is DELIVERED (2026-12-08): a 360.010 s
PIE night on `L_ParkNight` with the authored pawn reached `OnNightSurvived`; navmesh bakes and
four-level loads are measured — see §4 P0-2.** Still owed: a human listen, the loading-screen
render, settings-bottom proof, and the open engine items in §4.**

---

## 1. Mission — the standing goal contract

The goal `2dc7e53b-6212-4d45-afe8-bc8dcab7a5bc` was created 2026-11-25T20:57:50Z with a 6,143-char
three-track objective and **no token budget**; the runtime set it `paused` at 2026-11-30T13:29:42Z
and no later call reactivated it — the goal ended paused, not complete (`pi_1_goal.md:8`). The
objective, quoted from `pi_1_goal.md:67-81`:

> Continue the NightWithGrandpa project (E:\GNight, UE5 C++ game) from the most recent opencode
> session's context, migrate it fully to Unreal Engine 5.9 Preview 2 […] All three tracks are
> required; none may be narrowed, deferred, or reported as "good enough".
>
> - **TRACK 1 — recover and continue prior work.** Locate the newest opencode session; extract its
>   unfinished threads into a dated handover; continue the highest-value open items with evidence.
> - **TRACK 2 — migrate to UE 5.9.** Retarget; rebuild Editor and Shipping; fix every engine-API
>   break by adapting code; fix asset-level breaks; **verify the game still behaves: all four levels
>   load, navmesh bakes with the authored agent, the park PIE night runs to OnNightSurvived with a
>   real pawn, chase beats and threat AI behave, audio/voice play, menus and settings render.**
>   Acceptance: both builds log `Result: Succeeded`; the full suite runs via `_staging\run_suite.ps1`
>   with every red fixed or proven red-on-purpose by name; fresh PIE/log receipts; render-gate
>   frames inspected.
> - **TRACK 3 — ask-eyes switch.** Runtime done (see §3.5); **owner decision 2026-12-07: not
>   required for the goal** — the render gate is native vision via `Read`.
>
> Constraints (verbatim intent): no disabled/skipped tests, stubs, TODOs or silent behaviour
> changes; mark `UNVERIFIED` instead of asserting; preserve authored work; no commits without the
> owner's say-so; single-editor and build-order discipline.

⚠ One value inside the goal text is stale: it says "44/192 agent". Commit `fabf85f` (2026-11-23)
moved Grandpa to 196 cm, and the authored pair at HEAD is **44/196** — `GNThreat.cpp:891`
`InitCapsuleSize(44.0f, 98.0f)` and `Config/DefaultEngine.ini:936`
`AgentRadius=44.000000,AgentHeight=196.000000` (`v_59.md` rows 7-8). The goal's acceptance
criterion is therefore "the authored value at HEAD", which is 44/196.

**Owner decisions, 2026-12-07** (this session): native `Read` vision is the render gate and
ask-eyes is not needed for the goal; up to 32 lanes may run when real work exists; **a clean linter
must gate the build** (`build-msvc.ps1`); commits still require explicit instruction.

---

## 2. Status at a glance

| Area | State at HEAD | Evidence |
|---|---|---|
| **Editor build (5.9)** | ✅ GREEN on the wave-5 tree | `_staging/w99_wave5_build3.log:60` `Result: Succeeded` |
| **Shipping build + release (5.9)** | ✅ **GREEN on the gated tree — a WAYPOINT.** Shipping `Result: Succeeded` 2026-12-07 20:00:02 (4 actions, 51.65 s), exe **190 890 496 B**, sha256 `EF5596A4…4137`; cook/pak/stage/archive `EXITCODE=0` (123.04 s), archive `_ship\Roadmap` **395 files / 1 845 358 436 B**, all four maps in the `.utoc`; packaged smoke reached the menu and the night (`00:03`→`00:15`), and (attempt-1 archive) caught → menu. ⛔ **WAYPOINT pending the w12 recook**; attempt-1 archive `Roadmap_attempt1` must not ship | `_staging/roadmap/w8b_release_receipt.md` §1/§5-§7; `_staging/roadmap/w8c_packaged_smoke_receipt.md` §2-§3/§8 |
| **Suite (`-nullrhi`)** | ✅ **302 found / 301 Success / 1 Fail, MISSING 0 — the newest measured run (the gate lane's baseline).** The one red is the documented by-design chase-geometry test. Measured this session from the copy's own lines: banner `:2833` `Found 302 automation tests`, 302 `Test Completed.` = 301 `Result={Success}` + 1 `Result={Fail}` (`:5359`). The earlier **287/286/1** (`final2`) remains the prior receipt of record and is kept as history; E1's **270/269/1** is history too. ⚠ The gate's final run re-ran the **RHI** population (309/308/1), not `-nullrhi`; the two are never paired | `_staging/testrun_gate_baseline_nullrhi.log.copy` (banner `:2833`; only red `:5359`); verdict `_staging/roadmap/gate_baseline_verdict.txt`; prior receipt `_staging/testrun_w9_final2_nullrhi.log.copy` (Found 287 at `:2844`; red `:5287`) |
| **Suite (RHI)** | ✅ **309 found / 308 Success / 1 Fail, MISSING 0 — green apart from the by-design red (fixed and verified — `w12_render_fix_receipt.md`).** Both former render reds are **Success**: `Loading.Widget.RendersWithMeasuredContrast` and `Menu.Widget.RendersPixels`; the only red is the chase-geometry test; the pool now measures **2.50:1** in the 2.40..3.00 band. w12 proved the loading assertion load-bearing by sabotage — pool reverted → `1.63:1` against the `2.40:1` floor, that test red. The pre-fix **294/291/3** run and its diagnosis are kept as history | `_staging/testrun_renderfix3_rhi.log.copy` (banner `:3608`; render Success `:7930`/`:8179`; only red `:6152`; pool `:7948`); wrapper VERDICT `_staging/w12_final_suite.log:43-49`; receipt `_staging/roadmap/w12_render_fix_receipt.md`; final build `_staging/w12_final_build.log:212`; sabotage `_staging/testrun_sab1_rhi.log.copy:7952-7953`, build `_staging/w12_sab1_build.log` `Result: Succeeded`; diagnosis `_staging/roadmap/render_fail_diagnosis.md`; never pair with 287. ✅ **Re-confirmed by the final gate lane on the same tree: 309 / 308 / 1 / MISSING 0** (`_staging/testrun_gate_final_rhi.log.copy`, banner `:3587`; only red `:6131`; runner `_staging/gate_final_suite_runner_post_followups.log:43-46`) |
| **5.9 runtime** | ✅ **P0-2's runtime acceptance DELIVERED 2026-12-08.** A **360.010 s** PIE night on `L_ParkNight` reached `OnNightSurvived` with the authored pawn and an evasive driver; all four levels load (map asserted three ways; park 314 / factory 227 / tower 108 / home 51 actors); navmesh 44/196 — park **441/441** islands 1, tower **441/441** islands 1, home **418/441** islands 1; menu + settings-top renders **PASS** by native `Read`; cook/pak/archive and a packaged run were already green. ⚠ Still owed: a human listen; settings-bottom proof (`scroller_found=false`); the loading-screen render (`could not instantiate GNLoadingScreen by either route`); packaged settings/calibration coverage | `_staging/roadmap/editor_wave_receipt.md` (Stage A + §A3 follow-up); `_staging/roadmap/w10a/w10a_night2.json`; `_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy`; §4 P0-2 |
| **Cloth** | ✅ **REPAIRED & PROVEN in a fresh process** (E1, 2026-12-07 11:52): constraints re-authored and saved; `SimConstraintsAreAuthored` Success; asset 1,406,888 B sha256 `d4dfdbc7…` | `_staging/testrun_w99e1_nullrhi.log.copy:3864/:3866`; `_staging/w99_e1_clothfix.log`; §4 P0-1 |
| **Lint gate** | ✅ **FIXED, FROZEN AND LOAD-BEARING (2026-12-07 evening).** `.buildfix/lint.ps1` sha256 `131adfe5…` (52 920 B, mtime 20:10:33, frozen; read-only parse OK). Path-scoped verdict, response-file staleness scan (145 roots / 171 expanded), concurrency lock (`LOCKED`), **BROKEN-DB exit 5** on engine-header floods and mid-run DB rewrites, fail-closed exit 2 on an incomplete DB. Proven: injected finding → exit 1; restored → exit 0; 1-diagnostic header flood → exit 5 `BROKEN-DB`; real tree **PASS 0 findings, 60/60 TUs, `OutOfScope: 0`, exit 0** (`guard_final`, 20:13:49), private and canonical DBs **byte-identical** (sha256 `7a9e5467…`) | `_staging/roadmap/lint_gate_fix_receipt.md` §0/§3/§4/§8; `_staging/roadmap/lintfix/guard_final.report.txt`; canonical run `_staging/lint/lint_report.txt` (PASS 60/60, 19:58:45) |
| **Docs truth** | 🚧 Pass applied 2026-12-07 (D1 AGENTS `:33`/`:725` now 270/269/1 — ⚠ AGENTS has since moved to 287/286/1 in its own truth pass, §6.1; D2 README `:252`/`:343`; D3 BUILD_REPORT `:6`/`:2633`; D4 topic files applied); `§0.13.9` **restored** at `BUILD_REPORT.md:2349`. The post-edit re-read is **delivered**: `docs_verify_receipt.md` re-checked 148 citations (123 VALID / 4 WRONG-LINE / 7 WRONG-CONTENT / 9 STALE / 1 ROTATING-LOG / 2 QUESTIONABLE / 1 UNVERIFIED) and its corrections were applied the same day (§7) | `v_pointers.md`, `v_conflicts.md`; `d1`–`d4` lane diffs; `_staging/roadmap/docs_verify_receipt.md` |
| **Content** | 4/4 levels on disk; all 673 packages resaved during migration; 9 NVIDIA plugin manifests retargeted | migration receipts (`ce1fa9e`); not re-measured this pass |
| **Host tooling** | ask-eyes runtime switched to Qwen3.5-9B Q5_K_XL; its docs stale (owner-deprioritized) | `host_1_askeyes.md` |

---

## 3. Implemented / fixed — with evidence

### 3.1 UE 5.9 migration

| Item | Evidence |
|---|---|
| Project retargeted | `NightWithGrandpa.uproject:3` `"EngineAssociation": "5.9"` (`v_conflicts.md` #7; commit `ce1fa9e`) |
| Editor build green | `_staging/w99_wave5_build3.log:60` `Result: Succeeded`, tree = wave-5 follow-up (`a4edfc3`) |
| Shipping build green | ✅ **Fresh Shipping of the gated tree — 2026-12-07 20:00:02, `Result: Succeeded`, 4 actions / 51.65 s** (`_staging/w8b_build3.log:33`); exe **190 890 496 B**, sha256 `EF5596A4…4137`, and **zero `Tests\` compile actions** (V8 proof) — `_staging/roadmap/w8b_release_receipt.md` §5. The old `w99_build_shipping_1.log` receipt predated `a4edfc3` and is kept as history |
| Cook / pak / archive / packaged smoke | ✅ **BUILD SUCCESSFUL**, exit 0 (123.04 s): archive `_ship\Roadmap` **395 files / 1 845 358 436 B**; the `.utoc` lists all four maps; the packaged run reached menu → night and (attempt 1) caught → menu by real clicks — `w8b_release_receipt.md` §6-§8, `w8c_packaged_smoke_receipt.md` §2-§3. ⛔ waypoint pending the w12 recook |
| Full content resave | 673/673 packages resaved, 9 NVIDIA plugin manifests retargeted (migration receipts, `ce1fa9e`) — inherited, not re-measured this pass |
| Engine constants survive 5.9 | fallback 35/144 (`NavigationTypes.cpp:26-27`), `p.ClothPhysics`=1 (`SkeletalMeshComponentPhysics.cpp:59`), `bSimulationDataCheckFinite`=true (`ClothSimulationProxy.cpp:55`), `bShouldTick` still 0 hits in Chaos Cloth — all re-measured in 5.9 (`v_59.md`) |
| Config self-documentation | the ini's own comment block (`DefaultEngine.ini:806-838`) already carries correct 5.9 pointers; only the prose docs were left unrepaired (`v_59.md` notes) |

Build-green ≠ runtime-green. The packaged smoke of 2026-12-07 evening now proves the shipped build
reaches the menu and runs a night on 5.9; §4 P0-2 lists what is still unverified (PIE with the
authored pawn, navmesh bake, four-level loads, packaged audio/settings).

### 3.2 Test suite

| Item | Evidence |
|---|---|
| Suite of record | ✅ **287 found / 286 Success / 1 Fail**, `-nullrhi`, MISSING 0 (`_staging/testrun_w9_final2_nullrhi.log.copy:2844` Found 287; 286/1 counted from `Test Completed`; only red `:5287`; wrapper VERDICT `_staging/w9_suite_final2.log:26-33`). **E1's 270/269/1 is history** (`testrun_w99e1_nullrhi.log.copy:2850`) |
| Red 1 — real, now FIXED | `GrandpaNight.Cloth.SimConstraintsAreAuthored` was red at `testrun_w99w5_nullrhi.log:3876-3879` (`tethers=3023 untethered=693 bad_anchor=3023`); after the E1 repair it is **Success** at `testrun_w99e1_nullrhi.log.copy:3864`, `:3866` `tethers=3716 untethered=0 bad_anchor=0 max_tether=124.7cm`, and still green in the final2 run |
| Red 2 — by design | `NightWithGrandpa.GNChase.Geometry.EscapeAndLoseGatesResolveAgainstRealLevels` — the only red of the record run, `_staging/testrun_w9_final2_nullrhi.log.copy:5287`; the contract is written at `Tests/GNChaseTests.cpp:2164` |
| Instrument fixed for good | `-ExecCmds="Automation RunTests GrandpaNight+NightWithGrandpa; Quit"` with the quoting carried by `_staging/run_suite.ps1` (trap 5b; a truncated filter is a silent zero) |
| Greens that prove product behaviour | Pointers in `testrun_w99e1_nullrhi.log.copy`: `CameraCutsAreBound` `:4481`; cloth existence `AssetIsAClothAssetNotAMaterial` `:3818`, `AssetHasSimulationData` `:3811`, `SimStaysFiniteAndSeated` `:3928`; DLSS ownership boot `GNReflexRowTests.cpp:1346-1482` green at `:7187`; settings-back destination `GNMenuWidgetTests.cpp:908/:916`. Every named test is also Success in `final2` (its only red is the chase test); re-locate by name, not by these lines |
| RHI population | ✅ **309 found / 308 Success / 1 Fail, MISSING 0 — the final run after w12's render fix** (`_staging/testrun_renderfix3_rhi.log.copy:3608` Found 309; 308/1 counted from its `Test Completed` lines; the only red `:6152` is the by-design chase test; wrapper VERDICT `_staging/w12_final_suite.log:43-49` — `found 309 / verdict 309 (Success 308 + Fail 1) / no verdict 0 / MISSING 0`). **Both former render reds are Success** (`:7930` `RendersWithMeasuredContrast`, `:8179` `RendersPixels`); the pool now measures **2.50:1** inside its 2.40..3.00 band (`:7948`), the rain is counted per depth above the pool (`:7949-7950`), and the menu locates its bar from the layout (`:8195` `accent bar from the layout: x 73 … Bar #1F1112, R-B = 13`). **Sabotage proof:** pool reverted → `RendersWithMeasuredContrast` red, `pool peak 1.63:1 … asked for >= 2.40:1` (`_staging/testrun_sab1_rhi.log.copy:7952-7953`; build `_staging/w12_sab1_build.log` `Result: Succeeded`). ✅ **Receipt `_staging/roadmap/w12_render_fix_receipt.md`; final gated build `_staging/w12_final_build.log:212` `Result: Succeeded`.** Intermediate: `testrun_renderfix2_rhi.log.copy` (banner `:3619`), same arithmetic before the final build. History: **294/291/3** at 17:15 (`testrun_rhi_w9_rhi.log.copy:3769`; reds `:6230`/`:7991`/`:8237`; the 7-test delta vs `-nullrhi` is the `NonNullRHI` render roster — `suite_rhi_parity.md` §5) with the diagnosis in `render_fail_diagnosis.md` §1.7/§2.6 |
| DEFEND population — superseded | The intermediate run read **287 / 285 / 2** with `GrandpaNight.Defend.Breath.PoolIsTheStaminaPool` red (`_staging/testrun_w9_nullrhi.log:2848`, `:4068`); the final tree re-ran green on that test (`final2:4064` `Result={Success}`) and 287/286/1 is the receipt of record. Kept as history |
| Test roster | **294 declarations across 32 files** at the 16:09 snapshot; final2 lists **287** = 270 + the **17 DEFEND tests** (`GNDefendTests.cpp` 15:57, `GNHideThreatTests.cpp` 16:05), and RHI listed **294** = 287 + the **7 `NonNullRHI`** render tests; listed-but-undeclared = 0 (`test_roster.md` §1-§2). Since then **+15 tests** landed, all **Success** in the 309-test RHI run, measured as the exact unique-`Path=` delta 294 → 309 with **0 removed**: **9** `NightWithGrandpa.Voice.*` (w14), **2** `GrandpaNight.Audio.*` (w15), **4** `GrandpaNight.Hud.StaminaBar.*` (w13). So the four HUD tests are **compiled and green**, not clangd-only. ✅ `-nullrhi` HAS now been re-run since 287 — the gate lane's baseline reads **302 found / 301 Success / 1 Fail, MISSING 0** (`_staging/testrun_gate_baseline_nullrhi.log.copy:2833` Found 302; 301/1 counted from its `Test Completed` lines; only red `:5359`), exactly the 287 + 15 prediction — a **baseline, not a final gate result**; the gate's own final run supersedes it — receipts: `_staging/roadmap/test_roster.md`; `_staging/testrun_renderfix3_rhi.log.copy` (the +15 re-derived on the final run: 309 unique paths, exactly those added, 0 removed); `_staging/roadmap/w14_voice_triggers_receipt.md`, `w15_audio_chain_d1_receipt.md`, `w13_hud_bar_tests_receipt.md` |

### 3.3 Product fixes (each with the receipt that carries it)

| Fix | Evidence |
|---|---|
| **Cutscene camera cuts now exist and are bound** — both README and AGENTS are stale on this | `testrun_w99w5_nullrhi.log:4481` `CameraCutsAreBound` Success; `:4483-4485` each asset `cut_tracks=1 counted_cuts=1`; `:4486` `sections=3 bound=3`; non-vacuous asserts at `GNCutsceneEndpointTests.cpp:389-407`; cuts live in `Scene->GetCameraCutTrack()` (`:327-333`) — `v_conflicts.md` #4 |
| Settings «Назад» returns to the main menu instead of starting the night | `GNMenuSystem.cpp:1010` (def) / `:1053` `OpenMainMenu()`; both suite assertions name the destination (`GNMenuWidgetTests.cpp:908`, `:916`); packaged proof by real clicks `_staging/w73_packaged_run.log:1886` — `v_pointers.md` #7c, #9c/d |
| Calibration screen reachable | caller `GrandpaNightGameMode.cpp:862`; menu row `GNMenuWidget.cpp:2780`; dispatch `GNMenuSystem.cpp:1149-1152` — `v_conflicts.md` #5 |
| 9 input actions, 13 `BindAction`, 9-row controls legend (RU/EN) | actions `GNCharacter.cpp:226-233` + `:318`; binds `:861-880`; legend table `:346-390`; pairing tests `GNMenuWidgetTests.cpp:4750-4811` — `v_pointers.md` #6, #9 |
| DLSS preset L actually applied; ownership schema prevents config-owned persistence loss | `_staging/dlss_game_preset12.log:2534` `NGXDLSSPreset=Preset L(12)`; `GNGameUserSettings.h:2095/:2098`; helper `GNGameUserSettings.cpp:2267-2274`; boot latch `:3194-3195` — `v_pointers.md` #5 |
| Chase: the beat lures through the real hearing sense; a beat cannot lose a gap it never had | w93 (`Research/w93_chase_lure_2026-11-05.md`): lure loudness derived from `HearingRange`, `bChaseContactEstablished` latch, four load-bearing reverts; packaged proofs run A (`Caught` at 90.5 s) with run B variance recorded honestly |
| Dawn timer is the one win path | `GrandpaNightGameMode.cpp:1787` `ResolveWin(FName(TEXT("dawn_timer")))` — `v_pointers.md` #10 |
| Threat mesh scale derives from the capsule (no 1.7x-oversized Grandpa) | `GNThreat.cpp:1281-1295` (scale = capsule height / mesh height, 196/325.1); `v_59.md` row 8 |
| PlayerStart ship pick settled | `PlayerStart_0` selected with both starts fitting — `_staging/w300_p1.log:1693-1695`, `w300_p3.log:1693-1695`; AGENTS §4 documents it — `v_todos.md` #8 |
| HomeDawn spawns at its authored start, not an engine fallback | `Research/home_level_unwinnable_2026-10-05.md:276` (pawn at `(700,400,334.2)` = authored XY, `SPAWN_WARN: NONE`); `_staging/w21_sweep_L_HomeDawn_143020.log:3208/:3262` — `v_todos.md` R2 |
| Tower Rotator defect fixed — 13 actors, cold-verify PASS | `Research/tower_rotator_fix_2026-10-18.md:28-73`; `_staging/w44_tower_fresh_verify.json` `ok=13 bad=0` — `v_todos.md` #6 |
| Menu is bilingual RU/EN; loading-screen lockup seam shipped | README §6 item 5 correction (packaged log `menu page=… lang=1`); `a4edfc3` (loading-lockup seam), Editor build green after it |
| v43 Grandpa mesh is the one that runs | `GNThreat.cpp:1172` path + `:1187 LoadObject` + `:1191 SetSkeletalMesh`; runtime swap `_staging/w21_pie_L_ParkNight_140611.log:3340` — `v_conflicts.md` #3 |
| Cutscene event playback proven in PIE (5.8-era) | `cutscene endpoint FINISHED cutscene='CS_01_Gate' mirrored_events=6` — `79c43d0`, `Research/evidence/pi_parknight_cutscene_2026-10-01.md` |

### 3.4 Content and assets

| Item | Evidence |
|---|---|
| Four levels on disk, re-saved on 5.9 | `ce1fa9e` re-saved all four maps (mtimes Dec 6); sizes are moving targets — do not quote old figures |
| Audio: 61 clips (49 SFX + 12 music) imported and playing; 61/61 under the −4 dBTP ceiling (worst −4.04); 12/12 music cues pass effective-loudness; voice mono 48k/16-bit, 44 lines | README §1.3 O11/O18 + §6 items 1-2; `_staging/W6_RECEIPT.md:74-80`; `_staging/w50_music_loudness_after.json` |
| A8 audio re-verified at HEAD: 30 renders (15×16-bit, 15×24-bit), all headers parsed; loop seams on the PCM16 sources diff 0 | `v_todos.md` #1-3 (fresh measurement this session) |
| Trees exist: 153 vegetation actors, 67 trees; no birch anywhere | `_staging/park_census.json`; tree assets on disk (`SM_ParkTree_Decid` 32.5 MB) — `v_conflicts.md` #1 |
| Cloth asset exists and loads as a cloth asset | `CA_GN_Cloak.uasset` `ChaosClothAsset` ×5; loaded-asset tests green (`testrun_w99w5:3811/:3818/:3928`) — `v_conflicts.md` #2. ⚠ Existence/binding ≠ constraints authored — the constraints are regressed (§4 P0-1) |
| Home navmesh bakes; tower navmesh bakes | Home 418/441 on-mesh (`_staging/homecol_final4.json:10`); tower bake line `_staging/pie_L_TowerNight.log:3218` (⚠ the audit's `:2907` is the PARK's bake) — `v_todos.md` R1 |
| Park navmesh healthy (5.8 measurement) | 441/441 on-mesh, 840/840 adjacency, ISLANDS=1 (`_staging/nav_island_report.txt`) — re-measure on 5.9 |

### 3.5 Host tooling

ask-eyes is **switched at runtime**: `llama-server` PID 15264 on `127.0.0.1:8081` runs
`Qwen3.5-9B-UD-Q5_K_XL.gguf` + `mmproj-Qwen3.5-9B-BF16.gguf` (both byte-complete), `/props`
reports `vision:true`, and `scripts/ask-eyes.ps1:33` sends `model = "qwen3.5-9b"`
(`host_1_askeyes.md`). Its `SKILL.md`/`REFERENCE.md` are stale (P2; owner-deprioritized — the
render gate is native `Read`).

---

## 4. Open register

### P0 — blocks the goal

**P0-1 · Cloth constraints regression — ✅ CLOSED 2026-12-07 11:52 (E1).**
The w98 fix authored 4 330 tethers on a 1 275 734 B asset; the v4 cloak re-import (`b7f214f`)
wiped them. At HEAD the asset was 1 401 344 B (sha256 `7d95e7df…`) with
`tethers=3023 untethered=693 bad_anchor=3023` (`testrun_w99w5_nullrhi.log:3876-3879`).
**E1 repair, verified by the orchestrator:** both repair calls `passed: True`, `saved=1` twice;
asset now **1 406 888 B, sha256 `d4dfdbc7…`** (orchestrator re-measured the working tree
independently later the same day: 1 406 888 B, sha256 `d4dfdbc7b6294e87a092af3f57b7d44d…`,
still uncommitted — identical to this receipt); gates `kinematic=1482 tethers=3716
untethered_dynamic=0 bad_anchor=0 max_tether_cm=124.668 hem=7.2 on [0,12]`; and — the strongest
proof — a **fresh process** re-opened the on-disk asset and
`SimConstraintsAreAuthored` is `Result={Success}` (`_staging/testrun_w99e1_nullrhi.log.copy:3864`,
`:3866`). Suite at that moment: **270 / 269 / 1, MISSING 0**, the only red being the
by-design chase-geometry test — the tree has since re-run **287/286/1** (§3.2).
⚠ Residual: `IDEMPOTENT_BYTES=False` — the two repairs produced equal sizes but differing bytes
(`635e5f19…` then `d4dfdbc7…`). Logical idempotence held (the second repair's before-census read
`tethers=3716`), byte determinism did not; the lane reported it plainly rather than calling it
idempotent. Carried as P2.
Receipt: `_staging/roadmap/e1_cloth_receipt.md` (90 lines). Run history worth keeping: attempt 1
was blocked by the 5.9 "Target Upgrade Required" modal (`LaunchEngineLoop.cpp:6743`, gated by
`!FApp::IsUnattended`); attempt 2 (full-RHI boot) was killed mid-`Build()` by a 600 s deadline;
attempt 3 with `-unattended -nullrhi`, a 900 s deadline and `write_through=True` succeeded in ~1
minute of boot.

**P0-2 · UE 5.9 runtime verification (goal Track 2 acceptance) — ✅ DELIVERED 2026-12-08 (editor wave, night run 2).**
**The acceptance night, measured:** a **360.010 s** PIE night on `L_ParkNight` reached
`OnNightSurvived` with the **authored pawn** (`GNCharacter_0` at `(0.0,-1000.0,101.3)`,
`dist_xy_from_playerstart=0.0`; census `playerstart SELECTED label=PS_Ignat name=PlayerStart_0 …
engine_would_have_picked=PlayerStart_1`), driven by a genuinely evasive policy — `ticks=28465
move_ticks=28465 walk_ticks=19939 sprint_ticks=8526 idle_ticks=0 min_dist_cm=336.3`. Outcome line
`:4607` `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000
elapsed_s=360.010 event=OnNightSurvived`; both beats resolve against a **moving** threat
(CHASE_1 threat travel **4 628.8 cm**, CHASE_2 **3 124.4 cm**, `threat_moved_in_a_chase=true`);
Charge and Stalk are observed live at **58.1 s** and **82.4 s** (the 97.6 s line is the second
Stalk onset); cutscene mirror `mirrored_events=7`; nav readiness logged before PIE after attempt 1
caught the pre-PIE navmesh race (`:3563` `ok=False (point is off the navmesh)` → `:3612` `ok=True`
→ `:3728` PIE-world `ok=True`). Paths: JSON `_staging/roadmap/w10a/w10a_night2.json` (93 769 B,
finished 2026-12-08 05:35:02); log copy
`_staging/roadmap/w10a/w10a_night2_20261208-053516.log.copy`; wrapper
`_staging/roadmap/w10a/w10a_night2_wrapper_run2.log:150` `driver_finished=True night_ok=True`;
receipt `_staging/roadmap/editor_wave_receipt.md` §A3 follow-up.
**Also delivered in the same wave (Stage A):** four map identities asserted three ways (park 314 /
factory 227 / tower 108 / home 51 actors); navmesh — park **441/441** islands 1, tower **441/441**
islands 1, home **418/441** islands 1, agent 44/196; the tower bake-band question is answered
(ground planes z=0/100/200/280 each project 441/441 onto the navmesh at z=-20; the recorded
z 280..2210 band is the upper islands only); menu and settings-top window frames **PASS** by
native `Read`.
⛔ **Kept as history, not as a win:** run 1 (2026-12-08 04:48–04:57) produced an outcome line while
the threat never moved a centimetre (60/60 nav projections failed, driver `idle_ticks=34724`) — a
degenerate win, superseded by run 2. **Still owed:** a human listen (`voice_play=15 music_bed=2
subtitle=18` are log fields only); settings-bottom proof (`scroller_found=false`; the frame is
near-identical to the top and the fallback never actually scrolled); the loading-screen render
(`could not instantiate GNLoadingScreen by either route`); packaged settings/calibration coverage.
Every 5.8-era runtime proof in §3 remains history.
**Done =** each claim has its own log line or committed frame; suite counted from `Test Completed`.

**P0-3 · Docs truth pass.**
`v_pointers.md`: 22 VALID / 14 WRONG-LINE / 1 PHANTOM / 0 PAST-EOF. `v_conflicts.md`: 16 of 17
document conflicts resolved in favour of measured state. The pass is bounded and enumerated:
1. **AGENTS.md** — five rows (re-pointed 2026-12-07 after these doc edits shifted them):
   `:720` (camera cuts now exist), `:722` (tower bakes; agent is 44/**196**), `:725` (suite
   arithmetic 270/269/1 — the pre-E1 270/268/2 kept as history), `:730` (calibration reachable),
   `:732` (the three meshes exist); its §6 already retracts two of them.
2. **Navmesh pointer set** — `Config/DefaultEngine.ini` is **938 lines**; `:888`
   `bForceRebuildOnLoad`, `:890` NavigationSystemV1 header, `:935-936` ClearArray + SupportedAgents
   44/196, RecastNavMesh `:841-843`; 44/192 → 44/196 in `AGENTS.md:237`, `ai-and-npc.md:11`,
   `known-false-claims.md:38`, `README.md:671` — ⛔ the README edit was verified **missing** by
   the docs-verify lane on 2026-12-07 (`grep -c '44/196' README.md` = 0) and applied then; the
   old `README.md:656` pointer named a line that never carried this claim.
3. **Engine-pointer set (5.9)** — RecastNavMesh warning `RecastNavMesh.cpp:4782`;
   `NoExportTypes.h` +20 (`:851`/`:855-864`, FTransform `:2136-2149`); `PyWrapperStruct.cpp:471-474`;
   `ClothSimulationProxy.cpp:1003-1006`; `NavigationTypes.h:540`.
4. **Project-code pointers** — `GNCharacter.cpp:226-233`+`:318`, binds `:861-880`;
   `GNMenuSystem.cpp:1010`/`:1053`, `:1149-1152`; `GrandpaNightGameMode.cpp:862`, `:2536`;
   `GNMenuWidgetTests.cpp:860`/`:908`/`:916`; `GNReflexRowTests.cpp:1393`/`:1469`.
5. ✅ **`BUILD_REPORT.md §0.13.9` — RESTORED 2026-12-07** at `BUILD_REPORT.md:2349` (twelve rows
   `:2351-2386`); the nine citations across four docs now resolve. (It was a phantom — 0 matches —
   when the pass began; the restore landed the same day.)
6. **README rewrite to 5.9** — its horizon is 2026-10-05; refuted in it: trees, cloth existence,
   v43 usage, calibration callers, test counts, exe size, 5.8.3, cutscene binding.
**Done =** each edit names the measured pointer; re-read after edit; no citation of a section that
does not exist.

**P0-4 · Lint gate on the build — ✅ DONE AND FROZEN 2026-12-07.**
The gate (`.buildfix/lint.ps1`, preflight of `.buildfix/build-msvc.ps1`) runs clang-tidy 19.1.5
over the UBT-generated `compile_commands.json` for all **60** project TUs and fails closed on a
missing/stale/incomplete DB, an incomplete run, and a **broken DB**. **Evening state:** script
sha256 `131adfe5…` (52 920 B, mtime 20:10:33, frozen; read-only parse OK); path-scoped verdict;
response-file staleness scan (145 roots / 171 expanded — the earlier `,$list` bug that reported
`ResponseFiles: 1` was found and fixed); kernel-mutex `LOCKED` path; **BROKEN-DB exit 5** on
engine-header floods (≥10) and on mid-run DB rewrites; real tree **PASS, 0 findings, 60/60,
`OutOfScope: 0`, exit 0** (`guard_final`, 20:13:49), with the private and canonical DBs
**byte-identical** (sha256 `7a9e5467…`). Proven: injected finding → exit 1; restored → exit 0;
header flood → exit 5. ⛔ The w8b lane's "45 findings" scare was a **DB/flag corruption, not
code** — the MSVC build rewrites the shared `.obj.rsp` files in place, so `-RefreshDb` must
precede every lint (now enforced by the staleness rule). Receipt:
`_staging/roadmap/lint_gate_fix_receipt.md` §0/§3/§4/§8.
**Morning history stands:** a real finding blocked the build (13:19:54 receipt, exit 1 —
`GNShotDirector.cpp:636` `cannot initialize 'AActor *' with 'APawn *'`), then
`LINT: PASS - 0 findings across 56 translation units` and `Result: Succeeded`
(`_staging/lint/gated_build.log:9`, `:203`).
**The defect class it exposed was unity-masked missing includes**, not a PCH problem: the
non-unity DB made 21 project files fail to parse alone, and the fix is 21 real source edits
(`GNMenuSystem.h` `Templates/SubclassOf.h` alone removed a 10-error cascade; `GNVoiceSubsystem.h`
forward decl; `GNCharacter.cpp`, `GNShotDirector.cpp`, `GNSpatialDownmix.cpp`, 7 test TUs, two
render TUs), plus three `for`/`break`→`if` rewrites, one `CompressImageArray`→`PNGCompressImageArray`
migration, one comment reword and one explicit null guard. Nothing was suppressed; the only
excluded check is `clang-diagnostic-unused-command-line-argument` (syntax-only runs make clang-cl
`/c` "unused" on every TU).
**Done criteria met:** the gated build succeeded, a synthetic finding drives the gate to exit 1,
and every fail-closed exit code (2 missing/incomplete DB, 3 runner error, 4 toolchain, **5
BROKEN-DB**) was exercised (`lint_gate_phase2_receipt.md`; the 5 in `lint_gate_fix_receipt.md`
§4.3).
✅ **Residual closed:** the suite re-ran on the new tree — **287/286/1, MISSING 0**, only the
by-design red (`_staging/testrun_w9_final2_nullrhi.log.copy:2844`, `:5287`).

### P1 — blocks "ship for friends"

| # | Item | Evidence | Next action |
|---|---|---|---|
| P1-1 | **DEFEND loop verb** — at HEAD it is missing (hiding `E`, hide state, `HideVolume`, breath pool; `Space` is jump); **the code has since landed in the working tree, uncommitted and unbuilt**: `Source/GrandpaNight/Hide/GNHideVolume.{h,cpp}` + `GNPuddleVolume.*` (mtime 14:46-14:47), `E` bound at `GNCharacter.cpp:317`/`:988`, `GNVerbDriver.h:345-361` `Hide`/`HoldBreath`, HUD bar `GNHudWidget.cpp:156-178`/`:406-470` | `GNCharacter.cpp:294-319` (no E at HEAD); `GNCharacter.h:181-185`; `docs_4_spec.md:42-44`, `GDD.md:90`; **implementation design: `design_defend.md`** (four conflicts resolved: shared stamina/breath pool D1; breath loudness derived from `HearingRange` D2; proximity kill gated on `!IsHiding` D3; hiding forced open on a chase D4); working-tree state measured by `goal_closure_matrix.md` §0.4 and `hud_spec_audit.md` §3; **17 new tests** exist; the one that was red (`GrandpaNight.Defend.Breath.PoolIsTheStaminaPool`) is **green on the final tree** (`testrun_w9_final2_nullrhi.log.copy:4064`); the bar now has **4 tests**, **compiled and green** in the 309-test RHI run (`_staging/roadmap/w13_hud_bar_tests_receipt.md`; `_staging/testrun_renderfix3_rhi.log.copy`), but **no render**, and no PIE has run since | Build; add the §8 S4 bar render (`hud_spec_audit.md` G2; `w13` §5 leaves G2-G4/G6 open); then a PIE overlap run |
| P1-2 | **Night length contradiction**: shipped = 6 min (60 s/game-hour, `GrandpaNightGameMode.h:416`); GDD says 8 real minutes (`GDD.md:93`); UI_SPEC assumes 80 s/hour (`UI_SPEC.md:126`) | `docs_4_spec.md:48` | ✅ **DECIDED 2026-12-08 — EIGHT: retune to 80 s/game-hour** (`RealSecondsPerGameHour = 80.0f`), 480 s on every level; the GDD's 8 minutes stands and UI_SPEC's 80 s/hour becomes correct (`_staging/roadmap/owner_rulings_2026-12-08.md` #3). **Implementation pending** — 1 constant + 5 product lines + 13 timing assertions + verb-script retime + new suite receipts (enumerated in `design_night_length.md` §3); battery headroom 120 s → 0 is accepted. Pre-ruling text, kept as history: ~~Owner decision, then retune or amend the docs~~ |
| P1-3 | **CS_FINALE headwear beat + credits — the premise is corrected: the hood geometry EXISTS.** The 2026-10-05 "no hood geometry" sentence is stale: `GN_Grandpa_v43`'s `GN_Cloth` slot holds the garment **hood included** (32,449 faces, z 12.73–181.87 cm; v4 import `b7f214f`), the hood crown is **100 % `head`-weighted** (3,072/3,072 verts at z ≥ 170) with the collar on the clavicles, and there is **no hood bone and no separate hood asset** (0 of 669 `.uasset` contain `Hood`). `CA_GN_Cloak` is **cape-only by design** (5,198 verts, z 12.73–144.0; hood excluded from the sim; `head`/`jaw` banned in tests). Options: **CAP** (new prop; contradicts §8's «единственная одежда»), **HOOD** (one head clip, 3 keys; no reimport, no cloth re-bind; render-gated), **RIG** (bone/morph; reimport + cloth re-bind), **LIGHT** (amend the GDD; zero render risk). Recommendation: **HOOD conditional on one head-tilt render**, else LIGHT; CAP only if the owner wants the GDD-literal object and accepts the §8 contradiction. P1-4 is a different question (the existing 11 s CS_03; it has no headwear beat). No credits UI yet | `_staging/roadmap/p1_3_cap_ruling_brief.md` §0, §2.3, §3.5, §6; GDD `:103` precedence rule, §8 `:197`, §10 `:208`, §11 `:227`; `w299_cloak_budget_2026-11-22.md:24-41`; `w167_grandpa_cape_2026-11-10.md:49-51`, `:182`; `docs_4_spec.md:50,66` | **Owner answers the one-sentence question** (`p1_3_cap_ruling_brief.md:479-483`): cap prop / existing hood pushed back by an animation (one render gate) / no headwear beat with the GDD amended to lighting-only. Then shot 3 of `CS_FINALE` (8 s of 90) gets its own render + readability count — it may not inherit the eyes bar if HOOD/RIG change the silhouette; credits screen or explicit skip still owed. ✅ **DECIDED 2026-12-08 — HOOD** (owner: "pick the best and more correct solution"; orchestrator ruling): push the existing hood back with a one-clip head-tilt animation, gated by one PIE render; **LIGHT is the recorded fallback** if the brow does not clearly clear; RIG only if HOOD's render fails and a hood-off beat is still wanted (it would ride a fresh re-import); CAP not chosen (contradicts GDD §8 «единственная одежда», most expensive). **Implementation pending** — AnimSequence + staged-hold seam + one render gate at the CS_FINALE station (`_staging/roadmap/owner_rulings_2026-12-08.md` #2) |
| P1-4 | **CS_03 verdict deferred**: bar unchanged (≥17 clearly AND ≥20 incl. slivers); requires one re-shoot night after cloth + containment; the camera cut now exists | `_staging/w32_CS03_DECISION.md:1-15`; `v_todos.md` #9; **design ready: `design_cs03.md`** (staged-hold seam on `AGNThreat`, stage at `(624,1197,348.2)` for the 11 s cut, release on every exit) | Build the seam, then one forked w22 night on 5.9 with `-unattended`, RHI on, 640×360; verdict by-eye over every unique frame against the unchanged bar |
| P1-5 | **AAA art detail**: 1 of 27 items; **0 of 4 acceptance gates ever ran**; `GN_Face` has no Normal input (`MSM_DefaultLit`); `GN_Cloth` is `BLEND_Opaque`, making the masked tatter pass impossible by blend mode | `docs_1_outcomes.md` (AAA row); README:894-910 | Either change the materials or rewrite the two structurally unreachable gates |
| P1-6 | **`antag.png` provenance unresolved — and it is still the live face of the shipped antagonist.** Measured at HEAD: **2,445,436 B**, 1080², 16-bit RGB, sha256 `892e8e76…`, mtime 2026-09-13; last written by **Topaz Photo 1.6.0** (byte 216), so the shipped pixels are already a re-synthesised derivative; Author/Copyright/GPS/Camera/Person tags **absent** (`Creator` fires → the scanner is proven), i.e. **zero origin or consent evidence**. It is **tracked in git** since `db97363` (the 2026-10-04 "one `git clean` from irreversible loss" risk is closed). Live chain: `GN_Grandpa_v43` slot 0 = `GN_Face` → `antag_face_4k` + `antag_eye_mask_4k` (byte scans 2/2 and 6/6). Replacement tooling is installed (diffusers 0.37.1, torch 2.7.1+cu128, MediaPipe, Blender 5.2); options A (keep + record) / B1 AI texture / B2 painted / C sculpt+bake / D free photo — **D was researched and does not clear the bar** (likeness unresolved). `Research/LORE.md:1072` says the lore does not depend on which mask ships | `_staging/roadmap/p1_6_antag_brief.md` §0-§2, §5.5, §7; `Research/antag_face_resolution_2026-10-04.md`; `README.md:878,1810-1839` | **Owner answers in one dated line**: where `antag.png` came from and on what basis it is used (own photograph / generated image / photograph of someone who consented). If "don't know", (A) is eliminated and the decision collapses to B vs C — both executable with what is already installed, no purchase. ✅ **RULED 2026-12-08 — the face is AI-GENERATED** (owner ruling #4, `_staging/roadmap/owner_rulings_2026-12-08.md`): a generated asset, not a photo of a real person; the provenance register records "AI-generated", the face ships as-is, and **no consent/ownership question remains**. The 2026-12-07 measurement that last wrote it with Topaz Photo is consistent with a generated asset. Options B1/B2/C/D are moot |
| P1-7 | **Level materials — no editor slot verdict has EVER been produced.** Denominator corrected by `design_materials.md`: **42 actor-slots / 34 meshes**, never "39/39". The 2026-09-29 `--real` failure was **not an import bug**: the pipeline contains **no mesh importer**, and the three `.uasset` meshes were first committed *after* the failed run (`d02e9ee`, 11:00:25). They exist now; the last report is `mode=DRY`, which its own text says makes no slot claim (`level_materials_report.txt:682`). | `v_conflicts.md` #10; `_staging/roadmap/design_materials.md` §2, §3; README:1854-1871; **prep pack READY 2026-12-07:** `_staging/roadmap/materials/` — `run_real.ps1` (447 lines), `dry_preflight.ps1` (210), `slot_dump.py` (780, read-only, 0 write calls), `copy_reports.ps1` (118); Python compiles on 3.13 + the mp-venv, 0 PowerShell parse errors, the stub-`unreal` harness reproduces the ingest's 34 ASSIGN entries, and `copy_reports.ps1` was executed PASS + refusal exit 2; **not run:** dry preflight, editor, build (`materials_prep_receipt.md`) | Follow `design_materials.md` §4: copy the two reports first (R17), dry preflight, read-only slot dump, decide the four deltas + curtain, one `--real` run in an editor lane (`run_real.ps1`), then verify with the live slot read (byte scan alone is insufficient). ⛔ **2026-12-08 (editor wave Stage D): the first real attempt is BLOCKED at its own dry preflight — nothing was written.** `dry_preflight_20261208-055534Z.log:155` reads `47 SM_*.obj on disk, 34 in the tables above`; `:156-168` name **13 `SM_Tower_*` meshes MISSING FROM THE TABLES** — `SM_Tower_AntennaMast`, `SM_Tower_CableDrum`, `SM_Tower_CableTray`, `SM_Tower_ConduitRun`, `SM_Tower_Gauge`, `SM_Tower_Insulator`, `SM_Tower_Plinth`, `SM_Tower_ServicesBracket`, `SM_Tower_SignPlate`, `SM_Tower_ValveWheel`, `SM_Tower_VentCap`, `SM_Tower_VentLouvre`, `SM_Tower_Winch`; `:681` `PREFLIGHT COMPLETE  --  0 warnings, 13 failures`; `:693` `  It wrote no .uasset, no .umap and no Config.`; `:697` `*** 13 FAILURES -- do NOT run --real until they are fixed ***`; verdict `:699` `INGEST_LEVEL_MATERIALS VERDICT: FAIL  mode=DRY exit=1 failures=13 unfilled=0 engine_slots=0 -- dry run: 13 preflight failure(s)`. So `run_real.ps1` was **not run** (Stage D stopped at rc≠0 by design). All 13 `.uasset` exist on disk (13/13), so the blocker is a **data gap in the ASSIGN table**, not missing assets; the 2026-10-17 PASS read 34/34 because it tabulated only the 34. The origin of the 13 extra `.obj` is `UNVERIFIED` |
| P1-8 | **Level completeness**: Tower missing props vs the 82-actor plan; Home zone set; Tower/Home enclosing shells | `docs_1_outcomes.md` O1; AGENTS §4 | Art pass with fresh census after save |
| P1-9 | **PhysicsAsset** = 2 bodies (`pelvis`, `spine_03`) on 24 bones, asset 5 183 B; `CharacterMesh` is `QueryOnly`. **Rebuild design READY 2026-12-07** — 18 QAP bones / **17 reachable in Phase 1** (neck deferred), **19 generated bodies → 18 constraints** predicted, per-bone authored radii derived at component scale **1.077722** (= 196 / 181.865; do not inherit 0.5906/0.60289), new asset `GN_Grandpa_v43_PhysicsAsset`, `GN_Endoskeleton` profile text + fallback test, acceptance gates and sabotage recipes | `_staging/roadmap/design_physicsasset.md` §0-§3; `README.md:883` (O12); live scale log `_staging/testrun_w99e1_nullrhi.log.copy:4800` | Run the design's editor phase (create asset, generate 19 bodies, apply radii, add the profile line), then its §3.1 acceptance tests + the `GNThreat.cpp` profile-name flip; cloth gates must stay green. ⛔ **2026-12-08 editor attempt: BLOCKED at rc=4, nothing written.** The asset was not created; the run aborted at its own post-create read — `ABORT post-create read failed: skeletal_body_setups unreadable`. Reason, re-read this session from the engine source: `PhysicsAsset.h:212` is `UPROPERTY(instanced)` (no `EditAnywhere`/`BlueprintReadWrite` specifier) and `:213` is `TArray<TObjectPtr<USkeletalBodySetup>> SkeletalBodySetups;` — the instanced subobjects are not exposed to Python's `get_editor_property`, so the 5.9 Python channel for writing body setups is **dead**. Target asset `GN_Grandpa_v43_PhysicsAsset` does not exist. **Plan B-C++ is pending research** (a `UFUNCTION`/editor-utility seam or direct `FPhysicsAssetUtils` calls in a C++ helper); no re-attempt was made in this wave |
| P1-10 | **Voice trigger coverage — measured 11 of 22 reachable, 11 unwired** (the "4 of 22" was wrong in both directions: it counted only the 4 threat state cues, and 3 of the 9 cutscene keys overlap them). Three wiring classes: 4 threat state cues (`GNThreat.cpp:1562/1567/1573/1578`), 1 beat row (`Grandpa01` via `FireBeat`, `GrandpaNightGameMode.cpp:3440`), 9 cutscene keys across 3 assets (+6 distinct). Only CS_01 is PIE-proven; CS_02/CS_03 playback `UNVERIFIED`; `Grandpa06` Retreat reachability `UNVERIFIED`. The beat table already authors a row for almost every unwired line — the gap is the **caller layer** (`FireBeat` has 6 gameplay call sites; 20-odd voice rows have zero) | `_staging/roadmap/design_voice_triggers.md` §0, §5; `_staging/testrun_w99e1_nullrhi.log.copy:4547`, `:4484-4486`; `README.md:1573-1578` | ✅ **Phase 0 + Phase 1 DELIVERED 2026-12-07 evening (lane w14)** — `GetBeatVoiceId(EGNBeatCue)` seam + the 11→17 wiring (level cues + flashlight latch + sprint edge + carousel proximity; only `GNAudioPlayMap.*` + `GrandpaNightGameMode.*`), 9 tests **green** in the 309-test RHI run (`_staging/roadmap/w14_voice_triggers_receipt.md`); PIE playback still unproven. **Phase 2 owner-gated** (phone cluster 4 lines, `Grandpa05`, tone ruling, CS_03/FINALE assets, threat-footstep lane) |
| P1-11 | **✅ CLOSED 2026-12-07 — equivalent rebuilds, both POST-conform.** Beta1 and Beta1Dev carry byte-identical 155-WAV sets (wav-set sha256 `3ec68db0adf4094f…`, 324,226,616 B each) and byte-identical cooked content (`pakchunk0-Windows.ucas` 723,223,808 B, `.utoc`, `global.*`); the 1.678-vs-2.277 GiB gap is Development payload (+1,102,343,738 B Dev-only − 458,913,280 B Shipping-only + 7,355 B drift = 643,437,813 B, exact). Voice: 44/44 frame-exact vs `subtitles.json`, 44/44 byte-identical to the POST-conform set, 10/44 differing from PRE by exactly ±48 samples — **"Dev may hold pre-conform renders" is REFUTED.** Orchestrator re-derived the wav-set hash and a frame count independently. Residual: no runtime re-execution; which archive was delivered has no manifest | `_staging/roadmap/beta1_compare_receipt.md`; `_staging/beta1_compare/tree_hashes.json` | none — kept as a measured fact |

### P2 — quality and hygiene

- **Cloth byte determinism**: the repaired asset is logically idempotent but not byte-idempotent (`IDEMPOTENT_BYTES=False`, equal sizes, differing bytes — `_staging/roadmap/e1_cloth_receipt.md`). Low priority: the gates are the contract, not the bytes.
- **Cloth runtime write-backs**: r0=6 accepted as the pre-fix baseline (`w32_CLOTH_REFLEX_VERDICT.md:5-6`); whether they persist after w98 is `UNVERIFIED` (`v_todos.md` #10).
- ✅ **24-bit music master loop seams — CLOSED 2026-12-07.** All six loopable masters now measure a **first-vs-last seam of exactly 0 LSB24** by a one-frame snap (`last_frame := first_frame`), with every prior gate identical: 12/12 true-peak ceiling PASS (worst −4.000 dBTP), 12/12 effective-loudness PASS, 0 clipped samples, frame counts and sizes unchanged, chunk layout untouched. Orchestrator re-derived the seam and the six-file `git status` independently. ⛔ **The inherited four-cue list was wrong about the runtime:** `GNAudioDirector.cpp:360-364` loops **five** beds — the two **worst** seams were the ones the list omitted, `MUS_Chase_1` 6 703 and `MUS_Chase_2` 13 395 LSB24, and `CS_FINALE_Escape_Dawn` is a deliberate **one-shot** in C++. The staged `_ship/Beta1*` copies remain the pre-fix bytes — a re-stage is required at the next package build (`audio_seams_receipt.md` §5). No listening test (measurement is the acceptance).
- **REPL pid** `35532` is `UNVERIFIED` (handle fix itself evidenced) — needs an editor relaunch that logs its pid (`v_todos.md` #5).
- **Tower navmesh coverage/islands** — needs an editor probe; "it bakes" is settled, the band-vs-floor question is not (`v_todos.md` R1).
- **Tower 13-rotator fix under strict 5.9 liveness** — no post-5.9 re-read exists; the resave preserves transforms and no later art script ran, so it is expected intact (`v_todos.md` note).
- **Home pawn z 334.2 vs marker z 81.0** unexplained (`v_todos.md` R2 residual).
- ✅ **LTO object count — SETTLED 2026-12-07.** The link response file existed all along:
  `Intermediate\Build\Win64\x64\GrandpaNight\Shipping\GrandpaNight-Win64-Shipping.exe.rsp`
  (150 427 B, sha256 `659f7709…`, 1 475 lines, Dec 6 19:20) → **1 254 unique `.obj`**, all
  present (orchestrator re-resolved all 1 254: 1 180 engine-relative + 74 project-absolute),
  `/LTCG` once at `:15`, 129 lib tokens / 0 engine import libs. 1 161/1 162/1 165 are three
  **2026-10-04 snapshots of this same gitignored file** (`BUILD_REPORT.md:1699-1714`, `:2681`);
  the 1 126/35 split is retired with them. 74 objects have surviving compile rsp, all `/GL`;
  1 180 engine objects are UNKNOWN, not proven non-LTCG. The "22" is the Editor link
  (`UnrealEditor-*.lib`; now 31 obj / 59 libs / 34 `UnrealEditor-*`). Receipt
  `_staging/roadmap/lto_count_receipt.md`; verified by the orchestrator from the rsp itself.
- **Audio — re-measured 2026-12-07, three corrections.** (a) Footsteps: **18 imported** of **24 WAVs on disk** — the 6 `Footstep_StandingWater` files exist on disk and in the shipped mastered tree but are **not imported** (`Content/Audio/SFX` StandingWater = 0) and are **not reproducible** (current `sfx2_gen.py` no longer produces its own 2026-09-28 delivery); the 18 imported regenerate **byte-identically**; **0 of 25 surface×state cells** has a state-specific set; the 5th surface `WoodPlank` has no recipe, no physical material and no code slot (code has 3 surfaces). "18 of 75" understated the delivered set and overstated the matrix; `_staging/roadmap/footsteps_generate_receipt.md`. (b) MetaSounds: 4 orphans, each a one-input passthrough — **0 graph inputs**, 1 wave bound, 0 chooser nodes; the contract is **8 slots / 7 distinct names**, not 11 (the 11 is stale in 4 files); authoring order and the `DefaultGame.ini:173-177` cook exclusion are in `design_metasound.md` (§5.1 Q1). ✅ **OWNER RULING 2026-12-08 — WIRE them, not delete** (orchestrator ruling under the owner's "implement everything" instruction): 8 contract params + real C++ call sites, then revisit the cook exclusion (`_staging/roadmap/owner_rulings_2026-12-08.md` #8). (c) Licences: the 4 Sangam tracks are **`NO — must not ship`** (already quarantined), not REPLACE; the 3 `REPLACE` rows are the rain/water ambience beds, researched to 9 licence-clean CC0/PDM candidates with licences read and files downloaded — replacement waits on **owner approval** (`audio_replacements_receipt.md`). Fab/Megascans licences still unread (`docs_1_outcomes.md`).
- **UI**: toggle scoreboard recounted 2026-12-07 — **14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED** of 22 rows (`_staging/roadmap/ui_recount_receipt.md`); the 5 ignored are frame-gen (hardware), HDR output + its 3 scalar rows (SDR fallback on this build — **HDR EDID now measured: neither attached display is HDR-capable**, both EDIDs lack CEA-861 HDR static metadata and Windows reports `highDynamicRangeSupported=0` / `activeColorMode=0 (SDR)`, so the SDR fallback is correct here and `r.AllowHDR=0` costs nothing — `_staging/roadmap/hdr_edid_receipt.md`); Path Tracing is the 1 not-implemented; DisplayMode/Resolution are the 2 unverified (deferred platform request, needs a packaged RHI run). NIS installed but unused.
- **Voice / subtitle data — audited clean, defects are non-runtime.** 22 manifest rows × RU/EN = 44 WAVs, all 48 kHz mono 16-bit PCM, every real frame count exactly `round(dur × 48000)` — worst deviation **0.000 ms**; both SRTs block-for-block exact (RU 49.193 s, EN 54.547 s); placeholders/duplicates/empty text = 0. Six hygiene/doc defects, all non-runtime: **SUB-1** `Audio/Voice/_regen/subtitles.json` is a pre-VoxCPM2 XTTS-era snapshot with durations up to 2.03× the truth, and `DefaultGame.ini:70` stages the whole folder into the pack; SUB-2 documented `silero_backup/` does not exist; SUB-3/SUB-4 stale test-comment acceptance greps/measurements; SUB-5/SUB-6 stale doc figures. The subtitle widget still has **no test** and no 5.9 render (`_staging/roadmap/subtitle_audit.md` §5-§6).
- **AI**: `Stalk` on real input and the hearing range/occlusion are still unproven (§43 of `known-false-claims.md`).
- **ask-eyes docs**: `SKILL.md`/`REFERENCE.md` stale, restart command is a silent-revert trap, no autostart, plaintext HF token at `REFERENCE.md:41` to rotate (`host_1_askeyes.md`) — owner-deprioritized.
- **Factory rotator map not re-run** after the tuple fix (`v_todos.md` #7 note).

---

## 5. Wave plan

Discipline that binds every wave: exactly **one editor lane** (owns editor OR build, never both);
**kill → build → relaunch**; build-green gates the editor; strict single-owner file paths;
bounded commands; long jobs detached with a log; no commit/push without the owner; up to 32 lanes
when real work exists.

| Wave | Lanes | Gate / acceptance |
|---|---|---|
| **W7 — done / spilling into W8 (2026-12-07)** | 11 mining + 4 adjudication (done) · `e1-cloth` (**done**: cloth gates pass, suite 270/269/1 at the time — now 287/286/1, §3.2) · `lint-gate` Phase 2 (**done**: gate load-bearing, receipt delivered; frozen 20:10:33) · docs pass lanes D1-D4 (**applied**) · design lanes DEFEND / materials / CS_03 (**done**) | lint: PASS 0 findings, gated build Succeeded · docs: E1 receipt landed in AGENTS/README/BUILD_REPORT · post-edit pointer re-read running |
| **W8 — docs + lint, no editor** | D1 AGENTS truth pass ✅ · D2 README 5.9 rewrite ✅ · D3 BUILD_REPORT §0.13.9 + topic files ✅ · L1 lint gate ✅ (green, gated build Succeeded) · L2 **✅ DONE 2026-12-07 evening (w8b)**: fresh Shipping build + cook/pak/archive + packaged smoke — a WAYPOINT pending the w12 recook | every doc pointer re-measured after edit ✅ · build green with the lint stage in the log ✅ · synthetic lint finding fails ✅ · suite re-run on the new tree ✅ (287/286/1, `final2`) |
| **W9 — code wave, no editor** | C1 DEFEND verb (hide + breath + puddle, per `design_defend.md` D1-D4; sole owner of `GNCharacter.*`, `GNThreat.*`, `GNHudWidget.*`, hide-volume files) → C2 staged-hold seam for CS_03 (`design_cs03.md` §3.2; same files, so **serialized after C1**) · C3 win/campaign wiring + night-length retune once P1-2 is ruled · C4 PhysicsAsset design (**done**, `design_physicsasset.md`) / footsteps as scope allows · T1 tests for each (+4 HUD bar tests w13, +9 voice-trigger tests w14, +2 audio tests w15 — all green in the 309-test RHI run) | one build slot at the end (no editor open) ✅ · new tests proven fail-on-sabotage · suite reds only by design ✅ (`final2` 287/286/1) · lint gate re-run on the new code ✅ (frozen gate, 60/60) |
| **W10 — runtime verification, one editor lane** | E1-runtime: 5.9 pack — 4 levels load, navmesh 44/196 bake + coverage, park 360 s PIE night with real pawn, chase beats, audio/voice, menu/settings renders → `Read` gate; ✅ **RHI suite done and green apart from the by-design red** (309/308/1 after w12's render fix — final run `testrun_renderfix3_rhi.log.copy`), ✅ **cook/pak + shipped-exe smoke done** (w8b/w8c); PIE of the new DEFEND verbs still owed. ✅ **2026-12-08 editor wave: P0-2 DELIVERED (night run 2)** — 360.010 s PIE night, authored pawn, evasion `move_ticks=28465 sprint_ticks=8526 idle_ticks=0 min_dist_cm=336.3`, both beats against a moving threat (4 628.8 / 3 124.4 cm), Stalk at 82.4 s / Charge at 58.1 s, `OnNightSurvived`; run 1 (threat never moved, 60/60 projections failed) kept as a degenerate-win history. Stage A also: four levels load (314/227/108/51 actors), park 441/441 + tower 441/441 + home 418/441 islands 1 at 44/196, tower bake-band answered, menu + settings-top frames PASS by `Read`. **Stage A renders PARTIAL** — settings-bottom `scroller_found=false` (not proven), loading screen `could not instantiate GNLoadingScreen by either route`; Stage B PhysicsAsset rc=4 blocked; Stage C stopped; Stage D materials dry preflight 13 failures, nothing written (`editor_wave_receipt.md`) | every claim has a log line or committed frame · suite counted per population (`run_suite.ps1`) |
| **W11 — art / levels / cutscenes** | A0 Grandpa units reimport (`blender-units` **done, Blender-only**): candidate `Art/GN_Grandpa_v43_unitsfix.fbx` produced and **validated** — raw-file 17/17 checks, Blender re-import original-vs-candidate worst world-space deviation **0.000133 cm** across rest skeleton, mesh bbox and all four animations; the shipped FBX is untouched. **Re-verified 2026-12-07 19:59** (`blender_grandpa_unitsfix_receipt.md`): candidate rebuilt **byte-identical**, 2 422 588 B, sha256 `6adc7b5e…`; shipped original sha256 `83d00cb7…` untouched; correction — only the ROOT bone's **local** scale is 100, every child's local scale is 1.0 and the 100 is the **composed** scale, so the UE acceptance gate must read the component-space transform (or the root local). The **editor reimport is still owed** (`blender_grandpa_units.md` §7; expect derived scale ≈**1.0775**, not 1.0 — w98's "correct reimport yields 1.0" is refuted for this file; UE side `UNVERIFIED`) · A1 level materials `--real` per `design_materials.md` §4 (42 actor-slots / 34 meshes — never "39/39"); **script pack ready** at `_staging/roadmap/materials/run_real.ps1` · A2 AAA gates decision (fix the two unreachable ones or rewrite them) · A3 CS_03 re-shoot night after the W9 seam · A4 CS_FINALE after the cap ruling · **plus the §5.1 ready queue**. ✅ **2026-12-08 editor wave outcomes:** **A0 STOPPED at its own positive control — the unitsfix import is NOT owed.** The live v43 chain already measures clean: `bone_count=25`, every bone `local_scale [1.0,1.0,1.0]`, mesh height **181.8651 cm**, origin_z 90.9326 (`_staging/unitsfix_probe_before.json`), and the RHI gates read `runtime spine02: s=(1.00,1.00,1.00)` / `refbone scale gate: … bones_not_one=0 of 25` / `threat mesh scale 1.0777: mesh 181.9 cm -> capsule 196.0 cm` (`_staging/testrun_gate_final_rhi.log.copy:4752`, `:4755`, `:4832`). So the 100× the 2026-10-16 receipt predicted is not in the live chain; **what removed it between 2026-10-16 and 2026-11-07 stays `UNVERIFIED`**. **A1 attempted and blocked** — dry preflight FAIL, 13 `SM_Tower_*` meshes missing from the ASSIGN tables, nothing written (see P1-7) | render gate on every art change · CS_03 eyes count against the unchanged bar · FBX candidate passes its own validation table before any UE reimport · every §5.1 item names its own acceptance in its receipt |
| **W12 — release** | R1 **WAYPOINT DONE 2026-12-07 (w8b)**: cook + pak + archive at `_ship\Roadmap` (395 files / 1 845 358 436 B, exe `EF5596A4…4137`) — ⛔ **must be recooked after the w12 render fix and every later write lane** (`w8c_packaged_smoke_receipt.md` §8) · R2 human listen (61 clips + 44 voice) — **owed** · R3 final truth pass · R4 release note. **Lane status:** w12 render fix **landed and verified** by the final 309-test RHI suite (`testrun_renderfix3_rhi.log.copy`; receipt `_staging/roadmap/w12_render_fix_receipt.md`; final build `w12_final_build.log:212` `Result: Succeeded`); w14 (voice triggers) and w15 (audio D1) **DONE** (`w14_voice_triggers_receipt.md`, `w15_audio_chain_d1_receipt.md`); the `_ship` archive predates all of it — recook required. ⛔ **2026-12-08: the recook is IN PROGRESS in this wave (a build lane owns it); the release row stays a WAYPOINT until that lane's own receipt lands. Do not read a partial build log as a release fact.** Gate lane closed green before it: baseline `302 / 301 / 1` `-nullrhi` (`_staging/roadmap/gate_baseline_verdict.txt`; log `_staging/testrun_gate_baseline_nullrhi.log.copy`), **43** sabotage arms of which **41** went red as designed and **0** named tests remain unproven (2 original recipes corrected by follow-ups W9-04b/W9-11b), final gated build lint PASS / `Result: Succeeded`, final RHI `309 / 308 / 1` (`gate_receipt.md`, `gate_ledger.md`) | shipped exe launches and plays a night · archives byte-compared · docs cite only measured pointers |

### 5.1 W11 ready queue — prepared 2026-12-07 (one row per lane receipt)

Ready work, each with its own receipt and acceptance. None of it is committed; the tree is dirty.

| # | Item | Ready / measured state | Receipt |
|---|---|---|---|
| Q1 | **MetaSound authoring** | 4 `MS_GN_*` assets exist as one-input passthroughs: `On Play → Wave Player(one wave)`, **0 graph inputs**, 0 chooser nodes; the contract is **8 slots / 7 distinct names** (not "11"), all unbound. Order: **stinger family (4 assets)** → footstep (18 waves + 3 inputs) → ambience only if its logic is replaced → whisper folds into stinger. The C++ seam + tests 2-4 can land before the graphs. `Config/DefaultGame.ini:173-177` records `/Game/Audio/SFX` and `/Game/Audio/MetaSound` as deliberately NOT added to `DirectoriesToAlwaysCook`, and the cook list `:179-182` has no MetaSound dir — **W12 must add it** or packaged builds cannot load them. ✅ **RULED 2026-12-08: WIRE, not delete** (owner ruling #8 via the orchestrator) — graph authoring + C++ call sites; planned lane, not done | `_staging/roadmap/design_metasound.md` §1, §2, §5 (`:374-377`, `:383-390`) |
| Q2 | **Voice-trigger Phase 0 + Phase 1** | `GetBeatVoiceId(EGNBeatCue)` seam (read-only, no behaviour change) + Phase 1 wiring **11 → 17 of 22** reusing authored rows (level cues, flashlight latch, sprint edge, carousel proximity; touches only `GNAudioPlayMap.*` + `GrandpaNightGameMode.*`); Phase 2 owner-gated. Only CS_01 is PIE-proven. ✅ **DONE 2026-12-07 evening (lane w14)** — receipt `_staging/roadmap/w14_voice_triggers_receipt.md`; its **9** `NightWithGrandpa.Voice.*` tests are **Success** in the 309-test RHI run, which closes the lane's edit-only compile caveat; PIE playback still unproven | `_staging/roadmap/design_voice_triggers.md` §3-§5; delivered: `_staging/roadmap/w14_voice_triggers_receipt.md` |
| Q3 | **Audio-chain defects D1-D7** | **D1 (definite, LOW-MEDIUM):** `RefreshPlayerMusicTrim` `GNAudioDirector.cpp:1857-1866` / `ReapplyEarModeToLiveVoices` `:1970-1976` re-level the mid-fade `Outgoing` voice; `UAudioComponent::AdjustVolume` clears the fade-out flag, so the old bed never reaches zero. Shipping trigger: move the Music slider in the pause menu and resume before the 4 s crossfade completes. **Zero test coverage** of either function against `Outgoing` before w15. **D2 (HIGH for the feature, zero audible impact today):** `GNSpatialDownmix` never executes a DSP sample — the engine slaves submix width to device width; binaural is actually delivered by Resonance Audio. **D3** attach logged unconditionally; **D5** one-shots not re-levelled; **D6** WAV parser guards; **D7** `SyncMixWorld` skipped on two entry points — all LOW/latent. **D4** is HIGH for the design: the Endo bus has no shipping caller. ✅ **D1 FIXED 2026-12-07 evening (lane w15)** — receipt `_staging/roadmap/w15_audio_chain_d1_receipt.md`; the live re-level now skips the retiring slot (`ShouldRelevelLiveVoice`), and `GrandpaNight.Audio.RelevelSkipsRetiringVoice` + `MusicTrimSkipsTheRetiringBed` are **Success** in the 309-test RHI run. **D2-D7 remain open** | `_staging/roadmap/audio_chain_audit.md` §0, §5, §6 (V1-V6); delivered: `_staging/roadmap/w15_audio_chain_d1_receipt.md` |
| Q4 | **Grandpa units reimport (editor side)** | Candidate `Art/GN_Grandpa_v43_unitsfix.fbx` — **2 422 588 B, sha256 `6adc7b5e…`**, rebuilt byte-identically and re-verified 2026-12-07 19:59 (`blender_grandpa_unitsfix_receipt.md`; shipped original `Art/GN_Grandpa_v43.fbx` sha256 `83d00cb7…` untouched; only the ROOT's local scale is 100 — the acceptance gate must read the component-space transform). Editor steps: back up → import at defaults (`Import Uniform Scale` **1.0**) → verify bone scale 1.0, pelvis 95 / spine_02 118 / head 158 cm → reimport 4 anims → re-bind/derive cloak (`SimConstraintsAreAuthored` green) → expect mesh height ≈181.9 cm and derived scale ≈1.0775. The old Content asset's 325.1 cm `GetBounds()` is **UNVERIFIED** and not reproducible from either FBX on disk; the UE-side import result is **UNVERIFIED** | `_staging/roadmap/blender_grandpa_unitsfix_receipt.md`; `_staging/roadmap/blender_grandpa_units.md` §4-§8 |
| Q5 | **Level-materials `--real` pack** | Ready to run: `_staging/roadmap/materials/run_real.ps1` (447 lines) + `dry_preflight.ps1` (210) + `slot_dump.py` (780, read-only, 0 write calls) + `copy_reports.ps1` (118). Python compiles on 3.13 + mp-venv; 0 PowerShell parse errors; stub-`unreal` harness reproduces the ingest's 34 ASSIGN entries; `copy_reports.ps1` executed PASS + refusal exit 2. **Not run:** dry preflight (writes outside the lane's scope), editor, build. Order: decide 4 deltas → copy_reports → dry_preflight → run_real → V5.1-V5.5 | `_staging/roadmap/materials_prep_receipt.md` §1, §7 |
| Q6 | **Park census + two render frames** | `_staging/roadmap/editor/park_census.py` (973 lines, compiles on Python 3.13) ready: loads `L_ParkNight` once, asserts the name three ways, full census via `get_all_level_actors` (never `find_actors` — it filters LABEL), bird + player-eye frames. **`CaptureViewport` does not exist in UE 5.9** (0 hits in the EditorToolset DLL; successor `CaptureEditorViewport` is not Python-callable; in-script MCP calls deadlock on the game thread) — the script uses the in-process `set_level_viewport_camera_info` + `take_high_res_screenshot` route, settling 3 frames | `_staging/roadmap/park_census_prep_receipt.md` §1-§3 |
| Q7 | **Loading screen** | Audited against its own header contract: **G1** the class is **never instantiated anywhere** (no GameMode/Content/Config caller), so it cannot lie or soft-lock today; **G2** the documented `CanDismissNow` recipe soft-locks in `NoSource`; **G3** the positive direction of the gate is never asserted; G4/G5 (rain/pool assertions measure the wrong element — **now diagnosed, 2026-12-07 evening**), G6 (reduced-motion visibility), G7 (layout render), G9 (lockup seam one-sided — no test reads a built widget), G10 (per-row 4.5:1), G11 (doc rot). **The fix-spec exists** — `_staging/roadmap/loading_screen_fix_spec.md` (42,946 B, 2026-12-07 17:20; read-only lane, four measured findings: the `SubFloorClusters == 1` rule is the wrong side of the seven-ring pool — 6 sub-floor clusters, largest 33,264 px; the rain band is a gamma instrument — 0 rain px in the upper frame; the pool band is false-green — 1,255 px of divider/overline/AA, not pool; and the `H:164-168` teardown recipe soft-locks in `NoSource`). **Evening diagnosis (`render_fail_diagnosis.md` §1.7-§1.8):** `:2422` is a **gamma instrument** — the camera applies a gamma-0.5 lift on top of the sRGB encode, the rain renders at ~160/174/190 and never inside the 75..140 band, and positions are written only in `NativeTick`, which the harness never ticks (all 15 streaks stay at the top); `:2281` is a **stale rule** (`SubFloorClusters == 1` is structurally unsatisfiable for the seven-ring alpha falloff) **plus one real shortfall** — the pool's brightest sub-floor plateau measures 1.72:1, not the 2.44:1 its own comment cites as approved. ✅ **w12's fix landed later the same evening: both render tests are Success** in the final 309-test RHI run (`_staging/testrun_renderfix3_rhi.log.copy:7930`/`:8179`; the pool measures **2.50:1** at `:7948`), and the pool assertion is proven load-bearing by sabotage (reverted pool → `1.63:1` against the `2.40:1` floor, `_staging/testrun_sab1_rhi.log.copy:7952-7953`); receipt `_staging/roadmap/w12_render_fix_receipt.md`. The pool rule now encodes a **≥2.40:1 floor**. ⚠ `w8c` describes `w8b_final_loading.png` as "exactly the path the changed `GNLoadingScreen.cpp` runs" — that conflicts with G1 and the frame shows the HUD at `00:03`, so instantiation is neither proven nor disproven; `UNVERIFIED` | `_staging/roadmap/loading_screen_audit.md` §2-§4; `_staging/roadmap/render_fail_diagnosis.md` §1 |
| Q8 | **Footsteps import gap** | 18 `Footstep_*` imported + 6 `Footstep_StandingWater` **on disk and in the shipped mastered tree but NOT imported** (`Content/Audio/SFX` StandingWater = 0); the 18 regenerate byte-identically, the 6 do not (current `sfx2_gen.py` no longer reproduces its own 2026-09-28 delivery); **0 of 25 surface×state cells** has a state-specific set; `WoodPlank` has no recipe, no physical material, no code slot. Stop rule honoured: **0 files generated** | `_staging/roadmap/footsteps_generate_receipt.md` §1, §5.3 |
| Q9 | **Rain / water replacements (OWNER APPROVAL)** | 3 `REPLACE` rows researched; 9 licence-clean CC0/PDM candidates downloaded (873 MB) with licences read from metadata; one recommendation per row; **nothing changed** — file moves, `.rpp` repoint (`:1391`/`:1440`/`:1489`) and re-render wait on owner approval. ⛔ The 4 Sangam tracks are `NO — must not ship`, not REPLACE (already in `Audio/QUARANTINE_NONSHIPPABLE/`) | `_staging/roadmap/audio_replacements_receipt.md` §0, §4, §5 |
| Q10 | **HUD bar (DEFEND) tests + render + battery** | Working tree only: one `UProgressBar` 320×8 bottom-centre, visibility `chase OR hiding`, 3-band colour + 2 Hz pulse. ✅ **4 tests landed 2026-12-07 evening** (`w13_hud_bar_tests_receipt.md`): visibility is OR not XOR; exact colour edges `0.199/0.2/0.5/0.501` + extremes; exact opacity extrema `0.45`/`1.0` and the 0.5 s (2 Hz) period over a 200-point sweep; palette pinned to `NightClockColour` + a non-pure-red check. The hermetic halves are covered; **never rendered**; battery (G3), per-level clock opacity (G4) and the widget-level/G6 halves remain open. The tests are **compiled and green** — all four are Success in the 309-test RHI run and are 4 of the +15 unique-`Path=` delta vs 294 (`_staging/testrun_renderfix3_rhi.log.copy`), closing the receipt's own clangd-only caveat; palette/64-vs-120 px/`ProgressBar`-vs-`Border`/tick-vs-`UWidgetAnimation` deviations from `UI_SPEC.md` §3.3 are deliberate but unreasoned. Battery meter not implemented although its data source now exists (`UGNUIStatics::GetBatteryNormalized` `GNUIStatics.cpp:126-141`); per-level clock opacity unimplemented and documented (`GrandpaNightGameMode.h:657-665`) | `_staging/roadmap/w13_hud_bar_tests_receipt.md`; `_staging/roadmap/hud_spec_audit.md` §1, §3, §4 |
| Q11 | **Voice/subtitle hygiene** | SUB-1 (Medium): `Audio/Voice/_regen/subtitles.json` is a pre-VoxCPM2 snapshot with 0/44 durations correct, and `DefaultGame.ini:70` stages the whole folder, so the pack carries a second wrong table; SUB-2 documented `silero_backup/` absent; SUB-3/4 stale test-comment greps and measurements; SUB-5/6 stale doc figures. Runtime never reads the stale table (path hard-coded `GNVoiceSubsystem.cpp:363`) — none of the six changes what plays today | `_staging/roadmap/subtitle_audit.md` §5-§6 |

Owner decisions currently parked in the plan: **P1-2** night length (60 vs 80 s/hour), **P1-3**
cap/hood ruling, **P1-6** `antag.png` basis. None blocks W8 or the W10 verification pack.

---

## 6. Truth register

### 6.1 Conflicts adjudicated (17) — `v_conflicts.md`

16 resolved in favour of measured state; the 17th — the LTO object count — was **settled
2026-12-07** (see §P2/P0 rows and `_staging/roadmap/lto_count_receipt.md`: 1 254 objects from
the persisted link rsp). The pattern: **README
is a 2026-10-05 snapshot and is wrong wherever the product moved after it; AGENTS §4 is newer but
carried five stale rows that its own §6 already retracted.** ✅ Those five AGENTS rows were repaired
in the 2026-12-07 docs pass: `:694` (cut camera now exists), `:696` (tower bakes; 44/196),
`:699` (the suite row now reads 270/269/1 with the pre-E1 count retained as history), `:704`
(calibration reachable), `:706` (meshes exist). Value drift beyond pointers: navmesh agent
**44/196**, and `Config/DefaultEngine.ini` is **938 lines**. ⚠ AGENTS.md has since run its own
later truth pass and now records the suite as **287/286/1**
(`_staging/testrun_w9_final2_nullrhi.log.copy`) and RHI as **294/291/3** — this file's §2/§3.2
carry the same numbers, updated again after w12: the RHI population's newest run is
**309/308/1** (`_staging/testrun_renderfix3_rhi.log.copy`; receipt `_staging/roadmap/w12_render_fix_receipt.md`), green apart from the by-design red;
the 270/269/1 entries above are the morning's state, kept as history.

### 6.2 Pointer audit (37 in 14 groups) — `v_pointers.md`

**22 VALID · 14 WRONG-LINE · 1 PHANTOM · 0 PAST-EOF.** Every WRONG-LINE is a shift or drift, not
a missing symbol — the counts (9 actions, 13 `BindAction`, 9 legend rows, 13 cloth gates) are all
correct; only the line numbers are inherited from before `ce1fa9e`/the w99 waves. The PHANTOM was
`BUILD_REPORT.md §0.13.9`, cited in nine places across four docs — **restored 2026-12-07 at
`BUILD_REPORT.md:2349`**. **Cloth citations re-verified 2026-12-07** — `GNClothAssetTests.cpp:4301-4348`
(VALID), `GNClothCollectionAuthor.h:357-361` (VALID), and the cpp citations were one line off:
`ApplySimulationConstraints` is `…cpp:711` (cited `:710`, blank), `RepairClothSimConstraints` is
`…cpp:3118` (cited `:3117`, a closing `*/`), and `…cpp:476-484` (the MaxDistance weight-map
validation) is VALID.

### 6.3 UE 5.9 engine-pointer set — `v_59.md`

| Claim | 5.9 pointer |
|---|---|
| RecastNavMesh "use SupportedAgents" warning | `RecastNavMesh.cpp:4782` |
| FRotator UPROPERTY order (Pitch/Yaw/Roll) + HasNativeMake | `NoExportTypes.h:851`, `:855-864` |
| FTransform HasNativeMake | `NoExportTypes.h:2136` (fields `:2141-2149`) |
| Python native-make short-circuit | `PyWrapperStruct.cpp:471-474` |
| Cloth finite warning + ensure | `ClothSimulationProxy.cpp:1003-1006` |
| `FNavDataConfig` constructor | `NavigationTypes.h:540` |
| Navmesh config (project) | `DefaultEngine.ini:888` / `:890` / `:935-936` / `:841-843`; 938 lines; **44/196** |

### 6.4 Carried `UNVERIFIED`

park art verdict (both directions) · tower navmesh coverage and
island count · Home pawn z-vs-marker offset · post-w98 cloth write-backs · RU/EN
switch in PIE · **and, above all, everything runtime on UE 5.9** — until the W10
pack exists, every runtime claim in §3 is a 5.8-era receipt.

Two rows left this list on 2026-12-07, both settled by measurement:
**which music file the engine loops** — the runtime opens the loose top-level 24-bit
`Audio/Music/*.wav` (`GNAudioDirector.cpp:2591-2624`; `_staging/w49_beta1dev_drive1.log:1887`,
zero references to `PCM16/`), and the loop set is FIVE beds at `GNAudioDirector.cpp:360-364`
(`MUS_Ambient_Park`, `MUS_Ambient_Factory`, `MUS_Chase_1`, `MUS_Chase_2`, `MUS_Menu_Title`);
`CS_FINALE_Escape_Dawn` is a deliberate one-shot. Receipt: `_staging/roadmap/audio_seams_receipt.md`.
**Beta1 vs Beta1Dev archive equivalence** — equivalent rebuilds: identical 155-WAV set (wav-set
sha256 `3ec68db0…`), identical `pakchunk0-Windows.ucas/.utoc` and both `global.*`, 388/394 common
files byte-identical, the six that differ all build-config artifacts; both are POST-conform voice
(44/44). Receipt: `_staging/roadmap/beta1_compare_receipt.md`.
**HDR panel EDID** also left the list on 2026-12-07, as a third row settled by measurement:
**neither attached display is HDR-capable** — both EDIDs lack the CEA-861 HDR Static Metadata
Data Block (extended tag `0x06`; no ST 2084/PQ, no HLG), and Windows reports
`highDynamicRangeSupported=0`, `highDynamicRangeUserEnabled=0`, `activeColorMode=0 (SDR)` for both
(DISPLAY1 `ACR KG271` DP 1920×1080@144; DISPLAY2 `GSM LG TV` HDMI 1920×1080@60; three
independent instruments agree). The SDR fallback is correct on this machine; `r.AllowHDR=0`
(`ECVF_ReadOnly`) costs nothing here and would only bind if an HDR display were attached.
Receipt: `_staging/roadmap/hdr_edid_receipt.md`.
**The two RHI render reds** also left the list on 2026-12-07 evening — root cause diagnosed as
test instruments (menu: `GetCachedGeometry` reads an unpainted widget while the bar paints at
x=72..74, R−B +13; loading `:2422`: a gamma-0.5 camera lift against a band calibrated for a
single sRGB encode) and a stale rule (loading `:2281`) **plus one real pool-brightness
shortfall** (1.72:1 vs the 2.44:1 its own comment cites as approved — a design decision, not an
instrument defect). At diagnosis all three were still RED; **w12's fix landed the same evening
and both render tests are now Success in the final 309-test RHI run**
(`_staging/testrun_renderfix3_rhi.log.copy:7930`/`:8179`; receipt
`_staging/roadmap/w12_render_fix_receipt.md`) — and the loading assertion is proven load-bearing
by sabotage (pool reverted → `1.63:1` against the `2.40:1` floor,
`_staging/testrun_sab1_rhi.log.copy:7952-7953`); the fixed pool measures 2.50:1 (`:7948`).
Receipt: `_staging/roadmap/render_fail_diagnosis.md` §1.7-§1.8, §2.6.

### 6.5 GAP register — obligations no row above claims (`goal_closure_matrix.md` §5)

The closure matrix scores the goal contract row by row: **73 obligations — 11 `DONE` / 8 `IN PROGRESS` / 44 `OPEN` / 3 `BLOCKED` / 4 `OWNER PENDING` / 3 `OWNER WAIVED`**, and finds **15 obligations carried by the goal contract, the README register or the design-spec reports that this ROADMAP has no P-row or wave row for**. They are pointed to here rather than duplicated, because the matrix is the register:

GAP-1 cloth-review four questions (bounds computation; sidecar false-positive; 5,198/9,258 re-pin; `RebindClothSectionMapping` under `WITH_EDITOR=0`) · GAP-2 w300 §8 "not proven" cloak frames · GAP-3 **220 `_staging` scripts still name the empty `C:\Users\Ignat\UE5.8`** (only two copies were retargeted) · GAP-4 death-presentation divergence (GDD silence vs `NightResult` page) — ✅ **ruled 2026-12-08: keep the shipped jumpscare + `DeathSilence` + result page; the GDD is amended by another lane, no code change** · GAP-5 HUD battery / listen-vignette / crouch widgets (the breath bar alone is P1-1/Q10) — ✅ **owner ordered built 2026-12-08; planned lane, not done** · GAP-6 controls rebind + subtitle scale — ✅ **owner ordered built 2026-12-08; planned lane, not done** · GAP-7 difficulty presets + per-phase escalation — ✅ **owner ordered built 2026-12-08; planned lane, not done** · GAP-8 narrative braid — ✅ **owner ordered built 2026-12-08; planned lane, not done** · GAP-9 hood geometry — **now measured by P1-3: the hood exists in the `GN_Cloth` slot** · GAP-10 face mask/collar seam · GAP-11 GTX 1080 low-target decision — ✅ **ruled 2026-12-08: accept SM6-only; the 1080 is retired from supported targets, no SM5 cook** · GAP-12 FPS targets never measured · GAP-13 36 ensure bundles untriaged · GAP-14 park world origin is the UE template · GAP-15 `sg.*@3` vs Reference `@2` attribution.

⛔ **2026-12-08 owner rulings reclassified six of these** (inline markers above; source `_staging/roadmap/owner_rulings_2026-12-08.md`): GAP-4 and GAP-11 are **closed decisions**, and GAP-5..GAP-8 **leave the GAP list into planned lanes — not done**. The remaining GAPs still need a lane before this file can be read as the whole register. ⚠ Status counts and the per-row evidence are at `_staging/roadmap/goal_closure_matrix.md:191-232` (the matrix predates the rulings).

---

## 7. Source reports

| Report | Lane | What it settles |
|---|---|---|
| `_staging/roadmap/pi_1_goal.md` | pi | the goal contract verbatim (3 tracks), the paused/completed question, the final session texts |
| `_staging/roadmap/pi_2_sessions.md` | pi | all 75 other pi transcripts keyword-mined; `UE 5.9` = 0 hits proves they are pre-migration; the 4ThNight founding archive |
| `_staging/roadmap/pi_3_subagent.md` | pi | the 1.57 MB subagent run: review-child identity and the w300 §8 "not proven" list |
| `_staging/roadmap/oc_1_todos.md` | opencode | 30 todo rows (19 done / 2 in-progress / 9 pending); the 11 open ones enumerated |
| `_staging/roadmap/oc_2_recent.md` | opencode | 40 recent session conclusions (cloth write-backs, PlayerStart, Beta1Dev, audio) |
| `_staging/roadmap/oc_3_signals.md` | opencode | 66 630-part keyword sweep across the DB; signals and dead ends |
| `_staging/roadmap/docs_1_outcomes.md` | docs | README §1.3's 18 outcome rows classified EVIDENCED / CLAIMED / OPEN |
| `_staging/roadmap/docs_2_registry.md` | docs | AGENTS §4's 28 state rows + the retraction register |
| `_staging/roadmap/docs_3_receipts.md` | docs | the latest receipts, incl. §0.13.9 independently found phantom |
| `_staging/roadmap/docs_4_spec.md` | docs | GDD/UI_SPEC requirements vs code: missing DEFEND verbs, night length, cap ruling, credits |
| `_staging/roadmap/host_1_askeyes.md` | host | ask-eyes runtime switched and proven; docs stale; HF token hygiene item |
| `_staging/roadmap/v_todos.md` | verify | 9 of 11 opencode rows closed-by-evidence; CS_03 OPEN; REPL pid NEEDS-EDITOR; tower navmesh OPEN |
| `_staging/roadmap/v_conflicts.md` | verify | 17 doc conflicts adjudicated; 16 resolved, 1 unresolved |
| `_staging/roadmap/v_59.md` | verify | 14 5.9 engine-pointer rows: 7 OK, 7 CHANGED, 0 GONE |
| `_staging/roadmap/v_pointers.md` | verify | 37 project pointers: 22 VALID, 14 WRONG-LINE, 1 PHANTOM |
| `_staging/roadmap/e1_cloth_receipt.md` | receipt | E1 cloth repair — **COMPLETE**: gates pass, saved, suite 270/269/1 in a fresh process; byte-idempotence residual recorded |
| `_staging/roadmap/lint_gate_phase1.md` | tooling | lint gate Phase 1: harness, fail-closed codes, self-tests |
| `_staging/roadmap/lint_gate_phase2_receipt.md` | receipt | **Phase 2 DELIVERED**: exact parse-fix mechanism (toolchain pairing + 15 includes + 1 forward decl; the shared-PCH hypothesis rejected as suppression), FAIL→PASS sequence, exit-code self-tests 0/1/2/3/4, 21-file fix table, known limits (21 edits compile-verified, suite re-run owed to W9) |
| `_staging/roadmap/beta1_compare_receipt.md` | verify | P1-11 **CLOSED**: Beta1 vs Beta1Dev byte-level equivalence; both post-conform; exact size accounting; pak listings; orchestrator re-derived wav-set sha256 + one frame count |
| `_staging/roadmap/audio_seams_receipt.md` | receipt | 24-bit master loop-seam repair **COMPLETE**: six masters snapped to seam 0, gates 12/12 unchanged both ways, exact per-file before/after table, backup + restore, and the runtime-loop-table correction (5 beds, not 4; chase seams were the worst) |
| `_staging/roadmap/design_defend.md` | design | DEFEND verbs implementation design; resolves the 4 document conflicts (D1-D4) and lists the file-by-file change set + tests |
| `_staging/roadmap/design_materials.md` | design | level-materials re-run plan; corrects the premise (no mesh importer; the 3 meshes postdate the failed run) and the denominator (42 actor-slots / 34 meshes) |
| `_staging/roadmap/design_cs03.md` | design | CS_03 re-shoot: staged-hold seam, stage position, instrument, unchanged eyes bar; 12 UNVERIFIED items each with a named measurement |
| `_staging/roadmap/build_shipping_script_receipt.md` | tooling | `.buildfix/build-shipping.ps1` — lint-gated Shipping sibling (preflight block byte-identical to `build-msvc.ps1`, 5 stub-tested exit-code paths, `-DryRun` proven non-effective; the real gated Shipping build is still owed) |
| `_staging/roadmap/cook_script_receipt.md` | tooling | `_staging/w8b_build.ps1` — cook wrapper with the corrected UE 5.9 RunUAT path (the w48 wrapper's `C:\Users\Ignat\UE5.8` target is EMPTY), w48 argv verbatim, absolute-archive check, `-DryRun` proven (0 UAT processes); the first real cook is still owed |
| `_staging/roadmap/ui_recount_receipt.md` | audit | settings-page toggle scoreboard recounted from source: **14 WORKS / 5 SILENTLY IGNORED / 1 NOT IMPLEMENTED / 2 UNVERIFIED** of 22 rows — the old 14/1/4 counted API switches, not page rows; runtime before/after cvar + audio receipts now exist in the suite log |
| `_staging/roadmap/lto_count_receipt.md` | verify | **LTO object count SETTLED**: the persisted Shipping link rsp gives **1 254 unique `.obj`** (all present), `/LTCG` once at `:15`, 129 lib tokens / 0 engine import libs; 1 161/1 162/1 165 are 2026-10-04 snapshots of the same gitignored file; the 1 126/35 split is retired with them. Orchestrator re-resolved all 1 254 objects from the rsp itself |
| `_staging/roadmap/docs_verify_receipt.md` | verify | 148 citations/claims re-checked: **123 VALID / 4 WRONG-LINE / 7 WRONG-CONTENT / 1 PAST-EOF / 1 ROTATING-LOG / 9 STALE / 2 QUESTIONABLE / 1 UNVERIFIED**; its corrections were applied the same day (README 44/196 finally edited, four wrong pointers re-located, dead live-log lines annotated, **669** uassets and the four map sizes re-measured) |
| `_staging/roadmap/blender_grandpa_units.md` | design | Grandpa 100× bone scale: **in the file, not the importer** (`Lcl Scaling=100` on both roots, metres authored, `UnitScaleFactor=1.0`); candidate `Art/GN_Grandpa_v43_unitsfix.fbx` validated (raw 17/17; Blender re-import worst world deviation **0.000133 cm**); editor reimport steps §7, expect derived scale ≈1.0775 not 1.0; UE-side all `UNVERIFIED` |
| `_staging/roadmap/goal_closure_matrix.md` | synthesis | 73 goal obligations scored: **11 DONE / 8 IN PROGRESS / 44 OPEN / 3 BLOCKED / 4 OWNER PENDING / 3 OWNER WAIVED**; **15 obligations no ROADMAP row claims** (§5, reproduced as §6.5); premise corrections: no P3 exists, the goal's 44/192 is stale, `docs_1_outcomes.md` is a pre-E1 snapshot |
| `_staging/roadmap/p1_3_cap_ruling_brief.md` | brief | P1-3: **the hood exists** in `GN_Grandpa_v43`'s `GN_Cloth` slot (32,449 faces, z 12.73–181.87; crown 100 % `head`-weighted); `CA_GN_Cloak` is cape-only by design; no hood bone / no hood asset; options CAP/HOOD/RIG/LIGHT costed; recommendation **HOOD conditional on one render**, else LIGHT; one-sentence owner question at `:479-483` |
| `_staging/roadmap/p1_6_antag_brief.md` | brief | P1-6: `antag.png` 2,445,436 B, Topaz-upscaled, tracked `db97363`, zero origin/consent metadata; live chain `GN_Face` → `antag_face_4k`; options A/B1/B2/C/D; **D does not clear the bar**; one-line owner question at `:489-497` |
| `_staging/roadmap/design_voice_triggers.md` | design | P1-10 corrected: **11 of 22 reachable, 11 unwired**; three wiring classes; the beat table authors rows but `FireBeat` has 6 callers; Phase 0 seam + Phase 1 11→17; Phase 2 owner-gated; CS_02/CS_03 playback `UNVERIFIED` |
| `_staging/roadmap/audio_chain_audit.md` | audit | Bed/voice/SFX paths audited; **D1** fade-cancel on live trim (shipping trigger: slider during crossfade), **D2** `GNSpatialDownmix` never executes a DSP sample (binaural is Resonance Audio), D3/D5/D6/D7 LOW/latent, **D4** Endo bus has no shipping caller; UNVERIFIED V1-V6 each with a named check |
| `_staging/roadmap/hud_spec_audit.md` | audit | HUD requirement-gap table R1-R16; DEFEND bar is working-tree only — **zero tests, never rendered**, 4 spec divergences; battery data source exists but no widget; per-level clock opacity unimplemented; G1-G8 with closing checks; doc-drift table |
| `_staging/roadmap/loading_screen_audit.md` | audit | Loading screen audited against its own header contract: **G1 never instantiated anywhere**, G2 the documented dismiss recipe soft-locks in `NoSource`, G3 the positive gate is never asserted, G4-G11 (wrong-element assertions, reduced motion, layout, one-sided lockup seam, per-row contrast, doc rot); the tick-strip attribution is unreproducible (`UNVERIFIED`) |
| `_staging/roadmap/design_metasound.md` | design | MetaSound: 4 assets are **1-wave passthroughs with 0 graph inputs**; contract is **8 slots / 7 names** (the "11" is stale in 4 files); authoring order stinger→footstep→ambience; `DefaultGame.ini:173-177` cook exclusion must be revisited in W12; per-instance counts `UNVERIFIED` |
| `_staging/roadmap/hdr_edid_receipt.md` | measurement | **Neither display is HDR-capable**: both EDIDs lack CEA-861 HDR static metadata; OS `highDynamicRangeSupported=0`, `activeColorMode=0 (SDR)`; SDR fallback correct, `r.AllowHDR=0` costs nothing here |
| `_staging/roadmap/footsteps_generate_receipt.md` | receipt | Footsteps: 18 imported regenerate **byte-identically**; 6 `StandingWater` on disk and in the mastered tree but **not imported** and not reproducible; **0 of 25 state cells** state-specific; `WoodPlank` has no recipe/material/code slot; 0 files generated by the brief's own stop rule |
| `_staging/roadmap/materials_prep_receipt.md` | tooling | Level-materials `--real` pack ready (`run_real.ps1`, `dry_preflight.ps1`, `slot_dump.py` 780 lines read-only, `copy_reports.ps1`); Python + PowerShell syntax verified, stub-`unreal` harness reproduces 34 ASSIGN entries, copy PASS + refusal exit 2; not run: preflight/editor/build |
| `_staging/roadmap/park_census_prep_receipt.md` | tooling | Park census + 2 render frames script ready (973 lines, compiles on 3.13, 3-way map assert, full `get_all_level_actors` census); **`CaptureViewport` does not exist in UE 5.9** — in-process screenshot route used; not run |
| `_staging/roadmap/test_roster.md` | audit | **294 declarations / 32 files** vs **270 listed** in the E1 log: +7 `NonNullRHI` (population) +17 DEFEND tests created after the log; listed-but-undeclared = 0; the 270 roster is enumerated name→file:line |
| `_staging/roadmap/subtitle_audit.md` | audit | Voice/subtitle data **consistent**: 44/44 frame-exact (0.000 ms), SRTs 22/22 exact; SUB-1…SUB-6 non-runtime hygiene/doc defects (the staged `_regen/` pre-VoxCPM2 table is packaged); subtitle widget has no test |
| `_staging/roadmap/w10a_prep_receipt.md` | tooling | W10a UE 5.9 runtime run pack ready (7 Python scripts + 2 PowerShell): level probe, navmesh probe, render capture, PIE night, master, RHI suite, cook/pack; syntax/source-checked; `GetMapName` not Python-reachable; `LogPlayLevel` is a PIE marker; the editor run is still owed |
| `_staging/roadmap/audio_replacements_receipt.md` | research | The 3 `REPLACE` rows (rain/water beds) researched to **9 licence-clean CC0/PDM candidates** downloaded with licences read; per-row recommendation; the 4 Sangam tracks are **NO — must not ship**, not REPLACE; nothing replaced (owner approval) |
| `_staging/roadmap/w8b_release_receipt.md` | release | Shipping build + cook/pak/archive to `_ship\Roadmap` + integrity checks: exe **190 890 496 B** sha256 `EF5596A4…4137`, **395 files / 1 845 358 436 B**, four maps in the `.utoc`, tree fingerprint diff 0; V8 proof (0 `Tests\` compile actions); **WAYPOINT pending the w12 recook**; records the `@rsp` lint-coupling defect and the cook OOM guard |
| `_staging/roadmap/w8c_packaged_smoke_receipt.md` | smoke | packaged Windows runs: menu → night (final archive), full menu → caught → menu (attempt-1 archive); Shipping writes no log; TCP-1985 verdict `UNVERIFIED`; accent bars visibly drawn — consistent with the menu-instrument diagnosis |
| `_staging/roadmap/lint_gate_fix_receipt.md` | tooling | gate **fixed and frozen**: sha256 `131adfe5…` (52 920 B, mtime 20:10:33), path-scoped verdict, response-file staleness (145 roots / 171 expanded), kernel `LOCKED` path, **BROKEN-DB exit 5**, `guard_final` **PASS 0 findings 60/60** with the canonical DB byte-identical (sha256 `7a9e5467…`); arm proofs exit 1 / 0 / 5; the 17:43 "45 findings" was a DB/flag corruption, not code |
| `_staging/roadmap/render_fail_diagnosis.md` | diagnosis | RHI render reds: menu = **instrument** (bar at x=72..74, R−B +13; `GetCachedGeometry` reads an unpainted widget; menu render byte-identical to the last green run); loading `:2422` = **gamma instrument** (rain classes 160/174/190, band 75..140 never matched; positions untickable); loading `:2281` = **stale rule + a real 1.72-vs-2.44:1 shortfall**; minimal fix plan per assertion, no code written |
| `_staging/roadmap/w13_hud_bar_tests_receipt.md` | receipt | HUD stamina bar: **4 tests added** (visibility chase OR hide; exact colour edges 0.199/0.2/0.5/0.501; exact opacity extrema 0.45/1.0 + 2 Hz period; palette pinned to `NightClockColour` + non-pure-red); hermetic halves only — the receipt records them as not compiled/not run **at lane time**, and all four are now **Success** in the final 309-test RHI run (`testrun_renderfix3_rhi.log.copy`); G2/G3/G4/G6 non-hermetic halves out of scope |
| `_staging/roadmap/design_physicsasset.md` | design | PhysicsAsset rebuild: **18 QAP bones / 17 reachable in Phase 1** (neck deferred), **19 generated bodies → 18 constraints** predicted, per-bone radii authored at component scale **1.077722** (196 / 181.865); new `GN_Grandpa_v43_PhysicsAsset` + `GN_Endoskeleton` profile text, acceptance gates, sabotage recipes; current asset 2 bodies / 5 183 B |
| `_staging/roadmap/blender_grandpa_unitsfix_receipt.md` | verify | unitsfix re-verified 2026-12-07 19:59: candidate rebuilt **byte-identical**, **2 422 588 B**, sha256 `6adc7b5e…`; shipped `Art/GN_Grandpa_v43.fbx` untouched (sha256 `83d00cb7…`); correction — only the ROOT's local scale is 100, children are 1.0 local / 100 composed; UE import `UNVERIFIED` |
| `_staging/roadmap/suite_rhi_parity.md` | verify | RHI parity: **294 found / 291 Success / 3 Fail, MISSING 0**; 294 unique paths, roster exact; 7 RHI-only tests (all render); nullrhi 287/286/1; the chase test is red in both; root cause of the two render reds left `UNVERIFIED` here — closed by `render_fail_diagnosis.md` |
| `_staging/roadmap/w14_voice_triggers_receipt.md` | receipt | Voice-trigger Phase 0 + Phase 1 (edit-only): `GetBeatVoiceId(EGNBeatCue)` seam + level-cue table/predicate + four level cues, three latches and the cutscene veto; **9 tests** in `Tests/GNVoiceTriggerTests.cpp`; lane marked compile/runtime `UNVERIFIED` by design — the 309-test RHI run supplies compile + pass; PIE playback still unproven |
| `_staging/roadmap/w15_audio_chain_d1_receipt.md` | receipt | Audio-chain **D1 fixed** (edit-only): `UAudioComponent::AdjustVolume` clears the fade-out flag, so a live re-level cancelled an in-flight bed fade-out; `ShouldRelevelLiveVoice` now skips the retiring slot (Incoming re-levels, Outgoing does not); 2 tests (`RelevelSkipsRetiringVoice`, `MusicTrimSkipsTheRetiringBed`) with named sabotage recipes A/B; D2-D7 open |
| `_staging/roadmap/w12_render_fix_receipt.md` | receipt | RHI render fixes **done and proven**: loading pool re-derived empirically (**2.50:1** in the 2.40..3.00 band, `testrun_renderfix3_rhi.log.copy:7948`) with a rect-scoped rule, per-depth rain windows and a collapse-based negative control; the menu accent's `0x0` was a drawn-root **lifetime** bug, not the product (bar measured at x=72..74, `:8195`); **4 sabotage arms** each 307/2; final **309/308/1, MISSING 0** (`:3608`; only red `:6152`), final build `_staging/w12_final_build.log:212` `Result: Succeeded`; 5 evidence frames §4; also records two cross-lane one-line build blockers (`GNAudioPlayMap.h:151` nested comment, `GNAudioDirectorTests.cpp:125` include) |
| `_staging/roadmap/editor_wave_receipt.md` | receipt | **2026-12-08 editor wave** (40 184 B measured this session; its owner may still append). Stage A: A1 four map identities 3-way (314/227/108/51 actors); A2 park nav 441/441, adjacency 840/840, islands 1; A3 run 1 degenerate (threat never moved, 60/60 projections failed) then **run 2 acceptance** — 360.010 s night, authored pawn, evasion `move_ticks=28465 sprint_ticks=8526 idle_ticks=0 min_dist_cm=336.3`, both beats vs a moving threat, Stalk 82.4 s / Charge 58.1 s, `mirrored_events=7`; A4 renders PARTIAL (menu + settings-top PASS by native `Read`; settings-bottom `scroller_found=false`; loading `could not instantiate GNLoadingScreen by either route`); A5 tower 441/441 / home 418/441, tower bake-band question answered. Stage B PhysicsAsset **rc=4 blocked**; Stage C **stopped**; Stage D materials **dry preflight 13 failures, nothing written** |
| `_staging/roadmap/w10a/w10a_night2.json` + `w10a_night2_20261208-053516.log.copy` | runtime | run-2 driver JSON + log copy: outcome `:4607` `night survived state=Win trigger=dawn_timer outcome=Survived night_hours=6.000 elapsed_s=360.010 event=OnNightSurvived`; nav gate `:3563` `ok=False (point is off the navmesh)` → `:3612` `ok=True` → `:3728` PIE-world `ok=True`; pawn `:3678` `playerstart SELECTED label=PS_Ignat name=PlayerStart_0 loc=(0.0,-1000.0,103.1) … engine_would_have_picked=PlayerStart_1`; wrapper `w10a_night2_wrapper_run2.log:150` `driver_finished=True night_ok=True`; JSON finished 2026-12-08 05:35:02 |
| `_staging/roadmap/gate_receipt.md` + `gate_ledger.md` | receipt | gate lane: baseline **302 / 301 / 1, MISSING 0** (`-nullrhi`, `_staging/testrun_gate_baseline_nullrhi.log.copy`, banner `:2833`, only red `:5359`); **43** sabotage arms, **41** red as designed, 2 original recipes corrected by follow-ups W9-04b/W9-11b → **0 named tests unproven**; final gated build lint PASS / `Result: Succeeded` (`_staging/gate_final_build.log:7`, `:210`); final RHI **309 / 308 / 1** (`_staging/testrun_gate_final_rhi.log.copy`, banner `:3587`, only red `:6131`) |

---

## 8. Decisions log

| Date | Who | Decision |
|---|---|---|
| 2026-11-25 | owner (goal) | three-track objective; no narrowing; no test silencing; UNVERIFIED over assertion; no commits without say-so |
| 2026-12-07 | owner | native `Read` vision is the render gate; ask-eyes not required for the goal |
| 2026-12-07 | owner | use up to 32 lanes when real work exists |
| 2026-12-07 | owner | a clean linter gates the build; clang available locally |
| 2026-12-07 | lane | wave receipts integrated into this file (17 receipts, §7); W11 ready queue added (§5.1); DEFEND suite run recorded as **not** the receipt of record; P1-3 premise corrected (hood exists) and P1-6 measured — both still **owner-pending** |
| 2026-12-07 evening | lane | evening receipts integrated (8 further, §7): Shipping archive `_ship\Roadmap` accepted as a **WAYPOINT** (recook required after the w12 render fix and every later write lane); lint gate frozen at `131adfe5…`; suite of record moved to **287/286/1** (`final2`) with RHI **294/291/3**; RHI render reds diagnosed as test instruments/stale rule — no product change for the menu, the loading pool brightness awaits a **design ruling**; PhysicsAsset rebuild design ready, its editor phase owed |
| 2026-12-07 late | lane | **correction pass**: the RHI population re-ran after w12 — **309/308/1, MISSING 0**, only the by-design chase red; both render reds **fixed and verified**, the loading pool assertion proven load-bearing by sabotage (`1.63:1` when reverted), **w12 receipt landed** (`_staging/roadmap/w12_render_fix_receipt.md`; final run `testrun_renderfix3_rhi.log.copy`, final build `w12_final_build.log:212` `Result: Succeeded`); w14 (voice triggers) and w15 (audio D1) receipts landed and their **11** tests are green; w13's **4** HUD tests compiled + green; `-nullrhi` stays **287/286/1** until the gate lane re-runs it — **302 is the parity prediction, not a receipt** |
| 2026-12-08 | lane | **editor wave + gate lane integrated (docs pass).** P0-2 **DELIVERED** on 5.9 (360.010 s PIE night with the authored pawn and an evasive driver; Stalk/Charge observed live; both beats vs a moving threat) — run 1 kept as a degenerate-win history. Gate lane closed: `-nullrhi` **302/301/1** and RHI **309/308/1**, counted separately, 0 named tests unproven across 43 sabotage arms, final build lint PASS. Owed: human listen; settings-bottom and loading-screen renders; packaged settings/calibration. Blocked with measured causes: PhysicsAsset editor write (5.9 `SkeletalBodySetups` not Python-reachable → Plan B-C++ needs research), level-materials `--real` (dry preflight 13 `SM_Tower_*` missing from the ASSIGN tables). A0 unitsfix import **not owed** — the live chain already measures refbone scale 1.0 / mesh 181.8651 cm; what removed the 100× is `UNVERIFIED`. Release stays a **WAYPOINT** — recook in progress this wave |
| 2026-12-08 | owner | **Commit/push policy: push checkpoints every 2 waves.** Commit + push to `origin/main` (`https://github.com/Ignat-hi/night-with-grandpa.git`) at every second verified wave boundary; the orchestrator commits with receipt-based messages and pushes only at checkpoints (`_staging/roadmap/owner_rulings_2026-12-08.md` #1) |
| 2026-12-08 | owner | **P1-3 CS_FINALE headwear: "pick the best and more correct solution"** → orchestrator ruling **HOOD** — push the existing hood back with a one-clip head-tilt animation, gated by one PIE render; **LIGHT is the recorded fallback** if the brow does not clearly clear; RIG only if HOOD's render fails and a hood-off beat is still wanted; CAP not chosen (contradicts GDD §8, most expensive). Implementation pending (#2) |
| 2026-12-08 | owner | **P1-2 night length: EIGHT — retune to 80 s/game-hour** (`RealSecondsPerGameHour = 80.0f`), 480 s on every level; the GDD's 8 minutes stands, UI_SPEC's 80 s/hour becomes correct; battery headroom 120 s → 0 accepted. Implementation pending (#3) |
| 2026-12-08 | owner | **P1-6 `antag.png`: created / AI-generated** — a generated asset, not a photo of a real person. The provenance register records "AI-generated"; the face ships as-is; no consent/ownership question remains (#4) |
| 2026-12-08 | owner | **G-8 GTX 1080: accept SM6-only** — the 1080 is retired from supported targets; no SM5 cook; README target rows amended (#5) |
| 2026-12-08 | owner | **G-1 death presentation: keep the shipped jumpscare + `DeathSilence` + `NightResult` page**; the GDD is amended by another lane; no code change (#6) |
| 2026-12-08 | owner | **G-2/G-3/G-4/G-5: "All of them"** — HUD widgets (battery/stamina/vignette/crouch), controls rebind + subtitle scale, difficulty presets, narrative notes are all **to be BUILT**; four implementation lanes after their design notes; no skip records (#7) |
| 2026-12-08 | owner/orchestrator | **P2-10 MetaSounds: WIRE, not delete** — the owner did not pick wire/delete; the orchestrator ruled WIRE under the standing "implement everything" instruction: graph authoring per `design_metasound.md` (8 contract params + real call sites), then revisit the `DefaultGame.ini` cook exclusion (#8) |
| 2026-12-08 | owner | **Parallelism: start agents up to 32** — waves may run up to 32 agents; single-owner file paths, one build slot and one editor lane still hold (#9) |
| standing | AGENTS.md | purchases forbidden; no logins without the owner; one editor lane; kill → build → relaunch; build-green gates the editor |
| **ANSWERED 2026-12-08** | **owner** | ~~night length: retune to 80 s/game-hour (GDD 8 min) or amend the GDD (P1-2)~~ → **decision EIGHT: retune to 80 s/game-hour** (row above) |
| **ANSWERED 2026-12-08** | **owner** | ~~CS_FINALE cap/hood ruling (P1-3)~~ → **HOOD, render-gated; LIGHT fallback** (row above) |
| **ANSWERED 2026-12-08** | **owner** | ~~`antag.png` provenance and basis (P1-6)~~ → **AI-generated** (row above) |
| **ANSWERED 2026-12-08** | **owner** | ~~commit/push authorization for the w99 → roadmap tree~~ → **push checkpoints every 2 waves** (row above) |
